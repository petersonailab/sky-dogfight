// ===================== guns, missiles, flares, radar & lock-on =====================
const MSL_DROP = 0.2;          // s of free fall after release before the motor lights
const MSL_SEE = 120 * DEG;     // in flight the seeker loses a target further off the missile's axis than this
// Helmet sight: while the pilot looks around (pl.hms = line of sight), the lock cone of the missile table sits around the
// eyes instead of the nose, as far off it as the seeker can look (radar missiles: as far as the radar scans).
// `hold`: half-angle around the eyes that keeps a lock, and the head on the target; `keep`: s a finished lock survives after the
// eyes went back to the front; `see`, `eye`: an aircraft this close (m) and this near the line of sight is in view;
const HMS = { hold: 12 * DEG, slack: 5 * DEG, keep: 3, see: LOCK_IR_SHORT * 1000, eye: 15 * DEG };
// "Three-nine" manoeuvre: a missile that a player keeps at the 3 or 9 o'clock position loses them. ang: how far from exactly
// abeam still counts, time: s it has to stay there, fall: s until the progress is gone again. AI pilots cannot do this.
const BEAM = { ang: 30 * DEG, time: 0.35, fall: 0.35 };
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
  // how fast the distance between two aircraft shrinks (m/s)
  closing(a, b) { const x = b.pos.x - a.pos.x, y = b.pos.y - a.pos.y, z = b.pos.z - a.pos.z; return -((b.vel.x - a.vel.x) * x + (b.vel.y - a.vel.y) * y + (b.vel.z - a.vel.z) * z) / (Math.hypot(x, y, z) || 1); },
  // The arena is large. As long as neither radar nor eyes have found an enemy, the ground station names the nearest one: only where and how
  // far, and nobody within 5 km (whoever sneaks up that close stays a surprise). Looked up five times a second
  vector(me, now) {
    if (this.vecT && this.vecOf === me && now - this.vecT < 200 && now >= this.vecT) return this.vec && this.vec.alive ? this.vec : null; this.vecT = now; this.vecOf = me; this.vec = null; let bd = 1e12;
    for (const t of Game.planes) { if (t === me || !t.alive || t.wreck || (me.team && t.team === me.team)) continue; if (this.detects(me, t)) { this.vec = null; break; } const d = t.pos.distSq(me.pos); if (d > 2.5e7 && d < bd) { bd = d; this.vec = t; } }
    return this.vec;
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
    const vm = pl.vm || pl.model, si = pl.def.bays ? null : pl.storeInstances(), it = si && si.find(s => s.slot === (type === 'ir' ? 21 : 1) + firedBefore);
    const pyl = it ? [it.M[12], it.M[13], it.M[14]] : (type === 'ir' ? vm.pylI : vm.pylR)[firedBefore] || [0, -1.2, 0];   // leaves from the very place where it has been hanging
    const pos = _a.set(pyl[0], pyl[1], pyl[2]).rot(pl.q).add(pl.pos).clone();
    const down = pl.up(_b).scale(-8);
    const tgt = pl.lock.locked && pl.lock.w === M ? pl.lock.t : null;
    const ms = { id: ++this.mid, key: Net.myPeer + ':' + this.mid, owner: pl, ownerKey: pl.key, ownerIdx: pl.idx, local: true, def: M,
      pos, prev: pos.clone(), vel: pl.vel.clone().add(down), v0: pl.speed, target: tgt, t: 0, run: 0, alive: true, q: new Q().copy(pl.q), team: pl.team };
    if (pl.def.bays) this.stow(ms, pl, pyl, BAY.out);
    this.missiles.push(ms);
    if (pl.mslLeft(type) <= 0) { const other = type === 'ir' ? 'rad' : 'ir'; if (pl.mslLeft(other) > 0) pl.wsel = other; }
    if (pl === Game.me) { if (ms.t < 0) AU.bay(); else AU.launch(); } else if (Game.view) AU.boom(pl.pos.dist(Game.view.pos) * 3, false);
    return ms;
  },
  // Aircraft that carry their missiles inside (F-22): the missile first stays at its place `at` while the doors of its bay open;
  // its clock runs from -left to 0. Then the launcher throws it out: from the main bay straight down, after which it flies like
  // any other; from a side bay along the rail that has swung out, with the motor already burning.
  stow(m, pl, at, left) { m.at = at; m.bay = (m.def.type === 'ir' ? 2 : 0) + (at[0] > 0 ? 1 : 0); m.t = -left; pl.openBay(m.bay, left); },
  inBay(m, dt, now) {
    const pl = m.owner; if (!pl || !pl.alive || pl.wreck) { m.alive = false; return; }   // shot down in this moment
    const ir = m.def.type === 'ir'; m.t += dt; pl.bayPoint(m.at, m.bay, m.pos); m.prev.copy(m.pos); m.vel.copy(pl.vel); m.q.copy(pl.q);
    if (pl === Game.me && !m.heard && m.t > (ir ? -0.17 : 0)) { m.heard = true; AU.launch(); }
    if (m.t < 0) return;
    if (ir) { m.t += MSL_DROP; m.rail = 0.09; m.vel.addS(pl.right(_a), m.at[0] > 0 ? 5 : -5).addS(pl.up(_b), -5); } else m.vel.addS(pl.up(_b), -8);
    m.v0 = pl.speed; if (!m.local) m.off = m.pos.clone().sub(m.snapPos).addS(m.snapVel, -clamp((now - m.snapT) / 1000 + m.lat, 0, 0.6));   // from here on it is drawn where its owner sees it
  },
  updateMissiles(dt, now) {
    const M = this.missiles;
    for (let i = M.length - 1; i >= 0; i--) {
      const m = M[i];
      if (!m.alive) { if (m.trail) m.trail.live = false; M.splice(i, 1); continue; }
      if (m.t < 0) { this.inBay(m, dt, now); continue; }
      m.prev.copy(m.pos);
      if (m.local) { // several short steps per picture: at a low frame rate a fast missile would otherwise jump past its target
        const from = m.pos.clone(), n = Math.max(1, Math.ceil(dt / 0.017));
        for (let k = 0; k < n && m.alive; k++) { const back = dt * (1 - (k + 1) / n); m.prev.copy(m.pos); this.guide(m, dt / n, back); if (m.alive) this.fuseCheck(m, now, back); }   // back: s until the end of this picture (where the aircraft already are)
        m.prev.copy(from); if (m.alive && m.target && !m.target.flare && this.beam(m, m.target, dt)) { m.target = null; m.lost = m.t; }   // flies on and blows up a moment later
      } else { // remote: dead-reckon from the latest snapshot
        m.t += dt;
        const age = clamp((now - m.snapT) / 1000 + m.lat, 0, 0.6);
        m.pos.copy(m.snapPos).addS(m.snapVel, age); if (m.off) m.pos.add(m.off.scale(Math.exp(-dt * 7)));
        m.vel.copy(m.snapVel);
        if ((now - m.seen) > 1500) { m.alive = false; this.markDead(m.key); continue; }
        // aimed at an aircraft flown here: the manoeuvre is judged on this side, like the hit
        const pl = !m.broke && m.targetKey && Game.byKey.get(m.targetKey); if (pl && pl.local && pl.alive && this.beam(m, pl, dt)) m.broke = true;
      }
      if (m.vel.lenSq() > 1) { _q.lookDir(_a.copy(m.vel).norm(), Math.abs(m.vel.y) / m.vel.len() > 0.97 ? _b.set(1, 0, 0) : _b.set(0, 1, 0)); if (m.t < 0.8) m.q.slerp(_q, 1 - Math.exp(-dt * 9)); else m.q.copy(_q); }   // leaves in the attitude of the aircraft and turns into the wind
      // smoke while the motor burns: a ribbon that widens with age, plus a few puffs that give it body
      if (m.t > MSL_DROP && m.t < MSL_DROP + m.def.accT + 2.2) {
        if (!m.trail) m.trail = Trails.start({ life: 5.5, w0: 0.42, w1: m.def.shape === 'big' ? 5.2 : 3.9, r: 0.95, g: 0.95, b: 0.94, a: m.def.thin ? 0.38 : 0.85, gap: 24, soft: 5 });   // thin: motor with little smoke
        const e = MSL_DROP + m.def.accT, th = m.t < e ? 1 : 0.55 * (1 - (m.t - e) / 2.2), v = _a.copy(m.vel).norm().scale(m.def.shape === 'big' ? -2 : -1.6); Trails.add(m.trail, m.pos.x + v.x, m.pos.y + v.y, m.pos.z + v.z, th);   // from the nozzle
        const seg = m.prev.dist(m.pos), n = Math.min(4, Math.max(1, Math.round(seg / 16 * FX.budget)));
        for (let k = 0; k < n; k++) {
          const t = (k + Math.random()) / n;
          FX.emit(m.prev.x + (m.pos.x - m.prev.x) * t, m.prev.y + (m.pos.y - m.prev.y) * t, m.prev.z + (m.pos.z - m.prev.z) * t,
            rnd(-1.2, 1.2), rnd(-1, 1.2), rnd(-1.2, 1.2), rnd(1.4, 2.4), 1.2, 6.5, 0.94, 0.94, 0.93, (m.def.thin ? 0.12 : 0.3) * th, 0.4, -0.4, 0, 2);
        }
      } else if (m.trail) { m.trail.live = false; m.trail = null; }
      if (!m.local) this.fuseCheck(m, now);
      if (m.alive && m.pos.y < WORLD.groundAt(m.pos.x, m.pos.z)) {
        if (m.local) this.detonate(m, m.pos, true);
        else { m.alive = false; this.markDead(m.key); }
      }
      // it was after me and has lost me (three-nine, flares, flew past): the HUD says so
      const me = Game.me, on = !!me && m.alive && !m.broke && (m.local ? m.target === me : m.targetKey === me.key); if (m.onMe && !on && m.alive && me && me.alive) { me.evaded = now; AU.evade(); } m.onMe = on;
    }
  },
  // progress of the three-nine manoeuvre against one missile; true once the missile has lost the aircraft
  beam(m, pl, dt) {
    if (pl.bot || m.t < MSL_DROP) return false;
    const d = _w1.subV(m.pos, pl.pos), abeam = Math.abs(d.dot(pl.vel)) <= Math.sin(BEAM.ang) * (d.len() || 1) * (pl.vel.len() || 1);
    m.beam = clamp((m.beam || 0) + (abeam ? dt / BEAM.time : -dt / BEAM.fall), 0, 1); return m.beam >= 1;
  },
  // heads for the point where the target will be, turning as hard as the missile can. In a corner that would be too tight
  // it slows down just enough to make it, so it never circles round its target
  guide(m, dt, back = 0) {
    const D = m.def, T = m.target; m.t += dt;
    if (m.t > D.life || m.run > D.far * 1000 || m.t > m.lost + 0.8) { this.detonate(m, m.pos, false); return; }
    if (m.t < MSL_DROP) { m.vel.y -= 9.81 * dt; m.pos.addS(m.vel, dt); return; }
    const ta = m.t - MSL_DROP, vdir = _w3.copy(m.vel).norm(); let ns = ta < D.accT ? lerp(m.v0, D.v, ta / D.accT) : D.v;
    if (T && !(ta < m.rail) && (T.flare ? T.life > 0 : (T.alive && !T.wreck))) {
      const r = _w4.subV(T.pos, m.pos).addS(T.vel, -back), rl = r.len() || 1;
      if (Math.acos(clamp(r.dot(vdir) / rl, -1, 1)) > MSL_SEE) m.target = null;
      else {
        r.addS(T.vel, rl / Math.max(ns, 300)).norm(); const a = Math.acos(clamp(r.dot(vdir), -1, 1)), s = Math.min(a, D.turnR * dt), side = _w5.copy(r).addS(vdir, -r.dot(vdir)), l = side.len();
        if (l > 1e-6) vdir.scale(Math.cos(s)).addS(side, Math.sin(s) / l).norm();
        if (a > 0.05) ns = Math.min(ns, Math.max(300, D.turnR * rl / (2 * Math.sin(Math.min(a, Math.PI / 2)))));
      }
    }
    m.vel.copy(vdir).scale(ns); m.run += ns * dt;
    m.pos.addS(m.vel, dt);
  },
  // proximity fuse (distance from the skin of the aircraft, whose size is added) — evaluated by the side that owns the target
  fuseCheck(m, now, back = 0) {
    if (!m.alive || m.broke || (m.local && m.t < MSL_DROP + 0.15)) return;
    const T = m.target, D = m.def;
    if (m.local && T && T.flare) {
      if (segDist(m.prev, m.pos, _w1.copy(T.pos).addS(T.vel, -back)) < (D.blast || D.prox)) this.detonate(m, m.pos, true);
      return;
    }
    const tk = m.local ? (T && !T.flare ? T.key : '') : m.targetKey;
    if (!tk) return; // unguided or decoyed: harmless
    for (const pl of Game.planes) {
      if (!pl.local || pl.key !== tk || !pl.alive || pl.wreck || pl === m.owner || (m.team && pl.team === m.team)) continue;
      const d = segDist(m.prev, m.pos, _w1.copy(pl.pos).addS(pl.vel, -back)) - (m.local ? 0 : m.vel.len() * 0.012);   // somebody else's missile: where it is drawn is an estimate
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
      const pl = m.owner; if (pl) m.q.copy(pl.q);
      if (pl && pl.def.bays && pl.alive) {   // still in its bay? Then it is held there, and the doors open, on this side too
        const p = _a.set(x, y, z).sub(pl.snapPos).irot(pl.snapQ), vm = pl.vm || pl.model; let at = null, bd = 2.4; for (const q of m.def.type === 'ir' ? vm.pylI : vm.pylR) { const d = Math.hypot(p.x - q[0], p.y - q[1], p.z - q[2]); if (d < bd) { bd = d; at = q; } }
        if (at) this.stow(m, pl, at, clamp(BAY.out - (lat || LAT) - 0.03, 0.05, BAY.out));
      }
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
      const hm = HD.missile(m.def.id); R.motion(m, m.q, m.pos); R.body = m.pos;
      if (hm && R.pxSize(m.pos, hm.len) > 6) { // hi-detail model once it is more than a few pixels long
        M4.fromQP(MS_M, m.q, m.pos, hm.sc);
        R.drawHD(hm.m, MS_M, look, hm.g0, hm.g1, hm.tint);
        continue;
      }
      const sc = m.def.shape === 'big' ? 1.35 : m.def.shape === 'ir' ? 0.82 : 1;
      M4.fromQP(MS_M, m.q, m.pos, sc);
      R.drawPlane(SHARED.missile, MS_M, look);
    }
    R.body = null;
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
    // burning magnesium: a blinding point, an orange streak behind it and a warm glow around (dimmer where there is no tone mapping)
    const lo = R.direct ? 0.22 : 1;
    for (const f of this.flares) {
      const k = (0.78 + 0.22 * Math.random()) * Math.min(1, f.life * 2.2) * lo, d = f.pos.dist(R.cam.pos), sp = f.vel.len() || 1, L = (9 + sp * 0.05) / sp, near = smooth(4, 30, d);
      FXQ.quad(f.pos.x - f.vel.x * L, f.pos.y - f.vel.y * L, f.pos.z - f.vel.z * L, f.pos.x, f.pos.y, f.pos.z, Math.max(1.15, d * 4.6 / ppu), 1, 0.4, 0.09, 2.5 * k * near);
      FX.glow(f.pos.x, f.pos.y, f.pos.z, Math.max(2.1, d * 0.0052), 1, 0.74, 0.42, 7.5 * k * near); FX.glow(f.pos.x, f.pos.y, f.pos.z, Math.max(Math.min(13, d * 0.2), d * 0.034), 1, 0.4, 0.11, 0.42 * k * near);
    }
  },
  // ---------- flares (cooldown and duration from the table) ----------
  // One press sends out a whole salvo, pair after pair to the left and right, that opens into two wings of smoke. Every
  // missile chasing the aircraft gets one chance per salvo to go for a flare instead (how big depends on the missile).
  dropFlares(pl, now) {
    const P = pl.perf;
    if (!pl.alive || !(P.flareCd > 0) || pl.flareCdT > 0) return false;
    pl.flareCdT = P.flareCd; pl.flareT = P.flareDur;
    this.salvo(pl); Net.recordFlare(pl, pl.pos, pl.vel);
    if (pl === Game.me) AU.flare();
    return true;
  },
  salvo(pl) {
    const d = R.cam.pos.dist(pl.pos), pairs = Math.round((d > 4000 ? 6 : d > 1800 ? 12 : 24) * (FX.budget < 1 ? 0.5 : 1));   // fewer far away and on phones
    pl.salvo = { pairs, i: 0, t: 0, gap: (pl.perf.flareDur || 1.6) / pairs, seen: [] };
  },
  updateSalvo(pl, dt) {
    const S = pl.salvo; let last = null; if (!pl.alive) { pl.salvo = null; return; } S.t += dt;
    for (; S.i < S.pairs && S.t >= S.i * S.gap; S.i++) for (const side of [1, -1]) last = this.throwFlare(pl, S.i, side, S.t - S.i * S.gap);
    if (last) for (const m of this.missiles) {
      if (!m.local || !m.alive || m.target !== pl || S.seen.includes(m) || m.pos.dist(pl.pos) > 3500) continue;
      S.seen.push(m); if (Math.random() < m.def.decoy) m.target = last;
    }
    if (S.i >= S.pairs) pl.salvo = null;
  },
  // j: number of the pair (its angle below the wing runs through the fan), late: s since it should have left
  throwFlare(pl, j, side, late) {
    const r = pl.right(_a), u = pl.up(_b), f = pl.fwd(_c), an = lerp(-16, 64, (j * 0.382 + 0.1) % 1) * DEG, e = rnd(50, 74);
    const v = pl.vel.clone().addS(r, side * Math.cos(an) * e).addS(u, -Math.sin(an) * e).addS(f, -rnd(2, 22));
    const pos = pl.pos.clone().addS(r, side * 0.9).addS(u, -0.7).addS(f, -pl.model.length * 0.24).addS(pl.vel, -late).addS(v, late), life = rnd(2.4, 3.3);
    const x = { flare: true, pos, vel: v, life, ownerKey: pl.key, alive: true, key: 'f' + (++this.fid), lead: side > 0 && j % 5 === 0 };
    this.flares.push(x); if (this.flares.length > 340) { const o = this.flares.shift(); o.life = 0; if (o.trail) o.trail.live = false; } return x;
  },
  updateFlares(dt) {
    for (const pl of Game.planes) if (pl.salvo) this.updateSalvo(pl, dt);
    const F = this.flares, q = FX.budget;
    for (let i = F.length - 1; i >= 0; i--) {
      const f = F[i];
      f.life -= dt;
      if (f.life <= 0) { if (f.trail) f.trail.live = false; F.splice(i, 1); continue; }
      f.vel.scale(Math.exp(-dt * 0.62)); f.vel.y -= 13 * dt;
      f.pos.addS(f.vel, dt);
      // sparks, light on nearby aircraft and a white smoke ribbon (the glow itself is drawn in drawMissileGlow)
      if (f.lead && (f.light = (f.light || 0) - dt) <= 0) { f.light = 0.09; FX.flash(f.pos, 1100, 0.12, 1, 0.78, 0.5); }
      if (Math.random() < 0.42 * q) FX.emit(f.pos.x, f.pos.y, f.pos.z, f.vel.x * 0.7 + rnd(-13, 13), f.vel.y * 0.7 + rnd(-13, 13), f.vel.z * 0.7 + rnd(-13, 13), rnd(0.2, 0.55), 0.17, 0.1, 1, 0.7, 0.36, 4, 1, 14, 3);
      if (!f.trail) f.trail = Trails.start({ life: 4.8, w0: 0.28, w1: 3.1, r: 0.97, g: 0.96, b: 0.95, a: 0.8, gap: q < 1 ? 11 : 7 }); Trails.add(f.trail, f.pos.x, f.pos.y, f.pos.z, Math.min(1, f.life * 1.6));
    }
  },
};
const MS_M = M4.create();
function segDist(a, b, c) {
  const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, dd = dx * dx + dy * dy + dz * dz;
  const s = dd > 0 ? clamp(((c.x - a.x) * dx + (c.y - a.y) * dy + (c.z - a.z) * dz) / dd, 0, 1) : 0;
  return Math.hypot(a.x + dx * s - c.x, a.y + dy * s - c.y, a.z + dz * s - c.z);
}
