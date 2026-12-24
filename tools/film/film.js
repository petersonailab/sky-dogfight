// The camera crew of the trailer: runs inside the game (test/game.html, hooks in window.__df) and photographs it frame by frame.
// The clock stands still between frames, so a slow computer takes the same pictures as a fast one. Every frame is the sum of
// several moments while the shutter is open (motion blur, smooth edges) in linear light, then goes through a lens (depth of field,
// anamorphic streaks) and the game's own finishing passes. Shots are listed in shots.js.
(() => {
  const df = window.__df, { Game, W: Arms, R, CAM, Input, UI, AC_BY_ID, FX, HUD, Main, V3, Q, Plane, Env, GFX, Post, Clouds, Trails, HD, AO, Cockpit } = df, D = Math.PI / 180;
  const v = (x, y, z) => new V3(x, y, z), clamp = (x, a, b) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k;
  const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, ease = t => { t = clamp(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10); };
  // numbers from a seed: one stream for what happens, one for how it is drawn, so that skipping pictures changes nothing
  const stream = s => () => { s |= 0; s = s + 0x6d2b79f5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  let act = stream(1), draw = stream(2);

  // ---------- extra passes ----------
  const FS = 'attribute vec2 aPos; varying vec2 vUV; void main() { vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }', P = {};
  const pass = (name, fs) => { const p = R.program(name, { hdr: true, vs: FS, fs }); R.ready(p); P[name] = p; };
  pass('fAdd', 'varying vec2 vUV; uniform sampler2D uA; uniform float uK; void main() { vec4 c = textureLod(uA, vUV, 0.0); gl_FragColor = vec4(min(c.rgb, vec3(600.0)) * uK, abs(c.a)); }');   // (solid things have a negative distance)
  // depth of field, at half the resolution: samples on a golden-angle spiral, each one counts only as far as its own blur reaches
  // (uB: focus distance, blur in pixels at infinity, most, spacing); then the sharp picture is laid over what is in focus
  const COC = 'uniform vec4 uB; float coc(float s) { return clamp(uB.y * abs(s - uB.x) / max(s, 0.5), 0.0, uB.z); }';
  pass('fHalf', 'varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; void main() { vec2 o = uPxl * 0.5; vec4 a = textureLod(uA, vUV + o, 0.0), b = textureLod(uA, vUV - o, 0.0), c = textureLod(uA, vUV + vec2(o.x, -o.y), 0.0), d = textureLod(uA, vUV + vec2(-o.x, o.y), 0.0); gl_FragColor = vec4((a.rgb + b.rgb + c.rgb + d.rgb) * 0.25, min(min(a.a, b.a), min(c.a, d.a))); }');
  pass('fDof', `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; ${COC}
void main() {
  vec4 c = textureLod(uA, vUV, 0.0); float s0 = c.a, c0 = coc(s0), n = 1.0, r = uB.w, a = 0.0; vec3 o = c.rgb;
  for (int i = 0; i < 200; i++) { if (r > uB.z) break;
    vec4 q = textureLod(uA, vUV + vec2(cos(a), sin(a)) * uPxl * r, 0.0); float k = coc(q.a); if (q.a > s0) k = min(k, c0 * 2.0);
    float m = smoothstep(r - 0.5, r + 0.5, k); o += mix(o / n, q.rgb, m); n += 1.0; r += uB.w / r; a += 2.39996323; }
  gl_FragColor = vec4(o / n, c0); }`);
  pass('fLay', `varying vec2 vUV; uniform sampler2D uA; uniform sampler2D uC; ${COC}
void main() { vec4 c = textureLod(uA, vUV, 0.0), b = textureLod(uC, vUV, 0.0); gl_FragColor = vec4(mix(c.rgb, b.rgb, smoothstep(0.4, 1.3, max(coc(c.a), b.a * step(c.a, uB.x * 1.5)))), c.a); }`);
  // what the camera swept past between two moments of the exposure is filled in along its path (only the world, not the aircraft next to it)
  pass('fFill', `varying vec2 vUV; uniform sampler2D uA; uniform mat4 uIVP; uniform mat4 uVPa; uniform mat4 uVPb; uniform vec3 uMa; uniform vec3 uMb; uniform vec3 uK; uniform vec2 uPxl;
void main() {
  vec4 c = textureLod(uA, vUV, 0.0); gl_FragColor = c; if (c.a < uK.x) return;
  vec4 e = uIVP * vec4(vUV * 2.0 - 1.0, 1.0, 1.0); vec3 d = normalize(e.xyz / e.w) * min(c.a, 5.0e4); vec4 a = uVPa * vec4(d + uMa, 1.0), b = uVPb * vec4(d + uMb, 1.0); if (a.w < 0.5 || b.w < 0.5) return;
  vec2 m = (b.xy / b.w - a.xy / a.w) * 0.5 * uK.y; float l = length(m / uPxl); if (l < 0.7) return; if (l > uK.z) m *= uK.z / l;
  vec3 o = c.rgb; float n = 1.0; for (int i = 0; i < 12; i++) { vec4 q = textureLod(uA, vUV + m * ((float(i) + 0.5) / 12.0 - 0.5), 0.0); float w = step(uK.x, q.a); o += q.rgb * w; n += w; }
  gl_FragColor = vec4(o / n, c.a); }`);
  // the clouds of this frame, seen from where the camera is a moment later
  { const p = R.program('fWarp', { hdr: true, vs: 'attribute vec2 aPos; uniform mat4 uIVP; varying vec3 vDir; void main() { vec4 a = uIVP * vec4(aPos, 1.0, 1.0); vDir = a.xyz / a.w; gl_Position = vec4(aPos, 0.0, 1.0); }', fs: `layout(location = 1) out vec4 oDist;
varying vec3 vDir; uniform sampler2D uA; uniform sampler2D uB; uniform mat4 uPVP; uniform vec3 uMove;
void main() { vec3 d = normalize(vDir); float s = 3.0e4; vec2 q = vec2(0.5), l = vec2(s, 1.0); for (int i = 0; i < 3; i++) { vec4 h = uPVP * vec4(d * min(l.x, 3.0e4) + uMove, 1.0); q = h.xy / h.w * 0.5 + 0.5; l = textureLod(uB, q, 0.0).rg; } gl_FragColor = textureLod(uA, q, 0.0); oDist = vec4(l, 0.0, 1.0); }` }); R.ready(p); P.fWarp = p; }

  // sky and sea of this frame (a little wider than the view), seen from where the camera is a moment later, with the clouds laid over
  { const p = R.program('fSky', { hdr: true, vs: 'attribute vec2 aPos; uniform mat4 uIVP; varying vec3 vDir; void main() { vec4 a = uIVP * vec4(aPos, 1.0, 1.0); vDir = a.xyz / a.w; gl_Position = vec4(aPos, 0.999999, 1.0); }', fs: `varying vec3 vDir; uniform sampler2D uA; uniform sampler2D uCloudC; uniform mat4 uPVP; uniform vec3 uMove; uniform vec2 uInvRes; uniform float uExpo;
void main() { vec3 d = normalize(vDir); float s = 3.0e4; vec2 q = vec2(0.5); for (int i = 0; i < 3; i++) { vec4 h = uPVP * vec4(d * min(s, 3.0e4) + uMove, 1.0); q = h.xy / h.w * 0.5 + 0.5; s = textureLod(uA, q, 0.0).a; }
  vec4 c = textureLod(uA, q, 0.0), k = textureLod(uCloudC, gl_FragCoord.xy * uInvRes, 0.0); k.rgb /= max(1.0 - 8.0 * max(k.r, max(k.g, k.b)), 0.02); gl_FragColor = vec4(c.rgb * k.a + k.rgb * uExpo, c.a); }` }); R.ready(p); P.fSky = p; }

  // anamorphic lens: very bright spots leave a thin horizontal streak
  pass('fPick', `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform float uK; void main() { vec3 o = vec3(0.0); for (int i = 0; i < 8; i++) { vec2 q = vec2(float(i % 4) - 1.5, float(i / 4) - 0.5) * 2.0; vec3 c = textureLod(uA, vUV + q * uPxl, 0.0).rgb; o += c * smoothstep(uK, uK * 3.0, max(c.r, max(c.g, c.b))); } gl_FragColor = vec4(min(o / 8.0, vec3(40.0)), 1.0); }`);
  pass('fWide', `varying vec2 vUV; uniform sampler2D uA; uniform float uK; void main() { vec3 o = vec3(0.0); float n = 0.0; for (int i = -7; i <= 7; i++) { float w = exp(-float(i * i) * 0.045); o += textureLod(uA, vUV + vec2(float(i) * uK, 0.0), 0.0).rgb * w; n += w; } gl_FragColor = vec4(o / n, 1.0); }`);
  pass('fStreak', 'varying vec2 vUV; uniform sampler2D uA; uniform sampler2D uB; uniform vec3 uK; void main() { vec3 c = textureLod(uA, vUV, 0.0).rgb + textureLod(uB, vUV, 0.0).rgb * 0.6; float l = dot(c, vec3(0.3, 0.5, 0.2)); gl_FragColor = vec4(mix(vec3(l), c, 0.25) * uK, 1.0); }');

  const F = window.Film = {
    df, D, v, V3, Q, clamp, lerp, smooth, ease, t: 0, T: 0, shot: null, S: 6, shutter: 0.5, fps: 24, acc: null, cast: {}, hud: false,
    // ---------- one-time set-up ----------
    async begin(o) {
      Object.assign(this, o); const G = GFX; G.dynamic = false; G.tick = () => {}; UI.prefs.reduceMotion = false; UI.prefs.bayCam = true;
      G.set(o.q || 3); Object.assign(G, { taa: false, scale: 1, px: 1, low: 1, ss: 1, k: 1, cloudDiv: o.div || 3, cloudSteps: o.steps || 92 }); G.setLevel = () => {}; Post.auto = false; Post.blurOn = Post.dofOn = false;   // one picture at a time: no sums over time, no exposure that follows by itself, own blur and own lens
      const march = Clouds.render, self = this; Clouds.render = function () {
        if (!self.shot || self.dry || self.i % Math.ceil(self.n / (self.shot.march || 1)) === 0 || !this.out) { march.call(this); self.cp = { m: this.pvp.slice(), p: this.pcam.clone(), o: this.out }; return; }
        const gl = R.gl, c = self.cp, o = c.o; if (!self.warp || self.warp.w !== o.w || self.warp.h !== o.h) { R.free(self.warp); self.warp = R.target(o.w, o.h, { fmt: 'f16', n: 2 }); }
        gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); R.blend(null); R.bindTex(13, R.noCloudC); R.bindTex(14, R.noCloudD); const p = R.use(P.fWarp); R.bindTarget(self.warp); R.bindTex(9, o.tex[0]); R.bindTex(10, o.tex[1]);
        gl.uniformMatrix4fv(p.u.uPVP, false, c.m); gl.uniform3f(p.u.uMove, R.cam.pos.x - c.p.x, R.cam.pos.y - c.p.y, R.cam.pos.z - c.p.z); R.full(p); const keep = this.out; this.out = self.warp; this.bind(); this.out = keep; gl.enable(gl.DEPTH_TEST); gl.depthMask(true); };
      const sky = R.drawSky; R.drawSky = function () {
        const n = self.n, C = R.cam, gl = R.gl; if (!self.shot || self.dry || !(n >= 4) || self.skies++) return sky.call(this);
        if (self.i % Math.ceil(n / (self.shot.seas || 2)) === 0) {
          const K = 1.06, w = Math.ceil(R.W * K / 2) * 2, h = Math.ceil(R.H * K / 2) * 2, f = C.fov; if (!self.far || self.far.w !== w || self.far.h !== h) { R.free(self.far); self.far = R.target(w, h, { fmt: 'f16' }); }
          C.fov = 2 * Math.atan(Math.tan(f / 2) * K); R.frame++; R.setCamera(); R.bindTex(13, R.noCloudC); R.bindTex(14, R.noCloudD); sky.call(this, self.far); const m = C.vp.slice(); for (let k = 12; k < 16; k++) m[k] = C.proj[k]; self.fp = { m, p: C.pos.clone() };
          C.fov = f; R.frame++; R.setCamera(); Clouds.bind(); }
        R.bindTarget(R.scene); const p = this.use(P.fSky), o = self.fp; gl.enable(gl.DEPTH_TEST); gl.depthMask(false); this.blend(null); gl.disable(gl.CULL_FACE); R.bindTex(9, self.far.tex[0]); gl.uniformMatrix4fv(p.u.uPVP, false, o.m); gl.uniform3f(p.u.uMove, C.pos.x - o.p.x, C.pos.y - o.p.y, C.pos.z - o.p.z); this.full(p); gl.depthMask(true); gl.activeTexture(gl.TEXTURE0); };
      this.post = Post.run; Post.run = () => this.collect(); this.lookUp = CAM.update; CAM.update = () => {}; Input.apply = () => {}; Input.updateLook = () => {}; Input.rest = () => {};
      HD.minPx = 0; const wait = f => new Promise(r => { const q = () => (f() ? r() : setTimeout(q, 40)); q(); }), most = G.most; G.most = () => 0.06;
      for (const id of [...(o.types || []), 'missiles']) if (id !== 'missiles') HD.want(id, true);
      await wait(() => (o.types || []).every(id => HD.models[id]) && HD.models.missiles); await wait(() => { AO.step(60); return (o.types || []).every(id => HD.models[id].ao); }); G.most = most;
      UI.prefs.pBots = 0; UI.prefs.pMode = 'ffa'; document.getElementById('tabPractice').click(); document.getElementById('goBtn').click(); await wait(() => Game.active); await wait(() => Env.volReady && Env.detReady && !Env.jobs.length);
      R.prepare(); await wait(() => R.prepare()); const me = Game.me; for (let i = 0; i < 12 && !Main.done; i++) await new Promise(r => setTimeout(r, 120));
      window.__hold(true); await new Promise(r => setTimeout(r, 300)); document.getElementById('toast').hidden = true; for (const id of ['ingame']) document.getElementById(id).style.display = 'none';
      df.WORLD.B = 1e9; Game.roundLogic = () => {}; { const glow = FX.glow; FX.glow = function (x, y, z, s, r, g, b, a) { if (r === 1 && g === 0.96 && b === 0.92) return; return glow.call(this, x, y, z, s, r, g, b, a); }; const flash = FX.flash, emit = FX.emit, burst = FX.explosion, me = this; FX.explosion = function (p, k, ...q) { me.hear('boom', p, { size: k || 1 }); return burst.call(this, p, k, ...q); }; FX.flash = function (p, e, ...q) { return flash.call(this, p, e < 4000 ? e * 0.1 : e * 0.7, ...q); };
        // smoke of a missile: as much per second of the story as in the game, however small the steps are
        FX.emit = function (x, y, z, vx, vy, vz, life, s0, s1, ...q) { if (s0 === 1.2 && s1 === 6.5 && act() > (me.step || 1) / 0.0167) return; return emit.call(this, x, y, z, vx, vy, vz, life, s0, s1, ...q); }; } { const draw1 = FX.draw; FX.draw = function () {   // sparks drawn along their way as the moving camera sees it, from one moment of the exposure to the next: a line instead of a comb
        const F = window.Film, w = F && F.shot && F.shot.comet && F.eyeV; if (!w) return draw1.call(this); const P = this.P, ST = this.ST, keep = [], k = F.eyeL * F.shot.comet / 0.03;
        for (let i = 0; i < this.n; i++) { const o = i * ST; if (P[o + 16] < 2.5) continue; keep.push(o, P[o + 3], P[o + 4], P[o + 5]); P[o + 3] = (P[o + 3] - w.x) * k; P[o + 4] = (P[o + 4] - w.y) * k; P[o + 5] = (P[o + 5] - w.z) * k; }
        draw1.call(this); for (let i = 0; i < keep.length; i += 4) { const o = keep[i]; P[o + 3] = keep[i + 1]; P[o + 4] = keep[i + 2]; P[o + 5] = keep[i + 3]; } }; } Game.syncBots = () => {}; UI.banner = UI.toast = UI.died = UI.spawned = () => {}; R.resize(1); HUD.resize(); Game.killLocal0 = Game.killLocal; Math.random = () => act(); Env.fade = 1;
      return [R.W, R.H, R.cv.width, R.cv.height];
    },
    async sky(s) { Env.load(s); while (!(Env.have === s && !Env.jobs.length)) await new Promise(r => setTimeout(r, 30)); Env.fade = 1; },
    // ---------- cast ----------
    // o: { ac, col, team, me, rail: t => position (m), roll: t => extra roll (rad), ctl: (t, pl) => stick }. A rail is flown like a real aircraft flies it: the lift
    // points where the path bends, so the bank, the elevator and the g load follow from it.
    actor(name, o) {
      const now = this.T, pl = new Plane({ key: 'film.' + name, owner: 'film', idx: Object.keys(this.cast).length, local: true, bot: !o.me, isMe: false, name: o.name || name, color: o.col || '#c9cdd0', team: o.team || 0, ac: AC_BY_ID[o.ac] });
      Game.addPlane(pl); pl.spawn(v(0, 3000, 0), new Q(), now); pl.invUntil = now - 1; pl.ctrl.thr = o.thr === undefined ? 0.9 : o.thr; pl.o = o; pl.born = this.s; if (o.me) { pl.isMe = true; Game.me = Game.view = pl; }
      if (o.sweep !== undefined) pl.fixSweep = o.sweep; if (o.rad !== undefined) pl.mR = o.rad; else if (o.ac === 'su30') pl.mR = 0; this.cast[name] = pl;
      if (o.rail) { const st = pl.rs = { roll: 0, ry: null, up: v(0, 1, 0), t: this.s }; pl.physics = dt => { st.t += dt; this.ride(pl, st.t, dt); }; this.ride(pl, this.s, 0); }
      else { if (o.pos) pl.pos.copy(o.pos); if (o.q) pl.q.copy(o.q); if (o.dir) pl.q.lookDir(o.dir.clone().norm(), o.up || v(0, 1, 0)); if (o.speed) pl.speed = o.speed; pl.fwd(pl.vel).scale(pl.speed); }
      pl.visual(0, now); return pl;
    },
    ride(pl, t, dt) {
      const o = pl.o, f = o.rail, h = 0.04, a = f(t - h), b = f(t), c = f(t + h), vel = c.clone().sub(a).scale(0.5 / h), acc = c.clone().addS(b, -2).add(a).scale(1 / (h * h)); acc.y += 9.81; const sp = vel.len() || 1, fw = vel.clone().scale(1 / sp);
      const up = acc.addS(fw, -acc.dot(fw)), g = up.len() / 9.81; if (up.len() < 0.5) up.copy(pl.rs.up); up.norm(); if (o.up) up.lerp(o.up(t), o.upK === undefined ? 1 : o.upK).norm(); pl.rs.up.copy(up);
      const eye = o.face && o.face(t, pl); if (eye) { eye.sub(b).norm(); fw.lerp(eye, o.faceK === undefined ? 1 : o.faceK).norm(); } const q = new Q().lookDir(fw, up); if (o.roll) q.mul(new Q().axisAngle(0, 0, 1, -o.roll(t))); const aoa = o.aoa ? o.aoa(t) : clamp((g - 1) * 0.55, -2, 9) * D; q.mul(new Q().axisAngle(1, 0, 0, aoa));
      if (dt > 0) { const d = pl.q.clone().conj().mul(q); const s = d.w < 0 ? -2 : 2; const k = 1 - Math.exp(-dt * 12); pl.rate.x += (s * d.x / dt - pl.rate.x) * k; pl.rate.y += (-s * d.y / dt - pl.rate.y) * k; pl.rate.z += (-s * d.z / dt - pl.rate.z) * k; }
      pl.pos.copy(b); pl.q.copy(q).norm(); pl.vel.copy(vel); pl.speed = sp; pl.g = g; const W = pl.perf;
      if (o.stick !== false) { pl.ctrl.pitch = clamp(pl.rate.x / W.wb * 1.5, -1, 1); pl.ctrl.roll = clamp(pl.rate.z / W.roll * 2.2, -1, 1); }
      if (o.ctl) o.ctl(t, pl); pl.abOn = !!pl.ctrl.ab;
    },
    // a path over the map: start (km, height km, km), heading (degrees, 0 = -z, 90 = +x), speed (m/s) or distance t => m, sideways (m, + right) and height (m) as functions of time
    path(x, y, z, az, sp, side, high) { const a = az * D, s = Math.sin(a), c = Math.cos(a); const f = t => { const d = typeof sp === 'function' ? sp(t) : sp * t, l = side ? side(t) : 0, h = high ? high(t) : 0; return v(x * 1000 + s * d + c * l, y * 1000 + h, z * 1000 - c * d + s * l); }; f.az = az; return f; },
    // a path that turns (a curve through a table: the bank follows from how the path bends, straight pieces would make it tremble): at = [km, height km, km, heading], speed (m/s), turn rate (rad/s, + right) and climb angle (rad), all as functions of story time
    track(at, sp, turn, climb, t0 = -4, t1 = 14) {
      const h = 1 / 240, n = Math.round((t1 - t0) * 240), P = new Float64Array((n + 1) * 4), z = Math.round(-t0 * 240), S = typeof sp === 'function' ? sp : () => sp, W = turn || (() => 0), C = climb || (() => 0);
      for (const dir of [1, -1]) { let x = at[0] * 1000, y = at[1] * 1000, q = at[2] * 1000, a = at[3] * D; for (let i = z; i >= 0 && i <= n; i += dir) { P[i * 4] = x; P[i * 4 + 1] = y; P[i * 4 + 2] = q; P[i * 4 + 3] = a; const t = (i - z + dir / 2) * h, c = C(t), s = S(t) * h * dir, w = W(t) * h * dir, m = a + w / 2; a += w; x += Math.sin(m) * Math.cos(c) * s; y += Math.sin(c) * s; q -= Math.cos(m) * Math.cos(c) * s; } }
      const g = (t, k) => { const u = clamp((t - t0) * 240, 1, n - 2.001), i = u | 0, f = u - i, o = i * 4 + k, a = P[o - 4], b = P[o], c = P[o + 4], d = P[o + 8]; return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a))); }, f = t => v(g(t, 0), g(t, 1), g(t, 2)); f.az = at[3]; f.hd = t => g(t, 3); return f;
    },
    // a point beside a path, seen along its heading: right, up, ahead (m)
    by(f, t, r, u, a) { const k = f.hd ? f.hd(t) : f.az * D, s = Math.sin(k), c = Math.cos(k), p = f(t); return v(p.x + c * r + s * a, p.y + u, p.z + s * r - c * a); },
    // a point fixed to an aircraft: right, up, back (m)
    on(pl, x, y, z) { return v(x, y, z).rot(pl.q).add(pl.pos); },
    fire(pl, type, target) { pl.wsel = type; pl.mslCd = 0; const m = Arms.fire(pl, this.T); if (m) { m.target = target || null; this.hear('fire', pl.pos, { type, bay: !!pl.def.bays }); } return m; },
    flares(pl) { pl.flareCdT = 0; Arms.dropFlares(pl, this.T); this.hear('flares', pl.pos); },
    kill(pl, by, gun) { if (!pl.alive || pl.wreck) return; Game.killLocal(pl, by ? by.key : null, gun ? 0 : 1, this.T); pl.respawnAt = Infinity; },
    get me() { return Game.me; },
    // fire and black smoke behind something that burns
    burn(p, vel, d, k = 1) { for (let i = 0, n = Math.ceil(150 * d); i < n; i++) { const u = act() * d, x = p.x - vel.x * u + (act() - 0.5) * 2 * k, y = p.y - vel.y * u + (act() - 0.5) * 2 * k, z = p.z - vel.z * u + (act() - 0.5) * 2 * k; if (i % 2) FX.emit(x, y, z, vel.x * 0.4, vel.y * 0.4 + 2, vel.z * 0.4, 0.35 + 0.3 * act(), 2.5 * k, 7 * k, 0.24, 0.22, 0.2, 0.9, 1.5, -3, 2, 1); else FX.emit(x, y, z, vel.x * 0.25, vel.y * 0.25 + 1, vel.z * 0.25, 2 + 2 * act(), 3 * k, 13 * k, 0.12, 0.115, 0.11, 0.6, 0.9, -1.5, 0, 5); } },
    key(t, ...k) { for (let i = 0; i < k.length - 1; i++) if (t < k[i + 1][0] || i === k.length - 2) { const a = k[i], b = k[i + 1], u = ease((t - a[0]) / (b[0] - a[0])); return Array.isArray(a[1]) ? a[1].map((q, j) => lerp(q, b[1][j], u)) : lerp(a[1], b[1], u); } },
    // a smooth glide through values at given times, without stopping at any of them
    glide(t, ...k) { const n = k.length; if (t <= k[0][0]) return k[0][1]; if (t >= k[n - 1][0]) return k[n - 1][1]; let i = 0; while (t > k[i + 1][0]) i++; const S = j => (j < 0 || j > n - 2 ? 0 : (k[j + 1][1] - k[j][1]) / (k[j + 1][0] - k[j][0])), M = j => { if (j === 0) return S(0); if (j === n - 1) return S(n - 2); const a = S(j - 1), b = S(j); return a * b <= 0 ? 0 : 2 * a * b / (a + b); }, h = k[i + 1][0] - k[i][0], u = (t - k[i][0]) / h, u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * k[i][1] + (u3 - 2 * u2 + u) * h * M(i) + (3 * u2 - 2 * u3) * k[i + 1][1] + (u3 - u2) * h * M(i + 1); },
    cloud(p) { return Env.at(p, {}).d; },
    // spray torn from the water behind an aircraft that flies very low: a fine mist in two curling rows
    spray(pl, d, k = 1) { const n = Math.ceil(420 * d * k), y = pl.pos.y; if (y > 45) return; const a = clamp(1.3 - y / 40, 0, 1), u = pl.vel.clone(); u.y = 0; u.norm(); for (let i = 0; i < n; i++) { const b = 10 + act() * 30, s = act() < 0.5 ? -1 : 1, w = act(), q = s * (1.5 + 4 * w); FX.emit(pl.pos.x - u.x * b - u.z * q - pl.vel.x * d * act(), 0.2, pl.pos.z - u.z * b + u.x * q - pl.vel.z * d * act(), pl.vel.x * 0.10 - s * u.z * (3 + 12 * w), 2 + 13 * act() * act(), pl.vel.z * 0.10 + s * u.x * (3 + 12 * w), 0.7 + 1.1 * act(), 0.5, 2.5 + 4.5 * act(), 0.92, 0.95, 0.98, 0.15 * a, 1.2, 8, 0, 1); } },
    clear() { for (const k in this.cast) { const pl = this.cast[k]; pl.alive = false; for (const t of pl.trails) if (t) t.live = false; Game.removePlane(pl); } this.cast = {}; Arms.clear(); FX.clear(); HUD.off(); },
    // ---------- sound ----------
    // what a microphone next to the camera would hear: where everything is (m to the right, up, ahead) and what happens when
    place(p) { const q = p.clone().sub(R.cam.pos).rot(R.cam.q.clone().conj()); return [q.x, q.y, -q.z].map(a => +a.toFixed(1)); },
    hear(k, p, o) { if (this.ear) this.ear.push({ t: +this.t.toFixed(3), k, at: this.place(p), ...o }); },
    async notes(name) {
      const s = this.shots[name], rows = []; this.ear = []; await this.open(s); for (let k = 0; k <= s.dur * 2; k++) {
        this.lens(this.t); const P = {}, M = {}; for (const n in this.cast) { const pl = this.cast[n]; if (pl.alive && !pl.wreck && !pl.gone) P[n] = [...this.place(pl.pos), +(pl.ctrl.ab ? 1 : 0), +(pl.ctrl.gun ? 1 : 0)]; } Arms.missiles.forEach(m => { if (m.t >= 0) M[m.key] = [...this.place(m.pos), +m.t.toFixed(2)]; });
        rows.push({ t: +this.t.toFixed(3), rate: s.speed ? +s.speed(this.t).toFixed(2) : 1, fov: this.view.mm || 0, P, M }); this.advance(1 / 48); }
      const o = { dur: s.dur, ac: Object.fromEntries(Object.entries(this.cast).map(([n, pl]) => [n, pl.o.ac])), hud: !!s.hud, pit: CAM.mode === 1, rows, ev: this.ear }; this.ear = null; return o;
    },
    // ---------- the shot ----------
    async open(s) {
      this.clear(); this.eye = this.eyeV = null; act = stream(s.seed || 7); draw = stream(99); this.shot = s; this.k = 0; this.march0 = 0; this.t = this.s = -(s.pre || 0); this.T = this.T || performance.now(); window.__setT(this.T); await this.sky(s.sky || 'day'); this.hud = !!s.hud; CAM.mode = 0; CAM.mix = 0; CAM.shakeA = 0; this.mem = {}; Game.feed = []; if (window.innerWidth !== R.W) R.resize(1);
      Env.expoK = s.expo || 1; s.make.call(s, this); for (const n in this.cast) { const pl = this.cast[n]; pl.prevSp = pl.speed; } if (!Object.values(this.cast).includes(Game.me)) { const pl = Object.values(this.cast)[0]; if (pl) { pl.isMe = true; Game.me = Game.view = pl; } }
      this.lens(this.t); Clouds.changed(); const st = 1 / 48; while (this.t < -1e-6) this.advance(Math.min(st, -this.t)); this.lens(this.t); R.time = this.T / 1000; R.setCamera(); for (let i = 0; i < (this.ear ? 1 : s.warm || 14); i++) { this.dry = true; this.paint(0, 0); this.dry = false; } if (this.hud && !this.ear) for (let i = 0; i < 16; i++) HUD.draw(this.T - 3200 + i * 200, 0.2);
    },
    // moves the world on by dt seconds of film time (slower or faster in the story when the shot says so)
    advance(dt) {
      const s = this.shot, k = s.speed && this.t >= 0 ? s.speed(this.t) : 1, n = Math.max(1, Math.ceil(dt * k / 0.025)); if (k > 0) for (let i = 0; i < n; i++) {
        const d = this.step = dt * k / n; this.s += d; this.T += d * 1000; window.__setT(this.T); Math.random = act; for (const n2 in this.cast) { const pl = this.cast[n2]; if (pl.fixSweep !== undefined) pl.sweep = typeof pl.fixSweep === 'function' ? pl.fixSweep(this.s) : pl.fixSweep; pl.outT = 0; }
        Game.update(d, this.T); FX.update(d); if (s.tick) s.tick.call(s, this, this.s, d); } this.t += dt;
    },
    // puts the camera in its place for the time t
    lens(t) {
      const s = this.shot, c = s.cam.call(s, this, t), C = R.cam; C.pos.copy(c.pos); if (c.q) C.q.copy(c.q); else C.q.lookDir(c.at.clone().sub(c.pos).norm(), c.up || v(0, 1, 0)); if (c.roll) C.q.mul(new Q().axisAngle(0, 0, 1, c.roll));
      if (c.shake) { const a = c.shake * D, w = (f, p) => Math.sin(t * f + p) * 0.5 + Math.sin(t * f * 2.17 + p * 1.7) * 0.3 + Math.sin(t * f * 4.3 + p * 3.1) * 0.2; C.q.mul(new Q().axisAngle(1, 0, 0, a * w(9.1, 1))).mul(new Q().axisAngle(0, 1, 0, a * w(7.7, 4))).mul(new Q().axisAngle(0, 0, 1, a * 0.6 * w(6.3, 2))); }
      C.fov = (c.mm ? 2 * Math.atan(15.06 / 2 / c.mm) : (c.fov || 40) * D); C.near = c.near || 0.4; C.far = 70000; this.view = c;
    },
    // draws the world once and adds it to the picture
    paint(jx, jy) {
      const C = R.cam; C.ox = jx; C.oy = jy; this.skies = 0; R.time = this.T / 1000; Math.random = draw; Main.renderWorld(this.T); Math.random = act; C.ox = C.oy = 0;
    },
    collect() {
      if (this.dry) return; const gl = R.gl, w = R.W, h = R.H; if (!this.acc || this.acc.w !== w || this.acc.h !== h) { R.free(this.acc); this.acc = R.target(w, h, { fmt: 'f16' }); for (const k of ['out', 'tmp', 'ldr', 'past']) { R.free(this[k]); this[k] = R.target(w, h, { fmt: 'f16' }); } R.free(Post.ldr); Post.ldr = this.ldr; this.half = [0, 1].map(() => R.target(w >> 1, h >> 1, { fmt: 'f16' })); const a = Math.max(2, w >> 2), b = Math.max(2, h >> 2); this.an = [0, 1].map(() => R.target(a, b, { fmt: 'f16' })); }
      gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); const i = this.i, mid = i === (this.n >> 1); R.bindTarget(this.acc); if (!i) { gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }
      gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.ONE, gl.ONE, mid ? gl.ONE : gl.ZERO, mid ? gl.ZERO : gl.ONE); const p = R.use(P.fAdd); R.bindTex(9, R.scene.tex[0]); gl.uniform1f(p.u.uK, 1 / this.n); R.full(p); R.blend(null);
      R.bindTarget(this.past); gl.uniform1f(p.u.uK, 1); R.full(p); Post.last = this.past.tex[0];   // what shiny surfaces mirror in the next moment
      gl.depthMask(true); gl.enable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0);
    },
    // the finished exposure -> lens -> the game's own bloom, glare and tone curve
    develop() {
      const gl = R.gl, c = this.view, S = R.scene; gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); R.blend(null); let p, src = this.acc; R.frame++;
      if (this.n > 1 && c.fill !== 0) { const [a, b] = this.arc, m = R.cam.pos; p = R.use(P.fFill); R.bindTarget(this.tmp); R.bindTex(9, src.tex[0]); gl.uniformMatrix4fv(p.u.uVPa, false, a.m); gl.uniformMatrix4fv(p.u.uVPb, false, b.m); gl.uniform3f(p.u.uMa, m.x - a.p.x, m.y - a.p.y, m.z - a.p.z); gl.uniform3f(p.u.uMb, m.x - b.p.x, m.y - b.p.y, m.z - b.p.z); gl.uniform3f(p.u.uK, c.fillFrom || 260, 1 / (this.n - 1), 90 * R.W / 1920); gl.uniform2f(p.u.uPxl, 1 / R.W, 1 / R.H); R.full(p); src = this.tmp; }
      if (c.blur) { const k = R.H / 804 / 2, [h, g] = this.half, B = [c.focus || 30, c.blur * k, Math.min(c.blurMax || 26, 40) * k, c.fine || 0.9];
        p = R.use(P.fHalf); R.bindTarget(h); R.bindTex(9, src.tex[0]); gl.uniform2f(p.u.uPxl, 1 / R.W, 1 / R.H); R.full(p);
        p = R.use(P.fDof); R.bindTarget(g); R.bindTex(9, h.tex[0]); gl.uniform4f(p.u.uB, B[0], B[1], B[2], B[3]); gl.uniform2f(p.u.uPxl, 1 / h.w, 1 / h.h); R.full(p);
        p = R.use(P.fLay); R.bindTarget(S); R.bindTex(9, src.tex[0]); R.bindTex(11, g.tex[0]); gl.uniform4f(p.u.uB, B[0], B[1], B[2], B[3]); R.full(p); }
      else { p = R.use(P.fAdd); R.bindTarget(S); R.bindTex(9, src.tex[0]); gl.uniform1f(p.u.uK, 1); R.full(p); }
      const an = c.streak === undefined ? 1 : c.streak; if (an > 0) {
        const [a, b] = this.an, e = 1 / (Env.expo * Env.expoK || 1); p = R.use(P.fPick); R.bindTarget(a); R.bindTex(9, S.tex[0]); gl.uniform2f(p.u.uPxl, 1 / R.W, 1 / R.H); gl.uniform1f(p.u.uK, 34 * e); R.full(p);
        p = R.use(P.fWide); for (const [x, y, k] of [[a, b, 1.2], [b, a, 4.5], [a, b, 15]]) { R.bindTarget(y); R.bindTex(9, x.tex[0]); gl.uniform1f(p.u.uK, k / a.w); R.full(p); }
        p = R.use(P.fStreak); R.bindTarget(S); R.bindTex(9, b.tex[0]); R.bindTex(10, b.tex[0]); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ZERO, gl.ONE); gl.uniform3f(p.u.uK, 0.055 * an, 0.085 * an, 0.16 * an); R.full(p); R.blend(null); }
      gl.depthMask(true); gl.enable(gl.DEPTH_TEST); Post.vign = c.vign === undefined ? 0.3 : c.vign; Post.hurt = Post.grey = Post.tunnel = 0; Math.random = draw; this.post.call(Post); Math.random = act; Post.last = this.past.tex[0];
      gl.disable(gl.DEPTH_TEST); gl.depthMask(false); p = R.use(R.P.fxaa); R.bindTarget(this.out); R.bindTex(9, this.ldr.tex[0]); gl.uniform2f(p.u.uPxl, 1 / R.W, 1 / R.H); gl.uniform2f(p.u.uOpt, 1, 0); R.full(p); gl.depthMask(true); gl.enable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0);
    },
    // how far the aircraft and missiles in the picture move while the shutter is open (in widths of the picture): decides how many moments a frame needs
    marks() {
      const C = R.cam, m = C.vp, o = [], w = v(0, 0, 0), add = (k, p, r) => { const q = m[3] * p.x + m[7] * p.y + m[11] * p.z + m[15], d = p.dist(C.pos); if (q < 0.3 || d > 2500) return; o.push([k, (m[0] * p.x + m[4] * p.y + m[8] * p.z + m[12]) / q * 0.5, (m[1] * p.x + m[5] * p.y + m[9] * p.z + m[13]) / q * 0.5 * R.H / R.W]); };
      for (const n in this.cast) { const pl = this.cast[n]; if (!pl.alive && !pl.wreck) continue; const r = pl.model.radius, T = [[0, 0, 0], [0, 0, -r], [0, 0, r * 0.8], [r * 0.5, 0, r * 0.3], [-r * 0.5, 0, r * 0.3], [0, r * 0.3, r * 0.6]]; T.forEach((t, i) => add(n + i, w.set(...t).rot(pl.q).add(pl.pos).clone())); }
      Arms.missiles.forEach(q => add('m' + q.key, q.pos)); return o;
    },
    moved(a, b) { let d = 0; for (const [k, x, y] of a) { const q = b.find(e => e[0] === k); if (q && Math.min(Math.abs(x), Math.abs(q[1])) < 0.62 && Math.min(Math.abs(y), Math.abs(q[2])) < 0.4) d = Math.max(d, Math.hypot(x - q[1], y - q[2])); } return d; },
    // one frame of the film, starting at the present time: several moments while the shutter is open, then on to the next frame
    frame() {
      const n = this.n = this.moments ? this.moments[this.k | 0] || this.S : this.S, dt = 1 / this.fps, open = dt * (this.shot.shutter || this.shutter), HX = [0.5, 0.25, 0.75, 0.125, 0.625, 0.375, 0.875, 0.0625, 0.5625, 0.3125, 0.8125, 0.1875], HY = [1 / 3, 2 / 3, 1 / 9, 4 / 9, 7 / 9, 2 / 9, 5 / 9, 8 / 9, 1 / 27, 10 / 27, 19 / 27, 4 / 27];
      for (let i = 0; i < n; i++) { this.i = i; this.lens(this.t); { const p = R.cam.pos, e = this.eye; if (i && e && this.s - e.s > 1e-7) { this.eyeL = this.s - e.s; this.eyeV = p.clone().sub(e.p).scale(1 / this.eyeL); } this.eye = { p: p.clone(), s: this.s }; } if (!i || i === n - 1) { R.setCamera(); const C = R.cam, m = C.vp.slice(); for (let k = 12; k < 16; k++) m[k] = C.proj[k]; (this.arc || (this.arc = []))[i ? 1 : 0] = { m, p: C.pos.clone() }; const q = this.marks(); if (!i) this.m0 = q; else this.shift = this.moved(this.m0, q) * n / (n - 1); } this.paint(n > 1 ? HX[i % 12] - 0.5 : 0, n > 1 ? HY[i % 12] - 0.5 : 0); this.advance(i < n - 1 ? open / n : dt - open * (n - 1) / n); }
      this.k = (this.k | 0) + 1; this.develop(); if (this.hud) this.glass(dt);
    },
    // for quick looks: moves on without drawing
    skip(k) { const dt = 1 / this.fps; for (let i = 0; i < k; i++) { this.lens(this.t); R.time = this.T / 1000; R.setCamera(); this.advance(dt); } this.k = (this.k | 0) + k; Clouds.changed(); this.lens(this.t); for (let i = 0; i < 8; i++) { this.dry = true; this.paint(0, 0); this.dry = false; } },
    // the head-up display and the corner displays, on one sheet (straight alpha), as the player sees them
    glass(dt) {
      const C = CAM.fov; R.setCamera(); HUD.draw(this.T, dt); const w = R.W, h = R.H, s = this.sheet || (this.sheet = document.createElement('canvas')); if (s.width !== w || s.height !== h) { s.width = w; s.height = h; } const c = s.getContext('2d', { willReadFrequently: true }); c.clearRect(0, 0, w, h);
      if (!HUD.disp.hidden) for (const e of HUD.disp.querySelectorAll('canvas')) { const b = e.getBoundingClientRect(); if (b.width && !e.hidden) c.drawImage(e, b.left, b.top, b.width, b.height); } c.drawImage(HUD.cv, 0, 0, w, h); this.over = c.getImageData(0, 0, w, h).data;
    },
    async sendOver(url) { await this.post1(url, this.over); },
    // the picture as half floats (display values), sent to the program that drives this page
    async send(url) { const gl = R.gl, w = R.W, h = R.H, d = this.px && this.px.length === w * h * 4 ? this.px : (this.px = new Uint16Array(w * h * 4)); gl.bindFramebuffer(gl.FRAMEBUFFER, this.out.fb); gl.readPixels(0, 0, w, h, gl.RGBA, gl.HALF_FLOAT, d); gl.bindFramebuffer(gl.FRAMEBUFFER, null); R.cur = null; await this.post1(url, d); },
    async post1(url, d) { await fetch(url, { method: 'POST', mode: 'no-cors', body: new Blob([d]) }); if (window.gc) window.gc(); },   // a blob: the program that drives the browser keeps a copy of anything else; gc: old blobs are only thrown away when asked, and 2 GB of them is the end
  };
})();
