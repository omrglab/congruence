# Run in the headless editor (ue.sh). Imports the room and the units, makes the materials, places everything. Values from import/layout.json, units: Blender metres -> Unreal cm, y mirrored.
import unreal, json, os, time, math
R_ = "C:/Congruence/viz/unreal/Show/"; LAY = json.load(open(R_ + "import/layout.json")); AT = unreal.AssetToolsHelpers.get_asset_tools(); ml = unreal.MaterialEditingLibrary; EL = unreal.EditorAssetLibrary
AS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V = unreal.Vector; MP = unreal.MaterialProperty; t0 = time.time()
def pipe():
    p = unreal.InterchangeGenericAssetsPipeline(); p.material_pipeline.set_editor_property("import_materials", False); p.material_pipeline.texture_pipeline.set_editor_property("import_textures", False); m = p.mesh_pipeline; c = p.common_meshes_properties
    for o, k, v in ((m, "build_nanite", False), (m, "combine_static_meshes", True), (m, "generate_lightmap_u_vs", False), (m, "collision", False), (m, "import_collision", False), (c, "recompute_normals", False), (c, "recompute_tangents", False), (c, "use_full_precision_u_vs", True), (c, "import_lods", False)):
        try: o.set_editor_property(k, v)
        except Exception as e: print("option", k, str(e)[:120])
    return p
def imp(files, dest, opt=None):
    T = []
    for f in files:
        k = unreal.AssetImportTask(); k.filename = R_ + "import/" + f; k.destination_path = dest; k.automated = True; k.replace_existing = True; k.save = False
        if opt: o = unreal.InterchangePipelineStackOverride(); o.add_pipeline(opt); k.options = o
        T.append(k)
    AT.import_asset_tasks(T); return [list(k.get_editor_property("imported_object_paths")) for k in T]
