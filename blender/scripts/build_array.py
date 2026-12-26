"""12 V4 mirror heads on a hollow ring dais in a pre-engineered metal building, hazed. One laser beam per
unit comes straight down from a projector rigged on the frames, the mirrors bounce them across the ring
(symmetric criss-cross, orange centre -> blue -> purple at the sides), and each reflected beam ends on the
roof / walls, where its diffuse bounce (beam W x surface albedo) is what lights the building.
Run inside Blender (or blender -b -P build_array.py -- --shot array_hero ...)."""
import os, math, random
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_build.py"), encoding="utf-8").read())
import bpy, bmesh
from mathutils import Vector, Matrix

ap2 = argparse.ArgumentParser()
ap2.add_argument("--shot", default="array_hero")
args2, _ = ap2.parse_known_args(argv)
SHOT = args2.shot
rng = random.Random(7)
col_bld = bpy.data.collections.new("BUILDING"); sc.collection.children.link(col_bld)


def add(name, me, mats=(), coll=col_venue):
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    for mm in mats:
        me.materials.append(mm)
    return o


def hexa(bm, pts):
    """8-corner block: pts = 4 bottom (CCW) + 4 top."""
    v = [bm.verts.new(p) for p in pts]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([v[i] for i in f])


def plate(bm, p0, p1, a, b, ha0, ha1, hb):
    """Plate from p0 to p1; half-size along a tapers ha0 -> ha1, half-size along b is hb."""
    c = []
    for p, ha in ((p0, ha0), (p1, ha1)):
        c.append([p - a * ha - b * hb, p + a * ha - b * hb, p + a * ha + b * hb, p - a * ha + b * hb])
    hexa(bm, c[0] + c[1])


def ibeam(bm, p0, p1, dd, d0, d1, bf=0.20, tf=0.012, tw=0.008, ww=Vector((0, 1, 0))):
    """Tapered welded I-section (PEMB rigid frame member): depth along dd, flanges along ww."""
    for s in (1, -1):
        q0 = p0 + dd * s * (d0 / 2 - tf / 2); q1 = p1 + dd * s * (d1 / 2 - tf / 2)
        plate(bm, q0, q1, ww, dd, bf / 2, bf / 2, tf / 2)
    plate(bm, p0, p1, dd, ww, d0 / 2 - tf, d1 / 2 - tf, tw / 2)


# ------------------------------------------------------------------------------------------------ building
BW, BL, EAVE, SLOPE = 30.0, 42.0, 7.3, 1 / 12
def roof_z(x):
    return EAVE + (BW / 2 - abs(x)) * SLOPE


m_iron = None
m, t, N, L = nt_new("red oxide primer (red iron)")
nz = node(N, "ShaderNodeTexNoise", i_Scale=3.0, i_Detail=6.0)
tc = node(N, "ShaderNodeTexCoord"); L.new(tc.outputs["Object"], nz.inputs["Vector"])
p = principled(N, Specular_IOR_Level=0.4)
cr = node(N, "ShaderNodeMix", data_type="RGBA")
cr.inputs["A"].default_value = srgb("#6a2a1c"); cr.inputs["B"].default_value = srgb("#5a2318")
L.new(nz.outputs["Fac"], cr.inputs["Factor"]); L.new(cr.outputs["Result"], p.inputs["Base Color"])
L.new(math_(N, L, "ADD", 0.55, math_(N, L, "MULTIPLY", nz.outputs["Fac"], 0.2)), p.inputs["Roughness"])
out_surface(N, L, p.outputs[0]); m_iron = m
m_galv = simple("galvanised purlin", (0.55, 0.56, 0.57, 1), 0.42, 1.0)

bm = bmesh.new()
FRAMES = [-BL / 2 + 7.0 * j for j in range(7)]
for y in FRAMES:
    for s in (1, -1):
        xc = s * (BW / 2 - 0.25)
        # column: 0.30 deep at the base plate -> 0.80 at the knee
        ibeam(bm, Vector((xc + s * 0.10, y, 0.0)), Vector((xc, y, EAVE - 0.55)), Vector((1, 0, 0)), 0.30, 0.80)
        # rafter: 0.80 at the knee -> 0.45 at the ridge, top flange under the purlins
        k0 = Vector((xc, y, roof_z(xc) - 0.2 - 0.40)); k1 = Vector((0.0, y, roof_z(0) - 0.2 - 0.225))
        ax = (k1 - k0).normalized(); dd = ax.cross(Vector((0, 1, 0))).normalized()
        if dd.z < 0:
            dd = -dd
        ibeam(bm, k0, k1, dd, 0.80, 0.45)
        # base plate
        plate(bm, Vector((xc, y, 0.0)), Vector((xc, y, 0.02)), Vector((1, 0, 0)), Vector((0, 1, 0)), 0.22, 0.22, 0.16)
me = bpy.data.meshes.new("rigid frames"); bm.to_mesh(me); bm.free()
add("rigid frames (red iron)", me, [m_iron], col_bld)

# Z purlins (roof) and girts (walls): 8" deep, 2.5" flanges, galvanised
bm = bmesh.new()
for s in (1, -1):
    xs = [s * (BW / 2 - 0.3 - 1.52 * i) for i in range(10)] + [s * 0.35]
    for x in xs:
        z1 = roof_z(x); z0 = z1 - 0.2
        plate(bm, Vector((x, -BL / 2, (z0 + z1) / 2)), Vector((x, BL / 2, (z0 + z1) / 2)), Vector((0, 0, 1)),
              Vector((1, 0, 0)), 0.1, 0.1, 0.0012)
        for zz, dx in ((z1 - 0.001, 0.032 * s), (z0 + 0.001, -0.032 * s)):
            plate(bm, Vector((x + dx, -BL / 2, zz)), Vector((x + dx, BL / 2, zz)), Vector((1, 0, 0)),
                  Vector((0, 0, 1)), 0.032, 0.032, 0.0012)
    for zg in (1.1, 3.3, 5.5):
        x = s * (BW / 2 - 0.12)
        plate(bm, Vector((x, -BL / 2, zg)), Vector((x, BL / 2, zg)), Vector((1, 0, 0)), Vector((0, 0, 1)),
              0.1, 0.1, 0.0012)
for y in (-BL / 2 + 0.12, BL / 2 - 0.12):
    for zg in (1.1, 3.3, 5.5):
        plate(bm, Vector((-BW / 2, y, zg)), Vector((BW / 2, y, zg)), Vector((0, 1, 0)), Vector((0, 0, 1)),
              0.1, 0.1, 0.0012)
me = bpy.data.meshes.new("purlins girts"); bm.to_mesh(me); bm.free()
add("Z purlins + girts", me, [m_galv], col_bld)

# white vinyl-faced insulation: roof (sags between purlins, tabbed seams along the slope every 1.52 m)
m, t, N, L = nt_new("WMP vinyl insulation facing")
tc = node(N, "ShaderNodeTexCoord")
sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
seam = math_(N, L, "LESS_THAN", math_(N, L, "PINGPONG", sep.outputs["Y"], 0.76), 0.012)
nz = node(N, "ShaderNodeTexNoise", i_Scale=1.3, i_Detail=4.0); L.new(tc.outputs["Object"], nz.inputs["Vector"])
p = principled(N, Specular_IOR_Level=0.45, Sheen_Weight=0.15)
cv_ = math_(N, L, "SUBTRACT", math_(N, L, "ADD", 0.62, math_(N, L, "MULTIPLY", nz.outputs["Fac"], 0.08)),
            math_(N, L, "MULTIPLY", seam, 0.2))
cc = node(N, "ShaderNodeCombineColor")
L.new(cv_, cc.inputs["Red"]); L.new(cv_, cc.inputs["Green"])
L.new(math_(N, L, "MULTIPLY", cv_, 0.97), cc.inputs["Blue"]); L.new(cc.outputs[0], p.inputs["Base Color"])
L.new(math_(N, L, "ADD", 0.45, math_(N, L, "MULTIPLY", nz.outputs["Fac"], 0.15)), p.inputs["Roughness"])
out_surface(N, L, p.outputs[0]); m_ins = m
INS_ALBEDO = 0.62
bm = bmesh.new()
nu, nv = 200, 84
for s in (1, -1):
    vs = []
    for j in range(nv + 1):
        y = -BL / 2 + BL * j / nv
        row = []
        for i in range(nu + 1):
            x = s * (BW / 2) * (1 - i / nu)
            u = (BW / 2 - 0.3 - abs(x)) / 1.52
            sag = 0.05 * max(0.0, math.sin(math.pi * (u % 1.0))) * (1.0 + 0.25 * math.sin(y * 0.9 + x))
            row.append(bm.verts.new((x, y, roof_z(x) - 0.004 - sag)))
        vs.append(row)
    for j in range(nv):
        for i in range(nu):
            q = [vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]]
            bm.faces.new(q if s > 0 else q[::-1])
me = bpy.data.meshes.new("roof insulation"); bm.to_mesh(me); bm.free()
for f in me.polygons:
    f.use_smooth = True
add("roof insulation (white vinyl)", me, [m_ins], col_bld)

# walls: 8 ft white steel liner panel (R-panel ribs every 0.305 m), insulation facing above
m, t, N, L = nt_new("white liner panel")
tc = node(N, "ShaderNodeTexCoord")
wv = node(N, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", wave_profile="SAW", i_Scale=1.0 / 0.305 / 1.0)
L.new(tc.outputs["Object"], wv.inputs["Vector"])
p = principled(N, Base_Color=srgb("#d8d8d4"), Roughness=0.32, Specular_IOR_Level=0.5)
bmp = node(N, "ShaderNodeBump", i_Strength=0.6, i_Distance=0.01)
L.new(math_(N, L, "LESS_THAN", wv.outputs["Fac"], 0.12), bmp.inputs["Height"]); L.new(bmp.outputs["Normal"], p.inputs["Normal"])
out_surface(N, L, p.outputs[0]); m_liner = m


def wall(name, p0, ax, length, z0, z1, inward, mat):
    bm = bmesh.new()
    n_ = int(length / 0.5)
    vs = []
    for j, z in enumerate((z0, z1)):
        vs.append([bm.verts.new(p0 + ax * (length * i / n_) + Vector((0, 0, z))) for i in range(n_ + 1)])
    for i in range(n_):
        q = [vs[0][i], vs[0][i + 1], vs[1][i + 1], vs[1][i]]
        f = bm.faces.new(q)
        f.normal_update()
        if f.normal.dot(inward) < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add(name, me, [mat], col_bld)
    return o


for s in (1, -1):
    xw = s * BW / 2
    wall(f"side liner {s}", Vector((xw, -BL / 2, 0)), Vector((0, 1, 0)), BL, 0.0, 2.44, Vector((-s, 0, 0)), m_liner)
    wall(f"side insulation {s}", Vector((xw + s * 0.03, -BL / 2, 0)), Vector((0, 1, 0)), BL, 2.44, EAVE + 0.02,
         Vector((-s, 0, 0)), m_ins)
for s in (1, -1):
    yw = s * BL / 2
    wall(f"end liner {s}", Vector((-BW / 2, yw, 0)), Vector((1, 0, 0)), BW, 0.0, 2.44, Vector((0, -s, 0)), m_liner)
    # end-wall insulation up to the roof line (gable): a fan of quads under the roof slope
    bm = bmesh.new()
    xs = [-BW / 2 + BW * i / 60 for i in range(61)]
    lo = [bm.verts.new((x, yw + s * 0.03, 2.44)) for x in xs]
    hi = [bm.verts.new((x, yw + s * 0.03, roof_z(x) - 0.01)) for x in xs]
    for i in range(60):
        f = bm.faces.new([lo[i], lo[i + 1], hi[i + 1], hi[i]])
        f.normal_update()
        if f.normal.dot(Vector((0, -s, 0))) < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(f"end insulation {s}"); bm.to_mesh(me); bm.free()
    add(f"end insulation {s}", me, [m_ins], col_bld)

# far end wall: 14x16 ft sectional roll-up door, a man door with an exit sign, as built
m_door = simple("sectional door white steel", srgb("#cfd0cc")[:3] + (1,), 0.35)
bm = bmesh.new()
for k_ in range(8):
    z0 = 0.02 + k_ * 0.61
    c0 = Vector((5.13, BL / 2 - 0.05, z0 + 0.3))
    hexa(bm, [c0 + Vector((-2.13, -0.02, -0.3)), c0 + Vector((2.13, -0.02, -0.3)), c0 + Vector((2.13, 0.02, -0.3)),
              c0 + Vector((-2.13, 0.02, -0.3)), c0 + Vector((-2.13, -0.025, 0.3)), c0 + Vector((2.13, -0.025, 0.3)),
              c0 + Vector((2.13, 0.02, 0.3)), c0 + Vector((-2.13, 0.02, 0.3))])
c0 = Vector((-6.0, BL / 2 - 0.04, 1.05))
hexa(bm, [c0 + Vector((-0.46, -0.02, -1.05)), c0 + Vector((0.46, -0.02, -1.05)), c0 + Vector((0.46, 0.02, -1.05)),
          c0 + Vector((-0.46, 0.02, -1.05)), c0 + Vector((-0.46, -0.02, 1.05)), c0 + Vector((0.46, -0.02, 1.05)),
          c0 + Vector((0.46, 0.02, 1.05)), c0 + Vector((-0.46, 0.02, 1.05))])
me = bpy.data.meshes.new("doors"); bm.to_mesh(me); bm.free()
add("doors (far end wall)", me, [m_door], col_bld)
m, t, N, L = nt_new("exit sign face")
e = node(N, "ShaderNodeEmission", i_Strength=1.2); e.inputs["Color"].default_value = (0.1, 1.0, 0.25, 1)
out_surface(N, L, e.outputs[0]); m_exit = m
m_exitbody = simple("exit sign housing", (0.8, 0.8, 0.78, 1), 0.4)
for (ex, ez) in ((-6.0, 2.45), (11.5, 2.6)):
    bm = bmesh.new()
    c0 = Vector((ex, BL / 2 - 0.09, ez))
    hexa(bm, [c0 + Vector((-0.17, -0.04, -0.11)), c0 + Vector((0.17, -0.04, -0.11)), c0 + Vector((0.17, 0.04, -0.11)),
              c0 + Vector((-0.17, 0.04, -0.11)), c0 + Vector((-0.17, -0.04, 0.11)), c0 + Vector((0.17, -0.04, 0.11)),
              c0 + Vector((0.17, 0.04, 0.11)), c0 + Vector((-0.17, 0.04, 0.11))])
    me = bpy.data.meshes.new("exit"); bm.to_mesh(me); bm.free()
    o = add("exit sign", me, [m_exitbody, m_exit], col_bld)
    for f in o.data.polygons:
        if f.normal.y < -0.9:
            f.material_index = 1

# high-bay fixtures (off) on chains, a 4 x 3 grid
m_hb = simple("high bay housing", (0.03, 0.03, 0.03, 1), 0.45)
bm = bmesh.new()
for hx in (-10.5, -3.5, 3.5, 10.5):
    for hy in (-10.5, 0.0 + 3.5, 14.0):
        zt = roof_z(hx) - 0.2
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.17, radius2=0.12, depth=0.14,
                              matrix=Matrix.Translation((hx, hy, 6.1)))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.004, radius2=0.004, depth=zt - 6.17,
                              matrix=Matrix.Translation((hx, hy, (zt + 6.17) / 2)))
me = bpy.data.meshes.new("high bays"); bm.to_mesh(me); bm.free()
add("LED high bays (off)", me, [m_hb], col_bld)

# sealed concrete slab: saw cuts every 15 ft, trowel variation, stains, a little dust
m, t, N, L = nt_new("sealed concrete slab")
tc = node(N, "ShaderNodeTexCoord")
brick = node(N, "ShaderNodeTexBrick", offset=0.0, offset_frequency=1, squash=1.0, squash_frequency=1, i_Scale=1.0,
             i_Mortar_Size=0.005, i_Mortar_Smooth=0.4, i_Bias=0.0, i_Brick_Width=4.572, i_Row_Height=4.572)
L.new(tc.outputs["Object"], brick.inputs["Vector"])
big = node(N, "ShaderNodeTexNoise", i_Scale=0.25, i_Detail=8.0, i_Roughness=0.6)
mid = node(N, "ShaderNodeTexNoise", i_Scale=3.0, i_Detail=6.0, i_Roughness=0.6)
fine = node(N, "ShaderNodeTexNoise", i_Scale=180.0, i_Detail=3.0)
for n_ in (big, mid, fine):
    L.new(tc.outputs["Object"], n_.inputs["Vector"])
stain = math_(N, L, "MULTIPLY", math_(N, L, "SUBTRACT", mid.outputs["Fac"], 0.58, clamp=True), 2.0)
cv_ = math_(N, L, "ADD", 0.11, math_(N, L, "MULTIPLY", big.outputs["Fac"], 0.07))
cv_ = math_(N, L, "SUBTRACT", cv_, math_(N, L, "MULTIPLY", stain, 0.05))
cv_ = math_(N, L, "MULTIPLY", cv_, math_(N, L, "ADD", 0.35, math_(N, L, "MULTIPLY", brick.outputs["Fac"], 0.65)))
cc = node(N, "ShaderNodeCombineColor")
L.new(cv_, cc.inputs["Red"]); L.new(math_(N, L, "MULTIPLY", cv_, 0.98), cc.inputs["Green"])
L.new(math_(N, L, "MULTIPLY", cv_, 0.95), cc.inputs["Blue"])
p = principled(N, Specular_IOR_Level=0.5)
L.new(cc.outputs[0], p.inputs["Base Color"])
L.new(math_(N, L, "ADD", 0.28, math_(N, L, "ADD", math_(N, L, "MULTIPLY", big.outputs["Fac"], 0.3),
                                       math_(N, L, "MULTIPLY", stain, 0.2))), p.inputs["Roughness"])
bmp = node(N, "ShaderNodeBump", i_Strength=0.15, i_Distance=0.001)
L.new(math_(N, L, "ADD", brick.outputs["Fac"], math_(N, L, "MULTIPLY", fine.outputs["Fac"], 0.05)), bmp.inputs["Height"])
L.new(bmp.outputs["Normal"], p.inputs["Normal"])
out_surface(N, L, p.outputs[0])
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
me = bpy.data.meshes.new("slab"); bm.to_mesh(me); bm.free()
slab = add("concrete slab", me, [m], col_bld); slab.scale = (BW, BL, 1); slab.location = (0.8, -1.3, 0)
CONC_ALBEDO = 0.14

# ------------------------------------------------------------------------------------------------ dais
NU, RR = 12, 2.5
DAIS_H, DAIS_W = 0.127, 0.9        # 5 in riser, 0.9 m wide: 12 curved sections (one per unit) that bolt together
NSEC = 12
# very matte black: flat stage paint over birch ply, scuffs and boot dust, faint ply grain telegraphing through
m, t, N, L = nt_new("dais flat black stage paint")
tc = node(N, "ShaderNodeTexCoord")
oi = N.new("ShaderNodeObjectInfo")
vec = vmath(N, L, "ADD", tc.outputs["Object"], vmath(N, L, "MULTIPLY", oi.outputs["Random"], (37.0, 11.0, 5.0)))
big = node(N, "ShaderNodeTexNoise", i_Scale=1.6, i_Detail=6.0, i_Roughness=0.55); L.new(vec, big.inputs["Vector"])
scf = node(N, "ShaderNodeTexNoise", i_Scale=4.0, i_Detail=5.0, i_Roughness=0.5); L.new(vec, scf.inputs["Vector"])
sel = node(N, "ShaderNodeTexNoise", i_Scale=0.7, i_Detail=2.0); L.new(vec, sel.inputs["Vector"])
grain = node(N, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", i_Scale=38.0, i_Distortion=6.0,
             i_Detail=4.0, i_Detail_Scale=1.5); L.new(vec, grain.inputs["Vector"])
fine = node(N, "ShaderNodeTexNoise", i_Scale=900.0, i_Detail=2.0); L.new(vec, fine.inputs["Vector"])
# scuffs: sparse, only where the selector noise allows (walk-on zones), never a uniform pattern
scuff = math_(N, L, "MULTIPLY", math_(N, L, "POWER", math_(N, L, "SUBTRACT", scf.outputs["Fac"], 0.52, clamp=True), 1.4),
              math_(N, L, "SUBTRACT", sel.outputs["Fac"], 0.45, clamp=True))
scuff = math_(N, L, "MINIMUM", math_(N, L, "MULTIPLY", scuff, 5.0), 1.0)
cv_ = math_(N, L, "ADD", 0.016, math_(N, L, "MULTIPLY", big.outputs["Fac"], 0.006))
cv_ = math_(N, L, "ADD", cv_, math_(N, L, "MULTIPLY", scuff, 0.009))
cc = node(N, "ShaderNodeCombineColor")
L.new(cv_, cc.inputs["Red"]); L.new(cv_, cc.inputs["Green"]); L.new(math_(N, L, "MULTIPLY", cv_, 1.04), cc.inputs["Blue"])
p = principled(N, Specular_IOR_Level=0.32)
L.new(cc.outputs[0], p.inputs["Base Color"])
L.new(math_(N, L, "SUBTRACT", 0.94, math_(N, L, "MULTIPLY", scuff, 0.08)), p.inputs["Roughness"])   # scuffs burnish a bit
bmp = node(N, "ShaderNodeBump", i_Strength=0.04, i_Distance=0.0002)
L.new(math_(N, L, "ADD", math_(N, L, "MULTIPLY", grain.outputs["Fac"], 0.7), math_(N, L, "MULTIPLY", fine.outputs["Fac"], 0.15)),
      bmp.inputs["Height"])
L.new(bmp.outputs["Normal"], p.inputs["Normal"])
out_surface(N, L, p.outputs[0]); m_dais = m
ri, ro = RR - DAIS_W / 2, RR + DAIS_W / 2
GAP = 0.0016                                       # butt joint between sections
for k in range(NSEC):
    a0 = math.radians(-90 + 360 * (k + 0.5) / NSEC + rng.uniform(-0.15, 0.15))
    a1 = math.radians(-90 + 360 * (k + 1.5) / NSEC)
    da = GAP / 2 / RR
    a0, a1 = a0 + da, a1 - da
    bm = bmesh.new()
    nseg = 24
    ring = []
    for i in range(nseg + 1):
        a = a0 + (a1 - a0) * i / nseg
        c, s_ = math.cos(a), math.sin(a)
        ring.append([bm.verts.new((r_ * c, r_ * s_, z_)) for (r_, z_) in ((ri, 0.0), (ro, 0.0), (ro, DAIS_H), (ri, DAIS_H))])
    for i in range(nseg):
        A, B = ring[i], ring[i + 1]
        for j in range(4):
            j2 = (j + 1) % 4
            bm.faces.new([A[j], B[j], B[j2], A[j2]])
    bm.faces.new([ring[0][3], ring[0][2], ring[0][1], ring[0][0]])
    bm.faces.new(ring[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"dais section {k:02d}"); bm.to_mesh(me); bm.free()
    o = add(f"dais section {k:02d}", me, [m_dais])
    # set down by hand: a hair off level, a hair off true
    o.location = (rng.uniform(-0.0008, 0.0008), rng.uniform(-0.0008, 0.0008), rng.uniform(-0.0004, 0.0006))
    o.rotation_euler = (rng.uniform(-0.0006, 0.0006), rng.uniform(-0.0006, 0.0006), rng.uniform(-0.0004, 0.0004))
    bv = o.modifiers.new("eased edges", "BEVEL"); bv.width = 0.0035; bv.segments = 4; bv.limit_method = "ANGLE"
    bv.angle_limit = math.radians(40); bv.profile = 0.6; bv.harden_normals = True
    for f in me.polygons:
        f.use_smooth = True
    o.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True

# ------------------------------------------------------------------------------------------------ haze
hg = bpy.data.node_groups.new("haze density", "ShaderNodeTree")
hg.interface.new_socket("Density", in_out="OUTPUT", socket_type="NodeSocketFloat")
N, L = hg.nodes, hg.links
go = N.new("NodeGroupOutput"); geo = N.new("ShaderNodeNewGeometry")
n1 = node(N, "ShaderNodeTexNoise", i_Scale=0.22, i_Detail=5.0, i_Roughness=0.55)
n2 = node(N, "ShaderNodeTexNoise", i_Scale=1.6, i_Detail=3.0, i_Roughness=0.5)
L.new(geo.outputs["Position"], n1.inputs["Vector"]); L.new(geo.outputs["Position"], n2.inputs["Vector"])
dd = math_(N, L, "MULTIPLY", math_(N, L, "SUBTRACT", n1.outputs["Fac"], 0.33, clamp=True), 2.8)
dd = math_(N, L, "MULTIPLY", dd, math_(N, L, "ADD", 0.55, math_(N, L, "MULTIPLY", n2.outputs["Fac"], 0.9)))
sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
zf = math_(N, L, "SUBTRACT", 1.15, math_(N, L, "MULTIPLY", sep.outputs["Z"], 0.05))
L.new(math_(N, L, "MULTIPLY", dd, zf), go.inputs[0])
HAZE_D = 0.035
m, t, N, L = nt_new("haze")
g = N.new("ShaderNodeGroup"); g.node_tree = hg
pv = node(N, "ShaderNodeVolumePrincipled", i_Anisotropy=0.65)
pv.inputs["Color"].default_value = (0.95, 0.95, 0.95, 1)
L.new(math_(N, L, "MULTIPLY", g.outputs[0], HAZE_D), pv.inputs["Density"])
o = N.new("ShaderNodeOutputMaterial"); L.new(pv.outputs[0], o.inputs["Volume"])
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
me = bpy.data.meshes.new("haze"); bm.to_mesh(me); bm.free()
hz = add("haze volume", me, [m], col_fx); hz.scale = (BW - 0.6, BL - 0.6, roof_z(0) - 0.4); hz.location = (0, 0, (roof_z(0) - 0.4) / 2 + 0.01)


# ------------------------------------------------------------------------------------------------ unit templates
# The CAD unit becomes three collections (base / pan / tilt), all in model space about the mirror pivot, so
# geometry nodes can instance them with yaw, yaw+pan and (tilt, 0, pan) rotations.
ROOT.location = (0, 0, 0)
bpy.context.view_layer.update()
UC = {}
for nm_ in ("UNIT_BASE", "UNIT_PAN", "UNIT_TILT", "GN_TEMPLATES"):
    c = bpy.data.collections.new(nm_); sc.collection.children.link(c); UC[nm_] = c
for o in [o for o in bpy.data.objects if o.parent in (ROOT, PAN, TILT)]:
    tgt = {ROOT: "UNIT_BASE", PAN: "UNIT_PAN", TILT: "UNIT_TILT"}[o.parent]
    mw = o.matrix_world.copy()
    o.parent = None; o.matrix_world = mw
    for c in o.users_collection:
        c.objects.unlink(o)
    UC[tgt].objects.link(o)
for e_ in (TILT, PAN, ROOT):
    bpy.data.objects.remove(e_, do_unlink=True)

def addc(name, me, mats, cname):
    o = bpy.data.objects.new(name, me); UC[cname].objects.link(o)
    for mm in mats:
        me.materials.append(mm)
    return o

# per-unit rigging in unit-local space (+Y = bulkhead side, faces outward; deck surface at z = -GZ):
# IP67 plug in the bulkhead, its PoE cable over the dais edge to the slab, two spike-tape strips
ZD = -GZ
edge_y = DAIS_W / 2 + 0.02
pts = [(0.048, 0.166, 0.068 + ZD + GZ - GZ), (0.05, 0.25, 0.04), (0.07, 0.33, 0.003 + ZD + GZ),
       (0.10, edge_y, ZD + 0.003), (0.11, edge_y + 0.03, ZD - 0.03), (0.12, edge_y + 0.09, ZD - DAIS_H + 0.004),
       (0.30, edge_y + 1.2, ZD - DAIS_H + 0.003), (0.9, edge_y + 3.2, ZD - DAIS_H + 0.003)]
pts[0] = (0.048, 0.166, (-217.0 / 1000))          # bulkhead axis height in model space (z -217 mm)
pts[1] = (0.05, 0.25, -0.245)
pts[2] = (0.07, 0.33, ZD + 0.003)
cv = bpy.data.curves.new("PoE cable", "CURVE"); cv.dimensions = "3D"; cv.bevel_depth = 0.003; cv.bevel_resolution = 3
sp = cv.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
for bp, pt in zip(sp.bezier_points, pts):
    bp.co = pt; bp.handle_left_type = bp.handle_right_type = "AUTO"
addc("PoE cable", cv, [MAT["pa66"]], "UNIT_BASE")
bm = bmesh.new()
for (c_, r1_, r2_, dep, ang) in (((0.048, 0.136, -0.217), 0.0145, 0.0145, 0.03, 90), ((0.048, 0.166, -0.217), 0.011, 0.005, 0.035, -90)):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r1_, radius2=r2_, depth=dep,
                          matrix=Matrix.Translation(c_) @ Matrix.Rotation(math.radians(ang), 4, "X"))
me = bpy.data.meshes.new("plug"); bm.to_mesh(me); bm.free()
addc("IP67 RJ45 plug", me, [MAT["pa66"]], "UNIT_BASE")
m_spike = bpy.data.materials.get("spike tape")
if m_spike is None:
    m_spike, t, N, L = nt_new("spike tape"); p = principled(N, Base_Color=srgb("#d9b21a"), Roughness=0.45)
    out_surface(N, L, p.outputs[0])
for i_, (cx, cy, ang, ln) in enumerate([(0.105, -0.13, 0.04, 0.09), (0.11, -0.125, 1.62, 0.075)]):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(ln, 0.012, 0.00015), verts=bm.verts)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(ang, 3, "Z"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(cx, cy, ZD + 0.000075), verts=bm.verts)
    me = bpy.data.meshes.new(f"spike{i_}"); bm.to_mesh(me); bm.free()
    addc(f"spike tape {i_}", me, [m_spike], "UNIT_BASE")

# ------------------------------------------------------------------------------------------------ FX templates
BEAM_K, W0, DIV = 0.0065, 0.0025, 0.0006


def inst_attr(N, name, kind="Fac"):
    a = N.new("ShaderNodeAttribute"); a.attribute_type = "INSTANCER"; a.attribute_name = name
    return a.outputs[kind]


# Gaussian beam: unit cylinder r = 1, z 0..1, scaled per instance (sx, sx, len); w(z) from w0 -> w1
m, t, N, L = nt_new("laser beam (instanced)")
g = N.new("ShaderNodeGroup"); g.node_tree = hg
em = N.new("ShaderNodeEmission"); L.new(inst_attr(N, "bcol", "Color"), em.inputs["Color"])
tc = node(N, "ShaderNodeTexCoord")
spx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], spx.inputs[0])
w0a, w1a, sxa, pwa = (inst_attr(N, k_) for k_ in ("w0", "w1", "sx", "bpow"))
wz = math_(N, L, "ADD", w0a, math_(N, L, "MULTIPLY", spx.outputs["Z"], math_(N, L, "SUBTRACT", w1a, w0a)))
rl2 = math_(N, L, "ADD", math_(N, L, "MULTIPLY", spx.outputs["X"], spx.outputs["X"]), math_(N, L, "MULTIPLY", spx.outputs["Y"], spx.outputs["Y"]))
rho2 = math_(N, L, "MULTIPLY", rl2, math_(N, L, "MULTIPLY", sxa, sxa))
w2 = math_(N, L, "MULTIPLY", wz, wz)
gauss = math_(N, L, "EXPONENT", math_(N, L, "MULTIPLY", -2.0, math_(N, L, "DIVIDE", rho2, w2)))
peak = math_(N, L, "DIVIDE", math_(N, L, "MULTIPLY", pwa, BEAM_K * HAZE_D * 2 / math.pi), w2)
L.new(math_(N, L, "MULTIPLY", g.outputs[0], math_(N, L, "MULTIPLY", peak, gauss)), em.inputs["Strength"])
o = N.new("ShaderNodeOutputMaterial"); L.new(em.outputs[0], o.inputs["Volume"])
m_beam = m
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=1.0, radius2=1.0, depth=1.0,
                      matrix=Matrix.Translation((0, 0, 0.5)))
me = bpy.data.meshes.new("beam unit"); bm.to_mesh(me); bm.free()
beam_obj = addc("beam unit", me, [m_beam], "GN_TEMPLATES")

# emitting disc (laser spot on the mirror / on the building): r = 1 in XY facing +Z; strength per instance
m, t, N, L = nt_new("laser spot (instanced)")
em = N.new("ShaderNodeEmission"); L.new(inst_attr(N, "bcol", "Color"), em.inputs["Color"])
L.new(inst_attr(N, "epow"), em.inputs["Strength"])
out_surface(N, L, em.outputs[0]); m_spot = m
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=20, radius=1.0)
me = bpy.data.meshes.new("spot disc"); bm.to_mesh(me); bm.free()
disc_obj = addc("spot disc", me, [m_spot], "GN_TEMPLATES")

# building albedo as a face attribute, so the raycast knows what each beam lands on
ALB = [("insulation", 0.62), ("liner", 0.70), ("door", 0.62), ("slab", CONC_ALBEDO), ("frames", 0.10),
       ("purlins", 0.35), ("high bays", 0.03), ("exit", 0.5)]
for o in col_bld.objects:
    if o.type != "MESH":
        continue
    a_ = next((v for k_, v in ALB if k_ in o.name), 0.3)
    at = o.data.attributes.new("albedo", "FLOAT", "FACE")
    at.data.foreach_set("value", [a_] * len(o.data.polygons))

led_ob = next(o for o in UC["UNIT_BASE"].objects if o.name.startswith("LED pixels"))
m_led = next(sl.material for sl in led_ob.material_slots if sl.material and sl.material.name.startswith("WS2812B die"))
em_ = next(n for n in m_led.node_tree.nodes if n.type == "EMISSION")
a_ = m_led.node_tree.nodes.new("ShaderNodeAttribute"); a_.attribute_type = "INSTANCER"; a_.attribute_name = "ledcol"
m_led.node_tree.links.new(a_.outputs["Color"], em_.inputs["Strength"].node.inputs["Color"])
em_.inputs["Strength"].default_value = 170.0     # 1100 was set for exposure 0; the array shots run at +3.6 EV
for nm_ in ("UNIT_BASE", "UNIT_PAN", "UNIT_TILT", "GN_TEMPLATES"):
    bpy.context.view_layer.layer_collection.children[nm_].exclude = True
bpy.context.view_layer.layer_collection.children["HEAD"].exclude = True

# ------------------------------------------------------------------------------------------------ geometry nodes
ng = bpy.data.node_groups.new("V4 ring array", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
PARAMS = [  # name, type, default, min, max, description
    ("Count", "NodeSocketInt", NU, 1, 64, "units on the ring"),
    ("Radius", "NodeSocketFloat", RR, 0.5, 12.0, "ring radius (m)"),
    ("Mount Height", "NodeSocketFloat", DAIS_H + GZ, 0.0, 5.0, "mirror pivot above the slab (m)"),
    ("Place Jitter", "NodeSocketFloat", 0.012, 0.0, 0.1, "sloppy placement, m"),
    ("Yaw Jitter", "NodeSocketFloat", 2.5, 0.0, 20.0, "deg"),
    ("Aim", "NodeSocketFloat", 1.0, 0.0, 1.0, "1 = mirrors solve to the target ring, 0 = Pan/Tilt Base"),
    ("Target Radius", "NodeSocketFloat", 2.9, 0.0, 15.0, "aim ring radius (m)"),
    ("Target Height", "NodeSocketFloat", 4.2, 0.5, 20.0, "aim ring height (m)"),
    ("Toe", "NodeSocketFloat", 38.0, -180.0, 180.0, "deg, index-alternating, mirrored left/right"),
    ("Toe Spin", "NodeSocketFloat", 0.0, -180.0, 180.0, "deg added to every target angle (rotates the lattice)"),
    ("Pan Base", "NodeSocketFloat", 0.0, -360.0, 360.0, "deg relative to the base (Aim < 1)"),
    ("Tilt Base", "NodeSocketFloat", -60.0, -120.0, 120.0, "deg (Aim < 1)"),
    ("Pan Amp", "NodeSocketFloat", 0.0, 0.0, 180.0, "deg sine amplitude"),
    ("Pan Waves", "NodeSocketFloat", 1.0, -12.0, 12.0, "sine cycles round the ring (index phase)"),
    ("Pan Speed", "NodeSocketFloat", 0.0, -720.0, 720.0, "deg of phase per second"),
    ("Tilt Amp", "NodeSocketFloat", 0.0, 0.0, 90.0, "deg"),
    ("Tilt Waves", "NodeSocketFloat", 2.0, -12.0, 12.0, ""),
    ("Tilt Speed", "NodeSocketFloat", 0.0, -720.0, 720.0, ""),
    ("Odd Offset", "NodeSocketFloat", 0.0, -90.0, 90.0, "deg tilt added to odd-index units"),
    ("Projector Height", "NodeSocketFloat", 6.75, 1.0, 20.0, "beam source above each unit (m)"),
    ("Beam W", "NodeSocketFloat", 10.0, 0.0, 40.0, "optical W per beam"),
    ("Seed", "NodeSocketInt", 7, 0, 9999, ""),
]
for (nm_, ty, dv, mn, mx, ds) in PARAMS:
    s_ = ng.interface.new_socket(nm_, in_out="INPUT", socket_type=ty)
    s_.default_value = dv; s_.min_value = mn; s_.max_value = mx; s_.description = ds
NG, LG = ng.nodes, ng.links
gin = NG.new("NodeGroupInput"); gout = NG.new("NodeGroupOutput")
I = lambda nm_: gin.outputs[nm_]


def sock(n, name, out=False):
    ss = n.outputs if out else n.inputs
    for s_ in ss:
        if s_.name == name and s_.enabled:
            return s_
    raise KeyError(name)


def G(kind, ins=None, **props):
    n = NG.new(kind)
    for k_, v in props.items():
        setattr(n, k_, v)
    for k_, v in (ins or {}).items():
        s_ = sock(n, k_)
        if hasattr(v, "is_output"):
            LG.new(v, s_)
        else:
            s_.default_value = v
    return n


def M(op, a, b=None):
    return math_(NG, LG, op, a, b)


def V(op, a, b=None):
    n = NG.new("ShaderNodeVectorMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if hasattr(v, "is_output"):
            LG.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH") else n.outputs["Vector"]


def XYZ(x, y, z):
    n = NG.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((x, y, z)):
        if hasattr(v, "is_output"):
            LG.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def SEP(v):
    n = NG.new("ShaderNodeSeparateXYZ"); LG.new(v, n.inputs[0]); return n.outputs


def RND(dtype, mn, mx, seed_off):
    n = G("FunctionNodeRandomValue", data_type=dtype)
    for k_, v in (("Min", mn), ("Max", mx)):
        s_ = sock(n, k_)
        if hasattr(v, "is_output"):
            LG.new(v, s_)
        else:
            s_.default_value = v
    LG.new(M("ADD", I("Seed"), seed_off), sock(n, "Seed"))
    return sock(n, "Value", out=True)


RAD = math.pi / 180
circ = G("GeometryNodeMeshCircle", {"Vertices": I("Count"), "Radius": I("Radius")})
pts_ = G("GeometryNodeMeshToPoints", {"Mesh": circ.outputs[0]})
rot0 = G("GeometryNodeTransform", {"Geometry": pts_.outputs[0]})
sock(rot0, "Rotation").default_value = (0, 0, -math.pi / 2)            # index 0 at the front (-Y)
jit = RND("FLOAT_VECTOR", (-1, -1, 0), (1, 1, 0), 11)
setp = G("GeometryNodeSetPosition", {"Geometry": rot0.outputs[0],
                                     "Offset": V("ADD", V("MULTIPLY", jit, XYZ(I("Place Jitter"), I("Place Jitter"), 0.0)),
                                                 XYZ(0.0, 0.0, I("Mount Height")))})
PTS = setp.outputs[0]
idx = G("GeometryNodeInputIndex").outputs[0]
pos = G("GeometryNodeInputPosition").outputs[0]
px, py, pz = SEP(pos)[0], SEP(pos)[1], SEP(pos)[2]
phi = M("ARCTAN2", py, px)
yaw = M("ADD", M("SUBTRACT", phi, math.pi / 2), M("MULTIPLY", RND("FLOAT", -1.0, 1.0, 23), M("MULTIPLY", I("Yaw Jitter"), RAD)))
# index-based toe: alternate per unit, mirrored across the camera axis (front / back units go straight across)
alt = M("SUBTRACT", 1.0, M("MULTIPLY", 2.0, M("FLOORED_MODULO", idx, 2.0)))
side = M("MINIMUM", 1.0, M("MAXIMUM", -1.0, M("DIVIDE", px, 0.05)))
toe = M("MULTIPLY", M("MULTIPLY", alt, side), M("MULTIPLY", I("Toe"), RAD))
ta = M("ADD", M("ADD", M("ADD", phi, math.pi), toe), M("MULTIPLY", I("Toe Spin"), RAD))
T = XYZ(M("MULTIPLY", I("Target Radius"), M("COSINE", ta)), M("MULTIPLY", I("Target Radius"), M("SINE", ta)), I("Target Height"))
r_aim = V("NORMALIZE", V("SUBTRACT", T, pos))
dlean = RND("FLOAT_VECTOR", (-0.006, -0.006, 0), (0.006, 0.006, 0), 31)
dvec = V("NORMALIZE", V("ADD", dlean, (0, 0, -1)))
n_aim = V("NORMALIZE", V("SUBTRACT", r_aim, dvec))
nx, ny, nz_ = SEP(n_aim)[0], SEP(n_aim)[1], SEP(n_aim)[2]
pan_aim = M("ARCTAN2", nx, M("MULTIPLY", ny, -1.0))
tilt_aim = M("ARCSINE", M("MULTIPLY", nz_, -1.0))
# parametric layer: index-phase sine waves running in time + odd/even offset
tsec = G("GeometryNodeInputSceneTime").outputs["Seconds"]
frac_i = M("DIVIDE", idx, I("Count"))
tp = M("ADD", M("MULTIPLY", M("MULTIPLY", I("Pan Waves"), 2 * math.pi), frac_i), M("MULTIPLY", M("MULTIPLY", I("Pan Speed"), RAD), tsec))
tt = M("ADD", M("MULTIPLY", M("MULTIPLY", I("Tilt Waves"), 2 * math.pi), frac_i), M("MULTIPLY", M("MULTIPLY", I("Tilt Speed"), RAD), tsec))
pan_off = M("MULTIPLY", M("MULTIPLY", I("Pan Amp"), RAD), M("SINE", tp))
tilt_off = M("ADD", M("MULTIPLY", M("MULTIPLY", I("Tilt Amp"), RAD), M("SINE", tt)),
             M("MULTIPLY", M("FLOORED_MODULO", idx, 2.0), M("MULTIPLY", I("Odd Offset"), RAD)))
aimf = I("Aim")
pan_w = M("ADD", M("ADD", M("MULTIPLY", aimf, pan_aim),
                   M("MULTIPLY", M("SUBTRACT", 1.0, aimf), M("ADD", yaw, M("MULTIPLY", I("Pan Base"), RAD)))), pan_off)
tilt = M("ADD", M("ADD", M("MULTIPLY", aimf, tilt_aim), M("MULTIPLY", M("SUBTRACT", 1.0, aimf), M("MULTIPLY", I("Tilt Base"), RAD))), tilt_off)
# mirror normal from the final pose, reflected beam, does the beam land on the glass side
ct = M("COSINE", tilt)
nm = XYZ(M("MULTIPLY", ct, M("SINE", pan_w)), M("MULTIPLY", M("MULTIPLY", ct, M("COSINE", pan_w)), -1.0), M("MULTIPLY", M("SINE", tilt), -1.0))
rref = V("REFLECT", dvec, nm)
facing = G("FunctionNodeCompare", data_type="FLOAT", operation="GREATER_THAN")
LG.new(V("DOT_PRODUCT", nm, V("MULTIPLY", dvec, (-1, -1, -1))), sock(facing, "A"))
sock(facing, "B").default_value = 0.05
FACING = sock(facing, "Result", out=True)
# raycast to the building
bld = G("GeometryNodeCollectionInfo", {"Separate Children": False, "Reset Children": False}, transform_space="RELATIVE")
sock(bld, "Collection").default_value = col_bld
bldr = G("GeometryNodeRealizeInstances", {"Geometry": bld.outputs[0]})
alb_r = G("GeometryNodeInputNamedAttribute", data_type="FLOAT"); sock(alb_r, "Name").default_value = "albedo"
ray = G("GeometryNodeRaycast", {"Target Geometry": bldr.outputs[0], "Attribute": sock(alb_r, "Attribute", out=True),
                                "Source Position": V("ADD", pos, V("MULTIPLY", rref, (0.005, 0.005, 0.005))),
                                "Ray Direction": rref, "Ray Length": 80.0})
dist = sock(ray, "Hit Distance", out=True)
hitp = sock(ray, "Hit Position", out=True)
hitn = sock(ray, "Hit Normal", out=True)
albedo = sock(ray, "Attribute", out=True)
L_in = M("DIVIDE", M("SUBTRACT", I("Projector Height"), pz), M("MULTIPLY", SEP(dvec)[2], -1.0))
w_m = M("ADD", W0, M("MULTIPLY", L_in, DIV))
w_e = M("ADD", w_m, M("MULTIPLY", dist, DIV))
# palette by where the unit sits in frame: |sin phi| 1 = centre column (orange) -> blue -> purple at the sides
ramp = G("ShaderNodeValToRGB")
LG.new(M("ABSOLUTE", M("SINE", phi)), ramp.inputs[0])
cr_ = ramp.color_ramp; cr_.interpolation = "CONSTANT"
ORANGE, CYAN = srgb("#ff6a00"), srgb("#00c8ff")
LED_ORANGE, LED_CYAN = (1.0, 0.22, 0.0, 1), (0.0, 0.85, 1.0, 1)   # linear; a greener cyan so AgX does not push it violet
cr_.elements[0].position = 0.0; cr_.elements[0].color = CYAN
cr_.elements[1].position = 0.6; cr_.elements[1].color = ORANGE
BCOL = ramp.outputs["Color"]
# base LED ring in the complementary colour: orange-beam units glow cyan, cyan-beam units glow orange
ramp2 = G("ShaderNodeValToRGB"); LG.new(M("ABSOLUTE", M("SINE", phi)), ramp2.inputs[0])
c2 = ramp2.color_ramp; c2.interpolation = "CONSTANT"
c2.elements[0].position = 0.0; c2.elements[0].color = LED_ORANGE
c2.elements[1].position = 0.6; c2.elements[1].color = LED_CYAN
LEDCOL = ramp2.outputs["Color"]


def store(geo, name, val, dtype="FLOAT"):
    n = G("GeometryNodeStoreNamedAttribute", data_type=dtype, domain="POINT")
    LG.new(geo, sock(n, "Geometry")); sock(n, "Name").default_value = name
    LG.new(val, sock(n, "Value"))
    return n.outputs[0]


def euler_rot(e):
    n = G("FunctionNodeEulerToRotation"); LG.new(e, sock(n, "Euler")); return n.outputs[0]


def align_z(vec):
    n = G("FunctionNodeAlignRotationToVector", axis="Z"); LG.new(vec, sock(n, "Vector")); return n.outputs[0]


def coll_inst(cname):
    n = G("GeometryNodeCollectionInfo", {"Separate Children": False, "Reset Children": False}, transform_space="ORIGINAL")
    sock(n, "Collection").default_value = UC[cname]
    return n.outputs[0]


def obj_inst(ob):
    n = G("GeometryNodeObjectInfo", {"As Instance": True}, transform_space="ORIGINAL")
    sock(n, "Object").default_value = ob
    return sock(n, "Geometry", out=True)


def iop(points, inst, rot, scale=None, sel=None):
    n = G("GeometryNodeInstanceOnPoints")
    LG.new(points, sock(n, "Points")); LG.new(inst, sock(n, "Instance")); LG.new(rot, sock(n, "Rotation"))
    if scale is not None:
        if hasattr(scale, "is_output"):
            LG.new(scale, sock(n, "Scale"))
        else:
            sock(n, "Scale").default_value = scale
    if sel is not None:
        LG.new(sel, sock(n, "Selection"))
    return n.outputs[0]


parts = []
parts.append(iop(PTS, coll_inst("UNIT_BASE"), euler_rot(XYZ(0.0, 0.0, yaw))))
UC["UNIT_BASE"].objects.unlink(led_ob); UC["GN_TEMPLATES"].objects.link(led_ob)
parts.append(iop(store(PTS, "ledcol", LEDCOL, "FLOAT_COLOR"), obj_inst(led_ob), euler_rot(XYZ(0.0, 0.0, yaw))))
parts.append(iop(PTS, coll_inst("UNIT_PAN"), euler_rot(XYZ(0.0, 0.0, pan_w))))
parts.append(iop(PTS, coll_inst("UNIT_TILT"), euler_rot(XYZ(tilt, 0.0, pan_w))))
# incoming beams (z = 0 at the mirror, z = 1 at the projector)
g_in = store(PTS, "bcol", BCOL, "FLOAT_COLOR")
for nm_, val in (("w0", w_m), ("w1", W0), ("sx", M("MULTIPLY", w_m, 2.0)), ("bpow", I("Beam W"))):
    g_in = store(g_in, nm_, val if hasattr(val, "is_output") else M("ADD", val, 0.0))
sxi = M("MULTIPLY", w_m, 2.0)
parts.append(iop(g_in, obj_inst(beam_obj), align_z(V("MULTIPLY", dvec, (-1, -1, -1))), XYZ(sxi, sxi, L_in)))
# reflected beams to the hit point (only where the beam lands on the glass side)
g_out = store(PTS, "bcol", BCOL, "FLOAT_COLOR")
for nm_, val in (("w0", w_m), ("w1", w_e), ("sx", M("MULTIPLY", w_e, 2.0)), ("bpow", M("MULTIPLY", I("Beam W"), 0.9))):
    g_out = store(g_out, nm_, val)
sxo = M("MULTIPLY", w_e, 2.0)
parts.append(iop(g_out, obj_inst(beam_obj), align_z(rref), XYZ(sxo, sxo, M("SUBTRACT", dist, 0.003)), FACING))
# hot spot on the mirror (0.1 % scatter of the beam, Lambertian disc r 1.2 mm)
r_ms = 0.0012
g_ms = store(PTS, "bcol", BCOL, "FLOAT_COLOR")
g_ms = store(g_ms, "epow", M("DIVIDE", M("MULTIPLY", I("Beam W"), 0.001), math.pi * r_ms * r_ms))   # strength = W/m2
g_ms = G("GeometryNodeSetPosition", {"Geometry": g_ms, "Offset": V("MULTIPLY", nm, (0.0001, 0.0001, 0.0001))}).outputs[0]
parts.append(iop(g_ms, obj_inst(disc_obj), align_z(nm), (r_ms, r_ms, r_ms)))
# termination: the beam's footprint on the building re-emits albedo x power (Lambertian)
flip = G("FunctionNodeCompare", data_type="FLOAT", operation="GREATER_THAN")
LG.new(V("DOT_PRODUCT", hitn, rref), sock(flip, "A")); sock(flip, "B").default_value = 0.0
sgn = M("SUBTRACT", 1.0, M("MULTIPLY", 2.0, sock(flip, "Result", out=True)))
nout = V("MULTIPLY", hitn, XYZ(sgn, sgn, sgn))
r_t = M("MULTIPLY", w_e, 1.3)
g_t = store(PTS, "bcol", BCOL, "FLOAT_COLOR")
g_t = store(g_t, "epow", M("DIVIDE", M("MULTIPLY", M("MULTIPLY", I("Beam W"), 0.9), albedo),
                           M("MULTIPLY", math.pi, M("MULTIPLY", r_t, r_t))))
g_t = G("GeometryNodeSetPosition", {"Geometry": g_t, "Position": V("ADD", hitp, V("MULTIPLY", nout, (0.003, 0.003, 0.003)))}).outputs[0]
hit_ok = G("FunctionNodeBooleanMath", operation="AND")
LG.new(FACING, hit_ok.inputs[0]); LG.new(sock(ray, "Is Hit", out=True), hit_ok.inputs[1])
parts.append(iop(g_t, obj_inst(disc_obj), align_z(nout), XYZ(r_t, r_t, r_t), hit_ok.outputs[0]))
join = G("GeometryNodeJoinGeometry")
for p_ in parts:
    LG.new(p_, join.inputs[0])
LG.new(join.outputs[0], gout.inputs[0])

me = bpy.data.meshes.new("array host")
arr = bpy.data.objects.new("V4 RING ARRAY (geometry nodes)", me); col_venue.objects.link(arr)
mod = arr.modifiers.new("V4 ring array", "NODES"); mod.node_group = ng
for nm_, tpe, dv, *_ in PARAMS:
    pass
bpy.context.view_layer.update()
# python mirror of the default cue, for camera focus only
units = [dict(pos=Vector((RR * math.cos(math.radians(-90 + 360 * k / NU)), RR * math.sin(math.radians(-90 + 360 * k / NU)),
                          DAIS_H + GZ))) for k in range(NU)]
# ------------------------------------------------------------------------------------------------ camera
SHOTS = {
    "array_hero": ((0.40, -8.6, 1.65), (0.0, 0.3, 2.05), 35.0, 1.2, (2160, 2160), "35 mm f/1.2", None),
    "array_detail": ((0.50, -3.62, 0.40), (0.02, -2.52, DAIS_H + 0.215), 50.0, 1.2, (1728, 2160), "50 mm f/1.2", 0),
}
pos, look, fl, fs, res, lens, fu = SHOTS[SHOT]
cd = bpy.data.cameras.new("A7S III " + lens)
cd.lens = fl; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 23.8; cd.sensor_width = 35.6
cd.dof.use_dof = True; cd.dof.aperture_fstop = fs; cd.dof.aperture_blades = 11
cam = bpy.data.objects.new("camera " + SHOT, cd); col_venue.objects.link(cam)
cam.location = pos
cam.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
cam.rotation_euler.y += math.radians(0.5)
sc.camera = cam
if fu is None:
    cd.dof.focus_distance = (Vector((0, 0, 0.4)) - Vector(pos)).length * 0.93     # the front arc of the ring
else:
    fp = units[fu]["pos"]
    cd.dof.focus_distance = (fp - Vector(pos)).length
print(f"shot {SHOT}: focus {cd.dof.focus_distance:.2f} m")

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
