"""Two-colour lit arm panels on the unit (new CAD meshes for the yoke + panels + drive internals).
blender -b v4_array_006.blend -P panel_render.py -- MESH_DIR OUT.jpg [samples]"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
MESH, OUT = argv[0], argv[1]
SAMPLES = int(argv[2]) if len(argv) > 2 else 256
CYAN, ORANGE = (0.0, 0.85, 1.0), (1.0, 0.22, 0.0)

sc = bpy.data.scenes.new("panel render")
col = sc.collection


def mat(name):
    return bpy.data.materials.get(name)


def new_mat(name, base, rough, metal=0.0, trans=0.0, emit=None, estr=0.0, ior=1.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["IOR"].default_value = ior
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    return m


BLACK_PETG = new_mat("black PETG panel", (0.018, 0.018, 0.019), 0.42)
CLEAR_PETG = new_mat("clear PETG window (printed)", (0.92, 0.95, 0.97), 0.28, trans=1.0, ior=1.57)
ALU = mat("aluminium machined") or new_mat("alu", (0.8, 0.8, 0.82), 0.3, metal=1.0)
BELT = new_mat("belt rubber", (0.02, 0.02, 0.02), 0.7)
MOTOR = new_mat("motor black", (0.03, 0.03, 0.035), 0.5, metal=0.3)
PCB = new_mat("pcb green", (0.02, 0.18, 0.08), 0.4)
STEEL = mat("ground steel shaft") or new_mat("steel", (0.6, 0.6, 0.62), 0.25, metal=1.0)
YOKE = mat("ASA yoke_body__printed")
CORD = mat("EPDM cord") or BELT


def strip_mat(name, rgb, strength):
    return new_mat(name, (0.9, 0.9, 0.9), 0.5, emit=rgb, estr=strength)


def imp(fn, material, coll):
    bpy.ops.wm.stl_import(filepath=os.path.join(MESH, fn + ".stl"), global_scale=0.001)
    o = bpy.context.selected_objects[0]
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    o.data.transform(o.matrix_world)          # bake the mm -> m import scale into the mesh
    o.matrix_world = Matrix.Identity(4)
    o.data.materials.clear()
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


# common pan group: old template parts except the ones the new CAD replaces, + new meshes
common = bpy.data.collections.new("PAN_NEW")
bpy.data.collections["UNIT_PAN"].hide_render = False
REPLACED = {"cover drive arm", "cover passive arm", "cover crossbar", "yoke body (printed)", "yoke cords 2mm"}
for o in bpy.data.collections["UNIT_PAN"].all_objects:
    if o.name not in REPLACED:
        common.objects.link(o)
for fn, m in [("yoke_body__printed", YOKE), ("cover_drive_arm", BLACK_PETG), ("cover_passive_arm", BLACK_PETG),
              ("cover_drive_arm_window__clear_PETG", CLEAR_PETG), ("cover_passive_arm_window__clear_PETG", CLEAR_PETG),
              ("cover_crossbar", YOKE), ("yoke_cords_2mm", CORD), ("pulley_80T", ALU), ("belt_tilt_264", BELT),
              ("pulley_16T_tilt", ALU), ("tilt_motor", MOTOR), ("608_drive", STEEL), ("608_passive", STEEL),
              ("tilt_encoder_pcb", PCB), ("tilt_encoder_chip", MOTOR), ("magnet_cap__printed", YOKE),
              ("tilt_magnet", STEEL)]:
    imp(fn, m, common)

# a scene-local holding collection (not rendered) for the imported strips, which get per-unit copies
hold = bpy.data.collections.new("strip src")
src = {}
for fn in ("panel_LED_strip_drive_3535_7mm", "panel_LED_strip_passive_3535_7mm"):
    src[fn] = imp(fn, BELT, hold)


def inst(name, coll, loc, rot):
    e = bpy.data.objects.new(name, None)
    e.instance_type = 'COLLECTION'
    e.instance_collection = coll
    e.location, e.rotation_euler = loc, rot
    col.objects.link(e)
    return e


def unit(tag, loc, yaw, tilt, rgb, strength):
    inst(tag + " base", bpy.data.collections["UNIT_BASE"], loc, (0, 0, yaw))
    inst(tag + " pan", common, loc, (0, 0, yaw))
    inst(tag + " tilt", bpy.data.collections["UNIT_TILT"], loc, (tilt, 0, yaw))
    par = bpy.data.objects.new(tag + " strips", None)
    par.location, par.rotation_euler = loc, (0, 0, yaw)
    col.objects.link(par)
    sm = strip_mat(tag + " strip", rgb, strength)
    for o in src.values():
        c = bpy.data.objects.new(tag + " " + o.name, o.data.copy())
        c.data.materials.clear()
        c.data.materials.append(sm)
        col.objects.link(c)
        c.parent = par
    g = bpy.data.objects["LED strip WS2812B 10mm 72/m"]
    b = bpy.data.objects.new(tag + " base glow", g.data.copy())
    b.data.materials.clear()
    b.data.materials.append(strip_mat(tag + " base glow", rgb, 8))
    b.data.transform(g.matrix_world)
    col.objects.link(b)
    b.parent = par


unit("A", (0.0, 0.0, 0.0), 0.0, math.radians(-20), CYAN, 30)
B_LOC, B_YAW = Vector((-0.20, 0.30, 0.0)), math.radians(155)     # panned 180 deg: passive side to camera
unit("B", B_LOC, B_YAW, math.radians(10), ORANGE, 30)

# studio: floor, soft key + rim, camera
me = bpy.data.meshes.new("floor")
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3.0)
bm.to_mesh(me)
bm.free()
fl = bpy.data.objects.new("floor", me)
fl.location.z = -0.285
fl.data.materials.append(new_mat("floor", (0.03, 0.03, 0.03), 0.85))
col.objects.link(fl)


def area(name, loc, size, power, aim=(0, 0, -0.08)):
    L = bpy.data.lights.new(name, 'AREA')
    L.size, L.energy = size, power
    o = bpy.data.objects.new(name, L)
    o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(o)


area("key", (0.9, -1.0, 0.9), 1.2, 22)
area("rim", (-0.6, 1.0, 0.6), 0.8, 18)
cam = bpy.data.cameras.new("cam")
cam.lens = 55
cam.dof.use_dof = True
cam.dof.aperture_fstop = 4.0
co = bpy.data.objects.new("cam", cam)
col.objects.link(co)
co.location = (0.58, -0.30, 0.10)
tgt = Vector((-0.03, 0.06, -0.06))
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
from mathutils import Euler
b_face = B_LOC + Euler((0, 0, B_YAW)).to_matrix() @ Vector((-0.087, 0, -0.03))
cam.dof.focus_distance = 0.5 * ((Vector((0.087, 0, -0.03)) - co.location).length + (b_face - co.location).length)
sc.camera = co
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.008, 0.008, 0.010, 1)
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
sc.cycles.max_bounces = 12
sc.cycles.transmission_bounces = 12
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 1200, 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.exposure = 0.4
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 92
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True, scene=sc.name)
print("WROTE", OUT)
