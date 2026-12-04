"""Self-compensating brake pad, step 6: pin sizing - how big should the NiTi pins be?

The pins carry the whole clamp load, so their total area A sets their stress, sigma = p A_pad / A. Two needs pull
the area opposite ways:
  hot hold   stress raises the temperature the NiTi needs to recover (Clausius-Clapeyron, about 6.5 MPa per K),
             so a hard stop on small pins needs hotter pins to deliver the same stroke  -> wants a big area
  cold reset a cold pin is squashed back flush only when its stress passes the martensite reorientation stress
             (about 120 MPa), so a small area resets on ordinary stops                -> wants a small area
Checked here over pin count and diameter, at the 3 % one-way recovery the design uses, and for two-way trained
pins (about 1.5 % recovered on heating and returned on cooling with no load, so no reset stop is needed, at the
cost of twice the NiTi length and a thicker carrier).
Writes pad/out/pins.json and pad/Pad_Pins.png.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
A_PAD = 6864.0                 # mm2, friction face of the 52 deg pad, r 110-165
C_CC = 6.5                     # MPa per K, Clausius-Clapeyron slope of NiTi
SIG_REORIENT = 120.0           # MPa, martensite reorientation (squash) stress, cold
SIG_LIMIT = 500.0              # MPa, keep below: austenite blocking / yield
P_HARD, P_PANIC, P_LIGHT, P_FIRM = 4.0, 10.0, 1.0, 2.0   # MPa pad pressure
STROKE_MAX = 0.105             # mm, outboard inner row
EPS_1WAY, EPS_2WAY = 0.03, 0.015
CONFIGS = [(25, 2.5), (25, 3.0), (25, 3.5), (25, 4.0), (37, 3.0), (16, 3.0), (49, 3.0), (16, 4.0)]


def study(n, d):
    a = n * np.pi * d ** 2 / 4
    s = lambda p: p * A_PAD / a       # noqa: E731
    return {"pins": n, "dia_mm": d, "area_mm2": a,
            "stress_light_MPa": s(P_LIGHT), "stress_hard_MPa": s(P_HARD), "stress_panic_MPa": s(P_PANIC),
            "shift_hard_K": s(P_HARD) / C_CC, "shift_light_K": s(P_LIGHT) / C_CC,
            "reset_pressure_MPa": SIG_REORIENT * a / A_PAD,
            "reset_force_per_pin_N": SIG_REORIENT * np.pi * d ** 2 / 4,
            "panic_ok": s(P_PANIC) < SIG_LIMIT,
            "niti_len_1way_mm": STROKE_MAX / EPS_1WAY, "niti_len_2way_mm": STROKE_MAX / EPS_2WAY}


def main():
    rows = [study(n, d) for n, d in CONFIGS]
    area = np.linspace(80, 700, 200)
    res = {"inputs": {"pad_area_mm2": A_PAD, "clausius_clapeyron_MPa_per_K": C_CC,
                      "reorientation_stress_MPa": SIG_REORIENT, "stress_limit_MPa": SIG_LIMIT,
                      "pressures_MPa": {"light": P_LIGHT, "firm": P_FIRM, "hard": P_HARD, "panic": P_PANIC}},
           "configs": rows}
    json.dump(res, open(os.path.join(OUT, "pins.json"), "w"), indent=1)

    fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.4))
    ax[0].plot(area, P_HARD * A_PAD / area / C_CC, "tab:red", label="extra pin temperature needed in a 4 MPa stop [K]")
    ax[0].plot(area, P_LIGHT * A_PAD / area / C_CC, "tab:orange", label="... in a 1 MPa stop [K]")
    ax[0].set_xlabel("Total NiTi pin area [mm²]")
    ax[0].set_ylabel("Shift of the recovery temperature [K]")
    ax0 = ax[0].twinx()
    ax0.plot(area, SIG_REORIENT * area / A_PAD, "tab:blue", label="pad pressure that resets cold pins [MPa]")
    ax0.axhline(P_FIRM, color="tab:blue", ls=":", lw=0.8)
    ax0.set_ylabel("Reset pressure [MPa]", color="tab:blue")
    for r in rows:
        if r["pins"] == 25 and r["dia_mm"] == 3.0:
            ax[0].axvline(r["area_mm2"], color="k", ls="--", lw=0.8)
            ax[0].text(r["area_mm2"] + 5, 60, "design:\n25 x Ø3", fontsize=8)
    h0, l0 = ax[0].get_legend_handles_labels()
    h1, l1 = ax0.get_legend_handles_labels()
    ax[0].legend(h0 + h1, l0 + l1, fontsize=7.5, loc="upper right")
    ax[0].grid(alpha=0.3)
    ax[0].set_title("Hot hold wants big pins, cold reset wants small pins", fontsize=10)
    labs = [f"{r['pins']} x Ø{r['dia_mm']:g}" for r in rows]
    x = np.arange(len(rows))
    ax[1].bar(x - 0.2, [r["shift_hard_K"] for r in rows], 0.4, color="tab:red", label="shift at 4 MPa [K]")
    ax[1].bar(x + 0.2, [10 * r["reset_pressure_MPa"] for r in rows], 0.4, color="tab:blue",
              label="reset pressure x10 [MPa]")
    ax[1].set_xticks(x, labs, rotation=30, fontsize=8)
    ax[1].grid(alpha=0.3, axis="y")
    ax[1].legend(fontsize=7.5)
    ax[1].set_title("Pin layouts compared", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_Pins.png"), dpi=150)
    for r in rows:
        print(f"{r['pins']:3d} x {r['dia_mm']:.1f}  A {r['area_mm2']:6.0f}  hard {r['stress_hard_MPa']:5.0f} MPa "
              f"+{r['shift_hard_K']:4.1f} K  panic {r['stress_panic_MPa']:5.0f}  reset {r['reset_pressure_MPa']:.2f} MPa "
              f"{r['reset_force_per_pin_N']:.0f} N/pin")


if __name__ == "__main__":
    main()
