"""Full unit assembly: M1 skeleton/envelopes + detailed modules as they are done (M2 pan module).
Run: ~/.venvs/v4cad/Scripts/python.exe assembly.py  [--render]"""
import math, sys, os
from build123d import Box, Cylinder, Pos, Rot
import params as P
import envelopes as E
from lib import (Registry, cyl_x, cyl_z, tube_z, nema17, gt2_pulley, bearing, belt_loop, on_plane,
                 hollow_box, mass_kg, inertia, interference, export_assembly, render, MIN_, MAX_, C)

OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)
R = Registry()
ROT_X = Rot(0, 90, 0)          # local +Z -> global +X

# ============================================================ mirror cartridge (tilt group)
import mirror_module
mirror_module.add(R)
R.add("pulley 80T", Pos(P.TILT_BELT_X, 0, 0) * ROT_X * gt2_pulley(80, P.STUB_D, 25, False), "metal", "tilt",
      mass_g=32)

# ============================================================ yoke (pan group)
import yoke_module
yoke_module.add(R)
import parts_db as DB
from pan_module import nema17_real
R.add("tilt motor", Pos(P.TILT_MOTOR_FACE_X, 0, P.TILT_MOTOR_Z) * ROT_X * nema17_real(False, DB.TILT_MOTOR),
      "motor", "yoke", mass_g=DB.TILT_MOTOR["mass"])
R.add("pulley 16T tilt", Pos(P.TILT_BELT_X, 0, P.TILT_MOTOR_Z) * ROT_X * gt2_pulley(16, 5, 16, True),
      "metal", "yoke", mass_g=9)
R.add("belt tilt 264", on_plane(belt_loop(P.TILT_PD_L, P.TILT_PD_S, P.TILT_MOTOR_Z), (P.TILT_BELT_X, 0, 0),
                                (0, 1, 0), (1, 0, 0)), "belt", "yoke", mass_g=5)
for s, nm in ((1, "drive"), (-1, "passive")):
    R.add(f"626 {nm}", Pos(s * P.TILT_BRG_X, 0, 0) * ROT_X * bearing(*P.BRG_TILT), "brg", "yoke", mass_g=8)
import boards
R.add("yoke board", boards.placed("yoke", (yoke_module.YB_BOARD["c"][0], yoke_module.YB_BOARD["back_y"],
                                           yoke_module.YB_BOARD["c"][1]), (1, 0, 0), (0, -1, 0)), "pcb", "yoke",
      mass_g=15)
_YO = (yoke_module.YB_BOARD["c"][0], yoke_module.YB_BOARD["back_y"], yoke_module.YB_BOARD["c"][1])
R.add("yoke board components", boards.zones_placed("yoke", _YO, (1, 0, 0), (0, -1, 0), skip=(1,)), "pcb", "yoke",
      mass_g=30)   # StepStick+heatsink 8, sockets 7, connectors 5, 5 V module 4, chips/resistors/caps 8
from build123d import Location as _Loc, Plane as _Pl
R.add("RP2350 board yoke (Pico 2 footprint)", _Loc(_Pl(origin=_YO, x_dir=(1, 0, 0), z_dir=(0, -1, 0))) * boards.pico2(9.5, 0.0),
      "pcb", "yoke", mass_g=4)

# ============================================================ pan module (M2, detailed)
import pan_module
PAN_PARTS = pan_module.add(R)

# ============================================================ base (M3, detailed)
import base_module
BASE_PARTS = base_module.add(R)
import fasteners
fasteners.add(R)                      # every screw / insert / nut not modelled by its own module

# ============================================================ keep-outs
R.add("KO mirror sweep", cyl_x(P.R_MIRROR_SWEEP, 2 * P.CARRIER_HALF_X, -P.CARRIER_HALF_X), "keepout", "keepout",
      rho=0)
R.add("KO yoke sweep", cyl_z(P.R_YOKE_SWEEP_MAX, P.ARM_TOP_Z - P.CROSSBAR_BOT_Z, P.ARM_TOP_Z), "keepout",
      "keepout", rho=0)

# ============================================================ checks
PRESS_FITS = {("pan motor 48mm dual", "encoder cap"),          # deliberate: 4 crush ribs, 0.25 a side
              ("626 drive", "yoke body (printed)"), ("626 passive", "yoke body (printed)"),   # 6 crush ribs, 0.1 a side
              ("light ring foam seal", "base tub"),                                     # foam, compressed
              ("tilt magnet", "magnet cap (printed)")}                                  # magnet press-fit pocket


def report():
    out = []
    pr = out.append
    pr("== geometry")
    pr(f"tilt belt {P.TILT_BELT_L:.0f}: C={P.TILT_C:.2f}  motor axis z={P.TILT_MOTOR_Z:.1f}")
    pr(f"pan  belt {P.PAN_BELT_L:.0f}: C={P.PAN_C:.2f}")
    pr(f"height: arm top {P.ARM_TOP_Z:.1f} .. ground {P.GROUND_Z:.1f} = {P.ARM_TOP_Z - P.GROUND_Z:.1f} mm;"
       f" base {P.BASE_TOP_Z - P.BASE_BOT_Z:.1f} mm (+{P.FOOT_CLEAR:.0f} feet); gimbal centre"
       f" {-P.GROUND_Z:.1f} mm above floor; columns 3x M10 stud {P.STUD_L} (need {P.STUD_NEED:.1f})")
    solid = [p for p in R if p.group != "keepout" and not p.printed]
    ignore = [("stub shaft drive", "mirror carrier"), ("stub shaft passive", "mirror carrier")]
    hits = interference(solid, ignore)
    pr(f"== interference (purchased/metal parts): {'NONE' if not hits else ''}")
    for h in hits:
        pr(f"   CLASH {h[0]} x {h[1]}: {h[2]} mm3")
    nm0 = {p.name: p for p in R}
    shells = [p for p in R if p.printed]
    bad = []
    for p in R.by("base") + R.by("yoke") + R.by("tilt"):
        if p.printed:
            continue
        for sh in shells:
            if (p.name, sh.name) in PRESS_FITS:
                continue
            v = (p.shape & sh.shape).volume
            if v > 0.05:                       # was 1.0: hid a 0.75 mm3 washer-in-lip clash (2026-12-15)
                bad.append(f"{p.name} x {sh.name}: {v:.0f} mm3")
    pr(f"== parts inside printed walls (tub, lid, yoke, covers): {'NONE' if not bad else ''}")
    for b in bad:
        pr("   " + b)
    pairs = [("belt tilt 264", "yoke body (printed)"), ("pulley 80T", "yoke body (printed)"),
             ("pulley 16T tilt", "yoke body (printed)"), ("mirror carrier", "yoke body (printed)"), ("tilt motor", "yoke body (printed)"), ("pulley 120T", "pan stop lid inserts 8x M4"), ("pulley 16T pan", "lid"), ("coupler cup + index fin", "slip ring stator pin M4x12 + nut"), (f"belt pan {P.PAN_BELT_L:.0f}", "lid"), ("pulley 120T", "lid"), ("flange cup (printed)", "lid"),
             ("flange coupling", "lid"), ("coupler cup + index fin", "pan carrier (printed)"),
             ("mirror bezel (printed)", "yoke body (printed)"), ("bezel screws ISO10642 M3x12 + inserts", "yoke body (printed)"),
             ("coupler cup set screw ISO4026 M3x6 + DIN562 nut", "pan carrier (printed)"),
             # the caps too (2026-12-15: only the body was checked; the 80T + belt ran 0.1 from the drive cap)
             ("pulley 80T", "cover drive arm"), ("belt tilt 264", "cover drive arm"), ("pulley 16T tilt", "cover drive arm"),
             ("pulley 80T", "cover drive arm window (clear PETG)"), ("magnet cap (printed)", "cover passive arm window (clear PETG)"),
             ("tilt magnet", "cover passive arm window (clear PETG)"), ("mirror carrier", "cover crossbar"),
             ("mirror bezel (printed)", "cover crossbar"), ("pulley 80T", "circlip DIN472 19x1 passive 626")]
    pairs = [q for q in pairs if q[0] in {p.name for p in R} and q[1] in {p.name for p in R}]
    nm = {p.name: p for p in R}
    pr("== moving-part clearance to printed shells (need >= 1.5 mm)")
    for a, b in pairs:
        sb = nm[b].shape
        if a == "tilt motor":          # its face bolts to the bulkhead: check it against the walls round it
            from build123d import Box, Pos as _Pos
            sb = sb & (_Pos(P.TILT_MOTOR_FACE_X - 0.01 - 100, 0, 0) * Box(200, 400, 400))
        if a == "mirror carrier" and b == "yoke body (printed)":
            # hub ends face the 608 lips coaxially (planes normal to the tilt axis): that gap does not change with
            # tilt, so it only needs print + stack tolerance (>= 0.6); everything else needs the full 1.5
            core = cyl_x(15.5, 200.0, -100.0)
            d_lip = nm[a].shape.distance_to(sb & core)
            pr(f"   mirror carrier hubs -> 608 lips (coaxial faces, need >= 0.6): {d_lip:.1f} mm {'OK' if d_lip >= 0.6 else 'TOO CLOSE'}")
            sb = sb - core
        d = nm[a].shape.distance_to(sb)
        pr(f"   {a} -> {b}: {d:.1f} mm {'OK' if d >= 1.5 else 'TOO CLOSE'}")
    # static electronics vs motors / caps: line-to-line contact reads as zero clash volume (Pico touched the tilt motor)
    pr("== static clearances, boards and hardware (need >= 1.0 mm)")
    for a, b in [("tilt motor", "RP2350 board yoke (Pico 2 footprint)"), ("tilt motor", "yoke board components"),
                 ("tilt motor", "yoke board"), ("flange screws 4xM4 + DIN6796 + inserts", "cover crossbar"),
                 ("yoke board components", "yoke body (printed)"), ("RP2350 board yoke (Pico 2 footprint)", "yoke body (printed)"),
                 ("pan motor 48mm dual", "base board components"), ("PoE splitter 25W", "pan carrier (printed)"), ("PoE splitter 25W", "base board components"), ("PoE splitter 25W", "pan StepStick"),
                 ("PoE splitter 25W", "interlock M12 IN + OUT"), ("PoE splitter 25W", "column top nuts/washers"), ("PoE plug keepouts", "base tub"),
                 ("PoE plug keepouts", "interlock M12 IN + OUT"), ("PoE plug keepouts", "base board components"), ("PoE plug keepouts", "pan carrier (printed)"),
                 ("pan encoder magnet", "pan encoder pcb"), ("tilt magnet", "tilt encoder chip"), ("magnet cap (printed)", "tilt encoder screws 2x DIN7984 M3x6"), ("pan encoder screws 2x DIN7984 M3x6", "pan motor 48mm dual")]:
        if a in nm and b in nm:
            d = nm[a].shape.distance_to(nm[b].shape)
            pr(f"   {a} -> {b}: {d:.1f} mm {'OK' if d >= 1.0 else 'TOO CLOSE'}")
    ko = next(p for p in R if p.name == "KO mirror sweep")
    yk = [p for p in R if p.group == "yoke"]
    bad = [(p.name, round((p.shape & ko.shape).volume, 1)) for p in yk if (p.shape & ko.shape).volume > 0.5]
    pr(f"== mirror sweep intrusions by yoke parts: {bad or 'NONE'}")
    # cap screw bosses must sit in solid yoke: ring of 12 points at r 4.5, 3 mm in from the cap plane, inside the
    # envelope (a styling cut once left the front-bottom arm bosses in air; 1/12 = the ring touching the skin)
    import yoke_module as _Y, envelopes as _E, math as _m
    from build123d import Vector as _V
    env = _E.yoke_solid(0.0)
    bad = []
    for L, sx in ((_Y.DRIVE_SCREWS, -1), (_Y.PASSIVE_SCREWS, 1), (_Y.XBAR_SCREWS, 0)):
        for (x, y, z) in L:
            pts = [(x + sx * 3, y + 4.5 * _m.cos(t), z + 4.5 * _m.sin(t)) if sx else (x + 4.5 * _m.cos(t), y - 3, z + 4.5 * _m.sin(t))
                   for t in [2 * _m.pi * k / 12 for k in range(12)]]
            n_out = sum(not env.is_inside(_V(*q)) for q in pts)
            if n_out > 3:
                bad.append(f"({x:.1f}, {y:.1f}, {z:.1f}) {n_out}/12 out")
    pr(f"== cap screw bosses outside the yoke: {bad or 'NONE'}")
    import numpy as np
    rmax, who = 0, ""
    for p in yk + R.by("tilt"):
        v, _ = p.shape.tessellate(0.5)
        r = max(math.hypot(q.X, q.Y) for q in v)
        if r > rmax:
            rmax, who = r, p.name
    pr(f"== yoke swept radius {rmax:.1f} mm (limit {P.R_YOKE_SWEEP_MAX}) set by {who}; "
       f"swept dia {2 * rmax:.0f}, base {P.BASE_W:.0f}, pitch 250")
    pr("== printed parts vs P2S 256 cube")
    for p in R:
        if p.printed:
            bb = p.shape.bounding_box()
            d = sorted([bb.size.X, bb.size.Y, bb.size.Z])
            pr(f"   {p.name}: {d[2]:.0f} x {d[1]:.0f} x {d[0]:.0f}  {'OK' if d[2] <= 256 else 'TOO BIG'}")
    pr("== mass")
    groups = {}
    for p in R:
        if p.group != "keepout":
            groups[p.group] = groups.get(p.group, 0) + mass_kg(p)
    for g, m in groups.items():
        pr(f"   {g}: {m * 1000:.0f} g")
    pr(f"   total (no clamps): {sum(groups.values()):.2f} kg")
    Jt = sum(inertia(p, (1, 0, 0)) for p in R.by("tilt"))
    Jp = sum(inertia(p, (0, 0, 1)) for p in R.by("tilt") + R.by("yoke"))
    pr(f"== inertia / drive modes (pan 17HS8401B 48mm, tilt 17HS16 40mm, datasheet rotor J, tilt 75% / pan {P.PAN_RUN_CURRENT:.0%} current, 2GT {P.BELT_W:.0f}mm)")
    def modes(J_L, N, pd_out, span, m, cur=0.75, k_shaft=None):
        k_m = 50 * m["torque_nm"] * cur * N ** 2
        J_r = m["rotor_gcm2"] * 1e-7 * N ** 2
        EA = 18000 * (P.BELT_W / 25.4) * 0.82 * 4.448
        k_b = 2 * EA / (span / 1000) * (pd_out / 2000) ** 2
        if k_shaft:                                       # output shaft twist in series with the belt
            k_b = 1 / (1 / k_b + 1 / k_shaft)
        a, b, c = J_r * J_L, -(J_r * k_b + J_L * (k_m + k_b)), k_m * k_b
        disc = math.sqrt(b * b - 4 * a * c)
        return sorted(math.sqrt(x) / (2 * math.pi) for x in ((-b - disc) / (2 * a), (-b + disc) / (2 * a)))
    # drive stub twist (2026-12-20): 80T set screw (hub middle) -> carrier set screw; G 77 GPa (304), D-flat 0.5 ~ 0.9 J
    import mirror_module as _MM
    L_tw = P.TILT_BELT_X + P.PULLEY_TEETH_W / 2 + P.PULLEY_HUB_L / 2 - _MM.SET_X
    k_stub = 77e9 * 0.9 * math.pi * (P.STUB_D / 1000) ** 4 / 32 / (L_tw / 1000)
    ft = modes(Jt, 5.0, P.TILT_PD_L, P.TILT_C, DB.TILT_MOTOR, k_shaft=k_stub)
    ft0 = modes(Jt, 5.0, P.TILT_PD_L, P.TILT_C, DB.TILT_MOTOR)
    fp = modes(Jp, 7.5, P.PAN_PD_L, P.PAN_C, DB.NEMA17_48, P.PAN_RUN_CURRENT)
    pr(f"   tilt J={Jt * 1e6:.1f} kg.mm2 -> first mode {ft[0]:.0f} Hz (target >150); drive stub d{P.STUB_D:.0f} x {L_tw:.1f} twist "
       f"k {k_stub:.0f} N.m/rad (rigid stub: {ft0[0]:.0f} Hz)")
    from build123d import CenterOf
    mt, my, mz = 0.0, 0.0, 0.0
    for p in R.by("tilt"):
        m = mass_kg(p); c = p.shape.center(CenterOf.MASS)
        mt += m; my += m * c.Y; mz += m * c.Z
    off = math.hypot(my, mz) / mt
    tq = mt * 9.81 * off                                  # mN.m (kg * m/s2 * mm)
    k_out = 50 * DB.TILT_MOTOR["torque_nm"] * 0.75 * 25    # motor stiffness at the mirror, N.m/rad
    pr(f"   tilt balance: {mt * 1000:.0f} g, CoM {my / mt:+.2f} mm behind / {mz / mt:+.2f} mm off axis -> "
       f"gravity {tq:.1f} mN.m, sag {math.degrees(tq / 1000 / k_out) * 1000:.2f} mdeg (spec +/-10 mdeg)")
    pr(f"   pan  J={Jp * 1e6:.1f} kg.mm2 -> first mode {fp[0]:.0f} Hz (target >90)")
    top = sorted(((inertia(p, (0, 0, 1)) * 1e6, p.name) for p in R.by("tilt") + R.by("yoke")), reverse=True)[:5]
    pr("   biggest pan inertia: " + ", ".join(f"{n} {v:.0f}" for v, n in top))
    return "\n".join(out)


if __name__ == "__main__":
    txt = report()
    print(txt)
    open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8").write(txt)
    export_assembly([p for p in R if p.group != "keepout"], os.path.join(OUT, "v4_unit.step"))
    if "--render" in sys.argv:
        render(R, os.path.join(OUT, "iso.png"), "iso")
        render(R, os.path.join(OUT, "cutaway.png"), "side", clip_x=0.0, printed_opacity=0.35)
        render(R, os.path.join(OUT, "front_keepouts.png"), "front", show_keepouts=True, printed_opacity=0.2)
