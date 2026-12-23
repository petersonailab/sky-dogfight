// ===================== head-up display =====================
// Jets: flight symbology in the style of a real fighter HUD (speed / altitude / heading tapes, pitch ladder, flight path
// marker, target box, launch zone, gun funnel). In the cockpit it sits on the HUD glass; outside it floats over the scene
// with displays in the corners. Piston fighters get a reflector sight and round dials instead.
const HUDG = { w: Math.tan(17 * DEG), up: Math.tan(12 * DEG), dn: Math.tan(10.5 * DEG) }; // half size of the HUD glass (tangents), shared with the cockpit model
const HUD = {
  cv: null, c: null, W: 0, H: 0, dpr: 1, hitT: -1e9, hurts: [], pen: null, u: 1, gMax: 1,
  col: '#5cff95', foe: '#ff6f5f', ally: '#7cc0ff', warn: '#ffcf4a', font: '"B612 Mono", ui-monospace, Menlo, monospace', cjk: '"Noto Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif',
  tmp: { x: 0, y: 0, w: 0, on: false }, tmp2: { x: 0, y: 0, w: 0, on: false },
  init(cv) { this.cv = cv; this.c = cv.getContext('2d'); this.pen = new Pen(this.c); this.disp = $('disp'); },
  resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = window.innerWidth, H = window.innerHeight;
    if (this.cv.width !== Math.round(W * dpr) || this.cv.height !== Math.round(H * dpr)) { this.cv.width = Math.round(W * dpr); this.cv.height = Math.round(H * dpr); }
    this.W = W; this.H = H; this.dpr = dpr;
  },
  hitMark(now) { this.hitT = now; },
  hurt(from, now) { if (from) this.hurts.push({ p: from.clone(), t: now }); if (this.hurts.length > 6) this.hurts.shift(); },
  // nothing to show (menu)
  off() { this.clear(); this.disp.hidden = true; this.bayR = null; },
  clear() { this.c.setTransform(this.dpr, 0, 0, this.dpr, 0, 0); this.c.globalAlpha = 1; this.c.clearRect(0, 0, this.W, this.H); },
  // normal lettering (names, Chinese)
  text(s, x, y, size, color, align = 'left', weight = 500) {
    const c = this.c; c.font = `${weight} ${size}px ${this.cjk}`; c.textAlign = align; c.textBaseline = 'middle'; c.lineJoin = 'round';
    c.strokeStyle = 'rgba(0,8,14,0.5)'; c.lineWidth = 2.2; c.strokeText(s, x, y); c.fillStyle = color; c.fillText(s, x, y);
  },
  // small figures next to a target
  fig(s, x, y, size, color, align = 'center') { const c = this.c; c.font = `400 ${size}px ${this.font}`; c.textAlign = align; c.textBaseline = 'middle'; c.strokeStyle = 'rgba(0,8,14,0.5)'; c.lineWidth = 2.2; c.strokeText(s, x, y); c.fillStyle = color; c.fillText(s, x, y); },
  // compatibility for simple shapes: one path, outlined
  stroke(color, w = 1.6) { this.pen.end(color, w, 0.35); },
  draw(now, dt) {
    this.clear(); this.shown = false; this.all(now, dt); if (this.disp.hidden === this.shown) this.disp.hidden = !this.shown;
  },
  all(now, dt) {
    const G = Game, me = G.me; if (!me || !G.active) return;
    const W = this.W, H = this.H, small = this.small = Input.touch || W < 760 || H < 480, prop = !!me.st.prop; this.prop = prop;
    this.u = small ? clamp(H / 640, 0.62, 0.95) : clamp(H / 860, 0.74, 1.75); this.col = prop ? '#ffc46b' : '#5cff95'; this.dt = dt;
    this.ppx = (H / 2) / Math.tan(R.cam.fov / 2); this.inside = CAM.mode === 1 && me.alive && !small; this.cam1 = CAM.mode === 1 && me.alive; this.eyes = Input.look.on && me.alive;
    this.warns = []; this.bayR = null; if (me.alive) this.frame(me);
    this.drawTargets(now, small);
    if (me.alive) { if (prop) this.drawSight(me, now, small); else this.drawSelf(now, small); this.drawAim(me); if (this.eyes) this.helmet(me, now, small); this.warnings(me, now, small); } else AU.setLock(0);
    if (me.alive && !this.inside) this.corners(me, now, small);
    this.drawFeed(now, small);
    this.drawHurts(now);
  },
  // where the symbology goes: around the nose on the HUD glass, around the screen centre outside
  frame(me) {
    const P = this.tmp, W = this.W, H = this.H, F = this.F || (this.F = {}); this.nose = false; this.bx = W / 2; this.by = H / 2;
    if (R.project(_b.copy(this.cam1 ? R.cam.pos : me.pos).addS(me.fwd(_a), 1000), P) && P.on) { this.bx = P.x; this.by = P.y; this.nose = true; }
    if (this.inside) { F.x = this.bx; F.y = this.by; F.w = HUDG.w * this.ppx * 0.655; F.h = HUDG.up * this.ppx; F.u = Math.min(this.u, F.w / 172); const g = _b.set(0, (HUDG.up - HUDG.dn) * 0.3, -0.585).applyM(Cockpit.m); F.gx = this.bx; F.gy = this.by; if (R.project(g, P)) { F.gx = P.x; F.gy = P.y; } }
    else { F.x = W / 2; F.y = H * 0.5; F.u = this.u; F.w = Math.min(290 * this.u, W / 2 - (this.small ? 66 : 96)); if (Input.touch) F.w = Math.max(84, Math.min(F.w, W / 2 - UI.pad - 66 * this.u - 4)); F.h = H * 0.5 - (this.small ? 58 : 46); }   // phones: numbers left of the buttons, compass below the bar at the top
  },
  // ---------- jet HUD ----------
  drawSelf(now, small) {
    const c = this.c, me = Game.me, F = this.F, u = F.u, g = this.col, n = this.pen, P = this.tmp, dk = this.inside ? 0.3 : 0.4, f = me.fwd(_a).clone(), w = me.curW(), L = me.lock, lw = clamp(1.5 * u, 1.1, 2);
    if (this.inside && !this.nose) { // looking away from the HUD (the helmet sight has its own symbols)
      if (this.eyes) return;
      const y = this.H * 0.8, k = this.u; n.begin().t(Math.round(me.speed * 3.6), this.W / 2 - 60 * k, y, 14 * k, 'right').t(Math.round(me.pos.y), this.W / 2 + 60 * k, y, 14 * k).t('G ' + me.g.toFixed(1), this.W / 2, y, 11 * k, 'center').end(g, 1.5 * k, 0.4); return;
    }
    c.save(); if (this.inside) { const gw = HUDG.w * this.ppx * 1.0, gh = (HUDG.up + HUDG.dn) * this.ppx / 2 * 1.02; c.beginPath(); if (c.roundRect) c.roundRect(F.gx - gw, F.gy - gh, gw * 2, gh * 2, gw * 0.2); else c.rect(F.gx - gw, F.gy - gh, gw * 2, gh * 2); c.clip(); }
    n.begin(); let vx = F.x, vy = F.y, fpm = false;
    if (me.speed > 5 && R.project(_b.copy(R.cam.pos).addS(_c.copy(me.vel).norm(), 1000).add(this.cam1 ? ZERO3 : _d.copy(me.pos).sub(R.cam.pos)), P) && P.on) { vx = P.x; vy = P.y; fpm = true; }
    if (this.nose) { const x = this.bx, y = this.by; n.l(x - 13 * u, y, x - 4 * u, y).l(x + 4 * u, y, x + 13 * u, y).l(x, y - 13 * u, x, y - 4 * u).l(x, y + 4 * u, x, y + 9 * u); }
    if (fpm) n.arc(vx, vy, 6 * u).l(vx - 6 * u, vy, vx - 17 * u, vy).l(vx + 6 * u, vy, vx + 17 * u, vy).l(vx, vy - 6 * u, vx, vy - 13 * u);
    // tapes: speed left, altitude right, heading on top
    const kmh = me.speed * 3.6, alt = me.pos.y, hdg = ((Math.atan2(f.x, -f.z) * RAD) + 360) % 360, xl = F.x - F.w, xr = F.x + F.w, ty = this.inside ? F.y : F.y, half = (this.inside ? 74 : 104) * u;
    const tape = (x, sd, v, min, maj, ppu, lab) => { for (let q = Math.ceil((v - half / ppu) / min) * min; q <= v + half / ppu; q += min) { if (q < 0) continue; const y = ty - (q - v) * ppu, big = Math.abs(q % maj) < 1e-6; n.l(x, y, x + sd * (big ? 11 : 6) * u, y); if (big && Math.abs(y - ty) > 17 * u) n.t(lab(q), x + sd * 15 * u, y, 9.5 * u, sd < 0 ? 'right' : 'left'); } n.p(x - sd * 3 * u, ty, x - sd * 11 * u, ty - 5 * u, x - sd * 11 * u, ty + 5 * u, x - sd * 3 * u, ty); };
    if (!small) { tape(xl, -1, kmh, 20, 100, 0.52 * u, q => q); tape(xr, 1, alt, 50, 200, 0.26 * u, q => (q / 1000).toFixed(1)); }
    const big = (small ? 15 : 13.5) * u, bw = 66 * u; n.box(xl - bw - (small ? 0 : 14 * u), ty - 12.5 * u, bw, 25 * u).box(xr + (small ? 0 : 14 * u), ty - 12.5 * u, bw, 25 * u);
    n.t(Math.round(kmh), xl - (small ? 6 : 20) * u, ty, big, 'right').t(Math.round(alt), xr + bw + (small ? -6 : 8) * u, ty, big, 'right');
    this.heading(F.x, F.y - F.h + (this.inside ? 26 * u : small ? 4 : 10), hdg, 25, (small ? 110 : 150) * u, u);
    // bank scale under the symbology
    const right = me.right(_c), up = me.up(_d), bank = Math.atan2(right.y, up.y), br = (this.inside ? 84 : 128) * u, bx = F.x, by = F.y + (this.inside ? 0 : 14 * u);
    if (!this.eyes || this.inside) for (const a of [-45, -30, -20, -10, 0, 10, 20, 30, 45]) { const t = (90 + a) * DEG, l = (a % 30 === 0 ? 11 : 6) * u; n.l(bx + Math.cos(t) * br, by + Math.sin(t) * br, bx + Math.cos(t) * (br + l), by + Math.sin(t) * (br + l)); }
    if (!this.eyes || this.inside) { const t = Math.PI / 2 - clamp(bank, -52 * DEG, 52 * DEG), a = [br - 2 * u, 0, br - 11 * u, 0.055, br - 11 * u, -0.055]; n.p(bx + Math.cos(t) * a[0], by + Math.sin(t) * a[0], bx + Math.cos(t + a[3]) * a[2], by + Math.sin(t + a[3]) * a[2], bx + Math.cos(t + a[5]) * a[4], by + Math.sin(t + a[5]) * a[4], bx + Math.cos(t) * a[0], by + Math.sin(t) * a[0]); }
    // data blocks under the tapes
    this.gMax = Math.max(this.gMax * Math.exp(-this.dt * 0.12), Math.abs(me.g)); const y0 = ty + (small ? 30 : half / u + 22) * u, ls = 17 * u, fs = 10.5 * u, xa = xl - (small ? 0 : 14 * u) - bw, xb = xr + (small ? 0 : 14 * u);
    n.t('G ' + me.g.toFixed(1), xa, ty - (small ? 26 : half / u + 16) * u, fs).t('M ' + (me.speed / 340).toFixed(2), xa, y0, fs); const gl = this.inside ? 0 : 1; if (!small && gl) n.t('MAX ' + this.gMax.toFixed(1), xa, y0 + ls, fs);
    if (w) { const left = me.mslLeft(w.m.type); if (!small) n.t((w.m.type === 'ir' ? 'SRM ' : 'MRM ') + left, xa, y0 + ls * (1 + gl), fs).t(left && Game.canFight() ? 'ARM' : 'SIM', xa, y0 + ls * (2 + gl), fs); }
    if (alt < 1500) n.t('R ' + Math.round(alt), xb, y0, fs); else n.t('ALT', xb, y0, fs);
    n.t((me.vel.y >= 0 ? '+' : '-') + Math.abs(Math.round(me.vel.y)), xb, ty - (small ? 26 : half / u + 16) * u, fs);
    n.end(g, lw, dk);
    this.ladder(me, f, vx, vy, u, dk);
    // seeker limits: dashed = target must be inside to start a lock, thin = keep it inside while locking
    if (w && this.nose && !this.eyes && me.mslLeft(w.m.type) > 0) {
      const r0 = Math.tan(w.m.fov0R) * this.ppx, r1 = Math.tan(w.m.fov1R) * this.ppx; c.setLineDash([4 * u, 7 * u]); n.begin().arc(this.bx, this.by, r0).end(L.t ? 'rgba(92,255,149,0.4)' : 'rgba(92,255,149,0.75)', 1.2); c.setLineDash([]);
      if (L.t && r1 > r0 + 2) n.begin().arc(this.bx, this.by, r1).end('rgba(255,207,74,0.42)', 1.1);
    }
    this.zone(me, now, xr, ty, half, u, lw, dk, xb, y0, ls, fs);
    this.gun(me, now, u, lw, dk);
    c.restore();
  },
  // strip of the compass, `span` degrees to each side over `sp` pixels, with the exact figure below
  heading(cx, y, hdg, span, sp, u) {
    const n = this.pen, k = sp / span; for (let d = Math.ceil((hdg - span) / 5) * 5; d <= hdg + span; d += 5) { const x = cx + (d - hdg) * k, dd = ((d % 360) + 360) % 360; n.l(x, y, x, y - (dd % 10 === 0 ? 8 : 4) * u); if (dd % 10 === 0 && Math.abs(x - cx) > 0) n.t(String(dd / 10).padStart(2, '0'), x, y - 16 * u, 9 * u, 'center'); }
    n.p(cx, y + 3 * u, cx - 5 * u, y + 11 * u, cx + 5 * u, y + 11 * u, cx, y + 3 * u).t(String(Math.round(hdg) % 360).padStart(3, '0'), cx, y + 21 * u, 11 * u, 'center');
  },
  // pitch lines that stay fixed to the horizon; solid above, dashed below, tips point to the horizon
  ladder(me, f, vx, vy, u, dk) {
    const c = this.c, n = this.pen, P = this.tmp, P2 = this.tmp2, yaw = Math.atan2(-f.x, -f.z), pt = Math.asin(clamp(f.y, -1, 1)) * RAD, lim = (this.inside ? 0.92 : 1) * (this.small ? 120 : 168) * u, o = this.cam1 ? ZERO3 : _e.copy(me.pos).sub(R.cam.pos);
    for (const neg of [0, 1]) {
      n.begin(); let any = false;
      for (let p = neg ? -85 : 0; p <= (neg ? -5 : 85); p += 5) {
        if (Math.abs(p - pt) > 24) continue; const t = p * DEG, cp = Math.cos(t), dir = _c.set(-Math.sin(yaw) * cp, Math.sin(t), -Math.cos(yaw) * cp);
        if (!R.project(_b.copy(R.cam.pos).add(o).addS(dir, 1000), P) || !P.on) continue; const x = P.x, y = P.y; if (Math.hypot(x - vx, y - vy) > lim) continue;
        if (!R.project(_b.copy(R.cam.pos).add(o).addS(dir, 1000).addS(_d.set(Math.cos(yaw), 0, -Math.sin(yaw)), 40), P2)) continue;
        const dx = P2.x - x, dy = P2.y - y, l = Math.hypot(dx, dy) || 1, ax = dx / l, ay = dy / l, a0 = (p ? 26 : 30) * u, a1 = (p ? 68 : 150) * u, k = p > 0 ? 7 * u : -7 * u, a = Math.atan2(ay, ax); any = true;
        n.l(x - ax * a1, y - ay * a1, x - ax * a0, y - ay * a0).l(x + ax * a0, y + ay * a0, x + ax * a1, y + ay * a1);
        if (p) { n.l(x - ax * a1, y - ay * a1, x - ax * a1 - ay * k, y - ay * a1 + ax * k).l(x + ax * a1, y + ay * a1, x + ax * a1 - ay * k, y + ay * a1 + ax * k); if (!neg) { n.t(Math.abs(p), x + ax * (a1 + 13 * u), y + ay * (a1 + 13 * u), 8.5 * u, 'center', a); n.t(Math.abs(p), x - ax * (a1 + 13 * u), y - ay * (a1 + 13 * u), 8.5 * u, 'center', a); } }
      }
      if (any) { if (neg) c.setLineDash([7 * u, 5 * u]); n.end(this.inside ? this.col : 'rgba(92,255,149,0.62)', 1.25, dk * 0.7); c.setLineDash([]); }
    }
  },
  // launch zone scale for the selected missile, range and closure of the target, shoot cue
  zone(me, now, xr, ty, half, u, lw, dk, xb, y0, ls, fs) {
    const n = this.pen, L = me.lock, w = me.curW(), T = L.t; if (!w || !T) return; const M = w.m, d = _b.subV(T.pos, me.pos), dist = d.len(), vc = -((T.vel.x - me.vel.x) * d.x + (T.vel.y - me.vel.y) * d.y + (T.vel.z - me.vel.z) * d.z) / (dist || 1);
    const x = xr - 26 * u, top = ty - half, bot = ty + half, full = M.range * 1.12, Y = r => bot - (bot - top) * clamp(r / full, 0, 1);
    n.begin().l(x, top, x, bot).l(x - 5 * u, Y(M.range), x + 5 * u, Y(M.range)).l(x - 9 * u, Y(M.range * 0.62), x, Y(M.range * 0.62)).l(x - 9 * u, Y(M.range * 0.62), x - 9 * u, Y(M.range * 0.12)).l(x - 9 * u, Y(M.range * 0.12), x, Y(M.range * 0.12));
    const yy = Y(dist); n.p(x + 2 * u, yy, x + 10 * u, yy - 5 * u, x + 10 * u, yy + 5 * u, x + 2 * u, yy).t(Math.round(vc * 3.6), x - 14 * u, yy, 8 * u, 'right');
    n.t('F ' + (dist / 1000).toFixed(1), xb, y0 + ls, fs).t('T ' + flightTime(M, me.speed, dist * M.v / (M.v + Math.max(0, vc - me.speed))).toFixed(0) + 'S', xb, y0 + ls * 2, fs).end(L.locked ? '#eafff0' : this.col, lw, dk);
    if (!this.eyes && (this.inside || !this.small)) this.cue(me, now, this.F.x, this.F.y - (this.inside ? 58 : 98) * u, u);
  },
  // state of the lock in one word; SHOOT flashes while the target is in range
  cue(me, now, x, y, u) {
    const L = me.lock; if (!L.t) return; const hot = L.locked && L.t.pos.dist(me.pos) < L.w.range * 0.96;
    if (!hot || Math.floor(now / 130) % 2 === 0) this.pen.begin().t(hot ? 'SHOOT' : L.locked ? 'LOCK' : 'ACQ', x, y, 15 * u, 'center').end(hot ? '#ffffff' : L.locked ? this.warn : this.col, clamp(1.9 * u, 1.3, 2.5), 0.4);
  },
  // ---------- helmet sight ----------
  // Follows the pilot's eyes while looking around: aiming cross, lock ring of the selected missile, how far the eyes are off
  // the nose (amber beyond what the missile can do). In the cockpit it also repeats the flight data once the HUD is out of view.
  helmet(me, now, small) {
    const S = Input.look, c = this.c, n = this.pen, P = this.tmp, u = this.u, g = this.col, w = me.curW(), M = w && me.mslLeft(w.m.type) > 0 ? w.m : null, T = me.lock.t, lw = clamp(1.5 * u, 1.1, 2), dk = 0.4;
    if (!R.project(_b.copy(this.cam1 ? R.cam.pos : me.pos).addS(S.dir, 1000), P) || !P.on) return; const x = P.x, y = P.y, off = Math.acos(clamp(S.dir.dot(me.fwd(_a)), -1, 1));
    if (this.inside && !T && !S.tgt && S.dir.dot(me.up(_b)) < -0.42) { n.begin().l(x - 9 * u, y, x - 3 * u, y).l(x + 3 * u, y, x + 9 * u, y).end('rgba(92,255,149,0.5)', lw); return; }   // eyes on the instruments: out of the way
    n.begin().l(x - 17 * u, y, x - 5 * u, y).l(x + 5 * u, y, x + 17 * u, y).l(x, y - 17 * u, x, y - 5 * u).l(x, y + 5 * u, x, y + 17 * u).end(g, lw, dk); let r = 40 * u;
    if (M) {
      const lim = W.hmsLimit(me, M), far = off > lim; r = Math.max(Math.tan(M.fov0R) * this.ppx, 26 * u); c.setLineDash([4 * u, 7 * u]); n.begin().arc(x, y, r).end(far ? 'rgba(255,207,74,0.6)' : T ? 'rgba(92,255,149,0.45)' : 'rgba(92,255,149,0.85)', 1.3); c.setLineDash([]);
      n.begin(); for (let i = 0; i < 4; i++) { const a = Math.PI / 4 + i * Math.PI / 2; n.l(x + Math.cos(a) * r, y + Math.sin(a) * r, x + Math.cos(a) * (r + 8 * u), y + Math.sin(a) * (r + 8 * u)); } n.t('HMS ' + Math.round(off * RAD) + '°/' + Math.round(lim * RAD) + '°', x, y + r + 17 * u, 9.5 * u, 'center').end(far ? this.warn : g, lw * 0.9, dk);
      if (far) this.text(M.type === 'rad' && me.mI > 0 && off < me.def.wI.m.gimR ? (Input.touch ? '按「換彈」改用紅外線彈' : '按 Q 改用紅外線彈') : '離機頭太遠，鎖不到', x, y + r + 35 * u, small ? 11 : 13, this.warn, 'center', 600);
      if (!small) this.cue(me, now, x, y - r - 17 * u, u);
    }
    if (!this.inside || (this.nose && off < 30 * DEG)) return;
    const dx = Math.max(150 * u, r + 40 * u), bw = 62 * u, bh = 24 * u, fs = 10.5 * u, ls = 17 * u, los = ((Math.atan2(S.dir.x, -S.dir.z) * RAD) + 360) % 360; n.begin();
    this.heading(x, y - Math.max(124 * u, r + 70 * u), los, 15, 84 * u, u); n.box(x - dx - bw, y - bh / 2, bw, bh).box(x + dx, y - bh / 2, bw, bh).t(Math.round(me.speed * 3.6), x - dx - 7 * u, y, 13.5 * u, 'right').t(Math.round(me.pos.y), x + dx + bw - 7 * u, y, 13.5 * u, 'right');
    n.t('G ' + me.g.toFixed(1), x - dx - bw, y - bh / 2 - 11 * u, fs).t('M ' + (me.speed / 340).toFixed(2), x - dx - bw, y + bh / 2 + 12 * u, fs).t((me.vel.y >= 0 ? '+' : '-') + Math.abs(Math.round(me.vel.y)), x + dx, y - bh / 2 - 11 * u, fs);
    if (M) n.t((M.type === 'ir' ? 'SRM ' : 'MRM ') + me.mslLeft(M.type), x - dx - bw, y + bh / 2 + 12 * u + ls, fs); if (T) n.t('F ' + (T.pos.dist(me.pos) / 1000).toFixed(1), x + dx, y + bh / 2 + 12 * u, fs); n.end(g, lw, dk);
  },
  // gun: lead pipper with range arc on the nearest foe in front, and the funnel (where rounds fired just now are)
  gun(me, now, u, lw, dk) {
    const c = this.c, n = this.pen, P = this.tmp, g = this.col, T = this.gunTarget(me);
    if (now - this.hitT < 140) { const x = this.bx, y = this.by, a = 6 * u, b = 15 * u; n.begin().l(x - b, y - b, x - a, y - a).l(x + b, y - b, x + a, y - a).l(x - b, y + b, x - a, y + a).l(x + b, y + b, x + a, y + a).end('#ffffff', lw * 1.6, dk); }
    if (!T) return; const bs = me.st.bullet || 1000, dist = me.pos.dist(T.pos);
    if (dist < 1500 && !this.prop) { // funnel for a 11 m wing span
      const Lp = [], Rp = []; for (let i = 0; i < 9; i++) { const t = 0.16 + i * 0.15, r = bs * t; _q.fromRotVec(-me.rate.x * t, me.rate.y * t, me.rate.z * t); _q2.copy(me.q).mul(_q); const p = _b.set(0, 0, -1).rot(_q2).scale(r).add(this.cam1 ? R.cam.pos : me.pos); p.y -= 2 * t * t; if (!R.project(p, P) || !P.on) break; const s = _c.set(1, 0, 0).rot(me.q), x = P.x, y = P.y, k = 5.5 * this.ppx / Math.max(P.w, 1); if (!R.project(p.addS(s, 5.5), P)) break; const l = Math.hypot(P.x - x, P.y - y) || 1, dx = (P.x - x) / l * k, dy = (P.y - y) / l * k; Lp.push(x - dx, y - dy); Rp.push(x + dx, y + dy); }
      if (Lp.length > 6) n.begin().p(...Lp).p(...Rp).end('rgba(92,255,149,0.6)', 1.2, dk * 0.6);
    }
    const lead = _b.copy(T.pos).addS(_c.subV(T.vel, me.vel), dist / bs);
    if (R.project(lead, P) && P.on) {
      const d = Math.hypot(P.x - this.bx, P.y - this.by), hot = d < 14 * u && dist < 900, r = 17 * u, x = P.x, y = P.y; n.begin().arc(x, y, r); for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; n.l(x + Math.cos(a) * r, y + Math.sin(a) * r, x + Math.cos(a) * (r + 3.5 * u), y + Math.sin(a) * (r + 3.5 * u)); } n.arc(x, y, 1.6 * u); n.end(hot ? '#ffffff' : g, hot ? lw * 1.4 : lw * 0.9, dk);
      if (dist < 1400) n.begin().arc(x, y, r - 4 * u, -Math.PI / 2, -Math.PI / 2 + TAU * clamp(dist / 1400, 0, 1)).end(hot ? '#ffffff' : g, lw * 1.5);
      if (d > r + 6 * u && d < 260 * u && this.nose) n.begin().l(this.bx + (x - this.bx) / d * 15 * u, this.by + (y - this.by) / d * 15 * u, x - (x - this.bx) / d * r, y - (y - this.by) / d * r).end('rgba(92,255,149,0.4)', 1);
    }
  },
  // ---------- reflector sight ----------
  drawSight(me, now, small) {
    const n = this.pen, u = this.F.u, g = this.col; if (this.nose) { const x = this.bx, y = this.by, r = 0.05 * this.ppx * 1.15; n.begin().arc(x, y, r).arc(x, y, 1.4 * u); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; if (i === 3) continue; n.l(x + Math.cos(a) * r, y + Math.sin(a) * r, x + Math.cos(a) * r * 1.45, y + Math.sin(a) * r * 1.45); } n.l(x - r * 0.3, y, x - r * 0.12, y).l(x + r * 0.12, y, x + r * 0.3, y); n.end(g, 1.7 * u, 0.25); }
    this.gun(me, now, u, 1.4 * u, 0.3);
    if (small) { const F = this.F; n.begin().t(Math.round(me.speed * 3.6), F.x - F.w, F.y, 15 * u, 'right').t(Math.round(me.pos.y), F.x + F.w, F.y, 15 * u).end(g, 1.6 * u, 0.35); }
  },
  // steering cue of the mouse
  drawAim(me) {
    const n = this.pen, P = this.tmp; if (Input.locked) { if (R.project(_b.copy(this.cam1 ? R.cam.pos : me.pos).addS(Input.aimDir, 1000), P) && P.on) n.begin().arc(P.x, P.y, 10).end('rgba(255,255,255,0.8)', 1.5, 0.3); }
    else if (!Input.touch && Input.mouseIn && Input.scheme === 'mouse' && !UI.paused && !this.eyes) n.begin().arc(Input.mx, Input.my, 9).l(Input.mx - 3, Input.my, Input.mx + 3, Input.my).l(Input.mx, Input.my - 3, Input.mx, Input.my + 3).end('rgba(255,255,255,0.8)', 1.5, 0.3);
  },
  warnings(me, now, small) {
    const W = this.W, H = this.H, u = this.u, n = this.pen, warns = [], ahead = me.pos.y + me.vel.y * 3.2, blink = Math.floor(now / 230) % 2 === 0, inc = this.incoming(me), rwr = this.lockedBy(me);
    if (inc.n) { warns.push(['飛彈接近', 'MISSILE', this.foe]); AU.warn(clamp(1 - inc.d / 6000, 0.05, 1)); }
    else if (now - me.evaded < 1600) warns.push(['飛彈脫鎖', 'EVADED', this.col]);
    else if (rwr === 2) { warns.push(['被鎖定', 'LOCKED', this.foe]); AU.rwr(2); }
    else if (rwr === 1) { warns.push(['被雷達瞄準', 'SPIKE', this.warn]); AU.rwr(1); }
    const pull = ahead < 30 || (me.pos.y < 120 && me.vel.y < -5); if (pull) { warns.push(['拉起', 'PULL UP', this.foe]); const s = 150 * u; if (blink) n.begin().l(W / 2 - s, H / 2 - s * 0.7, W / 2 + s, H / 2 + s * 0.7).l(W / 2 + s, H / 2 - s * 0.7, W / 2 - s, H / 2 + s * 0.7).end(this.prop ? 'rgba(255,99,83,0.5)' : this.col, 3 * u, 0.2); AU.voice('pull', now); }
    if (me.speed < me.perf.vs * 1.05) warns.push(['失速', 'STALL', this.warn]);
    if (me.invUntil > now) warns.push([`重生保護 ${((me.invUntil - now) / 1000).toFixed(1)}`, 'SHIELD', this.col]);
    if (me.outT > 0) warns.push([`返回戰區 ${Math.ceil(6 - me.outT)}`, 'BOUNDARY', this.warn]);
    if (me.abLock) warns.push([me.st.prop ? 'WEP 冷卻中' : '後燃器冷卻中', 'A/B', this.warn]);
    if (me.st.heat && me.gunLock > 0) warns.push([`機砲過熱 ${me.gunLock.toFixed(1)}`, 'GUN HOT', this.warn]);
    let y = small ? Math.max(H * 0.2, 100) : H * 0.235; const c = this.c;
    for (const [zh, en, col] of warns) { const fs = (small ? 14 : 17) * u, hot = col === this.foe; c.font = `700 ${fs}px ${this.cjk}`; const w1 = c.measureText(zh).width, w2 = n.width(en, fs * 0.72), w = w1 + w2 + 34 * u, x = W / 2 - w / 2; c.globalAlpha = hot && !blink ? 0.55 : 1; c.fillStyle = hot ? 'rgba(74,6,4,0.72)' : 'rgba(44,30,2,0.62)'; c.fillRect(x, y - fs * 0.85, w, fs * 1.7); c.strokeStyle = col; c.lineWidth = 1.4; c.strokeRect(x, y - fs * 0.85, w, fs * 1.7); n.begin().t(en, x + 10 * u, y, fs * 0.72).end(col, 1.5 * u); c.fillStyle = col; c.textAlign = 'right'; c.textBaseline = 'middle'; c.fillText(zh, x + w - 10 * u, y + 0.5); c.globalAlpha = 1; y += fs * 2.05; }
    for (const m of inc.list) this.edgeArrow(m.pos, this.foe, 15 * u, now, true); if (inc.n && !this.prop) this.threeNine(me, inc.list, now, y, small);
  },
  // how to shake off a missile: the clock around the aircraft (up = straight ahead) with a red arrow for the nearest missile
  // and the two green arcs at 3 and 9 o'clock it has to be brought into; the arc fills up until the missile has lost us
  threeNine(me, list, now, ty, small) {
    const c = this.c, n = this.pen, u = this.u, x = this.W / 2, y = this.H / 2 + (small ? 14 : 0), r = small ? Math.min(this.H * 0.285, this.F.w - 8) : this.H * (this.inside ? 0.3 : 0.265); let m = null, d = 1e9;   // phones: between the speed and the altitude
     for (const q of list) { const k = q.pos.dist(me.pos); if (k < d) { d = k; m = q; } }
    const v = _b.subV(m.pos, me.pos), f = _c.copy(me.vel).norm(), th = Math.acos(clamp(v.dot(f) / (v.len() || 1), -1, 1)), side = v.z * f.x - v.x * f.z >= 0 ? 1 : -1, a = -Math.PI / 2 + side * th, ok = Math.abs(th - Math.PI / 2) <= BEAM.ang, k = m.beam || 0, w = (small ? 4 : 6) * u;
    for (const s of [1, -1]) { const q = s > 0 ? 0 : Math.PI, hot = ok && s === side; n.begin().arc(x, y, r, q - BEAM.ang, q + BEAM.ang).end(hot ? 'rgba(92,255,149,0.95)' : 'rgba(92,255,149,0.55)', hot ? w * 0.6 : w * 0.45, 0.35); if (hot && k > 0.02) n.begin().arc(x, y, r - w * 1.3, q - BEAM.ang, q - BEAM.ang + 2 * BEAM.ang * k).end('#ffffff', w); if (!small) n.begin().t(s > 0 ? '3' : '9', x + s * (r + 13 * u), y, 11 * u, 'center').end(this.col, 1.5 * u, 0.4); }
    const z = (small ? 10 : 14) * u * (1 + 0.12 * Math.sin(now * 0.02)), px = x + Math.cos(a) * (r - w * 3.2), py = y + Math.sin(a) * (r - w * 3.2); c.beginPath(); c.moveTo(px + Math.cos(a) * z, py + Math.sin(a) * z); for (const t of [2.5, -2.5]) c.lineTo(px + Math.cos(a + t) * z * 0.9, py + Math.sin(a + t) * z * 0.9); c.closePath(); c.strokeStyle = 'rgba(0,0,0,0.5)'; c.lineWidth = 3; c.stroke(); c.fillStyle = ok ? '#ffffff' : this.foe; c.fill();
    const tx = ok ? '保持住！' : '三九機動：轉彎，讓紅箭頭進入綠色弧線', fs = small ? 11.5 : 14 * u; c.font = `700 ${fs}px ${this.cjk}`; if (small) ty = y + r + 14; else if (this.inside) ty = this.H * 0.235 - 29 * u; const tw = c.measureText(tx).width + 20; c.fillStyle = ok ? 'rgba(10,70,36,0.72)' : 'rgba(4,16,10,0.6)'; c.fillRect(x - tw / 2, ty - fs * 0.85, tw, fs * 1.75); c.fillStyle = ok ? '#ffffff' : this.col; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(tx, x, ty + 0.5);
  },
  // ---------- corner displays (outside view) ----------
  // Every display is an element of its own in front of the HUD. The browser keeps it on the screen, so it only costs
  // something when its page is redrawn; its frame is drawn once.
  corners(me, now, small) {
    const c = this.c, W = this.W, H = this.H, u = this.u;
    if (small) { // very small windows (and phones): a round scope top left, one status line at the bottom
      const px = s => Math.min(512, Math.round(s * this.dpr / 16) * 16), s = clamp(H * 0.27, 84, 132), y = 56, x = 14 + UI.notch[0]; MFD.palette(this.prop); if (this.prop) { const q = MFD.draw('spot', px(s * 1.15), now, 90); c.drawImage(q.cv, x - s * 0.05, y - s * 0.05, s * 1.12, s * 1.12); this.status(me, small, u); return; } const p = MFD.draw('hsd', px(s * 1.3), now, 110); c.save(); c.beginPath(); c.arc(x + s / 2, y + s / 2, s / 2, 0, TAU); c.clip(); c.globalAlpha = 0.86; c.drawImage(p.cv, x - s * 0.11, y - s * 0.24, s * 1.22, s * 1.22); c.restore(); this.pen.begin().arc(x + s / 2, y + s / 2, s / 2).end(MFD.DIM, 1.5); this.status(me, small, u); return;
    }
    // the two radar pictures on the left are the big ones; they stay clear of the status line in the middle
    const k = clamp((W / 2 - 185 * u - 54) / (490 * u), 0.7, 1), s = 300 * u * k, q = 190 * u * k, t = 216 * u, e = 150 * u;
    if (this.prop) { const d = s * 0.94, g = Math.min(118 * u, (W / 2 - 105 * u - 40 - d) / 3 - 6); this.panels([['spot', 16, H - d - 14, d, 50]].concat(['asi', 'alt', 'att'].map((n, i) => [n, 26 + d + i * (g + 6), H - g - 14, g, 45])), now, false); }
    else this.panels([['hsd', 14, H - s - 16, s, 40], ['rwr', 24 + s, H - q - 16, q, 50], ['sms', W - t - 14, H - t - 16, t, 110], ['eng', W - t - 24 - e, H - e - 16, e, 90]], now, true);
    if (me.def.bays) this.bayCam(me, now, W - t - 14, H - 2 * t - 28, t); else if (this.bayEl) this.bayEl.hidden = true;
    this.status(me, small, u);
  },
  // Weapon bay camera (F-22): a display above the stores page while a bay is open. Here only its frame and lettering; the picture in
  // the hole of the frame is drawn by Main.bayView
  bayCam(me, now, x, y, t) {
    if (me.bay.some(b => b > 0) || me.bayT.some(b => b > 0)) this.bayTill = now + 260; const on = now < this.bayTill && UI.prefs.bayCam && me.hd && !R.direct && y > 90 * this.u, s = Math.round(t), b = Math.round(s * 0.075), key = s + ',' + this.dpr; let e = this.bayEl; x = Math.round(x); y = Math.round(y);
    if (!on) { if (e) e.hidden = true; return; }
    if (!e || this.bayKey !== key) { if (e) e.remove(); e = this.bayEl = this.bezel(s, b); this.bayKey = key; }
    if (e.parentNode !== this.disp) this.disp.appendChild(e); e.hidden = false; const css = `left:${x}px;top:${y}px;width:${s}px;height:${s}px`; if (this.bayCss !== css || !e.style.width) { this.bayCss = css; e.style.cssText = css; }
    this.bayR = { x: x + b, y: y + b, s: s - 2 * b }; this.c.clearRect(x, y, s, s); const n = this.pen, u = s / 216, i = me.bayI, w = 1.25 * u, m = W.missiles.find(q => q.owner === me && q.bay === i && q.t < 0.9), txt = m && m.t < 0 ? (me.bay[i] > 0.97 ? 'OPEN' : 'OPENING') : m ? 'AWAY' : me.bay[i] >= 1 ? 'OPEN' : me.bay[i] > 0 ? 'CLOSING' : 'CLOSED';
    n.begin().t('WPN BAY', x + b + 8 * u, y + b + 13 * u, 9 * u).t(i < 2 ? (i ? 'MAIN R' : 'MAIN L') : i & 1 ? 'SIDE R' : 'SIDE L', x + s - b - 8 * u, y + b + 13 * u, 9 * u, 'right').t(txt, x + s / 2, y + s - b - 12 * u, 9 * u, 'center').end(this.col, w, 0.4);
  },
  // L: [page, x, y, size, ms between two pictures]; at most two pages are redrawn per frame
  panels(L, now, frames) {
    const D = this.disp, key = L.map(a => a[0] + Math.round(a[1]) + ',' + Math.round(a[2]) + ',' + Math.round(a[3])).join(';') + this.dpr, P = L.map(a => { const s = Math.round(a[3]), b = frames ? Math.round(s * 0.075) : 0; return { n: a[0], x: Math.round(a[1]), y: Math.round(a[2]), s, b, px: Math.min(900, Math.round((s - 2 * b) * this.dpr)), every: a[4] }; });
    if (this.dispKey !== key) {
      this.dispKey = key; D.textContent = ''; const put = (cv, x, y, s) => { cv.style.cssText = `left:${x}px;top:${y}px;width:${s}px;height:${s}px`; D.appendChild(cv); };
      for (const p of P) { put(MFD.page(p.n, p.px).cv, p.x + p.b, p.y + p.b, p.s - 2 * p.b); if (frames) put(this.bezel(p.s, p.b), p.x, p.y, p.s); }
    }
    let left = 2; for (let i = 0; i < P.length && left; i++) { const p = P[(this.dispI = ((this.dispI || 0) + 1) % P.length)]; if (MFD.draw(p.n, p.px, now, p.every).t === now) left--; }
    this.shown = true;
  },
  // the frame of a display with its row of keys on each side, a hole in the middle and a sheen on the glass
  bezel(s, b) {
    const cv = document.createElement('canvas'), n = Math.round(s * this.dpr), c = cv.getContext('2d'); cv.width = cv.height = n; c.scale(n / s, n / s);
    const g = c.createLinearGradient(0, 0, 0, s); g.addColorStop(0, '#30353a'); g.addColorStop(0.5, '#1d2125'); g.addColorStop(1, '#121517'); c.fillStyle = g; c.beginPath(); if (c.roundRect) c.roundRect(0.5, 0.5, s - 1, s - 1, s * 0.05); else c.rect(0.5, 0.5, s - 1, s - 1); c.fill(); c.strokeStyle = 'rgba(255,255,255,0.13)'; c.lineWidth = 1; c.stroke();
    c.fillStyle = '#454b51'; for (let i = 0; i < 5; i++) { const q = s * (0.21 + i * 0.145), k = s * 0.055, t = b * 0.5; c.fillRect(q - k / 2, b * 0.24, k, t); c.fillRect(q - k / 2, s - b * 0.74, k, t); c.fillRect(b * 0.24, q - k / 2, t, k); c.fillRect(s - b * 0.74, q - k / 2, t, k); }
    c.clearRect(b, b, s - 2 * b, s - 2 * b); const q = c.createLinearGradient(0, 0, s, s); q.addColorStop(0, 'rgba(255,255,255,0.07)'); q.addColorStop(0.45, 'rgba(255,255,255,0.012)'); q.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = q; c.fillRect(b, b, s - 2 * b, s - 2 * b); return cv;
  },
  // compact line: hull, gun, missiles, flares
  status(me, small, u) {
    const n = this.pen, c = this.c, W = this.W, H = this.H, cx = W / 2, y = H - (small ? 20 : 26), d = me.def, g = this.col, hp = clamp(me.hp / me.st.hp, 0, 1), bw = (small ? 130 : 190) * u, hc = hp > 0.5 ? g : hp > 0.25 ? this.warn : this.foe, by = y - 19 * u;
    c.fillStyle = 'rgba(0,10,6,0.42)'; c.fillRect(cx - bw / 2 - 2, by - 5 * u, bw + 4, 8 * u); c.fillStyle = hc; for (let i = 0; i < 20; i++) if (i / 20 < hp) c.fillRect(cx - bw / 2 + i * bw / 20 + 1, by - 3 * u, bw / 20 - 2, 4 * u);
    const dim = this.prop ? 'rgba(255,196,107,0.55)' : 'rgba(92,255,149,0.5)', segs = [me.st.heat ? (me.gunLock > 0 ? ['GUN HOT ' + me.gunLock.toFixed(1), this.foe] : ['GUN ' + Math.round(me.heat * 100) + '%', me.heat > 0.7 ? this.warn : g]) : ['GUN ' + Math.floor(me.ammo), g]];
    const clean = s => s.replace(/[^A-Za-z0-9.\- ]/g, ''); if (d.wR) segs.push([(me.wsel === 'rad' ? '>' : '') + clean(d.wR.m.short) + ' ' + me.mR, me.wsel === 'rad' ? '#ffffff' : dim]); if (d.wI) segs.push([(me.wsel === 'ir' ? '>' : '') + clean(d.wI.m.short) + ' ' + me.mI, me.wsel === 'ir' ? '#ffffff' : dim]);
    if (me.perf.flareCd > 0) segs.push(me.flareCdT > 0 ? ['FLR ' + me.flareCdT.toFixed(1), this.warn] : ['FLR RDY', g]); if (small || this.prop) segs.push([(me.st.prop ? 'WEP ' : 'A/B ') + me.abFuel.toFixed(0) + 'S', me.abLock ? this.foe : me.abOn ? '#ffb347' : dim]);
    const h = (small ? 10 : 10.5) * u, gap = 18 * u; let x = cx - (segs.reduce((s, a) => s + n.width(a[0], h), 0) + gap * (segs.length - 1)) / 2; for (const [s, col] of segs) { n.begin().t(s, x, y, h).end(col, 1.35 * u, 0.4); x += n.width(s, h) + gap; }
    n.begin().t(Math.max(0, Math.round(me.hp)) + '/' + me.st.hp, cx, by - 14 * u, h * 0.86, 'center').end(hc, 1.2 * u, 0.4);
  },
  gunTarget(me) {
    let best = null, bs = 1e9; const f = me.fwd(_c);
    for (const t of Game.planes) {
      if (t === me || !t.alive || t.wreck || (me.team && t.team === me.team)) continue;
      const d = _d.subV(t.pos, me.pos), dist = d.len(); if (dist > 1600) continue;
      const ang = Math.acos(clamp(d.dot(f) / (dist || 1), -1, 1)); if (ang > 30 * DEG) continue;
      const s = ang * 1000 + dist * 0.2; if (s < bs) { bs = s; best = t; }
    }
    return best;
  },
  // 0 = nobody, 1 = an enemy is locking me, 2 = an enemy has a lock on me
  lockedBy(me) {
    let s = 0;
    for (const p of Game.planes) {
      if (p === me || !p.alive || p.wreck || (me.team && p.team === me.team)) continue;
      if (p.local) { if (p.lock.t === me) s = Math.max(s, p.lock.locked ? 2 : 1); }
      else if (p.rLockKey === me.key) s = Math.max(s, p.rLockState);
    }
    return s;
  },
  incoming(me) {
    const out = { n: 0, d: 1e9, list: [] };
    for (const m of W.missiles) {
      if (!m.alive || m.broke || m.t < 0) continue;
      const tk = m.local ? (m.target && !m.target.flare ? m.target.key : '') : m.targetKey;
      if (tk !== me.key) continue;
      const d = m.pos.dist(me.pos); if (d > 12500) continue;
      out.n++; out.d = Math.min(out.d, d); out.list.push(m);
    }
    return out;
  },
  // ---------- targets (helmet display: visible in every direction) ----------
  // first all the boxes, then the lettering, which looks for a free place next to its box
  drawTargets(now, small) {
    const c = this.c, me = Game.me, P = this.tmp, n = this.pen, u = this.u, offs = [], seen = [], busy = this.busy = [];
    for (const t of Game.planes) {
      if (t === me || !t.alive || t.wreck) continue;
      const ally = me.team && t.team === me.team;
      // enemies only get a box when my radar or eyes pick them up
      if (!ally && !(me.alive ? W.detects(me, t) || me.lock.t === t : R.cam.pos.dist(t.pos) < 3000)) continue;
      const col = ally ? this.ally : this.foe, dist = R.cam.pos.dist(t.pos);
      if (!R.project(t.pos, P) || !P.on) { if (!ally) offs.push([t, dist]); continue; }
      const px = Math.max(9 * u, t.model.radius * 0.8 / Math.max(1, P.w) * this.ppx), s = Math.min(px, 64 * u), x = P.x, y = P.y, lk = me.alive && me.lock.t === t, k = s * 0.42; n.begin();
      if (ally) n.arc(x, y, s * 0.9); else if (lk && me.lock.locked) n.box(x - s, y - s, s * 2, s * 2); else n.p(x - s, y - s + k, x - s, y - s, x - s + k, y - s).p(x + s - k, y - s, x + s, y - s, x + s, y - s + k).p(x + s, y + s - k, x + s, y + s, x + s - k, y + s).p(x - s + k, y + s, x - s, y + s, x - s, y + s - k);
      n.end(col, 1.5, 0.35); busy.push([x - s, y - s, x + s, y + s]);
      if (dist < 20000) { seen.push({ t, ally, col, dist, x, y, s, lk }); const hp = clamp((t.hp || 0) / t.st.hp, 0, 1); if (!ally && t.local && hp < 1 && dist < 6000) { c.fillStyle = 'rgba(0,0,0,0.5)'; c.fillRect(x - s, y - s - 4, s * 2, 2.5); c.fillStyle = col; c.fillRect(x - s, y - s - 4, s * 2 * hp, 2.5); } }
      if (lk) {
        const L = me.lock; if (L.locked) { const r = s + 11 * u, tx = L.w ? L.w.short.replace(/[^A-Z0-9.\- ]/gi, '') : ''; n.begin().p(x, y - r, x + r, y, x, y + r, x - r, y, x, y - r).end(this.foe, 2.3, 0.35); n.begin().t(tx, x + r + 5, y - 7 * u, 8.6 * u).t('LOCK', x + r + 5, y + 7 * u, 8.6 * u).end(this.foe, 1.4, 0.4); busy.push([x - r, y - r, x + r, y + r], [x + r + 3, y - 13 * u, x + r + 7 + n.width(tx, 8.6 * u), y + 13 * u]); AU.setLock(2, L.w && L.w.type); }
        else { const r = lerp(s + 62 * u, s + 11 * u, L.p), a = now * 0.0016; n.begin(); for (let i = 0; i < 4; i++) n.arc(x, y, r, a + i * Math.PI / 2, a + i * Math.PI / 2 + 1.05); n.end(this.warn, 1.8, 0.3); n.begin().arc(x, y, s + 7 * u, -Math.PI / 2, -Math.PI / 2 + TAU * L.p).end(this.warn, 2.2); AU.setLock(1, L.w && L.w.type); }
      }
    }
    if (!me.lock.t || !me.alive) AU.setLock(0);
    this.labels(seen, me, now, small);
    offs.sort((a, b) => a[1] - b[1]);
    offs.slice(0, 4).forEach(([t, d]) => this.edgeArrow(t.pos, me.lock.t === t ? this.warn : this.foe, 10 * u, now, false, d));
  },
  // Name, distance, type and closing speed of the aircraft in view. Places in order of preference: name above and figures below the
  // box, everything to the right, to the left, above, below. The nearest ones choose first; a place that was good on the last
  // picture is kept, so that nothing jumps about. Where nothing is free the figures are left out, except for the target of the lock.
  labels(seen, me, now, small) {
    const F = this.F, u = this.u, k = small ? 0.9 : clamp(u, 0.95, 1.35), busy = this.busy, c = this.c, f1 = 12 * k, f2 = 11 * k, f3 = 10 * k, lh = 13.5 * k;
    if (F && me.alive && !small) { // the scales and figures of the HUD
      const h = (this.inside ? 74 : 104) * F.u, w = 80 * F.u; if (!this.inside || this.nose) busy.push([F.x - F.w - w, F.y - h, F.x - F.w + 4, F.y + h], [F.x + F.w - 34 * F.u, F.y - h, F.x + F.w + w, F.y + h]); { const y = F.y - F.h + (this.inside ? 26 * F.u : 10); if (!this.inside || this.nose) busy.push([F.x - 154 * F.u, y - 22 * F.u, F.x + 154 * F.u, y + 29 * F.u]); }
      if (me.lock.t && !this.eyes) busy.push([F.x - 36 * F.u, F.y - (this.inside ? 68 : 110) * F.u, F.x + 36 * F.u, F.y - (this.inside ? 48 : 86) * F.u]);
    }
    const W1 = this.tw || (this.tw = new Map()), width = (s, font) => { const q = font + s; let w = W1.get(q); if (w === undefined) { if (W1.size > 600) W1.clear(); c.font = font; w = c.measureText(s).width; W1.set(q, w); } return w; };
    const A = `600 ${f1.toFixed(1)}px ${this.cjk}`, B = `400 ${f2.toFixed(1)}px ${this.font}`, C = `400 ${f3.toFixed(1)}px ${this.font}`, hit = r => { let a = 0; for (const b of busy) { const x = Math.min(r[2], b[2]) - Math.max(r[0], b[0]), y = Math.min(r[3], b[3]) - Math.max(r[1], b[1]); if (x > 0 && y > 0) a += x * y; } if (r[0] < 4 || r[2] > this.W - 4 || r[1] < 50) a += 400; return a; };
    seen.sort((a, b) => (b.lk - a.lk) || a.dist - b.dist);
    for (const q of seen) {
      const { t, x, y, s } = q, v = _b.subV(t.pos, me.pos), vc = -((t.vel.x - me.vel.x) * v.x + (t.vel.y - me.vel.y) * v.y + (t.vel.z - me.vel.z) * v.z) / (v.len() || 1);
      const L = [[t.name, A, f1], [q.dist < 1000 ? Math.round(q.dist) + ' m' : (q.dist / 1000).toFixed(1) + ' km', B, f2]]; if (t.invUntil > now) L.push(['重生保護', A, f1]);
      else if (!q.ally && !small && q.dist < 12500) L.push([(t.tag || (t.tag = {}))[t.def.id] || (t.tag[t.def.id] = t.def.en.replace(/^EUROFIGHTER /, '').replace(/^(MIRAGE|BF) (\S+).*/, '$1 $2').replace(/^(?!MIRAGE|BF)(\S+).*/, '$1')), C, f3, ' ' + (vc >= 0 ? '+' : '−') + Math.abs(Math.round(vc * 3.6))]);
      for (const l of L) l.w = width(l[0], l[1]) + (l[3] ? l[3].length * width('0', l[1]) : 0);
      const wa = L[0].w, wb = Math.max(...L.slice(1).map(l => l.w)), wm = Math.max(wa, wb), n = L.length, g = s + 7 * k, mid = y - (n - 1) * lh / 2;
      // rectangles taken by each place, and where its first line goes
      const at = i => (i === 0 ? [[x - wa / 2, y - s - 4 - lh, x + wa / 2, y - s - 3], [x - wb / 2, y + s + 3, x + wb / 2, y + s + 3 + (n - 1) * lh]] : i === 1 ? [[x + g, mid - lh / 2, x + g + wm, mid + (n - 0.5) * lh]] : i === 2 ? [[x - g - wm, mid - lh / 2, x - g, mid + (n - 0.5) * lh]] : i === 3 ? [[x - wm / 2, y - s - 4 - n * lh, x + wm / 2, y - s - 4]] : [[x - wm / 2, y + s + 4, x + wm / 2, y + s + 4 + n * lh]]);
      let best = 0, ba = 1e9; for (const i of [t.lab || 0, 0, 1, 2, 3, 4]) { let a = 0; for (const r of at(i)) a += hit(r); if (a < ba) { ba = a; best = i; } if (!a) break; }
      t.lab = best; const bare = ba > 60 * k * k && !q.lk, R2 = at(best); for (const r of bare && !best ? R2.slice(0, 1) : R2) busy.push(r);
      const al = best === 1 ? 'left' : best === 2 ? 'right' : 'center', X = best === 1 ? x + g : best === 2 ? x - g : x, y0 = best === 0 ? y - s - 3 - lh / 2 : best === 3 ? y - s - 4 - (n - 0.5) * lh : best === 4 ? y + s + 4 + lh / 2 : mid;
      c.textAlign = al; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.strokeStyle = 'rgba(0,8,14,0.66)'; c.lineWidth = 2.6 * k; c.fillStyle = q.col;
      for (let i = 0; i < (bare ? 1 : n); i++) { const l = L[i], tx = l[0] + (l[3] || ''), Y = best === 0 && i ? y + s + 3 + (i - 0.5) * lh : y0 + i * lh; c.font = l[1]; c.strokeText(tx, X, Y); c.fillText(tx, X, Y); }
    }
  },
  edgeArrow(p, color, size, now, urgent, dist) {
    const c = this.c, W = this.W, H = this.H, v = _b.subV(p, R.cam.pos).irot(R.cam.q); let ax = v.x, ay = -v.y; const l = Math.hypot(ax, ay) || 1; ax /= l; ay /= l;
    const rx = W * 0.5 - (this.small ? 40 : 60), ry = H * 0.5 - (this.small ? 44 : 64), k = 1 / Math.sqrt((ax / rx) ** 2 + (ay / ry) ** 2), x = W / 2 + ax * k, y = H / 2 + ay * k, a = Math.atan2(ay, ax), z = urgent ? size * (1 + 0.18 * Math.sin(now * 0.02)) : size;
    c.beginPath(); c.moveTo(x + Math.cos(a) * z, y + Math.sin(a) * z); c.lineTo(x + Math.cos(a + 2.55) * z * 0.85, y + Math.sin(a + 2.55) * z * 0.85); c.lineTo(x - Math.cos(a) * z * 0.25, y - Math.sin(a) * z * 0.25); c.lineTo(x + Math.cos(a - 2.55) * z * 0.85, y + Math.sin(a - 2.55) * z * 0.85); c.closePath(); c.strokeStyle = 'rgba(0,0,0,0.45)'; c.lineWidth = 3; c.stroke(); c.fillStyle = color; c.fill();
    if (dist && !this.small) this.pen.begin().t((dist / 1000).toFixed(1), x - Math.cos(a) * size * 1.9, y - Math.sin(a) * size * 1.9, 7.5 * this.u, 'center').end(color, 1.1, 0.35);
  },
  drawFeed(now, small) {
    const W = this.W - UI.notch[1], c = this.c, fs = small ? 11 : 12.5, h = small ? 19 : 23; let y = small ? 62 : 78;
    for (const f of Game.feed) {
      const age = now - f.t; if (age > 7000) continue; c.globalAlpha = age > 6000 ? 1 - (age - 6000) / 1000 : 1; c.font = `600 ${fs}px ${this.cjk}`;
      const parts = f.k ? [[f.k, f.kc], [f.w, '#c9d2d6'], [f.v, f.vc]] : [[f.v, f.vc], [f.w, '#c9d2d6']], ws = parts.map(p => c.measureText(p[0]).width), tot = ws.reduce((a, b) => a + b, 0) + 12 * (parts.length - 1) + 20; let x = W - 14 - tot;
      c.fillStyle = f.me ? 'rgba(54,38,6,0.66)' : 'rgba(8,13,17,0.5)'; c.fillRect(x, y - h / 2 + 1, tot, h - 2); c.fillStyle = f.me ? this.warn : 'rgba(255,255,255,0.22)'; c.fillRect(W - 14, y - h / 2 + 1, 2, h - 2); x += 10; c.textAlign = 'left'; c.textBaseline = 'middle';
      parts.forEach((p, i) => { c.fillStyle = p[1]; c.fillText(p[0], x, y + 0.5); x += ws[i] + 12; }); c.globalAlpha = 1; y += h + 2;
    }
  },
  // direction of recent hits
  drawHurts(now) {
    const c = this.c, W = this.W, H = this.H; this.hurts = this.hurts.filter(h => now - h.t < 1300);
    for (const h of this.hurts) { const v = _b.subV(h.p, R.cam.pos).irot(R.cam.q), t = -Math.PI / 2 + Math.atan2(v.x, -v.z), r = Math.min(W, H) * 0.3, al = 1 - (now - h.t) / 1300, g = c.createRadialGradient(W / 2, H / 2, r * 0.86, W / 2, H / 2, r * 1.12); g.addColorStop(0, 'rgba(255,60,40,0)'); g.addColorStop(0.55, `rgba(255,60,40,${(0.75 * al).toFixed(2)})`); g.addColorStop(1, 'rgba(255,60,40,0)'); c.strokeStyle = g; c.lineWidth = r * 0.2; c.lineCap = 'butt'; c.beginPath(); c.arc(W / 2, H / 2, r, t - 0.34, t + 0.34); c.stroke(); }
  },
};
