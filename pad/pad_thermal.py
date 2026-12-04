"""Self-compensating brake pad, step 4: how hot do the backing plate and the NiTi pins get? (MAPDL transient thermal)

The contact model (pad_contact.py) assumed the backing plate runs at 20 + 0.35 (T_disc - 20) C. This model checks it.

Two 1D strips (PLANE55, heat flow through the thickness only) in one transient:
  disc   9 mm grey-iron cheek plus 1.5 mm of iron standing for the vanes, frictional heat into its face,
         convection on the face and (with the vane surface folded in) on the vane side
  pad    10 mm friction material, 5.5 mm steel backing plate, 3.5 mm stainless carrier holding the NiTi pins,
         6 mm steel piston crown cooled by the caliper behind it
The pad face exchanges heat with the disc face through a conductance (SURF151, the disc surface node as the
bulk node): high while the pad is clamped, low between stops (light drag across a ~0.1 mm gap). The pad covers
52 deg of the 360 deg ring, so the disc strip is 360/52 times wider than the pad strip: heat drawn into the pad
comes out of the right amount of disc.
Duty: 10 hard stops 130 -> 50 km/h at 0.9 g, 45 s apart, then 5 min of cooling at speed (1600 kg car, 70 % of the
braking on the front axle). Writes pad/out/thermal.json and pad/Pad_Thermal.png.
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
RUN = os.path.join(OUT, "mapdl_thermal")
MM = 1e-3
T_AMB = 30.0
# duty cycle
MASS, FRONT, G = 1600.0, 0.70, 9.81
V0, V1, DECEL = 130 / 3.6, 50 / 3.6, 0.9 * 9.81
N_STOPS, PERIOD, T_FIRST, T_END = 10, 45.0, 5.0, 10 * 45.0 + 300.0
A_RING = 2 * np.pi * (0.165 ** 2 - 0.110 ** 2)          # both friction faces of one disc [m2]
T_STOP = (V0 - V1) / DECEL
# strips
W_PAD = 1.0                                              # mm
W_DISC = W_PAD * 360.0 / 52.0
PAD_X0 = 20.0                                            # pad strip sits beside the disc strip, no shared nodes
# heat transfer
H_FACE, H_VANE = 60.0, 150.0                             # disc face (incl. radiation), vane side (vane area folded in)
H_CLAMP, H_GAP = 2.0e4, 300.0                            # pad-disc conductance clamped / between stops
H_PISTON, T_CALIPER = 150.0, 60.0                        # piston crown to the caliper body
H_EDGE = 60.0 * 360.0 * W_PAD / (2 * 6864.0)             # pad edges (360 mm perimeter) folded onto the strip sides
# Variants (environment), used to look for a faster heat path to the pins:
#   FM       friction material left [mm] (10 new, down to ~3 worn)
#   STUD_K   conductivity of the friction layer where copper studs run through it, homogenised [W/m K]
#            (5 % copper by area: 0.95 x 1.5 + 0.05 x 390 = 21); 0 = no studs
#   STUD_GAP plain friction material kept between the stud tips and the disc [mm]
#   INSUL    insulating shim between the carrier and the piston [mm], k 0.5 (keeps the brake fluid cool)
#   TAG      output name: out/thermal_<TAG>.json (no TAG: out/thermal.json and the figure)
FM = float(os.environ.get("FM", "10"))
STUD_K = float(os.environ.get("STUD_K", "0"))
STUD_GAP = float(os.environ.get("STUD_GAP", "2"))
INSUL = float(os.environ.get("INSUL", "0"))
TAG = os.environ.get("TAG", "")
#   PROBE_D  thermal probe pins: each NiTi pin sits on a copper-alloy rod (CuCrZr) whose tip is PROBE_D mm under
#            the friction face, in an insulating sleeve through the friction material and backing plate, so the
#            pin reads the near-face temperature instead of the backing plate's; 0 = none. Modelled as a narrow
#            third strip, insulated at its sides (an ideal sleeve).
PROBE_D = float(os.environ.get("PROBE_D", "0"))
W_PROBE = 0.05                                           # mm: the probe draws a negligible share of the disc heat
PROBE_X0 = 25.0                                          # mm, beside the pad strip


def stack():
    """Layers from the disc face up: name, y0, y1 [mm], k [W/m K], rho [kg/m3], c [J/kg K]."""
    ls, y = [], 0.0
    if STUD_K > 0:
        ls.append(("friction", 0.0, STUD_GAP, 1.5, 2400.0, 1000.0))
        ls.append(("friction_studs", STUD_GAP, FM, STUD_K, 2500.0, 990.0))
    else:
        ls.append(("friction", 0.0, FM, 1.5, 2400.0, 1000.0))
    y = FM
    for name, t, k, r, c in (("backing", 5.5, 45.0, 7850.0, 470.0), ("carrier", 3.5, 16.0, 7900.0, 500.0),
                             ("insulator", INSUL, 0.5, 2700.0, 900.0), ("piston", 6.0, 45.0, 7850.0, 470.0)):
        if t > 0:
            ls.append((name, y, y + t, k, r, c))
            y += t
    return ls


LAYERS = stack()


def probe_stack():
    if PROBE_D <= 0:
        return []
    ls = [("probe_friction", 0.0, PROBE_D, 1.5, 2400.0, 1000.0),
          ("probe_rod", PROBE_D, FM + 5.5, 320.0, 8900.0, 385.0),
          ("probe_niti", FM + 5.5, FM + 9.0, 18.0, 6450.0, 837.0)]
    y = FM + 9.0
    for name, t, k, r, c in (("probe_insulator", INSUL, 0.5, 2700.0, 900.0), ("probe_piston", 6.0, 45.0, 7850.0, 470.0)):
        if t > 0:
            ls.append((name, y, y + t, k, r, c))
            y += t
    return ls


PROBE = probe_stack()
Y_TOP = LAYERS[-1][2]
Y_BACK = FM + 2.75
Y_PINS = FM + 5.5 + 1.75
Y_PISTON = FM + 9.0 + INSUL
IRON = (50.0, 7200.0, 500.0)


def flux(t):
    """Heat flux into the disc face [W/m2] at time t."""
    k = int((t - T_FIRST) // PERIOD)
    if k < 0 or k >= N_STOPS:
        return 0.0
    tau = t - T_FIRST - k * PERIOD
    if tau > T_STOP:
        return 0.0
    v = V0 - DECEL * tau
    return 0.5 * FRONT * MASS * DECEL * v / A_RING


def clamped(t):
    return flux(t) > 0.0


def table_points():
    """Breakpoints of the stop sequence (with 1 ms edges so the tables step cleanly)."""
    pts = [0.0]
    for k in range(N_STOPS):
        t0 = T_FIRST + k * PERIOD
        pts += [t0 - 1e-3, t0, t0 + T_STOP, t0 + T_STOP + 1e-3]
    pts.append(T_END)
    return pts


def build(m):
    m.prep7()
    m.et(1, "PLANE55")
    m.et(2, "SURF151")
    m.keyopt(2, 5, 1)                                    # extra node: bulk temperature from the disc face
    m.keyopt(2, 8, 2)                                    # convection on (film coefficient at the surface temperature)
    mats = [IRON] + [(k, r, c) for _, _, _, k, r, c in LAYERS] + [(k, r, c) for _, _, _, k, r, c in PROBE]
    for i, (k, r, c) in enumerate(mats, start=1):
        m.mp("KXX", i, k)
        m.mp("DENS", i, r)
        m.mp("C", i, c)
    # disc strip: x 0..W_DISC, y -10.5..0 (face at y = 0)
    m.rectng(0, W_DISC * MM, -10.5 * MM, 0)
    for _, y0, y1, *_ in LAYERS:
        m.rectng(PAD_X0 * MM, (PAD_X0 + W_PAD) * MM, y0 * MM, y1 * MM)
    for _, y0, y1, *_ in PROBE:
        m.rectng(PROBE_X0 * MM, (PROBE_X0 + W_PROBE) * MM, y0 * MM, y1 * MM)
    m.aglue("ALL")
    m.lsel("S", "LOC", "Y", -10.5 * MM, 0)
    m.lsel("R", "LOC", "X", 0, W_DISC * MM)
    m.lesize("ALL", 0.25 * MM)
    m.allsel()
    if PROBE:
        # one element across the narrow probe strip, 0.25 mm along it
        m.lsel("S", "LOC", "X", (PROBE_X0 + 0.25 * W_PROBE) * MM, (PROBE_X0 + 0.75 * W_PROBE) * MM)
        m.lesize("ALL", "", "", 1)
        m.lsel("S", "LOC", "X", PROBE_X0 * MM)
        m.lsel("A", "LOC", "X", (PROBE_X0 + W_PROBE) * MM)
        m.lesize("ALL", 0.25 * MM)
        m.allsel()
    m.esize(0.25 * MM)
    m.mshkey(1)
    m.asel("S", "LOC", "X", 0, W_DISC * MM)
    m.mat(1)
    m.amesh("ALL")
    for i, (_, y0, y1, *_) in enumerate(LAYERS, start=2):
        m.asel("S", "LOC", "X", PAD_X0 * MM, (PAD_X0 + W_PAD) * MM)
        m.asel("R", "LOC", "Y", (y0 + 0.01) * MM, (y1 - 0.01) * MM)
        m.mat(i)
        m.amesh("ALL")
    for i, (_, y0, y1, *_) in enumerate(PROBE, start=2 + len(LAYERS)):
        m.asel("S", "LOC", "X", PROBE_X0 * MM, (PROBE_X0 + W_PROBE) * MM)
        m.asel("R", "LOC", "Y", (y0 + 0.01) * MM, (y1 - 0.01) * MM)
        m.mat(i)
        m.amesh("ALL")
    m.allsel()
    m.nummrg("NODE", 1e-7)                               # join the pad layers (tight tolerance: the probe strip is 0.05 mm)
    # disc face node (bulk node for the pad face)
    m.nsel("S", "LOC", "Y", 0)
    m.nsel("R", "LOC", "X", 0.5 * W_DISC * MM)
    nd = int(m.get("ND", "NODE", 0, "NUM", "MIN"))
    if nd == 0:
        m.nsel("S", "LOC", "Y", 0)
        m.nsel("R", "LOC", "X", 0, W_DISC * MM)
        nd = int(m.get("ND", "NODE", 0, "NUM", "MIN"))
    m.allsel()
    return nd


def main():
    os.makedirs(RUN, exist_ok=True)
    m = launch_mapdl(nproc=2, run_location=RUN, override=True, loglevel="ERROR")
    try:
        nd = build(m)
        pts = table_points()
        # tables: disc face heat flux and pad-face conductance against time
        m.dim("QT", "TABLE", len(pts), 1, 1, "TIME")
        m.dim("HT", "TABLE", len(pts), 1, 1, "TIME")
        for i, t in enumerate(pts, start=1):
            m.run(f"QT({i},0)={t}")
            m.run(f"HT({i},0)={t}")
            m.run(f"QT({i},1)={flux(t)}")
            m.run(f"HT({i},1)={H_CLAMP if clamped(t) else H_GAP}")
        # pad face SURF151 with the disc face node as bulk node
        m.lsel("S", "LOC", "Y", 0)
        m.lsel("R", "LOC", "X", PAD_X0 * MM, PROBE_X0 * MM + W_PROBE * MM if PROBE else (PAD_X0 + W_PAD) * MM)
        m.nsll("S", 1)
        m.esln("S")
        m.type(2)
        m.mat(2)
        m.r(2)
        m.esurf(nd)
        m.allsel()
        m.esel("S", "TYPE", "", 2)
        m.sfe("ALL", 1, "CONV", 0, "%HT%")
        m.allsel()
        m.slashsolu()
        m.antype("TRANS")
        m.tunif(T_AMB)
        m.ic("ALL", "TEMP", T_AMB)
        # disc face: frictional heat and convection; vane side convection
        m.lsel("S", "LOC", "Y", 0)
        m.lsel("R", "LOC", "X", 0, W_DISC * MM)
        m.sfl("ALL", "HFLUX", "%QT%")
        m.allsel()
        m.lsel("S", "LOC", "Y", -10.5 * MM)
        m.sfl("ALL", "CONV", H_VANE, "", T_AMB)
        m.allsel()
        # piston crown to the caliper; pad edges to air
        m.lsel("S", "LOC", "Y", Y_TOP * MM)
        m.sfl("ALL", "CONV", H_PISTON, "", T_CALIPER)
        m.lsel("S", "LOC", "X", PAD_X0 * MM)
        m.lsel("A", "LOC", "X", (PAD_X0 + W_PAD) * MM)
        m.sfl("ALL", "CONV", H_EDGE, "", T_AMB + 10.0)
        m.allsel()
        m.time(T_END)
        m.deltim(0.1, 0.05, 1.0)
        m.autots("ON")
        m.kbc(1)
        m.outres("ALL", "ALL")
        m.solve()
        m.finish()
        print("solved", flush=True)
        # histories
        probes = {"disc_face": (0.5 * W_DISC, 0.0), "pad_face": (PAD_X0 + 0.5 * W_PAD, 0.0),
                  "backing_mid": (PAD_X0 + 0.5 * W_PAD, Y_BACK), "pins_mid": (PAD_X0 + 0.5 * W_PAD, Y_PINS),
                  "piston_face": (PAD_X0 + 0.5 * W_PAD, Y_PISTON)}
        if PROBE:
            probes["probe_pins"] = (PROBE_X0 + 0.5 * W_PROBE, FM + 7.25)
            probes["probe_piston"] = (PROBE_X0 + 0.5 * W_PROBE, FM + 9.0 + INSUL)
        hist = {}
        m.post1()
        nsets = int(m.get("NS", "ACTIVE", 0, "SET", "NSET"))
        m.post26()
        m.numvar(10)
        for i, (name, (x, y)) in enumerate(probes.items(), start=2):
            n = int(m.queries.node(x * MM, y * MM, 0))
            m.nsol(i, n, "TEMP", "", name[:8])
        m.store("MERGE")
        m.run(f"*DIM,TT,ARRAY,{nsets}")
        m.vget("TT(1)", 1)
        hist["time_s"] = np.array(m.parameters["TT"]).ravel().tolist()
        for i, name in enumerate(probes, start=2):
            m.run(f"*DIM,V{i},ARRAY,{nsets}")
            m.vget(f"V{i}(1)", i)
            hist[name] = np.array(m.parameters[f"V{i}"]).ravel().tolist()
    finally:
        m.exit()

    t = np.array(hist["time_s"])
    if PROBE:
        hist["pins_backing_mid"] = hist["pins_mid"]
        hist["pins_mid"] = hist["probe_pins"]                 # the pins now sit on the probe rods
    Td, Tb, Tp = (np.array(hist[k]) for k in ("disc_face", "backing_mid", "pins_mid"))
    # the assumed relation and what the model gives
    ratio_b = (Tb - 20.0) / np.maximum(Td - 20.0, 1.0)
    ratio_p = (Tp - 20.0) / np.maximum(Td - 20.0, 1.0)
    stops = []
    for k in range(N_STOPS):
        t0 = T_FIRST + k * PERIOD
        end = (t >= t0) & (t <= t0 + T_STOP + 0.05)
        cyc = (t >= t0) & (t < t0 + PERIOD)
        j = np.argmax(np.where(end, Td, -1e9))
        stops.append({"stop": k + 1, "disc_face_peak_C": float(Td[j]), "time_s": float(t[j]),
                      "backing_at_peak_C": float(Tb[j]), "pins_at_peak_C": float(Tp[j]),
                      "pins_max_in_cycle_C": float(Tp[cyc].max()),
                      "pins_ratio_at_peak": float(ratio_p[j]), "backing_ratio_at_peak": float(ratio_b[j]),
                      "assumed_pins_C": 20.0 + 0.35 * (float(Td[j]) - 20.0)})
    res = {"duty": {"stops": N_STOPS, "from_kmh": 130, "to_kmh": 50, "decel_g": 0.9, "period_s": PERIOD,
                    "stop_s": T_STOP, "car_kg": MASS, "front_share": FRONT},
           "model": {"layers_mm": {n: [y0, y1] for n, y0, y1, *_ in LAYERS},
                     "k_W_mK": {n: k for n, _, _, k, _, _ in LAYERS}, "h_clamp": H_CLAMP, "h_gap": H_GAP,
                     "h_face": H_FACE, "h_vane": H_VANE, "h_piston": H_PISTON},
           "stops": stops, "history": hist}
    res["variant"] = {"FM_mm": FM, "stud_k": STUD_K, "stud_gap_mm": STUD_GAP, "insulator_mm": INSUL,
                      "probe_depth_mm": PROBE_D}
    json.dump(res, open(os.path.join(OUT, f"thermal_{TAG}.json" if TAG else "thermal.json"), "w"), indent=1)
    if TAG:
        print(json.dumps(stops[-1]), "piston max", max(hist["piston_face"]), flush=True)
        return

    fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
    for k, lab, c in (("disc_face", "disc friction face", "tab:red"), ("pad_face", "pad friction face", "tab:orange"),
                      ("backing_mid", "backing plate", "0.4"), ("pins_mid", "NiTi pins (carrier)", "tab:green"),
                      ("piston_face", "piston face", "tab:blue")):
        ax[0].plot(t, hist[k], color=c, label=lab, lw=1.1)
    ax[0].plot(t, 20 + 0.35 * (Td - 20), "--", color="tab:green", lw=0.9, label="assumed: 20 + 0.35 (T_disc - 20)")
    ax[0].set_xlabel("Time [s]")
    ax[0].set_ylabel("Temperature [°C]")
    ax[0].set_title("10 stops 130 -> 50 km/h at 0.9 g, every 45 s, then cooling", fontsize=10)
    ax[0].legend(fontsize=7.5)
    ax[0].grid(alpha=0.3)
    ax[1].plot(Td, Tp, color="tab:green", lw=0.9, label="model")
    xs = np.linspace(20, Td.max(), 50)
    ax[1].plot(xs, 20 + 0.35 * (xs - 20), "k--", lw=0.9, label="assumed 0.35 relation")
    ax[1].scatter([s["disc_face_peak_C"] for s in stops], [s["pins_at_peak_C"] for s in stops], color="tab:red",
                  zorder=3, s=18, label="at each stop's peak disc temperature")
    ax[1].set_xlabel("Disc friction face [°C]")
    ax[1].set_ylabel("NiTi pin temperature [°C]")
    ax[1].legend(fontsize=7.5)
    ax[1].grid(alpha=0.3)
    fig.suptitle("Pad temperatures through a run of hard stops (ANSYS transient thermal)")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_Thermal.png"), dpi=150)
    print(json.dumps(stops, indent=1))


if __name__ == "__main__":
    main()
