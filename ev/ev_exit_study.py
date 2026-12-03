"""Exit-valve study: mesh and solve ExitClosed and ExitRear at 100 and 130 km/h, one ANSYS session at a time."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "cfd")
MESH_ENV = {"S_CAR": "25", "S_FINE": "8", "S_MAX": "400"}


def run(script, env, log, ok):
    for attempt in range(3):
        t0 = time.time()
        with open(log, "w") as fh:
            subprocess.run([sys.executable, os.path.join(HERE, script)], cwd=HERE, env=dict(os.environ, **env),
                           stdout=fh, stderr=subprocess.STDOUT)
        if ok(t0):
            print(f"{os.path.basename(log)}: done in {(time.time() - t0) / 60:.0f} min", flush=True)
            return True
        print(f"{os.path.basename(log)}: attempt {attempt + 1} failed", flush=True)
        time.sleep(90)
    return False


for case in sys.argv[1:] or ("ExitRear", "ExitClosed"):
    mesh = os.path.join(D, f"EV_Front_{case}.msh.h5")
    if not os.path.exists(mesh):
        run("ev_mesh.py", dict(MESH_ENV, CASE=case), os.path.join(D, f"mesh_{case}.log"),
            lambda t0: os.path.exists(mesh) and os.path.getmtime(mesh) > t0)
        time.sleep(45)
    for speed in ("100", "130"):
        out = os.path.join(D, f"ev_aero_{case}_{speed}.json")
        run("ev_solve.py", {"CASE": case, "SPEED_KMH": speed, "ITER": os.environ.get("ITER", "900"),
                                     "COURANT": os.environ.get("COURANT", ""),
                                     "FIRST_ORDER": os.environ.get("FIRST_ORDER", "")}, os.path.join(D, f"solve_{case}_{speed}.log"),
            lambda t0: os.path.exists(out) and '"COMPLETED"' in open(out).read() and os.path.getmtime(out) > t0)
        time.sleep(45)
print("EXIT STUDY DONE", flush=True)
