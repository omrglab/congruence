# After setup.py. Materials, placement, lights, camera. Light units: 1 W/sr/m2 of the LuxCore room = K in Unreal, so both pictures can be laid over each other.
import sys; sys.path.insert(0, "C:/Congruence/viz/luxcore"); import brightness
K = 1000.0; EXPO = -3.0;      # Unreal value / K = LuxCore value (since the RawLight material; EXPO no longer changes the numbers)
MAP = "/Game/C/maps/show"
if EL.does_asset_exist(MAP): unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
else: unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level(MAP, False)          # a plain level: the default "open world" type crashes when saved from a script
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); LC = unreal.LinearColor
def con(*S):
    for s in S: unreal.SystemLibrary.execute_console_command(w, s)
HAVE = {x.get_actor_label(): x for x in AS.get_all_level_actors()}; FRESH = "room_deck" not in HAVE      # second run: everything is updated in place (deleting materials in use takes minutes). After a change to master(): delete Content/C/mat and Content/C/maps with the editor closed
def master(n, tex=False, vcol=False, glass=False, bake=False):
    if EL.does_asset_exist("/Game/C/mat/" + n): return unreal.load_asset("/Game/C/mat/" + n)
    m = AT.create_asset(n, "/Game/C/mat", unreal.Material, unreal.MaterialFactoryNew()); E = lambda c, y: ml.create_material_expression(m, c, -500, y)
    def P(k, v, y): e = E(unreal.MaterialExpressionScalarParameter, y); e.set_editor_property("parameter_name", k); e.set_editor_property("default_value", v); return e
    def C(k, v, y): e = E(unreal.MaterialExpressionVectorParameter, y); e.set_editor_property("parameter_name", k); e.set_editor_property("default_value", LC(*v, 1)); return e
    def T(k, y, d, st): e = E(unreal.MaterialExpressionTextureSampleParameter2D, y); e.set_editor_property("parameter_name", k); e.set_editor_property("texture", unreal.load_asset("/Game/C/tex/" + d)); e.set_editor_property("sampler_type", st); return e
    m.set_editor_property("two_sided", True)                       # roof lining and side walls face outwards
    if bake:                                                      # light of the LED chips from bake_leds.py: (vertex colour)^2 x TOP x chip radiance x colour of this unit (custom primitive data 0-2, set per placed part)
        vc = E(unreal.MaterialExpressionVertexColor, 700); sq = E(unreal.MaterialExpressionMultiply, 750); tp = E(unreal.MaterialExpressionMultiply, 800); fi = E(unreal.MaterialExpressionMultiply, 850); L_ = C("Led", (0, 0, 0), 900); L_.set_editor_property("use_custom_primitive_data", True); L_.set_editor_property("primitive_data_index", 0)
        for a_, b_, i_ in ((vc, sq, "A"), (vc, sq, "B"), (sq, tp, "A"), (P("Top", 0, 950), tp, "B"), (tp, fi, "A"), (L_, fi, "B")): ml.connect_material_expressions(a_, "", b_, i_)
        ml.connect_material_property(fi, "", MP.MP_EMISSIVE_COLOR)
    else: ml.connect_material_property(C("Emit", (0, 0, 0), 600), "", MP.MP_EMISSIVE_COLOR)
    if tex:
        ml.connect_material_property(T("KD", 0, "slab_kd", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), "RGB", MP.MP_BASE_COLOR); ml.connect_material_property(T("RO", 200, "slab_rough", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), "R", MP.MP_ROUGHNESS)
    else:
        ml.connect_material_property(E(unreal.MaterialExpressionVertexColor, 0) if vcol else C("Color", (.3, .3, .3), 0), "", MP.MP_BASE_COLOR); ml.connect_material_property(P("Rough", .5, 200), "", MP.MP_ROUGHNESS)
    ml.connect_material_property(P("Metal", 0, 300), "", MP.MP_METALLIC); ml.connect_material_property(P("Spec", .5, 400), "", MP.MP_SPECULAR)
    if glass: m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); ml.connect_material_property(P("Opac", .06, 500), "", MP.MP_OPACITY)
    ml.recompile_material(m); return m
for f in ("slab_rough", "slab_spec", "wear_deck_rough", "wear_fins_rough"):
    t = unreal.load_asset("/Game/C/tex/" + f); t.set_editor_property("srgb", False); t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
MA = dict(plain=master("Plain"), tex=master("Tex", tex=True), vcol=master("VCol", vcol=True), glass=master("Glass", glass=True), led=master("PlainLed", bake=True)); BK = json.load(open(R_ + "import/bake.json")); MI = {}
def inst(n, base, col=None, emit=None, tex=None, **k):
    i = unreal.load_asset("/Game/C/mat/" + n) if EL.does_asset_exist("/Game/C/mat/" + n) else AT.create_asset(n, "/Game/C/mat", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ml.set_material_instance_parent(i, MA[base])
    if col: ml.set_material_instance_vector_parameter_value(i, "Color", LC(*col, 1))
    if emit: ml.set_material_instance_vector_parameter_value(i, "Emit", LC(*emit, 1))
    for a, b in (tex or {}).items(): ml.set_material_instance_texture_parameter_value(i, a, unreal.load_asset("/Game/C/tex/" + b))
    for a, b in k.items(): ml.set_material_instance_scalar_parameter_value(i, a, b)
    ml.update_material_instance(i); return i
for k, m in LAY["mats"].items():
    n = m["name"]; me = m.get("metal") or 0; ro = m.get("rough"); ro = ro if ro is not None else (.35 if me > .5 else .52)
    if n == "first-surface mirror": MI[k] = inst(k, "plain", (.9, .9, .9), Rough=0, Metal=1)
    elif "slab" in n: MI[k] = inst(k, "tex", tex=dict(KD="slab_kd", RO="slab_rough"), Spec=.16)
    elif m.get("wear"): MI[k] = inst(k, "tex", tex=dict(KD="wear_%s_kd" % m["wear"], RO="wear_%s_rough" % m["wear"]))
    elif n in ("WMP vinyl insulation facing", "white liner panel"): MI[k] = inst(k, "vcol", Rough=.4)
    elif (m.get("trans") or 0) > .5: MI[k] = inst(k, "glass", (.9, .9, .9), Rough=ro)
    elif "light_ring" in n: MI[k] = inst(k, "plain", (.4, .4, .39), Rough=.3)
    else: MI[k] = inst(k, "plain", m.get("kd") or (.3, .3, .3), Rough=ro, Metal=me)
# ---- place ----
def xf(M): c = lambda j: V(M[0][j], -M[1][j], M[2][j]); r = unreal.MathLibrary.make_rotation_from_axes(c(0), V(-M[0][1], M[1][1], -M[2][1]), c(2)); return V(M[0][3] * 100, -M[1][3] * 100, M[2][3] * 100), r
def place(mesh, M=None, over=None, lab=None):
    a = HAVE.get(lab or mesh) or AS.spawn_actor_from_object(unreal.load_asset("/Game/C/mesh/" + mesh), V(0, 0, 0)); a.set_actor_label(lab or mesh); c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
    if M: p, r = xf(M); a.set_actor_location_and_rotation(p, r, False, False)
    for i, s in enumerate(c.static_mesh.static_materials): n = str(s.material_slot_name); m_ = (over or {}).get(n) or MI[n]; c.get_material(i) == m_ or c.set_material(i, m_)
    return a
ID = lambda n: next(k for k, m in LAY["mats"].items() if m["name"] == n); D1, D2, WN = ID("panel LED die (ledcol)"), ID("WS2812B die (emitting)"), ID("clear PETG window (printed)"); UN = {}
OV = [{D1: inst("dieA%d" % k, "plain", (0, 0, 0), [K * brightness.PANEL * c for c in L]), D2: inst("dieB%d" % k, "plain", (0, 0, 0), [K * brightness.DIE * c for c in L])} for k, L in enumerate(LAY["led"])]
GL = inst("arm_window", "glass", (0, 0, 0), [0, 0, 0], Rough=.05, Opac=.08); LM = {}      # clear: 92 % of the light through each face, as in the stills
def lit(u, n):                                      # material of a mesh with stored LED light
    if (u, n) not in LM:
        m = LAY["mats"][n]; me = m.get("metal") or 0; ro = m.get("rough"); ring = "light_ring" in m["name"]; LM[(u, n)] = inst("led_%s_%s" % (u, n), "led", (.4, .4, .39) if ring else m.get("kd") or (.3, .3, .3), Rough=.3 if ring else ro if ro is not None else (.35 if me > .5 else .52), Metal=me, Top=BK[u]["top"])
    return LM[(u, n)]
for r in LAY["room"]: place(r)
for u in LAY["units"]:
    b = u["mesh"] in BK; own = {n: lit(u["mesh"], n) for n in {str(s.material_slot_name) for s in unreal.load_asset("/Game/C/mesh/" + u["mesh"]).static_materials} if not (LAY["mats"][n].get("trans") or 0) > .5 and LAY["mats"][n]["name"] != "first-surface mirror"} if b else {}
    for k in range(16):
        a = UN[(u["mesh"], k)] = place(u["mesh"], u["M"][k], {**own, **OV[k], WN: GL}, "%s_%02d" % (u["mesh"], k))
        if b: q = brightness.DIE if u["mesh"] == "unit_4" else brightness.PANEL; a.static_mesh_component.set_default_custom_primitive_data_vector3(0, V(*[K * q * c for c in LAY["led"][k]]))
print("PLACED", len(UN), round(time.time() - t0, 1))
# ---- lights ----
brightness_beam = .1005 * .8; LT = []; LV = (.1, .28)      # ring, arm: fitted in two views against LuxCore (2026-12-25), on top of what the glowing surfaces do themselves
for j_, q in enumerate(LAY["lights"]):
    n = q["n"]; a = HAVE.get("light %03d" % j_) or AS.spawn_actor_from_class(unreal.RectLight, V((q["c"][0] + n[0] * .004) * 100, -(q["c"][1] + n[1] * .004) * 100, q["c"][2] * 100)); a.set_actor_rotation(unreal.MathLibrary.make_rot_from_xz(V(n[0], -n[1], 0), V(0, 0, 1)), False); a.set_actor_label("light %03d" % j_); a.set_actor_location(V((q["c"][0] + n[0] * .004) * 100, -(q["c"][1] + n[1] * .004) * 100, q["c"][2] * 100), False, False); c = a.get_component_by_class(unreal.RectLightComponent)
    for k_, v_ in (("mobility", unreal.ComponentMobility.MOVABLE), ("intensity_units", unreal.LightUnits.CANDELAS), ("source_width", q["w"] * 100), ("source_height", q["h"] * 100), ("barn_door_angle", 88.0), ("barn_door_length", 0.0), ("attenuation_radius", 1600.0)): c.set_editor_property(k_, v_)
    m_ = max(q["I"]); c.set_light_color(LC(*[x / m_ for x in q["I"]], 1), True); c.set_intensity(K * m_ * LV[q["kind"]]); LT.append((c, q))
for j_, q in enumerate(b for b in LAY["beams"] if b["w1"] > b["w0"]):                      # light the roof throws back where a beam lands: power x losses on the way x roof reflectance .55 / pi
    M_ = q["M"]; e = [M_[i][2] + M_[i][3] for i in range(3)]; I_ = [brightness_beam * .9 * .55 / math.pi * c_ for c_ in q["col"]]; a = HAVE.get("hit %02d" % j_) or AS.spawn_actor_from_class(unreal.RectLight, V(0, 0, 0)); a.set_actor_label("hit %02d" % j_); a.set_actor_location_and_rotation(V(e[0] * 100, -e[1] * 100, e[2] * 100 - 30), unreal.MathLibrary.make_rot_from_x(V(0, 0, -1)), False, False); c = a.get_component_by_class(unreal.RectLightComponent)
    for k_, v_ in (("mobility", unreal.ComponentMobility.MOVABLE), ("intensity_units", unreal.LightUnits.CANDELAS), ("source_width", 3.0), ("source_height", 3.0), ("barn_door_angle", 88.0), ("barn_door_length", 0.0), ("attenuation_radius", 4000.0)): c.set_editor_property(k_, v_)
    m_ = max(I_); c.set_light_color(LC(*[x / m_ for x in I_], 1), True); c.set_intensity(K * m_)
ok_ = {"light %03d" % i for i in range(len(LAY["lights"]))} | {"hit %02d" % i for i in range(16)}; seen = set()
for a in AS.get_all_level_actors():                      # leftover lamps from earlier runs lit everything a second time once
    if isinstance(a, unreal.Light):
        l_ = a.get_actor_label(); (l_ in ok_ and l_ not in seen) or AS.destroy_actor(a); seen.add(l_)
print("LIGHTS", len(LT), "in the level", sum(isinstance(a, unreal.Light) for a in AS.get_all_level_actors()))
# ---- camera ----
cam = HAVE.get("cam") or AS.spawn_actor_from_class(unreal.CameraActor, V(0, 0, 300)); cam.set_actor_label("cam"); cc = cam.camera_component; cc.aspect_ratio = 16 / 9          # CineCameraActor crashes the editor without a window
def look(o, t, f=26, N=None, focus=1):          # Blender metres; N = f-number, None = all sharp; focus in m along the view axis
    o, t = V(o[0] * 100, -o[1] * 100, o[2] * 100), V(t[0] * 100, -t[1] * 100, t[2] * 100); cam.set_actor_location_and_rotation(o, unreal.MathLibrary.find_look_at_rotation(o, t), False, False); cc.field_of_view = 2 * math.degrees(math.atan(18 / f))
    post(depth_of_field_sensor_width=36.0, depth_of_field_fstop=float(N or 32), depth_of_field_focal_distance=focus * 100.0 if N else 0.0)
def post(**k):
    s = cc.get_editor_property("post_process_settings")
    for a, b in k.items(): (a == "weighted_blendables" or s.set_editor_property("override_" + a, True)); s.set_editor_property(a, b)
    cc.set_editor_property("post_process_settings", s); cc.set_editor_property("post_process_blend_weight", 1.0)
def raw():                                          # passes the light on untouched instead of Unreal's tone mapper, which cut everything above 0.8 (LuxCore units) and shifted colours
    if EL.does_asset_exist("/Game/C/mat/RawLight"): return unreal.load_asset("/Game/C/mat/RawLight")
    m = AT.create_asset("RawLight", "/Game/C/mat", unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS); m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_REPLACING_TONEMAPPER); e = ml.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -400, 0); e.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0); k = ml.create_material_expression(m, unreal.MaterialExpressionComponentMask, -200, 0)
    for c_ in "rgb": k.set_editor_property(c_, True)
    k.set_editor_property("a", False); ml.connect_material_expressions(e, "Color", k, ""); ml.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR); ml.recompile_material(m); return m
post(weighted_blendables=unreal.WeightedBlendables([unreal.WeightedBlendable(1.0, raw())]))
post(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=EXPO, auto_exposure_apply_physical_camera_exposure=False, bloom_intensity=0.0, vignette_intensity=0.0, motion_blur_amount=0.0)
def shot(name, wd=1920, h=1080, hdr=True, frames=4): con("r.HighResScreenshotDelay %d" % frames); return unreal.AutomationLibrary.take_high_res_screenshot(wd, h, "C:/Users/local/AppData/Local/Temp/claude/s/417831616039/scratchpad/ueout/" + name, cam, False, hdr)
look([1.59, -3.26, 1.02], [-.2384, -1.555, 1.545], 26); con("ShowFlag.Tonemapper 2", "r.MegaLights.EnableForProject 1", "r.Lumen.HardwareRayTracing 1", "r.Lumen.HardwareRayTracing.LightingMode 1"); post(dynamic_global_illumination_method=unreal.DynamicGlobalIlluminationMethod.LUMEN, reflection_method=unreal.ReflectionMethod.LUMEN); print("STAGE READY", round(time.time() - t0, 1))
