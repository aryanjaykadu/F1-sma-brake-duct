"""Aerodynamic moment on each cascade slat about its pivot, from a solved case (pressure + shear, Fluent moment report).

Usage: CASE=ExitCascade|CascadeShut  SPEED_KMH=100   (reads cfd/EV_<CASE>_<speed>.cas.h5 + .dat.h5)
Writes cfd/slat_moments_<CASE>_<speed>.json. Moments are about +Z for the half-span slat in the half-car model,
doubled for the full 446 mm slat. Positive Mz turns the front edge down (shuts); the valve opens with negative Mz.
The six slats are joined by one link bar on 15 mm cranks, so the bar load is the sum of the six moments / 15 mm.
"""
import json
import os
import sys
import time

import ansys.fluent.core as pyfluent

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "cfd")
CASE = os.environ.get("CASE", "ExitCascade")
SPEED = float(os.environ.get("SPEED_KMH", "100"))
TAG = f"{CASE}_{SPEED:.0f}"
X0, PITCH, N, CRANK = 0.623, 0.039, 6, 0.015
PIVOT_Y = 0.154 if CASE == "CascadeShut" else 0.152       # shut slats are recessed 2 mm, y 152-156 (ev_cad.py)


def launch():
    for i in range(5):
        try:
            return pyfluent.launch_fluent(mode=pyfluent.FluentMode.SOLVER, precision=pyfluent.Precision.DOUBLE,
                                          dimension=pyfluent.Dimension.THREE, processor_count=4, cwd=D)
        except Exception as exc:  # noqa: BLE001
            print("launch retry", i + 1, type(exc).__name__, flush=True)
            time.sleep(60)
    sys.exit("launch failed")


def value(rd, name):
    v = rd.compute(report_defs=[name])[0][name]
    return float(v[0] if isinstance(v, (list, tuple)) else v)


s = launch()
out = {"case": CASE, "speed_kmh": SPEED, "pivot_y_m": PIVOT_Y, "slats": []}
try:
    st = s.settings
    st.file.read_case_data(file_name=os.path.join(D, f"EV_{TAG}.cas.h5"))
    rd = st.solution.report_definitions
    walls = [w for w in st.setup.boundary_conditions.wall.get_object_names() if w.startswith("slat")]
    print("SLAT WALLS", walls, flush=True)
    groups = {k: [] for k in range(N)}
    for w in walls:
        nm = f"cx-{w}"[:40]
        rd.surface.create(nm)
        rd.surface[nm].report_type = "surface-areaavg"
        rd.surface[nm].field = "x-coordinate"
        rd.surface[nm].surface_names = [w]
        k = int((value(rd, nm) - X0) // PITCH)
        groups[min(max(k, 0), N - 1)].append(w)
    for k, zs in groups.items():
        cx = X0 + PITCH * (k + 0.5)
        for nm, kind, extra in ((f"mz-{k}", "moment", {"mom_center": [cx, PIVOT_Y, 0.0], "mom_axis": [0.0, 0.0, 1.0]}),
                                (f"fy-{k}", "force", {"force_vector": [0.0, 1.0, 0.0]})):
            coll = getattr(rd, kind)
            coll.create(nm)
            coll[nm].zones = zs
            for a, v in extra.items():
                setattr(coll[nm], a, v)
            if kind == "moment":
                try:
                    coll[nm].report_output_type = "Moment"
                except Exception as exc:  # noqa: BLE001
                    print("output type", exc, flush=True)
        mz, fy = 2 * value(rd, f"mz-{k}"), 2 * value(rd, f"fy-{k}")
        out["slats"].append({"k": k, "pivot_x_m": cx, "zones": zs, "Mz_Nm": mz, "Fy_N": fy})
        print("SLAT", k, round(mz, 4), "N m", round(fy, 2), "N", flush=True)
    tot = sum(sl["Mz_Nm"] for sl in out["slats"])
    out["sum_Mz_Nm"] = tot
    out["bar_force_N"] = tot / CRANK
    out["status"] = "COMPLETED"
except Exception as exc:  # noqa: BLE001
    out["status"] = f"FAILED: {exc}"
    print("FAILED", exc, flush=True)
finally:
    s.exit()
json.dump(out, open(os.path.join(D, f"slat_moments_{TAG}.json"), "w"), indent=1)
print("RESULT", json.dumps({k: v for k, v in out.items() if k != "slats"}), flush=True)
