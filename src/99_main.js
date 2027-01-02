// ===================== boot + frame loop =====================
const Main = {
  last: 0, booted: false, hiddenTimer: 0,
  boot(hot) {
    if (this.booted) return; this.booted = true;
    if (TOUCH_ONLY && !PHONES) { this.noPhones(); return; }
    const cv = $('gl');
    if (!R.init(cv)) {
      const m = $('menu'); const p = document.createElement('p'); p.className = 'note err'; p.style.padding = '16px';
      p.textContent = '這個瀏覽器沒有開啟 WebGL，無法顯示 3D 畫面。請換用最新版的 Chrome、Safari 或 Edge。';
      m.prepend(p); $('boot').classList.add('done'); return;
    }
    HUD.init($('hud'));
    HD.init();
    buildSharedMeshes(); FX.init(); FXQ.init();
    UI.init(hot); GFX.set(UI.prefs.quality); UI.recall(); Mat.init(); Env.init(); Env.load(0);
    Input.init();
    UI.updateHangarPlane(); UI.yaw = 2.4;
    Net.init();
    HD.wantAll(UI.selectedFor(UI.era).id);
    this.last = this.t0 = performance.now();
    requestAnimationFrame(t => this.frame(t));
    // keep presence flowing while the tab is in the background (rAF stops there)
    this.hiddenTimer = setInterval(() => { if (document.hidden && Game.active && Game.kind === 'online') { const now = performance.now(); Net.tick(now); } }, 250);
    if (window.__DF_TEST__) window.__df = { Game, Net, W, R, CAM, Input, UI, AC_DEFS, AC_BY_ID, MISSILES, WORLD, FX, HUD, Main, V3, Q, AU, Plane, Brain, steerTo, WebNet, perfOf, HD, buildAircraftModel, lockTime, Env, GFX, Post, Clouds, Trails, AO, Cockpit, MFD, AC_TAG, Shape, Shadow, BEAM, SEEK, BAY, HIGH, AI_SKY, Light, Mat, SH, Keys, Aim };
  },
  // phones and tablets: a note with the address, nothing else is loaded
  noPhones() {
    const url = location.origin + location.pathname + location.hash, b = $('pcCopy'); $('pcUrl').textContent = url.replace(/^https?:\/\//, ''); $('pcOnly').hidden = false; $('menu').hidden = true; $('boot').hidden = true;
    b.addEventListener('click', async () => { let ok = true; try { await navigator.clipboard.writeText(url); } catch (e) { try { const r = document.createRange(), s = getSelection(); r.selectNodeContents($('pcUrl')); s.removeAllRanges(); s.addRange(r); ok = document.execCommand('copy'); } catch (e2) { ok = false; } } b.textContent = ok ? '已複製，傳到電腦打開' : '請長按上面的網址複製'; });
  },
  // the time of a picture is when the screen is refreshed (the browser says so), not when this script happens to get going: with that, every step of the game was a little too long or
  // too short (0.5 ms on average) and everything that moves trembled. Without a sensible time from the browser: the clock itself
  clock(t) { const real = performance.now(); return t > this.last && real - t < 250 && t - real < 20 ? t : Math.max(real, this.last); },
  frame(t) {
    if (R.lost) return;
    requestAnimationFrame(t => this.frame(t));
    const now = this.clock(t);
    const raw = (now - this.last) / 1000, dt = clamp(raw, 0, 0.1); this.last = now;
    R.time = now / 1000; R.dt = clamp(raw, 0.003, 0.2); HD.pulse(); Shape.step(!Game.active ? 9 : UI.away() || !Game.me || !Game.me.alive ? 6 : clamp(raw * 150, 0.8, 2.5)); UI.count(now);
    GFX.tick(document.hidden || !this.ready ? 0 : raw);
    R.resize(GFX.current()); HUD.resize();
    if (!this.ready) { // the picture is shown as soon as the sky exists; the clouds form a moment later
      const n = Env.jobs.length; UI.boot(Env.ready ? 1 : 0.2 + 0.6 * (1 - Math.min(5, n) / 5), Env.ready ? '準備完成' : '正在計算大氣與陽光…');
      if (Env.ready || now - this.t0 > 15000) { this.ready = true; UI.boot(1); }
    }
    try {
      if (Game.active) this.flight(dt, now);
      else { UI.renderHangar(now, dt); HUD.off(); if (this.ready) this.rehearse(UI.hangarPlane, now); }
    } catch (e) { console.error(e); }
  },
  flight(dt, now) {
    const G = Game, me = G.me;
    const frozen = UI.paused && G.kind === 'practice';
    if (!me || !me.alive || UI.away()) Input.rest();
    if (!frozen) {
      if (me && me.alive && !UI.away()) Input.apply(me, dt, now);
      else if (me) { me.ctrl.gun = false; if (me.alive) Input.idle(me, dt); }
      G.update(dt, now);
      FX.update(dt);
      if (me && me.alive) this.mist(me, dt);
    }
    Input.updateLook(me, dt); CAM.update(dt, now);
    this.renderWorld(now); if (me && me.alive && this.done !== me.def.id && CAM.mode !== 1) this.rehearse(me, now);
    if (me && !me.alive && UI.next) { const h = UI.hangarPlane; h.visual(0, now); this.rehearse(h, now); }   // the aircraft chosen for the next take-off
    HUD.draw(now, dt);
    this.strain(me, dt, now);
    if (me && !frozen) { AU.frame(me, me.alive, CAM.mode === 1 && me.alive); } else AU.engine();
    UI.tick(now);
  },
  // Things that only show up in flight (cockpit, smoke, tracers, cannon fire) are drawn once in the menu, into nothing: the
  // graphics driver finishes its preparations at the first use, which would otherwise be a visible hitch in the air. For a
  // type that was not chosen in the menu it happens while the player waits for the next take-off, or in the first moments of the flight. One part per
  // picture: all of them at once would be the hitch this is meant to prevent.
  rehearse(pl, now) {
    const menu = !Game.active;
    if (R.direct || !pl || !pl.model || this.done === pl.def.id || !Env.volReady || !R.prepare() || (!pl.hd && HD.state[pl.def.id] && !/ready|failed/.test(HD.state[pl.def.id]))) return;
    if (!Cockpit.cache[pl.def.id]) { Cockpit.get(pl.def.id); return; } if (!Cockpit.tex) { Cockpit.initTex(); return; }
    if (this.partOf !== pl.def.id) { this.partOf = pl.def.id; this.part = 0; } const k = this.part++, gl = R.gl; gl.enable(gl.SCISSOR_TEST); gl.scissor(0, 0, 0, 0); if (k > 3) this.done = pl.def.id;
    try {
      if (k === 0) { Shadow.begin(); Cockpit.shadow(pl); if (Shadow.on) pl.castShadow(); Shadow.end(); }
      if (k === 1) { R.bindTarget(R.G.g); Cockpit.draw(pl, now); }
      if (k === 2) { R.bindTarget(R.G.g); pl.look.cut = pl.mslLook.cut = Cockpit.cut(pl); pl.drawBody(true); pl.look.cut = pl.mslLook.cut = null; R.bindTarget(R.G.f); R.drawPanes(); }
      if (k > 2) R.bindTarget(R.G.f);
      if (k === 3 && menu) { const p = pl.pos, t = Trails.start({ life: 1, w0: 1, w1: 1, r: 1, g: 1, b: 1, a: 1, gap: 1 }); for (let i = 0; i < 3; i++) Trails.add(t, p.x, p.y, p.z + i * 5); for (let k = 0; k < 4; k++) FX.emit(p.x, p.y, p.z, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, k); const ab = pl.abK; pl.abK = 1; pl.drawFlames(now); pl.abK = ab;
      FXQ.begin(); FXQ.quad(p.x, p.y, p.z, p.x, p.y, p.z + 1, 1, 1, 1, 1, 1); FXQ.end(); FX.draw(); FXQ.draw(); FX.clear(); }
      if (k === 4) Cockpit.drawGlass(pl);
    } catch (e) { console.error(e); }
    gl.disable(gl.SCISSOR_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, null); R.cur = null; gl.activeTexture(gl.TEXTURE0); gl.depthRange(0, 1); gl.depthMask(true); gl.enable(gl.DEPTH_TEST); R.blend(null); Cockpit.type = '';
  },
  // inside a cloud: shreds of mist rush past, so the speed can still be felt
  mist(me, dt) {
    const o = Env.at(R.cam.pos, this.mo || (this.mo = {})); if (o.d > 10 || R.direct) return; this.mt = (this.mt || 0) + dt * 60 * FX.budget; const f = _a.copy(me.vel).norm();
    while (this.mt > 1) { this.mt--; const d = rv(), k = 34 + Math.random() * 26, a = 110 + Math.random() * 120, g = 0.62 + 0.3 * o.sun; FX.emit(R.cam.pos.x + f.x * a + d[0] * k, R.cam.pos.y + f.y * a + d[1] * k, R.cam.pos.z + f.z * a + d[2] * k, 0, 0, 0, 0.9, 16, 26, g, g, g * 1.02, 0.2, 0, 0, 0, 14); }
  },
  // what the pilot feels: vision narrows and greys out under extreme G (mostly seen from the cockpit), red rim when hit
  strain(me, dt, now) {
    const on = me && me.alive, k = UI.prefs.reduceMotion ? 0.4 : CAM.mode === 1 ? 1 : 0.55, g = on ? smooth(11, 19, me.g) : 0, hit = on ? clamp(1 - (now - me.lastHitT) / 700, 0, 1) : 0, low = on ? smooth(0.32, 0.05, me.hp / me.st.hp) * (0.5 + 0.2 * Math.sin(now * 0.006)) : 0, e = 1 - Math.exp(-dt * 2.2);
    Post.grey += (g * 0.5 * k - Post.grey) * e; Post.tunnel += (g * 0.75 * k - Post.tunnel) * e; Post.hurt = Math.max(hit * 0.55, low * 0.5); if (!on) Post.grey = Post.tunnel = 0;
  },
  // one picture: shadow maps and cloud buffer first, then the scene, then the finishing passes
  renderWorld(now) {
    const me = Game.me, inside = CAM.mode === 1 && me && me.alive, list = Game.planes.filter(pl => !(inside && pl === me));
    R.frame++; R.turn(); R.setCamera(); Env.frame(); AO.step(4);
    Shadow.begin(); if (inside) { Cockpit.shadow(me); if (Shadow.on) me.castShadow(); }
    if (Shadow.on) for (const pl of list.filter(p => p.shown(now) && R.pxSize(p.pos, p.model.radius) > 26).sort((a, b) => a.pos.distSq(R.cam.pos) - b.pos.distSq(R.cam.pos)).slice(0, 4)) pl.castShadow();
    Shadow.end(); Env.bind(); Env.updateProbe(); FX.lights(this.abLight()); Clouds.render();
    R.begin();   // everything solid; then light, sky and glass (Light.run), then effects
    if (inside) Cockpit.draw(me, now);
    if (R.direct) R.drawSky();
    for (const pl of list) pl.draw(now);
    if (inside) { me.look.cut = me.mslLook.cut = Cockpit.cut(me); me.drawBody(true); me.look.cut = me.mslLook.cut = null; }
    W.drawMissiles();
    Light.run(inside ? me.up(_a) : null);
    Clouds.drawPuffs();
    for (const pl of list) pl.drawFlames(now);
    FXQ.begin(); W.drawTracers(); W.drawMissileGlow(); FXQ.end();
    FX.draw(); FXQ.draw();
    if (inside) Cockpit.drawGlass(me);
    const bay = me && HUD.bayR && this.bayView(me, HUD.bayR, now); this.lens(me, inside);
    Post.run(); if (bay) Post.inset(this.bv.G, bay[0], bay[1], bay[2]); R.keep();
  },
  // what is in focus: the aircraft in view, always sharp like all others; towards the horizon the air makes sea and clouds a touch softer. After a crash
  // the camera takes its time and opens up. In the cockpit the eye looks far ahead, so the frames right next to it are a little soft
  lens(me, inside) {
    const F = Post.focus, pl = Game.view, dead = me && !me.alive; F.d = pl ? clamp(pl.pos.dist(R.cam.pos), 8, 400) : 60; F.far += ((inside ? 0.7 : dead ? 5 : 1.3) - F.far) * Math.min(1, R.dt * 3); F.near = inside ? 1.4 : 0; F.air = dead ? 0 : 15000;
  },
  // The weapon bays can't be seen from behind. While one is open, a camera under the aircraft shows it in a small display (HUD.bayCam keeps
  // its frame, r is the hole in it): the few things in this picture are drawn once more into small buffers of their own, without clouds. Returns the place on the canvas.
  bayView(me, r, now) {
    if (R.direct) return null; const gl = R.gl, C = R.cam, k = R.cv.width / R.cssW, x = Math.round(r.x * k), y = Math.round(R.cv.height - (r.y + r.s) * k), w = Math.round(r.s * k), n = Math.round(w * (GFX.q > 2 ? 1.7 : 1.3)), s = me.bayI < 2 ? me.baySide : me.bayI & 1 ? 1 : -1, V = this.bv || (this.bv = { p: new V3(), q: new Q() });
    if (w < 8 || !me.alive || !me.hd) return null; if (!V.G || V.G.w !== n) { R.dropBuffers(V.G); V.G = R.buffers(n, n); } V.p.copy(C.pos); V.q.copy(C.q); V.fov = C.fov; V.near = C.near;
    const K = this.bayCams[me.bayI >> 1], at = _b.set(s * K[3], K[4], K[5]); C.pos.set(s * K[0], K[1], K[2]);
    C.q.lookDir(_a.subV(at, C.pos).norm().rot(me.q), me.up(_c)); C.pos.rot(me.q).add(me.pos); C.fov = K[6] * DEG; C.near = 0.3; V.f = V.f || [new Float32Array(8), new Float32Array(6)]; V.f[0].set(Env.flashP); V.f[1].set(Env.flashC); Env.flash(1, C.pos, 40, K[7], K[7], K[7]); R.frame++; R.G = V.G; R.setCamera(1, n);
    R.bindTex(13, R.noCloudC); R.bindTex(14, R.noCloudD); gl.activeTexture(gl.TEXTURE0); R.begin();
    me.drawBody(true); W.drawMissiles(); Light.run(null); me.drawFlames(now); FXQ.begin(); W.drawMissileGlow(); FXQ.end(); FX.draw(); FXQ.draw();
    R.G = R.main; Clouds.bind(); Env.flashP.set(V.f[0]); Env.flashC.set(V.f[1]); C.pos.copy(V.p); C.q.copy(V.q); C.fov = V.fov; C.near = V.near; R.frame++; R.setCamera(); return [x, y, w];
  },
  bayCams: [[-1.6, -4.7, 3, 0.4, -1.2, -1.35, 47, 15], [5, -1.9, 1.5, 1.4, -0.6, -1.3, 49, 8]],   // main bay, side bay: camera, the point it looks at (m, x outwards), field of view (degrees), its lamp
  // the afterburner of the aircraft in view lights its own tail
  abLight() {
    const pl = Game.view; if (!pl || !pl.alive || pl.abK < 0.05 || !pl.vm || !pl.vm.flames.length || CAM.mode === 1) return null;
    const F = pl.vm.flames, f = F[0], L = this.abl || (this.abl = {}), x = F.length > 1 ? 0 : f.p[0]; _a.set(x, f.p[1], f.p[2] + f.r * 2.5).rot(pl.q).add(pl.pos);
    const c = (FLAME_PAL[pl.def.flame] || FLAME_PAL.us).c; L.x = _a.x; L.y = _a.y; L.z = _a.z; L.p = 0.9 * pl.abK * (0.9 + 0.1 * Math.random()); L.t = 0; L.life = 1; L.soft = 3; L.r = c[0]; L.g = c[1]; L.b = c[2]; return L;
  },
};

(function start() {
  const hot = window.claude && window.claude.hot;
  try { if (hot && typeof hot.snapshot === 'function') hot.snapshot(() => ({ name: UI.prefs ? UI.prefs.name : '', code: UI.prefs ? UI.prefs.code : '' })); } catch (e) { /* optional */ }
  const go = data => Main.boot(data && typeof data === 'object' ? data : {});
  if (hot && typeof hot.ready === 'function') { try { hot.ready(go); } catch (e) { go({}); } setTimeout(() => go({}), 1500); }
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => go(hot && hot.data));
  else go(hot && hot.data);
})();
