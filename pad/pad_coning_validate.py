"""Verification & validation runs for pad_coning.py (MAPDL, axisymmetric PLANE183).  See paper/coning_validation.md.

  V1  exact thermoelastic solution: free annulus (r 110-165, z 0-28, solid iron) with a temperature linear through
      the thickness.  Linear-in-z temperature in a free body is stress-free, so the exact displacement is
          u_r = alpha r (T(z) - T_ref),   u_z = alpha g r^2 / 2 + alpha (Tm zeta - g zeta^2 / 2) + const,
      zeta = z - 14, T = T_ref + Tm - g zeta.  PLANE183 (quadratic) must reproduce it to round-off.
  V2  Timoshenko semi-infinite cylinder (Theory of Plates and Shells, 2nd ed., sec. 15.114-115): the hat wall alone
      (a = 101, t = 6 mm, L = 250 mm, beta L = 13) with a radial edge load Q0 per unit circumference:
          w(x) = Q0 / (2 beta^3 D) e^{-beta x} cos(beta x),   w'(0) = -Q0 / (2 beta^2 D).
      Checks that a 6 mm wall meshed at ESIZE resolves the hat-bending boundary layer.
  V3  disc vs the semi-analytical shell/plate/ring model (coning_analytic.py) for both joints:
          hinge = geometry exactly as pad_coning.py builds it (hat wall z 28-66 touches the neck at ONE node),
          rigid = intended geometry (hat wall z 19-66, welded to the neck along r = 104).
  V4  mesh convergence of the coning tilt for both joints (ESIZE list), Richardson extrapolation.

Environment variables (all optional):
  VALIDATE_CASES   comma list of v1,v2,v3,v4            default "v1,v2,v3,v4"
  VALIDATE_ESIZES  comma list of element sizes [mm] (V4) default "2,1,0.5"
  VALIDATE_TEMPS   comma list of ring temperatures (V3)  default "500"
  VALIDATE_NPROC   MAPDL cores                           default 2
Writes pad/out/coning_validate.json.  Needs the MAPDL licence; runs ~5-15 min.
"""
import json
import os

import numpy as np
from ansys.mapdl.core import launch_mapdl

import coning_analytic
import pad_coning as pc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
RUN = os.path.join(OUT, "mapdl_coning_validate")
MM = pc.MM
CASES = [c.strip().lower() for c in os.environ.get("VALIDATE_CASES", "v1,v2,v3,v4").split(",") if c.strip()]
ESIZES = [float(s) for s in os.environ.get("VALIDATE_ESIZES", "2,1,0.5").split(",")]
TEMPS = [float(s) for s in os.environ.get("VALIDATE_TEMPS", "500").split(",")]
NPROC = int(os.environ.get("VALIDATE_NPROC", "2"))

# hat wall rectangle per joint (r0, r1, z0, z1); everything else identical to pad_coning.build
HAT = {"hinge": (98, 104, 28, 66), "rigid": (98, 104, 19, 66)}


# ------------------------------------------------------------------ helpers
def materials(m):
    m.et(1, "PLANE183")
    m.keyopt(1, 3, 1)                         # axisymmetric
    for mat, e in ((1, pc.E_FE), (2, pc.VANE_FRAC * pc.E_FE)):
        m.mp("EX", mat, e)
        m.mp("PRXY", mat, pc.NU_FE)
        m.mp("ALPX", mat, pc.A_FE)
        m.mp("REFT", mat, pc.T_REF)


def mesh_rects(m, rects, esize):
    for r0, r1, z0, z1, _ in rects:
        m.rectng(r0 * MM, r1 * MM, z0 * MM, z1 * MM)
    if len(rects) > 1:
        m.aglue("ALL")
    m.esize(esize * MM)
    for r0, r1, z0, z1, mat in rects:
        m.asel("S", "LOC", "X", (r0 + 0.01) * MM, (r1 - 0.01) * MM)
        m.asel("R", "LOC", "Y", (z0 + 0.01) * MM, (z1 - 0.01) * MM)
        m.mat(mat)
        m.amesh("ALL")
    m.allsel()


def fresh(m):
    m.finish()
    m.clear()
    m.prep7()
    materials(m)


def solve_static(m):
    m.slashsolu()
    m.antype("STATIC")
    m.solve()
    m.finish()
    m.post1()
    m.set("LAST")


def node_at(m, r_mm, z_mm):
    return int(m.queries.node(r_mm * MM, z_mm * MM, 0))


def u(m, nid, comp):
    return m.get_value("NODE", nid, "U", comp) / MM


def fit(r, uz):
    slope, icpt = np.polyfit(r, uz, 1)
    return dict(tilt_mm=float(slope * (pc.R_OUT - pc.R_IN)), coning_deg=float(np.degrees(np.arctan(slope))),
                bow_mm=float(np.max(np.abs(uz - (slope * r + icpt)))))


# ------------------------------------------------------------------ V1
def v1(m, esize=1.0, tm=300.0, dt=100.0):
    fresh(m)
    mesh_rects(m, [(pc.R_IN, pc.R_OUT, 0, 28, 1)], esize)
    g = dt / 28.0
    m.nsel("S", "LOC", "X", pc.R_IN * MM)
    m.nsel("R", "LOC", "Y", 14 * MM)
    m.d("ALL", "UY", 0)
    m.allsel()
    ids, xyz = m.mesh.nnum, m.mesh.nodes
    with m.non_interactive:
        for nid, (r, z, *_r) in zip(ids, xyz):
            m.bf(int(nid), "TEMP", pc.T_REF + tm - g * (z / MM - 14.0))
    solve_static(m)
    a = pc.A_FE
    res = {}
    n_ref = node_at(m, pc.R_IN, 14.0)
    uz_ref = u(m, n_ref, "Y")
    for side, z in (("inboard", 0.0), ("outboard", 28.0)):
        r, uz = pc.face(m, z)
        zeta = z - 14.0
        exact = a * g * r ** 2 / 2 + a * (tm * zeta - g * zeta ** 2 / 2) - a * g * pc.R_IN ** 2 / 2   # u_z(ref) = 0
        fe, ex = fit(r, uz - uz_ref), fit(r, exact)
        res[side] = dict(fe=fe, exact=ex, max_abs_err_mm=float(np.max(np.abs((uz - uz_ref) - exact))),
                         tilt_rel_err=float(fe["tilt_mm"] / ex["tilt_mm"] - 1))
    n_out = node_at(m, pc.R_OUT, 0.0)
    res["ur_outer_inboard"] = dict(fe=u(m, n_out, "X"), exact=a * pc.R_OUT * (tm + g * 14.0))
    return res


# ------------------------------------------------------------------ V2
def v2(m, esize=1.0, q0=50.0, length=250.0):
    a_mid, t = 101.0, 6.0
    fresh(m)
    mesh_rects(m, [(a_mid - t / 2, a_mid + t / 2, 0, length, 1)], esize)
    m.nsel("S", "LOC", "Y", length * MM)
    m.nsel("R", "LOC", "X", a_mid * MM)
    m.d("ALL", "UY", 0)
    m.allsel()
    # radial edge load Q0 [N/mm of circumference] as consistent nodal forces over the z = 0 end face
    m.nsel("S", "LOC", "Y", 0.0)
    ids = m.mesh.nnum
    rr = m.mesh.nodes[:, 0] / MM
    o = np.argsort(rr)
    ids, rr = ids[o], rr[o]
    w = np.array([4.0 if k % 2 else 1.0 for k in range(len(rr))])     # quadratic edge: corner 1, mid-side 4
    w[1:-1:2] = 4.0
    w[2:-1:2] = 2.0                                                 # shared corners count twice
    w = w * rr
    f_total = q0 * 2 * np.pi * a_mid * 1.0                          # axisymmetric: forces are per 360 deg [N]
    m.allsel()
    m.bf("ALL", "TEMP", pc.T_REF)                                   # isothermal at REFT: no free contraction
    for nid, wi in zip(ids, w / w.sum()):
        m.f(int(nid), "FX", float(f_total * wi))
    solve_static(m)
    e, nu = pc.E_FE / 1e6, pc.NU_FE                                 # N/mm^2
    d = e * t ** 3 / (12 * (1 - nu ** 2))
    beta = (3 * (1 - nu ** 2) / (a_mid ** 2 * t ** 2)) ** 0.25
    xs = np.arange(0.0, 60.0 + 1e-9, 2.0)
    w_fe = np.array([u(m, node_at(m, a_mid, x), "X") for x in xs])
    w_ex = q0 / (2 * beta ** 3 * d) * np.exp(-beta * xs) * np.cos(beta * xs)
    n0 = node_at(m, a_mid, 0.0)
    n1 = node_at(m, a_mid, 2.0)
    slope_fe = (u(m, n1, "X") - u(m, n0, "X")) / 2.0
    return dict(beta_per_mm=beta, w0_fe=float(w_fe[0]), w0_exact=float(w_ex[0]),
                w0_rel_err=float(w_fe[0] / w_ex[0] - 1), slope0_fe_fd=float(slope_fe),
                slope0_exact=float(-q0 / (2 * beta ** 2 * d)),
                x_mm=xs.tolist(), w_fe=w_fe.tolist(), w_exact=w_ex.tolist(),
                rms_err_over_w0=float(np.sqrt(np.mean((w_fe - w_ex) ** 2)) / abs(w_ex[0])))


# ------------------------------------------------------------------ V3 / V4: the disc
def disc(m, joint, esize):
    fresh(m)
    rects = [(pc.R_IN, pc.R_OUT, 0, 9, 1), (pc.R_IN, pc.R_OUT, 9, 19, 2), (pc.R_IN, pc.R_OUT, 19, 28, 1),
             (104, pc.R_IN, 19, 28, 1), (*HAT[joint], 1), (35, 104, 66, 73, 1)]
    mesh_rects(m, rects, esize)
    m.nsel("S", "LOC", "Y", 73 * MM)
    m.nsel("R", "LOC", "X", 45 * MM, 70 * MM)
    m.d("ALL", "UY", 0)
    m.allsel()


def disc_case(m, kind, t):
    m.prep7()
    m.bfdele("ALL", "TEMP")
    pc.temperature(m, t, kind)
    solve_static(m)
    case = {}
    for side, z in (("inboard", 0.0), ("outboard", 28.0)):
        r, uz = pc.face(m, z)
        case[side] = fit(r, uz)
    # hat top rotation (theta = d u_z / d r across the wall at z = 28) vs ring rotation
    case["hat_top_rot_rad"] = (u(m, node_at(m, 104, 28), "Y") - u(m, node_at(m, 98, 28), "Y")) / 6.0
    case["hat_top_w_mm"] = u(m, node_at(m, 104, 28), "X")
    case["mean_tilt_mm"] = 0.5 * (case["inboard"]["tilt_mm"] + case["outboard"]["tilt_mm"])
    m.finish()
    return case


def main():
    os.makedirs(RUN, exist_ok=True)
    res = {"cases": CASES}
    m = launch_mapdl(nproc=NPROC, run_location=RUN, override=True, loglevel="ERROR")
    try:
        if "v1" in CASES:
            res["v1"] = v1(m)
            print("V1", {s: round(res["v1"][s]["tilt_rel_err"], 6) for s in ("inboard", "outboard")}, flush=True)
        if "v2" in CASES:
            res["v2"] = v2(m)
            print("V2 w0 err", round(res["v2"]["w0_rel_err"], 4), "rms/w0", round(res["v2"]["rms_err_over_w0"], 4),
                  flush=True)
        if "v3" in CASES:
            res["v3"] = {}
            for joint in ("hinge", "rigid"):
                disc(m, joint, 1.0)
                for kind in ("soak", "braking"):
                    for t in TEMPS:
                        fe = disc_case(m, kind, t)
                        an = coning_analytic.solve(t, kind, joint)
                        key = f"{joint}_{kind}_{t:.0f}"
                        res["v3"][key] = dict(fe=fe, analytic=an, ratio_fe_over_analytic=fe["mean_tilt_mm"] / an["tilt_mm"])
                        print("V3", key, "FE", round(fe["mean_tilt_mm"], 4), "analytic", round(an["tilt_mm"], 4),
                              flush=True)
        if "v4" in CASES:
            res["v4"] = {}
            for joint in ("hinge", "rigid"):
                for kind in ("soak", "braking"):
                    tilts = []
                    for h in ESIZES:
                        disc(m, joint, h)
                        tilts.append(disc_case(m, kind, 500.0)["mean_tilt_mm"])
                        print("V4", joint, kind, h, round(tilts[-1], 5), flush=True)
                    entry = dict(esize_mm=ESIZES, tilt_mm=tilts)
                    if len(ESIZES) >= 3:                     # Richardson on the three finest (constant ratio assumed)
                        (h1, f1), (h2, f2), (h3, f3) = sorted(zip(ESIZES, tilts))[:3]
                        rr = h2 / h1
                        if abs(f2 - f1) > 0 and (f3 - f2) / (f2 - f1) > 0:
                            p = np.log((f3 - f2) / (f2 - f1)) / np.log(rr)
                            entry.update(order=float(p), extrapolated=float(f1 + (f1 - f2) / (rr ** p - 1)),
                                         gci_fine=float(1.25 * abs((f1 - f2) / f1) / (rr ** p - 1)))
                    res["v4"][f"{joint}_{kind}"] = entry
    finally:
        m.exit()
    json.dump(res, open(os.path.join(OUT, "coning_validate.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
