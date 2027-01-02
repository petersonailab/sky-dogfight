// ===================== aircraft entity: physics, steering, visuals =====================
const TEAM_COL = ['#c9cdd0', '#3f86ea', '#e5484d'];
const TEAM_NAME = ['', '藍隊', '紅隊'];
const _a = new V3(), _b = new V3(), _c = new V3(), _d = new V3(), _e = new V3(), _q = new Q(), _q2 = new Q();
const LAT = 0.06; // assumed one-way latency for remote extrapolation (s)
// Weapon bays (types with `bays`, the F-22). A missile that is fired waits inside until the doors of its bay are open: open, shut: s the
// doors need, out: s from the trigger until the missile leaves, stay: s the doors stay open after that (longer when more follow).
// Bays: 0, 1 = left and right half of the main bay under the belly, 2, 3 = the narrow ones beside the air intakes, left and right.
const BAY = { open: 0.27, out: 0.33, stay: 0.8, shut: 0.55 };

class Plane {
  constructor(o) {
    this.key = o.key; this.owner = o.owner; this.idx = o.idx || 0;
    this.local = !!o.local; this.bot = !!o.bot; this.isMe = !!o.isMe;
    this.name = cleanName(o.name) || '無名'; this.color = okColor(o.color); this.team = o.team || 0;
    this.pos = new V3(0, 1500, 0); this.q = new Q(); this.vel = new V3(0, 0, -200); this.speed = 200;
    this.rate = new V3();
    this.ctrl = { pitch: 0, roll: 0, yaw: 0, thr: 0.85, ab: false, gun: false, msl: false, flare: false, swap: false, next: false };
    this.alive = false; this.hp = 100; this.kills = 0; this.deaths = 0;
    this.ammo = 0; this.gunT = 0; this.mslCd = 0; this.gunIdle = 0; this.heat = 0; this.gunLock = 0; this.spin = 0;
    this.mR = 0; this.mI = 0; this.reloadR = 0; this.reloadI = 0; this.wsel = 'rad';
    this.flareCdT = 0; this.flareT = 0; this.abFuel = 0; this.abLock = false; this.abOn = false;
    this.lock = W.newLock(); // what the seeker of the chosen missile is doing
    this.salvo = null; // flares still to be thrown
    this.evaded = -1e9; // when a missile last lost this aircraft (only kept for the player)
    this.hms = this.gaze = null; this.head = false; // where the seeker is to look (unit vector; null: straight ahead): where the pilot's eyes point (head: they look around), or where the mouse does; and the aircraft the head turns to by itself
    this.rLockKey = ''; this.rLockState = 0; // what a REMOTE aircraft reports it is locking (for warnings)
    this.lat = LAT;
    this.lastHitBy = null; this.lastHitT = -1e9; this.invUntil = 0; this.respawnAt = 0; this.g = 1; this.flash = 0;
    this.firing = false; this.gunSide = 0; this.slotNext = 0;
    this.sweep = 20; this.propA = 0;
    this.wreck = null;
    this.snapT = 0; this.snapPos = new V3(); this.snapVel = new V3(); this.snapQ = new Q(); this.angVel = new V3(); this.corr = new V3(); this.lastSeen = 0; this.hasSnap = false;
    this.modelM = M4.create(); this.bones = new Float32Array(IDENT_BONES);
    this.hdBones = new Float32Array(IDENT_BONES); this.bay = [0, 0, 0, 0]; this.bayT = [0, 0, 0, 0]; this.bayV = [0, 0, 0, 0]; this.bayI = 0; this.baySide = -1; // weapon bays: how far open (0..1), s until they close, speed of the doors; the last one used and the side the bay camera looks at
    this.cs = new V3();
    this.accent = new Float32Array(3); this.look = { paint: null, accent: this.accent, firedR: 0, firedI: 0, bones: this.bones, hdBones: this.hdBones, bonesP: new Float32Array(IDENT_BONES), hdBonesP: new Float32Array(IDENT_BONES), flash: 0 };
    this.mslLook = { accent: ONE3, firedR: 0, firedI: 0, hdBones: null, flash: 0 }; this.si = null; this.siOf = null;
    this.trails = []; this.smoke = null; this.smokeT = 0; this.vapT = 0; this.hd = null; this.vm = null; this.sunK = 1; this.cl = { d: 400, sun: 1 };
    this.abK = 0; this.abT = 9; this.flSeed = Math.random() * 60; // afterburner flame 0..1 (eased), seconds since it was lit, flicker phase
    this.brake = 0; this.nozC = 0.35; this.nozHeat = 0; this.look.nozK = new Float32Array([0.35, 0, 0.35, 0]); this.look.nozV = new Float32Array(8); this.look.heat = 0; // exhaust nozzles: closed 0..1, turned; as they were in the last picture (V: the same for nozzles that swivel). How hot the metal inside is
    this.setAircraft(o.ac || AC_DEFS[0]);
  }
  setAircraft(def) {
    this.def = def; this.st = def.st; this.perf = perfOf(def); this.model = acModel(def);
    this.hd = HD.get(def.id); this.vm = this.hd ? this.hd.vm : this.model; this.si = this.siOf = null;   // nothing of the former type may be left: the new one can be drawn and fired from before the next visual()
    this.bones.set(IDENT_BONES); this.hdBones.set(IDENT_BONES); this.bay.fill(0); this.bayT.fill(0);
    if (this.wsel === 'rad' && !def.wR) this.wsel = 'ir';
    if (this.wsel === 'ir' && !def.wI) this.wsel = 'rad';
    this.hitR = clamp((def.hitL || this.model.length) * 0.42, 4.5, 9.5);
    this.look.paint = this.model.paint; this.updateAccent();
  }
  updateAccent() { this.accent.set(hexRGB(this.team ? TEAM_COL[this.team] : this.color)); }
  fwd(o) { return o.set(0, 0, -1).rot(this.q); }
  up(o) { return o.set(0, 1, 0).rot(this.q); }
  right(o) { return o.set(1, 0, 0).rot(this.q); }
  invuln(now) { return now < this.invUntil; }
  spawn(pos, q, now) {
    const st = this.st, P = this.perf, d = this.def;
    this.pos.copy(pos); this.q.copy(q); this.speed = Math.min(P.vmax, P.vc);
    this.fwd(this.vel).scale(this.speed);
    this.hp = st.hp; this.alive = true; this.wreck = null; this.ammo = st.ammo || 0; this.heat = 0; this.gunLock = 0; this.spin = 0;
    this.mR = d.wR ? d.wR.n : 0; this.mI = d.wI ? d.wI.n : 0; this.reloadR = 0; this.reloadI = 0;
    if (!this.curW()) this.wsel = d.wR ? 'rad' : 'ir';
    this.flareCdT = 0; this.flareT = 0; this.abFuel = P.abFuel; this.abLock = false; this.abOn = false; this.abK = 0;
    W.unlock(this.lock); this.lock.again = 0; this.hms = this.gaze = null; this.head = false; this.salvo = null; this.invUntil = now + 3000; this.rate.set(0, 0, 0);
    this.ctrl.thr = 0.85; this.ctrl.ab = false; this.lastHitBy = null; this.lastHitT = -1e9; this.g = 1; this.flash = 0;
    this.gunIdle = 0; this.firing = false;
    this.hasSnap = false; this.corr.set(0, 0, 0); this.bay.fill(0); this.bayT.fill(0); this.cut(); this.fresh = true;
  }
  // a jump to another place: the ribbons of smoke and vapour end where they are
  cut() { for (const t of this.trails) if (t) t.live = false; this.trails.length = 0; if (this.smoke) { this.smoke.live = false; this.smoke = null; } }
  // selected missile type: { m: MISSILES entry, n: capacity } or null
  curW() { return this.wsel === 'ir' ? this.def.wI : this.def.wR; }
  mslLeft(type) { return type === 'ir' ? this.mI : this.mR; }
  // pitch-rate capability (rad/s) at speed v: best inside the corner band, falling to the high-speed rate at top speed
  turnRate(v) {
    const P = this.perf;
    if (v >= P.lo && v <= P.hi) return P.wb;
    if (v > P.hi) return lerp(P.wb, P.wh, clamp((v - P.hi) / Math.max(1, P.vab - P.hi), 0, 1));
    if (v >= P.vs) return lerp(P.wb * 0.45, P.wb, (v - P.vs) / Math.max(1, P.lo - P.vs));
    return P.wb * 0.45 * Math.max(0.3, v / P.vs);
  }
  // ---------- local flight model ----------
  // Arcade model driven by the aircraft table: the speed is pulled toward a target that depends on
  // throttle/afterburner, climb or dive angle and how hard the aircraft is turning.
  physics(dt) {
    const P = this.perf, c = this.ctrl;
    const v = this.speed;
    // afterburner fuel: burns while lit, refills when off; an empty tank locks it out until 25 % is back
    if (c.ab && !this.abLock && this.abFuel > 0) {
      this.abOn = true; this.abFuel = Math.max(0, this.abFuel - dt);
      if (this.abFuel <= 0) this.abLock = true;
    } else {
      this.abOn = false;
      this.abFuel = Math.min(P.abFuel, this.abFuel + dt * P.abFuel / P.abRegen);
      if (this.abLock && this.abFuel >= P.abFuel * 0.25) this.abLock = false;
    }
    // rotation
    const W = this.turnRate(v) * (this.gScale || 1);
    let rollEff = v < P.vs * 1.2 ? lerp(0.45, 1, clamp((v - P.vs * 0.6) / (P.vs * 0.6), 0, 1)) : 1;
    if (this.st.rollHi && v > P.vab * 0.72) rollEff *= lerp(1, this.st.rollHi, clamp((v - P.vab * 0.72) / (P.vab * 0.28), 0, 1));
    const tp = c.pitch >= 0 ? c.pitch * W : c.pitch * W * 0.7;
    const tr = c.roll * P.roll * rollEff, ty = c.yaw * P.yaw * clamp(v / P.vs, 0.35, 1);
    const k = 1 - Math.exp(-dt * P.resp * 1.05), kr = 1 - Math.exp(-dt * P.resp * 1.5);
    this.rate.x += (tp - this.rate.x) * k; this.rate.y += (ty - this.rate.y) * k; this.rate.z += (tr - this.rate.z) * kr;
    _q.fromRotVec(this.rate.x * dt, -this.rate.y * dt, -this.rate.z * dt);
    this.q.mul(_q).norm();
    const f = this.fwd(_a), up = this.up(_b);
    // speed target
    const sinT = clamp(f.y, -1, 1), thrN = clamp((c.thr - 0.15) / 0.85, 0, 1);
    let vt = this.abOn ? P.vab : lerp(P.vs * 1.2, P.vmax, thrN);
    if (sinT > 0) { const cap = this.abOn ? P.vcl : P.vcl * P.milClimb; vt = lerp(vt, Math.min(vt, cap), Math.pow(sinT, 0.85)); }
    else if (sinT < 0) vt = lerp(vt, Math.max(vt, P.vab * 1.08), Math.pow(-sinT, 1.2));
    vt *= HIGH.at(this.pos.y);   // straight on, climbing, diving: faster high up. A hard turn slows down to the same speed as below, so that it stays as tight
    const pull = W > 1e-3 ? clamp(Math.abs(this.rate.x) / W, 0, 1) : 0;
    if (pull > 0.02) { const cap = this.abOn ? P.vtab : P.vt; vt = lerp(vt, Math.min(vt, cap), Math.pow(pull, 1.4)); }
    vt *= HIGH.thin(this.pos.y);
    const ease = clamp(Math.abs(vt - v) / (0.06 * P.vab) + 0.12, 0, 1);
    let nv;
    if (v < vt) nv = Math.min(vt, v + ((this.abOn ? P.aab : P.acc * lerp(0.5, 1, thrN)) + 9.81 * Math.max(0, -sinT)) * ease * dt);
    else nv = Math.max(vt, v - (P.acc * 0.45 + 9.81 * Math.max(0, sinT) + P.acc * 0.85 * pull) * ease * dt);
    nv = Math.max(nv, 18);
    // flight path follows the nose; below stall speed gravity takes over
    const dir = _c.copy(this.vel); if (dir.lenSq() < 1) dir.copy(f); dir.norm();
    const align = clamp(nv / P.vs, 0.25, 1.8) * 2.5;
    dir.lerp(f, 1 - Math.exp(-align * dt)).norm();
    const lift = clamp(nv / (P.vs * 1.05), 0, 1) * Math.max(0, up.y);
    dir.y -= (9.81 / Math.max(nv, 30)) * (1 - lift) * dt;
    dir.norm();
    // weathervane: nose drifts toward the flight path (strong when stalled)
    const stall = 1 - clamp(nv / P.vs, 0, 1);
    const ax = _d.crossV(f, dir), s = ax.len();
    if (s > 1e-5) { const ang = Math.asin(Math.min(1, s)) * clamp((0.5 + stall * 2.5) * dt, 0, 1); _q2.axisAngle(ax.x / s, ax.y / s, ax.z / s, ang); this.q.premul(_q2).norm(); }
    this.vel.copy(dir).scale(nv); this.speed = nv;
    this.pos.addS(this.vel, dt);
    this.g = 1 + nv * this.rate.x / 9.81;
  }
  // ---------- remote extrapolation ----------
  applySnap(px, py, pz, qx, qy, qz, qw, vx, vy, vz, tLocal, tSend) {
    _q.set(qx, qy, qz, qw).norm();
    // turn rate from the sender's own timestamps (arrival times jitter on the internet)
    const dt = tSend !== undefined && this.snapSend !== undefined ? (tSend - this.snapSend) / 1000 : (tLocal - this.snapT) / 1000;
    this.snapSend = tSend;
    if (this.hasSnap && dt > 0.015 && dt < 1.2) {
      _q2.copy(this.snapQ).conj().premul(_q);
      if (_q2.w < 0) _q2.set(-_q2.x, -_q2.y, -_q2.z, -_q2.w);
      const sa = Math.hypot(_q2.x, _q2.y, _q2.z), ang = 2 * Math.atan2(sa, _q2.w);
      if (sa > 1e-6) this.angVel.set(_q2.x / sa * ang / dt, _q2.y / sa * ang / dt, _q2.z / sa * ang / dt);
      else this.angVel.set(0, 0, 0);
      if (this.angVel.len() > 6) this.angVel.scale(6 / this.angVel.len());
    } else this.angVel.set(0, 0, 0);
    const prev = _e.copy(this.pos), had = this.hasSnap;
    this.snapT = tLocal; this.snapPos.set(px, py, pz); this.snapVel.set(vx, vy, vz); this.snapQ.copy(_q); this.hasSnap = true;
    if (!had) { this.pos.set(px, py, pz); this.q.copy(_q); this.corr.set(0, 0, 0); }
    else {
      this.predict(tLocal, _d);
      this.corr.subV(prev, _d);
      if (this.corr.len() > 250) { this.corr.set(0, 0, 0); if (this.corr.subV(prev, _d).len() > 2000) this.cut(); this.corr.set(0, 0, 0); }   // far away: a new round
    }
    this.vel.set(vx, vy, vz); this.speed = this.vel.len();
  }
  predict(now, out) {
    const age = clamp((now - this.snapT) / 1000 + this.lat, 0, 0.8);
    return out.copy(this.snapPos).addS(this.snapVel, age);
  }
  remoteUpdate(now, dt) {
    if (!this.hasSnap) return;
    this.corr.scale(Math.exp(-dt * 5));
    this.predict(now, this.pos).add(this.corr);
    const age = clamp((now - this.snapT) / 1000 + this.lat, 0, 0.5);
    _q.fromRotVec(this.angVel.x * age, this.angVel.y * age, this.angVel.z * age).mul(this.snapQ);
    this.q.slerp(_q, 1 - Math.exp(-dt * 16));
    // local-frame rates for control-surface animation and G estimate
    const lw = _a.copy(this.angVel).irot(this.q);
    this.rate.set(lw.x, -lw.y, -lw.z);
    this.g = 1 + this.speed * this.rate.x / 9.81;
  }
  // ---------- visuals ----------
  visual(dt, now) {
    const st = this.st, P = this.perf, m = this.model;
    this.hd = HD.get(this.def.id); this.vm = this.hd ? this.hd.vm : m;
    if (!this.hd && !HD.state[this.def.id] && !HD.off && (this.isMe || this.bigOnScreen(m.radius, GFX.hdPx))) HD.want(this.def.id, this.isMe);
    if (this.def.id === 'f14') { const tgt = clamp(lerp(20, 68, (this.speed - 150) / 170), 20, 68); this.sweep += (tgt - this.sweep) * Math.min(1, dt * 1.4); }
    // control-surface deflection: stick input for our own aircraft, measured turn rates for everyone else;
    // eased like a real actuator so the surfaces don't snap
    const cs = this.cs, ke = 1 - Math.exp(-dt * 16);
    cs.x += ((this.local ? this.ctrl.pitch : clamp(this.rate.x / P.wb, -1, 1)) - cs.x) * ke;
    cs.y += ((this.local ? this.ctrl.yaw : clamp(this.rate.y / P.yaw, -1, 1)) - cs.y) * ke;
    cs.z += ((this.local ? this.ctrl.roll : clamp(this.rate.z / P.roll, -1, 1)) - cs.z) * ke;
    this.propD = dt * (32 + 55 * (this.local ? this.ctrl.thr : 0.8)); this.propA = (this.propA + this.propD) % TAU;
    if (this.def.bays) for (let i = 0; i < 4; i++) { this.bayT[i] -= dt; this.bay[i] = clamp(this.bay[i] + dt * (this.bayT[i] > 0 ? this.bayV[i] : -1 / BAY.shut), 0, 1); }
    this.look.bonesP.set(this.bones); this.poseBones(this.bones, m.bones, this.look.bonesP);
    if (this.hd) { this.look.hdBonesP.set(this.hdBones); this.poseBones(this.hdBones, this.hd.bones, this.look.hdBonesP); }
    M4.fromQP(this.modelM, this.q, this.pos);
    const d = this.def;
    this.look.firedR = d.wR ? Math.max(0, d.wR.n - this.mR) : 0;
    this.look.firedI = d.wI ? Math.max(0, d.wI.n - this.mI) : 0;
    this.flash = Math.max(0, this.flash - dt * 4); this.look.flash = this.flash;
    // the afterburner lights up over ~0.3 s and dies down a little faster (plume length and brightness follow)
    this.abK = this.alive && this.abOn ? Math.min(1, this.abK + dt / 0.3) : Math.max(0, this.abK - dt / 0.22);
    this.abT = this.abOn && this.alive ? this.abT + dt : 0; this.nozzle(dt);
    // sunlight at the aircraft (0 inside or in the shadow of a cloud), eased
    Env.at(this.pos, this.cl); this.sunK += (this.cl.sun - this.sunK) * Math.min(1, dt * 5);
    if (this.key !== 'hangar') this.wake(dt, st, m);
  }
  // Exhaust nozzles: half open with the engine idling, narrow at full thrust, wide open in the afterburner, as soon as it lights up. The metal inside takes a
  // second to glow and longer to cool down. Remote aircraft don't send their throttle. Nozzles that swivel (def.tv, only for the eye) follow the controls like the
  // tail does: up with the stick back, one up and one down to roll, sideways with the rudder, 15 degrees at most
  nozzle(dt) {
    const K = this.look.nozK, thr = this.local ? this.ctrl.thr : this.idle ? 0.15 : 0.85, want = !this.alive ? 0.5 : this.abOn ? 0 : lerp(0.3, 1, smooth(0.25, 0.85, thr)), d = (want - this.nozC) * (1 - Math.exp(-dt * 5)), v = dt * 1.9;
    this.brake = clamp(this.brake + (this.alive && thr < 0.24 && !this.abOn ? dt / 0.9 : -dt / 0.7), 0, 1);   // air brake (F-16V, F-15EX, Su-27, Su-30): out as long as the throttle is closed
    K[2] = K[0]; K[3] = K[1]; this.nozC += clamp(d, -v, v); K[0] = this.nozC; K[1] = this.def.id === 'f22' ? this.cs.x * 0.3 : 0;
    const V = this.look.nozV; for (let i = 0; i < 4; i++) V[i + 4] = V[i];
    if (this.def.tv && this.alive) for (let i = 0; i < 2; i++) {
      let a = this.cs.x * 0.225 + this.cs.z * (i ? 0.09 : -0.09), b = this.cs.y * 0.16; const h = Math.hypot(a, b), f = h > 0.262 ? 0.262 / h : 1, w = dt * 1.1; V[i] += clamp(a * f - V[i], -w, w); V[i + 2] += clamp(b * f - V[i + 2], -w, w);
    } else V.fill(0, 0, 4);
    this.nozHeat += ((!this.alive ? 0 : this.abOn ? 1 : 0.36 * smooth(0.5, 1, thr)) - this.nozHeat) * (1 - Math.exp(-dt / (this.abOn ? 0.9 : 2.2))); this.look.heat = this.nozHeat;
  }
  // what the aircraft leaves in the air: wing-tip vortices, condensation over the wings, contrails, smoke when damaged
  wake(dt, st, m) {
    const T = this.trails, tips = this.vm.tips, g = Math.abs(this.g), k = this.alive ? smooth(4.2, 7.5, g) * smooth(70, 140, this.speed) : 0;
    for (let i = 0; i < tips.length && i < 2; i++) {
      let t = T[i]; if (k > 0.02 || (t && t.live)) { const p = this.tipWorld(tips[i], _c);
        if (k > 0.02) { if (!t || !t.live) t = T[i] = Trails.start({ life: 1.5, w0: 0.07, w1: 0.3, r: 0.97, g: 0.98, b: 1, a: 0.5, gap: 9 }); Trails.add(t, p.x, p.y, p.z, k); }
        else { Trails.add(t, p.x, p.y, p.z, 0); t.live = false; } }
    }
    // contrails in the cold air high up (jets), from the engines
    const con = this.alive && !st.prop && this.pos.y > 5600, fl = this.vm.flames;
    for (let i = 0; i < fl.length && i < 2; i++) { let t = T[2 + i]; if (con) { if (!t || !t.live) t = T[2 + i] = Trails.start({ life: 11, w0: 0.5, w1: 5, r: 0.98, g: 0.99, b: 1, a: 0.62, gap: 26, soft: 26, tip: 15 }); const f = fl[i].p, p = _c.set(f[0], f[1], f[2] + 16).rot(this.q).add(this.pos); Trails.add(t, p.x, p.y, p.z, smooth(5600, 6400, this.pos.y)); } else if (t && t.live) t.live = false; }
    if (!this.alive) { if (this.smoke) { this.smoke.live = false; this.smoke = null; } return; }
    // vapour over the wings in a hard turn (moist air below 4 km), and the cone near the speed of sound
    const M = this.speed / 330, moist = smooth(5200, 1800, this.pos.y), va = Math.max(smooth(5.2, 8, g) * moist, smooth(0.955, 0.985, M) * smooth(1.05, 1.0, M) * moist * 0.8);
    if (va > 0.05 && !st.prop && FX.budget > 0.4 && R.pxSize(this.pos, 1) > 1.5) {
      this.vapT += dt * 330 * va; const sp = tips.length ? Math.abs(tips[0].p[0]) : 4, z0 = tips.length ? tips[0].p[2] : 1;
      while (this.vapT > 1) { this.vapT--; const s = Math.random(), x = (s * 0.8 + 0.12) * sp * (Math.random() < 0.5 ? -1 : 1), p = _c.set(x, 0.35, z0 - (1 - s) * sp * 0.55 + rnd(-0.8, 1.6)).rot(this.q).add(this.pos), kv = 0.86;
        FX.emit(p.x, p.y, p.z, this.vel.x * kv, this.vel.y * kv, this.vel.z * kv, rnd(0.08, 0.19), rnd(1.5, 2.4), rnd(2.6, 4.2) * (1.15 - s * 0.6), 0.97, 0.98, 1, 0.17 * va, 0, 0, 0, 1); }
    }
    // damage smoke: a ribbon plus puffs, dark and burning when it is bad
    const hpf = this.hp / st.hp;
    if (hpf < 0.6) {
      const p = _c.set(0, 0.3, m.length * 0.25).rot(this.q).add(this.pos), bad = hpf < 0.3, dk = bad ? 0.2 : 0.5;
      if (this.smoke && this.smoke.bad !== bad) { this.smoke.live = false; this.smoke = null; }
      if (!this.smoke) this.smoke = Trails.start({ life: bad ? 4.5 : 3, w0: 0.6, w1: bad ? 6.5 : 4, r: dk, g: dk, b: dk * 1.02, a: bad ? 0.8 : 0.42, gap: 11, bad });
      Trails.add(this.smoke, p.x, p.y, p.z, 1); this.smokeT -= dt;
      if (this.smokeT <= 0) { this.smokeT = bad ? 0.05 : 0.11; FX.emit(p.x, p.y, p.z, this.vel.x * 0.3 + rnd(-2, 2), this.vel.y * 0.3 + rnd(-1, 3), this.vel.z * 0.3 + rnd(-2, 2), rnd(1.3, 2.2), 1.6, 8, dk, dk, dk, 0.5, 1.2, -2, 0, 2);
        if (bad) FX.emit(p.x, p.y, p.z, this.vel.x * 0.75, this.vel.y * 0.75, this.vel.z * 0.75, rnd(0.18, 0.32), 1.5, 4, 0.25, 0.23, 0.2, 0.7, 0.5, 0, 2, 1); }
    } else if (this.smoke) { this.smoke.live = false; this.smoke = null; }
  }
  // depth-only drawing for the shadow map
  castShadow() {
    const r = this.model.radius, hd = this.hd && this.bigOnScreen(this.hd.radius, GFX.hdPx) ? this.hd : null, L = this.look;
    Shadow.add(this.pos, r * 1.03, vp => { if (hd) { depthHD(hd, this.modelM, L, vp); const si = this.storeInstances(); if (si) for (const it of si) { if (this.hung(it, L.firedR, L.firedI)) depthHD(it.hm.m, STORE_M, this.mslLook, vp, it.hm.g0, it.hm.g1); } else if (hd.stores && this.showsStores()) depthPlane(hd.stores, this.modelM, L, vp); } else depthPlane(this.model.mesh, this.modelM, L, vp); });
  }
  // one matrix per hinged part (rotation about its hinge line). Signs: +x right, +y up, +z aft;
  // pitch up = elevator trailing edge up, roll right = right aileron up, yaw right = rudder trailing edge right
  // P: the matrices of the last picture, for the motion blur. A propeller turns so far from one to the next that its way is taken along the tangent
  poseBones(B, bones, P) {
    const pi = this.cs.x, yi = this.cs.y, ri = this.cs.z;
    for (let k = 1; k < bones.length && k < BONES; k++) {
      const bn = bones[k]; if (!bn || bn.bay !== undefined) continue;
      let ang = 0;
      switch (bn.kind) {
        case 'stab': ang = (-pi * 13 - bn.side * ri * 7) * DEG; break; // all-moving tail, also helps roll
        case 'canard': ang = pi * 13 * DEG; break;
        case 'elev': ang = -pi * 20 * DEG; break; // hinged elevator behind a fixed tailplane
        case 'elevon': ang = (-pi * 12 - bn.side * ri * 14) * DEG; break; // delta wing: elevator + aileron in one
        case 'ail': ang = -bn.side * ri * 18 * DEG; break;
        case 'rud': ang = yi * 18 * DEG; break;
        case 'swing': ang = -bn.side * (this.sweep - (bn.rest !== undefined ? bn.rest : 20)) * DEG; break; // F-14 wings
        case 'brake': ang = (bn.open || -45) * smooth(0, 1, this.brake) * DEG; break; // air brake, hinged in front: one plate on the back, or (F-16) plates beside the nozzle that open up and down
        case 'prop': ang = this.propA; break;
        case 'hide': { // parts of the source model the game does not use: folded to a point inside the airframe
          const o = B.subarray(k * 16, k * 16 + 16); o.fill(0);
          o[12] = bn.pivot[0]; o[13] = bn.pivot[1]; o[14] = bn.pivot[2]; o[15] = 1;
          continue;
        }
      }
      const p = bn.pivot, turn = (o, a) => { _q.axisAngle(bn.axis[0], bn.axis[1], bn.axis[2], a); const rp = _a.set(p[0], p[1], p[2]).rot(_q); M4.fromQP(o, _q, _b.set(p[0] - rp.x, p[1] - rp.y, p[2] - rp.z)); }, o = B.subarray(k * 16, k * 16 + 16);
      turn(o, ang); if (P && bn.kind === 'prop') { const q = P.subarray(k * 16, k * 16 + 16), w = Math.min(this.propD, 1) * 50; turn(q, ang - 0.02); for (let i = 0; i < 16; i++) q[i] = o[i] + (q[i] - o[i]) * w; }
    }
    if (this.def.bays) this.poseBays(B, bones);
  }
  // doors and launchers of the weapon bays. A door turns about its hinge line; the inner half of a folding door hangs from the outer
  // one (par) and folds faster (rate); the launcher of a side bay slides out once its doors are half open
  poseBays(B, bones) {
    for (let k = 1; k < bones.length && k < BONES; k++) {
      const bn = bones[k]; if (!bn || bn.bay === undefined) continue;
      const o = B.subarray(k * 16, k * 16 + 16), t = this.bay[bn.bay]; if (!(t > 0)) { o.set(IDENT); continue; }
      if (bn.kind === 'slide') { const e = bayArm(t); o.set(IDENT); o[12] = bn.move[0] * e; o[13] = bn.move[1] * e; o[14] = bn.move[2] * e; continue; }
      const p = bn.pivot, rp = _a.set(p[0], p[1], p[2]).rot(_q.axisAngle(bn.axis[0], bn.axis[1], bn.axis[2], bn.open * DEG * Math.min(1, smooth(0, 1, t) * (bn.rate || 1))));
      M4.fromQP(o, _q, _b.set(p[0] - rp.x, p[1] - rp.y, p[2] - rp.z)); if (bn.par) M4.mul(o, B.subarray(bn.par * 16, bn.par * 16 + 16), o);
    }
  }
  // opens a bay for a missile that leaves in `left` seconds
  openBay(i, left) { if (!this.bay.some(t => t > 0)) this.baySide = i & 1 ? 1 : -1; this.bayI = i; this.bayT[i] = Math.max(this.bayT[i], left + BAY.stay); this.bayV[i] = 1 / clamp(left - 0.05, 0.06, BAY.open); }
  // where a missile at the place p (aircraft frame) in bay i is now: it moves out with its launcher
  bayPoint(p, i, out) { out.set(p[0], p[1], p[2]); const s = this.hd && this.hd.slides && this.hd.slides[i]; if (s) { const e = bayArm(this.bay[i]); out.x += s[0] * e; out.y += s[1] * e; out.z += s[2] * e; } return out.rot(this.q).add(this.pos); }
  tipWorld(t, out) {
    out.set(t.p[0], t.p[1], t.p[2]);
    if (t.bone) {
      const b = this.hd ? this.hdBones : this.bones, o = t.bone * 16, x = out.x, y = out.y, z = out.z;
      out.set(b[o] * x + b[o + 4] * y + b[o + 8] * z + b[o + 12], b[o + 1] * x + b[o + 5] * y + b[o + 9] * z + b[o + 13], b[o + 2] * x + b[o + 6] * y + b[o + 10] * z + b[o + 14]);
    }
    return out.rot(this.q).add(this.pos);
  }
  shown(now) { return (this.alive || (this.wreck && !this.wreck.done)) && R.visible(this.pos, this.model.radius); }
  draw(now) { if (this.shown(now)) this.drawBody(false); }
  // hi-detail textured model when it has loaded and the aircraft is more than a few pixels across;
  // close up, the missiles on the pylons are hi-detail models too (the simple ones are hidden then)
  drawBody(force) {
    const hd = this.hd, L = this.look;
    const si = force || this.bigOnScreen(this.model.radius, 60) ? this.storeInstances() : null;
    const fr = L.firedR, fi = L.firedI; R.sunVis = this.sunK; R.motion(this, this.q, this.pos); R.body = this.pos;
    if (hd && (force || this.bigOnScreen(hd.radius, GFX.hdPx))) {
      R.drawHD(hd, this.modelM, L);
      if (si) { L.firedR = 99; L.firedI = 99; }
      if (hd.stores && this.showsStores()) R.drawPlane(hd.stores, this.modelM, L);
    } else {
      if (si) { L.firedR = 99; L.firedI = 99; }
      R.drawPlane(this.model.mesh, this.modelM, L);
    }
    L.firedR = fr; L.firedI = fi;
    if (si) {
      const ml = this.mslLook; ml.flash = L.flash;
      for (const it of si) {
        if (this.hung(it, fr, fi)) R.drawHD(it.hm.m, STORE_M, ml, it.hm.g0, it.hm.g1, it.hm.tint);
      }
    }
    R.sunVis = 1; R.body = null;
  }
  // is this missile still there and to be seen (not behind closed doors)? Then STORE_M is its place in the world
  hung(it, fr, fi) {
    if (it.ir ? it.slot - 20 <= fi : it.slot <= fr) return false; if (it.bay === undefined) { M4.mul(STORE_M, this.modelM, it.M); return true; }
    const t = this.bay[it.bay], s = this.hd && this.hd.slides && this.hd.slides[it.bay]; if (!(t > 0)) return false;
    M4.mul(STORE_M, this.modelM, it.M); if (s) { const e = bayArm(t), m = this.modelM; for (let i = 0; i < 3; i++) STORE_M[12 + i] += (m[i] * s[0] + m[4 + i] * s[1] + m[8 + i] * s[2]) * e; }
    return true;
  }
  showsStores() { return !this.def.bays || this.bay.some(t => t > 0); }
  // where each hi-detail missile hangs (aircraft frame), remembered for the model it was worked out for; null until the
  // missile library has loaded. The missile keeps the nose where the simple one had it and its top at the rail.
  storeInstances() {
    const hd = this.hd, d = this.def, of = hd || this.model;
    if (this.siOf === of) return this.si;
    const list = hd ? hd.storeList : this.model.stores, out = [];
    for (const s of list || []) {
      const ir = s.slot > 20, w = ir ? d.wI : d.wR, hm = w && HD.missile(w.m.id);
      if (!hm) return null;
      const M = M4.create(), rp = (MSL_DIM[s.k] || MSL_DIM.rad)[1], t = s.tilt;   // tilt: hangs askew, nose up and nose to the left by so many degrees
      M4.fromQP(M, t ? _q.fromRotVec(t[0] * DEG, t[1] * DEG, 0) : IDENT_Q, _a.set(s.x, s.y + rp - hm.r, s.z + hm.len / 2), hm.sc);
      out.push({ slot: s.slot, ir, hm, M, bay: s.bay });
    }
    this.si = out; this.siOf = of;
    return out;
  }
  bigOnScreen(r, px) {
    const m = R.cam.vp, p = this.pos, w = m[3] * p.x + m[7] * p.y + m[11] * p.z + m[15];
    return w <= 1 || r * R.cam.px / w > px;
  }
  // position lights: red left, green right, white flash on the fin
  lamps(now) {
    if (this.st.prop) return; const d = this.pos.dist(R.cam.pos), hot = this.abK * smooth(350, 1300, d) * smooth(7500, 4500, d);
    // from far away an afterburner is a point of light: the flame itself would be lost between the pixels
    if (hot > 0.02) { const f = this.vm.flames[0], p = _c.set(0, f.p[1], f.p[2] + 2.2).rot(this.q).add(this.pos), g = (FLAME_PAL[this.def.flame] || FLAME_PAL.us).far; FX.glow(p.x, p.y, p.z, Math.max(1.6, d * 0.0052), g[0], g[1], g[2], 0.5 * hot); }
    if (d > 5000) return; const s = Math.max(0.42, d * 0.0042), dim = 0.55 + 0.9 * (1 - this.sunK), far = R.direct ? 1 : 1 + 0.6 * smooth(500, 1800, d);   // (the smoothing over time dims what is only a pixel or two)
    for (const t of (this.vm.lamps || this.vm.tips).slice(0, 2)) { const p = this.tipWorld(t, _c), r = t.p[0] > 0; FX.glow(p.x, p.y, p.z, s * 1.6, r ? 0.05 : 1, r ? 1 : 0.06, r ? 0.3 : 0.03, 0.5 * dim * far); }
    const ph = (now * 0.001 + this.flSeed) % 1.15; if (ph < 0.07 || (ph > 0.16 && ph < 0.21)) { const T = (this.hd || this.model).top, p = _c.set(T[0], T[1], T[2]).rot(this.q).add(this.pos).sub(R.cam.pos).scale(1 - 0.1 / Math.max(d, 2)).add(R.cam.pos); FX.glow(p.x, p.y, p.z, Math.max(0.5, d * 0.011), 1, 0.96, 0.92, (1.3 + 2.7 * smooth(120, 30, d)) * dim); }
  }
  drawFlames(now) {
    // twice the radius: the plume reaches well past the tail
    if (!this.alive || !R.visible(this.pos, this.model.radius * 2)) return;
    this.lamps(now);
    const st = this.st, m = this.vm || this.model;
    if (st.prop) {
      for (const p of m.props) {
        _a.set(0, p.y, p.z - 0.02).rot(this.q).add(this.pos).sub(R.cam.pos);
        M4.fromQP(FLAME_M, this.q, _a);
        R.sunVis = this.sunK; R.drawProp(FLAME_M, p.r, now * 0.0011); R.sunVis = 1;
      }
      return;
    }
    // Without afterburner there is nothing to see but the metal deep inside. It lights up with a burst, shoots out a little too far and settles; when it goes out the flame shrinks back
    const k = this.abK; if (k < 0.01) return;
    const F = FLAME, t = now / 1000, age = this.abT, nz = this.hd && this.hd.noz, pal = FLAME_PAL[this.def.flame] || FLAME_PAL.us, high = clamp(this.pos.y / 9000, 0, 1), g = k * k * (3 - 2 * k), c = this.nozC;
    F.pal = pal; F.k = k; F.flash = this.abOn ? Math.min(1, age * 30) * Math.exp(-age * 8) : 0;
    for (let i = 0; i < m.flames.length; i++) {
      const f = m.flames[i], sd = this.flSeed + i * 2.3, kx = f.kx || 1, ky = f.ky || 1; F.r = Math.max(f.r, 0.3); F.rx = F.r * kx; F.ry = F.r * ky * (nz && nz.flat ? lerp(1, nz.exit[1], c) : 1); F.sq = kx !== ky ? 1 : 0; const up = this.look.nozK[1];   // (flat nozzles turn the jet up or down)
      F.exit = nz && !nz.flat ? lerp(nz.exit[0], nz.exit[1], c) / nz.exit[0] : 1; F.duct = 2.4; F.ph = (t * 1.35 + sd) % 64; F.gain = 1 + 0.05 * Math.sin(t * 23 + sd) + 0.04 * Math.sin(t * 37.3 + sd * 1.7);
      F.len = lerp(3, lerp(16, 20, high), g) * (1 + 0.2 * Math.exp(-age * 4) * Math.sin(age * 11) + 0.015 * Math.sin(t * 8.7 + sd) + 0.012 * Math.sin(t * 14.9 + sd * 1.9));
      let q = up ? FLAME_Q.copy(this.q).mul(FLAME_T.axisAngle(1, 0, 0, -up * 0.9)) : this.q; _a.set(f.p[0], f.p[1] + up, f.p[2] + (nz ? nz.dz * c : 0));
      if (nz && nz.turn) { const V = this.look.nozV, o = nz.turn[i]; FLAME_T.axisAngle(0, 1, 0, V[i + 2]).mul(FLAME_S.axisAngle(1, 0, 0, -V[i])); _a.sub(o).rot(FLAME_T).add(o); q = FLAME_Q.copy(this.q).mul(FLAME_T); }
      _a.rot(this.q).add(this.pos).sub(R.cam.pos); M4.fromQP(FLAME_M, q, _a); _b.copy(_a).scale(-1).irot(q); R.drawFlame(FLAME_M, F, _b);
    }
  }
}
const FLAME = {}, FLAME_Q = new Q(), FLAME_T = new Q(), FLAME_S = new Q(), FLAME_M = M4.create(), STORE_M = M4.create(), IDENT_Q = new Q(), bayArm = t => smooth(0.4, 1, t);

// ---------- steering assistant (mouse aim and AI) ----------
// writes pitch/roll/yaw into ctrl so the aircraft turns toward `target` (world point)
function steerTo(pl, target, ctrl, aggr = 1) {
  const d = _a.subV(target, pl.pos).irot(pl.q).norm();
  const off = Math.acos(clamp(-d.z, -1, 1));
  const right = pl.right(_b);
  const fine = 1 - smooth(2.5 * DEG, 12 * DEG, off);
  let pitch, roll, yaw = clamp(d.x * 5, -1, 1);
  const angPull = Math.atan2(d.x, d.y), angPush = Math.atan2(-d.x, -d.y);
  if (fine > 0.98) { // nearly on target: wings level, fine pitch + rudder
    pitch = clamp(d.y * 9, -1, 1); roll = clamp(right.y * 2.5, -1, 1);
  } else if (Math.abs(angPull) < 1.75 || off > 32 * DEG) {
    const want = clamp(angPull * 2.2, -1, 1);
    roll = lerp(want, clamp(right.y * 2.5, -1, 1), fine);
    const aligned = Math.max(0, Math.cos(angPull));
    pitch = clamp((d.z > 0 ? 1 : off * 3.2) * (0.25 + 0.75 * aligned), 0, 1);
    pitch = lerp(pitch, clamp(d.y * 9, -1, 1), fine);
  } else {
    roll = clamp(angPush * 2.2, -1, 1);
    pitch = -clamp(off * 3.0 * Math.max(0, Math.cos(angPush)), 0, 0.55);
  }
  ctrl.pitch = clamp(pitch * aggr, -1, 1); ctrl.roll = roll; ctrl.yaw = yaw * (0.4 + 0.6 * fine);
  return off;
}
