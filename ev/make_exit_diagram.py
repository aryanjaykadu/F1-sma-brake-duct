"""Side-section sketch of the radiator duct with the inlet shutter and the SMA exit valve (geometry from the CFD/CAD)."""
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Polygon  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
A = math.radians(40)
HX, HY, L = 853, 152, 234


def panel(ax, title, door_open, cascade=False):
    body = [(-60, 150), (1100, 150), (1100, 1000), (-60, 1000)]
    ax.add_patch(Polygon(body, closed=True, fc="0.88", ec="none"))
    # grille duct, radiator, slanted chute (air spaces drawn white)
    ax.add_patch(Polygon([(-60, 470), (460, 470), (460, 820), (-60, 820)], fc="white", ec="0.3"))
    ch = [(230, 480), (460, 480), (HX, 150 if door_open else 160), (623, 150 if door_open else 160)]
    ax.add_patch(Polygon(ch, fc="white", ec="0.3"))
    ax.add_patch(Polygon([(200, 470), (225, 470), (225, 820), (200, 820)], fc="tab:orange", ec="k", alpha=0.8))
    ax.text(212, 840, "radiator", ha="center", fontsize=9)
    if cascade:
        for k in range(6):
            cx = 623 + 39 * (k + 0.5)
            ax.plot([cx - 19.5 * math.cos(A), cx + 19.5 * math.cos(A)], [152 + 19.5 * math.sin(A), 152 - 19.5 * math.sin(A)],
                    color="tab:blue", lw=3.5, solid_capstyle="butt")
            ax.plot([cx], [152], "ko", ms=2.5)
        for y in (600, 700):
            ax.add_patch(FancyArrowPatch((-40, y), (180, y), arrowstyle="-|>", mutation_scale=14, color="tab:red"))
        ax.add_patch(FancyArrowPatch((430, 410), (845, 60), arrowstyle="-|>", mutation_scale=18, color="tab:red",
                                     lw=2))
        ax.text(40, 95, "six slats, each pivoting at" + chr(10) + "mid-chord: pressure cancels", fontsize=9, color="tab:blue")
    elif door_open:
        ax.plot([HX, HX - L * math.cos(A)], [HY, HY + L * math.sin(A)], color="tab:blue", lw=5, solid_capstyle="butt")
        for y in (600, 700):
            ax.add_patch(FancyArrowPatch((-40, y), (180, y), arrowstyle="-|>", mutation_scale=14, color="tab:red"))
        ax.add_patch(FancyArrowPatch((430, 410), (845, 60), arrowstyle="-|>", mutation_scale=18, color="tab:red",
                                     lw=2))
        ax.text(905, 95, "hot air leaves\nrearward, 40°", fontsize=9, color="tab:red")
    else:
        ax.plot([HX - L, HX], [HY, HY], color="tab:blue", lw=5, solid_capstyle="butt")
        ax.text(560, 100, "door flush with the floor", fontsize=9, color="tab:blue")
    if not cascade:
        ax.plot([HX], [HY], "ko", ms=5)
        ax.text(HX + 15, HY + 25, "hinge + SMA crank", fontsize=8)
    ax.add_patch(FancyArrowPatch((-60, 60), (1100, 60), arrowstyle="-|>", mutation_scale=14, color="0.5"))
    ax.text(980, 20, "road-relative air", fontsize=8, color="0.4")
    ax.set_xlim(-80, 1120)
    ax.set_ylim(0, 1000)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=11)


fig, ax = plt.subplots(1, 2, figsize=(13, 5.6))
panel(ax[0], "Coolant cool: exit door shut (grille stays open)", False)
panel(ax[1], "Coolant warm: SMA swings the door up 40°, door becomes the chute wall", True)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "EV_Exit_Valve_Section.png"), dpi=150)
fig, ax = plt.subplots(1, 1, figsize=(6.6, 5.6))
panel(ax, "Cascade version, open: slats become turning vanes", True, cascade=True)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "EV_Exit_Cascade_Section.png"), dpi=150)
print("ok")
