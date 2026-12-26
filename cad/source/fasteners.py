"""Every fastener in the unit (2026-12-15): placed geometry for the assembly checks + the schedule for the BOM.

Modelling rule: screw shanks are drawn at the thread MINOR diameter and heat-set inserts at their bore, so a
screw that sits correctly in a clearance hole / insert / tapped motor hole reads as no clash. A screw through
solid plastic, one that is too long (tip through a wall) or misplaced shows up in assembly.report()
("parts inside printed walls") and in assembly_check.py (fastener engagement).

Fasteners already modelled by their own module (flange screws, stator pin, stub set screws, bezel screws,
column hardware, feet) stay there; SCHEDULE lists everything, those included, with the counts per unit.
"""
import math
from build123d import Pos, Rot, Cylinder, Box, Align
import params as P
import parts_db as DB

MIN_ = (Align.CENTER, Align.CENTER, Align.MIN)
MINOR_R = {2.0: 0.80, 2.2: 0.80, 3.0: 1.22, 4.0: 1.65}
HEAD = {                                   # (head dia, head height)
    "ISO 7380": {3.0: (5.7, 1.65), 4.0: (7.6, 2.2)},
    "DIN 912": {2.0: (3.8, 2.0), 3.0: (5.5, 3.0), 4.0: (7.0, 4.0)},
    "DIN 7984": {3.0: (5.5, 2.0), 4.0: (7.0, 2.8)},   # thin-head socket cap (counterbored in thin parts)
    "ISO 14581": {3.0: (5.5, 1.65)},                  # countersunk Torx T10 (etherCON wants a 5-6 mm csk head)
}
W125 = {3.0: (3.2, 7.0, 0.5), 4.0: (4.3, 9.0, 0.8)}   # DIN 125 d, D, t
INS = {3.0: DB.INSERT_M3, 4.0: DB.INSERT_M4}
INS_BORE_R = {3.0: 1.5, 4.0: 2.0}


def _orient(axis, sgn):
    """Rotation taking local +Z to the global axis * sgn."""
    return {("x", 1): Rot(0, 90, 0), ("x", -1): Rot(0, -90, 0), ("y", 1): Rot(-90, 0, 0),
            ("y", -1): Rot(90, 0, 0), ("z", 1): Rot(0, 0, 0), ("z", -1): Rot(180, 0, 0)}[(axis, sgn)]


SOCKET = {2.0: (1.5, 1.0), 3.0: (2.0, 1.1), 4.0: (2.5, 1.5)}     # hex key across flats, socket depth (DIN 912 / DIN 7984)


def _head(kind, d, hd, hk):
    """Real head shape (for close-up renders as well as checks): ISO 7380 / DIN 7981 domed with a 0.35
    cylindrical edge, DIN 912 cylinder with a 0.3 top chamfer; hex socket except the self-tapper."""
    from build123d import Sphere, RegularPolygon, extrude, chamfer, Axis
    if kind in ("ISO 7380", "DIN 7981"):
        e = 0.35
        c = hk - e
        R = ((hd / 2) ** 2 + c ** 2) / (2 * c)
        h = Pos(0, 0, -hk) * Cylinder(hd / 2, hk, align=MIN_) & Pos(0, 0, -hk + R) * Sphere(R)
    else:
        h = Pos(0, 0, -hk) * Cylinder(hd / 2, hk, align=MIN_)
        try:
            h = chamfer(h.edges().group_by(Axis.Z)[0], 0.3)
        except Exception:
            pass
    if kind != "DIN 7981":
        sf, dp = SOCKET[d]
        h -= Pos(0, 0, -hk - 0.01) * extrude(RegularPolygon(sf / math.sqrt(3), 6), dp)
    return h


def screw(kind, d, L, seat, axis, sgn, washer=False):
    """Head on the seat face at `seat` (outside), shank L into the part along axis*sgn. With washer the head
    sits on a DIN 125 on the seat. Returns one solid."""
    hd, hk = HEAD[kind][d]
    if kind == "ISO 14581":            # countersunk: head sinks INTO the seat face, flush
        from build123d import Cone
        s = Cone(hd / 2, MINOR_R[d], hk, align=MIN_) + Cylinder(MINOR_R[d], L, align=MIN_)
        return Pos(*seat) * _orient(axis, sgn) * s
    s = _head(kind, d, hd, hk)
    s += Cylinder(MINOR_R[d], L, align=MIN_)
    if washer:
        wd, wD, wt = W125[d]
        s = Pos(0, 0, -wt) * s + (Pos(0, 0, -wt) * Cylinder(wD / 2, wt, align=MIN_) -
                                  Pos(0, 0, -wt - 1) * Cylinder(wd / 2, wt + 2, align=MIN_))
    return Pos(*seat) * _orient(axis, sgn) * s


def set_screw(d, L, start, axis, sgn):
    return Pos(*start) * _orient(axis, sgn) * Cylinder(MINOR_R[d], L, align=MIN_)


def insert(d, start, axis, sgn):
    """Brass heat-set insert from `start` (its top, flush with the hole mouth) going in along axis*sgn."""
    i = INS[d]
    s = Cylinder(i["hole_d"] / 2 - 0.05, i["l"], align=MIN_) - Pos(0, 0, -1) * Cylinder(INS_BORE_R[d], i["l"] + 2, align=MIN_)
    return Pos(*start) * _orient(axis, sgn) * s


def _sum(parts):
    out = None
    for p in parts:
        out = p if out is None else out + p
    return out


# ------------------------------------------------------------------------------------------------ joints
def yoke_joints():
    import yoke_module as Y
    import boards
    o = P.ARM_OUTER_X
    J = []
    # arm side panels: 6 + 6 DIN 7984 M3x6, counterbored (head 0.2 below the face), through the panel spigot
    # (1.2 under the head) into inserts below the body socket
    ds = Y.SPIG_L + 0.05
    sc = [screw("DIN 7984", 3.0, 6.0, (o - Y.CB_D, y, z), "x", -1) for (_, y, z) in Y.DRIVE_SCREWS] + \
         [screw("DIN 7984", 3.0, 6.0, (-o + Y.CB_D, y, z), "x", 1) for (_, y, z) in Y.PASSIVE_SCREWS]
    ins = [insert(3.0, (Y.XD - ds, y, z), "x", -1) for (_, y, z) in Y.DRIVE_SCREWS] + \
          [insert(3.0, (-Y.XP + ds, y, z), "x", 1) for (_, y, z) in Y.PASSIVE_SCREWS]
    J.append(("arm panel screws 12x DIN7984 M3x6 + inserts", _sum(sc + ins), 12 * 0.7))
    # crossbar back cap: 4 DIN 7984 M3x6, counterbored
    sc = [screw("DIN 7984", 3.0, 6.0, (x, Y.D2 - Y.CB_D, z), "y", -1) for (x, _, z) in Y.XBAR_SCREWS]
    ins = [insert(3.0, (x, Y.YB - ds, z), "y", -1) for (x, _, z) in Y.XBAR_SCREWS]
    J.append(("crossbar cap screws 4x DIN7984 M3x6 + inserts", _sum(sc + ins), 4 * 0.7))
    # tilt-stop attachment points: 4 inserts in the passive arm wall, closed with flush M3x6 set screws while unused
    ins = [insert(3.0, (x - Y.STOP_SHOULDER, y, z), "x", -1) for (x, y, z) in Y.STOP_XYZ]
    J.append(("tilt stop inserts 4x M3", _sum(ins), 4 * 0.35))
    J.append(("tilt stop plugs 4x ISO4026 M3x6", _sum([set_screw(3.0, 6.0, (x - 0.5, y, z), "x", -1) for (x, y, z) in Y.STOP_XYZ]), 4 * 0.25))
    if P.PAN_STOP_POINTS:      # pan-stop lug seat under the crossbar, flush set screws while unused
        J.append(("pan stop yoke inserts 2x M4", _sum([insert(4.0, (x, 0, P.CROSSBAR_BOT_Z), "z", 1) for x in P.PS_LUG_X]), 2 * 0.8))
        J.append(("pan stop yoke plugs 2x ISO4026 M4x6", _sum([set_screw(4.0, 6.0, (x, 0, P.CROSSBAR_BOT_Z + 0.3), "z", 1) for x in P.PS_LUG_X]), 2 * 0.4))
    # tilt encoder board on the passive cover posts: 2 DIN 7984 M3x6 from inside, thread-forming
    ep, xb = Y.encoder_post_xyz()
    J.append(("tilt encoder screws 2x DIN7984 M3x6",
              _sum([screw("DIN 7984", 3.0, 6.0, (xb + boards.EB["t"], y, z), "x", -1) for (y, z) in ep[boards.ENC_SCREWS]]), 2 * 0.5))
    # yoke board on the cap bosses: 4 DIN 7984 M3x6 from the board face into the boss inserts
    by = Y.YB_BOARD["back_y"]
    pts = [(Y.YB_BOARD["c"][0] + x, Y.YB_BOARD["c"][1] + z) for (x, z, _) in boards.BOARDS["yoke"]["holes"]]
    sc = [screw("DIN 7984", 3.0, 6.0, (gx, by - 1.6, gz), "y", 1) for (gx, gz) in pts]
    ins = [insert(3.0, (gx, by, gz), "y", 1) for (gx, gz) in pts]
    J.append(("yoke board screws 4x DIN7984 M3x6 + inserts", _sum(sc + ins), 4 * 0.7))
    # tilt motor: 4 DIN 912 M3x6 + DIN 125 from the drive-arm cavity through the +-1.5 slots into the motor
    xw = P.ARM_INNER_X + P.WALL
    h = DB.TILT_MOTOR["hole_pitch"] / 2
    sc = [screw("DIN 912", 3.0, 6.0, (xw, a * h, P.TILT_MOTOR_Z + b * h), "x", -1, washer=True)
          for a in (1, -1) for b in (1, -1)]
    J.append(("tilt motor screws 4x DIN912 M3x6 + DIN125", _sum(sc), 4 * 0.9))
    return J


def pan_joints():
    import pan_module as PM
    J = []
    # pan motor: 4 DIN 912 M3x12 + DIN 125 down through the carrier seat (8) into the motor (4.5 thread)
    h = DB.NEMA17_48["hole_pitch"] / 2
    sc = [screw("DIN 912", 3.0, 12.0, (a * h, P.PAN_C + b * h, P.CLAMP_PLATE_TOP_Z), "z", -1, washer=True)
          for a in (1, -1) for b in (1, -1)]
    J.append(("pan motor screws 4x DIN912 M3x12 + DIN125", _sum(sc), 4 * 1.4))
    # pan encoder board: 2 DIN 7984 M3x6, thread-forming into the encoder-cap floor pilots (2 pegs centre the board)
    import boards
    zt = P.PAN_ENC_Z
    sc = [screw("DIN 7984", 3.0, 6.0, (x, P.PAN_C + y, zt), "z", -1) for (x, y, _) in boards.BOARDS["encoder"]["holes"][boards.ENC_SCREWS]]
    J.append(("pan encoder screws 2x DIN7984 M3x6", _sum(sc), 2 * 0.5))
    # index slot sensor: 2 DIN 7984 M3x8 through its flange ears into inserts in the carrier-leg upright
    sc = [PM.SENSOR_ROT * screw("DIN 7984", 3.0, 8.0, (-PM.SENSOR_EAR_R, 0, P.FLAG_Z + s * PM.SS["hole_pitch"] / 2), "x", -1)
          for s in (1, -1)]
    ins = [PM.SENSOR_ROT * insert(3.0, (-PM.SENSOR_BASE_R, 0, P.FLAG_Z + s * PM.SS["hole_pitch"] / 2), "x", -1)
           for s in (1, -1)]
    J.append(("index sensor screws 2x DIN7984 M3x8 + inserts", _sum(sc + ins), 2 * 0.8))
    # coupler cup: ISO 4026 M3x6 set screw onto the shaft through a DIN 562 square nut (cup boss)
    a = math.radians(PM.CUP_SET_ANG)
    zc = P.PAN_SHAFT_BOT_Z + P.COUPLER_SOCKET / 2
    ss = Rot(0, 0, PM.CUP_SET_ANG) * set_screw(3.0, 6.0, (PM.CUP_BOSS_R, 0, zc), "x", -1)
    nut = Rot(0, 0, PM.CUP_SET_ANG) * (Pos(PM.CUP_NUT_R, 0, zc) * Box(1.7, 5.4, 5.4) -
                                       Pos(PM.CUP_NUT_R, 0, zc) * Rot(0, 90, 0) * Cylinder(1.6, 3, align=(Align.CENTER,) * 3))
    J.append(("coupler cup set screw ISO4026 M3x6 + DIN562 nut", ss + nut, 0.8))
    return J


def base_joints():
    import base_module as B
    import boards
    J = []
    # lid: 4 DIN 7984 M4x16 + nylon washer (modelled as the 0.8 DIN 125) in 9.6 x 5.2 counterbores; the washer
    # seals the hole, which leads inside the lid cord; through the lid + spigot lugs into the wall-boss inserts
    zb = B.TUB_TOP_Z - B.SPIG[0] - 0.3
    sc = [screw("DIN 7984", 4.0, 16.0, (x, y, P.BASE_TOP_Z - B.LID_CB[1]), "z", -1, washer=True) for (x, y) in B.lid_screw_xy()]
    ins = [insert(4.0, (x, y, zb), "z", -1) for (x, y) in B.lid_screw_xy()]
    J.append(("lid screws 4x DIN7984 M4x16 + nylon washer + inserts", _sum(sc + ins), 4 * 2.4))
    if P.PAN_STOP_POINTS:      # pan-stop blocks: 8 inserts in blind bosses, flush set screws while unused
        J.append(("pan stop lid inserts 8x M4", _sum([insert(4.0, (x, y, P.BASE_TOP_Z), "z", -1) for (x, y) in B.ps_lid_xy()]), 8 * 0.8))
        J.append(("pan stop lid plugs 8x ISO4026 M4x6", _sum([set_screw(4.0, 6.0, (x, y, P.BASE_TOP_Z - 0.3), "z", -1) for (x, y) in B.ps_lid_xy()]), 8 * 0.4))
    # light ring: 8 DIN 7984 M3x6 up through the counterbored flange spigots into the floor inserts
    zf = P.BASE_BOT_Z - B.LR_FL_T
    sc = [screw("DIN 7984", 3.0, 6.0, (x, y, zf + B.LR_CB[1]), "z", 1) for (x, y) in B.LR_SCREWS]
    ins = [insert(3.0, (x, y, P.BASE_BOT_Z + B.LR_SPIG[1] + 0.05), "z", 1) for (x, y) in B.LR_SCREWS]
    J.append(("light ring screws 8x DIN7984 M3x6 + inserts", _sum(sc + ins), 8 * 0.7))
    # base board on the front-wall bosses: 4 DIN 7984 M3x6 (local x = global -X, local y = +Z)
    yb = B.BOARD_Y
    pts = [(-x, B.BOARD_ZC + y) for (x, y, _) in boards.BOARDS["base"]["holes"]]
    sc = [screw("DIN 7984", 3.0, 6.0, (gx, yb + 1.6, gz), "y", -1) for (gx, gz) in pts]
    ins = [insert(3.0, (gx, yb, gz), "y", -1) for (gx, gz) in pts]
    J.append(("base board screws 4x DIN7984 M3x6 + inserts", _sum(sc + ins), 4 * 0.7))
    # etherCON: 4 ISO 14581 M3x10 countersunk through the flange (Neutrik cup washers) into inserts pressed flush
    # into the rear wall face (blind, so the wall stays sealed)
    yf = B.CY + B.W / 2
    pts = [(B.RJ_XZ[0] + a * B.RJ["pitch"][0] / 2, B.RJ_XZ[1] + b * B.RJ["pitch"][1] / 2) for a in (1, -1) for b in (1, -1)]
    sc = [screw("ISO 14581", 3.0, 10.0, (x, yf + B.RJ["flange"][2], z), "y", -1) for (x, z) in pts]
    ins = [insert(3.0, (x, yf, z), "y", -1) for (x, z) in pts]
    J.append(("etherCON screws 4x ISO14581 M3x10 + inserts", _sum(sc + ins), 4 * 0.6))
    return J


def add(R):
    for name, shape, g in yoke_joints():
        R.add(name, shape, "steel", "yoke", mass_g=g)
    for name, shape, g in pan_joints():
        grp = "yoke" if name.startswith("coupler") else "base"
        R.add(name, shape, "steel", grp, mass_g=g)
    for name, shape, g in base_joints():
        R.add(name, shape, "steel", "base", mass_g=g)


# ------------------------------------------------------------------------------------------------ schedule
# (spec, qty per unit, where / note). One line per part number, so it can be ordered straight from this.
SCHEDULE = [
    # NO raised heads (2026-12-15): every outside head sits in a counterbore. Thin-head socket cap DIN 7984
    # (A2; 2.0 key M3, 2.5 key M4) where the part is thin, DIN 912 elsewhere.
    ("DIN 7984 M3x6 thin-head socket cap, A2", 36, "arm side panels 12, crossbar cap 4, light ring 8 (all counterbored), yoke board 4, base board 4, encoder boards 4 (thread-forming into the pan cap floor and the passive-cover posts)"),
    ("DIN 7984 M4x12 thin-head socket cap, A2", 5, "flange cup 4, slip-ring stator pin 1"),
    ("DIN 7984 M4x16 thin-head socket cap, A2", 4, "lid (counterbored)"),
    ("Nylon (PA66) flat washer M4, 4.3 x 9 x 1", 4, "lid screws: seals the counterbore (hole leads inside the lid cord)"),
    # socket heads DIN 912 (2.5 key; the 4 pan-motor screws need the ball-end key)
    ("DIN 912 M3x6 socket head, A2", 4, "tilt motor (through the motor-wall slots)"),
    ("DIN 912 M3x12 socket head, A2", 4, "pan motor (through the carrier seat)"),
    ("DIN 7984 M3x8 thin-head socket cap, A2", 2, "index slot sensor (through its flange ears)"),
    # countersunk: only where the part demands it
    ("ISO 10642 M3x12 countersunk, A2", 4, "mirror bezel (2.5 thick; holes vertical in print, so no layer wedge)"),
    ("ISO 14581 M3x10 countersunk Torx T10, A4", 4, "etherCON flange (Neutrik asks for a 5-6 mm csk head, 0.4 Nm max)"),
    # set screws ISO 4026 (1.5 key)
    ("ISO 10642 M3x8 countersunk, A2", 4, "tilt stop arms, 2 per side (optional; nylon patch)"),
    ("ISO 4026 M3x6 set screw, cup point", 5, "coupler cup (on the pan shaft) 1, tilt stop plugs when no stop is fitted 4"),
    ("ISO 4026 M3x12 set screw, cup point", 2, "mirror carrier stubs (from behind, on the flats)"),
    # nuts and washers
    ("DIN 562 M3 square nut", 1, "coupler cup"),
    ("DIN 439 M4 thin nut", 1, "slip-ring stator pin"),
    ("DIN 125 A M3 washer, A2", 8, "tilt motor 4, pan motor 4"),
    ("DIN 6796 M4 conical spring washer", 4, "flange cup screws"),
    # heat-set inserts
    ("Brass heat-set insert M3 x 5.7", 48, "tilt stop points 4, arm panels 12, crossbar cap 4, yoke board 4, bezel 4, stub set 2, base board 4, light ring 8, index sensor 2, etherCON 4"),
    ("Brass heat-set insert M4 x 5.7", 18 if P.PAN_STOP_POINTS else 8, "lid 4, flange cup 4" + (", pan stop points 10" if P.PAN_STOP_POINTS else "")),
    ("ISO 4026 M4x6 set screw, flat point", 10 if P.PAN_STOP_POINTS else 0, "pan stop plugs, flush, while no stop is fitted"),
    ("DIN 7984 M4x12 thin-head socket cap, A2 (pan stops)", 8 if P.PAN_STOP_POINTS else 0, "pan stop lug 2, blocks 6 (optional)"),
    # M10 / M8 (in the 'M10 column set' and feet rows of the BOM)
    ("DIN 976 M10x100 stud", 3, "columns"),
    ("DIN 6334 M10x30 coupling nut", 3, "columns (in the tub bosses)"),
    ("ISO 4032 M10 nut", 3, "under the pan carrier"),
    ("DIN 439 M10 thin nut", 6, "column tops 3, tub bosses (jam) 3"),
    ("DIN 9021 M10 washer", 3, "under the pan carrier"),
    ("DIN 6796 M10 conical spring washer", 3, "column tops"),
    ("M10 bonded seal (Dowty)", 3, "tub column bosses"),
    ("M8 swivel levelling foot 30 mm", 4, "base (+ 4 M8 lock nuts)"),
    ("ISO 4032 M8 nut", 4, "feet: lock nuts"),
    ("DIN 6330 M8 tall hex nut, 12 long", 4, "hardpoints: hex pockets under the tub (feet, platform bolts, omega brackets)"),
    ("DIN 7991 M8x10 countersunk socket screw", 4, "hardpoints: from inside, flush, RTV under the head"),
    ("DIN 580 M10 eye bolt", 1, "safety (hung use)"),
    # supplied with their parts (check they come with them)
    ("set screws supplied with pulleys / coupling / collars", 0,
     "80T 2x M4, 16T x2 2x M3 each, 120T 2x M4, flange coupling, 3 collars' clamp screws"),
    ("M12 interlock PG9 panel nuts, M12 vent plug O-ring", 0, "supplied with the receptacles / vent"),
    # consumables
    ("Cable tie 3.6 mm x 150", 10, "PoE splitter saddles 2, cable loops: base 4, passive arm 2, drive arm 1, crossbar 1"),
    ("Threadlocker medium (blue)", 0, "METAL-METAL ONLY: stator pin nut, pulley + collar + coupling set screws"),
    ("Slow 2-part epoxy", 0, "magnet cap on the passive stub. NO anaerobics on printed ASA/PETG (stress cracking)"),
]
