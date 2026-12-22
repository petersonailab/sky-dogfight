// ===================== guns, missiles, flares, radar & lock-on =====================
const MSL_DROP = 0.2;          // s of free fall after release before the motor lights
const PN_N = 4;                // proportional-navigation constant
// Helmet sight: while the pilot looks around (pl.hms = line of sight), the lock cone of the missile table sits around the
// eyes instead of the nose, as far off it as the seeker can look (radar missiles: as far as the radar scans).
// `hold`: half-angle around the eyes that keeps a lock, and the head on the target; `keep`: s a finished lock survives after the
// eyes went back to the front; `see`, `eye`: an aircraft this close (m) and this near the line of sight is in view;
// `slew`, `slewT`: a missile fired sideways with this sight first swings round to the target (rad/s, for at most so many
// seconds), then flies as in the table; ordinary launches are untouched.
const HMS = { hold: 12 * DEG, slack: 5 * DEG, keep: 3, see: LOCK_IR_SHORT * 1000, eye: 15 * DEG, slew: 130 * DEG, slewT: 1.0 };
const _w1 = new V3(), _w2 = new V3(), _w3 = new V3(), _w4 = new V3(), _w5 = new V3(), _w6 = new V3();

const W = {
  bullets: [], pool: [], missiles: [], flares: [], mid: 0, fid: 0,
  dead: new Map(), // remote missile key -> when it blew up, so a late snapshot can't bring it back (and hit twice)
  clear() { this.pool.push(...this.bullets); this.bullets.length = 0; this.missiles.length = 0; this.flares.length = 0; },
  markDead(key) {
    const now = performance.now();
    this.dead.set(key, now);
    if (this.dead.size > 120) for (const [k, t] of this.dead) if (now - t > 8000) this.dead.delete(k);
  },
  // ---------- guns ----------
  // Two kinds of gun: ammunition that refills while the trigger rests, or (st.heat) no ammunition limit but the
  // barrel heats up — after st.heat.t seconds of fire it overheats and is locked for st.heat.lock seconds;
  // otherwise it cools st.heat.cool (fraction) per second. st.spin: a Gatling gun's spin-up time to full rate.
  guns(pl, dt, now, visualOnly) {
    const st = pl.st, H = st.heat;
    if (H && !visualOnly && pl.gunLock > 0) { pl.gunLock = Math.max(0, pl.gunLock - dt); pl.heat = pl.gunLock / H.lock; }
    const ready = H ? pl.gunLock <= 0 : pl.ammo >= 1;
    const want = visualOnly ? pl.firing : (pl.ctrl.gun && ready && pl.alive && Game.canFight());
    if (!visualOnly) pl.firing = want;
    if (!want || !pl.alive) {
      pl.gunT = 0; pl.spin = Math.max(0, pl.spin - dt * 1.5);
      if (!visualOnly) {
        if (H) { if (pl.gunLock <= 0) pl.heat = Math.max(0, pl.heat - H.cool * dt); }
        else { pl.gunIdle += dt; if (pl.gunIdle > 2.5) pl.ammo = Math.min(st.ammo, pl.ammo + st.ammo * 0.05 * dt); }
      }
      return;
    }
    pl.gunIdle = 0; pl.gunT += dt;
    let rate = st.gunRate;
    if (st.spin) { pl.spin = Math.min(1, pl.spin + dt / st.spin); rate *= Math.max(0.15, pl.spin); }
    const iv = 1 / rate, heavy = st.gunDmg > 11 || (st.prop && st.gunDmg > 4);
    let shots = 0;
    while (pl.gunT >= iv && shots < 4) {
      pl.gunT -= iv; shots++;
      if (!visualOnly && !H) { if (pl.ammo < 1) break; pl.ammo--; }
      this.bullet(pl, !visualOnly);
      if (pl === Game.me) AU.gun(0, heavy); else if (Game.view) AU.gun(pl.pos.dist(Game.view.pos), heavy);
    }
    if (H && !visualOnly) {
      pl.heat += dt / H.t;
      if (pl.heat >= 1) { pl.heat = 1; pl.gunLock = H.lock; pl.firing = false; }
    }
  },
  bullet(pl, local) {
    const g = pl.model.guns[pl.gunSide++ % pl.model.guns.length];
    const b = this.pool.pop() || {};
    const f = pl.fwd(_a), gp = _b.set(g[0], g[1], g[2]).rot(pl.q);
    const conv = 380, spd = pl.st.bullet || 1000;
    const dir = _c.copy(f).scale(conv).sub(Math.abs(g[0]) > 1 ? _d.set(gp.x, gp.y, gp.z) : _d.set(0, 0, 0)).norm();
    const sp = (pl.st.spread ? pl.st.spread / 2 : pl.st.prop ? 0.5 : 0.35) * DEG; // st.spread: full cone angle
    dir.x += rnd(-sp, sp); dir.y += rnd(-sp, sp); dir.z += rnd(-sp, sp); dir.norm();
    b.x = pl.pos.x + gp.x; b.y = pl.pos.y + gp.y; b.z = pl.pos.z + gp.z;
    b.vx = pl.vel.x + dir.x * spd; b.vy = pl.vel.y + dir.y * spd; b.vz = pl.vel.z + dir.z * spd;
    b.life = pl.st.prop ? 1.5 : 1.3; b.owner = pl; b.local = local; b.dmg = pl.st.gunDmg * 1.35; b.team = pl.team; b.age = 0;
    this.bullets.push(b);
  },
  updateBullets(dt, now) {
    const planes = Game.planes, B = this.bullets;
    for (let i = B.length - 1; i >= 0; i--) {
      const b = B[i];
      const x0 = b.x, y0 = b.y, z0 = b.z;
      b.vy -= 4 * dt;
      b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt; b.life -= dt; b.age += dt;
      let dead = b.life <= 0;
      if (!dead && b.local) {
        const dx = b.x - x0, dy = b.y - y0, dz = b.z - z0, dd = dx * dx + dy * dy + dz * dz;
        for (const t of planes) {
          if (t === b.owner || !t.alive || t.wreck || (b.team && t.team === b.team) || t.invuln(now)) continue;
          const cx = t.pos.x - x0, cy = t.pos.y - y0, cz = t.pos.z - z0;
          const s = clamp((cx * dx + cy * dy + cz * dz) / (dd || 1), 0, 1);
          const ex = x0 + dx * s - t.pos.x, ey = y0 + dy * s - t.pos.y, ez = z0 + dz * s - t.pos.z;
          if (ex * ex + ey * ey + ez * ez < t.hitR * t.hitR) {
            Game.bulletHit(b, t, _e.set(x0 + dx * s, y0 + dy * s, z0 + dz * s), now);
            dead = true; break;
          }
        }
      }
      if (!dead && b.y < 1400 && b.y < WORLD.groundAt(b.x, b.z)) {
        dead = true;
        if (Game.view && Game.view.pos.distSq(_e.set(b.x, b.y, b.z)) < 1.6e6) { if (b.y < 1) FX.splash(_e.set(b.x, 0, b.z), false); else FX.dust(_e); }
      }
      if (dead) { B[i] = B[B.length - 1]; B.pop(); this.pool.push(b); }
    }
  },
  drawTracers() {
    const cam = R.cam.pos, ppu = R.H / (2 * Math.tan(R.cam.fov / 2));
    for (const b of this.bullets) {
      const sp = Math.hypot(b.vx, b.vy, b.vz) || 1, len = Math.min(42, 10 + b.age * 90);
      const dist = Math.hypot(b.x - cam.x, b.y - cam.y, b.z - cam.z);
      const mine = b.owner === Game.view, w = Math.max(0.35, dist * (mine ? 4.2 : 3) / ppu);
      const a = mine ? 1 : 0.85;
      FXQ.quad(b.x - b.vx / sp * len, b.y - b.vy / sp * len, b.z - b.vz / sp * len, b.x, b.y, b.z, w * 1.5, 1, 0.5, 0.16, a * 1.1);
    }
  },
  // ---------- radar / detection ----------
  // seen when inside the all-round detection range, or inside radar range AND the radar's scan cone
  detects(pl, t) {
    const P = pl.perf, d = _w1.subV(t.pos, pl.pos), dist = d.len();
    if (dist <= P.detect) return true;
    if (pl.hms && dist <= HMS.see && Math.acos(clamp(d.dot(pl.hms) / (dist || 1), -1, 1)) <= HMS.eye) return true;
    if (!P.radar || dist > P.radar) return false;
    return Math.acos(clamp(d.dot(pl.fwd(_w2)) / (dist || 1), -1, 1)) <= P.scan;
  },
  // angle between the target and the nose, or another direction seen from the aircraft
  offAngle(pl, t, dir) {
    const d = _w1.subV(t.pos, pl.pos), dist = d.len();
    return Math.acos(clamp(d.dot(dir || pl.fwd(_w2)) / (dist || 1), -1, 1));
  },
  // how far off the nose the helmet sight can lock with this missile
  hmsLimit(pl, M) { return M.type === 'ir' ? M.gimR : Math.min(M.gimR, pl.perf.scan); },
  // ---------- lock-on ----------
  updateLock(pl, dt, now) {
    const L = pl.lock, w = pl.curW(), eyes = pl.hms, set = (t, hms) => { L.t = t; L.p = 0; L.locked = false; L.hms = hms; };
    if (!pl.alive || !w || pl.mslLeft(w.m.type) <= 0) { set(null, false); L.w = w ? w.m : null; return; }
    const M = w.m;
    if (L.w !== M) { set(null, false); L.w = M; }
    L.keep = eyes ? HMS.keep : Math.max(0, L.keep - dt);
    if (L.t) {
      const t = L.t;
      let ok = t.alive && !t.wreck && !(pl.team && t.team === pl.team) && Game.byKey.get(t.key) === t;
      if (ok) {
        const dist = t.pos.dist(pl.pos), off = this.offAngle(pl, t), side = off <= this.hmsLimit(pl, M) + HMS.slack;
        const seen = !!eyes && side && this.offAngle(pl, t, eyes) <= HMS.hold, kept = L.hms && L.locked && L.keep > 0 && side;
        ok = dist <= M.range && dist > 150 && (off <= M.fov1R || seen || kept) && (this.detects(pl, t) || (L.hms && dist <= HMS.see));
        if (seen) L.hms = true;
        else if (ok && eyes) { const q = this.pickLock(pl, M, eyes); if (q) set(q, true); }   // looking at somebody else: the eyes decide
      }
      if (!ok) set(null, false);
    }
    if (!L.t) { const t = this.pickLock(pl, M, eyes); if (t) set(t, !!eyes); }
    if (L.t) { L.p = Math.min(1, L.p + dt / lockTime(M, L.t.pos.dist(pl.pos))); L.locked = L.p >= 1; }
  },
  // the aircraft closest to the middle of the lock cone (around the nose, or around the pilot's eyes)
  pickLock(pl, M, eyes) {
    let best = null, bs = 1e9; const lim = eyes ? this.hmsLimit(pl, M) : 0;
    for (const t of Game.planes) {
      if (t === pl || !t.alive || t.wreck || (pl.team && t.team === pl.team)) continue;
      const dist = t.pos.dist(pl.pos);
      if (dist > M.range || dist < 150) continue;
      const ang = this.offAngle(pl, t, eyes);
      if (ang > M.fov0R || (eyes && this.offAngle(pl, t) > lim) || !this.detects(pl, t)) continue;
      const sc = ang + dist / M.range * 0.05;
      if (sc < bs) { bs = sc; best = t; }
    }
    return best;
  },
  // ---------- missiles ----------
  fire(pl, now) {
    const w = pl.curW();
    if (!pl.alive || !w || pl.mslCd > 0 || !Game.canFight()) return null;
    const M = w.m, type = M.type, left = pl.mslLeft(type);
    if (left <= 0) return null;
    const firedBefore = Math.max(0, w.n - left);
    if (type === 'ir') { pl.mI--; pl.reloadI = 0; } else { pl.mR--; pl.reloadR = 0; }
    pl.mslCd = 0.5;
    const vm = pl.vm || pl.model;
    const pyl = (type === 'ir' ? vm.pylI : vm.pylR)[firedBefore] || [0, -1.2, 0];
    const pos = _a.set(pyl[0], pyl[1], pyl[2]).rot(pl.q).add(pl.pos).clone();
    const down = pl.up(_b).scale(-8);
    const tgt = pl.lock.locked && pl.lock.w === M ? pl.lock.t : null;
    const ms = { id: ++this.mid, key: Net.myPeer + ':' + this.mid, owner: pl, ownerKey: pl.key, ownerIdx: pl.idx, local: true, def: M,
      pos, prev: pos.clone(), vel: pl.vel.clone().add(down), v0: pl.speed, target: tgt, t: 0, run: 0, alive: true, q: new Q().copy(pl.q), team: pl.team,
      slew: tgt && pl.lock.hms && this.offAngle(pl, tgt) > M.fov0R ? HMS.slewT : 0 };
    this.missiles.push(ms);
    if (pl.mslLeft(type) <= 0) { const other = type === 'ir' ? 'rad' : 'ir'; if (pl.mslLeft(other) > 0) pl.wsel = other; }
    if (pl === Game.me) AU.launch(); else if (Game.view) AU.boom(pl.pos.dist(Game.view.pos) * 3, false);
    return ms;
  },
  updateMissiles(dt, now) {
    const M = this.missiles;
    for (let i = M.length - 1; i >= 0; i--) {
      const m = M[i];
      if (!m.alive) { if (m.trail) m.trail.live = false; M.splice(i, 1); continue; }
      m.prev.copy(m.pos);
      if (m.local) this.guide(m, dt, now);
      else { // remote: dead-reckon from the latest snapshot
        m.t += dt;
        const age = clamp((now - m.snapT) / 1000 + m.lat, 0, 0.6);
        m.pos.copy(m.snapPos).addS(m.snapVel, age);
        m.vel.copy(m.snapVel);
        if ((now - m.seen) > 1500) { m.alive = false; this.markDead(m.key); continue; }
      }
      if (m.vel.lenSq() > 1) m.q.lookDir(_a.copy(m.vel).norm(), Math.abs(m.vel.y) / m.vel.len() > 0.97 ? _b.set(1, 0, 0) : _b.set(0, 1, 0));
      // smoke while the motor burns: a ribbon that widens with age, plus a few puffs that give it body
      if (m.t > MSL_DROP && m.t < MSL_DROP + m.def.accT + 2.2) {
        if (!m.trail) m.trail = Trails.start({ life: 5.5, w0: 0.42, w1: m.def.shape === 'big' ? 5.2 : 3.9, r: 0.95, g: 0.95, b: 0.94, a: m.def.thin ? 0.38 : 0.85, gap: 24 });   // thin: motor with little smoke
        const e = MSL_DROP + m.def.accT, th = m.t < e ? 1 : 0.55 * (1 - (m.t - e) / 2.2); Trails.add(m.trail, m.pos.x, m.pos.y, m.pos.z, th);
        const seg = m.prev.dist(m.pos), n = Math.min(4, Math.max(1, Math.round(seg / 16 * FX.budget)));
        for (let k = 0; k < n; k++) {
          const t = (k + Math.random()) / n;
          FX.emit(m.prev.x + (m.pos.x - m.prev.x) * t, m.prev.y + (m.pos.y - m.prev.y) * t, m.prev.z + (m.pos.z - m.prev.z) * t,
            rnd(-1.2, 1.2), rnd(-1, 1.2), rnd(-1.2, 1.2), rnd(1.4, 2.4), 1.2, 6.5, 0.94, 0.94, 0.93, (m.def.thin ? 0.12 : 0.3) * th, 0.4, -0.4, 0, 2);
        }
      } else if (m.trail) { m.trail.live = false; m.trail = null; }
      this.fuseCheck(m, now);
      if (m.alive && m.pos.y < WORLD.groundAt(m.pos.x, m.pos.z)) {
        if (m.local) this.detonate(m, m.pos, true);
        else { m.alive = false; this.markDead(m.key); }
      }
    }
  },
  // proportional navigation, limited by the missile's turn rate (°/s from the table)
  guide(m, dt, now) {
    const D = m.def;
    m.t += dt;
    if (m.t > D.life || m.run > D.far * 1000) { this.detonate(m, m.pos, false); return; }
    if (m.t < MSL_DROP) { m.vel.y -= 9.81 * dt; m.pos.addS(m.vel, dt); return; }
    const ta = m.t - MSL_DROP;
    const ns = ta < D.accT ? lerp(m.v0, D.v, ta / D.accT) : D.v;
    const vdir = _w3.copy(m.vel).norm();
    const T = m.target;
    if (T && (T.flare ? T.life > 0 : (T.alive && !T.wreck))) {
      const r = _w4.subV(T.pos, m.pos), rl = r.len() || 1, off = Math.acos(clamp(r.dot(vdir) / rl, -1, 1));
      if (off > (m.slew > 0 ? 110 * DEG : D.gimR)) m.target = null;
      else if (m.slew > 0) { // fired to the side: swing round to a point ahead of the target while still slow
        m.slew -= dt; r.addS(T.vel, rl / D.v).norm(); const a = Math.acos(clamp(r.dot(vdir), -1, 1)), s = Math.min(a, HMS.slew * dt), up = _w5.copy(r).addS(vdir, -r.dot(vdir)), l = up.len();
        if (l > 1e-6) vdir.scale(Math.cos(s)).addS(up, Math.sin(s) / l).norm(); if (a - s < 2 * DEG) m.slew = 0;
      } else {
        const vr = _w5.subV(T.vel, m.vel);
        const los = _w6.crossV(r, vr).scale(1 / Math.max(rl * rl, 1));
        const acc = _w5.crossV(los, m.vel).scale(PN_N);
        // a little pure pursuit helps when the launch heading is well off the line of sight
        acc.addS(_w6.copy(r).scale(1 / rl).sub(vdir), ns * 0.8);
        acc.addS(vdir, -acc.dot(vdir));
        const al = acc.len();
        if (al > 1e-6) {
          const ang = Math.min(al / Math.max(ns, 50), D.turnR) * dt;
          acc.scale(1 / al);
          vdir.scale(Math.cos(ang)).addS(acc, Math.sin(ang)).norm();
        }
      }
    }
    m.vel.copy(vdir).scale(ns); m.run += ns * dt;
    m.pos.addS(m.vel, dt);
  },
  // proximity fuse (distance from the skin of the aircraft, whose size is added) — evaluated by the side that owns the target
  fuseCheck(m, now) {
    if (!m.alive || (m.local && m.t < MSL_DROP + 0.15)) return;
    const T = m.target, D = m.def;
    if (m.local && T && T.flare) {
      if (m.pos.dist(T.pos) < (D.blast || D.prox)) this.detonate(m, m.pos, true);
      return;
    }
    const tk = m.local ? (T && !T.flare ? T.key : '') : m.targetKey;
    if (!tk) return; // unguided or decoyed: harmless
    for (const pl of Game.planes) {
      if (!pl.local || pl.key !== tk || !pl.alive || pl.wreck || pl === m.owner || (m.team && pl.team === m.team)) continue;
      const d = segDist(m.prev, m.pos, pl.pos);
      if (d < (D.blast || D.prox + pl.hitR)) {
        const dmg = D.dmg; // the listed damage, wherever it goes off
        const at = _a.copy(m.prev).lerp(m.pos, 0.5).clone();
        if (m.local) this.detonate(m, at, true);
        else { m.alive = false; this.markDead(m.key); FX.explosion(at, 0.7); Net.recordDet(m.key, at); if (Game.view) AU.boom(at.dist(Game.view.pos), true); }
        Game.damageLocal(pl, dmg, m.ownerKey, 1, at, now);
      }
      return;
    }
  },
  detonate(m, at, boom) {
    m.alive = false;
    if (boom) { FX.explosion(at, 0.7); if (Game.view) AU.boom(at.dist(Game.view.pos), true); }
    else FX.smallBoom(at, 0.5);
    Net.recordDet(m.key, at);
  },
  // remote missile bookkeeping
  remoteMissile(key, ownerKey, ownerIdx, x, y, z, vx, vy, vz, targetKey, now, team, wid, lat) {
    let m = this.missiles.find(q => q.key === key);
    if (!m) {
      const gone = this.dead.get(key);
      if (gone !== undefined && performance.now() - gone < 8000) return null;
      m = { key, ownerKey, ownerIdx, local: false, def: MISSILES[wid] || MISSILES.aim120, owner: Game.byKey.get(ownerKey) || null,
        pos: new V3(x, y, z), prev: new V3(x, y, z), vel: new V3(vx, vy, vz), snapPos: new V3(), snapVel: new V3(), snapT: now, seen: now,
        t: MSL_DROP, alive: true, q: new Q(), team, lat: LAT };
      this.missiles.push(m);
      if (Game.view) AU.boom(m.pos.dist(Game.view.pos) * 3, false);
    }
    m.snapPos.set(x, y, z); m.snapVel.set(vx, vy, vz); m.snapT = now; m.seen = now; m.targetKey = targetKey || ''; m.team = team;
    if (lat !== undefined) m.lat = lat;
    return m;
  },
  removeMissile(key, at, boom) {
    const m = this.missiles.find(q => q.key === key);
    if (!m || !m.local) this.markDead(key);
    if (m && m.alive) { m.alive = false; if (boom && at) { FX.explosion(at, 0.7); if (Game.view) AU.boom(at.dist(Game.view.pos), true); } }
    else if (!m && boom && at) FX.explosion(at, 0.7);
  },
  drawMissiles() {
    // shared look for missiles in flight (procedural mesh and hi-detail model)
    const look = this.look || (this.look = { paint: SHARED.missilePaint, accent: ONE3, firedR: 0, firedI: 0, bones: null, hdBones: null, flash: 0 });
    for (const m of this.missiles) {
      if (!m.alive || !R.visible(m.pos, 4)) continue;
      const hm = HD.missile(m.def.id);
      if (hm && R.pxSize(m.pos, hm.len) > 6) { // hi-detail model once it is more than a few pixels long
        M4.fromQP(MS_M, m.q, m.pos, hm.sc);
        R.drawHD(hm.m, MS_M, look, hm.g0, hm.g1, hm.tint);
        continue;
      }
      const sc = m.def.shape === 'big' ? 1.35 : m.def.shape === 'ir' ? 0.82 : 1;
      M4.fromQP(MS_M, m.q, m.pos, sc);
      R.drawPlane(SHARED.missile, MS_M, look);
    }
  },
  drawMissileGlow() {
    const ppu = R.H / (2 * Math.tan(R.cam.fov / 2));
    for (const m of this.missiles) {
      if (!m.alive || m.t < MSL_DROP || m.t > MSL_DROP + m.def.accT + 2.2) continue;
      // rocket flame: white-yellow while the motor boosts, dimmer while it sustains
      const v = _a.copy(m.vel).norm(), dist = m.pos.dist(R.cam.pos), on = m.t < MSL_DROP + m.def.accT ? 1 : 0.45, w = Math.max(0.55, dist * 3.2 / ppu) * (0.9 + 0.2 * Math.random()), L = (3.2 + w * 3) * (0.6 + 0.4 * on), z = 1.5;
      FXQ.quad(m.pos.x - v.x * (z + L), m.pos.y - v.y * (z + L), m.pos.z - v.z * (z + L), m.pos.x - v.x * z, m.pos.y - v.y * z, m.pos.z - v.z * z, w, 1, 0.62, 0.26, (0.9 + 1.7 * smooth(4, 40, dist)) * on);
      const gs = Math.max(6, dist * 0.02) * smooth(2, 30, dist); FX.glow(m.pos.x - v.x * (z + 0.6), m.pos.y - v.y * (z + 0.6), m.pos.z - v.z * (z + 0.6), gs, 1, 0.6, 0.28, 0.55 * on);
    }
    // burning magnesium: a blinding point with a wide warm glow
    for (const f of this.flares) { const k = (0.8 + 0.2 * Math.random()) * Math.min(1, f.life * 3), d = f.pos.dist(R.cam.pos); FX.glow(f.pos.x, f.pos.y, f.pos.z, Math.max(3.4, d * 0.007), 1, 0.88, 0.7, 11 * k); FX.glow(f.pos.x, f.pos.y, f.pos.z, Math.max(30, d * 0.05), 1, 0.55, 0.26, 0.6 * k); }
  },
  // ---------- flares (cooldown + burn time from the table) ----------
  dropFlares(pl, now) {
    const P = pl.perf;
    if (!pl.alive || !(P.flareCd > 0) || pl.flareCdT > 0) return false;
    pl.flareCdT = P.flareCd; pl.flareT = P.flareDur;
    const ev = this.flareBurst(pl.pos, pl.vel, pl.key, pl.q, P.flareDur);
    Net.recordFlare(pl, pl.pos, pl.vel);
    if (pl === Game.me) AU.flare();
    return ev;
  },
  flareBurst(pos, vel, ownerKey, q, dur) {
    const made = [], life = dur || 1.6;
    const up = _b.set(0, 1, 0); if (q) up.rot(q);
    for (let i = 0; i < 4; i++) {
      const v = new V3(vel.x * 0.55 - up.x * 25 + rnd(-30, 30), vel.y * 0.55 - up.y * 25 + rnd(-30, 10), vel.z * 0.55 - up.z * 25 + rnd(-30, 30));
      const f = { flare: true, pos: pos.clone(), vel: v, life, ownerKey, alive: true, key: 'f' + (++this.fid) };
      this.flares.push(f); made.push(f);
    }
    // decoy MY missiles that are chasing that aircraft (how easily depends on the missile)
    for (const m of this.missiles) {
      if (!m.local || !m.alive || !m.target || m.target.flare || m.target.key !== ownerKey) continue;
      const d = m.pos.dist(pos);
      if (d > 3500) continue;
      const chance = m.def.decoy;
      if (Math.random() < chance) m.target = pick(made);
    }
    return made;
  },
  updateFlares(dt) {
    const F = this.flares;
    for (let i = F.length - 1; i >= 0; i--) {
      const f = F[i];
      f.life -= dt;
      if (f.life <= 0) { if (f.trail) f.trail.live = false; F.splice(i, 1); continue; }
      f.vel.scale(Math.exp(-dt * 1.4)); f.vel.y -= 14 * dt;
      f.pos.addS(f.vel, dt);
      // sparks, light on nearby aircraft and a white smoke ribbon (the glow itself is drawn in drawMissileGlow)
      f.light = (f.light || 0) - dt;
      if (f.light <= 0) { f.light = 0.09; FX.flash(f.pos, 700, 0.12, 1, 0.8, 0.55); }
      if (Math.random() < 0.7) FX.emit(f.pos.x, f.pos.y, f.pos.z, f.vel.x * 0.6 + rnd(-14, 14), f.vel.y * 0.6 + rnd(-14, 14), f.vel.z * 0.6 + rnd(-14, 14), rnd(0.15, 0.4), 0.16, 0.1, 1, 0.75, 0.45, 4, 1, 12, 3);
      if (!f.trail) f.trail = Trails.start({ life: 2.6, w0: 0.35, w1: 2.6, r: 0.93, g: 0.93, b: 0.93, a: 0.7, gap: 6 }); Trails.add(f.trail, f.pos.x, f.pos.y, f.pos.z, Math.min(1, f.life * 2));
    }
  },
};
const MS_M = M4.create();
function segDist(a, b, c) {
  const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, dd = dx * dx + dy * dy + dz * dz;
  const s = dd > 0 ? clamp(((c.x - a.x) * dx + (c.y - a.y) * dy + (c.z - a.z) * dz) / dd, 0, 1) : 0;
  return Math.hypot(a.x + dx * s - c.x, a.y + dy * s - c.y, a.z + dz * s - c.z);
}
