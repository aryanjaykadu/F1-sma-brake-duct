"""Tornado chart of the one-at-a-time sensitivity study (pad_sensitivity.py).
Left: worst peak / mean over the 18 states; right: peak / mean in the first hard stop from cold (stop 1).
Each bar runs from the nominal value to the perturbed one. Missing cases are left out (shown as "not run").
Reads pad/out/sensitivity2.json (env SENS_OUT) (nominal from its "ref" case, else from evolve.json), writes pad/Pad_Sensitivity.png."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
REF_KEY = "taper 0.000 + pins 0.050, springs 8 MPa / 0.3 mm"
# parameter group: (low case, high case), top to bottom in the order of pad_sensitivity.CASES
GROUPS = {
    "friction-material modulus": ("E_FM x0.5", "E_FM x2"),
    "carrier taper (+-0.005 mm)": ("taper -0.005", "taper 0.005"),
    "spring flat pressure (+-25 %)": ("spring 6", "spring 10"),
    "SMA pin stroke": ("pins 0.035", "pins 0.065"),
    "SMA As / Af": ("SMA -10 K", "SMA +10 K"),
    "disc coning": ("coning x0.7", "coning x1.3"),
}
LABELS = {"E_FM x0.5": "x0.5", "E_FM x2": "x2", "taper -0.005": "-0.005 mm", "taper 0.005": "+0.005 mm",
          "spring 6": "6 MPa", "spring 10": "10 MPa", "pins 0.035": "0.035 mm", "pins 0.065": "0.065 mm", "SMA -10 K": "-10 K", "SMA +10 K": "+10 K",
          "coning x0.7": "x0.7", "coning x1.3": "x1.3"}
LOW, HIGH = "#257de0", "#f47230"

path = os.path.join(OUT, os.environ.get("SENS_OUT", "sensitivity2.json"))
cases = json.load(open(path))["cases"] if os.path.exists(path) else {}
nom = {}
if "ref" in cases:
    nom = {"worst": cases["ref"]["worst"], "stop1": cases["ref"]["stop1"], "src": "ref case"}
else:
    evo = json.load(open(os.path.join(OUT, "evolve2.json")))["designs"][REF_KEY]
    s1 = next(s for s in evo["states"] if s["state"] == "stop 1")
    nom = {"worst": evo["worst"], "stop1": s1["p_max_over_mean"], "src": "evolve2.json (ref not run)"}


def swing(g, metric):
    vals = [cases[k][metric] for k in GROUPS[g] if k in cases]
    return max((abs(v - nom[metric]) for v in vals), default=-1.0)


fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
for ax, metric, title in ((axes[0], "worst", "worst peak / mean, 18 states"),
                          (axes[1], "stop1", "peak / mean, stop 1 (first hard stop from cold)")):
    order = sorted(GROUPS, key=lambda g: swing(g, metric))      # largest swing on top
    n0 = nom[metric]
    for y, g in enumerate(order):
        for k, col, dy in zip(GROUPS[g], (LOW, HIGH), (0.18, -0.18)):   # low value on the upper half-bar
            if k not in cases:
                continue
            v = cases[k][metric]
            ax.barh(y + dy, v - n0, left=n0, height=0.34, color=col, alpha=0.85)
            ax.text(v + (0.004 if v >= n0 else -0.004), y + dy, f"{LABELS[k]}: {v:.2f}", va="center",
                    ha="left" if v >= n0 else "right", fontsize=8)
        if not any(k in cases for k in GROUPS[g]):
            ax.text(n0, y, "  not run", va="center", fontsize=8, color="#888")
    ax.axvline(n0, color="#444", lw=1.2)
    ax.set_ylim(-0.6, len(order) - 0.4)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=9)
    ax.set_xlabel("peak / mean pad pressure (lower is better)")
    ax.set_title(f"{title}\nnominal {n0:.2f}", fontsize=10)
    ax.grid(axis="x", alpha=0.3)
    lo, hi = ax.get_xlim()
    pad = 0.25 * (hi - lo)
    ax.set_xlim(lo - pad, hi + pad)
fig.legend(handles=[Patch(color=LOW, label="low value"), Patch(color=HIGH, label="high value")],
           fontsize=8, loc="upper right", ncol=2)
fig.suptitle("Sensitivity of the chosen pad (flat carrier, 0.05 mm SMA pins, springs 8 MPa after 0.3 mm)", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "Pad_Sensitivity.png"), dpi=130)
print(f"nominal from {nom['src']}; cases plotted: {[k for k in LABELS if k in cases]}; "
      f"missing: {[k for k in LABELS if k not in cases]}")
