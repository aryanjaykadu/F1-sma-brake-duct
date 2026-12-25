"""Self-compensating brake pad, step 2: contact pressure across the pad on a coned disc (MAPDL, 2D plane strain).

Section through the pad along the radius (x = r, 110-165 mm), pad pressed down onto the disc face (y = 0):
  friction material  y 0-10      E 1.5 GPa (typical pad compressibility), nu 0.25
  steel backing plate y 10-15.5
  shim layer         y 15.5-19   plain pad: steel; compensating pad: a tapered NiTi shim (3.5 mm thick at its
                                 thick edge, thinning to zero across the pad) - modelled as a full layer whose
                                 recovered thickness strain grows linearly across the radius
  piston             rigid and square to the disc: the top face (r 112-163) moves down as one, force-controlled
                     to a mean pad pressure of 4 MPa (a hard stop)
Disc face: rigid line shaped as the coned friction face from pad_coning.py (during a stop, surface 150/300/500 C).

The shim (one-way NiTi, As 90 / Af 120 C, recoverable compression 3 %) is squashed flat by ordinary cold brake
applications. When the backing plate warms past As it recovers thickness in proportion to its local height, so the
pad tilts by the shim's stroke S at its thick edge. Backing-plate temperature is taken as 20 + 0.35 (T_disc - 20).
Run for S from 0 (plain pad) upwards on both pads; writes pad/out/contact.json and Pad_Pressure.png.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from ansys.mapdl.core import launch_mapdl  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
RUN = os.path.join(OUT, "mapdl_contact")
MM = 1e-3
R0, R1 = 110.0, 165.0
Y_FM, Y_BP, Y_SH = 10.0, 15.5, 19.0
P_MEAN = 4.0e6
E_FM, E_ST = 1.5e9, 200e9
EA, EM = 75e9, 28e9
AS, AF = 90.0, 120.0
EPS_MAX = 0.03
STROKES = [float(s) for s in os.environ.get("STROKES", "0,0.03,0.05,0.07,0.09,0.11").split(",")]
DISC_T = (20.0, 150.0, 300.0, 500.0)
# Two-stage pin support (optional): each pin stack sits on a small disc spring that is soft until it goes flat at
# SPRING_P [MPa] of pad pressure after SPRING_D [mm] of travel, then nearly rigid. Light stops float the pad on the
# springs; hard stops flatten them and the pins set the tilt. Modelled as a 1 mm layer between the backing plate
# and the NiTi: a soft linear layer (the springs) plus a contact stop between the backing plate and the NiTi that
# closes after SPRING_D of compression (the springs flat). SPRING_P = 0: no springs.
SPRING_P = float(os.environ.get("SPRING_P", "0"))
SPRING_D = float(os.environ.get("SPRING_D", "0.15"))
T_SPRING = 1.0
ESIZE = float(os.environ.get("ESIZE", "0.5"))     # element size, mm (mesh convergence check)
FIXED_TAPER = False   # True: layer 3 is a solid steel carrier ground to a taper (stroke = taper), no NiTi


def shim_temp(t_disc):
    return 20.0 + 0.35 * (t_disc - 20.0)


def phase(t_disc, a_s=AS, a_f=AF):
    return min(max((shim_temp(t_disc) - a_s) / (a_f - a_s), 0.0), 1.0)


# MODE=designs: the three pads compared in the write-up (stroke at the thick edge, As, Af of the NiTi)
#   plain   no shim action
#   single  one alloy grade, As 90 / Af 120 C: full stroke from a disc surface of ~300 C; stroke set between the
#           300 C and 500 C optima from the stroke sweep (0.07 and 0.105 mm)
#   graded  functionally graded pins: the transformation temperature varies along each pin (As 30 at one end to
#           Af 190 C at the other), so the recovered stroke grows with temperature, as the coning does
DESIGNS = {"plain": (0.0, AS, AF), "single": (0.085, AS, AF), "graded": (0.105, 30.0, 190.0)}


def profile(coning, side, t_disc):
    """Disc face height under the pad, pad-local (pad above, pressing down), mean removed, and its linear slope."""
    if t_disc <= 20.0:
        r = np.linspace(R0, R1, 23)
        return r, np.zeros_like(r)
    c = coning["cases"][f"braking_{t_disc:.0f}"][side]
    r, uz = np.array(c["r_mm"]), np.array(c["uz_mm"])
    s = (uz - uz.mean()) * (1 if side == "outboard" else -1)     # inboard pad looks at the disc from -z
    keep = np.linspace(0, len(r) - 1, 23).astype(int)
    return r[keep], s[keep]


def solve_case(m, r_prof, s_prof, stroke, ph, thick_at_inner):
    m.clear()
    m.prep7()
    m.et(1, "PLANE183")
    m.keyopt(1, 3, 2)                               # plane strain
    m.et(2, "CONTA172")
    m.et(3, "TARGE169")
    m.r(2)
    y_ni = Y_BP + (T_SPRING if SPRING_P > 0 else 0.0)  # bottom of the NiTi layer
    mats = {1: (E_FM, 0.25, 0.0), 2: (E_ST, 0.29, 0.0), 3: (E_ST, 0.29, 0.0) if stroke == 0 else
            (E_ST if FIXED_TAPER else EM + ph * (EA - EM), 0.29 if FIXED_TAPER else 0.33, stroke / (Y_SH - y_ni))}
    for k, (e, nu, ay) in mats.items():
        m.mp("EX", k, e)
        m.mp("PRXY", k, nu)
        m.mp("ALPX", k, 0.0)
        m.mp("ALPY", k, ay)
        m.mp("ALPZ", k, 0.0)
        m.mp("REFT", k, 0.0)
    layers = [(0.0, Y_FM, 1), (Y_FM, Y_BP, 2), (y_ni, Y_SH, 3)]
    if SPRING_P > 0:
        eps1 = SPRING_D / T_SPRING                  # strain at which the springs go flat
        e_soft = SPRING_P * 1e6 / eps1
        m.mp("EX", 4, e_soft)
        m.mp("PRXY", 4, 0.0)                        # separate springs: no lateral coupling through Poisson
        for a in ("ALPX", "ALPY", "ALPZ"):
            m.mp(a, 4, 0.0)
        m.mp("REFT", 4, 0.0)
        layers.append((Y_BP, y_ni, 4))
    for y0, y1, _ in layers:
        m.rectng(R0 * MM, R1 * MM, y0 * MM, y1 * MM)
    m.aglue("ALL")
    m.esize(ESIZE * MM)
    for y0, y1, mat in layers:
        m.asel("S", "LOC", "Y", (y0 + 0.01) * MM, (y1 - 0.01) * MM)
        m.mat(mat)
        m.type(1)
        m.amesh("ALL")
    m.allsel()
    if SPRING_P > 0:
        # the stop: backing-plate top (contact) against the NiTi bottom (target), 1 mm apart, closing after
        # SPRING_D of spring compression (contact offset)
        m.et(4, "CONTA172")
        m.et(5, "TARGE169")
        m.r(3)
        m.rmodif(3, 6, 3.0 * MM)                     # pinball wider than the 1 mm gap
        m.rmodif(3, 10, (T_SPRING - SPRING_D) * MM)  # offset: the gap left is the spring travel
        for y, mat, et in ((Y_BP, 2, 4), (y_ni, 3, 5)):
            m.lsel("S", "LOC", "Y", y * MM)
            m.nsll("S", 1)
            m.esel("S", "MAT", "", mat)
            m.type(et)
            m.real(3)
            m.esurf()
            m.allsel()
    # contact on the friction face
    m.lsel("S", "LOC", "Y", 0.0)
    m.nsll("S", 1)
    m.type(2)
    m.real(2)
    m.esurf()
    m.allsel()
    # rigid coned disc face as the target, just touching the highest point of the pad face
    top = s_prof.max()
    base = 100
    for i, (r, s) in enumerate(zip(r_prof, s_prof)):
        m.k(base + i, (r - (0.5 if i == 0 else 0) + (0.5 if i == len(r_prof) - 1 else 0)) * MM,
            (s - top - 0.001) * MM)                 # 1 um below the pad face
    # right to left, so the target normal faces up towards the pad
    lines = [int(m.l(base + i + 1, base + i)) for i in range(len(r_prof) - 1)]
    m.lsel("NONE")
    for ln in lines:                                # line numbers fill gaps left by the glue, so select one by one
        m.lsel("A", "LINE", "", ln)
    m.type(3)
    m.real(2)
    m.esize(ESIZE * MM)
    m.lmesh("ALL")
    m.allsel()
    m.esel("S", "TYPE", "", 3)
    m.nsle("S")
    m.d("ALL", "ALL", 0)
    m.allsel()
    # shim recovery: temperature stands in for recovered strain, growing linearly to the thick edge
    m.esel("S", "MAT", "", 3)
    m.nsle("S")
    ids, xyz = m.mesh.nnum, m.mesh.nodes
    m.allsel()
    m.bf("ALL", "TEMP", 0.0)
    if stroke > 0 and ph > 0:
        with m.non_interactive:
            for nid, (x, _y, *_z) in zip(ids, xyz):
                f = (R1 - x / MM) / (R1 - R0) if thick_at_inner else (x / MM - R0) / (R1 - R0)
                m.bf(int(nid), "TEMP", round(ph * min(max(f, 0.0), 1.0), 5))
    m.finish()

    def run(d):
        m.slashsolu()
        m.antype("STATIC")
        m.nlgeom("OFF")
        m.nsubst(5, 20, 2)
        m.ddele("ALL", "UY") if False else None
        m.nsel("S", "LOC", "Y", Y_SH * MM)
        m.nsel("R", "LOC", "X", 112 * MM, 163 * MM)
        m.d("ALL", "UY", -d)
        m.d("ALL", "UX", 0.0)
        m.allsel()
        m.solve()
        m.finish()
        m.post1()
        m.set("LAST")
        m.nsel("S", "LOC", "Y", Y_SH * MM)
        m.nsel("R", "LOC", "X", 112 * MM, 163 * MM)
        m.fsum()
        fy = abs(m.get_value("FSUM", 0, "ITEM", "FY"))
        m.allsel()
        if os.environ.get("CONTACT_DEBUG"):
            print(f"    d {d * 1e6:8.2f} um  force {fy:10.1f}", flush=True)
        return fy

    target = P_MEAN * (R1 - R0) * MM                # per metre of pad length
    # start below the pins' own push: recovered pins already press the pad into the disc, so the piston may
    # have to back off (negative d) to reach the target force
    d0 = 20e-6 - stroke * ph * MM                  # stroke is in mm, d in m
    # Bracketed search (Illinois false position). Force rises monotonically with piston travel, but with a kink
    # where the disc springs go flat, so plain secant steps can overshoot into no contact. Keep one point below
    # and one above the target and never leave that bracket.
    tol = 0.005 * target
    pts = []

    def ev(d):
        f = run(d)
        pts.append((d, f))
        return f

    f = ev(d0)
    lo = hi = None
    step = 60e-6
    if f < target:
        lo, d = (d0, f), d0
        while len(pts) < 14:
            d += step
            f = ev(d)
            if f >= target:
                hi = (d, f)
                break
            lo = (d, f)
            step *= 1.5
    else:
        hi, d = (d0, f), d0
        while len(pts) < 14:
            d -= step
            f = ev(d)
            if f <= target:
                lo = (d, f)
                break
            hi = (d, f)
            step *= 1.5
    width = abs(hi[0] - lo[0]) if lo and hi else 0.0
    while lo and hi and len(pts) < 30 and abs(f - target) >= tol:
        (da, fa), (db, fb) = lo, hi
        (d1_, f1_), (d2_, f2_) = pts[-2], pts[-1]
        d = d2_ + (target - f2_) * (d2_ - d1_) / (f2_ - f1_) if f2_ != f1_ else 0.5 * (da + db)
        if not (min(da, db) < d < max(da, db)):
            d = da + (target - fa) * (db - da) / (fb - fa)   # false position inside the bracket
        if abs(hi[0] - lo[0]) > 0.5 * width:
            d = 0.5 * (da + db)                              # bracket not halving: bisect
        width = abs(hi[0] - lo[0])
        f = ev(d)
        if f < target:
            lo = (d, f)
        else:
            hi = (d, f)
    d_best, f_best = min(pts, key=lambda q: abs(q[1] - target))
    if d_best != pts[-1][0]:
        f_best = run(d_best)                      # leave the best solve in the database for the pressures
    f1 = f_best
    # contact pressure along the face
    m.esel("S", "TYPE", "", 2)
    m.etable("PR", "CONT", "PRES")
    m.etable("CX", "CENT", "X")
    pr = np.array(m.get_array("ELEM", 0, "ETAB", "PR"))
    cx = np.array(m.get_array("ELEM", 0, "ETAB", "CX"))
    sel = np.array(m.get_array("ELEM", 0, "ESEL")) > 0
    pr, cx = pr[sel], cx[sel] / MM
    o = np.argsort(cx)
    m.allsel()
    m.finish()
    return cx[o], pr[o] / 1e6, f1 / target


def metrics(r, p):
    pm = np.trapezoid(p, r) / (R1 - R0)
    rc = np.trapezoid(p * r, r) / np.trapezoid(p, r)
    w = p * r                                         # Archard: wear rate ~ pressure x sliding speed (~ r)
    n = max(1, len(r) // 10)
    return {"p_max_over_mean": float(p.max() / pm), "centroid_offset_mm": float(rc - 0.5 * (R0 + R1)),
            "contact_fraction": float(np.mean(p > 0.02 * pm)),
            "wear_taper": float((w[-n:].mean() - w[:n].mean()) / w.mean())}


def main():
    os.makedirs(RUN, exist_ok=True)
    coning = json.load(open(os.path.join(OUT, "coning.json")))
    m = launch_mapdl(nproc=2, run_location=RUN, override=True, loglevel="ERROR")
    res = {"inputs": {"p_mean_MPa": P_MEAN / 1e6, "E_friction_GPa": E_FM / 1e9, "As_Af_C": [AS, AF],
                      "shim_max_thickness_mm": Y_SH - Y_BP, "recoverable_strain": EPS_MAX,
                      "backing_plate_temp": "20 + 0.35 (T_disc - 20)"}, "cases": {}}
    designs = os.environ.get("MODE") == "designs"
    res["designs"] = {k: {"stroke_mm": v[0], "As": v[1], "Af": v[2]} for k, v in DESIGNS.items()} if designs else {}
    out_name = "contact_designs.json" if designs else "contact.json"
    runs = ([(k, *v) for k, v in DESIGNS.items()] if designs else
            [(f"S{s:.2f}", s, AS, AF) for s in STROKES if s <= EPS_MAX * (Y_SH - Y_BP) + 1e-9])
    try:
        for side in ("outboard", "inboard"):
            for t in DISC_T:
                r_p, s_p = profile(coning, side, t)
                slope = np.polyfit(r_p, s_p, 1)[0] if t > 20 else (1.0 if side == "outboard" else -1.0)
                thick_inner = slope > 0             # disc face low at the inner edge -> shim thick at the inner edge
                for tag, stroke, a_s, a_f in runs:
                    if designs and side == "inboard":
                        # the inboard face cones less: its pins are shorter in the ratio of the two faces' tilt
                        c5 = coning["cases"]["braking_500"]
                        stroke = stroke * c5["inboard"]["tilt_mm_over_pad"] / c5["outboard"]["tilt_mm_over_pad"]
                    ph = phase(t, a_s, a_f)
                    r, p, ratio = solve_case(m, r_p, s_p, stroke, ph, thick_inner)
                    key = f"{side}_{t:.0f}_{tag}"
                    res["cases"][key] = {"side": side, "disc_T": t, "stroke_mm": stroke, "phase": ph,
                                         "design": tag,
                                         "force_ratio": ratio, "shim_thick_edge": "inner" if thick_inner else "outer",
                                         "r_mm": r.tolist(), "p_MPa": p.tolist(), **metrics(r, p)}
                    c = res["cases"][key]
                    print(key, "pmax/pm", round(c["p_max_over_mean"], 2), "offset", round(c["centroid_offset_mm"], 2),
                          "contact", round(c["contact_fraction"], 2), "wear", round(c["wear_taper"], 2),
                          "F", round(ratio, 3), flush=True)
                json.dump(res, open(os.path.join(OUT, out_name), "w"), indent=1)
    finally:
        m.exit()


if __name__ == "__main__":
    main()
