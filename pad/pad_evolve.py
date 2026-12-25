"""Self-compensating brake pad, step 11: a fixed taper in the carrier, added to the pins on springs.

The pad on springs (pad_springfix.py) still does little for the first two or three hard stops from cold, because
the pins have not warmed yet, but the disc already cones 0.03-0.06 mm. A fixed taper machined into the carrier
gives some tilt from the first stop. In light stops the springs float the pad, so the taper should not hurt there.
The pins then only need to add the rest of the tilt, so their stroke can shrink.

Grid: taper TAPERS x pin stroke STROKES_PIN, all on springs flat at 2 MPa after 0.15 mm, pins As 30 / Af 80 C.
Same states as pad_springfix.py. Writes pad/out/evolve.json.
"""
import json
import os

import numpy as np
from ansys.mapdl.core import launch_mapdl

import pad_contact as pc
from pad_duty import disc_profile
from pad_springfix import build_states

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
TAPERS = [float(t) for t in os.environ.get("TAPERS", "0,0.02,0.03,0.04").split(",")]
STROKES_PIN = [float(s) for s in os.environ.get("STROKES_PIN", "0.05,0.065,0.08").split(",")]
A_S, A_F = 30.0, 80.0
SPRING_D = float(os.environ.get("SPRING_D", "0.15"))  # spring travel to flat, mm
SPRING_P = float(os.environ.get("SPRING_P", "2"))   # 0: no disc springs
THERMAL = os.environ.get("THERMAL", "thermal.json")


def main():
    coning = json.load(open(os.path.join(OUT, "coning.json")))
    th = json.load(open(os.path.join(OUT, THERMAL)))
    states = build_states(th)
    designs = [(t, s) for t in TAPERS for s in STROKES_PIN]
    path = os.path.join(OUT, os.environ.get("EVOLVE_OUT", "evolve.json"))
    res = json.load(open(path)) if os.path.exists(path) else {"thermal": THERMAL, "designs": {}}
    os.makedirs(pc.RUN, exist_ok=True)
    m = launch_mapdl(nproc=2, run_location=pc.RUN, override=True, loglevel="ERROR")
    pc.SPRING_P, pc.SPRING_D = SPRING_P, SPRING_D
    pc.FIXED_TAPER = all(s == 0 for s in STROKES_PIN)   # no pins: a plain steel carrier with a ground taper
    try:
        for taper, s_pin in designs:
            key = f"taper {taper:.3f} + pins {s_pin:.3f}" + ("" if SPRING_P > 0 else ", no springs") + (f", springs {SPRING_P:g} MPa / {SPRING_D:g} mm" if SPRING_P > 0 and (SPRING_P, SPRING_D) != (2.0, 0.15) else "") + (f", mesh {pc.ESIZE:g} mm" if pc.ESIZE != 0.5 else "")
            if key in res["designs"] and len(res["designs"][key]["states"]) == len(states):
                continue
            rows = []
            for name, kind, td, tp, pm in states:
                r_p, s_p = disc_profile(coning, kind, td)
                pc.P_MEAN = pm * 1e6
                ph = min(max((tp - A_S) / (A_F - A_S), 0.0), 1.0)
                stroke = taper + s_pin * ph
                if stroke > 0:
                    r, p, ratio = pc.solve_case(m, r_p, s_p, stroke, 1.0, True)
                else:
                    r, p, ratio = pc.solve_case(m, r_p, s_p, 0.0, 0.0, True)
                met = pc.metrics(r, p)
                rows.append({"state": name, "p_mean_MPa": pm, "stroke_mm": stroke, "force_ratio": ratio,
                             "p_max_over_mean": met["p_max_over_mean"], "contact_fraction": met["contact_fraction"]})
            v = [x["p_max_over_mean"] for x in rows]
            res["designs"][key] = {"taper_mm": taper, "pin_stroke_mm": s_pin, "spring_p_MPa": SPRING_P, "spring_d_mm": SPRING_D, "esize_mm": pc.ESIZE, "worst": max(v),
                                   "mean": float(np.mean(v)), "states": rows}
            print(f"{key}: worst {max(v):.2f} mean {np.mean(v):.2f} | "
                  + " ".join(f"{x['p_max_over_mean']:.2f}" for x in rows), flush=True)
            json.dump(res, open(path, "w"), indent=1)
    finally:
        m.exit()


if __name__ == "__main__":
    main()
