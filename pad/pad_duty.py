"""Self-compensating brake pad, step 5: contact pressure through a real run of stops, with the pin temperatures
from the transient thermal model (pad_thermal.py) instead of the assumed 20 + 0.35 (T_disc - 20).

States checked on the outboard pad (the face that cones most), each at 4 MPa mean pad pressure:
  stop 1-10   peak disc temperature of each hard stop, with the pin temperature at that moment (braking field)
  cool 600 s  a stop after 3 min of driving with no braking: disc soaked, pins still hot (soak field)
  cool 750 s  the same 5 min after the last hard stop
Pads: plain; graded as designed (As 30 / Af 190 C, 0.105 mm); graded and retuned to the pin temperatures found
here (As 30 / Af 80 C, 0.08 mm). Uses the contact model and its solver from pad_contact.py.
Writes pad/out/duty.json and pad/Pad_Duty.png.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from ansys.mapdl.core import launch_mapdl  # noqa: E402

import pad_contact as pc  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PADS = {"plain": (0.0, 30.0, 190.0), "graded": (0.105, 30.0, 190.0), "retuned": (0.08, 30.0, 80.0)}
COOL_TIMES = (600.0, 750.0)


def disc_profile(coning, kind, t_disc):
    """Outboard disc face profile at any temperature: linear in temperature between the solved cases."""
    temps = (20.0, 150.0, 300.0, 500.0)
    t = min(max(t_disc, 20.0), 500.0)
    i = max(k for k in range(3) if temps[k] <= t)
    ta, tb = temps[i], temps[i + 1]

    def prof(tt):
        if tt <= 20.0:
            return np.linspace(pc.R0, pc.R1, 23), np.zeros(23)
        c = coning["cases"][f"{kind}_{tt:.0f}"]["outboard"]
        r, uz = np.array(c["r_mm"]), np.array(c["uz_mm"])
        keep = np.linspace(0, len(r) - 1, 23).astype(int)
        return r[keep], (uz - uz.mean())[keep]
    ra, sa = prof(ta)
    rb, sb = prof(tb)
    w = (t - ta) / (tb - ta)
    return rb, sa + w * (sb - sa)


def main():
    coning = json.load(open(os.path.join(OUT, "coning.json")))
    th = json.load(open(os.path.join(OUT, "thermal.json")))
    h = th["history"]
    tt = np.array(h["time_s"])
    states = [(f"stop {s['stop']}", "braking", s["disc_face_peak_C"], s["pins_at_peak_C"]) for s in th["stops"]]
    for tc in COOL_TIMES:
        j = int(np.argmin(abs(tt - tc)))
        states.append((f"cool {tc:.0f} s", "soak", h["disc_face"][j], h["pins_mid"][j]))
    os.makedirs(pc.RUN, exist_ok=True)
    m = launch_mapdl(nproc=2, run_location=pc.RUN, override=True, loglevel="ERROR")
    res = {"pads": {k: {"stroke_mm": v[0], "As": v[1], "Af": v[2]} for k, v in PADS.items()}, "states": []}
    try:
        for name, kind, td, tp in states:
            r_p, s_p = disc_profile(coning, kind, td)
            row = {"state": name, "field": kind, "disc_C": td, "pins_C": tp}
            for pad, (stroke, a_s, a_f) in PADS.items():
                ph = min(max((tp - a_s) / (a_f - a_s), 0.0), 1.0) if stroke > 0 else 0.0
                r, p, _ = pc.solve_case(m, r_p, s_p, stroke, ph, True)
                met = pc.metrics(r, p)
                row[pad] = {"phase": ph, "stroke_mm": stroke * ph, "p_max_over_mean": met["p_max_over_mean"],
                            "contact_fraction": met["contact_fraction"], "wear_taper": met["wear_taper"]}
            row["disc_tilt_mm"] = float(np.polyfit(r_p, s_p, 1)[0] * (pc.R1 - pc.R0))
            res["states"].append(row)
            print(name, round(td), round(tp), {k: round(row[k]["p_max_over_mean"], 2) for k in PADS}, flush=True)
            json.dump(res, open(os.path.join(OUT, "duty.json"), "w"), indent=1)
    finally:
        m.exit()

    fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
    labs = [s["state"] for s in res["states"]]
    x = np.arange(len(labs))
    cols = {"plain": "tab:red", "graded": "tab:green", "retuned": "tab:purple"}
    names = {"plain": "plain pad", "graded": "graded pins as designed (As 30 / Af 190 °C)",
             "retuned": "graded pins retuned (As 30 / Af 80 °C, 0.08 mm)"}
    for pad in PADS:
        ax[0].plot(x, [s[pad]["p_max_over_mean"] for s in res["states"]], "o-", color=cols[pad], label=names[pad])
    ax[0].set_xticks(x, labs, rotation=60, fontsize=8)
    ax[0].set_ylabel("Peak / mean contact pressure (outboard pad)")
    ax[0].axhline(1.0, color="k", lw=0.7)
    ax[0].grid(alpha=0.3)
    ax[0].legend(fontsize=7.5)
    ax[1].plot(x, [s["disc_tilt_mm"] for s in res["states"]], "k-o", label="disc tilt across the pad")
    for pad in ("graded", "retuned"):
        ax[1].plot(x, [s[pad]["stroke_mm"] for s in res["states"]], "o--", color=cols[pad],
                   label=f"pin stroke, {pad}")
    ax[1].set_xticks(x, labs, rotation=60, fontsize=8)
    ax[1].set_ylabel("[mm]")
    ax[1].grid(alpha=0.3)
    ax[1].legend(fontsize=7.5)
    fig.suptitle("Outboard pad through 10 hard stops and the cool-down, pin temperatures from the thermal model")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_Duty.png"), dpi=150)


if __name__ == "__main__":
    main()
