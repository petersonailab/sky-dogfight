// ===================== WebGL renderer: context, programs, buffers, render targets, camera =====================
// WebGL2 with floating-point targets is the normal path: the scene is rendered in linear light, clouds are composited
// from their own buffer and Post turns the result into the final picture. Without WebGL2 (or with ?gl1) the same shaders
// draw straight to the screen and apply the tone curve themselves (R.direct).
// Shaders are written in the GLSL ES 1.00 style and adapted to 3.00 by the header below.
const GLSL_FRAG_HEAD = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
`;
const GLSL2_VS = '#version 300 es\n#define GL2 1\n#define attribute in\n#define varying out\n#define texture2D texture\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\n';
const GLSL2_FS = '#version 300 es\n#define GL2 1\n#define varying in\n#define texture2D texture\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\nprecision highp sampler3D;\nprecision highp sampler2DShadow;\nlayout(location = 0) out vec4 fragColor;\n#define gl_FragColor fragColor\n';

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
// what the air does to something seen at distance s: transmittance and added light
void air(vec3 d, float s, out vec3 T, out vec3 L) {
  T = exp(-airDepth(d, s)); vec3 F = exp(-airDepth(d, max(seaDist(d), s)));
  L = skyRad(d, 1.0) * (1.0 - T) / max(1.0 - F, vec3(1e-3));
}
vec3 aerial(vec3 c, vec3 d, float s) { vec3 T, L; air(d, s, T, L); return c * T + L; }
`;

// physically based surface lighting: sun (GGX) + sky and sea light + reflections of the surroundings
const GLSL_LIGHT = `
#ifdef HDR
uniform sampler2D uProbe;
vec2 probeUV(vec3 d) { return vec2(atan(d.z, d.x) * 0.15915494 + 0.5, asin(clamp(d.y, -1.0, 1.0)) * 0.31830989 + 0.5); }
// The last row of a blurred level is a ring of a few wide fields around the pole. Straight up and straight down (the skin of a
// wing!) a tiny change of direction would jump to the field on the other side: towards the pole, fade to the mean of the ring.
vec3 probeTap(vec3 d, float l) {
  vec2 q = probeUV(d); vec3 c = textureLod(uProbe, q, l).rgb; float k = length(d.xz) / (0.01227 * exp2(l));
  if (k < 1.0) { float v = step(0.0, d.y); c = mix((textureLod(uProbe, vec2(0.125, v), l).rgb + textureLod(uProbe, vec2(0.375, v), l).rgb + textureLod(uProbe, vec2(0.625, v), l).rgb + textureLod(uProbe, vec2(0.875, v), l).rgb) * 0.25, c, k); }
  return c;
}
vec3 envLight(vec3 n) { return probeTap(n, 5.0); }
vec3 envRefl(vec3 r, float rough) { return probeTap(r, min(rough * 6.5, 5.0)); }
#else
vec3 envLight(vec3 n) { return n.y > 0.0 ? mix(uAmbS, uAmbU, n.y) : mix(uAmbS, uAmbD + uSeaRef, -n.y); }
vec3 envRefl(vec3 r, float rough) { vec3 s = skyRad(vec3(r.x, max(r.y, 0.02), r.z), 1.0 - rough); return mix(uSeaRef + uAmbS * 0.35, s, smoothstep(-0.12 - rough * 0.4, 0.06 + rough * 0.4, r.y)); }
#endif
uniform float uSunVis; uniform vec4 uFlashP[2]; uniform vec3 uFlashC[2];
#if defined(GL2) && defined(SHADOWS)
uniform sampler2DShadow uShadow; uniform mat4 uShM; uniform float uShOn;
float sunShadow(vec3 w, vec3 n) {
  if (uShOn < 0.5) return 1.0;
  vec4 p = uShM * vec4(w + n * uShOn * 0.012, 1.0); vec3 q = p.xyz * 0.5 + 0.5;
  if (q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0 || q.z > 1.0) return 1.0;
  float px = 1.0 / float(textureSize(uShadow, 0).x), s = 0.0;
  for (int i = 0; i < 5; i++) { vec2 o = i == 0 ? vec2(0.0) : vec2(i < 3 ? 1.0 : -1.0, i == 1 || i == 3 ? 1.0 : -1.0) * 1.1; s += textureLod(uShadow, vec3(q.xy + o * px, q.z - 0.0012), 0.0); }
  return s * 0.2;
}
#else
float sunShadow(vec3 w, vec3 n) { return 1.0; }
#endif
vec3 surface(vec3 P, vec3 N, vec3 V, vec3 alb, float metal, float rough, float ao, float sh) {
  float nl = max(dot(N, uSunDir), 0.0), nv = max(dot(N, V), 0.02);
  vec3 H = normalize(uSunDir + V), f0 = mix(vec3(0.04), alb, metal), dif = alb * (1.0 - metal);
  float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0), a = max(rough * rough, 0.004), a2 = a * a, q = nh * nh * (a2 - 1.0) + 1.0, k = a * 0.5;
  vec3 F = f0 + (1.0 - f0) * pow(1.0 - vh, 5.0);
  float spec = a2 / (PI * q * q) / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k)) * 0.25;
  vec3 c = uSunCol * (uSunVis * sh * nl) * (dif * (1.0 - F) * 0.3183 + F * min(spec, 60.0));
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
// how much of something at distance s is left after the volumetric clouds in front of it
const GLSL_VEIL = `
#ifdef HDR
uniform sampler2D uCloudC; uniform sampler2D uCloudD; uniform vec2 uInvRes;
float veil(float s) { vec2 uv = gl_FragCoord.xy * uInvRes; float d = texture2D(uCloudD, uv).r; return mix(1.0, texture2D(uCloudC, uv).a, smoothstep(d * 0.75, d * 1.2, s)); }
#else
float veil(float s) { return 1.0; }
#endif
`;

const SH = {}; // name -> { vs, fs, def }: filled by the modules below, compiled in R.compile()
const UNIT = { uTex: 0, uSkyT: 1, uNoise: 2, uWave: 3, uCShadow: 4, uProbe: 5, uShadow: 6, uVol: 7, uDet: 8, uA: 9, uB: 10, uC: 11, uD: 12, uCloudC: 13, uCloudD: 14, uDecal: 15 };

const R = {
  cv: null, gl: null, ok: false, gl2: false, direct: true, dpr: 1, W: 1, H: 1, cssW: 1, cssH: 1, frame: 0, time: 0, dt: 0.016,
  P: {}, enabled: [], ext: {}, samples: 0, cur: null,
  cam: { pos: new V3(0, 100, 0), q: new Q(), fov: 66 * DEG, near: 1.5, far: 70000, view: M4.create(), proj: M4.create(), vp: M4.create(), ivp: M4.create(), px: 1, aspect: 1, ox: 0, oy: 0 },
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
    this.maxSamples = this.gl2 ? gl.getParameter(gl.MAX_SAMPLES) : 0;
    this.fsTri = this.mesh(new Float32Array([-1, -1, 3, -1, -1, 3]), 'p2');
    this.white = this.texture({ w: 1, h: 1, data: new Uint8Array([255, 255, 255, 255]) });
    if (!this.direct) { this.noCloudC = this.texture({ w: 1, h: 1, data: new Uint8Array([0, 0, 0, 255]) }); this.noCloudD = this.texture({ w: 1, h: 1, fmt: 'f16', data: new Float32Array([1e5, 0, 0, 0]) }); }
    gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
    try { this.compile(); } catch (e) { console.error(e); return false; }
    this.ok = true;
    return true;
  },
  // ---------- programs ----------
  // everything is compiled at once so the driver can work in parallel; the link result is only looked at on first use
  compile() { for (const k in SH) { if ((SH[k].hdr && this.direct) || SH[k].lazy) continue; this.P[k] = this.program(k, SH[k]); } for (const k in this.P) this.ready(this.P[k]); },
  // programs that are rarely needed are compiled on first use
  get(name) { let p = this.P[name]; if (!p) p = this.P[name] = this.program(name, SH[name]); if (!p.ready) this.ready(p); return p; },
  // starts them in the background; true once all of them are done
  prepare() { let all = true; const X = this.ext.par === undefined ? (this.ext.par = this.gl.getExtension('KHR_parallel_shader_compile')) : this.ext.par; for (const k in SH) { if (!SH[k].lazy || (SH[k].hdr && this.direct)) continue; let p = this.P[k]; if (!p) { p = this.P[k] = this.program(k, SH[k]); p.t0 = performance.now(); } if (!p.ready && (X ? !this.gl.getProgramParameter(p.p, X.COMPLETION_STATUS_KHR) : performance.now() - p.t0 < 2500)) all = false; } return all; },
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
    if (u.uVP) gl.uniformMatrix4fv(u.uVP, false, C.vp);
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
  // o: { w, h, d (3-D), fmt: rgba8 | r8 | f16, data, mips, repeat, nearest, aniso }
  texture(o) {
    const gl = this.gl, t = gl.createTexture(), T = o.d ? gl.TEXTURE_3D : gl.TEXTURE_2D; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(T, t);
    let I = gl.RGBA, F = gl.RGBA, Y = gl.UNSIGNED_BYTE, d = o.data || null;
    if (this.gl2) { if (o.fmt === 'f16') { I = gl.RGBA16F; Y = gl.HALF_FLOAT; if (d) d = toHalf(d); } else if (o.fmt === 'r8') { I = gl.R8; F = gl.RED; } else I = gl.RGBA8; }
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
  // o: { fmt: f16 | rgba8, n: colour attachments, depth, samples, nearest, mips, repeat }
  target(w, h, o = {}) {
    const gl = this.gl, t = { w, h, fb: gl.createFramebuffer(), tex: [], rb: [], ok: true, o }, n = o.n || 1, F16 = o.fmt === 'f16';
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.fb);
    for (let i = 0; i < n; i++) {
      if (o.samples) { const rb = gl.createRenderbuffer(); t.rb.push(rb); gl.bindRenderbuffer(gl.RENDERBUFFER, rb); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, o.samples, F16 ? gl.RGBA16F : gl.RGBA8, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.RENDERBUFFER, rb); }
      else { const x = this.texture({ w, h, fmt: F16 ? 'f16' : 'rgba8', nearest: o.nearest, mips: o.mips, repeat: o.repeat, clampT: true }); t.tex.push(x); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, x, 0); }
    }
    if (o.depth) { const rb = gl.createRenderbuffer(); t.rb.push(rb); gl.bindRenderbuffer(gl.RENDERBUFFER, rb);
      if (o.samples) gl.renderbufferStorageMultisample(gl.RENDERBUFFER, o.samples, gl.DEPTH_COMPONENT24, w, h); else gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb); }
    if (n > 1) gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1, gl.COLOR_ATTACHMENT2].slice(0, n));
    t.ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); this.cur = null;
    return t;
  },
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
    // the canvas itself never exceeds the display's own resolution; the scene buffer may be smaller (Post sharpens it) or larger (Post averages it)
    const dpr = Math.min(window.devicePixelRatio || 1, this.direct && !this.gl2 ? scale : Math.max(scale, 1)), cw = Math.round(cssW * dpr), ch = Math.round(cssH * dpr);
    if (this.cv.width !== cw || this.cv.height !== ch) { this.cv.width = cw; this.cv.height = ch; }
    this.W = this.gl2 ? W : cw; this.H = this.gl2 ? H : ch;
    if (this.gl2) this.sceneTargets();
  },
  sceneTargets() {
    const s = Math.min(GFX.msaa, this.maxSamples, this.W * this.H > 6.2e6 ? 2 : 8), S = this.scene;   // very large pictures: fewer samples, or the memory runs out
    if (S && S.w === this.W && S.h === this.H && this.samples === s) return;
    this.free(this.scene); this.free(this.ms); this.ms = null; this.samples = s;
    const fmt = this.noHdr ? 'rgba8' : 'f16';
    this.scene = this.target(this.W, this.H, { fmt, depth: !s });
    if (s) { this.ms = this.target(this.W, this.H, { fmt, depth: true, samples: s }); if (!this.ms.ok) { this.free(this.ms); this.ms = null; this.samples = 0; GFX.msaa = 0; GFX.fxaa = true; this.free(this.scene); this.scene = this.target(this.W, this.H, { fmt, depth: true }); } }
  },
  setCamera(asp, hpx) {   // asp, hpx: shape and height in pixels of a small picture within the picture
    const C = this.cam;
    C.aspect = asp || this.cssW / this.cssH;
    M4.persp(C.proj, C.fov, C.aspect, C.near, C.far);
    if (!asp && (C.ox || C.oy)) { C.proj[8] = -C.ox * 2 / this.cssW; C.proj[9] = C.oy * 2 / this.cssH; }
    M4.view(C.view, C.q, C.pos);
    M4.mul(C.vp, C.proj, C.view);
    M4.view(TMP_M, C.q, ZERO3); M4.mul(TMP_M2, C.proj, TMP_M);   // without the camera position (the clouds use it too)
    // the way back, from a point of the picture to a direction, written out term by term. A numerical inverse is not good enough here: far / near
    // is so large that rounding moved one side of the sky by several pixels, on and off
    const P = C.proj, V = TMP_M, I = C.ivp;
    for (let i = 0; i < 3; i++) { const x = V[i * 4] / P[0], y = V[i * 4 + 1] / P[5]; I[i] = x; I[4 + i] = y; I[8 + i] = 0; I[12 + i] = x * P[8] + y * P[9] - V[i * 4 + 2]; }
    I[3] = I[7] = 0; I[11] = 1 / P[14]; I[15] = P[10] / P[14];
    C.px = (hpx || this.H) / (2 * Math.tan(C.fov / 2));
  },
  bindScene() { this.bindTarget(this.gl2 ? this.ms || this.scene : null); if (!this.gl2) this.gl.viewport(0, 0, this.W, this.H); },
  begin() {
    const gl = this.gl; this.bindScene();
    gl.depthMask(true); gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  },
  resolve() { // multisampled scene -> texture
    if (!this.ms) return; const gl = this.gl;
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.ms.fb); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.scene.fb);
    gl.blitFramebuffer(0, 0, this.W, this.H, 0, 0, this.W, this.H, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); this.cur = null;
  },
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
const IDENT = M4.create(), TMP_M = M4.create(), TMP_M2 = M4.create(), ZERO3 = new V3();
const ONE3 = new Float32Array([1, 1, 1]);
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
