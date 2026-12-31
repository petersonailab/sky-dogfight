// ===================== input + camera =====================
// The game is for computers at the moment: phones and tablets (anything without a mouse) see a note instead of the game, see
// Main.boot. The touch controls are still here and in the tests; `const PHONES = true` lets these devices in again.
const PHONES = !!(window.__DF_TEST__ && window.__PHONES__);
const TOUCH_ONLY = (() => {
  try {
    const ua = navigator.userAgent, D = navigator.userAgentData, q = s => matchMedia(s).matches;
    if (/iPhone|iPod|iPad|Android|Windows Phone/i.test(ua) || (D && D.mobile) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return true;   // iPads call themselves Macs
    return q('(pointer: coarse)') && !q('(any-pointer: fine)');   // a phone asking for the desktop site, a tablet without a mouse; laptops with a touch screen have a touchpad
  } catch (e) { return false; }
})();
const Input = {
  keys: Object.create(null), mx: 0, my: 0, mouseIn: false, lmb: false, rmb: false,
  locked: false, lockFailed: false, hadLock: false, waitLock: 0, autoLock: !window.__DF_TEST__, aimYaw: 0, aimPitch: 0, aimDir: new V3(0, 0, -1), aimInit: false,
  touch: false, stick: { on: false, id: 0, ox: 0, oy: 0, x: 0, y: 0 }, tGun: false, tAB: false, thrT: 0.85,
  edge: Object.create(null), scheme: 'mouse', wheelT: -1e9, wheelDone: false, wheelEdge: false,
  dev: 'mouse', mv: 0, mvT: 0,   // which of the two steers at the moment: 'mouse' or 'keys' (see Keys)
  stale: Object.create(null), cruise: 0.85,   // keys that were pressed for something else (choosing an aircraft); the throttle setting
  // free look with the helmet sight. dir: line of sight (world); tgt: enemy the head follows by itself; dx, dy: mouse or
  // finger movement not used yet (radians); idle: s since the last movement; pt, prev: target being followed, where it was.
  // free: turned without holding anything (the mouse or the arrow keys, while the keys fly); latch: R was tapped; key, held, stop: R itself; run, caught: the arrow keys
  look: { on: false, auto: false, free: false, latch: false, dir: new V3(0, 0, -1), tgt: null, dx: 0, dy: 0, push: 0, idle: 0, pt: null, prev: new V3(), wait: 0, key: false, held: 0, stop: false, run: 0, slow: 0, from: null, caught: false, btn: false },
  ptr: new V3(0, 0, -1), hintT: 0,   // where the mouse points, seen from the aircraft; how long the keys have been flying
  tHms: false, drag: { on: false, id: 0, x: 0, y: 0, way: 0, left: 0 },
  init() {
    const cv = R.cv;
    window.addEventListener('keydown', e => {
      if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT')) return;
      if (!Game.active) return;
      if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.code)) e.preventDefault();
      if (!this.keys[e.code] && !UI.paused && Game.me) { if (Game.me.alive && !UI.picking) this.edge[e.code] = true; else { this.stale[e.code] = true; if (UI.pickKey(e.code)) e.preventDefault(); } }
      this.keys[e.code] = true;
      if (e.code === 'Escape' || e.code === 'KeyP') UI.togglePause();
      if (e.code === 'KeyM') UI.toggleMute();
      if (e.code === 'KeyV') CAM.toggle();
      if (e.code === 'KeyG' && !e.repeat && !UI.paused && Game.me && Game.me.alive) UI.flipScheme();
    });
    window.addEventListener('keyup', e => { this.keys[e.code] = this.stale[e.code] = false; });
    window.addEventListener('blur', () => { this.keys = Object.create(null); this.stale = Object.create(null); this.lmb = this.rmb = false; });
    cv.addEventListener('mousemove', e => {
      this.mouseIn = true;
      if (this.rmb && !this.locked && !(e.buttons & 2)) this.rmb = false;   // let go outside the window (while captured, `buttons` cannot be trusted everywhere)
      if (this.turnsHead(e)) return;
      if (this.dev === 'keys' && !this.takeBack(e)) { if (!this.locked) { this.mx = e.clientX; this.my = e.clientY; } return; }
      this.look.free = this.look.latch = false;
      if (this.locked) {
        const s = UI.prefs.sens * 0.0021, inv = UI.prefs.invert ? -1 : 1;
        this.aimYaw -= e.movementX * s; this.aimPitch = clamp(this.aimPitch - e.movementY * s * inv, -1.48, 1.48);
      } else { this.mx = e.clientX; this.my = e.clientY; }
    });
    cv.addEventListener('mouseleave', () => { this.mouseIn = false; });
    cv.addEventListener('mousedown', e => {
      if (!Game.active || UI.paused || !Game.me || !Game.me.alive) return;
      AU.init();
      if (e.button === 0) this.lmb = true; else if (e.button === 2) this.rmb = true; else if (e.button === 1) { this.edge.Mouse1 = true; this.wheelT = e.timeStamp || performance.now(); this.wheelDone = true; e.preventDefault(); } else return;   // (the wheel pressed down: some browsers would start to scroll, and turning it a little by accident is not meant to change the missile)
      if (!this.locked && !this.lockFailed && !this.touch) this.requestLock(true);
    });
    window.addEventListener('mouseup', e => { if (e.button === 0) this.lmb = false; if (e.button === 2) this.rmb = false; });
    window.addEventListener('contextmenu', e => { if (e.target === cv || (Game.active && !UI.paused)) e.preventDefault(); });
    // one switch per scroll gesture: a mouse notch, or a whole trackpad swipe (dozens of events, the first ones tiny);
    // a gesture ends after a short pause. Any movement counts: Firefox reports a notch as 3 lines, macOS as a few pixels
    cv.addEventListener('wheel', e => {
      if (!Game.active || UI.paused) return;
      e.preventDefault();
      const now = e.timeStamp || performance.now();   // when it happened, not when a slow frame got round to it
      if (now - this.wheelT > 250) this.wheelDone = false;
      this.wheelT = now;
      if (!this.wheelDone && (e.deltaY || e.deltaX)) { this.wheelEdge = true; this.wheelDone = true; }
    }, { passive: false });
    document.addEventListener('pointerlockchange', () => {
      const was = this.locked;
      this.locked = document.pointerLockElement === cv;
      if (this.locked && !(Game.active && !UI.away() && Game.me && Game.me.alive)) { this.ask = null; this.releaseLock(); return; }   // granted too late: shot down or in the menu by now
      if (this.locked) { this.hadLock = true; this.waitLock = 0; this.ask = null; this.syncAim(); } else this.rmb = false;
      if (was && !this.locked && Game.active && !UI.away() && Game.me && Game.me.alive) UI.togglePause(true);   // Esc. (After being shot down and at the end of a round the game itself lets the mouse go: there is an aircraft to choose)
    });
    document.addEventListener('pointerlockerror', () => this.lockRefused());
    this.initTouch();
  },
  // Captures the mouse. click: asked for by a click on the picture. After Esc the browser refuses for about a second, so a
  // refusal is followed by a few more tries; the game only gives up on capturing (and follows the visible cursor instead)
  // where a click has never been able to do it, as in embedded pages.
  requestLock(click, n = 0) {
    this.ask = { click: !!click, n };
    try { const r = R.cv.requestPointerLock(); if (r && r.catch) r.catch(() => this.lockRefused()); } catch (e) { this.lockRefused(); }
  },
  lockRefused() { // reported twice by some browsers (event and promise)
    const a = this.ask; if (!a) return; this.ask = null;
    const up = () => Game.active && !UI.away() && !this.locked && Game.me && Game.me.alive; if (!up()) return;
    if (a.n < 4) setTimeout(() => { if (up() && !this.ask) this.requestLock(a.click, a.n + 1); }, 450);
    else { this.waitLock = 0; if (a.click && !this.hadLock) this.lockFailed = true; else if (this.scheme === 'mouse') UI.toast('點一下畫面鎖定滑鼠'); }
  },
  // take-off, or back from the menu: capture the mouse without another click; until then the aircraft flies straight on
  capture() { if (!this.autoLock || UI.picking || this.touch || this.locked || this.lockFailed || !Game.me || !Game.me.alive) return; this.waitLock = performance.now() + 2600; this.requestLock(false); },
  releaseLock() { if (document.pointerLockElement) { try { document.exitPointerLock(); } catch (e) { /* ignore */ } } },
  syncAim() {
    const pl = Game.me; if (!pl) return;
    const f = pl.fwd(_a);
    this.aimYaw = Math.atan2(-f.x, -f.z); this.aimPitch = Math.asin(clamp(f.y, -1, 1));
  },
  // really moved (n pixels within a moment), or only nudged?
  moved(e, n) { const t = e.timeStamp || performance.now(); this.mv = (t - this.mvT > 200 ? 0 : this.mv) + Math.hypot(e.movementX || 0, e.movementY || 0); this.mvT = t; if (this.mv < n) return false; this.mv = 0; return true; },
  // Does the mouse turn the head? With the right button down, or R held, always. While the keys fly the aircraft it has nothing else to do, so then
  // it needs no button at all: with "keys only" all the time, else for as long as one of the steering keys is down
  turnsHead(e) {
    const S = this.look, easy = this.dev === 'keys' && !this.touch && (this.scheme === 'keys' ? this.locked || this.lockFailed : this.locked && !!(Keys.x || Keys.y));
    if (!this.rmb && !(S.on && S.auto && !S.latch) && !easy) return false;
    if (!this.rmb && !S.on && !this.moved(e, this.scheme === 'keys' ? 6 : 14)) return true;
    const s = UI.prefs.sens * 0.0021; S.dx += (e.movementX || 0) * s; S.dy += (e.movementY || 0) * s * (UI.prefs.invert ? -1 : 1); if (easy) S.free = true; return true;
  },
  // The mouse steers again as soon as it is really moved (a nudge is not enough) while no steering key is down. It goes on from
  // where the camera looks, so nothing jumps
  takeBack(e) {
    if (this.scheme !== 'mouse' || Keys.x || Keys.y || !this.moved(e, 14)) return false;
    this.dev = 'mouse'; const pl = Game.me, S = this.look; if (!pl) return true; if (!S.on && (CAM.mode === 1 || UI.prefs.kmode !== 'easy')) this.syncAim(); else { const d = S.on ? S.dir : Keys.dir; this.aimYaw = Math.atan2(-d.x, -d.z); this.aimPitch = clamp(Math.asin(clamp(d.y, -1, 1)), -1.48, 1.48); } return true;
  },
  // the arrow keys turn the head, unless they are set to fly
  arrows() { const P = UI.prefs, a = k => (this.on(k) ? 1 : 0); return P.kmode === 'old' || P.karr || this.touch ? [0, 0] : [a('ArrowRight') - a('ArrowLeft'), a('ArrowUp') - a('ArrowDown')]; },
  on(code) { return !!this.keys[code] && !this.stale[code]; },
  takeEdge(code) { const v = !!this.edge[code]; this.edge[code] = false; return v; },
  // a new aircraft
  begin() { this.rest(); this.cruise = 0.85; this.mv = 0; this.mouseIn = false; },   // (the cursor is still where the aircraft was chosen: nothing to steer by until it moves)
  // dead or paused: keys pressed now must not act later (Space would fire a missile right after the respawn)
  rest() { const S = this.look; Keys.reset(); this.edge = Object.create(null); this.wheelEdge = false; this.drag.left = 0; S.free = S.latch = S.caught = false; if (this.tHms) this.setHms(false); },
  setHms(on) { this.tHms = on; const b = $('tHms'); if (b) { b.classList.toggle('act', on); b.setAttribute('aria-pressed', String(on)); } },
  // Nobody at the stick (flight menu while others play on, scoreboard at the end of a round): wings level, back to level flight, the view goes along
  idle(pl, dt) {
    const c = pl.ctrl, f = pl.fwd(_a), fx = f.x, fy = f.y, fz = f.z, uy = pl.up(_c).y, phi = Math.atan2(-pl.right(_b).y, uy), k = 1 - Math.exp(-dt * 2.5), flat = Math.sqrt(Math.max(0, 1 - fy * fy));
    c.gun = c.ab = false; c.yaw = 0; c.roll = Keys.bank(pl, -phi, dt) * smooth(0.05, 0.2, flat); c.pitch = clamp(((pl.pos.y < 700 ? 0.12 : 0) - Math.asin(clamp(fy, -1, 1))) * 2.2, -0.35, 1) * smooth(-0.1, 0.5, uy);
    this.aimYaw += wrapPi(Math.atan2(-fx, -fz) - this.aimYaw) * k; this.aimPitch += (clamp(Math.asin(clamp(fy, -1, 1)), -1.48, 1.48) - this.aimPitch) * k;
  },
  // fill the player's controls
  apply(pl, dt, now) {
    const c = pl.ctrl, K = Keys, on = k => this.on(k), old = UI.prefs.kmode === 'old', inv = UI.prefs.invert ? -1 : 1;
    K.read(this); const ky = old ? (on('KeyD') ? 1 : 0) - (on('KeyA') ? 1 : 0) : 0;
    if (K.x || K.y || this.scheme === 'keys') { if (this.dev !== 'keys') { this.dev = 'keys'; K.takeOver(pl, this.locked && this.scheme === 'mouse' && CAM.mode !== 1 ? this.aimDir : null); } }
    // throttle: a setting (- and =), and Z to slow down for as long as it is held
    const more = on('Equal') || on('NumpadAdd') || (old && on('KeyW')), less = on('Minus') || on('NumpadSubtract') || (old && on('KeyS'));
    this.cruise = clamp(this.cruise + ((more ? 1 : 0) - (less ? 1 : 0)) * dt * 0.6, 0.15, 1); c.thr += clamp((on('KeyZ') ? 0.15 : this.cruise) - c.thr, -dt * 1.8, dt * 1.8);
    const ts = this.stick, S = this.look; let point = false;
    if (this.dev !== 'keys') this.hintT = 0; else if (this.scheme === 'mouse' && (K.x || K.y) && (this.hintT += dt) > 7) { this.hintT = -60; UI.hintKeys(); }
    if (this.touch) {
      const p = clamp(ts.y / 60, -1, 1) * inv, r = clamp(ts.x / 60, -1, 1); c.yaw = 0;
      if (ts.on) { c.pitch = Math.sign(p) * p * p; c.roll = Math.sign(r) * Math.abs(r) ** 1.5; } else { c.pitch = 0; c.roll = clamp(pl.right(_a).y * 1.4, -0.5, 0.5); }
      this.syncAim();
    } else if (this.dev === 'keys') {
      if (UI.prefs.kmode === 'easy') K.easy(pl, K.x, K.y, c, dt); else { K.stick(pl, K.x, K.y, c); if (ky) c.yaw = ky; }
    } else {
      let dir = null;
      if (this.locked) {
        const cp = Math.cos(this.aimPitch);
        dir = this.aimDir.set(-Math.sin(this.aimYaw) * cp, Math.sin(this.aimPitch), -Math.cos(this.aimYaw) * cp);
      } else if (this.look.on) dir = this.aimDir;   // looking around: keep the course
      else if (now < this.waitLock) dir = null;   // the mouse is about to be captured
      else if (this.mouseIn) {
        dir = this.cursorRay(this.mx, this.my, this.aimDir);
      }
      if (dir) {
        point = true; if (this.locked) this.ptr.copy(dir); else this.ptr.copy(CAM.pos).addS(dir, 1800).sub(pl.pos).norm();
        Aim.fly(pl, this.ptr, c, dt); if (ky) c.yaw = ky;
      } else { c.pitch = 0; c.yaw = ky; const right = pl.right(_a); c.roll = clamp(right.y * 1.5, -0.5, 0.5); }
    }
    if (!point) Aim.reset(); if (!S.on) pl.hms = point && !pl.st.prop ? this.ptr : null;   // no button needed: the seeker looks where the mouse points
    c.ab = !!(on('ShiftLeft') || on('ShiftRight') || this.tAB);
    if (this.touch) c.thr = this.thrT;
    // each of these twice: next to WASD for the hand on the mouse or the arrow keys, and J K L I O for the right hand of those who steer with WASD
    const hit = (...k) => k.map(x => this.takeEdge(x)).includes(true);
    c.gun = !!(on('KeyF') || on('KeyJ') || this.lmb || this.tGun);
    if (hit('Space', 'KeyK')) c.msl = true;
    if (hit('KeyE', 'KeyX', 'KeyL')) c.flare = true;
    if (hit('KeyQ', 'KeyI') || this.wheelEdge) c.swap = true;
    if (hit('KeyT', 'KeyU', 'Mouse1')) c.next = true;
    this.wheelEdge = false;
  },
  // ---------- free look and helmet sight ----------
  // The head is turned by the mouse, one to one (right button held; while the keys fly, just like that), by the arrow keys, or by
  // a finger on the right half of a phone; with R, or the helmet button on a phone, it turns to the nearest enemy and follows it by itself.
  // The line of sight keeps pointing at the same piece of sky while the aircraft manoeuvres: whoever moves it by hand gets exactly that movement,
  // nothing pulls at it. Without a button to let go of, the head turns back by itself after a while when there is nobody to look at
  updateLook(pl, dt) {
    const S = this.look, D = this.drag, alive = pl && pl.alive && !UI.paused, byKeys = this.dev === 'keys' && !this.touch, R0 = this.on('KeyR') || this.on('KeyO');
    // R held: the head follows until it is let go. For those who fly with the keys a tap will do, and the next one looks ahead again
    if (R0 && !S.key) { S.held = 0; S.stop = byKeys && !this.rmb && S.on && !!(S.latch || S.tgt); S.latch = byKeys && !S.stop; if (S.stop) S.free = false; }
    else if (R0) S.held += dt; else if (S.key && S.held > 0.35) S.latch = false;
    S.key = R0; if (!byKeys) S.latch = false; if (S.btn && !this.rmb) S.free = S.latch = false; S.btn = this.rmb;
    const auto = this.tHms || S.latch || (R0 && !S.stop);
    // the arrow keys: a tap is a few degrees, held they get faster, and slower where there is somebody to lock. Whoever has been locked in passing stops the head
    const [ax, ay] = alive ? this.arrows() : [0, 0], L = pl && pl.lock, prop = pl && pl.st.prop, has = t => !!t && L.t === t && L.p >= 1;
    // whom the eyes are on: the one the seeker has, else an enemy close by in the middle of the view
    const seen = !S.on || !alive ? null : L.hms && L.t && W.offAngle(pl, L.t, S.dir) <= HMS.hold ? L.t : this.inView(pl);
    if (!ax && !ay) { S.run = 0; S.caught = false; S.from = null; }
    else if (!S.caught) {
      if (!S.run) S.from = seen; else if (S.from && S.from !== seen) S.from = null;
      const w = pl.curW(), near = S.on && w && pl.mslLeft(w.m.type) > 0 ? W.pickLock(pl, w.m, S.dir) : null; S.slow = near && near !== S.from && !has(near) ? S.slow + dt : 0;
      const v = lerp(45, 150, smooth(0, 0.5, S.run)) * DEG * (S.slow && S.slow < 0.8 ? 0.22 : 1) * dt / Math.hypot(ax, ay); S.run += dt; S.dx += ax * v; S.dy -= ay * v; S.free = true;
    }
    if (!D.on && D.left > 0 && !(pl && L.hms && L.t && !L.locked)) D.left -= dt;   // after a swipe the view waits a moment (longer while a lock builds up)
    if (S.dx || S.dy) S.idle = 0; if (S.free && !this.rmb && S.idle > 2.2 && !seen && !S.tgt) S.free = false;
    const on = alive && (this.rmb || auto || S.free || D.left > 0);
    if (!on) { S.on = S.auto = S.free = false; S.tgt = S.pt = null; S.dx = S.dy = 0; if (pl) { pl.gaze = null; pl.head = false; pl.hms = this.dev === 'mouse' && Aim.on && !prop ? this.ptr : null; } return; }
    if (!S.on) { S.on = true; S.dir.copy(CAM.vd); S.tgt = S.pt = null; S.push = 0; S.idle = 1; }
    if (auto && !S.auto) { S.push = 0; S.wait = 0; S.tgt = this.nearestFoe(pl); }
    S.auto = auto;
    // by hand. Following somebody (R) goes on after a nudge of the mouse; a real push takes the head off them
    if (S.dx || S.dy) {
      const l = Math.hypot(S.dx, S.dy); S.push += l; S.idle = 0; if (!auto) S.tgt = null; else if (S.push > 0.09) { S.tgt = null; S.wait = 1e9; }
      const u = _a.set(0, 1, 0).rot(CAM.q), r = _b.set(1, 0, 0).rot(CAM.q); S.dir.rot(_q.axisAngle(u.x, u.y, u.z, -S.dx)).rot(_q.axisAngle(r.x, r.y, r.z, -S.dy)).norm(); S.dx = S.dy = 0;
    } else { S.idle += dt; S.push = Math.max(0, S.push - dt * 0.12); }
    // follow a target
    if (S.tgt && !(S.tgt.alive && !S.tgt.wreck && Game.byKey.get(S.tgt.key) === S.tgt && W.detects(pl, S.tgt))) { S.tgt = null; S.wait = 0.9; }
    if (auto && !S.tgt && (S.wait -= dt) <= 0) { S.wait = 0.3; S.tgt = this.nearestFoe(pl); }
    if (S.free && !auto && !this.rmb && seen && !S.tgt) { if (S.run > 0 && seen !== S.from && has(seen)) S.caught = true; if (S.caught || S.idle > 0.35) S.tgt = seen; }   // no button held: as soon as the hand rests, the head goes along by itself with whoever is in the middle
    const T = S.tgt;
    if (T) {
      const to = _a.subV(T.pos, pl.pos).norm(); if (S.pt === T) turnTo(S.dir, S.prev, to, 1); S.pt = T; S.prev.copy(to);
      turnTo(S.dir, S.dir, to, Math.min(1 - Math.exp(-dt * (auto ? 11 : 5)), 600 * DEG * dt / Math.max(1e-3, Math.acos(clamp(S.dir.dot(to), -1, 1)))));   // (no faster than a head can turn)
    } else S.pt = null;
    // in the cockpit the neck has its limits
    if (CAM.mode === 1) {
      const v = _a.copy(S.dir).irot(pl.q), el = Math.max(Math.asin(clamp(v.y, -1, 1)), -42 * DEG); let az = Math.atan2(v.x, -v.z);
      if (Math.abs(az) > 158 * DEG && el < 62 * DEG) az = 158 * DEG * Math.sign(az);
      S.dir.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).rot(pl.q);
    }
    pl.hms = S.dir.norm(); pl.gaze = S.tgt; pl.head = true;
  },
  // the key for the next target: the seeker has gone to t (null: nobody in reach). Whoever is looking around looks there, too
  turned(t, now) {
    const S = this.look; if (t && S.on) { S.tgt = Game.me.gaze = t; S.push = 0; S.idle = 1; } AU.click(); HUD.nobody = t || !Game.me.curW() ? 0 : now; if (t) HUD.sk.hit = 0; if (t && UI.prefs.hintT) { UI.prefs.hintT = 0; UI.save(); }
  },
  // an enemy close by whom the eyes are resting on
  inView(pl) { let best = null, ba = 7 * DEG; for (const t of Game.planes) { if (!W.foe(pl, t) || t.pos.dist(pl.pos) > HMS.see || !W.detects(pl, t)) continue; const a = W.offAngle(pl, t, this.look.dir); if (a < ba) { ba = a; best = t; } } return best; },
  // the enemy the head turns to: the one being locked, else the nearest one in sight (those in front count a little more)
  nearestFoe(pl) {
    if (pl.lock.t) return pl.lock.t; let best = null, bs = 1e9;
    for (const t of Game.planes) {
      if (t === pl || !t.alive || t.wreck || (pl.team && t.team === pl.team) || !W.detects(pl, t)) continue;
      const s = t.pos.dist(pl.pos) * (1 + 0.4 * W.offAngle(pl, t)); if (s < bs) { bs = s; best = t; }
    }
    return best;
  },
  // world direction through a screen point (CSS px)
  cursorRay(x, y, out) {
    const nx = (x / R.cssW) * 2 - 1, ny = 1 - (y / R.cssH) * 2;
    const m = R.cam.ivp;
    const px = m[0] * nx + m[4] * ny + m[8] + m[12], py = m[1] * nx + m[5] * ny + m[9] + m[13], pz = m[2] * nx + m[6] * ny + m[10] + m[14], pw = m[3] * nx + m[7] * ny + m[11] + m[15];
    const dx = px / pw, dy = py / pw, dz = pz / pw, l = Math.hypot(dx, dy, dz) || 1;   // the matrix is relative to the camera
    // dead zone near the screen centre keeps the aircraft flying straight
    const cx = R.cssW / 2, cy = R.cssH * 0.47, dist = Math.hypot(x - cx, y - cy);
    if (dist < 18) { const f = Game.me.fwd(_c); return out.copy(f); }
    return out.set(dx / l, dy / l, dz / l);
  },
  initTouch() {
    this.touch = PHONES && TOUCH_ONLY; if (!this.touch) return;
    this.scheme = 'touch';
    const area = $('stickArea'), knob = $('stickKnob'), base = $('stickBase');
    if (!area) return;
    const S = this.stick;
    const grab = (id, x, y) => {
      AU.init(); S.on = true; S.id = id; S.ox = x; S.oy = y; S.x = 0; S.y = 0;
      base.style.left = (x - 60) + 'px'; base.style.top = (y - 60) + 'px'; base.hidden = false;
      knob.style.transform = 'translate(0px,0px)';
    };
    const drag = (x, y) => { S.x = clamp(x - S.ox, -60, 60); S.y = clamp(y - S.oy, -60, 60); knob.style.transform = `translate(${S.x}px,${S.y}px)`; };
    const drop = () => { S.on = false; S.x = S.y = 0; base.hidden = true; };
    const D = this.drag, eye = $('lookArea'), peek = (id, x, y) => { AU.init(); D.on = true; D.id = id; D.x = x; D.y = y; D.way = 0; };
    const swipe = (x, y) => { const k = UI.prefs.sens * 0.0056, dx = x - D.x, dy = y - D.y; D.x = x; D.y = y; D.way += Math.hypot(dx, dy); if (D.way < 9) return; D.left = 1.3; this.look.dx += dx * k; this.look.dy += dy * k * (UI.prefs.invert ? -1 : 1); };
    const holds = [];   // per hold button: release it unless its finger is still among these touches
    // Where the browser has touch events (phones, tablets) the stick belongs to the finger that was put down on it: every
    // event looks through the fingers on the screen for one whose touch began there, and a finger that is gone never holds
    // anything. The touch identifier only tells two fingers apart. Never test it for its sign or size: iPhones keep
    // counting it up, past the largest integer into the negative numbers.
    const useTouch = 'ontouchstart' in window;
    const find = (list, id) => { for (let i = 0; i < list.length; i++) if (list[i].identifier === id) return list[i]; return null; };
    if (useTouch) {
      const finger = (touches, el, K) => { let any = null; for (let i = 0; i < touches.length; i++) { const t = touches[i]; if (!el.contains(t.target)) continue; if (K.on && t.identifier === K.id) return t; any = any || t; } return any; };
      // (a movement is never a new touch, so then it is the same finger whatever its number)
      const follow = e => {
        const t = finger(e.touches, area, S), q = finger(e.touches, eye, D), same = (f, K) => K.on && (f.identifier === K.id || e.type === 'touchmove');
        if (!t) { if (S.on) drop(); } else if (same(t, S)) { S.id = t.identifier; drag(t.clientX, t.clientY); } else grab(t.identifier, t.clientX, t.clientY);
        // free part of the right half: a finger dragged here turns the head
        if (!q) D.on = false; else if (same(q, D)) { D.id = q.identifier; swipe(q.clientX, q.clientY); } else peek(q.identifier, q.clientX, q.clientY);
      };
      for (const el of [area, eye]) el.addEventListener('touchstart', e => { e.preventDefault(); follow(e); }, { passive: false });
      // a finger may slide off the area it was put down on, so moves and releases are followed on the whole page
      window.addEventListener('touchmove', follow, { passive: true });
      const lift = e => { follow(e); for (const h of holds) h(e.touches); };
      // touchend also counts as a user gesture on iOS: a good moment to resume sound after an interruption
      window.addEventListener('touchend', e => { if (Game.active) AU.init(); lift(e); }); window.addEventListener('touchcancel', lift);
    } else {
      area.addEventListener('pointerdown', e => {
        if (S.on) return;
        area.setPointerCapture(e.pointerId); grab(e.pointerId, e.clientX, e.clientY);
      });
      const move = e => { if (S.on && e.pointerId === S.id) drag(e.clientX, e.clientY); };
      const end = e => { if (e.pointerId === S.id) drop(); };
      area.addEventListener('pointermove', move); area.addEventListener('pointerup', end); area.addEventListener('pointercancel', end);
      area.addEventListener('lostpointercapture', end);
      eye.addEventListener('pointerdown', e => { if (D.on) return; eye.setPointerCapture(e.pointerId); peek(e.pointerId, e.clientX, e.clientY); });
      eye.addEventListener('pointermove', e => { if (D.on && e.pointerId === D.id) swipe(e.clientX, e.clientY); });
      for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) eye.addEventListener(k, e => { if (e.pointerId === D.id) D.on = false; });
    }
    const hold = (id, on, off) => { const el = $(id); if (!el) return;
      const press = () => { AU.init(); el.classList.add('on'); on(); }, up = () => { el.classList.remove('on'); if (off) off(); };
      if (useTouch) {
        let tid = null;
        el.addEventListener('touchstart', e => { e.preventDefault(); if (tid !== null) return; tid = e.changedTouches[0].identifier; press(); }, { passive: false });
        holds.push(touches => { if (tid !== null && !find(touches, tid)) { tid = null; up(); } });
      } else {
        el.addEventListener('pointerdown', e => { e.preventDefault(); el.setPointerCapture(e.pointerId); press(); });
        el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('lostpointercapture', up);
      } };
    hold('tGun', () => { this.tGun = true; }, () => { this.tGun = false; });
    hold('tMsl', () => { if (Game.me) Game.me.ctrl.msl = true; });
    hold('tFlare', () => { if (Game.me) Game.me.ctrl.flare = true; });
    hold('tSwap', () => { if (Game.me) Game.me.ctrl.swap = true; });
    hold('tAB', () => { this.tAB = true; }, () => { this.tAB = false; });
    hold('tView', () => CAM.toggle());
    hold('tHms', () => { this.drag.left = 0; this.setHms(!this.tHms); });
    const thr = $('tThr');
    if (thr) thr.addEventListener('input', () => { this.thrT = clamp(Number(thr.value) / 100, 0.15, 1); });
  },
};

// turns `out` by a part k of the rotation that takes direction a to direction b
const _t1 = new V3(), _t2 = new V3(), _t3 = new V3(), _tq = new Q();
function turnTo(out, a, b, k) {
  const an = Math.acos(clamp(a.dot(b), -1, 1)); if (an < 1e-6) return out;
  const x = _t1.crossV(a, b), l = x.len(); if (l > 1e-5) x.scale(1 / l); else x.set(0, 1, 0);
  return out.rot(_tq.axisAngle(x.x, x.y, x.z, an * k)).norm();
}

const CAM = {
  mode: 0, pos: new V3(0, 300, 0), q: new Q(), shakeA: 0, upS: new V3(0, 1, 0), fov: 66, deadT: 0, deadA: 0, low: 0,
  intro: 0,   // 1 ... 0: just taken off, the camera comes in from further away
  // The usual view (nq, np) is worked out all the time; while the pilot looks around, a second one (fq: orientation, in the
  // cockpit relative to the airframe; fo: place of the camera seen from the aircraft, in the camera's own axes) takes over,
  // and mix runs from 1 back to 0 when they look ahead again. vd: direction of view; at: aircraft at the last frame
  // kq: the picture while the keys steer; it follows a loop over the top and turns upright again gently (tilt: not there yet)
  kq: new Q(), tilt: false, byKeys: false,
  nq: new Q(), np: new V3(), fq: new Q(), fo: new V3(), head: new Q(), mix: 0, wasFree: false, wasIn: false, vd: new V3(0, 0, -1), at: new V3(),
  // how far behind the aircraft the camera flies and how high above it: [a, b, c, d] = a radii of the model + b metres, c radii + d metres.
  // UI.prefs.dist: 0 near, 1 in between, 2 far (what it came to at usual speeds until 2026-12-25). far: distance at the moment; pull: part added by speed and thrust
  // ow: place of the camera behind the aircraft, in the camera's own axes; sw: the part of it that comes from a turn; own: were they used for the last picture
  ow: new V3(), sw: new V3(), own: false,
  SEAT: [[1.45, 6, 0.36, 2.4], [1.65, 12.5, 0.41, 2.4], [1.9, 20, 0.46, 2.4]], far: 20, pull: 0,
  toggle() { this.mode = (this.mode + 1) % 2; UI.toast(this.mode ? '座艙視角' : '追蹤視角'); },
  shake(a) { if (!UI.prefs.reduceMotion) this.shakeA = Math.min(1.5, this.shakeA + a); },
  // a new aircraft: fly straight on, not towards the last aim point of the old one
  reset() { const pl = Game.view; if (!pl) return; Input.syncAim(); Keys.reset(); Keys.takeOver(pl); this.tilt = this.byKeys = this.own = false; this.q.copy(pl.q); this.nq.copy(pl.q); this.upS.set(0, 1, 0); this.mix = 0; this.intro = UI.prefs.reduceMotion || window.__DF_TEST__ && !window.__INTRO__ ? 0 : 1; this.wasFree = Input.look.on = false; this.head.ident(); this.at.copy(pl.pos); this.place(pl, 1, 1 / 60); },
  // points an orientation along v (unit) by the shortest way and lets it roll back upright. Nothing flips when v passes
  // straight overhead: the picture just turns round gently afterwards
  aim(q, v, dt) {
    const f = _t2.set(0, 0, -1).rot(q), a = Math.acos(clamp(f.dot(v), -1, 1));
    if (a > 1e-6) { const x = _t1.crossV(f, v), l = x.len(); if (l > 1e-5) x.scale(1 / l); else x.set(0, 1, 0).rot(q); q.premul(_tq.axisAngle(x.x, x.y, x.z, a)).norm(); }
    const c = Math.sqrt(Math.max(0, 1 - v.y * v.y)); if (c < 0.02) return;
    const u = _t2.set(0, 1, 0).rot(q), w = _t3.set(-v.x * v.y, 1 - v.y * v.y, -v.z * v.y).scale(1 / c), r = Math.atan2(_t1.crossV(u, w).dot(v), u.dot(w));
    const m = 220 * DEG * dt; q.premul(_tq.axisAngle(v.x, v.y, v.z, clamp(r * (1 - Math.exp(-dt * 8 * smooth(0.1, 0.6, c))), -m, m))).norm();
  },
  // which way is up for a camera that looks along d: the vertical, or while the picture is tilted (in a loop) what is up in the picture
  upFor(d, dt) {
    this.aim(this.kq, d, dt); const u = this.upS.set(0, 1, 0).rot(this.kq), c = Math.sqrt(Math.max(0, 1 - d.y * d.y)), i = c > 1e-3 ? u.y / c : 0; this.tilt = i < 0.9995;
    return u.lerp(_d.set(0, 1, 0), smooth(0.97, 0.9995, i) * smooth(0.15, 0.4, c)).norm();
  },
  place(pl, k, dt) {
    const own = pl.alive && pl === Game.me, free = own && Input.look.on, inside = this.mode === 1 && own, moved = inside !== this.wasIn; if (moved) k = 1;
    const back = Input.keys.KeyC && !free, ease = r => 1 - Math.exp(-dt * r);
    // the distance is the same at every speed and frame rate; with speed and afterburner the aircraft only draws ahead a little
    const rad = pl.model.radius, S = this.SEAT[UI.prefs.dist] || this.SEAT[0], fast = pl.alive ? 0.08 * clamp((pl.speed - pl.perf.vc) / (pl.perf.vab - pl.perf.vc), 0, 1) + (pl.abOn ? 0.07 : 0) : 0; this.pull += (fast - this.pull) * (k === 1 ? 1 : ease(1.6));
    const D = this.far = (rad * S[0] + S[1] + Math.max(0, pl.def.span - 1.35 * rad) * 0.6) * (1 + this.pull), H = rad * S[2] + S[3];
    this.back = !!back; this.mix = free ? 1 : moved ? 0 : Math.max(0, this.mix - dt / 0.36); const w = smooth(0, 1, this.mix);
    if (free && (moved || !this.wasFree)) { this.fo.copy(this.pos).sub(this.at).irot(this.q); if (!inside) this.fq.copy(this.q); else if (moved) this.fq.ident(); else this.fq.copy(this.head); }   // starts from the picture on the screen
    this.wasFree = free; this.wasIn = inside; const nq = this.nq, np = this.np;
    if (inside) {
      // the pilot's head: pushed about by the G load, turning towards where the mouse points
      const e = EYE[pl.def.id] || EYE.f16, L = Cockpit.look, sw = Cockpit.sway, calm = UI.prefs.reduceMotion ? 0.3 : 1; let ty = 0, tp = -4 * DEG;
      if (Input.dev === 'keys') tp += 0.13 * Math.max(0, pl.ctrl.pitch);   // into the turn
      else if (Input.locked) { const v = _a.copy(Input.aimDir).irot(pl.q); ty = clamp(Math.atan2(v.x, -v.z) * 0.5, -1, 1); tp += clamp(Math.asin(clamp(v.y, -1, 1)) * 0.5, -0.3, 0.7); }
      if (back) { ty = 2.75; tp = 0.12; } const kl = ease(back || Math.abs(L.y) > 1.2 ? 11 : 6); L.y += (ty - L.y) * kl; L.p += (tp - L.p) * kl;
      if (free) this.aim(this.fq, _a.copy(Input.look.dir).irot(pl.q), dt);
      this.head.copy(_q.axisAngle(0, 1, 0, -L.y).mul(_q2.axisAngle(1, 0, 0, L.p))); if (w > 0) this.head.slerp(this.fq, w);
      const kg = ease(7), v = _a.set(0, 0, -1).rot(this.head); sw.x += (clamp(-pl.rate.z * 0.007, -0.025, 0.025) * calm + v.x * 0.05 - sw.x) * kg; sw.y += (clamp(-(pl.g - 1) * 0.0065, -0.045, 0.03) * calm - sw.y) * kg; sw.z += ((pl.abOn ? 0.018 : 0) * calm - (1 + v.z) * 0.03 - sw.z) * kg;
      this.q.copy(pl.q).mul(this.head);
      this.pos.set(e[0] + sw.x, e[1] + sw.y, e[2] + sw.z).rot(pl.q).add(pl.pos);
    } else {
      const keys = own && Input.dev === 'keys', easy = keys && UI.prefs.kmode === 'easy' && !back;
      if (easy || (Input.locked && own && !keys && !back)) {
        // it looks where the pilot wants to go: the mouse sets this direction; with the keys it is the nose, and a little of the turn to come
        const d = Input.aimDir;
        if (easy) { if (!this.byKeys) this.kq.lookDir(Keys.dir, _c.set(0, 1, 0)); Keys.look(pl, dt, this.kq); d.copy(Keys.dir); }
        else { const cp = Math.cos(Input.aimPitch); d.set(-Math.sin(Input.aimYaw) * cp, Math.sin(Input.aimPitch), -Math.cos(Input.aimYaw) * cp); }
        if (easy || this.tilt) this.upFor(d, dt); else this.upS.set(0, 1, 0);
        // The picture turns exactly as far as the mouse and at the same moment: its direction depends on nothing else (a little below d, because the camera sits higher).
        // The aircraft keeps its place in the picture and turns underneath
        const dy = this.upS.dot(d), v = _b.copy(this.upS).addS(d, -dy).norm(), D0 = D / (1 + this.pull), tip = Math.atan(H / (D0 + 120)); nq.lookDir(_c.copy(d).scale(Math.cos(tip)).addS(v, -Math.sin(tip)), this.upS);
        // banked, one wing points up: the camera rises until it no longer covers the middle of the picture. In a turn the aircraft moves aside, to where it is flying
        const wing = Math.abs(pl.right(_c).dot(this.upS)) * pl.def.span / 2, lift = clamp(wing * (D + 120) / 120 + 0.4, H, H * 1.4), aside = _c.copy(pl.vel).addS(d, -pl.vel.dot(d)).scale(-0.028), a = aside.len(); if (a > D * 0.28) aside.scale(D * 0.28 / a);
        const o = _a.copy(d).scale(-D).addS(this.upS, lift).irot(nq), ow = this.ow, s = this.sw; aside.irot(nq);
        if (!this.own && k !== 1) { ow.copy(np).sub(this.at).irot(nq); s.set(0, 0, 0); } else s.lerp(aside, k === 1 ? 1 : ease(6)); ow.lerp(o, k); np.copy(ow).add(s).rot(nq).add(pl.pos); this.own = true;
      } else {
        this.own = false;
        _q2.copy(pl.q); if (back) _q2.mul(_q.axisAngle(0, 1, 0, Math.PI));
        nq.slerp(_q2, moved ? 1 : clamp(dt * 6.5, 0, 1));
        if (own && !back) np.sub(this.at).lerp(_a.set(0, H, D).rot(nq), k).add(pl.pos); else np.set(0, H, D).rot(nq).add(pl.pos);
        if (back) nq.copy(_q2);
      }
      this.byKeys = easy;
      if (free) { this.aim(this.fq, Input.look.dir, dt); this.fo.lerp(_c.set(0, H, D), ease(9)); }   // round the aircraft, which stays below the middle of the picture
      const o = _a.copy(np).sub(pl.pos).irot(nq).lerp(this.fo, w);
      this.q.copy(nq).slerp(this.fq, w); this.pos.copy(o.rot(this.q)).add(pl.pos);
    }
    this.vd.set(0, 0, -1).rot(this.q); this.at.copy(pl.pos);
  },
  update(dt, now) {
    const G = Game, pl = G.view;
    if (!pl) return;
    if (G.me && !G.me.alive) {
      // shot down: from where it is, the camera draws back, slowly goes round the falling aircraft and keeps looking at it
      const p = G.me.pos; if (!this.deadT) { if (this.wasIn) this.pos.copy(p).add(_a.set(0, 7, 26).rot(this.q)); this.deadA = Math.atan2(this.pos.z - p.z, this.pos.x - p.x); this.intro = 0; }
      this.deadT += dt; const a = this.deadA + this.deadT * 0.17, r = 60 + Math.min(this.deadT, 4) * 25, e = 1 - Math.exp(-dt * 7);
      this.pos.lerp(_a.set(p.x + Math.cos(a) * r, p.y + 25 + Math.min(this.deadT, 9) * 6, p.z + Math.sin(a) * r), 1 - Math.exp(-dt * 2.2));
      this.q.slerp(_q.lookDir(_b.copy(p).sub(this.pos).norm(), _c.set(0, 1, 0)), e); this.low += (0.1 - this.low) * (1 - Math.exp(-dt * 2.5));   // (the panel to choose from covers the bottom of the picture)
    } else {
      this.deadT = this.low = 0;
      this.place(pl, 1 - Math.exp(-dt * 14), dt);
      if (this.intro > 0) { this.intro = Math.max(0, this.intro - dt / 1.15); if (this.mode !== 1) { const e = this.intro * this.intro * (3 - 2 * this.intro); this.pos.sub(pl.pos).scale(1 + 70 * e / this.far).add(_a.set(0, 5 * e, 0)).add(pl.pos); } }
    }
    // ground clamp
    const g = WORLD.groundAt(this.pos.x, this.pos.z) + 3;
    if (this.pos.y < g) this.pos.y = g;
    if (this.shakeA > 0.001) {
      const s = this.shakeA * (this.mode === 1 || !pl.alive ? 0.6 : 0.015 * this.far);
      this.pos.x += rnd(-s, s); this.pos.y += rnd(-s, s); this.pos.z += rnd(-s, s);
      this.shakeA *= Math.exp(-dt * 5);
    }
    const sp = pl.alive ? clamp((pl.speed - pl.perf.vc) / (pl.perf.vab - pl.perf.vc), 0, 1) : 0;
    const wantFov = this.mode === 1 && pl.alive ? 58 : 64 + sp * 8 + (pl.alive && pl.abOn ? 3 : 0);
    this.fov += (wantFov - this.fov) * clamp(dt * 2, 0, 1);
    const C = R.cam; C.pos.copy(this.pos); C.q.copy(this.q); C.fov = this.fov * DEG; C.near = this.mode === 1 ? 0.8 : 1.2; C.far = 70000; C.ox = 0; C.oy = -this.low * R.cssH;
  },
};
