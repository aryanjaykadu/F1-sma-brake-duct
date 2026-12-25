"""Self-compensating brake pad, step 12: one-at-a-time sensitivity of the chosen design.

The chosen design (pad_evolve.py, key "taper 0.000 + pins 0.050, springs 8 MPa / 0.3 mm"): disc springs flat at
8 MPa after 0.3 mm, a flat carrier, SMA pins with 0.05 mm stroke, As 30 / Af 80 C. Over the 18 states of
pad_springfix.build_states its worst peak / mean pad pressure is 1.27.

Each case below moves one input from its nominal value and reruns the same 18 states; everything else stays nominal.
The perturbations are the model's least certain inputs and the build's tolerances:
  ref              nominal, must reproduce worst 1.27 from evolve2.json (checks that nothing else has drifted)
  E_FM x0.5 / x2   friction-material modulus, 0.75 / 3 GPa (pad compressibility varies widely between compounds
                   and with temperature and wear; nominal 1.5 GPa)
  taper -0.005 / +0.005 carrier taper at the inner edge, the +-0.005 mm grinding tolerance on a flat carrier
  spring 6 / 10         disc-spring flat pressure, MPa (+-25 % spring stack tolerance on 8 MPa)
  pins 0.035 / 0.065    SMA pin stroke, mm (NiTi length and training scatter on 0.05 mm)
  SMA +10 K / -10 K     As and Af both shifted (alloy batch / heat-treatment scatter on As 30 / Af 80 C)
  coning x0.7 / x1.3    disc face profile from disc_profile scaled (uncertainty of the thermal and coning models)
Per case: worst and mean peak / mean over the 18 states, and the first hard stop from cold ("stop 1").

One MAPDL session for all cases. Results are saved after every case to pad/out/sensitivity.json (env SENS_OUT); a
case already complete there is skipped, so the run can be stopped and resumed. Env CASES (comma-separated keys, see
CASES below) runs a batch, e.g. CASES=ref,E_FM x0.5,E_FM x2. Module globals of pad_contact are restored after
every case. ~14 min per case at ESIZE 0.5 (13 cases ~3 h). Plot: pad_sensitivity_plot.py.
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
THERMAL = os.environ.get("THERMAL", "thermal.json")
REF_KEY = os.environ.get("SENS_REF_KEY", "taper 0.000 + pins 0.050, springs 8 MPa / 0.3 mm")  # nominal design in evolve2.json
# nominal design
NOM = {"taper": 0.0, "s_pin": 0.05, "A_S": 30.0, "A_F": 80.0, "spring_p": 8.0, "spring_d": 0.3,
       "e_fm": pc.E_FM, "coning": 1.0}
# env SENS_NOMINAL="taper,s_pin,spring_p,spring_d" sets another nominal design (e.g. a rival without pins)
if os.environ.get("SENS_NOMINAL"):
    _t, _s, _p, _d = (float(x) for x in os.environ["SENS_NOMINAL"].split(","))
    NOM.update(taper=_t, s_pin=_s, spring_p=_p, spring_d=_d)
# key: (parameter group, perturbed value as shown, overrides of NOM)
CASES = {
    "ref": ("nominal", "nominal", {}),
    "E_FM x0.5": ("friction-material modulus", "x0.5", {"e_fm": 0.5 * NOM["e_fm"]}),
    "E_FM x2": ("friction-material modulus", "x2", {"e_fm": 2.0 * NOM["e_fm"]}),
    "taper -0.005": ("carrier taper (+-0.005 mm)", "-0.005 mm", {"taper": NOM["taper"] - 0.005}),
    "taper 0.005": ("carrier taper (+-0.005 mm)", "+0.005 mm", {"taper": NOM["taper"] + 0.005}),
    "spring 6": ("spring flat pressure", "-25 %", {"spring_p": 0.75 * NOM["spring_p"]}),
    "spring 10": ("spring flat pressure", "+25 %", {"spring_p": 1.25 * NOM["spring_p"]}),
    "pins 0.035": ("SMA pin stroke", "0.035 mm", {"s_pin": 0.035}),
    "pins 0.065": ("SMA pin stroke", "0.065 mm", {"s_pin": 0.065}),
    "SMA +10 K": ("SMA As / Af", "+10 K", {"A_S": NOM["A_S"] + 10.0, "A_F": NOM["A_F"] + 10.0}),
    "SMA -10 K": ("SMA As / Af", "-10 K", {"A_S": NOM["A_S"] - 10.0, "A_F": NOM["A_F"] - 10.0}),
    "coning x0.7": ("disc coning", "x0.7", {"coning": 0.7}),
    "coning x1.3": ("disc coning", "x1.3", {"coning": 1.3}),
    "coning x0.4": ("disc coning", "x0.4 (hinged hat)", {"coning": 0.4}),
}
SEL = [c.strip() for c in os.environ.get("CASES", ",".join(CASES)).split(",") if c.strip()]
GLOBALS = ("E_FM", "SPRING_P", "SPRING_D", "FIXED_TAPER", "P_MEAN", "ESIZE")


def run_case(m, coning, states, prm):
    pc.E_FM = prm["e_fm"]
    pc.SPRING_P, pc.SPRING_D = prm["spring_p"], prm["spring_d"]
    pc.FIXED_TAPER = prm["s_pin"] == 0   # as pad_evolve.py: no pins -> steel carrier with a ground taper
    rows = []
    for name, kind, td, tp, pm in states:
        r_p, s_p = disc_profile(coning, kind, td)
        s_p = s_p * prm["coning"]
        pc.P_MEAN = pm * 1e6
        ph = min(max((tp - prm["A_S"]) / (prm["A_F"] - prm["A_S"]), 0.0), 1.0)
        stroke = prm["taper"] + prm["s_pin"] * ph
        if stroke != 0:
            r, p, ratio = pc.solve_case(m, r_p, s_p, stroke, 1.0, True)
        else:
            r, p, ratio = pc.solve_case(m, r_p, s_p, 0.0, 0.0, True)
        met = pc.metrics(r, p)
        rows.append({"state": name, "p_mean_MPa": pm, "disc_C": td, "pins_C": tp, "phase": ph, "stroke_mm": stroke,
                     "force_ratio": ratio, "p_peak_MPa": float(p.max()), "p_max_over_mean": met["p_max_over_mean"],
                     "contact_fraction": met["contact_fraction"]})
    return rows


def main():
    bad = [c for c in SEL if c not in CASES]
    if bad:
        raise SystemExit(f"unknown CASES {bad}; valid: {list(CASES)}")
    coning = json.load(open(os.path.join(OUT, "coning.json")))
    th = json.load(open(os.path.join(OUT, THERMAL)))
    states = build_states(th)
    path = os.path.join(OUT, os.environ.get("SENS_OUT", "sensitivity.json"))
    res = json.load(open(path)) if os.path.exists(path) else {
        "thermal": THERMAL, "design": REF_KEY, "nominal": NOM, "esize_mm": pc.ESIZE, "cases": {}}
    evo = os.path.join(OUT, "evolve2.json")
    ref_worst = json.load(open(evo))["designs"].get(REF_KEY, {}).get("worst") if os.path.exists(evo) else None
    todo = [c for c in SEL if not (c in res["cases"] and len(res["cases"][c]["states"]) == len(states))]
    print(f"{len(todo)} case(s) to run: {todo}", flush=True)
    if not todo:
        return
    os.makedirs(pc.RUN, exist_ok=True)
    m = launch_mapdl(nproc=2, run_location=pc.RUN, override=True, loglevel="ERROR")
    saved = {g: getattr(pc, g) for g in GLOBALS}
    try:
        for key in todo:
            group, label, over = CASES[key]
            prm = {**NOM, **over}
            try:
                rows = run_case(m, coning, states, prm)
            finally:
                for g, v in saved.items():
                    setattr(pc, g, v)
            v = [x["p_max_over_mean"] for x in rows]
            s1 = next(x for x in rows if x["state"] == "stop 1")
            res["cases"][key] = {"group": group, "label": label, "params": prm, "esize_mm": pc.ESIZE,
                                 "worst": max(v), "worst_state": rows[int(np.argmax(v))]["state"],
                                 "mean": float(np.mean(v)), "stop1": s1["p_max_over_mean"], "states": rows}
            chk = f" (evolve2.json {ref_worst:.2f})" if key == "ref" and ref_worst is not None else ""
            print(f"{key}: worst {max(v):.2f}{chk} mean {np.mean(v):.2f} stop1 {s1['p_max_over_mean']:.2f} | "
                  + " ".join(f"{x['p_max_over_mean']:.2f}" for x in rows), flush=True)
            json.dump(res, open(path, "w"), indent=1)
    finally:
        m.exit()


if __name__ == "__main__":
    main()
