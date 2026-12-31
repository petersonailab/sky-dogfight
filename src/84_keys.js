// ===================== flying with the keyboard =====================
// W A S D, and the arrow keys as well if UI.prefs.karr is set (usually those turn the head, see Input.updateLook). What they do is set in UI.prefs.kmode:
//   easy   left / right = turn there: rudder at once, the wings go over by themselves and the stick comes back; the climb angle is kept.
//          down (S) = nose up, up (W) = nose down (UI.prefs.kinv: the other way round). Let go and the turn ends, the wings come level
//          and the nose stays where it points
//   stick  left / right = roll, up / down = stick forward / back, as in a simulator; the picture rolls with the aircraft
//   old    the arrow keys are the stick, A / D the rudder and W / S the throttle (for those who steer with the mouse)
// The keys and the mouse can be used in turn: whichever moved last is in charge (Input.dev).
const Keys = {
  x: 0, y: 0, tHeld: 0, pHeld: 0, hold: new V3(), move: new V3(), holding: false, climb: 0, turning: false, aid: null,
  dir: new V3(0, 0, -1), nose: new V3(0, 0, -1), lx: 0, ly: 0,   // where the camera looks (easy), the nose at the last picture, how far it looks into the turn
  codes: { KeyA: 1, KeyD: 1, KeyW: 1, KeyS: 1, ArrowLeft: 1, ArrowRight: 1, ArrowUp: 1, ArrowDown: 1 },
  // is this one of the keys that steer?
  steers(code) { return !!this.codes[code] && (UI.prefs.kmode === 'old' ? code[0] === 'A' : code[0] === 'K' || UI.prefs.karr); },
  reset() { this.x = this.y = this.tHeld = this.pHeld = 0; this.move.set(0, 0, 0); this.holding = this.turning = false; this.aid = null; },
  // the keys take over: the camera goes on from where it looks (from) towards the nose
  takeOver(pl, from) { this.reset(); this.nose.set(0, 0, -1).rot(pl.q); this.dir.copy(from || this.nose); this.lx = this.ly = 0; },
  // what is pressed at the moment (d: Input): x right, y nose up
  read(d) {
    const old = UI.prefs.kmode === 'old', arr = old || UI.prefs.karr, up = UI.prefs.kinv ? 1 : -1, k = (a, b) => ((arr && d.on(a)) || (!old && d.on(b)) ? 1 : 0);
    this.x = k('ArrowRight', 'KeyD') - k('ArrowLeft', 'KeyA'); this.y = (k('ArrowUp', 'KeyW') - k('ArrowDown', 'KeyS')) * up;
  },
  // roll command that brings the bank to where it should be, err to go (radians, + = further right), without swinging past it
  bank(pl, err, dt) {
    const P = pl.perf, lag = 1 / (P.resp * 1.5), T = Math.max(0.13, dt * 1.6 + lag * 0.55); return clamp((err - pl.rate.z * lag * 0.75) / T / P.roll, -1, 1);
  },
  easy(pl, x, y, c, dt) {
    const P = pl.perf, f = pl.fwd(_a), fx = f.x, fy = f.y, fz = f.z, r = pl.right(_b), ry = r.y, uy = pl.up(_c).y, flat = Math.sqrt(Math.max(0, 1 - fy * fy));
    // a tap is a small correction, a held key means all of it
    this.tHeld = x ? this.tHeld + dt : 0; this.pHeld = y ? this.pHeld + dt : 0;
    const px = x, py = y * lerp(0.45, 1, clamp(this.pHeld / 0.28, 0, 1)), W = Math.max(0.05, pl.turnRate(pl.speed) * (pl.gScale || 1)), phi = Math.atan2(-ry, uy), steep = 1 - smooth(0.24, 0.5, flat);   // phi: bank, + = right wing down
    const level = -phi;
    if (!x && !y) {
      this.turning = false; const lag = 1 / (P.resp * 1.05);
      if (!this.holding) { this.holding = true; const u = pl.up(_c), l = lag * 0.6; this.hold.set(fx, fy, fz).addS(u, pl.rate.x * l).addS(pl.right(_b), pl.rate.y * l).norm(); }   // a little ahead of the nose: the stick is pushed for a moment, so that the turn stops at once
      const h = this.hold; if (pl.speed < P.vs * 1.12) h.lerp(_d.copy(pl.vel).norm(), 1 - Math.exp(-dt * 1.2)).norm();   // too slow to keep the nose up
      this.assist(pl, h, dt);
      const e = _d.copy(h).irot(pl.q), m = _e.copy(this.move).irot(pl.q), g = Math.min(9, 0.55 / Math.max(dt, 0.02)); c.pitch = clamp(e.y * g + m.y / W, -1, 1); c.yaw = clamp(e.x * g * 1.3 + m.x / P.yaw, -1, 1);   // (move: how fast the hand on the gun turns that direction)
      c.roll = this.bank(pl, level, dt) * smooth(0.05, 0.2, flat);
      return;
    }
    this.holding = false; this.aid = null; this.move.set(0, 0, 0);
    if (!x) { // straight up or down. Pulling goes on through the vertical: a loop
      this.turning = false; const lv = y > 0 ? smooth(0.1, 0.5, uy) * smooth(0.1, 0.35, flat) : smooth(0.1, 0.35, flat);
      c.roll = this.bank(pl, level, dt) * lv; c.yaw = 0;
      c.pitch = y > 0 ? py : py * smooth(-0.3, 0.3, uy) * smooth(-0.995, -0.94, fy); return;
    }
    // a turn. With the stick neutral the climb angle at its beginning is kept: a little less or more bank does it
    if (!this.turning || y) { this.turning = true; this.climb = clamp(Math.asin(clamp(fy, -1, 1)), -1.05, 1.05); }
    let goal; if (y > 0) goal = 48 * DEG; else if (y < 0) goal = 118 * DEG;
    else { const droop = 9.81 / Math.max(40, pl.speed) * 0.35, want = (this.climb - Math.asin(clamp(fy, -1, 1))) * 2.6 + droop; goal = Math.acos(clamp(want / W, -0.4, 0.55)); }
    goal *= x; let err = wrapPi(goal - phi); const al = Math.cos(err);
    // straight up or down there is no left and right bank: roll there and pull
    c.roll = lerp(this.bank(pl, err, dt), x * 0.8, steep);
    c.pitch = lerp(Math.max(smooth(0.25, 0.85, al), y > 0 ? 0.55 * Math.abs(py) : 0), y < 0 ? -0.4 : 1, steep);
    c.yaw = x * (1 - smooth(0.35, 0.95, Math.abs(Math.sin(phi)))) * (uy > 0 ? 1 : 0);
  },
  // a hand on the stick for the gun: with an enemy in range and the nose nearly on the lead point, it follows that point by itself
  assist(pl, h, dt) {
    const T = UI.prefs.kaid !== false && Game.canFight() && pl === Game.me ? HUD.gunTarget(pl) : null, d = T ? pl.pos.dist(T.pos) : 0, m = this.move; if (!T || d > 1300 || d < 60) { this.aid = null; m.set(0, 0, 0); return; }
    const to = _e.copy(T.pos).addS(_d.subV(T.vel, pl.vel), d / (pl.st.bullet || 1000)).sub(pl.pos).norm(), off = Math.acos(clamp(to.dot(h), -1, 1)), k = smooth(5.5 * DEG, 3 * DEG, off);
    if (this.aid && this.aid.t === T && k > 0) { m.lerp(_d.subV(to, this.aid.p).scale(k / dt), 1 - Math.exp(-dt * 12)); if (m.len() > 0.35) m.scale(0.35 / m.len()); turnTo(h, this.aid.p, to, k); } else m.set(0, 0, 0);
    this.aid = this.aid && this.aid.t === T ? this.aid : { t: T, p: new V3() }; this.aid.p.copy(to);
    if (k > 0) { const o = Math.acos(clamp(to.dot(h), -1, 1)), step = Math.min(o, (3.4 * DEG * k + o * 0.9 * k) * dt); if (o > 1e-5) turnTo(h, h, to, step / o); }
  },
  // the camera of the easy way: it goes along with the nose and turns a little further into the turn the moment a key is pressed
  look(pl, dt, q) {
    const f = pl.fwd(_a), d = this.dir, s = 1 - Math.exp(-dt * 16), up = (h, w) => w * DEG * lerp(0.35, 1, clamp(h / 0.35, 0, 1)); turnTo(d, this.nose, f, 1); this.nose.copy(f);
    this.lx += (this.x * up(this.tHeld, 9) - this.lx) * s; this.ly += (this.y * up(this.pHeld, 6) - this.ly) * s;
    const g = _b.copy(f).addS(_c.set(1, 0, 0).rot(q), this.lx).addS(_c.set(0, 1, 0).rot(q), this.ly).norm(); return turnTo(d, d, g, 1 - Math.exp(-dt * 6.5));
  },
  stick(pl, x, y, c) {
    c.pitch = y; c.roll = x; c.yaw = 0; this.holding = this.turning = false; const r = pl.right(_a); if (!x && Math.abs(r.y) < 0.5 && !y) c.roll = clamp(r.y * 1.2, -0.35, 0.35);
  },
};
