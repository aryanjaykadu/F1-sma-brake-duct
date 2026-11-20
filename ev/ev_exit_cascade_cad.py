"""EV exit valve, cascade version - SOLIDWORKS model (car frame, mm; X rearward, Y up, Z across, centre plane z = 0).

The single door of ev_exit_valve_cad.py is pushed open by about ten times the spring force at speed. Here the floor
opening of the same chute is closed by six slats that each pivot at mid-chord, so the pressure on the two halves
cancels and the springs only fight the chordwise pressure gradient and friction.
  slats x6     39 mm chord, 4 mm thick, 446 mm span, pivots on the floor line (y = 152) at a 39 mm pitch;
               shut: flush with the floor; open: rotated 40 deg, parallel to the chute walls (turning vanes)
  cranks       15 mm on the +Z end of every slat, joined by one link bar (parallel linkage)
  SMA pack     two NiTi springs in the coolant sleeve pull the link bar rearward -> slats open
  bias spring  pulls the link bar forward -> slats shut
Chute and floor panel are shared with ev_exit_valve_cad.py (panel re-drilled for six pivots).
Writes ev/cad/EV_Exit_Cascade_{Shut,Open}.* and ev_exit_cascade_layout.json.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..")))
sys.path.insert(0, HERE)
from ev_exit_valve_cad import ANG, assemble_from, chute  # noqa: E402
from ev_shutter_cad import props, rot_z, spring_part  # noqa: E402
from product_cad import interferences, render  # noqa: E402
from rig_cad import box, cyl, subtract  # noqa: E402
from swlib import SW, byref_long, dbl_array, get, nothing  # noqa: E402

OUT = os.path.join(HERE, "cad")
N, CHORD, T, HALF_W = 6, 39.0, 4.0, 223.0
X0, PY = 623.0, 152.0
PIVOTS = [X0 + CHORD * (k + 0.5) for k in range(N)]
CRANK = 15.0
BAR_X0, BAR_X1, BAR_Z = PIVOTS[0] - 8.5, 880.0, (241.0, 245.0)
TAB_X = (876.0, 880.0)
X_CAP, X_BIAS = 950.0, 600.0
SLEEVE_Y, SLEEVE_Z = 176.25, 246.0
SMA_Y = (172.0, 184.0)
SMA_WIRE, SMA_R, SMA_TURNS = 1.0, 2.5, 14
BIAS_WIRE, BIAS_R, BIAS_TURNS = 1.2, 4.0, 10


def bar_shift(theta):
    """The link bar moves with the crank pins: (dx, dy) from the shut pose."""
    a = math.radians(theta)
    return CRANK * math.sin(a), -CRANK * (1 - math.cos(a))


def sma_len(theta):
    return X_CAP - (TAB_X[1] + bar_shift(theta)[0])


def bias_len(theta):
    return BAR_X0 + bar_shift(theta)[0] - X_BIAS


# ---------------------------------------------------------------- parts
def floor_panel(p):
    body = box(p, 560, 960, 150, 154, -262, 262, "panel")
    body = subtract(p, body, [box(p, X0 - 0.5, X0 + N * CHORD + 0.5, 149, 155, -224, 224, "opening")], "opening")
    body = subtract(p, body, [box(p, X0 - 5, X0 + N * CHORD + 20, 149, 155, 235, 263, "crank_notch")], "notch")
    for k, x in enumerate(PIVOTS):
        for z0, z1 in ((-236, -220), (220, 236)):
            body = subtract(p, body, [cyl(p, "z", (x, PY), 1.7, z0, z1, "pivot_bore")], f"bore {k}")
    if len(p.bodies()) != 1:
        raise RuntimeError("floor panel: leftover bodies")
    return "pp_black"


def slat(p):
    """Modelled shut with the pivot at the origin."""
    box(p, -CHORD / 2, CHORD / 2, -T / 2, T / 2, -HALF_W, HALF_W, "blade")
    box(p, -2.5, 2.5, 0.0, CRANK, 236, 240, "crank")
    cyl(p, "z", (0, 0), 1.5, -234, -HALF_W, "pin_right")
    cyl(p, "z", (0, 0), 1.5, HALF_W, 236, "pin_left")
    cyl(p, "z", (0, CRANK), 2.0, 240, 248, "crank_pin")
    return "louver_grey"


def link_bar(p):
    """Modelled shut: holes on the crank pins, tab at the rear end for the SMA springs."""
    bar = box(p, BAR_X0, BAR_X1, PY + CRANK - 3, PY + CRANK + 3, *BAR_Z, "bar")
    for k, x in enumerate(PIVOTS):
        bar = subtract(p, bar, [cyl(p, "z", (x, PY + CRANK), 2.3, 240, 246, "pin_hole")], f"pin hole {k}")
    box(p, *TAB_X, PY + CRANK - 3, 192, 238, 254, "tab")
    return "aluminium"


def sleeve(p):
    tube = cyl(p, "x", (SLEEVE_Y, SLEEVE_Z), 14.0, 900, X_CAP, "sleeve")
    subtract(p, tube, [cyl(p, "x", (SLEEVE_Y, SLEEVE_Z), 12.0, 899, X_CAP + 1, "bore")], "sleeve bore")
    cyl(p, "x", (SLEEVE_Y, SLEEVE_Z), 14.0, X_CAP, X_CAP + 6, "cap")
    for x in (912.0, 937.0):
        s = cyl(p, "y", (x, SLEEVE_Z), 3.5, SLEEVE_Y + 12.5, SLEEVE_Y + 26, f"spigot_{x:.0f}")
        subtract(p, s, [cyl(p, "y", (x, SLEEVE_Z), 2.2, SLEEVE_Y + 12, SLEEVE_Y + 27, "spigot_bore")], "spigot bore")
    return "clear_pc"


def saddle(p):
    box(p, 905, 940, 154, SLEEVE_Y - 14, 238, 254, "saddle")
    return "anodised"


def bias_anchor(p):
    box(p, X_BIAS - 4, X_BIAS, 155, 185, 236, 252, "anchor")
    return "anodised"


def part_list():
    parts = [("EV_Exit_Chute", chute), ("EV_Cascade_Floor_Panel", floor_panel), ("EV_Cascade_Slat", slat),
             ("EV_Cascade_Link_Bar", link_bar), ("EV_Cascade_Sleeve", sleeve), ("EV_Cascade_Saddle", saddle),
             ("EV_Cascade_Bias_Anchor", bias_anchor)]
    for th, tag in ((0.0, "shut"), (ANG, "open")):
        parts.append((f"EV_Cascade_SMA_Spring_{tag}", spring_part(SMA_WIRE, SMA_R, SMA_TURNS, sma_len(th),
                                                                   "niti_black")))
        parts.append((f"EV_Cascade_Bias_Spring_{tag}", spring_part(BIAS_WIRE, BIAS_R, BIAS_TURNS, bias_len(th),
                                                                    "steel")))
    return parts


ROT_ID = (1, 0, 0, 0, 1, 0, 0, 0, 1)
ROT_Y_TO_X = (0, -1, 0, 1, 0, 0, 0, 0, 1)


def placements(theta):
    tag = "open" if theta > ANG / 2 else "shut"
    dx, dy = bar_shift(theta)
    out = [("EV_Exit_Chute", ROT_ID, (0, 0, 0)), ("EV_Cascade_Floor_Panel", ROT_ID, (0, 0, 0)),
           ("EV_Cascade_Sleeve", ROT_ID, (0, 0, 0)), ("EV_Cascade_Saddle", ROT_ID, (0, 0, 0)),
           ("EV_Cascade_Bias_Anchor", ROT_ID, (0, 0, 0)), ("EV_Cascade_Link_Bar", ROT_ID, (dx, dy, 0))]
    out += [("EV_Cascade_Slat", rot_z(-theta), (x, PY, 0)) for x in PIVOTS]
    out += [(f"EV_Cascade_SMA_Spring_{tag}", ROT_Y_TO_X, (TAB_X[1] + dx + SMA_WIRE / 2, y + dy, SLEEVE_Z))
            for y in SMA_Y]
    out += [(f"EV_Cascade_Bias_Spring_{tag}", ROT_Y_TO_X, (X_BIAS + BIAS_WIRE / 2, PY + CRANK + dy, sum(BAR_Z) / 2))]
    return out


def build_parts(sw):
    for name, fn in part_list():
        path = os.path.join(OUT, name + ".SLDPRT")
        sw.close_if_open(path)
        p = sw.new_part()
        mat = fn(p)
        p.doc.MaterialPropertyValues = dbl_array(props(mat))
        p.rebuild()
        p.view_iso()
        p.save(path)
        sw.app.CloseDoc(get(p.doc, "GetTitle"))
        print("PART", name, flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    sw = SW()
    sw.app.CloseAllDocuments(True)
    if os.environ.get("SKIP_PARTS") != "1":
        build_parts(sw)
    layout = {"slats": N, "chord_mm": CHORD, "swing_deg": ANG, "crank_mm": CRANK,
              "bar_travel_mm": bar_shift(ANG), "sma_spring_len_mm": {"shut": sma_len(0), "open": sma_len(ANG)},
              "bias_spring_len_mm": {"shut": bias_len(0), "open": bias_len(ANG)}, "poses": {}}
    for theta, tag in ((0.0, "Shut"), (ANG, "Open")):
        doc = assemble_from(sw, placements(theta))
        clashes = interferences(doc)
        print(tag, "INTERFERENCES", json.dumps(clashes), flush=True)
        path = os.path.join(OUT, f"EV_Exit_Cascade_{tag}.SLDASM")
        err, warn = byref_long(), byref_long()
        doc.ShowNamedView2("*Isometric", 7)
        get(doc, "ViewZoomtofit2")
        if not doc.Extension.SaveAs(path, 0, 1, nothing(), err, warn):
            raise RuntimeError(f"save failed {err.value}")
        doc.Extension.SaveAs(os.path.join(OUT, f"EV_Exit_Cascade_{tag}.STEP"), 0, 1 | 2, nothing(), err, warn)
        for view, fname in (("*Trimetric", "trimetric"), ("*Front", "front"), ("*Bottom", "bottom")):
            render(doc, os.path.join(OUT, f"EV_Exit_Cascade_{tag}_{fname}.png"), view)
        layout["poses"][tag] = {"theta_deg": theta, "interferences": clashes, "components": len(placements(theta))}
        sw.app.CloseDoc(get(doc, "GetTitle"))
    json.dump(layout, open(os.path.join(OUT, "ev_exit_cascade_layout.json"), "w"), indent=1)
    print("DONE", json.dumps(layout), flush=True)


if __name__ == "__main__":
    main()
