"""Assembly-ability checks: insertion paths (part swept along its real path against what is already
installed at that step) and tool access (tool shank as a cylinder from the fastener to free air).
Run: python assembly_check.py -> out/assembly_check.txt"""
import os, math
from build123d import Pos, Vector, Box
import params as P
import assembly as A
from lib import cyl_x, cyl_z

NM = {p.name: p for p in A.R}
OUT = []


SH, NSH = map(int, os.environ.get("SHARD", "0/1").split("/")); CALL = [0]      # SHARD=2/6 runs every 6th check; see assembly_check_all.sh


def pr(s=""):
    print(s, flush=True); OUT.append(s)


def sharded(f):
    """One numbered check; other shards run the ones this shard skips."""
    def g(*a, **k):
        CALL[0] += 1
        if CALL[0] % NSH != SH:
            return {}
        OUT.append(f"#{CALL[0]}"); return f(*a, **k)
    return g


def _bb_hit(a, b, pad=0.5):
    A_, B_ = a.bounding_box(), b.bounding_box()
    return not (A_.max.X + pad < B_.min.X or B_.max.X + pad < A_.min.X or A_.max.Y + pad < B_.min.Y or
                B_.max.Y + pad < A_.min.Y or A_.max.Z + pad < B_.min.Z or B_.max.Z + pad < A_.min.Z)


@sharded
def sweep(label, moving, obstacles, path, step=2.0, tol=2.0):
    """moving: part names; obstacles: part names; path: list of offsets ending at (0,0,0)."""
    mv = [NM[n].shape for n in moving]
    ob = [(n, NM[n].shape) for n in obstacles]
    pts = []
    for a, b in zip(path[:-1], path[1:]):
        a, b = Vector(*a), Vector(*b)
        n = max(1, int(math.ceil((b - a).length / step)))
        pts += [a + (b - a) * (i / n) for i in range(n)]
    pts.append(Vector(*path[-1]))
    worst = {}
    for v in pts:
        for i, s in enumerate(mv):
            s2 = Pos(v.X, v.Y, v.Z) * s
            for (on, o) in ob:
                if not _bb_hit(s2, o):
                    continue
                vol = (s2 & o).volume
                if vol > tol and vol > worst.get((moving[i], on), (0, None))[0]:
                    worst[(moving[i], on)] = (vol, (round(v.X, 1), round(v.Y, 1), round(v.Z, 1)))
    if not worst:
        pr(f"   PATH OK   {label}")
    for (m, o), (vol, at) in worst.items():
        pr(f"   BLOCKED   {label}: {m} hits {o} ({vol:.0f} mm3, worst at offset {at})")
    return worst


@sharded
def sweep_pose(label, moving, obstacles, poses, step=2.0, astep=5.0, tol=2.0):
    """Like sweep, but each pose is (dx, dy, dz, ax): offset plus a rotation ax (deg) about the tilt axis (X
    through the origin), applied before the offset. Interpolates offsets and angles between poses."""
    from build123d import Rot
    mv = [NM[n].shape for n in moving]
    ob = [(n, NM[n].shape) for n in obstacles]
    pts = []
    for a, b in zip(poses[:-1], poses[1:]):
        dl = Vector(*b[:3]) - Vector(*a[:3])
        n = max(1, int(math.ceil(dl.length / step)), int(math.ceil(abs(b[3] - a[3]) / astep)))
        pts += [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(4)) for i in range(n)]
    pts.append(tuple(poses[-1]))
    worst = {}
    for (x, y, z, ax) in pts:
        for i, s in enumerate(mv):
            s2 = Pos(x, y, z) * Rot(ax, 0, 0) * s
            for (on, o) in ob:
                if not _bb_hit(s2, o):
                    continue
                vol = (s2 & o).volume
                if vol > tol and vol > worst.get((moving[i], on), (0, None))[0]:
                    worst[(moving[i], on)] = (vol, (round(x, 1), round(y, 1), round(z, 1), round(ax)))
    if not worst:
        pr(f"   PATH OK   {label}")
    for (m, o), (vol, at) in worst.items():
        pr(f"   BLOCKED   {label}: {m} hits {o} ({vol:.0f} mm3, worst at pose {at})")
    return worst


@sharded
def tool(label, shank, obstacles, need=0.5):
    d_min, who = 1e9, None
    for n in obstacles:
        o = NM[n].shape
        if (shank & o).volume > 0.1:
            pr(f"   NO ACCESS {label}: tool hits {n}")
            return
        if _bb_hit(shank, o, pad=5):
            d = shank.distance_to(o)
            if d < d_min:
                d_min, who = d, n
    tag = "TOOL OK  " if d_min >= need else "TIGHT    "
    pr(f"   {tag} {label}: {d_min:.1f} mm to {who}" if who else f"   TOOL OK   {label}: free")


def yz(dz):
    return dz


if __name__ == "__main__":
    YOKE = ["yoke body (printed)", "626 drive", "626 passive"]
    TILT_CART = ["mirror carrier", "mirror glass", "mirror pads (silicone sponge)", "mirror bezel (printed)", "bezel screws ISO10642 M3x12 + inserts",
                 "stub set screws + inserts"]
    pr("== insertion paths (part swept along its assembly path vs parts already installed)")
    # Y1 tilt motor into the bare yoke: in through the crossbar back opening centred on it (dz_in: the motor axis
    # sits above the opening centre), lift inside the crossbar to 1.1 high (the boss/shaft pass the +-1.5
    # tension slot), shaft tip inside x<50, then slide +X, then drop 1.1
    import yoke_module as YM
    dz_in = (YM.ZB0 + YM.ZT) / 2 - P.TILT_MOTOR_Z
    sweep("Y1 tilt motor into bare yoke (back opening, slide +X)", ["tilt motor"], YOKE,
          [(-34, 75, dz_in), (-34, 0, dz_in), (-34, 0, 1.1), (0, 0, 1.1), (0, 0, 0)])
    sweep("Y2 16T onto tilt motor shaft from the drive face", ["pulley 16T tilt"], YOKE + ["tilt motor"],
          [(30, 0, 0), (0, 0, 0)])
    sweep("Y3 80T into the drive arm through the drive face", ["pulley 80T"], YOKE + ["tilt motor", "pulley 16T tilt"],
          [(40, 0, 0), (0, 0, 0)])

    # the bezel ears (x 56.2) cannot pass the 608 seat bosses (inner face x 56.0, r 15) with the glass upright:
    # lower the cartridge FACE UP, then turn it upright on the tilt axis (bosses stay inside the ears' r 38 arc)
    sweep_pose("Y5 mirror cartridge lowered face-up between the arms, then turned upright on the axis", TILT_CART,
               YOKE + ["tilt motor", "pulley 16T tilt", "pulley 80T"],
               [(0, 0, 100, -90), (0, 0, 0, -90), (0, 0, 0, 0)])
    sweep("Y9 crossbar cap with the yoke board on it, in along -Y",
          ["cover crossbar", "yoke board", "yoke board components", "RP2350 board yoke (Pico 2 footprint)",
           "yoke board screws 4x DIN7984 M3x6 + inserts"],
          ["yoke body (printed)", "tilt motor", "pulley 16T tilt", "belt tilt 264"], [(0, 40, 0), (0, 0, 0)], step=1.0, tol=0.5)
    INSIDE = YOKE + TILT_CART + ["tilt motor", "pulley 16T tilt", "pulley 80T", "belt tilt 264", "stub shaft drive",
                                 "stub shaft passive", "magnet cap (printed)", "wave washer 6x12x0.3", "tilt shim DIN988 6x9x0.5"]
    sweep("Y10 drive panel (lip, cord, LED strip) plugged in along -X", ["cover drive arm", "cover drive arm window (clear PETG)", "panel LED strip drive 3535 7mm"],
          INSIDE, [(30, 0, 0), (0, 0, 0)], step=0.5, tol=0.5)
    sweep("Y11 passive panel (lip, cord, LED strip, encoder pcb) plugged in along +X",
          ["cover passive arm", "cover passive arm window (clear PETG)", "panel LED strip passive 3535 7mm", "tilt encoder pcb", "tilt encoder chip", "tilt encoder screws 2x DIN7984 M3x6"],
          INSIDE, [(-30, 0, 0), (0, 0, 0)], step=0.5, tol=0.5)
    sweep("Y6 drive stub in from the drive face", ["stub shaft drive"],
          YOKE + ["mirror carrier", "pulley 80T", "wave washer 6x12x0.3", "tilt shim DIN988 6x9x0.5"], [(45, 0, 0), (0, 0, 0)], tol=3)
    sweep("Y7 passive stub in from the passive face (shim first)", ["stub shaft passive"],
          YOKE + ["mirror carrier"], [(-30, 0, 0), (0, 0, 0)], tol=3)
    sweep("Y7b magnet cap onto the passive stub end", ["magnet cap (printed)"],
          YOKE + ["stub shaft passive"], [(-25, 0, 0), (0, 0, 0)], tol=3)
    sweep("Y8 flange coupling + cup up under the floor", ["flange coupling", "flange cup (printed)"],
          YOKE + ["tilt motor"], [(0, 0, -30), (0, 0, 0)])
    # base
    BASE_FIXED = ["base tub", "column floor nuts", "base board", "W5500 module (green)", "RP2350 board (Pico 2 footprint)",
                  "RJ45 patch plug keepout", "base board components", "pan StepStick", "PoE splitter 25W",
                  "status LED 5mm RGB", "etherCON IP65 NE8FDX-P6-W",
                  "ePTFE vent M12"] + [n for n in NM if n.startswith("stud M10")]
    BASE_FIXED = [n for n in BASE_FIXED if n in NM]
    RING = "light ring (PETG translucent)"
    if RING in NM:
        sweep("B0 light ring (foam tape on its flange) up from below over the stuck-on strip (before the feet)", [RING, "light ring foam seal"],
              ["base tub", "LED strip WS2812B 10mm 72/m", "column floor nuts"], [(0, 0, -40), (0, 0, 0)], step=1.0, tol=0.5)
        BASE_FIXED += [RING, "LED strip WS2812B 10mm 72/m", "light ring foam seal"]
    PAN_CART = [n for n in ("pan carrier (printed)", "DIN 440 M20 washer", "6201 upper (fixed)", "6201 lower (floating)",
                            "wave spring", "seat ring 22x32x1", "pan shaft 12x6 hollow", "pulley 120T", "spacer sleeve 12x18x16",
                            "shim upper", "safety collar", "shim lower", "lower collar", "coupler cup + index fin",
                            "slip ring rotor", "slip ring stator", "index slot sensor", "pan motor 48mm dual",
                            "pulley 16T pan", "belt pan 264", "pan encoder magnet", "pan encoder pcb", "encoder cap",
                            "slip-ring lead clip (printed)")
                if n in NM]
    sweep("B1 pan cartridge (built on the bench) lowered onto the studs", PAN_CART, BASE_FIXED,
          [(0, 0, 200), (0, 0, 0)], step=4)
    sweep("B2 lid lowered over the shaft", ["lid", "lid cord 3mm"], BASE_FIXED + PAN_CART + ["column top nuts/washers"],
          [(0, 0, 120), (0, 0, 0)], step=4)
    ON_SHAFT = ("top collar (two-piece)", "pan shaft 12x6 hollow", "pulley 120T", "spacer sleeve 12x18x16", "shim upper",
                "safety collar", "shim lower", "lower collar", "coupler cup + index fin", "slip ring rotor",
                "flange coupling", "flange cup (printed)", "coupler cup set screw ISO4026 M3x6 + DIN562 nut")
    YOKE_ALL = [p.name for p in A.R if p.group in ("yoke", "tilt") and p.name not in ON_SHAFT]
    sweep("B3 coupling + cup (on the shaft) then the yoke lowered over the hub", YOKE_ALL,
          ["lid", "pan shaft 12x6 hollow", "pulley 120T", "flange coupling", "flange cup (printed)"],
          [(0, 0, 150), (0, 0, 0)], step=4, tol=3)
    gh = math.hypot(9.8, 5.75)                           # JST XHP-3 housing, nominal; two plugs, one after the other
    for what, d in (("coupling bore (coupling slid off the shaft top)", P.FC["bore"]),
                    ("yoke floor hole", P.FC["hub_d"] + 1.5), ("lid shaft hole", 24.0)):
        pr(f"   {'PATH OK  ' if gh + 0.5 < d else 'BLOCKED  '} B4 slip-ring lead end, JST-XH 3p housing (diag {gh:.1f}) "
           f"through the {what}, dia {d:.1f}")
    pr("\n== tool access (tool shank from the fastener out to free air)")
    hz = P.CLAMP_PLATE_TOP_Z + 3.0
    for sx in (1, -1):
        tool(f"T1 pan motor screw (near side, x={sx * 15.5:+.1f}) - 2.5 key straight down from above",
             cyl_z(1.25, 120, hz + 120, sx * 15.5, P.PAN_C - 15.5),
             ["pulley 120T", "belt pan 264", "pulley 16T pan", "DIN 440 M20 washer"])
    for ang in P.CUP_BOLT_ANG:
        a = math.radians(ang)
        x, y = P.CUP_BOLT_R * math.cos(a), P.CUP_BOLT_R * math.sin(a)
        # ISO 2936 2.5 L-key: short arm (18) down into the socket, long arm (56) out sideways; best heading reported
        z0 = P.FLANGE_TOP_Z + P.WALL + 2.2
        best = None
        for hd in range(0, 360, 15):
            h = math.radians(hd)
            from build123d import Rot
            sh = cyl_z(1.25, 18, z0 + 18, x, y) + Pos(x, y, z0 + 18 - 1.25) * Rot(0, 0, hd) * cyl_x(1.25, 56, 0)
            obs = ["tilt motor", "yoke body (printed)", "top collar (two-piece)", "pulley 16T tilt", "belt tilt 264"]
            if any((sh & NM[n].shape).volume > 0.1 for n in obs):
                continue
            d = min(sh.distance_to(NM[n].shape) for n in obs)
            if best is None or d > best[0]:
                best = (d, hd, sh)
        if best is None:
            pr(f"   NO ACCESS T2 flange-cup screw at {ang:.0f} deg - 2.5 L-key, no free heading for the long arm")
        else:
            tool(f"T2 flange-cup screw at {ang:.0f} deg - 2.5 L-key, short arm down, long arm out at {best[1]} deg",
                 best[2], ["tilt motor", "yoke body (printed)", "top collar (two-piece)", "pulley 16T tilt", "belt tilt 264"])
    for ang in (180.0, 240.0):                       # coupling turned so its set screws sit between cup screws
        a = math.radians(ang)
        zc = P.FLANGE_TOP_Z + 4.0
        from build123d import Rot
        sh = Pos(10 * math.cos(a), 10 * math.sin(a), zc) * Rot(0, 0, ang) * cyl_x(1.0, 16, 0.5)
        tool(f"T3 coupling hub set screw facing {ang:.0f} deg - 2 mm key short arm, radial",
             sh, ["yoke body (printed)", "top collar (two-piece)", "flange screws 4xM4 + DIN6796 + inserts", "tilt motor"], need=0.3)
    xh = P.TILT_MOTOR_FACE_X + P.WALL + 3.0
    for (dy, dz) in [(15.5, 15.5), (-15.5, 15.5), (15.5, -15.5), (-15.5, -15.5)]:
        tool(f"T4 tilt motor screw (y{dy:+.0f}, z{dz:+.0f}) - 2.5 key along -X through the open drive face",
             cyl_x(1.25, 40, xh, dy, P.TILT_MOTOR_Z + dz),
             ["yoke body (printed)", "belt tilt 264", "pulley 80T", "pulley 16T tilt", "626 drive"])
    from build123d import Rot
    for sx in (1, -1):
        sh = Pos(sx * 52.6, 16.0, 0) * Rot(-90, 0, 0) * cyl_z(0.75, 60, 60)
        tool(f"T5 carrier stub set screw x{sx * 52.6:+.1f} - 1.5 key from behind (+Y)", sh,
             ["yoke body (printed)", "626 drive", "626 passive", "tilt motor"])
    import pan_module as PM
    BENCH = ["pan carrier (printed)", "6201 upper (fixed)", "pan shaft 12x6 hollow", "pan motor 48mm dual",
             "index slot sensor", "DIN 440 M20 washer", "spacer sleeve 12x18x16", "pulley 120T"]
    for nm, zt in (("safety collar", P.SAFETY_COLLAR_TOP_Z), ("lower collar", P.LOWER_COLLAR_TOP_Z)):
        sh = PM.collar_key_path(zt - P.COL["B"] / 2, 1.25, 80.0) - cyl_z(P.COL["D"] / 2 - 2.0, 40, zt + 5)
        tool(f"T6 {nm} clamp screw - 2.5 key along the chord through the housing window (bench)", sh, BENCH)
    with open(os.path.join(A.OUT, "assembly_check.txt" if NSH == 1 else f"assembly_check_{SH}.part"), "w", encoding="utf-8") as f:
        f.write("\n".join(OUT) + "\n")
