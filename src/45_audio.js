// ===================== audio =====================
// Everything is generated: engine (rumble, roar, compressor whine, afterburner crackle / piston firing order), guns as a
// continuous burst, seeker growl and radar tones, warning receiver, explosions that arrive late and dull from far away.
// The cockpit voice is switched off for now (its words are in tools/voice/voice.js; copied to src/46_voice.js the game speaks again).
// The alarm of the warning receiver is the one of a recording the user sent, rebuilt from measurements: C sharp 5 and F sharp 4 in
// turn, the strength of their overtones in dB, and four speeds: seconds of one round, seconds of the first note, loudness.
const ALARM = { notes: [[554.365, [-11.8, -18.5, -29.8, -32.5, -39.4, -29.2]], [369.994, [-37.5, -22, -17.4, -27.8, -39.5, -33, -48.5, -42.4, -39.7, -56.3]]],
  level: [null, [0.45, 0.2235, 0.27], [0.2655, 0.1315, 0.46], [0.1553, 0.0755, 0.57], [0.0893, 0.0445, 0.6]] };   // 1 somebody aims at us, 2 locked, 3 missile on its way, 4 about to arrive
// What the voice says: how often in a row, seconds from one word to the next, the pause after the last one, how urgent it is; `once`: not again within so many seconds
// (lock and missile keep step with their alarm: two rounds and four rounds to a word)
const SAY = { pull: { n: 2, step: 0.6, rest: 0.3, rank: 4 }, missile: { n: 3, step: 0.6212, rest: 0.1553, rank: 3 }, lock: { n: 3, step: 0.531, rest: 0.2655, rank: 2 }, overg: { n: 2, step: 0.95, rest: 0.4, rank: 1, once: 5.2 } }, VOICE_GAIN = 0.7;
const AU = {
  ctx: null, master: null, noise: null, vol: 0.7, muted: false, eng: null, lock: null, say: true,
  init() {
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return; }
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
    try { this.ctx = new C(); } catch (e) { return; }
    const ctx = this.ctx, len = ctx.sampleRate * 3, mk = fn => { const b = ctx.createBuffer(1, len, ctx.sampleRate), d = b.getChannelData(0); fn(d); return b; };
    const cmp = ctx.createDynamicsCompressor(); cmp.threshold.value = -16; cmp.knee.value = 18; cmp.ratio.value = 5; cmp.attack.value = 0.004; cmp.release.value = 0.22; cmp.connect(ctx.destination); this.out = cmp;
    this.master = ctx.createGain(); this.master.gain.value = this.muted ? 0 : this.vol; this.master.connect(cmp);
    // world: engines, guns, explosions (dulled inside the cockpit); cabin: tones and switches
    this.world = ctx.createBiquadFilter(); this.world.type = 'lowpass'; this.world.frequency.value = 18000; this.world.Q.value = 0.3; this.world.connect(this.master); this.cabin = ctx.createGain(); this.cabin.connect(this.master);
    this.noise = mk(d => { for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1; });
    this.brown = mk(d => { let b = 0; for (let i = 0; i < len; i++) { b = (b + 0.02 * (Math.random() * 2 - 1)) / 1.02; d[i] = b * 3.4; } const f = 2000; for (let i = 0; i < f; i++) d[i] = d[i] * i / f + d[len - f + i] * (1 - i / f); });
    // afterburner: sparse sharp crackles in the roar
    this.crack = mk(d => { let e = 0; for (let i = 0; i < len; i++) { if (Math.random() < 0.0016) e = 0.5 + Math.random() * 0.7; e *= 0.9925; d[i] = (Math.random() * 2 - 1) * (0.16 + e); } });
    this.buildEngine(); this.buildAlarm(); this.buildVoice(); this.buildLock();
  },
  setVolume(v) { this.vol = v; if (this.master) this.master.gain.setTargetAtTime(this.muted ? 0 : v, this.ctx.currentTime, 0.05); },
  setMuted(m) { this.muted = m; this.setVolume(this.vol); },
  loop(buf, type, f, q, gain, dest) { const c = this.ctx, s = c.createBufferSource(), fl = c.createBiquadFilter(), g = c.createGain(); s.buffer = buf; s.loop = true; fl.type = type; fl.frequency.value = f; fl.Q.value = q; g.gain.value = gain; s.connect(fl); fl.connect(g); g.connect(dest); s.start(0, Math.random() * 2); return { s, f: fl, g }; },
  buildEngine() {
    const ctx = this.ctx, g = ctx.createGain(); g.gain.value = 0; g.connect(this.world); const E = this.eng = { g };
    E.rum = this.loop(this.brown, 'lowpass', 140, 0.5, 0, g); E.roar = this.loop(this.noise, 'bandpass', 520, 0.6, 0, g); E.hiss = this.loop(this.noise, 'bandpass', 2600, 0.5, 0, g); E.ab = this.loop(this.crack, 'lowpass', 900, 0.5, 0, g); E.abl = this.loop(this.brown, 'lowpass', 85, 0.9, 0, g);
    const osc = (type, f, v) => { const o = ctx.createOscillator(), q = ctx.createGain(); if (typeof type === 'string') o.type = type; else o.setPeriodicWave(type); o.frequency.value = f; q.gain.value = v; o.connect(q); q.connect(g); o.start(); return { o, g: q }; };
    E.w1 = osc('sine', 2400, 0); E.w2 = osc('sine', 3610, 0); E.w3 = osc('triangle', 1190, 0);   // compressor and turbine stages
    const n = 24, re = new Float32Array(n), im = new Float32Array(n); for (let i = 1; i < n; i++) im[i] = (i % 6 === 0 ? 1 : i % 3 === 0 ? 0.55 : 0.2) / Math.pow(i, 0.55); E.p1 = osc(ctx.createPeriodicWave(re, im), 22, 0); E.p2 = osc(ctx.createPeriodicWave(re, im), 22.3, 0); // twelve cylinders, a little uneven
    E.wind = this.loop(this.noise, 'bandpass', 1100, 0.4, 0, this.master); E.buf = this.loop(this.brown, 'lowpass', 55, 1.2, 0, this.master); E.cab = this.loop(this.noise, 'bandpass', 420, 0.35, 0, this.master); E.br = this.loop(this.noise, 'bandpass', 950, 1.6, 0, this.cabin);
    // the nearest other aircraft, placed left / right
    const pan = ctx.createStereoPanner ? ctx.createStereoPanner() : null, og = ctx.createGain(); og.gain.value = 0; og.connect(pan || this.world); if (pan) pan.connect(this.world); E.oth = this.loop(this.noise, 'bandpass', 600, 0.55, 0.7, og); E.oth2 = this.loop(this.brown, 'lowpass', 160, 0.6, 1.1, og); E.og = og; E.pan = pan;
    // gun: noise chopped at the firing rate
    const gg = ctx.createGain(); gg.gain.value = 0; gg.connect(this.world); const chop = ctx.createGain(); chop.gain.value = 0.5; chop.connect(gg); const lfo = ctx.createOscillator(), lg = ctx.createGain(); lfo.type = 'sawtooth'; lfo.frequency.value = 60; lg.gain.value = -0.62; lfo.connect(lg); lg.connect(chop.gain); lfo.start(); const a = this.loop(this.noise, 'bandpass', 950, 0.55, 1.2, chop), b = this.loop(this.brown, 'lowpass', 260, 0.8, 1.9, chop); E.gun = { g: gg, lfo, a, b };
  },
  buildLock() {
    const ctx = this.ctx, o = ctx.createOscillator(), o2 = ctx.createOscillator(), lfo = ctx.createOscillator(), lg = ctx.createGain(), g = ctx.createGain(), f = ctx.createBiquadFilter(), am = ctx.createGain(), ag = ctx.createGain();
    f.type = 'lowpass'; f.frequency.value = 1600; lfo.frequency.value = 11; lg.gain.value = 0; lfo.connect(lg); lg.connect(o.frequency); lg.connect(o2.frequency); ag.gain.value = 0; lfo.connect(ag); ag.connect(am.gain); am.gain.value = 1;
    g.gain.value = 0; o.connect(f); o2.connect(f); f.connect(am); am.connect(g); g.connect(this.al.duck); o.start(); o2.start(); lfo.start(); this.lock = { o, o2, lfo, lg, ag, f, g, state: 0, kind: '', at: 0 };
  },
  // per frame: sounds of the viewer's own aircraft and of whatever passes close by
  frame(me, alive, inside) {
    if (!this.ctx) return; const E = this.eng, t = this.ctx.currentTime, S = (p, v, k = 0.12) => p.setTargetAtTime(v, t, k), prop = !!me.st.prop, thr = clamp((me.ctrl.thr - 0.15) / 0.85, 0, 1), ab = me.abOn ? 1 : 0, v = me.speed, on = alive ? 1 : 0;
    S(this.world.frequency, inside ? 1150 : 18000, 0.15); S(E.g.gain, on * (inside ? 0.62 : 0.5), 0.25);
    if (prop) { const f = 21 + thr * 24 + ab * 4; S(E.p1.o.frequency, f); S(E.p2.o.frequency, f * 1.013); S(E.p1.g.gain, 0.16 + thr * 0.12); S(E.p2.g.gain, 0.13 + thr * 0.1); S(E.rum.g.gain, 0.3 + thr * 0.3); S(E.rum.f.frequency, 180); S(E.roar.g.gain, 0.08 + thr * 0.1); S(E.roar.f.frequency, 300 + thr * 260); for (const k of ['w1', 'w2', 'w3']) S(E[k].g.gain, 0); S(E.hiss.g.gain, 0.02); S(E.ab.g.gain, 0); S(E.abl.g.gain, 0); }
    else { S(E.p1.g.gain, 0); S(E.p2.g.gain, 0); S(E.rum.g.gain, 0.42 + thr * 0.4); S(E.rum.f.frequency, 110 + thr * 90); S(E.roar.g.gain, 0.1 + thr * 0.26); S(E.roar.f.frequency, 380 + thr * 420); S(E.hiss.g.gain, 0.03 + thr * 0.07); const r = 0.62 + thr * 0.38 + ab * 0.03; S(E.w1.o.frequency, 2550 * r, 0.35); S(E.w2.o.frequency, 3830 * r, 0.35); S(E.w3.o.frequency, 1270 * r, 0.35); S(E.w1.g.gain, 0.014); S(E.w2.g.gain, 0.007); S(E.w3.g.gain, 0.012); S(E.ab.g.gain, ab * 0.85, ab ? 0.12 : 0.2); S(E.abl.g.gain, ab * 1.5, ab ? 0.1 : 0.25); }
    const q = clamp(v / me.perf.vab, 0, 1.1), g = Math.abs(me.g), stall = clamp(1.15 - v / me.perf.vs, 0, 1); S(E.wind.g.gain, on * (q * q * 0.1 + clamp(g / 12, 0, 1) * 0.05) * (inside ? 0.7 : 1), 0.2); S(E.wind.f.frequency, 700 + q * 1300, 0.2); S(E.buf.g.gain, on * (clamp((g - 7) / 6, 0, 1) * 0.9 + stall * 1.2), 0.1); S(E.cab.g.gain, on && inside ? 0.035 : 0, 0.2);
    // straining under G: short breaths in the mask
    const br = on && inside && g > 5.5 ? clamp((g - 5) / 5, 0, 1) : 0, ph = (t * 0.55) % 1; S(E.br.g.gain, br * (ph < 0.12 ? 0.26 : ph > 0.5 && ph < 0.62 ? 0.18 : 0.004), 0.03);
    // own gun
    const G = E.gun, fire = on && me.firing, rate = me.st.gunRate * (me.st.spin ? Math.max(0.3, me.spin) : 1) * (prop ? 2.2 : 1), heavy = me.st.gunDmg > 11; S(G.lfo.frequency, clamp(rate * (rate < 30 && !prop ? 2 : 1), 14, 75), 0.02); S(G.a.f.frequency, heavy ? 620 : 980, 0.02); S(G.g.gain, fire ? (inside ? 1.1 : 0.62) : 0, fire ? 0.008 : 0.045);
    // nearest other aircraft: louder and higher while it closes in
    let best = null, bd = 900; for (const p of Game.planes) if (p !== me && p.alive) { const d = p.pos.dist(R.cam.pos); if (d < bd) { bd = d; best = p; } }
    if (best) { const k = _a.subV(best.pos, R.cam.pos), d = k.len() || 1, vr = (k.x * (best.vel.x - me.vel.x) + k.y * (best.vel.y - me.vel.y) + k.z * (best.vel.z - me.vel.z)) / d, dop = clamp(340 / (340 + vr), 0.55, 1.9); k.irot(R.cam.q); if (E.pan) S(E.pan.pan, clamp(k.x / d, -1, 1) * 0.85, 0.05); S(E.og.gain, Math.pow(1 - bd / 900, 2.2) * 1.5 * (best.abOn ? 1.35 : 1), 0.06); S(E.oth.f.frequency, 620 * dop, 0.05); S(E.oth2.f.frequency, 170 * dop, 0.05); } else S(E.og.gain, 0, 0.1);
  },
  // silence everything continuous (menu, pause)
  engine() { if (!this.ctx) return; const E = this.eng, t = this.ctx.currentTime; for (const p of [E.g, E.og, E.gun.g, E.wind.g, E.buf.g, E.cab.g, E.br.g]) p.gain.setTargetAtTime(0, t, 0.12); this.world.frequency.setTargetAtTime(18000, t, 0.1); },
  // Seeker of the chosen missile, once per picture. state: 0 silent, 1 the lock builds up (p: how far), 2 complete; lost: the target is out of its sight for the moment.
  // Infrared: a growl that climbs and sharpens into a singing tone; radar: beeps that come faster and faster until they run together. A complete lock can last long, so after a
  // moment its tone steps back behind the engine; losing sight brings it out again, wavering
  setLock(state, kind, p = 0, lost = false) {
    if (!this.ctx) return; const L = this.lock, t = this.ctx.currentTime, S = (q, v, k = 0.03) => q.setTargetAtTime(v, t, k), hot = state === 2;
    if (!state) { if (L.state) { S(L.g.gain, 0, 0.04); L.state = 0; } return; }
    if (kind !== L.kind) { L.kind = kind; L.o.type = L.o2.type = kind === 'ir' ? 'sawtooth' : 'sine'; }
    if (hot && L.state !== 2) { L.at = t; this.tone(1320, 0.05, 0.05, 'sine', 0, 0, this.al.duck); this.tone(1760, 0.09, 0.05, 'sine', 0, 0.055, this.al.duck); } L.state = state;
    const calm = hot && !lost ? 0.3 + 0.7 * Math.exp(-Math.max(0, t - L.at - 0.5) / 0.5) : 1;
    if (kind === 'ir') { const f = hot ? (lost ? 540 : 640) : 165 + 215 * p * p; S(L.o.frequency, f); S(L.o2.frequency, f * 1.02 + 3); S(L.lfo.frequency, lost ? 9 : 23 + 11 * p); S(L.lg.gain, lost ? 60 : hot ? 14 : 26); S(L.ag.gain, hot ? 0.12 : 0.35 - 0.15 * p); S(L.f.frequency, hot ? 2100 : 620 + 900 * p); S(L.g.gain, (hot ? 0.05 : 0.085 - 0.03 * p) * calm); }
    else { const f = hot ? 1050 : 760 + 160 * p; S(L.o.frequency, f); S(L.o2.frequency, f); S(L.lfo.frequency, lost ? 4 : 5 + 11 * p); S(L.lg.gain, 0); S(L.ag.gain, hot && !lost ? 0 : 0.95); S(L.f.frequency, 3000); S(L.g.gain, 0.036 * calm); }
  },
  // ---------- warning receiver and cockpit voice ----------
  buildAlarm() {
    const c = this.ctx, r = c.sampleRate, duck = c.createGain(); duck.connect(this.cabin); this.al = { duck, g: null, level: 0, want: 0, since: 0, call: 0, next: 0 };
    this.al.round = ALARM.level.map(L => {
      if (!L) return null; const n = Math.round(L[0] * r), m = Math.round(L[1] * r), b = c.createBuffer(1, n, r), d = b.getChannelData(0);
      ALARM.notes.forEach(([f, db], k) => {
        const i0 = k ? m : 0, len = k ? n - m : m; db.forEach((q, h) => { const a = 10 ** (q / 20) * L[2], w = TAU * f * (h + 1) / r; for (let i = 0; i < len; i++) d[i0 + i] += a * Math.sin(w * i + h * h * 1.3); });
        for (let i = 0; i < len; i++) { const t = i / r; d[i0 + i] *= Math.min(1, t / 0.004, (len - i) / r / 0.004) * (0.84 + 0.29 * (i / len) ** 0.7 + (k ? 0 : 0.3 * Math.exp(-(((t - 0.01) / 0.01) ** 2)))); }   // the first note begins with an accent, then both swell
      });
      return b;
    });
  },
  buildVoice() {
    this.words = null; this.vo = { id: '', n: 0, next: 0, end: 0, had: [], last: {}, g: null, said: [] }; if (typeof VOICE === 'undefined') return; this.words = {};
    for (const id in VOICE) { const s = atob(VOICE[id]), b = this.ctx.createBuffer(1, s.length, 24000), d = b.getChannelData(0); for (let i = 0; i < s.length; i++) { const v = s.charCodeAt(i) - 128; d[i] = Math.sign(v) * (256 ** (Math.abs(v) / 127) - 1) / 255; } this.words[id] = b; }
  },
  // Once per picture while flying: how serious it is (see ALARM) and what else the voice has to say. Only the next moment is handed
  // to the sound card, so everything falls silent by itself as soon as nobody calls any more (menu, end of the flight).
  warn(level, more) {
    const c = this.ctx; if (!c) return; const t = c.currentTime, A = this.al, V = this.vo, ahead = clamp((t - A.call) * 2.5, 0.12, 0.5);
    if (t - A.call > 0.6) { A.level = A.want = 0; V.id = ''; V.n = 0; V.had = []; } A.call = t;
    // a radar that touches us, or lets go of us, for a blink is not worth a sound; a missile is, at once
    if (level !== A.want) { A.want = level; A.since = t; } const to = level > 2 || A.level > 2 || t - A.since >= (level > A.level ? 0.1 : 0.25) ? level : A.level;
    if (to !== A.level) { if (A.g) A.g.gain.setTargetAtTime(0, t, 0.006); A.g = null; A.level = to; A.next = 0; if (to) { A.g = c.createGain(); A.g.connect(A.duck); } }
    if (to) { if (A.next < t) A.next = t + 0.01; while (A.next < t + ahead) { const s = c.createBufferSource(); s.buffer = A.round[to]; s.connect(A.g); s.start(A.next); A.next += s.buffer.duration; } }
    if (this.words) this.speak(this.say ? more.concat(to > 2 ? 'missile' : to === 2 ? 'lock' : []).sort((a, b) => SAY[b].rank - SAY[a].rank) : [], t, ahead);
  },
  // The voice: goes on for as long as there is a reason to. When the reason is gone the word is finished, but not the phrase;
  // something urgent and new does not even wait for the end of the word
  speak(say, t, ahead) {
    const c = this.ctx, V = this.vo, now = say.find(id => SAY[id].rank > 2 && !V.had.includes(id)), cut = now && (!V.id || SAY[V.id].rank < SAY[now].rank);
    if (now || V.id && !say.includes(V.id)) V.n = 0; V.had = say; if (cut) { if (V.g) V.g.gain.setTargetAtTime(0, t, 0.008); V.next = t + 0.02; }
    if (V.next > t + ahead) return;
    if (V.n <= 0) { const L = say.filter(id => !SAY[id].once || t - (V.last[id] || -99) > SAY[id].once); V.id = (cut ? now : L.length > 1 && L[0] === V.id && SAY[L[1]].rank > 2 ? L[1] : L[0]) || ''; if (!V.id) return; V.n = SAY[V.id].n; V.last[V.id] = t; }   // pull up and missile take turns
    const S = SAY[V.id], s = c.createBufferSource(), at = Math.max(V.next, t + 0.01), G = this.al.duck.gain; s.buffer = this.words[V.id]; V.g = c.createGain(); V.g.gain.value = VOICE_GAIN; s.connect(V.g); V.g.connect(this.cabin); s.start(at);
    V.end = at + s.buffer.duration; V.next = at + S.step + (--V.n ? 0 : S.rest); G.cancelScheduledValues(at); G.setTargetAtTime(0.45, at, 0.012); G.setTargetAtTime(1, V.end + 0.06, 0.07); V.said.push([V.id, at]); if (V.said.length > 60) V.said.shift();   // the tones make room for it
  },
  tone(f, dur, vol, type = 'sine', f2, at = 0, dest) {
    if (!this.ctx) return; const t = this.ctx.currentTime + at, o = this.ctx.createOscillator(), g = this.ctx.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + 0.004); g.gain.setValueAtTime(vol, t + dur * 0.6); g.gain.exponentialRampToValueAtTime(0.0008, t + dur); o.connect(g); g.connect(dest || this.cabin); o.start(t); o.stop(t + dur + 0.02);
  },
  burst(dur, freq, vol, type = 'lowpass', q = 0.8, f2, at = 0, buf, dest) {
    if (!this.ctx) return; const t = this.ctx.currentTime + at, s = this.ctx.createBufferSource(); s.buffer = buf || this.noise; s.loop = true; const f = this.ctx.createBiquadFilter(); f.type = type; f.frequency.setValueAtTime(freq, t); f.Q.value = q; if (f2) f.frequency.exponentialRampToValueAtTime(f2, t + dur);
    const g = this.ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + 0.003); g.gain.exponentialRampToValueAtTime(0.0008, t + dur); s.connect(f); f.connect(g); g.connect(dest || this.world); s.start(t, Math.random() * 1.5); s.stop(t + dur + 0.05);
  },
  att(dist) { return clamp(1 - dist / 3200, 0, 1) ** 2; },
  // guns of others (our own is the continuous sound in frame()): at most a dozen cracks per second
  gun(dist, heavy) { if (!dist || !this.ctx) return; const a = this.att(dist), t = this.ctx.currentTime; if (a < 0.02 || t - (this.lastGun || 0) < 0.075) return; this.lastGun = t; const at = Math.min(dist / 340, 1.2); this.burst(heavy ? 0.13 : 0.1, heavy ? 700 : 1100, 0.4 * a, 'bandpass', 0.7, 240, at); },
  // sound needs time: a flash two kilometres away is heard six seconds later in reality, here at most 1.6 s
  boom(dist, big) {
    const a = Math.max(this.att(dist * 0.6), big ? 0.07 : 0); if (a < 0.01) return; const at = Math.min(dist / 340, 1.6), near = clamp(1 - dist / 900, 0, 1);
    if (near > 0) this.burst(0.09, 5200, 0.8 * near * a, 'highpass', 0.6, 0, at); this.burst(big ? 0.7 : 0.4, 400 + 2200 * near, (big ? 1.1 : 0.6) * a, 'lowpass', 0.7, 90, at); this.burst(big ? 2.8 : 1.3, 220 + 200 * near, (big ? 2.2 : 1.1) * a, 'lowpass', 0.6, 45, at + 0.02, this.brown); this.tone(big ? 62 : 85, big ? 0.9 : 0.4, 0.6 * a, 'sine', 26, at, this.world);
  },
  hurt() { this.burst(0.05, 3800, 0.6, 'bandpass', 2.2); this.burst(0.22, 480, 0.8, 'bandpass', 1.4, 160); this.tone(150, 0.16, 0.25, 'triangle', 70, 0, this.world); },
  confirm() { this.tone(2300, 0.035, 0.045, 'square'); this.burst(0.05, 2900, 0.12, 'bandpass', 3); },
  // the doors of a weapon bay: unlocked with a clack, thrown open by the hydraulics (whine and rush of air), and they hit the stop
  bay() { this.burst(0.05, 1500, 0.5, 'bandpass', 1.6, 500); this.tone(240, 0.24, 0.05, 'sawtooth', 520, 0.02, this.world); this.burst(0.34, 900, 0.5, 'bandpass', 0.7, 2600, 0.03); this.burst(0.1, 190, 0.9, 'lowpass', 1, 90, 0.25, this.brown); },
  launch() { this.burst(0.08, 260, 1.1, 'lowpass', 1, 120, 0, this.brown); this.burst(1.7, 420, 0.75, 'bandpass', 0.5, 3400, 0.18); this.burst(1.3, 5200, 0.16, 'highpass', 0.5, 0, 0.2); this.burst(1.5, 160, 1.2, 'lowpass', 0.7, 60, 0.18, this.brown); },
  flare() { for (let i = 0; i < 15; i++) this.burst(0.09, rnd(640, 980), 0.36 - i * 0.012, 'bandpass', 1.1, 240, i * 0.105); this.burst(2.6, 5600, 0.1, 'highpass', 0.6, 2600, 0.12); },   // thump after thump, then the hiss of burning magnesium
  evade() { this.tone(740, 0.09, 0.075, 'triangle'); this.tone(1110, 0.09, 0.075, 'triangle', 0, 0.08); this.tone(1480, 0.2, 0.075, 'triangle', 0, 0.16); },
  click() { this.tone(1900, 0.018, 0.04, 'square'); this.burst(0.02, 3200, 0.1, 'bandpass', 2, 0, 0, null, this.cabin); },
  kill() { this.tone(660, 0.12, 0.08, 'triangle'); this.tone(990, 0.2, 0.08, 'triangle', 0, 0.11); },
};
