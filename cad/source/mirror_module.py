"""Milestone 5: mirror cartridge (tilt group). Swappable: 2 set screws + lift out, glass: 4 screws.
Frame: tilt axis = X through the glass FRONT surface (y = 0); glass occupies y 0..3, back toward +Y.

Glass retention (no adhesive; neutral-cure silicone dots optional/secondary) - FRONT BEZEL (2026-12-15,
  replaces the 4 washer clamps): printed frame 2.5 thick over the carrier front (y -2.5..0), lip 1.5 over the
  glass edge all round (clear aperture 97 x 97, 45 deg chamfer on the front of the lip), bolted with 4x
  ISO 10642 M3x12 countersunk (flush) into the carrier inserts; small ears at the 4 screws (the 608 bosses
  reach in to x 56 at the axis, so the frame stays at the carrier width there). The lip back is relieved
  0.3 over the glass except 3 pads (x +-49.3, z +-38): the front-face REFERENCE; the 4th corner has no pad, so
  it only retains (no 4-point over-constraint). 4 silicone-sponge pads 10x10x1.5 behind the glass
  (compressed to 1.0) give the forward preload. 0.25 mm edge clearance in the pocket.
Axis: 6 mm D-shaft stubs (robotics D-shaft, cut lengths; was 8 mm h6 D-cut until 2026-12-20), 4.45 mm in the carrier block + M3 set screw on the
  flat (M3 insert from behind). NO anaerobic retaining compound anywhere on ASA (it stress-cracks ABS/ASA). Drive side: DIN 137 B M6 wave washer between the 626
  inner ring and the 80T (working h 2.0) preloads BOTH 626s through the yoke; passive side: DIN 988 8x14
  shim + printed magnet cap carries the encoder magnet: D-bore on the stub flat (keyed) + retaining
  compound (the old M3 square-nut slot was 2 mm long for a 5.5 mm nut - removed 2026-12-15).
  Hub ends stop 0.5 short of the 608 boss faces so the cartridge drops straight in, stubs then go in
  from outside through the bearings."""
from build123d import Box, Pos, Rot, extrude, RectangleRounded, Circle, Cylinder, RegularPolygon
import params as P
import parts_db as DB
from lib import cyl_x, MIN_

GW, GH, GT = P.MIRROR_W, P.MIRROR_H, P.MIRROR_T
CLR = 0.25                                    # glass to pocket wall
PAD_T, PAD_C = 1.5, 1.0                       # sponge pad free / compressed
FLOOR_Y = GT + PAD_C                          # pocket floor (glass back + pad)
HX, HZ = P.CARRIER_HALF_X, GH / 2 + 2.0       # carrier half sizes (54 x 52)
PLATE_Y = FLOOR_Y + 2.0                       # 2 mm floor; ribs do the work
R_SPACE = 50.5                                # ribs stay inside this radius about X (mirror sweep)
STUB_X0 = GW / 2 + CLR + 0.5                  # stub inner end (0.5 wall to the glass pocket)
HUB_END = P.TILT_BRG_X - P.BRG_TILT[2] / 2 - 1.8  # 0.8 short of the 608 lip face (x 56): that gap is coaxial, so it
                                              # does not change with tilt. Was 54.5 (3.75 of stub engagement) -> 4.45
SET_X = 52.3                                  # stub set screw position (flat point 51.3..53.3 on the stub from 50.75;
                                              # insert hole 50.3..54.3 -> 0.9 wall to the hub end, 3.5 inboard)
BACK_Y, SKIN_T = 18.0, 1.6                    # torsion box: back skin (print bed face) y 16.4..18
BOX_X, BOX_Z = HX - 0.5, 45.0                 # skin / edge-wall extents
CLAMPS = [(52.0, 38.0, 0.0), (52.0, -38.0, 0.0), (-52.0, 38.0, 0.0), (-52.0, -38.0, -0.3)]   # bezel screws x, z (3rd: legacy)
BZ_T, BZ_LAP, BZ_REL = 2.5, 1.5, 0.3          # bezel thickness, lip over the glass, lip back relief
BZ_EAR_X, BZ_EAR_H = 56.2, 10.0               # screw ears: x reach (1.8 to the arm inner face), height
BZ_PADS = [(49.3, 38.0), (49.3, -38.0), (-49.3, 38.0)]     # front-face reference (4th corner retains only)
CSK = dict(src="ISO 10642 M3x12", dk=6.72, k=1.86, L=12.0)
PADS = [(sx * 42.0, sz * 38.0) for sx in (1, -1) for sz in (1, -1)]
W125 = dict(d=3.2, D=7.0, t=0.5)              # DIN 125 M3
BTN = dict(d=5.7, k=1.65)                     # ISO 7380 M3 head
INS = DB.INSERT_M3
INS_ACCESS_D = 4.8                            # bezel insert way in from the back skin (insert OD 4.5)
WAVE = dict(src="wave washer 6x12x0.3, 304 stainless", d=6.2, D=12.0, h_free=1.4, h_work=P.TILT_WAVE_H)
BRG_OUT = P.TILT_BRG_X + P.BRG_TILT[2] / 2        # 608 outboard face
CAP_X0, CAP_L, CAP_R = BRG_OUT + 0.5, 6.0, 7.0      # r 7 passes inside the DIN 472 19 circlip lugs
PAS_STUB_END = CAP_X0 + 3.5
MAG_X0 = CAP_X0 + CAP_L                        # magnet face (outboard)
ENC_GAP, CHIP_H = DB.ENC_BOARD["air"], DB.ENC_BOARD["chip_h"]   # MT6835 air gap (was 1.2 + 0.9); board on 4 posts of the passive cover


def ybox(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def ycyl(r, y0, y1, x, z):
    return Pos(x, y0, z) * Rot(-90, 0, 0) * Cylinder(r, y1 - y0, align=MIN_)


def carrier():
    plate = Pos(0, PLATE_Y, 0) * Rot(90, 0, 0) * extrude(RectangleRounded(2 * HX, 2 * HZ, 4.0), PLATE_Y)
    pocket = ybox(-(GW / 2 + CLR), GW / 2 + CLR, -1, FLOOR_Y, -(GH / 2 + CLR), GH / 2 + CLR)
    for sx in (1, -1):                                         # corner reliefs for sharp glass corners
        for sz in (1, -1):
            pocket += ycyl(1.0, -1, FLOOR_Y, sx * (GW / 2 + CLR - 0.3), sz * (GH / 2 + CLR - 0.3))
    s = plate - pocket
    # CLOSED TORSION BOX (2026-12-14): floor + back skin + X ribs + edge walls. The tray alone twisted at
    # ~58 Hz on its drive hub (driven from one end, glass on sponge pads adds nothing); closed -> ~270 Hz
    # (cad/stiffness_fea.py). Prints SKIN-DOWN: every rib/boss/block grows from the skin, the floor bridges
    # the <= 25 mm cells, the rim + glass pocket are on top.
    ribs = ybox(-BOX_X, BOX_X, BACK_Y - SKIN_T, BACK_Y, -BOX_Z - 0.8, BOX_Z + 0.8)
    for z in (0.0, 25.0, -25.0, BOX_Z, -BOX_Z):                 # X ribs + edge walls (cell walls)
        ribs += ybox(-BOX_X, BOX_X, PLATE_Y - 0.1, BACK_Y, z - 0.8, z + 0.8)
    for x in (46.0, -46.0):                                     # Z ribs tie the clamp bosses
        ribs += ybox(x - 0.8, x + 0.8, PLATE_Y - 0.1, BACK_Y, -HZ + 3, HZ - 3)
    for (x, z, _) in CLAMPS:
        # (2026-12-15) the boss was trimmed at the carrier side (x 54): its insert (hole r 2 at x 52) had NO outboard
        # wall. Now a pad to x 55.4 (under the bezel ear, which reaches 56.2; 2.6 to the arm wall), from the front face.
        sx = 1 if x > 0 else -1
        ribs += ycyl(4.0, PLATE_Y - 0.1, BACK_Y, x, z) & ybox(-HX, HX, 0, 20, -HZ, HZ)
        ribs += ycyl(4.0, 0.0, BACK_Y, x, z) & ybox(min(sx * (GW / 2 + CLR + 0.5), sx * (HX + 1.4)),
                                                   max(sx * (GW / 2 + CLR + 0.5), sx * (HX + 1.4)), 0, 20, -HZ, HZ)
    for sx in (1, -1):                                         # stub blocks + hubs + flingers (to the skin)
        ribs += ybox(50.6 if sx > 0 else -HUB_END, HUB_END if sx > 0 else -50.6, 0.0, BACK_Y, -8.0, 8.0)
        # (2026-12-15) block widened inboard behind the floor to the Z rib at x 46: the set-screw insert (hole 4.0)
        # used to fill the whole 3.9 mm block width (0 wall both sides)
        ribs += ybox(46.0 if sx > 0 else -50.7, 50.7 if sx > 0 else -46.0, PLATE_Y - 0.1, BACK_Y, -8.0, 8.0)
        ribs += cyl_x(7.0, HUB_END - STUB_X0, STUB_X0 if sx > 0 else -HUB_END, 0, 0)
        ribs += cyl_x(13.0, 0.5, HX if sx > 0 else -HX - 0.5, 0, 0) + \
            ybox(HX if sx > 0 else -HX - 0.5, HX + 0.5 if sx > 0 else -HX, 0.0, BACK_Y, -13.0, 13.0)
    ribs &= Rot(0, 90, 0) * Cylinder(R_SPACE, 2 * HX + 4) + ybox(-HUB_END - 1, HUB_END + 1, -8, 16, -8, 8)
    s += ribs
    # (2026-12-15) 45 deg gussets under the plate rim beyond the edge walls (z 45.8..52). Printed back-skin down, that
    # rim was a 6 mm ledge hanging in air at 12 mm. The gusset never goes further from the tilt axis than the plate edge
    # it hangs from, so the swept envelope is unchanged.
    from build123d import Polygon, Plane
    g0, g1 = BOX_Z + 0.8, HZ - 0.3
    for sz in (1, -1):
        tri = Polygon((PLATE_Y - 0.1, sz * g0), (PLATE_Y - 0.1, sz * g1), (PLATE_Y + (g1 - g0), sz * g0), align=None)
        s += extrude(Plane.YZ.offset(-(HX - 4.0)) * tri, 2 * (HX - 4.0), dir=(1, 0, 0))
        # holes: clamp screws + inserts, stub bores, stub set-screw inserts
    for (x, z, yt) in CLAMPS:
        s -= ycyl(1.7, -1, FLOOR_Y + 0.2, x, z)
        s -= ycyl(INS["hole_d"] / 2, FLOOR_Y + 0.2, FLOOR_Y + 0.2 + INS["l"] + 0.5, x, z)
        # (2026-12-24) open to the back: the insert (OD 4.5) and iron go in from BEHIND. Was a closed pocket behind the
        # 3.4 screw hole: could not be fitted. The screw now pulls the insert against the shoulder at FLOOR_Y + 0.2.
        s -= ycyl(INS_ACCESS_D / 2, FLOOR_Y + 0.2 + INS["l"] + 0.4, BACK_Y + 0.1, x, z)
    for sx in (1, -1):
        s -= cyl_x(P.STUB_D / 2 + 0.05, HUB_END - STUB_X0 + 1, STUB_X0 if sx > 0 else -HUB_END - 1, 0, 0)
        s -= ycyl(1.6, 0, BACK_Y + 0.1, sx * SET_X, 0)
        s -= ycyl(INS["hole_d"] / 2, 16.0 - INS["l"], BACK_Y + 0.1, sx * SET_X, 0)   # insert sits 2 mm deep
    return s


def _yface(w, h, r, y):
    """Rounded rectangle in the XZ plane at y, normal -Y (extrudes toward the front)."""
    from build123d import Location, Plane
    return Location(Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))) * RectangleRounded(w, h, r)


def bezel():
    """Front bezel: frame over the carrier front (y -BZ_T..0), lip over the glass edge, ears at the 4 screws,
    countersinks for flush ISO 10642 heads. Prints FRONT-DOWN (pads/relief on top)."""
    from build123d import loft, Cone
    out = extrude(_yface(2 * HX, 2 * HZ, 4.0, 0.0), BZ_T)
    for (x, z, _) in CLAMPS:
        sx = 1 if x > 0 else -1
        out += Pos(sx * (BZ_EAR_X + 46.0) / 2, -BZ_T / 2, z) * Box(BZ_EAR_X - 46.0, BZ_T, BZ_EAR_H)
    ap_w, ap_h = GW - 2 * BZ_LAP, GH - 2 * BZ_LAP
    out -= extrude(_yface(ap_w, ap_h, 1.0, 0.5), BZ_T + 1.0)
    out -= loft([_yface(ap_w, ap_h, 1.0, -0.9), _yface(ap_w + 3.4, ap_h + 3.4, 2.7, -BZ_T - 0.01)])   # 45 deg
    rel = ybox(-(GW / 2 + CLR), GW / 2 + CLR, -BZ_REL, 0.01, -(GH / 2 + CLR), GH / 2 + CLR)
    for (x, z) in BZ_PADS:
        rel -= ybox(x - 0.7, x + 0.7, -1, 1, z - 4.0, z + 4.0)
    out -= rel
    for sx in (1, -1):                         # clear the carrier's axle hubs (r 7) and flinger discs (r 13)
        out -= cyl_x(7.5, 10.0, STUB_X0 - 0.4 if sx > 0 else -STUB_X0 + 0.4 - 10.0, 0, 0)
        out -= cyl_x(13.5, 5.0, HX - 0.3 if sx > 0 else -HX + 0.3 - 5.0, 0, 0)
    r0 = CSK["dk"] / 2 + 0.15
    for (x, z, _) in CLAMPS:
        out -= ycyl(1.7, -BZ_T - 1, 1, x, z)
        out -= Pos(x, -BZ_T - 0.01, z) * Rot(-90, 0, 0) * Cone(r0, 1.7, r0 - 1.7, align=MIN_)
    return out


def glass():
    return ybox(-GW / 2, GW / 2, 0, GT, -GH / 2, GH / 2)


def pads():
    s = None
    for (x, z) in PADS:
        p = ybox(x - 5, x + 5, GT, FLOOR_Y, z - 5, z + 5)
        s = p if s is None else s + p
    return s


def clamp_hw():
    """4x ISO 10642 M3x12 countersunk through the bezel (head flush) + carrier inserts."""
    from build123d import Cone
    s = None
    for (x, z, _) in CLAMPS:
        y0 = -BZ_T
        h = Pos(x, y0, z) * Rot(-90, 0, 0) * Cone(CSK["dk"] / 2, 1.5, CSK["dk"] / 2 - CSK["k"], align=MIN_)
        h -= Pos(x, y0 - 0.01, z) * Rot(-90, 0, 0) * extrude(RegularPolygon(2.0 / 3 ** 0.5, 6), 1.2)   # 2 mm hex
        sh = ycyl(1.45, y0 + CSK["k"] - 0.01, y0 + CSK["L"], x, z)
        ins = ycyl(INS["hole_d"] / 2 - 0.05, FLOOR_Y + 0.2, FLOOR_Y + 0.2 + INS["l"], x, z) - \
            ycyl(1.5, FLOOR_Y, FLOOR_Y + 7, x, z)
        part = h + sh + ins
        s = part if s is None else s + part
    return s


def stub_set_hw():
    s = None
    for sx in (1, -1):
        ins = ycyl(INS["hole_d"] / 2 - 0.05, 16.0 - INS["l"], 16.0, sx * SET_X, 0) - ycyl(1.5, 9, 17, sx * SET_X, 0)
        ss = ycyl(1.45, P.STUB_D / 2 - 0.5, 16.0 - 1.0, sx * SET_X, 0)
        part = ins + ss
        s = part if s is None else s + part
    return s


def stub(x0, x1):
    """6 mm D-shaft stub, flat 0.5 deep facing +Y."""
    return cyl_x(P.STUB_D / 2, x1 - x0, x0) - ybox(x0 - 1, x1 + 1, P.STUB_D / 2 - 0.5, 10, -5, 5)


def magnet_cap():
    x0 = -(CAP_X0 + CAP_L)
    c = cyl_x(CAP_R, CAP_L, x0)
    bore = cyl_x(P.STUB_D / 2 + 0.05, PAS_STUB_END - CAP_X0 + 0.01, -PAS_STUB_END)
    bore -= ybox(-PAS_STUB_END - 1, -CAP_X0 + 1, P.STUB_D / 2 - 0.5 + 0.05, 10, -5, 5)   # D-flat, 0.05 clear
    c -= bore
    c -= cyl_x(DB.ENCODER_MAGNET["d"] / 2 + 0.05, DB.ENCODER_MAGNET["h"], x0 - 0.01)
    # nose on the 608 INNER ring only (OD 11.8; replaces the DIN 988 8x14 shim, whose OD reached over the seal)
    c += cyl_x(4.4, 0.5, -CAP_X0) - cyl_x(P.STUB_D / 2 + 0.05, 2, -CAP_X0 - 0.5)   # OD 8.8: 626 inner ring (d1 ~9.5)
    return c


def add(R):
    drive_end = P.TILT_BELT_X + P.PULLEY_TEETH_W / 2 + P.PULLEY_HUB_L
    R.add("mirror glass", glass(), "glass", "tilt", rho=P.RHO_GLASS)
    R.add("mirror carrier", carrier(), "shell", "tilt", rho=P.RHO_ASA, printed=True)
    R.add("mirror pads (silicone sponge)", pads(), "elec", "tilt", mass_g=0.5)
    R.add("mirror bezel (printed)", bezel(), "accent", "tilt", rho=P.RHO_ASA, printed=True)
    R.add("bezel screws ISO10642 M3x12 + inserts", clamp_hw(), "steel", "tilt", mass_g=4 * 1.4)
    R.add("stub set screws + inserts", stub_set_hw(), "steel", "tilt", mass_g=2.0)
    R.add("stub shaft drive", stub(STUB_X0, drive_end), "steel", "tilt", rho=P.RHO_STEEL)
    R.add("stub shaft passive", stub(-PAS_STUB_END, -STUB_X0), "steel", "tilt", rho=P.RHO_STEEL)
    if P.TILT_SHIM_T > 0:
        shims = cyl_x(4.5, P.TILT_SHIM_T, BRG_OUT) - cyl_x(3.05, 5, BRG_OUT - 1)
        R.add("tilt shim DIN988 6x9x0.5", shims, "steel", "tilt", mass_g=0.15)
    w0 = BRG_OUT + P.TILT_SHIM_T
    wave = cyl_x(WAVE["D"] / 2, WAVE["h_work"], w0) - cyl_x(WAVE["d"] / 2, 5, w0 - 1)
    R.add("wave washer 6x12x0.3", wave, "steel", "tilt", mass_g=0.6)
    C = P.CIRCLIP_TILT
    clip = None
    for sx in (-1,):                           # passive only (drive: no room before the 80T)
        c = cyl_x(C["groove_d"] / 2 - 0.25, C["t"], min(sx * (BRG_OUT + 0.05), sx * (BRG_OUT + 0.05 + C["t"]))) - \
            cyl_x(C["r_in"], C["t"] + 2, min(sx * (BRG_OUT - 1), sx * (BRG_OUT + C["t"] + 1)))
        clip = c if clip is None else clip + c
    R.add("circlip DIN472 19x1 passive 626", clip, "steel", "yoke", mass_g=0.9)
    R.add("magnet cap (printed)", magnet_cap(), "print", "tilt", rho=P.RHO_ASA, printed=True)
    R.add("tilt magnet", cyl_x(DB.ENCODER_MAGNET["d"] / 2, DB.ENCODER_MAGNET["h"], -MAG_X0), "steel", "tilt", rho=7.5)
    pcb_in = MAG_X0 + ENC_GAP + CHIP_H
    import boards
    R.add("tilt encoder pcb", boards.placed("encoder", (-(pcb_in + boards.EB["t"]), 0, 0), (0, 1, 0), (1, 0, 0)),
          "pcb", "yoke", mass_g=3)
    R.add("tilt encoder chip", Pos(-(pcb_in - CHIP_H / 2), 0, 0) * Box(CHIP_H, 6.4, 5.0), "pcb", "yoke", mass_g=0.1)
