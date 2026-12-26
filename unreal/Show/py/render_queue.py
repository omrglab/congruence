# Movie Render Queue: full-precision EXR (light + depth) in ueout/NAME/. mrq("NAME", frames, w, h, samples, warm). Camera path: PATH = [(second, eye, target, mm), ...] in Blender metres, keyed per frame.
MAP = "/Game/C/maps/show"; SEQ = "/Game/C/maps/seq"; OUTD = "C:/Users/local/AppData/Local/Temp/claude/s/417831616039/scratchpad/ueout/"
def depth_mat():
    p = "/Game/C/mat2/DepthOut"
    if EL.does_asset_exist(p): return unreal.load_asset(p)
    m = AT.create_asset("DepthOut", "/Game/C/mat2", unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS); m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    e = ml.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -500, 0); e.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_SCENE_DEPTH); d = ml.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 0); d.set_editor_property("const_b", .01)
    ml.connect_material_expressions(e, "Color", d, "A"); ml.connect_material_property(d, "", MP.MP_EMISSIVE_COLOR); ml.recompile_material(m); EL.save_loaded_asset(m); return m
def save_level():
    w_ = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); print("saved", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(), EL.save_directory("/Game/C/mat", True, True))
def sequence(n, fps=60, path=None):
    if EL.does_asset_exist(SEQ): EL.delete_asset(SEQ)
    q = AT.create_asset("seq", "/Game/C/maps", unreal.LevelSequence, unreal.LevelSequenceFactoryNew()); q.set_display_rate(unreal.FrameRate(fps, 1)); q.set_playback_start(0); q.set_playback_end(n)
    b = q.add_possessable(cam); t = q.add_track(unreal.MovieSceneCameraCutTrack); s = t.add_section(); s.set_range(0, n); i = unreal.MovieSceneObjectBindingID(); i.set_editor_property("guid", b.get_id()); s.set_camera_binding_id(i)
    if path:
        tr = b.add_track(unreal.MovieScene3DTransformTrack).add_section(); tr.set_range(-60, n + 60); ch = tr.get_all_channels()
        for f in range(n):
            o, tg = path(f / fps); look(o, tg, FMM); l, r = cam.get_actor_location(), cam.get_actor_rotation()
            for c, v in zip(ch, (l.x, l.y, l.z, r.roll, r.pitch, r.yaw)): c.add_key(unreal.FrameNumber(f), v)
    EL.save_loaded_asset(q); return q
FMM = 26
CV = {"r.MegaLights.EnableForProject": 1, "r.Lumen.HardwareRayTracing": 1, "r.Lumen.HardwareRayTracing.LightingMode": 1, "r.RayTracing.Culling": 0}
def mrq(name, n=1, wd=1920, h=1080, ts=8, warm=32, path=None, pt=0, cv=None, fps=60):
    global EXE
    sequence(n, fps, path); save_level(); import shutil; shutil.rmtree(OUTD + name, ignore_errors=True)
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem); Q = sub.get_queue(); Q.delete_all_jobs(); j = Q.allocate_new_job(unreal.MoviePipelineExecutorJob); j.map = unreal.SoftObjectPath(MAP + ".show"); j.sequence = unreal.SoftObjectPath(SEQ + ".seq"); c = j.get_configuration(); S_ = c.find_or_add_setting_by_class
    p = S_(unreal.MoviePipelineDeferredPass_PathTracer if pt else unreal.MoviePipelineDeferredPassBase); pp = unreal.MoviePipelinePostProcessPass(); pp.set_editor_property("enabled", True); pp.set_editor_property("name", "depth"); pp.set_editor_property("material", depth_mat())
    try: pp.set_editor_property("high_precision_output", True)
    except Exception as e: print(str(e)[:90])
    p.set_editor_property("additional_post_process_materials", [pp]); S_(unreal.MoviePipelineColorSetting).disable_tone_curve = True
    e = S_(unreal.MoviePipelineImageSequenceOutput_EXR); o = S_(unreal.MoviePipelineOutputSetting); o.output_directory = unreal.DirectoryPath(OUTD + name); o.file_name_format = "{frame_number}_{render_pass}"; o.output_resolution = unreal.IntPoint(wd, h); o.zero_pad_frame_numbers = 4
    try: e.set_editor_property("multilayer", False)
    except Exception as x: print(str(x)[:90])
    a = S_(unreal.MoviePipelineAntiAliasingSetting); a.spatial_sample_count = pt or 1; a.temporal_sample_count = ts; a.override_anti_aliasing = ts > 1 or bool(pt); a.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE; a.engine_warm_up_count = warm; a.render_warm_up_count = warm; a.use_camera_cut_for_warm_up = False; a.render_warm_up_frames = True
    k = S_(unreal.MoviePipelineConsoleVariableSetting)
    for x, y in {**CV, **(cv or {})}.items(): k.add_or_update_console_variable(x, float(y))
    T_ = time.time(); EXE = unreal.MoviePipelinePIEExecutor(sub)
    def done(ex, ok): open(OUTD + name + "/DONE", "w").write("%s %.1f" % (ok, time.time() - T_))
    EXE.on_executor_finished_delegate.add_callable_unique(done); sub.render_queue_with_executor_instance(EXE); print("QUEUED", name, n, "frames")
