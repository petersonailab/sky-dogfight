// ===================== cockpit displays (drawn on 2D canvases) =====================
// Pen: HUD-style vector lettering and line work. Everything of one colour goes into a single path, so a whole display
// costs only a few strokes. Letters sit on a 4 x 6 grid (y down), each stroke is a list of grid points.
const GLYPH = (() => {
  const G = { 0: '10 30 41 45 36 16 05 01 10', 1: '11 20 26|16 36', 2: '01 10 30 41 42 06 46', 3: '01 10 30 41 42 33 44 45 36 16 05|13 33', 4: '36 30 04 44', 5: '40 00 03 32 43 45 36 16 05', 6: '40 20 02 05 16 36 45 44 33 13 04',
    7: '00 40 41 16', 8: '13 02 01 10 30 41 42 33 13 04 05 16 36 45 44 33', 9: '42 33 13 02 01 10 30 41 44 26 06', A: '06 02 20 42 46|04 44', B: '00 30 41 42 33 44 45 36 06 00|03 33', C: '41 30 10 01 05 16 36 45', D: '00 30 41 45 36 06 00',
    E: '40 00 06 46|03 33', F: '40 00 06|03 33', G: '41 30 10 01 05 16 36 45 43 23', H: '00 06|40 46|03 43', I: '10 30|20 26|16 36', J: '40 45 36 16 05', K: '00 06|40 03 46', L: '00 06 46', M: '06 00 23 40 46', N: '06 00 46 40', O: '10 30 41 45 36 16 05 01 10',
    P: '06 00 30 41 42 33 03', Q: '10 30 41 45 36 16 05 01 10|34 46', R: '06 00 30 41 42 33 03|23 46', S: '41 30 10 01 02 13 33 44 45 36 16 05', T: '00 40|20 26', U: '00 05 16 36 45 40', V: '00 26 40', W: '00 16 23 36 40', X: '00 46|40 06', Y: '00 23 40|23 26', Z: '00 40 06 46',
    '.': '25 26', ',': '25 17', '-': '13 33', '+': '13 33|22 24', '/': '06 40', ':': '21 22|24 25', '%': '06 40|01 00 10 11 01|36 35 45 46 36', '>': '01 43 05', '<': '41 03 45', '°': '10 20 21 11 10', '(': '30 12 14 36', ')': '10 32 34 16', '*': '12 34|32 14|21 25', '=': '02 42|04 44' };
  const o = {}; for (const k in G) o[k] = G[k].split('|').map(s => s.split(' ').map(p => [+p[0], +p[1]])); return o;
})();
class Pen {
  constructor(c) { this.c = c; this.gl = 1; }
  begin() { this.c.beginPath(); return this; }
  l(x0, y0, x1, y1) { this.c.moveTo(x0, y0); this.c.lineTo(x1, y1); return this; }
  p(...a) { const c = this.c; c.moveTo(a[0], a[1]); for (let i = 2; i < a.length; i += 2) c.lineTo(a[i], a[i + 1]); return this; }
  box(x, y, w, h) { this.c.rect(x, y, w, h); return this; }
  arc(x, y, r, a0 = 0, a1 = TAU) { this.c.moveTo(x + Math.cos(a0) * r, y + Math.sin(a0) * r); this.c.arc(x, y, r, a0, a1); return this; }
  width(s, h) { return String(s).length * h * 0.86 - h * 0.26; }
  // vector text: h = letter height, (x, y) = anchor on the middle line; ang rotates the text around the anchor
  t(s, x, y, h, align = 'left', ang = 0) {
    s = String(s).toUpperCase(); const c = this.c, k = h / 6, kx = k * 0.9, adv = h * 0.86; let ox = align === 'right' ? -this.width(s, h) : align === 'center' ? -this.width(s, h) / 2 : 0; const cs = Math.cos(ang), sn = Math.sin(ang);
    for (const ch of s) { const g = GLYPH[ch]; if (g) for (const st of g) for (let i = 0; i < st.length; i++) { const u = ox + st[i][0] * kx, v = (st[i][1] - 3) * k, X = x + u * cs - v * sn, Y = y + u * sn + v * cs; if (i) c.lineTo(X, Y); else c.moveTo(X, Y); } ox += adv; }
    return this;
  }
  // draws the path: a soft halo and a bright core; dark = outline strength that keeps it readable on white clouds
  end(color, w = 1.5, dark = 0) {
    const c = this.c; c.lineCap = 'round'; c.lineJoin = 'round';
    if (dark) { c.strokeStyle = `rgba(0,14,6,${dark})`; c.lineWidth = w + 2.6; c.stroke(); }
    if (this.gl) { c.globalAlpha *= 0.26; c.strokeStyle = color; c.lineWidth = w * 3.2; c.stroke(); c.globalAlpha /= 0.26; }
    c.strokeStyle = color; c.lineWidth = w; c.stroke(); return this;
  }
}

// outlines of the aircraft seen from above, taken once from their 3-D models (a whole era in one picture)
const Outline = {
  cache: {}, n: 160,
  get(def) { if (!this.cache[def.id]) this.make(AC_DEFS.filter(d => d.era === def.era)); return this.cache[def.id]; },
  make(list) {
    const n = this.n, C = 4, gl = R.gl, rows = Math.ceil(list.length / C), W2 = n * C, H2 = n * rows, px = new Uint8Array(W2 * H2 * 4), rad = list.map(d => acModel(d).radius * 1.03);
    if (R.gl2 && !R.direct) {
      const T = R.target(W2, H2, { fmt: 'rgba8', depth: true }), V = M4.create(), P = M4.create(), q = new Q().lookDir(new V3(0, -1, 0), new V3(0, 0, -1)), look = { bones: null, firedR: 99, firedI: 99 };
      M4.view(V, q, ZERO3); R.bindTarget(T); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); R.blend(null);
      list.forEach((d, i) => { P.fill(0); P[0] = P[5] = 1 / rad[i]; P[10] = -1 / (rad[i] * 2); P[15] = 1; M4.mul(TMP_M, P, V); gl.viewport((i % C) * n, ((i / C) | 0) * n, n, n); depthPlane(acModel(d).mesh, IDENT, look, TMP_M); });
      gl.readPixels(0, 0, W2, H2, gl.RGBA, gl.UNSIGNED_BYTE, px); R.free(T); gl.bindFramebuffer(gl.FRAMEBUFFER, null); R.cur = null;
    }
    list.forEach((d, k) => {
      const o = this.cache[d.id] = { cv: document.createElement('canvas'), line: document.createElement('canvas'), n, r: rad[k] }, ox = (k % C) * n, oy = ((k / C) | 0) * n; o.cv.width = o.cv.height = o.line.width = o.line.height = n;
      const a = o.cv.getContext('2d'), b = o.line.getContext('2d'), A = a.createImageData(n, n), B = b.createImageData(n, n), at = (x, y) => (x < 0 || y < 0 || x >= n || y >= n ? 0 : px[((oy + n - 1 - y) * W2 + ox + x) * 4]);
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = (y * n + x) * 4, v = at(x, y); A.data[i] = A.data[i + 1] = A.data[i + 2] = 255; A.data[i + 3] = v; let e = 0; if (v) { if (!at(x - 1, y) || !at(x + 1, y) || !at(x, y - 1) || !at(x, y + 1)) e = 255; } B.data[i] = 90; B.data[i + 1] = 255; B.data[i + 2] = 130; B.data[i + 3] = e; }
      a.putImageData(A, 0, 0); b.putImageData(B, 0, 0);
    });
  },
};

// radar warning receiver codes per type
const RWR_CODE = { f16: '16', f22: '22', f15: '15', f14: '14', su27: '27', su30: '30', typhoon: 'EF', rafale: 'RF', m2000: 'M2', idf: 'CK', mig21: '21' };
const MFD = {
  G: '#4dff86', DIM: 'rgba(77,255,134,0.42)', C: '#59e0ff', Y: '#ffd84d', RED: '#ff5b4a', W: '#eafff0', pages: {}, sweep: 0,
  palette(amber) { if (this.amber === amber) return; this.amber = amber; this.G = amber ? '#ffc877' : '#4dff86'; this.DIM = amber ? 'rgba(255,200,119,0.42)' : 'rgba(77,255,134,0.42)'; },
  // a page with its own canvas, redrawn a few times per second
  page(name, size) {
    let p = this.pages[name]; if (!p) { p = this.pages[name] = { cv: document.createElement('canvas'), t: -1e9, name }; p.c = p.cv.getContext('2d'); p.pen = new Pen(p.c); p.pen.gl = 0; }
    if (p.cv.width !== size) { p.cv.width = p.cv.height = size; p.t = -1e9; } return p;
  },
  draw(name, size, now, every = 85) {
    const p = this.page(name, size); if (now - p.t < every) return p; p.t = now; const c = p.c, S = 256; c.setTransform(size / S, 0, 0, size / S, 0, 0); c.globalAlpha = 1;
    const me = Game.me; this.palette(me && me.st.prop); if (this.dials[name]) { c.clearRect(0, 0, S, S); if (me) this.dials[name](c, S, me, now); } else { c.fillStyle = '#03080a'; c.fillRect(0, 0, S, S); if (me) this[name](c, p.pen, S, me, now); } p.fresh = true; return p;
  },
  // things another aircraft shows on a tactical display: hostile = pointed, friendly = round
  contact(n, x, y, rel, hostile, s) { if (hostile) { const c = Math.cos(rel), q = Math.sin(rel), R2 = (u, v) => [x + u * c - v * q, y + u * q + v * c], a = R2(0, -s * 1.5), b = R2(s, s * 0.8), d = R2(-s, s * 0.8); n.p(a[0], a[1], b[0], b[1], d[0], d[1], a[0], a[1]); } else { n.arc(x, y, s); n.l(x, y, x + Math.sin(rel) * s * 2.2, y - Math.cos(rel) * s * 2.2); } },
  // horizontal situation display: the world from above, nose up. The scale is stretched near the middle, where the fights are:
  // 4 km sit at half of the radius, and the rings carry their distance
  hsd(c, n, S, me, now) {
    const G = this.G, P = me.perf, range = 12000, cx = S / 2, cy = 164, rr = d => 132 * Math.pow(Math.min(3, d / range), 0.62), f = me.fwd(_a), yaw = Math.atan2(f.x, -f.z), cs = Math.cos(yaw), sn = Math.sin(yaw);
    const to = p => { const dx = p.x - me.pos.x, dz = p.z - me.pos.z; const d = Math.hypot(dx, dz) || 1, k = rr(d) / d; return [cx + (dx * cs + dz * sn) * k, cy + (-dx * sn + dz * cs) * k]; };
    c.save(); c.beginPath(); c.rect(6, 22, S - 12, S - 40); c.clip();
    n.begin().arc(cx, cy, rr(4000)).arc(cx, cy, rr(8000)).arc(cx, cy, 132).end('rgba(77,255,134,0.3)', 1);
    if (P.radar) { // antenna scan limits and the sweeping beam
      const r = rr(P.radar); c.beginPath(); c.moveTo(cx, cy); c.arc(cx, cy, r, -Math.PI / 2 - P.scan, -Math.PI / 2 + P.scan); c.closePath(); c.fillStyle = 'rgba(77,255,134,0.055)'; c.fill();
      const t = (now / 1400) % 2, a = -Math.PI / 2 + P.scan * (t < 1 ? t * 2 - 1 : 3 - t * 2); n.begin().l(cx, cy, cx + Math.cos(a) * r, cy + Math.sin(a) * r).end('rgba(77,255,134,0.35)', 1.5);
      n.begin().l(cx, cy, cx + Math.cos(-Math.PI / 2 - P.scan) * r, cy + Math.sin(-Math.PI / 2 - P.scan) * r).l(cx, cy, cx + Math.cos(-Math.PI / 2 + P.scan) * r, cy + Math.sin(-Math.PI / 2 + P.scan) * r).end(this.DIM, 1);
    }
    if (me.hms) { const a = Math.atan2(me.hms.x, -me.hms.z) - yaw, r = rr(HMS.see); n.begin().l(cx + Math.sin(a) * 12, cy - Math.cos(a) * 12, cx + Math.sin(a) * r, cy - Math.cos(a) * r).arc(cx + Math.sin(a) * (r + 4), cy - Math.cos(a) * (r + 4), 4).end(this.C, 1.5); }   // where the helmet points
    c.setLineDash([3, 4]); n.begin().arc(cx, cy, rr(P.detect)).end(this.DIM, 1); c.setLineDash([7, 5]);
    const B = WORLD.B, q = []; for (const [x0, z0, x1, z1] of [[-B, -B, B, -B], [B, -B, B, B], [B, B, -B, B], [-B, B, -B, -B]]) for (let i = 0; i < 16; i++) q.push(...to({ x: lerp(x0, x1, i / 16), z: lerp(z0, z1, i / 16) })); n.begin().p(...q, q[0], q[1]).end('rgba(255,216,77,0.75)', 1.2); c.setLineDash([]);
    for (const t of Game.planes) {
      if (t === me || !t.alive || t.wreck) continue; const ally = me.team && t.team === me.team; if (!ally && !W.detects(me, t)) continue;
      const [x, y] = to(t.pos), tf = t.fwd(_b), rel = Math.atan2(tf.x, -tf.z) - yaw, col = ally ? this.C : this.RED, lk = me.lock.t === t;
      this.contact(n.begin(), x, y, rel, !ally, 5); if (!ally) { c.fillStyle = 'rgba(255,91,74,0.45)'; c.fill(); } n.end(col, 1.5);
      n.begin().t(String(Math.round(t.pos.y / 100)).padStart(2, '0'), x + 9, y + 1, 7).end(col, 1); if (lk) { n.begin().arc(x, y, 11).l(cx, cy - 8, x, y).end(this.W, 1); }
    }
    for (const m of W.missiles) { if (!m.alive || m.t < 0) continue; const [x, y] = to(m.pos), a = Math.atan2(m.vel.x, -m.vel.z) - yaw; n.begin().l(x, y, x - Math.sin(a) * 7, y + Math.cos(a) * 7).end(m.ownerKey === me.key ? this.C : this.Y, 2); }
    n.begin().p(cx, cy - 8, cx, cy + 7).l(cx - 8, cy, cx + 8, cy).l(cx - 4, cy + 7, cx + 4, cy + 7).end(this.W, 1.6); c.restore();
    const hd = ((yaw * RAD) + 360) % 360, big = 'NESW', tick = n.begin(); for (let d = 0; d < 360; d += 30) { const a = (d - hd - 90) * DEG, x = cx + Math.cos(a) * 132, y = cy + Math.sin(a) * 132; if (y < 30 || y > S - 24 || x < 12 || x > S - 12) continue; tick.t(d % 90 ? d / 10 : big[d / 90], x, y, 7.5, 'center'); } n.end(G, 1.1);
    n.begin().t('HSD', 20, 12, 9).t('12 KM', S - 18, 12, 9, 'right').t('4', cx + rr(4000) + 3, cy - 6, 6.5).t('8', cx + rr(8000) + 3, cy - 6, 6.5).end(G, 1.2); n.begin().t(String(Math.round(hd) % 360).padStart(3, '0'), cx, 14, 11, 'center').box(cx - 19, 5, 38, 17).end(this.W, 1.3);
    n.begin().t('DCPL', 20, S - 9, 7.5).t('NORM', cx, S - 9, 7.5, 'center').t('FREEZE', S - 18, S - 9, 7.5, 'right').end(this.DIM, 1);
  },
  // fire-control radar: bearing across, range up (the classic B-scope)
  fcr(c, n, S, me, now) {
    const G = this.G, P = me.perf, x0 = 28, y0 = 26, w = S - 52, h = S - 60, sc = P.scan || 0.6, rg = 12000, w2 = me.curW(), L = me.lock;
    n.begin().box(x0, y0, w, h).end(this.DIM, 1); const g = n.begin(); for (let i = 1; i < 4; i++) g.l(x0, y0 + h * i / 4, x0 + 5, y0 + h * i / 4).l(x0 + w - 5, y0 + h * i / 4, x0 + w, y0 + h * i / 4).l(x0 + w * i / 4, y0 + h - 5, x0 + w * i / 4, y0 + h); n.end(this.DIM, 1);
    const right = me.right(_c), up = me.up(_d), bank = Math.atan2(right.y, up.y), pt = Math.asin(clamp(me.fwd(_a).y, -1, 1)), hx = x0 + w / 2, hy = y0 + h / 2 + pt * 70; // small horizon
    n.begin().l(hx - Math.cos(bank) * 46, hy - Math.sin(bank) * 46, hx - Math.cos(bank) * 14, hy - Math.sin(bank) * 14).l(hx + Math.cos(bank) * 14, hy + Math.sin(bank) * 14, hx + Math.cos(bank) * 46, hy + Math.sin(bank) * 46).end(this.C, 1.2);
    const t = (now / 1400) % 2, sw = t < 1 ? t * 2 - 1 : 3 - t * 2; n.begin().l(x0 + w * (0.5 + sw * 0.5), y0, x0 + w * (0.5 + sw * 0.5), y0 + h).end('rgba(77,255,134,0.28)', 1.4);
    for (const p of Game.planes) {
      if (p === me || !p.alive || p.wreck) continue; const ally = me.team && p.team === me.team; if (!ally && !W.detects(me, p)) continue; const v = _b.subV(p.pos, me.pos), d = v.len(); v.irot(me.q); const az = Math.atan2(v.x, -v.z); if (Math.abs(az) > sc || d > rg) continue;
      const x = x0 + w * (0.5 + az / sc * 0.5), y = y0 + h * (1 - d / rg); c.fillStyle = ally ? this.C : this.W; c.fillRect(x - 4, y - 3, 8, 6); n.begin().t(Math.round(p.pos.y / 100), x, y + 11, 6.5, 'center').end(ally ? this.C : G, 1);
      if (L.t === p) { n.begin().arc(x, y, 9).end(L.locked ? this.Y : G, 1.6); n.begin().t((d / 1000).toFixed(1) + ' KM', x0 + 4, y0 + h + 12, 8).t(L.locked ? 'TRACK' : 'ACQ', x0 + w - 2, y0 + h + 12, 8, 'right').end(L.locked ? this.Y : G, 1.2); }
    }
    if (w2) { const r = w2.m.range / rg; n.begin().l(x0 + w + 4, y0 + h, x0 + w + 4, y0 + h * (1 - Math.min(1, r))).l(x0 + w + 1, y0 + h * (1 - Math.min(1, r)), x0 + w + 9, y0 + h * (1 - Math.min(1, r))).end(G, 1.2); }
    n.begin().t('CRM', 20, 12, 9).t(me.hms ? 'HMS' : 'RWS', 70, 12, 9).t(Math.round(sc * RAD) + '°', S - 66, 12, 9).t('12', S - 22, 12, 9, 'right').end(G, 1.2);
  },
  // stores: where each missile hangs, what is left, gun, flares
  sms(c, n, S, me, now) {
    const d = me.def, G = this.G, vm = me.vm || me.model, o = Outline.get(d), cx = S / 2, cy = 124, sz = 172, k = sz / 2 / o.r; c.save(); c.globalAlpha = 0.5; c.drawImage(o.line, cx - sz / 2, cy - sz / 2, sz, sz); c.restore();
    const list = (arr, left, cap, w, sel, rl, per) => { for (let i = 0; i < cap; i++) { const p = arr[i]; if (!p) continue; const has = i >= cap - left, x = cx + p[0] * k * (d.bays ? 2.8 : 1.06), y = cy + p[2] * k, L = 9; const next = !has && i === cap - left - 1; n.begin().p(x, y - L, x + 2.4, y - L + 4, x + 2.4, y + L, x - 2.4, y + L, x - 2.4, y - L + 4, x, y - L).l(x - 5, y + L, x + 5, y + L); if (has) { c.fillStyle = sel ? '#eafff0' : 'rgba(77,255,134,0.6)'; c.fill(); } n.end(has ? (sel ? this.W : G) : this.DIM, 1);
      if (next) { const q = clamp(rl / per, 0, 1); c.fillStyle = this.Y; c.fillRect(x - 2, y + L - 2 * L * q, 4, 2 * L * q); } } };
    if (d.wR) list(vm.pylR, me.mR, d.wR.n, d.wR, me.wsel === 'rad', me.reloadR, RELOAD_RAD); if (d.wI) list(vm.pylI, me.mI, d.wI.n, d.wI, me.wsel === 'ir', me.reloadI, RELOAD_IR);
    const row = (w, left, sel, x) => { if (!w) return; const s = left + 'X ' + w.m.short.replace(/[^A-Z0-9.\- ]/gi, ''); n.begin().t(s, x, S - 30, 9.5, x < cx ? 'left' : 'right'); if (sel) { const wd = n.width(s, 9.5) + 8; n.box(x < cx ? x - 4 : x - wd + 4, S - 39, wd, 18); } n.end(sel ? this.W : left ? G : this.RED, 1.3); };
    row(d.wR, me.mR, me.wsel === 'rad', 18); row(d.wI, me.mI, me.wsel === 'ir', S - 18);
    const st = me.st, hot = st.heat && me.gunLock > 0; n.begin().t(st.heat ? (hot ? 'GUN HOT ' + me.gunLock.toFixed(1) : 'GUN ' + Math.round(me.heat * 100) + '%') : 'GUN ' + Math.floor(me.ammo), 18, S - 11, 8.5).end(hot || (st.heat && me.heat > 0.7) || (!st.heat && me.ammo < st.ammo * 0.2) ? this.Y : G, 1.2);
    if (me.perf.flareCd > 0) n.begin().t(me.flareCdT > 0 ? 'FLARE ' + me.flareCdT.toFixed(1) : 'FLARE RDY', S - 18, S - 11, 8.5, 'right').end(me.flareCdT > 0 ? this.Y : G, 1.2);
    const w = me.curW(), rdy = w && me.mslLeft(w.m.type) > 0; n.begin().t('SMS', 20, 12, 9).t(rdy ? 'ARM' : 'SAFE', cx, 12, 9, 'center').t(w ? (w.m.type === 'ir' ? 'SRM' : 'MRM') : '-', S - 18, 12, 9, 'right').end(G, 1.2);
    if (d.bays && me.bay.some(q => q > 0)) n.begin().t(['MAIN L', 'MAIN R', 'SIDE L', 'SIDE R'][me.bayI] + ' OPEN', cx, 26, 8, 'center').end(this.Y, 1.2);
  },
  // radar warning receiver: who is looking at me and where from
  rwr(c, n, S, me, now) {
    const cx = S / 2, cy = S / 2, R1 = 108, G = this.G, f = me.fwd(_a), yaw = Math.atan2(f.x, -f.z), bl = Math.floor(now / 160) % 2 === 0;
    n.begin().arc(cx, cy, R1).arc(cx, cy, 56).end(this.DIM, 1.6); const t = n.begin(); for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; t.l(cx + Math.cos(a) * R1, cy + Math.sin(a) * R1, cx + Math.cos(a) * (R1 - (i % 3 ? 7 : 14)), cy + Math.sin(a) * (R1 - (i % 3 ? 7 : 14))); } t.l(cx - 7, cy, cx + 7, cy).l(cx, cy - 7, cx, cy + 7); n.end(this.DIM, 1.6);
    for (const p of Game.planes) {
      if (p === me || !p.alive || p.wreck || (me.team && p.team === me.team) || !p.perf.radar) continue; const lk = p.local ? (p.lock.t === me ? (p.lock.locked ? 2 : 1) : 0) : (p.rLockKey === me.key ? p.rLockState : 0), v = _b.subV(me.pos, p.pos), d = v.len();
      if (!lk && (d > p.perf.radar || Math.acos(clamp(v.dot(p.fwd(_c)) / (d || 1), -1, 1)) > p.perf.scan)) continue; const a = Math.atan2(-v.x, v.z) - yaw, r = lk === 2 ? 34 : lk ? 62 : 84, x = cx + Math.sin(a) * r, y = cy - Math.cos(a) * r, col = lk === 2 ? this.RED : lk ? this.Y : G;
      n.begin().t(RWR_CODE[p.def.id] || 'U', x, y, 19, 'center').p(x - 15, y - 13, x, y - 21, x + 15, y - 13); if (lk === 2 && bl) n.arc(x, y, 23); n.end(col, 2.2);
    }
    for (const m of HUD.incoming(me).list) { const dx = m.pos.x - me.pos.x, dz = m.pos.z - me.pos.z, a = Math.atan2(dx, -dz) - yaw, r = lerp(24, 100, clamp(Math.hypot(dx, dz) / 9000, 0, 1)), x = cx + Math.sin(a) * r, y = cy - Math.cos(a) * r; if (bl) n.begin().t('M', x, y, 20, 'center').p(x, y - 22, x + 20, y, x, y + 22, x - 20, y, x, y - 22).end(this.RED, 2.6); }
  },
  // engine and airframe state
  eng(c, n, S, me, now) {
    const G = this.G, P = me.perf, thr = me.abOn ? 1 : me.ctrl.thr, rpm = me.abOn ? 101 : 62 + 38 * clamp((thr - 0.15) / 0.85, 0, 1), dial = (x, y, r, v, lab, val, col) => { const a0 = Math.PI * 0.75, a1 = a0 + Math.PI * 1.5; n.begin().arc(x, y, r, a0, a1).end(this.DIM, 3); n.begin().arc(x, y, r, a0, a0 + (a1 - a0) * clamp(v, 0.002, 1)).end(col || G, 3.4); n.begin().t(val, x, y, 13, 'center').t(lab, x, y + r * 0.62, 7.5, 'center').end(col || G, 1.3); };
    dial(72, 82, 40, rpm / 105, 'RPM%', Math.round(rpm)); dial(184, 82, 40, (320 + thr * 420 + (me.abOn ? 160 : 0)) / 1000, 'FTIT', Math.round(320 + thr * 420 + (me.abOn ? 160 : 0)), me.abOn ? this.Y : G);
    const fuel = clamp(me.abFuel / P.abFuel, 0, 1), hp = clamp(me.hp / me.st.hp, 0, 1), bar = (y, lab, v, txt, col) => { n.begin().t(lab, 20, y, 8.5).t(txt, S - 18, y, 8.5, 'right').end(col, 1.2); c.fillStyle = 'rgba(77,255,134,0.14)'; c.fillRect(74, y - 5, 118, 10); c.fillStyle = col; c.fillRect(74, y - 5, 118 * v, 10); };
    bar(152, 'A/B', fuel, me.abFuel.toFixed(1) + 'S', me.abLock ? this.RED : fuel < 0.3 ? this.Y : G); bar(178, 'HULL', hp, Math.round(hp * 100) + '%', hp > 0.5 ? G : hp > 0.25 ? this.Y : this.RED); bar(204, 'THR', thr, me.abOn ? 'AB' : Math.round(thr * 100) + '%', G);
    n.begin().t('ENG', 20, 12, 9).t(me.abLock ? 'A/B COOL' : 'NORMAL', S - 18, 12, 9, 'right').end(me.abLock ? this.RED : G, 1.2); n.begin().t('M ' + (me.speed / 340).toFixed(2), 20, S - 14, 9).t(Math.round(me.pos.y) + ' M', S - 18, S - 14, 9, 'right').end(G, 1.2);
  },
  // ---------- analogue instruments (piston-engined fighters) ----------
  dials: {},
};
// a round instrument: black face, luminous marks, one or two needles, glass on top
function dialFace(c, S, o) {
  const r = S / 2, g = c.createRadialGradient(r, r, r * 0.2, r, r, r); g.addColorStop(0, '#15171a'); g.addColorStop(0.86, '#0b0c0e'); g.addColorStop(0.9, '#3a3d40'); g.addColorStop(0.95, '#17191b'); g.addColorStop(1, '#050505');
  c.fillStyle = g; c.beginPath(); c.arc(r, r, r - 2, 0, TAU); c.fill(); c.strokeStyle = c.fillStyle = '#e8e2c6'; c.lineCap = 'butt';
  if (o.ticks) for (let i = 0; i <= o.ticks; i++) { const a = o.a0 + (o.a1 - o.a0) * i / o.ticks, big = i % o.maj === 0, l = big ? 17 : 9; c.lineWidth = big ? 4 : 2; c.beginPath(); c.moveTo(r + Math.cos(a) * (r - 22), r + Math.sin(a) * (r - 22)); c.lineTo(r + Math.cos(a) * (r - 22 - l), r + Math.sin(a) * (r - 22 - l)); c.stroke();
    if (big && o.num) { const s = o.num(i); if (s !== '') { c.font = '700 23px "Saira Condensed", "Arial Narrow", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(s, r + Math.cos(a) * (r - 55), r + Math.sin(a) * (r - 55) + 1); } } }
  if (o.title) { c.font = '600 15px "Saira Condensed", "Arial Narrow", sans-serif'; c.textAlign = 'center'; c.fillText(o.title, r, o.ty || r - 34); if (o.sub) c.fillText(o.sub, r, (o.ty || r - 34) + 17); }
}
function dialNeedle(c, S, a, len, w, col) { const r = S / 2; for (const sh of [1, 0]) { c.save(); c.translate(r + sh * 3, r + sh * 4); c.rotate(a); c.fillStyle = sh ? 'rgba(0,0,0,0.5)' : col || '#f3edd2'; c.beginPath(); c.moveTo(-22, -w); c.lineTo(len * 0.62, -w); c.lineTo(len, 0); c.lineTo(len * 0.62, w); c.lineTo(-22, w); c.closePath(); c.fill(); c.restore(); } c.fillStyle = '#2a2c2e'; c.beginPath(); c.arc(r, r, 11, 0, TAU); c.fill(); }
function dialGlass(c, S) { const r = S / 2, g = c.createLinearGradient(0, 0, S, S); g.addColorStop(0, 'rgba(255,255,255,0.13)'); g.addColorStop(0.42, 'rgba(255,255,255,0.02)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.beginPath(); c.arc(r, r, r - 14, 0, TAU); c.fill(); }
Object.assign(MFD.dials, {
  asi(c, S, me) { const a0 = 0.62 * Math.PI, a1 = 2.38 * Math.PI, v = me.speed * 3.6; dialFace(c, S, { a0, a1, ticks: 40, maj: 5, num: i => String(i * 2), title: 'AIRSPEED', sub: 'KM/H x10' }); c.strokeStyle = '#d2402f'; c.lineWidth = 6; const lim = a0 + (a1 - a0) * clamp(me.st.vab / 800, 0, 1); c.beginPath(); c.moveTo(S / 2 + Math.cos(lim) * 104, S / 2 + Math.sin(lim) * 104); c.lineTo(S / 2 + Math.cos(lim) * 86, S / 2 + Math.sin(lim) * 86); c.stroke(); dialNeedle(c, S, a0 + (a1 - a0) * clamp(v / 800, 0, 1.02), 84, 5); dialGlass(c, S); },
  alt(c, S, me) { const h = Math.max(0, me.pos.y); dialFace(c, S, { a0: -Math.PI / 2, a1: 1.5 * Math.PI, ticks: 50, maj: 5, num: i => (i === 50 ? '' : String(i / 5)), title: 'ALTITUDE', sub: 'M x100', ty: S / 2 + 36 }); dialNeedle(c, S, -Math.PI / 2 + (h % 10000) / 10000 * TAU, 52, 7); dialNeedle(c, S, -Math.PI / 2 + (h % 1000) / 1000 * TAU, 88, 5); dialGlass(c, S); },
  hdg(c, S, me) {
    const f = me.fwd(_a), hd = Math.atan2(f.x, -f.z), r = S / 2; dialFace(c, S, {}); c.save(); c.translate(r, r); c.rotate(-hd); c.strokeStyle = c.fillStyle = '#e8e2c6'; for (let i = 0; i < 36; i++) { c.save(); c.rotate(i * 10 * DEG); c.lineWidth = i % 3 ? 2 : 4; c.beginPath(); c.moveTo(0, -r + 22); c.lineTo(0, -r + (i % 3 ? 31 : 38)); c.stroke(); if (i % 3 === 0) { c.font = '700 23px "Saira Condensed", "Arial Narrow", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(i % 9 ? String(i) : 'NESW'[i / 9], 0, -r + 54); } c.restore(); } c.restore();
    c.fillStyle = '#f0a030'; c.beginPath(); c.moveTo(r, 17); c.lineTo(r - 8, 5); c.lineTo(r + 8, 5); c.fill(); c.strokeStyle = '#f0a030'; c.lineWidth = 4; c.beginPath(); c.moveTo(r, r - 30); c.lineTo(r, r + 30); c.moveTo(r - 24, r - 2); c.lineTo(r + 24, r - 2); c.moveTo(r - 10, r + 24); c.lineTo(r + 10, r + 24); c.stroke(); dialGlass(c, S);
  },
  att(c, S, me) {
    const r = S / 2, right = me.right(_c), up = me.up(_d), bank = Math.atan2(right.y, up.y), pt = Math.asin(clamp(me.fwd(_a).y, -1, 1)); dialFace(c, S, {}); c.save(); c.beginPath(); c.arc(r, r, r - 20, 0, TAU); c.clip(); c.translate(r, r); c.rotate(bank); const y = clamp(pt * RAD, -60, 60) * 1.9; c.fillStyle = '#5d8fb5'; c.fillRect(-r * 2, -r * 3 + y, r * 4, r * 3); c.fillStyle = '#5a4630'; c.fillRect(-r * 2, y, r * 4, r * 3); c.strokeStyle = '#f3edd2'; c.lineWidth = 3; c.beginPath(); c.moveTo(-r * 2, y); c.lineTo(r * 2, y);
    for (const p of [-20, -10, 10, 20]) { const w = Math.abs(p) === 10 ? 22 : 34; c.moveTo(-w, y - p * 1.9); c.lineTo(w, y - p * 1.9); } c.stroke(); c.restore(); c.strokeStyle = '#f0a030'; c.lineWidth = 6; c.beginPath(); c.moveTo(r - 62, r); c.lineTo(r - 22, r); c.lineTo(r - 11, r + 12); c.lineTo(r, r); c.lineTo(r + 11, r + 12); c.lineTo(r + 22, r); c.lineTo(r + 62, r); c.stroke(); dialGlass(c, S);
  },
  rpm(c, S, me) { const a0 = 0.7 * Math.PI, a1 = 2.3 * Math.PI, thr = me.abOn ? 1.06 : me.ctrl.thr, v = (9 + 21 * thr) / 40; dialFace(c, S, { a0, a1, ticks: 40, maj: 5, num: i => String(i), title: 'R.P.M.', sub: 'x100' }); c.strokeStyle = '#d2402f'; c.lineWidth = 5; const l = a0 + (a1 - a0) * 0.79; c.beginPath(); c.arc(S / 2, S / 2, 100, l, a1); c.stroke(); dialNeedle(c, S, a0 + (a1 - a0) * v, 84, 5); dialGlass(c, S); },
  vsi(c, S, me) { const v = clamp(me.vel.y / 50, -1, 1); dialFace(c, S, { a0: 0.12 * Math.PI, a1: 1.88 * Math.PI, ticks: 20, maj: 5, num: i => String(Math.abs(i - 10) * 5), title: 'CLIMB', sub: 'M/S' }); dialNeedle(c, S, Math.PI + v * 0.88 * Math.PI, 84, 5); dialGlass(c, S); },
});
// lookout chart: what the pilot can see around the aircraft, nose up, inside a compass rose (5 km to the rim)
MFD.dials.spot = (c, S, me) => {
  const r = S / 2, f = me.fwd(_a), yaw = Math.atan2(f.x, -f.z), cs = Math.cos(yaw), sn = Math.sin(yaw), k = (r - 40) / 5000, n = MFD.pages.spot.pen, to = p => { const dx = p.x - me.pos.x, dz = p.z - me.pos.z; return [r + (dx * cs + dz * sn) * k, r + (-dx * sn + dz * cs) * k]; }; dialFace(c, S, {});
  c.save(); c.translate(r, r); c.rotate(-yaw); c.strokeStyle = c.fillStyle = '#e8e2c6'; for (let i = 0; i < 36; i++) { c.save(); c.rotate(i * 10 * DEG); c.lineWidth = i % 3 ? 1.6 : 3; c.beginPath(); c.moveTo(0, -r + 18); c.lineTo(0, -r + (i % 3 ? 24 : 29)); c.stroke(); if (i % 9 === 0) { c.font = '700 20px "Saira Condensed", "Arial Narrow", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('NESW'[i / 9], 0, -r + 40); } c.restore(); } c.restore();
  c.save(); c.beginPath(); c.arc(r, r, r - 30, 0, TAU); c.clip(); n.begin().arc(r, r, 2000 * k).arc(r, r, 4000 * k).end('rgba(232,226,198,0.3)', 1.3);
  const B = WORLD.B, q = [[-B, -B], [B, -B], [B, B], [-B, B]].map(a => to({ x: a[0], z: a[1] })); c.setLineDash([7, 6]); n.begin().p(q[0][0], q[0][1], q[1][0], q[1][1], q[2][0], q[2][1], q[3][0], q[3][1], q[0][0], q[0][1]).end('rgba(240,160,48,0.9)', 2); c.setLineDash([]);
  for (const t of Game.planes) { if (t === me || !t.alive || t.wreck) continue; const ally = me.team && t.team === me.team; if (!ally && !W.detects(me, t)) continue; const [x, y] = to(t.pos), tf = t.fwd(_b), rel = Math.atan2(tf.x, -tf.z) - yaw, col = ally ? '#8fc2ff' : '#ff6a55'; c.save(); c.translate(x, y); c.rotate(rel); c.fillStyle = col; c.beginPath(); c.moveTo(0, -10); c.lineTo(2, -3); c.lineTo(10, 1); c.lineTo(2, 3); c.lineTo(1, 8); c.lineTo(-1, 8); c.lineTo(-2, 3); c.lineTo(-10, 1); c.lineTo(-2, -3); c.fill(); c.restore(); const dy = t.pos.y - me.pos.y; if (Math.abs(dy) > 250) { c.fillStyle = col; c.beginPath(); const u = dy > 0 ? -1 : 1; c.moveTo(x + 14, y + u * 5); c.lineTo(x + 18, y - u * 3); c.lineTo(x + 10, y - u * 3); c.fill(); } }
  c.restore(); c.strokeStyle = '#f0a030'; c.lineWidth = 3; c.beginPath(); c.moveTo(r, r - 11); c.lineTo(r, r + 9); c.moveTo(r - 10, r - 1); c.lineTo(r + 10, r - 1); c.moveTo(r - 4, r + 8); c.lineTo(r + 4, r + 8); c.stroke(); c.fillStyle = '#f0a030'; c.beginPath(); c.moveTo(r, 16); c.lineTo(r - 7, 5); c.lineTo(r + 7, 5); c.fill(); dialGlass(c, S);
};
