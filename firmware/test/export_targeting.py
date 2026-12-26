"""Writes shared/motion/01_targeting.json: 16 heads on one point, exact (A) and with 1-2 degrees of mirror error (B).
Offline: uses only touchdesigner/code/aim_math.py. Run: python test/export_targeting.py   (needs numpy)"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'touchdesigner', 'code'))
import aim_math as m
OUT = os.path.join(HERE, '..', '..', '..', 'shared', 'motion', '01_targeting.json')
N, RADIUS, HEIGHT, PROJECTOR, TARGET, SEED, LOW, DARK = 16, 2.5, 1.235, (0.0, 0.0, 7.218), (0.0, 0.0, 3.2), 20261224, 20.0, .3

pos, yaw, a, dist = m.layout(N, RADIUS, HEIGHT, PROJECTOR)
target = np.array(TARGET)[:, None]
pan, tilt, ok = m.solve(pos, yaw, a, np.repeat(target, N, 1), np.zeros(N), np.zeros(N))
assert ok.all()
rng = np.random.default_rng(SEED)
size, turn = rng.uniform(1, 2, N), rng.uniform(0, 2 * np.pi, N)     # total error, and how it splits between pan and tilt
dpan, dtilt = size * np.cos(turn), size * np.sin(turn)


def normal(p, t):
    """Written out again as rotations, as a check on aim_math: tilt about the mirror's own X, then pan and yaw about Z."""
    p, t, out = np.radians(p), np.radians(t), []
    for q, w in zip(p, t):
        rx = np.array([[1, 0, 0], [0, math.cos(-w), -math.sin(-w)], [0, math.sin(-w), math.cos(-w)]])
        rz = np.array([[math.cos(q), -math.sin(q), 0], [math.sin(q), math.cos(q), 0], [0, 0, 1]])
        out.append(rz @ rx @ np.array([0, -1, 0]))
    return np.array(out).T


def miss_of(d, point):
    """Shortest distance from the point to each ray, metres (rays start at the mirror and only go forward)."""
    w = np.array(point)[:, None] - pos
    along = np.maximum((w * d).sum(0), 0)
    return np.linalg.norm(w - along * d, axis=0)


def one(p, t, ep, et):
    d = m.beam(yaw, a, p, t)
    n = normal(p + yaw, t)
    assert abs(d - (a - 2 * (a * n).sum(0) * n)).max() < 1e-12       # both ways of working it out agree
    miss, near, elev = miss_of(d, TARGET) * 1000, miss_of(d, PROJECTOR), np.degrees(np.arcsin(d[2]))
    on = (elev >= LOW) & (near >= DARK)                             # the show's own rules (aim.py)
    r = lambda v, k=6: [round(float(x), k) + 0.0 for x in v]
    heads = [{'head': i + 1, 'position_m': r(pos[:, i]), 'yaw_deg': r([yaw[i]])[0], 'pan_deg': r([p[i]])[0], 'tilt_deg': r([t[i]])[0],
              'pan_error_deg': r([ep[i]])[0], 'tilt_error_deg': r([et[i]])[0], 'total_error_deg': r([math.hypot(ep[i], et[i])])[0],
              'beam_on': bool(on[i]), 'mirror_normal': r(n[:, i], 9), 'ray_direction': r(d[:, i], 9), 'ray_elevation_deg': r([elev[i]], 3)[0],
              'ray_to_projector_m': r([near[i]], 3)[0], 'miss_at_target_mm': r([miss[i]], 4)[0]} for i in range(N)]
    return heads, {'smallest_mm': round(float(miss.min()), 4), 'average_mm': round(float(miss.mean()), 4), 'largest_mm': round(float(miss.max()), 4)}, d, n


A, missA, dA, nA = one(pan, tilt, np.zeros(N), np.zeros(N))
B, missB, dB, nB = one(pan + dpan, tilt + dtilt, dpan, dtilt)
between = lambda u, v: np.degrees(np.arccos(np.clip((u * v).sum(0), -1, 1)))
facing, bent = between(nA, nB), between(dA, dB)
data = {
    'what': 'One still state of the look "intersection": all beams through one point. Calculated, not measured on hardware.',
    'made': '2026-12-24, engineering/firmware/test/export_targeting.py, from touchdesigner/code/aim_math.py',
    'units': 'metres, degrees, millimetres where the name says mm',
    'axes': 'Right-handed, Z up, origin at the centre of the ring on the floor, front = -Y. This is already Blender\'s system: use the numbers as they are.',
    'touchdesigner_axes': 'TouchDesigner is Y up: x = X, y = Z, z = -Y (Blender X, Y, Z = TouchDesigner x, -z, y).',
    'numbering': 'Head 1 at the front (0, -2.5), then anticlockwise seen from above, 22.5 degrees apart: head 5 at +X, 9 at the back, 13 at -X.',
    'angles': {'zero': 'At pan 0, tilt 0 the mirror stands vertical and faces the head\'s own -Y; every head\'s own +Y points out of the ring, so it faces the centre.',
               'yaw': 'How the head itself is turned about Z, already part of the ring layout. Heading = yaw + pan.',
               'pan': 'About Z, positive = anticlockwise from above.', 'tilt': 'Positive = mirror turns up; 90 = faces straight up.',
               'normal': 'With q = yaw + pan: (cos tilt * sin q, -cos tilt * cos q, sin tilt)', 'ray': 'incoming - 2 (incoming . normal) normal, starting at position_m',
               'blender': 'Mirror whose face looks along local -Y at rest: rotation_euler XYZ = (-tilt, 0, yaw + pan), converted to radians.'},
    'projector_exit_m': list(PROJECTOR), 'target_m': {'x': TARGET[0], 'y': TARGET[1], 'z': TARGET[2], 'origin': 'centre of the ring on the floor'},
    'ring': {'heads': N, 'radius_m': RADIUS, 'mirror_centre_height_m': HEIGHT},
    'beam_on_rule': 'As in the show: off below %g degrees elevation, or where the ray passes within %g m of the projector.' % (LOW, DARK),
    'miss': 'Shortest distance between the ray and the target point.',
    'error': {'definition': 'Total per mirror in mirror angle: sqrt(pan_error^2 + tilt_error^2), uniform between 1 and 2 degrees; the split between pan and tilt and the signs are random.',
              'seed': SEED, 'generator': 'numpy default_rng: 16 sizes, then 16 directions',
              'mirror_facing_error_deg': 'The way the mirror actually faces is off by %.2f to %.2f degrees: pan moves a tilted mirror less than its own angle.' % (facing.min(), facing.max()),
              'beam_error_deg': 'The beams leave %.2f to %.2f degrees off.' % (bent.min(), bent.max())},
    'summary': {'A_exact': missA, 'B_with_error': missB},
    'A_exact': A, 'B_with_error': B}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(data, open(OUT, 'w', encoding='utf8'), indent=1)

# Check the file itself: from its rounded angles, by the rules written in it.
f = json.load(open(OUT, encoding='utf8'))
for k in ('A_exact', 'B_with_error'):
    got = []
    for h in f[k]:
        q, t = math.radians(h['yaw_deg'] + h['pan_deg']), math.radians(h['tilt_deg'])
        nn = np.array([math.cos(t) * math.sin(q), -math.cos(t) * math.cos(q), math.sin(t)]); p0 = np.array(h['position_m'])
        i = p0 - np.array(f['projector_exit_m']); i /= np.linalg.norm(i); d = i - 2 * i.dot(nn) * nn
        assert np.linalg.norm(d - h['ray_direction']) < 1e-7
        got.append(1000 * np.linalg.norm(np.cross(np.array(TARGET) - p0, d)))
        assert k == 'A_exact' or 1 <= math.hypot(h['pan_error_deg'], h['tilt_error_deg']) <= 2
    print(k, 'miss from the file, mm: smallest %.4f average %.4f largest %.4f' % (min(got), sum(got) / N, max(got)), '| beams on', sum(h['beam_on'] for h in f[k]))
print(f['summary'], f['error']['mirror_facing_error_deg'], f['error']['beam_error_deg'])
print('A: pan', sorted({h['pan_deg'] for h in A}), 'tilt', sorted({h['tilt_deg'] for h in A}), 'elevation', A[0]['ray_elevation_deg'], '| lowest in B', min(h['ray_elevation_deg'] for h in B))
