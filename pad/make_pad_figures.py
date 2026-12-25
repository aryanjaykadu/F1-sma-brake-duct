"""Figures for the self-compensating pad: Pad_Section.png (how it works) and Pad_Pressure.png (ANSYS results)."""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
R0, R1 = 110.0, 165.0
ROWS = (116.0, 126.0, 137.5, 149.0, 159.0)
EXAG = 60.0                                     # vertical exaggeration of the 0.1 mm movements in the section


def section():
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    for ax, hot in zip(axes, (False, True)):
        tilt = 0.10 * EXAG if hot else 0.0      # disc cone across the pad (mm, exaggerated)

        def disc_y(r):
            return tilt * (r - R0) / (R1 - R0)  # outboard pad: disc face rises towards the outer edge

        def lift(r):
            return 0.105 * EXAG * (R1 - r) / (R1 - R0) if hot else 0.0

        # piston face P is flat; the carrier hangs below it; pin ends set the backing plate's top surface
        P = 19.0 + max(disc_y(r) + lift(r) for r in (R0, R1))

        def plate_top(r):
            return P - 3.5 - lift(r)

        def band(f0, f1, col, lab, tc):
            ax.add_patch(Polygon([(R0, f0(R0)), (R1, f0(R1)), (R1, f1(R1)), (R0, f1(R0))], color=col))
            ax.text(R0 + 2, 0.5 * (f0(R0) + f1(R0)), lab, fontsize=8, va="center", color=tc)
        rr = (R0 - 6, R1 + 6)
        ax.add_patch(Polygon([(rr[0], disc_y(rr[0]) - 9), (rr[1], disc_y(rr[1]) - 9), (rr[1], disc_y(rr[1])),
                              (rr[0], disc_y(rr[0]))], color="0.55"))
        ax.text(R1 - 30, disc_y(R1 - 30) - 5, "disc (outboard face)", fontsize=8, color="w", va="center")
        band(lambda r: plate_top(r) - 15.5, lambda r: plate_top(r) - 5.5, "#5c4533", "friction material", "w")
        band(lambda r: plate_top(r) - 5.5, plate_top, "0.72", "steel backing plate", "k")
        ax.add_patch(Rectangle((R0 + 2, P - 3.5), R1 - R0 - 4, 3.5, color="#c9ccd2"))
        ax.text(R1 - 3, P - 1.75, "carrier\n(stop)", fontsize=7, ha="right", va="center")
        for r in ROWS:
            L = 3.4 * (R1 - r) / (R1 - R0)
            ax.add_patch(Rectangle((r - 1.5, plate_top(r)), 3.0, L + lift(r), color="k"))
            ax.add_patch(Rectangle((r - 1.5, plate_top(r) + L + lift(r)), 3.0, 3.5 - L, color="#8a8d93"))
        ax.add_patch(Rectangle((R0 + 2, P), R1 - R0 - 4, 5, color="#cc8a26"))
        ax.text(0.5 * (R0 + R1), P + 2.5, "piston (stays square to the caliper)", ha="center", va="center",
                fontsize=8)
        ax.set_title("Cold: flat disc, pins squashed flush, pad flat" if not hot else
                     "Hot: disc cones, pins recover 3 %, inner edge pushed down to follow it", fontsize=10)
        ax.set_xlim(R0 - 8, R1 + 8)
        ax.set_ylim(-12, 36)
        ax.set_xlabel("Radius [mm]   (pad cross-section; vertical movements x60)")
        ax.set_yticks([])
    axes[0].text(R0, 33, "black = NiTi pin, grey = steel spacer; NiTi share grows towards the inner edge",
                 fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_Section.png"), dpi=150)



def section_springs():
    """Pad_Section.png for the selected design: SMA pins on disc-spring stacks (schematic, movements x40)."""
    ex = 40.0
    lay = json.load(open(os.path.join(HERE, "cad_v4", "pad_layout.json")))
    rows, strokes, pins = lay["rows_r_mm"], lay["stroke_mm"], lay["pin_len_mm"]
    con = json.load(open(os.path.join(OUT, "coning.json")))
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for ax, hot in zip(axes, (False, True)):
        tilt = 0.157 * ex if hot else 0.0           # outboard face, 500 C stop (coning.json)

        def disc_y(r):
            return tilt * (r - R0) / (R1 - R0)
        plate = lambda r: disc_y(r) + 15.5         # backing plate top follows the disc
        ext = {r: (st * ex if hot else 0.0) for r, st in zip(rows, strokes)}
        P = max(plate(r) + 3.5 + ext[r] for r in rows) + 4.4   # piston face: flat, set by the most compressed stack
        rr = (R0 - 6, R1 + 6)
        ax.add_patch(Polygon([(rr[0], disc_y(rr[0]) - 9), (rr[1], disc_y(rr[1]) - 9), (rr[1], disc_y(rr[1])),
                              (rr[0], disc_y(rr[0]))], color="0.55"))
        ax.text(R1 - 30, disc_y(R1 - 30) - 5, "disc (outboard face)", fontsize=8, color="w", va="center")
        ax.add_patch(Polygon([(R0, disc_y(R0)), (R1, disc_y(R1)), (R1, plate(R1) - 5.5), (R0, plate(R0) - 5.5)],
                             color="#5c4533"))
        ax.text(R0 + 2, disc_y(R0) + 5, "friction material", fontsize=8, color="w", va="center")
        ax.add_patch(Polygon([(R0, plate(R0) - 5.5), (R1, plate(R1) - 5.5), (R1, plate(R1)), (R0, plate(R0))],
                             color="0.72"))
        ax.text(R0 + 2, plate(R0) - 2.75, "backing plate", fontsize=8, va="center")
        ax.add_patch(Rectangle((R0 + 2, P - 2.0), R1 - R0 - 4, 2.0, color="#c9ccd2"))
        ax.text(R1 - 3, P - 1.0, "carrier", fontsize=7, ha="right", va="center")
        for r, L in zip(rows, pins):
            y0 = plate(r)
            top = P - 2.0
            h_pin = L * 1.6 + ext[r]
            h_sp = 3.5 - L * 1.6
            y_sp = top - h_sp
            y_pin = y_sp - h_pin
            h_spring = y_pin - y0
            zz_y = np.linspace(y0, y_pin, 9)
            zz_x = r + np.array([-2.2, 2.2] * 4 + [-2.2])
            ax.plot(zz_x, zz_y, color="#1f4e9e", lw=1.6)
            ax.add_patch(Rectangle((r - 1.5, y_pin), 3.0, h_pin, color="k"))
            ax.add_patch(Rectangle((r - 1.5, y_sp), 3.0, h_sp, color="#8a8d93"))
        ax.add_patch(Rectangle((R0 + 2, P), R1 - R0 - 4, 5, color="#cc8a26"))
        ax.text(0.5 * (R0 + R1), P + 2.5, "piston (stays square to the caliper)", ha="center", va="center", fontsize=8)
        ax.set_title("Cold: flat disc, pins flush, springs compressed evenly" if not hot else
                     "Hot (500 C stop): disc cones; pins lengthen at the inner rows,\n"
                     "springs take up the rest of the mismatch", fontsize=10)
        ax.set_xlim(R0 - 8, R1 + 8)
        ax.set_ylim(-12, 36)
        ax.set_xlabel("Radius [mm]   (outboard pad, radial section; movements x40, schematic)")
        ax.set_yticks([])
    axes[0].text(R0, 33.5, "blue = disc-spring stack, black = NiTi pin, grey = steel spacer", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_Section.png"), dpi=150)

def pressure():
    d = json.load(open(os.path.join(OUT, "contact_designs.json")))["cases"]
    fig, ax = plt.subplots(2, 2, figsize=(12, 7), sharex=True, sharey=True)
    cols = {"plain": "tab:red", "single": "tab:orange", "graded": "tab:green"}
    for i, side in enumerate(("outboard", "inboard")):
        for j, t in enumerate((300, 500)):
            a = ax[i, j]
            for des in ("plain", "single", "graded"):
                c = d[f"{side}_{t}_{des}"]
                a.plot(c["r_mm"], c["p_MPa"], color=cols[des],
                       label=f"{des}: peak {c['p_max_over_mean']:.2f}x mean, {100 * c['contact_fraction']:.0f} % touching")
            a.axhline(4.0, color="k", ls=":", lw=0.8)
            a.set_title(f"{side.capitalize()} pad, disc surface {t} °C", fontsize=10)
            a.grid(alpha=0.3)
            a.legend(fontsize=7.5, loc="upper center")
    for a in ax[1]:
        a.set_xlabel("Radius across the pad [mm]")
    for a in ax[:, 0]:
        a.set_ylabel("Contact pressure [MPa]")
    fig.suptitle("Pad contact pressure on the coned disc (ANSYS, mean 4 MPa; dotted = ideal uniform)")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_Pressure.png"), dpi=150)


def summary():
    d = json.load(open(os.path.join(OUT, "contact_designs.json")))["cases"]
    temps = (20, 150, 300, 500)
    cols = {"plain": "tab:red", "single": "tab:orange", "graded": "tab:green"}
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for side, ls in (("outboard", "-"), ("inboard", "--")):
        for des in ("plain", "single", "graded"):
            ax[0].plot(temps, [d[f"{side}_{t}_{des}"]["p_max_over_mean"] for t in temps], ls, marker="o",
                       color=cols[des], label=f"{des}, {side}")
            ax[1].plot(temps, [d[f"{side}_{t}_{des}"]["wear_taper"] for t in temps], ls, marker="o",
                       color=cols[des], label=f"{des}, {side}")
    ax[0].set_ylabel("Peak / mean contact pressure")
    ax[1].set_ylabel("Radial wear taper  (outer - inner wear rate) / mean")
    ax[1].axhline(0, color="k", lw=0.8)
    for a in ax:
        a.set_xlabel("Disc surface temperature during the stop [°C]")
        a.grid(alpha=0.3)
    ax[0].legend(fontsize=7.5, ncol=2)
    fig.suptitle("Plain pad vs SMA pad (single grade, functionally graded pins), both pads, ANSYS contact model")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_Summary.png"), dpi=150)


if __name__ == "__main__":
    section()
    if os.path.exists(os.path.join(OUT, "contact_designs.json")):
        pressure()
        summary()
