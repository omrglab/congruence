"""v4 master parameters. All mm, origin = gimbal centre (mirror front-surface centre).
Z = pan axis (up), X = tilt axis (+X = drive arm), mirror faces -Y (front, LCD side) at home.
Values marked (DS) are datasheet/listing values: replace with measured sample-part values."""
import math
import os
import parts_db as DB

# ---------------------------------------------------------------- general
CLR = 2.0             # general running clearance
WALL = 2.4            # printed structural wall (2.4-3.2 rule)
SWEEP_CLR = 4.0

# ---------------------------------------------------------------- mirror cartridge
MIRROR_W, MIRROR_H, MIRROR_T = 100.0, 100.0, 3.0       # (measure eBay glass)
CARRIER_T = 6.0                                          # back plate behind glass
CARRIER_RIM = 4.0                                        # carrier beyond glass edge in X
R_MIRROR_SWEEP = math.hypot(MIRROR_H / 2, MIRROR_T + CARRIER_T) + SWEEP_CLR
CARRIER_HALF_X = MIRROR_W / 2 + CARRIER_RIM               # 54

# ---------------------------------------------------------------- purchased parts (DS)
NEMA_W, NEMA_L, NEMA_BOSS_D, NEMA_BOSS_H = 42.3, 48.0, 22.0, 2.0
NEMA_SHAFT_D, NEMA_SHAFT_L, NEMA_REAR_L = 5.0, 24.0, 11.0
NEMA_HOLE_PITCH = 31.0
B608 = (8.0, 22.0, 7.0)          # d, D, B (no longer on the tilt axis)
BRG_TILT = (6.0, 19.0, 6.0)      # 626-2RS tilt bearings, d, D, B
B6201 = (12.0, 32.0, 10.0)
BELT_W, BELT_T = 10.0, 1.4       # generic glass-fibre 2GT 10 mm (fits the 11 mm flange gap of 10 mm-belt pulleys)
GT2_PITCH = 2.0
SLIPRING_D, SLIPRING_L, SLIPRING_FLANGE_D, SLIPRING_FLANGE_T = 22.0, 20.0, 44.0, 1.5
LCD_W, LCD_H, LCD_T = 86.0, 50.0, 7.0      # 2.8" capacitive module incl. PCB
RJ45_D, RJ45_L, RJ45_FLANGE = 26.0, 32.0, 34.0
POE_SPLIT = (68.0, 30.0, 18.0)
EVB = (51.0, 21.0, 18.0)                    # W5500-EVB-Pico2 incl. on-board jack height
STEPSTICK = (15.5, 20.5, 26.0)              # incl. heatsink
ENC_PCB = (DB.ENC_BOARD["size"], DB.ENC_BOARD["size"], DB.ENC_BOARD["t"])   # MT6835 board
SHAFT_COLLAR = (12.0, 28.0, 8.0)            # 12 mm clamp collar d, D, B

def pd(teeth):
    return teeth * GT2_PITCH / math.pi

def belt_center_distance(L, D, d):
    """Closed-loop pitch length L -> centre distance (mm), standard belt formula."""
    C = (L - math.pi * (D + d) / 2) / 2
    for _ in range(50):
        C = (L - math.pi * (D + d) / 2 - (D - d) ** 2 / (4 * C)) / 2
    return C

# ---------------------------------------------------------------- tilt drive
TILT_T_SMALL, TILT_T_LARGE = 16, 80
TILT_BELT_L = 264.0                       # same SKU as the pan belt (was 280 with the NEMA 17); +-1.5 mm slot tension
TILT_PD_S, TILT_PD_L = pd(TILT_T_SMALL), pd(TILT_T_LARGE)
TILT_C = belt_center_distance(TILT_BELT_L, TILT_PD_L, TILT_PD_S)
TILT_MOTOR_Z = -TILT_C                    # motor axis under the tilt axis, y = 0

# ---------------------------------------------------------------- yoke envelope
ARM_INNER_X = CARRIER_HALF_X + SWEEP_CLR  # 58
ARM_THK = 28.5
ARM_OUTER_X = ARM_INNER_X + ARM_THK
PAN_RUN_CURRENT = 0.85                    # pan driver current while moving (idle 50%); 75% -> 85% for >90 Hz
ARM_THK_P = ARM_THK                       # symmetric outside (was 18: passive arm holds only 608 + magnet + encoder)
YOKE_STYLE = "facet"  # was "crest" (round tips overhung the bed printed front-down)
_OLD_STYLE = "crest"                      # envelopes.YOKE_STYLES: v2 crest arm tops, crisp R1.5 side panels, C6 bottom
ARM_OUTER_XP = ARM_INNER_X + ARM_THK_P
ARM_DEPTH = 64.0                          # Y; cavity must clear 80T belt (r 26.9) + 2.7 mm
ARM_TOP_Z = ARM_DEPTH / 2                 # half-round tips concentric with tilt axis
# Tilt axle = stub + carrier + stub, supported by ONE 608 per arm (inner walls, ~117 mm apart).
# 80T overhangs just outboard of the drive bearing, hub facing outward.
TILT_BRG_X = ARM_INNER_X + BRG_TILT[2] / 2 - 1.0     # bearing centre (protrudes 1 mm inboard of wall)
PULLEY_TEETH_W, PULLEY_HUB_L = 10.0, 7.0
TILT_SHIM_T = 0.5                         # (2026-12-25) DIN 988 6x9x0.5 on the 626 inner ring: keeps the 12 mm wave washer off the seal
TILT_WAVE_H = 1.3                         # wave washer 6x12x0.3 when pressed by hand (free ~1.4, seller table for 6x11x0.3). Was 2.0: it would have been loose
#                                          # older note: (2026-12-15) tried 1.5 of DIN 988 8x12 shims + a drive circlip: the 80T
                                          # then ran 0.1 from the drive cover's strip wall. Not needed: 2RS seals are
                                          # recessed below the ring faces, so the wave washer bears on the inner ring
TILT_BELT_X = TILT_BRG_X + BRG_TILT[2] / 2 + TILT_SHIM_T + TILT_WAVE_H + PULLEY_TEETH_W / 2
CIRCLIP_TILT = dict(src="DIN 472 19 x 1.0 internal circlip", t=1.0, groove_d=20.4, groove_w=1.2, r_in=8.0)  # groove 20.4 printed (std 20.0); r_in = lug inner radius, approx
STUB_D = 6.0                              # 6 mm D-shaft (robotics D-shaft, 0.5 flat) (was 8 mm h6 D-cut)
CROSSBAR_TOP_Z = -R_MIRROR_SWEEP - 1.0
TILT_W = DB.TILT_MOTOR["body"]
CAP_LAND = WALL + 4.0                     # crossbar cap land = wall + ledge (yoke_module LEDGE_W)
# crossbar height = what the back opening needs to pass the tilt motor (1 mm each side) + the cap lands
CROSSBAR_BOT_Z = CROSSBAR_TOP_Z - (TILT_W + 2 * 1.0 + 2 * CAP_LAND)
TILT_MOTOR_FACE_X = ARM_INNER_X           # motor face on the arm inner wall
R_YOKE_SWEEP_MAX = 95.0

# ---------------------------------------------------------------- pan stack (top-down)
PAN_T_SMALL, PAN_T_LARGE = 16, 120
PAN_BELT_L = 264.0                        # motor screws clear of the DIN 440 washer
PAN_PD_S, PAN_PD_L = pd(PAN_T_SMALL), pd(PAN_T_LARGE)
PAN_C = belt_center_distance(PAN_BELT_L, PAN_PD_L, PAN_PD_S)
PAN_MOTOR_DIR = (0.0, 1.0)                # pan motor sits behind the axis (+Y)

import parts_db as DB
FC = DB.FLANGE_COUPLING_12
FLANGE_D, FLANGE_T = FC["flange_d"], FC["flange_t"]
FLANGE_TOP_Z = CROSSBAR_BOT_Z                       # flange face bolted under the crossbar floor
FLANGE_HUB_BOT_Z = FLANGE_TOP_Z - FC["total_h"]     # bottom of the printed flange cup stack (hub now points UP)
LID_T = 4.0
BASE_TOP_Z = FLANGE_HUB_BOT_Z - 2.0                 # lid top surface (2 mm running gap)
# Pan pulleys sit ABOVE the metal clamp plate, hubs up; pan motor face bolts UNDER the plate
# (shaft up through it) -> belt tension path is plate-only metal, short, creep-free.
P120, P16 = DB.GT2_120T_12, DB.GT2_16T_5
PAN_PULLEY_TOP_Z = BASE_TOP_Z - LID_T - 1.5         # 120T hub top
PAN_BELT_Z = PAN_PULLEY_TOP_Z - P120["hub_l"] - P120["teeth_w"] / 2
PAN_PULLEY_BOT_Z = PAN_BELT_Z - P120["teeth_w"] / 2
SPACER_L = DB.SPACER_12["L"]                        # 120T hub -> sleeve -> fixed inner ring
# PRINTED pan carrier (plate printed flat + bearing housing + sensor leg, one part). Hanging path is
# steel only: fixed outer ring -> DIN 440 M20 washer -> disc spring + thin nut -> 3x M10 stud columns.
WASHER_T_MEAS = float(os.environ.get("WASHER_T", DB.WASHER_DIN440_M20["t"]))           # set to the measured batch thickness
WASHER_POCKET = WASHER_T_MEAS - 0.3                 # washer stands 0.3 proud so it clamps the outer ring
CLAMP_PLATE_TOP_Z = PAN_PULLEY_BOT_Z - (SPACER_L - WASHER_POCKET)   # sleeve spans head clearance + pocket
CLAMP_PLATE_T = 10.0                                # printed carrier plate thickness
CLAMP_PLATE_BOT_Z = CLAMP_PLATE_TOP_Z - CLAMP_PLATE_T   # standoff tops
FIXED_BRG_TOP_Z = CLAMP_PLATE_TOP_Z - WASHER_POCKET
MOTOR_SEAT_T = 8.0                                  # motor face recessed 2 into the plate underside: 22 mm shaft sits 10.7 in the 16T.
#                                                     Not thinner: the DIN 440 pocket above leaves MOTOR_SEAT_T - 5.7 over the motor front
COL_R = 41.5                                        # 3 M10 hanging columns, studs clear the DIN 440 rim
COL_ANGLES = (0.0, 180.0, -90.0)                    # clamps under 0/180 deg (78 apart), safety eye at -90
SENSOR_ANGLE = -135.0                               # index slot sensor + carrier leg (between columns)
BRG = DB.BRG_6201
PAN_BRG_SPAN = 36.0                                 # bearing centre to centre
UPPER_BRG_Z = FIXED_BRG_TOP_Z - BRG["B"] / 2
LOWER_BRG_Z = UPPER_BRG_Z - PAN_BRG_SPAN
COL, SHIM = DB.COLLAR_12, DB.SHIM_12
SAFETY_COLLAR_TOP_Z = UPPER_BRG_Z - BRG["B"] / 2 - SHIM["t"]
LOWER_COLLAR_TOP_Z = LOWER_BRG_Z - BRG["B"] / 2 - SHIM["t"]
PAN_SHAFT_D, PAN_SHAFT_BORE = DB.HOLLOW_SHAFT_12["d"], DB.HOLLOW_SHAFT_12["bore"]
FLANGE_HUB_TOP_Z = FLANGE_TOP_Z + FC["total_h"] - FC["flange_t"]   # hub up through the crossbar floor
PAN_SHAFT_TOP_Z = FLANGE_HUB_TOP_Z + 11.0             # two-piece top collar (B 11) sits on the coupling hub
CUP_GAP = 0.3                                         # cup rim stands off the floor: flange gets clamped
CUP_H, CUP_R, CUP_BOLT_R = 11.0, 25.0, 21.0             # printed flange cup under the floor
CUP_BOLT_ANG = (115.0, 150.0, 210.0, 286.0)   # 90 -> 115: DIN 6796 hit the crossbar cap lip (0.75 mm3); 270 -> 286: DIN 6796 sat 0.5 into the front wall fillet (0.27 mm3); coupling set screws at 180, 240             # clear of the tilt motor (x >= 18, |y| <= 21)
SR = DB.SLIPRING_6W
COUPLER_SOCKET = 8.0                                # printed clamp cup slides 8 mm over the shaft end
PAN_SHAFT_BOT_Z = LOWER_COLLAR_TOP_Z - COL["B"] - 1.0 - COUPLER_SOCKET
FLAG_Z = PAN_SHAFT_BOT_Z + COUPLER_SOCKET / 2       # index fin (1.5 thick) is part of the cup
FLAG_R_TIP = 28.0                                   # fin reaches past the slip-ring flange
COUPLER_POCKET = SR["rotor_l"] - 1.0                # rotor stub depth in the cup
SLIPRING_TOP_Z = PAN_SHAFT_BOT_Z - 2.0 - COUPLER_POCKET - 1.0   # flange top face
SLIPRING_BOT_Z = SLIPRING_TOP_Z - SR["flange_t"] - SR["body_l"]
M17 = DB.NEMA17_48
PAN_MOTOR_FACE_Z = CLAMP_PLATE_TOP_Z - MOTOR_SEAT_T  # motor face in a pocket under the carrier
PAN_MOTOR_REAR_Z = PAN_MOTOR_FACE_Z - M17["length"] - M17["rear_shaft_l"]
PAN_ENC_Z = PAN_MOTOR_REAR_Z - 0.2 - DB.ENCODER_MAGNET["h"] - DB.ENC_BOARD["air"] - DB.ENC_BOARD["chip_h"]   # PCB top face (gap was 0.8: chip would touch)
# ---------------------------------------------------------------- base: hanging columns (no machined parts)
# clamp bolt -> DIN 6334 coupling nut (in a floor hex pocket, 0.3 proud of the tub bottom so the clamp
# seats on steel) -> DIN 976 M10 stud -> nut under carrier / DIN 440 rim / DIN 6796 / thin nut on top.
FLOOR_T = 3.0
CN, STUD = DB.COUPLING_NUT_M10, DB.STUD_M10
COL_ENGAGE = 9.0                                    # stud into coupling nut (> ISO 4032 nut height 8.4 = full strength); was 12, cut so a stock 100 stud lifts the floor 7
CN_PROUD = 0.3
COL_TOP_Z = FIXED_BRG_TOP_Z + WASHER_T_MEAS + DB.DISC_SPRING_M10["h"] + DB.NUT_M10_THIN["h"]
LEAD_GAP = 4.0                                      # slip-ring stator leads turned sideways by a printed clip
FLOOR_TOP_MAX = min(SLIPRING_BOT_Z, PAN_ENC_Z - ENC_PCB[2]) - LEAD_GAP
STUD_NEED = COL_TOP_Z - (FLOOR_TOP_MAX - FLOOR_T - CN_PROUD + CN["l"] - COL_ENGAGE)
STUD_L = min([L for L in STUD["lengths"] if L >= STUD_NEED] or [999])
CN_BOT_Z = COL_TOP_Z - STUD_L + COL_ENGAGE - CN["l"]
BASE_BOT_Z = CN_BOT_Z + CN_PROUD
FLOOR_TOP_Z = BASE_BOT_Z + FLOOR_T
BOSS_TOP_Z = CN_BOT_Z + CN["l"] + 5.0               # 5 mm printed ceiling over the coupling nut
FOOT_CLEAR = 10.0                                   # levelling feet: tub bottom to ground (adjustable)
GROUND_Z = BASE_BOT_Z - FOOT_CLEAR

# ---------------------------------------------------------------- base
# Size study 8l (option E + D): 174 square at the bottom, vertical to BASE_TAPER_Z, then tapering to 152 at the
# lid top; the base is centred BASE_CY behind the pan axis (+Y, the motor side) so the lopsided carrier sits
# centred in the top opening. Plug-in lid (spigot + radial cord), no inward rim.
BASE_W = 174.0                     # bottom (vertical part) outer width
BASE_W_TOP = 152.0                 # lid top outer width
BASE_CY = 12.0                     # base centre Y (pan axis at 0)
BASE_TAPER_Z = BASE_TOP_Z - 63.0   # taper starts here
BASE_WALL = 3.0
# 4 hardpoints. 140 apart front to back = one common omega bracket
# spacing; two brackets then sit on one pipe running left-right, like the M10 clamp line. 134 apart left to right.
FOOT_X, FOOT_Y = BASE_W / 2 - 20.0, 70.0            # at (+-FOOT_X, BASE_CY +- FOOT_Y)
FOOT_CEIL = 5.0                                     # printed ceiling between the tall nut and the countersunk screw
FOOT_THREAD = 7.0                                   # usable M8 thread from outside (12 nut - 5 for the inside screw)

# ---------------------------------------------------------------- materials (g/cm3)
RHO_ASA_GF = 1.20
RHO_ASA = 1.07                # plain ASA: the printed material from 2026-12-14
RHO_PETG = 1.27               # translucent PETG (light ring)
RHO_AL = 2.70
RHO_STEEL = 7.85
RHO_GLASS = 2.50

# ---------------------------------------------------------------- unit (P2S) build volume
P2S_BUILD = (256.0, 256.0, 256.0)

# ---- pan-stop attachment points
# PAN_STOP=0 in the environment builds the unit without them. Stop parts and checks: pan_stop.py; sizes: ../STOPS.md
import os as _os
PAN_STOP_POINTS = _os.environ.get("PAN_STOP", "1") == "1"
PS_R = 52.0                                          # lid insert circle
PS_ANG = (45.0, 78.0, 102.0, 135.0, 225.0, 258.0, 282.0, 315.0)   # from +X, lid is fixed to the base
PS_LUG_X = (-50.0, -59.0)                            # 2 lug screws under the passive end of the crossbar, y = 0
PS_HOLE, PS_FLOOR = 8.0, 1.5                         # blind insert hole depth, plastic beyond it
FIN_SECTOR = (145.0, 225.0)                         # index fin, degrees on the cup (set screw at 0). 225 = sensor at pan 0, so covered = pan 0..80. Wider cannot pass the 3 column washers (98 deg gap)
