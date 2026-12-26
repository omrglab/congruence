"""Hero video: everything that moves, frame by frame, for Unreal and for the fog layers. blender -b --factory-startup -P hero_state.py -- EXPDIR OUT.json
From shared/motion/hero_video.json and the rough version's cameras: units stand where they stand in the scene (up to 1 cm off), beam directions are the file's, mirror normal = halfway between the two beams, beam ends = first thing hit in the room (ray cast).
Per frame: cam, pan (yaw of the yoke, degrees, room), M mirror normals, dir, end, hitn, beam (light per beam, level included), base, arms, pod (podium top colour)."""
import sys, json, math, numpy as np; from mathutils.bvhtree import BVHTree; from mathutils import Vector
E, OUT = sys.argv[sys.argv.index("--") + 1:][:2]; R = "C:/Congruence/shared/motion/"; H = json.load(open(R + "hero_video.json")); C = json.load(open(R + "hero_video_rough_cameras.json"))["cameras"]; J = json.load(open(E + "/scene.json"))
key = lambda p: int(round((math.degrees(math.atan2(p[1], p[0])) + 90) / 22.5)) % 16
P = np.zeros((16, 3)); L = None
for I in J["inst"]:
    if I["obj"] == "mirror glass": P[key([I["M"][0][3], I["M"][1][3]])] = [I["M"][i][3] for i in range(3)]
q = next(b for b in J["beams"] if b["w1"] < b["w0"]); L = (np.array(q["M"]) @ [0, 0, 1, 1])[:3]; L = L if L[2] > 6 else np.array(q["M"])[:3, 3]; print("laser exit", L.round(3), "units off by up to mm", (np.linalg.norm(P - np.array(H["mirror_pos_m"]), axis=1) * 1e3).max().round(1))
V, T, n = [], [], 0; C_ = {}
for I in J["inst"]:
    if not I["obj"].startswith(("rigid", "Z purl", "roof", "side ", "end ", "LED high", "detail", "concrete", "liner cap")): continue
    for fn, m in I["parts"]:
        d = C_.setdefault(fn, dict(np.load(f"{E}/{fn}.npz"))); M = np.array(I["M"]); V.append(d["v"] @ M[:3, :3].T + M[:3, 3]); T.append(d["t"] + n); n += len(d["v"])
bv = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist()); print("room triangles", sum(map(len, T)))
D = np.array(H["beam_dir"]); S = H["shot"]; inc = P - L; inc /= np.linalg.norm(inc, axis=1)[:, None]; N = D - inc; N /= np.linalg.norm(N, axis=2)[..., None]; pan = np.degrees(np.arctan2(P[:, 1], P[:, 0])) + 180 + np.array(H["mirror_pan_deg"]); lv = np.array(H["beam_level"])[..., None] * np.array(H["beam_rgb"]); F = []
for f in range(H["frames"]):
    if S[f] > 10: break
    ends, hn, nn = [], [], []
    for k in range(16):
        c, m, _, dist = bv.ray_cast(Vector(P[k] + D[f, k] * .3), Vector(D[f, k])); c = c or Vector(P[k] + D[f, k] * 30); ends.append([round(x, 4) for x in c]); m = m if m else Vector((0, 0, -1)); m = -m if m.dot(Vector(D[f, k])) > 0 else m; nn.append([round(x, 3) for x in m]); hn.append(round(abs(m.dot(Vector(D[f, k]))), 3))
    base, arms = np.array(H["base_rgb"][f]), np.array(H["arms_rgb"][f]); c = C[f]
    F.append(dict(shot=S[f], cam=c, pan=pan[f].round(3).tolist(), n=N[f].round(5).tolist(), end=ends, norm=nn, cos=hn, beam=lv[f].round(4).tolist(), base=base.round(4).tolist(), arms=arms.round(4).tolist(), pod=np.maximum(lv[f].mean(0), 0).round(4).tolist(), hand=H["hand_m"][f]))
json.dump(dict(P=P.tolist(), L=L.tolist(), frames=F), open(OUT, "w")); e = np.array([f["end"] for f in F]); print("STATE", len(F), "frames, beam ends z", e[..., 2].min().round(2), e[..., 2].max().round(2), "longest beam", np.linalg.norm(e - P, axis=2).max().round(2))
