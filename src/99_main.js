// ===================== boot + frame loop =====================
const Main = {
  last: 0, booted: false, hiddenTimer: 0,
  boot(hot) {
    if (this.booted) return; this.booted = true;
    const cv = $('gl');
    if (!R.init(cv)) {
      const m = $('menu'); const p = document.createElement('p'); p.className = 'note err'; p.style.padding = '16px';
      p.textContent = '這個瀏覽器沒有開啟 WebGL，無法顯示 3D 畫面。請換用最新版的 Chrome、Safari 或 Edge。';
      m.prepend(p); $('boot').classList.add('done'); return;
    }
    HUD.init($('hud'));
    HD.init();
    buildSharedMeshes(); FX.init(); FXQ.init();
    UI.init(hot); GFX.set(UI.prefs.quality); Env.init(); Env.load(0);
    Input.init();
    UI.updateHangarPlane(); UI.yaw = 2.4;
    Net.init();
    HD.wantAll(UI.selectedFor(UI.era).id);
    this.last = this.t0 = performance.now();
    requestAnimationFrame(t => this.frame(t));
    // keep presence flowing while the tab is in the background (rAF stops there)
    this.hiddenTimer = setInterval(() => { if (document.hidden && Game.active && Game.kind === 'online') { const now = performance.now(); Net.tick(now); } }, 250);
    if (window.__DF_TEST__) window.__df = { Game, Net, W, R, CAM, Input, UI, AC_DEFS, AC_BY_ID, MISSILES, WORLD, FX, HUD, Main, V3, Q, AU, Plane, Brain, steerTo, WebNet, perfOf, HD, buildAircraftModel, lockTime, Env, GFX, Post, Clouds, Trails, AO, Cockpit, MFD, Outline, Shadow };
  },
  frame() {
    requestAnimationFrame(t => this.frame(t));
    const now = performance.now();
    const raw = (now - this.last) / 1000, dt = clamp(raw, 0, 0.1); this.last = now;
    R.time = now / 1000;
    GFX.tick(document.hidden ? 0 : raw);
    R.resize(GFX.current()); HUD.resize();
    if (!this.ready) { const n = Env.jobs.length, ok = Env.volReady && (R.direct || Env.detReady); UI.boot(ok ? 1 : 0.15 + 0.75 * (1 - Math.min(5, n) / 5), ok ? '準備完成' : Env.ready ? '正在產生雲層…' : '正在計算大氣…'); if (ok || now - this.t0 > 15000) { this.ready = true; UI.boot(1); } }
    try {
      if (Game.active) this.flight(dt, now);
      else { UI.renderHangar(now, dt); HUD.clear(); }
    } catch (e) { console.error(e); }
  },
  flight(dt, now) {
    const G = Game, me = G.me;
    const frozen = UI.paused && G.kind === 'practice';
    if (!frozen) {
      if (me && me.alive && !UI.paused) Input.apply(me, dt, now);
      else if (me) { me.ctrl.gun = false; if (UI.paused && me.alive) { me.ctrl.pitch *= 0.9; me.ctrl.roll = clamp(me.right(_a).y * 1.5, -0.6, 0.6); } }
      G.update(dt, now);
      FX.update(dt);
    }
    CAM.update(dt, now);
    this.renderWorld(now);
    HUD.draw(now, dt);
    if (me && !frozen) { AU.frame(me, me.alive, CAM.mode === 1 && me.alive); if (me.alive && me.g > 13) AU.voice('overg', now); } else AU.engine();
    UI.tick(now);
  },
  // one picture: shadow maps and cloud buffer first, then the scene, then the finishing passes
  renderWorld(now) {
    const me = Game.me, inside = CAM.mode === 1 && me && me.alive, list = Game.planes.filter(pl => !(inside && pl === me));
    R.frame++; R.setCamera(); Env.frame(); AO.step(4);
    Shadow.begin(); for (const pl of list) pl.look.sh = pl.mslLook.sh = null;
    if (inside) Cockpit.shadow(me);
    if (Shadow.on) for (const pl of list.filter(p => p.shown(now) && R.pxSize(p.pos, p.model.radius) > 26).sort((a, b) => a.pos.distSq(R.cam.pos) - b.pos.distSq(R.cam.pos)).slice(0, 4)) pl.castShadow();
    Shadow.end(); Env.bind(); Env.updateProbe(); FX.lights(this.abLight()); Clouds.render();
    R.begin();
    if (inside) Cockpit.draw(me, now);
    R.drawSky();
    for (const pl of list) pl.draw(now);
    if (inside) { const c = this.cut || (this.cut = new Float32Array(4)); c[0] = R.cam.pos.x; c[1] = R.cam.pos.y; c[2] = R.cam.pos.z; c[3] = me.st.prop ? 1.15 : 1.75; me.look.cut = me.mslLook.cut = c; me.look.sh = me.mslLook.sh = null; me.drawBody(true); me.look.cut = me.mslLook.cut = null; }
    W.drawMissiles();
    Clouds.drawPuffs();
    for (const pl of list) pl.drawFlames(now);
    FXQ.begin(); W.drawTracers(); W.drawMissileGlow(); FXQ.end();
    FX.draw(); FXQ.draw();
    if (inside) Cockpit.drawGlass(me);
    Post.run();
  },
  // the afterburner of the aircraft in view lights its own tail
  abLight() {
    const pl = Game.view; if (!pl || !pl.alive || pl.abK < 0.05 || !pl.vm || !pl.vm.flames.length || CAM.mode === 1) return null;
    const F = pl.vm.flames, f = F[0], L = this.abl || (this.abl = {}), x = F.length > 1 ? 0 : f.p[0]; _a.set(x, f.p[1], f.p[2] + f.r * 2.5).rot(pl.q).add(pl.pos);
    const c = (FLAME_PAL[pl.def.flame] || FLAME_PAL.us).c1; L.x = _a.x; L.y = _a.y; L.z = _a.z; L.p = 5 * pl.abK * (0.9 + 0.1 * Math.random()); L.t = 0; L.life = 1; L.soft = 3; L.r = c[0]; L.g = c[1]; L.b = c[2]; return L;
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
