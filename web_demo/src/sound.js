// Twist's sound: a 12 second loop of the show's real synth (filter open), closed by two lowpass filters and a gain that were measured against the synth. Starts only on a tap.
const Sound = (() => {
  let ac, f1, f2, vol, master, notes, on = false; const T = LOOP.table;
  const at = (v, k, log) => { const i = Math.min(T.findIndex(r => r[0] >= v), T.length - 1), b = T[i < 0 ? T.length - 1 : i], a = T[Math.max(T.indexOf(b) - 1, 0)], w = b === a ? 0 : (v - a[0]) / (b[0] - a[0]); return log ? a[k] * (b[k] / a[k]) ** w : a[k] + (b[k] - a[k]) * w; };
  function chain(c) {                                                    // also used by the test with an offline context
    const x = {}; x.f1 = c.createBiquadFilter(); x.f2 = c.createBiquadFilter(); x.vol = c.createGain(); x.master = c.createGain(); x.f1.type = x.f2.type = 'lowpass'; x.f1.connect(x.f2).connect(x.vol).connect(x.master).connect(c.destination); return x;
  }
  // Notes: 30 recorded chirps (15 pitches, soft and hard) without echo; the synth's echo, measured, is added here
  function chirper(c, buf) {
    const x = { bus: c.createGain(), out: c.createGain() }, d = c.createDelay(1), wet = c.createGain(), fb = c.createGain(); d.delayTime.value = CHIRPS.echo; wet.gain.value = CHIRPS.wet; fb.gain.value = CHIRPS.feedback;
    x.bus.connect(x.out); x.bus.connect(d); d.connect(wet).connect(x.out); d.connect(fb).connect(d); x.out.connect(c.destination);
    const s = buf.getChannelData(0); let i = 0; while (i < s.length && Math.abs(s[i]) < CHIRPS.level) i++; const shift = i / buf.sampleRate - CHIRPS.first;      // browsers put different silence before an mp3
    x.hit = (beam, up, when) => {                                        // like sounds.py: note = beam % 15, velocity from how far the beam points above 6 m
      const v = C01((75 + 25 * up / 1.5 - 68.33) / 13.34, -1, 3), hard = v > .5 ? 1 : 0, want = CHIRPS.soft + (CHIRPS.hard - CHIRPS.soft) * v, n = c.createBufferSource(), g = c.createGain();
      n.buffer = buf; g.gain.value = want / (hard ? CHIRPS.hard : CHIRPS.soft); n.connect(g).connect(x.bus); n.start(when || c.currentTime, Math.max(0, CHIRPS.lead + (beam % 15 * 2 + hard) * CHIRPS.slot + shift), CHIRPS.length);
    };
    return x;
  }
  const C01 = (v, a, b) => Math.min(Math.max(v, a), b);
  const bytes = m => Uint8Array.from(atob(m), c => c.charCodeAt(0)).buffer;
  const decode = (c, m = LOOP.mp3) => new Promise((ok, no) => { const p = c.decodeAudioData(bytes(m), ok, no); if (p && p.catch) p.catch(no); });
  function play(c, x, buf) { const s = c.createBufferSource(); s.buffer = buf; s.loop = true; s.loopStart = LOOP.start; s.loopEnd = LOOP.start + LOOP.length; s.connect(x.f1); s.start(0, LOOP.start); return s; }
  const values = twist => { const v = Math.min(Math.abs(twist), 150); return [at(v, 1, 1), at(v, 2), at(v, 3), at(v, 4, 1)]; };
  function hit(beam, up) { if (on && notes && ac.state === 'running') notes.hit(beam, up); }
  function follow(twist, audible, chirps) {
    if (notes) notes.out.gain.setTargetAtTime(on && chirps ? 1 : 0, ac.currentTime, chirps ? .02 : .15);
    if (!ac || !f1) return; const [fc, q1, q2, g] = values(twist), t = ac.currentTime, top = ac.sampleRate * .45;
    f1.frequency.setTargetAtTime(Math.min(fc, top), t, .015); f2.frequency.setTargetAtTime(Math.min(fc, top), t, .015); f1.Q.setTargetAtTime(q1, t, .015); f2.Q.setTargetAtTime(q2, t, .015); vol.gain.setTargetAtTime(g, t, .015);
    master.gain.setTargetAtTime(on && audible ? 1 : 0, t, on && audible ? .15 : .08);
  }
  async function toggle() {
    on = !on; if (!on) return on;
    if (!ac) { ac = new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); const x = chain(ac); x.master.gain.value = 0; const [buf, ch] = await Promise.all([decode(ac), decode(ac, CHIRPS.mp3)]); play(ac, x, buf); ({ f1, f2, vol, master } = x); notes = chirper(ac, ch); notes.out.gain.value = 0; } else ac.resume();
    return on;
  }
  document.addEventListener('visibilitychange', () => { if (ac) document.hidden ? ac.suspend() : on && ac.resume(); });
  return { toggle, follow, hit, chirper, chain, decode, play, values, state: () => ({ on, ac: ac && ac.state, master: master && master.gain.value, cutoff: f1 && f1.frequency.value, gain: vol && vol.gain.value }) };
})();
