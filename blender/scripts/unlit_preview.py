"""Unlit geometry previews: shots([(name, camera, target, lens mm, width, height), ...]) writes renders/unlit_<VER>_<name>.png.
tint = {object name: rgb} colours single objects, up = camera up vector, lens < 0 = seen from straight above, -lens metres wide."""
import bpy
from mathutils import Vector
D=bpy.data; V="C:/Congruence/viz/"
VER="v062"
def shots(L, tint=None):
    sc=bpy.context.scene; R=sc.render; vs=sc.view_settings
    keep=(R.engine,sc.camera,R.resolution_x,R.resolution_y,R.resolution_percentage,R.filepath,vs.view_transform,vs.look,vs.exposure,vs.gamma,R.use_compositing)
    hid=[o for o in D.objects if ("haze volume" in o.name or "spot disc" in o.name) and not o.hide_render]
    for o in hid:o.hide_render=True
    R.engine="BLENDER_WORKBENCH"; R.use_compositing=False; vs.view_transform="Standard"; vs.look="None"; vs.exposure=0; vs.gamma=1
    sh=sc.display.shading; sh.light="STUDIO"; sh.color_type="OBJECT"; sh.show_cavity=True; sh.cavity_type="BOTH"; sh.show_shadows=False; sc.display.render_aa="8"
    cam=D.objects.new("tmpcam",D.cameras.new("tmpcam")); sc.collection.objects.link(cam); cam.data.sensor_width=36; cam.data.clip_start=.02
    cols=[(o,tuple(o.color)) for o in D.objects]
    for o,_ in cols: o.color=(*(tint or {}).get(o.name,(.30,.30,.31)),1)
    beams=[o for o in D.objects if o.name.startswith("beam unit")]; olds=[o.data for o in beams]; e=D.meshes.new("tmpempty")
    try:
        for n,o,t,f,w,h in L:
            for b,d in zip(beams,olds): b.data=d if n=="cover" else e
            cam.location=o; cam.rotation_euler=(Vector(t)-Vector(o)).to_track_quat("-Z","Y").to_euler() if f>0 else (0,0,0); cam.data.type="PERSP" if f>0 else "ORTHO"; cam.data.lens=max(f,1); cam.data.ortho_scale=abs(f); cam.data.clip_end=200; sc.camera=cam; R.resolution_x=w; R.resolution_y=h; R.resolution_percentage=100; R.filepath=V+"renders/unlit_"+VER+"_"+n+".png"; bpy.ops.render.render(write_still=True)
    finally:
        for o,c in cols: o.color=c
        for b,d in zip(beams,olds): b.data=d
        D.meshes.remove(e); D.objects.remove(cam,do_unlink=True)
        for o in hid:o.hide_render=False
        R.engine,sc.camera,R.resolution_x,R.resolution_y,R.resolution_percentage,R.filepath,vs.view_transform,vs.look,vs.exposure,vs.gamma,R.use_compositing=keep
