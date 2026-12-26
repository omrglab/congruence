"""Belt-width / run-current sweep for both axes, using the stored FEA springs (out/stiffness.txt).
Same chain as stiffness_fea.main(): rotor -k_m(ground)- -k_b- hub/yoke -k_struct- load. Plain ASA.
Belt EA scaled linearly with width from the 9 mm baseline (generic glass-fibre 2GT, Gates 2GT data
derated 0.82 at every width = conservative for the wider belts)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
import assembly as A, params as P, parts_db as DB
from stiffness_fea import chain_modes

K_YOKE, K_CART = 532.0, 245.6            # N.m/rad per GPa, out/stiffness.txt (designed joints)
E, S = 2.1, 1.0                          # plain ASA GPa, density scale vs CAD (CAD already plain ASA)
R = A.R
J = lambda parts, ax: sum(A.inertia(p, ax) for p in parts)
cart = [p for p in R.by("tilt") if p.name.startswith("mirror")]
hub = [p for p in R.by("tilt") if not p.name.startswith("mirror")]
Jy, Jtz = J(R.by("yoke"), (0, 0, 1)), J(R.by("tilt"), (0, 0, 1))
Jh, Jc = J(hub, (1, 0, 0)), J(cart, (1, 0, 0))


def drive(N, pd_out, span, m, cur, w):
    k_m = 50 * m["torque_nm"] * cur * N ** 2
    J_r = m["rotor_gcm2"] * 1e-7 * N ** 2
    EA = 18000 * (w / 25.4) * 0.82 * 4.448
    k_b = 2 * EA / (span / 1000) * (pd_out / 2000) ** 2
    return k_m, J_r, k_b


def pan(w, cur=P.PAN_RUN_CURRENT):
    k_m, J_r, k_b = drive(7.5, P.PAN_PD_L, P.PAN_C, DB.NEMA17_48, cur, w)
    return chain_modes([J_r, Jy, Jtz], [k_b, K_YOKE * E], k_m)[0], k_m, k_b


def tilt(w, cur=0.75):
    k_m, J_r, k_b = drive(5.0, P.TILT_PD_L, P.TILT_C, DB.TILT_MOTOR, cur, w)
    return chain_modes([J_r, Jh, Jc], [k_b, K_CART * E], k_m)[0], k_m, k_b


if __name__ == "__main__":
    print(f"pan motor {DB.NEMA17_48['amps']} A rated, run {P.PAN_RUN_CURRENT:.0%};"
          f" tilt motor {DB.TILT_MOTOR['amps']} A rated, run 75%")
    for w in (6, 9, 10, 12, 15):
        f, km, kb = pan(w)
        ft, kmt, kbt = tilt(w)
        print(f"  belt {w:>2} mm: pan {f:5.1f} Hz (k_m {km:5.0f} k_b {kb:5.0f})   "
              f"tilt {ft:5.1f} Hz (k_m {kmt:4.0f} k_b {kbt:4.0f})")
    for cur in (0.75, 0.85, 0.90, 1.0):
        print(f"  pan current {cur:.0%}: 9 mm {pan(9, cur)[0]:5.1f} Hz, 10 mm {pan(10, cur)[0]:5.1f} Hz,"
              f" 15 mm {pan(15, cur)[0]:5.1f} Hz")
    for cur in (0.75, 0.85):
        print(f"  tilt current {cur:.0%}: 9 mm {tilt(9, cur)[0]:5.1f} Hz, 10 mm {tilt(10, cur)[0]:5.1f} Hz")
    print(f"  pan with infinitely stiff belt: {chain_modes([drive(7.5, P.PAN_PD_L, P.PAN_C, DB.NEMA17_48, P.PAN_RUN_CURRENT, 9)[1], Jy, Jtz], [1e9, K_YOKE * E], drive(7.5, P.PAN_PD_L, P.PAN_C, DB.NEMA17_48, P.PAN_RUN_CURRENT, 9)[0])[0]:.1f} Hz")
