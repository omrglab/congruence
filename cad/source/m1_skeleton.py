"""Milestone 1: skeleton, envelopes, purchased-part placeholders, checks, exports.
Run: ~/.venvs/v4cad/Scripts/python.exe m1_skeleton.py  [--render]"""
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
R.add("mirror glass", Pos(0, P.MIRROR_T / 2, 0) * Box(P.MIRROR_W, P.MIRROR_T, P.MIRROR_H), "glass", "tilt",
      rho=P.RHO_GLASS)
carrier = E.carrier_plate()
hub_end = P.TILT_BRG_X - P.BRG_TILT[2] / 2 - 0.5
for s in (1, -1):
    x0 = P.CARRIER_HALF_X if s > 0 else -hub_end
    carrier += cyl_x(6.0, hub_end - P.CARRIER_HALF_X, x0, y=0)
R.add("mirror carrier", carrier, "print", "tilt", mass_g=40, printed=True)
stub_end = P.TILT_BELT_X + P.PULLEY_TEETH_W / 2 + P.PULLEY_HUB_L
R.add("stub shaft drive", cyl_x(P.STUB_D / 2, stub_end - P.CARRIER_HALF_X + 4, P.CARRIER_HALF_X - 4),
      "steel", "tilt", rho=P.RHO_STEEL)
pas_end = P.ARM_OUTER_X - P.WALL - 6.0
R.add("stub shaft passive", cyl_x(P.STUB_D / 2, pas_end - P.CARRIER_HALF_X + 4, -pas_end),
      "steel", "tilt", rho=P.RHO_STEEL)
R.add("tilt magnet", cyl_x(3.0, 2.5, -pas_end - 2.5), "steel", "tilt", rho=7.5)
R.add("pulley 80T", Pos(P.TILT_BELT_X, 0, 0) * ROT_X * gt2_pulley(80, 8, 25, False), "metal", "tilt",
      mass_g=32)

# ============================================================ yoke (pan group)
R.add("yoke shell (envelope)", E.yoke_shell(), "print", "yoke", rho=P.RHO_ASA, printed=True)
R.add("tilt motor 48mm", Pos(P.TILT_MOTOR_FACE_X, 0, P.TILT_MOTOR_Z) * ROT_X * nema17(), "motor", "yoke",
      mass_g=360)
R.add("pulley 16T tilt", Pos(P.TILT_BELT_X, 0, P.TILT_MOTOR_Z) * ROT_X * gt2_pulley(16, 5, 16, True),
      "metal", "yoke", mass_g=9)
R.add("belt tilt 280", on_plane(belt_loop(P.TILT_PD_L, P.TILT_PD_S, P.TILT_MOTOR_Z), (P.TILT_BELT_X, 0, 0),
                                (0, 1, 0), (1, 0, 0)), "belt", "yoke", mass_g=5)
for s, nm in ((1, "drive"), (-1, "passive")):
    R.add(f"626 {nm}", Pos(s * P.TILT_BRG_X, 0, 0) * ROT_X * bearing(*P.BRG_TILT), "brg", "yoke", mass_g=12)
R.add("tilt encoder pcb", Pos(-pas_end - 4.5, 0, 0) * Box(1.6, *P.ENC_PCB[:2]), "pcb", "yoke", mass_g=3)
R.add("yoke board", Pos(-40, P.ARM_DEPTH / 2 - P.WALL - 4, P.TILT_MOTOR_Z) * Box(60, 1.6, 36), "pcb", "yoke",
      mass_g=15)
R.add("flange coupling", tube_z(P.FLANGE_D / 2, P.PAN_SHAFT_D / 2, P.FLANGE_T, P.FLANGE_TOP_Z), "metal",
      "yoke", rho=P.RHO_AL)

# ============================================================ pan module (shaft parts pan; rest static)
shaft_len = P.FLANGE_TOP_Z - P.PAN_SHAFT_BOT_Z
R.add("pan shaft (hollow)", tube_z(P.PAN_SHAFT_D / 2, P.PAN_SHAFT_BORE / 2, shaft_len, P.FLANGE_TOP_Z),
      "steel", "yoke", rho=P.RHO_STEEL)
R.add("pulley 120T", Pos(0, 0, P.PAN_BELT_Z) * gt2_pulley(120, 12, 30, False), "metal", "yoke", mass_g=70)
R.add("6201 upper (fixed)", Pos(0, 0, P.UPPER_BRG_Z) * bearing(*P.B6201), "brg", "base", mass_g=37)
R.add("6201 lower (floating)", Pos(0, 0, P.LOWER_BRG_Z) * bearing(*P.B6201), "brg", "base", mass_g=37)
cd, cD, cB = P.SHAFT_COLLAR
R.add("safety collar", tube_z(cD / 2, cd / 2, cB, P.UPPER_BRG_Z - P.B6201[2] / 2 - 0.5), "steel", "yoke",
      rho=P.RHO_STEEL)
R.add("lower collar", tube_z(cD / 2, cd / 2, cB, P.LOWER_BRG_Z - P.B6201[2] / 2 - 0.5), "steel", "yoke",
      rho=P.RHO_STEEL)
sr = cyl_z(P.SLIPRING_D / 2, P.SLIPRING_L, P.SLIPRING_TOP_Z - P.SLIPRING_FLANGE_T)
sr += cyl_z(P.SLIPRING_FLANGE_D / 2, P.SLIPRING_FLANGE_T, P.SLIPRING_TOP_Z)
R.add("capsule slip ring", sr, "elec", "base", mass_g=30)
cp = E.rounded_plate(90, 133, P.CLAMP_PLATE_T, 8, P.CLAMP_PLATE_TOP_Z, cy=21.5)
cp -= cyl_z(9.5, 50, P.CLAMP_PLATE_TOP_Z + 10)
cp -= cyl_z(P.NEMA_BOSS_D / 2 + 0.5, 50, P.CLAMP_PLATE_TOP_Z + 10, y=P.PAN_C)
R.add("clamp plate (Al)", cp, "metal", "base", rho=P.RHO_AL)
R.add("bearing housing (insert)", tube_z(P.B6201[1] / 2 + 5, P.B6201[1] / 2,
                                         P.CLAMP_PLATE_BOT_Z - (P.LOWER_BRG_Z - P.B6201[2] / 2 - 2),
                                         P.CLAMP_PLATE_BOT_Z), "printdark", "base", rho=P.RHO_ASA, printed=True)
R.add("pan motor 48mm dual", Pos(0, P.PAN_C, P.PAN_MOTOR_FACE_Z) * nema17(dual=True), "motor", "base",
      mass_g=360)
R.add("pulley 16T pan", Pos(0, P.PAN_C, P.PAN_BELT_Z) * gt2_pulley(16, 5, 16, True), "metal", "base", mass_g=9)
R.add("belt pan 256", Pos(0, 0, P.PAN_BELT_Z) * belt_loop(P.PAN_PD_L, P.PAN_PD_S, P.PAN_C), "belt", "base",
      mass_g=5)
R.add("pan encoder pcb", Pos(0, P.PAN_C, P.PAN_ENC_Z) * Box(*P.ENC_PCB, align=MAX_), "pcb", "base", mass_g=3)
R.add("index sensor", Pos(-24, 0, P.LOWER_BRG_Z - P.B6201[2] / 2 - 6) * Box(10, 6, 11), "elec", "base",
      mass_g=2)
for sx in (1, -1):
    for sy in (1, -1):
        a = P.STANDOFF_R / math.sqrt(2)
        R.add(f"standoff {sx:+d}{sy:+d}", cyl_z(P.STANDOFF_D / 2, P.CLAMP_PLATE_BOT_Z - P.INT_PLATE_TOP_Z,
                                                P.CLAMP_PLATE_BOT_Z, sx * a, sy * a), "steel", "base",
              rho=P.RHO_STEEL)

# ============================================================ base
ip = E.rounded_plate(P.INT_PLATE_W, P.INT_PLATE_W, P.INT_PLATE_T, 12, P.INT_PLATE_TOP_Z)
for x, y in [(P.CLAMP_X, 0), (-P.CLAMP_X, 0)] + [(sx * P.FOOT_X, sy * P.FOOT_Y) for sx in (1, -1) for sy in (1, -1)]:
    ip -= cyl_z(5.0, 20, P.INT_PLATE_TOP_Z + 5, x, y)
R.add("internal plate (Al)", ip, "metal", "base", rho=P.RHO_AL)
tub = E.base_tub()
R.add("base tub (envelope)", tub, "print", "base", rho=P.RHO_ASA, printed=True)
lid = E.lid()
R.add("lid (envelope)", lid, "print", "base", rho=P.RHO_ASA, printed=True)
bb_top = P.INT_PLATE_TOP_Z + 8 + 1.6
R.add("base board", Pos(0, -65, bb_top) * Box(150, 50, 1.6, align=MAX_), "pcb", "base", mass_g=40)
R.add("W5500-EVB-Pico2", Pos(-35, -65, bb_top) * Box(51, 21, 22, align=MIN_), "pcb", "base", mass_g=15)
R.add("pan StepStick", Pos(40, -65, bb_top) * Box(*P.STEPSTICK, align=MIN_), "pcb", "base", mass_g=8)
z_mid = (P.BASE_TOP_Z - P.LID_T + P.INT_PLATE_TOP_Z) / 2 + 10
R.add("2.8in touch LCD", Pos(0, -P.BASE_W / 2 + P.BASE_WALL + P.LCD_T / 2, z_mid) * Box(P.LCD_W, P.LCD_T, P.LCD_H),
      "pcb", "base", mass_g=35)
R.add("PoE splitter", Pos(-58, 55, P.INT_PLATE_TOP_Z) * Box(*P.POE_SPLIT, align=MIN_), "elec", "base", mass_g=30)
R.add("IP67 RJ45", Pos(50, P.BASE_W / 2 + 4, z_mid) * Rot(90, 0, 0) * Cylinder(P.RJ45_D / 2, P.RJ45_L, align=MIN_),
      "steel", "base", mass_g=25)

# ============================================================ keep-outs
R.add("KO mirror sweep", cyl_x(P.R_MIRROR_SWEEP, 2 * P.CARRIER_HALF_X, -P.CARRIER_HALF_X), "keepout", "keepout",
      rho=0)
R.add("KO yoke sweep", cyl_z(P.R_YOKE_SWEEP_MAX, P.ARM_TOP_Z - P.CROSSBAR_BOT_Z, P.ARM_TOP_Z), "keepout",
      "keepout", rho=0)

# ============================================================ checks
def report():
    out = []
    pr = out.append
    pr("== geometry")
    pr(f"tilt belt 280: C={P.TILT_C:.2f}  motor axis z={P.TILT_MOTOR_Z:.1f}")
    pr(f"pan  belt {P.PAN_BELT_L:.0f}: C={P.PAN_C:.2f}")
    pr(f"height: arm top {P.ARM_TOP_Z:.1f} .. base bottom {P.BASE_BOT_Z:.1f} = {P.ARM_TOP_Z - P.BASE_BOT_Z:.1f} mm;"
       f" base {P.BASE_TOP_Z - P.BASE_BOT_Z:.1f} mm; gimbal centre {-P.BASE_BOT_Z:.1f} mm above floor")
    solid = [p for p in R if p.group != "keepout" and not p.printed]
    ignore = [("stub shaft drive", "mirror carrier"), ("stub shaft passive", "mirror carrier")]
    hits = interference(solid, ignore)
    pr(f"== interference (purchased/metal parts): {'NONE' if not hits else ''}")
    for h in hits:
        pr(f"   CLASH {h[0]} x {h[1]}: {h[2]} mm3")
    pairs = [("belt tilt 280", "yoke shell (envelope)"), ("pulley 80T", "yoke shell (envelope)"),
             ("pulley 16T tilt", "yoke shell (envelope)"), ("tilt motor 48mm", "yoke shell (envelope)"),
             ("belt pan 256", "lid (envelope)"), ("pulley 120T", "lid (envelope)")]
    nm = {p.name: p for p in R}
    pr("== moving-part clearance to printed shells (need >= 1.5 mm)")
    for a, b in pairs:
        d = nm[a].shape.distance_to(nm[b].shape)
        pr(f"   {a} -> {b}: {d:.1f} mm {'OK' if d >= 1.5 else 'TOO CLOSE'}")
    ko = next(p for p in R if p.name == "KO mirror sweep")
    yk = [p for p in R if p.group == "yoke"]
    bad = [(p.name, round((p.shape & ko.shape).volume, 1)) for p in yk if (p.shape & ko.shape).volume > 0.5]
    pr(f"== mirror sweep intrusions by yoke parts: {bad or 'NONE'}")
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
    pr("== inertia / drive modes (48mm 0.59 N.m, J_rot 82e-7 assumed, 75% current, Gates 2GT 9mm)")
    def modes(J_L, N, pd_out, span):
        k_m = 50 * 0.59 * 0.75 * N ** 2
        J_r = 82e-7 * N ** 2
        EA = 18000 * (9 / 25.4) * 0.82 * 4.448
        k_b = 2 * EA / (span / 1000) * (pd_out / 2000) ** 2
        a, b, c = J_r * J_L, -(J_r * k_b + J_L * (k_m + k_b)), k_m * k_b
        disc = math.sqrt(b * b - 4 * a * c)
        return sorted(math.sqrt(x) / (2 * math.pi) for x in ((-b - disc) / (2 * a), (-b + disc) / (2 * a)))
    ft = modes(Jt, 5.0, P.TILT_PD_L, P.TILT_C)
    fp = modes(Jp, 7.5, P.PAN_PD_L, P.PAN_C)
    pr(f"   tilt J={Jt * 1e6:.1f} kg.mm2 -> first mode {ft[0]:.0f} Hz (target >150)")
    pr(f"   pan  J={Jp * 1e6:.1f} kg.mm2 -> first mode {fp[0]:.0f} Hz (target >90)")
    top = sorted(((inertia(p, (0, 0, 1)) * 1e6, p.name) for p in R.by("tilt") + R.by("yoke")), reverse=True)[:5]
    pr("   biggest pan inertia: " + ", ".join(f"{n} {v:.0f}" for v, n in top))
    return "\n".join(out)


if __name__ == "__main__":
    txt = report()
    print(txt)
    open(os.path.join(OUT, "m1_report.txt"), "w", encoding="utf-8").write(txt)
    export_assembly([p for p in R if p.group != "keepout"], os.path.join(OUT, "v4_m1_skeleton.step"))
    if "--render" in sys.argv:
        render(R, os.path.join(OUT, "m1_iso.png"), "iso")
        render(R, os.path.join(OUT, "m1_cutaway.png"), "side", clip_x=0.0, printed_opacity=0.35)
        render(R, os.path.join(OUT, "m1_front_keepouts.png"), "front", show_keepouts=True, printed_opacity=0.2)
