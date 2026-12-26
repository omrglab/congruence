import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_build.py"), encoding="utf-8").read())
# ------------------------------------------------------------------------------------------------ pose
# Laser geometry: scan-set projector off frame (front right, on a road case), reflected fan up over the stage.
O = Vector((0, 0, GZ))                               # mirror pivot = tilt axis on the glass front face
S = Vector((2.6, -3.2, 0.42))                        # projector aperture
R_WANT = Vector((-0.15, 0.55, 0.82)).normalized()    # reflected centre beam
d0 = (O - S).normalized()
n = (R_WANT - d0).normalized()
if n.dot(-d0) < 0:
    n = -n
tilt = math.asin(-n.z)
pan = math.atan2(n.x, -n.y)
PAN.rotation_euler = (0, 0, pan)
TILT.rotation_euler = (tilt, 0, 0)
print(f"pose: pan {math.degrees(pan):.1f} deg, tilt {math.degrees(tilt):.1f} deg, incidence "
      f"{math.degrees(math.acos(n.dot(-d0))):.1f} deg")
bpy.context.view_layer.update()

# ------------------------------------------------------------------------------------------------ venue
def add_obj(name, me, mats=(), coll=col_venue):
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    for mm in mats:
        me.materials.append(mm)
    return o


# stage deck: 4x8 ft black-painted plywood decks, worn paint, scuffs, panel seams, a little dust
m, t, N, L = nt_new("stage deck black paint")
tc = node(N, "ShaderNodeTexCoord")
brick = node(N, "ShaderNodeTexBrick", offset=0.5, offset_frequency=1, squash=1.0, squash_frequency=1,
             i_Scale=1.0, i_Mortar_Size=0.0012, i_Mortar_Smooth=0.3, i_Bias=0.0, i_Brick_Width=2.438, i_Row_Height=1.219)
L.new(tc.outputs["Object"], brick.inputs["Vector"])
nz = node(N, "ShaderNodeTexNoise", i_Scale=1.6, i_Detail=8.0, i_Roughness=0.6)
L.new(tc.outputs["Object"], nz.inputs["Vector"])
scuff = node(N, "ShaderNodeTexNoise", i_Scale=14.0, i_Detail=10.0, i_Roughness=0.7)
mp = node(N, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 7.0, 1.0)
L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs[0], scuff.inputs["Vector"])
grain = node(N, "ShaderNodeTexNoise", i_Scale=260.0, i_Detail=4.0)
L.new(tc.outputs["Object"], grain.inputs["Vector"])
sc_m = math_(N, L, "POWER", math_(N, L, "SUBTRACT", scuff.outputs["Fac"], 0.42, clamp=True), 1.6)
base = math_(N, L, "ADD", 0.012, math_(N, L, "MULTIPLY", nz.outputs["Fac"], 0.01))
colv = math_(N, L, "ADD", base, math_(N, L, "MULTIPLY", sc_m, 0.06))
colv = math_(N, L, "MULTIPLY", colv, math_(N, L, "ADD", 0.25, math_(N, L, "MULTIPLY", brick.outputs["Fac"], 0.75)))
crgb = node(N, "ShaderNodeCombineColor")
for k in "Red", "Green", "Blue":
    L.new(colv, crgb.inputs[k])
p = principled(N, Specular_IOR_Level=0.5)
L.new(crgb.outputs[0], p.inputs["Base Color"])
L.new(math_(N, L, "ADD", 0.42, math_(N, L, "ADD", math_(N, L, "MULTIPLY", nz.outputs["Fac"], 0.25),
                                       math_(N, L, "MULTIPLY", sc_m, 0.5))), p.inputs["Roughness"])
bmp = node(N, "ShaderNodeBump", i_Strength=0.25, i_Distance=0.0005)
L.new(math_(N, L, "ADD", brick.outputs["Fac"], math_(N, L, "MULTIPLY", grain.outputs["Fac"], 0.08)), bmp.inputs["Height"])
L.new(bmp.outputs["Normal"], p.inputs["Normal"])
out_surface(N, L, p.outputs[0])
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=7.0)
me = bpy.data.meshes.new("deck"); bm.to_mesh(me); bm.free()
deck = add_obj("stage deck", me, [m]); deck.location = (0.37, 1.1, 0.0)      # seams not centred on the head

# back drape: black wool serge on a pipe, sewn-in fullness (soft folds)
m, t, N, L = nt_new("black serge drape")
p = principled(N, Base_Color=(0.02, 0.02, 0.022, 1), Roughness=0.95, Sheen_Weight=0.4, Sheen_Roughness=0.4,
               Specular_IOR_Level=0.2)
out_surface(N, L, p.outputs[0])
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=240, y_segments=2, size=0.5)
for v in bm.verts:
    x, z = v.co.x * 16.0, (v.co.y + 0.5) * 7.0
    v.co = Vector((x, 0.09 * math.sin(x * 9.0) + 0.04 * math.sin(x * 3.1 + 1.0), z))
me = bpy.data.meshes.new("drape"); bm.to_mesh(me); bm.free()
for f in me.polygons:
    f.use_smooth = True
drape = add_obj("back drape", me, [m]); drape.location = (0, 6.0, 0)

# box truss (290 mm, 48 mm chords, 3 mm wall), flown at 5.0 m; compact LED pars clamped to the bottom chord
alu = MAT["alu"]
bm = bmesh.new()
def tube(p0, p1, r):
    v = p1 - p0
    m_ = Matrix.Translation((p0 + p1) / 2) @ v.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=v.length, matrix=m_)
TY, TZ, TS = 2.6, 5.0, 0.29 - 0.048
for (dy, dz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
    tube(Vector((-6, TY + dy * TS / 2, TZ + dz * TS / 2)), Vector((6, TY + dy * TS / 2, TZ + dz * TS / 2)), 0.024)
k = 0
x = -6.0
while x < 6.0:
    x1 = x + 0.25
    for (a0, a1) in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
        p0 = Vector((x, TY + a0[0] * TS / 2, TZ + a0[1] * TS / 2)); p1 = Vector((x1, TY + a1[0] * TS / 2, TZ + a1[1] * TS / 2))
        if k % 2:
            p0, p1 = Vector((x1, p0.y, p0.z)), Vector((x, p1.y, p1.z))
        tube(p0, p1, 0.008)
    k += 1
    x = x1
me = bpy.data.meshes.new("truss"); bm.to_mesh(me); bm.free()
add_obj("truss 290 box", me, [alu])

m, t, N, L = nt_new("par body powder coat")
p = principled(N, Base_Color=(0.02, 0.02, 0.02, 1), Roughness=0.55); out_surface(N, L, p.outputs[0])
PARS = [(-2.1, (0.20, 0.25, 1.0)), (-0.7, (0.45, 0.15, 1.0)), (0.75, (0.45, 0.15, 1.0)), (2.05, (0.20, 0.25, 1.0))]
for i, (px, colr) in enumerate(PARS):
    tgt = Vector((px * 0.25 + 0.05 * (i - 1.5), -0.4 + 0.07 * i, 0.0))      # back light, aimed a bit loosely
    pos = Vector((px, TY - 0.05, TZ - TS / 2 - 0.16))
    rot = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.085, radius2=0.075, depth=0.13)
    me = bpy.data.meshes.new(f"par{i}"); bm.to_mesh(me); bm.free()
    po = add_obj(f"LED par {i}", me, [m]); po.location = pos; po.rotation_euler = rot
    lt = bpy.data.lights.new(f"par {i}", "SPOT")
    lt.energy = 110.0; lt.color = colr; lt.spot_size = math.radians(26); lt.spot_blend = 0.6; lt.shadow_soft_size = 0.07
    lo = bpy.data.objects.new(f"par {i} light", lt); col_venue.objects.link(lo)
    lo.location = pos - (tgt - pos).normalized() * 0.075 * -1; lo.rotation_euler = rot

# upstage floor uplighters washing the drape (bokeh + depth), set down by hand: not evenly spaced or aimed
for i, (ux, colr, yaw) in enumerate([(-2.3, (0.25, 0.3, 1.0), 4.0), (-0.55, (0.6, 0.2, 1.0), -3.0),
                                      (1.35, (0.25, 0.3, 1.0), 7.0), (2.9, (0.6, 0.2, 1.0), -2.0)]):
    pos = Vector((ux, 5.55 + 0.04 * (i % 2), 0.11))
    tgt = Vector((ux + 0.3 * math.sin(math.radians(yaw)), 6.0, 3.2))
    rot = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.085, radius2=0.075, depth=0.13)
    me = bpy.data.meshes.new(f"up{i}"); bm.to_mesh(me); bm.free()
    po = add_obj(f"floor par {i}", me, [m]); po.location = pos; po.rotation_euler = rot
    lt = bpy.data.lights.new(f"floor par {i}", "SPOT")
    lt.energy = 260.0; lt.color = colr; lt.spot_size = math.radians(30); lt.spot_blend = 0.7; lt.shadow_soft_size = 0.06
    lo = bpy.data.objects.new(f"floor par {i} light", lt); col_venue.objects.link(lo)
    lo.location = pos + (tgt - pos).normalized() * 0.07; lo.rotation_euler = rot
    lens = bpy.data.lights.new(f"floor par {i} lens", "POINT"); lens.energy = 0.0
    # lens glow seen from the audience side (the LED array spill), as a small emitter disc
    mm, tt, NN, LL = nt_new(f"par lens {i}")
    ee = node(NN, "ShaderNodeEmission", i_Strength=8.0); ee.inputs["Color"].default_value = colr + (1,)
    out_surface(NN, LL, ee.outputs[0])
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=0.07)
    me = bpy.data.meshes.new(f"lens{i}"); bm.to_mesh(me); bm.free()
    lo2 = add_obj(f"floor par {i} lens", me, [mm]); lo2.location = pos + (tgt - pos).normalized() * 0.066
    lo2.rotation_euler = (tgt - pos).to_track_quat("Z", "Y").to_euler()

# front key: a 3200 K profile from front right (house-right FOH position), dimmed right down (so the unit reads, the room stays dark)
lt = bpy.data.lights.new("FOH profile", "SPOT")
lt.energy = 450.0; lt.color = (1.0, 0.78, 0.58); lt.spot_size = math.radians(14); lt.spot_blend = 0.35
lt.shadow_soft_size = 0.12
lo = bpy.data.objects.new("FOH profile", lt); col_venue.objects.link(lo)
lo.location = (2.9, -6.6, 4.6)
lo.rotation_euler = (Vector((0, 0, 0.18)) - lo.location).to_track_quat("-Z", "Y").to_euler()

# PoE cable to the back bulkhead (IP67 plug + 6 mm outdoor Cat6 run off stage right)
cv = bpy.data.curves.new("PoE cable", "CURVE"); cv.dimensions = "3D"; cv.bevel_depth = 0.003; cv.bevel_resolution = 3
sp = cv.splines.new("BEZIER")
pts = [(0.048, 0.166, 0.068), (0.05, 0.25, 0.04), (0.08, 0.34, 0.003), (0.35, 0.9, 0.003), (1.1, 1.3, 0.003),
       (3.2, 1.6, 0.003)]
sp.bezier_points.add(len(pts) - 1)
for bp, (x, y, z) in zip(sp.bezier_points, pts):
    bp.co = (x, y, z); bp.handle_left_type = bp.handle_right_type = "AUTO"
cab = add_obj("PoE cable", cv, [MAT["pa66"]])
cab.location = (0, 0, 0)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.0145, radius2=0.0145, depth=0.03,
                      matrix=Matrix.Translation((0.048, 0.136, 0.068)) @ Matrix.Rotation(math.radians(90), 4, "X"))
bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.011, radius2=0.005, depth=0.035,
                      matrix=Matrix.Translation((0.048, 0.166, 0.068)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
me = bpy.data.meshes.new("plug"); bm.to_mesh(me); bm.free()
add_obj("IP67 RJ45 plug", me, [MAT["pa66"]])

# spike marks: two strips of yellow 12 mm spike tape at the unit's mark (laid by hand, not square)
m, t, N, L = nt_new("spike tape")
p = principled(N, Base_Color=srgb("#d9b21a"), Roughness=0.45); out_surface(N, L, p.outputs[0])
for i, (cx, cy, ang, ln) in enumerate([(0.105, -0.13, 0.04, 0.09), (0.11, -0.125, 1.62, 0.075)]):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(f"spike{i}"); bm.to_mesh(me); bm.free()
    so = add_obj(f"spike tape {i}", me, [m]); so.scale = (ln, 0.012, 0.00015)
    so.location = (cx, cy, 0.000075); so.rotation_euler = (0, 0, ang)

# world: practically black room, a trace of bounce
w = bpy.data.worlds.new("venue"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.0015, 0.0016, 0.002, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.0

# ------------------------------------------------------------------------------------------------ haze
# One density field shared by the haze volume and the laser beams, so beam brightness follows the haze.
hg = bpy.data.node_groups.new("haze density", "ShaderNodeTree")
hg.interface.new_socket("Density", in_out="OUTPUT", socket_type="NodeSocketFloat")
N, L = hg.nodes, hg.links
gi = N.new("NodeGroupOutput")
geo = N.new("ShaderNodeNewGeometry")
n1 = node(N, "ShaderNodeTexNoise", i_Scale=0.35, i_Detail=5.0, i_Roughness=0.55)
n2 = node(N, "ShaderNodeTexNoise", i_Scale=2.2, i_Detail=3.0, i_Roughness=0.5)
L.new(geo.outputs["Position"], n1.inputs["Vector"]); L.new(geo.outputs["Position"], n2.inputs["Vector"])
dd = math_(N, L, "MULTIPLY", math_(N, L, "SUBTRACT", n1.outputs["Fac"], 0.36, clamp=True), 3.2)
dd = math_(N, L, "MULTIPLY", dd, math_(N, L, "ADD", 0.6, math_(N, L, "MULTIPLY", n2.outputs["Fac"], 0.8)))
fall = math_(N, L, "SUBTRACT", 1.15, math_(N, L, "MULTIPLY", geo.outputs["Position"], 0.0))   # placeholder (vector)
sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
zf = math_(N, L, "SUBTRACT", 1.1, math_(N, L, "MULTIPLY", sep.outputs["Z"], 0.07), clamp=False)  # a bit thicker low
L.new(math_(N, L, "MULTIPLY", dd, zf), gi.inputs[0])

HAZE_D = 0.04                                        # 1/m mean extinction (venue haze, visibility ~ 15-25 m)
m, t, N, L = nt_new("haze")
g = N.new("ShaderNodeGroup"); g.node_tree = hg
pv = node(N, "ShaderNodeVolumePrincipled", i_Anisotropy=0.7)
pv.inputs["Color"].default_value = (0.95, 0.95, 0.95, 1)
L.new(math_(N, L, "MULTIPLY", g.outputs[0], HAZE_D), pv.inputs["Density"])
o = N.new("ShaderNodeOutputMaterial"); L.new(pv.outputs[0], o.inputs["Volume"])
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
me = bpy.data.meshes.new("haze"); bm.to_mesh(me); bm.free()
hz = add_obj("haze volume", me, [m], col_fx); hz.scale = (13, 12.5, 7.6); hz.location = (0, 0.0, 3.79)

# ------------------------------------------------------------------------------------------------ laser
# 40 W RGB scan-set: 7-beam fan scanned across the mirror (+-32 mm along the tilt axis), 6 mm aperture
# beam, 0.6 mrad half-angle divergence. Colours from the show palette, orange in the centre, symmetric.
FAN = [srgb("#7a2cff"), srgb("#2f57ff"), srgb("#ff6a00"), srgb("#2f57ff"), srgb("#7a2cff")]
W_EACH = 40.0 / len(FAN)
tx = Vector((math.cos(pan), math.sin(pan), 0.0))      # mirror's tilt axis in world (the scan line)
BEAM_K = 0.0175                                          # radiance per W per (haze density) -> tuned at preview


def beam_mat(name, colr, watt):
    """Gaussian beam (1/e^2 radius w growing along the beam) scattering in the shared haze field. Per-object
    w0, w1, length come from custom properties; the mesh is a cone of radius 2 w around local Z."""
    m, t, N, L = nt_new(name)
    g = N.new("ShaderNodeGroup"); g.node_tree = hg
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = colr
    tc = node(N, "ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0])
    at = {}
    for k in ("w0", "w1", "len"):
        a = N.new("ShaderNodeAttribute"); a.attribute_type = "OBJECT"; a.attribute_name = k; at[k] = a.outputs["Fac"]
    fz = math_(N, L, "ADD", math_(N, L, "DIVIDE", sp.outputs["Z"], at["len"]), 0.5)
    w = math_(N, L, "ADD", at["w0"], math_(N, L, "MULTIPLY", fz, math_(N, L, "SUBTRACT", at["w1"], at["w0"])))
    rho2 = math_(N, L, "ADD", math_(N, L, "MULTIPLY", sp.outputs["X"], sp.outputs["X"]),
                 math_(N, L, "MULTIPLY", sp.outputs["Y"], sp.outputs["Y"]))
    gauss = math_(N, L, "EXPONENT", math_(N, L, "MULTIPLY", -2.0, math_(N, L, "DIVIDE", rho2, math_(N, L, "MULTIPLY", w, w))))
    peak = math_(N, L, "DIVIDE", BEAM_K * watt * HAZE_D * 2 / math.pi, math_(N, L, "MULTIPLY", w, w))
    L.new(math_(N, L, "MULTIPLY", g.outputs[0], math_(N, L, "MULTIPLY", peak, gauss)), em.inputs["Strength"])
    o = N.new("ShaderNodeOutputMaterial"); L.new(em.outputs[0], o.inputs["Volume"])
    return m


def beam(name, p0, p1, w0, w1, mat):
    v = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=2 * w0, radius2=2 * w1, depth=v.length)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add_obj(name, me, [mat], col_fx)
    o.location = (p0 + p1) / 2
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = v.to_track_quat("Z", "Y")
    o["w0"], o["w1"], o["len"] = w0, w1, v.length
    o.visible_shadow = False
    return o


m, t, N, L = nt_new("mirror hot spot")
em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 60.0
out_surface(N, L, em.outputs[0]); spot_mat = m
CEIL = 7.4
for i, colr in enumerate(FAN):
    u = (i - 2) / 2 * 0.036
    P = O + tx * u
    d = (P - S).normalized()
    r = d - 2 * d.dot(n) * n
    L_in = (P - S).length
    s_end = (CEIL - P.z) / r.z
    mat = beam_mat(f"beam {i}", colr, W_EACH)
    beam(f"laser in {i}", S, P - d * 0.0004, 0.003, 0.003 + L_in * 0.0006, mat)
    beam(f"laser out {i}", P + r * 0.0004, P + r * s_end, 0.003 + L_in * 0.0006, 0.003 + (L_in + s_end) * 0.0006, mat)
    # ~0.1 % of the beam scatters off the mirror coating and dust at the hit point
    lt = bpy.data.lights.new(f"mirror scatter {i}", "POINT")
    lt.energy = W_EACH * 0.001 * 4 * math.pi; lt.color = colr[:3]; lt.shadow_soft_size = 0.002
    lo = bpy.data.objects.new(f"mirror scatter {i}", lt); col_fx.objects.link(lo); lo.location = P + n * 0.0015
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=12, radius=0.0012)
    me = bpy.data.meshes.new(f"spot{i}"); bm.to_mesh(me); bm.free()
    so = add_obj(f"hot spot {i}", me, [spot_mat], col_fx)
    so.location = P + n * 0.00005; so.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    em.inputs["Color"].default_value = (1, 1, 1, 1)
    so.data.materials.clear()
    sm = spot_mat.copy(); sm.node_tree.nodes["Emission"].inputs["Color"].default_value = colr
    so.data.materials.append(sm)
    so.visible_shadow = False

# ------------------------------------------------------------------------------------------------ camera
SHOTS = {   # name: (position, look-at, focal, f-stop, (res x, res y), blades, lens)
    "hero": ((0.62, -1.22, 0.30), (-0.02, 0.0, 0.34), 35.0, 1.2, (2160, 2160), 11, "35 mm f/1.2"),
    "close": ((0.56, -0.86, 0.29), (0.0, 0.0, 0.185), 50.0, 1.2, (1728, 2160), 11, "50 mm f/1.2"),
}
pos, look, fl, fs, res, blades, lens = SHOTS[args.shot]
cd = bpy.data.cameras.new("A7S III " + lens)
cd.lens = fl; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 23.8; cd.sensor_width = 35.6
cd.dof.use_dof = True; cd.dof.aperture_fstop = fs; cd.dof.aperture_blades = blades
cam = bpy.data.objects.new("camera " + args.shot, cd); col_venue.objects.link(cam)
cam.location = pos
cam.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
cam.rotation_euler.y += math.radians(0.6)            # handheld: not perfectly level
sc.camera = cam
# focus on the bezel's near (drive-side) edge
bez = objs["mirror_bezel__printed"]
fp = bez.matrix_world @ Vector((0.045, -0.0025, 0.0))
cd.dof.focus_distance = (fp - Vector(pos)).length
mir_ok = n.dot((Vector(pos) - O).normalized())
print(f"shot {args.shot}: mirror face to camera cos {mir_ok:.2f}, focus {cd.dof.focus_distance:.3f} m")

# ------------------------------------------------------------------------------------------------ render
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
sc.cycles.samples = args.samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 16; sc.cycles.transmission_bounces = 16; sc.cycles.volume_bounces = 2
sc.cycles.diffuse_bounces = 4; sc.cycles.glossy_bounces = 6; sc.cycles.transparent_max_bounces = 16
sc.cycles.caustics_reflective = True; sc.cycles.caustics_refractive = True
sc.cycles.sample_clamp_indirect = 20.0
sc.cycles.volume_step_rate = 0.5
if args.time > 0:
    sc.cycles.time_limit = args.time
sc.render.resolution_x, sc.render.resolution_y = res
sc.render.resolution_percentage = int(round(args.scale * 100))
sc.render.use_persistent_data = False
for vt in ("AgX", "Filmic"):
    try:
        sc.view_settings.view_transform = vt
        break
    except TypeError:
        pass
for lk in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Base Contrast", "None"):
    try:
        sc.view_settings.look = lk
        break
    except TypeError:
        pass
sc.view_settings.exposure = args.exposure
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "16" if args.scale >= 0.99 else "8"
print("view", sc.view_settings.view_transform, sc.view_settings.look,
      "res", sc.render.resolution_x * sc.render.resolution_percentage // 100, sc.render.resolution_y * sc.render.resolution_percentage // 100)

if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=args.save)
if args.out:
    sc.render.filepath = args.out
    bpy.ops.render.render(write_still=True)
    print("wrote", args.out)
