// The shots of the trailer. Times are in seconds of film; F.s is the time in the story (it runs slower in slow motion).
// make: puts the aircraft on their paths; cam: where the camera is, what it looks at, focal length (mm), focus (m) and blur; tick: what happens
(() => {
  const F = Film, { v, D, lerp, smooth, ease, clamp, Q } = F, { FX, Env, CAM, Trails } = F.df, wave = (t, f, p = 0) => Math.sin(t * f + p);
  const GREY = '#b9c0c6', RED = '#c8473c', S = Film.shots = {};
  // n times per second, whatever the length of the steps (a frame has 8 to 36 of them)
  const rain = (F, k, n, d, f) => { let q = (F.mem[k] || 0) + n * d; for (; q >= 1; q--) f(); F.mem[k] = q; };
  // the upward direction of an aircraft on path p, banked by so many degrees (+ right): for an actor's `up`
  const tilt = (p, t, deg) => { const h = p.hd ? p.hd(t) : p.az * D, b = deg * D; return v(Math.cos(h) * Math.sin(b), Math.cos(b), Math.sin(h) * Math.sin(b)); };

  // ================= I: silence =================
  // towers of cloud against the low sun; a formation passes over the camera and flies on towards the light
  S.dawn = { dur: 120, sky: 'dawn', expo: 0.78,
    make(F) { const c = t => v(-8950 + 30 * t, lerp(1470, 1500, t / 4.5), -900 - 75 * t); this.eye = c; const p = F.rail = F.path(-8.95, 1.5, -0.9, 13, t => 190 * (t - 1.75) + 130, null, t => 15 + 9 * (t - 1.75)); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, ctl: (t, pl) => { pl.ctrl.ab = t > 2.1; } }); F.actor('b', { ac: 'idf', rail: t => F.by(p, t, -15, -1, -19), ctl: (t, pl) => { pl.ctrl.ab = t > 2.25; } }); F.actor('c', { ac: 'idf', rail: t => F.by(p, t, 15, -0.5, -21), ctl: (t, pl) => { pl.ctrl.ab = t > 2.2; } }); },
    cam(F, t) { const y = this.eye(t), a = lerp(12, 15, ease(t / 4.5)) * D, pt = lerp(4, 6.5, ease(t / 4.5)) * D; return { pos: y, at: y.clone().add(v(Math.sin(a), Math.tan(pt), -Math.cos(a))), mm: 25, shake: 0.12 + 1.1 * Math.exp(-Math.pow((t - 1.35) * 4, 2)) }; } };
  // slowly along the name on the nose, then back, to the pilot
  S.nose = { dur: 96, sky: 'gold', shutter: 0.35,
    make(F) { const p = F.rail = F.path(4, 2.5, 4, 95, 205, t => 1.5 * wave(t, 0.7), t => 1.2 * wave(t, 0.9, 1)); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, roll: t => -0.10 + 0.05 * wave(t, 0.8) }); },
    cam(F, t) { const a = F.cast.a, k = ease((t - 1.75) / 2.4), z = -5.76 + 0.21 * t; return { pos: F.on(a, lerp(1.62, 4.7, k), lerp(-0.42, 0.95, k), lerp(z - 0.28, -6.3, k)), at: F.on(a, lerp(0.4, 0, k), lerp(-0.27, 0.42, k), lerp(z + 0.02, -3.35, k)), up: a.up(v(0, 0, 0)), mm: lerp(40, 36, k), focus: lerp(1.25, 4.9, k), blur: lerp(16, 9, k), blurMax: 30, near: 0.2, shake: 0.10, fillFrom: 60 }; } };
  // the pilot behind the glass, then the focus moves to the wingman
  S.glass = { dur: 84, sky: 'gold',
    make(F) { const p = F.rail = F.path(5, 2.6, 6, 112, 210, null, t => 2 * wave(t, 0.6)); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, roll: t => lerp(-0.22, 0.1, ease(t / 3.4)) }); F.actor('b', { ac: 'idf', rail: t => F.by(p, t, -21, -0.6 + 0.4 * wave(t, 0.9), 1 + 1.5 * wave(t, 0.8)), roll: t => 0.05 * wave(t, 1.1) }); },
    cam(F, t) { const k = ease((t - 1.6) / 1.0); return { pos: F.by(F.rail, F.s, 7.6 - 0.25 * t, 1.75 + 0.12 * t, 5.4 - 0.1 * t), at: F.by(F.rail, F.s, lerp(0, -3, k), lerp(0.95, 0.75, k), 2.9), mm: 62, focus: lerp(8, 29, k), blur: 15, blurMax: 30, shake: 0.14, fillFrom: 90 }; } };
  // out of the cloud and over the camera
  S.burst = { dur: 96, sky: 'gold', at: [6.58, 1.434, 12.53, 164], speed: t => lerp(1, 0.32, smooth(1.0, 1.7, t)) + 0.9 * smooth(2.6, 3.2, t),
    make(F) { const p = F.rail = F.path(...this.at, 235); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: t => p(t - 0.55), roll: t => 0.35 * smooth(1.5, 2.6, t), ctl: (t, pl) => { pl.ctrl.ab = t > 1.2; } }); },
    tick(F, s, d) { const a = F.cast.a, c = F.cloud(a.pos); if (c > -60 && c < 45) rain(F, 'mist', 110, d, () => FX.emit(a.pos.x + (Math.random() - 0.5) * 9, a.pos.y + (Math.random() - 0.5) * 4, a.pos.z + (Math.random() - 0.5) * 9, a.vel.x * 0.35 * Math.random(), 2, a.vel.z * 0.35 * Math.random(), 0.7 + Math.random() * 0.8, 5, 20, 0.97, 0.97, 0.98, 0.34, 1.1, 0, 0, 1)); },
    cam(F, t) { const c = F.by(F.rail, 0, 8, -4, 235), a = F.cast.a.pos; const dir = a.clone().sub(c).norm(), b = F.by(F.rail, 0, 0, 0, 0).sub(c).norm(); return { pos: c, at: c.clone().add(b.lerp(dir, smooth(0.3, 1.0, F.s))), mm: lerp(92, 26, smooth(0.95, 1.5, F.s)), shake: 0.25 + 2.2 * Math.exp(-Math.pow((F.s - 1.55) * 7, 2)), near: 0.3 }; } };

  // ================= II: the heroes =================
  S.hero = { dur: 120, sky: 'gold',
    make(F) { const p = F.rail = F.path(8.5, 2.45, 9.5, 128, 215, null, t => 3 * wave(t, 0.5)); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, roll: t => 0.05 * wave(t, 0.9), ctl: (t, pl) => { pl.ctrl.ab = t > 3.2; } }); F.actor('b', { ac: 'idf', rail: t => F.by(p, t, -15, -2.4 + 0.5 * wave(t, 1.1), -13) }); F.actor('c', { ac: 'idf', rail: t => F.by(p, t, 15, -2.0 + 0.5 * wave(t, 0.9, 2), -14) }); },
    cam(F, t) { const k = ease(t / 5), y = lerp(52, 128, k) * D, r = lerp(23, 27, k); return { pos: F.by(F.rail, F.s, Math.sin(y) * r, lerp(-2.5, 5.5, k), Math.cos(y) * r), at: F.by(F.rail, F.s, 0, 0.6, lerp(1.5, -1, k)), mm: 34, focus: r, blur: 5, shake: 0.18, fillFrom: 200 }; } };
  // from the fin of the aircraft: the world turns round it
  S.fin = { dur: 84, sky: 'dawn',
    make(F) { const u = t => 2 * Math.PI * ease((t - 0.15) / 3.1), p = F.rail = F.path(3.6, 2.35, 2.5, 22, 250, t => 30 * (1 - Math.cos(u(t))), t => 20 * Math.sin(u(t))); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, up: t => v(0, 1, 0), roll: t => 2 * Math.PI * ease((t - 0.45) / 2.4), ctl: (t, pl) => { pl.ctrl.ab = true; } }); },
    cam(F, t) { const a = F.cast.a; return { pos: F.on(a, 1.15, 3.1, 9.4), at: F.on(a, -0.1, 0.9, -4), up: a.up(v(0, 0, 0)), mm: 19, near: 0.3, shake: 0.35, fillFrom: 40 }; } };
  // F-14: the wings swing back, the burners light, it leaves the camera behind
  S.sweep = { dur: 120, sky: 'gold', at: [2.85, 3.133, 6.59, 294],
    make(F) { const p = F.rail = F.path(...this.at, t => 190 * t + 17 * Math.pow(Math.max(0, t - 2.9), 2.2)); F.actor('a', { ac: 'f14', me: true, rail: p, sweep: t => lerp(20, 68, ease((t - 0.8) / 2.3)), roll: t => -0.12 + 0.12 * ease((t - 2) / 2), ctl: (t, pl) => { pl.ctrl.ab = t > 2.45; } }); },
    cam(F, t) { const k = ease(t / 4.2), q = F.path(...this.at, 190); return { pos: F.by(q, F.s, lerp(-15, -9, k), lerp(12, 7, k), lerp(-17, -29, k)), at: F.by(F.rail, F.s, 0, 0, lerp(-1, 1, k)), mm: 30, shake: 0.15 + 0.6 * smooth(2.45, 2.85, t) * Math.exp(-(t - 2.45) * 1.2), streak: 1.2 }; } };
  // out of the sun, low over the glittering water: a very long lens, then right over the camera
  S.skim = { dur: 84, sky: 'gold', at: [6, 0.0105, 9, 329.6], speed: t => lerp(1, 0.4, smooth(1.55, 2.0, t)) + 0.6 * smooth(2.6, 3.0, t),
    make(F) { const p = F.rail = F.path(...this.at, 255, t => 5 * Math.pow(Math.max(0, t - 0.05), 2), t => 34 * Math.pow(Math.max(0, t - 0.05), 2)); F.actor('a', { ac: 'f14', me: true, sweep: 46, rail: t => p(t - 2.05), roll: t => 0.06 * wave(t, 2.2) + 0.95 * smooth(2.1, 2.75, t), ctl: (t, pl) => { pl.ctrl.ab = true; } }); },
    cam(F, t) { const c = F.by(F.rail, 0, -8.5, -5.6, 0), a = F.cast.a.pos, s = F.s, r = a.clone().sub(c).len(), w = F.glide(s, [0, 0.27], [1.0, 0.33], [1.7, 0.5], [2.05, 0.95], [2.35, 0.42], [2.85, 0.2]), mm = clamp(2.4 * r * w, 25, 330); Env.expoK = lerp(0.29, 0.78, smooth(1.35, 2.05, s)); return { pos: c, at: a.clone().add(v(0, -0.0045 * r, 0)), mm, shake: Math.min(0.25, 12 / mm) + 2.5 * Math.exp(-Math.pow((s - 2.08) * 7, 2)), near: 0.3, focus: Math.max(r, 12), blur: 15 - 2 * smooth(1.5, 2.1, s) - 9.5 * smooth(2.2, 2.7, s), blurMax: 24, streak: lerp(0.15, 1.1, smooth(1.7, 2.1, s)) }; } };
  // F-22: the belly turns to the light, the doors open, the missile falls out and lights up
  S.bays = { dur: 132, sky: 'gold', speed: t => lerp(1, 0.22, smooth(0.9, 1.3, t)) + 0.5 * smooth(4.2, 4.8, t),
    make(F) { const p = F.rail = F.path(-6, 2.7, 2, 62, 225, null, t => 0); F.actor('a', { ac: 'f22', me: true, rail: p, up: () => v(0, 1, 0), roll: t => -1.15 }); F.fired = 0; },
    tick(F, s) { if (!F.fired && s > 1.0) { F.fired = 1; F.fire(F.cast.a, 'rad', null); } const q = F.df.W.missiles[0], g = 0.12 * (1 - smooth(3.2, 3.55, F.t)), P = FX.P; if (q && q.trail) q.trail.a = g; for (let i = 13; i < FX.n * FX.ST; i += FX.ST) P[i] = Math.min(P[i], g); },   // the smoke is gone before it blows past the camera
    cam(F, t) { const k = ease(t / 5.5), a = F.cast.a; return { pos: F.by(F.rail, F.s, lerp(11, 8, k), lerp(-5.5, -4.2, k), lerp(9, 3.5, k)), at: F.by(F.rail, F.s, 0.6, -0.5, lerp(0.5, 0.9, k)), mm: lerp(30, 34, k), shake: 0.12, fillFrom: 120 }; } };
  // F-22: straight up along a tower of cloud, burners on
  S.climb = { dur: 96, sky: 'day', at: [13.89, 1.229, -4.18, 147], pre: 0.25,
    make(F) { const p = F.rail = F.track(this.at, 235, null, t => { const u = clamp((t - 1.4) / 1.8, 0, 1); return 0.62 * (t < 1.4 ? t : 1.4 + 1.8 * (u - u ** 6 + 3 * u ** 5 - 2.5 * u ** 4)); }); F.actor('a', { ac: 'f22', me: true, rail: p, ctl: (t, pl) => { pl.ctrl.ab = true; } }); },
    cam(F, t) { const a = F.cast.a; return { pos: F.on(a, lerp(-7, 5, ease(t / 4)), 6.5, 23 + 1.5 * t), at: F.on(a, 0, 0.5, -3), up: a.up(v(0, 0, 0)).lerp(v(0, 1, 0), 0.25).norm(), mm: 26, shake: 0.4, streak: 1.3, fillFrom: 120 }; } };

  // ================= III: the fight =================
  // what the player sees: the game's own camera and instruments
  const play = o => ({ hud: true, march: 3, ...o,
    make(F) { CAM.mode = o.mode || 0; o.make.call(this, F); const me = F.me; CAM.nq.copy(me.q); CAM.q.copy(me.q); CAM.at.copy(me.pos); CAM.head.ident(); CAM.place(me, 1, 1 / 60); },
    tick(F, s, d) { CAM.place(F.me, clamp(d * 14, 0, 1), d); if (o.tick) o.tick.call(this, F, s, d); },
    cam(F, t) { return { pos: CAM.pos.clone(), q: CAM.q.clone(), fov: o.fov || 50, near: o.mode ? 0.8 : 1.2, streak: 0.7, vign: 0.22, fillFrom: 200, shake: o.shake ? o.shake(F, t) : 0 }; } });
  const once = (F, k, on, f) => { if (on && !F.mem[k]) { F.mem[k] = true; f(); } };
  // five against five, head on
  S.charge = { dur: 72, sky: 'day', at: [11.92, 1.372, 12.12, 251], pre: 0.7, march: 2,
    make(F) { const T = 2.72, p = F.rail = F.path(...this.at, 255), q = F.path(...this.at, t => 255 * T + 255 * (T - t)), ab = (t, pl) => { pl.ctrl.ab = true; }, w = (f, k) => t => wave(t, f, k);
      F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: t => F.by(p, t, 0.6 * wave(t, 1.3), 0.5 * wave(t, 1.1), 0), roll: t => 0.05 * wave(t, 1.7), ctl: ab });
      [['b', 'idf', -16, -1.6, -9, 1], ['c', 'idf', 16, -1.2, -10, 2], ['d', 'f14', -36, 3, 14, 3], ['e', 'f22', 35, 2.5, 16, 4]].forEach(([n, ac, x, y, z, k]) => F.actor(n, { ac, sweep: ac === 'f14' ? 40 : undefined, rail: t => F.by(p, t, x + 0.7 * wave(t, 1.2, k), y + 0.6 * wave(t, 1, k * 2), z), roll: t => 0.06 * wave(t, 1.5, k), ctl: ab }));
      [['u', -15, 8, 0], ['v', 21, 15, 70], ['w', -58, 3, 35], ['x', 63, -4, 90], ['y', 2, -13, 20], ['z', -30, 30, 130]].forEach(([n, x, y, z], k) => { F.actor(n, { ac: 'su30', col: RED, rail: t => F.by(q, t, x + 3 * wave(t, 1.1, k), y + 2 * wave(t, 1.3, k), z), roll: t => 0.5 * smooth(2.0, 2.8, t) * (x < 0 ? 1 : -1), ctl: ab }); }); for (const n in F.cast) F.cast[n].hp = 1e9; },
    tick(F, s) { const M = F.mem, C = F.cast; [['a', 'v', 0.0], ['d', 'w', 0.12], ['e', 'x', 0.28], ['b', 'z', 0.42], ['c', 'v', 0.62]].forEach(([a, b, t]) => once(F, a, s > t, () => { const m = F.fire(C[a], 'rad', C[b]); if (!m) return; m.def = { ...m.def, v: 640, accT: 0.8, decoy: 0, prox: 4 }; m.film = b; (M.l = M.l || []).push(m); }));
      [['u', 0.05], ['y', 0.3], ['w', 0.45], ['x', 0.7], ['z', 0.85]].forEach(([a, t]) => once(F, a, s > t, () => { const m = F.fire(C[a], 'ir', null); if (m) { m.def = { ...m.def, v: 560, accT: 0.8 }; } }));
      once(F, 'f1', s > 0.8, () => F.flares(C.v)); once(F, 'f2', s > 1.0, () => F.flares(C.w));
      for (const m of M.l || []) if (!m.alive && !m.done) { m.done = 1; const b = C[m.film]; if (b.alive) F.kill(b); } },
    cam(F, t) { const g = Math.exp(-Math.pow((F.s - 2.76) * 8, 2)); return { pos: F.by(F.rail, F.s, lerp(-3, 1.5, t / 3), lerp(8, 6, t / 3), lerp(-46, -37, t / 3)), at: F.by(F.rail, F.s, 0, 4, 60), mm: 24, shake: 0.4 + 2.8 * g, near: 0.3, streak: 1.2, fillFrom: 260 }; } };
  // lock on, launch, launch
  S.lock = play({ dur: 72, sky: 'day', at: [-13.4, 1.695, -1.05, 300], pre: 1.1,
    make(F) { const p = F.rail = F.track(this.at, 268, t => 0.12 * Math.sin(t * 0.8 + 0.4), t => 0.03 * Math.sin(t * 0.7)); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, ctl: (t, pl) => { pl.ctrl.ab = t > 2; } }); F.actor('b', { ac: 'su30', name: '敵機', col: RED, rail: t => F.by(p, t + 4.4, 34 * wave(t, 0.8), 26 + 14 * wave(t, 0.9), 0) }); },
    tick(F, s) { once(F, 'm1', s > 1.0, () => F.fire(F.cast.a, 'rad', F.cast.b)); once(F, 'm2', s > 1.5, () => F.fire(F.cast.a, 'rad', F.cast.b)); if (s > 0.7 && !F.mem.fl) { F.mem.fl = 1; F.flares(F.cast.b); } } });
  // off the wing tip
  S.rail = { dur: 36, sky: 'gold', at: [-0.09, 2.315, -1.19, 202], speed: t => 0.2,
    make(F) { F.rail = F.path(...this.at, 240); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: F.rail, roll: t => -0.25 }); },
    tick(F, s) { once(F, 'm', s > 0.055, () => { const m = F.mem.q = F.fire(F.cast.a, 'ir', null); m.def = { ...m.def, v: 640, accT: 0.8 }; m.t = 0.31; m.rail = 0.4; m.vel.copy(F.cast.a.vel); }); const q = F.mem.q; if (q && q.trail) q.trail.a = 0.16; },
    cam(F, t) { const a = F.cast.a, k = ease(t / 1.5); return { pos: F.on(a, lerp(-9.2, -8.6, k), lerp(1.2, 0.7, k), lerp(-3.8, -4.8, k)), at: F.on(a, -3.6, 0.05, lerp(0.2, -0.6, k)), up: a.up(v(0, 0, 0)), mm: 30, near: 0.2, focus: 6, blur: 8, shake: 0.3 + 1.2 * smooth(0.2, 0.35, t) * Math.exp(-Math.max(0, t - 0.35) * 4), fillFrom: 60 }; } };
  // riding on the missile, into the target
  S.seeker = { dur: 40, sky: 'day', comet: 1.9, at: [11.88, 2.407, 11.26, 231], pre: 1.2, speed: t => lerp(1, 0.4, smooth(1.15, 1.5, t)),
    make(F) { const p = F.rail = F.track(this.at, 255, t => 0.10 + 0.22 * smooth(0.3, 1.4, t), t => 0.03); F.actor('b', { ac: 'su30', col: RED, me: true, rail: t => F.by(p, t, 5 * wave(t, 1.6), 0, 0), ctl: (t, pl) => { pl.ctrl.ab = true; } }); F.actor('a', { ac: 'idf', rail: t => F.by(p, t - 2.7, -16, -22, 0) }); },
    tick(F, s, d) { const M = F.mem, b = F.cast.b; once(F, 'm', s > -1.15, () => { const m = M.q = F.fire(F.cast.a, 'rad', b); m.def = { ...m.def, v: 560, accT: 0.3, prox: 1.5, decoy: 0 }; }); once(F, 'f', s > 0.15, () => F.flares(b)); const m = M.q; if (m && m.alive) { if (m.trail) m.trail.a = 0.5; const n = m.vel.clone().norm(); M.p = m.pos.clone(); M.d = M.d ? M.d.lerp(n, 1 - Math.exp(-d * 14)).norm() : n; M.w = m.vel.clone(); } else if (M.p) { once(F, 'boom', true, () => { F.kill(b); M.hit = s; M.u = b.vel.clone().scale(0.5); }); M.w.lerp(M.u, 1 - Math.exp(-d * 45)); M.p.addS(M.w, d); } },
    cam(F, t) { const M = F.mem, b = F.cast.b; if (!M.p) return { pos: F.cast.a.pos.clone().add(v(0, 8, 0)), at: b.pos.clone(), mm: 28 }; const d = M.d, h = M.hit === undefined ? 0 : F.s - M.hit, c = M.p.clone().addS(d, -6 - 60 * h).add(v(0, 1.25, 0)); const e = b.pos.clone().sub(c).norm(); return { pos: c, at: c.clone().addS(d.clone().lerp(e, 0.55).norm(), 40), mm: 24, near: 0.2, shake: 0.5 + (h ? 3 * Math.exp(-h * 5) : 0), streak: 1.2, fillFrom: 60 }; } };
  // a wall of flares opens behind it like two wings
  S.angel = { dur: 60, sky: 'gold', at: [2.5, 1.79, -10.94, 152], pre: 0.6, expo: 0.72, speed: t => 0.7,
    make(F) { const p = F.rail = F.track(this.at, 205, t => 0.03, t => 0.06); F.actor('a', { ac: 'f14', me: true, sweep: 22, rail: p, roll: t => 0.08 * wave(t, 0.8), ctl: (t, pl) => { pl.ctrl.ab = t > 0.2; } }); },
    tick(F, s) { once(F, 'f', s > -0.05, () => F.flares(F.cast.a)); },
    cam(F, t) { const k = ease(t / 2.5); return { pos: F.by(F.rail, F.s, lerp(9, 2, k), lerp(-1.5, 7, k), lerp(27, 36, k)), at: F.by(F.rail, F.s, 0, lerp(0.5, -1.5, k), lerp(-2, -10, k)), mm: 27, shake: 0.2, streak: 0.9, fillFrom: 250 }; } };
  // hunter and hunted in one picture, through a long lens, the towers rushing by behind them
  S.canyon = { dur: 48, sky: 'gold', comet: 1.3, at: [-6, 2.0, 2, 62], pre: 0.4,
    make(F) { const p = F.rail = F.track(this.at, 262, t => 0.10 * Math.sin(1.4 * t), t => 0.04 * Math.sin(1.1 * t + 1)), e = t => F.by(p, t, 5 * Math.sin(2.1 * t + 0.5), 3 * Math.sin(1.7 * t), 27); F.actor('b', { ac: 'su30', col: RED, rail: e, up: t => tilt(p, t, -28 + 134 * ease((t - 0.2) / 0.85) - 10 * smooth(1.05, 2, t)), ctl: (t, pl) => { pl.ctrl.ab = true; } }).hp = 1e9; F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: t => F.by(p, t, 4 * Math.sin(2.1 * t - 0.4), 1 + 2.5 * Math.sin(1.7 * t - 0.6), -25), face: t => e(t + 0.02).add(v(0.8 * Math.sin(11 * t), 0.4 + 0.8 * Math.sin(8 * t), 0)), ctl: (t, pl) => { pl.ctrl.ab = true; pl.ctrl.gun = (t > 0.25 && t < 0.95) || (t > 1.2 && t < 2); } }); },
    tick(F, s, d) { const b = F.cast.b; b.hp = 1e9; b.flash = 0; if (F.cast.a.ctrl.gun && Math.random() < d * 16) FX.sparks(b.pos.clone().add(v((Math.random() - 0.5) * 7, (Math.random() - 0.5) * 2, (Math.random() - 0.5) * 7)), 2); if (s > 1.35) F.burn(b.pos, b.vel, d, 0.45); },
    cam(F, t) { return { pos: F.by(F.rail, F.s, -74 + 6 * t, -7 + 3 * t, 62 - 7 * t), at: F.by(F.rail, F.s, 0, 0.5, 5), mm: 43, shake: 0.35, fillFrom: 160 }; } };
  // in the cockpit: gun sight on the target, fire
  S.pit = play({ dur: 72, sky: 'day', mode: 1, fov: 46, at: [1.92, 1.551, 8.4, 98], pre: 1.2, shake: (F, t) => (F.cast.a.ctrl.gun ? 0.28 : 0.06) + 1.6 * Math.exp(-Math.pow((F.s - 2.45) * 5, 2)),
    make(F) { const p = F.rail = F.track(this.at, 262, t => 0.16 + 0.05 * Math.sin(1.3 * t), t => 0.06 * Math.sin(0.9 * t)); const e = t => F.by(p, t + 0.5 - 0.03 * t, 2.5 * Math.sin(1.6 * t), 1.5 + 1.5 * Math.sin(1.1 * t), 0); F.actor('b', { ac: 'su30', name: '敵機', col: RED, rail: e, ctl: (t, pl) => { pl.ctrl.ab = true; } }); F.cast.b.hp = 1e6; F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, face: t => e(t + 0.05).add(v(0.7 * Math.sin(5 * t) + 6 * (1 - smooth(0.2, 1.1, t)), 0.5 + 0.6 * Math.sin(6.3 * t) - 3 * (1 - smooth(0.1, 1.0, t)), 0)), ctl: (t, pl) => { pl.ctrl.gun = t > 0.85 && t < 2.05; pl.wsel = 'ir'; } }); },
    tick(F, s, d) { const b = F.cast.b; if (s > 1.1 && s < 2.0 && b.alive && !b.wreck) { if (Math.random() < d * 30) FX.sparks(b.pos.clone().add(v((Math.random() - 0.5) * 5, (Math.random() - 0.5) * 1.5, (Math.random() - 0.5) * 5)), 2); F.burn(b.pos, b.vel, d, 0.4); } once(F, 'k', s > 1.98, () => F.kill(b, F.cast.a, true)); } });
  // through the fire
  S.fire = { dur: 72, sky: 'noon', at: [-15.87, 1.973, -4.75, 100], speed: t => lerp(1, 0.37, smooth(0.75, 1.05, t)) + 0.45 * smooth(2.15, 2.45, t),
    make(F) { const p = F.rail = F.path(...this.at, 245); this.x = F.by(p, 1.55, 0, 0, 0); F.actor('v', { ac: 'su30', col: RED, rail: t => p(t + 1.2) }); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: t => F.by(p, t + 0.62, 0, -1.5, 0), roll: t => 0.9 * smooth(1.0, 1.65, t), ctl: (t, pl) => { pl.ctrl.ab = true; } }); },
    tick(F, s, d) { once(F, 'k', s > 0.48, () => { const q = F.cast.v; F.kill(q); q.alive = false; q.gone = true; q.wreck = null; FX.explosion(this.x, 1.9, v(0, 0, 0)); }); if (s > 0.48 && s < 1.2) rain(F, 'smoke', 290, d, () => FX.emit(this.x.x + (Math.random() - 0.5) * 26, this.x.y + (Math.random() - 0.5) * 20, this.x.z + (Math.random() - 0.5) * 26, 0, 4, 0, 0.8 + Math.random() * 0.6, 14, 30, 0.24, 0.22, 0.2, 0.8, 1.5, -5, 2, 1)); },
    cam(F, t) { const p = F.rail, c = F.by(p, 1.55, 9, -3.5, 150), a = F.cast.a.pos, k = smooth(0.9, 1.2, F.s); return { pos: c, at: this.x.clone().lerp(a, Math.max(k, 0.12)), mm: lerp(46, 26, smooth(0.85, 1.4, F.s)), near: 0.3, shake: 0.3 + 2.4 * Math.exp(-Math.max(0, F.s - 0.5) * 5) * (F.s > 0.5 ? 1 : 0) + 2.4 * Math.exp(-Math.pow((F.s - 1.54) * 6, 2)), streak: 1.3, fillFrom: 220 }; } };
  // the long arrow falls from between the engines
  S.phoenix = { dur: 48, sky: 'day', at: [9.87, 2.32, -7.14, 135], speed: t => lerp(0.75, 0.42, smooth(0.2, 0.6, t)),
    make(F) { const p = F.rail = F.path(...this.at, 235); F.actor('a', { ac: 'f14', me: true, sweep: 30, rail: p, roll: t => -0.18 }); },
    tick(F, s) { once(F, 'm', s > 0.1, () => { const m = F.fire(F.cast.a, 'rad', null); m.def = { ...m.def, v: 470, accT: 1.4 }; }); const q = F.cast.a && F.df.W.missiles[0]; if (q && q.trail) q.trail.a = 0.45; },
    cam(F, t) { return { pos: F.by(F.rail, F.s, lerp(-8.5, -7, t / 2), lerp(-5.2, -4.4, t / 2), lerp(17, 13, t / 2)), at: F.by(F.rail, F.s, 0, -1.6, lerp(3, 4.5, t / 2)), mm: 25, near: 0.25, shake: 0.3 + 1.6 * smooth(0.55, 0.7, F.s) * Math.exp(-Math.max(0, F.s - 0.7) * 4), fillFrom: 150 }; } };
  // the door on the cheek opens, the launcher swings out, the Sidewinder leaves with its motor burning
  S.side = { dur: 48, sky: 'dawn', at: [-5.07, 2.033, 2.86, 296], speed: t => 0.32,
    make(F) { const p = F.rail = F.path(...this.at, 230); const a = F.actor('a', { ac: 'f22', me: true, rail: p, roll: t => -0.35 }); a.mI = 1; },
    tick(F, s) { once(F, 'm', s > 0, () => { const m = F.fire(F.cast.a, 'ir', null); m.def = { ...m.def, v: 620, accT: 0.7 }; }); },
    cam(F, t) { const a = F.cast.a, k = ease(t / 2); return { pos: F.on(a, lerp(7.4, 6.4, k), lerp(-1.5, -1.1, k), lerp(-7.5, -6.6, k)), at: F.on(a, 1.5, -0.35, -2.1), up: a.up(v(0, 0, 0)).lerp(v(0, 1, 0), 0.4).norm(), mm: 34, near: 0.2, focus: 7.6, blur: 7, shake: 0.22, fillFrom: 60 }; } };
  // head on
  S.merge = { dur: 36, sky: 'day', at: [-14.66, 1.519, 12.65, 90], pre: 0.2,
    make(F) { const p = F.rail = F.path(...this.at, 262); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, roll: t => 0.12 * wave(t, 1.5) - 1.15 * smooth(0.95, 1.4, t), ctl: (t, pl) => { pl.ctrl.ab = true; pl.ctrl.gun = t > 0.1 && t < 0.62; } }); const q = F.path(...this.at, t => 262 * 0.98 + 262 * (0.98 - t)); F.actor('b', { ac: 'su30', col: RED, rail: t => F.by(q, t, 9, 5.5, 0), roll: t => -0.4 * smooth(0.5, 1, t), ctl: (t, pl) => { pl.ctrl.ab = true; pl.ctrl.gun = t > 0.2 && t < 0.8; } }); },
    cam(F, t) { return { pos: F.by(F.rail, F.s, -4.2, 3.1, -15.5), at: F.by(F.rail, F.s, 4, 2.6, 60), mm: 27, shake: 0.5 + 3.2 * Math.exp(-Math.pow((F.s - 1.03) * 9, 2)), fillFrom: 120 }; } };
  // into the sea; the winner thunders past
  S.splash = { dur: 60, sky: 'gold', at: [2, 0.17, -8, 336], pre: 0.6, speed: t => lerp(1, 0.6, smooth(0.8, 1.1, t)) + 0.4 * smooth(1.6, 1.9, t),
    make(F) { const p = F.path(...this.at, t => 185 * t, null, t => -0.5 * 60 * Math.pow(Math.max(0, t + 0.6), 2) - 62 * (t + 0.6)), g = F.path(this.at[0], 0.03, this.at[2], this.at[3], 270); this.g = g; this.hit = 0; F.actor('b', { ac: 'su30', col: RED, rail: p, up: () => v(0, 1, 0), roll: t => 2.6 * t, thr: 0.2 }); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: t => F.by(g, t - 0.75, -16, 3, 0), roll: t => -0.5 * smooth(0.95, 1.65, t), ctl: (t, pl) => { pl.ctrl.ab = true; } }); },
    tick(F, s, d) { const b = F.cast.b; F.spray(F.cast.a, d, 0.7); if (F.mem.hit) return; if (b.pos.y > 1.5) { F.burn(b.pos, b.vel, d, 1.15); return; } F.mem.hit = s; const x = b.pos.clone(); this.x = x; x.y = 1; FX.explosion(x, 1.5, v(0, 0, 0)); for (let k = 0; k < 90; k++) { const a = Math.random() * 6.283, w = Math.random(), r = 2 + 13 * w; FX.emit(x.x + Math.cos(a) * r * 0.3, 0.5, x.z + Math.sin(a) * r * 0.3, Math.cos(a) * r + b.vel.x * 0.06, 16 + 52 * (1 - w) * Math.random(), Math.sin(a) * r + b.vel.z * 0.06, 1.2 + 1.5 * Math.random(), 1.6, 6 + 5 * Math.random(), 0.86, 0.89, 0.92, 0.42, 0.45, 24, 0, 1); } b.alive = false; b.gone = true; },
    cam(F, t) { const c = F.by(this.g, 0, 26, -21, 330), b = F.cast.b, h = F.mem.hit; const aim = h === undefined ? b.pos : this.x.clone().add(v(0, 14, 0)), a = F.cast.a.pos; Env.expoK = lerp(0.42, 0.85, smooth(1.15, 1.6, F.s)); return { pos: c, at: aim.clone().lerp(a, smooth(0.95, 1.55, F.s) * 0.8 + smooth(1.6, 1.95, F.s) * 0.17), mm: 28, shake: 0.35 + (h === undefined ? 0 : 1.8 * Math.exp(-(F.s - h) * 4)) + 1.6 * Math.exp(-Math.pow((F.s - 1.95) * 5, 2)), fillFrom: 200 }; } };
  // F-22 as the player flies it, with the picture from the weapon bay
  S.raptor = play({ dur: 60, sky: 'dawn', at: [-9.02, 2.096, -8.42, 173], pre: 1.9,
    make(F) { const p = F.rail = F.track(this.at, 272, t => -0.12 - 0.03 * Math.sin(t), t => 0.04); F.actor('a', { ac: 'f22', name: '猛禽', me: true, rail: p, ctl: (t, pl) => { pl.ctrl.ab = t > 1.7; } }); F.actor('b', { ac: 'su30', name: '敵機', col: RED, rail: t => F.by(p, t + 3.6, -95 + 20 * wave(t, 0.7), 14, 0) }); F.actor('c', { ac: 'su30', name: '敵機', col: RED, rail: t => F.by(p, t + 4.6, -60, 70, 0) }); },
    tick(F, s) { once(F, 'm1', s > 0.2, () => F.fire(F.cast.a, 'rad', F.cast.b)); once(F, 'm2', s > 1.05, () => F.fire(F.cast.a, 'rad', F.cast.c)); } });
  // break: the missile loses its target
  S.evade = play({ dur: 60, sky: 'gold', at: [-5.13, 1.553, -2.68, 267], pre: 1.3, shake: (F, t) => 0.12 + 1.5 * Math.exp(-Math.pow((F.s - 1.5) * 4, 2)),
    make(F) { const p = F.rail = F.track(this.at, 262, t => 0.42 * smooth(-0.7, 0.6, t), t => 0.08 * smooth(0, 1.5, t)); F.actor('a', { ac: 'f14', name: '雄貓', me: true, rail: p, ctl: (t, pl) => { pl.ctrl.ab = true; } }); F.actor('b', { ac: 'su30', name: '敵機', col: RED, rail: t => F.by(p, -1.3, -1300 + 220 * t, 200, 1900) }); },
    tick(F, s) { const a = F.cast.a; once(F, 'm', s > -0.65, () => { const m = F.mem.q = F.fire(F.cast.b, 'ir', a); m.def = { ...m.def, v: 1050, accT: 0.4, decoy: 1 }; }); once(F, 'f', s > 0.48, () => F.flares(a)); } });
  // canopy to canopy
  S.mirror = { dur: 96, sky: 'gold', at: [-4.2, 2.13, -11.83, 57], speed: t => 0.55,
    make(F) { const p = F.rail = F.path(...this.at, 205, null, t => 1.2 * wave(t, 0.6)); F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: p, roll: t => 0.03 * wave(t, 1.3) }); F.actor('b', { ac: 'f14', sweep: 26, rail: t => F.by(p, t, 0.25 * wave(t, 1.1), 6.5 + 0.35 * wave(t, 0.9, 1), 0.9 + 0.5 * wave(t, 0.7)), up: () => v(0, -1, 0), roll: t => 0.04 * wave(t, 1.6, 2) }); },
    cam(F, t) { const k = ease(t / 3.5), y = lerp(62, 108, k) * D, r = lerp(28.5, 27, k); return { pos: F.by(F.rail, F.s, Math.sin(y) * r, lerp(1.6, 3.8, k), 3 + Math.cos(y) * r), at: F.by(F.rail, F.s, 0, lerp(3.6, 4.1, k), lerp(0.6, 1.6, k)), mm: 33, focus: r - 1, blur: 6, shake: 0.12, streak: 1.4, fillFrom: 100 }; } };

  // ================= IV: together =================
  // others that can be flown, a blink each
  const quick = (ac, sky, at, o) => ({ dur: 24, sky, at, pre: 0.2, make(F) { const p = F.rail = F.path(...this.at, o.sp || 230); F.actor('a', { ac, me: true, rail: p, roll: o.roll, thr: 1, ctl: (t, pl) => { pl.ctrl.ab = !o.dry; } }); }, cam(F, t) { const c = o.cam(t, ease(t)); return { pos: F.by(F.rail, F.s, ...c.p), at: F.by(F.rail, F.s, ...c.a), mm: c.mm || 28, near: 0.25, shake: 0.35, focus: c.f, blur: c.f ? 6 : 0, fillFrom: 60, streak: 1.2 }; } });
  S.f16 = quick('f16', 'gold', [5, 2.6, 6, 62], { roll: t => lerp(-0.5, 0.35, t), cam: (t, k) => ({ p: [lerp(9, 6.5, k), lerp(-4.6, -2.2, k), lerp(12, 9, k)], a: [0, 0.1, lerp(1.5, 0.4, k)] }) });
  S.m2k = quick('m2000', 'gold', [5, 2.6, 6, 62], { roll: t => lerp(1.0, 0.25, t), cam: (t, k) => ({ p: [lerp(10, 7, k), lerp(-3.4, -1.2, k), lerp(-13, -10, k)], a: [0, 0.3, lerp(1.5, 2.6, k)], mm: 27 }) });
  S.raf = quick('rafale', 'dawn', [3.6, 2.35, 2.5, 80], { roll: t => lerp(0.3, -0.4, t), cam: (t, k) => ({ p: [lerp(-7, -5, k), lerp(2.6, 1.2, k), lerp(13, 9, k)], a: [0, 0.2, lerp(0, 1.5, k)] }) });
  S.spit = quick('spit', 'noon', [3.0, 1.8, -12.13, 184], { sp: 140, dry: true, roll: t => lerp(-0.35, 0.3, t), cam: (t, k) => ({ p: [lerp(3.4, 2.0, k), lerp(-1.5, -0.7, k), lerp(11, 6, k)], a: [0, 0.1, 0], mm: 27 }) }); S.spit.least = 30;
  // the three together, from behind, into the light: the burners come on and they pull away
  S.away = { dur: 72, sky: 'gold', at: [-9.43, 2.438, -0.06, 155], expo: 0.72,
    make(F) { const p = F.rail = F.path(...this.at, 205), rush = t => 10 * Math.pow(Math.max(0, t - 1.45), 1.9), ab = t0 => (t, pl) => { pl.ctrl.ab = t > t0; };
      F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: t => F.by(p, t, 0, 0.3 * wave(t, 0.8), 1.55 * rush(t)), roll: t => 0.03 * wave(t, 1.1), ctl: ab(1.45) });
      F.actor('b', { ac: 'f14', sweep: t => lerp(28, 60, smooth(1.45, 2.9, t)), rail: t => F.by(p, t, -17, 0.8 + 0.35 * wave(t, 0.9, 1), 12 + rush(t)), roll: t => 0.03 * wave(t, 1.2, 2), ctl: ab(1.5) });
      F.actor('c', { ac: 'f22', rail: t => F.by(p, t, 16.5, 0.8 + 0.3 * wave(t, 1.0, 2), 12 + rush(t)), roll: t => 0.03 * wave(t, 1.3, 4), ctl: ab(1.55) }); },
    cam(F, t) { const k = ease(t / 3); return { pos: F.by(F.rail, F.s, lerp(-7, 5, k), lerp(-2.6, -5.5, k), lerp(-44, -38, k)), at: F.by(F.rail, F.s, 0, lerp(2.6, 3.6, k), 10), mm: 31, shake: 0.16 + 0.7 * smooth(1.42, 1.6, t) * Math.exp(-Math.max(0, t - 1.55) * 1.5), streak: 0.9, fillFrom: 260 }; } };
  // and from the front: the lens widens while they come closer, so they keep their size and the sky opens behind them; a wall of flares, and they rush past
  S.trio = { dur: 72, sky: 'gold', at: [10.26, 1.821, -13.76, 163], expo: 0.88,
    make(F) { const p = F.rail = F.path(...this.at, 205), ab = (t, pl) => { pl.ctrl.ab = t > 1.6; };
      F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: t => F.by(p, t, 0.3 * wave(t, 0.9), 0.25 * wave(t, 1.1), 0), roll: t => 0.03 * wave(t, 1.2), ctl: ab });
      F.actor('b', { ac: 'f14', sweep: 36, rail: t => F.by(p, t, 14.5, 1.0 + 0.3 * wave(t, 0.9, 1), -25), roll: t => 0.03 * wave(t, 1.1, 2), ctl: ab });
      F.actor('c', { ac: 'f22', rail: t => F.by(p, t, -13.5, 0.8 + 0.3 * wave(t, 1, 2), -25), roll: t => 0.03 * wave(t, 1.3, 4), ctl: ab }); },
    tick(F, s) { for (const [n, t] of [['b', 1.97], ['c', 2.0]]) once(F, 'f' + n, s > t, () => F.flares(F.cast[n])); },
    cam(F, t) { const d = F.glide(t, [0, 150], [1.2, 96], [2.25, 38], [2.8, 8], [3.15, -18]), m = clamp((d + 14) * 0.82, 25, 140); return { pos: F.by(F.rail, F.s, lerp(4, 5.5, t / 3), lerp(-3.2, -2.4, t / 3), d), at: F.by(F.rail, F.s, lerp(1.5, 0, t / 3), lerp(0.8, 1.6, t / 3), Math.min(-6, d - 40)), mm: m, shake: 0.14 + 2.4 * Math.exp(-Math.pow((t - 2.9) * 5, 2)), near: 0.3, streak: 0.9, fillFrom: 220 }; } };
  // the sky for the title
  S.title = { dur: 204, sky: 'gold', at: [-12, 1.6, -7, 140], warm: 20,
    make(F) { F.actor('a', { ac: 'idf', name: '經國號', me: true, rail: t => v(0, 300, 9000 - 200 * t) }); },
    cam(F, t) { const [x, y, z, h] = this.at, a = (h - 2 + 0.7 * t) * D, p = 3.5 * D, c = v(x * 1000 + 26 * t, y * 1000 + 6 * t, z * 1000 + 20 * t); return { pos: c, at: c.clone().add(v(Math.sin(a) * Math.cos(p), Math.sin(p), -Math.cos(a) * Math.cos(p))), mm: 30 }; } };
})();
