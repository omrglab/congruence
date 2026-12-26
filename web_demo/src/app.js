(() => {
  const C = Core, N = C.N, canvas = document.getElementById('c'); let gl;
  try { gl = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); } catch (e) { document.getElementById('no').style.display = 'grid'; return; }
  gl.outputColorSpace = THREE.LinearSRGBColorSpace; gl.setClearColor(0x000000, 1);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(31, 1, .5, 80); cam.up.set(0, 0, 1);
  const add = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }, time = { value: 0 }, px = { value: 1 };

  // ---- beams: one flat strip each, always turned to the camera; thin bright core, wide soft glow, haze that drifts
  const BEAM = 26, strips = 2 * N, from = new Float32Array(3 * strips), to = new Float32Array(3 * strips), col = new Float32Array(3 * strips), power = new Float32Array(strips);
  const bg = new THREE.InstancedBufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3)); bg.setIndex([0, 1, 2, 0, 2, 3]); bg.instanceCount = strips;
  const at = (k, a, n) => { const b = new THREE.InstancedBufferAttribute(a, n); b.setUsage(THREE.DynamicDrawUsage); bg.setAttribute(k, b); return b; };
  const aF = at('aFrom', from, 3), aT = at('aTo', to, 3), aC = at('aCol', col, 3), aP = at('aPow', power, 1);
  const noise = `float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
    float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`;
  const beams = new THREE.Mesh(bg, new THREE.ShaderMaterial({ ...add, depthTest: true, side: THREE.DoubleSide, uniforms: { time, px },
    vertexShader: `attribute vec3 aFrom,aTo,aCol;attribute float aPow;varying vec3 vC,vW;varying float vS,vA,vP,vR;uniform float px;
      void main(){vec3 p=mix(aFrom,aTo,position.x),ax=normalize(aTo-aFrom),see=normalize(cameraPosition-p),s=normalize(cross(ax,see));
      float d=distance(cameraPosition,p),w=max(.17,px*d*9.);vS=position.y;vA=position.x*distance(aFrom,aTo);vC=aCol;vP=aPow;vR=max(.011,px*d*.75)/w;
      p+=s*position.y*w;vW=p;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
    fragmentShader: `precision highp float;varying vec3 vC,vW;varying float vS,vA,vP,vR;uniform float time;${noise}
      void main(){float r=abs(vS),core=exp(-r*r/(vR*vR*2.)),glow=pow(1.-r,3.)*.26+exp(-r*r*40.)*.20;
      float haze=.62+.75*n3(vW*vec3(1.1,1.1,.7)+vec3(time*.10,time*.05,-time*.06));
      float len=exp(-vA*.045)*smoothstep(26.,16.,vA);
      vec3 c=vC*(core*1.15+glow*haze)+vec3(core*core*.22);gl_FragColor=vec4(c*vP*len*mix(1.,haze,.35),1.);}` }));
  beams.frustumCulled = false; beams.renderOrder = 3; scene.add(beams);
  C.heads.forEach((h, i) => { from.set([0, 0, C.LENS], 3 * (N + i)); to.set(h.p, 3 * (N + i)); power[N + i] = .10; from.set(h.p, 3 * i); power[i] = 1; });

  // ---- mirror units
  const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer, lit = `
      varying vec3 vP,vG;varying float vK;uniform vec3 eye;
      void main(){vec3 n=normalize(cross(dFdx(vP),dFdy(vP))),e=normalize(eye-vP);if(dot(n,e)<0.)n=-n;
      float up=max(n.z,0.),rim=pow(1.-max(dot(n,e),0.),3.);vec3 c;
      if(vK<.5)c=vec3(.030,.031,.036)*(.5+up)+vG*(.05*up+.07*rim+.015);
      else if(vK<1.5)c=vec3(.10)*(.4+up)+vG*.05;
      else if(vK<2.5)c=vec3(.05,.055,.065)*(.6+up)+vG*(.55*up+.15);
      else if(vK<3.5)c=vG*.85+.02;
      else c=vG*.55+.01;
      gl_FragColor=vec4(pow(c,vec3(.80)),1.);}`;
  const mat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { eye: { value: cam.position } }, vertexShader: `attribute float kind;varying vec3 vP,vG;varying float vK;
      void main(){vec4 p=modelMatrix*instanceMatrix*vec4(position,1.);vP=p.xyz;vK=kind;vG=instanceColor;gl_Position=projectionMatrix*viewMatrix*p;}`, fragmentShader: 'precision highp float;' + lit });
  const parts = {}; for (const k of ['base', 'yoke', 'tilt']) {
    const g = new THREE.BufferGeometry(), v = new Int16Array(bytes(UNIT[k].v)), f = new Float32Array(v.length); for (let i = 0; i < v.length; i++) f[i] = v[i] / 1e4;
    g.setAttribute('position', new THREE.BufferAttribute(f, 3)); g.setAttribute('kind', new THREE.BufferAttribute(Float32Array.from(new Uint8Array(bytes(UNIT[k].c))), 1)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(bytes(UNIT[k].i)), 1));
    const m = parts[k] = new THREE.InstancedMesh(g, mat, N); m.setColorAt(0, new THREE.Color(1, 1, 1)); m.frustumCulled = false; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); scene.add(m);
  }
  const Rz = a => new THREE.Matrix4().makeRotationZ(a), Rx = a => new THREE.Matrix4().makeRotationX(a), D = Math.PI / 180;
  const stand = C.heads.map(h => new THREE.Matrix4().makeTranslation(...h.p).multiply(Rz(h.yaw * D)));
  stand.forEach((m, i) => parts.base.setMatrixAt(i, m));
  // the ring platform the units stand on (shape and light: ../../touchdesigner/changes_ready/platform/deck.py), a faint floor grid, the projector
  const leds = C.heads.map(() => new THREE.Vector3()), pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(new Int16Array(bytes(PLATFORM.v)), v => v / 1e4), 3)); pg.setIndex(new THREE.BufferAttribute(new Uint16Array(bytes(PLATFORM.i)), 1));
  const deck = new THREE.Mesh(pg, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { gc: { value: leds }, gp: { value: C.heads.map(h => new THREE.Vector2(h.p[0], h.p[1])) } },
    vertexShader: 'varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}',
    fragmentShader: `precision highp float;varying vec3 vP;uniform vec3 gc[16];uniform vec2 gp[16];
      #define UNITS 16
      #define LED(i) gc[i]
      #define AT(i) gp[i]
      ${PLATFORM.light}
      void main(){vec3 n=normalize(cross(dFdx(vP),dFdy(vP)));gl_FragColor=vec4(deckLight(vP,n,normalize(cameraPosition-vP),.95),1.);}` })); deck.frustumCulled = false; scene.add(deck);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShaderMaterial({ ...add,
    vertexShader: 'varying vec2 vP;void main(){vP=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `precision highp float;varying vec2 vP;
      void main(){vec2 g=abs(fract(vP+.5)-.5)/fwidth(vP);float l=1.-min(min(g.x,g.y),1.),f=exp(-dot(vP,vP)*.012);gl_FragColor=vec4(vec3(.050,.052,.060)*l*f,1.);}` })); scene.add(floor);
  const dot = new THREE.Mesh(new THREE.BoxGeometry(.26, .2, .14), new THREE.MeshBasicMaterial({ color: 0x15151a })); dot.position.set(0, 0, C.LENS + .07); scene.add(dot);
  // a finger that shows what to do, until somebody touches
  const finger = document.getElementById('finger'), tip = new THREE.Vector3(); let touched = false, travel = 0;

  // ---- camera: the whole ring always fits, upright or wide
  function size() {
    const w = innerWidth, h = innerHeight, a = w / h, half = Math.tan(11.6 * D); let v = 2 * Math.atan(half / a) / D; const wide = v < 34; if (wide) v = 34; v = Math.min(v, 60);
    gl.setPixelRatio(Math.min(devicePixelRatio || 1, quality)); gl.setSize(w, h, false); cam.fov = v; cam.aspect = a;
    cam.position.set(0, -15, 4.6); cam.lookAt(0, 0, wide ? 3.45 : 4.0); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); px.value = 2 * Math.tan(v * D / 2) / (h * gl.getPixelRatio());
  }
  let quality = 2;

  // ---- the hand
  let look = 'converge', still = -9, seen = 0, blend = 1, now = 0, start = 0; const hand = { x: .5, y: .5, z: .5, turn: 0 }, want = { ...hand }, held = new Map();
  const ray = new THREE.Raycaster(), wall = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), hit = new THREE.Vector3();
  function place(e) {                                                     // finger on the glass > point on an upright wall through the ring's middle > hand
    ray.setFromCamera(new THREE.Vector2(2 * e.clientX / innerWidth - 1, 1 - 2 * e.clientY / innerHeight), cam); if (!ray.ray.intersectPlane(wall, hit)) return;
    const X = hit.x, Z = hit.z; seen = now;
    if (look === 'converge') Object.assign(want, { x: .5 + C.clamp(X, -1.5, 1.5) / 2.3, y: .5, z: .5 + (C.clamp(Z, 4.2, 6.1) - 5) / 1.4, turn: 0 });      // the beams meet under the finger
    if (look === 'twist') Object.assign(want, { x: .5, y: .5, z: C.clamp((Z - 2) / 5, 0, 1), turn: 42 * C.clamp(X / 2.1, -1, 1) });
    if (look === 'notes') Object.assign(want, { x: C.clamp(.5 + X / 5.4, 0, 1), y: C.clamp(.5 + (Z - 2.4) / 4, 0, 1), z: .5, turn: 0 });
    if (look === 'wave') { const A = Math.atan2(Z - 4.3, X), r = Math.min(Math.hypot(X, Z - 4.3) / 1.8, 1); Object.assign(want, { x: .5 + .36 * r * Math.cos(A), y: .5 + .36 * r * Math.sin(A), z: .5, turn: 0 }); }
  }
  // Notes: the beams are strings. A finger that crosses one, or taps close to it, plays it. At most 4 at once, as in the show.
  const played = new Float64Array(N).fill(-9), last2 = new Map(), glow = new Float32Array(N); let queue = [], dim = 0, notesT = 0; const pA = new THREE.Vector3(), pB = new THREE.Vector3();
  const strings = () => C.heads.map((h, i) => { const d = C.beam(h, ...motors[i].x), px = v => [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; pA.set(...h.p).project(cam); pB.set(h.p[0] + 9 * d[0], h.p[1] + 9 * d[1], h.p[2] + 9 * d[2]).project(cam); return [px(pA), px(pB)]; });
  const side = (a, b, p) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
  function strum(p, q, tap) {
    let best = [28, -1]; strings().forEach(([a, b], i) => {
      if (tap) { const l = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2, w = C.clamp(((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / l, 0, 1), d = Math.hypot(a[0] + w * (b[0] - a[0]) - q[0], a[1] + w * (b[1] - a[1]) - q[1]); if (d < best[0]) best = [d, i]; }
      else if (side(a, b, p) * side(a, b, q) < 0 && side(p, q, a) * side(p, q, b) < 0) queue.push(i);
    }); if (tap && best[1] >= 0) queue.push(best[1]);
  }
  function pluck() { let n = 0; for (const i of new Set(queue)) if (now - played[i] > .12 && n++ < 4) { played[i] = now; Sound.hit(i, C.looks.notes.aim(hand, notesT)[i][2] - 6); } queue = []; }
  const ghost = h => look === 'notes' ? [(h.x - .5) * 5.4, 0, 2.4 + (h.y - .5) * 4] : look === 'converge' ? [2.3 * (h.x - .5), 2.1 * (h.y - .5), 5 + 1.4 * (h.z - .5)] : look === 'twist' ? [h.turn / 42 * 2.1, 0, 4.5] : [(h.x - .5) * 5, 0, 4.3 + (h.y - .5) * 5];
  canvas.addEventListener('pointerdown', e => { try { canvas.setPointerCapture(e.pointerId); } catch (_) { } held.set(e.pointerId, 1); touched = true; place(e); if (look === 'notes') { last2.set(e.pointerId, [e.clientX, e.clientY]); strum(0, [e.clientX, e.clientY], true); } e.preventDefault(); });
  canvas.addEventListener('pointermove', e => { if (e.pointerType === 'mouse' && (travel += Math.hypot(e.movementX || 0, e.movementY || 0)) > 250) touched = true;      // a mouse steers without a click
    if (e.pointerType === 'mouse' || held.has(e.pointerId) && held.keys().next().value === e.pointerId) place(e);
    if (look === 'notes' && (e.pointerType === 'mouse' || held.has(e.pointerId))) { const q = [e.clientX, e.clientY], p = last2.get(e.pointerId); if (p) strum(p, q); last2.set(e.pointerId, q); } });
  for (const k of ['pointerup', 'pointercancel']) canvas.addEventListener(k, e => { held.delete(e.pointerId); if (e.pointerType !== 'mouse') last2.delete(e.pointerId); });
  canvas.addEventListener('pointerleave', e => last2.delete(e.pointerId));
  for (const k of ['touchstart', 'touchmove', 'gesturestart']) document.addEventListener(k, e => { if (e.target === canvas) e.preventDefault(); }, { passive: false });
  const buttons = [...document.querySelectorAll('nav button')];
  const soundB = document.getElementById('sound'); soundB.addEventListener('click', async () => { const on = await Sound.toggle(); soundB.textContent = on ? 'Sound on' : 'Sound off'; soundB.setAttribute('aria-pressed', on); });      // Twist and Notes have a sound
  function choose(k) { if (!C.looks[k]) return; look = k; start = now; seen = -99; blend = 1; buttons.forEach(b => b.setAttribute('aria-pressed', b.dataset.look === k)); soundB.hidden = k !== 'twist' && k !== 'notes'; queue = []; last2.clear(); }
  buttons.forEach(b => b.addEventListener('click', () => { choose(b.dataset.look); history.replaceState(null, '', '#' + b.dataset.look); }));

  // ---- every frame: hand > looks > mirror angles > motors > beams
  const motors = C.heads.map(() => new C.Head()), aim = C.heads.map(() => [0, 75]), shown = C.heads.map(() => [0, 0, 0]), M = new THREE.Matrix4(), K = new THREE.Color(); let left = 0;
  function step(dt) {
    now += dt; const mine = now - seen < 4 || held.size > 0; blend += ((mine ? 0 : 1) - blend) * (1 - Math.exp(-dt / (mine ? .08 : .7)));
    const auto = C.auto[look](now - start), w = 1 - Math.exp(-dt / .06); for (const k in hand) hand[k] += (want[k] + (auto[k] - want[k]) * blend - hand[k]) * w;
    notesT += dt; if (look === 'notes') { if (!mine && blend > .6) { tip.set(...ghost(hand)).project(cam); const q = [(tip.x + 1) / 2 * innerWidth, (1 - tip.y) / 2 * innerHeight], p = last2.get('ghost'); if (p) strum(p, q); last2.set('ghost', q); } else last2.delete('ghost'); pluck(); }
    dim += ((look === 'notes' ? 1 : 0) - dim) * (1 - Math.exp(-dt / .25)); for (let i = 0; i < N; i++) { const u = now - played[i]; glow[i] = 1 - dim + dim * (.15 + .85 * (u < .16 ? 1 : Math.exp(-(u - .16) / .28))); }
    const T = C.looks[look].aim(hand, notesT), colours = C.looks[look].colour(hand), slow = 1 - Math.exp(-dt / .25);
    C.heads.forEach((h, i) => {
      aim[i] = C.solve(h, T[i], ...aim[i]); left = Math.max(1, Math.round(dt * 240)); for (let q = 0; q < left; q++) motors[i].step(aim[i], dt / left);
      for (let q = 0; q < 3; q++) shown[i][q] += (colours[i][q] - shown[i][q]) * slow;
    });
    return auto;
  }
  function draw(auto) {
    C.heads.forEach((h, i) => {
      const [p, t] = motors[i].x, d = C.beam(h, p, t), c = shown[i].map(v => v * (.05 + .95 * glow[i])), full = shown[i]; power[i] = glow[i]; power[N + i] = .10 * glow[i];
      for (let q = 0; q < 3; q++) { to[3 * i + q] = h.p[q] + BEAM * d[q]; col[3 * i + q] = full[q]; col[3 * (N + i) + q] = full[q] * .7 + .1; }
      M.copy(stand[i]).multiply(Rz(p * D)); parts.yoke.setMatrixAt(i, M); M.multiply(Rx(-t * D)); parts.tilt.setMatrixAt(i, M);
      K.setRGB(c[0], c[1], c[2]); for (const k in parts) parts[k].setColorAt(i, K); leds[i].set(c[0], c[1], c[2]);
    });
    for (const a of [aF, aT, aC, aP]) a.needsUpdate = true; for (const k in parts) { parts[k].instanceMatrix.needsUpdate = true; parts[k].instanceColor.needsUpdate = true; }
    tip.set(...ghost(hand)).project(cam); finger.style.transform = `translate(${(tip.x + 1) / 2 * innerWidth}px,${(1 - tip.y) / 2 * innerHeight}px)`; finger.style.opacity = touched ? 0 : .95 * C.smooth(blend * 1.4 - .4);
    Sound.follow(C.twistOf(hand), look === 'twist', look === 'notes'); time.value = now; gl.render(scene, cam);
  }
  let last = 0, slowFrames = 0;
  function frame(ms) {
    const real = (ms - last) / 1000, dt = Math.min(real, .05); last = ms; if (dt > 0) draw(step(dt));
    slowFrames = real > .2 ? 0 : real > .024 ? slowFrames + 1 : Math.max(0, slowFrames - .5); if (slowFrames > 45 && quality > 1) { quality = Math.max(1, quality - .5); slowFrames = 0; size(); }      // slower phones: fewer pixels instead of a jerk
    requestAnimationFrame(frame);
  }
  addEventListener('resize', size); addEventListener('hashchange', () => choose(location.hash.slice(1)));
  size(); choose(C.looks[location.hash.slice(1)] ? location.hash.slice(1) : 'converge'); Object.assign(hand, C.auto[look](0)); for (let i = 0; i < 180; i++) step(1 / 120); requestAnimationFrame(t => { last = t; requestAnimationFrame(frame); });
  window.demo = { played, strings, glow, time: () => now, motors, hand, cam, skip: s => { let a; for (let i = 0; i < s * 60; i++) a = step(1 / 60); draw(a); },      // for tests
    info: () => ({ look, blend, fov: cam.fov, quality, calls: gl.info.render.calls, triangles: gl.info.render.triangles }) };
})();
