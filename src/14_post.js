// ===================== picture finishing: anti-aliasing over time, motion blur, depth of field, bloom, exposure, tone curve =====================
// In: the light of the picture (R.G.S, one sample per pixel at a slightly different place every time) and how everything moved (R.G.V).
// Out: the canvas. Everything up to the tone curve happens in linear light. Order: Post.run.
const FS_VS = 'attribute vec2 aPos; varying vec2 vUV; void main() { vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }';
// brightness squeezed into 0..1 and back: very bright pixels must not outweigh their neighbours where edges are averaged
const GLSL_PACK = `
vec3 pack(vec3 c) { return c / (1.0 + max(c.r, max(c.g, c.b))); }
vec3 unpack(vec3 c) { return c / max(1.0 - max(c.r, max(c.g, c.b)), 1.0e-3); }
`;
// ---------- anti-aliasing over time ----------
// Each picture is taken with the camera shifted by another fraction of a pixel. Here it is added to the sum of the earlier ones, which is first moved
// to where things are now. What the neighbourhood shows now sets limits to what is taken over, so nothing leaves a ghost behind.
// The sum has the full resolution of the canvas even when a single picture has fewer pixels.
// uOut: size of the sum and one over it; uAge: pictures since the last cut; uFocus: distance in focus, blur beyond it (px), blur right in front of the
// eye (px), and if not 0: the blur grows with the air in between instead, up to this distance. Aircraft always stay sharp. The blur of each pixel goes into alpha.
// LITE ('流暢'): five neighbours instead of nine, no depth of field
SH.taa = { hdr: true, vs: FS_VS, fs: GLSL_PACK + `varying vec2 vUV; uniform sampler2D uA; uniform sampler2D uGV; uniform sampler2D uRe; uniform sampler2D uHist; uniform vec4 uScr; uniform vec4 uOut; uniform vec4 uFocus; uniform float uAge;
vec3 yc(vec3 c) { return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 cy(vec3 c) { return vec3(c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z); }
// how much this place is out of focus (px); s: distance, negative for solid things
float soft(float s) { return s < 0.0 ? uFocus.z * smoothstep(-0.45, -0.25, s) : uFocus.y * (uFocus.w > 0.0 ? smoothstep(0.1, 1.0, s / uFocus.w) : max(1.0 - uFocus.x / max(s, 0.1), 0.0)); }
// the sum so far, between its pixels: a filter that keeps it sharp (Catmull-Rom) out of five looks
vec4 past(vec2 uv) {
  vec2 p = uv * uOut.xy, c = floor(p - 0.5) + 0.5, f = p - c, w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f), w = w1 + w2;
  vec2 a = (c - 1.0) * uOut.zw, b = (c + w2 / w) * uOut.zw, d = (c + 2.0) * uOut.zw; vec4 k = vec4(w.x * w0.y, w0.x * w.y, w3.x * w.y, w.x * w3.y); float m = w.x * w.y;
  vec4 o = textureLod(uHist, b, 0.0) * m + textureLod(uHist, vec2(b.x, a.y), 0.0) * k.x + textureLod(uHist, vec2(a.x, b.y), 0.0) * k.y + textureLod(uHist, vec2(d.x, b.y), 0.0) * k.z + textureLod(uHist, vec2(b.x, d.y), 0.0) * k.w;
  return max(o / (m + k.x + k.y + k.z + k.w), 0.0);
}
void main() {
  ivec2 last = textureSize(uA, 0) - 1; vec2 size = vec2(last + 1), q = (vUV + uScr.zw) * size; ivec2 mid = clamp(ivec2(floor(q)), ivec2(0), last), at = mid; float r = uOut.x / size.x, dz = 9.0e4, w = 0.0, w2 = 0.0, tiny = 0.0, ink = 0.0, best = 9.0, f = 0.0, fl = 99.0, fh = 0.0;
  vec3 c = vec3(0.0), c2 = vec3(0.0), m1 = vec3(0.0), m2 = vec3(0.0), lo = vec3(9.0), hi = vec3(-9.0);
#ifdef LITE
#define AROUND 5
#else
#define AROUND 9
#endif
  for (int i = 0; i < AROUND; i++) {
#ifdef LITE
    ivec2 o = mid + (i < 2 ? ivec2(i * 2 - 1, 0) : i < 4 ? ivec2(0, i * 2 - 5) : ivec2(0)), k = clamp(o, ivec2(0), last);
#else
    ivec2 o = mid + ivec2(i % 3 - 1, i / 3 - 1), k = clamp(o, ivec2(0), last);
#endif
    vec2 e = vec2(o) + 0.5 - q; float d = dot(e, e), g = exp(-2.2 * d * max(r, 1.0)), z; vec4 l = texelFetch(uA, k, 0); vec3 t = yc(pack(l.rgb)); z = abs(l.a);
#ifndef LITE
    float b = soft(l.a); f += b * g; fl = min(fl, b); fh = max(fh, b);
#endif
    if (l.a < -600.0) tiny = 1.0; if (i == 4 && l.a < 0.0 && l.a > -3.0) ink = step(texelFetch(uGV, k, 0).b, -0.5); c += t * g; w += g; c2 += t * (g * g); w2 += g * g; best = min(best, d); m1 += t; m2 += t * t; lo = min(lo, t); hi = max(hi, t); if (z < dz) { dz = z; at = k; }   // edges move with the nearer side
  }
  m1 /= float(AROUND); vec2 v = texelFetch(uGV, at, 0).xy, h = vUV - v; float sp = length(v * uOut.xy), go = ink * smoothstep(0.02, 0.25, sp), x = texelFetch(uRe, mid, 0).r;
  // an aircraft far away and its lights are only a few pixels: a narrower average, and the past is not cut down to what is around, or they would fade.
  // Much the same for what is written on the instruments (ink): thin lines and small letters have to stay easy to read while the head moves (go)
  c = mix(c / w, c2 / w2, max(max(tiny, ink), min(x * 2.0, 1.0)));
  // how much this picture counts: less if its sample lies far from the middle of the pixel, more where things move or effects flicker
  float a = mix(0.05, 0.1, clamp(sp * 0.2, 0.0, 1.0)) * mix(0.45, 1.0, exp(-2.0 * best * r * r)); a = max(max(max(a, max(x * 0.6, 0.08 * ink + 0.17 * go)), 1.0 / uAge), 0.7 * smoothstep(12.0, 60.0, sp)); if (min(h.x, h.y) < 0.0 || max(h.x, h.y) > 1.0) a = 1.0;
  vec4 old = past(h); vec3 p = yc(pack(old.rgb)), e = sqrt(max(m2 / float(AROUND) - m1 * m1, 0.0)) * mix(mix(1.5, 1.0, clamp(sp, 0.0, 1.0)), 4.0, max(tiny, 0.6 * go)); lo = max(lo, m1 - e); hi = min(hi, m1 + e);
  vec3 cc = (lo + hi) * 0.5, u = abs((p - cc) / ((hi - lo) * 0.5 + 1e-4)); float k = max(u.x, max(u.y, u.z)); if (k > 1.0) p = cc + (p - cc) / k;
  vec3 o = min(unpack(clamp(cy(mix(p, c, a)), 0.0, 0.9989)), vec3(900.0)); if (!(o.r + o.g + o.b >= 0.0)) o = vec3(0.0);
#ifdef LITE
  gl_FragColor = vec4(o, 0.0);
#else
  gl_FragColor = vec4(o, mix(clamp(old.a, fl, fh), f / w, a));
#endif
}` };
SH.taaL = Object.assign({}, SH.taa, { def: '#define LITE 1\n' });
// ---------- motion ----------
// the fastest motion in each block of 16 x 16 pixels, then also of the blocks around it: how far the blur has to look
SH.tile = { hdr: true, vs: FS_VS, fs: `uniform sampler2D uGV; uniform float uFrm;
void main() { ivec2 b = ivec2(gl_FragCoord.xy) * 16 + (int(uFrm) & 1), m = textureSize(uGV, 0) - 1; vec2 o = vec2(0.0), s = vec2(m + 1); float l = 0.0;
  for (int i = 0; i < 64; i++) { vec2 v = texelFetch(uGV, min(b + ivec2(i & 7, i >> 3) * 2, m), 0).xy, p = v * s; float q = dot(p, p); if (q > l) { l = q; o = v; } } gl_FragColor = vec4(o, 0.0, 1.0); }` };
SH.tiles = { hdr: true, vs: FS_VS, fs: `uniform sampler2D uA; uniform vec2 uAsp;
void main() { ivec2 b = ivec2(gl_FragCoord.xy), m = textureSize(uA, 0) - 1; vec2 o = vec2(0.0); float l = 0.0;
  for (int i = 0; i < 9; i++) { vec2 v = texelFetch(uA, clamp(b + ivec2(i % 3 - 1, i / 3 - 1), ivec2(0), m), 0).xy, p = v * uAsp; float q = dot(p, p); if (q > l) { l = q; o = v; } } gl_FragColor = vec4(o, 0.0, 1.0); }` };
// ---------- depth of field ----------
// Half the resolution. Samples on a golden-angle spiral; each counts only if its own blur reaches this far, so what is in focus does not run into
// the background. Alpha: how much what is seen here is blurred. uDf: samples, radius (px of the source)
SH.dof = { hdr: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform vec2 uDf;
void main() {
  float turn = 6.2831853 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))), w = 0.0; vec4 s = vec4(0.0);
  for (int i = 0; i < 48; i++) { if (float(i) >= uDf.x) break; float r = sqrt((float(i) + 0.5) / uDf.x) * uDf.y, a = float(i) * 2.39996323 + turn; vec4 t = textureLod(uA, vUV + vec2(cos(a), sin(a)) * r * uPxl, 0.0); float k = clamp(t.a - r + 0.8, 0.0, 1.0) + 1.0e-3; s += min(t, vec4(vec3(60.0), 99.0)) * k; w += k; }
  gl_FragColor = s / w; }` };
// ---------- bloom ----------
// No threshold: a lens scatters a small part of all light, a little of it very far. Halving the picture again and again gives the widths, adding
// them up on the way back the sum
SH.down = { hdr: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform float uFirst;
vec3 t(float x, float y) { return min(texture2D(uA, vUV + vec2(x, y) * uPxl).rgb, vec3(400.0)); }
vec3 k(vec3 a, vec3 b, vec3 c, vec3 d) { vec3 m = (a + b + c + d) * 0.25; return uFirst > 0.5 ? m / (1.0 + max(m.r, max(m.g, m.b)) * 0.05) : m; }
void main() { // 13 taps in five overlapping boxes: small bright dots do not flicker
  vec3 a = t(-2.0, 2.0), b = t(0.0, 2.0), c = t(2.0, 2.0), d = t(-2.0, 0.0), e = t(0.0, 0.0), f = t(2.0, 0.0), g = t(-2.0, -2.0), h = t(0.0, -2.0), i = t(2.0, -2.0), j = t(-1.0, 1.0), l = t(1.0, 1.0), m = t(-1.0, -1.0), n = t(1.0, -1.0);
  gl_FragColor = vec4(k(j, l, m, n) * 0.5 + (k(a, b, d, e) + k(b, c, e, f) + k(d, e, g, h) + k(e, f, h, i)) * 0.125, 1.0); }` };
SH.up = { hdr: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform float uW;
void main() { vec2 p = uPxl; vec3 s = texture2D(uA, vUV).rgb * 4.0;
  s += (texture2D(uA, vUV + vec2(p.x, 0.0)).rgb + texture2D(uA, vUV - vec2(p.x, 0.0)).rgb + texture2D(uA, vUV + vec2(0.0, p.y)).rgb + texture2D(uA, vUV - vec2(0.0, p.y)).rgb) * 2.0;
  s += texture2D(uA, vUV + p).rgb + texture2D(uA, vUV - p).rgb + texture2D(uA, vUV + vec2(p.x, -p.y)).rgb + texture2D(uA, vUV + vec2(-p.x, p.y)).rgb;
  gl_FragColor = vec4(s * uW / 16.0, 1.0); }` };
// ---------- exposure ----------
// One pixel that remembers: how bright the picture is on average (the middle counts more, single bright spots little), and by how many stops the
// exposure follows, slowly, like an eye. uAd: how far it moves in this picture, the brightness (log2) at which it does nothing, how strongly it follows, the most
SH.meter = { hdr: true, vs: FS_VS, fs: `uniform sampler2D uA; uniform sampler2D uB; uniform vec4 uAd;
void main() { float s = 0.0, w = 0.0; for (int i = 0; i < 54; i++) { vec2 p = (vec2(float(i % 9), float(i / 9)) + 0.5) / vec2(9.0, 6.0), q = p - vec2(0.5, 0.54); float k = exp(-3.0 * dot(q, q)); s += clamp(log2(dot(textureLod(uA, p, 0.0).rgb, vec3(0.2126, 0.7152, 0.0722)) + 1.0e-4), -7.0, 2.5) * k; w += k; }
  float m = s / w, e = clamp((uAd.y - m) * uAd.z, -uAd.w, uAd.w), o = texelFetch(uB, ivec2(0), 0).r; if (!(o > -9.0 && o < 9.0)) o = e; gl_FragColor = vec4(mix(o, e, uAd.x), m, 0.0, 1.0); }` };
// ---------- sunbeams ----------
// Past the edges of clouds and aircraft: the light around the sun, where nothing is in front of it, smeared away from the sun in two
// passes of ten samples each. uRay: sun (0..1 of the picture), length of the smear, 1 = first pass (reads the scene)
SH.ray = { hdr: true, lazy: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform sampler2D uCloudC; uniform vec4 uRay; uniform vec2 uAsp;
void main() {
  vec2 d = (uRay.xy - vUV) * uRay.z * 0.1, p = vUV + d * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))); vec3 s = vec3(0.0); float w = 1.0, n = 0.0;
  for (int i = 0; i < 10; i++) {
    if (uRay.w > 0.5) { vec4 t = textureLod(uA, p, 0.0); vec2 q = (p - uRay.xy) * vec2(uAsp.x / uAsp.y, 1.0); s += min(t.rgb, vec3(3.0)) * (w * step(5.0e4, t.a) * textureLod(uCloudC, p, 0.0).a * exp(-dot(q, q) * 7.0)); }
    else s += textureLod(uA, p, 0.0).rgb * w;
    n += w; w *= 0.93; p += d; }
  gl_FragColor = vec4(s / n, 1.0); }` };
// ---------- the finished picture ----------
// The vertex shader looks up how much of the sun is visible (clouds, aircraft in front of it) and the exposure.
SH.final = { hdr: true, vs: `attribute vec2 aPos; varying vec2 vUV; varying vec4 vSun; varying float vEx; uniform vec4 uSunP; uniform sampler2D uD; uniform sampler2D uCloudC; uniform float uAspV; uniform sampler2D uExpT;
void main() { vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); float v = 0.0; vEx = exp2(textureLod(uExpT, vec2(0.5), 0.0).r);
  if (uSunP.z > 0.0) { for (int i = 0; i < 9; i++) { vec2 o = vec2(float(i % 3) - 1.0, float(i / 3) - 1.0) * 0.006; vec2 q = uSunP.xy + o * vec2(uAspV, 1.0); if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) v += step(5.0e4, textureLod(uD, q, 0.0).a) * pow(textureLod(uCloudC, q, 0.0).a, 2.0) / 9.0; } }
  vSun = vec4(uSunP.xy, v * uSunP.z, uSunP.w); }`,
  fs: GLSL_OUT + GLSL_PACK + `varying vec2 vUV; varying vec4 vSun; varying float vEx; uniform sampler2D uA; uniform sampler2D uB; uniform sampler2D uC; uniform sampler2D uGV; uniform sampler2D uRe; uniform sampler2D uGrade; uniform vec2 uAsp; uniform vec4 uScr; uniform vec4 uLens; uniform vec4 uHurt; uniform vec4 uHow; uniform vec4 uTone; uniform float uTime; uniform vec3 uSunCol; uniform vec4 uHeat[4]; uniform float uRays;
// uLens: share of the light the lens scatters (bloom), vignette, lens ghosts, grain; uHurt: damage colour strength, grey-out (high G), tunnel vision, saturation
// uHow: shutter time as a part of the time between two pictures, samples of the motion blur, sharpening, depth of field on; uTone: contrast, warmth, one over the weight of the bloom, colour fringes
float disc(vec2 p, float r, float e) { return smoothstep(r, r - e, length(p)); }
float rnd2(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
// What moved while the shutter was open leaves a trace along its way. Every sample stands for one moment: something faster and nearer may have
// covered this place then, or this thing itself was elsewhere and what lies behind it showed; otherwise it looked as it does now. So
// what stands still stays sharp and nothing runs over what is in front of it. t: longest way around here. Alpha: the part of the time in which this
// place looked as it does now
vec4 smear(vec2 uv, vec3 c, vec2 t) {
  ivec2 m = textureSize(uGV, 0) - 1; vec2 s = vec2(m + 1), way = uAsp * uHow.x * 0.5; ivec2 at = clamp(ivec2((uv + uScr.zw) * s), ivec2(0), m); float L = length(t * way), n = min(uHow.y, ceil(L * 0.75) + 3.0);
  vec4 v = texelFetch(uGV, at, 0); float z = v.a, r = max(length(v.xy * way), 0.5), j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))), own = 0.0; vec3 o = vec3(0.0); vec2 off = vec2(0.0);
  // the outline of a fast thing (a propeller blade) is mixed into the still pixels beside it: their colour is taken a little further away
  for (int i = 0; i < 4; i++) { ivec2 g = i < 2 ? ivec2(i * 2 - 1, 0) : ivec2(0, i * 2 - 5); vec4 b = texelFetch(uGV, clamp(at + g, ivec2(0), m), 0); if (b.a < z * 0.98 - 0.02 && length((b.xy - v.xy) * way) > 2.0) off -= vec2(g); }
  if (dot(off, off) > 0.5) c = min(textureLod(uA, uv + normalize(off) * 1.4 / s, 0.0).rgb, vec3(60.0));
  for (int i = 0; i < 24; i++) { if (float(i) >= n) break;
    float k = (float(i) + j) / n * 2.0 - 1.0, d = abs(k) * L; vec2 p = uv + t * (uHow.x * 0.5 * k); ivec2 q = clamp(ivec2((p + uScr.zw) * s), ivec2(0), m);
    v = texelFetch(uGV, q, 0); float zi = v.a, ri = max(length(v.xy * way), 0.5), e = 0.02 * min(z, zi) + 0.02;
    float a = clamp(1.0 - (zi - z) / e, 0.0, 1.0) * smoothstep(1.1, 0.85, d / ri) + clamp(1.0 - (z - zi) / e, 0.0, 1.0) * smoothstep(1.1, 0.85, d / r); a = min(a, 1.0); own += 1.0 - a; o += a > 0.0 ? mix(c, min(textureLod(uA, p, 0.0).rgb, vec3(60.0)), a) : c; }
  return vec4(o, own) / n;
}
// a little sharper than the filters over time leave it; less where the contrast is high already
vec3 crisp(vec2 uv, vec3 c, float k) {
  vec2 p = 1.0 / uAsp; vec3 m = pack(c), n = pack(textureLod(uA, uv + vec2(0.0, p.y), 0.0).rgb), s = pack(textureLod(uA, uv - vec2(0.0, p.y), 0.0).rgb), e = pack(textureLod(uA, uv + vec2(p.x, 0.0), 0.0).rgb), w = pack(textureLod(uA, uv - vec2(p.x, 0.0), 0.0).rgb);
  vec3 lo = min(m, min(min(n, s), min(e, w))), hi = max(m, max(max(n, s), max(e, w))), q = sqrt(clamp(min(lo, 1.0 - hi) / max(hi, 1e-3), 0.0, 1.0)) * -k; return unpack(clamp((m + (n + s + e + w) * q) / (1.0 + 4.0 * q), 0.0, 0.9989));
}
void main() {
  vec2 uv = vUV, as = vec2(uAsp.x / uAsp.y, 1.0);
  for (int i = 0; i < 2; i++) { vec4 h = uHeat[i * 2 + 1]; if (h.z <= 0.0) continue;   // hot air behind the engines: it trembles and flows aft (Post.haze)
    vec2 a = uHeat[i * 2].xy * as, b = uHeat[i * 2].zw * as - a, q = vUV * as - a; float l = max(length(b), 1e-4); vec2 d = b / l, n = vec2(-d.y, d.x), s = vec2(dot(q, d), dot(q, n)); float m = clamp(s.x / l, 0.0, 1.0), r = mix(h.x, h.y, m), e = length(vec2(s.x - m * l, s.y)) / r, w = uTime * 24.0;
    if (e > 2.0) continue; s /= r; uv += (d * sin(s.x * 3.9 - w + sin(s.y * 3.7 + w * 0.31)) + n * sin(s.x * 5.3 - w * 1.17 + cos(s.y * 4.9 - w * 0.23))) * (exp(-e * e * 1.6) * h.z * r * (1.0 - 0.7 * m)) / as; }
  vec4 t = textureLod(uA, uv, 0.0); vec3 c = t.rgb; float noise = rnd2(gl_FragCoord.xy + fract(uTime) * 61.0), vg = length((vUV - 0.5) * vec2(1.12, 1.0)); vec2 mv = vec2(0.0); float ml = 0.0;
  if (uHow.y > 0.5) { mv = textureLod(uRe, uv + (vec2(noise, fract(noise * 57.31)) - 0.5) * 8.0 * uScr.xy, 0.0).xy; float l = length(mv * uAsp) * uHow.x, most = 0.042 * uAsp.y; if (l > most) mv *= most / l; if (l < 1.0) mv = vec2(0.0); else ml = l; }
  vec3 cr = uHow.z > 0.0 ? crisp(uv, c, uHow.z) - c : vec3(0.0); if (ml > 0.0) { vec4 b = smear(uv, c, mv); c = b.rgb; cr *= b.a * b.a; } c = max(c + cr, 0.0);   // a trace has no edges to sharpen
  // out of focus: where the blur is the same as all around. In between lie the outlines of sharp things, which stay as they are; motion hides it
  if (uHow.w > 0.5 && t.a > 0.1) { vec4 g = textureLod(uGrade, uv, 0.0); c = mix(c, g.rgb, smoothstep(0.8, 1.0, t.a / max(g.a, 0.2)) * smoothstep(0.2, 1.1, g.a) * smoothstep(5.0, 1.0, ml)); }
  if (uTone.w > 0.0 && vg > 0.42 && ml == 0.0) { vec2 o = (vUV - 0.5) * (uTone.w * smoothstep(0.42, 0.9, vg)); c.r = mix(c.r, textureLod(uA, uv + o, 0.0).r, 0.75); c.b = mix(c.b, textureLod(uA, uv - o, 0.0).b, 0.75); }   // the rim of a lens does not bring all colours to the same place
  c = mix(c, textureLod(uB, vUV, 0.0).rgb * uTone.z, uLens.x);
  if (uRays > 0.0) c += texture2D(uC, vUV).rgb * (uRays * (1.0 - 0.9 * vSun.z));   // hardly any while the sun is in the clear: then its glare is enough
  c *= vEx;
  // glare of the sun in the lens: a wide veil and a few faint reflections along the line through the picture centre
  if (vSun.z > 0.001) {
    vec2 p = (vUV - vSun.xy) * as; float r = length(p); vec3 sc = uSunCol / max(uSunCol.r, 0.2);
    c += sc * vSun.z * (0.08 / (1.0 + r * r * 42.0) + 0.26 * exp(-r * 16.0));
    float an = atan(p.y, p.x); c += sc * vSun.z * 0.22 * exp(-r * 7.5) * (0.35 + 0.65 * pow(abs(sin(an * 3.0 + 0.4)), 26.0)) * uLens.z;
    vec2 ax = (0.5 - vSun.xy) * as, m = (vUV - 0.5) * as; float edge = smoothstep(0.02, 0.5, length(ax)) * uLens.z * vSun.z;
    c += edge * (vec3(0.018, 0.034, 0.03) * disc(m - ax * 0.42, 0.055, 0.04) + vec3(0.03, 0.018, 0.008) * disc(m - ax * 0.78, 0.024, 0.016) + vec3(0.01, 0.02, 0.034) * (disc(m - ax * 1.3, 0.125, 0.05) - 0.7 * disc(m - ax * 1.3, 0.108, 0.06)) + vec3(0.018, 0.011, 0.026) * disc(m + ax * 0.35, 0.036, 0.024));
  }
  c *= 1.0 - uLens.y * smoothstep(0.28, 0.86, vg);
  // the grade: contrast around middle grey and the balance of the light before the film curve, shadows a touch cooler and lights a touch warmer after it
  c = 0.18 * pow(max(c, 0.0) / 0.18, vec3(uTone.x)) * vec3(1.0 + uTone.y, 1.0, 1.0 - uTone.y); c = toneCurve(c);
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(vec3(l), c, uHurt.w * (1.0 - 0.9 * uHurt.y)); c *= mix(vec3(0.965, 1.0, 1.045), vec3(1.018, 1.0, 0.97), smoothstep(0.05, 0.75, l));
  c *= 1.0 - uHurt.z * smoothstep(0.62 - 0.42 * uHurt.z, 0.8 - 0.3 * uHurt.z, vg);
  c = mix(c, vec3(0.42, 0.02, 0.0) * (0.35 + l), uHurt.x * smoothstep(0.22, 0.8, vg));
  c += (noise - 0.5) * (uLens.w * (1.0 - 0.6 * l) + 0.004);   // film grain; it also hides the steps of eight bits in the sky
  gl_FragColor = vec4(c, dot(c, vec3(0.299, 0.587, 0.114)));
}` };
// edge smoothing within one picture (FXAA), where the pictures over time are switched off (film tools)
SH.fxaa = { hdr: true, lazy: true, rare: true, vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; uniform vec2 uPxl; uniform vec2 uOpt;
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
  gl_FragColor = vec4(c, 1.0);
}` };
// a small picture within the picture (weapon bays): four looks per pixel, the same exposure and tone curve
SH.inset = { hdr: true, lazy: true, vs: FS_VS, fs: GLSL_OUT + `varying vec2 vUV; uniform sampler2D uA; uniform sampler2D uExpT; uniform vec2 uPxl;
void main() { vec2 p = uPxl; vec3 c = min(textureLod(uA, vUV + p, 0.0).rgb, vec3(4.0)) + min(textureLod(uA, vUV - p, 0.0).rgb, vec3(4.0)) + min(textureLod(uA, vUV + vec2(p.x, -p.y), 0.0).rgb, vec3(4.0)) + min(textureLod(uA, vUV + vec2(-p.x, p.y), 0.0).rgb, vec3(4.0));
  gl_FragColor = vec4(toneCurve(c * 0.25 * exp2(textureLod(uExpT, vec2(0.5), 0.0).r)), 1.0); }` };
SH.copy = { vs: FS_VS, fs: `varying vec2 vUV; uniform sampler2D uA; void main() { gl_FragColor = vec4(texture2D(uA, vUV).rgb, 1.0); }` };

const Post = {
  chain: null, ldr: null, hist: null, i: 0, age: 1, last: null, hurt: 0, grey: 0, tunnel: 0, sat: 1.05, heat: new Float32Array(16), hot: [new V3(), new V3()], vign: 0.3, ghosts: 1, lens: new Float32Array(4), hp: new Float32Array(4), sp: new Float32Array(4), tone: new Float32Array(4),
  blurOn: true, dofOn: true, shutter: 1 / 110, ev: 0,   // switches in the settings; the shutter stays open this long (s)
  focus: { d: 20, far: 0, near: 0, air: 0 },   // set for every picture by who draws it: distance in focus, blur of what lies far behind it and right in front of the eye (px on a screen 1080 px high), see SH.taa
  size() {
    const n = GFX.bloom, w0 = Math.max(2, R.W >> 1), h0 = Math.max(2, R.H >> 1);
    if (!this.chain || this.chain.length !== n || this.chain[0].w !== w0 || this.chain[0].h !== h0) {
      if (this.chain) this.chain.forEach(t => R.free(t)); this.chain = [];
      for (let i = 0; i < n; i++) this.chain.push(R.target(Math.max(2, w0 >> i), Math.max(2, h0 >> i), { fmt: 'f16' }));
    }
    if (!this.meter) { this.meter = [0, 1].map(() => R.target(1, 1, { fmt: 'f16', nearest: true })); this.mi = 0; this.metered = false; }
  },
  // The air behind the engines is hot and makes everything behind it tremble: for the two nearest of these aircraft. In the shader every one is a widening
  // tube from the nozzles aft: its two ends in the picture, how wide it is there (picture heights) and how strong. What lies beside or behind the eye is left out
  haze(list) {
    const H = this.heat, C = R.cam, V = [], [a, b] = this.hot, k = C.px / R.H; H.fill(0); if (R.direct || GFX.q < 2 || UI.prefs.reduceMotion) return;
    for (const pl of list) { const F = pl.vm && pl.vm.flames; if (pl.alive && F && F.length) { const d = pl.pos.dist(C.pos); if (d < 260) V.push([d, pl]); } } V.sort((p, q) => p[0] - q[0]);
    for (let i = 0; i < 2 && i < V.length; i++) {
      const pl = V[i][1], F = pl.vm.flames, f = F[0], x = F.length > 1 ? 0 : f.p[0], r = f.r + Math.abs(f.p[0] - x), o = i * 8;
      a.set(x, f.p[1], f.p[2] + 0.2).rot(pl.q).add(pl.pos).sub(C.pos).irot(C.q); b.set(x, f.p[1], f.p[2] + 6 + 8 * pl.abK).rot(pl.q).add(pl.pos).sub(C.pos).irot(C.q); if (a.z > -1.2) continue;
      if (b.z > -1.2) b.sub(a).scale((-1.2 - a.z) / b.z).add(a); const P = (p, j) => { H[o + j] = 0.5 + C.ox / R.cssW - p.x / p.z * C.px / R.W; H[o + j + 1] = 0.5 - C.oy / R.cssH - p.y / p.z * k; }; P(a, 0); P(b, 2);
      H[o + 4] = r * 1.1 * k / -a.z; H[o + 5] = r * 1.9 * k / -b.z; H[o + 6] = (0.022 + 0.022 * pl.abK) * smooth(260, 120, V[i][0]);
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
  // the pictures over time -> texture with the size of the canvas
  taa(G, w, h) {
    const gl = R.gl; if (!this.hist || this.hist[0].w !== w || this.hist[0].h !== h) { if (this.hist) this.hist.forEach(t => R.free(t)); this.hist = [0, 1].map(() => R.target(w, h, { fmt: 'f16' })); this.age = 0; }
    this.age = R.prev.cut ? 1 : Math.min(this.age + 1, 64); const o = this.hist[this.i], t = this.hist[this.i ^= 1], p = R.use(GFX.q > 1 ? R.P.taa : R.P.taaL), F = this.focus, k = this.dof ? h / 1080 : 0;
    R.bindTarget(t); R.bindTex(9, G.S); R.bindTex(29, G.X); R.bindTex(27, o.tex[0]); gl.uniform4f(p.u.uOut, w, h, 1 / w, 1 / h); gl.uniform1f(p.u.uAge, this.age); gl.uniform4f(p.u.uFocus, F.d, F.far * k, F.near * k, F.air); R.full(p); return t;
  },
  // the longest ways that things moved, per block
  ways(G) {
    const a = Math.ceil(G.w / 16), b = Math.ceil(G.h / 16); if (!this.tl || this.tl[0].w !== a || this.tl[0].h !== b) { if (this.tl) this.tl.forEach(t => R.free(t)); this.tl = [0, 1].map(() => R.target(a, b, { fmt: 'g16', nearest: true })); }
    let p = R.use(R.P.tile); R.bindTarget(this.tl[0]); R.full(p); p = R.use(R.P.tiles); R.bindTarget(this.tl[1]); R.bindTex(9, this.tl[0].tex[0]); R.gl.uniform2f(p.u.uAsp, G.w, G.h); R.full(p); return this.tl[1].tex[0];
  },
  soften(src) {
    const gl = R.gl, a = src.w >> 1, b = src.h >> 1, F = this.focus, r = Math.max(F.far, F.near) * src.h / 1080; if (!this.df || this.df.w !== a || this.df.h !== b) { R.free(this.df); this.df = R.target(a, b, { fmt: 'f16' }); }
    const p = R.use(R.P.dof); R.bindTarget(this.df); R.bindTex(9, src.tex[0]); gl.uniform2f(p.u.uPxl, 1 / src.w, 1 / src.h); gl.uniform2f(p.u.uDf, r < 2.5 ? 8 : GFX.q > 3 ? 44 : GFX.q > 2 ? 30 : 18, r); R.full(p); return this.df.tex[0];
  },
  run() {
    const gl = R.gl; if (!R.gl2) return;
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); R.blend(null);
    if (R.direct) { const p = R.use(R.P.copy); R.bindTarget(null); R.bindTex(9, R.scene.tex[0]); R.full(p); gl.depthMask(true); gl.activeTexture(gl.TEXTURE0); return; }
    this.size(); const G = R.main, S = G.S, C = this.chain, taa = GFX.taa, cw = taa ? R.cv.width : R.W, ch = taa ? R.cv.height : R.H, calm = typeof UI !== 'undefined' && UI.prefs && UI.prefs.reduceMotion; let p;
    this.dof = taa && this.dofOn && GFX.q > 1 && Math.max(this.focus.far, this.focus.near) > 0.05; R.bindTex(21, G.V); R.bindTex(22, G.D);
    const src = taa ? this.taa(G, cw, ch) : { tex: [S], w: R.W, h: R.H }; this.last = taa ? src.tex[0] : null;
    const blur = taa && this.blurOn && !calm && this.age > 1 ? Math.min(1, this.shutter / Math.max(R.dt, 1e-3)) : 0; if (blur) R.bindTex(29, this.ways(G)); if (this.dof) R.bindTex(28, this.soften(src));
    p = R.use(R.P.down);
    for (let i = 0; i < C.length; i++) { const s = i ? C[i - 1] : src; R.bindTarget(C[i]); R.bindTex(9, s.tex[0]); gl.uniform2f(p.u.uPxl, 1 / s.w, 1 / s.h); gl.uniform1f(p.u.uFirst, i ? 0 : 1); R.full(p); }
    // how bright is it? Read from a small version of the picture, before the bloom is added up in it
    { const a = this.meter[this.mi], b = this.meter[this.mi ^= 1], k = !this.metered || R.prev.cut || !taa ? 1 : 1 - Math.exp(-R.dt * 1.4), E = Env.sky.eye || EYES; p = R.use(R.P.meter); R.bindTarget(b); R.bindTex(9, C[Math.min(3, C.length - 1)].tex[0]); R.bindTex(10, a.tex[0]); gl.uniform4f(p.u.uAd, k, E[0], this.auto === false ? 0 : E[1], E[2]); R.full(p); this.metered = Env.ready; R.bindTex(30, b.tex[0]); }
    p = R.use(R.P.up); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); const wide = 0.8; let sum = 1;
    for (let i = C.length - 1; i > 0; i--) { R.bindTarget(C[i - 1]); R.bindTex(9, C[i].tex[0]); gl.uniform2f(p.u.uPxl, 1 / C[i].w, 1 / C[i].h); gl.uniform1f(p.u.uW, wide); R.full(p); sum = 1 + sum * wide; }
    R.blend(null);
    // where the sun is in the picture
    const m = R.cam.vp, s = Env.sun, w = m[3] * s.x + m[7] * s.y + m[11] * s.z, sp = this.sp;
    sp[0] = w > 0 ? (m[0] * s.x + m[4] * s.y + m[8] * s.z) / w * 0.5 + 0.5 : -9; sp[1] = w > 0 ? (m[1] * s.x + m[5] * s.y + m[9] * s.z) / w * 0.5 + 0.5 : -9; sp[2] = w > 0 && Math.abs(sp[0] - 0.5) < 0.6 && Math.abs(sp[1] - 0.5) < 0.6 ? 1 : 0; sp[3] = 0;
    const beams = this.beams(S, sp); if (!taa && (!this.ldr || this.ldr.w !== R.W || this.ldr.h !== R.H)) { R.free(this.ldr); this.ldr = R.target(R.W, R.H, { fmt: 'rgba8' }); }
    p = R.use(R.P.final); R.bindTarget(taa ? null : this.ldr); const u = p.u;
    R.bindTex(9, src.tex[0]); R.bindTex(10, C[0].tex[0]); R.bindTex(12, S); if (beams) R.bindTex(11, this.ray[1].tex[0]); gl.uniform1f(u.uRays, beams);
    const L = this.lens, H = this.hp, T = this.tone; L[0] = 0.05; L[1] = this.vign; L[2] = this.ghosts; L[3] = 0.01; H[0] = this.hurt; H[1] = this.grey; H[2] = this.tunnel; H[3] = this.sat; T[0] = 1.05; T[1] = Env.sky.warm || 0; T[2] = 1 / sum; T[3] = GFX.q > 2 && taa ? 0.0016 : 0;
    gl.uniform4fv(u.uLens, L); gl.uniform4fv(u.uHurt, H); gl.uniform4fv(u.uTone, T); gl.uniform4fv(u.uSunP, sp); gl.uniform2f(u.uAsp, cw, ch); gl.uniform1f(u.uAspV, ch / cw); gl.uniform4fv(u.uHeat, this.heat); gl.uniform4f(u.uHow, blur, blur ? GFX.blur : 0, taa ? clamp(0.15 + 0.06 * (cw / R.W - 1), 0.12, 0.2) : 0, this.dof ? 1 : 0); R.full(p);
    if (!taa) { p = R.use(R.get('fxaa')); R.bindTarget(null); R.bindTex(9, this.ldr.tex[0]); gl.uniform2f(p.u.uPxl, 1 / R.W, 1 / R.H); gl.uniform2f(p.u.uOpt, 1, 0); R.full(p); }
    gl.depthMask(true); gl.enable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0);
  },
  // the small picture G into a square of the canvas
  inset(G, x, y, w) {
    const gl = R.gl, p = R.use(R.get('inset')); R.bindTarget(null); gl.viewport(x, y, w, w); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); R.blend(null); R.bindTex(9, G.S); gl.uniform2f(p.u.uPxl, 0.25 / w, 0.25 / w); R.full(p);
    gl.viewport(0, 0, R.cv.width, R.cv.height); gl.enable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0);
  },
};
const EYES = [-2.2, 0.35, 0.6];   // see SH.meter: brightness at which the exposure of a scene is right, how strongly it follows, the most (stops)
