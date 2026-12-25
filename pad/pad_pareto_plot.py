"""Pressure evenness vs added piston travel for every design in out/evolve2.json -> Pad_Pareto.png.

Two travel measures, both from the linear soft-layer spring law of pad_contact.py (closes after SPRING_D):
  left   added travel at the hardest stop of the duty cycle: SPRING_D x min(1, p_max / SPRING_P), p_max = 4 MPa
  right  full spring travel SPRING_D, reached in any stop at or above SPRING_P (e.g. a panic stop)
Three families: disc springs only, springs + ground carrier taper, springs + SMA pins (any taper). Steps join each
family's Pareto front (best worst-ratio at or below each travel). Designs whose clamp-force search missed the target
by more than TOL in any state are left out and listed.
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "out", "evolve2.json")))["designs"]
TOL = 0.005

FAM = {"springs only": ("#257de0", "s"), "springs + ground taper": ("#f47230", "^"), "springs + SMA pins": ("#00b894", "o")}
pts = {k: {"op": [], "full": []} for k in FAM}
plain_best, excluded, n_used = math.inf, [], 0
for key, v in d.items():
    if v.get("esize_mm", 0.5) != 0.5:
        continue
    if any(abs((s.get("force_ratio") or 0) - 1.0) > TOL for s in v["states"]):
        excluded.append(key)
        continue
    n_used += 1
    P, D = v.get("spring_p_MPa") or 0.0, v.get("spring_d_mm") or 0.0
    pmax = max(s["p_mean_MPa"] for s in v["states"])
    if P <= 0:
        if v["pin_stroke_mm"] == 0:
            plain_best = min(plain_best, v["worst"])
        continue
    fam = "springs + SMA pins" if v["pin_stroke_mm"] > 0 else ("springs + ground taper" if v["taper_mm"] > 0 else "springs only")
    pts[fam]["op"].append((D * min(1.0, pmax / P), v["worst"], key))
    pts[fam]["full"].append((D, v["worst"], key))


def front(p):
    out, best = [], math.inf
    for x, y, _ in sorted(p):
        if y < best - 1e-9:
            out.append((x, y))
            best = y
    return out


fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=200, sharey=True)
for ax, m, xl, xmax in ((axes[0], "op", "added piston travel per pad at the hardest stop (4 MPa), mm", 0.52),
                        (axes[1], "full", "full spring travel per pad (any stop at or above the flat pressure), mm", 0.52)):
    for fam, (col, mk) in FAM.items():
        p = pts[fam][m]
        ax.scatter([q[0] for q in p], [q[1] for q in p], s=30, marker=mk, color=col, edgecolor="white", linewidth=1.0,
                   alpha=0.45, zorder=2)
        f = front(p)
        if f:
            xs = [q[0] for q in f] + [xmax]
            ys = [q[1] for q in f] + [f[-1][1]]
            ax.step(xs, ys, where="post", color=col, lw=2, zorder=3)
            ax.scatter([q[0] for q in f], [q[1] for q in f], s=46, marker=mk, color=col, edgecolor="white",
                       linewidth=1.2, zorder=4, label=fam)
    ax.axhline(1.0, color="#999999", lw=0.8, ls=":")
    ax.text(xmax - 0.01, 1.01, "uniform pressure", color="#666666", fontsize=7.5, ha="right", va="bottom")
    ax.set_xlim(0, xmax)
    ax.set_ylim(0.95, 2.75)
    ax.set_xlabel(xl, fontsize=8.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#999999")
    ax.tick_params(colors="#666666", labelsize=8)
    ax.grid(True, color="#e6e6e6", lw=0.6, zorder=0)
axes[0].set_ylabel("worst peak / mean pad pressure (18 states)")
axes[0].legend(frameon=False, fontsize=8, loc="upper right")
if plain_best < math.inf:
    axes[0].text(0.01, 2.70, f"no springs (0 mm): best ground taper {plain_best:.2f}, off scale", fontsize=7.5,
                 color="#666666", va="center")
fig.tight_layout()
out = os.path.join(HERE, "Pad_Pareto.png")
fig.savefig(out)
print(out, f"designs used {n_used}, excluded {len(excluded)}: {excluded}")
for m in ("op", "full"):
    for fam in FAM:
        print(m, fam, [(round(x, 3), round(y, 2)) for x, y in front(pts[fam][m])])
