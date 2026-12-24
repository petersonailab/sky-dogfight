// ===================== clouds =====================
// Normal path: the 3-D cloud volume is ray-marched into a small buffer with a different sub-pixel offset every frame and
// accumulated over time (each point is followed to where it was on the last picture), so a quarter of the resolution is
// enough. The result (light, transmittance and distance) is laid over everything that is drawn: see GLSL_VEIL.
// Without float textures the same clouds are drawn as lit billboards.
SH.cloud = {
  hdr: true,
  vs: `attribute vec2 aPos; uniform mat4 uIVP; uniform vec2 uJit; varying vec3 vDir;
void main() { vec4 a = uIVP * vec4(aPos + uJit, 1.0, 1.0); vDir = a.xyz / a.w; gl_Position = vec4(aPos, 0.0, 1.0); }`,
  fs: GLSL_ENV + GLSL_VOL + `
layout(location = 1) out vec4 oDist;
varying vec3 vDir; uniform float uSteps; uniform float uFr; uniform float uFade; uniform vec2 uHaze;
// what stands far out of the cloud thins out, otherwise scraps would float around it
float loose(float q) { return max(q - 30.0, 0.0) * 0.6; }
// signed distance with the billows carved in; amp: size of the relief (m)
float carve(vec3 p, float q, float s, float amp) {
  q += loose(q);
  vec4 n = textureLod(uDet, p / 1130.0, clamp(log2(s / 6800.0), 0.0, 4.0)); float k = smoothstep(0.28, 0.72, n.a); q += ((0.5 - n.r) * 0.56 + (0.5 - n.g) * 0.36 * (0.55 + 0.75 * k) + (0.5 - n.b) * 0.36 * k + 0.01) * amp;   // firm billows here, frayed and smooth there
  if (s < 15000.0) { vec4 m = textureLod(uDet, p.zxy / 293.0, clamp(log2(s / 2600.0), 0.0, 4.0)); q += (0.5 - (m.r * 0.56 + m.g * 0.44)) * amp * (0.14 + 0.36 * k) * min(1.0, 2.0 - s / 7500.0); }
  return q;
}
void main() {
  vec3 d = normalize(vDir), L = vec3(0.0); float ct = dot(d, uSunDir), s = 0.0, T = 1.0, sm = 0.0, w = 0.0, end = min(seaDist(d), 46000.0);
  float r = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uFr), base = 24.0, sp = 0.0, cp = 1e3, dp = 0.0; bool in0 = false;
  s = r * 24.0;
  for (int i = 0; i < 110; i++) {
    if (float(i) >= uSteps || s > end) break;
    vec3 p = uCam + d * s; p.y += s * s * CURV; float dy = d.y + 2.0 * s * CURV; base = max(24.0, s * 0.0078);
    if (p.y > uVB.w) { if (dy >= -1e-4) break; s += (p.y - uVB.w) / -dy + 2.0 + r * base; continue; }
    if (p.y < uVB.y) { if (dy <= 1e-4) break; s += (uVB.y - p.y) / dy + 2.0 + r * base; continue; }
    vec4 V = volTap(p); float q = volDist(V.r);
    if (q > 150.0) { sp = s; cp = q; in0 = false; dp = 0.0; s += max(max(V.a * 4080.0, q - 138.0), base); continue; }
    float amp = mix(130.0, 390.0, smoothstep(330.0, 760.0, p.y - uVB.y)), c = carve(p, q, s, amp);
    if (c < 0.0) {
      // just crossed the surface: go back to where it was, so that outlines do not depend on where the steps happened to fall
      if (!in0) { in0 = true; dp = 0.0; if (cp > 4.0 && s - sp > 8.0) { s = mix(sp, s, clamp(cp / (cp - c), 0.0, 1.0)) + 6.0 + r * base * 0.35; cp = 0.0; continue; } }
      float de = clamp(-c / 25.0, 0.0, 1.0), st = base * (0.85 + 0.3 * r), al = 1.0 - exp(-(de + dp) * 0.5 * SIG * st); dp = de;
      vec3 pl = p + uSunDir * 52.0; float ql = carve(pl, volDist(volTap(pl).r), s, amp);
      float tl = clamp(-ql / 60.0, 0.0, 1.0) * SIG * 96.0;
      if (uHaze.y > 0.5 && T > 0.25 && s < 14000.0) { vec3 pm = p + uSunDir * 150.0; tl += clamp(-carve(pm, volDist(volTap(pm).r), s * 2.0, amp) / 90.0, 0.0, 1.0) * SIG * 110.0; }
      // how far out of the surface this billow stands: the hollows between them see less of the sky
      float open = clamp((q + loose(q) - c) / amp * 1.9 + 0.55, 0.0, 1.0); V.z *= 0.6 + 0.4 * open; V.y *= 0.84 + 0.16 * open;
      L += T * al * cloudLight(V.rgb, tl, ct, clamp((p.y - uVB.y) * uVB.z, 0.0, 1.0)); sm += T * al * s; w += T * al; T *= 1.0 - al;
      if (T < 0.012) { T = 0.0; break; }
      s += st;
    } else { sp = s; cp = c; in0 = false; dp = 0.0; s += max((c - loose(q)) * 0.72, base * 0.62); }
  }
  float dist = w > 1e-4 ? sm / w : 6.0e4;
  // how much of the haze on the way does the sun reach? A few places along the ray, more of them near the camera; low down it is thicker
  float ha = 0.0, hw = 0.0, he = min(min(dist, end), 26000.0);
  for (int i = 0; i < 16; i++) { if (float(i) >= uHaze.x) break; float t = (float(i) + r) / uHaze.x, z = t * t * he; vec3 p = uCam + d * z; p.y = max(p.y + z * z * CURV, 0.0); float k = t * exp(-p.y * uBM.y - z * 2.0e-5); ha += k * cloudShade(p); hw += k; }
  airLit = hw > 0.0 ? mix(1.0, ha / hw, uFade) : 1.0;
  if (w > 1e-4) { vec3 Ta, La; air(d, dist, Ta, La); L = L * Ta + La * (1.0 - T);
    // the farthest clouds dissolve into the haze instead of ending at the marching limit
    float f = smoothstep(46000.0, 30000.0, dist); L *= f; T = mix(1.0, T, f); L *= uFade; T = mix(1.0, T, uFade); }
  gl_FragColor = vec4(L / (1.0 + 8.0 * max(L.r, max(L.g, L.b))), T); oDist = vec4(dist, airLit, 0.0, 1.0);
}`,
};
SH.cloudmix = {
  hdr: true,
  vs: `attribute vec2 aPos; uniform mat4 uIVP; varying vec3 vDir; varying vec2 vUV; void main() { vUV = aPos * 0.5 + 0.5; vec4 a = uIVP * vec4(aPos, 1.0, 1.0); vDir = a.xyz / a.w; gl_Position = vec4(aPos, 0.0, 1.0); }`,
  fs: `layout(location = 1) out vec4 oDist;
varying vec3 vDir; varying vec2 vUV; uniform sampler2D uA; uniform sampler2D uB; uniform sampler2D uC; uniform sampler2D uD;
uniform mat4 uPVP; uniform vec3 uMove; uniform vec2 uJit; uniform vec2 uSz; uniform float uKeep;
void main() {
  vec2 uc = vUV - uJit * 0.5, px = 1.0 / uSz; vec4 c = textureLod(uA, uc, 0.0), lo = c, hi = c; vec2 now = textureLod(uB, uc, 0.0).rg; float dc = now.r, dn = dc, la = now.g;
  for (int i = 0; i < 8; i++) { int k = i < 4 ? i : i + 1; vec2 o = vec2(float(k % 3) - 1.0, float(k / 3) - 1.0) * px; vec4 q = textureLod(uA, uc + o, 0.0); lo = min(lo, q); hi = max(hi, q); if (o.x * o.y != 0.0) dn = min(dn, textureLod(uB, uc + o, 0.0).r); }
  vec3 d = normalize(vDir); vec4 h = uPVP * vec4(d * min(dn, 3.0e4) + uMove, 1.0); vec2 hu = h.xy / h.w * 0.5 + 0.5;
  // how close this pixel is to the centre of the sample it takes: near ones count more, which restores detail over a few frames
  vec2 f = (fract(uc * uSz) - 0.5) * 2.0; float a = mix(0.02, 0.2, exp(-3.0 * dot(f, f)));
  if (uKeep > 1.0) a = max(a, 1.0 / (10.0 - uKeep)); if (h.w <= 0.0 || hu.x < 0.0 || hu.y < 0.0 || hu.x > 1.0 || hu.y > 1.0 || uKeep > 8.5) a = 1.0;
  vec4 m = (lo + hi) * 0.5, e = (hi - lo) * 0.62 + 0.004; vec4 p = clamp(textureLod(uC, hu, 0.0), m - e, m + e); vec2 pd = textureLod(uD, hu, 0.0).rg;
  gl_FragColor = mix(p, c, a); oDist = vec4(mix(clamp(pd.r, dn * 0.6, max(dc, dn) * 1.5), dc, max(a, 0.25)), mix(pd.g, la, max(a * 0.6, 0.05)), 0.0, 1.0);
}`,
};
SH.puff = {
  vs: `attribute vec3 aPos; attribute vec4 aCol; attribute vec2 aUV; uniform mat4 uVP; varying vec4 vC; varying vec2 vUV; varying vec3 vW; void main() { vC = aCol; vUV = aUV; vW = aPos; gl_Position = uVP * vec4(aPos, 1.0); }`,
  fs: GLSL_ENV + `varying vec4 vC; varying vec2 vUV; varying vec3 vW; uniform sampler2D uNoise;
void main() {
  float r2 = dot(vUV, vUV); if (r2 > 1.0) discard; vec3 dv = vW - uCam; float s = length(dv); vec3 d = dv / s;
  float n = texture2D(uNoise, vUV * 0.23 + vC.a * 7.0).r * 0.65 + texture2D(uNoise, vUV * 0.61 + vC.a * 3.0).r * 0.35;
  float a = smoothstep(0.95, 0.35, sqrt(r2) + (0.5 - n) * 1.1) * 0.9;
  a *= smoothstep(40.0, 420.0, s) * smoothstep(30000.0, 15000.0, s);
  vec3 up = vec3(0.0, 1.0, 0.0), rt = normalize(cross(d, up)), v2 = cross(rt, d), N = normalize(rt * vUV.x + v2 * vUV.y - d * sqrt(1.0 - r2 * 0.9) + (n - 0.5) * 0.5);
  float nl = dot(N, uSunDir) * 0.5 + 0.5; vec3 c = uSunCol * (0.03 + 0.2 * vC.r * nl) + mix(uAmbD + uAmbS * 0.3, uAmbU * 1.4 + uAmbS * 0.3, vC.g * (0.5 + 0.5 * N.y));
  gl_FragColor = outOver(aerial(c, d, s), a);
}`,
};
const Clouds = {
  cur: null, hist: null, i: 0, n: 0, pvp: M4.create(), pcam: new V3(), move: new V3(), fresh: true, puffs: null,
  changed() { this.fresh = true; if (R.direct) this.buildPuffs(); },
  size() {
    const d = GFX.cloudDiv, w = Math.max(32, Math.ceil(R.W / d)), h = Math.max(24, Math.ceil(R.H / d));
    if (this.cur && this.cur.w === w && this.cur.h === h) return;
    R.free(this.cur); if (this.hist) this.hist.forEach(t => R.free(t));
    this.cur = R.target(w, h, { fmt: 'f16', n: 2 }); this.hist = [0, 1].map(() => R.target(w * 2, h * 2, { fmt: 'f16', n: 2 })); this.fresh = true;
  },
  // before the scene: brings the cloud picture for this camera up to date and binds it
  // the finished clouds of this picture, for everything that is drawn behind or in them
  bind() { const o = this.out; R.bindTex(13, o ? o.tex[0] : R.noCloudC); R.bindTex(14, o ? o.tex[1] : R.noCloudD); R.gl.activeTexture(R.gl.TEXTURE0); },
  render() {
    const gl = R.gl; if (R.direct) return;
    if (!Env.volReady || !Env.detReady) { this.out = null; this.bind(); return; }
    this.size(); this.n++;
    const c = this.cur, J = [[-0.25, -0.25], [0.25, 0.25], [0.25, -0.25], [-0.25, 0.25], [0, -0.38], [0.38, 0], [0, 0.38], [-0.38, 0]][this.n & 7], jx = J[0] * 2 / c.w, jy = J[1] * 2 / c.h;
    R.bindTex(13, R.noCloudC); R.bindTex(14, R.noCloudD);   // never read from the texture being written
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); R.blend(null);
    let p = R.use(R.P.cloud); R.bindTarget(c);
    gl.uniform2f(p.u.uJit, jx, jy); gl.uniform1f(p.u.uSteps, GFX.cloudSteps); gl.uniform2f(p.u.uHaze, GFX.haze, GFX.q > 2 ? 1 : 0); gl.uniform1f(p.u.uFr, ((this.n >> 3) * 0.61803399 + (this.n & 7) * 0.7548777) % 1);   // independent of the sub-pixel sequence
    R.full(p);
    const old = this.hist[this.i], out = this.hist[this.i ^= 1];
    p = R.use(R.P.cloudmix); R.bindTarget(out);
    R.bindTex(9, c.tex[0]); R.bindTex(10, c.tex[1]); R.bindTex(11, old.tex[0]); R.bindTex(12, old.tex[1]);
    this.move.subV(R.cam.pos, this.pcam); if (this.move.len() > 900) this.fresh = true;
    gl.uniformMatrix4fv(p.u.uPVP, false, this.pvp); gl.uniform3f(p.u.uMove, this.move.x, this.move.y, this.move.z);
    gl.uniform2f(p.u.uJit, jx, jy); gl.uniform2f(p.u.uSz, c.w, c.h); if (this.fresh) this.age = 0; else this.age = Math.min(8, (this.age || 0) + 1); gl.uniform1f(p.u.uKeep, 9 - this.age); R.full(p);
    this.fresh = false; this.pvp.set(TMP_M2); this.pcam.copy(R.cam.pos);
    this.out = out; this.bind(); gl.enable(gl.DEPTH_TEST); gl.depthMask(true);
  },
  // ---------- billboards ----------
  buildPuffs() {
    const V = Env.vol; if (!V || !V.blobs) return;
    this.list = V.blobs; const n = V.blobs.length / 6; this.puffD = new Float32Array(n * 54); this.ord = new Uint32Array(n); this.key = new Float32Array(n);
    if (!this.puffs || this.puffs.cap < n * 54) this.puffs = R.mesh(this.puffD, 'fx', true);
  },
  drawPuffs() {
    if (!R.direct || !this.puffs || !this.list) return;
    const L = this.list, n = L.length / 6, C = R.cam.pos, S = Env.vol.S, d = this.puffD, key = this.key, m = R.cam.view; let k = 0;
    for (let i = 0; i < n; i++) { // nearest copy of the repeating field
      const o = i * 6; let dx = L[o] - C.x, dz = L[o + 2] - C.z; dx -= Math.round(dx / S) * S; dz -= Math.round(dz / S) * S; const dy = L[o + 1] - C.y;
      if (m[2] * dx + m[6] * dy + m[10] * dz > L[o + 3]) continue;
      key[i] = dx * dx + dy * dy + dz * dz; this.ord[k++] = i;
    }
    const ord = this.ord.subarray(0, k).sort((a, b) => key[b] - key[a]); let q = 0;
    for (let j = 0; j < k; j++) {
      const o = ord[j] * 6; let dx = L[o] - C.x, dz = L[o + 2] - C.z; dx -= Math.round(dx / S) * S; dz -= Math.round(dz / S) * S; const x = C.x + dx, y = L[o + 1], z = C.z + dz, r = L[o + 3] * 1.5;
      const ax = m[0] * r, ay = m[4] * r, az = m[8] * r, bx = m[1] * r, by = m[5] * r, bz = m[9] * r, id = (ord[j] % 97) / 97;
      for (let v = 0; v < 6; v++) { const u = v === 0 || v === 3 || v === 5 ? -1 : 1, w = v === 0 || v === 1 || v === 3 ? -1 : 1; d[q++] = x + ax * u + bx * w; d[q++] = y + ay * u + by * w; d[q++] = z + az * u + bz * w; d[q++] = L[o + 4]; d[q++] = L[o + 5]; d[q++] = 0; d[q++] = id; d[q++] = u; d[q++] = w; }
    }
    if (!q) return; const gl = R.gl; R.update(this.puffs, d, q); const p = R.use(R.P.puff);
    R.blend('over'); gl.depthMask(false); gl.disable(gl.CULL_FACE); R.bind(p, this.puffs); gl.drawArrays(gl.TRIANGLES, 0, this.puffs.n); gl.depthMask(true); R.blend(null);
  },
};
