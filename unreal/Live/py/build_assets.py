"""Makes everything in Content/L from import/*.glb (py/live_meshes.py). Run with py/build.sh; safe to run again after deleting Content/L."""
import unreal, json, time, traceback
R_ = "C:/Congruence/viz/unreal/Live/"; LAY = json.load(open(R_ + "import/layout.json")); TOP = json.load(open(R_ + "import/top.json")); EL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ml = unreal.MaterialEditingLibrary; MP = unreal.MaterialProperty; LC = unreal.LinearColor; t0 = time.time()
def pipe():
    p = unreal.InterchangeGenericAssetsPipeline(); p.material_pipeline.set_editor_property("import_materials", False); p.material_pipeline.texture_pipeline.set_editor_property("import_textures", False); m = p.mesh_pipeline; c = p.common_meshes_properties
    for o, k, v in ((m, "build_nanite", False), (m, "combine_static_meshes", True), (m, "generate_lightmap_u_vs", False), (m, "collision", False), (m, "import_collision", False), (c, "recompute_normals", False), (c, "recompute_tangents", False), (c, "import_lods", False)):
        try: o.set_editor_property(k, v)
        except Exception as e: print("option", k, str(e)[:120])
    return p
def imp(fs):
    T = []
    for f in fs: k = unreal.AssetImportTask(); k.filename = R_ + "import/" + f + ".glb"; k.destination_path = "/Game/L/mesh"; k.automated = True; k.replace_existing = True; k.save = False; o = unreal.InterchangePipelineStackOverride(); o.add_pipeline(pipe()); k.options = o; T.append(k)
    AT.import_asset_tasks(T); return [list(k.get_editor_property("imported_object_paths")) for k in T]
BEAM = """
float3 e=Cam, v=B-A; float L=length(v); v/=max(L,1e-4); float3 d=normalize(P-e), r=e-A;          // metres
float m=dot(d,v), si2=max(1-m*m,4e-4), dr=dot(d,r), vr=dot(v,r), s=(m*vr-dr)/si2, h=(vr-m*dr)/si2;
if(s<=0||h<0||h>L) return 0;
float3 p=e+d*s, q=A+v*h; float D=length(p-q), si=sqrt(si2), px=1.0/(ResolvedView.ViewToClip[0][0]*ResolvedView.ViewSizeAndInvSize.x);
float w=.0025+.0006*(Gone+h), W=sqrt(w*w+px*px*s*s*1.4), mu=-m, g=.65, ph=(1-g*g)/(12.566*pow(1+g*g-2*g*mu,1.5));      // laser width 2.5 mm + 0.6 mrad, never thinner than the pixel
float3 n=q*1.1+float3(.11,-.07,-.05)*Time; float f=0, a=1; for(int i=0;i<3;i++){ float3 c=floor(n), t=n-c; t=t*t*(3-2*t); float k=0; for(int j=0;j<8;j++){ float3 o=float3(j&1,(j>>1)&1,j>>2), u=abs(1-o-t); k+=frac(sin(dot(c+o,float3(127.1,311.7,74.7)))*43758.5453)*u.x*u.y*u.z; } f+=k*a; a*=.5; n*=2.3; }
return Col*(.35+.75*f)*Haze*ph*exp(-2*D*D/(W*W))/(W*si)*smoothstep(0,.02,s);
"""
def main():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    mpc = AT.create_asset("Room", "/Game/L/mat", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); S = []
    for k, v in (("House", .12), ("Haze", 1.0)): p = unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", k); p.set_editor_property("default_value", v); S.append(p)
    mpc.set_editor_property("scalar_parameters", S)
    def new(n): m = AT.create_asset(n, "/Game/L/mat", unreal.Material, unreal.MaterialFactoryNew()); return m, lambda c, **k: node(m, c, **k)
    def node(m, c, **k):
        e = ml.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -600, 0)
        for a, b in k.items(): e.set_editor_property(a, b)
        return e
    def custom(E, code, inputs, out=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
        c = E("Custom", code=code, output_type=out); L = []
        for n, _ in inputs: i = unreal.CustomInput(); i.set_editor_property("input_name", n); L.append(i)
        c.set_editor_property("inputs", L)
        for n, x in inputs: ml.connect_material_expressions(x, "", c, n) or print("NOT CONNECTED", n)
        return c
    def cpd(E, n, i): return E("VectorParameter", parameter_name=n, use_custom_primitive_data=True, primitive_data_index=i, default_value=LC(0, 0, 0, 0))
    room = lambda E, n: E("CollectionParameter", collection=mpc, parameter_name=n)
    # surfaces: house light (even, brighter from above) + stored LED light: (vertex colour)^2 x Top x colour of this side
    m, E = new("Body"); col = E("VectorParameter", parameter_name="Color", default_value=LC(.3, .3, .3, 1)); x = custom(E, "float3 L = LP.x>0 ? A : B; return Col*House*(.6+.4*N.z)*(.75+.25*saturate(-dot(normalize(V),N))) + VC*VC*Top*L;",
        [("Col", col), ("House", room(E, "House")), ("N", E("VertexNormalWS")), ("V", E("CameraVectorWS")), ("VC", E("VertexColor")), ("Top", E("ScalarParameter", parameter_name="Top", default_value=0.0)), ("LP", E("LocalPosition")), ("A", cpd(E, "SideA", 0)), ("B", cpd(E, "SideB", 3))])
    ml.connect_material_property(x, "", MP.MP_EMISSIVE_COLOR); ml.connect_material_property(col, "", MP.MP_BASE_COLOR); ml.connect_material_property(E("ScalarParameter", parameter_name="Rough", default_value=.55), "", MP.MP_ROUGHNESS); ml.connect_material_property(E("ScalarParameter", parameter_name="Metal", default_value=0.0), "", MP.MP_METALLIC); m.set_editor_property("two_sided", True); ml.recompile_material(m); body = m
    m, E = new("Mirror"); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("two_sided", True)
    x = custom(E, "float r=length(LP.xz)*.01; return float3(.10,.12,.15)*(House+.05)*2+Hot*(exp(-2*r*r/(.0062*.0062))*4+exp(-r/.012)*.10);", [("LP", E("LocalPosition")), ("House", room(E, "House")), ("Hot", cpd(E, "Hot", 6))]); ml.connect_material_property(x, "", MP.MP_EMISSIVE_COLOR); ml.recompile_material(m); mir = m
    m, E = new("Beam"); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    def metres(n): t = E("TruncateLWC"); ml.connect_material_expressions(E(n), "", t, ""); d = E("Multiply", const_b=.01); ml.connect_material_expressions(t, "", d, "A"); return d
    x = custom(E, BEAM, [("Cam", metres("CameraPositionWS")), ("P", metres("WorldPosition")), ("A", cpd(E, "From", 0)), ("B", cpd(E, "To", 3)), ("Col", cpd(E, "Light", 6)), ("Gone", E("ScalarParameter", parameter_name="Gone", use_custom_primitive_data=True, primitive_data_index=9)), ("Haze", room(E, "Haze")), ("Time", E("Time"))])
    k = E("Multiply", const_b=.02); ml.connect_material_expressions(x, "", k, "A"); ml.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR); ml.recompile_material(m); beam = m
    MI = {}
    def inst(n, col, rough=.55, metal=0., top=0.):
        if n in MI: return MI[n]
        i = AT.create_asset(n, "/Game/L/mat", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); ml.set_material_instance_parent(i, body); ml.set_material_instance_vector_parameter_value(i, "Color", LC(*col, 1))
        for a, b in (("Rough", rough), ("Metal", metal), ("Top", top)): ml.set_material_instance_scalar_parameter_value(i, a, b)
        ml.update_material_instance(i); MI[n] = i; return i
    FIX = {"M048": (.17, .165, .155), "M080": (.045, .045, .047), "M082": (.05, .05, .052), "M045": (.30, .29, .27), "M046": (.26, .255, .245)}
    print("MATERIALS", round(time.time() - t0, 1)); names = ["base", "yoke", "head", "deck", "building"]; print(imp(names)); print("IMPORTED", round(time.time() - t0, 1)); SM = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n in names:
        s = unreal.load_asset("/Game/L/mesh/" + n); L = s.static_materials
        for i, q in enumerate(L):
            k = str(q.material_slot_name); j = LAY["mats"].get(k, {})
            if k == "mirror": mt = mir
            elif k == "die": mt = inst("die", (0, 0, 0), top=8.0)
            elif k == "ring": mt = inst("ring", (.4, .4, .39), .4, top=1.0)
            else: me = j.get("metal") or 0; c = FIX.get(k) or j.get("kd") or (.1, .1, .1); mt = inst("%s_%s" % (n if n in TOP else "room", k), [x * (.6 if me > .5 else 1) for x in c], j.get("rough") if j.get("rough") is not None else .55, 0., 1.0 if n in TOP else 0.)
            s.set_material(i, mt)
        if n in TOP:
            o = unreal.StaticMeshReductionOptions(); o.set_editor_property("auto_compute_lod_screen_size", False); o.set_editor_property("reduction_settings", [unreal.StaticMeshReductionSettings(a, b) for a, b in ((1.0, 1.0), (.3, .35), (.08, .12))]); print(n, "levels of detail", SM.set_lods(s, o), [s.get_num_triangles(i) if hasattr(s, "get_num_triangles") else "" for i in range(3)])
        else: q_ = s.get_editor_property("body_setup"); q_.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); q_.set_editor_property("double_sided_geometry", True)
        b = s.get_bounding_box(); print(n, [str(q.material_slot_name) for q in L], b.min, b.max)
    for n, src, mt in (("box", "Cube", inst("projector", (.05, .05, .055))), ("beam", "Cylinder", beam)): EL.duplicate_asset("/Engine/BasicShapes/" + src, "/Game/L/mesh/" + n).set_material(0, mt)
    EL.save_directory("/Game/L", False, True); print("SAVED", round(time.time() - t0, 1)); LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); LS.new_level("/Game/L/live", False); LS.save_current_level(); print("LEVEL", EL.does_asset_exist("/Game/L/live"), round(time.time() - t0, 1))
import io, contextlib; b = io.StringIO()
with contextlib.redirect_stdout(b):
    try: main()
    except Exception: traceback.print_exc(file=b)
open(R_ + "Saved/build_assets.txt", "w", encoding="utf-8").write(b.getvalue()); unreal.SystemLibrary.quit_editor()
