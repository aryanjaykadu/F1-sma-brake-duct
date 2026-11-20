"""EV exit valve - SOLIDWORKS model of the passive SMA valve at the radiator air exit (car frame, mm).

Frame: X rearward (car nose at x = 0), Y up (road at y = 0, floor underside at y = 150), Z across (centre plane z = 0).
  chute        slanted exit channel behind the radiator, walls 4 mm, 40 deg below horizontal, 450 mm wide
  door         234 x 446 mm, 4 mm, hinged on its rear edge (axis x = 853, y = 152). Shut: flush with the floor.
               Open: swings up 40 deg and lies against the chute's rear wall, so the door itself turns the jet rearward
  floor panel  underbody panel with the door opening; the hinge bores are in the panel
  SMA pack     NiTi springs in a coolant sleeve pull a 20 mm crank on the hinge rearward -> door opens
  bias spring  pulls the crank forward -> door shuts when the coolant cools
Builds the parts, assembles them shut and open, checks interference, writes ev/cad/EV_Exit_Valve_{Shut,Open}.*.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..")))
sys.path.insert(0, HERE)
from ev_shutter_cad import MATERIALS, props, rot_z, spring_part  # noqa: E402
from product_cad import interferences, render  # noqa: E402
from rig_cad import MM, along, box, cyl, sketch_plane, subtract  # noqa: E402
from swlib import SW, byref_long, call, dbl_array, get, nothing  # noqa: E402

OUT = os.path.join(HERE, "cad")
ANG = 40.0                                     # door swing = chute angle
HX, HY = 853.0, 152.0                          # hinge axis
DOOR_L, DOOR_HALF_W, DOOR_T = 234.0, 223.0, 4.0
CRANK_L = 20.0
CH = 4.0                                       # crosshead half thickness (pin hole is 4.6 mm)
CHUTE_TOP = 480.0
FRONT_FOOT = (623.0, 150.0)                    # front wall meets the floor
WALL_T, REAR_GAP = 4.0, 4.5                    # rear wall sits clear of the open door
SIDE_Z = 225.0
SLEEVE_Y, SLEEVE_Z = 170.0, 248.0
X_CAP = 928.0                                  # inner face of the sleeve cap (SMA spring anchor)
X_BIAS = 811.0                                 # bias-spring anchor face
SMA_N, SMA_WIRE, SMA_R, SMA_TURNS = 3, 1.0, 2.5, 14
BIAS_WIRE, BIAS_R, BIAS_TURNS = 1.2, 4.0, 12
MATERIALS.setdefault("pp_black", (0.12, 0.12, 0.13, 0.5, 0.8, 0.3, 0.3, 0.0))
MATERIALS.setdefault("chute_tint", (0.35, 0.37, 0.40, 0.5, 0.8, 0.4, 0.4, 0.55))


def crank_pin(theta):
    """Crank-pin centre (x, y) at door angle theta (0 shut, ANG open)."""
    a = math.radians(90.0 - theta)
    return HX + CRANK_L * math.cos(a), HY + CRANK_L * math.sin(a)


def sma_len(theta):
    return X_CAP - (crank_pin(theta)[0] + CH)


def bias_len(theta):
    return crank_pin(theta)[0] - CH - X_BIAS


def zpoly(p, pts, z0, z1, name):
    sk = p.sketch_on(sketch_plane(p, "z"))
    q = [p.to_sketch(sk, x * MM, y * MM, 0) for x, y in pts]
    sm = p.sm
    sm.AddToDB = True
    try:
        for a, b in zip(q, q[1:] + q[:1]):
            if sm.CreateLine(a[0], a[1], 0, b[0], b[1], 0) is None:
                raise RuntimeError(f"{name}: sketch line failed")
    finally:
        sm.AddToDB = False
    return along(p, p.close_sketch(), "z", z0 * MM, z1 * MM, name)


def wall_poly(foot, direction, n_out, off0, off1, y_min, y_max):
    """Quad for a plate along the line through `foot` with unit `direction`, offset off0..off1 along n_out,
    trimmed to y_min..y_max on the line."""
    dx, dy = direction
    s0, s1 = (y_min - foot[1]) / dy, (y_max - foot[1]) / dy
    p0 = (foot[0] + s0 * dx, foot[1] + s0 * dy)
    p1 = (foot[0] + s1 * dx, foot[1] + s1 * dy)
    off = lambda pt, o: (pt[0] + o * n_out[0], pt[1] + o * n_out[1])  # noqa: E731
    return [off(p0, off0), off(p1, off0), off(p1, off1), off(p0, off1)]


C, S = math.cos(math.radians(ANG)), math.sin(math.radians(ANG))
UP_FWD = (-C, S)                               # both chute walls rise toward the front
N_REAR = (S, C)                                # outward normal of the rear wall (up and rearward)
N_FRONT = (-S, -C)                             # outward normal of the front wall (down and forward)


# ---------------------------------------------------------------- parts
def chute(p):
    zpoly(p, wall_poly((HX, HY), UP_FWD, N_REAR, REAR_GAP, REAR_GAP + WALL_T, 158, CHUTE_TOP), -SIDE_Z - WALL_T,
          SIDE_Z + WALL_T, "rear_wall")
    zpoly(p, wall_poly(FRONT_FOOT, UP_FWD, N_FRONT, 0, WALL_T, 160, CHUTE_TOP), -SIDE_Z - WALL_T, SIDE_Z + WALL_T,
          "front_wall")
    side = wall_poly(FRONT_FOOT, UP_FWD, (1, 0), 0, 0, 156, CHUTE_TOP)
    rear = wall_poly((HX, HY), UP_FWD, N_REAR, REAR_GAP, REAR_GAP, 158, CHUTE_TOP)
    quad = [side[0], side[1], rear[1], rear[0]]
    zpoly(p, quad, SIDE_Z, SIDE_Z + WALL_T, "side_wall_left")
    zpoly(p, quad, -SIDE_Z - WALL_T, -SIDE_Z, "side_wall_right")
    return "chute_tint"            # shown translucent so the door is visible inside


def floor_panel(p):
    body = box(p, 560, 960, 150, 154, -262, 262, "panel")
    body = subtract(p, body, [box(p, HX - DOOR_L - 2, HX + 4.5, 149, 155, -224, 224, "door_opening")], "opening")
    body = subtract(p, body, [box(p, 828, 880, 149, 155, 235, 263, "crank_notch")], "crank notch")
    for z0, z1 in ((-240, -220), (220, 236)):
        body = subtract(p, body, [cyl(p, "z", (HX, HY), 1.7, z0, z1, "hinge_bore")], "hinge bore")
    if len(p.bodies()) != 1:
        raise RuntimeError("floor panel: leftover bodies")
    return "pp_black"


def door(p):
    """Modelled shut, hinge axis at the origin, door pointing -X."""
    box(p, -DOOR_L, -2.0, -DOOR_T / 2, DOOR_T / 2, -DOOR_HALF_W, DOOR_HALF_W, "door_plate")
    box(p, -3.0, 3.0, 0.0, CRANK_L, 236, 240, "crank")
    cyl(p, "z", (0, 0), 2.0, -DOOR_HALF_W, DOOR_HALF_W, "hinge_barrel")
    cyl(p, "z", (0, 0), 1.5, -236, -DOOR_HALF_W, "pin_right")
    cyl(p, "z", (0, 0), 1.5, DOOR_HALF_W, 236, "pin_left")
    cyl(p, "z", (0, CRANK_L), 2.0, 240, 256, "crank_pin")
    return "aluminium"


def crosshead(p):
    body = box(p, -CH, CH, -10, 10, 241, 255, "crosshead")
    subtract(p, body, [cyl(p, "z", (0, 0), 2.3, 240, 256, "pin_hole")], "pin hole")
    return "anodised"


def sleeve(p):
    tube = cyl(p, "x", (SLEEVE_Y, SLEEVE_Z), 14.0, 875, X_CAP, "sleeve")
    subtract(p, tube, [cyl(p, "x", (SLEEVE_Y, SLEEVE_Z), 12.0, 874, X_CAP + 1, "bore")], "sleeve bore")
    cyl(p, "x", (SLEEVE_Y, SLEEVE_Z), 14.0, X_CAP, X_CAP + 6, "cap")
    for x in (890.0, 915.0):
        s = cyl(p, "y", (x, SLEEVE_Z), 3.5, SLEEVE_Y + 12.5, SLEEVE_Y + 26, f"spigot_{x:.0f}")
        subtract(p, s, [cyl(p, "y", (x, SLEEVE_Z), 2.2, SLEEVE_Y + 12, SLEEVE_Y + 27, "spigot_bore")], "spigot bore")
    return "clear_pc"


def saddle(p):
    box(p, 885, 920, 154, 156, 238, 258, "saddle")
    return "anodised"


def bias_anchor(p):
    box(p, X_BIAS - 4, X_BIAS, 154, 185, 240, 256, "anchor")
    return "anodised"


def sma_xy(theta):
    px, py = crank_pin(theta)
    return [(py, SLEEVE_Z - 3.5), (py, SLEEVE_Z + 3.5), (py + 6.5, SLEEVE_Z)][:SMA_N]


def part_list():
    parts = [("EV_Exit_Chute", chute), ("EV_Exit_Floor_Panel", floor_panel), ("EV_Exit_Door", door),
             ("EV_Exit_Crosshead", crosshead), ("EV_Exit_Sleeve", sleeve), ("EV_Exit_Saddle", saddle),
             ("EV_Exit_Bias_Anchor", bias_anchor)]
    for th, tag in ((0.0, "shut"), (ANG, "open")):
        parts.append((f"EV_Exit_SMA_Spring_{tag}", spring_part(SMA_WIRE, SMA_R, SMA_TURNS, sma_len(th), "niti_black")))
        parts.append((f"EV_Exit_Bias_Spring_{tag}", spring_part(BIAS_WIRE, BIAS_R, BIAS_TURNS, bias_len(th), "steel")))
    return parts


ROT_ID = (1, 0, 0, 0, 1, 0, 0, 0, 1)
ROT_Y_TO_X = (0, -1, 0, 1, 0, 0, 0, 0, 1)      # springs are built along +Y: lay them along +X


def placements(theta):
    tag = "open" if theta > ANG / 2 else "shut"
    px, py = crank_pin(theta)
    out = [("EV_Exit_Chute", ROT_ID, (0, 0, 0)), ("EV_Exit_Floor_Panel", ROT_ID, (0, 0, 0)),
           ("EV_Exit_Sleeve", ROT_ID, (0, 0, 0)), ("EV_Exit_Saddle", ROT_ID, (0, 0, 0)),
           ("EV_Exit_Bias_Anchor", ROT_ID, (0, 0, 0)), ("EV_Exit_Door", rot_z(-theta), (HX, HY, 0)),
           ("EV_Exit_Crosshead", ROT_ID, (px, py, 0))]
    # SMA springs: crosshead rear face (x = px + CH) to the cap; bias spring: anchor face to the crosshead front face
    out += [(f"EV_Exit_SMA_Spring_{tag}", ROT_Y_TO_X, (px + CH + SMA_WIRE / 2, y, z)) for y, z in sma_xy(theta)]
    out += [(f"EV_Exit_Bias_Spring_{tag}", ROT_Y_TO_X, (X_BIAS + BIAS_WIRE / 2, py, SLEEVE_Z))]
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


def assemble(sw, theta):
    return assemble_from(sw, placements(theta))


def assemble_from(sw, items):
    doc = sw.new_assembly()
    for stem, rot, t in items:
        path = os.path.join(OUT, stem + ".SLDPRT")
        err, warn = byref_long(), byref_long()
        sw.app.OpenDoc6(path, 1, 1, "", err, warn)
        sw.app.ActivateDoc3(get(doc, "GetTitle"), False, 0, byref_long())
        comp = call(doc, "AddComponent5", path, 0, "", False, "", 0.0, 0.0, 0.0)
        if comp is None:
            raise RuntimeError(f"insert failed {path}")
        comp.Transform2 = call(sw.math, "CreateTransform", dbl_array(list(rot) + [v * MM for v in t] + [1.0, 0, 0, 0]))
        doc.ClearSelection2(True)
        call(comp, "Select4", False, nothing(), False)
        get(doc, "FixComponent")
        doc.ClearSelection2(True)
    doc.ForceRebuild3(False)
    sw.app.ActivateDoc3(get(doc, "GetTitle"), False, 0, byref_long())
    return doc


def main():
    os.makedirs(OUT, exist_ok=True)
    sw = SW()
    sw.app.CloseAllDocuments(True)
    if os.environ.get("SKIP_PARTS") != "1":
        build_parts(sw)
    layout = {"door_swing_deg": ANG, "hinge_mm": [HX, HY], "crank_mm": CRANK_L,
              "crank_pin_travel_mm": crank_pin(ANG)[0] - crank_pin(0)[0],
              "sma_spring_len_mm": {"shut": sma_len(0), "open": sma_len(ANG)},
              "bias_spring_len_mm": {"shut": bias_len(0), "open": bias_len(ANG)}, "poses": {}}
    for theta, tag in ((0.0, "Shut"), (ANG, "Open")):
        doc = assemble(sw, theta)
        clashes = interferences(doc)
        print(tag, "INTERFERENCES", json.dumps(clashes), flush=True)
        path = os.path.join(OUT, f"EV_Exit_Valve_{tag}.SLDASM")
        err, warn = byref_long(), byref_long()
        doc.ShowNamedView2("*Isometric", 7)
        get(doc, "ViewZoomtofit2")
        if not doc.Extension.SaveAs(path, 0, 1, nothing(), err, warn):
            raise RuntimeError(f"save failed {err.value}")
        doc.Extension.SaveAs(os.path.join(OUT, f"EV_Exit_Valve_{tag}.STEP"), 0, 1 | 2, nothing(), err, warn)
        for view, fname in (("*Isometric", "iso"), ("*Trimetric", "trimetric"), ("*Front", "front"),
                            ("*Bottom", "bottom")):
            render(doc, os.path.join(OUT, f"EV_Exit_Valve_{tag}_{fname}.png"), view)
        layout["poses"][tag] = {"theta_deg": theta, "interferences": clashes, "components": len(placements(theta))}
        sw.app.CloseDoc(get(doc, "GetTitle"))
    json.dump(layout, open(os.path.join(OUT, "ev_exit_valve_layout.json"), "w"), indent=1)
    print("DONE", json.dumps(layout), flush=True)


if __name__ == "__main__":
    main()
