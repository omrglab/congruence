// Port against the original, and the public's distance over the whole range of the finger. node check.js > see check.py
const C = require('./core.js'), out = []; let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
for (let k = 0; k < 400; k++) for (const look of ['converge', 'twist', 'wave']) {
  const h = { x: rnd(), y: rnd(), z: rnd(), turn: 84 * rnd() - 42 }; if (look === 'converge' && k % 2) { h.x = .5 + (3 * rnd() - 1.5) / 2.3; h.y = .5; h.z = .5 + (4.2 + 1.9 * rnd() - 5) / 1.4; }      // as the page does it: the beams meet under the finger
  const last = [360 * rnd() - 180, 180 * rnd()], t = C.looks[look].aim(h);
  out.push({ look, h, last, t, a: C.heads.map((q, i) => C.solve(q, t[i], ...last)) });
}
const H = C.heads.map(() => new C.Head()); let vm = 0, over = 0, tset = 0; const goal = [60, 40];
for (let i = 0; i < 240 * 2; i++) { H[0].step(goal, 1 / 240); vm = Math.max(vm, Math.abs(H[0].v[0])); over = Math.max(over, H[0].x[0] - 60); if (Math.abs(H[0].x[0] - 60) > .05) tset = i / 240; }
const notes = []; for (let k = 0; k < 400; k++) { const t = 4000 * rnd(), last = [360 * rnd() - 180, 180 * rnd()], T = C.looks.notes.aim(0, t); notes.push({ t, last, T, a: C.heads.map((q, i) => C.solve(q, T[i], ...last)), col: C.looks.notes.colour() }); }
console.log(JSON.stringify({ out, notes, motor: { vm, over, tset } }));
