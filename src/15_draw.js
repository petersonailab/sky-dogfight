// ===================== drawing aircraft, missiles, flames =====================
// Materials are physically based. On the normal path the shaders here only say what a surface is made of (GLSL_GBUF: base colour, normal
// and roughness maps, metal, how it moved); 16_light.js then lights it together with everything else. Glass is kept until that is done and
// laid over the picture. The simple path (R.direct) lights each surface right here (GLSL_LIGHT).
const GLSL_OVER = `
#ifdef HDR
uniform sampler2D uCloudC; uniform sampler2D uCloudD;
` + GLSL_SCR + CLOUD_TAP + `
// air and clouds between the camera and a point at distance s in direction d
vec3 through(vec3 c, vec3 d, float s) { c = aerial(c, d, s); vec2 uv = scrUV(); vec4 k = cloudTap(uv); float z = texture2D(uCloudD, uv).r;
  return mix(c, c * k.a + k.rgb, smoothstep(z * 0.7, z * 1.25, s)); }
#else
vec3 through(vec3 c, vec3 d, float s) { return aerial(c, d, s); }
#endif
vec4 outPre(vec3 c, float a) {
#ifdef HDR
  return vec4(min(c * uExpo, vec3(900.0)), a);
#else
  return vec4(toneCurve(c * uExpo), a);
#endif
}
`;
const GLSL_NOISE = `
float h21(vec2 p) { p = fract(p * vec2(234.34, 435.345)); p += dot(p, p + 34.23); return fract(p.x * p.y); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), u.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), u.x), u.y); }
float fb(vec2 p) { return vn(p) * 0.55 + vn(p * 2.1 + 3.1) * 0.3 + vn(p * 4.3 + 7.7) * 0.15; }
`;
// REL: places are relative to the camera (a float is too coarse for places kilometres from the origin of the world), and vPrev is
// where the point was in the last picture (R.motion)
const GLSL_REL = `
#ifdef REL
uniform mat4 uVR; uniform mat4 uMot; varying vec4 vPrev; uniform mat4 uBonesP[${BONES}];   // hinged parts as they were in the last picture
#define uVP uVR
#else
uniform mat4 uVP;
#endif
`;
const PLANE_VS = GLSL_REL + `attribute vec3 aPos; attribute vec3 aNor; attribute vec3 aInfo; attribute float aAO;
uniform mat4 uModel; uniform mat4 uBones[${BONES}]; uniform vec2 uFired;
varying vec3 vObj; varying vec3 vObjN; varying vec3 vW; varying vec3 vN; varying vec2 vMat;
void main() {
  float sl = aInfo.z;
#ifdef REL
  vPrev = vec4(0.0, 0.0, 0.0, 1.0);
#endif
  if ((sl > 0.5 && sl < 20.5 && sl < uFired.x + 0.5) || (sl > 20.5 && sl - 20.0 < uFired.y + 0.5)) { gl_Position = vec4(0.0, 0.0, 2.0, 1.0); vObj = vec3(0.0); vObjN = vec3(0.0, 1.0, 0.0); vW = vec3(0.0); vN = vec3(0.0, 1.0, 0.0); vMat = vec2(0.0); return; }
  vec4 p = vec4(aPos, 1.0); vec4 n = vec4(aNor, 0.0);
  vec4 p0 = p; if (aInfo.y > 0.5) { mat4 B = uBones[int(aInfo.y + 0.5)]; p = B * p; n = B * n; }
  vObj = aPos; vObjN = aNor; vMat = vec2(aInfo.x, aAO);
  vec4 w = uModel * p; vW = w.xyz; vN = (uModel * n).xyz;
  gl_Position = uVP * w;
#ifdef REL
  vPrev = uMot * (aInfo.y > 0.5 ? uModel * (uBonesP[int(aInfo.y + 0.5)] * p0) : w);
#endif
}`;
// paint of the coded models: camouflage, bands, national markings
const PLANE_PAINT = `
varying vec3 vObj; varying vec3 vObjN; varying vec3 vW; varying vec3 vN; varying vec2 vMat;
uniform vec3 uTop; uniform vec3 uBot; uniform vec3 uC2; uniform vec3 uC3; uniform vec3 uRad; uniform vec3 uAccent; uniform vec3 uGlass; uniform vec3 uBandCol;
uniform vec4 uPat; uniform vec4 uBand; uniform vec2 uMetal; uniform float uFlash; uniform float uLite;
uniform vec4 uMk[4]; uniform float uMkStyle; uniform vec3 uMkC0; uniform vec3 uMkC1;
uniform sampler2D uDecal; uniform vec4 uDecM; uniform vec4 uDecS;
// national insignia painted straight onto the surface: kind 1 = wing (top and bottom, both wings, centre x,z),
// kind 2 = fuselage side (both sides, centre z,y); style 0 = plain disc (hinomaru), 1 = ROC blue sky / white sun
vec3 marks(vec3 c, vec3 p, vec3 n) {
  for (int i = 0; i < 4; i++) {
    vec4 m = uMk[i];
    if (m.w < 0.5) continue;
    vec2 d;
    if (m.w < 1.5) { if (abs(n.y) < 0.3) continue; d = vec2(abs(p.x) - m.x, p.z - m.y); }
    else { if (abs(n.x) < 0.3) continue; d = vec2(p.z - m.x, p.y - m.y); }
    float r = length(d) / m.z;
    if (r > 1.0) continue;
    if (uMkStyle < 0.5) { c = uMkC0; continue; }
    float k = abs(fract(atan(d.y, d.x) * 1.9098593 + 0.5) - 0.5) * 2.0;    // 12 sun rays: 0 on a ray's axis
    vec3 col = uMkC0;
    if (r > 0.42 && r < 0.76 && k < (0.76 - r) / 0.34) col = uMkC1;
    if (r < 0.37) col = uMkC1;
    c = col;
  }
  return c;
}
vec2 rot2(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(c * p.x - s * p.y, s * p.x + c * p.y); }
// panel joints on a grid of uneven plates: x = depth of the groove 0..1, y = shade of the plate, z = screw heads
vec3 plates(vec2 q) {
  vec2 g = vec2(0.92, 0.61); float col = floor(q.x / g.x); q.y += h21(vec2(col, 3.0)) * g.y; vec2 id = vec2(col, floor(q.y / g.y)), f = vec2(fract(q.x / g.x), fract(q.y / g.y)) * g;
  float w = h21(id + 7.7); if (w > 0.72) { float m = g.y * 0.5; id.y += f.y > m ? 0.5 : 0.0; f.y = f.y > m ? f.y - m : f.y; g.y = m; }
  float e = min(min(f.x, g.x - f.x), min(f.y, g.y - f.y)); vec2 sc = abs(fract((f.x < f.y ? f.y : f.x) / 0.055) - 0.5) * vec2(0.055); float s = smoothstep(0.006, 0.003, length(vec2(sc.x, e - 0.022)));
  return vec3(smoothstep(0.0085, 0.003, e), h21(id + 1.3), s);
}
vec3 paintCol(vec3 p, vec3 n) {
  float topw = smoothstep(0.25, 0.65, abs(n.y));
  vec2 uv = mix(vec2(p.z, p.y + abs(p.x) * 0.3), vec2(p.x, p.z), topw) * uPat.y;
  vec3 c = uTop; float pat = uPat.x;
  if (pat > 0.5 && pat < 1.5) { float v = fb(uv); c = mix(mix(uC3, uTop, smoothstep(0.385, 0.415, v)), uC2, smoothstep(0.565, 0.595, v)); }
  else if (pat > 1.5 && pat < 2.5) {
    vec2 a = rot2(uv, 0.62); vec2 b = rot2(uv, -0.95);
    float h = fract(h21(floor(a * vec2(1.0, 0.55))) + h21(floor(b * vec2(0.7, 1.0)) + 5.0));
    c = h < 0.36 ? uTop : (h < 0.7 ? uC2 : uC3);
  } else if (pat > 3.5) { float v = fb(uv * 0.8 + 1.7); c = mix(uTop, uC2, smoothstep(0.485, 0.515, v)); }
  float under = smoothstep(0.12, -0.3, n.y);
  c = mix(c, uBot, (pat > 2.5 && pat < 3.5) ? under * 0.5 : under);
  if (p.z < uPat.z) c = uRad;
  float ax = abs(p.x);
  if (uBand.z > 0.5 && p.z > uBand.x && p.z < uBand.y && ax < 0.75) c = uBandCol;
  if (uPat.w > 0.5) {
    if (ax > 2.0 && ax < 3.25) c = mod(floor((ax - 2.0) / 0.25), 2.0) < 0.5 ? vec3(0.78) : vec3(0.012);
    if (p.z > uBand.x && p.z < uBand.y && ax < 0.75) c = mod(floor((p.z - uBand.x) / 0.25), 2.0) < 0.5 ? vec3(0.78) : vec3(0.012);
  }
  return marks(c, p, n);
}
// Detailed skin drawn for this type (see Skins): upper side and lower side (one half each, mirrored), right side, left side.
// sd: 1 = read at ts (from the side), 0 = at tt (from above or below)
void sheet(vec3 p, vec3 on, out vec2 tt, out vec2 ts, out float sd) {
  bool side = abs(on.x) > 0.24 && abs(on.y) < (abs(p.x) < 0.78 ? 0.87 : 0.62); float u = (p.z - uDecM.x) * uDecM.y; sd = side ? 1.0 : 0.0;
  ts = vec2(u, 2.0 * uDecS.z + (on.x > 0.0 ? 0.0 : uDecS.w) + clamp((p.y - uDecS.x) * uDecS.y, 0.004, 0.996) * uDecS.w); tt = vec2(u, (on.y > 0.0 ? 0.0 : uDecS.z) + clamp(abs(p.x) * uDecM.z, 0.002, 0.998) * uDecS.z);
}
// every material but the paint: glass 2 (where it is not drawn as glass), nozzle 3, black holes 4 ...
void other(float m, vec3 on, out vec3 base, out float metal, out float rough) {
  metal = 0.0;
  if (m < 1.5) { base = uAccent; rough = 0.42; }
  else if (m < 2.5) { base = uGlass * 0.3; rough = 0.05; }
  else if (m < 3.5) { base = vec3(0.13, 0.125, 0.12); metal = 0.85; rough = 0.42; float r = fract(atan(on.y, on.x) * 3.1831 + 0.5); base *= 0.6 + 0.4 * smoothstep(0.03, 0.09, min(r, 1.0 - r)); }
  else if (m < 4.5) { base = vec3(0.006); rough = 0.9; }
  else if (m < 5.5) { base = vec3(0.6, 0.61, 0.59); rough = 0.4; }
  else if (m < 6.5) { base = vec3(0.17, 0.175, 0.18); rough = 0.45; metal = 0.2; }
  else if (m < 7.5) { base = vec3(0.012); rough = 0.45; }
  else if (m < 8.5) { base = vec3(0.42, 0.43, 0.42); rough = 0.28; }
  else if (m < 9.5) { base = vec3(0.06, 0.072, 0.04); rough = 0.9; }
  else { base = vec3(0.028, 0.026, 0.024); rough = 0.7; }
}
#ifdef CUT
uniform vec4 uCutS; uniform float uHull;
#endif
`;
// ---------- normal path: what the surface is made of ----------
SH.planeG = {
  hdr: true, def: '#define REL 1\n', vs: PLANE_VS,
  fs: GLSL_GBUF + GLSL_NOISE + PLANE_PAINT + `uniform sampler2D uMatT;
void main() {
  vec3 px = dFdx(vW), py = dFdy(vW), p = vObj, dx = dFdx(p), dy = dFdy(p); vec2 tt, ts; float sd; vec3 on = normalize(vObjN); sheet(p, on, tt, ts, sd);
  vec2 ax = dFdx(tt), ay = dFdy(tt), bx = dFdx(ts), by = dFdy(ts);
#ifdef CUT
  if (distance(vW, uCutS.xyz) < uCutS.w) discard;
#endif
  vec3 base; float metal = 0.0, rough = 0.5, m = vMat.x, ao = vMat.y, s = length(vW), near = smoothstep(150.0, 45.0, s); vec3 N = normalize(vN), gd; vec2 g = grain(p, dx, dy, 1.1, gd);
  if (m < 0.5) {
    base = paintCol(p, on); metal = uMetal.x; rough = 1.0 - uMetal.y;
    if (uDecM.w > 0.5) {
      vec2 u = sd > 0.5 ? ts : tt, ux = sd > 0.5 ? bx : ax, uy = sd > 0.5 ? by : ay; float sc = exp2(uLod);
      vec4 k = textureGrad(uDecal, u, ux * sc, uy * sc), t = textureGrad(uMatT, u, ux * sc, uy * sc); base = base * (1.0 - k.a) + k.rgb * k.rgb / max(k.a, 0.02);
      N = relief(N, px, py, ux, uy, (t.rg - 0.50196) * (0.55 * near)); rough += (t.b - 0.5) * 0.5; ao *= mix(1.0, min(t.a * 2.0, 1.0), 0.5);
    } else {
      vec2 q = abs(on.y) > 0.55 ? vec2(p.z, abs(p.x)) : vec2(p.z, p.y);
      vec3 k = plates(q + 40.0); base *= 1.0 + (k.y - 0.5) * 0.09 * near; base *= 1.0 - (k.x * 0.42 + k.z * 0.25) * near; rough += (k.y - 0.5) * 0.1; ao *= 1.0 - 0.5 * k.x * near;
      float dirt = fb(vec2(p.z * 0.45, abs(p.x) * 2.6 + p.y * 2.1) + 11.0); base *= 0.9 + 0.2 * dirt; rough += (dirt - 0.5) * 0.12;
    }
  } else other(m, on, base, metal, rough);
  if (m < 1.5 || m > 2.5) { N = dent(N, px, py, dx, dy, gd * (m > 3.5 && m < 4.5 ? 0.0 : 0.1) * near); rough += (g.x - 0.5) * 0.34; base *= 1.0 + (g.y - 0.5) * 0.16; }
#ifdef CUT
  base *= smoothstep(0.12, 0.17, vMat.y); if (uHull > 0.5) { base = vec3(0.007); metal = 0.0; rough = 0.95; ao = 0.5; }
#endif
  put(1.0, s, base * (1.0 - uFlash), ao, N, rough, metal, vec3(0.5, 0.35, 0.2) * uFlash);
}`,
};
// Exhaust nozzles (made by tools/hd/nozzle, fitted by tools/hd/nozzles.py). In the file the petals stand wide open; here they close by k.x (0..1).
// b: bone byte of the corner, 100 + part + 8 for the right engine; the petals 1, their seals 2, the flaps inside 3 and their seals 4 keep their width and
// go inwards along their own middle, the folded ring 5 goes in all around; 6 and 7: upper and lower flap of a flat nozzle, which also turn the jet by k.y.
// Round nozzles that swivel (Su-27) turn as a whole, with the ring 6 in front of the petals, round a point of their axis: v = up left, up right, to the right left, right
// uNoz: [0] left x, right x, y and z of the hinges; [1] how the axis leans outwards and upwards per metre, number of petals, z of the tips;
// [2] z of the hinges inside and of the throat, z of the point round which the nozzle swivels (0: it does not); [3] way of the tips and of the throat when they close: outwards, aft
const GLSL_NOZ = `uniform vec4 uNoz[4]; uniform vec4 uNozK; uniform vec4 uNozV[2];
vec3 swivel(vec3 p, float s, vec4 v, inout vec4 n) {
  float z = uNoz[2].z; if (z == 0.0) return p;
  vec3 o = vec3(mix(uNoz[0].x, uNoz[0].y, s), uNoz[0].z, z) + vec3((s * 2.0 - 1.0) * uNoz[1].x, uNoz[1].y, 0.0) * (z - uNoz[0].w), q = p - o; vec2 a = mix(v.xz, v.yw, s), c = cos(a), e = sin(a);
  q = vec3(q.x, q.y * c.x + q.z * e.x, q.z * c.x - q.y * e.x); n.xyz = vec3(n.x, n.y * c.x + n.z * e.x, n.z * c.x - n.y * e.x);
  n.xyz = vec3(n.x * c.y + n.z * e.y, n.y, n.z * c.y - n.x * e.y); return o + vec3(q.x * c.y + q.z * e.y, q.y, q.z * c.y - q.x * e.y);
}
vec3 petals(vec3 p, float b, vec2 k, vec4 v, inout vec4 n) {
  float s = step(107.5, b), c = b - 100.0 - 8.0 * s, zh = uNoz[0].w, zt = uNoz[2].y, l = uNoz[1].w - zh, u = clamp((p.z - zh) / l, 0.0, 1.05), g; vec2 d; if (c < 0.5) return p;
  if (c > 5.5 && uNoz[1].z > 1.5) return swivel(p, s, v, n);
  if (c > 5.5) { g = (uNoz[3].x * (c > 6.5 ? 1.0 : -1.0) * k.x + k.y) * 1.2121; float a = min(u, 0.35); n.z -= g * a / (0.35 * l) * n.y; return p + vec3(0.0, g * (a * a * 1.4286 + u - a), 0.0); }
  vec2 q = p.xy - vec2(mix(uNoz[0].x, uNoz[0].y, s), uNoz[0].z) - vec2((s * 2.0 - 1.0) * uNoz[1].x, uNoz[1].y) * (p.z - zh); float w = 6.2831853 / uNoz[1].z, t = atan(q.x, q.y) / w;
  t = c < 1.5 || (c > 2.5 && c < 3.5) ? floor(t) + 0.5 : c < 4.5 ? floor(t + 0.5) : t; vec2 e = vec2(sin(t * w), cos(t * w));
  if (c < 2.5) { d = uNoz[3].xy * u; g = uNoz[3].x / l; }
  else if (p.z < zt) { float m = zt - uNoz[2].x; d = uNoz[3].zw * clamp((p.z - uNoz[2].x) / m, 0.0, 1.0); g = uNoz[3].z / m; }
  else { float m = uNoz[1].w - zt; d = mix(uNoz[3].zw, uNoz[3].xy, min((p.z - zt) / m, 1.05)); g = (uNoz[3].x - uNoz[3].z) / m; }
  n.z -= g * k.x * dot(n.xy, e); return swivel(p + vec3(e * d.x, d.y) * k.x, s, v, n);
}
`;
// metal in the fire of the afterburner, from dark red to a yellowish orange. vG: how close it is to the fire (part of the model), uHeat: how hot the engine is
const GLSL_EMBER = `varying float vG; uniform float uHeat;
vec3 ember() { float x = vG * uHeat; return vec3(1.0, 0.05 + 0.2 * x, 0.006 + 0.04 * x * x) * (x * x * 0.32); }
`;
// hi-detail textured aircraft (quantised vertices: int16 position, int16 missile slot, int8 normal, uint8 bone, uint16 uv)
// bone 0 = rigid airframe; 1.. = control surfaces, swing wings, bay doors, moved by uBones like the procedural models; from 100: exhaust nozzles.
// slot from 1000: no missile but how much this corner glows in the afterburner (0..255)
const HD_VS = GLSL_REL + GLSL_NOZ + `attribute vec3 aPos; attribute float aSlot; attribute vec3 aNor; attribute float aBone; attribute vec2 aUV; attribute float aAO;
uniform mat4 uModel; uniform mat4 uBones[${BONES}]; uniform vec3 uPC; uniform vec3 uPH; uniform vec2 uUVO; uniform vec2 uUVS; uniform vec2 uFired; uniform float uPropBone;
varying vec3 vW; varying vec3 vN; varying vec2 vUV; varying vec4 vO; varying float vG;
void main() {
  float sl = aSlot; vG = max(sl - 1000.0, 0.0) / 255.0;
#ifdef REL
  vPrev = vec4(0.0, 0.0, 0.0, 1.0);
#endif
  if ((sl > 0.5 && sl < 20.5 && sl < uFired.x + 0.5) || (sl > 20.5 && sl - 20.0 < uFired.y + 0.5)) { gl_Position = vec4(0.0, 0.0, 2.0, 1.0); vW = vec3(0.0); vN = vec3(0.0, 1.0, 0.0); vUV = vec2(0.0); vO = vec4(-99.0, 0.0, 0.0, 1.0); return; }
  vec3 lp = uPC + aPos * uPH; vO = vec4(abs(aBone - uPropBone) < 0.5 ? -99.0 : lp.y, lp.x, lp.z, aAO); // propeller blades never get the fin-tip colour
  vec4 p = vec4(lp, 1.0); vec4 n = vec4(aNor, 0.0);
  vec4 p0 = p; if (aBone > 99.5) { vec4 o = n; p0.xyz = petals(lp, aBone, uNozK.zw, uNozV[1], o); p.xyz = petals(lp, aBone, uNozK.xy, uNozV[0], n); } else if (aBone > 0.5) { mat4 B = uBones[int(aBone + 0.5)]; p = B * p; n = B * n; }
  vec4 w = uModel * p; vW = w.xyz; vN = (uModel * n).xyz; vUV = uUVO + aUV * uUVS;
  gl_Position = uVP * w;
#ifdef REL
  vPrev = uMot * (aBone > 99.5 ? uModel * p0 : aBone > 0.5 ? uModel * (uBonesP[int(aBone + 0.5)] * p0) : w);
#endif
}`;
// uMat: metal, smoothness, how deep the relief of the material map is, brightness of the paint
const HD_FS = `
varying vec3 vW; varying vec3 vN; varying vec2 vUV; varying vec4 vO;
uniform sampler2D uTex; uniform float uHasTex; uniform vec4 uColor; uniform float uMode; uniform float uCut; uniform float uFlash; uniform vec4 uMat;
uniform float uAccY; uniform vec3 uAccent;
float lum(vec3 c) { return dot(c, vec3(0.3, 0.55, 0.15)); }
#ifdef CUT
uniform vec4 uCutS; uniform float uHull;
#endif
`;
SH.hdG = {
  hdr: true, def: '#define REL 1\n', vs: HD_VS,
  fs: GLSL_GBUF + HD_FS + GLSL_EMBER + `uniform sampler2D uMatT;
void main() {
  vec3 px = dFdx(vW), py = dFdy(vW), q = vec3(vO.y, vO.x, vO.z), dx = dFdx(q), dy = dFdy(q); vec2 ux = dFdx(vUV), uy = dFdy(vUV);
#ifdef CUT
  if (distance(vW, uCutS.xyz) < uCutS.w) discard;
#endif
  vec4 base = uColor, t = vec4(0.50196, 0.50196, 0.5, 0.5);
  if (uHasTex > 0.5) { base *= texture2D(uTex, vUV, uLod); t = texture2D(uMatT, vUV, uLod); }
  if (uMode > 0.5 && base.a < uCut) discard;
  float s = length(vW), l0 = lum(base.rgb), near = smoothstep(160.0, 50.0, s), metal = uMat.x, rough = 1.0 - uMat.y, ao = vO.w; vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N;
  base.rgb = pow(base.rgb, vec3(2.2)) * uMat.w; float tip = smoothstep(uAccY, uAccY + 0.03, vO.x) * 0.92; base.rgb = mix(base.rgb, uAccent * (0.6 + 0.9 * l0), tip);
  // the relief that belongs to the paintwork: panel joints, rivets, hatches; and what the surface is like there
  N = relief(N, px, py, ux, uy, (t.rg - 0.50196) * 2.0 * (uMat.z * near)); float cav = min(t.a * 2.0, 1.0), worn = max(t.a * 2.0 - 1.0, 0.0);
  rough += (t.b - 0.5) * 0.5 + (0.3 - l0) * 0.1; ao *= mix(1.0, cav, 0.65); metal = mix(metal, 0.85, worn * 0.55); rough = mix(rough, 0.36, worn * 0.5);
  // very dark parts (tyres, intakes, insides of nozzles) stay matt
  float hole = smoothstep(0.03, 0.004, lum(base.rgb)); vec3 gd; vec2 g = grain(q, dx, dy, 1.1, gd);
  N = dent(N, px, py, dx, dy, gd * (0.1 * near * (1.0 - hole))); rough += (g.x - 0.5) * 0.34 + 0.2 * hole; metal *= 1.0 - hole * 0.7; base.rgb *= 1.0 + (g.y - 0.5) * 0.14;
#ifdef CUT
  base.rgb *= smoothstep(0.12, 0.17, vO.w); if (uHull > 0.5) { base.rgb = vec3(0.007); metal = 0.0; rough = 0.95; ao = 0.5; }
#endif
  put(1.0, s, base.rgb * (1.0 - uFlash), ao, N, clamp(rough, 0.06, 1.0), metal, vec3(0.5, 0.35, 0.2) * uFlash + ember());
}`,
};
// ---------- glass ----------
// Canopies: a thin tinted sheet. It mirrors the surroundings and the sun at both faces, dims what is behind it, and carries a trace of dust that
// lights up. a0: how much the tint swallows; body: its colour
const GLASS_FS = `
#ifdef HDR
` + GLSL_TILES + `
#endif
void pane(vec3 P, vec3 N, float s, vec3 body, float a0, float flash) {
  vec3 V = -P / s; if (dot(N, V) < 0.0) N = -N; float nv = max(dot(N, V), 0.0), F = 0.04 + 0.96 * pow(1.0 - nv, 5.0); F = 2.0 * F / (1.0 + F);
  float sh = uSunVis;
#ifdef HDR
  if (uShN > 0) sh *= tilesSun(1.0, P, N, 0.0);
#endif
  vec3 H = normalize(uSunDir + V); float nh = max(dot(N, H), 0.0), nl = max(dot(N, uSunDir), 0.0);
  vec3 r = envRefl(reflect(-V, N), 0.02) * F + uSunCol * sh * (F * 60.0 * smoothstep(0.9985, 0.9998, nh) + 0.22 * pow(nh, 260.0));
  float a = clamp(a0 + F * 0.9, 0.02, 0.97); vec3 c = body * a0 * (envLight(N) + uSunCol * sh * nl * 0.3183) + r + vec3(0.0035) * (envLight(-V) + uSunCol * sh * 0.3183); c = mix(c, vec3(0.5, 0.35, 0.2) * a, flash);
  vec3 d = -V, t = through(vec3(0.0), d, s), q = through(vec3(1.0), d, s) - t; gl_FragColor = outPre(c * q + t * a, a); react(0.3 + 0.4 * F, 1.0);
}
`;
SH.planeT = {
  hdr: true, def: '#define REL 1\n', vs: PLANE_VS,
  fs: GLSL_ENV + GLSL_LIGHT + GLSL_OVER + GLSL_REACT + GLASS_FS + `varying vec3 vW; varying vec3 vN; uniform vec3 uGlass; uniform float uFlash;
#ifdef CUT
uniform vec4 uCutS;
#endif
void main() {
#ifdef CUT
  if (distance(vW, uCutS.xyz) < uCutS.w) discard;
#endif
  pane(vW, normalize(vN), length(vW), uGlass * 0.6, 0.2, uFlash); }`,
};
SH.hdT = {
  hdr: true, def: '#define REL 1\n', vs: HD_VS,
  fs: GLSL_ENV + GLSL_LIGHT + GLSL_OVER + GLSL_REACT + GLASS_FS + HD_FS + `
void main() {
#ifdef CUT
  if (distance(vW, uCutS.xyz) < uCutS.w) discard;
#endif
  // a tint colours what comes through; the sheet itself scatters hardly any light (a picture on it is paint, which does)
  vec4 b = uColor; float k = 0.28; if (uHasTex > 0.5) { b *= texture2D(uTex, vUV); k = 0.8; } pane(vW, normalize(vN), length(vW), pow(b.rgb, vec3(2.2)) * (uMat.w * k), b.a * 0.8, uFlash); }`,
};
for (const k of ['planeG', 'planeT', 'hdG', 'hdT']) SH[k + 'C'] = Object.assign({}, SH[k], { def: SH[k].def + '#define CUT 1\n', lazy: true });   // without the part around the pilot's head
// ---------- simple path: lit at once ----------
// bump mapping without tangents: heights in metres at the pixel and one pixel to the right / up. The slope is taken in the
// plane of the triangle itself, so it stays right where the smooth normal of a model leans far away from its surface.
const GLSL_BUMP = `
#ifdef DERIV
vec3 bump(vec3 P, vec3 N, float h, float hx, float hy) {
  vec3 px = dFdx(P), py = dFdy(P), c = cross(px, py);
  return normalize(N - ((hx - h) * cross(py, c) + (hy - h) * cross(c, px)) / max(dot(c, c), 1e-24)); }
#endif
`;
SH.plane = {
  ldr: true, vs: PLANE_VS,
  fs: GLSL_ENV + GLSL_LIGHT + GLSL_OVER + GLSL_NOISE + GLSL_BUMP + PLANE_PAINT + `
void main() {
#ifdef CUT
  if (distance(vW, uCutS.xyz) < uCutS.w) discard;
#endif
  vec3 base; float metal = 0.0, rough = 0.5, m = vMat.x, ao = vMat.y, s = length(vW - uCam);
  vec3 N = normalize(vN), V = (uCam - vW) / s, on = normalize(vObjN), p = vObj;
  if (m < 0.5) {
    base = paintCol(p, on); metal = uMetal.x; rough = 1.0 - uMetal.y;
    if (uDecM.w > 0.5) { // both candidates are read, then one is chosen: reading at a place that jumps from one sheet to the other would leave a line of blurred dots
      vec2 tt, ts; float sd; sheet(p, on, tt, ts, sd);
      vec4 k = mix(texture2D(uDecal, tt), texture2D(uDecal, ts), sd); base = base * (1.0 - k.a) + k.rgb * k.rgb / max(k.a, 0.02); rough += (k.a - 0.1) * 0.08;
#ifdef DERIV
      float hx = mix(texture2D(uDecal, tt + dFdx(tt)).a, texture2D(uDecal, ts + dFdx(ts)).a, sd), hy = mix(texture2D(uDecal, tt + dFdy(tt)).a, texture2D(uDecal, ts + dFdy(ts)).a, sd); if (s < 90.0) N = bump(vW, N, -k.a * 0.0022, -hx * 0.0022, -hy * 0.0022);
#endif
    } else {
      float near = smoothstep(150.0, 45.0, s); vec2 q = abs(on.y) > 0.55 ? vec2(p.z, abs(p.x)) : vec2(p.z, p.y);
      vec3 k = plates(q + 40.0); base *= 1.0 + (k.y - 0.5) * 0.09 * near; base *= 1.0 - (k.x * 0.42 + k.z * 0.25) * near; rough += (k.y - 0.5) * 0.08;
      float dirt = fb(vec2(p.z * 0.45, abs(p.x) * 2.6 + p.y * 2.1) + 11.0); base *= 0.9 + 0.2 * dirt; rough += (dirt - 0.5) * 0.12;
    }
  } else other(m, on, base, metal, rough);
  if (m > 1.5 && m < 2.5) { // canopy: coated glass over a dark cockpit
    base = uGlass; float nv = max(dot(N, V), 0.0), F = 0.045 + 0.955 * pow(1.0 - nv, 5.0); vec3 r = envRefl(reflect(-V, N), 0.02), H = normalize(uSunDir + V); float nh = max(dot(N, H), 0.0);
    vec3 c = base * 0.12 * envLight(N) * 3.0 + r * mix(vec3(1.0), 0.4 + uGlass * 4.0, 0.5) * (F * 1.5 + 0.05) + uSunCol * uSunVis * (F * 60.0 * smoothstep(0.9985, 0.9998, nh) + 0.35 * pow(nh, 260.0));
    c = mix(c, vec3(0.5, 0.35, 0.2), uFlash);
    if (uLite < 0.5) { float a = clamp(0.2 + F, 0.0, 0.95); vec3 d = -V, t = through(vec3(0.0), d, s), q = through(vec3(1.0), d, s) - t; gl_FragColor = outPre(c * q + t * a, a); return; }
    gl_FragColor = outSolid(through(c, -V, s), s); return;
  }
#ifdef CUT
  if (uHull > 0.5) { base = vec3(0.007); metal = 0.0; rough = 0.95; ao = 0.3; }
#endif
  vec3 c = surface(vW, N, V, base, metal, clamp(rough, 0.08, 0.95), ao * 1.8);
  c = mix(c, vec3(0.5, 0.35, 0.2), uFlash);
  gl_FragColor = outSolid(through(c, -V, s), s);
}`,
};
SH.hd = {
  ldr: true, vs: HD_VS,
  fs: GLSL_ENV + GLSL_LIGHT + GLSL_OVER + GLSL_NOISE + GLSL_BUMP + HD_FS + GLSL_EMBER + `
void main() {
#ifdef CUT
  if (distance(vW, uCutS.xyz) < uCutS.w) discard;
#endif
  vec4 base = uColor;
  if (uHasTex > 0.5) base *= texture2D(uTex, vUV);
  if (uMode > 0.5 && uMode < 1.5 && base.a < uCut) discard;
  float s = length(vW - uCam), l0 = lum(base.rgb), metal = uMat.x, rough = 1.0 - uMat.y;
  vec3 N = normalize(vN), V = (uCam - vW) / s; if (!gl_FrontFacing) N = -N;
#ifdef DERIV
  if (uHasTex > 0.5 && uMat.z > 0.0 && s < 120.0) { // the painted panel lines and rivets of the texture also become relief
    float k = uMat.z * 0.005 * smoothstep(120.0, 40.0, s); N = bump(vW, N, l0 * k, lum(texture2D(uTex, vUV + dFdx(vUV)).rgb) * k, lum(texture2D(uTex, vUV + dFdy(vUV)).rgb) * k); }
#endif
  base.rgb = pow(base.rgb, vec3(2.2)) * uMat.w;
  if (uMode < 1.5) { float k = smoothstep(uAccY, uAccY + 0.03, vO.x); base.rgb = mix(base.rgb, uAccent * (0.6 + 0.9 * l0), k * 0.92); }
  if (uMode > 1.5) { // glass
    float nv = max(dot(N, V), 0.0), F = 0.045 + 0.955 * pow(1.0 - nv, 5.0); vec3 H = normalize(uSunDir + V); float nh = max(dot(N, H), 0.0);
    float a = clamp(base.a * 0.8 + F, 0.06, 0.97); vec3 r = envRefl(reflect(-V, N), 0.02) * (F * 1.35 + 0.02) + uSunCol * uSunVis * (F * 60.0 * smoothstep(0.9985, 0.9998, nh) + 0.3 * pow(nh, 260.0));
    vec3 c = base.rgb * a * envLight(N) * 1.2 + r; c = mix(c, vec3(0.5, 0.35, 0.2) * a, uFlash);
    vec3 d = -V, t = through(vec3(0.0), d, s), q = through(vec3(1.0), d, s) - t; gl_FragColor = outPre(c * q + t * a, a); return;
  }
  // flat military paint, a little uneven; very dark parts (tyres, intakes, nozzle insides) stay matt, bright bare metal shines
  float n = fb(vec2(vO.z * 1.7, vO.y * 1.9 + vO.x * 2.3) + 9.0); rough = clamp(rough + (n - 0.5) * 0.16 + (0.35 - l0) * 0.1, 0.1, 0.95);
#ifdef CUT
  if (uHull > 0.5) { base.rgb = vec3(0.007); metal = 0.0; rough = 0.95; }
#endif
  vec3 c = surface(vW, N, V, base.rgb, metal, rough, vO.w * 1.8) + ember();
  c = mix(c, vec3(0.5, 0.35, 0.2), uFlash);
  gl_FragColor = outSolid(through(c, -V, s), s);
}`,
};
SH.planeC = Object.assign({}, SH.plane, { def: '#define CUT 1\n', lazy: true }); SH.hdC = Object.assign({}, SH.hd, { def: '#define CUT 1\n', lazy: true });
// depth-only versions (shadow map, ambient occlusion)
SH.planeZ = { hdr: true, vs: PLANE_VS, fs: 'varying vec2 vMat; void main() { if (vMat.x > 1.5 && vMat.x < 2.5) discard; gl_FragColor = vec4(1.0); }' };
SH.hdZ = { hdr: true, vs: HD_VS, fs: 'varying vec2 vUV; uniform sampler2D uTex; uniform float uMode; uniform float uCut; void main() { if (uMode > 1.5 || (uMode > 0.5 && texture2D(uTex, vUV).a < uCut)) discard; gl_FragColor = vec4(1.0); }' };
// one point per vertex: is it seen from direction uDir? (accumulated over many directions)
const AO_FS = 'varying vec2 vV; void main() { gl_FragColor = vec4(vV, 0.0, 1.0); }';
const AO_TAIL = `vec3 b = normalize(n.xyz); float w = max(dot(b, uDir), 0.0); vec4 q = uLVP * vec4(p.xyz + b * 0.035 + uDir * 0.01, 1.0); vec3 t = q.xyz * 0.5 + 0.5; float v = texture(uShadow, vec3(t.xy, t.z - 0.0015)); vV = vec2(v * w, w);
  int id = gl_VertexID; gl_Position = vec4((float(id % uW) + 0.5) / float(uW) * 2.0 - 1.0, (float(id / uW) + 0.5) / float(uRows) * 2.0 - 1.0, 0.0, 1.0); gl_PointSize = 1.0; }`;
SH.planeA = { hdr: true, vs: `precision highp sampler2DShadow; attribute vec3 aPos; attribute vec3 aNor; uniform mat4 uLVP; uniform vec3 uDir; uniform sampler2DShadow uShadow; uniform int uW; uniform int uRows; varying vec2 vV;
void main() { vec4 p = vec4(aPos, 1.0), n = vec4(aNor, 0.0); ` + AO_TAIL, fs: AO_FS };
SH.hdA = { hdr: true, vs: `precision highp sampler2DShadow; attribute vec3 aPos; attribute vec3 aNor; attribute float aBone; uniform mat4 uBones[${BONES}]; uniform mat4 uLVP; uniform vec3 uDir; uniform sampler2DShadow uShadow; uniform int uW; uniform int uRows; uniform vec3 uPC; uniform vec3 uPH; varying vec2 vV;
void main() { vec4 p = vec4(uPC + aPos * uPH, 1.0), n = vec4(aNor, 0.0); if (aBone > 0.5 && aBone < 99.5) { mat4 B = uBones[int(aBone + 0.5)]; p = B * p; n = B * n; } ` + AO_TAIL, fs: AO_FS };

// A turning propeller: what the blades cover on average, dense near the hub, with a brighter arc where they catch the sun
SH.prop = { vs: `attribute vec3 aPos; uniform mat4 uModel; uniform mat4 uVR; uniform float uScl; varying vec2 vL; void main() { vL = aPos.xy; gl_Position = uVR * (uModel * vec4(aPos * uScl, 1.0)); }`,
  fs: GLSL_OUT + GLSL_VEIL + GLSL_REACT + `varying vec2 vL; uniform float uDist; uniform float uPh; uniform vec3 uLit;
void main() {
  float r = length(vL), an = atan(vL.y, vL.x), a = 0.9 * smoothstep(1.0, 0.95, r) * smoothstep(0.1, 0.22, r), g = pow(0.5 + 0.5 * cos((an - uPh) * 2.0), 10.0), tip = smoothstep(0.93, 0.95, r) * smoothstep(1.0, 0.98, r);
  float den = 0.055 / (r + 0.12) + 0.05 * g, al = a * (den + 0.05 * tip) * veil(uDist); gl_FragColor = outOver(mix(uLit * (0.035 + 0.3 * g), vec3(0.5, 0.34, 0.02) * uLit, tip), al); react(0.4, al); }` };

// The afterburner. The mesh is only a hull around the flame (half an ellipsoid behind the exit); every pixel follows its line of sight through the glowing gas,
// up to whatever solid thing lies in it, and seen from behind on through the exit into the engine as far as the flame holder. Lengths are nozzle radii,
// z runs aft from the exit. Three things glow (after photographs of test runs): a thin sheath, blue to violet, where the jet burns with the air around it;
// a pink core; and in it the shock cells ("diamonds"), soft balls that get smaller and closer together, whose light along the line has an exact formula, so
// they need no steps. Everything is carried downstream by a three-dimensional noise.
// uForm: length of the flame, of the burner in front of the exit, width of the hull, how square the nozzle is; uJet: radius of the exit now (it closes),
// afterburner 0..1, burst of flame when it lights up, brightness; uFlow: phase, steps, picture number
SH.flame = {
  vs: `attribute vec3 aPos; uniform mat4 uModel; uniform mat4 uVR; uniform vec3 uScl; uniform vec2 uHull; uniform vec3 uEye; varying vec3 vL; varying vec3 vR;
void main() { vL = aPos * vec3(uHull.xx, uHull.y); vec3 p = vL * uScl; vR = p - uEye; gl_Position = uVR * (uModel * vec4(p, 1.0)); }`,
  fs: GLSL_OUT + GLSL_VEIL + GLSL_REACT + `varying vec3 vL; varying vec3 vR; uniform vec3 uRad; uniform vec4 uForm; uniform vec4 uJet; uniform vec3 uFlow; uniform float uDist; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uC2; uniform vec3 uC3;
#ifdef HDR
uniform sampler3D uDet; uniform sampler2D uGV;
vec4 churn(vec3 p) { return textureLod(uDet, p, 0.0); }
#else
uniform sampler2D uNoise;
vec4 churn(vec3 p) { float z = p.z * 9.0, i = floor(z), f = z - i; vec2 a = p.xy + i * vec2(0.37, 0.17); vec4 n = mix(texture2D(uNoise, a), texture2D(uNoise, a + vec2(0.37, 0.17)), f * f * (3.0 - 2.0 * f)); return vec4(n.r, 1.0 - n.g, n.b, n.r); }
#endif
float across(vec2 p, float s) { vec2 q = abs(p); return mix(length(p), max(q.x, q.y) * 1.06, uForm.w * (1.0 - 0.7 * s)); }
float taper(float s) { return pow(max(1.0 - s * s, 0.0), 0.9); }
void main() {
  float Ln = uForm.x, dist = length(vR), kab = uJet.y, rim = min(uJet.x, 1.0), n = uFlow.y, jt = fract(52.9829189 * fract(dot(gl_FragCoord.xy + 5.588238 * uFlow.z, vec2(0.06711056, 0.00583715))));
  // the way through the flame: e + v t, t in metres
  vec3 e = vL, v = vR / dist / uRad, i3 = vec3(1.0 / uForm.zz, 1.0 / Ln), a0 = e * i3, a1 = v * i3; float A = dot(a1, a1), B = dot(a0, a1), H = B * B - A * (dot(a0, a0) - 1.0);
  if (H <= 0.0) discard;
  H = sqrt(H); float t0 = max((-B - H) / A, 0.0), t1 = (-B + H) / A, td = -1.0, lim = 1e6;
#ifdef HDR
  lim = max(texelFetch(uGV, ivec2(gl_FragCoord.xy), 0).a - dist, 0.0);
#endif
  if (v.z < -1e-5) { float tz = -e.z / v.z; if (tz < t1) { vec2 x = e.xy + v.xy * tz; t1 = tz; if (across(x, 0.0) < rim * 1.01 && tz < lim) td = max(tz, 0.0); } } else if (e.z < 0.0) t0 = max(t0, -e.z / v.z);
  t1 = min(t1, lim); if (t1 <= t0 && td < 0.0) discard;
  vec3 E = vec3(0.0); float dt = max(t1 - t0, 0.0) / n, k = dt / uRad.z, tau = 0.0, grow = smoothstep(0.15, 0.9, kab);
  if (k > 0.0) for (int i = 0; i < 12; i++) {
    if (float(i) >= n) break;
    vec3 q = e + v * (t0 + dt * (float(i) + jt)); float s = clamp(q.z / Ln, 0.0, 1.0), y = 1.0 - s, R = taper(s) * mix(rim, 1.0, min(q.z * 0.8, 1.0)) * (1.0 + 0.32 * s * y * y * y);
    vec4 w = churn(vec3(q.xy * 0.17, q.z * 0.05 - uFlow.x)); float r = across(q.xy, s) / (R + 0.02) + (w.g - 0.5) * (0.12 + 0.8 * s), o = max(1.0 - r * r, 0.0), h = (r - 0.84) / 0.19;
    E += uC1 * ((exp(-h * h) * 0.75 + o * 0.3) * y * (0.4 + 1.2 * w.r)) + uC2 * (o * o * y * y * (0.25 + 0.95 * w.a)); tau += o * y;
  }
  E *= k; tau *= k;
  // shock cells: brightest a little way down the flame; they light up one after the other
  for (int i = 0; i < 10; i++) {
    float x = float(i) + 1.0, u = x * (0.1216 - 0.00356 * x), R = taper(u), on = smoothstep(0.0, 0.25, grow * 1.3 - 0.1 * x); if (on <= 0.0) break;
    vec3 g = vec3(vec2(1.0 / (0.44 * R)), 1.0 / (0.36 * Ln * (0.1216 - 0.00712 * x))), o = (e - vec3(0.0, 0.0, u * Ln)) * g, d = v * g; float dd = dot(d, d), od = dot(o, d), m = dot(o, o) - od * od / dd; if (m > 7.0) continue;
    float q = sqrt(dd), tc = -od / dd; E += uC0 * (exp(-m) * 1.7725 / (q * uRad.z) * on * min(0.45 + 0.2 * x, 1.05) * (1.0 - 0.055 * x) * smoothstep(-1.2, 1.2, (t1 - tc) * q) * smoothstep(-1.2, 1.2, (tc - t0) * q));
  }
  // the burst when it lights up: a short fat ball of burning fuel
  if (uJet.z > 0.01) { vec3 g = vec3(1.05, 1.05, 0.7), o = (e - vec3(0.0, 0.0, 1.1)) * g, d = v * g; float dd = dot(d, d), od = dot(o, d), q = sqrt(dd), m = dot(o, o) - od * od / dd; E += uC3 * (uJet.z * exp(-m) * 1.2 / (q * uRad.z) * smoothstep(-1.2, 1.2, t1 * q + od / q)); }
  // inside the engine: blue and violet fire with bright streaks, hotter towards the flame holder
  if (td >= 0.0) {
    float m = max(ceil(n * 0.6), 3.0); dt = max(min(lim, td + uForm.y / max(-v.z, 0.02)) - td, 0.0) / m; k = dt / uRad.z; vec3 F = vec3(0.0);
    for (int i = 0; i < 8; i++) {
      if (float(i) >= m) break;
      vec3 q = e + v * (td + dt * (float(i) + 0.5)); float z = clamp(-q.z / uForm.y, 0.0, 1.0); vec4 a = churn(vec3(q.xy * 0.2, q.z * 0.05 - uFlow.x * 1.6)), b = churn(vec3(q.yx * 0.37 + 0.3, q.z * 0.08 - uFlow.x * 2.3));
      float c = smoothstep(0.4, 0.66, a.a), l = smoothstep(0.62, 0.95, a.r * 0.5 + b.g * 0.7); F += uC1 * (0.12 + 2.6 * c * b.r * b.r) + uC2 * ((1.0 - c) * (0.1 + 2.2 * b.a * b.a)) + uC3 * (l * l * 1.3 + z * z * z * z * 0.5);
    }
    E += F * (k * (0.22 + uJet.z * 2.0) * smoothstep(0.0, 0.5, kab));
  }
#ifdef HDR
  float vl = veil(uDist); E *= uJet.w * vl; gl_FragColor = outAdd(E); float l = dot(E, vec3(0.4, 0.4, 0.2)) * uExpo; react(0.75 * l / (l + 0.25), 0.0);
#else
  E *= uJet.w * uExpo; gl_FragColor = vec4(1.0 - exp(-E * 0.6), (1.0 - exp(-tau * uJet.w)) * 0.3);
#endif
}`,
};
const NO_MARKS = new Float32Array(16);
// colours of the fire (linear): c0 shock cells, c1 sheath, c2 core, c3 streaks and the burst when it lights up. Western engines burn orange with a violet sheath, Russian ones
// blue with a pink core; c: the light it throws on the tail
const FLAME_PAL = {
  us: { c0: new Float32Array([0.33, 0.125, 0.045]), c1: new Float32Array([0.030, 0.015, 0.095]), c2: new Float32Array([0.062, 0.017, 0.009]), c3: new Float32Array([0.34, 0.15, 0.05]), c: [1, 0.42, 0.16], far: [1, 0.78, 0.56] },
  ru: { c0: new Float32Array([0.25, 0.115, 0.17]), c1: new Float32Array([0.008, 0.028, 0.15]), c2: new Float32Array([0.036, 0.014, 0.08]), c3: new Float32Array([0.09, 0.19, 0.34]), c: [0.45, 0.5, 1], far: [0.8, 0.78, 1] },
};
const LIN = (a, o) => { for (let i = 0; i < 3; i++) o[i] = Math.pow(a[i], 2.2); return o; }, LIN3 = new Float32Array(3);

Object.assign(R, {
  sunVis: 1, panes: [], spare: [],
  // Which program draws this now: the solid parts or the glass, with or without the part around the pilot's head
  variant(kind, look, glass) { const n = this.direct ? kind : kind + (glass ? 'T' : 'G'); return this.use(look.cut ? this.get(n + 'C') : this.P[n]); },
  // In the cockpit the part of the airframe round the pilot's head is missing. Through that hole one looks into the aircraft: its walls are drawn once more
  // from the inside, dark, a hair behind the skin (some parts have a second sheet in the same place). Parts that lie inside, where no light comes from
  // anywhere (ambient occlusion 0.12, the least there is), are dark as well
  hull(u, m, draw) {
    const gl = this.gl, v = this.cam.view; if (v[2] * m[8] + v[6] * m[9] + v[10] * m[10] > 0.5) return;   // looking ahead, the cockpit itself hides the hole
    gl.uniform1f(u.uHull, 1); gl.enable(gl.CULL_FACE); gl.cullFace(gl.FRONT); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1, 4); draw(); gl.disable(gl.POLYGON_OFFSET_FILL); gl.cullFace(gl.BACK); gl.uniform1f(u.uHull, 0);
  },
  // the model matrix as the program wants it: relative to the camera on the normal path
  place(u, model, look) {
    const gl = this.gl, c = this.cam.pos;
    if (u.uMot) { const m = RELM, b = this.body; m.set(model); m[12] = (b && Math.abs(b.x - m[12]) < 0.003 ? b.x : m[12]) - c.x; m[13] = (b && Math.abs(b.y - m[13]) < 0.003 ? b.y : m[13]) - c.y; m[14] = (b && Math.abs(b.z - m[14]) < 0.003 ? b.z : m[14]) - c.z; gl.uniformMatrix4fv(u.uModel, false, m); gl.uniformMatrix4fv(u.uMot, false, this.mot); }
    else gl.uniformMatrix4fv(u.uModel, false, model);
    if (look.cut && u.uCutS) { const k = look.cut, d = !this.direct; gl.uniform4f(u.uCutS, d ? k[0] - c.x : k[0], d ? k[1] - c.y : k[1], d ? k[2] - c.z : k[2], k[3]); }
  },
  // Glass waits here until everything solid has been lit; then it is laid over the picture, the farthest first
  later(o, model, look) {
    const r = this.spare.pop() || { M: new Float32Array(16), T: new Float32Array(16), look: {} }; Object.assign(r, o); r.M.set(model); r.T.set(this.mot); r.sun = this.sunVis; r.body = this.body;
    for (const k of LOOKS) r.look[k] = look[k]; const c = this.cam.pos; r.d = Math.hypot(model[12] - c.x, model[13] - c.y, model[14] - c.z); this.panes.push(r);
  },
  drawPanes() {
    const Q0 = this.panes; if (!Q0.length) return; const gl = this.gl; Q0.sort((a, b) => b.d - a.d); this.blend('over'); gl.depthMask(false);
    for (const r of Q0) { this.sunVis = r.sun; this.mot.set(r.T); this.body = r.body; if (r.mesh) this.planeGlass(r.mesh, r.M, r.look); else this.hdGroups(r.m, r.M, r.look, r.g0, r.g1, null, true); r.mesh = r.m = r.body = null; this.spare.push(r); }
    Q0.length = 0; this.sunVis = 1; this.body = null; gl.depthMask(true); this.blend(null); gl.enable(gl.CULL_FACE);
  },
  // ---- procedural aircraft ----
  planeUniforms(p, model, look) {
    const gl = this.gl, u = p.u;
    this.place(u, model, look); gl.uniformMatrix4fv(u.uBones, false, look.bones || IDENT_BONES); if (u.uBonesP) gl.uniformMatrix4fv(u.uBonesP, false, look.bonesP || look.bones || IDENT_BONES);
    gl.uniform2f(u.uFired, look.firedR || 0, look.firedI || 0);
  },
  drawPlane(mesh, model, look) {
    const gl = this.gl, p = this.variant('plane', look), u = p.u, pt = look.paint, L = LIN3, g = mesh.glass;
    this.blend(null); gl.enable(gl.CULL_FACE); this.planeUniforms(p, model, look);
    gl.uniform3fv(u.uTop, LIN(pt.top, L)); gl.uniform3fv(u.uBot, LIN(pt.bot, L)); gl.uniform3fv(u.uC2, LIN(pt.c2, L)); gl.uniform3fv(u.uC3, LIN(pt.c3, L));
    gl.uniform3fv(u.uRad, LIN(pt.rad, L)); gl.uniform3fv(u.uGlass, LIN(pt.glass, L)); gl.uniform3fv(u.uBandCol, LIN(pt.bandCol, L));
    gl.uniform4fv(u.uPat, pt.pat); gl.uniform4fv(u.uBand, pt.band); gl.uniform2fv(u.uMetal, pt.metal);
    gl.uniform4fv(u.uMk, pt.mk || NO_MARKS); gl.uniform1f(u.uMkStyle, pt.mkStyle || 0);
    if (pt.mk) { gl.uniform3fv(u.uMkC0, LIN(pt.mkC0, L)); gl.uniform3fv(u.uMkC1, LIN(pt.mkC1, L)); }
    gl.uniform3fv(u.uAccent, LIN(look.accent || pt.top, L));
    const sk = pt.skin; if (u.uDecM) { gl.uniform4fv(u.uDecM, sk ? sk.m : NO_SKIN); if (sk) { gl.uniform4fv(u.uDecS, sk.s); this.bindTex(15, sk.tex); if (u.uMatT) this.bindTex(25, sk.mat); gl.activeTexture(gl.TEXTURE0); } }
    gl.uniform1f(u.uFlash, look.flash || 0); if (u.uSunVis) gl.uniform1f(u.uSunVis, this.sunVis);
    this.bind(p, mesh); this.aoAttr(p, mesh.ao); if (u.uLite) gl.uniform1f(u.uLite, g ? 0 : 1); gl.drawArrays(gl.TRIANGLES, 0, g || mesh.n);
    if (look.cut && u.uHull) this.hull(u, model, () => gl.drawArrays(gl.TRIANGLES, 0, g || mesh.n));
    if (!g || g >= mesh.n) return; if (!this.direct) { this.later({ mesh }, model, look); return; }
    this.blend('over'); gl.depthMask(false); gl.drawArrays(gl.TRIANGLES, g, mesh.n - g); gl.depthMask(true); this.blend(null);
  },
  planeGlass(mesh, model, look) {
    const gl = this.gl, p = this.variant('plane', look, true), u = p.u; gl.enable(gl.CULL_FACE); this.planeUniforms(p, model, look); gl.uniform3fv(u.uGlass, LIN(look.paint.glass, LIN3));
    gl.uniform1f(u.uFlash, look.flash || 0); gl.uniform1f(u.uSunVis, this.sunVis); Shadow.tilesTo(u); this.bind(p, mesh); gl.drawArrays(gl.TRIANGLES, mesh.glass, mesh.n - mesh.glass);
  },
  aoAttr(p, ao) {
    const gl = this.gl, l = p.a.aAO; if (l === undefined || l < 0) return;
    if (ao) { gl.bindBuffer(gl.ARRAY_BUFFER, ao); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 1, gl.UNSIGNED_BYTE, true, 0, 0); this.enabled.push(l); } else { gl.disableVertexAttribArray(l); gl.vertexAttrib1f(l, 1); }
  },
  hdBind(p, m) {
    const gl = this.gl, a = p.a, used = []; gl.bindBuffer(gl.ARRAY_BUFFER, m.vb);
    const at = (name, n, type, norm, off) => { const l = a[name]; if (l === undefined || l < 0) return; gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, type, norm, 16, off); used.push(l); };
    at('aPos', 3, gl.SHORT, true, 0); at('aSlot', 1, gl.SHORT, false, 6); at('aNor', 3, gl.BYTE, true, 8); at('aBone', 1, gl.UNSIGNED_BYTE, false, 11);
    at('aUV', 2, gl.UNSIGNED_SHORT, true, 12);
    this.attribs(used); this.aoAttr(p, m.ao);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, m.ib);
  },
  hdUniforms(p, m, model, look) {
    const gl = this.gl, u = p.u;
    this.place(u, model, look); gl.uniformMatrix4fv(u.uBones, false, look.hdBones || IDENT_BONES); if (u.uBonesP) gl.uniformMatrix4fv(u.uBonesP, false, look.hdBonesP || look.hdBones || IDENT_BONES);
    if (u.uPropBone) gl.uniform1f(u.uPropBone, m.propBone === undefined ? -1 : m.propBone);
    if (u.uNoz && m.noz) { gl.uniform4fv(u.uNoz, m.noz.u); gl.uniform4fv(u.uNozK, look.nozK || NOZ_REST); gl.uniform4fv(u.uNozV, look.nozV || NOZ_STILL); } if (u.uHeat) gl.uniform1f(u.uHeat, look.heat || 0);
    gl.uniform3fv(u.uPC, m.pc); gl.uniform3fv(u.uPH, m.ph);
    if (u.uUVO) { gl.uniform2fv(u.uUVO, m.uvo); gl.uniform2fv(u.uUVS, m.uvs); }
    gl.uniform2f(u.uFired, look.firedR || 0, look.firedI || 0);
  },
  // textured hi-detail model: opaque groups first, glass last (premultiplied blending, no depth writes).
  // g0..g1 picks a range of groups (one missile out of the missile library); tint multiplies the colour.
  drawHD(m, model, look, g0, g1, tint) {
    const gl = this.gl, a0 = g0 || 0, a1 = g1 === undefined ? m.groups.length : g1; this.blend(null); gl.depthMask(true);
    if (this.hdGroups(m, model, look, a0, a1, tint, false) && !this.direct) this.later({ m, g0: a0, g1: a1 }, model, look);
    this.blend(null); gl.depthMask(true); gl.enable(gl.CULL_FACE);
  },
  // glass: only the glass of the model, over the finished picture. Returns whether the model has any
  hdGroups(m, model, look, a0, a1, tint, glass) {
    const gl = this.gl, p = this.variant('hd', look, glass), u = p.u; let blend = false, panes = false;
    this.hdUniforms(p, m, model, look);
    gl.uniform1f(u.uFlash, look.flash || 0); if (u.uSunVis) gl.uniform1f(u.uSunVis, this.sunVis);
    if (u.uAccY) { gl.uniform1f(u.uAccY, m.accY); gl.uniform3fv(u.uAccent, LIN(look.accent || ONE3, LIN3)); }
    if (glass) Shadow.tilesTo(u); this.hdBind(p, m);
    const it = m.idx32 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, isz = m.idx32 ? 4 : 2, C = this.cam.pos;
    const front = m.noz && (C.x - model[12]) * model[8] + (C.y - model[13]) * model[9] + (C.z - model[14]) * model[10] < m.noz.u[3] - (m.noz.turn ? 0.28 * Math.hypot(C.x - model[12], C.y - model[13], C.z - model[14]) : 0);   // seen from there, the inside of the nozzles is hidden
    for (let gi = a0; gi < a1; gi++) {
      const g = m.groups[gi], pane = g.mode === 2, hid = g.inner && front; if (hid && !look.cut) continue; if (pane) panes = true; if (!this.direct && pane !== glass) continue;
      if (pane && !glass && !blend) { blend = true; this.blend('over'); gl.depthMask(false); }
      if (g.double) gl.disable(gl.CULL_FACE); else gl.enable(gl.CULL_FACE);
      const t = g.tex >= 0 ? m.tex[g.tex] : null;
      gl.uniform1f(u.uHasTex, t ? 1 : 0);
      if (t) { if (u.uMatT) this.bindTex(25, m.maps[g.tex]); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); }
      if (tint) { const c = TINT4; c[0] = g.color[0] * tint[0]; c[1] = g.color[1] * tint[1]; c[2] = g.color[2] * tint[2]; c[3] = g.color[3]; gl.uniform4fv(u.uColor, c); }
      else gl.uniform4fv(u.uColor, g.color);
      if (u.uMode) { gl.uniform1f(u.uMode, g.mode); gl.uniform1f(u.uCut, g.cutoff || 0.5); }
      gl.uniform4fv(u.uMat, g.mat);
      if (!hid) gl.drawElements(gl.TRIANGLES, g.count, it, g.start * isz);
      if (look.cut && !g.mode && !g.double && u.uHull) this.hull(u, model, () => gl.drawElements(gl.TRIANGLES, g.count, it, g.start * isz));
    }
    return panes;
  },
  // the disc of a turning propeller; model: its place relative to the camera
  drawProp(model, r, ph) {
    const gl = this.gl, p = this.use(this.P.prop), u = p.u, S = this.sunVis * 0.3; gl.depthMask(false); this.blend('over'); gl.disable(gl.CULL_FACE); gl.uniformMatrix4fv(u.uModel, false, model); gl.uniform1f(u.uScl, r); gl.uniform1f(u.uPh, ph);
    if (u.uDist) gl.uniform1f(u.uDist, Math.hypot(model[12], model[13], model[14])); gl.uniform3f(u.uLit, Env.sunCol[0] * S + Env.ambU[0] * 2, Env.sunCol[1] * S + Env.ambU[1] * 2, Env.sunCol[2] * S + Env.ambU[2] * 2);
    this.bind(p, SHARED.disc); gl.drawArrays(gl.TRIANGLES, 0, SHARED.disc.n); gl.depthMask(true); this.blend(null); gl.enable(gl.CULL_FACE);
  },
  // An afterburner flame. model: frame of the nozzle exit, its place relative to the camera; cam: the camera in that frame (m). f: { rx, ry, r: metres per
  // nozzle radius across, upwards and along; len, duct, sq: see uForm; exit, k, flash, gain: uJet; ph: phase; pal }.
  // Front faces only, so every pixel follows its line through the flame once; when the camera is inside the hull, or so close
  // that the near plane would cut it, a quad just past the near plane takes its place. Fewer steps for a small flame.
  drawFlame(model, f, cam) {
    const gl = this.gl, p = this.use(this.P.flame), u = p.u, P = f.pal, W = (f.sq ? 1.46 : 1.2) + f.flash * 0.8, ex = cam.x / f.rx, ey = cam.y / f.ry, ez = cam.z / f.r, near = this.cam.near * 1.6 / f.r;
    const inside = ez > -near && ez < f.len + near && Math.hypot(ex, ey) < W * 1.03 + near, mesh = inside ? this.nearQuad(model, f.rx, f.ry, f.r) : SHARED.flame, px = this.cam.px / Math.max(Math.hypot(ex, ey, ez - clamp(ez, 0, f.len)), 1), most = this.direct ? 6 : 4 + GFX.q * 2;
    gl.depthMask(false); this.blend(this.direct ? 'over' : 'add'); if (inside) gl.disable(gl.CULL_FACE); else gl.enable(gl.CULL_FACE);
    if (!this.direct) this.bindTex(21, this.G.V);
    gl.uniformMatrix4fv(u.uModel, false, model); gl.uniform3f(u.uScl, f.rx, f.ry, f.r); gl.uniform3f(u.uRad, f.rx, f.ry, f.r); gl.uniform2f(u.uHull, inside ? 1 : W * 1.025, inside ? 1 : f.len); gl.uniform3f(u.uEye, cam.x, cam.y, cam.z);
    gl.uniform4f(u.uForm, f.len, f.duct, W, f.sq || 0); gl.uniform4f(u.uJet, f.exit, f.k, f.flash, f.gain); gl.uniform3f(u.uFlow, f.ph, clamp(Math.round(px * 0.35 + 3), 4, most), this.frame % 64);
    if (u.uDist) gl.uniform1f(u.uDist, Math.hypot(model[12], model[13], model[14]));
    gl.uniform3fv(u.uC0, P.c0); gl.uniform3fv(u.uC1, P.c1); gl.uniform3fv(u.uC2, P.c2); gl.uniform3fv(u.uC3, P.c3);
    this.bind(p, mesh); gl.drawArrays(gl.TRIANGLES, 0, mesh.n); gl.depthMask(true); this.blend(null); gl.enable(gl.CULL_FACE);
  },
  // two triangles just past the near plane that cover the screen, in the unit frame of a flame drawn with model / scale
  nearQuad(model, sx, sy, sz) {
    const nq = this.nq || (this.nq = { mesh: this.mesh(new Float32Array(18), 'p3', true), d: new Float32Array(18) });
    const m = this.cam.ivp, d = nq.d, e = 1.02, C = [-e, -e, e, -e, e, e, -e, -e, e, e, -e, e];
    for (let i = 0; i < 6; i++) {
      const x = C[i * 2], y = C[i * 2 + 1], z = -0.9, w = m[3] * x + m[7] * y + m[11] * z + m[15];
      const px = (m[0] * x + m[4] * y + m[8] * z + m[12]) / w - model[12], py = (m[1] * x + m[5] * y + m[9] * z + m[13]) / w - model[13],
        pz = (m[2] * x + m[6] * y + m[10] * z + m[14]) / w - model[14];
      d[i * 3] = (px * model[0] + py * model[1] + pz * model[2]) / sx;
      d[i * 3 + 1] = (px * model[4] + py * model[5] + pz * model[6]) / sy;
      d[i * 3 + 2] = (px * model[8] + py * model[9] + pz * model[10]) / sz;
    }
    this.update(nq.mesh, d, 18);
    return nq.mesh;
  },
});
const NOZ_REST = new Float32Array([0.35, 0, 0.35, 0]), NOZ_STILL = new Float32Array(8);   // nozzle: closed, turned; the same in the last picture; nozzles that swivel: angles
const NO_SKIN = new Float32Array(4), RELM = M4.create(), LOOKS = ['bones', 'hdBones', 'bonesP', 'hdBonesP', 'firedR', 'firedI', 'flash', 'paint', 'accent', 'cut', 'nozK', 'nozV', 'heat'];

// ---------- sun shadows on nearby aircraft ----------
// one depth map split into four tiles; the aircraft that are largest on screen get one each, fitted to their size. GLSL_TILES reads them
const Shadow = {
  t: null, tiles: [], n: 0, M: new Float32Array(64), I: new Float32Array(16),
  init() {
    if (R.direct || !GFX.shadow) return false; const s = GFX.shadow; if (this.t && this.t.w === s * 2) return true;
    const gl = R.gl; if (this.t) { gl.deleteTexture(this.t.tex); gl.deleteFramebuffer(this.t.fb); }
    this.t = depthTarget(s * 2); while (this.tiles.length < 4) this.tiles.push({ c: new V3(), q: new Q(), r: 1, kind: 1 });
    return true;
  },
  begin() { this.n = 0; this.on = this.init(); if (this.on) { const gl = R.gl; R.bindTarget(null); gl.bindFramebuffer(gl.FRAMEBUFFER, this.t.fb); gl.viewport(0, 0, this.t.w, this.t.w); gl.depthRange(0, 1); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT); } },   // (the whole range: R.begin leaves a part of it to the cockpit)
  // draws what fn(vp) draws as seen from the sun. kind: 1 an aircraft, 2 the own cockpit
  add(center, radius, fn, kind = 1) {
    if (!this.on || this.n >= 4) return null; const gl = R.gl, i = this.n++, T = this.tiles[i], s = GFX.shadow, S = Env.sun;
    const up = Math.abs(S.y) > 0.95 ? _shX : _shY; SHQ.lookDir(SHD.copy(S).scale(-1), up); const V = SHV, P = SHP;
    M4.view(V, SHQ, center); P.fill(0); P[0] = P[5] = 1 / radius; P[10] = -1 / (radius * 2); P[15] = 1; M4.mul(SHM, P, V);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.t.fb); gl.viewport((i & 1) * s, (i >> 1) * s, s, s); gl.enable(gl.DEPTH_TEST); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2); gl.colorMask(false, false, false, false); gl.disable(gl.CULL_FACE); R.blend(null);
    fn(SHM); gl.disable(gl.POLYGON_OFFSET_FILL); gl.colorMask(true, true, true, true);
    T.c.copy(center); T.q.copy(SHQ); T.r = radius; T.kind = kind; return T;
  },
  // hands the tiles to a program, for places relative to the camera in use
  tilesTo(u) {
    if (!u.uShN) return; const gl = R.gl, n = this.on ? this.n : 0, C = R.cam.pos; gl.uniform1i(u.uShN, n);
    for (let i = 0; i < n; i++) { const T = this.tiles[i], r = T.r, V = SHV, m = this.M, o = i * 16;
      M4.view(V, T.q, _shC.subV(T.c, C)); for (let c = 0; c < 4; c++) { const e = c === 3 ? 0.5 : 0; m[o + c * 4] = V[c * 4] * 0.5 / r + e; m[o + c * 4 + 1] = V[c * 4 + 1] * 0.5 / r + e; m[o + c * 4 + 2] = V[c * 4 + 2] * -0.25 / r + e; m[o + c * 4 + 3] = c === 3 ? 1 : 0; }
      this.I.set([(i & 1) * 0.5, (i >> 1) * 0.5, r, T.kind], i * 4); }
    if (n) { gl.uniformMatrix4fv(u.uShT, false, this.M); gl.uniform4fv(u.uShI, this.I); } gl.uniform4f(u.uShP, 1 / GFX.shadow, GFX.sun, 0.0186, GFX.q > 1 ? 1 : 0);
  },
  end() { if (R.direct) return; const gl = R.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, null); R.cur = null; const t = this.t || this.none || (this.none = depthTarget(1)); R.bindTex(6, t.tex); R.bindTex(24, t.tex); gl.activeTexture(gl.TEXTURE0); },
};
const SHQ = new Q(), SHD = new V3(), SHV = M4.create(), SHP = M4.create(), SHM = M4.create(), _shX = new V3(1, 0, 0), _shY = new V3(0, 1, 0), _shC = new V3();
function depthTarget(w) {
  const gl = R.gl, tex = gl.createTexture(), fb = gl.createFramebuffer(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, w, w, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
  for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, tex, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null); R.cur = null; gl.bindTexture(gl.TEXTURE_2D, R.white);
  return { w, tex, fb };
}
// depth-only draws used by the shadow map and the occlusion baker
function depthPlane(mesh, model, look, vp) { const gl = R.gl, p = R.use(R.P.planeZ); gl.uniformMatrix4fv(p.u.uVP, false, vp); p.frame = -1; R.planeUniforms(p, model, look); R.bind(p, mesh); gl.drawArrays(gl.TRIANGLES, 0, mesh.n); }
function depthHD(m, model, look, vp, g0, g1) {
  const gl = R.gl, p = R.use(R.P.hdZ), u = p.u; gl.uniformMatrix4fv(u.uVP, false, vp); p.frame = -1; R.hdUniforms(p, m, model, look); R.hdBind(p, m); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, R.white);
  const it = m.idx32 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, isz = m.idx32 ? 4 : 2, G = m.groups, a1 = g1 === undefined ? G.length : g1;
  for (let i = g0 || 0; i < a1; i++) { const g = G[i]; if (g.mode === 2 || (g.inner && look.nozK)) continue; gl.uniform1f(u.uMode, g.mode); gl.uniform1f(u.uCut, g.cutoff || 0.5); if (g.mode === 1 && g.tex >= 0) gl.bindTexture(gl.TEXTURE_2D, m.tex[g.tex]); gl.drawElements(gl.TRIANGLES, g.count, it, g.start * isz); }
}

// ---------- ambient occlusion ----------
// How much of the surroundings each vertex sees: the model is drawn from many directions and every vertex checks whether
// it is visible from there. Runs on the graphics card, a few directions per frame, right after a model has loaded; the
// model files themselves stay untouched.
const AO = {
  q: [], cur: null, z: null, dirs: null,
  // item: { n: vertices, r: radius, depth(vp), points(prog-ready callback), done(buffer) }
  add(it) { if (!R.direct) this.q.push(it); },
  step(budget) {
    if (R.direct) return; const gl = R.gl;
    if (!this.cur) { this.cur = this.q.shift(); if (!this.cur) return; const c = this.cur; c.i = 0; c.w = 256; c.h = Math.ceil(c.n / 256); c.acc = R.target(c.w, c.h, { fmt: 'f16', nearest: true }); R.bindTarget(c.acc); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); if (!this.z) this.z = depthTarget(512); }
    if (this.cur.sync) { this.fetch(this.cur); return; }
    const D = this.dirs || (this.dirs = Array.from({ length: 56 }, (_, i) => { const y = 1 - 2 * (i + 0.5) / 56, a = i * 2.39996323, r = Math.sqrt(1 - y * y); return new V3(Math.cos(a) * r, y, Math.sin(a) * r); })), c = this.cur;
    for (let k = 0; k < budget && c.i < D.length; k++, c.i++) {
      const d = D[(c.i * 23) % 56]; SHQ.lookDir(SHD.copy(d).scale(-1), Math.abs(d.y) > 0.95 ? _shX : _shY); M4.view(SHV, SHQ, ZERO3); SHP.fill(0); SHP[0] = SHP[5] = 1 / c.r; SHP[10] = -1 / (c.r * 1.2); SHP[15] = 1; M4.mul(SHM, SHP, SHV);
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.z.fb); gl.viewport(0, 0, 512, 512); gl.depthRange(0, 1); gl.depthMask(true); gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); R.blend(null); gl.clear(gl.DEPTH_BUFFER_BIT); c.depth(SHM);
      R.bindTarget(c.acc); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); R.bindTex(6, this.z.tex);
      const p = R.use(c.hd ? R.P.hdA : R.P.planeA), u = p.u; gl.uniformMatrix4fv(u.uLVP, false, SHM); gl.uniform3f(u.uDir, d.x, d.y, d.z); gl.uniform1i(u.uW, c.w); gl.uniform1i(u.uRows, c.h); c.bind(p); gl.drawArrays(gl.POINTS, 0, c.n);
    }
    gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST);
    if (c.i >= D.length) {
      c.pbo = gl.createBuffer(); R.bindTarget(c.acc); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, c.pbo); gl.bufferData(gl.PIXEL_PACK_BUFFER, c.w * c.h * 16, gl.STREAM_READ); gl.readPixels(0, 0, c.w, c.h, gl.RGBA, gl.FLOAT, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
      c.sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); R.cur = null; gl.activeTexture(gl.TEXTURE0);
  },
  // looks in once per picture; asking for the result before it is ready would stop the game until the card has caught up
  fetch(c) {
    const gl = R.gl; if (gl.clientWaitSync(c.sync, 0, 0) === gl.TIMEOUT_EXPIRED) return; gl.deleteSync(c.sync);
    const px = new Float32Array(c.w * c.h * 4), out = new Uint8Array(c.n); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, c.pbo); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, px); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.deleteBuffer(c.pbo);
    for (let i = 0; i < c.n; i++) { const w = px[i * 4 + 1]; const v = w > 0 ? px[i * 4] / w : 1; out[i] = Math.round(clamp(0.12 + 0.94 * Math.pow(v, 0.9), 0, 1) * 255); }
    if (c.first) { if (!c.first.out) { c.first.out = out; R.free(c.acc); this.cur = null; return; } for (let i = 0; i < c.n; i++) out[i] = Math.max(out[i], c.first.out[i]); }
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, out, gl.STATIC_DRAW); c.done(b); R.free(c.acc); this.cur = null;
  },
  plane(mesh, radius) { const look = { bones: null, firedR: 99, firedI: 99 }; this.add({ n: mesh.n, r: radius * 1.02, depth: vp => depthPlane(mesh, IDENT, look, vp), bind: p => R.bind(p, mesh), done: b => { mesh.ao = b; } }); },
  // bones: how the parts stand (null: as built). An aircraft with weapon bays or an air brake (open: its parts with those open) is measured twice,
  // closed and open, and every vertex keeps the better value: the skin the one from the closed aircraft, the inside of the bays and of the brake the other
  model(m, bones, open) {
    const first = open ? {} : null, job = (depth, points) => { const look = { hdBones: depth, firedR: 99, firedI: 99 }; this.add({ hd: true, n: m.nv, r: m.radius * 1.02, first, depth: vp => depthHD(m, IDENT, look, vp), bind: p => { const gl = R.gl; gl.uniform3fv(p.u.uPC, m.pc); gl.uniform3fv(p.u.uPH, m.ph); gl.uniformMatrix4fv(p.u.uBones, false, points); R.hdBind(p, m); }, done: b => { m.ao = b; } }); };
    job(bones, IDENT_BONES); if (open) job(open, open);
  },
};
