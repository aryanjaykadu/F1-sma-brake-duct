"""Side-by-side render of the SMA exit valve, door shut and door open (from the SOLIDWORKS assemblies)."""
import os

from PIL import Image, ImageDraw, ImageFont

from make_shutter_figure import crop

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cad")
ims = [crop(os.path.join(D, f"EV_Exit_Valve_{t}_trimetric.png")) for t in ("Shut", "Open")]
h = max(i.height for i in ims)
out = Image.new("RGB", (sum(i.width for i in ims) + 40, h + 70), "white")
font = ImageFont.truetype("arial.ttf", 26)
x = 0
for im, label in zip(ims, ("Coolant cool: door shut", "Coolant warm: door open 40°")):
    out.paste(im, (x, 70))
    ImageDraw.Draw(out).text((x + 20, 20), label, fill="black", font=font)
    x += im.width + 40
out.save(os.path.join(os.path.dirname(D), "EV_Exit_Valve_Shut_vs_Open.png"))
print(out.size)
