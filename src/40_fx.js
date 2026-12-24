// ===================== effects: smoke, fire, sparks, trails, streaks =====================
// Particles live on the CPU and are drawn as instanced quads, far to near, in one premultiplied pass: smoke covers what is
// behind it, fire and glow add light (HDR), so everything mixes in the right order.
// kinds: 0 smoke (lit by the sun), 1 glow (soft light), 2 fireball (burns out into smoke), 3 spark (streak along its path)
// Everything goes to the graphics card relative to the camera: a float is too coarse for places tens of kilometres from the middle of the arena.
const GLSL_SOFT = `
#ifdef HDR
uniform sampler2D uAOt; uniform float uSoft;
// smoke thins out where something solid stands in it, instead of ending in a hard line. z: how far ahead of the camera, w: over how many metres
float soft(float z, float w) { return uSoft < 0.5 ? 1.0 : clamp((textureLod(uAOt, gl_FragCoord.xy * uScr.xy, 0.0).g - z) / w + 0.5, 0.0, 1.0); }
#else
float soft(float z, float w) { return 1.0; }
#endif
`;
SH.part = {
  vs: `attribute vec2 aPos; attribute vec4 aP; attribute vec4 aCol; attribute vec4 aI; attribute vec3 aVel;
uniform mat4 uVR; uniform vec3 uRt; uniform vec3 uUp; uniform float uPx;
varying vec2 vUV; varying vec4 vC; varying vec4 vI; varying float vS; varying vec3 vP;
void main() {
  vec3 c = aP.xyz; float s = length(c), k = aI.x; vec2 q = aPos; float sz = aP.w * 0.5; vec3 w;
  if (k > 2.5) { // streak: a thin quad from the particle back along its velocity, never thinner than a pixel
    vec3 v = aVel * 0.03, sd = cross(v, c); sd = normalize(sd + vec3(1e-5)) * max(sz, s / uPx * 0.9); w = c + sd * q.x - v * (0.5 - 0.5 * q.y); }
  else { float a = aI.y * 6.2832, cs = cos(a), sn = sin(a); vec2 r = vec2(q.x * cs - q.y * sn, q.x * sn + q.y * cs); sz = max(sz, s / uPx * 0.7); w = c + (uRt * r.x + uUp * r.y) * sz; }
  vUV = q; vC = aCol; vI = aI; vS = s; vP = c; gl_Position = uVR * vec4(w, 1.0);
  if (k > 0.5 && k < 1.5) vC.a *= smoothstep(0.1, 1.5, s / aP.w);   // the glow around a light does not fill the whole picture when the camera is in the middle of it
}`,
  fs: GLSL_ENV + GLSL_VEIL + GLSL_REACT + GLSL_SOFT + `
varying vec2 vUV; varying vec4 vC; varying vec4 vI; varying float vS; varying vec3 vP; uniform sampler2D uNoise; uniform vec3 uRt2; uniform vec3 uUp2; uniform float uSunVis;
void main() {
  float r2 = dot(vUV, vUV); if (r2 >= 1.0) discard; float r = sqrt(r2), k = vI.x, age = vI.z, vl = veil(vS); react(0.0, 0.0);
  if (k > 2.5) { float e = (1.0 - vUV.x * vUV.x) * (0.5 + 0.5 * vUV.y); vec3 c = vC.rgb * vC.a * e * e * vl; gl_FragColor = outAdd(c); react(clamp(c.r * uExpo, 0.0, 1.0), 0.0); return; }
  if (k > 0.5 && k < 1.5) { float g = 1.0 - r; vec3 c = vC.rgb * (vC.a * vl * ((1.0 / (1.0 + 42.0 * r2) - 0.0233) * 1.5 * g + pow(g, 7.0) * 1.6)); gl_FragColor = outAdd(c); react(clamp(c.r * uExpo * 0.12, 0.0, 0.6), 0.0); return; }
  // billowing shape: two scales of noise eat into a soft ball, more as it ages
  vec2 q = vUV * 0.19 + vec2(vI.y * 5.3, vI.y * 9.1); vec4 n0 = texture2D(uNoise, q + age * 0.02), n1 = texture2D(uNoise, q * 2.6 - age * 0.05);
  float n = n0.r * 0.62 + n1.r * 0.38, d = smoothstep(1.0, 0.25, r + (0.52 - n) * (1.5 + 0.7 * age)) * smoothstep(1.0, 0.72, r);
  vec2 g2 = vUV + (vec2(texture2D(uNoise, q + vec2(0.012, 0.0)).r, texture2D(uNoise, q + vec2(0.0, 0.012)).r) - n0.r) * -7.0;
  vec3 dv = vP / vS, N = normalize(uRt2 * g2.x + uUp2 * g2.y - dv * (0.45 + sqrt(max(1.0 - r2, 0.0))));
  float nl = dot(N, uSunDir), wrap = clamp(nl * 0.55 + 0.45, 0.0, 1.0), thru = pow(max(dot(dv, uSunDir), 0.0), 5.0) * (1.0 - d * 0.7);
  vec3 alb = pow(vC.rgb, vec3(2.2)), c = alb * (uSunCol * uSunVis * (0.055 + 0.3 * wrap * wrap + 0.3 * thru) + mix(uAmbD + uAmbS * 0.4, uAmbU * 1.6 + uAmbS * 0.5, 0.5 + 0.5 * N.y));
  float a = vC.a * d * soft(vS * dot(dv, cross(uUp2, uRt2)), k > 1.5 ? 3.0 : 1.2);
  if (k > 1.5) { // fireball: temperature falls outward, with the noise and with age
    float t = clamp(1.25 - age * 1.55 - r * 0.62 + (n - 0.5) * 1.5, 0.0, 1.3);
    vec3 e = vec3(1.0, 0.3, 0.05) * smoothstep(0.12, 0.62, t) * 1.1 + vec3(1.0, 0.62, 0.25) * smoothstep(0.5, 1.1, t) * 2.6 + vec3(0.9, 0.85, 0.7) * smoothstep(0.95, 1.3, t) * 4.0;
    vec3 T, L; air(dv, vS, T, L); a *= vl; gl_FragColor = outOver(c * T + L, a); gl_FragColor.rgb += outAdd(e * d * vl * vI.w).rgb; react(a * 0.6, a); return; }
  a *= vl * smoothstep(0.0, 1.0, vS / (0.6 + vI.w)); gl_FragColor = outOver(aerial(c, dv, vS), a); react(a * 0.3, a);
}`,
};
// ribbons that follow missiles, wing tips, burning aircraft
SH.trail = {
  vs: `attribute vec3 aPos; attribute vec3 aDir; attribute vec4 aInfo; attribute vec4 aCol; uniform mat4 uVR; uniform float uPx;
varying vec4 vC; varying vec4 vI; varying vec3 vSd; varying vec3 vP;
void main() { float s = length(aPos); vec3 sd = normalize(cross(aDir, aPos) + vec3(1e-6)); float w = max(aInfo.y, s / uPx * 0.75);
  vC = aCol; vC.a *= min(1.0, aInfo.y / w * 1.3); vI = aInfo; vSd = sd; vP = aPos + sd * (w * aInfo.x); gl_Position = uVR * vec4(vP, 1.0); }`,
  fs: GLSL_ENV + GLSL_VEIL + GLSL_REACT + `varying vec4 vC; varying vec4 vI; varying vec3 vSd; varying vec3 vP; uniform sampler2D uNoise; uniform float uSunVis;
void main() {
  float s = length(vP); vec3 dv = vP / s; float v = vI.x, age = vI.z, u = vI.w;
  float n = texture2D(uNoise, vec2(u * 0.011, v * 0.13 + u * 0.0007)).r * 0.6 + texture2D(uNoise, vec2(u * 0.037, v * 0.31 + 0.4)).r * 0.4;
  float e = abs(v) + (0.5 - n) * (0.5 + 1.3 * age), d = smoothstep(1.0, 0.12, e) * mix(1.0, smoothstep(0.32, 0.62, n), age * 0.8);
  vec3 up = normalize(cross(vSd, dv)), N = normalize(vSd * v - dv * sqrt(max(1.0 - v * v, 0.02)) + (n - 0.5) * 0.9 * up);
  float wrap = clamp(dot(N, uSunDir) * 0.55 + 0.45, 0.0, 1.0), thru = pow(max(dot(dv, uSunDir), 0.0), 5.0);
  vec3 alb = pow(vC.rgb, vec3(2.2)), c = alb * (uSunCol * uSunVis * (0.05 + 0.32 * wrap * wrap + 0.25 * thru) + mix(uAmbD + uAmbS * 0.4, uAmbU * 1.6 + uAmbS * 0.5, 0.5 + 0.5 * N.y));
  float a = vC.a * d * veil(s) * smoothstep(1.0, 7.0, s); gl_FragColor = outOver(aerial(c, dv, s), a); react(a * 0.3, a);
}`,
};
SH.fx = {
  vs: `attribute vec3 aPos; attribute vec4 aCol; attribute vec2 aUV; uniform mat4 uVR;
varying vec4 vC; varying vec2 vUV; varying float vS; void main() { vC = aCol; vUV = aUV; vS = length(aPos); gl_Position = uVR * vec4(aPos, 1.0); }`,
  fs: GLSL_OUT + GLSL_VEIL + GLSL_REACT + `varying vec4 vC; varying vec2 vUV; varying float vS;
void main() { float cap = max(vUV.x - 0.9, 0.0) * 10.0, e = max(1.0 - sqrt(vUV.y * vUV.y + cap * cap), 0.0), a = vC.a * (e * e * 0.6 + pow(e, 7.0) * 2.4) * mix(0.12, 1.0, vUV.x * vUV.x) * smoothstep(0.0, 0.35, vUV.x); vec3 c = mix(vC.rgb, vec3(1.0, 0.93, 0.8), pow(e, 5.0) * 0.6);
#ifdef HDR
  c *= a * veil(vS); gl_FragColor = outAdd(c); react(clamp(c.r * uExpo * 0.5, 0.0, 1.0), 0.0);
#else
  gl_FragColor = vec4(c * min(a, 1.0), min(a, 1.0) * 0.55);
#endif
}`,
};

const FX = {
  MAX: 5000, ST: 18, n: 0, P: null, d: null, budget: 1, buf: null, ord: null, dep: null, light: [], cnt: 0,
  init() {
    this.P = new Float32Array(this.MAX * this.ST); this.d = new Float32Array(this.MAX * 15); this.ord = new Uint32Array(this.MAX); this.dep = new Float32Array(this.MAX);
    const gl = R.gl; this.buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.buf); gl.bufferData(gl.ARRAY_BUFFER, this.d.byteLength, gl.DYNAMIC_DRAW);
    this.quad = R.mesh(new Float32Array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]), 'p2'); Trails.init();
  },
  clear() { this.n = 0; this.light.length = 0; Trails.clear(); },
  // a light source seen this frame only (burning flares, rocket motors, lamps): kind 1 without any simulation
  glow(x, y, z, size, r, g, b, a) { const G = this.once || (this.once = new Float64Array(8 * 800)); if (this.ng >= 800) return; const o = (this.ng++) * 8; G[o] = x; G[o + 1] = y; G[o + 2] = z; G[o + 3] = size; G[o + 4] = r; G[o + 5] = g; G[o + 6] = b; G[o + 7] = a; }, ng: 0,
  // p: position, v: velocity, life seconds, s0->s1 size (m), rgb, alpha, drag (1/s), grav (m/s^2, negative rises), kind (see top), heat (fire brightness)
  emit(px, py, pz, vx, vy, vz, life, s0, s1, r, g, b, a, drag, grav, kind, heat) {
    if (this.n >= this.MAX) return;
    const P = this.P, o = this.n++ * this.ST;
    P[o] = px; P[o + 1] = py; P[o + 2] = pz; P[o + 3] = vx; P[o + 4] = vy; P[o + 5] = vz;
    P[o + 6] = life; P[o + 7] = life; P[o + 8] = s0; P[o + 9] = s1; P[o + 10] = r; P[o + 11] = g; P[o + 12] = b; P[o + 13] = a; P[o + 14] = drag; P[o + 15] = grav; P[o + 16] = kind || 0; P[o + 17] = heat === undefined ? 1 : heat;
  },
  update(dt) {
    const P = this.P, ST = this.ST;
    let i = 0;
    while (i < this.n) {
      const o = i * ST;
      P[o + 6] -= dt;
      if (P[o + 6] <= 0) { // swap-remove
        const last = (--this.n) * ST;
        if (last !== o) for (let k = 0; k < ST; k++) P[o + k] = P[last + k];
        continue;
      }
      const drag = Math.exp(-P[o + 14] * dt);
      P[o + 3] *= drag; P[o + 4] = P[o + 4] * drag - P[o + 15] * dt; P[o + 5] *= drag;
      P[o] += P[o + 3] * dt; P[o + 1] += P[o + 4] * dt; P[o + 2] += P[o + 5] * dt;
      if (P[o + 1] < 0.3 && P[o + 16] === 0) { P[o + 1] = 0.3; P[o + 4] = Math.max(0, P[o + 4]); }
      i++;
    }
    for (let k = this.light.length - 1; k >= 0; k--) { const l = this.light[k]; l.t += dt; if (l.t > l.life) this.light.splice(k, 1); }
    Trails.update(dt);
  },
  // brief light from an explosion or flare; the two strongest near the camera light up the aircraft
  flash(p, power, life, r, g, b) { this.light.push({ x: p.x, y: p.y, z: p.z, p: power, t: 0, life, r, g, b }); if (this.light.length > 24) this.light.shift(); },
  lights(extra) {
    const c = R.cam.pos, L = this.light, best = [extra || null, null], w = l => l.p * (1 - l.t / l.life) / (1 + ((l.x - c.x) ** 2 + (l.y - c.y) ** 2 + (l.z - c.z) ** 2) * 1e-4);
    let b0 = extra ? 1e9 : 0, b1 = 0; for (const l of L) { const k = w(l); if (k > b0) { best[1] = best[0]; b1 = b0; best[0] = l; b0 = k; } else if (k > b1) { best[1] = l; b1 = k; } }
    for (let i = 0; i < 2; i++) { const l = best[i]; if (!l) { Env.flash(i, c, 1, 0, 0, 0); continue; } const k = l.p * Math.pow(1 - l.t / l.life, 1.5); Env.flash(i, l, l.soft || 40, l.r * k, l.g * k, l.b * k); }
  },
  draw() {
    const P = this.P, ST = this.ST, cam = R.cam.pos, d = this.d, ord = this.ord, dep = this.dep, gl = R.gl, m = R.cam.view; let n = 0;
    for (let i = 0; i < this.n; i++) { const o = i * ST, dx = P[o] - cam.x, dy = P[o + 1] - cam.y, dz = P[o + 2] - cam.z; if (m[2] * dx + m[6] * dy + m[10] * dz > P[o + 9] + 4) continue; dep[i] = dx * dx + dy * dy + dz * dz; ord[n++] = i; }
    Trails.draw(); const ng = this.ng, G = this.once; this.ng = 0;
    if (!n && !ng) return;
    const S = ord.subarray(0, n).sort((a, b) => dep[b] - dep[a]);
    for (let k = 0; k < n; k++) {
      const i = S[k], o = i * ST, q = k * 15, kind = P[o + 16], t = 1 - P[o + 6] / P[o + 7], grow = kind === 0 || kind === 2 ? 1 - (1 - t) * (1 - t) : t;
      const fade = kind === 0 ? Math.min(1, t * 7) * Math.min(1, P[o + 6] / (P[o + 7] * 0.65 + 0.001)) : kind === 2 ? Math.min(1, t * 12 + 0.4) * Math.min(1, P[o + 6] / (P[o + 7] * 0.5 + 0.001)) : Math.min(1, P[o + 6] / (P[o + 7] * 0.6 + 0.001));
      d[q] = P[o] - cam.x; d[q + 1] = P[o + 1] - cam.y; d[q + 2] = P[o + 2] - cam.z; d[q + 3] = P[o + 8] + (P[o + 9] - P[o + 8]) * grow;
      d[q + 4] = P[o + 10]; d[q + 5] = P[o + 11]; d[q + 6] = P[o + 12]; d[q + 7] = P[o + 13] * fade;
      d[q + 8] = kind; d[q + 9] = (P[o + 7] * 7.13 + P[o + 9] * 0.37) % 1; d[q + 10] = t; d[q + 11] = P[o + 17]; d[q + 12] = P[o + 3]; d[q + 13] = P[o + 4]; d[q + 14] = P[o + 5];
    }
    for (let i = 0; i < ng && n < this.MAX; i++) { const o = i * 8, q = (n++) * 15; d[q] = G[o] - cam.x; d[q + 1] = G[o + 1] - cam.y; d[q + 2] = G[o + 2] - cam.z; for (let k = 3; k < 8; k++) d[q + k] = G[o + k]; d[q + 8] = 1; d[q + 9] = d[q + 10] = d[q + 11] = d[q + 12] = d[q + 13] = d[q + 14] = 0; }
    const p = R.use(R.P.part), a = p.a; gl.bindBuffer(gl.ARRAY_BUFFER, this.buf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d.subarray(0, n * 15));
    const used = [], at = (name, size, off, div) => { const l = a[name]; if (l === undefined || l < 0) return; gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, size, gl.FLOAT, false, div ? 60 : 8, off); if (div) R.divisor(l, 1); used.push(l); };
    at('aP', 4, 0, 1); at('aCol', 4, 16, 1); at('aI', 4, 32, 1); at('aVel', 3, 48, 1); gl.bindBuffer(gl.ARRAY_BUFFER, this.quad.buf); at('aPos', 2, 0, 0); R.attribs(used);
    camAxes(p.u); gl.uniform1f(p.u.uSunVis, 1); if (p.u.uSoft) { gl.uniform1f(p.u.uSoft, GFX.ao ? 1 : 0); R.bindTex(23, R.G.a.tex[0]); }
    R.blend('over'); gl.depthMask(false); gl.disable(gl.CULL_FACE); R.drawInstanced(gl.TRIANGLES, 0, 6, n); gl.depthMask(true); R.blend(null);
    for (const nm of ['aP', 'aCol', 'aI', 'aVel']) if (a[nm] >= 0) R.divisor(a[nm], 0);
  },
  // ---------- presets ----------
  explosion(p, scale = 1, vel) {
    const vx = vel ? vel.x * 0.3 : 0, vy = vel ? vel.y * 0.3 : 0, vz = vel ? vel.z * 0.3 : 0, q = this.budget, E = (a, b) => rnd(a, b);
    this.flash(p, 9000 * scale * scale, 0.55, 1, 0.55, 0.22);
    this.emit(p.x, p.y, p.z, vx, vy, vz, 0.12, 90 * scale, 150 * scale, 1, 0.8, 0.5, 3, 0, 0, 1);
    this.emit(p.x, p.y, p.z, vx, vy, vz, 0.42, 60 * scale, 80 * scale, 1, 0.42, 0.12, 0.9, 0, 0, 1);
    for (let i = 0; i < 15 * q; i++) { const d = rv(), k = E(16, 46) * scale; this.emit(p.x + d[0] * 3, p.y + d[1] * 3, p.z + d[2] * 3, vx + d[0] * k, vy + d[1] * k, vz + d[2] * k, E(0.7, 1.35), 9 * scale, E(24, 40) * scale, 0.24, 0.22, 0.2, 0.85, 2.4, -7, 2, 1); }
    for (let i = 0; i < 13 * q; i++) { const d = rv(), g = E(0.2, 0.36); this.emit(p.x, p.y, p.z, vx + d[0] * 24 * scale, vy + d[1] * 24 * scale + 5, vz + d[2] * 24 * scale, E(3, 6), 14 * scale, E(40, 66) * scale, g, g * 0.97, g * 0.94, 0.62, 1.2, -2.4, 0, 6); }
    for (let i = 0; i < 34 * q; i++) { const d = rv(), k = E(60, 230); this.emit(p.x, p.y, p.z, vx + d[0] * k, vy + d[1] * k, vz + d[2] * k, E(0.35, 1.3), 0.5, 0.25, 1, 0.55, 0.2, E(1.5, 5), 0.9, 22, 3); }
    for (let i = 0; i < 7 * q; i++) { const d = rv(), k = E(45, 120); Trails.debris(p, vx * 1.6 + d[0] * k, vy * 1.6 + d[1] * k + 14, vz * 1.6 + d[2] * k, E(1.6, 3.4), scale); }
  },
  smallBoom(p, scale = 1) {
    this.flash(p, 1800 * scale, 0.35, 1, 0.6, 0.3); this.emit(p.x, p.y, p.z, 0, 0, 0, 0.14, 34 * scale, 50 * scale, 1, 0.8, 0.5, 2, 0, 0, 1);
    for (let i = 0; i < 6; i++) { const d = rv(); this.emit(p.x, p.y, p.z, d[0] * 22 * scale, d[1] * 22 * scale, d[2] * 22 * scale, rnd(0.45, 0.8), 5 * scale, 15 * scale, 0.3, 0.28, 0.26, 0.8, 2.5, -4, 2, 0.9); }
    for (let i = 0; i < 6; i++) { const d = rv(); this.emit(p.x, p.y, p.z, d[0] * 12, d[1] * 12, d[2] * 12, rnd(1.8, 3), 7 * scale, 24 * scale, 0.42, 0.41, 0.39, 0.5, 1.2, -1.5, 0, 3); }
    for (let i = 0; i < 10; i++) { const d = rv(), k = rnd(50, 150); this.emit(p.x, p.y, p.z, d[0] * k, d[1] * k, d[2] * k, rnd(0.25, 0.6), 0.35, 0.2, 1, 0.6, 0.25, 2.5, 1, 20, 3); }
  },
  sparks(p, n = 6) {
    this.emit(p.x, p.y, p.z, 0, 0, 0, 0.07, 7, 9, 1, 0.75, 0.45, 2.2, 0, 0, 1);
    for (let i = 0; i < n * 1.6; i++) { const d = rv(), k = rnd(40, 130); this.emit(p.x, p.y, p.z, d[0] * k, d[1] * k, d[2] * k, rnd(0.12, 0.4), 0.22, 0.12, 1, 0.68, 0.3, rnd(2, 5), 1, 25, 3); }
    this.emit(p.x, p.y, p.z, rnd(-3, 3), rnd(-3, 3), rnd(-3, 3), 0.8, 1.6, 6.5, 0.4, 0.39, 0.37, 0.5, 0.5, -1, 0, 1);
  },
  splash(p, big) {
    const k = big ? 2.4 : 1, n = Math.round(12 * k * this.budget);
    for (let i = 0; i < n; i++) { const a = rnd(0, TAU), s = rnd(1, 9) * k; this.emit(p.x, 0.5, p.z, Math.cos(a) * s, rnd(16, 46) * k, Math.sin(a) * s, rnd(1.1, 2.3), 2.4 * k, rnd(6, 12) * k, 0.93, 0.95, 0.97, 0.75, 0.5, 26, 0, 1); }
    for (let i = 0; i < n * 0.7; i++) { const a = rnd(0, TAU), s = rnd(9, 22) * k; this.emit(p.x, 0.8, p.z, Math.cos(a) * s, rnd(2, 8) * k, Math.sin(a) * s, rnd(1.2, 2.6), 3 * k, rnd(9, 16) * k, 0.92, 0.95, 0.97, 0.5, 1.4, 6, 0, 1); }
  },
  dust(p) { for (let i = 0; i < 3; i++) this.emit(p.x, p.y + 1, p.z, rnd(-4, 4), rnd(3, 10), rnd(-4, 4), rnd(1, 2), 2, 8, 0.55, 0.5, 0.42, 0.55, 1, 2, 0, 1); },
};
function camAxes(u) { const gl = R.gl, m = R.cam.view; if (u.uRt) gl.uniform3f(u.uRt, m[0], m[4], m[8]); if (u.uUp) gl.uniform3f(u.uUp, m[1], m[5], m[9]); if (u.uRt2) gl.uniform3f(u.uRt2, m[0], m[4], m[8]); if (u.uUp2) gl.uniform3f(u.uUp2, m[1], m[5], m[9]); }
function rv() { // random unit-ish vector
  let x, y, z, l;
  do { x = Math.random() * 2 - 1; y = Math.random() * 2 - 1; z = Math.random() * 2 - 1; l = x * x + y * y + z * z; } while (l > 1 || l < 0.01);
  return [x, y, z];
}

// ---------- ribbons ----------
// A trail is a list of points left behind by something that moves; each point ages on its own (widens, thins out).
// o: { life (s), w0, w1 (half width m), r, g, b, a, gap (m between points), soft, tip (the oldest and the newest end thin out over that many m) }
const Trails = {
  list: [], free: [], bits: [], MAXV: 40000, d: null, mesh: null,
  init() { this.d = new Float32Array(this.MAXV * 14); this.mesh = R.mesh(this.d, 'trail', true); this.mesh.n = 0; },
  clear() { this.list.length = 0; this.bits.length = 0; },
  start(o) { const t = Object.assign({ pts: [], live: true, len: 0, lx: 0, ly: 0, lz: 0 }, o); this.list.push(t); if (this.list.length > 520) this.list.shift(); return t; },
  // add the current position; amt scales the density of the smoke at this point (0 leaves a gap)
  add(t, x, y, z, amt = 1) {
    const P = t.pts, n = P.length; if (n) { const dx = x - t.lx, dy = y - t.ly, dz = z - t.lz, d = Math.hypot(dx, dy, dz); if (d < (n < 2 && t.soft || t.gap || 14)) { t.hx = x; t.hy = y; t.hz = z; t.ha = amt; t.head = true; return; } if (d > 600) P.length = 0; t.len += d; }   // a jump (respawn, correction) starts afresh
    t.lx = x; t.ly = y; t.lz = z; t.head = false; P.push({ x, y, z, t: 0, u: t.len, a: t.soft && !P.length ? 0 : amt, s: 0.85 + Math.random() * 0.3 }); if (P.length > 260) P.shift();
  },
  // glowing piece of wreckage that falls and smokes
  debris(p, vx, vy, vz, life, scale) { if (this.bits.length > 60) return; this.bits.push({ x: p.x, y: p.y, z: p.z, vx, vy, vz, t: 0, life, tr: this.start({ life: 2.2, w0: 0.5 * scale, w1: 3.2 * scale, r: 0.3, g: 0.29, b: 0.28, a: 0.6, gap: 7 }) }); },
  update(dt) {
    for (let i = this.bits.length - 1; i >= 0; i--) {
      const b = this.bits[i]; b.t += dt; const k = Math.exp(-0.5 * dt); b.vx *= k; b.vz *= k; b.vy = b.vy * k - 9.81 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt;
      const h = 1 - b.t / b.life; if (h <= 0 || b.y < 0) { b.tr.live = false; this.bits[i] = this.bits[this.bits.length - 1]; this.bits.pop(); continue; }
      this.add(b.tr, b.x, b.y, b.z, 0.3 + 0.7 * h); b.h = h;
    }
    for (let i = this.list.length - 1; i >= 0; i--) { const t = this.list[i], P = t.pts; let k = 0; for (const q of P) q.t += dt; while (k < P.length && P[k].t > t.life) k++; if (k) P.splice(0, k); if (!P.length && !t.live) this.list.splice(i, 1); }
  },
  draw() {
    for (const b of this.bits) FX.glow(b.x, b.y, b.z, 2.2 * (b.h || 0) + 0.6, 1, 0.42, 0.1, 2.6 * (b.h || 0));
    const d = this.d, cam = R.cam.pos, L = this.list; if (!L.length) return; let o = 0; const cap = this.MAXV * 14 - 14 * 5;
    // width and density over the age of a point, as tables (there can be thousands of points)
    if (!this.kw) { this.kw = new Float32Array(257); this.ka = new Float32Array(257); for (let i = 0; i < 257; i++) { this.kw[i] = Math.pow(i / 256, 0.55); this.ka[i] = Math.pow(1 - i / 256, 1.3); } } const KW = this.kw, KA = this.ka;
    const far = t => { const p = t.pts[t.pts.length >> 1]; return p ? (p.x - cam.x) ** 2 + (p.y - cam.y) ** 2 + (p.z - cam.z) ** 2 : 0; }; const S = L.filter(t => t.pts.length > 1 || (t.head && t.pts.length)).map(t => [far(t), t]).sort((a, b) => b[0] - a[0]);
    // one long triangle strip, two vertices per point; the last and first vertex of neighbouring ribbons are repeated in between
    for (const [, t] of S) {
      const P = t.pts, m = P.length, n = m + (t.head && t.live ? 1 : 0), hd = this.hd || (this.hd = {}), mid = this.mid || (this.mid = {}); if (n < 2) continue;
      if (n > m) { hd.x = t.hx; hd.y = t.hy; hd.z = t.hz; hd.t = 0; hd.a = t.ha; hd.s = 1; hd.u = t.len + Math.hypot(t.hx - t.lx, t.hy - t.ly, t.hz - t.lz); }
      const r = t.r, g = t.g, bl = t.b, dw = t.w1 - t.w0, il = 256 / t.life, tip = t.tip || 0, ue = n > m ? hd.u : P[m - 1].u, ut = tip ? ue - tip : 1e9; let a = P[0], q = a;
      for (let i = 0, j = 0; j < n && o < cap; i++) {
        let b = j + 1 < m ? P[j + 1] : j + 1 < n ? hd : q; if (q.u < ut && b.u > ut) { const f = (ut - q.u) / (b.u - q.u); for (const c of 'xyzutas') mid[c] = q[c] + (b[c] - q[c]) * f; mid.u = ut; b = mid; } else j++;   // one more point where the tip begins
        let dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z; const l = 1 / (Math.sqrt(dx * dx + dy * dy + dz * dz) || 1); dx *= l; dy *= l; dz *= l;
        const ki = Math.min(256, q.t * il) | 0, w = (t.w0 + dw * KW[ki]) * q.s, al = t.a * q.a * KA[ki] * (q.u > ut ? (ue - q.u) / tip : 1), k = ki / 256; if (!i && o) { d.copyWithin(o, o - 14, o); o += 14; }
        for (let e = !i && o ? -1 : 0; e < 2; e++) { d[o] = q.x - cam.x; d[o + 1] = q.y - cam.y; d[o + 2] = q.z - cam.z; d[o + 3] = dx; d[o + 4] = dy; d[o + 5] = dz; d[o + 6] = e > 0 ? 1 : -1; d[o + 7] = w; d[o + 8] = k; d[o + 9] = q.u; d[o + 10] = r; d[o + 11] = g; d[o + 12] = bl; d[o + 13] = al; o += 14; }
        a = q; q = b;
      }
    }
    if (!o) return; const gl = R.gl; R.update(this.mesh, d, o); const p = R.use(R.P.trail); gl.uniform1f(p.u.uSunVis, 1);
    R.blend('over'); gl.depthMask(false); gl.disable(gl.CULL_FACE); R.bind(p, this.mesh); gl.drawArrays(gl.TRIANGLE_STRIP, 0, this.mesh.n); gl.depthMask(true); R.blend(null);
  },
};

// camera-facing streak quads (tracers, missile flames), relative to the camera of this picture
const FXQ = {
  MAX: 1400, d: null, n: 0, mesh: null,
  init() { this.d = new Float32Array(this.MAX * 6 * 9); this.mesh = R.mesh(this.d, 'fx', true); this.mesh.n = 0; },
  begin() { this.n = 0; },
  quad(ax, ay, az, bx, by, bz, w, r, g, b, a) {
    if (this.n >= this.MAX) return;
    const c = R.cam.pos; ax -= c.x; ay -= c.y; az -= c.z; bx -= c.x; by -= c.y; bz -= c.z;
    const dx = bx - ax, dy = by - ay, dz = bz - az, vx = (ax + bx) * -0.5, vy = (ay + by) * -0.5, vz = (az + bz) * -0.5;
    let sx = dy * vz - dz * vy, sy = dz * vx - dx * vz, sz = dx * vy - dy * vx;
    const sl = Math.hypot(sx, sy, sz) || 1; const h = w / 2 / sl; sx *= h; sy *= h; sz *= h;
    const d = this.d; let o = this.n * 54;
    const V = (x, y, z, u, v) => { d[o++] = x; d[o++] = y; d[o++] = z; d[o++] = r; d[o++] = g; d[o++] = b; d[o++] = a; d[o++] = u; d[o++] = v; };
    V(ax - sx, ay - sy, az - sz, 0, -1); V(ax + sx, ay + sy, az + sz, 0, 1); V(bx + sx, by + sy, bz + sz, 1, 1);
    V(ax - sx, ay - sy, az - sz, 0, -1); V(bx + sx, by + sy, bz + sz, 1, 1); V(bx - sx, by - sy, bz - sz, 1, -1);
    this.n++;
  },
  end() { R.update(this.mesh, this.d, this.n * 54); },
  draw() { if (!this.mesh.n) return; const gl = R.gl, p = R.use(R.P.fx); R.blend(R.direct ? 'over' : 'add'); gl.depthMask(false); gl.disable(gl.CULL_FACE); R.bind(p, this.mesh); gl.drawArrays(gl.TRIANGLES, 0, this.mesh.n); gl.depthMask(true); R.blend(null); },
};
