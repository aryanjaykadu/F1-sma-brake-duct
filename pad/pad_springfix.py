"""Self-compensating brake pad, step 10: the fix for the overcorrection - pins on two-stage springs.

The pins follow the pad's slow average temperature, but the disc's coning depends on how hard it is being braked:
at the same surface temperature it tilts about twice as much at the peak of a hard stop as when soaked. No
temperature-driven pin can match both, so after a hot run the pins overcorrect. That only hurts in light stops,
where the pad is barely compressed and cannot absorb a mismatch (pad_light.py).

The fix uses brake pressure as the second signal. Each pin stack sits on a small disc spring that is soft until
it goes flat at SPRING_P of pad pressure (SPRING_D of travel):
  light stop  the springs are soft: the pad floats on them and follows the disc, whatever the pins do
  hard stop   the springs are flat (solid): the pins set the tilt, as before

States on the outboard pad, at realistic pressures (pin temperatures from pad_thermal.py, standard pad):
  cold stop        disc and pad at ambient, 1 MPa
  stop 1-10        peak of each hard stop, 4 MPa (braking field)
  light N s        a 1 MPa stop N s after the last hard stop (soak field), every 60 s
  medium N s       a 2 MPa stop, where the springs are just going flat
Writes pad/out/springfix.json and pad/Pad_SpringFix.png.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from ansys.mapdl.core import launch_mapdl  # noqa: E402

import pad_contact as pc  # noqa: E402
from pad_duty import disc_profile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
# name: stroke [mm], As, Af [C], spring flat pressure [MPa] (0 = none), spring travel [mm]
PADS = {
    "plain": (0.0, 30.0, 80.0, 0.0, 0.15),
    "plain + springs": (0.0, 30.0, 80.0, 2.0, 0.15),
    "SMA pins": (0.08, 30.0, 80.0, 0.0, 0.15),
    "SMA pins + springs 0.15 mm": (0.08, 30.0, 80.0, 2.0, 0.15),
    "SMA pins + springs 0.08 mm": (0.08, 30.0, 80.0, 2.0, 0.08),
}
THERMAL = os.environ.get("THERMAL", "thermal.json")


def build_states(th):
    h = th["history"]
    tt, td, tp = np.array(h["time_s"]), np.array(h["disc_face"]), np.array(h["pins_mid"])
    sts = [("cold stop", "soak", 20.0, float(tp[0]), 1.0)]
    sts += [(f"stop {s['stop']}", "braking", s["disc_face_peak_C"], s["pins_at_peak_C"], 4.0) for s in th["stops"]]
    t_last = th["stops"][-1]["time_s"]
    for dt in (60, 120, 180, 240, 300):
        j = int(np.argmin(abs(tt - t_last - dt)))
        sts.append((f"light {dt} s", "soak", float(td[j]), float(tp[j]), 1.0))
    for dt in (120, 240):
        j = int(np.argmin(abs(tt - t_last - dt)))
        sts.append((f"medium {dt} s", "soak", float(td[j]), float(tp[j]), 2.0))
    return sts


def main():
    coning = json.load(open(os.path.join(OUT, "coning.json")))
    th = json.load(open(os.path.join(OUT, THERMAL)))
    states = build_states(th)
    os.makedirs(pc.RUN, exist_ok=True)
    m = launch_mapdl(nproc=2, run_location=pc.RUN, override=True, loglevel="ERROR")
    res = {"thermal": THERMAL,
           "pads": {k: {"stroke_mm": v[0], "As": v[1], "Af": v[2], "spring_flat_MPa": v[3], "spring_travel_mm": v[4]}
                    for k, v in PADS.items()}, "states": []}
    try:
        for name, kind, td, tp, pm in states:
            r_p, s_p = disc_profile(coning, kind, td)
            row = {"state": name, "field": kind, "disc_C": td, "pins_C": tp, "p_mean_MPa": pm,
                   "disc_tilt_mm": float(np.polyfit(r_p, s_p, 1)[0] * (pc.R1 - pc.R0))}
            pc.P_MEAN = pm * 1e6
            for pad, (stroke, a_s, a_f, sp, sd) in PADS.items():
                pc.SPRING_P, pc.SPRING_D = sp, sd
                ph = min(max((tp - a_s) / (a_f - a_s), 0.0), 1.0) if stroke > 0 else 0.0
                r, p, ratio = pc.solve_case(m, r_p, s_p, stroke, ph, True)
                met = pc.metrics(r, p)
                row[pad] = {"stroke_mm": stroke * ph, "force_ratio": ratio, "p_peak_MPa": float(p.max()),
                            "p_max_over_mean": met["p_max_over_mean"], "contact_fraction": met["contact_fraction"],
                            "wear_taper": met["wear_taper"]}
            res["states"].append(row)
            print(name, f"{pm:.0f} MPa", round(td), round(tp),
                  {k: round(row[k]["p_max_over_mean"], 2) for k in PADS}, flush=True)
            json.dump(res, open(os.path.join(OUT, "springfix.json"), "w"), indent=1)
    finally:
        m.exit()
    figure(res)


def figure(res):
    fig, ax = plt.subplots(figsize=(13, 4.8))
    labs = [f"{s['state']}\n{s['p_mean_MPa']:.0f} MPa" for s in res["states"]]
    x = np.arange(len(labs))
    style = {"plain": ("tab:red", "o-"), "plain + springs": ("salmon", "o:"), "SMA pins": ("tab:purple", "s-"),
             "SMA pins + springs 0.15 mm": ("tab:green", "D-"), "SMA pins + springs 0.08 mm": ("yellowgreen", "D--")}
    for pad in res["pads"]:
        c, ls = style.get(pad, ("k", "o-"))
        vals = [s[pad]["p_max_over_mean"] for s in res["states"]]
        ax.plot(x, vals, ls, color=c, ms=4, label=f"{pad} (worst {max(vals):.2f})")
    ax.set_xticks(x, labs, fontsize=7)
    ax.set_ylabel("Peak / mean contact pressure (outboard pad)")
    ax.axhline(1.0, color="k", lw=0.7)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_title("Cold stop, 10 hard stops, then light and medium stops while the disc cools (ANSYS contact model)",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_SpringFix.png"), dpi=150)


if __name__ == "__main__":
    main()
