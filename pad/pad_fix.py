"""Self-compensating brake pad, step 8: fixing the overcorrection after a hot run.

The duty check (pad_duty.py) showed the pad's peak pressure follows one curve of the mismatch between the disc's
tilt and the pins' stroke, and that the pins overcorrect after a hot run because they cool much more slowly than
the disc flattens. This script:
  1. fits that curve (peak / mean pressure against tilt - stroke) to the ANSYS duty results;
  2. for each pad construction, reads the transient pin temperatures (pad_thermal.py variants) for a new and a
     worn pad, and builds the states a pad must cope with: the peak of each of the 10 hard stops, and a light
     stop every 30 s through the cool-down;
  3. searches the alloy (transformation start and finish, and stroke) for the lowest worst-case peak pressure
     over all those states, new and worn together: one alloy must serve the pad's whole life.
The chosen designs are then checked in the ANSYS contact model (pad_duty.py with FIX=1).
Writes pad/out/fix.json and pad/Pad_Fix.png.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import pad_duty as pdu  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
CONSTRUCTIONS = {
    "standard pad": ("base_new", "base_worn"),
    "copper studs + 1 mm insulating shim": ("studs_new", "studs_worn"),
    "thermal probe pins": ("probe_new", "probe_worn"),
}
EXTRA = {"studs40_new": "copper studs (10 %), new pad only", "studs_new_noins": "copper studs, no shim, new pad"}
COOL_EVERY = 30.0


def mismatch_curve():
    d = json.load(open(os.path.join(OUT, "duty.json")))
    m, p = [], []
    for s in d["states"]:
        for k in ("plain", "graded", "retuned"):
            m.append(s["disc_tilt_mm"] - s[k]["stroke_mm"])
            p.append(s[k]["p_max_over_mean"])
    m, p = np.array(m), np.array(p)
    pos, neg = m >= 0, m < 0
    cp = np.polyfit(m[pos], p[pos], 2)
    cn = np.polyfit(np.r_[m[neg], 0.0], np.r_[p[neg], np.polyval(cp, 0.0)], 1)

    def f(x):
        x = np.asarray(x, float)
        return np.where(x >= 0, np.polyval(cp, x), np.polyval(cn, x))
    resid = p - f(m)
    return f, {"rms_error": float(np.sqrt(np.mean(resid ** 2))), "max_error": float(abs(resid).max()),
               "points": int(len(m))}


def tilt(coning, kind, t_disc):
    r, s = pdu.disc_profile(coning, kind, t_disc)
    return float(np.polyfit(r, s, 1)[0] * 55.0)


def states(tag, coning):
    th = json.load(open(os.path.join(OUT, f"thermal_{tag}.json")))
    h = th["history"]
    t = np.array(h["time_s"])
    td, tp = np.array(h["disc_face"]), np.array(h["pins_mid"])
    # a cold application (disc and pad at ambient): the pad must be flat, so a fixed tilt cannot win
    out = [{"state": "cold stop", "field": "braking", "disc_C": 20.0, "pins_C": float(tp[0])}]
    out += [{"state": f"stop {s['stop']}", "field": "braking", "disc_C": s["disc_face_peak_C"],
            "pins_C": s["pins_at_peak_C"]} for s in th["stops"]]
    t_last = th["stops"][-1]["time_s"]
    for tc in np.arange(t_last + COOL_EVERY, t.max() + 1e-6, COOL_EVERY):
        j = int(np.argmin(abs(t - tc)))
        out.append({"state": f"cool {tc - t_last:.0f} s", "field": "soak", "disc_C": float(td[j]),
                    "pins_C": float(tp[j])})
    for s in out:
        s["tilt_mm"] = tilt(coning, s["field"], s["disc_C"])
    return out, {"piston_max_C": float(max(h["piston_face"])), "pins_max_C": float(tp.max()),
                 "disc_max_C": float(td.max())}


def stroke(tp, a_s, a_f, s_max):
    return s_max * np.clip((tp - a_s) / (a_f - a_s), 0.0, 1.0)


def search(f, sts):
    tp = np.array([s["pins_C"] for s in sts])
    tl = np.array([s["tilt_mm"] for s in sts])
    best = None
    for a_s in np.arange(20.0, 200.1, 5.0):
        for width in np.arange(10.0, 160.1, 10.0):
            for s_max in np.arange(0.02, 0.1101, 0.005):
                pk = f(tl - stroke(tp, a_s, a_s + width, s_max))
                key = (round(float(pk.max()), 4), float(pk.mean()))
                if best is None or key < best[0]:
                    best = (key, float(a_s), float(a_s + width), float(s_max))
    (worst, mean), a_s, a_f, s_max = best
    plain = f(tl)
    return {"As": a_s, "Af": a_f, "stroke_mm": s_max, "worst": worst, "mean": mean,
            "plain_worst": float(plain.max()), "plain_mean": float(plain.mean())}


def main():
    coning = json.load(open(os.path.join(OUT, "coning.json")))
    f, fit = mismatch_curve()
    res = {"curve_fit": fit, "constructions": {}, "extra": {}}
    for name, tags in CONSTRUCTIONS.items():
        allst, info = [], {}
        for tag in tags:
            sts, inf = states(tag, coning)
            for s in sts:
                s["pad"] = tag
            allst += sts
            info[tag] = inf
        best = search(f, allst)
        per = {}
        for tag in tags:
            sub = [s for s in allst if s["pad"] == tag]
            tp = np.array([s["pins_C"] for s in sub])
            tl = np.array([s["tilt_mm"] for s in sub])
            pk = f(tl - stroke(tp, best["As"], best["Af"], best["stroke_mm"]))
            per[tag] = {"worst": float(pk.max()), "mean": float(pk.mean()), "plain_worst": float(f(tl).max()),
                        "states": [dict(s, stroke_mm=float(stroke(s["pins_C"], best["As"], best["Af"],
                                                                     best["stroke_mm"])), p_est=float(v))
                                   for s, v in zip(sub, pk)], **info[tag]}
        res["constructions"][name] = {"tags": tags, "design": best, "pads": per}
        print(name, json.dumps(best), {t: round(per[t]["worst"], 2) for t in tags},
              {t: round(info[t]["piston_max_C"]) for t in tags}, flush=True)
    for tag, label in EXTRA.items():
        if os.path.exists(os.path.join(OUT, f"thermal_{tag}.json")):
            sts, inf = states(tag, coning)
            res["extra"][tag] = {"label": label, "design": search(f, sts), **inf}
            print(tag, json.dumps(res["extra"][tag]), flush=True)
    json.dump(res, open(os.path.join(OUT, "fix.json"), "w"), indent=1)
    figure(res, f)


def figure(res, f):
    fig, ax = plt.subplots(1, 2, figsize=(13.5, 4.6))
    x = np.linspace(-0.08, 0.1, 200)
    d = json.load(open(os.path.join(OUT, "duty.json")))
    for s in d["states"]:
        for k in ("plain", "graded", "retuned"):
            ax[0].plot(s["disc_tilt_mm"] - s[k]["stroke_mm"], s[k]["p_max_over_mean"], "o", color="0.3", ms=4)
    ax[0].plot(x, f(x), "tab:blue", label="fit")
    ax[0].set_xlabel("Disc tilt - pin stroke [mm]   (< 0: overcorrected)")
    ax[0].set_ylabel("Peak / mean contact pressure")
    ax[0].set_title(f"ANSYS duty results collapse onto one curve (rms error {res['curve_fit']['rms_error']:.3f})",
                    fontsize=9.5)
    ax[0].grid(alpha=0.3)
    cols = {"base_new": "tab:red", "base_worn": "salmon", "studs_new": "tab:orange", "studs_worn": "gold",
            "probe_new": "tab:green", "probe_worn": "yellowgreen"}
    for name, c in res["constructions"].items():
        for tag, pad in c["pads"].items():
            sts = pad["states"]
            ax[1].plot(range(len(sts)), [s["p_est"] for s in sts], "o-", ms=3, color=cols.get(tag, "k"),
                       label=f"{name}, {'new' if 'new' in tag else 'worn'} pad (worst {pad['worst']:.2f})")
    any_c = next(iter(res["constructions"].values()))
    labs = [s["state"] for s in next(iter(any_c["pads"].values()))["states"]]
    ax[1].set_xticks(range(len(labs)), labs, rotation=70, fontsize=7)
    ax[1].set_ylabel("Peak / mean pressure, best alloy for each pad")
    ax[1].grid(alpha=0.3)
    ax[1].legend(fontsize=7)
    ax[1].set_title("10 hard stops, then a light stop every 30 s while cooling", fontsize=9.5)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Pad_Fix.png"), dpi=150)


if __name__ == "__main__":
    main()
