// ===================== the aircraft seen from above =====================
// Radar, warning receiver, stores page and menu show every type by its own shape. It is taken from the 3-D model in use, here on the
// player's computer: the triangles are laid on a grid from straight above (the highest one shows), the edge of the covered area becomes a
// line drawing that is sharp at any size, and the surfaces become a drawing in light and shade. Until the hi-detail model has arrived the
// coded model of the type stands in. All of it happens a few milliseconds per picture (Shape.step), so that nothing stutters.
// Lengths in metres, x to the right, nose at -z (up on the displays).

// one empty grid of n x n cells for an aircraft that reaches R metres from its centre: height, normal, 0 nothing | 1 solid | 2 glass
function topGrid(R, n) { return { n, R, y: new Float32Array(n * n).fill(-1e9), a: new Float32Array(n * n), b: new Float32Array(n * n), c: new Float32Array(n * n), g: new Uint8Array(n * n) }; }
// Lays triangles on the grid. V: x y z nx ny nz of every corner; I: the corners of the triangles (or null: three in a row);
// use(i, j, k): what a triangle is made of, 0 leaves it out; M: optional matrix for all of them (a swung wing)
function* layTop(G, V, I, count, use, M) {
  const { n, R, y: H, a: A, b: B, c: C, g: K } = G, k = n / 2 / R, h = n / 2, Q = new Float64Array(18), W = [0, 0, 0]; let work = 0;
  for (let t = 0; t < count; t += 3) {
    W[0] = I ? I[t] : t; W[1] = I ? I[t + 1] : t + 1; W[2] = I ? I[t + 2] : t + 2; const u = use(W[0], W[1], W[2]); if ((work += 6) > 5e4) { work = 0; yield; } if (!u) continue;
    for (let q = 0; q < 3; q++) {
      const s = W[q] * 6, o = q * 6; let x = V[s], y = V[s + 1], z = V[s + 2], a = V[s + 3], b = V[s + 4], c = V[s + 5];
      if (M) { const X = M[0] * x + M[4] * y + M[8] * z + M[12], Y = M[1] * x + M[5] * y + M[9] * z + M[13], Z = M[2] * x + M[6] * y + M[10] * z + M[14], p = M[0] * a + M[4] * b + M[8] * c, r = M[1] * a + M[5] * b + M[9] * c, w = M[2] * a + M[6] * b + M[10] * c; x = X; y = Y; z = Z; a = p; b = r; c = w; }
      Q[o] = x * k + h; Q[o + 1] = z * k + h; Q[o + 2] = y; Q[o + 3] = a; Q[o + 4] = b; Q[o + 5] = c;
    }
    const x0 = Q[0], y0 = Q[1], x1 = Q[6], y1 = Q[7], x2 = Q[12], y2 = Q[13], D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0); if (D > -1e-5 && D < 1e-5) continue;
    const xa = Math.max(0, Math.ceil(Math.min(x0, x1, x2) - 0.5)), xb = Math.min(n - 1, Math.floor(Math.max(x0, x1, x2) - 0.5)), ya = Math.max(0, Math.ceil(Math.min(y0, y1, y2) - 0.5)), yb = Math.min(n - 1, Math.floor(Math.max(y0, y1, y2) - 0.5));
    if (xa > xb || ya > yb) continue; const e = 1 / D, ux = (y2 - y0) * e, uy = -(x2 - x0) * e, vx = -(y1 - y0) * e, vy = (x1 - x0) * e; work += (xb - xa + 1) * (yb - ya + 1);
    for (let y = ya; y <= yb; y++) {
      let p = (xa + 0.5 - x0) * ux + (y + 0.5 - y0) * uy, q = (xa + 0.5 - x0) * vx + (y + 0.5 - y0) * vy;
      for (let x = xa, i = y * n + xa; x <= xb; x++, i++, p += ux, q += vx) {
        if (p < -1e-6 || q < -1e-6 || p + q > 1.000001) continue; const r = 1 - p - q, H1 = r * Q[2] + p * Q[8] + q * Q[14]; if (H1 <= H[i]) continue;
        H[i] = H1; A[i] = r * Q[3] + p * Q[9] + q * Q[15]; B[i] = r * Q[4] + p * Q[10] + q * Q[16]; C[i] = r * Q[5] + p * Q[11] + q * Q[17]; K[i] = u;
      }
    }
  }
}
// The edges of what is covered, as closed lines of few points [x0, y0, x1, y1, ...] in metres. tol: how far, in cells, a line may be off
function* topLines(G, tol = 0.8) {
  const { n, R, g: K } = G, W = n + 2, m = new Uint8Array(W * W), seen = new Uint8Array(W * W), out = [];
  for (let y = 0, i = 0; y < n; y++) for (let x = 0, j = (y + 1) * W + 1; x < n; x++, i++, j++) if (K[i]) m[j] = 1; yield;
  for (let i = W; i < W * W - W; i++) if (!m[i] && ((m[i - 1] & 1 && m[i + 1] & 1) || (m[i - W] & 1 && m[i + W] & 1))) m[i] = 2; yield;   // slits one cell wide between two parts that touch are closed
  const DX = [1, 0, -1, 0], DY = [0, 1, 0, -1], RT = [0, -1, -W - 1, -W], LT = [-W, 0, -1, -W - 1];   // walks around with the covered side on the right
  for (let s = W; s < W * W - W; s++) {
    if (s % 65536 === 0) yield; if (!m[s] || m[s - W] || seen[s]) continue; const P = [], y0 = (s / W) | 0; let X = s % W, Y = y0, v = s, d = 0, area = 0;
    do {
      if (d === 0) { seen[v] = 1; area += y0 - Y; } else if (d === 2) area += Y - y0; P.push(X + DX[d] / 2, Y + DY[d] / 2); X += DX[d]; Y += DY[d]; v += DX[d] + DY[d] * W;
      if (m[v + LT[d]]) d = (d + 3) & 3; else if (!m[v + RT[d]]) d = (d + 1) & 3;
    } while (v !== s || d !== 0);
    if (Math.abs(area) < n * n * 1.4e-4) continue; const L = thin(P, tol), o = new Float32Array(L.length); for (let i = 0; i < L.length; i++) o[i] = ((L[i] - 1) / n * 2 - 1) * R; out.push(o); yield;
  }
  return out;
}
// a closed line without the points that are hardly off the way (Douglas-Peucker)
function thin(P, tol) {
  const n = P.length / 2, keep = new Uint8Array(n); let a = 0, b = 0, w = -1; for (let i = 0; i < n; i++) if (P[i * 2 + 1] < P[a * 2 + 1]) a = i; for (let i = 0; i < n; i++) { const d = (P[i * 2] - P[a * 2]) ** 2 + (P[i * 2 + 1] - P[a * 2 + 1]) ** 2; if (d > w) { w = d; b = i; } } keep[a] = keep[b] = 1;
  const S = [[a, b < a ? b + n : b], [b, a < b ? a + n : a]], o = [];
  while (S.length) {
    const [i, j] = S.pop(), ax = P[(i % n) * 2], ay = P[(i % n) * 2 + 1], dx = P[(j % n) * 2] - ax, dy = P[(j % n) * 2 + 1] - ay, l = dx * dx + dy * dy || 1; let far = tol * tol, k = -1;
    for (let q = i + 1; q < j; q++) { const e = q < n ? q : q - n, px = P[e * 2] - ax, py = P[e * 2 + 1] - ay, t = Math.max(0, Math.min(1, (px * dx + py * dy) / l)), u = px - dx * t, v = py - dy * t, d = u * u + v * v; if (d > far) { far = d; k = q; } }
    if (k > 0) { keep[k % n] = 1; S.push([i, k], [k, j]); }
  }
  for (let i = 0; i < n; i++) if (keep[i]) o.push(P[i * 2], P[i * 2 + 1]); return o;
}
// The surfaces in light and shade, half as many cells to a side: how bright each one is (0..255). Creases, steps and the edge of the glass are fine bright lines
function* topShade(G) {
  const { n, y: H, a: A, b: B, c: C, g: K } = G, s = n >> 1, o = new Uint8ClampedArray(s * s), v = new Float32Array(n * n), part = n * 40, E = (d, k0, k) => (d < k0 ? 0 : Math.min(1, (d - k0) * k));
  for (let i = 0; i < n * n; i++) { if (i % part === 0) yield; if (K[i]) { const l = 1 / (Math.sqrt(A[i] * A[i] + B[i] * B[i] + C[i] * C[i]) || 1); A[i] *= l; B[i] = Math.abs(B[i] * l); C[i] *= l; } }
  for (let i = n; i < n * n - n; i++) {
    if (i % part === 0) yield; const g = K[i]; if (!g) continue; let e = 0;
    for (let q = 0; q < 2; q++) { const j = q ? i + n : i + 1; if (K[j]) e = Math.max(e, E(1 - (A[i] * A[j] + B[i] * B[j] + C[i] * C[j]), 0.05, 5), E(Math.abs(H[i] - H[j]), 0.05, 9), K[j] !== g ? 0.8 : 0); }
    const f = Math.max(0, A[i] * -0.42 + B[i] * 0.74 - C[i] * 0.52), f2 = f * f, f4 = f2 * f2; v[i] = Math.max(g === 2 ? 0.05 + 0.75 * f4 * f4 * f4 : 0.14 + 0.5 * f2, e * 0.85);
  }
  yield; for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) { const i = (y * n + x) * 2; o[y * s + x] = (v[i] + v[i + 1] + v[i + n] + v[i + n + 1]) * 64; }
  return o;
}

const Shape = {
  cache: {}, jobs: [], asked: {}, shown: [], SWEEP: [20, 32, 44, 56, 68],   // SWEEP: the wings of the F-14 swing, so it has a picture for every 12 degrees
  // The picture of an aircraft (or of a type at rest): { r: half size (m), path, art: [canvas, half and quarter size], prop }. null: not ready yet
  of(o) { const d = o.def || o, e = this.cache[d.id]; if (!e) { if (!this.asked[d.id]) { this.asked[d.id] = 1; this.jobs.push({ id: d.id, def: d }); } return null; } const L = e.L; return L[L.length > 1 && o.sweep !== undefined ? clamp(Math.round((o.sweep - 20) / 12), 0, L.length - 1) : 0]; },
  // A drawing on a page: fn draws it as soon as the shape is there, and again when a better one has arrived
  show(cv, def, fn) { this.shown.push({ cv, id: def.id, fn }); const s = this.of(def); if (s) fn(s); },
  // once per picture, for about `ms` milliseconds; the type that is flown or looked at goes first
  step(ms) {
    if (!this.jobs.length) return; const t0 = performance.now(), top = Game.me ? Game.me.def.id : HD.top;
    do {
      const j = this.jobs.find(q => q.id === top) || this.jobs[0], out = () => { const i = this.jobs.indexOf(j); if (i >= 0) this.jobs.splice(i, 1); };
      if (!j.gen) { out(); if (!this.cache[j.id] && !this.jobs.some(q => q.id === j.id)) acModel(j.def); }   // not built yet: acModel() hands its corners over to coded()
      else try { if (j.gen.next().done) out(); } catch (e) { out(); console.error(e); }
    } while (this.jobs.length && performance.now() - t0 < ms);
  },
  // the hi-detail model beats the coded one, whichever comes first
  add(id, hd, gen) { if (!hd && ((this.cache[id] && this.cache[id].hd) || this.jobs.some(j => j.id === id && j.hd))) return; this.jobs = this.jobs.filter(j => j.id !== id); this.jobs.push({ id, hd, gen }); },
  // the coded model (small grid; types without a model file get the full one)
  coded(def, m) {
    const D = m.data, N = D.length / 9; this.add(def.id, false, this.work(def.id, m.fine ? 640 : 360, N, () => { const V = new Float32Array(N * 6); for (let i = 0; i < N; i++) for (let q = 0; q < 6; q++) V[i * 6 + q] = D[i * 9 + q]; return V; },
      null, N, m.bones, i => D[i * 9 + 7], i => (D[i * 9 + 8] ? 0 : D[i * 9 + 6] === MAT.GLASS ? 2 : 1), m.props[0], false));
  },
  // the hi-detail model, from its file
  file(id, H, buf, base) {
    const S = new Int16Array(buf, base, H.nv * 8), B = new Int8Array(buf, base, H.nv * 16), I = H.idx32 ? new Uint32Array(buf, base + H.ioff, H.ni) : new Uint16Array(buf, base + H.ioff, H.ni), glass = new Uint8Array(H.nv), M = H.meta;
    this.add(id, true, this.work(id, 640, H.nv, () => {
      const V = new Float32Array(H.nv * 6); for (let i = 0; i < H.nv; i++) for (let k = 0; k < 3; k++) { V[i * 6 + k] = H.pc[k] + H.ph[k] * S[i * 8 + k] / 32767; V[i * 6 + 3 + k] = B[i * 16 + 8 + k]; }
      for (const g of H.groups) if (g.mode === 2) for (let i = g.start; i < g.start + g.count; i++) glass[I[i]] = 1; return V;
    }, I, H.ni, M.bones || [null], i => B[i * 16 + 11], i => (S[i * 8 + 3] && S[i * 8 + 3] < 1000 ? 0 : glass[i] ? 2 : 1), (M.props || [])[0], true));
  },
  // N corners from get(), count: how many of them the triangles use; bones: the hinges, bone(i): the one a corner hangs on; solid(i): 0 leave out (missiles), 1 solid, 2 glass
  *work(id, n, N, get, I, count, bones, bone, solid, prop, hd) {
    const V = get(), K = bones.map(b => (b ? b.kind : '')), sw = K.map((k, i) => (k === 'swing' ? i : 0)).filter(Boolean), pb = K.indexOf('prop'), cy = pb > 0 ? bones[pb].pivot[1] : 0, L = []; let R = 0; yield;
    for (let i = 0; i < N; i++) { if (i % 16384 === 16383) yield; if (solid(i) && K[bone(i)] !== 'hide' && K[bone(i)] !== 'prop') R = Math.max(R, Math.abs(V[i * 6]), Math.abs(V[i * 6 + 2])); } R *= 1.02; yield;
    const hub = i => V[i * 6] ** 2 + (V[i * 6 + 1] - cy) ** 2 < 0.2, use = (i, j, k) => { const q = K[bone(i)]; return q === 'hide' || q === 'swing' || (q === 'prop' && !(hub(i) && hub(j) && hub(k))) ? 0 : solid(i); };   // (of a propeller only the spinner)
    const G = topGrid(R, n); yield* layTop(G, V, I, count, use);
    for (const a of sw.length ? this.SWEEP : [0]) {
      const g = sw.length ? { n, R, y: G.y.slice(), a: G.a.slice(), b: G.b.slice(), c: G.c.slice(), g: G.g.slice() } : G; yield;
      for (const w of sw) { const b = bones[w], q = new Q().axisAngle(b.axis[0], b.axis[1], b.axis[2], -b.side * (a - (b.rest === undefined ? 20 : b.rest)) * DEG), p = new V3(...b.pivot), r = p.clone().rot(q); yield* layTop(g, V, I, count, i => (bone(i) === w ? solid(i) : 0), M4.fromQP(M4.create(), q, p.sub(r))); }
      const lines = yield* topLines(g); yield; const art = yield* topShade(g); yield; L.push(this.finish(lines, art, n >> 1, R, prop)); yield;
    }
    this.cache[id] = { L, hd }; this.shown = this.shown.filter(w => w.cv.isConnected); for (const w of this.shown) if (w.id === id) w.fn(L[0]);
  },
  finish(lines, art, s, R, prop) {
    const path = new Path2D(); for (const l of lines) { path.moveTo(l[0], l[1]); for (let i = 2; i < l.length; i += 2) path.lineTo(l[i], l[i + 1]); path.closePath(); }
    const im = new ImageData(s, s), d = im.data; for (let i = 0; i < art.length; i++) { d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = 255; d[i * 4 + 3] = art[i]; }
    const A = []; for (let k = s; k >= s / 4; k >>= 1) { const cv = document.createElement('canvas'), c = cv.getContext('2d'); cv.width = cv.height = k; if (A.length) { c.imageSmoothingQuality = 'high'; c.drawImage(A[A.length - 1], 0, 0, k, k); } else c.putImageData(im, 0, 0); A.push(cv); }
    return { r: R, path, art: A, prop, tint: new Map(), stamps: new Map() };
  },
  // Draws a shape (null: a plain arrowhead) at (x, y), `size` across, turned by `a` to the right. o.halo: dark rim that keeps what is behind it away;
  // o.body: fill; o.art: colour of the drawing in light and shade; o.line, o.w: outline
  draw(c, s, x, y, size, a, o) {
    c.save(); c.translate(x, y); if (a) c.rotate(a); c.lineJoin = 'round'; const w = o.w || 1;
    if (!s) { const k = size * 0.42; c.beginPath(); c.moveTo(0, -k); c.lineTo(k * 0.7, k * 0.8); c.lineTo(0, k * 0.4); c.lineTo(-k * 0.7, k * 0.8); c.closePath(); if (o.body) { c.fillStyle = o.body; c.fill(); } if (o.line) { c.strokeStyle = o.line; c.lineWidth = w; c.stroke(); } c.restore(); return; }
    const k = size / 2 / s.r, T = c.getTransform(), px = size * Math.hypot(T.a, T.b); c.scale(k, k);
    if (o.halo) { c.lineWidth = (w + 3) / k; c.strokeStyle = o.halo; c.stroke(s.path); } if (o.body) { c.fillStyle = o.body; c.fill(s.path); }
    if (o.art) c.drawImage(this.tinted(s, px, o.art), -s.r, -s.r, s.r * 2, s.r * 2);
    if (o.line) { c.lineWidth = w / k; c.strokeStyle = o.line; if (s.prop) { c.save(); c.globalAlpha *= 0.6; c.beginPath(); c.moveTo(-s.prop.r, s.prop.z); c.lineTo(s.prop.r, s.prop.z); c.stroke(); c.restore(); } c.stroke(s.path); }
    c.restore();
  },
  // The same for symbols that are drawn many times a second: kept as a small picture that is only copied from then on. One that is turned gets twice the pixels and stays sharp
  stamp(c, s, x, y, size, a, o) {
    if (!s) return this.draw(c, s, x, y, size, a, o); const T = c.getTransform(), k = Math.hypot(T.a, T.b) * (a ? 2 : 1), n = Math.ceil((size + (o.w || 1) + 4) * k / 2) * 2, key = [n, o.halo, o.body, o.art, o.line, o.w].join(), M = s.stamps; let m = M.get(key);
    if (!m) { if (M.size > 11) M.clear(); m = document.createElement('canvas'); m.width = m.height = n; const q = m.getContext('2d'); q.setTransform(k, 0, 0, k, n / 2, n / 2); this.draw(q, s, 0, 0, size, 0, o); M.set(key, m); }
    c.save(); if (a) { const w = n / k; c.translate(x, y); c.rotate(a); c.drawImage(m, -w / 2, -w / 2, w, w); } else { c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(m, Math.round(T.a * x + T.e - n / 2), Math.round(T.d * y + T.f - n / 2)); } c.restore();
  },
  // the drawing in light and shade in one colour, the smallest one that has at least `px` pixels
  tinted(s, px, col) {
    let i = 0; while (i < s.art.length - 1 && s.art[i + 1].width >= px) i++; const key = i + col; let cv = s.tint.get(key); if (cv) return cv; const m = s.art[i]; cv = document.createElement('canvas'); cv.width = cv.height = m.width;
    const c = cv.getContext('2d'); c.drawImage(m, 0, 0); c.globalCompositeOperation = 'source-in'; c.fillStyle = col; c.fillRect(0, 0, m.width, m.width); s.tint.set(key, cv); return cv;
  },
};
