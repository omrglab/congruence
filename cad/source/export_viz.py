"""Export the parts you can see from outside, in assembly position (mm, Z = pan axis), for the Blender scene
-> out/viz_mesh/<name>.stl + parts.json (kind, printed, print-up axis from print_audit.ORIENT)."""
import os, io, json, contextlib
from build123d import export_stl
with contextlib.redirect_stdout(io.StringIO()):
    import assembly as A
from print_audit import ORIENT
VISIBLE = ["mirror glass", "mirror carrier", "mirror bezel (printed)", "bezel screws ISO10642 M3x12 + inserts",
           "stub set screws + inserts", "stub shaft drive", "stub shaft passive", "yoke body (printed)",
           "cover drive arm", "cover passive arm", "cover crossbar", "flange cup (printed)", "flange coupling",
           "flange screws 4xM4 + DIN6796 + inserts", "top collar (two-piece)", "pan shaft 12x6 hollow",
           "base tub", "lid", "lid rain ring (printed)", "light ring (PETG translucent)",
           "LED strip WS2812B 10mm 72/m", "light ring foam seal", "levelling feet M8", "column floor nuts",
           "status LED 5mm RGB", "etherCON IP65 NE8FDX-P6-W", "interlock M12 IN + OUT", "ePTFE vent M12", "arm panel screws 12x DIN7984 M3x6 + inserts",
           "crossbar cap screws 4x DIN7984 M3x6 + inserts", "lid screws 4x DIN7984 M4x16 + nylon washer + inserts", "tilt stop plugs 4x ISO4026 M3x6",
           "light ring screws 8x DIN7984 M3x6 + inserts", "yoke cords 2mm", "lid cord 3mm",
           # lit arm windows (BRIEF 8m/8o) and the drive parts seen through them
           "cover drive arm window (clear PETG)", "cover passive arm window (clear PETG)",
           "panel LED strip drive 3535 7mm", "panel LED strip passive 3535 7mm",
           "pulley 80T", "belt tilt 264", "pulley 16T tilt", "tilt motor", "626 drive", "626 passive",
           "tilt encoder pcb", "tilt encoder chip", "magnet cap (printed)", "tilt magnet"]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "viz_mesh")   # viz session copies from here into viz/mesh/
os.makedirs(OUT, exist_ok=True)
meta = {}
for p in A.R:
    if p.name not in VISIBLE:
        continue
    fn = "".join(c if c.isalnum() else "_" for c in p.name).strip("_")
    export_stl(p.shape, os.path.join(OUT, fn + ".stl"), tolerance=0.02, angular_tolerance=0.08)
    meta[fn] = dict(name=p.name, kind=p.kind, printed=p.printed, group=p.group,
                    print_up=list(ORIENT[p.name][0]) if p.name in ORIENT else None)
    print("ok", fn)
missing = set(VISIBLE) - {m["name"] for m in meta.values()}
print("missing", missing)
meta["_frame"] = dict(ground_z=A.P.GROUND_Z, units="mm", tilt_axis="X", pan_axis="Z", mirror_normal="-Y")
json.dump(meta, open(os.path.join(OUT, "parts.json"), "w"), indent=1)

# WS2812B package centres on the strip (72/m), emitting outward, for the LED-pixel emitters in the scene
import math
import base_module as B
LED_PER_M = 72                              # user 2026-12-15 (was 60)
a = (B.W - 2 * B.LR_D) / 2 + 2.0          # emitter face 2.0 out from the recess face (inside the coating)
r = B.R_CORNER - B.LR_D + 2.0
cx, cy = 0.0, B.CY
z = A.P.BASE_BOT_Z + B.STRIP_Z0 + B.STRIP_W / 2
s_ = a - r
segs = []                                   # (length, f(t)->(x, y, nx, ny)) walking CCW from the front face
segs.append((2 * s_, lambda t: (-s_ + 2 * s_ * t, -a, 0, -1)))
def arc(c0, c1, a0):
    return (math.pi / 2 * r, lambda t: (c0 + r * math.cos(a0 + t * math.pi / 2), c1 + r * math.sin(a0 + t * math.pi / 2),
                                         math.cos(a0 + t * math.pi / 2), math.sin(a0 + t * math.pi / 2)))
segs.append(arc(s_, -s_, -math.pi / 2)); segs.append((2 * s_, lambda t: (a, -s_ + 2 * s_ * t, 1, 0)))
segs.append(arc(s_, s_, 0)); segs.append((2 * s_, lambda t: (s_ - 2 * s_ * t, a, 0, 1)))
segs.append(arc(-s_, s_, math.pi / 2)); segs.append((2 * s_, lambda t: (-a, s_ - 2 * s_ * t, -1, 0)))
segs.append(arc(-s_, -s_, math.pi))
total = sum(l for l, _ in segs)
def at(u):
    u %= total
    for l, f in segs:
        if u <= l:
            return f(u / l)
        u -= l
x0 = B.LR_WIRE_XZ[0] + B.LR_WIRE_GAP / 2   # strip starts right of the wire hole, ends left of it
u0 = x0 + s_
L = total - B.LR_WIRE_GAP
pitch = 1000 / LED_PER_M
leds = []
k = 0
while (k + 0.5) * pitch < L:
    x, y, nx, ny = at(u0 + (k + 0.5) * pitch)
    leds.append([round(x, 3), round(y + cy, 3), round(z, 3), nx, ny])
    k += 1
json.dump(dict(leds=leds, per_m=LED_PER_M, pkg=[5.0, 5.0, 1.6]), open(os.path.join(OUT, "leds.json"), "w"))
print("leds", len(leds), "perimeter", round(total, 1))

# Arm panel strips: 3535 pixels on the window's strip wall, emitter faces 0.5 outside the window edge (hidden
# behind the border), facing the window centre. Gap of 12 at the bottom middle for the pigtail.
import yoke_module as Y
from build123d import offset, Kind
PANEL_PER_M = 60                            # the strip in the unit-1 cart (Mi Light 3535 5 mm FPC, 60/m)
panel = {}
for sgn, side in ((1, "drive"), (-1, "passive")):
    f = Y.window_face(sgn)
    w = offset(f, Y.STRIP_G[0], kind=Kind.ARC).faces()[0].outer_wire()
    tot = w.length
    cb = f.bounding_box().center()
    zb = min(w.position_at(i / 2000).Z for i in range(2000))
    # start: bottom edge at y = +6 (walking +y along the bottom)
    us = [i / 4000 for i in range(4000)]
    u0 = min((u for u in us if abs(w.position_at(u).Z - zb) < 1e-3 and w.position_at(u).Y >= 6.0),
             key=lambda u: w.position_at(u).Y)
    dv = Y._DIR[sgn]
    dmid = -Y.DIFF_T + 0.05 + Y.STRIP_W / 2   # strip width centre, depth into the body
    L, pitch, pts, k = tot - 12.0, 1000 / PANEL_PER_M, [], 0
    while (k + 0.5) * pitch < L:
        u = (u0 + (k + 0.5) * pitch / tot) % 1.0
        q, t = w.position_at(u), w.tangent_at(u)
        n = (0.0, -t.Z, t.Y)
        if n[1] * (cb.Y - q.Y) + n[2] * (cb.Z - q.Z) < 0:
            n = (0.0, t.Z, -t.Y)
        pts.append([round(q.X + dv[0] * dmid, 3), round(q.Y, 3), round(q.Z, 3), 0.0, round(n[1], 4), round(n[2], 4)])
        k += 1
    panel[side] = pts
json.dump(dict(per_m=PANEL_PER_M, pkg=[3.5, 3.5, 1.6], group="yoke",
               note="[x, y, z, nx, ny, nz]: emitter face centre, unit normal toward the window centre; yoke frame at tilt 0",
               **panel), open(os.path.join(OUT, "panel_leds.json"), "w"))
print("panel leds", {k: len(v) for k, v in panel.items()})
