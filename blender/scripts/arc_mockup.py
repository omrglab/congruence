"""Quick concept mockup: lit arm-tip arc (shut-line light) + matching base ring. Not CAD-accurate.
blender -b v4_array_006.blend -P arc_mockup.py -- OUT.jpg [samples]"""
import bpy, bmesh, math, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, SAMPLES = argv[0], int(argv[1]) if len(argv) > 1 else 128

sc = bpy.data.scenes.new("arc mockup")
col = sc.collection
CYAN, ORANGE = (0.0, 0.85, 1.0), (1.0, 0.22, 0.0)


def inst(name, coll, loc, rot):
    e = bpy.data.objects.new(name, None)
    e.instance_type = 'COLLECTION'
    e.instance_collection = bpy.data.collections[coll]
    e.location, e.rotation_euler = loc, rot
    col.objects.link(e)
    return e


def emat(name, rgb, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    d = nt.nodes.new("ShaderNodeBsdfPrincipled")
    add = nt.nodes.new("ShaderNodeAddShader")
    d.inputs["Base Color"].default_value = (0.30, 0.31, 0.32, 1)      # translucent PETG band, off-state milky
    d.inputs["Roughness"].default_value = 0.35
    e.inputs[0].default_value = (*rgb, 1)
    e.inputs[1].default_value = strength
    nt.links.new(d.outputs[0], add.inputs[0])
    nt.links.new(e.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs[0])
    return m


# arm-tip outline on the outer face: side half-round r 32 about z = 6, clipped flat by the crest at z 35
R_TIP, ZC, Z_FLAT = 0.032, 0.006, 0.035


def tip_pt(phi, d):
    """phi from the front (-Y) over the top to the back; d = inset from the panel edge."""
    r = R_TIP - d
    y, z = -r * math.cos(phi), ZC + r * math.sin(phi)
    return y, min(z, Z_FLAT - d)


def arc(name, x, p0, p1, mat, loc=(0, 0, 0), rot=(0, 0, 0), d0=0.0022, d1=0.0040, n=60):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = []
    for i in range(n + 1):
        p = p0 + (p1 - p0) * i / n
        (ya, za), (yb, zb) = tip_pt(p, d0), tip_pt(p, d1)
        vs.append((bm.verts.new((x, ya, za)), bm.verts.new((x, yb, zb))))
    for i in range(n):
        (a0, a1), (b0, b1) = vs[i], vs[i + 1]
        bm.faces.new((a0, b0, b1, a1) if x > 0 else (a0, a1, b1, b0))
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    col.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    return o


def base_glow(name, rgb, strength, loc, rot):
    src = bpy.data.objects["LED strip WS2812B 10mm 72/m"]
    o = bpy.data.objects.new(name, src.data.copy())
    o.matrix_world = src.matrix_world
    o.data.materials.clear()
    o.data.materials.append(emat(name + " mat", rgb, strength))
    e = bpy.data.objects.new(name + " parent", None)
    e.location, e.rotation_euler = loc, rot
    col.objects.link(e)
    col.objects.link(o)
    o.parent = e


XO = 0.08655
PI = math.pi
# unit A: mirror tilted up 35 deg; needle on the arc at the mirror normal, short fading trail (moving up)
tiltA = math.radians(-60)
A = (0.0, 0.0, 0.0)
inst("A base", "UNIT_BASE", A, (0, 0, 0))
inst("A pan", "UNIT_PAN", A, (0, 0, 0))
inst("A tilt", "UNIT_TILT", A, (tiltA, 0, 0))
needle = -tiltA
for sx in (1, -1):
    arc(f"A arc {sx}", sx * XO, 0.0, PI, emat("A dim", CYAN, 0.12))
    for j, s in enumerate((18, 7, 3, 1.2)):
        c = needle - j * math.radians(9)
        arc(f"A needle {sx}{j}", sx * (XO + 0.00005), c - math.radians(4.0), c + math.radians(4.0),
            emat(f"A n{j}", CYAN, s), n=6)
base_glow("A base glow", CYAN, 10, A, (0, 0, 0))

# unit B behind: whole arc lit orange with two brighter chase heads
yaw = math.radians(-25)
B = (-0.30, 0.42, 0.0)
inst("B base", "UNIT_BASE", B, (0, 0, yaw))
inst("B pan", "UNIT_PAN", B, (0, 0, yaw))
inst("B tilt", "UNIT_TILT", B, (math.radians(10), 0, yaw))
arc("B arc", XO, 0.0, PI, emat("B arc", ORANGE, 10), loc=B, rot=(0, 0, yaw))
for c in (0.6, 2.3):
    arc(f"B head {c}", XO + 0.00005, c - 0.06, c + 0.06, emat(f"B h{c}", ORANGE, 45), loc=B, rot=(0, 0, yaw), n=6)
base_glow("B base glow", ORANGE, 10, B, (0, 0, yaw))

# floor, lights, camera, world
me = bpy.data.meshes.new("floor")
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3.0)
bm.to_mesh(me)
bm.free()
fl = bpy.data.objects.new("floor", me)
fl.location.z = -0.285
col.objects.link(fl)
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.03, 0.03, 0.03, 1)
b.inputs["Roughness"].default_value = 0.85
fl.data.materials.append(fm)


def area(name, loc, size, power, aim=(0, 0, -0.08)):
    L = bpy.data.lights.new(name, 'AREA')
    L.size, L.energy = size, power
    o = bpy.data.objects.new(name, L)
    o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(o)


area("key", (0.9, -1.0, 0.9), 1.2, 40)
area("rim", (-0.6, 1.0, 0.6), 0.8, 25)
cam = bpy.data.cameras.new("mock cam")
cam.lens = 50
cam.dof.use_dof = True
cam.dof.aperture_fstop = 2.8
co = bpy.data.objects.new("mock cam", cam)
col.objects.link(co)
co.location = (0.60, -0.40, 0.12)
tgt = Vector((-0.04, 0.06, -0.06))
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.focus_distance = (Vector((0.087, 0, 0)) - co.location).length
sc.camera = co
w = bpy.data.worlds.new("mock world")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.010, 0.010, 0.012, 1)
sc.world = w

sc.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
for dt in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = dt
        pr.get_devices()
        if any(d.type == dt for d in pr.devices):
            for d in pr.devices:
                d.use = d.type == dt
            break
    except Exception:
        pass
sc.cycles.device = "GPU"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 1200, 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.exposure = 0.3
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 92
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True, scene=sc.name)
print("WROTE", OUT)
