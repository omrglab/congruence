"""Wear on the ring platform. Run inside Blender after ring_platform.py; textures come from textures/make_platform_wear.py.
Lays the painted wear maps on deck and fins in real millimetres (UV layer 'wear') and cuts small real chips into the edges, raw plywood inside."""
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix, noise
D = bpy.data; T = "C:/Congruence/viz/textures/"; J = json.load(open(T + "fin_outline.json")); R = np.random.default_rng(77); col = D.collections["RING PLATFORM"]
TOP, TH_, R0 = .95, .0508, 2.05; BOT = TOP - TH_
for o in [o for o in D.objects if o.name.startswith("cutter chips")]: D.objects.remove(o, do_unlink=True)

def worn(name, key):
    m = D.materials.get(name) or D.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = lambda k: t.nodes.new("ShaderNode" + k); out, p, uv = N("OutputMaterial"), N("BsdfPrincipled"), N("UVMap"); uv.uv_map = "wear"; t.links.new(p.outputs[0], out.inputs["Surface"])
    def img(k, cs):
        n = N("TexImage"); f = f"wear_{key}_{k}.png"; n.image = D.images.get(f) or D.images.load(T + f); n.image.reload(); n.image.colorspace_settings.name = cs; t.links.new(uv.outputs[0], n.inputs[0]); return n
    t.links.new(img("kd", "sRGB").outputs[0], p.inputs["Base Color"]); t.links.new(img("rough", "Non-Color").outputs[0], p.inputs["Roughness"])
    b = N("Bump"); b.inputs["Distance"].default_value = .004; t.links.new(img("height", "Non-Color").outputs[0], b.inputs["Height"]); t.links.new(b.outputs[0], p.inputs["Normal"]); m["wear"] = key; return m
deckm, finm = worn("platform paint, worn (deck)", "deck"), worn("platform paint, worn (fins)", "fins")
ply = D.materials.get("raw plywood (chips)") or D.materials.new("raw plywood (chips)"); ply.use_nodes = True; q = next(n for n in ply.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); q.inputs["Base Color"].default_value = (.27, .185, .105, 1); q.inputs["Roughness"].default_value = .8
def skin(o, m):
    me = o.data; me.materials.clear(); me.materials.append(m); me.materials.append(ply); return me.uv_layers.get("wear") or me.uv_layers.new(name="wear")

# ---- deck: x = angle, y = across inner edge, top, outer edge ----
DW, DH = 15708, 1002
for j in range(8):
    o = D.objects[f"ring deck {j}"]; uv = skin(o, deckm); me = o.data; mid = math.radians(11.25 + 45 * j + 22.5)
    for f in me.polygons:
        n = f.normal; r_ = math.hypot(f.center.x, f.center.y); rad = (n.x * f.center.x + n.y * f.center.y) / r_
        for li in f.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co; a = mid + (math.atan2(c.y, c.x) - mid + math.pi) % (2 * math.pi) - math.pi; r = math.hypot(c.x, c.y)
            if abs(n.z) > .7: v = 51 + (r - R0) * 1000; a += 2 if n.z < 0 else 0
            elif abs(rad) < .5: v = 51 + (r - R0) * 1000; a += (c.z - TOP) / 2.5                                     # ends at a joint
            else: v = 951 + (TOP - c.z) * 1000 if rad > 0 else 51 - (TOP - c.z) * 1000
            uv.data[li].uv = (a / (2 * math.pi), min(max(v, .5), DH - .5) / DH)
# ---- fins: two side views and two edge strips each ----
FW, FH, TWD, THT, LW, SH = 6720, 3964, 840, 900, 1300, 52; ed = {}
for k, name in enumerate(("left", "right")): p = np.array(J[name]); ed[k] = (p, np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))] * 1000)
def side_uv(t, r, z): return ((t % 8) * TWD + 5 + (r - J["rf0"]) * 1000) / FW, ((t // 8) * THT + min(max(z * 1000, .5), 899)) / FH
for k in range(16):
    o = D.objects[f"fin {k:02d}"]; uv = skin(o, finm); me = o.data
    for f in me.polygons:
        cs = [me.vertices[me.loops[li].vertex_index].co for li in f.loop_indices]; e = None
        if abs(f.normal.y) < .7:
            for w, (p, s) in ed.items():
                i = [int(np.hypot(p[:, 0] - c.x, p[:, 1] - c.z).argmin()) for c in cs]
                if all(math.hypot(p[a, 0] - c.x, p[a, 1] - c.z) < 1e-4 for a, c in zip(i, cs)) and len(set(i)) == 2: e = (w, i, s)
        for q_, li in enumerate(f.loop_indices):
            c = cs[q_]
            if e: t = 2 * k + e[0]; uv.data[li].uv = (((t % 5) * LW + e[2][e[1][q_]]) / FW, (4 * THT + (t // 5) * SH + (c.y + .0254) * 1000) / FH)
            else: uv.data[li].uv = side_uv(2 * k + (f.normal.y > 0), c.x, c.z)

# ---- real chips: rough lumps cut out of the edges, raw ply inside ----
def lump(bm, c, along, a, b, d):
    """a long, b wide, d deep; 'along' = direction of the edge"""
    vs = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)["verts"]; z = Vector(along).normalized(); x = z.orthogonal().normalized(); M = Matrix((x, z.cross(x), z)).transposed(); s = Vector(R.uniform(-50, 50, 3))
    for v in vs: k = 1 + .38 * noise.noise(v.co * 1.7 + s) + .15 * noise.noise(v.co * 5 + s); v.co = Vector(c) + M @ Vector((v.co.x * b * k, v.co.y * d * k, v.co.z * a * k))
def cut(o, bm, k):
    me = D.meshes.new("cutter chips"); bm.to_mesh(me); bm.free(); me.materials.append(deckm); me.materials.append(ply); me.uv_layers.new(name="wear")
    for f in me.polygons: f.material_index = 1
    c = D.objects.new(f"cutter chips {k}", me); col.objects.link(c); c.matrix_world = o.matrix_world.copy(); c.hide_render = True; c.hide_viewport = True; c.display_type = "WIRE"
    b = o.modifiers.get("chips") or o.modifiers.new("chips", "BOOLEAN"); b.object = c; b.operation = "DIFFERENCE"; b.solver = "EXACT"
    i = o.modifiers.find("normals")
    if i >= 0: o.modifiers.move(i, len(o.modifiers) - 1)                       # fix the shading after the cuts, or soft dark smears spread from every chip
n = 0
for j in range(8):
    o = D.objects[f"ring deck {j}"]; bm = bmesh.new(); a0, a1 = math.radians(11.25 + 45 * j), math.radians(56.25 + 45 * j)
    spots = [(R.uniform(a0 + .03, a1 - .03), R.choice([2.95, 2.95, 2.05]), R.choice([TOP, TOP, BOT])) for _ in range(int(R.integers(2, 5)))] + [(a + s * R.uniform(.0, .004), 2.95, z) for a, s in ((a0, 1), (a1, -1)) for z in (TOP, BOT) if R.random() < .45]
    for a, r, z in spots: k = R.uniform(.5, 1); lump(bm, (r * math.cos(a), r * math.sin(a), z), (-math.sin(a), math.cos(a), 0), .013 * k, .0042 * k, .0042 * k); n += 1
    cut(o, bm, f"deck {j}")
for k in range(16):
    o = D.objects[f"fin {k:02d}"]; bm = bmesh.new(); m_ = 0
    for _ in range(int(R.integers(1, 4))):
        w = int(R.integers(0, 2)); p, s = ed[w]; i = int(R.choice([R.integers(1, len(p) - 1), R.integers(1, 8) if w else len(p) - 1 - R.integers(1, 8)])); g = p[i + 1 if i + 1 < len(p) else i] - p[i - 1]; q_ = R.uniform(.5, 1)
        lump(bm, (p[i, 0], R.choice([-1, 1]) * .0254, p[i, 1]), (g[0], 0, g[1]), .013 * q_, .0040 * q_, .0040 * q_); n += 1
    cut(o, bm, f"fin {k:02d}")
bpy.context.view_layer.update(); print("chips cut", n)
