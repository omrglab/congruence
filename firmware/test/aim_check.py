"""TouchDesigner's mirror maths (touchdesigner/code/aim_math.py) against the firmware's (core/aim.h), on random layouts, targets and starting angles.
Run with TouchDesigner's python (needs numpy) from firmware/, with g++ on the PATH."""
import os, subprocess, sys
import numpy as np
sys.path.insert(0, 'touchdesigner/code')
import aim_math as m
SRC = r'''
#include "../core/aim.h"
#include <cstdio>
int main() { double p[3], y, l[3], t[3], a, b; while (scanf("%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf", p, p+1, p+2, &y, l, l+1, l+2, t, t+1, t+2, &a, &b) == 12) {
  aim::Pose h; h.set({p[0], p[1], p[2]}, y, 0, 0); bool ok = aim::solve(h, {l[0], l[1], l[2]}, {t[0], t[1], t[2]}, a, b); printf("%d %.9f %.9f\n", ok, a, b); } }
'''
open('build/aim_check.cpp', 'w').write(SRC)
subprocess.run('g++ -std=c++17 -O2 -static build/aim_check.cpp -o build/aim_check.exe', shell=True, check=True)
R, lines, mine = np.random.default_rng(3), [], []
for _ in range(500):
    n, laser = 40, R.uniform([-3, -3, 4], [3, 3, 9])
    pos, yaw, a, _d = m.layout(n, R.uniform(.5, 6), R.uniform(0, 2), laser)
    t, p, q = R.uniform([[-6], [-6], [2]], [[6], [6], [12]], (3, n)), R.uniform(-900, 900, n), R.uniform(-900, 900, n)
    P, Q, ok = m.solve(pos, yaw, a, t, p, q)
    for i in range(n):
        lines.append(' '.join('%.12g' % v for v in (*pos[:, i] * 1000, yaw[i], *laser * 1000, *t[:, i] * 1000, p[i], q[i])))
        mine.append((ok[i], P[i], Q[i]))
out = subprocess.run([os.path.abspath('build/aim_check.exe')], input='\n'.join(lines), capture_output=True, text=True).stdout.split()
ref, mine = np.array(out, float).reshape(-1, 3), np.array(mine, float)
worst = abs(ref - mine).max()
print('%s   TouchDesigner and firmware mirror angles agree: worst difference %.1e deg over %d cases' % ('ok' if worst < 1e-5 else 'FAIL', worst, len(ref)))
sys.exit(worst >= 1e-5)
