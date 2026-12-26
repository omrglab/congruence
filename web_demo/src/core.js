// The show's mirror maths and the three looks of the clips, without any drawing. Ported from ../../touchdesigner/code/aim_math.py and ../../clips/how/hand/gen.py.
// Metres and degrees. x right, y away from the visitor, z up; the ring's centre on the floor = 0, 0, 0. Unit 0 is nearest to the visitor, then anticlockwise.
const Core = (() => {
  const N = 16, R = 2.5, MIRROR = 1.235, LENS = 7.2, D = Math.PI / 180, wrap = d => d - 360 * Math.round(d / 360);
  const clamp = (v, a, b) => Math.min(Math.max(v, a), b), smooth = x => { x = clamp(x, 0, 1); return x * x * x * (10 - 15 * x + 6 * x * x); };
  const heads = Array.from({ length: N }, (_, i) => {
    const phi = -90 + 360 * i / N, p = [R * Math.cos(phi * D), R * Math.sin(phi * D), MIRROR], a = [p[0], p[1], MIRROR - LENS], l = Math.hypot(...a);
    return { az: phi * D, yaw: phi - 90, p, a: a.map(v => v / l) };                                  // a = direction of the light that comes in from the projector
  });
  // Nearest mirror angles that send the light of head h through point t. pan, tilt = where the mirror is now.
  function solve(h, t, pan, tilt) {
    const b = [t[0] - h.p[0], t[1] - h.p[1], t[2] - h.p[2]], lb = Math.hypot(...b), s = b.map((v, i) => v / Math.max(lb, 1e-9) - h.a[i]);
    if (lb < 1e-6 || Math.hypot(...s) < 1e-3) return [pan, tilt];
    const c = Math.cos(h.yaw * D), q = Math.sin(h.yaw * D), nx = c * s[0] + q * s[1], ny = c * s[1] - q * s[0], f = Math.hypot(nx, ny);
    const T = Math.atan2(s[2], f) / D, P = f > 1e-6 ? Math.atan2(nx, -ny) / D : pan;
    const p1 = wrap(P - pan), t1 = wrap(T - tilt), p2 = wrap(P + 180 - pan), t2 = wrap(180 - T - tilt);
    const two = Math.max(Math.abs(p2), Math.abs(t2)) < Math.max(Math.abs(p1), Math.abs(t1)) - 1e-9;
    return [pan + (two ? p2 : p1), tilt + (two ? t2 : t1)];
  }
  function beam(h, pan, tilt) {                                                                       // where the light goes from a mirror at these angles
    const p = (pan + h.yaw) * D, t = tilt * D, n = [Math.cos(t) * Math.sin(p), -Math.cos(t) * Math.cos(p), Math.sin(t)], k = 2 * (h.a[0] * n[0] + h.a[1] * n[1] + h.a[2] * n[2]);
    return h.a.map((v, i) => v - k * n[i]);
  }
  // A hand: x 0 left to 1 right, y 0 near to 1 far, z 0 low to 1 high, turn in degrees (+ = anticlockwise from above).
  const ring = (r, z, turn) => heads.map(h => [r * Math.cos(h.az + turn * D), r * Math.sin(h.az + turn * D), z]);
  const twistOf = h => 150 * clamp(h.turn / 42, -1, 1);
  // Notes: the mirrors drift slowly by themselves, a beam lights when it is touched. Phases as in the clip (gen.py, seed 4).
  const PH = [[[6.07603,3.43836],[4.49132,4.38396],[6.13411,0.03915],[2.73188,4.89701],[5.42235,6.17889],[3.75316,0.05646],[0.27747,6.01083],[5.9626,4.94051],[1.08803,0.47092],[1.0554,4.60796],[3.31695,5.89094],[0.6798,0.99415],[3.29493,4.00622],[4.08285,2.4938],[4.82175,1.12453],[3.15751,4.31446]],[[3.48554,3.92656],[2.27988,4.00589],[3.12773,1.14634],[2.71322,5.21623],[5.68419,2.54359],[3.59485,5.31208],[3.74282,0.53194],[1.54223,4.60302],[3.23417,3.7923],[3.39339,0.8117],[2.28488,4.82397],[0.69001,4.29784],[3.59173,5.30117],[5.09029,3.20596],[4.19043,0.93448],[5.43982,2.20091]],[[2.96957,2.46792],[2.74428,1.63942],[2.63287,5.67008],[3.918,0.52266],[4.26431,5.19005],[0.36995,3.84419],[4.77226,4.99151],[5.93005,1.09189],[2.92476,4.79403],[6.16512,6.11529],[0.10035,3.41359],[4.1311,3.36089],[2.77303,1.71199],[4.57585,0.03973],[3.96904,1.80979],[4.9105,2.22516]]], drift = (j, i, w, t) => (Math.sin(w * t + PH[j][i][0]) + .5 * Math.sin(1.7 * w * t + PH[j][i][1])) / 1.5;
  const hue = h => [0, 4, 2].map(o => clamp(Math.abs((h * 6 + o) % 6 - 3) - 1, 0, 1) * .85 + .15);
  const looks = {
    converge: { aim: h => { const p = [2.3 * (h.x - .5), 2.1 * (h.y - .5), 5 + 1.4 * (h.z - .5)]; return heads.map(() => p); },
      colour: () => heads.map((_, i) => mix([.02, 1, .16], [.1, .6, 1], Math.sin(Math.PI * (i + .5) / N) ** 2)) },
    twist: { aim: h => ring(2.5, 6.5 + 1.5 * (h.z - .5), twistOf(h)),
      colour: () => heads.map((_, i) => mix([.03, .16, 1], [.55, .02, 1], Math.sin(Math.PI * (i + .5) / N) ** 2)) },
    wave: { aim: h => {
        const A = Math.atan2(h.y - .5, h.x - .5), r = Math.min(Math.hypot(h.x - .5, h.y - .5) / .36, 1);
        return heads.map(q => { const l = Math.tan(50 * D * r * (1 + Math.cos(q.az - A)) / 2), g = .19 * l, c = Math.cos(q.az), s = Math.sin(q.az); return [R * c + 5 * (-l * c - g * s), R * s + 5 * (-l * s + g * c), 6.235]; });
      }, colour: h => { const A = Math.atan2(h.y - .5, h.x - .5), r = Math.min(Math.hypot(h.x - .5, h.y - .5) / .2, 1); return heads.map(q => mix([1, .4, .05], [1, .02, .38], smooth(1.2 * (1 + r * Math.cos(q.az - A)) / 2 - .1))); } },
  };
  looks.notes = { aim: (h, t = 0) => heads.map((q, i) => [q.p[0] * .25 + 1.25 * drift(0, i, .45, t), q.p[1] * .25 + 1.25 * drift(1, i, .40, t), 6.3 + .6 * drift(2, i, .5, t)]),
    colour: () => heads.map((_, i) => hue((.36 + .76 * i / N) % 1)) };
  function mix(a, b, w) { return a.map((v, i) => v + (b[i] - v) * w); }
  // The hand of the clips, for when nobody touches the page. Loops every 8 seconds.
  const TAU = 2 * Math.PI, auto = {
    converge: t => { const w = TAU * t / 8; return { x: .5 + .40 * Math.cos(w + .35) + .05 * Math.sin(2 * w), y: .5 + .24 * Math.sin(2 * w + 1.2) + .06 * Math.sin(w), z: .5 + .16 * Math.sin(w + 2), turn: 0 }; },
    twist: t => { const w = TAU * t / 8, K = [[.3, 1], [3.2, -1], [3.9, -1], [6.8, 1], [7.6, 1], [8.3, 1]]; let u = t % 8; if (u < .3) u += 8; let g = 1; for (let i = 0; i < 5; i++) if (u >= K[i][0] && u <= K[i + 1][0]) g = K[i][1] + smooth((u - K[i][0]) / (K[i + 1][0] - K[i][0])) * (K[i + 1][1] - K[i][1]); return { x: .5 - .2 * g, y: .5, z: .5, turn: 42 * g }; },
    notes: t => { const K = [[0, .06], [1.1, .30], [1.5, .30], [2.5, .60], [2.8, .60], [4.0, .94], [4.5, .94], [6.0, .30], [6.3, .30], [7.4, .06], [8, .06]], u = t % 8; let x = .06; for (let i = 0; i < 10; i++) if (u >= K[i][0]) x = K[i][1] + smooth((u - K[i][0]) / (K[i + 1][0] - K[i][0])) * (K[i + 1][1] - K[i][1]); return { x, y: .5 + .12 * Math.sin(TAU * t / 8), z: .5, turn: 0 }; },
    wave: t => { const w = TAU * t / 8 + Math.PI / 2; return { x: .5 + .36 * Math.cos(w), y: .5 + .36 * Math.sin(w), z: .5, turn: 0 }; },
  };
  // The motors: fastest possible within the real limits of the heads (360 deg/s, 150 rad/s2), without overshoot.
  const VMAX = 360, AMAX = 8594;
  class Head { constructor() { this.x = [0, 75]; this.v = [0, 0]; }
    step(to, dt) { for (let k = 0; k < 2; k++) {
      const e = to[k] - this.x[k], want = Math.sign(e) * Math.min(VMAX, Math.sqrt(2 * AMAX * .8 * Math.abs(e)), Math.abs(e) / dt);
      this.v[k] += clamp(want - this.v[k], -AMAX * dt, AMAX * dt); this.x[k] += this.v[k] * dt; } } }
  return { N, R, MIRROR, LENS, heads, solve, beam, looks, auto, Head, clamp, smooth, wrap, twistOf };
})();
if (typeof module !== 'undefined') module.exports = Core;
