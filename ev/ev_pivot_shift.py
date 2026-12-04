"""Shut cascade: move the rear slat's pivot to the mid-chord of its trimmed blade and recompute the bar load.

The rear slat is cut short so it clears the slanted chute wall (ev_cad.py), so its blade runs x 819.5-846.85 mm
while its pivot sits on the 39 mm pitch at 837.5 mm. Moving a pivot needs no new flow solution: about a new point
P' the moment is Mz' = Mz + (Px - P'x) Fy - (Py - P'y) Fx, and only x moves here.
Reads cfd/slat_moments_CascadeShut_<speed>.json, writes cfd/slat_moments_CascadeShut_centred.json.
"""
import json
import math
import os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cfd")
SLAT_X0, SLAT_C, SLAT_T, GAP, RECESS, Y0, EXIT_ANGLE, CRANK = 623.0, 39.0, 4.0, 3.0, 2.0, 150.0, 40.0, 0.015

cx = SLAT_X0 + SLAT_C * 5.5
x0 = cx - (SLAT_C - GAP) / 2
x1 = min(cx + (SLAT_C - GAP) / 2, 857.0 - (RECESS + SLAT_T) / math.tan(math.radians(EXIT_ANGLE)) - GAP)
mid = 0.5 * (x0 + x1)
out = {"rear_slat_blade_mm": [x0, x1], "old_pivot_x_mm": cx, "new_pivot_x_mm": mid, "speeds": {}}
for s in (100, 130):
    d = json.load(open(os.path.join(D, f"slat_moments_CascadeShut_{s}.json")))
    sl = d["slats"][5]
    m_new = sl["Mz_Nm"] + (cx - mid) * 1e-3 * sl["Fy_N"]
    tot_old = d["sum_Mz_Nm"]
    tot_new = tot_old - sl["Mz_Nm"] + m_new
    out["speeds"][str(s)] = {"rear_Mz_old_Nm": sl["Mz_Nm"], "rear_Mz_new_Nm": m_new, "rear_Fy_N": sl["Fy_N"],
                             "sum_Mz_old_Nm": tot_old, "sum_Mz_new_Nm": tot_new,
                             "bar_force_old_N": tot_old / CRANK, "bar_force_new_N": tot_new / CRANK,
                             "rear_share_old": sl["Mz_Nm"] / tot_old, "rear_share_new": m_new / tot_new}
# open valve (40 deg): the same pivot move applied to the solved open blade. That blade is full-chord and centred on
# the old pivot, so this is an estimate of the open load, not a re-solved open geometry.
out["open_estimate"] = {}
for s in (100, 130):
    d = json.load(open(os.path.join(D, f"slat_moments_ExitCascade_{s}.json")))
    sl = d["slats"][5]
    m_new = sl["Mz_Nm"] + (cx - mid) * 1e-3 * sl["Fy_N"]
    tot_new = d["sum_Mz_Nm"] - sl["Mz_Nm"] + m_new
    out["open_estimate"][str(s)] = {"bar_force_old_N": d["bar_force_N"], "bar_force_new_N": tot_new / CRANK}
json.dump(out, open(os.path.join(D, "slat_moments_CascadeShut_centred.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
