// ===================== environment generator (CPU) =====================
// Everything that describes the sky is computed here once per scene: atmospheric scattering, the 3-D cloud volume with
// its lighting, noise and the wave field. The function is self-contained (no globals), so the same source also runs in a
// Web Worker (see Env.run); results are plain typed arrays and identical on every machine, so all players share one sky.
function envGen() {
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v), lerp = (a, b, t) => a + (b - a) * t;
  const mulberry = seed => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };

  // ---------- atmosphere ----------
  // Rayleigh + Mie + ozone, multiple scattering after Hillaire 2020. Lengths in km, sun irradiance outside the atmosphere = 1.
  // Result: lut = per altitude row an (azimuth from the sun) x (elevation from the horizon) map; rgb = Rayleigh and multiple
  // scattering, a = single Mie scattering without its phase function (the shader adds the sharp glow around the sun).
  const Rg = 6360, Rt = 6460, bR = [5.802e-3, 13.558e-3, 33.1e-3], bO = [0.65e-3, 1.881e-3, 0.085e-3], HR = 8;
  function atmosphere(o) {
    const haze = o.haze, HM = o.hazeH || 1.3, bM = 3.996e-3 * haze, bMe = 4.44e-3 * haze, el = o.sunEl * Math.PI / 180;
    const gnd = o.ground || [0.03, 0.05, 0.07];
    const NH = 40, NM = 160, trans = new Float32Array(NH * NM * 3);
    const hOf = i => { const f = i / (NH - 1); return f * f * (Rt - Rg); };
    const muOf = j => { const f = j / (NM - 1) * 2 - 1; return Math.sign(f) * f * f * 1.0; };
    const dens = h => { const oz = Math.max(0, 1 - Math.abs(h - 25) / 15); return [Math.exp(-h / HR), Math.exp(-h / HM), oz]; };
    for (let i = 0; i < NH; i++) {
      const h = hOf(i), r = Rg + h;
      for (let j = 0; j < NM; j++) {
        const mu = muOf(j), k = (i * NM + j) * 3;
        const dg = r * r * (mu * mu - 1) + Rg * Rg;
        if (mu < 0 && dg > 0) { trans[k] = trans[k + 1] = trans[k + 2] = 0; continue; }
        const D = -r * mu + Math.sqrt(Math.max(0, r * r * (mu * mu - 1) + Rt * Rt)), N = 40;
        let oR = 0, oM = 0, oO = 0;
        for (let n = 0; n < N; n++) { // denser samples near the start
          const a = n / N, b = (n + 1) / N, t = (a * a + b * b) * 0.5 * D, dt = (b * b - a * a) * D;
          const hh = Math.sqrt(r * r + t * t + 2 * r * mu * t) - Rg, d = dens(Math.max(0, hh));
          oR += d[0] * dt; oM += d[1] * dt; oO += d[2] * dt;
        }
        for (let c = 0; c < 3; c++) trans[k + c] = Math.exp(-(bR[c] * oR + bMe * oM + bO[c] * oO));
      }
    }
    const T3 = [0, 0, 0];
    const tsun = (h, mu, out) => {
      const fi = Math.sqrt(clamp(h / (Rt - Rg), 0, 1)) * (NH - 1), fj = (Math.sign(mu) * Math.sqrt(Math.abs(clamp(mu, -1, 1))) + 1) * 0.5 * (NM - 1);
      const i = Math.min(NH - 2, Math.floor(fi)), j = Math.min(NM - 2, Math.floor(fj)), u = fi - i, v = fj - j;
      const a = (i * NM + j) * 3, b = a + NM * 3;
      for (let c = 0; c < 3; c++) out[c] = (trans[a + c] * (1 - v) + trans[a + 3 + c] * v) * (1 - u) + (trans[b + c] * (1 - v) + trans[b + 3 + c] * v) * u;
      return out;
    };
    // multiple scattering table over altitude and sun height
    const MSH = 12, MSS = 24, ms = new Float32Array(MSH * MSS * 3), dirs = [];
    for (let a = 0; a < 8; a++) for (let b = 0; b < 8; b++) { const ct = 1 - 2 * (a + 0.5) / 8, ph = (b + 0.5) / 8 * Math.PI * 2, st = Math.sqrt(1 - ct * ct); dirs.push([st * Math.cos(ph), ct, st * Math.sin(ph)]); }
    for (let i = 0; i < MSH; i++) for (let j = 0; j < MSS; j++) {
      const h = Math.pow(i / (MSH - 1), 2) * 60 + 0.01, mus = j / (MSS - 1) * 1.3 - 0.3, r = Rg + h, sx = Math.sqrt(Math.max(0, 1 - mus * mus));
      const L2 = [0, 0, 0], F = [0, 0, 0];
      for (const d of dirs) {
        const mu = d[1], dg = r * r * (mu * mu - 1) + Rg * Rg, hit = mu < 0 && dg > 0;
        const D = hit ? -r * mu - Math.sqrt(dg) : -r * mu + Math.sqrt(Math.max(0, r * r * (mu * mu - 1) + Rt * Rt)), N = 16, dt = D / N;
        const T = [1, 1, 1];
        for (let n = 0; n < N; n++) {
          const t = (n + 0.5) * dt, rr = Math.sqrt(r * r + t * t + 2 * r * mu * t), hh = Math.max(0, rr - Rg), de = dens(hh);
          const mu2 = (r * mus + t * (mu * mus + d[0] * sx)) / rr; tsun(hh, mu2, T3);
          for (let c = 0; c < 3; c++) {
            const sc = bR[c] * de[0] + bM * de[1], ex = bR[c] * de[0] + bMe * de[1] + bO[c] * de[2], st = Math.exp(-ex * dt), k = (1 - st) / Math.max(ex, 1e-9);
            L2[c] += T[c] * T3[c] * sc * k * 0.0795775 / dirs.length; F[c] += T[c] * sc * k / dirs.length; T[c] *= st;
          }
        }
        if (hit) { const ng = [d[0] * D, r + mu * D, d[2] * D], mg = Math.max(0, (ng[0] * sx + ng[1] * mus) / Rg); tsun(0, mg, T3); for (let c = 0; c < 3; c++) L2[c] += T[c] * T3[c] * mg * gnd[c] / Math.PI / dirs.length; }
      }
      const k = (i * MSS + j) * 3; for (let c = 0; c < 3; c++) ms[k + c] = L2[c] / (1 - F[c]);
    }
    const M3 = [0, 0, 0];
    const mscat = (h, mus, out) => {
      const fi = Math.sqrt(clamp(h / 60, 0, 1)) * (MSH - 1), fj = clamp((mus + 0.3) / 1.3, 0, 1) * (MSS - 1), i = Math.min(MSH - 2, Math.floor(fi)), j = Math.min(MSS - 2, Math.floor(fj)), u = fi - i, v = fj - j;
      const a = (i * MSS + j) * 3, b = a + MSS * 3;
      for (let c = 0; c < 3; c++) out[c] = (ms[a + c] * (1 - v) + ms[a + 3 + c] * v) * (1 - u) + (ms[b + c] * (1 - v) + ms[b + 3 + c] * v) * u;
      return out;
    };
    // sky views from three altitudes
    const W = 64, H = 128, alts = o.alts || [0.15, 2.5, 8], lut = new Float32Array(W * H * alts.length * 4), sy = Math.sin(el), sx = Math.cos(el);
    const mieAcc = [0, 0, 0];
    for (let q = 0; q < alts.length; q++) {
      const r = Rg + alts[q], dip = Math.acos(Rg / r);
      for (let y = 0; y < H; y++) {
        const v = y / (H - 1) * 2 - 1, e = v >= 0 ? v * v * (Math.PI / 2 + dip) - dip : -v * v * (Math.PI / 2 - dip) - dip, mu = Math.sin(e), ce = Math.cos(e);
        const dg = r * r * (mu * mu - 1) + Rg * Rg, hit = v < 0 && dg > 0;
        const D = hit ? -r * mu - Math.sqrt(dg) : -r * mu + Math.sqrt(Math.max(0, r * r * (mu * mu - 1) + Rt * Rt)), N = 32;
        for (let x = 0; x < W; x++) {
          const sa = x / (W - 1), ca = 1 - 2 * sa * sa, cosT = mu * sy + ce * ca * sx, pr = 0.0596831 * (1 + cosT * cosT);
          let L0 = 0, L1 = 0, L2 = 0, m0 = 0, m1 = 0, m2 = 0, t0 = 1, t1 = 1, t2 = 1;
          for (let n = 0; n < N; n++) {
            const a = n / N, b = (n + 1) / N, t = (a * a + b * b) * 0.5 * D, dt = (b * b - a * a) * D;
            const rr = Math.sqrt(r * r + t * t + 2 * r * mu * t), hh = Math.max(0, rr - Rg), dr = Math.exp(-hh / HR), dm = Math.exp(-hh / HM), oz = Math.max(0, 1 - Math.abs(hh - 25) / 15);
            const mu2 = (r * sy + t * cosT) / rr; tsun(hh, mu2, T3); mscat(hh, mu2, M3);
            const e0 = bR[0] * dr + bMe * dm + bO[0] * oz, e1 = bR[1] * dr + bMe * dm + bO[1] * oz, e2 = bR[2] * dr + bMe * dm + bO[2] * oz;
            const s0 = Math.exp(-e0 * dt), s1 = Math.exp(-e1 * dt), s2 = Math.exp(-e2 * dt), k0 = t0 * (1 - s0) / Math.max(e0, 1e-9), k1 = t1 * (1 - s1) / Math.max(e1, 1e-9), k2 = t2 * (1 - s2) / Math.max(e2, 1e-9);
            const mm = bM * dm;
            L0 += k0 * (bR[0] * dr * pr * T3[0] + (bR[0] * dr + mm) * M3[0]); L1 += k1 * (bR[1] * dr * pr * T3[1] + (bR[1] * dr + mm) * M3[1]); L2 += k2 * (bR[2] * dr * pr * T3[2] + (bR[2] * dr + mm) * M3[2]);
            m0 += k0 * mm * T3[0]; m1 += k1 * mm * T3[1]; m2 += k2 * mm * T3[2];
            t0 *= s0; t1 *= s1; t2 *= s2;
          }
          const k = ((q * H + y) * W + x) * 4; lut[k] = L0; lut[k + 1] = L1; lut[k + 2] = L2; lut[k + 3] = m1;
          if (q === 1 && x < W / 3 && v > -0.1 && v < 0.6) { mieAcc[0] += m0; mieAcc[1] += m1; mieAcc[2] += m2; }
        }
      }
    }
    // direct sun at a few altitudes, colour of the Mie glow, ambient light (radiance averaged over each side of the sky)
    const sun = [0, 1, 2, 3, 4.5, 6, 8].map(h => tsun(h, sy + 0.0045, [0, 0, 0]).slice());
    const mie = mieAcc.map(v => v / Math.max(mieAcc[1], 1e-9));
    const avg = (q, f) => { const s = [0, 0, 0]; let w = 0; for (let y = 0; y < H; y++) { const v = y / (H - 1) * 2 - 1, dip = Math.acos(Rg / (Rg + alts[q])), e = v >= 0 ? v * v * (Math.PI / 2 + dip) - dip : -v * v * (Math.PI / 2 - dip) - dip;
      const g = f(e) * Math.cos(e) * Math.abs(v); if (g <= 0) continue; for (let x = 0; x < W; x++) { const k = ((q * H + y) * W + x) * 4; for (let c = 0; c < 3; c++) s[c] += (lut[k + c] + lut[k + 3] * mie[c] * 0.0796) * g; w += g; } } return s.map(x => x / w); };
    return { W, H, alts, lut, sun, mie, ambUp: avg(1, e => Math.max(0, Math.sin(e))), ambSide: avg(1, e => Math.max(0, 0.35 - Math.abs(e))), ambDn: avg(1, e => Math.max(0, -Math.sin(e))) };
  }

  // ---------- clouds ----------
  // Cumulus fields as a tileable volume (N x NY x N voxels, 32.8 km wide): each cloud is a pile of spheres on a common flat
  // base, stored as a signed distance; light is swept through once because sun and clouds do not move during a round.
  // r = distance (fine steps within 128 m of the surface, coarse out to 1 km), g = exp(-tau_sun / 6), b = exp(-tau_up / 6),
  // a = safe skipping distance / 16 m
  function clouds(o) {
    const N = o.N || 256, NY = o.NY || 64, S = 32768, vx = S / N, y0 = o.y0 || 700, vy = (o.top || 3584) / NY, rng = mulberry(o.seed || 1);
    const F = new Float32Array(N * N * NY).fill(1000), base = o.base || 1050, blobs = [];
    const R = (a, b) => a + (b - a) * rng();
    const add = (x, y, z, r, sq) => { blobs.push([x, y, z, r, sq || 1]); };
    const bump = (x, y, z, r, n, lvl) => { // smaller spheres sprouting from the upper side: the cauliflower look
      for (let i = 0; i < n; i++) { const a = R(0, 6.283), e = Math.asin(R(-0.15, 1)), ce = Math.cos(e), k = R(0.42, 0.62) * r, d = r * R(0.72, 0.95);
        const X = x + Math.cos(a) * ce * d, Y = y + Math.sin(e) * d, Z = z + Math.sin(a) * ce * d; add(X, Y, Z, k); if (lvl > 0) bump(X, Y, Z, k, 3, lvl - 1); }
    };
    const cloud = (cx, cz, w, h) => {
      const el = R(0.55, 1), an = R(0, 3.14), ca = Math.cos(an), sa = Math.sin(an), nb = Math.round(5 + w / 260);
      for (let i = 0; i < nb; i++) { const a = R(0, 6.283), q = Math.sqrt(rng()) * w * 0.42, X = Math.cos(a) * q, Z = Math.sin(a) * q * el, r = w * R(0.13, 0.22); add(cx + X * ca - Z * sa, base + r * R(0.35, 0.6), cz + X * sa + Z * ca, r, 0.8); }
      const nt = Math.max(1, Math.round(w / 1000 + rng() * 0.8));
      for (let t = 0; t < nt; t++) {
        const q = nt > 1 ? w * R(0.05, 0.3) : w * 0.05, a = R(0, 6.283), th = h * (t ? R(0.45, 0.85) : 1); let X = cx + Math.cos(a) * q, Z = cz + Math.sin(a) * q, y = base + w * 0.1, r = w * R(0.2, 0.27) * (t ? 0.8 : 1);
        const lx = R(-0.12, 0.12), lz = R(-0.12, 0.12);
        while (y + r < base + th && r > 70) { add(X, y, Z, r); bump(X, y, Z, r, w > 1500 ? 5 : 3, w > 1900 ? 1 : 0); const st = r * R(0.55, 0.8); y += st; X += st * lx + R(-0.18, 0.18) * r; Z += st * lz + R(-0.18, 0.18) * r; r *= R(0.84, 0.97); }
        add(X, Math.min(y, base + th - r * 0.6), Z, r); bump(X, Math.min(y, base + th - r * 0.6), Z, r, 4, 0);
      }
    };
    const spots = [], far = (x, z, d) => { for (const p of spots) { let dx = Math.abs(p[0] - x), dz = Math.abs(p[1] - z); dx = Math.min(dx, S - dx); dz = Math.min(dz, S - dz); if (Math.hypot(dx, dz) < d + p[2]) return false; } return true; };
    const place = (n, wa, wb, hk) => { for (let i = 0; i < n; i++) for (let k = 0; k < 30; k++) { const x = rng() * S, z = rng() * S, w = R(wa, wb); if (!far(x, z, w * 0.42)) continue; spots.push([x, z, w * 0.42]); cloud(x, z, w, Math.min(w * R(hk[0], hk[1]), (o.top || 3584) + y0 - base - 260)); break; } };
    const cv = o.cover === undefined ? 1 : o.cover;
    place(Math.round(9 * cv), 2400, 4000, [0.62, 0.95]); place(Math.round(30 * cv), 1200, 2200, [0.45, 0.85]); place(Math.round(70 * cv), 420, 1050, [0.35, 0.6]);
    // smooth union of the spheres
    for (const [bx, by, bz, r, sq] of blobs) {
      const m = r + 820, i0 = Math.floor((bx - m) / vx), i1 = Math.ceil((bx + m) / vx), k0 = Math.floor((bz - m) / vx), k1 = Math.ceil((bz + m) / vx);
      const j0 = Math.max(0, Math.floor((by - m - y0) / vy)), j1 = Math.min(NY - 1, Math.ceil((by + m - y0) / vy)), K = 0.3 * r + 14;
      for (let k = k0; k <= k1; k++) { const dz = (k + 0.5) * vx - bz, kk = ((k % N) + N) % N;
        for (let j = j0; j <= j1; j++) { const dy = (y0 + (j + 0.5) * vy - by) / sq, dq = dz * dz + dy * dy, row = (kk * NY + j) * N;
          for (let i = i0; i <= i1; i++) { const dx = (i + 0.5) * vx - bx, d = Math.sqrt(dx * dx + dq) - r, q = row + (((i % N) + N) % N), f = F[q];
            const h = Math.max(K - Math.abs(f - d), 0) / K; F[q] = Math.min(f, d) - h * h * K * 0.25; } } }
    }
    // flat, slightly uneven base
    for (let k = 0; k < N; k++) for (let j = 0; j < NY; j++) { const y = y0 + (j + 0.5) * vy, row = (k * NY + j) * N;
      for (let i = 0; i < N; i++) { const b = base + 26 * Math.sin(i * 0.246 + Math.sin(k * 0.1227) * 2) + 22 * Math.cos(k * 0.2945 + i * 0.0491), c = b - y, f = F[row + i], h = Math.max(60 - Math.abs(f - c), 0) / 60; F[row + i] = Math.max(f, c) + h * h * 15; } }
    // light: from the sun and straight down, slab by slab
    const sx = o.sun[0], sy = Math.max(o.sun[1], 0.035), sz = o.sun[2], sig = 0.013 / 6;
    let TA = new Float32Array(N * N).fill(1), TB = new Float32Array(N * N), UA = new Float32Array(N * N).fill(1), UB = new Float32Array(N * N);
    const out = new Uint8Array(N * N * NY * 4), dn = d => (d > 45 ? 0 : d < -70 ? 1 : (45 - d) / 115);
    const shx = sx / sy * vy / vx, shz = sz / sy * vy / vx, ds = vy / sy, ns = Math.max(1, Math.min(12, Math.ceil(Math.hypot(shx, shz) * 0.9))), at = (i, k) => (((k % N) + N) % N) * N + (((i % N) + N) % N);
    for (let j = NY - 1; j >= 0; j--) {
      for (let k = 0; k < N; k++) { const row = (k * NY + j) * N;
        for (let i = 0; i < N; i++) {
          // optical depth towards the slab above, sampled along the sun ray
          let tau = 0;
          for (let n = 0; n < ns; n++) { const f = (n + 0.5) / ns, x = Math.round(i + shx * f), z = Math.round(k + shz * f), jj = f > 0.5 && j < NY - 1 ? j + 1 : j; tau += dn(F[((((z % N) + N) % N) * NY + jj) * N + (((x % N) + N) % N)]); }
          const X = i + shx, Z = k + shz, xi = Math.floor(X), zi = Math.floor(Z), u = X - xi, w = Z - zi;
          const above = (TA[at(xi, zi)] * (1 - u) + TA[at(xi + 1, zi)] * u) * (1 - w) + (TA[at(xi, zi + 1)] * (1 - u) + TA[at(xi + 1, zi + 1)] * u) * w;
          const q = k * N + i, d = F[row + i];
          TB[q] = above * Math.exp(-tau / ns * ds * sig);
          const up = UA[q] * 0.6 + (UA[at(i - 1, k)] + UA[at(i + 1, k)] + UA[at(i, k - 1)] + UA[at(i, k + 1)]) * 0.1;
          UB[q] = up * Math.exp(-dn(d) * vy * sig);
          const e = (row + i) * 4; const ad = Math.abs(d), q8 = ad < 128 ? ad / 512 : 0.25 + Math.min(ad - 128, 872) / 3488; out[e] = Math.round((0.5 + (d < 0 ? -q8 : q8)) * 255); out[e + 1] = Math.round(TB[q] * 255); out[e + 2] = Math.round(UB[q] * 255);
        } }
      let t = TA; TA = TB; TB = t; t = UA; UA = UB; UB = t;
    }
    const shadow = new Uint8Array(N * N); for (let i = 0; i < N * N; i++) shadow[i] = Math.round(Math.pow(TA[i], 6 * 0.6) * 255);
    // empty-space distance on a coarse grid (chamfer transform), minus the cell size so it never overshoots
    const G = 4, C = N / G, CY = NY / G, cx = vx * G, cy = vy * G, D = new Float32Array(C * C * CY).fill(1e9);
    for (let k = 0; k < N; k++) for (let j = 0; j < NY; j++) for (let i = 0; i < N; i++) if (F[(k * NY + j) * N + i] < 150) D[(((k / G) | 0) * CY + ((j / G) | 0)) * C + ((i / G) | 0)] = 0;
    for (let pass = 0; pass < 4; pass++) for (let kk = 0; kk < C; kk++) for (let jj = 0; jj < CY; jj++) for (let ii = 0; ii < C; ii++) {
      const f = pass % 2, k = f ? C - 1 - kk : kk, j = f ? CY - 1 - jj : jj, i = f ? C - 1 - ii : ii, q = (k * CY + j) * C + i; let b = D[q]; if (!b) continue;
      for (let c = -1; c <= 1; c++) for (let e = -1; e <= 1; e++) { if (j + e < 0 || j + e >= CY) continue; for (let a = -1; a <= 1; a++) { if (!a && !c && !e) continue; const v = D[(((k + c + C) % C) * CY + j + e) * C + ((i + a + C) % C)] + Math.hypot(a * cx, e * cy, c * cx); if (v < b) b = v; } }
      D[q] = b;
    }
    const slack = Math.hypot(cx, cy, cx) * 1.02;
    for (let k = 0; k < N; k++) for (let j = 0; j < NY; j++) for (let i = 0; i < N; i++) out[((k * NY + j) * N + i) * 4 + 3] = clamp(Math.floor(Math.max(0, D[(((k / G) | 0) * CY + ((j / G) | 0)) * C + ((i / G) | 0)] - slack) / 16), 0, 255);
    // the spheres themselves with sun and sky light just outside their sunny side, for the billboard version
    const pb = []; for (const [x, y, z, r] of blobs) { if (r < 95) continue; const at2 = (a, b, c) => { const i = Math.floor((((a / vx) % N) + N) % N), k = Math.floor((((c / vx) % N) + N) % N), j = clamp(Math.floor((b - y0) / vy), 0, NY - 1); return ((k * NY + j) * N + i) * 4; };
      const e = at2(x + sx * r * 0.7, y + sy * r * 0.7, z + sz * r * 0.7), f = at2(x, y + r * 0.7, z); pb.push(x, y, z, r, Math.pow(out[e + 1] / 255, 3), Math.pow(out[f + 2] / 255, 2)); }
    return { N, NY, S, y0, vy, base, top: y0 + vy * NY, data: out, shadow, blobs: new Float32Array(pb) };
  }

  // tileable 3-D noise for the cloud surfaces: inverted Worley at three scales (round billows) and value noise (wisps)
  function noise3(o) {
    const N = o.N || 64, out = new Uint8Array(N * N * N * 4), rng = mulberry(77), cells = o.cells || [5, 10, 20];
    const mk = c => { const p = new Float32Array(c * c * c * 3); for (let i = 0; i < p.length; i++) p[i] = rng(); return p; };
    cells.forEach((c, ch) => {
      const P = mk(c), s = c / N;
      for (let z = 0; z < N; z++) { const fz = (z + 0.5) * s, cz = Math.floor(fz);
        for (let y = 0; y < N; y++) { const fy = (y + 0.5) * s, cy = Math.floor(fy);
          for (let x = 0; x < N; x++) { const fx = (x + 0.5) * s, cx = Math.floor(fx); let m = 9;
            for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let d = -1; d <= 1; d++) {
              const ix = cx + d, iy = cy + b, iz = cz + a, k = ((((iz + c) % c) * c + (iy + c) % c) * c + (ix + c) % c) * 3;
              const dx = ix + P[k] - fx, dy = iy + P[k + 1] - fy, dz = iz + P[k + 2] - fz, q = dx * dx + dy * dy + dz * dz; if (q < m) m = q; }
            out[((z * N + y) * N + x) * 4 + ch] = Math.round(clamp(1 - Math.sqrt(m) / 1.05, 0, 1) * 255);
          } } }
    });
    const V = [4, 8, 16].map(c => ({ c, p: (() => { const p = new Float32Array(c * c * c); for (let i = 0; i < p.length; i++) p[i] = rng(); return p; })() }));
    for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      let s = 0, a = 0.55;
      for (const { c, p } of V) { const fx = x / N * c, fy = y / N * c, fz = z / N * c, ix = fx | 0, iy = fy | 0, iz = fz | 0; let u = fx - ix, v = fy - iy, w = fz - iz; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
        const g = (i, j, k) => p[(((k % c) * c + j % c) * c) + i % c];
        s += a * lerp(lerp(lerp(g(ix, iy, iz), g(ix + 1, iy, iz), u), lerp(g(ix, iy + 1, iz), g(ix + 1, iy + 1, iz), u), v), lerp(lerp(g(ix, iy, iz + 1), g(ix + 1, iy, iz + 1), u), lerp(g(ix, iy + 1, iz + 1), g(ix + 1, iy + 1, iz + 1), u), v), w); a *= 0.5; }
      out[((z * N + y) * N + x) * 4 + 3] = Math.round(clamp(s / 0.9625, 0, 1) * 255);
    }
    return { N, data: out };
  }

  // tileable 2-D noise: r = soft fbm, g = Worley cells, b = streaky fbm (cirrus), a = fine grain
  function noise2(o) {
    const N = o.N || 256, out = new Uint8Array(N * N * 4), rng = mulberry(4242);
    const lat = (cx, cy) => { const p = new Float32Array(cx * cy); for (let i = 0; i < p.length; i++) p[i] = rng(); return (x, y) => { x *= cx; y *= cy; const ix = Math.floor(x), iy = Math.floor(y); let u = x - ix, v = y - iy; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
      const g = (i, j) => p[(((j % cy) + cy) % cy) * cx + (((i % cx) + cx) % cx)]; return lerp(lerp(g(ix, iy), g(ix + 1, iy), u), lerp(g(ix, iy + 1), g(ix + 1, iy + 1), u), v); }; };
    const A = [4, 8, 16, 32, 64].map(c => lat(c, c)), B = [[2, 6], [4, 14], [8, 30], [16, 64], [32, 128]].map(c => lat(c[0], c[1])), W1 = lat(3, 3), W2 = lat(3, 3), C = 14, P = new Float32Array(C * C * 2).map(() => rng());
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const u = x / N, v = y / N; let a = 0, b = 0, w = 0.5; for (const f of A) { a += f(u, v) * w; w *= 0.5; }
      const wu = u + (W1(u, v) - 0.5) * 0.22, wv = v + (W2(u, v) - 0.5) * 0.12; w = 0.5; for (const f of B) { b += f(wu, wv) * w; w *= 0.55; }
      let m = 9; const fx = u * C, fy = v * C, cx = Math.floor(fx), cy = Math.floor(fy);
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const k = (((cy + j + C) % C) * C + (cx + i + C) % C) * 2, dx = cx + i + P[k] - fx, dy = cy + j + P[k + 1] - fy, q = dx * dx + dy * dy; if (q < m) m = q; }
      const e = (y * N + x) * 4; out[e] = clamp(a / 0.97, 0, 1) * 255; out[e + 1] = clamp(Math.sqrt(m), 0, 1) * 255; out[e + 2] = clamp(b / 1.03, 0, 1) * 255; out[e + 3] = rng() * 255;
    }
    return { N, data: out };
  }

  // tileable wave field from a wind-sea spectrum: slope x, slope y, and their squares (so mip levels keep the lost roughness)
  function waves(o) {
    const N = o.N || 256, rng = mulberry(911), sx = new Float32Array(N * N), sy = new Float32Array(N * N), M = o.count || 110; let tot = 0;
    for (let m = 0; m < M; m++) {
      const k = Math.exp(lerp(Math.log(2.2), Math.log(N / 5), Math.pow((m + rng()) / M, 0.8))), a = (rng() + rng() + rng() - 1.5) * 1.5; let kx = Math.round(Math.cos(a) * k), ky = Math.round(Math.sin(a) * k); if (!kx && !ky) kx = 2;
      const kk = Math.hypot(kx, ky), sl = Math.pow(kk, -0.35) * (0.6 + 0.8 * rng()), ph = rng() * 6.283, ax = sl * kx / kk, ay = sl * ky / kk; tot += sl * sl * 0.5;
      const cr = Math.cos(6.283185307 * kx / N), sr = Math.sin(6.283185307 * kx / N);
      for (let y = 0; y < N; y++) { let c = Math.cos(ph + 6.283185307 * ky * y / N), s = Math.sin(ph + 6.283185307 * ky * y / N); const row = y * N;
        for (let x = 0; x < N; x++) { sx[row + x] += ax * c; sy[row + x] += ay * c; const t = c * cr - s * sr; s = s * cr + c * sr; c = t; } }
    }
    const g = 1 / Math.sqrt(tot), out = new Float32Array(N * N * 4); // unit mean-square slope; the shader scales each layer
    for (let i = 0; i < N * N; i++) { const a = sx[i] * g, b = sy[i] * g; out[i * 4] = a; out[i * 4 + 1] = b; out[i * 4 + 2] = a * a; out[i * 4 + 3] = b * b; }
    return { N, data: out };
  }
  return { atmosphere, clouds, noise3, noise2, waves };
}
