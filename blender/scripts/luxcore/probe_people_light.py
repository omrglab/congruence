"""Grey test box (20 cm, albedo .5) where slide 2's visitors stand (between them, 1.4 m high): writes it into a hard-linked copy of the export. probe_people_light.py EXPDIR PROBEDIR. Render with render_lux.py from the ring side and from behind, read with probe_read in unreal/PeopleTest/py/slide2/probe.py"""
import sys, json, numpy as np
E, O = sys.argv[1:]; d = json.load(open(E + "/scene.json")); c = np.array([-.07, -7.6, 1.4]); h = .1; v, n, t = [], [], []
for ax in range(3):
    for s in (-1, 1):
        a, b = [(1, 2), (2, 0), (0, 1)][ax]; k = len(v)
        for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x = np.zeros(3); x[ax] = s * h; x[a] = p * h; x[b] = q * h; v.append(c + x); m = np.zeros(3); m[ax] = s; n.append(m)
        t += [[k, k + 1, k + 2], [k, k + 2, k + 3]] if s > 0 else [[k, k + 2, k + 1], [k, k + 3, k + 2]]
np.savez(O + "/probe_0.npz", v=np.float32(v), n=np.float32(n), t=np.int32(t)); d["mats"]["probe grey"] = dict(kd=[.5, .5, .5], rough=1.0, metal=0.0, trans=0.0, coat=0.0, sheen=0.0)
d["inst"].append(dict(parts=[["probe_0", "probe grey"]], M=np.eye(4).tolist(), obj="probe", led=None, bcol=None, epow=0)); json.dump(d, open(O + "/scene.json", "w"))
