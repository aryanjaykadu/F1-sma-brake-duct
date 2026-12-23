"""Plot the taper evolution: peak / mean pressure per stop state, current spring pad vs the evolved designs.
Reads pad/out/springfix.json and pad/out/evolve.json, writes pad/Pad_Evolve.png."""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
base = json.load(open(os.path.join(OUT, "springfix.json")))
evo = json.load(open(os.path.join(OUT, "evolve.json")))["designs"]

b = [s["SMA pins + springs 0.15 mm"]["p_max_over_mean"] for s in base["states"]]
labels = [s["state"] for s in base["states"]]
x = range(1, len(b) + 1)

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(x, b, "o-", color="#444", lw=2, label="spring pad, no taper, 0.08 mm pins (worst %.2f)" % max(b))
for key, style in (("taper 0.010 + pins 0.065", ("#1f6fd1", "s-")), ("taper 0.015 + pins 0.065", ("#2aa198", "^--")),
                   ("taper 0.020 + pins 0.065", ("#d17a1f", "d:"))):
    if key not in evo:
        continue
    v = [s["p_max_over_mean"] if isinstance(s, dict) else s for s in evo[key]["states"]]
    v = [float("nan") if (x_ is None or (isinstance(x_, float) and math.isnan(x_))) else x_ for x_ in v]
    ax.plot(x, v, style[1], color=style[0], lw=2 if "0.010" in key else 1.3,
            label="%s mm (worst %.2f)" % (key, max(y for y in v if y == y)))
ax.set_xticks(list(x))
ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
ax.set_xlabel("pad state")
ax.set_ylabel("peak / mean pad pressure (lower is better)")
ax.set_title("Pad evolution: a fixed 0.01 mm carrier taper lets the pins do less")
ax.grid(alpha=0.3)
ax.legend(fontsize=8)
fig.tight_layout()

fig.savefig(os.path.join(HERE, "Pad_Evolve.png"), dpi=130)
print("states:", labels)
