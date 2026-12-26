"""Turn every unit base half a turn about its pan axis: cable side to the ring's middle, clean side to the audience. The mirrors aim in room coordinates, so no beam moves.
Safe to rerun. Run inside Blender, then ring_platform.py, platform_wear.py, show_station.py (the cables start from the holes)."""
import bpy, math
from mathutils import Matrix
D = bpy.data; t = D.node_groups["V4 ring array"]
if "base flip" not in t.nodes:
    n = t.nodes.new("ShaderNodeMath"); n.name = "base flip"; n.label = "cable side faces in"; n.operation = "ADD"; n.inputs[1].default_value = math.pi; y = t.nodes["Math.006"]; n.location = (y.location.x + 180, y.location.y - 60)
    t.links.new(y.outputs[0], n.inputs[0])
    for k in ("Combine XYZ.004", "Combine XYZ.005"): t.links.new(n.outputs[0], t.nodes[k].inputs["Z"])           # base parts, base LED ring
    for k in ("spike tape 0", "spike tape 1"): o = D.objects[k]; o.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ o.matrix_world      # floor tape stays on the inner side, away from the audience
