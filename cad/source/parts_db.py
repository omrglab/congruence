"""Purchased-part data (mm, g). status: 'DS' = read from the maker's drawing/datasheet,
'LISTING' = seller listing / common generic size (verify on arrival), 'STD' = ISO/DIN standard,
'MEAS' = measured sample (replace as parts arrive)."""

NEMA17_48 = dict(  # 17HS8401B dual shaft
    # shafts 22 / 11 = the listing. ASSUMED, measure on arrival: flat_l, ohm, rotor_gcm2, mass, and the NEMA 17 face
    status="LISTING", src="Amazon 17HS8401B listing: front shaft 22, rear 11; 1.8 A 52 N.cm typical",
    body=42.3, length=48.0, boss_d=22.0, boss_h=2.0, shaft_d=5.0, shaft_l=22.0,
    flat_l=15.0, flat_to=4.5, holes="4x M3 x 4.5 deep", hole_pitch=31.0,
    torque_nm=0.52, amps=1.8, ohm=1.8, mh=3.2, rotor_gcm2=68.0, mass=360,
    rear_shaft_l=11.0,
)

NEMA17_40 = dict(  # StepperOnline 17HS16-2004S1 class (tilt). Same face as the 48 mm; verify sheet on order
    status="LISTING", src="omc-stepperonline 17HS16-2004S1 listing (same flange drawing family as 17HS19)",
    body=42.3, length=40.0, boss_d=22.0, boss_h=2.0, shaft_d=5.0, shaft_l=24.0,
    flat_l=15.0, flat_to=4.5, holes="4x M3 x 4.5 deep", hole_pitch=31.0,
    torque_nm=0.45, amps=2.0, ohm=1.1, mh=2.6, rotor_gcm2=54.0, mass=280, rear_shaft_l=0.0,
)

NEMA14_52 = dict(  # StepperOnline 14HS20-1504S (tilt, 2026-12-14): same 0.40 N.m class as the 17HS16 it replaces, 35 mm frame
    status="LISTING", src="omc-stepperonline 14HS20-1504S listing: 40 Ncm, 1.5 A, 2.8 ohm, 3.8 mH, 35x35x52, shaft 5x24 D 15, 350 g",
    body=35.2, length=52.0, boss_d=22.0, boss_h=2.0, shaft_d=5.0, shaft_l=24.0,
    flat_l=15.0, flat_to=4.5, holes="4x M3 x 3.5 deep", hole_pitch=26.0,
    torque_nm=0.40, amps=1.5, ohm=2.8, mh=3.8, rotor_gcm2=20.0, mass=350, rear_shaft_l=0.0,
    # rotor J NOT on the listing: 20 g.cm2 is an estimate for a 52 mm NEMA 14 (35 g.cm2 still gives tilt 172 Hz)
)
TILT_MOTOR = NEMA17_40   # NEMA 14 rejected 2026-12-14: the 40 Ncm 14HS20 is 52 long and hits the pan coupling/collar
                         # (room for <= 41 mm); NEMA 14s that short are <= 18 Ncm -> tilt ~138 Hz (< 150 target)

SLIPRING_6W = dict(  # SenRing SNM022A family (Adafruit 736 / SparkFun 13064 are this ring)
    status="DS", src="SenRing SNM022A-12 datasheet (6-wire = same flange/rotor, shorter body)",
    body_d=22.0, body_l=19.0,          # 6-wire body length from listings (12-wire is 26): LISTING
    flange_d=44.5, flange_t=2.4, holes=3, hole_d=5.2, hole_pcd=35.0,
    rotor_d=7.8, rotor_l=9.0,          # rotor stub protrudes on the FLANGE side
    torque_nm=0.0038, rpm=250, pull_radial_kg=2.0, pull_axial_kg=0.5, ip="IP51",
    leads="AWG28 PTFE, 250 mm", mass=30,
)

BRG_6201 = dict(status="STD", src="ISO 15 / SKF 6201-2RSH", d=12.0, D=32.0, B=10.0,
                d1=18.5, D2=27.4, da_min=16.2, Da_max=27.8, mass=37)
BRG_608 = dict(status="STD", src="ISO 15 / SKF 608-2RSH", d=8.0, D=22.0, B=7.0,
               d1=12.1, D2=19.0, da_min=10.0, Da_max=20.0, mass=12)

GT2_16T_5 = dict(status="LISTING", src="generic aluminium 2GT 16T, bore 5, for 9-10 mm belt",
                 teeth=16, bore=5.0, flange_d=16.0, hub_d=13.0, teeth_w=11.0, hub_l=7.0,
                 setscrew="2x M3 at 90 deg", mass=9)
BRG_626 = dict(status="STD", src="ISO 15 / SKF 626-2RSH", d=6.0, D=19.0, B=6.0,
               d1=9.5, D2=16.5, da_min=8.0, Da_max=17.0, mass=8)   # d1/D2 approx: check the delivered bearing
GT2_80T_6 = dict(status="LISTING", src="generic aluminium 2GT 80T, bore 6, 10 mm width",
                 teeth=80, bore=6.0, flange_d=None, hub_d=25.0, teeth_w=11.0, hub_l=7.0,
                 setscrew="2x M4", mass=32)
GT2_120T_12 = dict(status="LISTING", src="generic 2GT 120T bore 12 (McMaster 2mm-pitch 120T: hub 38.1, OAW 19.1)",
                   teeth=120, bore=12.0, flange_d=None, hub_d=30.0, teeth_w=11.0, hub_l=8.0,
                   setscrew="2x M4", mass=70)

HOLLOW_SHAFT_12 = dict(status="LISTING", src="hollow hardened linear shaft 12 x 6 (Misumi PSFH12 class), g6",
                       d=12.0, bore=6.0)
COLLAR_12 = dict(status="LISTING", src="one-piece clamp collar 12 mm (Ruland MSP-12 class)", d=12.0, D=28.0,
                 B=11.0, screw="M4", mass=30)
SHIM_12 = dict(status="STD", src="DIN 988 shim ring 12x18", d=12.0, D=18.0, t=1.0)
SPACER_12 = dict(status="LISTING", src="aluminium spacer bushing ID12 OD18 (sold in 1 mm steps)", d=12.0, D=18.0, L=16.0)
WASHER_DIN440_M20 = dict(status="STD", src="DIN 440 R M20 (ISO 7094 class) steel, McMaster: 22 x 72 x 5-7",
                         d=22.0, D=72.0, t=6.0, t_range=(5.0, 7.0), mass=170,
                         note="t varies 5-7: measure the batch and set WASHER_T_MEAS")
WASHER_DIN9021_M5 = dict(status="STD", src="DIN 9021 M5", d=5.3, D=15.0, t=1.2)
SCREW_M5_BUTTON = dict(status="STD", src="ISO 7380 M5 button head", head_d=9.5, head_h=2.75)
SHIM_22x32 = dict(status="STD", src="DIN 988 shim ring 22x32x1", d=22.0, D=32.0, t=1.0)   # wave washer seat: spreads the load on the printed lip
WAVE_32 = dict(status="LISTING", src="wave washer 25x31x0.3, 304 stainless", D=31.0, d=25.0, h_free=2.7,
               h_work=1.5)

FLANGE_COUPLING_12 = dict(status="LISTING", src="generic rigid flange coupling 12 mm (vxb / RC type)",
                          bore=12.0, flange_d=32.0, flange_t=5.0, hub_d=20.0, total_h=13.0,
                          holes=4, hole="M4 clearance 4.5", hole_pcd=24.0, setscrew="M4", mass=35)

SLOT_SENSOR = dict(status="DS", src="Vishay TCST2103 / ITR9608 class slot interrupter",
                   body_l=24.5, body_w=6.3, body_h=10.8, slot_w=3.1, slot_depth=7.0, hole_pitch=19.0,
                   # datasheet 81147 drawing: 3.1 flange (full 24.5 length, 6.3 wide) with 2 holes (~3.2) on 19, the
                   # screws run parallel to the slot depth; arms 11.9 long x 6.0 wide; 4 leads 0.45 sq out of the
                   # flange face, 7.6 x 2.54 pitch, 7.8 long
                   flange_t=3.1, arm_l=11.9, arm_w=6.0, lead_pitch=(7.6, 2.54), lead_l=7.8)

STANDOFF_M5 = dict(status="LISTING", src="steel hex standoff M5 female-female, 8 mm A/F",
                   af=8.0, lengths=tuple(range(80, 155, 5)), thread="M5",
                   note="lengths >100 built as F-F + M-F stack (e.g. 110 = 60 FF + 50 MF)")

# MT6835 module (AliExpress SZHJW 3256808989767803). Estimated from the listing photos: MEASURE ON ARRIVAL and edit here,
# both mounts (pan encoder cap, tilt posts) follow. chip_h = worst-case TSSOP-16 height; air = magnet face to chip top
# (datasheet typ 1.0, max 3.0). peg = hole - 0.25 (two diagonal pegs centre the board; magnet off-axis max 0.3).
ENC_BOARD = dict(status="EST", size=22.5, pitch=17.7, hole_d=3.1, t=1.6, chip_h=1.2, air=1.0)
ENCODER_MAGNET = dict(status="LISTING", src="diametric NdFeB disc for MT6835", d=6.0, h=2.5)

# ---------------------------------------------------------------- base (milestone 3)
# Hanging columns: zero machining, every part a catalogue item (M10; a 3/8-16 kit is identical in form)
STUD_M10 = dict(status="STD", src="DIN 976-1 M10 fully threaded stud, 8.8 zinc", d=10.0,
                lengths=list(range(60, 210, 10)), kg_per_m=0.48)
COUPLING_NUT_M10 = dict(status="STD", src="DIN 6334 M10 x 30 coupling nut", af=17.0, l=30.0, mass=28)
NUT_M10 = dict(status="STD", src="ISO 4032 M10", af=17.0, h=8.4)
NUT_M10_THIN = dict(status="STD", src="DIN 439 / ISO 4035 M10 thin nut", af=17.0, h=5.0)
WASHER_9021_M10 = dict(status="STD", src="DIN 9021 M10", d=10.5, D=30.0, t=2.5)
DISC_SPRING_M4 = dict(status="STD", src="DIN 6796 M4 conical spring washer", d=4.3, D=9.0, h=1.3)
COLLAR_12_SPLIT = dict(status="LISTING", src="two-piece clamp collar 12 mm (Ruland SP-12 class): comes off sideways "
                       "over the slip-ring leads", d=12.0, D=28.0, B=11.0)
DISC_SPRING_M10 = dict(status="STD", src="DIN 6796 M10 conical spring washer (keeps preload as plastic creeps)",
                       d=10.5, D=23.0, h=3.2, s=2.5)
SEAL_WASHER_M10 = dict(status="STD", src="bonded seal (Dowty) M10", d=10.2, D=16.0, t=1.5)
EYEBOLT_DIN580_M10 = dict(status="STD", src="DIN 580 M10 C15 eye bolt, WLL 230 kg", ring_id=25.0, ring_od=45.0,
                          ring_d=8.0, collar_d=25.0, h=45.0, thread_l=17.0, mass=110)
LEVEL_FOOT_M8 = dict(status="LISTING", src="M8 swivel levelling foot, 30 mm base, rubber pad", base_d=30.0, base_h=8.0,
                     hex_af=13.0, hex_h=5.0, thread_l=30.0, mass=25)
NUT_M8 = dict(status="STD", src="ISO 4032 M8", af=13.0, h=6.8)
NUT_M8_TALL = dict(status="STD", src="DIN 6330 M8, tall hex nut 1.5d", af=13.0, l=12.0, mass=11)
CSK_M8 = dict(status="STD", src="ISO 10642 / DIN 7991 M8x10 countersunk socket screw", l=10.0, dk=16.0, d=8.0, key=5.0, mass=5)
INSERT_M4 = dict(status="LISTING", src="brass heat-set M4 x 5.7 (Ruthex-type)", hole_d=5.6, l=5.7)
INSERT_M3 = dict(status="LISTING", src="brass heat-set M3 x 5.7", hole_d=4.0, l=5.7)
CORD_3MM = dict(status="STD", src="EPDM/silicone cord 3 mm", d=3.0)
W5500_MODULE = dict(status="LISTING", src="green W5500 module, USR-ES1 type (PUSR drawing, WIZnet WIZ850io drawing, seller photo with sizes 2026-12-24): "
                    "2 rows of 6 pins, 20.32 apart, pin 1 6.4 from the jack-side edge. Largest published sizes used. MEASURE the real one",
                    l=25.5, w=23.4, pcb_t=1.6, jack_w=16.1, jack_l=25.5 + 3.9 - 2.6, jack_h=13.9, jack_over=3.9, strip=2.5, row=20.32, pin1=6.4)
PICO2_GENERIC = dict(status="DS", src="Raspberry Pi Pico 2 footprint (any RP2350 clone: USB-C purple boards etc.): "
                     "51 x 21 x 1.0, 2x20 castellated 2.54, rows 17.78 apart, holes 4x d2.1 on 47 x 11.4",
                     l=51.0, w=21.0, pcb_t=1.0, row=17.78, usb=(8.0, 9.0, 3.2))
SOCKET_H = 8.5   # standard 2.54 female header height
LCD_28_CAP = dict(status="DS", src="Waveshare 2.8inch Capacitive Touch LCD (SKU 27579, $16.99), 2D drawing "
                  "files.waveshare.com/wiki/2.8inch-Capacitive-Touch-LCD/2.8inch-Capacitive-Touch-LCD.pdf + 3D zip. "
                  "ST7789(T3) SPI + CST328 (V1) / CST3530 (V2, label on back) I2C touch; 13-pin GH1.25 cable or 18-pin "
                  "FPC. Demos: Pico MicroPython, Arduino, ESP32 LVGL; ST7789 also in TFT_eSPI / LovyanGFX / Adafruit_ST7789",
                  glass_w=73.06, glass_h=50.54, glass_r=2.0, front_to_pcb=4.3, pcb_w=69.0, pcb_h=49.9, pcb_t=1.7,
                  depth=10.0, hole_dx=60.0, hole_dy=41.0, hole_d=2.7, va_w=58.2, va_h=43.8, va_off=3.0, mass=40,
                  note="landscape; VA centred across, 3.0 mm off-centre along (margins 4.43 / 10.43 / 3.37)")
# PoE Texas GAT-24v25w. Maker: 4.5 x 2 x 1 in, 3 oz (resellers: 120 x 50 x 22 mm). MEASURE ON ARRIVAL and edit here; the
# tub saddles follow. Port positions and plug rooms are estimates (maker's photos): z_* = below the top long edge as mounted,
# x_port = up from the base plate, recess = port face inside the mounting-tab end, room_* = angled plug, port face outwards.
POE_SPLIT_25W = dict(status="LISTING (box) / EST (ports, plugs)", src="PoE Texas GAT-24v25w", l=114.3, w=50.8, h=25.4, mass=85,
                     x_port=12.5, z_in=25.4, z_out=12.5, z_dc=35.0, recess=4.0, room_rj=18.0, room_dc=15.0)
M12_PANEL = dict(status="EST", src="M12 A-coded 4-pin panel receptacle, front mount, PG9 thread, IP67 (male = IN, "
                 "female = OUT), pre-wired 0.5 m tails; sizes typical of the generic parts - check on arrival",
                 hole_d=15.4, flange=(10.0, 2.5), thread=(6.0, 11.0), body=(7.6, 9.0), nut_af=19.0, nut_h=4.0,
                 tail=(5.0, 14.0), mass=12)
ETHERCON_IP65 = dict(status="DS (cutout) / EST (body)", src="Neutrik NE8FDX-P6-W etherCON CAT6A feedthrough, IP65 mated "
                     "and unmated with the cap closed (BDA 442-2): cutout >24, 4x >3.2 on 19 x 24, front mount, csk M3 "
                     "head 5-6, 0.4 Nm max. Flange 26 x 31 x 3, cap, rear body 24 x 32 ESTIMATED - check vs Neutrik STEP",
                     hole_d=24.2, screw_d=3.2, pitch=(19.0, 24.0), flange=(26.0, 31.0, 3.0), cap=(12.0, 8.0),
                     body_r=11.9, body_l=32.0, mass=40)
RJ45_IP67_M25 = dict(status="LISTING", src="IP67 RJ45 bulkhead, M25 thread, round hole 25.5 (+cap)", hole_d=25.5,
                     flange_d=34.0, out_l=22.0, in_d=25.0, in_l=24.0, nut_af=32.0, nut_h=5.0, mass=30)
VENT_M12 = dict(status="LISTING", src="M12x1.5 ePTFE breather plug (screw-in)", hole_d=12.2, cap_d=16.0, cap_h=7.0,
                in_l=8.0)
