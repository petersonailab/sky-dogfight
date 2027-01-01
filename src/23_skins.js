// ===================== drawn skins for the built-in models =====================
// Aircraft without a textured model file get their surface detail from a canvas: panel joints, rivets, hinge gaps,
// access doors, stencils, insignia, numbers, exhaust stains. The sheet is projected onto the model from above / below
// (one half each, mirrored) and from both sides; everything is placed from the model's own dimensions.
const EMBLEM = { f16: 'roc', f22: 'us', f15: 'us', f14: 'us', f4: 'us', p51: 'us', su27: 'ru', su30: 'ru', mig21: 'ru', typhoon: 'bw', spit: 'raf2', rafale: 'fr', m2000: 'roc', idf: 'roc', zero: 'jp', bf109: 'de' };
const Skins = {
  make(def, m) {
    const lite = typeof GFX !== 'undefined' && GFX.q === 1, N = lite ? 1024 : 2048, sh = m.shift, cv = document.createElement('canvas'); cv.width = cv.height = N; const c = cv.getContext('2d'); if (!c) return null;
    const d = m.data; let z0 = 1e9, z1 = -1e9, y0 = 1e9, y1 = -1e9, hs = 0; for (let i = 0; i < d.length; i += 9) { if (d[i + 6] === MAT.PROP) continue; z0 = Math.min(z0, d[i + 2]); z1 = Math.max(z1, d[i + 2]); y0 = Math.min(y0, d[i + 1]); y1 = Math.max(y1, d[i + 1]); hs = Math.max(hs, Math.abs(d[i])); }
    const L = z1 - z0, hy = y1 - y0, tot = 2 * hs + 2 * hy, a = hs / tot, b = hy / tot, rng = mulberry(def.id.charCodeAt(0) * 131 + def.id.charCodeAt(1)), prop = def.era === 'prop', P = def.paint;
    const kx = N / L, ka = a * N / hs, kb = b * N / hy, INK = prop ? 'rgba(20,18,12,' : 'rgba(18,22,26,', thin = P.lines === undefined ? 0.18 : P.lines;
    // light wear shows much more on dark paint, so there it is drawn fainter
    const lum = hexRGB(P.top).reduce((p, q) => p + q) / 3, lit = Math.min(1, 1.5 * lum / (1 - lum)), pale = al => `rgba(255,255,255,${al * lit})`;
    // sheets in metres, builder coordinates (z from the nose): 0 top, 1 bottom, 2 right side, 3 left side
    const sheet = i => { if (i < 2) c.setTransform(kx, 0, 0, ka, (-sh - z0) * kx, i * a * N); else c.setTransform(kx, 0, 0, kb, (-sh - z0) * kx, (2 * a + (i - 2) * b) * N - y0 * kb); };
    // how strongly the joints show (paint.lines, 1 = dark lines; the player does not want to see them, so they are hardly there); the gaps of flaps and rudders (above 0.6) are a little clearer
    const line = (pts, w, al) => { c.strokeStyle = INK + al * (al > 0.6 ? 0.05 + 0.95 * thin : thin) + ')'; c.lineWidth = w; c.beginPath(); pts.forEach((p, i) => (i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1]))); c.stroke(); };
    const rivets = (x0, y0_, x1, y1_) => { if (lite) return; const l = Math.hypot(x1 - x0, y1_ - y0_), n = Math.floor(l / 0.062); c.fillStyle = INK + 0.3 * thin + ')'; for (let i = 0; i <= n; i++) { const t = i / n; c.fillRect(x0 + (x1 - x0) * t - 0.0045, y0_ + (y1_ - y0_) * t - 0.0045, 0.009, 0.009); } };
    const door = (x, y, w, h, tone) => { c.beginPath(); if (c.roundRect) c.roundRect(x, y, w, h, Math.min(w, h) * 0.18); else c.rect(x, y, w, h); if (tone) { c.fillStyle = tone > 0 ? pale(tone) : `rgba(0,0,0,${-tone})`; c.fill(); } c.strokeStyle = INK + 0.5 * thin + ')'; c.lineWidth = 0.011; c.stroke(); };
    // fuselage outline at a station, from the widest body part
    const bodyAt = z => { let w = 0, t = -9, bt = 9; for (const { st, x } of m.bodies) { if (z < st[0].z || z > st[st.length - 1].z) continue; let i = 0; while (i < st.length - 2 && st[i + 1].z < z) i++; const A = st[i], B = st[i + 1], u = clamp((z - A.z) / (B.z - A.z || 1), 0, 1), g = (k, df) => lerp(A[k] === undefined ? df(A) : A[k], B[k] === undefined ? df(B) : B[k], u), Y = g('y', () => 0), W2 = g('w', () => 0); void x; if (W2 > w) w = W2; t = Math.max(t, Y + g('h', () => 0)); bt = Math.min(bt, Y - g('hb', s => s.h)); } return { w, t, b: bt }; };
    const zs = m.bodies.map(q => q.st), zA = Math.min(...zs.map(s => s[0].z)), zB = Math.max(...zs.map(s => s[s.length - 1].z)), len = zB - zA;
    c.lineCap = 'butt'; c.lineJoin = 'round';
    // broad tone changes first: slightly different batches of paint per area
    for (let i = 0; i < 4; i++) { sheet(i); for (let k = 0; k < 46; k++) { const z = zA + rng() * len, w = 0.3 + rng() * 1.3, y = i < 2 ? rng() * hs : y0 + rng() * hy, h = 0.15 + rng() * 0.6; c.fillStyle = rng() < 0.5 ? pale(0.018) : 'rgba(0,0,0,0.025)'; c.fillRect(z, y, w, h); } }
    // wings and tails, seen from above and below
    for (const { secs, o } of m.wings) {
      const X = secs.map(s => Math.abs(s[0])), xi = X[0], xo = X[X.length - 1], big = xo - xi > 2.2, at = (x, q) => { let i = 0; while (i < secs.length - 2 && X[i + 1] < x) i++; const A = secs[i], B = secs[i + 1], u = clamp((x - X[i]) / (X[i + 1] - X[i] || 1), 0, 1), le = lerp(A[1], B[1], u), te = lerp(A[2], B[2], u); return le + (te - le) * q; };
      const root = Math.max(xi, bodyAt(at(xi, 0.5)).w * 0.97), span = (q, w, al, xa = root, xb = xo - 0.06) => { const p = []; for (let i = 0; i <= 14; i++) { const x = lerp(xa, xb, i / 14); p.push([at(x, q), x]); } line(p, w, al); }, rib = (x, qa, qb, w, al) => line([[at(x, qa), x], [at(x, qb), x]], w, al);
      for (const s of [0, 1]) {
        sheet(s); c.fillStyle = pale(0.05); c.beginPath(); for (let i = 0; i <= 14; i++) c.lineTo(at(lerp(xi, xo, i / 14), 0), lerp(xi, xo, i / 14)); for (let i = 14; i >= 0; i--) c.lineTo(at(lerp(xi, xo, i / 14), 0.055), lerp(xi, xo, i / 14)); c.fill(); // worn leading edge
        for (const q of big ? [0.13, 0.36, 0.55, 0.72] : [0.16, 0.6]) span(q, 0.012, 0.42);
        const n = Math.max(2, Math.round((xo - root) / (big ? 0.62 : 0.5))); for (let i = 1; i < n; i++) { const x = lerp(root, xo, i / n) + (rng() - 0.5) * 0.12; rib(x, 0.13, i % 2 ? 0.72 : 0.99, 0.011, 0.38); const xx = x + 0.035; rivets(at(xx, 0.14), xx, at(xx, 0.7), xx); }
        if (big) { // flap and aileron with their gaps, actuator doors
          const xm = lerp(root, xo, prop ? 0.52 : 0.58), xe = lerp(root, xo, 0.95), xf = lerp(root, xo, 0.04), hg = prop ? 0.77 : 0.76; if (prop && def.id === 'zero') { c.fillStyle = 'rgba(255,255,250,0.1)'; c.beginPath(); for (let i = 0; i <= 8; i++) { const x = lerp(xm, xe, i / 8); c.lineTo(at(x, hg), x); } for (let i = 8; i >= 0; i--) { const x = lerp(xm, xe, i / 8); c.lineTo(at(x, 1), x); } c.fill(); }
          span(hg, 0.03, 0.72, xf, xm - 0.03); span(hg, 0.03, 0.72, xm + 0.03, xe); for (const x of [xf, xm - 0.03, xm + 0.03, xe]) rib(x, hg, 1, 0.024, 0.7); for (let i = 0; i < 4; i++) { const x = lerp(xf, xe, (i + 0.5) / 4); if (s) { c.fillStyle = INK + '0.22)'; c.fillRect(at(x, hg) - 0.3, x - 0.045, 0.62, 0.09); } }
          for (let i = 0; i < (s ? 9 : 5); i++) { const x = lerp(root + 0.2, xo - 0.5, rng()), w = 0.18 + rng() * 0.24; door(at(x, 0.18 + rng() * 0.45), x, w, 0.12 + rng() * 0.16, (rng() - 0.5) * 0.05); }
          if (def.id === 'zero' && !s) { c.strokeStyle = 'rgba(160,36,28,0.75)'; c.lineWidth = 0.022; c.beginPath(); c.moveTo(at(root + 0.55, 0.2), root + 0.55); c.lineTo(at(root + 0.55, 0.72), root + 0.55); c.lineTo(at(xo - 0.9, 0.72), xo - 0.9); c.stroke(); }
          if (!prop && !s) { c.fillStyle = INK + '0.1)'; c.beginPath(); c.moveTo(at(root, 0.24), root); c.lineTo(at(root + 0.52, 0.3), root + 0.52); c.lineTo(at(root + 0.52, 0.72), root + 0.52); c.lineTo(at(root, 0.72), root); c.fill(); } // walkway
        }
        for (let i = 0; i < (big ? 90 : 24); i++) { const x = lerp(root, xo, rng()), z = at(x, 0.1 + rng() * 0.75), l = 0.15 + rng() * 0.75; c.strokeStyle = rng() < 0.7 ? `rgba(24,20,14,${0.015 + rng() * 0.03})` : pale(0.01 + rng() * 0.02); c.lineWidth = 0.03 + rng() * 0.07; c.beginPath(); c.moveTo(z, x); c.lineTo(z + l, x + (rng() - 0.5) * 0.03); c.stroke(); }
      }
    }
    // vertical tails on the side sheets
    for (const { secs, o } of m.fins) { const oy = o.y || 0, ch = Math.cos((o.cant || 0) * DEG), at = (h, q) => { let i = 0; while (i < secs.length - 2 && Math.abs(secs[i + 1][0]) < Math.abs(h)) i++; const A = secs[i], B = secs[i + 1], u = clamp((h - A[0]) / (B[0] - A[0] || 1), 0, 1); return lerp(lerp(A[1], B[1], u), lerp(A[2], B[2], u), q); }, H = secs[secs.length - 1][0], big = H > 1; for (const s of [2, 3]) { sheet(s); const curve = (q, w, al, h0 = 0, h1 = H * 0.98) => { const p = []; for (let i = 0; i <= 10; i++) { const h = lerp(h0, h1, i / 10); p.push([at(h, q), oy + h * ch]); } line(p, w, al); }; curve(0.12, 0.011, 0.4); if (big) { curve(0.42, 0.011, 0.4); curve(prop ? 0.55 : 0.72, 0.028, 0.72, H * 0.12, H * 0.86); for (const h of [0.12, 0.86]) line([[at(H * h, prop ? 0.55 : 0.72), oy + H * h * ch], [at(H * h, 1), oy + H * h * ch]], 0.022, 0.68); for (const h of [0.22, 0.42, 0.62, 0.8]) { line([[at(H * h, 0.03), oy + H * h * ch], [at(H * h, 0.7), oy + H * h * ch]], 0.011, 0.36); rivets(at(H * h, 0.05), oy + H * h * ch + 0.03, at(H * h, 0.68), oy + H * h * ch + 0.03); } } } }
    // fuselage: frames, stringers, doors, streaks (all of it faint, the dirt broad and soft: the player does not want to see lines on the aircraft)
    const fr = []; for (let z = zA + 0.55; z < zB - 0.2; z += 0.5 + rng() * 0.62) fr.push(z);
    for (const s of [0, 1, 2, 3]) {
      sheet(s); const side = s > 1; fr.forEach((z, i) => { const B = bodyAt(z); if (B.w < 0.05) return; if (side) { line([[z, B.b], [z, B.t]], 0.012, 0.42); rivets(z + 0.035, B.b, z + 0.035, B.t); } else { line([[z, 0], [z, B.w]], 0.012, 0.42); rivets(z + 0.035, 0, z + 0.035, B.w); }
        const zn = fr[i + 1]; if (!zn) return; const C = bodyAt(zn); for (const q of side ? [0.3, 0.56, 0.8] : [0.42]) if (rng() < 0.82) line(side ? [[z, lerp(B.b, B.t, q)], [zn, lerp(C.b, C.t, q)]] : [[z, B.w * q], [zn, C.w * q]], 0.011, 0.34);
        if (rng() < 0.62) { const w = (zn - z) * (0.35 + rng() * 0.4), h = side ? (B.t - B.b) * (0.12 + rng() * 0.16) : B.w * 0.3; door(z + (zn - z - w) * rng(), side ? lerp(B.b, B.t, 0.16 + rng() * 0.5) : B.w * (0.06 + rng() * 0.2), w, h, (rng() - 0.5) * 0.05); } });
      for (let i = 0; i < 150; i++) { const z = zA + rng() * len, B = bodyAt(z), y = side ? lerp(B.b, B.t, rng()) : rng() * B.w, l = 0.15 + rng() * 0.9; c.strokeStyle = rng() < 0.68 ? `rgba(24,20,14,${0.015 + rng() * 0.03})` : pale(0.01 + rng() * 0.02); c.lineWidth = 0.03 + rng() * 0.07; c.beginPath(); c.moveTo(z, y); c.lineTo(z + l, y + (rng() - 0.5) * 0.04); c.stroke(); }
      // soot: around the nozzles (jets) or behind the exhaust stubs (piston engines)
      if (!prop) { const zn = Math.min(...m.flames.map(f => f.p[2] + sh)) - 1.6, g = c.createLinearGradient(zn - 0.9, 0, zn + 1.6, 0); g.addColorStop(0, 'rgba(26,22,18,0)'); g.addColorStop(1, 'rgba(26,22,18,0.4)'); c.fillStyle = g; c.fillRect(zn - 0.9, side ? y0 : 0, 3.4, side ? Math.max(0.1, bodyAt(zn).t - y0) : 1.1); }
      else if (side || s === 1) { const z = 2.0, yy = side ? -0.12 : 0.42, g = c.createLinearGradient(z, 0, z + 3.4, 0); g.addColorStop(0, 'rgba(16,14,12,0.6)'); g.addColorStop(0.25, 'rgba(22,19,16,0.34)'); g.addColorStop(1, 'rgba(30,26,22,0)'); c.fillStyle = g; c.beginPath(); c.moveTo(z, yy - 0.05); c.lineTo(z + 3.4, yy - 0.3); c.lineTo(z + 3.4, yy + 0.14); c.lineTo(z, yy + 0.07); c.fill(); }
    }
    // lettering: letters stand upright and read correctly from outside on both sides
    const write = (s, z, y, h, col, i, o = {}) => { sheet(i); c.save(); c.translate(z, y); c.scale(i === 2 ? -1 : 1, -1); if (o.rot) c.rotate(o.rot); c.font = `${o.w || 700} 100px ${o.f || '"Saira Condensed", "Arial Narrow", sans-serif'}`; c.scale(h / 72, h / 72); c.fillStyle = col; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(s, 0, 0); c.restore(); };
    const both = (s, z, y, h, col, o) => { write(s, z, y, h, col, 2, o); write(s, z, y, h, col, 3, o); };
    if (!prop) { const ck = m.data && zA + len * 0.27, B = bodyAt(ck); for (const i of [2, 3]) { sheet(i); c.fillStyle = 'rgba(190,40,30,0.85)'; const zt = ck + 0.5, yt = lerp(B.b, B.t, 0.62); c.beginPath(); c.moveTo(zt - 0.09, yt - 0.07); c.lineTo(zt + 0.09, yt - 0.07); c.lineTo(zt, yt + 0.09); c.fill(); write('RESCUE', ck + 0.05, yt, 0.055, 'rgba(230,190,60,0.9)', i); write('NO STEP', ck + 1.9, lerp(B.b, B.t, 0.74), 0.045, INK + '0.6)', i); write('DANGER', zA + len * 0.4, lerp(B.b, B.t, 0.4), 0.05, 'rgba(190,40,30,0.75)', i); } }
    this.special(def, m, { c, sheet, write, both, bodyAt, zA, zB, len, INK, rng });
    // insignia where the paint table asks for them, otherwise at the usual places
    const em = EMBLEM[def.id] || 'us', W0 = m.wings[0], put = (i, z, y, r) => { sheet(i); c.save(); c.translate(z, y); if (i > 1) c.scale(i === 2 ? -1 : 1, -1); else c.rotate(-Math.PI / 2); this.emblem(c, em, r, P); c.restore(); };
    if (P.marks) for (const k of P.marks) { if (k.wing) { put(0, k.wing[1], k.wing[0], k.wing[2]); put(1, k.wing[1], k.wing[0], k.wing[2]); } if (k.side) { put(2, k.side[0], k.side[1], k.side[2]); put(3, k.side[0], k.side[1], k.side[2]); } }
    else if (W0) { const S = W0.secs, xo = S[S.length - 1][0], q = S.reduce((p, s) => (Math.abs(s[0] - xo * 0.66) < Math.abs(p[0] - xo * 0.66) ? s : p)), r = Math.min(0.5, (q[2] - q[1]) * 0.24); let i = 0; while (i < S.length - 2 && S[i + 1][0] < xo * 0.62) i++; const A = S[i], B = S[i + 1], u = clamp((xo * 0.62 - A[0]) / (B[0] - A[0]), 0, 1), z = lerp(lerp(A[1], B[1], u), lerp(A[2], B[2], u), 0.44); put(0, z, xo * 0.62, r); put(1, z, xo * 0.62, r); const zb = zA + len * 0.62, F = bodyAt(zb), yb = (F.b + F.t) / 2; put(2, zb, yb, 0.34); put(3, zb, yb, 0.34); }
    // to the graphics card
    const gl = R.gl, tex = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); if (R.ext.aniso) gl.texParameterf(gl.TEXTURE_2D, R.ext.aniso.TEXTURE_MAX_ANISOTROPY_EXT, R.maxAniso);
    m.paint.mk = null; return { tex, cv, mat: Mat.of(tex, N, N, true), m: new Float32Array([z0, 1 / L, 1 / hs, 1]), s: new Float32Array([y0, 1 / hy, a, b]) };
  },
  // markings that belong to one type
  special(def, m, T) {
    const { c, sheet, both, bodyAt, zA, len, INK } = T;
    // fins in one tone from root to tip (without this, upright faces come out halfway to the light belly)
    const fins = (col, ...p) => { for (const i of [2, 3]) { sheet(i); c.globalAlpha = 0.9; c.fillStyle = col; c.beginPath(); p.forEach(q => c.lineTo(q[0], q[1])); c.fill(); c.globalAlpha = 1; } };
    if (def.id === 'idf') {
      const B = bodyAt(2.55); both('1488', 2.55, lerp(B.b, B.t, 0.5), 0.27, 'rgba(34,40,46,0.86)'); both('中華民國空軍', 8.6, 0.06, 0.16, 'rgba(34,40,46,0.7)', { f: '"Noto Sans TC", sans-serif', w: 700 }); both('1488', 12.35, 0.98, 0.26, 'rgba(34,40,46,0.86)'); both('F-CK-1C', 12.0, 1.28, 0.1, 'rgba(34,40,46,0.6)');
      for (const i of [2, 3]) { sheet(i); c.fillStyle = 'rgba(196,214,150,0.75)'; c.fillRect(2.1, -0.02, 0.42, 0.07); c.fillRect(9.7, 0.1, 0.5, 0.075); c.save(); c.translate(11.75, 1.72); c.scale(1, -1); c.fillStyle = 'rgba(34,40,46,0.55)'; c.beginPath(); c.moveTo(-0.15, -0.18); c.lineTo(0.15, -0.18); c.lineTo(0.15, 0.03); c.quadraticCurveTo(0.13, 0.17, 0, 0.23); c.quadraticCurveTo(-0.13, 0.17, -0.15, 0.03); c.fill(); c.fillStyle = 'rgba(214,218,220,0.75)'; c.beginPath(); c.moveTo(-0.11, 0.05); c.lineTo(0.0, -0.13); c.lineTo(0.03, -0.03); c.lineTo(0.11, -0.05); c.lineTo(0.01, 0.15); c.lineTo(-0.02, 0.05); c.fill(); c.restore(); }
      sheet(0); c.fillStyle = 'rgba(196,214,150,0.7)'; c.fillRect(8.35, 3.86, 0.5, 0.07);
    } else if (def.id === 'zero') {
      both('AI-155', 8.42, 0.86, 0.24, 'rgba(160,36,28,0.95)', { w: 700 }); for (const i of [2, 3]) { sheet(i); c.fillStyle = 'rgba(30,28,22,0.75)'; c.fillRect(7.55, 0.02, 0.5, 0.012); c.fillRect(7.55, -0.05, 0.5, 0.012); c.fillRect(7.55, -0.12, 0.34, 0.012); }
    } else if (def.id === 'f14') { // the look of the detailed model: black fins with red stripes, skull and crossbones, black panel in front of the windscreen
      const B = bodyAt(3.05), D = 'rgba(24,25,28,0.95)', R1 = 'rgba(168,30,30,0.95)', W = 'rgba(236,236,230,0.95)', poly = (col, ...p) => { c.fillStyle = col; c.beginPath(); p.forEach(q => c.lineTo(q[0], q[1])); c.fill(); }; both('101', 3.05, lerp(B.b, B.t, 0.5), 0.4, INK + '0.9)'); both('NAVY', 13.6, -0.3, 0.42, INK + '0.85)');
      for (const i of [2, 3]) {
        sheet(i); poly(D, [1.85, bodyAt(1.85).t * 0.86], [4.9, bodyAt(4.9).t * 0.8], [7.6, bodyAt(7.6).t * 0.8], [7.6, 1.2], [1.85, 1.2]); c.save(); c.beginPath(); for (const p of [[13.6, 0.33], [16.25, 3.4], [17.78, 3.4], [17.63, 0.33]]) c.lineTo(p[0], p[1]); c.clip(); c.fillStyle = D; c.fillRect(13, 0.3, 5, 3.2);
        for (let k = 0; k < 3; k++) { const y = 0.42 + k * 0.42; poly(R1, [13.4, y + 0.3], [18, y - 0.75 + 0.75 * k * 0.1], [18, y - 0.52 + 0.75 * k * 0.1], [13.4, y + 0.52]); } c.restore();
        c.save(); c.translate(16.5, 2.05); c.strokeStyle = W; c.lineWidth = 0.075; c.lineCap = 'round'; for (const k of [1, -1]) { c.beginPath(); c.moveTo(-0.34 * k, -0.52); c.lineTo(0.34 * k, -0.2); c.stroke(); } c.fillStyle = W; c.beginPath(); c.ellipse(0, 0.12, 0.25, 0.27, 0, 0, TAU); c.fill(); c.fillRect(-0.14, -0.26, 0.28, 0.22); c.fillStyle = D; for (const k of [1, -1]) { c.beginPath(); c.arc(0.1 * k, 0.06, 0.068, 0, TAU); c.fill(); } c.restore();
      }
      sheet(0); poly(D, [1.85, 0], [1.85, 0.3], [4.9, 0.44], [7.6, 0.5], [7.6, 0]);
    } else if (def.id === 'f22') { const B = bodyAt(3.6); both('ED', 15.55, 1.75, 0.62, INK + '0.62)'); both('411 FLTS', 15.75, 1.3, 0.2, INK + '0.6)'); both('172', 3.6, lerp(B.b, B.t, 0.48), 0.2, INK + '0.62)');
    } else if (def.id === 'f15') { // chequered band below the coloured fin caps, tail code and serial of the test squadron
      both('OT', 16.95, 1.98, 0.56, INK + '0.88)'); both('004', 16.72, 1.12, 0.38, INK + '0.85)');
      for (const i of [2, 3]) { const s = i === 2 ? 1 : -1; T.write('AF', 16.72 + s * 0.66, 1.21, 0.15, INK + '0.85)', i); T.write('20', 16.72 + s * 0.66, 1.02, 0.15, INK + '0.85)', i); sheet(i); for (let k = 0; k < 24; k++) for (let j = 0; j < 3; j++) { c.fillStyle = (k + j) % 2 ? '#dadbd6' : '#17181a'; c.fillRect(16.86 + k * 0.062, 2.735 + j * 0.062, 0.063, 0.063); } }
    } else if (def.id === 'f4') { // tail code and serial of a wing in Thailand about 1970, the shark's mouth, red line at the turbines
      const W = 'rgba(220,219,211,0.95)', Y = -0.45, up = [[1.33, -0.262], [1.46, -0.165], [1.66, -0.09], [1.95, -0.052], [2.25, -0.07], [2.52, -0.12], [2.84, -0.212]], lo = [[2.66, -0.33], [2.44, -0.445], [2.2, -0.535], [1.95, -0.59], [1.66, -0.625], [1.345, -0.64]], K = '#16171a';
      both('JV', 17.02, 2.285, 0.6, W); both('301', 16.7, 1.585, 0.38, W);
      for (const i of [2, 3]) {
        const s = i === 2 ? 1 : -1; T.write('AF', 16.7 + s * 0.68, 1.685, 0.14, W, i); T.write('67', 16.7 + s * 0.68, 1.485, 0.14, W, i); sheet(i); c.lineJoin = 'round';
        c.beginPath(); up.concat(lo).forEach(p => c.lineTo(p[0], p[1] + Y)); c.closePath(); c.strokeStyle = K; c.lineWidth = 0.05; c.stroke(); c.fillStyle = '#7a1d1a'; c.fill();
        const row = (P, d, n) => { c.fillStyle = W; for (let q = 0; q < n; q++) { const at = u => { const t = u * (P.length - 1), j = Math.min(P.length - 2, t | 0), f = t - j; return [lerp(P[j][0], P[j + 1][0], f), lerp(P[j][1], P[j + 1][1], f) + Y]; }, a = at(q / n), b = at((q + 1) / n), m = at((q + 0.5) / n); c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(m[0], m[1] + d); c.lineTo(b[0], b[1]); c.fill(); } };
        row(up, -0.11, 12); row(lo, 0.1, 11); c.fillStyle = W; c.strokeStyle = K; c.lineWidth = 0.012; c.beginPath(); c.ellipse(1.8, 0.44 + Y, 0.155, 0.065, 0, 0, TAU); c.fill(); c.stroke(); c.fillStyle = '#a3231d'; c.beginPath(); c.arc(1.8, 0.44 + Y, 0.052, 0, TAU); c.fill(); c.fillStyle = K; c.beginPath(); c.arc(1.8, 0.44 + Y, 0.03, 0, TAU); c.fill();
        c.fillStyle = 'rgba(160,42,34,0.9)'; c.fillRect(11.72, 0.4, 0.035, 0.95);
      }
    } else if (def.id === 'rafale') { // code of the squadron and formation lights
      both('30-VE', 4.3, -0.5, 0.29, INK + '0.8)', { w: 600 }); both('152', 13.92, 0.91, 0.13, INK + '0.8)'); for (const i of [2, 3]) { sheet(i); c.fillStyle = 'rgba(222,186,62,0.95)'; c.fillRect(2.77, -0.11, 0.41, 0.07); c.fillStyle = 'rgba(216,152,47,0.95)'; c.fillRect(12.75, -0.02, 0.33, 0.076); }
    } else if (def.id === 'su27') { // red number with a light rim on nose and fins, bare metal behind the gun, light leading edge of the fins, flag, lights
      const R2 = '#a8242c', L2 = '#d6d7d2', num = (z, y, h) => { both('02', z, y, h * 1.14, L2); both('02', z, y, h, R2); }; fins('#40464c', [14.6, 0.28], [14.77, 0.63], [17.14, 3.33], [18.38, 3.33], [18.18, 0.63], [18.14, 0.28]); num(4.25, 0.49, 0.5); num(17.0, 1.38, 0.42); both('ВВС РОССИИ', 16.4, 0.67, 0.15, 'rgba(180,183,182,0.8)', { f: 'Arial, sans-serif' });
      for (const i of [2, 3]) {
        sheet(i); const poly = (col, ...p) => { c.fillStyle = col; c.beginPath(); p.forEach(q => c.lineTo(q[0], q[1])); c.fill(); }; poly('#a99c88', [5.0, 0.2], [7.0, 0.16], [7.0, 0.62], [5.0, 0.32]); poly('#98978a', [15.03, 0.72], [15.6, 0.72], [16.95, 2.28], [16.7, 2.35], [16.38, 2.28]);
        [['#d6d7d2', 2.43], ['#2f4f9a', 2.31], [R2, 2.19]].forEach(q => { c.fillStyle = q[0]; c.fillRect(17.86, q[1], 0.42, 0.12); }); c.fillStyle = '#d08a3c'; c.fillRect(5.26, 0.71, 0.3, 0.035); c.fillRect(21.1, -0.09, 0.32, 0.035);
      }
      sheet(0); c.fillStyle = '#a3957f'; c.fillRect(15.95, 0.62, 2.8, 1.1); c.fillStyle = '#b6b8ae'; c.beginPath(); c.ellipse(13.0, 0, 0.36, 0.2, 0, 0, TAU); c.fill();
    } else if (def.id === 'f16') { // number of the detailed model, light fin with the player's colour on top, white lines on the tailplanes
      fins('#9fa5a9', [8.9, 0.74], [9.8, 0.92], [10.9, 1.25], [12.8, 3.1], [14.3, 3.1], [13.55, 1.3], [14.2, 1.3], [14.2, 0.8]); both('6728', 12.2, 1.52, 0.31, '#4b545e'); sheet(0); c.strokeStyle = '#dfe3e5'; c.lineWidth = 0.05; for (const k of [0.02, 0.4]) { c.beginPath(); c.moveTo(11.72 + k, 1.12); c.lineTo(13.2 + k * 0.3, 2.88); c.stroke(); }
    } else if (def.id === 'm2000') { // camouflage of the detailed model in soft curves (the sheet from above serves both wings), number, name, arrow and warning at the cockpit, strips of light
      const area = (i, ...p) => { sheet(i); c.fillStyle = '#8b8f98'; c.beginPath(); const m = k => { const a = p[(k + p.length) % p.length], b = p[(k + 1) % p.length]; return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; }, s0 = m(-1); c.moveTo(s0[0], s0[1]); p.forEach((q, k) => { const e = m(k); c.quadraticCurveTo(q[0], q[1], e[0], e[1]); }); c.fill(); };
      area(0, [2.4, -0.3], [6.03, -0.3], [6.03, 0.2], [6.42, 0.6], [6.95, 1.05], [7.38, 1.4], [7.2, 1.78], [6.2, 2.1], [5.2, 1.5], [4.5, 1.0], [2.4, 0.8]); area(0, [7.24, -0.4], [7.24, 0.2], [7.4, 0.4], [8.3, 0.5], [9.4, 0.72], [10.05, 0.66], [10.28, 0.1], [10.3, -0.4]);
      area(0, [7.6, 3.3], [8.2, 2.42], [9.1, 2.38], [10.1, 2.62], [10.72, 2], [10.78, 1.1], [11.2, 0.72], [11.9, 0.66], [12.12, 0.1], [12.1, -0.4], [13.7, -0.4], [13.4, 0.3], [12.8, 0.8], [12.6, 1.9], [11.3, 2.3], [10.9, 3], [9.95, 3.4], [9.4, 4.3]);
      for (const i of [2, 3]) { area(i, [2.3, 0.7], [2.45, -0.1], [2.75, -0.68], [3.6, -0.86], [5.6, -0.86], [6.6, -0.2], [6.05, 0.4], [6, 0.8], [4, 1]); area(i, [10.6, -0.7], [10.8, 0.1], [11.3, 0.42], [11.9, 0.45], [12.5, 0.05], [12.5, -0.7]); area(i, [11.9, 0.3], [11.95, 1.1], [12.1, 1.62], [12.5, 1.95], [11.9, 2.25], [11.6, 2.7], [12.9, 2.68], [13.9, 2.2], [14, 0.3]); }
      both('2040', 12.295, 1.325, 0.285, INK + '0.92)'); both('E140', 12.29, 1.012, 0.162, INK + '0.88)'); both('Mirage 2000-5', 3.55, -0.42, 0.17, INK + '0.8)', { f: '"Snell Roundhand", "Brush Script MT", cursive', w: 600 });
      for (const i of [2, 3]) { sheet(i); const poly = (col, ...p) => { c.fillStyle = col; c.beginPath(); p.forEach(q => c.lineTo(q[0], q[1])); c.fill(); }; poly('#d9a51c', [4.9, 0.335], [5.07, 0.43], [5.07, 0.39], [5.6, 0.3], [5.6, 0.2], [5.07, 0.27], [5.07, 0.23]); poly('#e4e5e4', [3.86, 0.07], [4.14, 0.07], [4, -0.18]); poly('#a8242c', [3.89, 0.055], [4.11, 0.055], [4, -0.145]); c.fillStyle = 'rgba(116,120,111,0.9)'; c.fillRect(2.7, -0.7, 0.36, 0.07); T.write('RESCUE', 5.33, 0.295, 0.055, INK + '0.9)', i); }
    } else if (def.id === 'su30') { // outlined number, black round the canopy, bare steel at the gun, flag of the navy, light strips along the fins, bare metal over the engines
      const L2 = '#d3d5da', S2 = '#cbc9c2', fin = { f: 'Arial, sans-serif' }; fins('#363c4b', [14.32, 0.28], [14.6, 0.61], [17.0, 3.53], [18.31, 3.53], [18.2, 0.61], [18.12, 0.28]); both('38', 4.3, 0.465, 0.6, L2, { w: 800 }); both('38', 4.3, 0.465, 0.51, '#1e2641', { w: 700 }); both('МА ВМФ РОССИИ', 16.36, 1.12, 0.15, '#aeb5c4', fin);
      for (const i of [2, 3]) {
        sheet(i); const poly = (col, ...p) => { c.fillStyle = col; c.beginPath(); p.forEach(q => c.lineTo(q[0], q[1])); c.fill(); }; poly('#1c1d21', [2.72, 0.6], [3.78, 0.82], [5.1, 1.03], [6.39, 1.3], [7.44, 1.5], [7.44, 2.1], [2.72, 2.1]); poly(S2, [14.0, 0.06], [15.39, 0.06], [15.29, 0.49], [15.45, 1.02], [16.14, 1.96], [15.8, 2.27], [14.0, 0.7]);
        if (i === 2) poly('#a99f92', [4.78, 0.2], [4.74, 0.35], [5.52, 0.63], [5.61, 0.95], [6.36, 1.1], [7.17, 1.06], [7.08, 0.62], [7.55, 0.65], [7.6, 0.2]); poly(S2, [7.25, 1.26], [7.56, 1.19], [7.8, 1.1], [7.81, 0.88], [7.56, 0.91], [7.34, 0.95]); c.strokeStyle = '#141d33'; c.lineWidth = 0.05; c.beginPath(); for (const p of [[7.25, 1.26], [7.59, 1.05], [7.81, 0.88]]) c.lineTo(p[0], p[1]); c.moveTo(7.34, 0.96); c.lineTo(7.59, 1.05); c.lineTo(7.8, 1.1); c.stroke();
      }
      sheet(0); c.fillStyle = '#6b5a50'; c.fillRect(15.95, 0.62, 2.8, 1.12); c.fillStyle = '#98929a'; for (const [z0, z1, x0, x1] of [[16.05, 16.22, 1.1, 1.33], [16.46, 16.62, 1.04, 1.25], [17.28, 17.47, 0.91, 1.16], [17.64, 17.94, 0.925, 1.17]]) c.fillRect(z0, x0, z1 - z0, x1 - x0); c.fillStyle = S2; c.beginPath(); c.ellipse(12.94, 0, 0.33, 0.25, 0, 0, TAU); c.fill(); c.fillStyle = '#1c1d21'; c.fillRect(2.9, 0, 4.5, 0.42);
    } else if (def.id === 'typhoon') { // number with the cross between its two halves, pale leading edge of the fin, flag and badge, red spot at the intake, strips of light
      const fin = { f: '"DIN Alternate", "Bahnschrift", Arial, sans-serif', w: 600 };
      for (const i of [2, 3]) {
        const s = i === 3 ? 1 : -1, poly = (col, ...p) => { c.fillStyle = col; c.beginPath(); p.forEach(q => c.lineTo(q[0], q[1])); c.fill(); }; for (const [k, h] of [['#dfe1de', 0.33], ['#1a1c1f', 0.29]]) { T.write('30', 6.64 - s * 0.53, 0.298, h, k, i, fin); T.write('69', 6.64 + s * 0.53, 0.298, h, k, i, fin); }
        sheet(i); poly('#aeb0a6', [11.0, 1.0], [14.72, 3.4], [14.9, 3.4], [11.22, 1.0]); ['#1b1b1e', '#bb2420', '#e2ad27'].forEach((k, n) => { c.fillStyle = k; c.fillRect(14.37, 2.63 - n * 0.06, 0.27, 0.06); });
        c.fillStyle = '#dcb93c'; c.beginPath(); c.ellipse(13.79, 1.89, 0.17, 0.205, 0, 0, TAU); c.fill(); c.fillStyle = '#2c74ad'; c.beginPath(); c.ellipse(13.79, 1.89, 0.145, 0.175, 0, 0, TAU); c.fill(); poly('#eceeec', [13.79 - s * 0.085, 2.01], [13.79 + s * 0.11, 1.82], [13.79, 1.75]);
        c.fillStyle = '#c8402f'; c.beginPath(); c.arc(5.93, -0.52, 0.085, 0, TAU); c.fill(); c.fillStyle = '#cfd2bd'; c.fillRect(4.45, 0.515, 0.96, 0.05); c.fillStyle = '#141517'; c.fillRect(5.92, 0.0, 0.42, 0.1);
      }
    } else if (def.era === 'jet') { const n = { mig21: '40' }[def.id] || '01', B = bodyAt(zA + len * 0.2); both(n, zA + len * 0.2, lerp(B.b, B.t, 0.48), 0.24, def.flame === 'ru' ? 'rgba(190,40,34,0.88)' : INK + '0.72)'); }
  },
  emblem(c, k, r, P) {
    const star = (R2, col) => { c.fillStyle = col; c.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? R2 * 0.382 : R2; c.lineTo(Math.cos(a) * q, Math.sin(a) * q); } c.closePath(); c.fill(); }, disc = (R2, col) => { c.fillStyle = col; c.beginPath(); c.arc(0, 0, R2, 0, TAU); c.fill(); };
    if (k === 'jp') { disc(r, P.markCol || '#b8241b'); return; }
    if (k === 'roc') { disc(r * 1.075, P.markCol2 || '#f2f2ee'); disc(r, P.markCol || '#22388c'); c.fillStyle = P.markCol2 || '#f2f2ee'; for (let i = 0; i < 12; i++) { c.save(); c.rotate(i * Math.PI / 6); c.beginPath(); c.moveTo(-r * 0.12, -r * 0.42); c.lineTo(0, -r * 0.8); c.lineTo(r * 0.12, -r * 0.42); c.fill(); c.restore(); } disc(r * 0.4, P.markCol || '#22388c'); disc(r * 0.355, P.markCol2 || '#f2f2ee'); return; }
    if (k === 'ru') { star(r * 1.18, '#f4f2ec'); star(r, '#b5201c'); return; }
    if (k === 'raf' || k === 'raf2') { disc(r, '#1d2f63'); if (k === 'raf2') disc(r * 0.6, '#e8e6df'); disc(r * 0.4, '#a5241f'); return; }
    if (k === 'fr') { disc(r, '#a5241f'); disc(r * 0.68, '#eceae4'); disc(r * 0.34, '#1f3a7a'); return; }
    if (k === 'bw') { // cross of the German forces today: arms that widen outwards, pale edges
      for (const [col, a, b] of [['#dfe1de', 0.19, 0.41], ['#1a1c1f', 0.115, 0.32]]) { c.fillStyle = col; for (let i = 0; i < 4; i++) { c.save(); c.rotate(i * Math.PI / 2); c.beginPath(); c.moveTo(0, -r * a); c.lineTo(r * a, -r * a); c.quadraticCurveTo(r * 0.6, -r * (a + 0.02), r, -r * b); c.lineTo(r, r * b); c.quadraticCurveTo(r * 0.6, r * (a + 0.02), r * a, r * a); c.lineTo(0, r * a); c.fill(); c.restore(); } } return; }
    if (k === 'de') { c.fillStyle = '#e9e7e0'; c.fillRect(-r, -r * 0.38, r * 2, r * 0.76); c.fillRect(-r * 0.38, -r, r * 0.76, r * 2); c.fillStyle = '#17181a'; c.fillRect(-r, -r * 0.2, r * 2, r * 0.4); c.fillRect(-r * 0.2, -r, r * 0.4, r * 2); return; }
    const low = P.pattern !== 3 && !P.vivid, col = low ? 'rgba(52,58,64,0.62)' : '#1c2c55'; c.fillStyle = col; c.fillRect(-r * 2, -r * 0.28, r * 4, r * 0.56); disc(r, col); star(r * 0.96, low ? 'rgba(176,182,188,0.9)' : '#eeece6'); if (!low) { c.fillStyle = '#eeece6'; c.fillRect(-r * 1.92, -r * 0.2, r * 0.9, r * 0.4); c.fillRect(r * 1.02, -r * 0.2, r * 0.9, r * 0.4); }
  },
};
