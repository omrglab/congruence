"""V4 mirror head on a stage deck, hazed venue, 40 W scan-set laser fan bounced off the mirror.
Blender 5.2, Cycles. Run:
  blender -b --factory-startup -P build_scene.py -- --shot hero --samples 64 --scale 0.33 --out x.png --save x.blend
Meshes come from cad/export_viz.py (assembly position, mm). Everything is in metres, deck top at z = 0.
"""
import bpy, bmesh, json, math, os, sys, argparse
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
MESH = os.path.join(HERE, "mesh")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--shot", default="hero")
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--scale", type=float, default=0.33)
ap.add_argument("--out", default="")
ap.add_argument("--save", default="")
ap.add_argument("--time", type=float, default=0.0)        # seconds, whole frame (1 tile)
ap.add_argument("--exposure", type=float, default=0.0)
args, _unknown = ap.parse_known_args(argv)

meta = json.load(open(os.path.join(MESH, "parts.json")))
GZ = -meta.pop("_frame")["ground_z"] / 1000.0          # model origin height above the deck (0.2849)

# ------------------------------------------------------------------------------------------------ scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
for blk in (bpy.data.materials, bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.curves,
            bpy.data.node_groups, bpy.data.worlds):
    for d in list(blk):
        if d.users == 0 or blk is bpy.data.node_groups or blk is bpy.data.materials:
            try:
                blk.remove(d)
            except Exception:
                pass
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
col_head = bpy.data.collections.new("HEAD"); sc.collection.children.link(col_head)
col_venue = bpy.data.collections.new("VENUE"); sc.collection.children.link(col_venue)
col_fx = bpy.data.collections.new("LASER_HAZE"); sc.collection.children.link(col_fx)


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    col_head.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


ROOT = empty("HEAD_root", loc=(0, 0, GZ))
PAN = empty("PAN", ROOT)
TILT = empty("TILT", PAN)


# ------------------------------------------------------------------------------------------------ nodes
def nt_new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    for n in list(t.nodes):
        t.nodes.remove(n)
    return m, t, t.nodes, t.links


def node(nodes, kind, **kw):
    n = nodes.new(kind)
    for k, v in kw.items():
        if k.startswith("i_"):
            n.inputs[k[2:].replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n


def math_(nodes, links, op, a, b=None, clamp=False):
    n = nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            links.new(v, n.inputs[i])
    return n.outputs[0]


def vmath(nodes, links, op, a, b=None):
    n = nodes.new("ShaderNodeVectorMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list, Vector)):
            n.inputs[i].default_value = v
        else:
            links.new(v, n.inputs[i])
    return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]


def principled(nodes, **kw):
    p = nodes.new("ShaderNodeBsdfPrincipled")
    for k, v in kw.items():
        p.inputs[k.replace("_", " ")].default_value = v
    return p


def out_surface(nodes, links, shader):
    o = nodes.new("ShaderNodeOutputMaterial")
    links.new(shader, o.inputs["Surface"])
    return o


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


# ---- printed ASA / PETG with the print orientation baked in: layer lines on walls, top skin lines on the
# last layer, textured-PEI finish on the bed face. Object space = model space in metres.
def printed_material(name, color, up, bed, rough=0.55, layer=0.00020, petg=False):
    m, t, N, L = nt_new(name)
    up = Vector(up).normalized()
    a = up.orthogonal().normalized(); b = up.cross(a)
    d45 = (a + b).normalized()
    tc = node(N, "ShaderNodeTexCoord")
    geo = node(N, "ShaderNodeNewGeometry")
    nrm = node(N, "ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
    L.new(geo.outputs["Normal"], nrm.inputs[0])
    ndu = vmath(N, L, "DOT_PRODUCT", nrm.outputs[0], tuple(up))
    hgt = math_(N, L, "SUBTRACT", vmath(N, L, "DOT_PRODUCT", tc.outputs["Object"], tuple(up)), bed)
    # layer bead: sqrt(1 - (2 frac - 1)^2), period = layer height
    f = math_(N, L, "FRACT", math_(N, L, "DIVIDE", hgt, layer))
    q = math_(N, L, "SUBTRACT", math_(N, L, "MULTIPLY", f, 2.0), 1.0)
    bead = math_(N, L, "SQRT", math_(N, L, "SUBTRACT", 1.0, math_(N, L, "MULTIPLY", q, q)), clamp=False)
    side = math_(N, L, "SUBTRACT", 1.0, math_(N, L, "POWER", math_(N, L, "ABSOLUTE", ndu), 6.0), clamp=True)
    # top skin: 0.42 mm lines at 45 deg
    g = math_(N, L, "FRACT", math_(N, L, "DIVIDE", vmath(N, L, "DOT_PRODUCT", tc.outputs["Object"], tuple(d45)), 0.00042))
    q2 = math_(N, L, "SUBTRACT", math_(N, L, "MULTIPLY", g, 2.0), 1.0)
    bead2 = math_(N, L, "SQRT", math_(N, L, "SUBTRACT", 1.0, math_(N, L, "MULTIPLY", q2, q2)))
    top = math_(N, L, "GREATER_THAN", ndu, 0.985)
    # bed face (normal = -up, within 0.3 mm of the bed): textured PEI grain
    bedm = math_(N, L, "MULTIPLY", math_(N, L, "LESS_THAN", ndu, -0.985), math_(N, L, "LESS_THAN", hgt, 0.0003))
    vor = node(N, "ShaderNodeTexVoronoi", i_Scale=5200.0)
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    pei = math_(N, L, "MULTIPLY", vor.outputs["Distance"], bedm)
    # layer-to-layer extrusion wobble (restrained): low-frequency noise along the layer index
    nz = node(N, "ShaderNodeTexNoise", i_Scale=9.0, i_Detail=2.0)
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    hsum = math_(N, L, "ADD",
                 math_(N, L, "ADD", math_(N, L, "MULTIPLY", math_(N, L, "MULTIPLY", bead, side), 0.6),
                       math_(N, L, "MULTIPLY", math_(N, L, "MULTIPLY", bead2, top), 0.25)),
                 math_(N, L, "MULTIPLY", pei, 0.5))
    bump = node(N, "ShaderNodeBump", i_Strength=0.55 if not petg else 0.35, i_Distance=0.00003)
    L.new(hsum, bump.inputs["Height"])
    rmix = math_(N, L, "ADD", rough, math_(N, L, "MULTIPLY", math_(N, L, "SUBTRACT", nz.outputs["Fac"], 0.5), 0.12))
    rmix = math_(N, L, "ADD", rmix, math_(N, L, "MULTIPLY", bedm, 0.18))        # PEI face is more matte
    if petg:
        # 100 % infill translucent PETG: the bead interfaces scatter strongly, so each face is modelled as a
        # diffuse transmitter (Translucent) with a thin specular skin, a little straight-through transmission
        # (LED hot spots show faintly, as on real prints) and slight absorption.
        # milky (less transparent) PETG, user 2026-12-15: no straight-through part, a third of the light is
        # back-scattered (diffuse reflect) so the face reads as an opal diffuser rather than clear plastic
        tr = node(N, "ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = color
        L.new(bump.outputs["Normal"], tr.inputs["Normal"])
        df = node(N, "ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0.82, 0.82, 0.84, 1)
        L.new(bump.outputs["Normal"], df.inputs["Normal"])
        mx = node(N, "ShaderNodeMixShader", i_Fac=0.35)
        L.new(tr.outputs[0], mx.inputs[1]); L.new(df.outputs[0], mx.inputs[2])
        gl = principled(N, Base_Color=(0, 0, 0, 1), Roughness=0.3, IOR=1.57, Specular_IOR_Level=0.5)
        L.new(bump.outputs["Normal"], gl.inputs["Normal"])
        a1 = node(N, "ShaderNodeAddShader"); L.new(gl.outputs[0], a1.inputs[0]); L.new(mx.outputs[0], a1.inputs[1])
        # shadow rays pass at the face's diffuse transmittance (0.65 x colour), so surfaces outside can light-sample
        # the LEDs through the diffuser; otherwise the floor pool is lit only by random bounces and the denoiser
        # leaves blotches. Camera and bounce rays still see the milky Translucent/Diffuse face.
        tp = node(N, "ShaderNodeBsdfTransparent")
        tp.inputs["Color"].default_value = tuple(0.65 * c for c in color[:3]) + (1,)
        lp = N.new("ShaderNodeLightPath")
        ms = node(N, "ShaderNodeMixShader")
        L.new(lp.outputs["Is Shadow Ray"], ms.inputs[0]); L.new(a1.outputs[0], ms.inputs[1]); L.new(tp.outputs[0], ms.inputs[2])
        out_surface(N, L, ms.outputs[0])
        return m
    p = principled(N, Base_Color=color, IOR=1.53, Specular_IOR_Level=0.45)
    L.new(rmix, p.inputs["Roughness"])
    L.new(bump.outputs["Normal"], p.inputs["Normal"])
    out_surface(N, L, p.outputs[0])
    return m


def simple(name, color, rough, metal=0.0, aniso=0.0, coat=0.0, spec=0.5):
    m, t, N, L = nt_new(name)
    p = principled(N, Base_Color=color, Roughness=rough, Metallic=metal, Anisotropic=aniso, Coat_Weight=coat,
                   Specular_IOR_Level=spec)
    # faint machining / handling variation so metal is never perfectly uniform
    nz = node(N, "ShaderNodeTexNoise", i_Scale=180.0, i_Detail=4.0)
    tc = node(N, "ShaderNodeTexCoord"); L.new(tc.outputs["Object"], nz.inputs["Vector"])
    r = math_(N, L, "ADD", rough, math_(N, L, "MULTIPLY", math_(N, L, "SUBTRACT", nz.outputs["Fac"], 0.5), rough * 0.3))
    L.new(r, p.inputs["Roughness"])
    out_surface(N, L, p.outputs[0])
    return m


MAT = dict(
    a2=simple("A2 stainless", (0.58, 0.57, 0.55, 1), 0.26, 1.0, aniso=0.2),
    ground=simple("ground steel shaft", (0.60, 0.60, 0.60, 1), 0.12, 1.0, aniso=0.5),
    blackox=simple("black oxide steel", (0.035, 0.034, 0.033, 1), 0.38, 1.0),
    zinc=simple("zinc plated steel", (0.66, 0.67, 0.68, 1), 0.33, 1.0),
    alu=simple("aluminium machined", (0.80, 0.80, 0.80, 1), 0.22, 1.0, aniso=0.4),
    rubber=simple("black rubber", (0.018, 0.018, 0.018, 1), 0.82, spec=0.3),
    epdm=simple("EPDM cord", (0.02, 0.02, 0.02, 1), 0.7, spec=0.35),
    foam=simple("EPDM foam", (0.015, 0.015, 0.015, 1), 0.95, spec=0.2),
    pa66=simple("black PA66", (0.025, 0.025, 0.025, 1), 0.5),
    nickel=simple("nickel plated brass", (0.62, 0.60, 0.56, 1), 0.18, 1.0),
    fpc=simple("white FPC + silicone", (0.75, 0.75, 0.72, 1), 0.12, coat=1.0),
)
# first-surface mirror (bare Al coating) with sparse dust; the float-glass body has a green edge
m, t, N, L = nt_new("first-surface mirror")
p = principled(N, Base_Color=(0.913, 0.921, 0.925, 1), Metallic=1.0, Roughness=0.01)
vor = node(N, "ShaderNodeTexVoronoi", i_Scale=900.0, feature="F1")
tc = node(N, "ShaderNodeTexCoord"); L.new(tc.outputs["Object"], vor.inputs["Vector"])
dust = math_(N, L, "LESS_THAN", vor.outputs["Distance"], 0.035)
L.new(math_(N, L, "ADD", 0.01, math_(N, L, "MULTIPLY", dust, 0.5)), p.inputs["Roughness"])
out_surface(N, L, p.outputs[0]); MAT["mirror"] = m
m, t, N, L = nt_new("float glass")
p = principled(N, Base_Color=(0.80, 0.93, 0.86, 1), Roughness=0.0, IOR=1.52, Transmission_Weight=1.0)
out_surface(N, L, p.outputs[0]); MAT["glass"] = m

COL = dict(shell=srgb("#1b1b1c"), accent=srgb("#4b4d50"), printdark=srgb("#2a2a2b"), print=srgb("#d9d6cf"))

# ------------------------------------------------------------------------------------------------ import
KIND_MAT = {"steel": "a2", "metal": "alu", "tape": "foam"}
SPECIAL = {
    "stub_shaft_drive": "ground", "stub_shaft_passive": "ground", "pan_shaft_12x6_hollow": "ground",
    "top_collar__two_piece": "blackox", "flange_coupling": "alu", "levelling_feet_M8": "zinc",
    "column_floor_nuts": "zinc", "IP67_RJ45_M25": "pa66", "ePTFE_vent_M12": "pa66", "yoke_cords_2mm": "epdm",
    "lid_cord_3mm": "epdm", "light_ring_foam_seal": "foam", "LED_strip_WS2812B_10mm_72_m": "fpc",
}
objs = {}
for fn, md in meta.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(MESH, fn + ".stl"), global_scale=0.001, forward_axis="Y", up_axis="Z")
    o = bpy.context.selected_objects[0]
    o.name = md["name"]
    for c in o.users_collection:
        c.objects.unlink(o)
    col_head.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-7)
    bm.to_mesh(o.data); bm.free()
    for f in o.data.polygons:
        f.use_smooth = True
    try:
        o.data.set_sharp_from_angle(angle=math.radians(32))
    except Exception:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    o.parent = {"base": ROOT, "yoke": PAN, "tilt": TILT}[md["group"]]
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.location = (0, 0, 0)
    # material
    if md["printed"]:
        up = md["print_up"] or (0, 0, 1)
        vs = [v.co for v in o.data.vertices]
        bed = min(Vector(up).dot(v) for v in vs)
        if "PETG" in md["name"]:
            mat = printed_material("PETG " + fn, (0.86, 0.86, 0.88, 1), up, bed, petg=True)
        else:
            mat = printed_material("ASA " + fn, COL.get(md["kind"], COL["shell"]), up, bed)
    elif fn == "mirror_glass":
        mat = None
        o.data.materials.append(MAT["glass"]); o.data.materials.append(MAT["mirror"])
        for f in o.data.polygons:
            if f.normal.y < -0.99 and f.center.y < 0.0003:
                f.material_index = 1
    else:
        mat = MAT[SPECIAL.get(fn, KIND_MAT.get(md["kind"], "pa66"))]
    if mat is not None:
        o.data.materials.append(mat)
    objs[fn] = o

# levelling feet: 30 mm base pads are black nylon/rubber, the rest zinc
o = objs["levelling_feet_M8"]
bm = bmesh.new(); bm.from_mesh(o.data)
o.data.materials.append(MAT["rubber"])
for f in bm.faces:
    if f.calc_center_median().z < -0.2805:
        f.material_index = 1
bm.to_mesh(o.data); bm.free()

# ------------------------------------------------------------------------------------------------ LEDs
led = json.load(open(os.path.join(MESH, "leds.json")))
LED_COL = (0.55, 0.12, 1.0)          # WS2812B R 140 G 30 B 255: purple, the show palette
m, t, N, L = nt_new("WS2812B die (emitting)")
e = node(N, "ShaderNodeEmission", i_Strength=1100.0); e.inputs["Color"].default_value = LED_COL + (1,)
out_surface(N, L, e.outputs[0]); MAT["led_emit"] = m
MAT["led_body"] = simple("5050 housing", (0.85, 0.85, 0.82, 1), 0.35)
bm = bmesh.new()
for (x, y, z, nx, ny) in led["leds"]:
    n = Vector((nx, ny, 0)); tang = Vector((-ny, nx, 0))
    c = Vector((x, y, z)) * 0.001 + n * 0.00090     # onto the strip's outer face (CAD strip = 2.8 coated envelope)
    r = bmesh.ops.create_cube(bm, size=1.0)
    M = Matrix((tang * 0.005, Vector((0, 0, 0.005)), n * 0.0016)).transposed()
    for v in r["verts"]:
        v.co = c - n * 0.0008 + M @ v.co
    # emitting window: a 3.2 mm square just proud of the package face
    r2 = bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    M2 = Matrix((tang * 0.0032, Vector((0, 0, 0.0032)), n)).transposed()
    for v in r2["verts"]:
        v.co = c + n * 0.00005 + M2 @ v.co
        v.select = True
    for f in bm.faces:
        if all(v in r2["verts"] for v in f.verts):
            f.material_index = 1
me = bpy.data.meshes.new("LED pixels"); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new("LED pixels WS2812B", me); col_head.objects.link(o)
o.parent = ROOT; o.location = (0, 0, 0)
me.materials.append(MAT["led_body"]); me.materials.append(MAT["led_emit"])
# status LED (front wall), dim cyan = "online"
# status LED: off - a dark diffused 5 mm lens
m = simple("status LED lens (off)", (0.04, 0.045, 0.045, 1), 0.3)
objs["status_LED_5mm_RGB"].data.materials.clear(); objs["status_LED_5mm_RGB"].data.materials.append(m)

