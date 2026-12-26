"""Exploded view of the whole unit for viz (slide 6) -> out/viz_exploded/<part>.stl + exploded.json
Every part is exported in its ASSEMBLED position (mm, Z = pan axis, mirror faces -Y). Exploded position = assembled + t * offset,
t = 0..1, so the same file makes a still or an opening animation. Edit OFF below; --json rewrites only the offsets.
Run: python export_exploded.py [--json]      Preview: blender -b -P render_exploded.py"""
import os, sys, io, json, contextlib
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "viz_exploded")
# (name start, layer, offset). First match wins.
MIR, YOK, HUB, LID, CAR, TUB, RNG, FEET = (0, -175, 275), 275, 238, 212, 145, 0, -36, -56
OFF = [
    ("mirror glass", "mirror", (0, -235, 275)), ("mirror bezel", "mirror", (0, -290, 275)), ("bezel screws", "mirror", (0, -315, 275)),
    ("mirror pads", "mirror", (0, -235, 275)), ("mirror carrier", "mirror", MIR), ("stub set screws", "mirror", MIR),
    ("stub shaft drive", "tilt drive", (45, 0, YOK)), ("wave washer", "tilt drive", (45, 0, YOK)), ("tilt shim", "tilt drive", (45, 0, YOK)), ("pulley 80T", "tilt drive", (75, 0, YOK)),
    ("belt tilt", "tilt drive", (75, 0, YOK)), ("pulley 16T tilt", "tilt drive", (75, 0, YOK)), ("tilt motor", "yoke", (0, 0, YOK)),
    ("cover drive", "yoke covers", (135, 0, YOK)), ("panel LED strip drive", "yoke covers", (135, 0, YOK)),
    ("stub shaft passive", "tilt encoder", (-45, 0, YOK)), ("magnet cap", "tilt encoder", (-62, 0, YOK)), ("tilt magnet", "tilt encoder", (-62, 0, YOK)),
    ("tilt encoder", "tilt encoder", (-95, 0, YOK)), ("cover passive", "yoke covers", (-135, 0, YOK)), ("panel LED strip passive", "yoke covers", (-135, 0, YOK)),
    ("cover crossbar", "yoke board", (0, 120, YOK)), ("crossbar cap screws", "yoke board", (0, 120, YOK)), ("yoke board", "yoke board", (0, 90, YOK)), ("RP2350 board yoke", "yoke board", (0, 90, YOK)),
    ("flange", "hub", (0, 0, HUB)), ("top collar", "hub", (0, 0, HUB)),
    ("pan shaft", "pan drive", (0, 0, CAR + 8)), ("lid", "lid", (0, 0, LID)),
    ("pan motor", "pan drive", (0, 0, CAR)), ("pan encoder", "pan drive", (0, 0, CAR)), ("encoder cap", "pan drive", (0, 0, CAR)),
    ("base tub", "base", (0, 0, TUB)), ("column floor", "base", (0, 0, TUB)), ("stud M10", "base", (0, 0, TUB)), ("lead clip", "base", (0, 0, TUB)),
    ("etherCON", "sockets", (0, 45, TUB)), ("interlock", "sockets", (0, 45, TUB)), ("ePTFE vent", "sockets", (0, 45, TUB)),
    ("PoE splitter", "power", (-135, 0, 45)),
    ("base board", "base board", (-95, -175, TUB)), ("W5500", "base board", (-95, -175, TUB)), ("RP2350", "base board", (-95, -175, TUB)),
    ("pan StepStick", "base board", (-95, -175, TUB)), ("status LED", "base board", (-95, -175, TUB)),
    ("light ring", "light ring", (0, 0, RNG)), ("LED strip", "light ring", (0, 0, RNG)), ("levelling feet", "feet", (0, 0, FEET)),
]
LABEL = {"mirror": "Mirror", "tilt drive": "Tilt belt drive", "tilt encoder": "Tilt position sensor", "yoke": "Yoke with tilt motor", "yoke covers": "Arm covers",
         "yoke board": "Yoke board", "hub": "Shaft coupling", "lid": "Lid", "pan drive": "Pan drive and bearings", "base": "Base", "sockets": "Network and laser safety sockets",
         "power": "Power over Ethernet", "base board": "Base board", "light ring": "Light ring", "feet": "Feet"}
def off(p):
    for s, l, o in OFF:
        if p.name.startswith(s): return l, o
    if p.group == "yoke" and p.shape.bounding_box().max.Z < -124: return "pan drive", (0, 0, CAR + 8)      # shaft stack and its pulley
    return ("pan drive", (0, 0, CAR)) if p.group == "base" else ("yoke", (0, 0, YOK)) if p.group == "yoke" else ("mirror", MIR)
if __name__ == "__main__":
    from build123d import export_stl
    with contextlib.redirect_stdout(io.StringIO()):
        import assembly as A
    os.makedirs(OUT, exist_ok=True); d = {}
    for p in A.R:
        if p.group == "keepout" or "keepout" in p.name: continue
        fn = "".join(c if c.isalnum() else "_" for c in p.name).strip("_"); l, o = off(p)
        if "--json" not in sys.argv: export_stl(p.shape, os.path.join(OUT, fn + ".stl"), tolerance=0.03, angular_tolerance=0.15)
        d[fn] = dict(name=p.name, kind=p.kind, printed=p.printed, layer=l, offset=o)
    json.dump(dict(_frame=dict(units="mm", pan_axis="Z", tilt_axis="X", mirror_normal="-Y", ground_z=A.P.GROUND_Z, revision="v4, 2026-12-24"), labels=LABEL, parts=d),
              open(os.path.join(OUT, "exploded.json"), "w"), indent=1)
    print(len(d), "parts")
