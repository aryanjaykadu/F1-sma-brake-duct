"""Self-compensating brake pad, step 7: 3D contact check (MAPDL, SOLID185 + CONTA174 / rigid TARGE170 cone).

The 2D section (pad_contact.py) pushes the pad down across its whole radial width. A real pad is a 52 deg sector
pushed by pistons that cover part of it. This model checks the 2D conclusions in 3D:
  pad      52 deg sector, r 110-165: 10 mm friction material, 5.5 mm steel backing plate, 3.5 mm pin layer
           (homogenised, the recovered stroke growing linearly to the thick edge, as in the 2D model)
  pistons  two rigid Ø42 mm pistons at r 137.5, +-12 deg (a four-piston caliper), square to the caliper,
           driven down until the pad carries 4 MPa mean (27.5 kN)
  disc     the coned friction face from pad_coning.py, as a rigid cone (the profile swept round the axle)
Cases: both pads, disc at 20 / 300 / 500 C, plain and graded pins. Pin temperature as in the 2D model.
Writes pad/out/contact3d.json and pad/Pad_Contact3D.png.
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
RUN = os.path.join(OUT, "mapdl_contact3d")
MM = 1e-3
R0, R1, HALF = pc.R0, pc.R1, 26.0
A_PAD = np.pi * (R1 ** 2 - R0 ** 2) * (2 * HALF / 360.0)
PISTONS = [(137.5, -12.0), (137.5, 12.0)]
R_PISTON = 21.0
ESZ = float(os.environ.get("ESZ", "2.0"))
TEMPS = (20.0, 300.0, 500.0)
DESIGNS = {"plain": (0.0, 30.0, 190.0), "graded": (0.105, 30.0, 190.0)}


def build(m, r_prof, s_prof, stroke, ph, thick_inner, flip):
    m.clear()
    m.prep7()
    m.et(1, "SOLID185")
    m.et(2, "CONTA174")
    m.et(3, "TARGE170")
    m.r(2)
    mats = {1: (pc.E_FM, 0.25, 0.0), 2: (pc.E_ST, 0.29, 0.0), 3: (pc.E_ST, 0.29, 0.0) if stroke == 0 else
            (pc.EM + ph * (pc.EA - pc.EM), 0.33, stroke / (pc.Y_SH - pc.Y_BP))}
    for k, (e, nu, az) in mats.items():
        m.mp("EX", k, e)
        m.mp("PRXY", k, nu)
        m.mp("ALPX", k, 0.0)
        m.mp("ALPY", k, 0.0)
        m.mp("ALPZ", k, az)
        m.mp("REFT", k, 0.0)
    layers = [(0.0, pc.Y_FM, 1), (pc.Y_FM, pc.Y_BP, 2), (pc.Y_BP, pc.Y_SH, 3)]
    for z0, z1, _ in layers:
        m.wpave(0, 0, z0 * MM)
        m.cyl4(0, 0, R0 * MM, -HALF, R1 * MM, HALF, (z1 - z0) * MM)
    m.wpave(0, 0, 0)
    m.vglue("ALL")
    m.esize(ESZ * MM)
    m.mshape(0, "3D")
    m.mshkey(1)
    for z0, z1, mat in layers:
        m.vsel("S", "LOC", "Z", (z0 + 0.01) * MM, (z1 - 0.01) * MM)
        m.type(1)
        m.mat(mat)
        m.vmesh("ALL")
    m.allsel()
    # contact on the friction face
    m.asel("S", "LOC", "Z", 0.0)
    m.nsla("S", 1)
    m.esln("S", 0)
    m.type(2)
    m.real(2)
    m.esurf()
    m.allsel()
    # rigid coned disc face: the profile at -30 deg swept through 60 deg about the axle (z axis)
    top = s_prof.max()
    m.csys(1)
    base = 1000
    for i, (r, s) in enumerate(zip(r_prof, s_prof)):
        rr = r - (1.0 if i == 0 else 0) + (1.0 if i == len(r_prof) - 1 else 0)
        m.k(base + i, rr * MM, -30.0, (s - top - 0.001) * MM)
    m.csys(0)
    m.k(base + 100, 0, 0, -0.1)
    m.k(base + 101, 0, 0, 0.1)
    pairs = [(base + i, base + i + 1) for i in range(len(r_prof) - 1)]
    lines = [int(m.l(a, b)) for a, b in pairs]
    m.lsel("NONE")
    for ln in lines:
        m.lsel("A", "LINE", "", ln)
    m.arotat("ALL", "", "", "", "", "", base + 100, base + 101, 60.0, 2)
    m.asel("S", "LOC", "Z", -0.01, -5e-7)                 # the swept disc face lies below the pad face (area
                                                       # numbers reuse gaps left by the glue, so not by number)
    if flip:
        m.areverse("ALL")                                  # target normal must face the pad
    m.type(3)
    m.real(2)
    m.esize(ESZ * MM)
    m.mshape(1, "2D")
    m.amesh("ALL")
    m.allsel()
    m.esel("S", "TYPE", "", 3)
    m.nsle("S")
    m.d("ALL", "ALL", 0)
    m.allsel()
    # pin layer: temperature stands in for recovered strain
    m.esel("S", "MAT", "", 3)
    m.nsle("S")
    ids, xyz = m.mesh.nnum, m.mesh.nodes
    m.allsel()
    m.bf("ALL", "TEMP", 0.0)
    if stroke > 0 and ph > 0:
        with m.non_interactive:
            for nid, (x, y, _z) in zip(ids, xyz):
                r = np.hypot(x, y) / MM
                f = (R1 - r) / (R1 - R0) if thick_inner else (r - R0) / (R1 - R0)
                m.bf(int(nid), "TEMP", round(ph * min(max(f, 0.0), 1.0), 5))
    # piston nodes on the top face
    m.nsel("S", "LOC", "Z", pc.Y_SH * MM)
    ids, xyz = m.mesh.nnum, m.mesh.nodes
    m.allsel()
    pist = []
    for nid, (x, y, _z) in zip(ids, xyz):
        for rp, tp in PISTONS:
            cx, cy = rp * np.cos(np.radians(tp)), rp * np.sin(np.radians(tp))
            if np.hypot(x / MM - cx, y / MM - cy) <= R_PISTON:
                pist.append(int(nid))
    m.finish()
    return pist


def solve(m, pist, target, stroke_push=0.0):
    m.slashsolu()
    m.antype("STATIC")
    m.nlgeom("OFF")
    m.nsubst(5, 20, 2)
    m.nsel("NONE")
    with m.non_interactive:
        for n in pist:
            m.nsel("A", "NODE", "", n)
    m.cm("PIST", "NODE")
    m.allsel()
    m.finish()

    def run(d):
        m.slashsolu()
        m.cmsel("S", "PIST")
        m.d("ALL", "UZ", -d)
        m.d("ALL", "UX", 0.0)
        m.d("ALL", "UY", 0.0)
        m.allsel()
        m.solve()
        m.finish()
        m.post1()
        m.set("LAST")
        m.cmsel("S", "PIST")
        m.fsum()
        fz = abs(m.get_value("FSUM", 0, "ITEM", "FZ"))
        m.allsel()
        m.finish()
        return fz

    d0, d1 = 20e-6 - stroke_push, 80e-6 - stroke_push       # the pins' own push may need the piston to back off
    f0, f1 = run(d0), run(d1)
    for _ in range(14):
        if abs(f1 - target) < 0.005 * target:
            break
        if f1 <= 1e-9 * target or f1 == f0:
            d0, f0, d1 = d1, f1, d1 + 30e-6           # no contact yet: step the piston forward
        else:
            d0, f0, d1 = d1, f1, d1 + (target - f1) * (d1 - d0) / (f1 - f0)
        f1 = run(d1)
    m.post1()
    m.set("LAST")
    m.esel("S", "TYPE", "", 2)
    m.etable("PR", "CONT", "PRES")
    m.etable("CX", "CENT", "X")
    m.etable("CY", "CENT", "Y")
    sel = np.array(m.get_array("ELEM", 0, "ESEL")) > 0
    pr = np.array(m.get_array("ELEM", 0, "ETAB", "PR"))[sel] / 1e6
    cx = np.array(m.get_array("ELEM", 0, "ETAB", "CX"))[sel] / MM
    cy = np.array(m.get_array("ELEM", 0, "ETAB", "CY"))[sel] / MM
    m.allsel()
    m.finish()
    return pr, np.hypot(cx, cy), np.degrees(np.arctan2(cy, cx)), f1


def metrics(p, r, th, force):
    w = r / r.mean()                                      # element area grows with radius on the sector mesh
    pmean = force / A_PAD
    rb = np.linspace(R0, R1, 12)
    rad = [float(np.average(p[(r >= a) & (r < b)], weights=w[(r >= a) & (r < b)])) for a, b in zip(rb, rb[1:])]
    tb = np.linspace(-HALF, HALF, 12)
    circ = [float(np.average(p[(th >= a) & (th < b)], weights=w[(th >= a) & (th < b)])) for a, b in zip(tb, tb[1:])]
    rc = 0.5 * (rb[1:] + rb[:-1])
    wear = np.array(rad) * rc
    return {"p_mean_MPa": pmean, "p_max_over_mean": float(p.max() / pmean),
            "contact_fraction": float(np.sum(w * (p > 1e-3)) / np.sum(w)),
            "radial_r_mm": rc.tolist(), "radial_p_MPa": rad,
            "circ_deg": (0.5 * (tb[1:] + tb[:-1])).tolist(), "circ_p_MPa": circ,
            "radial_max_over_mean": float(max(rad) / pmean),
            "wear_taper": float((wear[-1] - wear[0]) / wear.mean())}


def main():
    os.makedirs(RUN, exist_ok=True)
    coning = json.load(open(os.path.join(OUT, "coning.json")))
    m = launch_mapdl(nproc=4, run_location=RUN, override=True, loglevel="ERROR")
    res = {"inputs": {"pad_area_mm2": A_PAD, "pistons": PISTONS, "piston_dia_mm": 2 * R_PISTON,
                      "element_mm": ESZ, "p_mean_MPa": pc.P_MEAN / 1e6}, "cases": {}}
    flip = True                                           # target areas reversed so their normal faces the pad
    try:
        for side in ("outboard", "inboard"):
            for t in TEMPS:
                r_p, s_p = pc.profile(coning, side, t)
                slope = np.polyfit(r_p, s_p, 1)[0] if t > 20 else (1.0 if side == "outboard" else -1.0)
                thick_inner = slope > 0
                for des, (stroke, a_s, a_f) in DESIGNS.items():
                    if side == "inboard":
                        c5 = coning["cases"]["braking_500"]
                        stroke = stroke * c5["inboard"]["tilt_mm_over_pad"] / c5["outboard"]["tilt_mm_over_pad"]
                    ph = pc.phase(t, a_s, a_f) if stroke > 0 else 0.0
                    for attempt in range(2):
                        pist = build(m, r_p, s_p, stroke, ph, thick_inner, flip)
                        try:
                            p, r, th, f = solve(m, pist, pc.P_MEAN * A_PAD * MM * MM, stroke * ph * MM)
                            if f > 0.5 * pc.P_MEAN * A_PAD * MM * MM:
                                break
                        except Exception as exc:  # noqa: BLE001
                            print("solve failed", type(exc).__name__, str(exc)[:200], flush=True)
                        flip = not flip                   # target normal facing the wrong way: rebuild flipped
                        print("flipping target", flush=True)
                    key = f"{side}_{t:.0f}_{des}"
                    met = metrics(p, r, th, f)
                    res["cases"][key] = {"side": side, "disc_T": t, "design": des, "stroke_mm": stroke, "phase": ph,
                                         "nodes": int(m.mesh.n_node) if hasattr(m.mesh, "n_node") else None,
                                         "r_mm": r.tolist(), "theta_deg": th.tolist(), "p_MPa": p.tolist(), **met}
                    print(key, "pmax/pm", round(met["p_max_over_mean"], 2), "radial max/mean",
                          round(met["radial_max_over_mean"], 2), "contact", round(met["contact_fraction"], 2),
                          "wear", round(met["wear_taper"], 2), flush=True)
                    json.dump(res, open(os.path.join(OUT, "contact3d.json"), "w"), indent=1)
    finally:
        m.exit()
    figure(res)


def figure(res):
    keys = [["outboard_20_plain", "outboard_500_plain", "outboard_500_graded"],
            ["inboard_20_plain", "inboard_500_plain", "inboard_500_graded"]]
    fig, ax = plt.subplots(2, 3, figsize=(13, 8.5), subplot_kw={"projection": "polar"})
    vmax = max(max(res["cases"][k]["p_MPa"]) for row in keys for k in row)
    for i, row in enumerate(keys):
        for j, k in enumerate(row):
            a, c = ax[i, j], res["cases"][k]
            th, r, p = np.radians(c["theta_deg"]), np.array(c["r_mm"]), np.array(c["p_MPa"])
            sc = a.scatter(th, r, c=p, s=4, cmap="inferno", vmin=0, vmax=vmax)
            a.set_thetamin(-HALF)
            a.set_thetamax(HALF)
            a.set_rorigin(0)
            a.set_rlim(R0 - 2, R1 + 2)
            side, t, des = k.split("_")
            a.set_title(f"{side} pad, disc {t} °C, {des}\npeak {c['p_max_over_mean']:.2f}x mean, "
                        f"{100 * c['contact_fraction']:.0f} % touching", fontsize=9)
            a.set_xticklabels([])
    fig.colorbar(sc, ax=ax, shrink=0.6, label="Contact pressure [MPa]")
    fig.suptitle("3D pad contact on the coned disc, two Ø42 pistons, 4 MPa mean (ANSYS). Radius in mm")
    fig.savefig(os.path.join(HERE, "Pad_Contact3D.png"), dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    main()
