"""Headless still render of the open .blend's scene camera.
blender -b v4_array_0NN.blend -P render_still.py -- OUT.png [samples] [percent] [camera name]"""
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[0]
samples = int(argv[1]) if len(argv) > 1 else 256
pct = int(argv[2]) if len(argv) > 2 else 100
sc = bpy.context.scene
if len(argv) > 3:
    sc.camera = bpy.data.objects[argv[3]]
pr = bpy.context.preferences.addons["cycles"].preferences
for dt in ("OPTIX", "CUDA", "HIP"):
    try:
        pr.compute_device_type = dt
        pr.get_devices()
        if any(d.type == dt for d in pr.devices):
            for d in pr.devices:
                d.use = d.type == dt
            sc.cycles.device = "GPU"
            break
    except Exception:
        pass
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.render.resolution_percentage = pct
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "8"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("WROTE", out)
