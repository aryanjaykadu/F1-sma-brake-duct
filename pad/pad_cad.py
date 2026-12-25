"""Self-compensating brake pad - SOLIDWORKS model (mm; disc axis = Z, disc centre at the origin, pad centred on +Y).

The outboard pad of a 330 mm vented front disc, pressed onto the disc face at z = 0:
  friction block   r 110-165, +-26 deg, z 0-10, 3 mm radial slot 7 mm deep
  backing plate    r 106-169, +-29 deg, z 10-15.5, steel
  carrier plate    r 112-163, +-24 deg, z 15.5-19, stainless: the hard stop for the cold pad; 25 holes
  pin stacks x25   a NiTi pin under a steel spacer in each hole, 5 radial rows x 5. The NiTi share of each stack
                   grows towards the pad's inner edge (where this pad needs the push when the disc cones), so the
                   3 % shape recovery lifts the inner edge most: 0.10 mm at the inner row, 0.01 mm at the outer row.
                   Cold, ordinary brake applications squash the pins flush with the carrier (stack = 3.5 mm).
  piston           54 mm cup on the carrier, for context
  disc segment     r 100-170, +-40 deg, z -28-0, grey iron, for context
The inboard pad is the mirror: its pins are longest at the outer row.
With SPRINGS=1 (the overcorrection fix, PAD.md section 7) each pin stack sits on two nested disc springs,
8 x 4.2 x 0.45 mm, in a 1.05 mm counterbore under the carrier (drawn flat, as at 2 MPa), and the carrier grows by
1.05 mm. SPRING_SET=stack4 instead puts two nested pairs in series, 9 x 4.6 x 0.77 mm with 0.15 mm cone
height each (Almen-Laszlo: flat at ~2.2 kN = 8 MPa over the 6860 mm2 pad after 0.3 mm), in a 3.38 mm counterbore. TAPER (mm) adds a fixed taper: each spacer is longer by TAPER x (165 - r) / 55, so the stack tops stand
proud of the carrier by up to TAPER at the inner edge.
Writes pad/cad/*.SLDPRT, Pad_Assembly.SLDASM/.STEP, renders and pad_layout.json.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..")))
from product_cad import interferences, render  # noqa: E402
from rig_cad import MM, along, cyl, sketch_plane, subtract  # noqa: E402
from swlib import SW, byref_long, call, dbl_array, get, nothing  # noqa: E402

OUT = os.path.join(HERE, os.environ.get("OUT_DIR") or ("cad_v2" if os.environ.get("SPRINGS") == "1" else "cad"))
R0, R1 = 110.0, 165.0
STACK, EPS = 3.5, 0.03
ROWS_R = (116.0, 126.0, 137.5, 149.0, 159.0)
COLS_DEG = (-18.0, -9.0, 0.0, 9.0, 18.0)
PIN_R, HOLE_R = 1.5, 1.6
L_MAX = float(os.environ.get("PIN_STROKE", "0.102")) / EPS  # NiTi at the inner row (stroke / 3 %)
SPRINGS = os.environ.get("SPRINGS") == "1"
TAPER = float(os.environ.get("TAPER", "0"))
if os.environ.get("SPRING_SET") == "stack4":      # two nested pairs in series, 8 MPa after 0.3 mm
    DS_OD, DS_ID, DS_T, DS_N, DS_TRAVEL = 9.0, 4.6, 0.77, 4, 0.30
else:                                            # one nested pair, 2 MPa after 0.15 mm
    DS_OD, DS_ID, DS_T, DS_N, DS_TRAVEL = 8.0, 4.2, 0.45, 2, 0.15
DS_H = DS_N * DS_T + (DS_TRAVEL if SPRINGS else 0.0)  # pocket depth: flat springs plus the spring travel
Z_PIN = 15.5 + (DS_H if SPRINGS else 0.0)        # bottom of the NiTi pins
Z_TOP = Z_PIN + STACK                            # carrier top, where the piston bears
COLOURS = {  # rgb, ambient, diffuse, specular, shininess, transparency
    "friction": (0.36, 0.27, 0.20, 0.5, 0.9, 0.2, 0.2, 0.0),
    "steel": (0.72, 0.72, 0.74, 0.5, 0.8, 0.9, 0.8, 0.0),
    "stainless": (0.82, 0.83, 0.85, 0.5, 0.8, 0.9, 0.9, 0.0),
    "niti": (0.06, 0.06, 0.07, 0.4, 0.9, 0.3, 0.3, 0.0),
    "piston": (0.80, 0.55, 0.15, 0.5, 0.8, 0.7, 0.6, 0.0),
    "spring": (0.20, 0.35, 0.65, 0.5, 0.9, 0.8, 0.7, 0.0),
    "iron": (0.35, 0.35, 0.37, 0.5, 0.8, 0.4, 0.3, 0.55),
}


def pin_len(r):
    """NiTi length in the stack at radius r: longest at the inner edge (outboard pad)."""
    return L_MAX * (R1 - r) / (R1 - R0)


def taper_at(r):
    return TAPER * (R1 - r) / (R1 - R0)


def sector(p, r0, r1, half_deg, z0, z1, name, n=24):
    """Annular sector centred on +Y, extruded z0..z1 (mm). Arcs drawn as fine polylines (robust in any sketch)."""
    sk = p.sketch_on(sketch_plane(p, "z"))
    h = math.radians(half_deg)
    ang = [-h + 2 * h * i / n for i in range(n + 1)]
    pts = [(r1 * math.sin(a), r1 * math.cos(a)) for a in ang] + [(r0 * math.sin(a), r0 * math.cos(a))
                                                                 for a in reversed(ang)]
    q = [p.to_sketch(sk, x * MM, y * MM, 0) for x, y in pts]
    p.sm.AddToDB = True
    for a, b in zip(q, q[1:] + q[:1]):
        if p.sm.CreateLine(a[0], a[1], 0, b[0], b[1], 0) is None:
            raise RuntimeError(f"{name}: sketch line failed")
    p.sm.AddToDB = False
    return along(p, p.close_sketch(), "z", z0 * MM, z1 * MM, name)


def friction_block(p):
    body = sector(p, R0, R1, 26.0, 0.0, 10.0, "friction")
    sk = p.sketch_on(sketch_plane(p, "z"))
    p.center_rect(sk, (0, 0.5 * (R0 + R1) * MM, 0), (1.5 * MM, (R1 + 2) * MM, 0))
    slot = along(p, p.close_sketch(), "z", -1 * MM, 7 * MM, "slot")      # 7 mm deep, short of the plate
    subtract(p, body, [slot], "slot")
    return "friction"


def backing_plate(p):
    sector(p, 106.0, 169.0, 29.0, 10.0, 15.5, "backing")
    return "steel"


def carrier(p):
    body = sector(p, 112.0, 163.0, 24.0, 15.5, Z_TOP, "carrier")
    for i, r in enumerate(ROWS_R):
        for j, a in enumerate(COLS_DEG):
            x, y = r * math.sin(math.radians(a)), r * math.cos(math.radians(a))
            h = cyl(p, "z", (x, y), HOLE_R, 15.0, Z_TOP + 0.5, f"hole_{i}_{j}")
            body = [b for b in p.bodies() if abs(get(b, "GetBodyBox")[3] - get(b, "GetBodyBox")[0]) > 0.05][0]
            subtract(p, body, [h], f"hole {i} {j}")
            if SPRINGS:
                cb = cyl(p, "z", (x, y), DS_OD / 2 + 0.2, 15.0, 15.5 + DS_H, f"cbore_{i}_{j}")
                body = [b for b in p.bodies() if abs(get(b, "GetBodyBox")[3] - get(b, "GetBodyBox")[0]) > 0.05][0]
                subtract(p, body, [cb], f"counterbore {i} {j}")
    return "stainless"


def make_pin(length):
    def fn(p):
        cyl(p, "z", (0, 0), PIN_R, 0.0, length, "pin")
        return "niti"
    return fn


def make_spacer(length):
    def fn(p):
        cyl(p, "z", (0, 0), PIN_R, 0.0, length, "spacer")
        return "steel"
    return fn


def disc_spring(p):
    body = cyl(p, "z", (0, 0), DS_OD / 2, 0.0, DS_T, "spring")
    hole = cyl(p, "z", (0, 0), DS_ID / 2, -0.1, DS_T + 0.1, "spring hole")
    subtract(p, body, [hole], "spring bore")
    return "spring"


def piston(p):
    c = 0.5 * (R0 + R1)
    z0 = Z_TOP + TAPER
    body = cyl(p, "z", (0, c), 27.0, z0, z0 + 30.0, "piston")
    bore = cyl(p, "z", (0, c), 22.0, z0 + 4.0, z0 + 31.0, "bore")
    subtract(p, body, [bore], "piston bore")
    return "piston"


def disc_segment(p):
    sector(p, 100.0, 170.0, 40.0, -28.0, 0.0, "disc")
    return "iron"


def part_list():
    parts = [("Pad_Friction_Block", friction_block), ("Pad_Backing_Plate", backing_plate),
             ("Pad_SMA_Carrier", carrier), ("Pad_Piston", piston), ("Pad_Disc_Segment", disc_segment)]
    for i, r in enumerate(ROWS_R):
        L = pin_len(r)
        parts.append((f"Pad_NiTi_Pin_row{i + 1}", make_pin(L)))
        parts.append((f"Pad_Spacer_row{i + 1}", make_spacer(STACK - L + taper_at(r))))
    if SPRINGS:
        parts.append(("Pad_Disc_Spring", disc_spring))
    return parts


ROT_ID = (1, 0, 0, 0, 1, 0, 0, 0, 1)


def placements():
    out = [(n, ROT_ID, (0, 0, 0)) for n in ("Pad_Friction_Block", "Pad_Backing_Plate", "Pad_SMA_Carrier",
                                            "Pad_Piston", "Pad_Disc_Segment")]
    for i, r in enumerate(ROWS_R):
        L = pin_len(r)
        for a in COLS_DEG:
            x, y = r * math.sin(math.radians(a)), r * math.cos(math.radians(a))
            out.append((f"Pad_NiTi_Pin_row{i + 1}", ROT_ID, (x, y, Z_PIN)))
            out.append((f"Pad_Spacer_row{i + 1}", ROT_ID, (x, y, Z_PIN + L)))
            if SPRINGS:
                for k in range(DS_N):
                    out.append(("Pad_Disc_Spring", ROT_ID, (x, y, 15.5 + DS_TRAVEL + k * DS_T)))
    return out


def build_parts(sw):
    for name, fn in part_list():
        path = os.path.join(OUT, name + ".SLDPRT")
        sw.close_if_open(path)
        p = sw.new_part()
        mat = fn(p)
        p.doc.MaterialPropertyValues = dbl_array(list(COLOURS[mat]) + [0.0])
        p.rebuild()
        p.view_iso()
        p.save(path)
        sw.app.CloseDoc(get(p.doc, "GetTitle"))
        print("PART", name, flush=True)


def assemble(sw, items):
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
    doc = assemble(sw, placements())
    clashes = interferences(doc)
    print("INTERFERENCES", json.dumps(clashes), flush=True)
    path = os.path.join(OUT, "Pad_Assembly.SLDASM")
    err, warn = byref_long(), byref_long()
    doc.ShowNamedView2("*Isometric", 7)
    get(doc, "ViewZoomtofit2")
    if not doc.Extension.SaveAs(path, 0, 1, nothing(), err, warn):
        raise RuntimeError(f"save failed {err.value}")
    doc.Extension.SaveAs(os.path.join(OUT, "Pad_Assembly.STEP"), 0, 1 | 2, nothing(), err, warn)
    for view, fname in (("*Trimetric", "trimetric"), ("*Front", "front"), ("*Top", "top"), ("*Back", "back")):
        render(doc, os.path.join(OUT, f"Pad_Assembly_{fname}.png"), view)
    layout = {"rows_r_mm": ROWS_R, "cols_deg": COLS_DEG, "stack_mm": STACK, "recovery_strain": EPS,
              "pin_len_mm": [round(pin_len(r), 3) for r in ROWS_R],
              "stroke_mm": [round(EPS * pin_len(r), 4) for r in ROWS_R],
              "springs": SPRINGS, "spring_stack": [DS_OD, DS_ID, DS_T, DS_N, DS_TRAVEL] if SPRINGS else None, "taper_mm": TAPER, "pin_stroke_mm": round(EPS * L_MAX, 4), "carrier_mm": round(Z_TOP - 15.5, 3),
              "components": len(placements()), "interferences": clashes}
    json.dump(layout, open(os.path.join(OUT, "pad_layout.json"), "w"), indent=1)
    print("DONE", json.dumps(layout), flush=True)


if __name__ == "__main__":
    main()
