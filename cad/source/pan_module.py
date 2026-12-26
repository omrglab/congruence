"""Milestone 2: pan module in detail, built from parts_db (real dimensions / bolt patterns).
Stack, top-down: top collar on coupling hub + 4x M4 screw heads (inside crossbar) | crossbar floor |\nflange coupling flange in printed flange cup |
lid | 120T pulley | spacer 12x18x16 | DIN 440 washer in PRINTED carrier | FIXED 6201 | shim | safety collar | ... |
wave spring | FLOATING 6201 | shim | lower collar | slip-ring coupler cup (+ index fin) | slip ring.
Preload loop: spring -> lower outer -> balls -> lower inner -> lower collar -> shaft -> 120T hub
-> sleeve -> upper inner -> balls -> upper outer -> housing lip -> housing -> spring seat."""
import math
from build123d import Box, Cylinder, Pos, Rot, extrude, RectangleRounded, Circle, SlotCenterToCenter, RegularPolygon, Align, Cone
import params as P
import parts_db as DB
from lib import cyl_x, cyl_z, tube_z, belt_loop, MIN_, MAX_, C

M17, BRG, COL, SH, SR = DB.NEMA17_48, DB.BRG_6201, DB.COLLAR_12, DB.SHIM_12, DB.SLIPRING_6W
FC, P120, P16, SS = DB.FLANGE_COUPLING_12, DB.GT2_120T_12, DB.GT2_16T_5, DB.SLOT_SENSOR

TENSION_TRAVEL = 1.5            # motor slot half-travel along Y (belt tension)
HOUSING_OD = BRG["D"] + 10.0
COL_XY = [(P.COL_R * math.cos(math.radians(a)), P.COL_R * math.sin(math.radians(a))) for a in P.COL_ANGLES]
SENSOR_ROT = Rot(0, 0, P.SENSOR_ANGLE - 180.0)   # leg/sensor are drawn on -X, then rotated
FIN_ANGLE_X = -1.0              # fin + sensor on -X side
# index slot sensor (2026-12-15: it had NO fixing - it was drawn as a block against a plain 3 mm upright, and its
# leads ran into that upright). Slot face r 23, flange base on the upright face; 2 M3 through the flange ears into
# inserts in a 7 mm upright, the leads (pre-soldered pigtail) out through a slot in it.
SENSOR_SLOT_R = P.FLAG_R_TIP - 5.0                       # slot opening face (fin tip 5 inside)
SENSOR_BASE_R = SENSOR_SLOT_R + SS["body_h"]             # flange base = upright face
SENSOR_EAR_R = SENSOR_BASE_R - SS["flange_t"]            # ear front face (screw head seat)
UPRIGHT_T = 7.0
LEAD_SLOT = (11.0, 6.0)                                  # z x y window for the 4 leads + heat-shrunk joints


def nema17_real(dual, m=None):
    """Face at z=0, body -Z, shaft +Z; D-flat on the front shaft; 4x M3 holes (shown as 2.5 bores)."""
    M = m or M17
    w, L = M["body"], M["length"]
    body = Box(w, w, L, align=MAX_)
    for ex in (1, -1):                       # chamfered corners like the real can (approx)
        for ey in (1, -1):
            body -= Pos(ex * w / 2, ey * w / 2, -L / 2) * Rot(0, 0, 45) * Box(7.5, 7.5, L + 1)
    for hx in (1, -1):
        for hy in (1, -1):
            body -= Pos(hx * M["hole_pitch"] / 2, hy * M["hole_pitch"] / 2, 0) * Cylinder(1.25, 9, align=MAX_)
    s = body + Cylinder(M["boss_d"] / 2, M["boss_h"], align=MIN_)
    shaft = Cylinder(M["shaft_d"] / 2, M["shaft_l"], align=MIN_)
    shaft -= Pos(M["shaft_d"] / 2 - 0.25, 0, M["shaft_l"]) * Box(0.5, 6, M["flat_l"], align=MAX_)
    s += shaft
    if dual:
        s += Pos(0, 0, -L) * Cylinder(M["shaft_d"] / 2, M["rear_shaft_l"], align=MAX_)
    return s


def pulley(db):
    """Axis Z, teeth band centred on z=0, hub toward +Z."""
    pd = P.pd(db["teeth"])
    tw = db["teeth_w"]
    s = Cylinder(pd / 2 - 0.25, tw, align=C)
    if db.get("flange_d"):
        for z in (-tw / 2 - 0.5, tw / 2 + 0.5):      # flange inner faces at the band edges (11 mm gap = 10 mm belt + 1)
            s += Pos(0, 0, z) * Cylinder(db["flange_d"] / 2, 1.0, align=C)
    s += Pos(0, 0, tw / 2) * Cylinder(db["hub_d"] / 2, db["hub_l"], align=MIN_)
    return s - Cylinder(db["bore"] / 2, 200, align=C)


def bearing6201(zc):
    ring_o = tube_z(BRG["D"] / 2, BRG["D2"] / 2, BRG["B"], zc + BRG["B"] / 2)
    ring_i = tube_z(BRG["d1"] / 2, BRG["d"] / 2, BRG["B"], zc + BRG["B"] / 2)
    seals = tube_z(BRG["D2"] / 2, BRG["d1"] / 2, BRG["B"] - 0.6, zc + BRG["B"] / 2 - 0.3)
    return ring_o + ring_i + seals


def carrier():
    """PRINTED pan carrier, printed plate-down: plate (10 mm) + bearing housing tube + sensor leg.
    Top: washer pocket (DIN 440 M22). Underside: motor pocket so the face sits MOTOR_SEAT_T below the
    top, with +/-1.5 mm Y slots for belt tension. Standoff screw holes on r 43."""
    top, t = P.CLAMP_PLATE_TOP_Z, P.CLAMP_PLATE_T
    pbot = top - t
    my = P.PAN_C
    y_max = my + M17["body"] / 2 + TENSION_TRAVEL + 0.5     # trimmed for the 174 base (was +6)
    W9 = DB.WASHER_9021_M10
    y_min = -(P.COL_R + W9["D"] / 2 + 1)
    x_half = P.COL_R + W9["D"] / 2 + 1
    s = Pos(0, (y_max + y_min) / 2, pbot) * extrude(RectangleRounded(2 * x_half, y_max - y_min, 10), t)
    # front corners cut at 45 deg (|x| - y <= 75): clears the W5500 patch plug on the front-wall base board
    for sx in (1, -1):
        s -= Pos(sx * 75.0 / 2, -75.0 / 2, pbot - 1) * Rot(0, 0, 45 * sx) * Pos(0, -40, 0) * Box(200, 80, t + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # housing tube below the plate
    up_bot = P.UPPER_BRG_Z - BRG["B"] / 2
    lo_top = P.LOWER_BRG_Z + BRG["B"] / 2
    bot = P.LOWER_BRG_Z - BRG["B"] / 2 - 1.0
    s += cyl_z(HOUSING_OD / 2, pbot - bot, pbot)
    # sensor leg (bridge + upright), outside the fin sweep
    sen_top = P.FLAG_Z + SS["body_l"] / 2
    r_out = SENSOR_BASE_R
    leg = Pos(-(HOUSING_OD / 2 + r_out + UPRIGHT_T) / 2 + 1.0, 0, (bot + sen_top) / 2) * \
        Box(r_out + UPRIGHT_T - HOUSING_OD / 2 + 2.0, SS["body_w"] + 4.0, bot - sen_top)
    UP_EXT = 3.0                                         # (2026-12-15) upright 3 mm below the sensor: the lower ear
    leg += Pos(-(r_out + UPRIGHT_T / 2), 0, (bot + sen_top - SS["body_l"] - UP_EXT) / 2) * \
        Box(UPRIGHT_T, SS["body_w"] + 4.0, bot - sen_top + SS["body_l"] + UP_EXT)   # insert had 0.75 wall below it
    for sz in (1, -1):                                   # M3 insert holes for the sensor ears, 6.5 deep
        leg -= Pos(-r_out + 0.01, 0, P.FLAG_Z + sz * SS["hole_pitch"] / 2) * Rot(0, -90, 0) * \
            Cylinder(DB.INSERT_M3["hole_d"] / 2, 6.5, align=MIN_)
    leg -= Pos(-(r_out + UPRIGHT_T / 2), 0, P.FLAG_Z) * Box(UPRIGHT_T + 2, LEAD_SLOT[1], LEAD_SLOT[0])   # lead window
    # the leg hung off a 1 mm overlap with the tube END face. Now a full-height web up the
    # tube side to the plate: one solid wall from the plate to the sensor, vertical in print (plate down) -> no supports.
    leg += Pos(-(HOUSING_OD / 2 - 1.0 + r_out + UPRIGHT_T) / 2, 0, (pbot + 0.01 + bot) / 2) * \
        Box(r_out + UPRIGHT_T - HOUSING_OD / 2 + 1.0, SS["body_w"] + 4.0, pbot + 0.01 - bot)
    s += SENSOR_ROT * leg
    # washer pocket + bores
    W = DB.WASHER_DIN440_M20
    s -= cyl_z(W["D"] / 2 + 0.3, P.WASHER_POCKET + 1, top + 1)
    s -= cyl_z(BRG["D"] / 2, BRG["B"] + 0.01, P.FIXED_BRG_TOP_Z + 0.01)          # fixed seat
    lip_t = 3.0
    s -= cyl_z(30.0 / 2, lip_t + 0.02, up_bot + 0.01)                            # lip ID 30
    spring_h, sh_t = DB.WAVE_32["h_work"], 2.0
    SEAT = DB.SHIM_22x32
    mid_top, mid_bot = up_bot - lip_t, lo_top + spring_h + SEAT["t"] + sh_t
    s -= cyl_z(31.0 / 2, mid_top - mid_bot + 0.02, mid_top + 0.01)
    s -= cyl_z(30.0 / 2, sh_t + 0.02, mid_bot + 0.01)
    s -= cyl_z(BRG["D"] / 2, lo_top + spring_h - bot + 0.02, lo_top + spring_h + 0.01)
    # (2026-12-25) steel shim 22x32x1 between wave washer (OD 31) and the printed lip (ID 30): the washer alone sat on 0.5 mm of plastic
    s -= cyl_z(BRG["D"] / 2 + 0.2, SEAT["t"] + 0.02, lo_top + spring_h + SEAT["t"] + 0.01)
    # motor pocket from below, boss slot + M3 slots through the seat
    if P.MOTOR_SEAT_T < t:
        # open at the back edge: a closed pocket left a 0.2 mm wall there (2026-12-23)
        pw, y0 = M17["body"] + 0.6, my - (M17["body"] + 0.6) / 2 - TENSION_TRAVEL
        s -= Pos(0, (y0 + y_max + 10) / 2, pbot - 1) * Box(pw, y_max + 10 - y0, t - P.MOTOR_SEAT_T + 1,
                                                           align=(Align.CENTER, Align.CENTER, Align.MIN))
    cut = Pos(0, 0, pbot - 1)
    s -= cut * Pos(0, my) * extrude(SlotCenterToCenter(2 * TENSION_TRAVEL, M17["boss_d"] + 1, rotation=90), t + 2)
    for hx in (1, -1):
        for hy in (1, -1):
            s -= cut * Pos(hx * M17["hole_pitch"] / 2, my + hy * M17["hole_pitch"] / 2) * \
                extrude(SlotCenterToCenter(2 * TENSION_TRAVEL, 3.4, rotation=90), t + 2)
    for x, y in COL_XY:
        s -= cut * Pos(x, y) * extrude(Circle(5.3), t + 2)
    s -= collar_key_path(P.SAFETY_COLLAR_TOP_Z - COL["B"] / 2, 2.75)   # key window for the safety collar screw
    s += stator_fork(bot, pbot)
    # root chamfer tube -> plate (4 mm, 45 deg: grows from the plate in print)
    s += Pos(0, 0, pbot - 4.0) * Cone(HOUSING_OD / 2, HOUSING_OD / 2 + 4.0, 4.01, align=MIN_) - cyl_z(HOUSING_OD / 2 - 1.0, 10, pbot + 1)
    return s


STATOR_PIN_ANG = 330.0      # slip-ring flange hole used as the anti-rotation pin (holes at 90/210/330)


def stator_fork(z_bridge, z_plate=None):
    """Anti-rotation fork for the slip-ring stator: bridge under the housing, upright outside the index-fin
    sweep (r 28), tab back in under the sweep with a radial slot for an M4 thin-head SHCS pin in the flange."""
    zt_tab = P.SLIPRING_TOP_Z + 3.7 + 4.0              # tab 4 thick, 3.7 above the flange (1.5 over the nut)
    r_up0, r_up1 = 30.0, 34.5                         # 4.5 thick (was 3: a 35 mm tall 3 x 9 post)
    f = Pos((HOUSING_OD / 2 - 1 + r_up1) / 2, 0, z_bridge - 1.5) * Box(r_up1 - HOUSING_OD / 2 + 1, 9.0, 3.0)
    f += Pos((r_up0 + r_up1) / 2, 0, (z_bridge + zt_tab - 4.0) / 2) * Box(r_up1 - r_up0, 9.0, z_bridge - zt_tab + 4.0)
    f += Pos((11.0 + r_up1) / 2, 0, zt_tab - 2.0) * Box(r_up1 - 11.0, 9.0, 4.0)
    if z_plate is not None:                            # (2026-12-15) web up the tube side to the plate (was a 1 mm overlap)
        f += Pos((HOUSING_OD / 2 - 1 + r_up1) / 2, 0, (z_plate + 0.01 + z_bridge - 3.0) / 2) * \
            Box(r_up1 - HOUSING_OD / 2 + 1, 9.0, z_plate + 0.01 - z_bridge + 3.0)
    f -= Pos(SR["hole_pcd"] / 2, 0, zt_tab - 2.0) * extrude(SlotCenterToCenter(4.0, 4.6), 6.0, both=True)
    return Rot(0, 0, STATOR_PIN_ANG) * f


def stator_pin():
    """DIN 7984 M4x12 (thin-head SHCS) up through the flange hole + DIN 439 M4 thin nut (+ threadlocker): the shank is the pin."""
    a = math.radians(STATOR_PIN_ANG)
    x, y = SR["hole_pcd"] / 2 * math.cos(a), SR["hole_pcd"] / 2 * math.sin(a)
    fb = P.SLIPRING_TOP_Z - SR["flange_t"]
    p = cyl_z(3.5, 2.8, fb, x, y) + cyl_z(2.0, 12.0, fb + 12.0 - 0.01, x, y)
    p += cyl_z(3.5, 2.2, P.SLIPRING_TOP_Z + 2.2, x, y)                           # DIN 439 M4 thin nut
    return p


COLLAR_SCREW_E = 9.5        # clamp-screw axis offset from the shaft axis (12 mm one-piece collars, typ 9-10)
COLLAR_KEY_ANG = -45.0      # key exits between the 0 deg and -90 deg columns


def collar_key_path(zc, r, length=40.0):
    """Chord-line cylinder along a one-piece collar's tangential clamp screw, exiting at COLLAR_KEY_ANG."""
    return Rot(0, 0, COLLAR_KEY_ANG + 90) * cyl_x(r, length, 0.0, -COLLAR_SCREW_E, zc)


def washer_din440():
    W = DB.WASHER_DIN440_M20
    return tube_z(W["D"] / 2, W["d"] / 2, P.WASHER_T_MEAS, P.FIXED_BRG_TOP_Z + P.WASHER_T_MEAS)


def hexagon(af, h, z_top, x=0.0, y=0.0, hole=0.0):
    n = Pos(x, y, z_top - h) * extrude(RegularPolygon(af / math.sqrt(3), 6), h)
    if hole:
        n -= cyl_z(hole / 2, h + 2, z_top + 1, x, y)
    return n


def column_top_hw():
    """Per column: nut + 9021 under the carrier; DIN 6796 + thin nut on the DIN 440 rim."""
    W9, DS, N, NT = DB.WASHER_9021_M10, DB.DISC_SPRING_M10, DB.NUT_M10, DB.NUT_M10_THIN
    z_w = P.FIXED_BRG_TOP_Z + P.WASHER_T_MEAS
    out = None
    for x, y in COL_XY:
        part = tube_z(DS["D"] / 2, DS["d"] / 2, DS["h"], z_w + DS["h"], x, y)
        part += hexagon(NT["af"], NT["h"], P.COL_TOP_Z, x, y, 10.0)
        part += tube_z(W9["D"] / 2, W9["d"] / 2, W9["t"], P.CLAMP_PLATE_BOT_Z, x, y)
        part += hexagon(N["af"], N["h"], P.CLAMP_PLATE_BOT_Z - W9["t"], x, y, 10.0)
        out = part if out is None else out + part
    return out


CUP_SET_ANG = 0.0           # coupler-cup set screw opposite the index fin (fin on -X)
CUP_BOSS_R, CUP_NUT_R = 12.0, 8.6


def coupler_cup():
    """Printed cup: slides over the shaft end, holds the slip-ring rotor, carries the index fin. Fixed to the
    shaft by an ISO 4026 M3x6 set screw through a DIN 562 square nut in a boss opposite the fin (the fin angle
    is the pan index reference, so the cup must not creep; was friction only before 2026-12-15)."""
    sb = P.PAN_SHAFT_BOT_Z
    cup = tube_z(9.0, P.PAN_SHAFT_D / 2, P.COUPLER_SOCKET, sb + P.COUPLER_SOCKET)
    zc = sb + P.COUPLER_SOCKET / 2
    boss = Pos((P.PAN_SHAFT_D / 2 + CUP_BOSS_R) / 2, 0, zc) * Box(CUP_BOSS_R - P.PAN_SHAFT_D / 2, 8.0, P.COUPLER_SOCKET)
    cup += Rot(0, 0, CUP_SET_ANG) * boss
    cut = Pos(CUP_NUT_R, 0, zc + 2.0) * Box(2.0, 5.8, 5.8 + 4.0)                  # nut slot, open at the top
    cut += Pos(CUP_BOSS_R + 1, 0, zc) * Rot(0, -90, 0) * Cylinder(1.6, CUP_BOSS_R - P.PAN_SHAFT_D / 2 + 1.5, align=MIN_)
    cup -= Rot(0, 0, CUP_SET_ANG) * cut
    cup -= cyl_z(P.PAN_SHAFT_D / 2, 20, sb + P.COUPLER_SOCKET + 5)
    cup += tube_z(9.0, 2.5, 2.0, sb)                                            # web + wire hole
    cup += tube_z(6.5, SR["rotor_d"] / 2, P.COUPLER_POCKET, sb - 2.0)           # rotor pocket
    fin_len = P.FLAG_R_TIP - 8.0
    if P.PAN_STOP_POINTS:      # 80 deg sector: with stops up to 60 deg the sensor tells at once on which side of pan 0 the yoke is
        from build123d import Polygon
        a0, a1 = P.FIN_SECTOR; R_ = 2 * P.FLAG_R_TIP
        w = Polygon((0, 0), *[(R_ * math.cos(math.radians(a)), R_ * math.sin(math.radians(a))) for a in (a0, (a0 + a1) / 2, a1)], align=None)
        cup += Pos(0, 0, P.FLAG_Z - 0.75) * extrude((Circle(P.FLAG_R_TIP) - Circle(8.0)) & w, 1.5)
        return cup
    cup += Pos(FIN_ANGLE_X * (8.0 + fin_len / 2), 0, P.FLAG_Z) * Box(fin_len, 8.0, 1.5)
    return cup


def slip_ring():
    ft = P.SLIPRING_TOP_Z
    s = cyl_z(SR["flange_d"] / 2, SR["flange_t"], ft)
    for k in range(SR["holes"]):
        a = math.radians(90 + 120 * k)
        s -= cyl_z(SR["hole_d"] / 2, 10, ft + 1, SR["hole_pcd"] / 2 * math.cos(a), SR["hole_pcd"] / 2 * math.sin(a))
    s += cyl_z(SR["body_d"] / 2, SR["body_l"], ft - SR["flange_t"])
    return s


def slip_ring_rotor():
    return cyl_z(SR["rotor_d"] / 2, SR["rotor_l"] - 0.5, P.SLIPRING_TOP_Z + SR["rotor_l"] - 0.5)


def slot_sensor():
    """Length axis vertical, slot opens toward the axis, fin passes through tangentially."""
    x_in, ft = SENSOR_SLOT_R, SS["flange_t"]
    zc = P.FLAG_Z
    body = Pos(-(SENSOR_BASE_R - ft / 2), 0, zc) * Box(ft, SS["body_w"], SS["body_l"])                 # flange
    body += Pos(-(x_in + (SS["body_h"] - ft) / 2), 0, zc) * Box(SS["body_h"] - ft, SS["arm_w"], SS["arm_l"])
    body -= Pos(-(x_in + SS["slot_depth"] / 2) + 0.01, 0, zc) * Box(SS["slot_depth"] + 0.02, SS["body_w"] + 1, SS["slot_w"])
    for sz in (1, -1):
        body -= Pos(-SENSOR_BASE_R - 1, 0, zc + sz * SS["hole_pitch"] / 2) * Rot(0, 90, 0) * Cylinder(1.6, ft + 2, align=MIN_)
    lp = SS["lead_pitch"]
    for a in (1, -1):
        for b in (1, -1):
            body += Pos(-(SENSOR_BASE_R + SS["lead_l"] / 2), b * lp[1] / 2, zc + a * lp[0] / 2) * Box(SS["lead_l"], 0.45, 0.45)
    return SENSOR_ROT * body


def encoder_cap():
    """Printed cap over the pan motor's rear end; floor carries the MT6835 PCB under the magnet."""
    w = M17["body"] + 4.0
    top = P.PAN_MOTOR_FACE_Z - M17["length"] + 10.0
    import boards
    zf = P.PAN_ENC_Z - boards.EB["t"]                # floor top = board back
    bot = zf - boards.ENC_FLOOR                      # 5 mm floor: 2x M3x6 cut their own thread in it
    cap = Pos(0, P.PAN_C, bot) * extrude(RectangleRounded(w, w, 6), top - bot)
    cap -= Pos(0, P.PAN_C, P.PAN_MOTOR_FACE_Z - M17["length"]) * Box(M17["body"] + 0.4, M17["body"] + 0.4, 20, align=MIN_)
    cap -= Pos(0, P.PAN_C, zf) * Box(M17["body"] - 2, M17["body"] - 2, top - zf, align=MIN_)
    # 4 crush ribs (0.25 interference a side) on the pocket walls: the cap hangs under the motor, it was a
    # loose 0.2 slip fit with nothing holding it before 2026-12-15
    zr = P.PAN_MOTOR_FACE_Z - M17["length"]
    hb = (M17["body"] + 0.4) / 2
    for (dx, dy) in ((hb, 14), (hb, -14), (-hb, 14), (-hb, -14), (0, hb), (0, -hb)):      # X ribs clear of the wire slot
        cap += Pos(dx, P.PAN_C + dy, zr) * Cylinder(0.45 + 0.01, top - zr, align=MIN_)
    # wire slot, -X side, open at the top (2026-12-24: the cap was a closed cup; it also covered the motor's lead exit,
    # which is in the last ~10 mm of the body). Motor leads and encoder cable both leave here.
    cap -= Pos(-w / 2, P.PAN_C, zf) * Box(12, 18, top - zf, align=MIN_)
    H = boards.BOARDS["encoder"]["holes"]
    for (x, y, d) in H[boards.ENC_SCREWS]:
        cap -= cyl_z(boards.ENC_PILOT_D / 2, 4.6, zf + 0.01, x, P.PAN_C + y)
    for (x, y, d) in H[boards.ENC_PEGS]:
        cap += Pos(x, P.PAN_C + y, zf) * boards.encoder_peg()
    return cap


def flange_coupling():
    """Generic rigid flange coupling, hub UP through the crossbar floor (set screws reachable from the
    crossbar back opening). Its flange holes are only used by the cup's printed pegs (anti-rotation),
    so their thread / countersink spec does not matter."""
    s = tube_z(FC["flange_d"] / 2, FC["bore"] / 2, FC["flange_t"], P.FLANGE_TOP_Z)
    s += tube_z(FC["hub_d"] / 2, FC["bore"] / 2, FC["total_h"] - FC["flange_t"], P.FLANGE_HUB_TOP_Z)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        s -= cyl_z(2.25, 20, P.FLANGE_TOP_Z + 1, FC["hole_pcd"] / 2 * math.cos(a), FC["hole_pcd"] / 2 * math.sin(a))
    return s


def _cup_xy():
    return [(P.CUP_BOLT_R * math.cos(math.radians(a)), P.CUP_BOLT_R * math.sin(math.radians(a))) for a in P.CUP_BOLT_ANG]


def flange_cup():
    """Printed cup under the crossbar floor. Its pocket is 0.3 shallower than the flange, so the 4 M4 screws
    (from INSIDE the crossbar, into heat-set inserts) clamp the flange against the floor: friction carries
    the pan torque, 4 printed pegs in the flange holes are only a backup (fit tapped or plain holes)."""
    zt = P.FLANGE_TOP_Z - P.CUP_GAP
    zf = P.FLANGE_TOP_Z - FC["flange_t"]                            # pocket floor = flange underside
    c = cyl_z(P.CUP_R, P.CUP_H, zt) - cyl_z(FC["flange_d"] / 2 + 0.3, zt - zf + 0.01, zt + 0.01)
    c -= cyl_z(P.PAN_SHAFT_D / 2 + 0.5, P.CUP_H + 2, zt + 1)
    zb = zt - P.CUP_H                                               # underside groove over the lid rain rim
    c -= cyl_z(16.5, 2.5 + 0.01, zb + 2.5) - cyl_z(10.5, 4, zb + 3)   # (rim r12-15): 1.5 all round, labyrinth
    for k in range(4):
        a = math.radians(45 + 90 * k)
        c += cyl_z(1.5, FC["flange_t"] - 1.0, zf + FC["flange_t"] - 1.0,
                   FC["hole_pcd"] / 2 * math.cos(a), FC["hole_pcd"] / 2 * math.sin(a))
    for (x, y) in _cup_xy():
        c -= cyl_z(DB.INSERT_M4["hole_d"] / 2, 8.5, zt + 0.01, x, y)
    return c


def flange_bolts():
    """4x DIN 7984 M4x12 (thin-head SHCS) + DIN 6796 M4 conical spring washer on the crossbar floor top, into the cup inserts."""
    z_floor = P.FLANGE_TOP_Z + P.WALL
    DS = DB.DISC_SPRING_M4
    out = None
    for (x, y) in _cup_xy():
        b = cyl_z(DS["D"] / 2, DS["h"], z_floor + DS["h"], x, y) + \
            cyl_z(3.5, 2.8, z_floor + DS["h"] + 2.8, x, y) + cyl_z(1.9, 12.0, z_floor + DS["h"], x, y)
        out = b if out is None else out + b
    return out


def add(R):
    """Register all pan-module parts. Returns their names."""
    n0 = len(R)
    # --- rotating with the yoke
    R.add("pan shaft 12x6 hollow", tube_z(P.PAN_SHAFT_D / 2, P.PAN_SHAFT_BORE / 2,
                                          P.PAN_SHAFT_TOP_Z - P.PAN_SHAFT_BOT_Z, P.PAN_SHAFT_TOP_Z),
          "steel", "yoke", rho=P.RHO_STEEL)
    R.add("flange coupling", flange_coupling(), "metal", "yoke", mass_g=FC["mass"])
    R.add("flange cup (printed)", flange_cup(), "shell", "yoke", rho=P.RHO_ASA, printed=True)
    R.add("flange screws 4xM4 + DIN6796 + inserts", flange_bolts(), "steel", "yoke", rho=P.RHO_STEEL)
    R.add("top collar (two-piece)", tube_z(DB.COLLAR_12_SPLIT["D"] / 2, COL["d"] / 2, DB.COLLAR_12_SPLIT["B"], P.PAN_SHAFT_TOP_Z), "steel", "yoke",
          mass_g=COL["mass"])
    R.add("pulley 120T", Pos(0, 0, P.PAN_BELT_Z) * pulley(P120), "metal", "yoke", mass_g=P120["mass"])
    R.add(f"spacer sleeve 12x18x{P.SPACER_L:.0f}", tube_z(9.0, 6.0, P.SPACER_L, P.PAN_PULLEY_BOT_Z), "metal", "yoke", rho=P.RHO_AL)
    R.add("shim upper", tube_z(SH["D"] / 2, SH["d"] / 2, SH["t"], P.UPPER_BRG_Z - BRG["B"] / 2), "steel", "yoke",
          rho=P.RHO_STEEL)
    R.add("safety collar", tube_z(COL["D"] / 2, COL["d"] / 2, COL["B"], P.SAFETY_COLLAR_TOP_Z), "steel", "yoke",
          mass_g=COL["mass"])
    R.add("shim lower", tube_z(SH["D"] / 2, SH["d"] / 2, SH["t"], P.LOWER_BRG_Z - BRG["B"] / 2), "steel", "yoke",
          rho=P.RHO_STEEL)
    R.add("lower collar", tube_z(COL["D"] / 2, COL["d"] / 2, COL["B"], P.LOWER_COLLAR_TOP_Z), "steel", "yoke",
          mass_g=COL["mass"])
    R.add("coupler cup + index fin", coupler_cup(), "printdark", "yoke", rho=P.RHO_ASA, printed=True)
    R.add("slip ring rotor", slip_ring_rotor(), "elec", "yoke", mass_g=3)
    # --- static
    R.add("pan carrier (printed)", carrier(), "printdark", "base", rho=P.RHO_ASA, printed=True)
    R.add("DIN 440 M20 washer", washer_din440(), "steel", "base", mass_g=DB.WASHER_DIN440_M20["mass"])
    R.add("column top nuts/washers", column_top_hw(), "steel", "base", rho=P.RHO_STEEL)
    R.add("6201 upper (fixed)", bearing6201(P.UPPER_BRG_Z), "brg", "base", mass_g=BRG["mass"])
    R.add("6201 lower (floating)", bearing6201(P.LOWER_BRG_Z), "brg", "base", mass_g=BRG["mass"])
    R.add("wave spring", tube_z(DB.WAVE_32["D"] / 2, DB.WAVE_32["d"] / 2, DB.WAVE_32["h_work"],
                                P.LOWER_BRG_Z + BRG["B"] / 2 + DB.WAVE_32["h_work"]), "steel", "base", mass_g=2)
    ST = DB.SHIM_22x32
    R.add("seat ring 22x32x1", tube_z(ST["D"] / 2, ST["d"] / 2, ST["t"], P.LOWER_BRG_Z + BRG["B"] / 2 + DB.WAVE_32["h_work"] + ST["t"]),
          "steel", "base", mass_g=3.3)
    R.add("slip ring stator", slip_ring(), "elec", "base", mass_g=SR["mass"])
    R.add("stator pin M4x12 + nut", stator_pin(), "steel", "base", rho=P.RHO_STEEL)
    R.add("index slot sensor", slot_sensor(), "pcb", "base", mass_g=2)
    R.add("pan motor 48mm dual", Pos(0, P.PAN_C, P.PAN_MOTOR_FACE_Z) * nema17_real(True), "motor", "base",
          mass_g=M17["mass"])
    R.add("pulley 16T pan", Pos(0, P.PAN_C, P.PAN_BELT_Z) * Rot(180, 0, 0) * pulley(P16), "metal", "base", mass_g=P16["mass"])
    R.add(f"belt pan {P.PAN_BELT_L:.0f}", Pos(0, 0, P.PAN_BELT_Z) * belt_loop(P.PAN_PD_L, P.PAN_PD_S, P.PAN_C),
          "belt", "base", mass_g=5)
    R.add("pan encoder magnet", cyl_z(DB.ENCODER_MAGNET["d"] / 2, DB.ENCODER_MAGNET["h"], P.PAN_MOTOR_REAR_Z - 0.2,
                                       y=P.PAN_C), "steel", "base", mass_g=1)
    import boards
    R.add("pan encoder pcb", boards.placed("encoder", (0, P.PAN_C, P.PAN_ENC_Z - boards.EB["t"]), (1, 0, 0), (0, 0, 1)) +
          Pos(0, P.PAN_C, P.PAN_ENC_Z) * Box(6.4, 5.0, boards.EB["chip_h"], align=MIN_),                      # with its chip
          "pcb", "base", mass_g=3)
    R.add("encoder cap", encoder_cap(), "printdark", "base", rho=P.RHO_ASA, printed=True)
    for i, (x, y) in enumerate(COL_XY):
        R.add(f"stud M10x{P.STUD_L} #{i + 1}", cyl_z(5.0, P.STUD_L, P.COL_TOP_Z, x, y), "steel", "base",
              rho=P.RHO_STEEL)
    return [p.name for p in R[n0:]]
