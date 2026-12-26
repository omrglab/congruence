"""Put every light source in the scene on one physical basis, no boosts (run inside Blender). Safe to rerun.

Sources: the scan laser, the units' LED strips. Nothing else emits (world black, no lamps).
- laser: LASER_W total (engineering's 40 W; the 40 W / 8 W conflict in specs.md is still open), shared by Count beams
- beams: single scattering of a Gaussian beam in the SAME haze as the room, Henyey-Greenstein phase, 1.2 mrad full angle
- terminations: diffuse spot, radiance = power * albedo / (pi * area)
- mirrors: 0.1 % scatter, same formula; 90 % reflectance; haze loss on the way to the wall
"""
import bpy, math

D = bpy.data
LASER_W = 40.0
HAZE = 0.020          # extinction per metre at density 1 (scene mean about 0.01/m: light theatrical haze)
HAZE_ALBEDO, HG_G = 0.95, 0.65
MISS_MIN, MISS_MAX = 0.002, 0.010          # how far each bounce passes from the crossing point, m

ob = D.objects["V4 RING ARRAY (geometry nodes)"]
md = next(m for m in ob.modifiers if m.type == "NODES")
g = md.node_group
N, L = g.nodes, g.links


def sock(name, **kw):
    s = next((i for i in g.interface.items_tree if i.name == name and getattr(i, "in_out", "") == "INPUT"), None)
    if s is None:
        s = g.interface.new_socket(name, in_out="INPUT", socket_type=kw.get("t", "NodeSocketFloat"))
        if "d" in kw:
            s.default_value = kw["d"]
    return s


def setv(name, v):
    getattr(md.properties.inputs, sock(name).identifier).value = v


def getv(name):
    return getattr(md.properties.inputs, sock(name).identifier).value


# ---- laser power and spots ----
setv("Beam W", LASER_W / getv("Count"))
N["Math.090"].inputs[1].default_value = math.pi * math.pi * 0.0012 ** 2        # mirror spot: pi * area
N["Math.097"].inputs[1].default_value = math.pi ** 2                           # termination: was pi (3.14x too bright)
for n in ("Math.094",):
    k = next(i for i in N[n].inputs if not i.is_linked and i.enabled)
    k.default_value = 0.90 * math.exp(-0.0095 * 12.6)                          # mirror loss, then haze loss over the path

# ---- aim error: the bounce passes MISS_MIN..MISS_MAX from the target ----
sock("Aim Miss Min", d=MISS_MIN); sock("Aim Miss Max", d=MISS_MAX)
if "miss add" not in N:
    aim = N["Vector Math.002"]; outs = [l.to_socket for l in L if l.from_node == aim]
    gi = next(n for n in N if n.type == "GROUP_INPUT")
    idx = N.new("GeometryNodeInputIndex")
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"
    vi = [i for i in rv.inputs if i.type == "VECTOR"]; vi[0].default_value = (-1, -1, -1); vi[1].default_value = (1, 1, 1)
    rl = N.new("FunctionNodeRandomValue"); rl.data_type = "FLOAT"
    fi = [i for i in rl.inputs if i.type == "VALUE" and i.enabled]
    L.new(gi.outputs["Aim Miss Min"], fi[0]); L.new(gi.outputs["Aim Miss Max"], fi[1])
    for r, sd in ((rv, 71), (rl, 72)):
        L.new(idx.outputs[0], next(i for i in r.inputs if i.name == "ID"))
        next(i for i in r.inputs if i.name == "Seed").default_value = sd
    def vm(op, a, b=None):
        n = N.new("ShaderNodeVectorMath"); n.operation = op; L.new(a, n.inputs[0])
        if b is not None:
            L.new(b, n.inputs["Scale"] if op == "SCALE" else n.inputs[1])
        return n
    cr = vm("CROSS_PRODUCT", aim.outputs[0], next(o for o in rv.outputs if o.enabled))
    sc = vm("SCALE", vm("NORMALIZE", cr.outputs[0]).outputs[0], next(o for o in rl.outputs if o.enabled))
    add = vm("ADD", aim.outputs[0], sc.outputs[0]); add.name = "miss add"
    for s in outs:
        L.new(add.outputs[0], s)
setv("Aim Miss Min", MISS_MIN); setv("Aim Miss Max", MISS_MAX)

# ---- haze: one coefficient for the room volume and the beams ----
hz = D.objects["haze volume"].data.materials[0].node_tree
k = next(n for n in hz.nodes if n.type == "MATH")
next(i for i in k.inputs if not i.is_linked and i.enabled).default_value = HAZE
pv = next(n for n in hz.nodes if n.type == "PRINCIPLED_VOLUME")
pv.inputs["Anisotropy"].default_value = HG_G; pv.inputs["Color"].default_value = (HAZE_ALBEDO,) * 3 + (1,)

t = D.materials["laser beam (instanced)"].node_tree
kb = next(i for i in t.nodes["Math.012"].inputs if not i.is_linked and i.enabled)
kb.default_value = HAZE * HAZE_ALBEDO * (2 / math.pi) / (4 * math.pi)          # sigma_s * 2P/(pi w^2) / 4pi
if "HG" not in t.nodes:
    em = next(n for n in t.nodes if n.type == "EMISSION"); src = em.inputs["Strength"].links[0].from_socket
    def m(op, a, b=None):
        n = t.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: t.links.new(v, n.inputs[i])
        return n.outputs[0]
    tr = t.nodes.new("ShaderNodeVectorTransform"); tr.vector_type = "VECTOR"; tr.convert_from = "OBJECT"; tr.convert_to = "WORLD"
    tr.inputs[0].default_value = (0, 0, 1)
    nz = t.nodes.new("ShaderNodeVectorMath"); nz.operation = "NORMALIZE"; t.links.new(tr.outputs[0], nz.inputs[0])
    dt = t.nodes.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; t.links.new(nz.outputs[0], dt.inputs[0])
    t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Incoming"], dt.inputs[1])
    at = {n.attribute_name: n for n in t.nodes if n.type == "ATTRIBUTE"}
    fac = lambda a: next(o for o in at[a].outputs if o.name in ("Factor", "Fac"))
    sgn = m("SIGN", m("SUBTRACT", fac("w1"), fac("w0")))                       # light travels toward the wider end
    cos = m("MULTIPLY", dt.outputs["Value"], sgn)
    den = m("POWER", m("SUBTRACT", 1 + HG_G ** 2, m("MULTIPLY", cos, 2 * HG_G)), 1.5)
    ph = m("DIVIDE", 1 - HG_G ** 2, den); ph.node.name = "HG"
    t.links.new(m("MULTIPLY", src, ph), em.inputs["Strength"])

# ---- wall reflectances the termination spots read (new wall meshes had none) ----
for o in D.collections["BUILDING"].objects:
    v = next((a for key, a in (("insulation", 0.63), ("liner", 0.58), ("slab", 0.17), ("columns", 0.10), ("girts", 0.35)) if key in o.name), None)
    if v and o.type == "MESH":
        a = o.data.attributes.get("albedo") or o.data.attributes.new("albedo", "FLOAT", "FACE")
        a.data.foreach_set("value", [v] * len(o.data.polygons))

# ---- LED optics ----
# base ring: light only gets out by diffusing through the printed ring (no straight-through shortcut)
t = D.materials["PETG light_ring__PETG_translucent"].node_tree
for l in list(t.links):
    if l.from_node.type == "LIGHT_PATH":
        s = l.to_socket; t.links.remove(l); s.default_value = 0.0
# Cycles cannot sample LEDs 2 mm behind a diffuser without noise or clamping losses, so the ring's outer face
# emits the flux the strip delivers through it: strip watts * RING_T, spread over the face. The strip itself is then off.
RING_W, RING_T = 1.97, 0.50        # full-channel optical W (5 W electrical cap, idle), transmission of 1.8 mm PETG: estimates
ring = D.objects["light ring (PETG translucent)"]; me = ring.data; sc2 = ring.scale.x ** 2
lit = [abs(p.normal.z) < 0.5 and p.normal.x * p.center.x + p.normal.y * p.center.y > 0.5 * math.hypot(p.center.x, p.center.y)
       and max(abs(p.center.x), abs(p.center.y)) > 0.0845 / ring.scale.x for p in me.polygons]
area = sum(p.area for p, k_ in zip(me.polygons, lit) if k_) * sc2
la = me.attributes.get("lit") or me.attributes.new("lit", "FLOAT", "FACE"); la.data.foreach_set("value", [float(x) for x in lit])
if "ring emit" not in t.nodes:
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
    e = t.nodes.new("ShaderNodeEmission"); e.name = "ring emit"; ad = t.nodes.new("ShaderNodeAddShader")
    c1 = t.nodes.new("ShaderNodeAttribute"); c1.attribute_type = "INSTANCER"; c1.attribute_name = "ledcol"
    c2 = t.nodes.new("ShaderNodeAttribute"); c2.attribute_name = "lit"
    mu = t.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.name = "ring L"
    t.links.new(c2.outputs[2], mu.inputs[0]); t.links.new(mu.outputs[0], e.inputs[1]); t.links.new(c1.outputs[0], e.inputs[0])
    t.links.new(src, ad.inputs[0]); t.links.new(e.outputs[0], ad.inputs[1]); t.links.new(ad.outputs[0], out.inputs["Surface"])
t.nodes["ring L"].inputs[1].default_value = RING_W * RING_T / (math.pi * area)
next(n for n in D.materials["WS2812B die (emitting)"].node_tree.nodes if n.type == "EMISSION").inputs["Strength"].default_value = 0
L.new(N["Store Named Attribute"].outputs[0], N["Instance on Points"].inputs["Points"])      # base parts can read ledcol
bpy.context.scene.cycles.sample_clamp_indirect = 0; bpy.context.scene.cycles.sample_clamp_direct = 0    # clamping discards real light
print("ring lit area cm2 %.1f, radiance %.1f" % (area * 1e4, t.nodes["ring L"].inputs[1].default_value))
# arm windows: 3 mm clear pane, 92 % straight through for lighting rays; refraction for the camera
for o in D.objects:
    if "window (clear PETG)" in o.name:
        o.visible_shadow = True
t = D.materials["clear PETG window (printed)"].node_tree
if "pane" not in t.nodes:
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
    lp = t.nodes.new("ShaderNodeLightPath"); mx = t.nodes.new("ShaderNodeMixShader"); mx.name = "pane"
    tb = t.nodes.new("ShaderNodeBsdfTransparent"); tb.inputs[0].default_value = (0.92, 0.92, 0.92, 1)
    a = t.nodes.new("ShaderNodeMath"); a.operation = "MAXIMUM"; b = t.nodes.new("ShaderNodeMath"); b.operation = "MAXIMUM"
    t.links.new(lp.outputs["Is Shadow Ray"], a.inputs[0]); t.links.new(lp.outputs["Is Diffuse Ray"], a.inputs[1])
    t.links.new(a.outputs[0], b.inputs[0])
    vs = next((o for o in lp.outputs if "Volume" in o.name), None)
    if vs: t.links.new(vs, b.inputs[1])
    t.links.new(b.outputs[0], mx.inputs[0]); t.links.new(src, mx.inputs[1]); t.links.new(tb.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], out.inputs["Surface"])

bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs["Strength"].default_value = 0
ob.update_tag()
print("beam W %.2f x %d, lamps: %s" % (getv("Beam W"), getv("Count"), [o.name for o in D.objects if o.type == "LIGHT"]))
