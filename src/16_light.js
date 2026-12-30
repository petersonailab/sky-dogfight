// ===================== light on everything solid: ambient occlusion, shadows, reflections; material maps =====================
// The solid parts of a picture (aircraft, missiles, the own cockpit) have written what they are made of into the buffers of R.G. Here all of
// it is lit in one pass by the same rules: sun with soft shadows (GLSL_TILES), contact shadows and the shadow of the clouds; light and mirror
// images from the surroundings (Env.updateProbe) with ambient occlusion; the picture itself as a mirror image; air and clouds in between.

// ---------- ambient occlusion ----------
// How much of the sky can this place see past its neighbours? For a few directions across the picture the horizon is searched on both sides and
// the open angle is weighted by the slope of the surface (ground truth ambient occlusion, Jimenez et al. 2016). Half the resolution.
// uAo: directions, reach outside and in the cockpit (m), pixels per metre at one metre. Out: visible part, distance
SH.gtao = { hdr: true, vs: FS_VS, fs: GLSL_DEPTH + GLSL_OCT + `uniform vec4 uScr; uniform sampler2D uGN; uniform vec4 uAo; uniform float uFrm;
const float PI = 3.14159265;
vec3 at(vec2 uv) { return rayOf(uv - uScr.zw) * viewZ(textureLod(uGD, uv, 0.0).r); }
void main() {
  ivec2 q = ivec2(gl_FragCoord.xy) * 2; float dz = texelFetch(uGD, q, 0).r; if (dz > 0.99999) { gl_FragColor = vec4(1.0, 6.0e4, 0.0, 1.0); return; }
  vec2 uv = (vec2(q) + 0.5) * uScr.xy; float z = viewZ(dz), R = dz < 0.02 ? uAo.z : uAo.y, px = R * uAo.w / z; vec3 P = rayOf(uv - uScr.zw) * z, V = -normalize(P), N = octDec(texelFetch(uGN, q, 0).rg);
  gl_FragColor = vec4(1.0, z, 0.0, 1.0); if (px < 1.2) return; if (px > 80.0) { R *= 80.0 / px; px = 80.0; }
  P += N * z * 0.0006; vec3 X = normalize(uIVP[0].xyz), Y = normalize(uIVP[1].xyz); float n0 = ign(gl_FragCoord.xy + 5.588238 * uFrm), n1 = fract(n0 * 7.31 + 0.618034 * uFrm + ign(gl_FragCoord.yx + 9.1)), vis = 0.0;
  for (int i = 0; i < 3; i++) {
    if (float(i) >= uAo.x) break;
    float ph = (float(i) + n0) * PI / uAo.x; vec2 o = vec2(cos(ph), sin(ph)); vec3 D = X * o.x + Y * o.y, T = D - V * dot(D, V), A = normalize(cross(T, V)), Np = N - A * dot(N, A);
    float ln = max(length(Np), 1e-4), cn = clamp(dot(Np, V) / ln, 0.0, 1.0), n = (dot(T, Np) < 0.0 ? -1.0 : 1.0) * acos(cn), l0 = cos(n + PI * 0.5), l1 = cos(n - PI * 0.5), h0 = l0, h1 = l1;
    for (int j = 0; j < 4; j++) {
      float t = (float(j) + n1) * 0.25; vec2 e = o * ((t * t * px + 1.4) * uScr.xy); vec3 a = at(uv + e) - P, b = at(uv - e) - P; float la = length(a), lb = length(b);
      h0 = max(h0, mix(l0, dot(a, V) / la, clamp(2.4 - 2.4 * la / R, 0.0, 1.0))); h1 = max(h1, mix(l1, dot(b, V) / lb, clamp(2.4 - 2.4 * lb / R, 0.0, 1.0)));
    }
    float a0 = -acos(clamp(h1, -1.0, 1.0)), a1 = acos(clamp(h0, -1.0, 1.0)), sn = sin(n); vis += mix(ln, 1.0, 0.05) * 0.25 * (2.0 * cn + 2.0 * (a0 + a1) * sn - cos(2.0 * a0 - n) - cos(2.0 * a1 - n));
  }
  gl_FragColor.r = clamp(vis / uAo.x, 0.03, 1.0);
}` };

// ---------- the light ----------
// uStep: steps of the contact shadows, ambient occlusion on, steps of the mirror image, clouds are there; uUpA: up in the own cockpit
SH.light = { hdr: true, vs: FS_VS, fs: GLSL_ENV + GLSL_DEPTH + GLSL_SCR + GLSL_OCT + 'uniform sampler2D uCloudC; uniform sampler2D uCloudD;\n' + CLOUD_TAP + GLSL_TILES + GLSL_CLOUDSUN + `
uniform sampler2D uGB; uniform sampler2D uGN; uniform sampler2D uGV; uniform sampler2D uAOt; uniform samplerCube uEnv; uniform samplerCube uIrr; uniform sampler2D uLut; uniform sampler2D uHist;
uniform mat4 uVU; uniform vec4 uStep; uniform vec3 uUpA; uniform float uFrm; uniform vec4 uFlashP[2]; uniform vec3 uFlashC[2];
float p5(float x) { float y = x * x; return y * y * x; }
// from the half-size picture: the neighbours at the same distance
float open(float z) {
  vec2 g = (gl_FragCoord.xy - 0.5) * 0.5; ivec2 b = ivec2(floor(g + 0.5)), m = textureSize(uAOt, 0) - 1; float s = 0.0, w = 1e-4;
  for (int i = 0; i < 9; i++) { ivec2 q = b + ivec2(i % 3 - 1, i / 3 - 1); vec2 a = texelFetch(uAOt, clamp(q, ivec2(0), m), 0).rg, e = vec2(q) - g; float k = exp(-0.55 * dot(e, e)) / (1e-3 + abs(a.g - z) / z * 24.0 + 0.12); s += a.r * k; w += k; }
  return s / w;
}
// Along a line from P (length l) through the depth picture: does something lie in between? Returns how far (0..1), 2 = nothing. th: how thick things are taken to be
float march(vec3 P, vec3 D, float l, float n, float r, float bias, float th, out vec2 hit) {
  vec4 a = uVU * vec4(P, 1.0), b = uVU * vec4(D * l, 0.0); hit = vec2(0.0);
  for (int i = 0; i < 18; i++) {
    if (float(i) >= n) break; float t = (float(i) + r) / n; t *= mix(t, 1.0, 0.35); vec4 h = a + b * t; if (h.w < 0.02) break; vec2 uv = h.xy / h.w * 0.5 + 0.5; if (min(uv.x, uv.y) < 0.0 || max(uv.x, uv.y) > 1.0) break;
    float z = viewZ(textureLod(uGD, uv + uScr.zw, 0.0).r), e = h.w - z; if (e > bias * (1.0 + t) && e < th + l * t * 0.4) { hit = uv; return t; }
  }
  return 2.0;
}
void lit(ivec2 q, vec4 n0, float kind) {
  vec4 b0 = texelFetch(uGB, q, 0); float metal = max(texelFetch(uGV, q, 0).b, 0.0), z = viewZ(texelFetch(uGD, q, 0).r); vec2 uv = scrUV(); vec3 P = rayOf(uv) * z; float s = length(P); vec3 d = P / s, V = -d, N = octDec(n0.rg);
  float nv = dot(N, V); if (nv < 0.05) { N = normalize(N + V * (0.05 - nv)); nv = max(dot(N, V), 0.02); }
  vec3 base = b0.rgb * b0.rgb, f0 = mix(vec3(0.04), base, metal), dif = base * (1.0 - metal); float rough = n0.b, a = max(rough * rough, 0.0045), a2 = a * a, r0 = ign(gl_FragCoord.xy + 5.588238 * uFrm), nl = dot(N, uSunDir); bool pit = kind > 1.5; vec2 hit;
  vec2 ab = textureLod(uLut, vec2(nv, rough), 0.0).rg; float Ess = ab.x + ab.y;
  // the sun: clouds, other parts of the aircraft, and what touches the surface
  vec3 c = vec3(0.0);
  if (nl > 0.0) {
    float sh = uStep.w > 0.5 ? cloudShade(P + uCam) : 1.0; if (uShN > 0) sh *= tilesSun(kind, P, N, 6.2831853 * r0);
    if (uStep.x > 0.5 && sh > 0.01 && (pit || s < 220.0)) { float l = pit ? 0.04 : clamp(s * 0.014, 0.15, 1.6), t = march(P + N * (s * 0.0012 + (pit ? 0.0006 : 0.004)), uSunDir, l, uStep.x, r0, s * 0.0016 + (pit ? 0.0004 : 0.003), pit ? 0.03 : 0.3, hit); if (t < 1.5) sh *= smoothstep(0.55, 1.0, t); }
    vec3 H = normalize(uSunDir + V); float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0), e = nh * nh * (a2 - 1.0) + 1.0, D = a2 / (PI * e * e), G = 0.5 / (nl * sqrt(nv * nv * (1.0 - a2) + a2) + nv * sqrt(nl * nl * (1.0 - a2) + a2));
    vec3 F = f0 + (1.0 - f0) * p5(1.0 - vh); float fd = 2.0 * rough * vh * vh - 0.5;
    c = uSunCol * (sh * nl) * (dif * (1.0 - F) * ((1.0 + fd * p5(1.0 - nl)) * (1.0 + fd * p5(1.0 - nv)) * 0.3183) + F * (1.0 + f0 * (1.0 / Ess - 1.0)) * min(D * G, 90.0));
  }
  // the surroundings; light that bounces between the grains of a rough surface is not lost (Fdez-Aguera), nor is the light between occluded parts (Jimenez)
  float ga = uStep.y > 0.5 ? open(z) : 1.0, ao = min(b0.a, ga) * (0.8 + 0.2 * max(b0.a, ga)); vec3 R = reflect(-V, N), Rd = normalize(mix(N, R, (1.0 - a) * (sqrt(1.0 - a) + a))), rad = textureLod(uEnv, Rd, rough * 4.0).rgb, irr = textureLod(uIrr, N, 0.0).rgb;
  float so = clamp(pow(nv + ao, exp2(-16.0 * a - 1.0)) - 1.0 + ao, 0.0, 1.0); if (pit) so *= smoothstep(-0.45, 0.2, dot(R, uUpA));
  if (uStep.z > 0.5 && rough < 0.6 && s < 260.0) { // what the picture itself shows in that direction (not the glint of the sun on it: that is meant for the eye alone, and would be seen as sparks)
    float t = march(P + N * (s * 0.003 + 0.004), R, pit ? 0.7 : clamp(s * 0.35, 3.0, 12.0), uStep.z, r0, s * 0.003 + 0.004, pit ? 0.08 : 0.7, hit);
    if (t < 1.5) { vec2 u = hit - textureLod(uGV, hit + uScr.zw, 0.0).xy, e = min(u, 1.0 - u); float k = smoothstep(0.0, 0.06, min(e.x, e.y)) * smoothstep(0.6, 0.3, rough) * smoothstep(1.0, 0.6, t); if (k > 0.0) { rad = mix(rad, min(textureLod(uHist, u, 0.0).rgb / uExpo, vec3(0.5)), k); so = mix(so, max(so, 0.85), k); } } }
  vec3 Fs = f0 * ab.x + ab.y, Fa = f0 + (1.0 - f0) * 0.047619, Fm = Fs * Fa / (1.0 - Fa * (1.0 - Ess)) * (1.0 - Ess), al = dif * (1.0 - Fs - Fm), m = max(vec3(ao), ((ao * (2.0404 * al - 0.3324) + (0.6417 - 4.7951 * al)) * ao + (2.7552 * al + 0.6903)) * ao);
  c += Fs * rad * so + (Fm + al) * irr * m;
  // explosions, flares, the own afterburner
  for (int i = 0; i < 2; i++) { vec3 l = uFlashP[i].xyz - uCam - P; float d2 = dot(l, l), ln = inversesqrt(d2 + 0.01); vec3 L = l * ln, H = normalize(L + V); float k = max(dot(N, L), 0.0), e = max(dot(N, H), 0.0), w = max(a2, 0.02), t = e * e * (w - 1.0) + 1.0; c += uFlashC[i] * (k * (0.35 + 0.65 * ao) / (d2 + uFlashP[i].w)) * (dif + Fs * min(w / (t * t), 12.0)); }
  if (pit) { gl_FragColor = vec4(min(c * uExpo, vec3(900.0)), 1.0); return; }
  vec4 ks = cloudTap(uv), cd = texture2D(uCloudD, uv); airLit = cd.g; ks = mix(vec4(0.0, 0.0, 0.0, 1.0), ks, smoothstep(cd.r * 0.7, cd.r * 1.25, s)); vec3 T, L; air(d, s, T, L);
  gl_FragColor = vec4(min(((c * T + L) * ks.a + ks.rgb) * uExpo, vec3(900.0)), dot(T, vec3(0.3333)) * ks.a);
}
// most of the picture is sky and sea: nothing at all is computed there (a branch that is really skipped, a discard alone is not)
void main() { ivec2 q = ivec2(gl_FragCoord.xy); vec4 n0 = texelFetch(uGN, q, 0); float kind = floor(n0.a * 3.0 + 0.5); if (kind > 0.5) lit(q, n0, kind); else discard; }` };

const Light = {
  // after the solid parts have been drawn: lights them, fills in sky and sea and lays the glass over it. On the simple path all that has happened already
  run(up) {
    if (R.direct) return; const gl = R.gl, G = R.G, main = G === R.main, ao = main ? GFX.ao : Math.min(GFX.ao, 1); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); R.blend(null);
    R.bindTex(19, G.B); R.bindTex(20, G.N); R.bindTex(21, G.V); R.bindTex(22, G.D); let p;
    if (ao) { p = R.use(R.P.gtao); R.bindTarget(G.a); gl.uniform4f(p.u.uAo, ao, 1.3, 0.16, R.cam.px * (G.h / R.H)); R.full(p); }
    const old = main && GFX.mirror && Post.last; p = R.use(R.P.light); R.bindTarget(G.l); R.blend('veil'); R.bindTex(23, G.a.tex[0]); if (old) R.bindTex(27, old); Shadow.tilesTo(p.u);
    gl.uniform4f(p.u.uStep, GFX.touch, ao ? 1 : 0, old ? GFX.mirror : 0, Env.volReady ? 1 : 0); if (up) gl.uniform3f(p.u.uUpA, up.x, up.y, up.z); R.full(p); R.blend(null); gl.depthMask(true);
    R.drawSky(); R.over(); R.drawPanes();
  },
};

// ---------- material maps ----------
// The aircraft come with colour pictures only. What a colour picture shows of the surface is worked out once on the graphics card, right after it
// has arrived (the files stay as they are): thin dark lines and dots are joints, rivets and hatches, so they become grooves (not those of another colour: that is paint); thin bright ones are
// worn edges; smears and stains change how rough the paint is. Out: slope (r, g), roughness (b, 0.5 = as the paint), a: below 0.5 the depth of a groove, above it bare metal.
// uKind: 0 from a colour picture, 1 from a skin (Skins: there the opacity is the depth)
SH.height = { hdr: true, lazy: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform float uKind;
float L(vec2 o) { vec4 t = textureLod(uA, vUV + o * uPxl, 0.0); return uKind > 0.5 ? 1.0 - t.a : dot(t.rgb, vec3(0.3, 0.55, 0.15)); }
vec3 C(vec2 o) { return textureLod(uA, vUV + o * uPxl, 0.0).rgb; }
float hue(vec3 c) { return max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b)); }
float W(float l) { vec4 t = textureLod(uA, vUV, l); return uKind > 0.5 ? 1.0 - t.a : dot(t.rgb, vec3(0.3, 0.55, 0.15)); }
void main() {
  float hi = 0.0, lo = 9.0, top = 0.0, deep = 0.0, worn = 0.0;
  // darker than both sides, in any of four directions, at two widths: a groove. An edge between two colours is only darker than one side
  for (int i = 0; i < 4; i++) { float a = float(i) * 0.785398; vec2 d = vec2(cos(a), sin(a)); for (int j = 0; j < 2; j++) { float r = j == 0 ? 2.4 : 4.6, p = L(d * r), m = L(-d * r); hi = max(hi, min(p, m)); lo = min(lo, max(p, m)); top = max(top, max(p, m)); } }
  // judged at five places and averaged: a slanting line two pixels wide would look like a string of beads otherwise
  for (int i = 0; i < 5; i++) { float c = L(i > 3 ? vec2(0.0) : i < 2 ? vec2(float(i) * 2.0 - 1.0, 0.0) : vec2(0.0, float(i) * 2.0 - 5.0)); deep += 0.2 * smoothstep(0.05, 0.32, (hi - c) / (hi + 0.16)); worn += 0.2 * smoothstep(0.12, 0.5, (c - lo) / (lo + 0.3)); }
  if (uKind < 0.5) deep *= smoothstep(0.13, 0.04, hue(C(vec2(0.0))) - hue((C(vec2(5.0, 0.0)) + C(vec2(-5.0, 0.0)) + C(vec2(0.0, 5.0)) + C(vec2(0.0, -5.0))) * 0.25));
  if (uKind > 0.5) worn = 0.0; worn *= smoothstep(0.99, 0.93, max(top, L(vec2(0.0))));   // pure white: the paint of an emblem, not bare metal showing through
  float mid = W(2.6) - W(6.0);
  gl_FragColor = vec4(1.0 - deep, 0.5 + clamp(-mid * 0.9, -0.3, 0.3) + deep * 0.16 - worn * 0.12, deep, worn); }` };
SH.slopes = { hdr: true, lazy: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform float uKind;
float h(float x, float y) { return textureLod(uA, vUV + vec2(x, y) * uPxl, 0.0).r; }
void main() {   // smoothed over 3 x 3 pixels, then the difference: every fetch between the pixels takes in several of them
  const float k = 1.33333; vec4 m = textureLod(uA, vUV, 0.0);
  vec2 n = vec2(h(-k, -0.5) + h(-k, 0.5) - h(k, -0.5) - h(k, 0.5), h(-0.5, -k) + h(0.5, -k) - h(-0.5, k) - h(0.5, k)) * 0.5625; n /= sqrt(1.0 + dot(n, n));
  gl_FragColor = vec4(n * 0.5 + 0.50196, m.g, 0.5 - 0.5 * m.b + 0.5 * m.a); }` };
// the grain of all surfaces: a tile that repeats without seams. Dents and waves of sheet metal, the fine texture of sprayed paint, scratches; smears that shine more or less
SH.grain = { hdr: true, lazy: true, rare: true, vs: FS_VS, fs: `varying vec2 vUV; uniform float uKind; uniform sampler2D uA; uniform vec2 uPxl;
float r1(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float white(ivec2 q) { uint h = uint(q.x + q.y * 4096); h ^= h >> 16; h *= 0x7feb352du; h ^= h >> 15; h *= 0x846ca68bu; h ^= h >> 16; return float(h >> 8) / 16777216.0; }
float n1(vec2 p, float n) { p *= n; vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec2 j = mod(i + 1.0, n); i = mod(i, n); return mix(mix(r1(i + n), r1(vec2(j.x, i.y) + n), f.x), mix(r1(vec2(i.x, j.y) + n), r1(j + n), f.x), f.y); }
void main() {
  if (uKind > 0.5) { float l = textureLod(uA, vUV - vec2(uPxl.x, 0.0), 0.0).r, r = textureLod(uA, vUV + vec2(uPxl.x, 0.0), 0.0).r, d = textureLod(uA, vUV - vec2(0.0, uPxl.y), 0.0).r, u = textureLod(uA, vUV + vec2(0.0, uPxl.y), 0.0).r; vec4 m = textureLod(uA, vUV, 0.0); gl_FragColor = vec4(clamp(vec2(l - r, d - u) * 0.5, -0.5, 0.5) + 0.50196, m.gb); return; }
  // the finest grain is random from pixel to pixel and then smoothed (in two widths): noise on a grid would show as a mesh where its cells are as small as the pixels of the screen.
  // The coarser layers lie on grids turned against each other (whole numbers, so that the tile still fits together)
  vec2 p = vUV, f = vec2(0.0); ivec2 at = ivec2(gl_FragCoord.xy), n = ivec2(1.0 / uPxl + 0.5); for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) f += (white((at + ivec2(i, j) + n) % n) - 0.5) * vec2(0.16, 0.05) * exp(-float(i * i + j * j) * vec2(0.5, 0.13));
  float wave = n1(p, 5.0) * 0.62 + n1(p + 0.37, 9.0) * 0.38, fine = f.x + f.y * 1.8, sm = n1(p + 0.13, 4.0) * 0.4 + n1(mat2(1.0, 1.0, -1.0, 1.0) * p + 0.71, 8.0) * 0.3 + n1(mat2(2.0, 1.0, -1.0, 2.0) * p + 0.53, 10.0) * 0.2 + 0.05 + f.y * 0.2, st = n1(vec2(p.x, p.y * 1.0) + 0.3 * vec2(n1(p, 3.0)), 17.0), sc = 0.0;
  for (int i = 0; i < 26; i++) { float k = float(i); vec2 c = vec2(r1(vec2(k, 1.0)), r1(vec2(k, 2.0))); float a = r1(vec2(k, 3.0)) * 6.283, l = 0.02 + 0.12 * r1(vec2(k, 4.0)); vec2 q = fract(p - c + 0.5) - 0.5, e = vec2(cos(a), sin(a)); float t = clamp(dot(q, e), -l, l); q -= e * t + vec2(-e.y, e.x) * (0.05 * t * t / l); sc = max(sc, (1.0 - abs(t) / l) * smoothstep(0.0016, 0.0003, length(q))); }
  gl_FragColor = vec4(wave * 9.0 + fine * 0.7 - sc * 1.2, 0.5 + (sm - 0.5) * 1.5 + (st - 0.5) * 0.25 + sc * 0.12, 0.5 + (sm - 0.5) * 0.9 + sc * 0.2, 1.0); }` };
const Mat = {
  flat: null, tile: null,
  init() {
    if (R.direct) return; const gl = R.gl, n = GFX.q > 1 ? 512 : 256; this.flat = R.texture({ w: 1, h: 1, data: new Uint8Array([128, 128, 128, 128]) });
    const t = R.target(n, n, { fmt: 'f16', nearest: true, repeat: true }), o = R.target(n, n, { mips: true, repeat: true }); gl.bindTexture(gl.TEXTURE_2D, o.tex[0]); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); R.blend(null); const p = R.use(R.get('grain')); gl.uniform2f(p.u.uPxl, 1 / n, 1 / n); for (let i = 0; i < 2; i++) { R.bindTarget(i ? o : t); if (i) R.bindTex(9, t.tex[0]); gl.uniform1f(p.u.uKind, i); R.full(p); }
    this.tile = o.tex[0]; R.bindTex(26, this.tile); gl.generateMipmap(gl.TEXTURE_2D); if (R.ext.aniso) gl.texParameterf(gl.TEXTURE_2D, R.ext.aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, R.maxAniso)); gl.deleteFramebuffer(o.fb); R.free(t); R.bindTarget(null); gl.enable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0);
  },
  // The material map that belongs to a colour picture of w x h pixels (with mips): half the size, that is enough for relief. Done in strips of
  // `rows` lines, one per step: models also arrive in the middle of a fight, and no picture may take noticeably longer because of that
  *steps(tex, w, h, skin, rows) {
    if (R.direct) return null; if (w < 64 || h < 64) return this.flat; const gl = R.gl, a = w >> 1, b = h >> 1, rep = !skin, T = R.target(a, b, { fmt: 'f16', repeat: rep }), o = R.target(a, b, { mips: true, repeat: rep }), t = o.tex[0];
    const done = () => { gl.bindFramebuffer(gl.FRAMEBUFFER, null); R.cur = null; gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.activeTexture(gl.TEXTURE0); };
    const strip = (name, from, to, x, y, y0, n) => { const p = R.use(R.get(name)); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); R.blend(null); gl.depthMask(false); R.bindTex(9, from); R.bindTarget(to); gl.uniform2f(p.u.uPxl, 1 / x, 1 / y); if (p.u.uKind) gl.uniform1f(p.u.uKind, skin ? 1 : 0);
      gl.enable(gl.SCISSOR_TEST); gl.scissor(0, y0, a, n); R.full(p); gl.disable(gl.SCISSOR_TEST); };
    for (let y = 0; y < b; y += rows) { strip('height', tex, T, w, h, y, rows); done(); yield; }
    for (let y = 0; y < b; y += rows * 2) { if (y) { done(); yield; } strip('slopes', T.tex[0], o, a, b, y, rows * 2); }
    R.bindTex(9, t); if (rep) gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT); gl.generateMipmap(gl.TEXTURE_2D); if (R.ext.aniso) gl.texParameterf(gl.TEXTURE_2D, R.ext.aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, R.maxAniso));
    gl.deleteFramebuffer(o.fb); R.free(T); done(); return t;
  },
  of(tex, w, h, skin) { const g = this.steps(tex, w, h, skin, h); let s = g.next(); while (!s.done) s = g.next(); return s.value; },
};
