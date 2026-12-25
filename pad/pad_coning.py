"""Self-compensating brake pad, step 1: how far does a hot ventilated disc cone? (MAPDL, axisymmetric)

A 330 mm vented front disc in the r-z plane (z along the axle, z = 0 at the inboard face):
  inboard cheek  r 110-165, z 0-9       grey iron
  vane layer     r 110-165, z 9-19      vanes fill ~30 % of the circumference -> iron with 0.3 x E
  outboard cheek r 110-165, z 19-28
  neck           r 104-110, z 19-28     joins the outboard cheek to the hat
  hat wall       r 98-104,  z 19-73
  flange         r 35-104,  z 66-73     clamped to the hub on the bolt circle (z = 73, r 45-70)
Temperature: friction rings uniform at T_RING, the hat falling linearly to 0.3 T_RING at the flange (a hard stop
just ended). The ring grows radially, the hat holds its inner edge back, and the friction faces tilt: coning.
Writes pad/out/coning.json and Coning.png: axial movement of both friction faces against radius.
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
RUN = os.path.join(OUT, "mapdl_coning")
MM = 1e-3
E_FE, NU_FE, A_FE = 110e9, 0.26, 12.0e-6          # grey cast iron
VANE_FRAC = 0.30
R_IN, R_OUT = 110.0, 165.0
T_CASES = (150.0, 300.0, 500.0)
T_REF = 20.0
# Hat wall start. 19: the hat wall is joined solidly to the neck along r = 104, z 19-28. The first version
# used 28, which left the hat and neck touching at one point (a hinge that carries no moment) and gave
# 35-65 % of the coning (0.047 vs 0.133 mm soaked, 0.102 vs 0.157 mm braking, 500 C); CONING_HAT_Z0=28 reproduces it.
HAT_Z0 = float(os.environ.get("CONING_HAT_Z0", "19"))


def build(m):
    m.prep7()
    m.et(1, "PLANE183")
    m.keyopt(1, 3, 1)                         # axisymmetric
    for mat, e in ((1, E_FE), (2, VANE_FRAC * E_FE)):
        m.mp("EX", mat, e)
        m.mp("PRXY", mat, NU_FE)
        m.mp("ALPX", mat, A_FE)
        m.mp("REFT", mat, T_REF)
    rects = [(R_IN, R_OUT, 0, 9, 1), (R_IN, R_OUT, 9, 19, 2), (R_IN, R_OUT, 19, 28, 1),
             (104, R_IN, 19, 28, 1), (98, 104, HAT_Z0, 66, 1), (35, 104, 66, 73, 1)]
    for r0, r1, z0, z1, _ in rects:
        m.rectng(r0 * MM, r1 * MM, z0 * MM, z1 * MM)    # x = r, y = z
    m.aglue("ALL")
    m.esize(1.0 * MM)
    for r0, r1, z0, z1, mat in rects:
        m.asel("S", "LOC", "X", (r0 + 0.01) * MM, (r1 - 0.01) * MM)
        m.asel("R", "LOC", "Y", (z0 + 0.01) * MM, (z1 - 0.01) * MM)
        m.mat(mat)
        m.amesh("ALL")
    m.allsel()
    # hub clamp: bolt-circle band on the outboard flange face
    m.nsel("S", "LOC", "Y", 73 * MM)
    m.nsel("R", "LOC", "X", 45 * MM, 70 * MM)
    m.d("ALL", "UY", 0)
    m.allsel()


def field(r, z, t, kind):
    """Node temperature [C] at (r, z) mm.
    soak:    end of a stop, heat spread through the rings: rings uniform at t, hat falling to 0.3 t at the flange.
    braking: during a hard stop: friction surfaces at t (outer edge hottest, sliding speed grows with radius),
             falling to 0.7 t at the vane side of each cheek, vane layer 0.6 t, hat from 0.6 t to 0.2 t."""
    if r < 104.0 or (r < R_IN and z > 19.0):
        f = min(max((z - 19.0) / (73.0 - 19.0), 0.0), 1.0)
        hi, lo = (t, 0.3 * t) if kind == "soak" else (0.6 * t, 0.2 * t)
        return T_REF + (hi - T_REF) + f * (lo - hi) if kind == "soak" else hi + f * (lo - hi)
    if kind == "soak":
        return t
    rad = 0.85 + 0.15 * min(max((r - R_IN) / (R_OUT - R_IN), 0.0), 1.0)
    if 9.0 < z < 19.0:
        return 0.6 * t * rad
    d = z if z <= 9.0 else 28.0 - z            # depth below the nearest friction surface
    return t * rad * (1.0 - 0.3 * min(d, 9.0) / 9.0)


def temperature(m, t_ring, kind):
    m.allsel()
    ids, xyz = m.mesh.nnum, m.mesh.nodes
    with m.non_interactive:
        for nid, (r, z, *_rest) in zip(ids, xyz):
            m.bf(int(nid), "TEMP", round(field(r / MM, z / MM, t_ring, kind), 3))


def face(m, z_mm):
    m.allsel()
    m.nsel("S", "LOC", "Y", z_mm * MM)
    m.nsel("R", "LOC", "X", R_IN * MM, R_OUT * MM)
    ids = m.mesh.nnum
    r = m.mesh.nodes[:, 0] / MM
    uz = np.array([m.get_value("NODE", int(n), "U", "Y") for n in ids]) / MM
    o = np.argsort(r)
    m.allsel()
    return r[o], uz[o]


def main():
    os.makedirs(RUN, exist_ok=True)
    m = launch_mapdl(nproc=2, run_location=RUN, override=True, loglevel="ERROR")
    res = {"geometry_mm": {"r_friction": [R_IN, R_OUT], "cheeks": 9, "vane_gap": 10, "hat_wall_z_mm": [HAT_Z0, 73.0]},
           "material": {"E_GPa": E_FE / 1e9, "alpha_per_K": A_FE, "vane_stiffness_fraction": VANE_FRAC},
           "cases": {}}
    try:
        build(m)
        print("NODES", m.mesh.n_node, "ELEMENTS", m.mesh.n_elem, flush=True)
        for kind, t in [(k, t) for k in ("braking", "soak") for t in T_CASES]:
            m.prep7()
            m.bfdele("ALL", "TEMP")
            temperature(m, t, kind)
            m.slashsolu()
            m.antype("STATIC")
            m.solve()
            m.finish()
            m.post1()
            m.set("LAST")
            case = {}
            for side, z in (("inboard", 0.0), ("outboard", 28.0)):
                r, uz = face(m, z)
                slope, icpt = np.polyfit(r, uz, 1)
                case[side] = {"r_mm": r.tolist(), "uz_mm": uz.tolist(),
                              "tilt_mm_over_pad": float(slope * (R_OUT - R_IN)),
                              "coning_deg": float(np.degrees(np.arctan(slope))),
                              "bow_mm": float(np.max(np.abs(uz - (slope * r + icpt))))}
            res["cases"][f"{kind}_{t:.0f}"] = case
            print(kind, t, {s: (round(c["tilt_mm_over_pad"], 4), round(c["bow_mm"], 4)) for s, c in case.items()},
                  flush=True)
            m.finish()
    finally:
        m.exit()
    json.dump(res, open(os.path.join(OUT, "coning.json"), "w"), indent=1)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for k, side in enumerate(("inboard", "outboard")):
        for name, case in res["cases"].items():
            kind, t = name.split("_")
            c = case[side]
            uz = np.array(c["uz_mm"])
            ax[k].plot(c["r_mm"], (uz - uz.mean()) * 1000, ls="-" if kind == "braking" else ":",
                       label=f"{'during stop' if kind == 'braking' else 'after stop'}, surface {t} °C")
        ax[k].set_title(f"{side.capitalize()} friction face")
        ax[k].set_xlabel("Radius [mm]")
        ax[k].grid(alpha=0.3)
    ax[0].set_ylabel("Axial movement, mean removed [µm]")
    ax[0].legend()
    fig.suptitle("Disc coning: how the friction faces tilt as the disc heats (pad sees this across its 55 mm)")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Coning.png"), dpi=150)


if __name__ == "__main__":
    main()
