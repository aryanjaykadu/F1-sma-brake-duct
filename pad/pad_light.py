"""Self-compensating brake pad, step 9: what an overcorrected pad does in a light stop.

After a hot run the disc has soaked flat-ish (soak field) while the pins are still hot, so the pad is tilted more
than the disc. That happens in the light stops that follow, not in hard ones. This runs the ANSYS contact model
(pad_contact.py) at 1 MPa mean pad pressure on the soaked disc at 200 and 330 C, for a range of pin strokes, and
at 4 MPa for comparison. Writes pad/out/light.json.
"""
import json
import os

import numpy as np
from ansys.mapdl.core import launch_mapdl

import pad_contact as pc
import pad_duty as pdu

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
STROKES = (0.0, 0.01, 0.02, 0.03, 0.045, 0.06, 0.08)
DISC_T = (200.0, 330.0)


def main():
    coning = json.load(open(os.path.join(OUT, "coning.json")))
    os.makedirs(pc.RUN, exist_ok=True)
    m = launch_mapdl(nproc=2, run_location=pc.RUN, override=True, loglevel="ERROR")
    res = {"disc": "soak field", "cases": []}
    try:
        for t_disc in DISC_T:
            r_p, s_p = pdu.disc_profile(coning, "soak", t_disc)
            tilt = float(np.polyfit(r_p, s_p, 1)[0] * 55.0)
            for p_mean in (1.0e6, 4.0e6):
                pc.P_MEAN = p_mean
                for st in STROKES:
                    r, p, ratio = pc.solve_case(m, r_p, s_p, st, 1.0, True)
                    met = pc.metrics(r, p)
                    res["cases"].append({"disc_C": t_disc, "disc_tilt_mm": tilt, "force_ratio": ratio,
                                         "p_mean_MPa": p_mean / 1e6, "stroke_mm": st, "mismatch_mm": tilt - st,
                                         "p_peak_MPa": float(p.max()), **met})
                    print(t_disc, p_mean / 1e6, st, round(tilt - st, 3), round(met["p_max_over_mean"], 2),
                          round(met["contact_fraction"], 2), round(met["wear_taper"], 2), round(ratio, 3),
                          flush=True)
                    json.dump(res, open(os.path.join(OUT, "light.json"), "w"), indent=1)
    finally:
        m.exit()


if __name__ == "__main__":
    main()
