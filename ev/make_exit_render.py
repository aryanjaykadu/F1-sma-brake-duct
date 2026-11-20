"""Side-by-side renders of the SMA exit valves (single door and slat cascade), shut and open."""
import os

from PIL import Image, ImageDraw, ImageFont

from make_shutter_figure import crop

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cad")
font = ImageFont.truetype("arial.ttf", 26)
for stem, out_name, labels in (
        ("EV_Exit_Valve", "EV_Exit_Valve_Shut_vs_Open.png", ("Coolant cool: door shut", "Coolant warm: door open 40°")),
        ("EV_Exit_Cascade", "EV_Exit_Cascade_Shut_vs_Open.png",
         ("Coolant cool: slats shut", "Coolant warm: slats open 40°"))):
    view = "trimetric" if stem == "EV_Exit_Valve" else "front"
    ims = [crop(os.path.join(D, f"{stem}_{t}_{view}.png")) for t in ("Shut", "Open")]
    h = max(i.height for i in ims)
    out = Image.new("RGB", (sum(i.width for i in ims) + 40, h + 70), "white")
    x = 0
    for im, label in zip(ims, labels):
        out.paste(im, (x, 70))
        ImageDraw.Draw(out).text((x + 20, 20), label, fill="black", font=font)
        x += im.width + 40
    out.save(os.path.join(os.path.dirname(D), out_name))
    print(out_name, out.size)
