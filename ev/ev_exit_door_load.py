"""Pressure load on the exit door when shut, and the same load on a pressure-balanced louver cascade.

Shut door: inside the sealed chute the air sits near stagnation (Cp_in ~ +1.0), outside under the floor it is at
suction (Cp_out -0.0 .. -0.3). Uniform load on a door hinged on one edge: M = dp * A * L / 2.
Balanced cascade: N slats pivoting at mid-chord; a uniform load gives no moment, so only the chordwise pressure
gradient is left, taken as 20 % of dp varying linearly across each chord: M = 0.2 dp * b * c^2 / 12 per slat.
"""
import json
import os

RHO, L, B, CRANK, F_SMA = 1.225, 0.234, 0.446, 0.020, 3 * 19.6
out = {}
for kmh in (100, 130):
    q = 0.5 * RHO * (kmh / 3.6) ** 2
    rows = {}
    for cp_out in (0.0, -0.3):
        dp = q * (1.0 - cp_out)
        m_door = dp * L * B * L / 2
        n, c = 6, L / 6
        m_casc = n * 0.2 * dp * B * c ** 2 / 12
        rows[f"cp_out_{cp_out}"] = {"dp_Pa": dp, "door_force_N": dp * L * B, "door_moment_Nm": m_door,
                                    "door_crank_force_N": m_door / CRANK, "cascade_moment_Nm": m_casc,
                                    "cascade_crank_force_N": m_casc / CRANK}
    out[kmh] = rows
out["sma_pack_force_N"] = F_SMA
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cad", "ev_exit_door_load.json"), "w"),
          indent=1)
for kmh in (100, 130):
    for k, r in out[kmh].items():
        print(kmh, k, {a: round(b, 2) for a, b in r.items()})
print("SMA pack", F_SMA, "N")
