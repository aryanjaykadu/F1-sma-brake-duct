"""Compare the four front-cooling configurations from the CFD and calibrate the exit-valve strategy.

  Open        grille open, hot air dumped straight down through the floor (baseline)
  Closed      grille shutter shut (inlet control, as on production cars)
  ExitRear    grille open, SMA exit door open: air leaves through a chute angled 40 deg rearward
  ExitClosed  grille open, SMA exit door shut (flush with the floor)
  ExitCascade grille open, six pressure-balanced exit slats open at 40 deg
  CascadeShut grille open, the six slats shut, 3 mm gaps between them (seal leakage)
Writes cfd/ev_exit_results.json and EV_Exit_Valve_CFD.png.

ExitClosed did not give a usable steady solution (three attempts: two diverged near iteration 300, the third stopped
at 260 had an unsettled pressure field in the dead-end duct, 124 Pa ahead of the core with no flow). With the door
shut no air passes the radiator, so the case is taken equal to the grille-shutter-shut case and flagged as assumed.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "cfd")
RHO, A_FRONT, A_RAD = 1.225, 2.30, 0.1575
CASES = ("Open", "Closed", "ExitRear", "ExitClosed", "ExitCascade", "CascadeShut")
LABEL = {"Open": "Grille open,\nexit straight down", "Closed": "Grille shutter\nshut",
         "ExitRear": "Exit door open\n(jet 40° rearward)", "ExitCascade": "Exit slats open\n(balanced cascade)",
         "ExitClosed": "Exit door shut\n(assumed = shutter shut)", "CascadeShut": "Exit slats shut\n(3 mm gaps)"}


def hist_band(tag):
    import glob
    files = glob.glob(os.path.join(D, f"drag_history_{tag}*.out"))
    path = max(files, key=lambda f: sum(1 for _ in open(f)))
    x = np.loadtxt(path, skiprows=3)[:, 1][-200:]
    return float(2 * (x.max() - x.min()) / 2)


res = {"speeds": {}}
for sp in (100, 130):
    v = sp / 3.6
    q = 0.5 * RHO * v * v
    row = {}
    for c in CASES:
        src = "Closed" if c == "ExitClosed" else c
        d = json.load(open(os.path.join(D, f"ev_aero_{src}_{sp}.json")))
        if d.get("status") != "COMPLETED" or abs(d["drag_total_N"]) > 1e5:
            raise RuntimeError(f"{c} {sp}: not a converged result")
        row[c] = {"drag_N": d["drag_total_N"], "Cd": d["drag_total_N"] / (q * A_FRONT),
                  "mdot_kg_s": d["radiator_mdot_kg_s"], "phi": d["radiator_mdot_kg_s"] / (RHO * A_RAD * v),
                  "noise_half_band_N": hist_band(f"{src}_{sp}"),
                  "source": "assumed = grille shutter shut (no flow through a sealed duct)" if src != c else "CFD"}
    base, shut = row["Open"]["drag_N"], row["Closed"]["drag_N"]
    for c in CASES:
        row[c]["vs_open_pct"] = 100 * (row[c]["drag_N"] - base) / base
        row[c]["cooling_drag_share"] = (row[c]["drag_N"] - shut) / (base - shut)   # 1 = open grille, 0 = shut
    res["speeds"][sp] = row
s100, s130 = res["speeds"][100], res["speeds"][130]
res["exit_cascade"] = {
    "r_open": float(np.mean([s["ExitCascade"]["cooling_drag_share"] for s in (s100, s130)])),
    "r_shut": float(np.mean([s["CascadeShut"]["cooling_drag_share"] for s in (s100, s130)])),
    "phi_open": float(np.mean([s["ExitCascade"]["phi"] for s in (s100, s130)])),
    "phi_shut": float(np.mean([s["CascadeShut"]["phi"] for s in (s100, s130)]))}
# aerodynamic load on the slat linkage (ev_slat_moments.py): + holds the slats shut, - pushes them open
res["slat_bar_force_N"] = {f"{c}_{sp}": json.load(open(os.path.join(D, f"slat_moments_{c}_{sp}.json")))["bar_force_N"]
                           for c in ("CascadeShut", "ExitCascade") for sp in (100, 130)}
res["exit_valve"] = {
    "r_open": float(np.mean([s["ExitRear"]["cooling_drag_share"] for s in (s100, s130)])),
    "r_shut": float(np.mean([s["ExitClosed"]["cooling_drag_share"] for s in (s100, s130)])),
    "phi_open": float(np.mean([s["ExitRear"]["phi"] for s in (s100, s130)])),
    "phi_shut": float(np.mean([s["ExitClosed"]["phi"] for s in (s100, s130)])),
    "phi_grille_open": float(np.mean([s["Open"]["phi"] for s in (s100, s130)])),
    "note": "r = (drag - drag with grille shut) / (drag grille open - drag grille shut); phi = m_dot / (rho A_rad V)"}
json.dump(res, open(os.path.join(D, "ev_exit_results.json"), "w"), indent=2)

fig, ax = plt.subplots(1, 2, figsize=(14, 4.8))
x = np.arange(len(CASES))
cols = ["0.55", "tab:blue", "tab:red", "tab:purple", "tab:orange", "tab:brown"]
for k, sp in enumerate((100, 130)):
    ax[0].bar(x + (k - 0.5) * 0.38, [res["speeds"][sp][c]["drag_N"] for c in CASES], 0.36, color=cols,
              alpha=1.0 if k else 0.55, edgecolor="k", lw=0.4)
ax[0].set_xticks(x, [LABEL[c] for c in CASES], fontsize=8)
ax[0].set_ylabel("Car drag [N]   (light: 100 km/h, dark: 130 km/h)")
ax[0].set_title("Drag")
ax[0].grid(alpha=0.3, axis="y")
ax[1].bar(x, [s100[c]["mdot_kg_s"] for c in CASES], color=cols, edgecolor="k", lw=0.4)
ax[1].set_xticks(x, [LABEL[c] for c in CASES], fontsize=8)
ax[1].set_ylabel("Radiator air mass flow at 100 km/h [kg/s]")
ax[1].set_title(f"Air through the radiator: door {s100['ExitRear']['mdot_kg_s'] / s100['Open']['mdot_kg_s']:.2f}x, "
                f"slats {s100['ExitCascade']['mdot_kg_s'] / s100['Open']['mdot_kg_s']:.2f}x the open grille")
ax[1].grid(alpha=0.3, axis="y")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "EV_Exit_Valve_CFD.png"), dpi=150)
for sp, row in res["speeds"].items():
    print(sp, {c: (round(r["drag_N"], 1), round(r["mdot_kg_s"], 3), round(r["vs_open_pct"], 1),
                   round(r["cooling_drag_share"], 3), round(r["noise_half_band_N"], 1)) for c, r in row.items()})
print(json.dumps({k: res[k] for k in ("exit_valve", "exit_cascade", "slat_bar_force_N")}, indent=1))
