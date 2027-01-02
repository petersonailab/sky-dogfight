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

// what a type is called next to its marker, on the displays (capitals and figures only) and on the radar warning receiver
const AC_TAG = {
  f16: ['F-16V', 'F-16V', '16'], f22: ['F-22A', 'F-22A', '22'], f15: ['F-15EX', 'F-15EX', '15'], f14: ['F-14A', 'F-14A', '14'], f4: ['F-4E', 'F-4E', '4'], su27: ['Su-27', 'SU-27', '27'], su30: ['Su-30', 'SU-30', '30'], typhoon: ['颱風', 'TYPHOON', 'EF'], rafale: ['陣風', 'RAFALE', 'RF'],
  m2000: ['幻象 2000', 'M2000', 'M2'], idf: ['經國號', 'F-CK-1', 'CK'], mig21: ['MiG-21', 'MIG-21', '21'], p51: ['P-51D', 'P-51D', ''], spit: ['噴火', 'SPITFIRE', ''], zero: ['零戰', 'A6M2', ''], bf109: ['Bf 109', 'BF109', ''],
};
const MFD = {
  G: '#4dff86', DIM: 'rgba(77,255,134,0.42)', C: '#59e0ff', Y: '#ffd84d', RED: '#ff5b4a', W: '#eafff0', pages: {}, shifts: {}, stills: {}, sweep: 0,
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
  // what stays the same on a page (rings, scales, fixed letters) is drawn once and only copied from then on; `key`: what it depends on
  still(name, c, key, fn) {
    const T = c.getTransform(), size = c.canvas.width, k = [size, this.amber, key].join(); let L = this.stills[name]; if (!L) L = this.stills[name] = { cv: document.createElement('canvas') };
    if (L.k !== k) { L.k = k; L.cv.width = L.cv.height = size; const x = L.cv.getContext('2d'), n = new Pen(x); n.gl = 0; x.setTransform(T); fn(x, n); }
    c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(L.cv, 0, 0); c.restore();
  },
  // is another aircraft (anybody but me and my side) locked on to me: 0 no, 1 trying to, 2 locked
  aims(p, me) { return p.local ? (p.lock.t === me ? (p.lock.locked ? 2 : 1) : 0) : p.rLockKey === me.key ? p.rLockState : 0; },
  corner(n, x, y, s, k) { n.p(x - s, y - s + k, x - s, y - s, x - s + k, y - s).p(x + s - k, y - s, x + s, y - s, x + s, y - s + k).p(x + s, y + s - k, x + s, y + s, x + s - k, y + s).p(x - s + k, y + s, x - s, y + s, x - s, y + s - k); return n; },
  // Symbols on top of each other move apart until there is `gap` between them, a crowd around the place where it is, and nobody farther
  // than `most` from its true place. Whoever flies right beside us stands next to our own symbol (at x, y, with room of `own` around it)
  // instead of under it. The shifts change smoothly from one picture of the page `name` to the next: nobody jumps when two pass each other
  apart(name, L, gap, most, x, y, own) {
    const out = q => { const dx = q.x - x, dy = q.y - y, d = Math.hypot(dx, dy); if (!(d < own)) return; q.x = d ? x + dx / d * own : x + own; q.y = d ? y + dy / d * own : y; };
    const T = performance.now(), M = this.shifts[name] || (this.shifts[name] = new WeakMap()); let tight = false; for (const q of L) { out(q); q.x0 = q.x; q.y0 = q.y; }
    for (let i = 1; i < L.length && !tight; i++) for (let j = 0; j < i; j++) if (Math.hypot(L[i].x - L[j].x, L[i].y - L[j].y) < gap) { tight = true; break; }
    if (tight) {
      L.forEach((q, i) => { q.x += Math.cos(i * 2.4) * 0.4; q.y += Math.sin(i * 2.4) * 0.4; });   // (so that three on one line, or in one spot, find a way out)
      for (let it = 0; it < 14; it++) {
        for (let i = 1; i < L.length; i++) for (let j = 0; j < i; j++) { const p = L[i], q = L[j], dx = p.x - q.x, dy = p.y - q.y, l = Math.hypot(dx, dy), d = (gap - l) / 2; if (d < 0.05) continue; const u = l ? dx / l * d : d, v = l ? dy / l * d : 0; p.x += u; p.y += v; q.x -= u; q.y -= v; }
        const back = it < 10 ? 0.92 : 1; for (const q of L) { const dx = q.x - q.x0, dy = q.y - q.y0, d = Math.hypot(dx, dy), f = back * (d > most ? most / d : 1); q.x = q.x0 + dx * f; q.y = q.y0 + dy * f; out(q); }
      }
    }
    for (const q of L) { const dx = q.x - q.x0, dy = q.y - q.y0; let s = M.get(q.t); if (!s || T - s[2] > 400) M.set(q.t, s = [dx, dy, T]); else { const k = 1 - Math.exp((s[2] - T) / 110); s[0] += (dx - s[0]) * k; s[1] += (dy - s[1]) * k; s[2] = T; } q.x = q.x0 + s[0]; q.y = q.y0 + s[1]; }
  },
  // the sides of the arena within `range`, each as a line (x, y …) and as hatches on its outside (x, y, x, y …), in the plan of `to`;
  // gives the distance to the nearest one
  sides(me, range, to, draw) {
    const B = WORLD.B; let edge = 1e9; for (const [nx, nz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const off = B - me.pos.x * nx - me.pos.z * nz; edge = Math.min(edge, off); if (off > range) continue; const m = me.pos.x * nz + me.pos.z * nx, a = Math.max(-B, m - range), b = Math.min(B, m + range), q = [], tk = []; if (a >= b) continue;
      for (let i = 0; i <= 48; i++) { const s = lerp(a, b, i / 48), at = o => to({ x: nx * (B + o) + nz * s, z: nz * (B + o) + nx * s }), p = at(0); q.push(p[0], p[1]); if (i % 2) { const e = at(range * 0.035); tk.push(p[0], p[1], e[0], e[1]); } }
      draw(q, tk);
    }
    return edge;
  },
  // horizontal situation display: the world from above, nose up, inside a compass rose. The scale is stretched near the middle, where the
  // fights are: 4 km sit at 40 % of the radius, and the rings carry their distance. The dashed arc is as far as the selected missile can be locked, which
  // is a good deal nearer than the radar sees. Every aircraft has the shape of its type; whoever is farther away than the radar reaches is a mark on the
  // rim with the distance (km), so that nobody gets lost on the big map
  hsd(c, n, S, me, now) {
    const G = this.G, P = me.perf, range = P.radar || 25000, cx = S / 2, cy = 139, R0 = 102, rr = d => R0 * Math.sqrt(Math.min(1.4, d / range)), w2 = me.curW(), f = me.fwd(_a), yaw = Math.atan2(f.x, -f.z), cs = Math.cos(yaw), sn = Math.sin(yaw), hd = ((yaw * RAD) + 360) % 360, N = -Math.PI / 2, K = me.lock;
    const to = p => { const dx = p.x - me.pos.x, dz = p.z - me.pos.z, d = Math.hypot(dx, dz) || 1, k = rr(d) / d; return [cx + (dx * cs + dz * sn) * k, cy + (-dx * sn + dz * cs) * k, d]; };
    this.still('hsd', c, [me.def.id, P.radar, P.scan, P.detect, w2 && w2.m.range].join(), (c, n) => {
      const face = c.createRadialGradient(cx, cy, 6, cx, cy, R0); face.addColorStop(0, 'rgba(52,170,112,0.27)'); face.addColorStop(0.6, 'rgba(40,130,88,0.13)'); face.addColorStop(1, 'rgba(34,110,78,0.08)'); c.fillStyle = face; c.beginPath(); c.arc(cx, cy, R0, 0, TAU); c.fill();
      if (P.radar) { const r = rr(P.radar), q = P.scan; c.fillStyle = 'rgba(96,255,160,0.05)'; c.beginPath(); c.moveTo(cx, cy); c.arc(cx, cy, r, N - q, N + q); c.fill(); n.begin().l(cx, cy, cx - Math.sin(q) * r, cy - Math.cos(q) * r).l(cx, cy, cx + Math.sin(q) * r, cy - Math.cos(q) * r).end('rgba(77,255,134,0.5)', 0.9);   // how far the antenna turns
        if (w2) { c.setLineDash([4, 3]); n.begin().arc(cx, cy, rr(w2.m.range), N - q, N + q).end('rgba(234,255,240,0.75)', 1); c.setLineDash([]); } }
      n.begin().arc(cx, cy, rr(15000)).end('rgba(77,255,134,0.15)', 0.7); n.begin(); for (const d of [5000, 10000, 20000]) n.arc(cx, cy, rr(d)); n.end('rgba(77,255,134,0.4)', 0.9);
      c.setLineDash([1.6, 3.6]); n.begin().l(cx, cy - R0, cx, cy + R0).l(cx - R0, cy, cx + R0, cy).end('rgba(77,255,134,0.24)', 0.8); c.setLineDash([3, 3]); n.begin().arc(cx, cy, rr(P.detect)).end('rgba(89,224,255,0.34)', 0.8); c.setLineDash([]);
      n.begin().arc(cx, cy, R0).end(G, 1.2); n.begin().t('HSD', 9, 11, 8.5).t(range / 1000 + ' KM', S - 9, 11, 8.5, 'right').end(G, 1.15); n.begin().box(cx - 17, 3, 34, 16).end(this.W, 1.2);
      const X = 8, Y = 20, z = 31; c.fillStyle = 'rgba(52,170,112,0.14)'; c.fillRect(X, Y, z, z); n.begin(); for (const k of [1, 2]) n.l(X + z * k / 3, Y, X + z * k / 3, Y + z).l(X, Y + z * k / 3, X + z, Y + z * k / 3); n.end('rgba(77,255,134,0.24)', 0.6); n.begin().box(X, Y, z, z).end('rgba(255,206,90,0.85)', 0.9);
    });
    c.save(); c.beginPath(); c.arc(cx, cy, R0, 0, TAU); c.clip();
    if (P.radar) { // the sweeping beam with its afterglow
      const r = rr(P.radar), t = (now / 1400) % 2, w = t < 1 ? 1 : -1, a = N + P.scan * (t < 1 ? t * 2 - 1 : 3 - t * 2), L = 0.48, lim = q => clamp(q, N - P.scan, N + P.scan), al = q => `rgba(96,255,160,${(0.22 * q ** 1.5).toFixed(3)})`, pie = (a0, a1, fill) => { c.beginPath(); c.moveTo(cx, cy); c.arc(cx, cy, r, Math.min(a0, a1), Math.max(a0, a1)); c.fillStyle = fill; c.fill(); };
      if (c.createConicGradient) { const g = c.createConicGradient(Math.min(a, a - w * L), cx, cy); for (let i = 0; i <= 5; i++) g.addColorStop(i / 5 * L / TAU, al(w > 0 ? i / 5 : 1 - i / 5)); pie(a, lim(a - w * L), g); }
      else for (let i = 0; i < 12; i++) pie(lim(a - w * i * L / 12), lim(a - w * (i + 1) * L / 12), al(1 - i / 12));
      n.begin().l(cx, cy, cx + Math.cos(a) * r, cy + Math.sin(a) * r).end('rgba(150,255,190,0.75)', 1.1);
    }
    // edge of the arena, hatched on the outside
    const B = WORLD.B, edge = this.sides(me, range, to, (q, tk) => { n.begin().p(...q).end('rgba(255,206,90,0.95)', 1.3); n.begin(); for (let i = 0; i < tk.length; i += 4) n.l(tk[i], tk[i + 1], tk[i + 2], tk[i + 3]); n.end('rgba(255,206,90,0.5)', 0.8); });
    if (me.head && me.hms) { const a = Math.atan2(me.hms.x, -me.hms.z) - yaw, r = rr(HMS.see); n.begin().l(cx + Math.sin(a) * 20, cy - Math.cos(a) * 20, cx + Math.sin(a) * r, cy - Math.cos(a) * r).arc(cx + Math.sin(a) * (r + 4), cy - Math.cos(a) * (r + 4), 4).end(this.C, 1.3); }   // where the helmet points
    c.restore();
    // compass rose
    n.begin(); for (let d = 0; d < 360; d += 5) { const a = (d - hd) * DEG + N, l = d % 10 ? 2.4 : d % 30 ? 4 : 6; n.l(cx + Math.cos(a) * R0, cy + Math.sin(a) * R0, cx + Math.cos(a) * (R0 - l), cy + Math.sin(a) * (R0 - l)); } n.end(G, 0.8);
    for (const big of [0, 1]) { n.begin(); for (let d = 0; d < 360; d += 30) if ((d % 90 === 0) === !!big) { const a = (d - hd) * DEG + N; n.t(big ? 'NESW'[d / 90] : d / 10, cx + Math.cos(a) * (R0 + 9), cy + Math.sin(a) * (R0 + 9), big ? 8.4 : 7.2, 'center'); } n.end(big ? this.W : G, big ? 1.35 : 1.05); }
    c.fillStyle = this.W; c.beginPath(); c.moveTo(cx, cy - R0 + 1); c.lineTo(cx - 3.4, cy - R0 + 8); c.lineTo(cx + 3.4, cy - R0 + 8); c.fill();
    n.begin(); for (const d of [5, 10, 20]) n.t(d, cx + rr(d * 1000) * 0.707, cy + rr(d * 1000) * 0.707, 7.2, 'center'); n.end(G, 1.05, 0.9);
    // who is there: in reach of the radar with its own shape, beyond it on the rim
    const L = [], far = [], busy = [[cx - 13, cy - 17, cx + 13, cy + 17]]; let foes = 0, friends = 0;
    for (const t of Game.planes) {
      if (t === me || !t.alive || t.wreck) continue; const ally = !!(me.team && t.team === me.team), q = to(t.pos), seen = ally || W.detects(me, t); if (ally) friends++; else if (seen) foes++;
      if (seen && q[2] <= range) { const tf = t.fwd(_b); L.push({ t, x: q[0], y: q[1], d: q[2], ally, a: Math.atan2(tf.x, -tf.z) - yaw, lk: K.t === t }); } else if (q[2] > range) far.push([q, ally, t]);
    }
    this.apart('hsd', L, 16, 23, cx, cy, 20); for (const q of L) { const h = q.lk ? 13.5 : 8; busy.push([q.x - h, q.y - h, q.x + h, q.y + h]); }
    const free = (x0, y0, x1, y1) => { for (const b of busy) if (x0 < b[2] && x1 > b[0] && y0 < b[3] && y1 > b[1]) return false; for (const x of [x0, x1]) for (const y of [y0, y1]) if (Math.hypot(x - cx, y - cy) > R0 - 1) return false; busy.push([x0, y0, x1, y1]); return true; };
    far.sort((a, b) => a[1] - b[1] || a[0][2] - b[0][2]); let k = 0; for (const [q, ally] of far) {
      if (!ally && ++k > 6) continue; const a = Math.atan2(q[1] - cy, q[0] - cx), ca = Math.cos(a), sa = Math.sin(a), r = R0 - 2.5, col = ally ? this.C : this.RED; c.globalAlpha = ally ? 0.6 : k === 1 ? 1 : 0.62; c.fillStyle = col; c.beginPath(); c.moveTo(cx + ca * r, cy + sa * r); for (const w of [2.6, Math.PI, -2.6]) { const z = w === Math.PI ? 3.4 : 7.4; c.lineTo(cx + ca * (r - 7) + Math.cos(a + w) * z * 0.62, cy + sa * (r - 7) + Math.sin(a + w) * z * 0.62); } c.closePath(); c.fill();
      const s = String(Math.round(q[2] / 1000)), w = n.width(s, 7.2) / 2, x = cx + ca * (r - 18), y = cy + sa * (r - 18); if (!ally && free(x - w, y - 4, x + w, y + 4)) n.begin().t(s, x, y, 7.2, 'center').end(col, 1.1, 0.8); c.globalAlpha = 1;
    }
    Shape.stamp(c, Shape.of(me), cx, cy, 37, 0, { halo: 'rgba(3,9,10,0.85)', body: '#0c2219', art: '#e2ffec', line: this.W, w: 0.9 });
    L.sort((a, b) => a.lk - b.lk || b.d - a.d);
    for (const q of L) if (!q.ally && this.aims(q.t, me) === 2) { c.setLineDash([3, 3]); n.begin().l(q.x, q.y, cx, cy).end('rgba(255,91,74,0.6)', 0.9); c.setLineDash([]); }
    for (const { t, x, y, ally, a, lk } of L) {
      const col = ally ? this.C : this.RED, v = 10 + Math.min(12, t.speed * 0.026), sa = Math.sin(a), ca = Math.cos(a); n.begin().l(x + sa * 9, y - ca * 9, x + sa * v, y - ca * v).end(col, 0.9);
      Shape.stamp(c, Shape.of(t), x, y, 21, a, { halo: 'rgba(3,9,10,0.8)', body: ally ? 'rgba(30,104,138,0.9)' : 'rgba(146,30,22,0.9)', line: col, w: 0.9 });
      if (lk) { if ((K.locked && K.out < 0.12) || Math.floor(now / 160) % 2) this.corner(n.begin(), x, y, 13, 4.5).end(this.W, 1.2); const l = Math.hypot(x - cx, y - cy); if (l > 36) { c.setLineDash([2, 2.4]); n.begin().l(cx + (x - cx) / l * 19, cy + (y - cy) / l * 19, x - (x - cx) / l * 15, y - (y - cy) / l * 15).end('rgba(234,255,240,0.75)', 0.8); c.setLineDash([]); } }
    }
    for (let i = L.length - 1; i >= 0; i--) { // how much higher or lower (km)
      const { t, x, y, ally, lk } = L[i], dy = t.pos.y - me.pos.y; if (Math.abs(dy) < 150) continue; const s = Math.min(9.9, Math.abs(dy) / 1000).toFixed(1), w = n.width(s, 7.2) + 7, g = lk ? 15 : 11, at = [[x + g, y - 4], [x - g - w, y - 4], [x - w / 2, y + g], [x - w / 2, y - g - 8], [x + g - 2, y + g - 3], [x + g - 2, y - g - 5], [x - g + 2 - w, y + g - 3], [x - g + 2 - w, y - g - 5]].find(p => free(p[0], p[1], p[0] + w, p[1] + 8)); if (!at) continue;
      const col = ally ? this.C : this.RED, u = dy > 0 ? 1 : -1, px = at[0] + 2.6, py = at[1] + 4; n.begin().t(s, at[0] + 7, py, 7.2).end(col, 1.05, 0.8); c.fillStyle = col; c.beginPath(); c.moveTo(px, py - 3.4 * u); c.lineTo(px + 2.8, py + 2.4 * u); c.lineTo(px - 2.8, py + 2.4 * u); c.fill();
    }
    for (const m of W.missiles) {
      if (!m.alive || m.t < 0) continue; const [x, y, d] = to(m.pos); if (d > range) continue; const a = Math.atan2(m.vel.x, -m.vel.z) - yaw, sa = Math.sin(a), ca = Math.cos(a), at = m.local ? m.target && m.target.key : m.targetKey, col = m.ownerKey === me.key ? this.W : at === me.key ? (Math.floor(now / 120) % 2 ? this.RED : this.Y) : this.Y;
      n.begin().l(x - sa * 3, y + ca * 3, x - sa * 12, y + ca * 12).end(col, 0.8); c.fillStyle = col; c.beginPath(); c.moveTo(x + sa * 4, y - ca * 4); c.lineTo(x - sa * 4 + ca * 2, y + ca * 4 + sa * 2); c.lineTo(x - sa * 4 - ca * 2, y + ca * 4 - sa * 2); c.fill();
    }
    // the whole arena with everybody known, north up: where in it am I
    { const z = 31, X = 8, Y = 20, h = z / 2, at = p => [X + h + clamp(p.x / B, -1, 1) * h, Y + h + clamp(p.z / B, -1, 1) * h], dot = (t, ally) => { const [x, y] = at(t.pos); c.fillStyle = ally ? this.C : this.RED; c.beginPath(); c.arc(x, y, 1.35, 0, TAU); c.fill(); };
      for (const [, ally, t] of far) dot(t, ally); for (const q of L) dot(q.t, q.ally); const [x, y] = at(me.pos); c.fillStyle = this.W; c.beginPath(); c.moveTo(x + sn * 4, y - cs * 4); c.lineTo(x - sn * 2.6 + cs * 2.3, y + cs * 2.6 + sn * 2.3); c.lineTo(x - sn * 2.6 - cs * 2.3, y + cs * 2.6 - sn * 2.3); c.fill(); }
    // figures: heading, target of the lock (or the nearest enemy), how many are in view, distance to the edge
    n.begin().t(String(Math.round(hd) % 360).padStart(3, '0'), cx, 11, 10, 'center').end(this.W, 1.2);
    let T = K.t && L.find(q => q.lk); if (!T) for (const q of L) if (!q.ally) T = q;
    if (T) { const d = T.t.pos.dist(me.pos), vc = W.closing(me, T.t); n.begin().t((AC_TAG[T.t.def.id] || [])[1] || '', 7, S - 30, 7.6).t((d / 1000).toFixed(1) + ' KM', 7, S - 18.5, 7.6).t((vc < 0 ? '-' : '+') + Math.abs(Math.round(vc)) + ' M/S', 7, S - 7, 7.6).end(T.lk ? (K.locked ? this.W : this.Y) : G, 1.1); }
    n.begin().t('TGT ' + foes, S - 7, S - 7, 7.6, 'right').end(foes ? this.RED : this.DIM, 1.1); if (me.team) n.begin().t('FRD ' + friends, S - 7, S - 18.5, 7.6, 'right').end(this.C, 1.1);
    if (edge < 5000) n.begin().t(edge > 0 ? 'EDGE ' + (edge / 1000).toFixed(1) : 'OUT', S - 9, 23, 7.6, 'right').end(this.Y, 1.1);
  },
  // fire-control radar: bearing across, range up (the classic B-scope), translucent green with a fine grid
  fcr(c, n, S, me, now) {
    const G = this.G, P = me.perf, x0 = 20, y0 = 25, w = S - 48, h = S - 62, cx = x0 + w / 2, sc = P.scan || 0.6, rg = P.radar || 25000, w2 = me.curW(), L = me.lock, X = a => cx + w / 2 * a / sc, Y = d => y0 + h * (1 - d / rg);
    this.still('fcr', c, P.scan, (c, n) => {
      const g = c.createLinearGradient(0, y0, 0, y0 + h); g.addColorStop(0, 'rgba(60,180,104,0.2)'); g.addColorStop(1, 'rgba(60,180,104,0.32)'); c.fillStyle = g; c.fillRect(x0, y0, w, h);
      n.begin(); for (let i = 1; i < 6; i++) { n.l(x0 + w * i / 6, y0, x0 + w * i / 6, y0 + h); if (i < 5) n.l(x0, y0 + h * i / 5, x0 + w, y0 + h * i / 5); } n.end('rgba(77,255,134,0.28)', 0.8); n.begin().box(x0, y0, w, h).l(cx, y0, cx, y0 + h).end('rgba(77,255,134,0.75)', 1);
      n.begin(); for (const d of [5, 10, 15, 20, 25]) n.t(d, x0 + w + 5, Y(d * 1000) + (d === 25 ? 3.5 : 0), 7); n.t('-' + Math.round(sc * RAD) + '°', x0 + 3, y0 + 7, 6.6).t(Math.round(sc * RAD) + '°', x0 + w - 3, y0 + 7, 6.6, 'right').end(G, 1);
    });
    const right = me.right(_c), up = me.up(_d), bank = Math.atan2(right.y, up.y), pt = Math.asin(clamp(me.fwd(_a).y, -1, 1)), hy = y0 + h / 2 + pt * 70, cb = Math.cos(bank), sb = Math.sin(bank); // small horizon
    n.begin().l(cx - cb * 46, hy - sb * 46, cx - cb * 14, hy - sb * 14).l(cx + cb * 14, hy + sb * 14, cx + cb * 46, hy + sb * 46).end('rgba(89,224,255,0.75)', 1.1);
    const t = (now / 1400) % 2, q = t < 1 ? 1 : -1, sw = x0 + w * (t < 1 ? t : 2 - t); c.save(); c.beginPath(); c.rect(x0, y0, w, h); c.clip(); for (let i = 0; i < 8; i++) { c.fillStyle = `rgba(110,255,160,${(0.3 * (1 - i / 8) ** 1.6).toFixed(3)})`; c.fillRect(Math.min(sw - q * i * 4, sw - q * (i + 1) * 4), y0, 4, h); } n.begin().l(sw, y0, sw, y0 + h).end('rgba(170,255,200,0.8)', 1.2); c.restore();
    let T = null; const f = me.fwd(_a), yaw = Math.atan2(f.x, -f.z), busy = [], tags = [], L2 = [];
    for (const p of Game.planes) {
      if (p === me || !p.alive || p.wreck) continue; const ally = me.team && p.team === me.team; if (!ally && !W.detects(me, p)) continue; const v = _b.subV(p.pos, me.pos), d = v.len(); v.irot(me.q); let az = Math.atan2(v.x, -v.z); if (L.t === p) az = clamp(az, -sc * 0.98, sc * 0.98); if (Math.abs(az) > sc || d > rg) continue;   // (the seeker turns farther than this page shows: its target waits at the edge)
      const tf = p.fwd(_b); L2.push({ t: p, ally, d, x: X(az), y: Y(d), a: Math.atan2(tf.x, -tf.z) - yaw });
    }
    this.apart('fcr', L2, 15, 18); for (const { t: p, ally, d, x, y, a } of L2) {
      Shape.stamp(c, Shape.of(p), x, y, 19, a, { halo: 'rgba(3,20,12,0.7)', body: ally ? 'rgba(30,104,138,0.9)' : '#4dff86', line: ally ? this.C : this.W, w: 0.8 });
      if (L.t === p) { T = [p, d]; if ((L.locked && L.out < 0.12) || Math.floor(now / 160) % 2) n.begin().l(x - 14, y - 9, x - 14, y + 9).l(x + 14, y - 9, x + 14, y + 9).end(L.locked ? this.W : this.Y, 1.8); } else tags.push([x, y, (p.pos.y / 1000).toFixed(1), ally]); const h = L.t === p ? 15 : 8; busy.push([x - h, y - 9, x + h, y + 9]);
    }
    for (const [x, y, s, ally] of tags) { const w = n.width(s, 7) / 2, at = [[x, y + 14], [x, y - 14], [x + 11 + w, y], [x - 11 - w, y]].find(p => p[0] - w > x0 && p[0] + w < S - 28 && !busy.some(b => p[0] - w < b[2] && p[0] + w > b[0] && p[1] - 4 < b[3] && p[1] + 4 > b[1])); if (!at) continue; busy.push([at[0] - w, at[1] - 4, at[0] + w, at[1] + 4]); n.begin().t(s, at[0], at[1], 7, 'center').end(ally ? this.C : G, 1.05); }
    if (w2) { const y = Y(Math.min(rg, w2.m.range)); n.begin().p(x0 - 9, y - 4, x0 - 2, y, x0 - 9, y + 4).l(x0 - 5, y0 + h, x0 - 5, y + 4).end(G, 1.1); }   // reach of the selected missile
    if (T) { const vc = W.closing(me, T[0]); n.begin().t((AC_TAG[T[0].def.id] || [])[1] || '', x0, S - 24, 8).t((T[1] / 1000).toFixed(1) + ' KM', x0, S - 10, 8).t((T[0].pos.y / 1000).toFixed(1) + ' ALT', cx + 6, S - 24, 8, 'center').t(Math.round(vc) + ' M/S', cx + 6, S - 10, 8, 'center').t(L.p < 1 ? 'ACQ' : L.out < 0.12 ? 'TRACK' : 'MEM', S - 12, S - 17, 8, 'right').end(L.locked ? this.W : this.Y, 1.15); }
    n.begin().t('FCR', 10, 12, 8.5).t(me.head ? 'TWS HMS' : 'TWS HDN', cx, 12, 8.5, 'center').t(rg / 1000 + ' KM', S - 10, 12, 8.5, 'right').end(G, 1.15);
  },
  // where the missiles go in a drawing from above with `k` pixels per metre: at their stations, those side by side at least `w` apart
  stations(vm, k, w) {
    if (this.stK === k && this.stV === vm) return this.stM; const M = new Map(), P = (vm.pylR || []).concat(vm.pylI || []); for (const p of P) M.set(p, [p[0] * k, p[2] * k]); const Q = [...M.values()];
    for (let it = 0; it < 12; it++) for (const a of Q) for (const b of Q) if (a[0] < b[0] || (a[0] === b[0] && Q.indexOf(a) < Q.indexOf(b))) { const d = w - (b[0] - a[0]); if (d > 0 && a !== b && Math.abs(a[1] - b[1]) < w * 2.2) { a[0] -= d / 2; b[0] += d / 2; } }
    this.stK = k; this.stV = vm; return (this.stM = M);
  },
  // stores: where each missile hangs, what is left, gun, flares
  sms(c, n, S, me, now) {
    const d = me.def, G = this.G, vm = me.vm || me.model, o = Shape.of(me), cx = S / 2, cy = 124, sz = 176, k = sz / 2 / (o ? o.r : me.model.radius);
    if (o) Shape.stamp(c, o, cx, cy, sz, 0, { art: 'rgba(77,255,134,0.62)', line: 'rgba(77,255,134,0.85)', w: 0.9 });
    const at = this.stations(vm, k, 7.4); const list = (arr, left, cap, w, sel, rl, per) => { for (let i = 0; i < cap; i++) { const p = arr[i]; if (!p) continue; const has = i >= cap - left, x = cx + at.get(p)[0], y = cy + at.get(p)[1], L = 9; const next = !has && i === cap - left - 1; n.begin().p(x, y - L, x + 2.4, y - L + 4, x + 2.4, y + L, x - 2.4, y + L, x - 2.4, y - L + 4, x, y - L).l(x - 5, y + L, x + 5, y + L); if (has) { c.fillStyle = sel ? '#eafff0' : 'rgba(77,255,134,0.6)'; c.fill(); } n.end(has ? (sel ? this.W : G) : this.DIM, 1);
      if (next) { const q = clamp(rl / per, 0, 1); c.fillStyle = this.Y; c.fillRect(x - 2, y + L - 2 * L * q, 4, 2 * L * q); } } };
    if (d.wR) list(vm.pylR, me.mR, d.wR.n, d.wR, me.wsel === 'rad', me.reloadR, RELOAD_RAD); if (d.wI) list(vm.pylI, me.mI, d.wI.n, d.wI, me.wsel === 'ir', me.reloadI, RELOAD_IR);
    const row = (w, left, sel, x) => { if (!w) return; const s = left + 'X ' + w.m.short.replace(/[^A-Z0-9.\- ]/gi, ''); n.begin().t(s, x, S - 30, 9.5, x < cx ? 'left' : 'right'); if (sel) { const wd = n.width(s, 9.5) + 8; n.box(x < cx ? x - 4 : x - wd + 4, S - 39, wd, 18); } n.end(sel ? this.W : left ? G : this.RED, 1.3); };
    row(d.wR, me.mR, me.wsel === 'rad', 18); row(d.wI, me.mI, me.wsel === 'ir', S - 18);
    const st = me.st, hot = st.heat && me.gunLock > 0; n.begin().t(st.heat ? (hot ? 'GUN HOT ' + me.gunLock.toFixed(1) : 'GUN ' + Math.round(me.heat * 100) + '%') : 'GUN ' + Math.floor(me.ammo), 18, S - 11, 8.5).end(hot || (st.heat && me.heat > 0.7) || (!st.heat && me.ammo < st.ammo * 0.2) ? this.Y : G, 1.2);
    if (me.perf.flareCd > 0) n.begin().t(me.flareCdT > 0 ? 'FLARE ' + me.flareCdT.toFixed(1) : 'FLARE RDY', S - 18, S - 11, 8.5, 'right').end(me.flareCdT > 0 ? this.Y : G, 1.2);
    const w = me.curW(), rdy = w && me.mslLeft(w.m.type) > 0; n.begin().t('SMS', 20, 12, 9).t(rdy ? 'ARM' : 'SAFE', cx, 12, 9, 'center').t(w ? (w.m.type === 'ir' ? 'SRM' : 'MRM') : '-', S - 18, 12, 9, 'right').end(G, 1.2);
    if (d.bays && me.bay.some(q => q > 0)) n.begin().t(['MAIN L', 'MAIN R', 'SIDE L', 'SIDE R'][me.bayI] + ' OPEN', cx, 26, 8, 'center').end(this.Y, 1.2);
  },
  // Radar warning receiver: who is looking at me and where from. The closer to the middle, the worse: search, locking on (yellow), locked (red). Codes
  // that would lie on top of each other are moved apart; the mark on the rim keeps the true direction
  rwr(c, n, S, me, now) {
    const cx = S / 2, cy = S / 2, R1 = 114, G = this.G, f = me.fwd(_a), yaw = Math.atan2(f.x, -f.z), bl = Math.floor(now / 160) % 2 === 0, Q2 = [], N = Math.PI / 2; let worst = 0;
    this.still('rwr', c, '', (c, n) => {
      const face = c.createRadialGradient(cx, cy, 10, cx, cy, R1); face.addColorStop(0, 'rgba(52,170,112,0.25)'); face.addColorStop(1, 'rgba(34,110,78,0.07)'); c.fillStyle = face; c.beginPath(); c.arc(cx, cy, R1, 0, TAU); c.fill();
      n.begin().arc(cx, cy, R1).end(G, 1.5); n.begin().arc(cx, cy, 44).arc(cx, cy, 78).end('rgba(77,255,134,0.3)', 1.1); n.begin(); for (let i = 0; i < 36; i++) { const a = i * 10 * DEG, l = i % 9 === 0 ? 11 : i % 3 ? 4 : 7; n.l(cx + Math.cos(a) * R1, cy + Math.sin(a) * R1, cx + Math.cos(a) * (R1 - l), cy + Math.sin(a) * (R1 - l)); } n.end(this.DIM, 1.2);
    });
    Shape.stamp(c, Shape.of(me), cx, cy, 46, 0, { art: 'rgba(120,255,170,0.75)', line: G, w: 1.1 });
    for (const p of Game.planes) {
      if (p === me || !p.alive || p.wreck || (me.team && p.team === me.team) || !p.perf.radar) continue; const lk = this.aims(p, me), v = _b.subV(me.pos, p.pos), d = v.len();
      if (!lk && (d > p.perf.radar || Math.acos(clamp(v.dot(p.fwd(_c)) / (d || 1), -1, 1)) > p.perf.scan)) continue; const a = Math.atan2(-v.x, v.z) - yaw; Q2.push({ a, b: a, r: lk === 2 ? 61 : lk ? 78 : 93, lk, d, s: (AC_TAG[p.def.id] || [])[2] || 'U' }); worst = Math.max(worst, lk);
    }
    for (const m of HUD.incoming(me).list) { const dx = m.pos.x - me.pos.x, dz = m.pos.z - me.pos.z, a = Math.atan2(dx, -dz) - yaw, d = Math.hypot(dx, dz); Q2.push({ a, b: a, r: lerp(40, 94, clamp(d / 9000, 0, 1)), lk: 3, d: d * 0.1, s: 'M' }); worst = 3; }
    Q2.sort((a, b) => b.lk - a.lk || a.d - b.d); const L = Q2.slice(0, 9);
    for (let it = 0; it < 40; it++) for (let i = 0; i < L.length; i++) for (let j = 0; j < i; j++) { // too close: both move along their circle, the less important one more
      const p = L[i], q = L[j], x = Math.sin(p.b) * p.r - Math.sin(q.b) * q.r, y = Math.cos(p.b) * p.r - Math.cos(q.b) * q.r, d = Math.hypot(x, y), need = 39 - d; if (need <= 0) continue; let s = Math.atan2(Math.sin(p.b - q.b), Math.cos(p.b - q.b)); if (Math.abs(s) < 1e-3) s = i & 1 ? 1 : -1; s = Math.sign(s); p.b += s * need * 0.32 / p.r; q.b -= s * need * 0.18 / q.r; }
    for (const q of L) {
      const col = q.lk > 1 ? this.RED : q.lk ? this.Y : G, x = cx + Math.sin(q.b) * q.r, y = cy - Math.cos(q.b) * q.r, sa = Math.sin(q.a), ca = Math.cos(q.a); n.begin().l(cx + sa * R1, cy - ca * R1, cx + sa * (R1 - 9), cy - ca * (R1 - 9)).end(col, 3);
      if (q.lk > 1) { c.setLineDash([4, 4]); n.begin().l(cx + Math.sin(q.b) * 24, cy - Math.cos(q.b) * 24, cx + Math.sin(q.b) * (q.r - 15), cy - Math.cos(q.b) * (q.r - 15)).end(col, 1.4); c.setLineDash([]); }
      if (q.lk === 3) { if (bl) n.begin().t('M', x, y, 16, 'center').p(x, y - 18, x + 17, y, x, y + 18, x - 17, y, x, y - 18).end(col, 2.3); continue; }
      n.begin().t(q.s, x, y + 2, 16.5, 'center').p(x - 12, y - 10, x, y - 16.5, x + 12, y - 10).end(col, 2); if (q.lk === 2 && bl) n.begin().arc(x, y, 20).end(col, 1.7);
    }
    if (worst && (worst < 2 || bl)) { c.fillStyle = 'rgba(3,8,10,0.8)'; c.fillRect(cx - 34, cy + 25, 68, 15); n.begin().t(['', 'SPIKE', 'LOCK', 'MISSILE'][worst], cx, cy + 33, 11, 'center').end(worst > 1 ? this.RED : this.Y, 1.7); }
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
  asi(c, S, me) { const a0 = 0.62 * Math.PI, a1 = 2.38 * Math.PI, v = me.speed * 3.6; dialFace(c, S, { a0, a1, ticks: 50, maj: 5, num: i => String(i * 2), title: 'AIRSPEED', sub: 'KM/H x10' }); c.strokeStyle = '#d2402f'; c.lineWidth = 6; const lim = a0 + (a1 - a0) * clamp(me.st.vab * HIGH.k / 1000, 0, 1); c.beginPath(); c.moveTo(S / 2 + Math.cos(lim) * 104, S / 2 + Math.sin(lim) * 104); c.lineTo(S / 2 + Math.cos(lim) * 86, S / 2 + Math.sin(lim) * 86); c.stroke(); dialNeedle(c, S, a0 + (a1 - a0) * clamp(v / 1000, 0, 1.02), 84, 5); dialGlass(c, S); },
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
  const r = S / 2, f = me.fwd(_a), yaw = Math.atan2(f.x, -f.z), cs = Math.cos(yaw), sn = Math.sin(yaw), range = 5000, rr = d => (r - 40) * Math.pow(Math.min(1.4, d / range), 0.62), n = MFD.pages.spot.pen, to = p => { const dx = p.x - me.pos.x, dz = p.z - me.pos.z, d = Math.hypot(dx, dz) || 1, k = rr(d) / d; return [r + (dx * cs + dz * sn) * k, r + (-dx * sn + dz * cs) * k, d]; }; dialFace(c, S, {});
  c.save(); c.translate(r, r); c.rotate(-yaw); c.strokeStyle = c.fillStyle = '#e8e2c6'; for (let i = 0; i < 36; i++) { c.save(); c.rotate(i * 10 * DEG); c.lineWidth = i % 3 ? 1.6 : 3; c.beginPath(); c.moveTo(0, -r + 18); c.lineTo(0, -r + (i % 3 ? 24 : 29)); c.stroke(); if (i % 9 === 0) { c.font = '700 20px "Saira Condensed", "Arial Narrow", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('NESW'[i / 9], 0, -r + 40); } c.restore(); } c.restore();
  c.save(); c.beginPath(); c.arc(r, r, r - 30, 0, TAU); c.clip(); n.begin().arc(r, r, rr(2000)).arc(r, r, rr(4000)).end('rgba(232,226,198,0.32)', 1.3); n.begin().arc(r, r, rr(1000)).arc(r, r, rr(3000)).end('rgba(232,226,198,0.14)', 1);
  c.font = '600 14px "Saira Condensed", "Arial Narrow", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; for (const d of [2, 4]) { const x = r + rr(d * 1000) * 0.707, y = r + rr(d * 1000) * 0.707; c.fillStyle = '#101214'; c.beginPath(); c.arc(x, y, 7, 0, TAU); c.fill(); c.fillStyle = 'rgba(232,226,198,0.75)'; c.fillText(d, x, y + 0.5); }
  MFD.sides(me, range * 1.2, to, (q, tk) => { n.begin().p(...q).end('rgba(240,160,48,0.95)', 2); n.begin(); for (let i = 0; i < tk.length; i += 4) n.l(tk[i], tk[i + 1], tk[i + 2], tk[i + 3]); n.end('rgba(240,160,48,0.5)', 1.3); });
  const L = []; for (const t of Game.planes) { if (t === me || !t.alive || t.wreck) continue; const ally = me.team && t.team === me.team; if (!ally && !W.detects(me, t)) continue; const [x, y, d] = to(t.pos), tf = t.fwd(_b); if (d < range * 1.15) L.push({ t, ally, x, y, a: Math.atan2(tf.x, -tf.z) - yaw }); }
  MFD.apart('spot', L, 21, 24, r, r, 25); for (const { t, ally, x, y, a } of L) { const col = ally ? '#8fc2ff' : '#ff6a55'; Shape.stamp(c, Shape.of(t), x, y, 27, a, { halo: 'rgba(8,8,9,0.7)', body: col, line: '#fff4dc', w: 0.8 }); const dy = t.pos.y - me.pos.y; if (Math.abs(dy) > 250) { c.fillStyle = col; c.beginPath(); const u = dy > 0 ? -1 : 1; c.moveTo(x + 14, y + u * 5); c.lineTo(x + 18, y - u * 3); c.lineTo(x + 10, y - u * 3); c.fill(); } }
  c.restore(); Shape.stamp(c, Shape.of(me), r, r, 40, 0, { halo: 'rgba(8,8,9,0.8)', body: '#2b1f0d', art: '#ffd08a', line: '#f0a030', w: 1.4 }); c.fillStyle = '#f0a030'; c.beginPath(); c.moveTo(r, 16); c.lineTo(r - 7, 5); c.lineTo(r + 7, 5); c.fill(); dialGlass(c, S);
};
