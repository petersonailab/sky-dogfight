// ===================== WebGL renderer: context, programs, buffers, render targets, camera =====================
// WebGL2 with floating-point targets is the normal path. Everything solid first writes what it is made of (colour, normal,
// roughness, metal) and how it moves into a set of buffers; one pass then lights all of it the same way (16_light.js), sky and
// sea, glass and effects follow, and Post turns the result into the final picture. All of that happens in linear light.
// Without WebGL2 (or with ?gl1) simpler shaders draw straight to the screen and apply the tone curve themselves (R.direct).
// Shaders are written in the GLSL ES 1.00 style and adapted to 3.00 by the header below.
const GLSL_FRAG_HEAD = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
`;
const GLSL2_VS = '#version 300 es\n#define GL2 1\n#define attribute in\n#define varying out\n#define texture2D texture\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\n';
const GLSL2_FS = '#version 300 es\n#define GL2 1\n#define varying in\n#define texture2D texture\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\nprecision highp sampler3D;\nprecision highp samplerCube;\nprecision highp sampler2DArray;\nprecision highp sampler2DShadow;\nlayout(location = 0) out vec4 fragColor;\n#define gl_FragColor fragColor\n';

// colour output: linear light times the exposure; alpha of the scene buffer holds the distance from the camera.
const GLSL_OUT = `
uniform float uExpo;
vec3 toneCurve(vec3 x) {
  // ACES (Hill fit): inset, curve, outset
  x = vec3(dot(x, vec3(0.59719, 0.35458, 0.04823)), dot(x, vec3(0.076, 0.90834, 0.01566)), dot(x, vec3(0.0284, 0.13383, 0.83777)));
  x = (x * (x + 0.0245786) - 0.000090537) / (x * (0.983729 * x + 0.432951) + 0.238081);
  x = vec3(dot(x, vec3(1.60475, -0.53108, -0.07367)), dot(x, vec3(-0.10208, 1.10813, -0.00605)), dot(x, vec3(-0.00327, -0.07276, 1.07602)));
  return pow(clamp(x, 0.0, 1.0), vec3(1.0 / 2.2));
}
#ifdef HDR
vec4 outSolid(vec3 c, float dist) { return vec4(min(c * uExpo, vec3(900.0)), min(dist, 60000.0)); }
vec4 outOver(vec3 c, float a) { return vec4(min(c * uExpo, vec3(900.0)) * a, a); }
vec4 outAdd(vec3 c) { return vec4(min(c * uExpo, vec3(900.0)), 0.0); }
#else
vec4 outSolid(vec3 c, float dist) { return vec4(toneCurve(c * uExpo), 1.0); }
vec4 outOver(vec3 c, float a) { return vec4(toneCurve(c * uExpo) * a, a); }
vec4 outAdd(vec3 c) { return vec4(toneCurve(c * uExpo), 0.0); }
#endif
`;

// sky, air and light: shared by everything that is lit or seen through the atmosphere
const GLSL_ENV = GLSL_OUT + `
uniform vec3 uCam; uniform vec3 uSunDir; uniform vec3 uSunCol;
uniform sampler2D uSkyT; uniform vec4 uSkyA; uniform vec2 uSunAz; uniform vec3 uMie; uniform vec3 uBR; uniform vec2 uBM;
uniform vec3 uAmbU; uniform vec3 uAmbS; uniform vec3 uAmbD; uniform vec3 uSeaRef;
const float PI = 3.14159265;
// full in-scattered light along a direction (down to the sea or out into space)
vec3 skyRad(vec3 d, float glow) {
  float e = asin(clamp(d.y, -1.0, 1.0)) + uSkyA.w;
  float v = e >= 0.0 ? 0.5 + 0.5 * sqrt(e / (1.5708 + uSkyA.w)) : 0.5 - 0.5 * sqrt(-e / (1.5708 - uSkyA.w));
  float u = sqrt(max(0.5 - 0.5 * dot(d.xz, uSunAz) / max(length(d.xz), 1e-4), 0.0));
  float U = (u * 63.0 + 0.5) / 64.0, V = (clamp(v, 0.0, 1.0) * 127.0 + 0.5) / 128.0;
  vec4 s = mix(texture2D(uSkyT, vec2(U, (uSkyA.x + V) / 3.0)), texture2D(uSkyT, vec2(U, (uSkyA.y + V) / 3.0)), uSkyA.z);
#ifndef GL2
  s *= s * 0.25;
#endif
  float ct = dot(d, uSunDir), g = 0.8, h = 1.0 + g * g - 2.0 * g * ct;
  float ph = 0.0795775 * mix(1.0, (1.0 - g * g) / (h * sqrt(h)), glow);
  return s.rgb + s.a * uMie * ph;
}
float airInt(float dy, float s, float k) { float x = s * dy * k; return exp(-max(uCam.y, 0.0) * k) * s * (abs(x) > 1e-3 ? (1.0 - exp(-x)) / x : 1.0 - 0.5 * x); }
vec3 airDepth(vec3 d, float s) { float dy = d.y + s * 5.2e-8; return uBR * airInt(dy, s, 1.25e-4) + vec3(uBM.x * airInt(dy, s, uBM.y)); }
float seaDist(vec3 d) { // distance to the (curved) sea, or far away
  const float RE = 6371000.0; float h = max(uCam.y, 0.5), b = -d.y * (RE + h), c = h * (2.0 * RE + h), q = b * b - c;
  return d.y < 0.0 && q > 0.0 ? c / (b + sqrt(q)) : 4.0e5; }
// what the air does to something seen at distance s: transmittance and added light. airLit: how much of the haze along this ray the
// sun reaches (less where clouds shade it: shafts of light and shadow); set by the shader that knows it
float airLit = 1.0;
void air(vec3 d, float s, out vec3 T, out vec3 L) {
  T = exp(-airDepth(d, s)); vec3 F = exp(-airDepth(d, max(seaDist(d), s)));
  L = skyRad(d, airLit) * (1.0 - T) / max(1.0 - F, vec3(1e-3)) * (0.3 + 0.7 * airLit);
}
vec3 aerial(vec3 c, vec3 d, float s) { vec3 T, L; air(d, s, T, L); return c * T + L; }
`;

// physically based lighting in one go, for the simple path (the normal one lights everything in SH.light): sun (GGX) + sky and sea
// light + reflections of the surroundings
const GLSL_LIGHT = `
#ifdef HDR
// light from the surroundings, photographed around the camera (Env.updateProbe): what a matt surface receives from the side n
// (divided by pi), and what a surface of the given roughness mirrors in the direction r
uniform samplerCube uEnv; uniform samplerCube uIrr;
vec3 envLight(vec3 n) { return textureLod(uIrr, n, 0.0).rgb; }
vec3 envRefl(vec3 r, float rough) { return textureLod(uEnv, r, rough * 4.0).rgb; }
#else
vec3 envLight(vec3 n) { return n.y > 0.0 ? mix(uAmbS, uAmbU, n.y) : mix(uAmbS, uAmbD + uSeaRef, -n.y); }
vec3 envRefl(vec3 r, float rough) { vec3 s = skyRad(vec3(r.x, max(r.y, 0.02), r.z), 1.0 - rough); return mix(uSeaRef + uAmbS * 0.35, s, smoothstep(-0.12 - rough * 0.4, 0.06 + rough * 0.4, r.y)); }
#endif
uniform float uSunVis; uniform vec4 uFlashP[2]; uniform vec3 uFlashC[2];
vec3 surface(vec3 P, vec3 N, vec3 V, vec3 alb, float metal, float rough, float ao) {
  float nl = max(dot(N, uSunDir), 0.0), nv = max(dot(N, V), 0.02);
  vec3 H = normalize(uSunDir + V), f0 = mix(vec3(0.04), alb, metal), dif = alb * (1.0 - metal);
  float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0), a = max(rough * rough, 0.004), a2 = a * a, q = nh * nh * (a2 - 1.0) + 1.0, k = a * 0.5;
  vec3 F = f0 + (1.0 - f0) * pow(1.0 - vh, 5.0);
  float spec = a2 / (PI * q * q) / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k)) * 0.25;
  vec3 c = uSunCol * (uSunVis * nl) * (dif * (1.0 - F) * 0.3183 + F * min(spec, 60.0));
  c += dif * envLight(N) * ao;
  vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  float a4 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; vec2 ab = vec2(-1.04, 1.04) * a4 + r.zw;
  c += envRefl(reflect(-V, N), rough) * (f0 * ab.x + ab.y) * clamp(ao * 1.25 - 0.1, 0.0, 1.0);
  for (int i = 0; i < 2; i++) { vec3 l = uFlashP[i].xyz - P; float d2 = dot(l, l); c += dif * uFlashC[i] * (max(dot(N, l) / sqrt(d2 + 0.01), 0.0) / (d2 + uFlashP[i].w)); }
  return c;
}
`;
// the cloud buffer keeps brightness compressed (x / (1 + 8 x)) so that its low resolution blends evenly at bright edges
const CLOUD_TAP = 'vec4 cloudTap(vec2 uv) { vec4 k = texture2D(uCloudC, uv); k.rgb /= max(1.0 - 8.0 * max(k.r, max(k.g, k.b)), 0.02); return k; }';
// uScr: one over the size of the picture, and the fraction of it by which the camera is offset in this frame (see R.turn).
// The clouds are kept without that offset.
const GLSL_SCR = 'uniform vec4 uScr;\nvec2 scrUV() { return gl_FragCoord.xy * uScr.xy - uScr.zw; }\n';
// how much of something at distance s is left after the volumetric clouds in front of it
const GLSL_VEIL = `
#ifdef HDR
uniform sampler2D uCloudC; uniform sampler2D uCloudD;
` + GLSL_SCR + `
float veil(float s) { vec2 uv = scrUV(); float d = texture2D(uCloudD, uv).r; return mix(1.0, texture2D(uCloudC, uv).a, smoothstep(d * 0.75, d * 1.2, s)); }
#else
float veil(float s) { return 1.0; }
#endif
`;
// Glass and effects have no motion of their own in the buffers. They say instead how much the picture may lean on the last ones where
// they are (0 = as usual, 1 = not at all: quick, bright things). a: coverage, for everything that is drawn over what lies behind
const GLSL_REACT = `
#ifdef HDR
layout(location = 1) out vec4 oReact;
void react(float k, float a) { oReact = vec4(k, 0.0, 0.0, a); }
#else
void react(float k, float a) { }
#endif
`;
// ---------- buffers of the solid parts ----------
// normals on an octahedron unfolded into a square
const GLSL_OCT = `
vec2 octEnc(vec3 n) { n /= abs(n.x) + abs(n.y) + abs(n.z); vec2 p = n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0); return p * 0.5 + 0.5; }
vec3 octDec(vec2 e) { e = e * 2.0 - 1.0; vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y)); float t = max(-n.z, 0.0); n.xy += vec2(n.x >= 0.0 ? -t : t, n.y >= 0.0 ? -t : t); return normalize(n); }
float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
`;
// what a solid thing writes: light of its own, base colour, occlusion, normal, roughness, metal, motion. kind: 1 outside, 2 cockpit; s: distance.
// The alpha of the picture is the distance too: negative for solid things, positive for sea, clouds and sky (sky: 60 km)
const GLSL_GBUF = GLSL_OCT + `
layout(location = 1) out vec4 gBase; layout(location = 2) out vec4 gNor; layout(location = 3) out vec4 gVel;
uniform float uExpo; uniform float uFrm; uniform float uLod; uniform sampler2D uDetail; varying vec4 vPrev;
` + GLSL_SCR + `
void put(float kind, float s, vec3 base, float ao, vec3 N, float rough, float metal, vec3 emi) {
  // where the normal changes from pixel to pixel the highlight would flicker: there the surface counts as rougher (Tokuyoshi, Kaplanyan)
  vec3 nx = dFdx(N), ny = dFdy(N); float a = rough * rough; a = sqrt(clamp(a * a + min(0.5 * (dot(nx, nx) + dot(ny, ny)), 0.18), 0.0, 1.0));
  float n = ign(gl_FragCoord.xy + 5.588238 * uFrm) - 0.5;
  gl_FragColor = vec4(min(emi * uExpo, vec3(900.0)), -min(s, 60000.0)); gBase = vec4(sqrt(clamp(base, 0.0, 1.0)), clamp(ao, 0.0, 1.0));
  gNor = vec4(octEnc(N) + n / 1023.0, clamp(sqrt(a), 0.03, 1.0), kind / 3.0); gVel = vec4(scrUV() - (vPrev.xy / vPrev.w * 0.5 + 0.5), metal, min(s, 60000.0));
}
// tangent frame from how the position and the map coordinates change across the pixel: right for mirrored maps, and the models
// need no extra data. n: slope of the normal map
vec3 relief(vec3 N, vec3 px, vec3 py, vec2 ux, vec2 uy, vec2 n) {
  vec3 a = cross(py, N), b = cross(N, px), T = a * ux.x + b * uy.x, B = a * ux.y + b * uy.y; float k = max(dot(T, T), dot(B, B)); if (k < 1e-24) return N;
  k = inversesqrt(k); return normalize(T * (n.x * k) + B * (n.y * k) + N * sqrt(max(1.0 - dot(n, n), 0.04)));
}
// The fine grain that every surface has (Mat.grain). The tiled map is laid on from the side the surface faces; where it lies between two sides, from
// both, blended (choosing one by turns would leave a mesh on shiny metal). p: place on the object (m), dx, dy: how it changes per pixel, k: repeats per
// metre. Out: roughness, smears (0.5 = none), d: slope as a direction on the object, for dent(). A second, much larger look, drawn out along the airflow (z), is only for shine and smears
vec4 look(vec2 u, vec2 ux, vec2 uy, vec2 f) { vec4 a = textureGrad(uDetail, u, ux, uy), b = textureGrad(uDetail, u * f + 0.37, ux * f, uy * f); return vec4(a.rg - 0.50196, (a.ba - 0.5) * 0.35 + (b.ba - 0.5) * 0.8); }
vec2 grain(vec3 p, vec3 dx, vec3 dy, float k, out vec3 d) {
  vec3 w = abs(cross(dx, dy)); w /= max(w.x + w.y + w.z, 1e-20); w *= w; w *= w; w = max(w / max(w.x + w.y + w.z, 1e-20) - 0.05, 0.0); w /= max(w.x + w.y + w.z, 1e-20); p *= k; dx *= k; dy *= k; d = vec3(0.0); vec2 s = vec2(0.5);
  if (w.x > 0.0) { vec4 a = look(p.zy, dx.zy, dy.zy, vec2(0.09, 0.25)) * w.x; d.zy += a.rg; s += a.ba; }
  if (w.y > 0.0) { vec4 a = look(p.xz, dx.xz, dy.xz, vec2(0.25, 0.09)) * w.y; d.xz += a.rg; s += a.ba; }
  if (w.z > 0.0) { vec4 a = look(p.xy, dx.xy, dy.xy, vec2(0.25)) * w.z; d.xy += a.rg; s += a.ba; }
  return s;
}
// the normal N of the picture's space, tilted by a slope that is given on the object
vec3 dent(vec3 N, vec3 px, vec3 py, vec3 dx, vec3 dy, vec3 d) { vec3 c = cross(px, py); return normalize(N + (cross(py, N) * dot(dx, d) + cross(N, px) * dot(dy, d)) / max(dot(N, c), max(0.2 * length(c), 1e-20))); }
`;

// ---------- places from depths ----------
// uDep: the two terms of the projection for the distance, for the world and for the cockpit (first fiftieth of the depth range)
const GLSL_DEPTH = `
uniform sampler2D uGD; uniform vec4 uDep; uniform mat4 uIVP;
float viewZ(float z) { return z < 0.02 ? uDep.w / (z * 100.0 - 1.0 + uDep.z) : uDep.y / ((z - 0.02) * 2.0408163 - 1.0 + uDep.x); }
// from the camera through the point uv of the picture (0..1), as far as one metre straight ahead
vec3 rayOf(vec2 uv) { vec2 n = uv * 2.0 - 1.0; return uIVP[0].xyz * n.x + uIVP[1].xyz * n.y + uIVP[3].xyz; }
`;
// ---------- sun shadows of the aircraft ----------
// Up to four tiles of the shadow map, each fitted to one aircraft. uShT: from a place (relative to the camera) into the tile (0..1 across, and the
// depth away from the sun); uShI: corner of the tile in the map, radius (m), kind (1 outside, 2 the own cockpit); uShP: one texel, samples, how
// fast a shadow gets wider and softer with the distance from what throws it (the sun is a disc, not a point)
const GLSL_TILES = `
uniform sampler2DShadow uShadow; uniform sampler2D uShRaw; uniform mat4 uShT[4]; uniform vec4 uShI[4]; uniform int uShN; uniform vec4 uShP;
vec2 spiral(int i, float n, float turn) { float r = sqrt((float(i) + 0.5) / n), a = float(i) * 2.39996323 + turn; return r * vec2(cos(a), sin(a)); }
vec2 inTile(int t, vec2 l) { return uShI[t].xy + clamp(l, uShP.x, 1.0 - uShP.x) * 0.5; }
float tileSun(int t, vec3 P, vec3 N, float turn) {
  float px = uShP.x; vec3 q = (uShT[t] * vec4(P + N * (uShI[t].z * px * 2.4), 1.0)).xyz; float wide = uShP.z * max(q.z, 0.0);
  if (q.z < 0.0 || min(q.x, q.y) < -wide || max(q.x, q.y) > 1.0 + wide) return 1.0;
  // the surface is not at right angles to the light: every sample is compared with the depth the surface has there
  vec3 a = mat3(uShT[t]) * N; vec2 g = clamp(-0.25 * a.xy / min(a.z, -1e-5), -2.5, 2.5); float z = min(q.z, 1.0), b = px * 0.7 * (1.0 + abs(g.x) + abs(g.y)), R = clamp(wide, px * 2.0, 0.3), n = 5.0;
  if (uShP.y > 0.5) { // how far away is what is in the way? Mostly looked for close by, and what is further aside than the sun is wide does not count: thin things found only now and then would leave speckles
    float zs = 0.0, c = 0.0; for (int i = 0; i < 8; i++) { vec2 o = spiral(i, 8.0, turn); float l = dot(o, o); o *= l * sqrt(l) * R; float d = textureLod(uShRaw, inTile(t, q.xy + o), 0.0).r; if (d < z + dot(o, g) - b && l * l * R < uShP.z * (q.z - d) + px * 3.2) { zs += d; c += 1.0; } }
    if (c < 0.5) return 1.0; n = uShP.y; R = clamp(uShP.z * (q.z - zs / c), px * 1.8, R);   // (never narrower than that: the steps of the shadow picture would show as teeth)
  } else R = px * 1.4;
  float s = 0.0; for (int i = 0; i < 16; i++) { if (float(i) >= n) break; vec2 o = spiral(i, n, turn + 1.3) * R; s += textureLod(uShadow, vec3(inTile(t, q.xy + o), z + dot(o, g) - b), 0.0); }
  float thin = min(0.3 / max(wide, 0.3), 1.0); return mix(1.0, s / n, thin * thin);
}
// kind: 1 outside, 2 cockpit
float tilesSun(float kind, vec3 P, vec3 N, float turn) { float s = 1.0; for (int i = 0; i < 4; i++) { if (i >= uShN) break; if (abs(uShI[i].w - kind) < 0.5) s = min(s, tileSun(i, P, N, turn)); } return s; }
`;

const SH = {}; // name -> { vs, fs, def }: filled by the modules below, compiled in R.compile()
const UNIT = { uTex: 0, uSkyT: 1, uNoise: 2, uWave: 3, uCShadow: 4, uShadow: 6, uVol: 7, uDet: 8, uA: 9, uB: 10, uC: 11, uD: 12, uCloudC: 13, uCloudD: 14, uDecal: 15,
  uEnv: 16, uIrr: 17, uLut: 18, uGB: 19, uGN: 20, uGV: 21, uGD: 22, uAOt: 23, uShRaw: 24, uMatT: 25, uDetail: 26, uHist: 27, uGrade: 28, uRe: 29, uExpT: 30 };

const R = {
  cv: null, gl: null, ok: false, gl2: false, direct: true, dpr: 1, W: 1, H: 1, cssW: 1, cssH: 1, frame: 0, time: 0, dt: 0.016,
  P: {}, enabled: [], ext: {}, cur: null,
  cam: { pos: new V3(0, 100, 0), q: new Q(), fov: 66 * DEG, near: 1.5, far: 70000, view: M4.create(), proj: M4.create(), vp: M4.create(), ivp: M4.create(), px: 1, aspect: 1, ox: 0, oy: 0,
    vpj: M4.create(), vr: M4.create(), vrj: M4.create() },   // vpj: vp with the sub-pixel offset of this frame; vr, vrj: the same two without the position of the camera
  prev: { m: M4.create(), p: new V3(), ok: false }, tick: 0, jx: 0, jy: 0, jit: [0, 0], fresh: false, mot: M4.create(),
  init(cv) {
    this.cv = cv;
    // the graphics driver was reset (common on phones after switching apps): start over
    cv.addEventListener('webglcontextlost', e => { e.preventDefault(); this.lost = true; const again = () => { if (!document.hidden) location.reload(); }; if (document.hidden) document.addEventListener('visibilitychange', again); else setTimeout(again, 600); });
    let gl1 = false; try { gl1 = new URLSearchParams(location.search).has('gl1'); } catch (e) { /* ignore */ }
    const o = { alpha: false, stencil: false, premultipliedAlpha: true, powerPreference: 'high-performance' };
    let gl = gl1 ? null : cv.getContext('webgl2', Object.assign({ antialias: false, depth: false }, o));
    if (gl) {
      const X = this.ext; X.cbf = gl.getExtension('EXT_color_buffer_float'); X.cbh = X.cbf || gl.getExtension('EXT_color_buffer_half_float');
      gl.getExtension('OES_texture_float_linear');
      this.gl = gl; this.gl2 = true; this.direct = false;
      if (X.cbh) { const t = this.target(4, 4, { fmt: 'f16' }); if (!t.ok) this.direct = true; this.free(t); } else this.direct = true;
      if (this.direct) this.noHdr = true; // WebGL2 without float targets: 8-bit scene buffer, shaders apply the tone curve
    } else {
      gl = cv.getContext('webgl', Object.assign({ antialias: true, depth: true }, o)) || cv.getContext('experimental-webgl', o);
      if (!gl) return false;
      this.gl = gl; this.gl2 = false; this.direct = true;
      this.ext.inst = gl.getExtension('ANGLE_instanced_arrays'); this.ext.deriv = gl.getExtension('OES_standard_derivatives');
    }
    const A = this.ext.aniso = gl.getExtension('EXT_texture_filter_anisotropic') || gl.getExtension('WEBKIT_EXT_texture_filter_anisotropic');
    this.maxAniso = A ? Math.min(16, gl.getParameter(A.MAX_TEXTURE_MAX_ANISOTROPY_EXT) || 1) : 1;
    this.fsTri = this.mesh(new Float32Array([-1, -1, 3, -1, -1, 3]), 'p2');
    this.white = this.texture({ w: 1, h: 1, data: new Uint8Array([255, 255, 255, 255]) });
    if (!this.direct) { this.noCloudC = this.texture({ w: 1, h: 1, data: new Uint8Array([0, 0, 0, 255]) }); this.noCloudD = this.texture({ w: 1, h: 1, fmt: 'f16', data: new Float32Array([1e5, 1, 0, 0]) }); this.rawShadow(); }
    gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
    try { this.compile(); } catch (e) { console.error(e); return false; }
    this.ok = true;
    return true;
  },
  // ---------- programs ----------
  // everything is compiled at once so the driver can work in parallel; the link result is only looked at on first use
  skip(S) { return this.direct ? S.hdr : S.ldr; },   // hdr, ldr: only used on the normal path / on the simple one
  compile() { for (const k in SH) { if (this.skip(SH[k]) || SH[k].lazy) continue; this.P[k] = this.program(k, SH[k]); } for (const k in this.P) this.ready(this.P[k]); },
  // programs that are rarely needed are compiled on first use
  get(name) { let p = this.P[name]; if (!p) p = this.P[name] = this.program(name, SH[name]); if (!p.ready) this.ready(p); return p; },
  // starts them in the background; true once all of them are done
  prepare() { let all = true; const X = this.ext.par === undefined ? (this.ext.par = this.gl.getExtension('KHR_parallel_shader_compile')) : this.ext.par; for (const k in SH) { if (!SH[k].lazy || this.skip(SH[k]) || SH[k].rare) continue; let p = this.P[k]; if (!p) { p = this.P[k] = this.program(k, SH[k]); p.t0 = performance.now(); } if (!p.ready && (X ? !this.gl.getProgramParameter(p.p, X.COMPLETION_STATUS_KHR) : performance.now() - p.t0 < 2500)) all = false; } return all; },
  program(name, S) {
    const gl = this.gl, def = (this.direct ? '' : '#define HDR 1\n') + (S.def || '');
    const mk = (type, src) => { const s = gl.createShader(type), vs = type === gl.VERTEX_SHADER;
      const head = this.gl2 ? (vs ? GLSL2_VS : GLSL2_FS) : (vs ? '' : (this.ext.deriv ? '#extension GL_OES_standard_derivatives : enable\n#define DERIV 1\n' : '') + GLSL_FRAG_HEAD);
      gl.shaderSource(s, head + (this.gl2 && !vs ? '#define DERIV 1\n' : '') + def + src); gl.compileShader(s); return s; };
    const p = gl.createProgram(), v = mk(gl.VERTEX_SHADER, S.vs), f = mk(gl.FRAGMENT_SHADER, S.fs);
    gl.attachShader(p, v); gl.attachShader(p, f); gl.linkProgram(p);
    return { name, p, v, f, a: {}, u: {}, frame: -1, ready: false };
  },
  ready(prog) {
    const gl = this.gl, p = prog.p; if (prog.ready) return true;
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('shader ' + prog.name + ': ' + (gl.getShaderInfoLog(prog.v) || '') + (gl.getShaderInfoLog(prog.f) || '') + (gl.getProgramInfoLog(p) || ''));
    const na = gl.getProgramParameter(p, gl.ACTIVE_ATTRIBUTES);
    for (let i = 0; i < na; i++) { const info = gl.getActiveAttrib(p, i); prog.a[info.name] = gl.getAttribLocation(p, info.name); }
    const nu = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); gl.useProgram(p);
    for (let i = 0; i < nu; i++) { const info = gl.getActiveUniform(p, i), n = info.name.replace(/\[0\]$/, ''), l = gl.getUniformLocation(p, info.name); prog.u[n] = l; if (UNIT[n] !== undefined) gl.uniform1i(l, UNIT[n]); }
    prog.ready = true; return true;
  },
  use(prog) {
    const gl = this.gl, u = prog.u, C = this.cam;
    gl.useProgram(prog.p);
    if (prog.frame === this.frame) return prog;
    prog.frame = this.frame;
    if (u.uVP) gl.uniformMatrix4fv(u.uVP, false, C.vpj);
    if (u.uVR) gl.uniformMatrix4fv(u.uVR, false, C.vrj);
    if (u.uVU) gl.uniformMatrix4fv(u.uVU, false, C.vr);
    if (u.uPV) gl.uniformMatrix4fv(u.uPV, false, this.prev.m);
    if (u.uMv) gl.uniform3f(u.uMv, C.pos.x - this.prev.p.x, C.pos.y - this.prev.p.y, C.pos.z - this.prev.p.z);
    if (u.uJt) gl.uniform2f(u.uJt, this.jx, this.jy);
    if (u.uScr) gl.uniform4f(u.uScr, 1 / this.G.w, 1 / this.G.h, this.jx * 0.5, this.jy * 0.5);
    if (u.uDep) gl.uniform4f(u.uDep, C.proj[10], C.proj[14], PIT[0], PIT[1]);
    if (u.uFrm) gl.uniform1f(u.uFrm, GFX.taa ? this.tick & 63 : 0);
    if (u.uLod) gl.uniform1f(u.uLod, GFX.taa ? Math.log2(this.W / this.cv.width) - 0.6 : 0);   // the pictures over time show finer patterns than a single one
    if (u.uIVP) gl.uniformMatrix4fv(u.uIVP, false, C.ivp);
    if (u.uCam) gl.uniform3f(u.uCam, C.pos.x, C.pos.y, C.pos.z);
    if (u.uCamV) gl.uniform3f(u.uCamV, C.pos.x, C.pos.y, C.pos.z);
    if (u.uTime) gl.uniform1f(u.uTime, this.time);
    if (u.uPx) gl.uniform1f(u.uPx, C.px);
    if (u.uInvRes) gl.uniform2f(u.uInvRes, 1 / this.W, 1 / this.H);
    Env.uniforms(u);
    return prog;
  },
  bindTex(unit, tex, kind) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(kind || gl.TEXTURE_2D, tex); },
  // ---------- textures ----------
  // o: { w, h, d (3-D), fmt: rgba8 | r8 | f16 | g16 (two half floats) | n10 (10 bits, 2 for alpha) | d24 (depth), data, mips, repeat, nearest, aniso }
  texture(o) {
    const gl = this.gl, t = gl.createTexture(), T = o.d ? gl.TEXTURE_3D : gl.TEXTURE_2D; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(T, t);
    let I = gl.RGBA, F = gl.RGBA, Y = gl.UNSIGNED_BYTE, d = o.data || null;
    if (this.gl2) { if (o.fmt === 'f16') { I = gl.RGBA16F; Y = gl.HALF_FLOAT; if (d) d = toHalf(d); } else if (o.fmt === 'r8') { I = gl.R8; F = gl.RED; } else if (o.fmt === 'g16') { I = gl.RG16F; F = gl.RG; Y = gl.HALF_FLOAT; } else if (o.fmt === 'n10') { I = gl.RGB10_A2; Y = gl.UNSIGNED_INT_2_10_10_10_REV; } else if (o.fmt === 'd24') { I = gl.DEPTH_COMPONENT24; F = gl.DEPTH_COMPONENT; Y = gl.UNSIGNED_INT; } else I = gl.RGBA8; }
    else if (o.fmt === 'r8') I = F = gl.LUMINANCE;
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    if (o.d) gl.texImage3D(T, 0, I, o.w, o.h, o.d, 0, F, Y, d); else gl.texImage2D(T, 0, I, o.w, o.h, 0, F, Y, d);
    const wrap = o.repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE, mag = o.nearest ? gl.NEAREST : gl.LINEAR;
    gl.texParameteri(T, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(T, gl.TEXTURE_WRAP_T, o.clampT ? gl.CLAMP_TO_EDGE : wrap); if (o.d) gl.texParameteri(T, gl.TEXTURE_WRAP_R, wrap);
    gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, mag); gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, o.mips ? gl.LINEAR_MIPMAP_LINEAR : mag);
    if (o.mips) gl.generateMipmap(T);
    if (o.aniso && this.ext.aniso && !o.d) gl.texParameterf(T, this.ext.aniso.TEXTURE_MAX_ANISOTROPY_EXT, this.maxAniso);
    return t;
  },
  // ---------- render targets ----------
  // o: { fmt: f16 | g16 | rgba8 | r8, n: colour attachments, depth, nearest, mips, repeat }
  target(w, h, o = {}) {
    const gl = this.gl, t = { w, h, fb: gl.createFramebuffer(), tex: [], rb: [], ok: true, o }, n = o.n || 1;
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.fb);
    for (let i = 0; i < n; i++) { const x = this.texture({ w, h, fmt: o.fmt || 'rgba8', nearest: o.nearest, mips: o.mips, repeat: o.repeat, clampT: true }); t.tex.push(x); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, x, 0); }
    if (o.depth) { const rb = gl.createRenderbuffer(); t.rb.push(rb); gl.bindRenderbuffer(gl.RENDERBUFFER, rb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb); }
    if (n > 1) gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1, gl.COLOR_ATTACHMENT2].slice(0, n));
    t.ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); this.cur = null;
    return t;
  },
  // a framebuffer made of textures that exist already
  frameOf(w, h, tex, depth) {
    const gl = this.gl, t = { w, h, fb: gl.createFramebuffer(), tex, rb: [], ok: true }; gl.bindFramebuffer(gl.FRAMEBUFFER, t.fb);
    tex.forEach((x, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, x, 0)); if (depth) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, depth, 0);
    gl.drawBuffers(tex.map((x, i) => gl.COLOR_ATTACHMENT0 + i)); t.ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; gl.bindFramebuffer(gl.FRAMEBUFFER, null); this.cur = null; return t;
  },
  // The buffers of one picture. S: light (alpha: distance from the camera); B: base colour (square root) and occlusion; N: normal, roughness,
  // kind (0 nothing, 1 outside, 2 cockpit); V: motion since the last picture, metal; D: depth; X: how far not to trust earlier pictures.
  // Framebuffers on top of them: g the solid parts, l lighting, s sky and sea, f glass and effects, c only S with depth
  buffers(w, h) {
    const T = (fmt, nearest = true) => this.texture({ w, h, fmt, nearest, clampT: true }), G = { w, h, S: T('f16', false), B: T('rgba8'), N: T('n10'), V: T('f16'), D: T('d24'), X: T('r8') };
    G.g = this.frameOf(w, h, [G.S, G.B, G.N, G.V], G.D); G.l = this.frameOf(w, h, [G.S]); G.s = this.frameOf(w, h, [G.S, G.V], G.D); G.f = this.frameOf(w, h, [G.S, G.X], G.D); G.c = this.frameOf(w, h, [G.S], G.D);
    const a = Math.max(1, w >> 1), b = Math.max(1, h >> 1); G.a = this.target(a, b, { fmt: 'g16', nearest: true }); G.ok = G.g.ok && G.s.ok && G.f.ok && G.a.ok; return G;
  },
  dropBuffers(G) { if (!G) return; const gl = this.gl; for (const k of ['S', 'B', 'N', 'V', 'D', 'X']) gl.deleteTexture(G[k]); for (const k of ['g', 'l', 's', 'f', 'c']) gl.deleteFramebuffer(G[k].fb); this.free(G.a); },
  // the shadow map is read in two ways: compared (soft edges for free) and as plain depths (how far away is what throws the shadow)
  rawShadow() { const gl = this.gl, s = gl.createSampler(); for (const [k, v] of [[gl.TEXTURE_COMPARE_MODE, gl.NONE], [gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.samplerParameteri(s, k, v); gl.bindSampler(UNIT.uShRaw, s); },
  free(t) { if (!t) return null; const gl = this.gl; for (const x of t.tex) gl.deleteTexture(x); for (const r of t.rb) gl.deleteRenderbuffer(r); gl.deleteFramebuffer(t.fb); return null; },
  bindTarget(t) { const gl = this.gl; this.cur = t; gl.bindFramebuffer(gl.FRAMEBUFFER, t ? t.fb : null); if (t) gl.viewport(0, 0, t.w, t.h); else gl.viewport(0, 0, this.cv.width, this.cv.height); },
  // ---------- vertex data ----------
  // layouts: [name, size] pairs
  LAY: {
    lit: [['aPos', 3], ['aNor', 3], ['aCol', 3]],
    plane: [['aPos', 3], ['aNor', 3], ['aInfo', 3]],
    p2: [['aPos', 2]],
    p3: [['aPos', 3]],
    cock: [['aPos', 3], ['aNor', 3], ['aUV', 2], ['aMat', 1]],
    fx: [['aPos', 3], ['aCol', 4], ['aUV', 2]],
    trail: [['aPos', 3], ['aDir', 3], ['aInfo', 4], ['aCol', 4]],
  },
  mesh(data, lay, dynamic) {
    const gl = this.gl, L = this.LAY[lay];
    const stride = L.reduce((s, a) => s + a[1], 0);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, data, dynamic ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW);
    return { buf, n: data.length / stride, lay: L, stride, cap: data.length };
  },
  update(mesh, data, count) {
    const gl = this.gl;
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.buf);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, count < data.length ? data.subarray(0, count) : data);
    mesh.n = count / mesh.stride;
  },
  attribs(used) { const gl = this.gl; for (const l of this.enabled) if (used.indexOf(l) < 0) gl.disableVertexAttribArray(l); this.enabled = used; },
  bind(prog, mesh) {
    const gl = this.gl;
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.buf);
    const used = [];
    let off = 0;
    for (const [name, size] of mesh.lay) {
      const loc = prog.a[name];
      if (loc !== undefined && loc >= 0) {
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, size, gl.FLOAT, false, mesh.stride * 4, off * 4);
        used.push(loc);
      }
      off += size;
    }
    this.attribs(used);
  },
  divisor(loc, n) { if (this.gl2) this.gl.vertexAttribDivisor(loc, n); else if (this.ext.inst) this.ext.inst.vertexAttribDivisorANGLE(loc, n); },
  drawInstanced(mode, first, count, n) { if (this.gl2) this.gl.drawArraysInstanced(mode, first, count, n); else if (this.ext.inst) this.ext.inst.drawArraysInstancedANGLE(mode, first, count, n); },
  full(prog) { const gl = this.gl; this.bind(prog, this.fsTri); gl.drawArrays(gl.TRIANGLES, 0, 3); },
  // blending keeps the destination alpha: in the scene buffer it is the distance, not coverage
  blend(m) {
    const gl = this.gl; if (!m) { gl.disable(gl.BLEND); return; }
    gl.enable(gl.BLEND);
    if (m === 'add') gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ZERO, gl.ONE);
    else if (m === 'veil') gl.blendFuncSeparate(gl.ONE, gl.SRC_ALPHA, gl.ZERO, gl.ONE);
    else if (m === 'plain') gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    else gl.blendFuncSeparate(gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE);
  },
  // ---------- frame ----------
  resize(scale) {
    const cssW = Math.max(1, window.innerWidth), cssH = Math.max(1, window.innerHeight);
    const W = Math.max(16, Math.round(cssW * scale)), H = Math.max(16, Math.round(cssH * scale));
    this.cssW = cssW; this.cssH = cssH; this.dpr = scale;
    // the canvas keeps the resolution of the quality level; what is drawn per frame may be smaller, the pictures over time add up to the full one
    const dpr = this.direct ? Math.min(window.devicePixelRatio || 1, this.gl2 ? Math.max(scale, 1) : scale) : GFX.sharp(), cw = Math.max(1, Math.round(cssW * dpr)), ch = Math.max(1, Math.round(cssH * dpr));
    if (this.cv.width !== cw || this.cv.height !== ch) { this.cv.width = cw; this.cv.height = ch; }
    this.W = this.gl2 ? W : cw; this.H = this.gl2 ? H : ch;
    if (this.gl2) this.sceneTargets();
  },
  sceneTargets() {
    const S = this.scene; if (S && S.w === this.W && S.h === this.H) return;
    if (this.direct) { this.free(S); this.scene = this.target(this.W, this.H, { fmt: 'rgba8', depth: true }); this.G = this.scene; return; }
    this.dropBuffers(this.main); this.main = this.G = this.buffers(this.W, this.H); this.scene = this.main.c;
  },
  // A new picture begins. The camera is offset by a different fraction of a pixel every time (Halton), so that the pictures over time
  // see everything between the pixels as well: Post.taa puts them together
  turn() {
    this.tick++; this.fresh = true; const J = this.jit; J[0] = J[1] = 0; if (!GFX.taa || this.direct) return;
    const n = clamp(Math.round(8 * (this.cv.width / this.W) ** 2), 8, 32), i = this.tick % n + 1, h = b => { let f = 1, r = 0, k = i; while (k > 0) { f /= b; r += f * (k % b); k = Math.floor(k / b); } return r; };
    J[0] = (h(2) - 0.5) * 2 / this.W; J[1] = (h(3) - 0.5) * 2 / this.H;
  },
  // Motion of a rigid body between the last picture and this one, as a matrix from here (relative to the camera) to the last picture.
  // o: who it is (remembers where it was); everything drawn until the next call belongs to it
  motion(o, q, p) {
    const h = o.track || (o.track = { q: new Q(), p: new V3(), q0: new Q(), p0: new V3(), t: -9 });
    if (h.t !== this.tick) { const on = h.t === this.tick - 1 && h.p.dist(p) < 200; h.q0.copy(on ? h.q : q); h.p0.copy(on ? h.p : p); h.q.copy(q); h.p.copy(p); h.t = this.tick; }
    const C = this.cam.pos, L = this.prev.p, r = MOQ.copy(h.q).conj().premul(h.q0), t = MOV.set(C.x - h.p.x, C.y - h.p.y, C.z - h.p.z).rot(r); t.x += h.p0.x - L.x; t.y += h.p0.y - L.y; t.z += h.p0.z - L.z;
    M4.fromQP(MOM, r, t); M4.mul(this.mot, this.prev.m, MOM);
  },
  setCamera(asp, hpx) {   // asp, hpx: shape and height in pixels of a small picture within the picture
    const C = this.cam;
    C.aspect = asp || this.cssW / this.cssH;
    M4.persp(C.proj, C.fov, C.aspect, C.near, C.far);
    if (!asp && (C.ox || C.oy)) { C.proj[8] = -C.ox * 2 / this.cssW; C.proj[9] = C.oy * 2 / this.cssH; }
    M4.view(C.view, C.q, C.pos);
    M4.mul(C.vp, C.proj, C.view);
    M4.view(TMP_M, C.q, ZERO3); M4.mul(TMP_M2, C.proj, TMP_M);   // without the camera position (the clouds use it too)
    this.jx = asp ? 0 : this.jit[0]; this.jy = asp ? 0 : this.jit[1]; C.vpj.set(C.vp); C.vr.set(TMP_M2); C.vrj.set(TMP_M2); this.nudge(C.vpj); this.nudge(C.vrj);
    if (this.fresh && !asp) { // the first camera of this picture: a jump of the view (new aircraft, other view) is a cut, not a movement
      this.fresh = false; const L = this.prev, a = TMP_M2, b = L.m; if (!L.ok || L.p.dist(C.pos) > 120 || a[3] * b[3] + a[7] * b[7] + a[11] * b[11] < 0.8) { L.m.set(TMP_M2); L.p.copy(C.pos); L.cut = true; } else L.cut = false; }
    // the way back, from a point of the picture to a direction, written out term by term. A numerical inverse is not good enough here: far / near
    // is so large that rounding moved one side of the sky by several pixels, on and off
    const P = C.proj, V = TMP_M, I = C.ivp;
    for (let i = 0; i < 3; i++) { const x = V[i * 4] / P[0], y = V[i * 4 + 1] / P[5]; I[i] = x; I[4 + i] = y; I[8 + i] = 0; I[12 + i] = x * P[8] + y * P[9] - V[i * 4 + 2]; }
    I[3] = I[7] = 0; I[11] = 1 / P[14]; I[15] = P[10] / P[14];
    C.px = (hpx || this.H) / (2 * Math.tan(C.fov / 2));
  },
  // shifts a projection by the offset of this frame
  nudge(m) { for (let c = 0; c < 16; c += 4) { m[c] += this.jx * m[c + 3]; m[c + 1] += this.jy * m[c + 3]; } return m; },
  // remembers this picture's camera for the next one
  keep() { const L = this.prev; L.m.set(this.cam.vr); L.p.copy(this.cam.pos); L.ok = true; },
  bindScene() { this.bindTarget(this.gl2 ? this.scene : null); if (!this.gl2) this.gl.viewport(0, 0, this.W, this.H); },
  // solid things: into the buffers of the picture. The first fiftieth of the depth range belongs to the cockpit
  begin() {
    const gl = this.gl; if (this.direct) this.bindScene(); else this.bindTarget(this.G.g);
    gl.depthRange(0.02, 1); gl.depthMask(true); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, this.direct ? 1 : 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  },
  // glass and effects over the finished picture
  over() { if (this.direct) return; const gl = this.gl; this.bindTarget(this.G.f); gl.clearBufferfv(gl.COLOR, 1, CLEAR0); gl.enable(gl.DEPTH_TEST); },
  // world -> CSS pixel coords; returns null if behind the camera
  project(p, out) {
    const m = this.cam.vp;
    const x = m[0] * p.x + m[4] * p.y + m[8] * p.z + m[12];
    const y = m[1] * p.x + m[5] * p.y + m[9] * p.z + m[13];
    const w = m[3] * p.x + m[7] * p.y + m[11] * p.z + m[15];
    out.w = w;
    if (w <= 0.01) { out.on = false; out.x = x; out.y = y; return false; }
    out.x = (x / w * 0.5 + 0.5) * this.cssW; out.y = (1 - (y / w * 0.5 + 0.5)) * this.cssH;
    out.on = out.x > -40 && out.x < this.cssW + 40 && out.y > -40 && out.y < this.cssH + 40;
    return true;
  },
  // on-screen size (px of the scene buffer) of something r metres across at p; large when the camera is right next to it
  pxSize(p, r) {
    const m = this.cam.vp, w = m[3] * p.x + m[7] * p.y + m[11] * p.z + m[15];
    return w <= 1 ? 1e4 : r * this.cam.px / w;
  },
  // sphere visibility test
  visible(p, r) {
    const m = this.cam.vp;
    const w = m[3] * p.x + m[7] * p.y + m[11] * p.z + m[15];
    if (w < -r) return false;
    const x = m[0] * p.x + m[4] * p.y + m[8] * p.z + m[12], y = m[1] * p.x + m[5] * p.y + m[9] * p.z + m[13];
    const k = r * 2.2 + Math.max(w, 0) * 0.08;
    return Math.abs(x) < w + k && Math.abs(y) < w + k;
  },
};
const IDENT = M4.create(), TMP_M = M4.create(), TMP_M2 = M4.create(), ZERO3 = new V3(), MOQ = new Q(), MOV = new V3(), MOM = M4.create();
const PIT_NEAR = 0.04, PIT_FAR = 12, PIT = [(PIT_FAR + PIT_NEAR) / (PIT_NEAR - PIT_FAR), 2 * PIT_FAR * PIT_NEAR / (PIT_NEAR - PIT_FAR)];   // the cockpit has a projection of its own
const ONE3 = new Float32Array([1, 1, 1]), CLEAR0 = new Float32Array(4);
const TINT4 = new Float32Array(4);
const BONES = 20;   // moving parts per aircraft, at most (the F-22 has the most: its bay doors); number 0 is the rigid airframe
const IDENT_BONES = (() => { const a = new Float32Array(BONES * 16); for (let i = 0; i < BONES; i++) a.set(IDENT, i * 16); return a; })();
// float array -> IEEE half floats (texture upload)
function toHalf(src) {
  const f = new Float32Array(1), u = new Uint32Array(f.buffer), out = new Uint16Array(src.length);
  for (let i = 0; i < src.length; i++) {
    f[0] = src[i]; const x = u[0], s = (x >>> 16) & 0x8000, e = ((x >>> 23) & 255) - 112;
    if (e <= 0) out[i] = e < -10 ? s : s | (((x & 0x7fffff) | 0x800000) >> (14 - e));
    else out[i] = e >= 31 ? s | 0x7bff : s | (e << 10) | ((x >>> 13) & 0x3ff);
  }
  return out;
}
