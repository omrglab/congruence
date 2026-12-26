"""Milestone 4 (+ sealing pass, + plug-in covers 2026-12-15): yoke on the filleted envelope (E.yoke_solid /
yoke_shell). One-piece printed U + 3 caps cut from the envelope itself, so the outside stays one continuous
filleted shape: drive-arm panel (the 80T passes its opening), passive-arm panel (encoder PCB on it),
crossbar back cap (tilt motor goes in here; yoke board on it). Arm panels: black + clear PETG (one AMS print),
field inside the lip 1.4 thick.
Sealing (IP54), PLUG-IN: each cap carries a 5 mm lip that plugs into its opening; a 2 mm EPDM/silicone cord in a
groove on the lip's outer face is squeezed SIDEWAYS (25 %) against a straight 5.6 mm collar in the body. The seal
force is reacted round the lip itself, so the 1.8 mm plates need no clamp force (the old face seal needed
hundreds of N round a 380 mm loop held by 4 screws in the lower half: the arch tops could not be compressed).
Screws only retain + stiffen: 6 per arm panel (2 at the tip since 2026-12-25), 4 on the crossbar cap, line-to-line locating cones (base 6.4, tip 5.0, 1.0) kept, because the
caps close the C-sections (stiffness_fea). Every screw is OUTSIDE the seal (dry, no washer): arm openings carry a
rounded notch round each screw boss, crossbar screws sit outboard of the opening. Arm panels: two-material PETG, black border + clear arch window;
a 7 mm 3535 strip on a wall round the window, LEDs facing its centre, hidden behind the border.
608-2RS + flinger discs on the carrier hubs. Adhesive ePTFE vent patch over a 3 mm hole in the crossbar floor.
The shell interior is one connected cavity, so wiring runs shaft -> crossbar -> arms with no holes."""
import math
from build123d import Polyline, make_face, Box, Pos, Rot, extrude, Circle, SlotCenterToCenter, Cone, Cylinder, Align, Plane, \
    Location, RectangleRounded, offset, Kind
import params as P
import parts_db as DB
import envelopes as E
from lib import cyl_z, cyl_x

FC, M40 = DB.FLANGE_COUPLING_12, DB.TILT_MOTOR
D2 = P.ARM_DEPTH / 2
TENS = 1.5                                   # tilt motor slot half-travel along Z
BIG = 400.0
COVER_T = 1.8                                # cap plates: 4 perimeters
XD = P.ARM_OUTER_X - COVER_T                 # drive cap inner plane (cap is x >= XD)
XP = P.ARM_OUTER_XP - COVER_T                # passive cap inner plane (cap is x <= -XP)
# side-panel bottom edge: on the crease where a bottom chamfer meets the outer face (None = plain round bottom)
PANEL_Z0 = E.bottom_z_at(P.ARM_OUTER_X) if E.STYLE["bottom"][0] == "chamfer" else None
ZOPEN_BOT = (PANEL_Z0 + P.WALL) if PANEL_Z0 is not None else None    # arm opening floor: 2.4 land under the panel edge
YB = D2 - COVER_T                            # crossbar cap inner plane (cap is y >= YB)
XB = 66.0                                    # crossbar cap half width (screws outboard of the opening)
XO = 56.5                                    # crossbar opening half width: the yoke board (x -56..+17) passes inside the lip
# Counterbored cap screws (2026-12-15, no raised heads): DIN 7984 M3x6 thin-head SHCS in a CB_R x CB_D
# counterbore. The 1.8 plate is too thin, so each screw point has a SPIG_R x SPIG_L spigot on the inside that
# seats in a socket in the body boss: 1.2 under the head, backed directly by the boss (compression only). The
# spigots also locate the caps (replaces the cones).
SPIG_R, SPIG_L, SOCK_CLR = 3.6, 1.6, 0.1        # 0.65 wall round the counterbore
CB_R, CB_D = 2.95, 2.2                       # DIN 7984 M3 head 5.5 x 2.0 -> 0.2 below the surface
ZB0, ZB1 = P.CROSSBAR_BOT_Z, P.CROSSBAR_TOP_Z
ZT = ZCAP = ZB1
INSERT_D, INSERT_L = DB.INSERT_M3["hole_d"], 6.0
VENT_XY = (-40.0, -4.0)                      # on the floor flat, clear of the front facets
# plug-in lip + radial seal
LIP_D, LIP_CLR, LIP_T = 5.0, 0.15, 2.8       # lip depth, radial clearance to the collar, lip wall
GROOVE_D, GROOVE_W, GROOVE_X = 1.35, 2.8, 2.6    # groove radial depth (2 mm cord -> 1.5 = 25 %), width, centre depth
# Crossbar cap: deeper lip (2026-12-25). The crossbar's rear bottom edge is a 45 deg chamfer from y 26 on, so the shallow cord
# pressed on a wall running out to nothing. Lip end y 23.6 clears the cup screw heads (23.5).
XLIP_D, XGROOVE_X, XCOLLAR_D = 6.6, 4.4, 7.2
def _dim(key): return (XLIP_D, XGROOVE_X, XCOLLAR_D) if key == "x" else (LIP_D, GROOVE_X, COLLAR_D)
OPEN_R = 7.0                                 # convex corner radius of the openings (strip bends round the lip, r >= 2.5)
NOTCH_R, NOTCH_F = 4.85, 3.0                 # arm screw notch: boss radius kept outside the opening, concave round
COLLAR_D = LIP_D + 0.6                       # straight sealing collar depth in the body
DIFF_T = 0.4                                 # panel field relief: clear field inside the lip is 1.8 - 0.4 = 1.4 thick
STRIP_W, STRIP_T = 7.0, 2.0                  # 3535 RGB strip (WS2812B/SK6812-3535 class) on 7 mm FPC, non-waterproof
ARM_LIP_D, LIP_T2 = LIP_D, 1.6               # arm lips: seal only (the strip has its own wall round the window)
# two-material arm panels: black PETG border + clear PETG window (one AMS print). Window = arch concentric with the
# arm tip, kept inside the screw notches so the lit outline is the window, not the seal path.
WIN_RC = 3.0                                   # octagonal window corner radius (3535 strip bend)
WIN_W2, WIN_ZB, WIN_RB = 17.0, -97.0, 8.0   # 17 (was 18): the counterbore bosses widen the lip notches     # window half width, bottom, bottom corner radius (top: r WIN_W2 about TIP_ZC)
STRIP_G = (0.5, 2.5)                          # strip outward of the window edge (LED face hidden 0.5 behind the border)
RIB_G, RIB_TIP = (2.55, 3.75), 7.1            # strip wall: outward band, tip depth from the panel plane (1.5 to the 80T)
BULK_T = 3.2                                  # tilt-motor bulkhead (drive arm inner wall below the crossbar top)
BULK_PASS = (23.0, 28.0, 7.0)                 # bulkhead cable pass: y range, height above the floor
BOARD_BOSS_R = 4.0                            # yoke-board standoffs on the crossbar cap (2 mm wall round the insert)
XBAR_RIBS = (-38.0, -24.0, -10.0, 4.0, 24.0, 40.0)   # cap ribs, clear of the board bosses (5 deep, the board is 8.4 off)
XSK = (1.2, 4.0, 0.15, 51.5)                  # cap skirt over the OUTSIDE of the top wall: thickness, depth, gap, half length
BOSS_R, BOSS_L = 4.55, 8.5                   # arm-panel insert bosses (merge into the collar + wall)


def slab_x(x0, x1):
    return Pos((x0 + x1) / 2, 0, 0) * Box(abs(x1 - x0), BIG, BIG)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


# tip pair: on the 45 deg tip corners, same 4.3 edge distance; notch reaches r 28.4, the 80T path needs 27.5
TIP_SCREW = 23.5


def _arm_screws(sgn, z_top):
    """Screws just inside the skin (front/back walls), notched out of the opening; bottom pair in the corners."""
    x = XD if sgn > 0 else -XP
    zb = (PANEL_Z0 if PANEL_Z0 is not None else ZB0) + 4.4
    return [(x, sy * 27.7, z_top) for sy in (1, -1)] + [(x, sy * 27.7, zb) for sy in (1, -1)] + \
        [(x, sy * TIP_SCREW, TIP_SCREW) for sy in (1, -1)]
DRIVE_SCREWS = _arm_screws(1, -60.0)       # top pair below the 80T path (it passes the opening, r 27.5)
PASSIVE_SCREWS = _arm_screws(-1, -30.0)
XBAR_SCREWS = [(s * 61.4, YB, z) for s in (1, -1) for z in (ZB0 + P.WALL + 2.0, ZT - P.WALL - 2.0)]


def _arm_open(sgn):
    """Arm opening at the cap inner plane (YZ face at x = +XD / -XP): cavity section, floor raised to the panel
    land, corners >= OPEN_R."""
    xc = XD if sgn > 0 else -XP
    thin = E.arm_section(P.WALL) & slab_x(xc - sgn * 0.05, xc)
    if ZOPEN_BOT is not None:
        thin &= box(-BIG, BIG, -BIG, BIG, ZOPEN_BOT, BIG)
    f = max(thin.faces(), key=lambda q: sgn * q.center().X)
    for (_, y, z) in (DRIVE_SCREWS if sgn > 0 else PASSIVE_SCREWS):
        f -= Location(Plane(origin=(xc, y, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))) * Circle(NOTCH_R)
    f = offset(offset(f, NOTCH_F, kind=Kind.ARC), -NOTCH_F, kind=Kind.ARC)          # round the notch roots
    return offset(offset(f, -OPEN_R, kind=Kind.ARC), OPEN_R, kind=Kind.ARC)


def _xbar_open():
    z0, z1 = ZB0 + P.WALL, ZT - P.WALL
    return Location(Plane(origin=(0, YB, (z0 + z1) / 2), x_dir=(1, 0, 0), z_dir=(0, -1, 0))) * \
        RectangleRounded(2 * XO, z1 - z0, 4.0)


ARM_OPEN = {1: _arm_open(1), -1: _arm_open(-1)}
XBAR_OPEN = _xbar_open()
_DIR = {1: (-1, 0, 0), -1: (1, 0, 0), "x": (0, -1, 0)}          # into the body from each cap plane


def _band(face, key, a, b, d0, d1):
    """Ring between inward 2D offsets a < b of an opening face, from depth d0 to d1 into the body."""
    fo = offset(face, -a, kind=Kind.ARC) if a > 0 else (offset(face, -a, kind=Kind.ARC) if a < 0 else face)
    fi = offset(face, -b, kind=Kind.ARC)
    dv = _DIR[key]
    sh = Pos(dv[0] * d0, dv[1] * d0, dv[2] * d0)
    return sh * (extrude(fo, amount=d1 - d0, dir=dv) - extrude(fi, amount=d1 - d0, dir=dv))


def _prism(face, key, depth):
    return extrude(face, amount=depth, dir=_DIR[key])


def lip(face, key, depth=None):
    ld, gx, _ = _dim(key); depth = depth or ld
    s = _band(face, key, LIP_CLR, LIP_CLR + LIP_T, 0.0, ld) - \
        _band(face, key, LIP_CLR - 0.05, LIP_CLR + GROOVE_D, gx - GROOVE_W / 2, gx + GROOVE_W / 2)
    if depth > ld:                        # strip carrier: inner face continuous, thinner wall behind the seal
        s += _band(face, key, LIP_CLR + LIP_T - LIP_T2, LIP_CLR + LIP_T, ld - 0.01, depth)
    return s


def cord(face, key):
    """2 mm cord in the lip groove, shown compressed to the groove + clearance (1.5 radial)."""
    gx = _dim(key)[1]
    return _band(face, key, 0.02, LIP_CLR + GROOVE_D - 0.02, gx - GROOVE_W / 2 + 0.2, gx + GROOVE_W / 2 - 0.2)


def _collar(face, key, region):
    """Straight sealing collar: body material in the first COLLAR_D outside the opening prism (fills the
    crest-top wedge and the raised floor), limited to region."""
    full = E.yoke_solid(0.0)
    if key == "x":
        sl = box(-BIG, BIG, YB - XCOLLAR_D, YB, -BIG, BIG)
    else:
        xc = XD if key > 0 else -XP
        sl = slab_x(xc - key * COLLAR_D, xc)
    return (full & sl & region) - _prism(face, key, _dim(key)[2] + 0.01)




def _into(solid, x, y, z, axis, sgn):
    """Place a solid built along +Z from the cap plane at (x,y,z), pointing INTO the body."""
    r = Rot(0, -90, 0) if (axis == "x" and sgn > 0) else Rot(0, 90, 0) if axis == "x" else Rot(90, 0, 0)
    return Pos(x, y, z) * r * solid


def _cyl(r, h):
    return Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))


def _spigot():
    """Cap spigot (built along +Z from the cap plane), 0.3 lead chamfer at the tip."""
    return _cyl(SPIG_R, SPIG_L - 0.3) + Pos(0, 0, SPIG_L - 0.3) * \
        Cone(SPIG_R, SPIG_R - 0.3, 0.3, align=(Align.CENTER, Align.CENTER, Align.MIN))


def _hole(x, y, z, axis, sgn):
    """Body side: spigot socket (0.4 lead-in at the mouth) + insert hole below it."""
    r = SPIG_R + SOCK_CLR
    s = Pos(0, 0, -0.01) * Cone(r + 0.4, r, 0.4, align=(Align.CENTER, Align.CENTER, Align.MIN)) + _cyl(r, SPIG_L + 0.1)
    return _into(s, x, y, z, axis, sgn) + \
        _into(Pos(0, 0, SPIG_L + 0.05) * _cyl(INSERT_D / 2, INSERT_L), x, y, z, axis, sgn)


def _arm_boss(x, y, z, sgn):
    """Insert boss behind the notch: merges into the collar and the front/back wall."""
    return _into(_cyl(BOSS_R, BOSS_L), x, y, z, "x", sgn) & E.yoke_solid(0.0)


def _xbar_boss(x, y, z):
    """Round insert boss along -Y from the cap plane: socket SPIG_L + insert hole + 0.5 floor."""
    L = SPIG_L + 0.05 + INSERT_L + 0.5
    return Pos(x, y, z) * Rot(90, 0, 0) * _cyl(BOSS_R, L)


def body():
    s = E.yoke_shell()
    full = E.yoke_solid(0.0)
    # tilt bearing seats, 626 since 2026-12-20 (2026-12-15, was a 5.5 deep bore with the ring 1.5 proud and nothing outboard): full-depth pocket,
    # 1 mm lip on the INBOARD side (ID 16, outer-ring face only), 6 crush ribs (bore 22.4, rib tips 21.8 -> 0.1 a
    # side on the 22.0 ring: no radial play whatever the printer does), DIN 472 22 circlip groove outboard. The
    # outer ring is trapped lip <-> circlip; the wave washer keeps both rings on their lips in running.
    import math as _m
    b0 = P.TILT_BRG_X - P.BRG_TILT[2] / 2
    C = P.CIRCLIP_TILT
    be = b0 + P.BRG_TILT[2]                                        # ring outboard face
    # DRIVE side: no circlip - the 80T face is 1.8 outboard of the ring (shim 0.5 + wave washer 1.3), the boss stops 1.3 short of it.
    # There the ring is held on its lip by the wave-washer preload (every running axle load pushes it INTO the lip)
    # and by the crush-rib press when the axle is out. PASSIVE side: circlip.
    Dh = P.BRG_TILT[1] / 2                                     # ring outer radius (9.5 for the 626)
    boss_r = Dh + 4.0                                          # was 15.0 on the 608 (r 11)
    lip_r = Dh - 3.0                                           # lip on the outer ring only (ID 13 on the 626; was 16)
    for sx in (1, -1):
        hi = be + C["groove_w"] + 0.8 if sx < 0 else be + 0.5
        lo = b0 - 1.0
        s += cyl_x(boss_r, hi - lo, min(sx * lo, sx * hi), y=0, z=0)
        s -= cyl_x(Dh + 0.2, hi - b0 + 1.0, min(sx * b0, sx * (hi + 1.0)), y=0, z=0)  # bore D + 0.4 (+ lead out)
        if sx < 0:
            s -= cyl_x(C["groove_d"] / 2, C["groove_w"], min(sx * be, sx * (be + C["groove_w"])), y=0, z=0)
        for k in range(6):                                                           # crush ribs in the ring length
            a = _m.radians(30 + 60 * k)
            s += cyl_x(0.5, P.BRG_TILT[2] - 0.6, min(sx * (b0 + 0.6), sx * be), y=(Dh + 0.4) * _m.cos(a), z=(Dh + 0.4) * _m.sin(a))
        s -= cyl_x(lip_r, 3.0, min(sx * (lo - 1.0), sx * (lo + 2.0)), y=0, z=0)
    # tilt-motor bulkhead: the drive-arm inner wall continued down to the crossbar floor (below the crossbar top the
    # U is otherwise one open cavity: the motor had nothing to bolt to). BULK_T thick, merged 1.4 into floor/front/
    # back/top walls; spot-faced 0.8 at the screws so the DIN 125 seat stays at ARM_INNER_X + WALL (fasteners.py)
    s += box(P.ARM_INNER_X, P.ARM_INNER_X + BULK_T, -BIG, BIG, ZB0 - 1, P.CROSSBAR_TOP_Z + 1.0) & E.yoke_solid(1.0)
    for a in (1, -1):
        for b in (1, -1):
            s -= Pos(P.ARM_INNER_X + P.WALL + 1.5, a * M40["hole_pitch"] / 2, P.TILT_MOTOR_Z + b * M40["hole_pitch"] / 2) * \
                Rot(0, 90, 0) * extrude(SlotCenterToCenter(2 * TENS, 7.6, rotation=0), 1.5, both=True)
    # cable pass through the bulkhead (drive-panel LED pigtail -> yoke board), back-bottom corner, clear of the motor
    s -= box(P.ARM_INNER_X - 1, P.ARM_INNER_X + BULK_T + 1, BULK_PASS[0], BULK_PASS[1], ZB0 + P.WALL - 0.5,
             ZB0 + P.WALL + BULK_PASS[2])
    # tilt motor face on the bulkhead: boss slot + 4 M3 slots along Z (belt tension)
    for (dy, dz, d) in [(0, 0, M40["boss_d"] + 1.0)] + [(a * M40["hole_pitch"] / 2, b * M40["hole_pitch"] / 2, 3.4)
                                                       for a in (1, -1) for b in (1, -1)]:
        s -= Pos(P.ARM_INNER_X + 3, dy, P.TILT_MOTOR_Z + dz) * Rot(0, 90, 0) * \
            extrude(SlotCenterToCenter(2 * TENS, d, rotation=0), 8, both=True)
    zf = ZB0
    # crossbar floor ribs, kept OUT of the tilt motor's insertion path (|y| < 21.2 for x > -16) and the cup screws
    for yy in (23.5, -23.5):
        s += box(-45.0, -17.5, yy - 0.8, yy + 0.8, zf + P.WALL - 0.1, zf + P.WALL + 8.0) & E.yoke_solid(1.0)
    s += box(-34.8, -33.2, -(YB - 0.1), YB - XCOLLAR_D - 0.5, zf + P.WALL - 0.1, zf + P.WALL + 8.0) & E.yoke_solid(1.0)
    # sealing collars (straight bores for the plug-in lips)
    s += _collar(ARM_OPEN[1], 1, box(-BIG, BIG, -BIG, BIG, -BIG, BIG))
    s += _collar(ARM_OPEN[-1], -1, box(-BIG, BIG, -BIG, BIG, -BIG, BIG))
    s += _collar(XBAR_OPEN, "x", box(-XB - 0.5, XB + 0.5, -BIG, BIG, ZB0 - 1, ZT))    # to the cap seam: no leak path
    # cut the caps off
    s -= slab_x(XD, BIG)
    s -= slab_x(-BIG, -XP)
    if PANEL_Z0 is not None:                   # chamfered bottom: the body keeps the chamfer up to its crease
        s += full & slab_x(XD - 0.01, BIG) & box(-BIG, BIG, -BIG, BIG, ZB0 - 1, PANEL_Z0)
        s += full & slab_x(-BIG, -XP + 0.01) & box(-BIG, BIG, -BIG, BIG, ZB0 - 1, PANEL_Z0)
    s -= box(-XB, XB, YB, BIG, ZB0 - 1, ZCAP + 0.01)
    # open the faces through the collars
    s -= _prism(ARM_OPEN[1], 1, COLLAR_D + 1.0) & slab_x(XD - COLLAR_D - 1.0, XD + 0.01)
    s -= _prism(ARM_OPEN[-1], -1, COLLAR_D + 1.0) & slab_x(-XP - 0.01, -XP + COLLAR_D + 1.0)
    s -= _prism(XBAR_OPEN, "x", XCOLLAR_D + 1.0)
    # screw bosses + insert holes
    for (x, y, z) in DRIVE_SCREWS:
        s += _arm_boss(x, y, z, 1)
    for (x, y, z) in PASSIVE_SCREWS:
        s += _arm_boss(x, y, z, -1)
    for (x, y, z) in XBAR_SCREWS:
        s += _xbar_boss(x, y, z) & full
    for (x, y, z) in DRIVE_SCREWS:
        s -= _hole(x, y, z, "x", 1)
    for (x, y, z) in PASSIVE_SCREWS:
        s -= _hole(x, y, z, "x", -1)
    for (x, y, z) in XBAR_SCREWS:
        s -= _hole(x, y, z, "y", 1)
    s -= _xbar_skirt(XSK[2])
    # floor holes last (shaft, coupling bolts, vent)
    s -= cyl_z(FC["hub_d"] / 2 + 0.75, 10, zf + 5)                       # coupling hub passes up
    for ang in P.CUP_BOLT_ANG:
        a = math.radians(ang)
        s -= cyl_z(2.25, 10, zf + 5, P.CUP_BOLT_R * math.cos(a), P.CUP_BOLT_R * math.sin(a))
    s -= cyl_z(1.5, 10, zf + 5, *VENT_XY)
    s -= tape_recesses()
    # hex-key relief (r 1.85 = 2.5 key + 0.6): the lower tilt-motor screws (T4) had only 0.2 mm to the yoke, inside
    # print tolerance. Shaves <= 0.5 mm along each key path.
    for dy in (15.5, -15.5):
        s -= cyl_x(KEY_RELIEF_R, 40, P.TILT_MOTOR_FACE_X + P.WALL + 3.0, dy, P.TILT_MOTOR_Z - 15.5)
    return _pan_stop_seat(_stop_points(s)) + _tie_loops()


def _pan_stop_seat(s):
    """Two blind M4 insert holes from below in a solid block that grows from the front wall (prints without support)."""
    if not P.PAN_STOP_POINTS:
        return s
    r, h = DB.INSERT_M4["hole_d"] / 2, P.PS_HOLE + P.PS_FLOOR
    s += box(min(P.PS_LUG_X) - r - 2.4, max(P.PS_LUG_X) + r + 2.0, -D2, r + 2.4, ZB0, ZB0 + h) & E.yoke_solid(0.0)
    for x in P.PS_LUG_X:
        s -= cyl_z(r, P.PS_HOLE + 0.01, ZB0 + P.PS_HOLE, x, 0.0)
    return s


KEY_RELIEF_R = 1.85

# Zip tie loops: bars with a 2.4 x 4.6 slot for a 3.6 tie. Passive arm: encoder + LED cable down the inner
# wall. Drive arm: LED lead beside the bulkhead notch, below the belt. Crossbar floor: under the motor's way in (8.3 free).
def _tie_loops():
    s = None
    for (wx, sg, y, z) in ((-(P.ARM_INNER_X + P.WALL), -1, 0.0, -26.0), (-(P.ARM_INNER_X + P.WALL), -1, 0.0, -48.0), (P.ARM_INNER_X + BULK_T, 1, 20.5, -97.0 + 7.0)):
        a, b = sorted((wx - sg * 0.4, wx + sg * 5.4)); c, d = sorted((wx + sg * 0.6, wx + sg * 3.0))
        w = ((wx - sg * 0.4, y + 4.0), (wx + sg * 5.4, y + 4.0), (wx + sg * 5.4, y - 4.0), (wx - sg * 0.4, y - 9.8))
        q = Pos(0, 0, z - 2.5) * extrude(make_face(Polyline(*w, close=True)), 5.0, dir=(0, 0, 1)) - box(c, d, y - 2.3, y + 2.3, z - 4, z + 4)   # 45 deg underside (prints front down)
        s = q if s is None else s + q
    z = ZB0 + P.WALL
    for x, y in ((-47.0, 13.5),):
        w = ((0, y + 4.0, z - 0.4), (0, y + 4.0, z + 5.4), (0, y - 4.0, z + 5.4), (0, y - 9.8, z - 0.4))
        s += Pos(x - 2.5, 0, 0) * extrude(make_face(Polyline(*w, close=True)), 5.0, dir=(1, 0, 0)) - box(x - 4, x + 4, y - 2.3, y + 2.3, z + 0.6, z + 3.0)
    return s


# Tilt-stop attachment points: 2 M3 inserts per side in the passive arm's inner wall for a screw-on
# printed stop arm (tilt_stop.py). Inserts go in from the CAVITY side against a 1.4 shoulder, so a screw pulls them tight;
# the back of each is sealed with a dab of neutral-cure silicone. Unused: M3x6 set screws as flush plugs.
STOP_R, STOP_PHI = 18.5, (35.0, 75.0)          # polar from the tilt axis; phi from +Y (and mirrored) toward +Z
STOP_SHOULDER, STOP_BOSS_R, STOP_BOSS_L = 1.4, 4.2, 9.0   # boss length from the inner face
STOP_XYZ = [(-P.ARM_INNER_X, s * STOP_R * math.cos(math.radians(a)), STOP_R * math.sin(math.radians(a)))
            for s in (1, -1) for a in STOP_PHI]
STOP_LAND_R = 5.0                              # no tape recess here: the stop arm seats on the wall itself


def _stop_points(s):
    for (x, y, z) in STOP_XYZ:
        s += cyl_x(STOP_BOSS_R, STOP_BOSS_L - 0.5, x - STOP_BOSS_L, y, z)
    for (x, y, z) in STOP_XYZ:
        s -= cyl_x(1.7, STOP_BOSS_L + 2, x - STOP_BOSS_L - 1, y, z)
        s -= cyl_x(INSERT_D / 2, DB.INSERT_M3["l"] + 0.01, x - STOP_SHOULDER - DB.INSERT_M3["l"], y, z)
        s -= cyl_x(2.4, STOP_BOSS_L, x - STOP_SHOULDER - DB.INSERT_M3["l"] - STOP_BOSS_L, y, z)      # iron + silicone cup
    return s


TAPE_D = 0.3                                   # recess depth for 50 um aluminium foil tape (edges cannot lift)


def tape_recesses():
    """Laser-facing faces (arm inner faces, crossbar top) get aluminium tape in 0.3 mm recesses."""
    zlo = ZB1 + 6.0
    r = None
    for sx in (1, -1):
        x0, x1 = sorted((sx * P.ARM_INNER_X, sx * (P.ARM_INNER_X + TAPE_D)))
        f = (E.arm_section(6.0) & slab_x(x0 - 0.01 * sx, x1) & box(-BIG, BIG, -BIG, BIG, zlo, BIG)) - \
            cyl_x(17.0, 4.0, min(x0, x1) - 1.0)
        if sx < 0:
            for (_, y, z) in STOP_XYZ:
                f -= cyl_x(STOP_LAND_R, 4.0, min(x0, x1) - 1.0, y, z)
        r = f if r is None else r + f
    r += box(-(P.ARM_INNER_X - 8.0), P.ARM_INNER_X - 8.0, -(D2 - 6.0), D2 - 6.0, ZB1 - TAPE_D, ZB1 + 0.01)
    return r



YB_BOARD = dict(c=(-19.5, ZB0 + 30.7), back_y=YB - 8.4)   # yoke board centre (x, z); Pico edge 1.4 above the pan collar


def _yoke_board_bosses():
    import boards
    s, h = None, None
    for (x, z, _) in boards.BOARDS["yoke"]["holes"]:
        gx, gz = YB_BOARD["c"][0] + x, YB_BOARD["c"][1] + z
        h0 = YB + 0.5 - YB_BOARD["back_y"]
        b = Pos(gx, YB_BOARD["back_y"] + h0 / 2, gz) * Rot(90, 0, 0) * Cylinder(BOARD_BOSS_R, h0)
        i = Pos(gx, YB_BOARD["back_y"] + (INSERT_L + 1.0) / 2 - 0.01, gz) * Rot(90, 0, 0) * \
            extrude(Circle(INSERT_D / 2), (INSERT_L + 1.0) / 2, both=True)       # +1 mm melt room
        s = b if s is None else s + b
        h = i if h is None else h + i
    return s, h


def encoder_post_xyz():
    """[(y, z)] of the 4 encoder posts (screws first, then pegs) and x of the board's back face."""
    import mirror_module as MM
    import boards
    H = boards.BOARDS["encoder"]["holes"]                          # boards.placed(): local x = +Y, local y = +Z
    return [(x, y) for (x, y, _) in H], -(MM.MAG_X0 + MM.ENC_GAP + MM.CHIP_H + boards.EB["t"])


def _encoder_posts():
    """4 round posts on the passive cover at the module's corner holes: 2 with M3 pilots, 2 with centring pegs
    (2026-12-24; were 3 snap posts on the board edges, which would have landed on the module's solder pads)."""
    import boards
    pts, xb = encoder_post_xyz()
    x_cov = -XP - DIFF_T - 0.01
    s = None
    for i, (y, z) in enumerate(pts):
        p = Pos((x_cov + xb) / 2, y, z) * Rot(0, 90, 0) * Cylinder(3.1, xb - x_cov)
        if i < 2:
            p -= Pos(xb - 2.5 + 0.01, y, z) * Rot(0, 90, 0) * Cylinder(boards.ENC_PILOT_D / 2, 5.0)
        else:
            p += Pos(xb, y, z) * Rot(0, 90, 0) * boards.encoder_peg()
        s = p if s is None else s + p
    return s


def _xbar_skirt(gap=0.0):
    """Tongues on the crossbar cap that hold the long top wall against the cord (2026-12-25; the bottom wall is held by the flange cup). gap > 0: the rebate."""
    t, d, _, hx = XSK
    r = box(-hx - gap, hx + gap, YB - d - gap, YB + 0.01, ZB0 - 2, ZT + 2)
    return (r & box(-BIG, BIG, -BIG, BIG, ZT - t - gap, ZT + 1))


def covers():
    full = E.yoke_solid(0.0)
    drive = full & slab_x(XD, BIG)
    passive = full & slab_x(-BIG, -XP)
    if PANEL_Z0 is not None:                   # panel bottom edge = the crease of the bottom chamfer
        drive &= box(-BIG, BIG, -BIG, BIG, PANEL_Z0, BIG)
        passive &= box(-BIG, BIG, -BIG, BIG, PANEL_Z0, BIG)
    cb = full & box(-XB, XB, YB, BIG, ZB0 - 1, ZCAP)
    drive += lip(ARM_OPEN[1], 1, ARM_LIP_D)
    passive += lip(ARM_OPEN[-1], -1, ARM_LIP_D)
    cb += lip(XBAR_OPEN, "x")
    o = P.ARM_OUTER_X
    for (x, y, z) in DRIVE_SCREWS:
        drive += _into(_spigot(), x, y, z, "x", 1)
    for (x, y, z) in PASSIVE_SCREWS:
        passive += _into(_spigot(), x, y, z, "x", -1)
    for (x, y, z) in XBAR_SCREWS:
        cb += _into(_spigot(), x, y, z, "y", 1)
    for (x, y, z) in DRIVE_SCREWS:
        drive -= cyl_x(1.7, 10, x - 4, y, z) + cyl_x(CB_R, CB_D + 1, o - CB_D, y, z)
    for (x, y, z) in PASSIVE_SCREWS:
        passive -= cyl_x(1.7, 14, x - 9, y, z) + cyl_x(CB_R, CB_D + 1, -o - 1, y, z)
    for (x, y, z) in XBAR_SCREWS:
        cb -= Pos(x, y + 2, z) * Rot(90, 0, 0) * extrude(Circle(1.7), 8, both=True)
        cb -= Pos(x, D2 - CB_D, z) * Rot(-90, 0, 0) * _cyl(CB_R, CB_D + 1)
    cb += _xbar_skirt() & full
    # ribs tying the long top and bottom lips together (2026-12-25): the cord pushes both inward, the ribs carry it straight across
    zi = [ZB0 + P.WALL + LIP_CLR + LIP_T - 0.3, ZT - P.WALL - LIP_CLR - LIP_T + 0.3]
    for x in XBAR_RIBS:
        cb += box(x - 1.0, x + 1.0, YB - 5.0, YB + 0.5, *zi)
    bb, bh = _yoke_board_bosses()
    cb = cb + bb - bh
    drive -= _diffuser_pocket(1)
    passive -= _diffuser_pocket(-1)
    drive += _strip_wall(1)
    passive += _strip_wall(-1)
    passive += _encoder_posts()
    return drive, passive, cb


def _diffuser_pocket(sgn):
    """Field relief: the clear field inside the lip is 1.4 thick (mass), DIFF_T off the inner face."""
    f = offset(ARM_OPEN[sgn], -(LIP_CLR + LIP_T), kind=Kind.ARC)
    return Pos(sgn * DIFF_T, 0, 0) * extrude(f, amount=DIFF_T, dir=_DIR[sgn])


def cords():
    """2 mm cord in the three lip grooves (shown compressed)."""
    return cord(ARM_OPEN[1], 1) + cord(ARM_OPEN[-1], -1) + cord(XBAR_OPEN, "x")


def window_face(sgn):
    """Clear window outline in the panel plane (x = XD / -XP). Round tip: flat-bottomed arch concentric with
    the tip. Octagonal tip: elongated octagon, top chamfers parallel to the tip chamfers (even border b), the
    same chamfer at the bottom; corners R WIN_RC for the strip bend."""
    x = XD if sgn > 0 else -XP
    w, zc = WIN_W2, E.TIP_ZC
    if E.STYLE["tip"] == "oct":
        d2 = P.ARM_DEPTH / 2
        b = d2 - w                                              # border width
        zt = zc + d2 - b
        c = E.TIP_OCT - b * (2 - math.sqrt(2))
        pts = [(-w + c, WIN_ZB), (w - c, WIN_ZB), (w, WIN_ZB + c), (w, zt - c), (w - c, zt), (-w + c, zt),
               (-w, zt - c), (-w, WIN_ZB + c)]
        f = E._round_poly(pts, {k: WIN_RC for k in range(8)})
    else:
        f = E._round_poly([(-w, WIN_ZB), (w, WIN_ZB), (w, zc), (-w, zc)], {0: WIN_RB, 1: WIN_RB}) + \
            Pos(0, zc) * Circle(w)
    return Location(Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))) * f


def window(sgn):
    """The clear part of the panel: window prism through the plate only."""
    xa, xb = (XD - 0.01, P.ARM_OUTER_X + 1) if sgn > 0 else (-P.ARM_OUTER_XP - 1, -XP + 0.01)
    return extrude(window_face(sgn), amount=8, both=True) & slab_x(xa, xb)


def _strip_wall(sgn):
    w = _band(window_face(sgn), sgn, -RIB_G[1], -RIB_G[0], -DIFF_T, RIB_TIP)
    return w - box(-BIG, BIG, -3.0, 3.0, -BIG, WIN_ZB)                 # pigtail slot, bottom middle


def panel_strips():
    """3535 strip (7 mm) on the window's strip wall, LEDs facing the window centre, hidden 0.5 behind the
    black border; gap at the bottom middle where the pigtail leaves."""
    out = []
    for sgn in (1, -1):
        st = _band(window_face(sgn), sgn, -STRIP_G[1], -STRIP_G[0], -DIFF_T + 0.05, -DIFF_T + STRIP_W)
        out.append(st - box(-BIG, BIG, -6.0, 6.0, -BIG, WIN_ZB))
    return out


def add(R):
    R.add("yoke body (printed)", body(), "shell", "yoke", rho=P.RHO_ASA, printed=True)
    d, p, c = covers()
    wd, wp = d & window(1), p & (window(-1) + _encoder_posts())     # encoder posts stand on the window: clear
    R.add("cover drive arm", d - wd, "shell", "yoke", rho=P.RHO_PETG, printed=True)
    R.add("cover drive arm window (clear PETG)", wd, "glass", "yoke", rho=P.RHO_PETG, printed=True)
    R.add("cover passive arm", p - wp, "shell", "yoke", rho=P.RHO_PETG, printed=True)
    R.add("cover passive arm window (clear PETG)", wp, "glass", "yoke", rho=P.RHO_PETG, printed=True)
    R.add("cover crossbar", c, "accent", "yoke", rho=P.RHO_ASA, printed=True)
    R.add("yoke cords 2mm", cords(), "elec", "yoke", mass_g=6)
    sd, sp = panel_strips()
    R.add("panel LED strip drive 3535 7mm", sd, "elec", "yoke", mass_g=5)
    R.add("panel LED strip passive 3535 7mm", sp, "elec", "yoke", mass_g=5)
    R.add("aluminium tape (laser faces)", tape_recesses(), "tape", "yoke", mass_g=2)
    R.add("yoke ePTFE vent patch", cyl_z(5.0, 0.3, ZB0 + P.WALL + 0.3, *VENT_XY), "elec", "yoke", mass_g=0.2)
