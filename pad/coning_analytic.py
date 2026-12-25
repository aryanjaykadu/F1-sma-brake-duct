"""Closed-form / semi-analytical check of the thermal coning computed by pad_coning.py (no ANSYS needed).

The disc is split into three classical structural elements joined at two circles:

  friction ring   annulus b = 110 .. c = 165 mm, cheeks 9 | vanes 10 (0.3 E) | cheek 9, centroid z_c = 14 mm.
                  In plane: Lame / Timoshenko-Goodier plane-stress annulus (free thermal growth u(b) = alpha b T_mean,
                  inner-edge radial stiffness from Lame).  Out of plane: rigid-section ring rotation phi about its
                  centroid circle (Biezeno-Grammel / Roark "ring under uniformly distributed twisting moment"),
                  rotational stiffness K = 2 pi * int E (z - z_c)^2 / r dA.
  hat wall        thin cylinder a = 101 mm (mid-wall), t = 6 mm, length L from the ring joint (z = 28) to the
                  flange mid-plane (z = 69.5).  Timoshenko "Theory of Plates and Shells" ch. 15, axisymmetric
                  cylinder:  D w'''' + (E t / a^2) w = (E t / a) alpha T(z).  T(z) is linear in z so the particular
                  solution w_p = alpha a T(z) is exact and stress-free; the homogeneous (edge) part is the exact
                  4-function e^{+-bx}(cos, sin) solution.  Strain energy of the shell = energy of the homogeneous part.
  flange          annular plate b_f = 70 (bolt-band edge, clamped: w = w' = 0) .. a, h = 7 mm, carrying the
                  through-thickness temperature difference of the field (thermal curvature kappa_T = alpha dT / h).
                  Exact axisymmetric plate solution w = A + B r^2 + C ln r.  In plane: Lame annulus 35 .. 104.

Joints:
  'hinge'  -- what pad_coning.py currently builds: hat wall (r 98-104, z 28-66) and neck (r 104-110, z 19-28)
              touch at ONE node, (r, z) = (104, 28) mm, so the joint transmits radial force but no moment.
  'rigid'  -- the intended geometry (docstring of pad_coning.py: hat wall z 19-73): hat wall welded to the neck along
              r = 104, z 19-28, so the hat end rotates with the ring (w'(0) = -phi).

Total potential energy is quadratic in the joint unknowns [u_b, phi, u_f, theta_f, (w'(0) for the hinge)];
it is minimised exactly (linear solve).  Coning tilt across the pad = phi * (165 - 110).

Run:  venv\\Scripts\\python.exe pad\\coning_analytic.py      -> prints a table, writes pad/out/coning_analytic.json
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
E, NU, ALPHA, T_REF = 110e3, 0.26, 12.0e-6, 20.0          # N/mm^2, -, 1/K, C  (as pad_coning.py)
VANE = 0.30
B_RING, C_RING = 110.0, 165.0
A_HAT, T_HAT = 101.0, 6.0
Z_TOP, Z_FL = 28.0, 69.5                                   # hat joint / flange mid-plane
L_HAT = Z_FL - Z_TOP
B_FL, A_FL_IN, H_FL = 70.0, 35.0, 7.0                      # flange: clamp edge, inner radius, thickness
PAD = C_RING - B_RING


def field(r, z, t, kind):
    """Copy of pad_coning.field (kept local so this file runs without ansys installed)."""
    if r < 104.0 or (r < B_RING and z > 19.0):
        f = min(max((z - 19.0) / (73.0 - 19.0), 0.0), 1.0)
        hi, lo = (t, 0.3 * t) if kind == "soak" else (0.6 * t, 0.2 * t)
        return hi + f * (lo - hi)
    if kind == "soak":
        return t
    rad = 0.85 + 0.15 * min(max((r - B_RING) / (C_RING - B_RING), 0.0), 1.0)
    if 9.0 < z < 19.0:
        return 0.6 * t * rad
    d = z if z <= 9.0 else 28.0 - z
    return t * rad * (1.0 - 0.3 * min(d, 9.0) / 9.0)


def ewt(z):
    return VANE if 9.0 < z < 19.0 else 1.0


# ---------------------------------------------------------------- ring
def ring_props(t, kind, hinge):
    zs = np.linspace(0.0, 28.0, 561)[:-1] + 0.025
    rs = np.linspace(B_RING, C_RING, 1101)[:-1] + 0.025
    w = np.array([ewt(z) for z in zs])
    h_eff = w.sum() * 0.05                                         # = 21 mm
    # E-weighted z-mean temperature rise at each r, then area mean -> u_free(b) = alpha b Tbar (Timoshenko-Goodier)
    tz = np.array([[field(r, z, t, kind) - T_REF for z in zs] for r in rs])
    t_r = (tz * w).sum(1) / w.sum()
    t_bar = 2.0 * np.trapezoid(t_r * rs, rs) / (C_RING ** 2 - B_RING ** 2)
    u_free = ALPHA * B_RING * t_bar
    k_in = E * h_eff / (B_RING * ((C_RING ** 2 + B_RING ** 2) / (C_RING ** 2 - B_RING ** 2) + NU))  # N/mm per mm
    # rigid cross-section = ring + neck (r neck_r0..110, z 19..28).  Centroid z_c is E dA weighted, so a uniform
    # temperature gives no twist; twisting stiffness (per radian, /2 pi) = int E (z - z_c)^2 / r dA
    neck_r0 = 104.0 if hinge else 98.0
    zn = np.linspace(19.0, 28.0, 181)[:-1] + 0.025
    a_ring, a_neck = (C_RING - B_RING) * w.sum() * 0.05, (B_RING - neck_r0) * 9.0
    z_c = ((C_RING - B_RING) * (w * zs).sum() * 0.05 + a_neck * 23.5) / (a_ring + a_neck)
    k_rot = E * np.log(C_RING / B_RING) * ((w * (zs - z_c) ** 2).sum() * 0.05)
    k_rot += E * np.log(B_RING / neck_r0) * ((zn - z_c) ** 2).sum() * 0.05
    # thermal twist: U contains +2 pi phi * int E alpha T (z - z_c) dA
    m_t = E * ALPHA * np.trapezoid(((tz * w) * (zs - z_c)).sum(1) * 0.05, rs)
    rn = np.linspace(neck_r0, B_RING, 61)
    tn = np.array([[field(r, z, t, kind) - T_REF for z in zn] for r in rn])
    m_t += E * ALPHA * np.trapezoid((tn * (zn - z_c)).sum(1) * 0.05, rn)
    t_neck = np.mean([field(107.0, z, t, kind) - T_REF for z in zn])
    return dict(u_free=u_free, k_in=k_in, k_rot=k_rot, m_t=m_t, t_neck=t_neck, t_bar=t_bar, z_c=z_c)


# ---------------------------------------------------------------- hat (exact cylinder edge solution)
def hat_stiffness():
    d = E * T_HAT ** 3 / (12 * (1 - NU ** 2))
    kf = E * T_HAT / A_HAT ** 2
    beta = (3 * (1 - NU ** 2) / (A_HAT ** 2 * T_HAT ** 2)) ** 0.25
    x = np.linspace(0.0, L_HAT, 4001)

    def basis(x):
        em, ep, c, s = np.exp(-beta * x), np.exp(beta * (x - L_HAT)), np.cos(beta * x), np.sin(beta * x)
        f = np.array([em * c, em * s, ep * c, ep * s])
        # derivatives (analytic)
        f1 = beta * np.array([em * (-c - s), em * (c - s), ep * (c - s), ep * (s + c)])
        f2 = beta ** 2 * np.array([em * (2 * s), em * (-2 * c), ep * (-2 * s), ep * (2 * c)])
        return f, f1, f2

    f, f1, f2 = basis(x)
    g = np.empty((4, 4))
    for i in range(4):
        for j in range(4):
            g[i, j] = 2 * np.pi * A_HAT * np.trapezoid(d * f2[i] * f2[j] + kf * f[i] * f[j], x)
    f0, f10, _ = basis(np.array([0.0]))
    fl, f1l, _ = basis(np.array([L_HAT]))
    bmat = np.array([f0[:, 0], f10[:, 0], fl[:, 0], f1l[:, 0]])   # edge values [w0, w0', wL, wL'] = B c
    binv = np.linalg.inv(bmat)
    return binv.T @ g @ binv, beta, d


def hat_particular(t, kind):
    tz = lambda z: field(100.0, z, t, kind) - T_REF          # noqa: E731  hat wall temperature rise
    slope = (tz(Z_FL) - tz(Z_TOP)) / L_HAT
    return np.array([ALPHA * A_HAT * tz(Z_TOP), ALPHA * A_HAT * slope, ALPHA * A_HAT * tz(Z_FL), ALPHA * A_HAT * slope])


# ---------------------------------------------------------------- flange plate
def flange_props(t, kind):
    d = E * H_FL ** 3 / (12 * (1 - NU ** 2))
    t_top, t_bot = field(100.0, 66.0, t, kind), field(100.0, 73.0, t, kind)
    kap_t = ALPHA * (t_top - t_bot) / H_FL                    # hot side at low z -> dish opening to +z
    t_mid = 0.5 * (t_top + t_bot) - T_REF
    r = np.linspace(B_FL, A_HAT, 2001)

    def energy(bcoef):                                        # w = A + B r^2 + C ln r,  C = -2 B b^2 (clamped)
        c = -2 * bcoef * B_FL ** 2
        kr = 2 * bcoef - c / r ** 2
        kt = 2 * bcoef + c / r ** 2
        e = d * ((kr - kap_t) ** 2 + (kt - kap_t) ** 2 + 2 * NU * (kr - kap_t) * (kt - kap_t))
        return 0.5 * 2 * np.pi * np.trapezoid(e * r, r)

    theta_per_b = 2 * (A_HAT - B_FL ** 2 / A_HAT)            # theta(a) = w'(a) per unit B
    # quadratic in theta: U = 1/2 k (theta - theta0)^2 + const
    u0, up, um = energy(0.0), energy(1e-6), energy(-1e-6)
    kb = (up + um - 2 * u0) / 1e-12
    gb = (up - um) / 2e-6
    k_theta = kb / theta_per_b ** 2
    theta0 = -gb / kb * theta_per_b
    k_in = E * H_FL / (A_HAT * ((A_HAT ** 2 + A_FL_IN ** 2) / (A_HAT ** 2 - A_FL_IN ** 2) - NU))
    return dict(k_theta=k_theta, theta0=theta0, k_in=k_in, u_free=ALPHA * t_mid * A_HAT, kap_t=kap_t)


# ---------------------------------------------------------------- assemble and minimise
def solve(t, kind, joint):
    hinge = joint == "hinge"
    ring = ring_props(t, kind, hinge)
    ks, beta, dh = hat_stiffness()
    dp = hat_particular(t, kind)
    fl = flange_props(t, kind)
    r_join = 104.0 if hinge else A_HAT
    nq = 5 if hinge else 4                                    # q = [u_b, phi, u_f, theta_f, (w0')]

    def edge(q):
        u_b, phi, u_f, th_f = q[:4]
        w0 = u_b - ALPHA * ring["t_neck"] * (B_RING - r_join) - phi * (Z_TOP - ring["z_c"])
        w0p = q[4] if hinge else -phi
        return np.array([w0, w0p, u_f, -th_f])

    def energy(q):
        dh_ = edge(q) - dp
        u = 0.5 * dh_ @ ks @ dh_
        u += 0.5 * 2 * np.pi * B_RING * ring["k_in"] * (q[0] - ring["u_free"]) ** 2
        u += 0.5 * 2 * np.pi * ring["k_rot"] * q[1] ** 2 + 2 * np.pi * ring["m_t"] * q[1]
        u += 0.5 * 2 * np.pi * A_HAT * fl["k_in"] * (q[2] - fl["u_free"]) ** 2
        u += 0.5 * 2 * np.pi * A_HAT * fl["k_theta"] / (2 * np.pi * A_HAT) * (q[3] - fl["theta0"]) ** 2
        return u

    # energy is exactly quadratic: build Hessian / gradient by central differences and solve
    h = 1e-4
    q0 = np.zeros(nq)
    hess = np.empty((nq, nq))
    grad = np.empty(nq)
    for i in range(nq):
        ei = np.eye(nq)[i] * h
        grad[i] = (energy(q0 + ei) - energy(q0 - ei)) / (2 * h)
        for j in range(nq):
            ej = np.eye(nq)[j] * h
            hess[i, j] = (energy(q0 + ei + ej) - energy(q0 + ei - ej) - energy(q0 - ei + ej) + energy(q0 - ei - ej)) / (4 * h * h)
    q = np.linalg.solve(hess, -grad)
    return dict(phi_rad=float(q[1]), coning_deg=float(np.degrees(q[1])), tilt_mm=float(q[1] * PAD),
                u_b=float(q[0]), u_b_free=float(ring["u_free"]), hat_top_w=float(edge(q)[0]),
                hat_top_rot=float(-edge(q)[1]), flange_rot=float(q[3]), beta_per_mm=float(beta),
                beta_L=float(beta * L_HAT), ring_k_rot=float(ring["k_rot"]), ring_t_bar=float(ring["t_bar"]), z_c=float(ring["z_c"]))


def main():
    fe = {}
    fe_path = os.path.join(HERE, "out", "coning.json")
    if os.path.exists(fe_path):
        fe = json.load(open(fe_path))["cases"]
    out = {}
    print(f"{'case':<14}{'joint':<7}{'phi [deg]':>10}{'tilt [mm]':>11}{'FE in':>9}{'FE out':>9}{'hat rot':>10}")
    for kind in ("soak", "braking"):
        for t in (150.0, 300.0, 500.0):
            name = f"{kind}_{t:.0f}"
            for joint in ("hinge", "rigid"):
                r = solve(t, kind, joint)
                out.setdefault(name, {})[joint] = r
                fi = fe.get(name, {}).get("inboard", {}).get("tilt_mm_over_pad", float("nan"))
                fo = fe.get(name, {}).get("outboard", {}).get("tilt_mm_over_pad", float("nan"))
                print(f"{name:<14}{joint:<7}{r['coning_deg']:>10.4f}{r['tilt_mm']:>11.4f}{fi:>9.4f}{fo:>9.4f}"
                      f"{np.degrees(r['hat_top_rot']):>10.4f}")
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "out", "coning_analytic.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
