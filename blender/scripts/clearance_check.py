"""Check a scene against shared/clearance-rules.md, by calculation. python clearance_check.py DUMP.json [LABEL]   DUMP from clearance_dump.py (run in Blender on the .blend).
Fault: a mirror drives the beam away from its direction by ERR = 1 + 0.72 * 25 ms = 19 degrees, any way round, before the laser is dark (the rule's own allowance, as a cone round each beam)."""
import json, math, sys, numpy as np
J = json.load(open(sys.argv[1])); ERR = 1 + .72 * 25; O = J["obj"]; r = lambda p: math.hypot(p[0], p[1])
def segd(p, a, b): p, a, b = (np.array(v[:2], float) for v in (p, a, b)); d = b - a; t = np.clip((p - a) @ d / max(d @ d, 1e-12), 0, 1); return np.linalg.norm(p - a - d * t)
E = [e for k in ("stanchion belts", "queue belts") for q in O.get(k, []) for e in q["edges"]]
for k in O:
    if k.startswith("podium"): (x0, y0, _), (x1, y1, _) = O[k][0]["min"], O[k][0]["max"]; c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; E += [[c[i], c[(i + 1) % 4]] for i in range(4)]
Ea = np.array([e[0] for e in E]); Eb = np.array([e[1] for e in E]); Ed = Eb - Ea; El = np.maximum((Ed ** 2).sum(1), 1e-12)
pub = lambda p: float(np.sqrt(((p[:2] - Ea - Ed * np.clip(((p[:2] - Ea) * Ed).sum(1) / El, 0, 1)[:, None]) ** 2).sum(1)).min())
rp = {k: min(segd((0, 0), *e) for q in O[k] for e in q["edges"]) for k in ("stanchion belts", "queue belts") if k in O}; posts = [r(O[k][0]["c"]) for k in O if k.startswith("belt stanchion")]
pods = [min(segd((0, 0), *e) for e in E[-8:])] if any(k.startswith("podium") for k in O) else []
print("====", sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]); print("ropes nearest %.2f m | posts (centre) %.2f-%.2f | podiums nearest %s | queue ropes %s" % (rp["stanchion belts"], min(posts), max(posts), "%.2f" % pods[0] if pods else "-", "%.2f" % rp["queue belts"] if "queue belts" in rp else "-"))
up, dn = [], []; EXIT = O['laser projector body'][0]['min'][2] - .02          # laser exit height from the projector itself
for n, a, b, vis in J["beams"]:
    a, b = np.array(a), np.array(b)
    if not (1.0 < a[2] < 1.5): a, b = b, a                                     # a = the end at the mirror (mirrors are the only thing beams touch at 1.2 m), any ring size
    (dn if r(b) < .1 and abs(b[2] - EXIT) < .15 else up).append((a, b))
pb = O["laser projector body"][0]; lo, hi = np.array(pb["min"]), np.array(pb["max"]); res = []
for a, b in up:
    d = (b - a) / np.linalg.norm(b - a); el = math.degrees(math.asin(d[2])); u = a[:2] / r(a); rad = float(d[:2] @ u) / max(math.hypot(*d[:2]), 1e-9)
    Q = lambda v, z=3.0: a + v * ((z - a[2]) / v[2])
    low = [a + (Q(d) - a) * t for t in np.linspace(0, 1, 25)]; nom = min(pub(p) for p in low); need = 2.5 + max(r(p) for p in low)
    e1 = np.cross(d, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); fd, fn, fe = 9e9, 0, 90
    for g in (ERR / 2, ERR):
        for t in np.linspace(0, 2 * math.pi, 72, endpoint=False):
            v = d * math.cos(math.radians(g)) + (e1 * math.cos(t) + e2 * math.sin(t)) * math.sin(math.radians(g)); fe = min(fe, math.degrees(math.asin(v[2])))
            if v[2] <= .02: fn = 99; fd = 0; continue
            P = [a + (Q(v) - a) * s for s in np.linspace(0, 1, 13)]; fd = min(fd, min(pub(p) for p in P)); fn = max(fn, 2.5 + max(r(p) for p in P))
    pr = min(float(np.linalg.norm(np.maximum(np.maximum(lo - p, p - hi), 0))) for p in (a + (b - a) * t for t in np.linspace(0, 1, 1500))); ax = a + (b - a) * np.clip(-(a[:2] @ (b - a)[:2]) / max((b - a)[:2] @ (b - a)[:2], 1e-12), 0, 1)
    res.append(dict(az=math.degrees(math.atan2(a[1], a[0])) % 360, el=el, out=rad, r3=r(Q(d)), nom=nom, need=need, fd=fd, fn=fn, proj=pr, end=b, axis=r(ax), zaxis=ax[2]))
for q in sorted(res, key=lambda q: q["az"]): print("mirror at %5.1f deg: elevation %4.1f, %s (cos %+.2f), at 3 m height %.2f m from centre | to public %.2f m, needs public at %.2f | in a fault %.2f, needs %.2f | projector %.2f m | ends r %.1f z %.1f | passes centre line at %.2f m, height %.2f" % (q["az"], q["el"], "outward" if q["out"] > .02 else "inward ", q["out"], q["r3"], q["nom"], q["need"], q["fd"], q["fn"], q["proj"], r(q["end"]), q["end"][2], q["axis"], q["zaxis"]))
o = [q["el"] for q in res if q["out"] > .02]; i = [q["el"] for q in res if q["out"] <= .02]; print("beams up %d, down %d | lowest outward %s, inward %s | nearest to public %.2f nominal, %.2f fault | public distance needed %.2f nominal, %.2f fault | nearest to projector %.2f" % (len(up), len(dn), "%.1f" % min(o) if o else "-", "%.1f" % min(i) if i else "-", min(q["nom"] for q in res), min(q["fd"] for q in res), max(q["need"] for q in res), max(q["fn"] for q in res), min(q["proj"] for q in res)))
print("down beams: radius up to %.2f m below 3 m" % max(r(a) for a, b in dn) if dn else "")
