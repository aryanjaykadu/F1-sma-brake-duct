"""Cut-away renders of the spring pad (cad_v2): hide the carrier, piston and disc so the disc springs under the
pin stacks show. Opens pad/cad_v2/Pad_Assembly.SLDASM and writes Pad_Assembly_cutaway_*.png next to it."""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..")))
from product_cad import render  # noqa: E402
from swlib import SW, byref_long, get  # noqa: E402

OUT = os.path.join(HERE, os.environ.get("OUT_DIR", "cad_v2"))
HIDE = ("Carrier", "Piston", "Disc_Segment")


def main():
    sw = SW()
    path = os.path.join(OUT, "Pad_Assembly.SLDASM")
    doc = sw.app.GetOpenDocumentByName(path)
    if doc is None:
        err, warn = byref_long(), byref_long()
        doc = sw.app.OpenDoc6(path, 2, 1, "", err, warn)
    if doc is None:
        raise RuntimeError("could not open the assembly")
    sw.app.ActivateDoc3(get(doc, "GetTitle"), False, 0, byref_long())
    hidden = []
    for c in doc.GetComponents(True) or []:
        name = get(c, "Name2")
        if any(h in name for h in HIDE):
            c.Visible = 0
            hidden.append(name)
    print("HIDDEN", hidden, flush=True)
    for view, fname in (("*Trimetric", "trimetric"), ("*Front", "front"), ("*Isometric", "iso")):
        render(doc, os.path.join(OUT, f"Pad_Assembly_cutaway_{fname}.png"), view)
    for c in doc.GetComponents(True) or []:
        if get(c, "Name2") in hidden:
            c.Visible = 1
    doc.GraphicsRedraw2()
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
