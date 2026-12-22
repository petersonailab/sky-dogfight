// ===================== picture finishing: bloom, lens, tone curve, anti-aliasing =====================
const FS_VS = 'attribute vec2 aPos; varying vec2 vUV; void main() { vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }';
SH.down = { hdr: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform float uFirst;
vec3 t(float x, float y) { return min(texture2D(uA, vUV + vec2(x, y) * uPxl).rgb, vec3(400.0)); }
vec3 k(vec3 a, vec3 b, vec3 c, vec3 d) { vec3 m = (a + b + c + d) * 0.25; return uFirst > 0.5 ? m / (1.0 + max(m.r, max(m.g, m.b)) * 0.12) : m; }
void main() { // 13 taps in five overlapping boxes: small bright dots do not flicker
  vec3 a = t(-2.0, 2.0), b = t(0.0, 2.0), c = t(2.0, 2.0), d = t(-2.0, 0.0), e = t(0.0, 0.0), f = t(2.0, 0.0), g = t(-2.0, -2.0), h = t(0.0, -2.0), i = t(2.0, -2.0), j = t(-1.0, 1.0), l = t(1.0, 1.0), m = t(-1.0, -1.0), n = t(1.0, -1.0);
  vec3 o = k(j, l, m, n) * 0.5 + (k(a, b, d, e) + k(b, c, e, f) + k(d, e, g, h) + k(e, f, h, i)) * 0.125;
  if (uFirst > 0.5) o = o * smoothstep(0.55, 2.4, max(o.r, max(o.g, o.b)));
  gl_FragColor = vec4(o, 1.0); }` };
SH.up = { hdr: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform float uW;
void main() { vec2 p = uPxl; vec3 s = texture2D(uA, vUV).rgb * 4.0;
  s += (texture2D(uA, vUV + vec2(p.x, 0.0)).rgb + texture2D(uA, vUV - vec2(p.x, 0.0)).rgb + texture2D(uA, vUV + vec2(0.0, p.y)).rgb + texture2D(uA, vUV - vec2(0.0, p.y)).rgb) * 2.0;
  s += texture2D(uA, vUV + p).rgb + texture2D(uA, vUV - p).rgb + texture2D(uA, vUV + vec2(p.x, -p.y)).rgb + texture2D(uA, vUV + vec2(-p.x, p.y)).rgb;
  gl_FragColor = vec4(s * uW / 16.0, 1.0); }` };
// Sunbeams past the edges of clouds and aircraft: the light around the sun, where nothing is in front of it, smeared away from the sun in two
// passes of ten samples each. uRay: sun (0..1 of the picture), length of the smear, 1 = first pass (reads the scene)
SH.ray = { hdr: true, lazy: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform sampler2D uCloudC; uniform vec4 uRay; uniform vec2 uAsp;
void main() {
  vec2 d = (uRay.xy - vUV) * uRay.z * 0.1, p = vUV + d * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))); vec3 s = vec3(0.0); float w = 1.0, n = 0.0;
  for (int i = 0; i < 10; i++) {
    if (uRay.w > 0.5) { vec4 t = textureLod(uA, p, 0.0); vec2 q = (p - uRay.xy) * vec2(uAsp.x / uAsp.y, 1.0); s += min(t.rgb, vec3(3.0)) * (w * step(5.0e4, t.a) * textureLod(uCloudC, p, 0.0).a * exp(-dot(q, q) * 7.0)); }
    else s += textureLod(uA, p, 0.0).rgb * w;
    n += w; w *= 0.93; p += d; }
  gl_FragColor = vec4(s / n, 1.0); }` };
// final picture. The vertex shader looks up how much of the sun is visible (clouds, aircraft in front of it).
SH.final = { hdr: true, vs: `attribute vec2 aPos; varying vec2 vUV; varying vec4 vSun; uniform vec4 uSunP; uniform sampler2D uA; uniform sampler2D uCloudC; uniform vec2 uAsp;
void main() { vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); float v = 0.0;
  if (uSunP.z > 0.0) { for (int i = 0; i < 9; i++) { vec2 o = vec2(float(i % 3) - 1.0, float(i / 3) - 1.0) * 0.006; vec2 q = uSunP.xy + o * vec2(uAsp.y / uAsp.x, 1.0); if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) v += step(5.0e4, textureLod(uA, q, 0.0).a) * pow(textureLod(uCloudC, q, 0.0).a, 2.0) / 9.0; } }
  vSun = vec4(uSunP.xy, v * uSunP.z, uSunP.w); }`,
  fs: GLSL_OUT + `varying vec2 vUV; varying vec4 vSun; uniform sampler2D uA; uniform sampler2D uB; uniform vec2 uAsp; uniform vec4 uLens; uniform vec4 uHurt; uniform float uTime; uniform vec3 uSunCol; uniform vec4 uHeat[2]; uniform vec2 uInvRes; uniform vec2 uSS; uniform sampler2D uC; uniform float uRays;
// uLens: bloom amount, vignette, lens ghosts, grain; uHurt: damage colour strength, grey-out (high G), tunnel vision, saturation
float disc(vec2 p, float r, float e) { return smoothstep(r, r - e, length(p)); }
float rnd2(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec2 uv = vUV, as = vec2(uAsp.x / uAsp.y, 1.0);
  for (int i = 0; i < 2; i++) if (uHeat[i].w > 0.0) { // hot air behind the nozzles
    vec2 q = (vUV - uHeat[i].xy) * as; float r = length(q) / uHeat[i].w, k = exp(-r * r * 2.0) * uHeat[i].z; vec2 w = vUV * as * (3.0 / uHeat[i].w);
    uv += vec2(sin(w.y * 7.0 + uTime * 21.0) + sin(w.y * 13.0 - uTime * 33.0 + w.x * 5.0), cos(w.x * 9.0 - uTime * 27.0)) * k * uHeat[i].w * 0.009; }
  vec3 c;
  if (uSS.x > 0.0) { // more pixels than the screen has: four samples per screen pixel, bright ones weighted down so that edges stay smooth
    vec3 a = texture2D(uA, uv + uSS).rgb, b = texture2D(uA, uv - uSS).rgb, d = texture2D(uA, uv + vec2(uSS.x, -uSS.y)).rgb, e = texture2D(uA, uv + vec2(-uSS.x, uSS.y)).rgb;
    vec4 w = 1.0 / (1.0 + vec4(max(a.r, max(a.g, a.b)), max(b.r, max(b.g, b.b)), max(d.r, max(d.g, d.b)), max(e.r, max(e.g, e.b)))); c = (a * w.x + b * w.y + d * w.z + e * w.w) / (w.x + w.y + w.z + w.w); }
  else c = texture2D(uA, uv).rgb;
  c += texture2D(uB, vUV).rgb * uLens.x;
  if (uRays > 0.0) c += texture2D(uC, vUV).rgb * (uRays * (1.0 - 0.9 * vSun.z));   // hardly any while the sun is in the clear: then its glare is enough
  // glare of the sun in the lens: a wide veil and a few faint reflections along the line through the picture centre
  if (vSun.z > 0.001) {
    vec2 p = (vUV - vSun.xy) * as; float r = length(p); vec3 sc = uSunCol / max(uSunCol.r, 0.2);
    c += sc * vSun.z * (0.1 / (1.0 + r * r * 42.0) + 0.34 * exp(-r * 16.0));
    float an = atan(p.y, p.x); c += sc * vSun.z * 0.24 * exp(-r * 7.5) * (0.35 + 0.65 * pow(abs(sin(an * 3.0 + 0.4)), 26.0)) * uLens.z;
    vec2 ax = (0.5 - vSun.xy) * as, m = (vUV - 0.5) * as; float edge = smoothstep(0.02, 0.5, length(ax)) * uLens.z * vSun.z;
    c += edge * (vec3(0.05, 0.1, 0.085) * disc(m - ax * 0.42, 0.05, 0.012) + vec3(0.09, 0.05, 0.02) * disc(m - ax * 0.78, 0.022, 0.006) + vec3(0.022, 0.05, 0.085) * (disc(m - ax * 1.3, 0.12, 0.02) - 0.75 * disc(m - ax * 1.3, 0.108, 0.03)) + vec3(0.05, 0.03, 0.075) * disc(m + ax * 0.35, 0.032, 0.008));
  }
  float vg = length((vUV - 0.5) * vec2(1.12, 1.0)); c *= 1.0 - uLens.y * smoothstep(0.28, 0.86, vg);
  c = toneCurve(c);
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(vec3(l), c, uHurt.w * (1.0 - 0.9 * uHurt.y));
  c *= 1.0 - uHurt.z * smoothstep(0.62 - 0.42 * uHurt.z, 0.8 - 0.3 * uHurt.z, vg);
  c = mix(c, vec3(0.42, 0.02, 0.0) * (0.35 + l), uHurt.x * smoothstep(0.22, 0.8, vg));
  c += (rnd2(gl_FragCoord.xy + fract(uTime) * 61.0) - 0.5) * uLens.w;
  gl_FragColor = vec4(c, dot(c, vec3(0.299, 0.587, 0.114)));
}` };
// edge smoothing (FXAA) when there is no multisampling, and a light sharpening when the picture is enlarged
SH.fxaa = { hdr: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform vec2 uOpt;
void main() {
  vec4 M = texture2D(uA, vUV); vec3 c = M.rgb; vec2 p = uPxl;
  if (uOpt.x > 0.5) {
    float nw = texture2D(uA, vUV + vec2(-p.x, p.y)).a, ne = texture2D(uA, vUV + p).a, sw = texture2D(uA, vUV - p).a, se = texture2D(uA, vUV + vec2(p.x, -p.y)).a;
    float lo = min(M.a, min(min(nw, ne), min(sw, se))), hi = max(M.a, max(max(nw, ne), max(sw, se)));
    if (hi - lo > max(0.035, hi * 0.11)) {
      vec2 d = vec2((sw + se) - (nw + ne), (ne + se) - (nw + sw));   // along the edge
      float k = 1.0 / (min(abs(d.x), abs(d.y)) + max((nw + ne + sw + se) * 0.03125, 0.0078)); d = clamp(d * k, -8.0, 8.0) * p;
      vec3 a = 0.5 * (texture2D(uA, vUV + d * (1.0 / 3.0 - 0.5)).rgb + texture2D(uA, vUV + d * (2.0 / 3.0 - 0.5)).rgb), b = a * 0.5 + 0.25 * (texture2D(uA, vUV - d * 0.5).rgb + texture2D(uA, vUV + d * 0.5).rgb);
      float lb = dot(b, vec3(0.299, 0.587, 0.114)); c = lb < lo || lb > hi ? a : b;
    }
  }
  if (uOpt.y > 0.0) { vec3 n = texture2D(uA, vUV + vec2(0.0, p.y)).rgb, s = texture2D(uA, vUV - vec2(0.0, p.y)).rgb, e = texture2D(uA, vUV + vec2(p.x, 0.0)).rgb, w = texture2D(uA, vUV - vec2(p.x, 0.0)).rgb;
    vec3 mn = min(c, min(min(n, s), min(e, w))), mx = max(c, max(max(n, s), max(e, w))), k = sqrt(clamp(min(mn, 1.0 - mx) / max(mx, 1e-3), 0.0, 1.0)) * -uOpt.y; c = clamp((c + (n + s + e + w) * k) / (1.0 + 4.0 * k), 0.0, 1.0); }
  gl_FragColor = vec4(c, 1.0);
}` };
SH.copy = { vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; void main() { gl_FragColor = vec4(texture2D(uA, vUV).rgb, 1.0); }` };

const Post = {
  chain: null, ldr: null, hurt: 0, grey: 0, tunnel: 0, sat: 1.07, heat: new Float32Array(8), vign: 0.3, ghosts: 1, lens: new Float32Array(4), hp: new Float32Array(4), sp: new Float32Array(4),
  size() {
    const n = GFX.bloom, w0 = Math.max(2, R.W >> 1), h0 = Math.max(2, R.H >> 1);
    if (!this.chain || this.chain.length !== n || this.chain[0].w !== w0 || this.chain[0].h !== h0) {
      if (this.chain) this.chain.forEach(t => R.free(t)); this.chain = [];
      for (let i = 0; i < n; i++) this.chain.push(R.target(Math.max(2, w0 >> i), Math.max(2, h0 >> i), { fmt: 'f16' }));
    }
  },
  // sunbeams at a quarter of the resolution, only while the sun is in the picture or just outside; returns their strength
  beams(S, sp) {
    if (!GFX.beams) return 0; const k = sp[0] < -8 ? 0 : 0.55 * smooth(0.95, 0.55, Math.max(Math.abs(sp[0] - 0.5), Math.abs(sp[1] - 0.5))); if (k < 0.01) return 0;
    const gl = R.gl, w = Math.max(2, R.W >> 2), h = Math.max(2, R.H >> 2); if (!this.ray || this.ray[0].w !== w || this.ray[0].h !== h) { if (this.ray) this.ray.forEach(t => R.free(t)); this.ray = [0, 1].map(() => R.target(w, h, { fmt: 'f16' })); }
    const p = R.use(R.get('ray')); gl.uniform2f(p.u.uAsp, R.W, R.H);
    for (let i = 0; i < 2; i++) { R.bindTarget(this.ray[i]); R.bindTex(9, i ? this.ray[0].tex[0] : S); gl.uniform4f(p.u.uRay, sp[0], sp[1], i ? 0.075 : 0.75, i ? 0 : 1); R.full(p); }
    return k;
  },
  run() {
    const gl = R.gl; if (!R.gl2) return;
    R.resolve(); const S = R.scene.tex[0];
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); R.blend(null);
    if (R.direct) { const p = R.use(R.P.copy); R.bindTarget(null); R.bindTex(9, S); R.full(p); gl.depthMask(true); gl.activeTexture(gl.TEXTURE0); return; }
    this.size(); const C = this.chain;
    let p = R.use(R.P.down);
    for (let i = 0; i < C.length; i++) { const src = i ? C[i - 1] : R.scene; R.bindTarget(C[i]); R.bindTex(9, src.tex[0]); gl.uniform2f(p.u.uPxl, 1 / src.w, 1 / src.h); gl.uniform1f(p.u.uFirst, i ? 0 : 1); R.full(p); }
    p = R.use(R.P.up); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    for (let i = C.length - 1; i > 0; i--) { R.bindTarget(C[i - 1]); R.bindTex(9, C[i].tex[0]); gl.uniform2f(p.u.uPxl, 1 / C[i].w, 1 / C[i].h); gl.uniform1f(p.u.uW, 0.82); R.full(p); }
    R.blend(null);
    // where the sun is in the picture
    const m = R.cam.vp, s = Env.sun, w = m[3] * s.x + m[7] * s.y + m[11] * s.z, sp = this.sp;
    sp[0] = w > 0 ? (m[0] * s.x + m[4] * s.y + m[8] * s.z) / w * 0.5 + 0.5 : -9; sp[1] = w > 0 ? (m[1] * s.x + m[5] * s.y + m[9] * s.z) / w * 0.5 + 0.5 : -9; sp[2] = w > 0 && Math.abs(sp[0] - 0.5) < 0.6 && Math.abs(sp[1] - 0.5) < 0.6 ? 1 : 0; sp[3] = 0;
    const beams = this.beams(S, sp), two = GFX.fxaa || R.W < R.cv.width - 1;
    if (two && (!this.ldr || this.ldr.w !== R.W || this.ldr.h !== R.H)) { R.free(this.ldr); this.ldr = R.target(R.W, R.H, { fmt: 'rgba8' }); }
    p = R.use(R.P.final); R.bindTarget(two ? this.ldr : null);
    R.bindTex(9, S); R.bindTex(10, C[0].tex[0]); if (beams) R.bindTex(11, this.ray[1].tex[0]); gl.uniform1f(p.u.uRays, beams);
    const L = this.lens, H = this.hp; L[0] = 0.085; L[1] = this.vign; L[2] = this.ghosts; L[3] = 0.012; H[0] = this.hurt; H[1] = this.grey; H[2] = this.tunnel; H[3] = this.sat;
    gl.uniform4fv(p.u.uLens, L); gl.uniform4fv(p.u.uHurt, H); gl.uniform4fv(p.u.uSunP, sp); gl.uniform2f(p.u.uAsp, R.W, R.H); gl.uniform4fv(p.u.uHeat, this.heat); { const q = R.W > R.cv.width * 1.12 ? 0.25 : 0; gl.uniform2f(p.u.uSS, q / R.cv.width, q / R.cv.height); } R.full(p);
    if (two) { p = R.use(R.P.fxaa); R.bindTarget(null); R.bindTex(9, this.ldr.tex[0]); gl.uniform2f(p.u.uPxl, 1 / R.W, 1 / R.H); gl.uniform2f(p.u.uOpt, GFX.fxaa ? 1 : 0, R.W < R.cv.width - 1 ? 0.13 : 0.05); R.full(p); }
    gl.depthMask(true); gl.enable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0);
  },
};
