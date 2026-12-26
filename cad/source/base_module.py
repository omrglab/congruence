"""Milestone 3: base. NO machined metal: the hanging path is three columns of catalogue steel
(clamp bolt -> DIN 6334 coupling nut -> DIN 976 M10 stud -> DIN 440 washer over the fixed bearing).
The printed tub only locates the columns, carries the electronics and seals (IP54 upright).
Front = -Y, rear = +Y (RJ45, vent), clamps under the 0/180 deg columns, safety eye at -90.
No LCD (cost-down): units are pre-addressed and configured over the web page. The front (-Y) wall carries
the base board, a 5 mm RGB status LED (dome in a wall hole) and an engraved ring over the factory-reset hall.
Size (study 8l, option E + D): 174 square, vertical to BASE_TAPER_Z then tapering to 152 at the lid top,
centred BASE_CY behind the pan axis. Plug-in lid: a 10 mm spigot with a radial 3 mm cord seals inside the
tapered wall (no inward rim, so the pan cartridge drops straight in); 4x M4 into wall bosses on the +-X sides."""
import math
from build123d import (Cylinder, Box, Pos, Rot, extrude, loft, RectangleRounded, Circle, Polyline, make_face, Plane,
                       Location, fillet, chamfer, Axis, RegularPolygon, Torus, Cone, Align)
import params as P
import parts_db as DB
from lib import cyl_z, tube_z, cyl_x, MIN_, MAX_
from pan_module import COL_XY, hexagon

W, WALL, CY = P.BASE_W, P.BASE_WALL, P.BASE_CY
TUB_TOP_Z = P.BASE_TOP_Z - P.LID_T
R_CORNER = 20.0
BOSS_D = 30.0
CN = DB.COUPLING_NUT_M10
SPIG = (10.0, 4.5, 0.3)                  # lid spigot depth, thickness, clearance to the tub rim (narrowest point)
GROOVE = (3.2, 1.5, 2.5)                 # cord groove in the spigot outer face: height, depth, centre below the rim
# The tub narrows upward, so the spigot is STRAIGHT (sized to the rim). The 3 mm EPDM cord protrudes 1.5; the
# taper opens the gap to ~0.74 at the groove -> ~25 % squeeze seated (~37 % passing the chamfered rim).
LID_SCREW_Y = (-30.0, 30.0)              # M4 lid screws on the +-X sides (from the base centre)
RJ = DB.ETHERCON_IP65                       # was a generic IP67 RJ45 M25 bulkhead (2026-12-15)
RJ_XZ = (48.0, P.FLOOR_TOP_Z + 55.0)
M12 = DB.M12_PANEL
IL_XZ = {"IN": (-26.8, P.FLOOR_TOP_Z + 55.0), "OUT": (-49.5, P.FLOOR_TOP_Z + 55.0)}   # laser interlock loop, rear wall, clear of the pan motor (|x| < 23)
VENT = DB.VENT_M12
VENT_XZ = (-48.0, P.FLOOR_TOP_Z + 30.0)              # above the light-ring jog
BOARD = (150.0, 60.0)                    # base board on the front (-Y) wall (X x Z), local x = global -X
BOARD_Y = CY - W / 2 + WALL + 6.0        # board back face (bosses 6 long)
BOARD_ZC = P.FLOOR_TOP_Z + 15.0 + BOARD[1] / 2
LED_XZ = (-60.0, BOARD_ZC + 15.0)         # status LED on the base board (board local 60, 15)
HALL_XZ = (-60.0, BOARD_ZC - 3.0)         # DRV5032 factory-reset hall (board local 60, -3)
LED_D = 5.0                               # 5 mm THT RGB, fitted from the BACK of the board, dome in the wall
POE = DB.POE_SPLIT_25W
# -X wall, over the column boss, output end (RJ45 + DC) to the front board, input end to the rear. Placed from its FRONT
# end, so a longer or shorter unit only changes the plug room at the rear wall.
POE_Y0 = -36.5
POE_BOX = (-(W / 2 - WALL - 2.5 - POE["h"] / 2), POE_Y0 + POE["l"] / 2, P.FLOOR_TOP_Z + 36.0 + POE["w"] / 2)


# Accent light ring (outside the sealed tub). The tub's bottom LR_Z is recessed LR_D, then a 45 deg jog
# back out (prints floor-down, no support). A 10 mm WS2812B 72/m strip sticks to the recess face;
# a translucent PETG ring (L section: web + bottom flange) slides up from below, its web flush with the
# wall and its top bevelled under the jog (lap, 0.6 gap), and is held by 8x M3 into inserts in the floor.
# Weather (strip is outside the tub seal): a 0.8 mm drip nose on the jog throws wall run-off clear of the
# lap; closed-cell EPDM foam tape on the flange, squeezed into a rebate in the tub bottom, seals the flange
# joint (rain on the tub bottom when hung, splash from below when upright); 8 weep slots through the web at
# the cavity floor drain it upright and face sideways when hung (the lap then drains the cavity downward).
LR_D, LR_Z, LR_T = 6.0, 11.0, 3.5         # recess depth (fits IP30 2.1 or IP65 ~2.8 strip), flat height, jog wall
LR_WEB, LR_FL_T, LR_FL_W, LR_GAP = 1.8, 1.6, 16.0, 0.6
STRIP_W, STRIP_T, STRIP_Z0 = 10.0, 2.8, 0.5  # FPC width, thickness (IP65 coated, worst case), bottom edge
NOSE = 0.8                                # drip nose proud of the wall
FOAM = (3.0, 2.0, 1.3)                    # EPDM foam tape width, free thickness, rebate depth (35 % squeeze)
FOAM_X = (W / 2 - LR_D - FOAM[0] - 0.2, W / 2 - LR_D)   # rebate band (inset from the outside face)
# 0.2 W off the side centres (was 0.3 W: 4 heads sat under the 30 mm swivel bases of the feet, 2026-12-15)
# Counterbored screws (2026-12-15, no raised heads). Light ring: DIN 7984 M3x6 in an LR_CB counterbore from below;
# the 1.6 flange is too thin, so each screw has an LR_SPIG spigot up into a pocket in the floor boss (1.2 under the
# head, backed by the boss). Screw circle 14 in from the edge (was 12.5) keeps the pockets 0.95 off the foam rebate.
LR_SPIG, LR_CB = (3.75, 1.8), (2.95, 2.2)
LR_SCREWS = [(sx * (W / 2 - 14.0), CY + sy * 0.2 * W) for sx in (1, -1) for sy in (1, -1)] + \
            [(sx * 0.2 * W, CY + sy * (W / 2 - 14.0)) for sx in (1, -1) for sy in (1, -1)]
# Lid: DIN 7984 M4x16 + nylon washer 4.3x9x1 (seals: the hole leads inside the lid cord) in a 9.6 x 4.0 counterbore
# that stays inside the 4 mm plate, floor on the screw lug (screws 6.0 in from the spigot face, was 4.5)
LID_CB = (4.8, 4.0)
LR_WIRE_XZ = (-23.0, P.BASE_BOT_Z + STRIP_Z0 + STRIP_W / 2)  # front face, Ø4.2, under the base board's LED connector
LR_WIRE_GAP = 12.0                         # strip ends either side of the wire hole


# Rim skirt (2026-12-25): the lid wraps over the OUTSIDE of the rim, so the cord cannot push the long front and rear walls
# away from the spigot (no lid screws there: the pan motor drops past the rear one). Flush with the wall, prints without support.
SK = (1.6, 7.0, 0.15)                    # skirt thickness, depth below the rim, gap
RIM_IN, RIM_H = 1.2, 16.0                # wall thickened inward by RIM_IN over the top RIM_H (45 deg start)


def rr(w, r):
    """Base outline (rounded square of width w) centred on the base centre (0, CY)."""
    return Pos(0, CY) * RectangleRounded(w, w, max(r, 0.5))


def half_w(z):
    """Outer half width at height z: vertical below BASE_TAPER_Z, then a straight taper to BASE_W_TOP at the lid top."""
    if z <= P.BASE_TAPER_Z:
        return W / 2
    return W / 2 - (z - P.BASE_TAPER_Z) / (P.BASE_TOP_Z - P.BASE_TAPER_Z) * (W - P.BASE_W_TOP) / 2


def shell(off, z0, z1):
    """Outer envelope offset inward by off (horizontal), from z0 to z1 (z1 may be above the taper start)."""
    s = None
    zt = P.BASE_TAPER_Z
    if z0 < zt:
        s = Pos(0, 0, z0) * extrude(rr(W - 2 * off, R_CORNER - off), min(z1, zt) - z0)
    if z1 > zt:
        za = max(z0, zt)
        f = loft([Pos(0, 0, za) * rr(2 * (half_w(za) - off), R_CORNER - off), Pos(0, 0, z1) * rr(2 * (half_w(z1) - off), R_CORNER - off)])
        s = f if s is None else s + f
    return s


SPIG_HALF = None


def spig_half():
    return half_w(TUB_TOP_Z) - WALL - RIM_IN - SPIG[2]          # spigot outer half width


def lid_screw_xy():
    xi = spig_half() - 6.0
    return [(sx * xi, CY + y) for sx in (1, -1) for y in LID_SCREW_Y]


FOOT_HEX = Rot(0, 0, 0)                  # nut flats face +-Y (corners +-X): clears the foam rebate and the board


RIB_W, RIB_H = 5.0, 14.0


def foot_xy(sx, sy):
    return sx * P.FOOT_X, CY + sy * P.FOOT_Y


def foot_top():
    return P.BASE_BOT_Z - P.CN_PROUD + DB.NUT_M8_TALL["l"] + P.FOOT_CEIL


def tie_lug(L=8.0, D=6.0, H=6.0):
    """Zip tie loop on a wall: wall at local x 0, reaching to +D, slot 2.4 x 4.6 along Z for a 3.6 tie,
    45 deg underside (no support)."""
    p = Polyline((-0.6, -D - 0.6), (0, -D), (D, 0), (D, H), (-0.6, H), close=True)
    s = extrude(Plane(origin=(0, L / 2, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * make_face(p), L)
    return s, Pos(1.0 + 1.2, 0, 0) * Box(2.4, 4.6, 60)


TIE_LUGS = [("+x", -22.0, P.FLOOR_TOP_Z + 40.0), ("+x", 30.0, P.FLOOR_TOP_Z + 40.0), ("+x", 4.0, P.FLOOR_TOP_Z + 40.0),
            ("+y", 12.0, P.FLOOR_TOP_Z + 60.0)]                         # wall, position along it, height


def tub():
    t = shell(0.0, P.BASE_BOT_Z, TUB_TOP_Z)
    t -= shell(WALL, P.FLOOR_TOP_Z, TUB_TOP_Z + 1.0)
    try:
        t = chamfer(t.edges().group_by(Axis.Z)[0], 1.5)
    except Exception:
        pass
    zr = TUB_TOP_Z - RIM_H
    t += shell(WALL - 0.5, zr, TUB_TOP_Z) - shell(WALL + RIM_IN, zr - 1, TUB_TOP_Z + 1) - \
        loft([Pos(0, 0, zr - 0.01) * rr(2 * (half_w(zr) - WALL), R_CORNER - WALL), Pos(0, 0, zr + RIM_IN) * rr(2 * (half_w(zr) - WALL - RIM_IN), R_CORNER - WALL - RIM_IN)])
    t -= Pos(0, 0, 0) * (shell(-2.0, TUB_TOP_Z - SK[1] - SK[2], TUB_TOP_Z + 1) - shell(SK[0] + SK[2], TUB_TOP_Z - SK[1] - SK[2] - 1, TUB_TOP_Z + 2))
    hi = half_w(TUB_TOP_Z) - WALL - RIM_IN             # 1 mm 45 deg lead-in on the rim's inner edge (cord)
    t -= loft([Pos(0, 0, TUB_TOP_Z - 1.0) * rr(2 * hi, R_CORNER - WALL - RIM_IN), Pos(0, 0, TUB_TOP_Z + 0.01) * rr(2 * hi + 2.02, R_CORNER - WALL - RIM_IN + 1.0)])
    # lid screw bosses (Ø10, M4 insert from the top) under the lid spigot, 45 deg cone below (no support)
    zb = TUB_TOP_Z - SPIG[0] - 0.3
    for x, y in lid_screw_xy():
        b = cyl_z(5.0, 10.0, zb, x, y) + Pos(x, y, zb - 10.0) * Cone(0.5, 5.0, 9.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
        wl = half_w(zb - 10.0) - WALL - abs(x) + 1.0                                   # web to the wall (short bridge under)
        b += Pos(x + math.copysign(wl / 2, x), y, zb - 5.0) * Box(wl, 10.0, 10.0)
        t += b & shell(0.5, P.BASE_BOT_Z, TUB_TOP_Z)
        t -= cyl_z(DB.INSERT_M4["hole_d"] / 2, 8.0, zb + 0.01, x, y)
    # column bosses: coupling nut in a hex pocket from below, 5 mm ceiling, ribs to the walls
    for x, y in COL_XY:
        t += cyl_z(BOSS_D / 2, P.BOSS_TOP_Z - P.BASE_BOT_Z, P.BOSS_TOP_Z, x, y)
        ang = math.atan2(y, x)
        L = W / 2 - WALL + CY * math.sin(ang) - (P.COL_R + BOSS_D / 2) + 1
        rc = P.COL_R + BOSS_D / 2 + L / 2 - 0.5
        t += Pos(rc * math.cos(ang), rc * math.sin(ang), P.FLOOR_TOP_Z + 5) * \
            Rot(0, 0, math.degrees(ang)) * Box(L, 4, 10)
        t -= Pos(x, y, P.CN_BOT_Z - 1) * extrude(RegularPolygon((CN["af"] + 0.3) / math.sqrt(3), 6), CN["l"] + 1)
        t -= cyl_z(5.3, 20, P.BOSS_TOP_Z + 1, x, y)
    # ribs from each hardpoint to the column bosses (hardpoint_fea.py: without them the floor bends and cracks)
    for sx in (1, -1):
        for f, c in ((foot_xy(sx, 1), COL_XY[0]), (foot_xy(sx, -1), COL_XY[0]), (foot_xy(sx, -1), COL_XY[2])):
            c = (sx * abs(c[0]), c[1]); dx, dy = c[0] - f[0], c[1] - f[1]; L = math.hypot(dx, dy)
            a, b = 11.0, L - BOSS_D / 2 + 1.0
            t += Pos(f[0] + dx * (a + b) / 2 / L, f[1] + dy * (a + b) / 2 / L, P.FLOOR_TOP_Z - 0.5 + RIB_H / 2) * \
                Rot(0, 0, math.degrees(math.atan2(dy, dx))) * Box(b - a, RIB_W, RIB_H + 1)
    # hardpoints (2026-12-25): DIN 6330 tall nut in a hex pocket from BELOW, 0.3 proud so whatever is bolted on clamps steel on
    # steel; pulled up against a printed ceiling by an M8x10 countersunk screw from inside, RTV under its head (closes the hole)
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = foot_xy(sx, sy)
            top, T = foot_top(), DB.NUT_M8_TALL
            t += cyl_z(12.5, top - P.BASE_BOT_Z, top, x, y) & shell(0.5, P.BASE_BOT_Z, TUB_TOP_Z)
            t += Pos((x + sx * 6), y + sy * 6, (P.BASE_BOT_Z + top) / 2) * Box(16, 16, top - P.BASE_BOT_Z) & shell(0.5, P.BASE_BOT_Z, TUB_TOP_Z)   # to both walls
            t -= Pos(x, y, P.BASE_BOT_Z - 1) * FOOT_HEX * extrude(RegularPolygon((T["af"] + 0.3) / math.sqrt(3), 6), T["l"] - P.CN_PROUD + 1)
            t -= cyl_z(4.25, 40, top + 1, x, y)
            t -= Pos(x, y, top + 0.01) * Cone(4.25, DB.CSK_M8["dk"] / 2 + 0.3, DB.CSK_M8["dk"] / 2 + 0.3 - 4.25, align=(Align.CENTER, Align.CENTER, Align.MAX))
    # front wall: hole for the status LED dome (RTV from inside) + engraved ring (0.4 deep) over the reset hall sensor
    yf = CY - W / 2
    t -= Pos(LED_XZ[0], yf + WALL / 2, LED_XZ[1]) * Rot(-90, 0, 0) * Pos(0, 0, -5) * extrude(Circle(LED_D / 2 + 0.1), 10)
    t -= Pos(HALL_XZ[0], yf - 0.01, HALL_XZ[1]) * Rot(-90, 0, 0) * extrude(Circle(7.0) - Circle(6.0), 0.4)
    # rear: RJ45 bulkhead hole + vent hole
    yr = CY + W / 2
    t -= Pos(RJ_XZ[0], yr - WALL / 2, RJ_XZ[1]) * Rot(90, 0, 0) * Pos(0, 0, -5) * extrude(Circle(RJ["hole_d"] / 2), 10)
    for (x, z) in IL_XZ.values():                       # M12 interlock receptacles (PG9 through, nut inside)
        t -= Pos(x, yr - WALL / 2, z) * Rot(90, 0, 0) * Pos(0, 0, -5) * extrude(Circle(M12["hole_d"] / 2), 10)
    # etherCON: 4 M3 insert bosses inside the wall (trimmed clear of the 24 body), blind holes from the outer face
    for a in (1, -1):
        for b in (1, -1):
            x, z = RJ_XZ[0] + a * RJ["pitch"][0] / 2, RJ_XZ[1] + b * RJ["pitch"][1] / 2
            t += (Pos(x, yr - WALL + 0.5, z) * Rot(90, 0, 0) * extrude(Circle(4.2), 5.0)) - \
                 (Pos(RJ_XZ[0], yr, RJ_XZ[1]) * Rot(90, 0, 0) * extrude(Circle(12.4), 20))
            t -= Pos(x, yr + 0.01, z) * Rot(90, 0, 0) * extrude(Circle(DB.INSERT_M3["hole_d"] / 2), 8.0)
    t -= Pos(VENT_XZ[0], yr - WALL / 2, VENT_XZ[1]) * Rot(90, 0, 0) * Pos(0, 0, -5) * \
        extrude(Circle(VENT["hole_d"] / 2), 10)
    # front wall: 4 board bosses
    for bx in (1, -1):
        for bz in (1, -1):
            t += Pos(bx * (BOARD[0] / 2 - 5), yf + WALL + 3, BOARD_ZC + bz * (BOARD[1] / 2 - 5)) * \
                Rot(-90, 0, 0) * Pos(0, 0, -3) * extrude(Circle(3.5) - Circle(2.0), 6)
            # insert hole 7 deep from the boss face (the bosses at x +-70 sit on the corner arc: wall closer)
            t -= Pos(bx * (BOARD[0] / 2 - 5), BOARD_Y, BOARD_ZC + bz * (BOARD[1] / 2 - 5)) * Rot(90, 0, 0) * \
                extrude(Circle(2.0), 7.0)
    # -X wall: 2 saddles carry the PoE splitter on edge (raised over the column boss); a 3.6 mm cable tie per
    # saddle runs up the 2 mm wall gap, over the housing, down and back through the slot under it
    px, py, pz = POE_BOX
    zb = pz - POE["w"] / 2
    for dy in (-POE["l"] / 2 + 15.0, POE["l"] / 2 - 15.0):
        xi, xw = px + POE["h"] / 2 + 3.0, -W / 2 + WALL              # saddle inner face, wall face
        yc = py + dy
        sad = Pos((xi + xw) / 2, yc, (P.FLOOR_TOP_Z + zb) / 2 - 0.05) * Box(xi - xw + 0.1, 10.0, zb - P.FLOOR_TOP_Z + 0.1)
        sad += Pos(xi - 1.5, yc, zb + 3.0) * Box(3.0, 10.0, 6.0)                        # inner lip
        sad -= Pos((xi + xw) / 2, yc, zb - 4.0) * Box(xi - xw + 0.2, 5.0, 2.5)          # tie tunnel
        sad -= Pos(xw + 1.0, yc, zb - 2.6) * Box(2.0, 5.0, 5.4)                          # up the wall gap
        # (2026-12-24) arch through the foot, 20 wide, in line with the low main-board post at x -70: room for the iron
        # and hex key from the rear (the solid foot left 40 mm). Opens into the tie tunnel; the tie just spans it.
        ax, az, ar = -(BOARD[0] / 2 - 5), P.FLOOR_TOP_Z, zb - 3.5 - P.FLOOR_TOP_Z        # centre, floor, arch height
        arch = Polyline((ax - 10, az), (ax - 10, az + ar - 4), (ax - 6, az + ar), (ax + 6, az + ar), (ax + 10, az + ar - 4),
                        (ax + 10, az), close=True)
        sad -= extrude(Plane(origin=(0, yc + 6.0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * make_face(arch), 12.0)
        t += sad
    # shallow grooves across the rear hardpoint bosses: way for the soldering iron to the two lower main board inserts
    for sx in (1, -1):
        t -= Pos(sx * 70.0, 75.0, P.FLOOR_TOP_Z + 20.0) * Rot(90, 0, 0) * Cylinder(7.4, 30)
    for w, q, z in TIE_LUGS:
        s, h = tie_lug()
        M = Pos(W / 2 - WALL, q, z) * Rot(0, 0, 180) if w == "+x" else Pos(q, CY + W / 2 - WALL, z) * Rot(0, 0, -90)
        t += M * (s - h)
    # light ring recess + 45 deg jog: trim the outside, then add the jogged wall
    t = t & _lr_envelope(0.0)
    t += _lr_envelope(0.0, upto_jog=True, below=-1.0) - _lr_envelope(LR_T, upto_jog=True, below=1.0)
    for x, y in LR_SCREWS:                                     # M3 insert bosses for the ring flange spigots
        t += cyl_z(LR_SPIG[0] + 1.1, 10.0, P.BASE_BOT_Z + 10.0, x, y)
        t -= cyl_z(LR_SPIG[0] + 0.1, LR_SPIG[1] + 0.1 + 0.01, P.BASE_BOT_Z + LR_SPIG[1] + 0.1, x, y)   # spigot pocket
        t -= cyl_z(DB.INSERT_M3["hole_d"] / 2, 7.0, P.BASE_BOT_Z + LR_SPIG[1] + 0.05 + 7.0, x, y)
    # drip nose: 45 deg ridge NOSE proud, just above the lap (prints on the jog face, no support)
    zt = P.BASE_BOT_Z + LR_Z + LR_D
    nose = loft([Pos(0, 0, zt) * rr(W, R_CORNER), Pos(0, 0, zt + NOSE) * rr(W + 2 * NOSE, R_CORNER + NOSE)])
    nose += loft([Pos(0, 0, zt + NOSE) * rr(W + 2 * NOSE, R_CORNER + NOSE), Pos(0, 0, zt + 2 * NOSE) * rr(W, R_CORNER)])
    t += nose - Pos(0, 0, zt - 1) * extrude(rr(W - 1.0, R_CORNER - 0.5), 2 * NOSE + 2)
    # foam rebate in the tub bottom, between the screw circle and the strip cavity
    fo = W / 2 - FOAM_X[0]
    t -= Pos(0, 0, P.BASE_BOT_Z - 0.01) * extrude(rr(W + 4, R_CORNER + 2) - rr(W - 2 * fo, R_CORNER - fo), FOAM[2] + 0.01)
    # wire hole through a 10 mm boss (long RTV plug), above the cavity floor (front face)
    yw = CY - W / 2 + LR_D + LR_T
    t += Pos(LR_WIRE_XZ[0], yw - 0.5, LR_WIRE_XZ[1]) * Rot(-90, 0, 0) * extrude(Circle(4.5), 7.0)
    t -= Pos(LR_WIRE_XZ[0], CY - W / 2, LR_WIRE_XZ[1]) * Rot(-90, 0, 0) * Pos(0, 0, -2) * extrude(Circle(2.1), 25)
    return t


def _lr_frustum(off, z0, H):
    """45 deg frustum: outline (recess - off) at z0 growing 1:1 to z0 + H."""
    w0, r0 = W - 2 * LR_D - 2 * off, max(R_CORNER - LR_D - off, 0.5)
    return loft([Pos(0, 0, z0) * rr(w0, r0), Pos(0, 0, z0 + H) * rr(w0 + 2 * H, r0 + H)])


def _lr_envelope(off, upto_jog=False, below=0.0):
    """Outer envelope of the jogged tub, offset inward by off (horizontal)."""
    z0, B = P.BASE_BOT_Z + LR_Z, P.BASE_BOT_Z
    w0, r0 = W - 2 * LR_D - 2 * off, max(R_CORNER - LR_D - off, 0.5)
    e = Pos(0, 0, B - 1.0 - below) * extrude(rr(w0, r0), LR_Z + 1.0 + below)
    e += _lr_frustum(off, z0, LR_D)
    if not upto_jog:
        e += Pos(0, 0, z0 + LR_D) * extrude(rr(W + 2, R_CORNER + 1), 400)
    return e


def light_ring():
    """Translucent PETG ring, prints flange-down. Web flush with the wall, top bevelled under the jog."""
    B, z0 = P.BASE_BOT_Z, P.BASE_BOT_Z + LR_Z
    web = Pos(0, 0, B - LR_FL_T) * extrude(rr(W, R_CORNER) - rr(W - 2 * LR_WEB, R_CORNER - LR_WEB), LR_Z + LR_D + LR_FL_T)
    web -= _lr_frustum(-1.0, z0 + 1.0 - LR_GAP * math.sqrt(2), LR_D + 5.0)   # 0.6 normal gap under the jog
    fl = Pos(0, 0, B - LR_FL_T) * extrude(rr(W, R_CORNER) - rr(W - 2 * LR_FL_W, R_CORNER - LR_FL_W), LR_FL_T)
    ring = web + fl
    for sx in (1, -1):
        for sy in (1, -1):
            ring -= cyl_z(7.8, 10, B + 1, *foot_xy(sx, sy))  # foot stud + lock nut
            # weep slots through the web at the cavity floor, 3 wide x 1.0 high (bridged)
            ring -= Pos(sx * (W / 2 - LR_WEB / 2), CY + sy * 40.0, B + 0.5) * Box(LR_WEB + 2, 3.0, 1.0)
            ring -= Pos(sy * 40.0, CY + sx * (W / 2 - LR_WEB / 2), B + 0.5) * Box(3.0, LR_WEB + 2, 1.0)
    for x, y in LR_SCREWS:                                     # spigot (flange bottom up) + counterbore from below
        ring += cyl_z(LR_SPIG[0], LR_FL_T + LR_SPIG[1] - 0.3, B + LR_SPIG[1] - 0.3, x, y) + \
            Pos(x, y, B + LR_SPIG[1] - 0.3) * Cone(LR_SPIG[0], LR_SPIG[0] - 0.3, 0.3, align=MIN_)
        ring -= cyl_z(1.7, 10, B + 5, x, y)
        ring -= cyl_z(LR_CB[0], LR_CB[1] + 1.0, B - LR_FL_T + LR_CB[1], x, y)
    gi = W / 2 - FOAM_X[1] - 0.2                                  # 0.3 deep score line = foam tape outer edge
    ring -= Pos(0, 0, B - 0.3) * extrude(rr(W - 2 * gi, R_CORNER - gi) - rr(W - 2 * gi - 0.8, R_CORNER - gi - 0.4), 0.31)
    return ring


def foam_seal():
    """Closed-cell EPDM foam tape on the flange top, shown squeezed into the tub rebate."""
    B = P.BASE_BOT_Z
    a, b = W / 2 - FOAM_X[0] - 0.1, W / 2 - FOAM_X[0] - 0.1 - FOAM[0]
    return Pos(0, 0, B) * extrude(rr(W - 2 * b, R_CORNER - b) - rr(W - 2 * a, R_CORNER - a), FOAM[2])


def led_strip():
    """10 mm WS2812B 72/m on the recess face (modelled as a solid 2.1 mm band), ends either side of the wire hole."""
    B = P.BASE_BOT_Z
    w0, r0 = W - 2 * LR_D, R_CORNER - LR_D
    s = Pos(0, 0, B + STRIP_Z0) * extrude(rr(w0 + 2 * STRIP_T + 0.1, r0 + STRIP_T + 0.05) - rr(w0 + 0.1, r0 + 0.05), STRIP_W)
    s -= Pos(LR_WIRE_XZ[0], CY - W / 2, B + STRIP_Z0 + STRIP_W / 2) * Box(LR_WIRE_GAP, 30, STRIP_W + 2)
    return s


def lid():
    """Plug-in lid: 4 mm plate continuing the taper + a 10 mm spigot into the tub with a radial cord groove.
    Prints top-down (plate on the bed, spigot up)."""
    L = shell(0.0, TUB_TOP_Z, P.BASE_TOP_Z)
    top = L.edges().group_by(Axis.Z)[-1]
    try:
        L = fillet([e for e in top if e.length > 60], 3.0)
    except Exception:
        pass
    z0, h, st, r = TUB_TOP_Z - SPIG[0], spig_half(), SPIG[1], R_CORNER - WALL - RIM_IN - SPIG[2]
    outer = Pos(0, 0, z0) * extrude(rr(2 * h, r), SPIG[0] + 0.01)
    sp = outer - Pos(0, 0, z0 - 1) * extrude(rr(2 * (h - st), r - st), SPIG[0] + 2)
    for x, y in lid_screw_xy():                                  # screw lugs in the spigot (r 6.5: counterbore wall)
        sp += cyl_z(6.5, SPIG[0], TUB_TOP_Z + 0.01, x, y) & outer
    zg = TUB_TOP_Z - GROOVE[2] - GROOVE[0] / 2
    sp -= Pos(0, 0, zg) * extrude(rr(2 * h + 2, r + 1) - rr(2 * (h - GROOVE[1]), r - GROOVE[1]), GROOVE[0])
    L += sp
    L += shell(0.0, TUB_TOP_Z - SK[1], TUB_TOP_Z + 0.01) - shell(SK[0], TUB_TOP_Z - SK[1] - 1, TUB_TOP_Z + 1)      # rim skirt
    # rain rim is a separate ring (rain_ring) glued into a 1.5 counterbore: a rim printed on the lid stood 3 mm
    # proud of the face that goes on the bed (2026-12-15), so the lid now prints flat top-down
    L -= Pos(0, 0, P.BASE_TOP_Z - RR_SEAT) * extrude(Circle(RR_RO + 0.1), RR_SEAT + 0.01)
    L -= Pos(0, 0, P.BASE_TOP_Z - P.LID_T - 1) * extrude(Circle(12.0), P.LID_T + 5)
    for x, y in lid_screw_xy():
        L -= cyl_z(2.25, 20, P.BASE_TOP_Z + 1, x, y)
        L -= cyl_z(LID_CB[0], LID_CB[1] + 1.0, P.BASE_TOP_Z + 1.0, x, y)
    if P.PAN_STOP_POINTS:                                        # pan-stop inserts: blind bosses under the plate (stays sealed)
        h = P.PS_HOLE + P.PS_FLOOR
        for x, y in ps_lid_xy():
            L += cyl_z(DB.INSERT_M4["hole_d"] / 2 + 2.2, h, P.BASE_TOP_Z, x, y) & Pos(0, 0, P.BASE_TOP_Z - h) * Box(400, 400, h - 0.5, align=MIN_)
            L -= cyl_z(DB.INSERT_M4["hole_d"] / 2, P.PS_HOLE, P.BASE_TOP_Z + 0.01, x, y)
    return L


def ps_lid_xy():
    return [(P.PS_R * math.cos(math.radians(a)), P.PS_R * math.sin(math.radians(a))) for a in P.PS_ANG]


RR_RO, RR_RI, RR_H, RR_SEAT = 15.0, 12.0, 3.0, 1.5


def rain_ring():
    """Printed ASA ring r12-15, 3 proud of the lid + 1.5 in the counterbore (acetone-weld or CA). Prints flat."""
    return Pos(0, 0, P.BASE_TOP_Z - RR_SEAT) * extrude(Circle(RR_RO) - Circle(RR_RI), RR_SEAT + RR_H)


def cord():
    """3 mm EPDM cord in the spigot groove, shown compressed against the tapered tub wall."""
    zg = TUB_TOP_Z - GROOVE[2] - GROOVE[0] / 2
    h, r = spig_half() - GROOVE[1], R_CORNER - WALL - RIM_IN - SPIG[2] - GROOVE[1]
    return shell(WALL + RIM_IN + 0.05, zg + 0.1, zg + GROOVE[0] - 0.1) - Pos(0, 0, zg - 1) * extrude(rr(2 * h + 0.1, r + 0.05), GROOVE[0] + 2)


def column_floor_hw():
    """Coupling nuts (0.3 proud of the tub bottom) + bonded seal + jam nut on each boss."""
    S, N = DB.SEAL_WASHER_M10, DB.NUT_M10
    out = None
    for x, y in COL_XY:
        part = hexagon(CN["af"], CN["l"], P.CN_BOT_Z + CN["l"], x, y, 10.0)
        part += tube_z(S["D"] / 2, S["d"] / 2, S["t"], P.BOSS_TOP_Z + S["t"], x, y)
        part += hexagon(N["af"], N["h"], P.BOSS_TOP_Z + S["t"] + N["h"], x, y, 10.0)
        out = part if out is None else out + part
    return out


def feet():
    """Tall nut + countersunk inside screw per corner, and the levelling foot with its lock nut against the nut face."""
    F, T, C = DB.LEVEL_FOOT_M8, DB.NUT_M8_TALL, DB.CSK_M8
    out, zn, top = None, P.BASE_BOT_Z - P.CN_PROUD, foot_top()
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = foot_xy(sx, sy)
            st = zn + P.FOOT_THREAD - 0.5                                        # foot stud end
            f = cyl_z(F["base_d"] / 2, F["base_h"], P.GROUND_Z + F["base_h"], x, y)
            f += cyl_z(4.0, st - P.GROUND_Z - F["base_h"], st, x, y)
            f += Pos(x, y, zn - 6.5) * extrude(RegularPolygon(13.0 / math.sqrt(3), 6), 6.5)       # lock nut
            n = Pos(x, y, zn) * FOOT_HEX * extrude(RegularPolygon(T["af"] / math.sqrt(3), 6), T["l"])
            c = cyl_z(4.0, C["l"], top, x, y) + Pos(x, y, top) * Cone(4.0, C["dk"] / 2, C["dk"] / 2 - 4.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
            c -= Pos(x, y, top - 2.5) * extrude(RegularPolygon(C["key"] / math.sqrt(3), 6), 3)
            f = f + n + c
            out = f if out is None else out + f
    return out


def status_led():
    """5 mm THT LED on the back of the base board: 1 mm flange on the board, 7.6 mm body into the wall hole
    (tip 0.4 mm inside the outer face). Leads soldered on the component side."""
    y = BOARD_Y
    s = Pos(LED_XZ[0], y, LED_XZ[1]) * Rot(90, 0, 0) * extrude(Circle(2.9), 1.0)
    s += Pos(LED_XZ[0], y - 1.0, LED_XZ[1]) * Rot(90, 0, 0) * extrude(Circle(LED_D / 2), 7.6)
    return s


def rj45():
    """Neutrik NE8FDX-P6-W etherCON IP65 feedthrough: flange + rubber on the rear wall face, closed cap,
    body through the 24.2 hole with the RJ45 jack at its back end (cutout per BDA 442-2; body sizes estimated)."""
    y = CY + W / 2
    x, z = RJ_XZ
    fw, fh, ft = RJ["flange"]
    s = Pos(x, y + ft / 2, z) * Box(fw, ft, fh)
    for a in (1, -1):
        for b in (1, -1):
            s -= Pos(x + a * RJ["pitch"][0] / 2, y + ft / 2, z + b * RJ["pitch"][1] / 2) * Rot(90, 0, 0) * \
                extrude(Circle(RJ["screw_d"] / 2), ft + 1, both=True)
            s -= Pos(x + a * RJ["pitch"][0] / 2, y + ft + 0.01, z + b * RJ["pitch"][1] / 2) * Rot(90, 0, 0) * \
                Cone(3.0, 1.2, 1.8, align=(Align.CENTER, Align.CENTER, Align.MIN))          # 90 deg csk seat
    s += Pos(x, y + ft, z) * Rot(-90, 0, 0) * extrude(Circle(RJ["cap"][0]), RJ["cap"][1])              # closed cap
    s += Pos(x, y - 0.1, z) * Rot(90, 0, 0) * extrude(Circle(RJ["body_r"]), RJ["body_l"] - 0.1)       # body + jack
    return s


def interlock_m12():
    """Two M12 panel receptacles: flange + O-ring on the outer face, M12 coupling thread out, PG9 body + nut and
    the wire tails inside."""
    y = CY + W / 2
    out = None
    for (x, z) in IL_XZ.values():
        s = Pos(x, y, z) * Rot(-90, 0, 0) * extrude(Circle(M12["flange"][0]), M12["flange"][1])
        s += Pos(x, y + M12["flange"][1], z) * Rot(-90, 0, 0) * extrude(Circle(M12["thread"][0]), M12["thread"][1])
        s += Pos(x, y - 0.1, z) * Rot(90, 0, 0) * extrude(Circle(M12["body"][0] - 0.1), M12["body"][1])
        s += Pos(x, y - WALL, z) * Rot(90, 0, 0) * extrude(RegularPolygon(M12["nut_af"] / math.sqrt(3), 6), M12["nut_h"])
        s += Pos(x, y - M12["body"][1], z) * Rot(90, 0, 0) * extrude(Circle(M12["tail"][0]), M12["tail"][1])
        out = s if out is None else out + s
    return out


def rj45_plug_keepout():
    """Patch plug in the etherCON's rear jack + 25 mm of cable before it may bend."""
    y = CY + W / 2 - RJ["body_l"]
    return Pos(RJ_XZ[0], y - 15.0, RJ_XZ[1]) * Box(14.0, 30.0, 14.0)


def vent():
    y = CY + W / 2
    x, z = VENT_XZ
    s = Pos(x, y, z) * Rot(-90, 0, 0) * extrude(Circle(VENT["cap_d"] / 2), VENT["cap_h"])
    s += Pos(x, y - 0.1, z) * Rot(90, 0, 0) * extrude(Circle(VENT["hole_d"] / 2 - 0.1), VENT["in_l"])
    s += Pos(x, y - WALL, z) * Rot(90, 0, 0) * extrude(RegularPolygon(18 / math.sqrt(3), 6), 4)
    return s


def boards():
    import boards
    b = boards.placed("base", BOARD_ORG, BOARD_XD, BOARD_ZD)
    # modules in board-local coords (x = global -X, y = global Z, z = off the component face), then placed
    from build123d import Location, Plane
    L = Location(Plane(origin=BOARD_ORG, x_dir=BOARD_XD, z_dir=BOARD_ZD))
    z0, SH = 1.6, DB.SOCKET_H
    W = DB.W5500_MODULE                      # vertical, jack up; pins underneath, their plastic strip rests on the sockets
    zw = z0 + SH + W["strip"]; wx, wy = -52.0, 23.6 + W["pin1"] - W["l"] / 2
    w5 = Pos(wx, wy, zw + W["pcb_t"] / 2) * Box(W["w"], W["l"], W["pcb_t"])
    jy = wy + W["l"] / 2 + W["jack_over"] - W["jack_l"] / 2
    w5 += Pos(wx, jy, zw + W["pcb_t"] + W["jack_h"] / 2) * Box(W["jack_w"], W["jack_l"], W["jack_h"])
    for s in (1, -1):
        w5 += Pos(wx + s * W["row"] / 2, 17.25, (z0 + zw) / 2) * Box(2.54, 15.24, zw - z0)
    Pi = DB.PICO2_GENERIC                    # horizontal, USB-C toward +x (local)
    px, py = -5.0, 12.0
    pico = Pos(px, py, z0 + SH + Pi["pcb_t"] / 2) * Box(Pi["l"], Pi["w"], Pi["pcb_t"])
    for s in (1, -1):
        pico += Pos(px, py + s * Pi["row"] / 2, z0 + SH / 2) * Box(Pi["l"], 2.54, SH)
    pico += Pos(px + Pi["l"] / 2 - Pi["usb"][1] / 2 + 1.0, py, z0 + SH + Pi["pcb_t"] + Pi["usb"][2] / 2) * \
        Box(Pi["usb"][1], Pi["usb"][0], Pi["usb"][2])
    plug_y0 = wy + W["l"] / 2 + W["jack_over"]          # patch plug + 25 mm cable bend above the jack
    plug = Pos(wx, plug_y0 + 20.0, zw + W["pcb_t"] + W["jack_h"] / 2) * Box(12.0, 40.0, 12.0)
    w5, pico = L * w5, L * pico
    global PLUG_KEEPOUT
    PLUG_KEEPOUT = L * plug
    ss = Pos(-50, BOARD_Y + 1.6 + P.STEPSTICK[2] / 2, BOARD_ZC - 8) * Box(P.STEPSTICK[0], P.STEPSTICK[2], P.STEPSTICK[1])
    return b, w5, pico, ss


BOARD_ORG, BOARD_XD, BOARD_ZD = (0.0, BOARD_Y, BOARD_ZC), (-1, 0, 0), (0, 1, 0)


def lead_clip():
    """Printed clip on the slip-ring stator bottom: sleeve over the body + 2.4 mm base with a 6 x 1.5 channel
    that turns the 6 stator leads sideways (toward the base board) inside the 4.1 mm gap to the floor."""
    zb = P.SLIPRING_BOT_Z
    c = cyl_z(12.5, 8.0, zb + 6.0) - cyl_z(11.15, 8.1, zb + 6.05)
    c += cyl_z(12.5, 2.4, zb)
    c -= Pos(0, -7.0, zb - 0.75) * Box(6.0, 14.0, 1.51)            # lead channel in the top face, exits toward the front wall
    return c


def poe():
    x, y, z = POE_BOX
    return Pos(x, y, z) * Box(POE["h"], POE["l"], POE["w"])


def poe_plug_keepout():
    """Angled plugs in the splitter's three ports (room measured from the port face), input cable leaving upwards."""
    x = POE_BOX[0] - POE["h"] / 2 + POE["x_port"]
    top = POE_BOX[2] + POE["w"] / 2
    yf, yr = POE_Y0, POE_Y0 + POE["l"]                   # housing ends; the port faces sit `recess` inside them
    rr_, rd = POE["room_rj"] - POE["recess"], POE["room_dc"] - POE["recess"]
    s = Pos(x, yr + rr_ / 2 + 0.05, top - POE["z_in"]) * Box(14, rr_ - 0.1, 14)
    s += Pos(x, yr + rr_ - 4.0, top - POE["z_in"] + 17) * Box(7, 7, 24)
    s += Pos(x, yf - rr_ / 2 - 0.05, top - POE["z_out"]) * Box(14, rr_ - 0.1, 14)
    s += Pos(x, yf - rd / 2 - 0.05, top - POE["z_dc"]) * Box(11, rd - 0.1, 11)
    return s


def hung_keepouts():
    """Hung configuration (truss above, shown in upright coordinates below the tub)."""
    E = DB.EYEBOLT_DIN580_M10
    ko = []
    for x, y in COL_XY[:2]:
        ko.append((f"KO clamp {x:+.0f}", Pos(x, y, P.CN_BOT_Z) * Box(40, 50, 55, align=MAX_)))
    ko.append(("KO truss tube 50.8", cyl_x(25.4, 400, -200, y=0, z=P.CN_BOT_Z - 45)))
    ex, ey = COL_XY[2]
    eye = cyl_z(E["collar_d"] / 2, 5, P.CN_BOT_Z, ex, ey)
    rc = (E["ring_od"] + E["ring_id"]) / 4
    eye += Pos(ex, ey, P.CN_BOT_Z - 5 - E["ring_od"] / 2) * Rot(90, 0, 0) * Torus(rc, E["ring_d"] / 2)
    ko.append(("KO safety eye bolt DIN 580 M10", eye))
    return ko


def add(R):
    n0 = len(R)
    R.add("base tub", tub(), "shell", "base", rho=P.RHO_ASA, printed=True)
    R.add("lid", lid(), "accent", "base", rho=P.RHO_ASA, printed=True)
    R.add("lid rain ring (printed)", rain_ring(), "printdark", "base", rho=P.RHO_ASA, printed=True)
    R.add("lid cord 3mm", cord(), "elec", "base", mass_g=4)
    R.add("light ring (PETG translucent)", light_ring(), "glass", "base", rho=P.RHO_PETG, printed=True)
    R.add("LED strip WS2812B 10mm 72/m", led_strip(), "elec", "base", mass_g=11)
    R.add("light ring foam seal", foam_seal(), "tape", "base", mass_g=1)
    R.add("column floor nuts", column_floor_hw(), "steel", "base", rho=P.RHO_STEEL)
    R.add("levelling feet M8", feet(), "steel", "base", mass_g=4 * DB.LEVEL_FOOT_M8["mass"])
    R.add("status LED 5mm RGB", status_led(), "elec", "base", mass_g=0.3)
    R.add("etherCON IP65 NE8FDX-P6-W", rj45(), "steel", "base", mass_g=RJ["mass"])
    R.add("etherCON rear patch plug keepout", rj45_plug_keepout(), "elec", "base", mass_g=0)
    R.add("interlock M12 IN + OUT", interlock_m12(), "steel", "base", mass_g=2 * M12["mass"])
    R.add("ePTFE vent M12", vent(), "elec", "base", mass_g=4)
    b, w5, pico, ss = boards()
    R.add("base board", b, "pcb", "base", mass_g=40)
    R.add("W5500 module (green)", w5, "pcb", "base", mass_g=12)
    R.add("RP2350 board (Pico 2 footprint)", pico, "pcb", "base", mass_g=4)
    R.add("RJ45 patch plug keepout", PLUG_KEEPOUT, "elec", "base", mass_g=0)
    import boards as BD
    R.add("base board components", BD.zones_placed("base", BOARD_ORG, BOARD_XD, BOARD_ZD, skip=(1, 2, 3)),
          "pcb", "base", mass_g=15)
    R.add("pan StepStick", ss, "pcb", "base", mass_g=8)
    R.add("PoE splitter 25W", poe(), "elec", "base", mass_g=POE["mass"])
    R.add("PoE plug keepouts", poe_plug_keepout(), "elec", "base", mass_g=0)
    R.add("slip-ring lead clip (printed)", lead_clip(), "accent", "base", rho=P.RHO_ASA, printed=True)
    for nm, s in hung_keepouts():
        R.add(nm, s, "keepout", "keepout", rho=0)
    return [p.name for p in R[n0:]]
