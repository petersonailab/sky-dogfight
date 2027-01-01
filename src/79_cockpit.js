// ===================== 3-D cockpit =====================
// Seen from the pilot's eye (origin; metres; -z forward). Built in code per type: coaming, instrument panel, displays that
// really work (the same pages as in 78_mfd.js), HUD glass, canopy frames, side consoles. Lit like the aircraft itself, with
// the canopy frames throwing moving shadows across the panel.
const EYE = { f14: [0, 1.1, -5.34], f4: [0, 0.99, -4.8], f15: [0, 1.07, -5.72], f16: [0, 0.88, -3.7], f22: [0, 1.14, -5.75], m2000: [0, 0.5, -3.3], mig21: [0, 0.82, -2.9], p51: [0, 0.76, -0.75], rafale: [0, 0.9, -3.9], spit: [0, 0.36, -0.55], su27: [0, 1.42, -5.97], su30: [0, 1.42, -5.97], typhoon: [0, 1.27, -3.94], bf109: [0, 0.2, -0.75], idf: [0, 0.62, -2.69], zero: [0, 0.68, -0.45] };
// bow: front canopy frame; panel paint; displays; hud: 'jet' glass | 'sight' reflector sight; back: how far behind the eye the crew member of the rear seat begins (F-16: the shelf under the rear glass)
const COCK = {
  f16: { bow: 0, col: [0.075, 0.08, 0.085], mfd: 2, ped: 1, back: 1.3 }, f22: { bow: 0, col: [0.06, 0.063, 0.067], mfd: 3 }, f15: { bow: 1, col: [0.08, 0.083, 0.088], mfd: 3, back: 1.2 }, f14: { bow: 1, col: [0.085, 0.088, 0.09], mfd: 1, dials: 1, back: 1.42 }, f4: { bow: 1, col: [0.1, 0.106, 0.112], mfd: 1, dials: 1, back: 0.95 },
  su27: { bow: 1, col: [0.075, 0.2, 0.205], mfd: 1, dials: 1 }, su30: { bow: 1, col: [0.07, 0.15, 0.16], mfd: 2, dials: 0, ped: 1, back: 1.3 }, typhoon: { bow: 1, col: [0.07, 0.074, 0.078], mfd: 3 }, rafale: { bow: 1, col: [0.055, 0.057, 0.06], mfd: 3 },
  m2000: { bow: 1, col: [0.075, 0.08, 0.086], mfd: 2, dials: 0, ped: 1 }, idf: { bow: 1, col: [0.08, 0.085, 0.09], mfd: 2, ped: 1 }, mig21: { bow: 2, col: [0.085, 0.3, 0.27], mfd: 1, dials: 1 },
  p51: { prop: 1, col: [0.022, 0.023, 0.022], side: [0.13, 0.17, 0.085], frame: 1 }, spit: { prop: 1, col: [0.022, 0.022, 0.022], side: [0.2, 0.28, 0.17], frame: 1 }, bf109: { prop: 1, col: [0.045, 0.048, 0.05], side: [0.06, 0.063, 0.066], frame: 2 }, zero: { prop: 1, col: [0.024, 0.026, 0.028], side: [0.15, 0.185, 0.07], frame: 2 },
};
// materials: 0 soft black, 1 panel paint, 2 black plastic, 3 worn metal, 4 lit display, 5 printed panel, 6 rubber, 7 side wall paint, 8 cloth
// On the normal path uModel is relative to the camera and the look of each part goes into the buffers; 16_light.js lights it.
const COCK_VS = `attribute vec3 aPos; attribute vec3 aNor; attribute vec2 aUV; attribute float aMat; uniform mat4 uModel; uniform mat4 uCVP; varying vec3 vW; varying vec3 vN; varying vec3 vO; varying vec2 vUV; varying float vM;
#ifdef REL
uniform mat4 uMot; varying vec4 vPrev;
#endif
void main() { vec4 w = uModel * vec4(aPos, 1.0); vW = w.xyz; vN = (uModel * vec4(aNor, 0.0)).xyz; vO = aPos; vUV = aUV; vM = aMat; gl_Position = uCVP * vec4(aPos, 1.0);
#ifdef REL
  vPrev = uMot * w;
#endif
}`;
const COCK_FS = `varying vec3 vW; varying vec3 vN; varying vec3 vO; varying vec2 vUV; varying float vM; uniform sampler2D uTex; uniform vec3 uPaint; uniform vec3 uSide; uniform float uGlow;
#ifdef REL
#define PRINT texture2D(uTex, vUV, uLod - 1.0)
#else
#define PRINT texture2D(uTex, vUV)
#endif
// what this part is made of. coarse, deep: size (repeats per metre) and strength of its grain
void stuff(vec3 N, out vec3 base, out vec3 emi, out float rough, out float metal, out float ao, out vec2 grit) {
  base = uPaint; emi = vec3(0.0); metal = 0.0; rough = 0.55; grit = vec2(5.0, 0.12); float m = vM, g = fb(vO.xy * 37.0 + vO.z * 23.0);
  if (m < 0.5) { base = vec3(0.016, 0.0165, 0.017) * (0.8 + 0.5 * g); rough = 0.78; grit = vec2(17.0, 0.42); }
  else if (m < 1.5) { base *= 0.86 + 0.28 * g; rough = 0.5 + 0.15 * g; float w = smoothstep(0.8, 0.95, vn(vO.xy * 210.0 + vO.zz * 90.0) * 0.5 + g * 0.5); base = mix(base, vec3(0.3, 0.3, 0.29), w * 0.5); }
  else if (m < 2.5) { base = vec3(0.018, 0.0185, 0.019); rough = 0.4 + 0.1 * g; grit = vec2(16.0, 0.2); }
  else if (m < 3.5) { base = vec3(0.4, 0.39, 0.37); metal = 0.95; rough = 0.3 + 0.2 * g; }
  else if (m < 4.5) { vec3 t = PRINT.rgb; emi = t * t * uGlow; base = vec3(0.004); rough = 0.1; grit = vec2(3.0, 0.02); }
  else if (m < 5.5) { vec4 t = PRINT; base = mix(uPaint * (0.9 + 0.2 * g), t.rgb * t.rgb, t.a); emi = t.rgb * t.a * 0.0022; rough = 0.46; }
  else if (m < 6.5) { base = vec3(0.026); rough = 0.7; grit = vec2(13.0, 0.35); }
  else if (m < 7.5) { base = uSide * (0.82 + 0.36 * g); rough = 0.5 + 0.15 * g; float w = smoothstep(0.82, 0.96, vn(vO.yz * 190.0) * 0.5 + g * 0.5); base = mix(base, vec3(0.3, 0.3, 0.29), w * 0.4); }
  else { base = vec3(0.075, 0.08, 0.05) * (0.7 + 0.6 * vn(vec2(vO.x * 60.0 + vO.y * 31.0, vO.z * 26.0))) * (0.85 + 0.3 * vn(vO.xz * 900.0)); rough = 0.88; grit = vec2(9.0, 0.7); }
  ao = mix(0.2, 1.0, smoothstep(-0.62, -0.02, vO.y)) * (0.55 + 0.45 * smoothstep(-0.9, 0.4, N.y + 0.2));
}
`;
SH.cock = { ldr: true, vs: COCK_VS, fs: GLSL_ENV + GLSL_LIGHT + GLSL_NOISE + COCK_FS + `
void main() {
  vec3 N = normalize(vN), V = normalize(uCam - vW), base, emi; float rough, metal, ao; vec2 grit; if (dot(N, V) < 0.0) N = -N; stuff(N, base, emi, rough, metal, ao, grit);
  gl_FragColor = outSolid(surface(vW, N, V, base, metal, clamp(rough, 0.06, 0.95), ao) + emi, 1.0); }`,
};
SH.cockS = { hdr: true, def: '#define REL 1\n', vs: COCK_VS, fs: GLSL_GBUF + GLSL_NOISE + COCK_FS + `uniform vec3 uUpA;
void main() {
  vec3 px = dFdx(vW), py = dFdy(vW), dx = dFdx(vO), dy = dFdy(vO), N = normalize(vN), base, emi, gd; float rough, metal, ao; vec2 grit; if (dot(N, vW) > 0.0) N = -N; float up = dot(N, uUpA); stuff(vec3(0.0, up, 0.0), base, emi, rough, metal, ao, grit);
  vec2 g = grain(vO, dx, dy, grit.x, gd); N = dent(N, px, py, dx, dy, gd * grit.y); rough += (g.x - 0.5) * 0.3 * step(0.05, grit.y); base *= 1.0 + (g.y - 0.5) * 0.2;
  put(2.0, length(vW), base, ao, N, clamp(rough, 0.06, 0.97), metal, emi); if (vM > 3.5 && vM < 5.5) gVel.b = -1.0;   // displays and printed panels: something to read, see SH.taa
}`,
};
SH.cockZ = { hdr: true, vs: 'attribute vec3 aPos; uniform mat4 uModel; uniform mat4 uCVP; void main() { gl_Position = uCVP * uModel * vec4(aPos, 1.0); }', fs: 'void main() { gl_FragColor = vec4(1.0); }' };
// canopy and HUD glass: mode 0 = canopy (faint reflections, fine scratches near the sun), 1 = HUD combiner
SH.cockG = {
  vs: `attribute vec3 aPos; attribute vec3 aNor; attribute vec2 aUV; uniform mat4 uModel; uniform mat4 uCVP; varying vec3 vW; varying vec3 vN; varying vec3 vO; varying vec2 vUV; void main() { vec4 w = uModel * vec4(aPos, 1.0); vW = w.xyz; vN = (uModel * vec4(aNor, 0.0)).xyz; vO = aPos; vUV = aUV; gl_Position = uCVP * vec4(aPos, 1.0); }`,
  fs: GLSL_ENV + GLSL_LIGHT + GLSL_NOISE + GLSL_REACT + `varying vec3 vW; varying vec3 vN; varying vec3 vO; varying vec2 vUV; uniform float uKind; uniform vec3 uTint;
vec4 outPre(vec3 c, float a) {
#ifdef HDR
  return vec4(min(c * uExpo, vec3(900.0)), a);
#else
  return vec4(toneCurve(c * uExpo), a);
#endif
}
void main() {
#ifdef HDR
  vec3 V = normalize(-vW);
#else
  vec3 V = normalize(uCam - vW);
#endif
  vec3 N = normalize(vN), d = -V; if (dot(N, V) < 0.0) N = -N; react(0.15, 1.0); float nv = max(dot(N, V), 0.0), F = 0.04 + 0.96 * pow(1.0 - nv, 5.0);
  if (uKind > 0.5) { float e = min(min(vUV.x, 1.0 - vUV.x), min(vUV.y, 1.0 - vUV.y)); float rim = smoothstep(0.012, 0.004, e); vec3 r = envRefl(reflect(d, N), 0.05); gl_FragColor = outPre(r * (F * 0.5 + 0.012) * uTint + vec3(0.006, 0.011, 0.009) * rim * uSunCol, 0.045 + 0.2 * rim); return; }
  // inner reflections of the bright sky, and light caught in fine scratches around the sun
  vec3 r = envRefl(reflect(d, N), 0.12); float ct = max(dot(d, uSunDir), 0.0), a = atan(vO.x * 3.0, vO.y), sc = vn(vec2(a * 40.0, vO.z * 26.0)) * vn(vec2(vO.x * 90.0 + 7.0, vO.z * 70.0));
  vec3 c = r * (F * 0.16) + uSunCol * uSunVis * (pow(ct, 26.0) * 0.02 + pow(ct, 9.0) * sc * 0.006);
  gl_FragColor = outPre(c, 0.012);
}`,
};

const Cockpit = {
  cache: {}, tex: null, cell: 320, atlas: null, m: M4.create(), cvp: M4.create(), mr: M4.create(), org: new V3(), pose: new Q(), eye: new V3(), sway: new V3(), look: { y: 0, p: 0 },
  SLOT: { hsd: [0, 0], sms: [1, 0], rwr: [2, 0], eng: [3, 0], fcr: [0, 1], asi: [1, 1], alt: [2, 1], att: [3, 1], hdg: [0, 2], rpm: [1, 2], vsi: [2, 2], lights: [3, 2], ded: [3, 2.5] },
  EVERY: { hsd: 60, fcr: 60, rwr: 90, sms: 180, eng: 130 },   // ms between two pictures of a display (dials: 45)
  // ---------- texture atlas: 4 x 4 cells, the last row holds the printed panel ----------
  initTex() {
    const gl = R.gl, C = GFX.q === 1 ? 256 : 384, n = C * 4; if (this.tex) { if (this.cell === C) return; gl.deleteTexture(this.tex); this.era = undefined; this.type = ''; }   // the quality was changed: cells of another size, everything has to be drawn again
    this.cell = C; const cv = document.createElement('canvas'); cv.width = cv.height = n;
    this.tex = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv);
    for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
  },
  // switches, screws, placards: white print on transparent ground (the paint colour shows through). 8 x 2 sub-panels.
  drawPrint(c, n, C, prop) {
    c.clearRect(0, 0, n, n); const y0 = prop === undefined ? C * 3 : 0, k = C / 256, rng = mulberry(prop ? 77 : 31), S = (x, y, w, h) => c.fillRect(x * k, y0 + y * k, w * k, h * k), T = (s, x, y, z) => { c.font = `600 ${z * k}px "Saira Condensed", "Arial Narrow", sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(s, x * k, y0 + y * k); };
    const words = prop ? ['FLAPS', 'GEAR', 'MIXTURE', 'BOOST', 'PRIMER', 'MAGNETO', 'OIL', 'COOLANT', 'GUNS', 'SAFE', 'LIGHTS', 'STARTER', 'PITOT', 'OXYGEN', 'FUEL L', 'FUEL R', 'SUPERCHG', 'TRIM', 'RADIO', 'IGNITION', 'BATTERY', 'GEN'] : ['MASTER ARM', 'LASER', 'ECM', 'CHAFF', 'FLARE', 'BIT', 'IFF', 'COMM 1', 'COMM 2', 'NAV', 'TACAN', 'ILS', 'FUEL', 'QTY', 'HYD', 'OIL', 'PITOT', 'ANTI ICE', 'CABIN', 'OXY', 'BATT', 'GEN', 'EPU', 'JFS', 'EMER', 'ANT', 'HOOK', 'LDG LT', 'BRT', 'TEST', 'MODE'], word = () => words[(rng() * words.length) | 0];
    const screw = (X, Y) => { c.fillStyle = '#7b7e80'; c.beginPath(); c.arc(X * k, y0 + Y * k, 2 * k, 0, TAU); c.fill(); c.fillStyle = '#1b1c1d'; S(X - 1.6, Y - 0.4, 3.2, 0.9); };
    const sw = (X, Y) => { c.fillStyle = '#cfd2cb'; T(word(), X, Y - 11, 5.2); c.fillStyle = '#050606'; c.beginPath(); c.arc(X * k, y0 + Y * k, 4.2 * k, 0, TAU); c.fill(); const up = rng() < 0.6; c.fillStyle = '#b9bcbe'; S(X - 1.2, up ? Y - 6.5 : Y, 2.4, 6.5); c.fillStyle = '#f4f5f2'; S(X - 1.7, up ? Y - 8 : Y + 4.8, 3.4, 3); };
    const kn = (X, Y, r) => { c.strokeStyle = '#cfd2cb'; c.lineWidth = 0.9 * k; for (let q = 0; q < 9; q++) { const an = (-220 + q * 32.5) * DEG; c.beginPath(); c.moveTo((X + Math.cos(an) * (r + 2.5)) * k, y0 + (Y + Math.sin(an) * (r + 2.5)) * k); c.lineTo((X + Math.cos(an) * (r + 5)) * k, y0 + (Y + Math.sin(an) * (r + 5)) * k); c.stroke(); } const g = c.createRadialGradient((X - r * 0.3) * k, y0 + (Y - r * 0.3) * k, 0.5, X * k, y0 + Y * k, r * k); g.addColorStop(0, '#44484b'); g.addColorStop(1, '#08090a'); c.fillStyle = g; c.beginPath(); c.arc(X * k, y0 + Y * k, r * k, 0, TAU); c.fill(); c.fillStyle = '#eceee8'; c.save(); c.translate(X * k, y0 + Y * k); c.rotate(rng() * 5); c.fillRect(-0.8 * k, -r * 0.92 * k, 1.6 * k, r * 0.6 * k); c.restore(); c.fillStyle = '#cfd2cb'; T(word(), X, Y - r - 9, 5.2); };
    for (let p = 0; p < 16; p++) {
      const x = (p % 8) * 128, y = p < 8 ? 0 : 128, two = rng() < 0.6, parts = two ? [[4, 4, 120, 57], [4, 66, 120, 58]] : [[4, 4, 57, 120], [66, 4, 58, 120]];
      for (const [u, v, w, h] of parts) {
        c.strokeStyle = 'rgba(0,0,0,0.8)'; c.lineWidth = 1.6 * k; c.strokeRect((x + u) * k, y0 + (y + v) * k, w * k, h * k); c.strokeStyle = 'rgba(255,255,255,0.1)'; c.lineWidth = 0.7 * k; c.strokeRect((x + u + 1.4) * k, y0 + (y + v + 1.4) * k, (w - 2.8) * k, (h - 2.8) * k); for (const [a, b] of [[5, 5], [w - 5, 5], [5, h - 5], [w - 5, h - 5]]) screw(x + u + a, y + v + b);
        c.fillStyle = '#cfd2cb'; T(word(), x + u + w / 2, y + v + 6, 5.6); const kind = (rng() * 4) | 0, nx = Math.floor(w / 28), ny = Math.floor((h - 6) / 25);
        if (kind === 0 || kind === 3) for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) sw(x + u + (i + 0.5) * w / nx, y + v + 14 + (j + 0.55) * (h - 14) / ny);
        else if (kind === 1) { const m = w > h ? 3 : 1, q = w > h ? 1 : 3; for (let i = 0; i < m; i++) for (let j = 0; j < q; j++) kn(x + u + (i + 0.5) * w / m, y + v + 12 + (j + 0.62) * (h - 12) / q, 8.5); }
        else { const m = Math.floor((w - 12) / 13), q = Math.floor((h - 18) / 13); for (let i = 0; i < m; i++) for (let j = 0; j < q; j++) { const X = x + u + 8 + i * 13, Y = y + v + 13 + j * 13; c.fillStyle = '#060707'; S(X, Y, 11.4, 11.4); c.fillStyle = '#24272a'; S(X + 1, Y + 1, 9.4, 8.4); c.fillStyle = '#cfd2cb'; T(String((i + j * m) % 10), X + 5.7, Y + 5.6, 6); } }
      }
    }
  },
  // the printed row again with the vocabulary of the other era
  reprint(prop) { if (this.era === prop) return; this.era = prop; const C = this.cell, cv = document.createElement('canvas'); cv.width = C * 4; cv.height = C; this.drawPrint(cv.getContext('2d'), C * 4, C, prop); const gl = R.gl; gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, C * 3, gl.RGBA, gl.UNSIGNED_BYTE, cv); },
  // copies one display page into the atlas when it has been redrawn
  put(name, p) { if (!p.fresh) return; p.fresh = false; const gl = R.gl, s = this.SLOT[name], C = this.cell; gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, Math.round(s[0] * C), Math.round(s[1] * C), gl.RGBA, gl.UNSIGNED_BYTE, p.cv); },
  uv(name, u, v) { const s = this.SLOT[name], half = name === 'lights' || name === 'ded'; return [(s[0] + 0.004 + u * 0.992) / 4, (s[1] + (0.004 + v * 0.992) * (half ? 0.5 : 1)) / 4]; },
  update(me, now) {
    this.initTex(); const gl = R.gl; gl.activeTexture(gl.TEXTURE0); const K = COCK[me.def.id] || COCK.f16, C = this.cell; this.reprint(!!K.prop);
    // the display that has waited longest (measured by how often it should change) is redrawn, one per picture; needles two
    const L = K.prop ? ['asi', 'alt', 'att', 'hdg', 'rpm', 'vsi'] : ['hsd', 'sms', 'rwr', 'eng', 'fcr'].concat(K.dials ? ['asi', 'alt', 'att', 'hdg'] : []), first = this.type !== me.def.id; this.type = me.def.id;
    if (first) { for (const d of L) MFD.page(d, C).t = -1e9; this.lt = -1e9; }
    for (let left = K.prop ? 2 : 1; left > 0; left--) {
      let best = null, bk = 1; for (const d of L) { const k = (now - MFD.page(d, C).t) / (this.EVERY[d] || 45); if (k > bk) { bk = k; best = d; } }
      const lk = (now - (this.lt || 0)) / 160; if (lk > bk) { this.lights(me, now, K, C); break; } if (!best) break; this.put(best, MFD.draw(best, C, now, 0));
    }
  },
  // caution lights and the small text display under the HUD
  lights(me, now, K, C) {
    this.lt = now; const p = this.lp || (this.lp = { cv: document.createElement('canvas') }), h = C >> 1; if (p.cv.width !== C) { p.cv.width = p.cv.height = C; p.c = p.cv.getContext('2d'); } const c = p.c, k = C / 256, bl = Math.floor(now / 240) % 2 === 0; c.setTransform(k, 0, 0, k, 0, 0); c.fillStyle = '#030404'; c.fillRect(0, 0, 256, 256);
    const inc = HUD.incoming(me).n, lk = HUD.lockedBy(me), hp = me.hp / me.st.hp, L = [['MISSILE', inc && bl, '#ff3a22'], ['LOCK', lk === 2, '#ff3a22'], ['SPIKE', lk === 1, '#ffc02e'], ['MASTER CAUTION', hp < 0.6 && (hp >= 0.3 || bl), '#ffc02e'], ['ENG FIRE', hp < 0.3 && bl, '#ff3a22'], ['A/B', me.abOn, '#59ff8a'], ['LOW SPD', me.speed < me.perf.vs * 1.08, '#ffc02e'], ['ALT LOW', me.pos.y < 250 && bl, '#ff3a22']];
    c.textAlign = 'center'; c.textBaseline = 'middle'; L.forEach(([s, on, col], i) => { const x = 3 + (i % 4) * 63.5, y = 4 + (i >> 2) * 61; c.fillStyle = on ? col : '#0c0f10'; c.fillRect(x, y, 59, 56); c.fillStyle = on ? '#170400' : '#33383a'; c.font = '700 15px "Saira Condensed", "Arial Narrow", sans-serif'; const w = s.split(' '); w.forEach((q, j) => c.fillText(q, x + 29.5, y + 28.5 + (j - (w.length - 1) / 2) * 17)); });
    const n = this.dp || (this.dp = new Pen(c)); n.c = c; n.gl = 0; const w = me.curW(), t = new Date(); n.begin().t(' STPT  1  ' + String(t.getHours()).padStart(2, '0') + ':' + String(t.getMinutes()).padStart(2, '0') + ':' + String(t.getSeconds()).padStart(2, '0'), 10, 146, 11).t('ALT ' + String(Math.round(me.pos.y)).padStart(5, ' ') + '  SPD ' + Math.round(me.speed * 3.6), 10, 172, 11).t((w ? w.m.short.replace(/[^A-Z0-9.\- ]/gi, '') + '  X' + me.mslLeft(w.m.type) : 'GUN ' + Math.floor(me.ammo)), 10, 198, 11).t('FLR ' + (me.perf.flareCd > 0 ? (me.flareCdT > 0 ? me.flareCdT.toFixed(1) : 'RDY') : '-') + '  HULL ' + Math.round(hp * 100) + '%', 10, 224, 11).end('#5dff8f', 1.8);
    const gl = R.gl, s = this.SLOT.lights; void h; gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, s[0] * C, s[1] * C, gl.RGBA, gl.UNSIGNED_BYTE, p.cv);
  },
  // ---------- geometry ----------
  build(id) {
    const K = COCK[id] || COCK.f16, a = [], gA = [], hA = []; let mat = 1, out = a; const self = this;
    const vtx = (p, n, u, v) => out.push(p[0], p[1], p[2], n[0], n[1], n[2], u || 0, v || 0, mat);
    const quad = (p0, p1, p2, p3, n, uv) => { const t = uv || [[0, 0], [0, 0], [0, 0], [0, 0]], N = Array.isArray(n[0]) ? n : [n, n, n, n]; [[0, 1, 2], [0, 2, 3]].forEach(f => f.forEach(i => vtx([p0, p1, p2, p3][i], N[i], t[i][0], t[i][1]))); };
    // a flat plate given by centre, right and up vectors (half sizes)
    const plate = (c, r, u, uvf) => { const n = vnorm(vcross(r, u)); quad(vsub(vsub(c, r), u), vadd(vsub(c, u), r), vadd(vadd(c, r), u), vsub(vadd(c, u), r), n, uvf && [uvf(0, 1), uvf(1, 1), uvf(1, 0), uvf(0, 0)]); };
    // box with bevelled edges; axes r, u (unit), depth axis = r x u
    const box = (c, w, h, d, b, r = [1, 0, 0], u = [0, 1, 0]) => {
      const f = vcross(r, u), P = (x, y, z) => vadd(vadd(vadd(c, vmul(r, x)), vmul(u, y)), vmul(f, z)), X = w / 2, Y = h / 2, Z = d / 2, D = (x, y, z) => vnorm(vadd(vadd(vmul(r, x), vmul(u, y)), vmul(f, z))); b = Math.min(b, X * 0.9, Y * 0.9, Z * 0.9);
      const F = [[0, 0, 1], [0, 0, -1], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0]];
      for (const [i, j, k] of F) { const n = D(i, j, k); if (k) quad(P(-X + b, -Y + b, Z * k), P(X - b, -Y + b, Z * k), P(X - b, Y - b, Z * k), P(-X + b, Y - b, Z * k), n); else if (i) quad(P(X * i, -Y + b, -Z + b), P(X * i, -Y + b, Z - b), P(X * i, Y - b, Z - b), P(X * i, Y - b, -Z + b), n); else quad(P(-X + b, Y * j, -Z + b), P(X - b, Y * j, -Z + b), P(X - b, Y * j, Z - b), P(-X + b, Y * j, Z - b), n); }
      for (const s of [1, -1]) for (const t of [1, -1]) { quad(P(-X + b, Y * s, (Z - b) * t), P(X - b, Y * s, (Z - b) * t), P(X - b, (Y - b) * s, Z * t), P(-X + b, (Y - b) * s, Z * t), [D(0, s, 0), D(0, s, 0), D(0, 0, t), D(0, 0, t)]); quad(P(X * s, -Y + b, (Z - b) * t), P(X * s, Y - b, (Z - b) * t), P((X - b) * s, Y - b, Z * t), P((X - b) * s, -Y + b, Z * t), [D(s, 0, 0), D(s, 0, 0), D(0, 0, t), D(0, 0, t)]); quad(P(X * s, (Y - b) * t, -Z + b), P(X * s, (Y - b) * t, Z - b), P((X - b) * s, Y * t, Z - b), P((X - b) * s, Y * t, -Z + b), [D(s, 0, 0), D(s, 0, 0), D(0, t, 0), D(0, t, 0)]); }
    };
    // tube along a path with an elliptical section (rx sideways of the path inside `up`, ry along up)
    const tube = (path, rx, ry, seg = 10, up = [0, 0, 1]) => { const rings = path.map((p, i) => { const t = vnorm(vsub(path[Math.min(path.length - 1, i + 1)], path[Math.max(0, i - 1)])), s = vnorm(vcross(t, up)), q = vcross(s, t); return Array.from({ length: seg + 1 }, (_, j) => { const an = j / seg * TAU, c = Math.cos(an), n = Math.sin(an); return [vadd(p, vadd(vmul(s, c * rx), vmul(q, n * ry))), vnorm(vadd(vmul(s, c / rx), vmul(q, n / ry)))]; }); }); for (let i = 0; i < rings.length - 1; i++) for (let j = 0; j < seg; j++) { const A = rings[i][j], B = rings[i][j + 1], C2 = rings[i + 1][j + 1], E = rings[i + 1][j]; quad(A[0], B[0], C2[0], E[0], [A[1], B[1], C2[1], E[1]]); } };
    const sheet = (nu, nv, f) => { const g = []; for (let i = 0; i <= nu; i++) { g.push([]); for (let j = 0; j <= nv; j++) g[i].push(f(i / nu, j / nv)); } const N = (i, j) => { const A = g[Math.min(nu, i + 1)][j], B = g[Math.max(0, i - 1)][j], C2 = g[i][Math.min(nv, j + 1)], D = g[i][Math.max(0, j - 1)]; return vnorm(vcross(vsub(A, B), vsub(C2, D))); }; for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) quad(g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1], [N(i, j), N(i + 1, j), N(i + 1, j + 1), N(i, j + 1)]); };
    const knob = (x, y, z, r, h) => { tube([[x, y, z], [x, y, z + h * 0.92], [x, y, z + h]], r, r, 14, [0, 1, 0]); plate([x, y, z + h], [r * 0.93, 0, 0], [0, r * 0.93, 0]); };
    // panel plane: leans away from the pilot at the top
    const pz = y => -0.735 - (y + 0.17) * 0.16, tilt = vnorm([0, 1, -0.16]), pr = [1, 0, 0];
    const W2 = K.prop ? 0.36 : 0.41, lip = K.prop ? -0.165 : -0.15, eyeW = 0.46;
    // instrument panel with printed sub-panels
    const droop = 0.055, edge = x => lip - droop * Math.pow(Math.abs(x) / (W2 + 0.05), 2.6);
    mat = 5; { const n = 6, x0 = -W2, dw = W2 * 2 / n; for (let i = 0; i < n; i++) for (let j = 0; j < 4; j++) { const y = -0.264 - j * 0.13, x = x0 + (i + 0.5) * dw, q = (i * 3 + j * 5 + id.charCodeAt(0)) % 16; plate([x, y, pz(y)], [dw / 2, 0, 0], vmul(tilt, 0.066), (u, v) => [(q % 8 + u) / 8, 0.75 + ((q >> 3) + v) * 0.125]); } }
    // coaming: a padded hood that arches over the panel and runs forward to the windscreen
    mat = 0; sheet(26, 12, (u, v) => { const x = (0.5 - u) * 2 * (W2 + 0.05), e = Math.pow(Math.abs(x) / (W2 + 0.05), 2.6), z = v < 0.3 ? 0 : (v - 0.3) / 0.7, a2 = Math.min(1, v / 0.3) * Math.PI, top = edge(x) + (K.prop ? 0.02 * (1 - e) : 0); return v < 0.3 ? [x, top - 0.02 + Math.sin(a2 - Math.PI / 2) * 0.02, -0.64 + 0.03 * e + Math.cos(a2 - Math.PI / 2) * 0.016] : [x * (1 - 0.5 * z * z), top + 0.014 * z - 0.03 * z * z * e, -0.64 + 0.03 * e - z * 0.95]; });
    sheet(18, 2, (u, v) => { const x = (0.5 - u) * 2 * (W2 + 0.05), y = edge(x) - 0.038; return [x, y - v * 0.012, -0.64 - v * 0.1]; });
    if (!K.prop) this.jetPanel(K, id, { box, plate, tube, sheet, knob, quad, pz, tilt, setMat: m => { mat = m; } });
    else this.propPanel(K, id, { box, plate, tube, sheet, knob, quad, pz, tilt, setMat: m => { mat = m; } });
    // side consoles and cockpit walls
    for (const s of [1, -1]) {
      mat = 7; sheet(10, 6, (u, v) => { const z = -1.15 + u * 2.1, y = -0.2 - v * 0.75; return [s * (eyeW - 0.05 * v * v) * (s > 0 ? 1 : 1), y, s > 0 ? z : -0.2 - (z + 0.2)]; });
      mat = 5; for (let i = 0; i < 5; i++) { const z = -0.5 + i * 0.17; plate([s * 0.34, -0.47, z], [0.078, 0, 0], [0, 0, -0.082], (u, v) => [((i * 3 + (s > 0 ? 1 : 4)) % 8 + u) / 8, 0.75 + ((i % 2) + v) * 0.125]); }
      mat = 1; box([s * 0.262, -0.6, -0.12], 0.012, 0.27, 0.95, 0.003); mat = 6; { const P = []; for (let i = 0; i <= 26; i++) { const t = i / 26, z = -1.62 + t * 2.7, f = clamp((z + 1.62) / 1.05, 0, 1); P.push([s * eyeW * Math.sqrt(1 - (1 - f) * (1 - f)), -0.195 + 0.012 * t, z]); } tube(P, 0.017, 0.014, 8, [0, 1, 0]); }
      mat = 2; for (const [z, y, h, d] of [[-0.62, -0.3, 0.09, 0.16], [-0.34, -0.31, 0.075, 0.2], [-0.02, -0.3, 0.1, 0.24]]) box([s * 0.435, y, z], 0.03, h, d, 0.006); mat = 3; tube([[s * 0.42, -0.27, -0.5], [s * 0.4, -0.26, -0.42], [s * 0.4, -0.26, -0.3], [s * 0.42, -0.27, -0.22]], 0.006, 0.006, 8, [0, 1, 0]);
    }
    // what the pilot sees looking down: floor, seat, own legs, control stick (at the side in fly-by-wire types)
    { mat = 2; plate([0, -0.94, -0.1], [0.45, 0, 0], [0, 0, -1.15], null); plate([0, -0.6, -1.12], [0.46, 0, 0], [0, 0.42, 0], null); plate([0, -0.52, 0.5], [-0.46, 0, 0], [0, 0.44, 0], null); mat = 6; box([0, -0.72, 0.06], 0.42, 0.16, 0.52, 0.03); mat = 0; box([0, -0.633, 0.02], 0.36, 0.05, 0.44, 0.022);
      for (const s of [1, -1]) { mat = 8; tube([[s * 0.085, -0.54, 0.16], [s * 0.1, -0.535, 0.02], [s * 0.125, -0.52, -0.16], [s * 0.145, -0.505, -0.33], [s * 0.15, -0.52, -0.41], [s * 0.148, -0.58, -0.46], [s * 0.14, -0.72, -0.53], [s * 0.13, -0.86, -0.6]], 0.075, 0.07, 14, [0, 1, 0]); mat = 0; box([s * 0.13, -0.885, -0.66], 0.095, 0.1, 0.25, 0.03); mat = 2; box([s * 0.2, -0.5, -0.17], 0.035, 0.075, 0.11, 0.012, [s * 0.97, 0.24, 0], [-0.24 * s, 0.97, 0]); }
      mat = 8; tube([[0, -0.53, 0.2], [0, -0.45, 0.17], [0, -0.33, 0.19]], 0.17, 0.115, 16, [0, 0, 1]); mat = 0; for (const s of [1, -1]) tube([[s * 0.075, -0.22, 0.12], [s * 0.07, -0.36, 0.062], [s * 0.05, -0.47, 0.045]], 0.02, 0.005, 8, [0, 0, 1]); mat = 3; box([0, -0.47, 0.043], 0.06, 0.045, 0.016, 0.005);
      const side = ['f16', 'f22', 'rafale'].includes(id), sx = side ? 0.3 : 0, sz = side ? -0.27 : -0.3, y1 = side ? -0.36 : -0.4; mat = 6; tube([[sx, side ? -0.47 : -0.92, sz - (side ? 0 : 0.05)], [sx, y1 - 0.09, sz]], 0.013, 0.013, 10, [0, 0, 1]); mat = 2; tube([[sx, y1 - 0.1, sz], [sx, y1 - 0.05, sz + 0.004], [sx, y1, sz - 0.006], [sx, y1 + 0.03, sz - 0.018]], 0.019, 0.024, 12, [0, 0, 1]); mat = 3; for (const q of [-0.007, 0.007]) tube([[sx + q, y1 + 0.03, sz - 0.014], [sx + q, y1 + 0.038, sz - 0.013]], 0.004, 0.004, 8, [0, 0, 1]); }
    // head rest of the ejection seat (seen when looking back)
    mat = 6; box([0, -0.33, 0.27], 0.34, 0.52, 0.12, 0.03); mat = 2; box([0, -0.36, 0.36], 0.46, 0.62, 0.1, 0.02); mat = 1; for (const s of [1, -1]) box([s * 0.215, -0.2, 0.35], 0.03, 0.36, 0.09, 0.008);
    // canopy frames
    mat = K.prop ? 7 : 0; const arch = (z, lean, rx, ry, w, d, y0 = -0.17) => { const p = []; for (let i = 0; i <= 22; i++) { const t = Math.PI * i / 22, x = Math.cos(t), y = Math.sin(t); p.push([rx * Math.sign(x) * Math.pow(Math.abs(x), 0.86), y0 + (ry - y0) * Math.pow(y, 0.8), z + lean * y]); } tube(p, w, d, 8, [0, 0, 1]); };
    if (K.bow) { arch(-0.78, 0.34, eyeW, 0.46, K.bow > 1 ? 0.03 : 0.021, 0.024); mat = 3; for (const x of [-0.17, 0.17]) box([x, 0.335, -0.5], 0.1, 0.05, 0.012, 0.004, vnorm([1, 0, -x * 1.5]), [0, 1, 0]); mat = 0; for (const x of [-0.17, 0.17]) box([x, 0.335, -0.51], 0.112, 0.062, 0.012, 0.005, vnorm([1, 0, -x * 1.5]), [0, 1, 0]); }
    if (!K.prop) { mat = 0; arch(0.55, 0.12, eyeW + 0.01, 0.42, 0.03, 0.035); }
    if (K.prop) { // flat armoured windscreen with corner posts, and hoops of the sliding canopy
      const tp = 0.2, zf = -0.95, zt = -0.62; mat = 7; for (const s of [1, -1]) { tube([[s * 0.2, -0.17, zf], [s * 0.17, tp, zt]], 0.009, 0.013, 8, [0, 0, 1]); } tube([[0.17, tp, zt], [0, tp + 0.008, zt], [-0.17, tp, zt]], 0.009, 0.012, 8, [0, 0, 1]);
      arch(-0.56, 0.0, 0.385, 0.27, 0.0085, 0.013); if (K.frame > 1) { arch(-0.2, 0, 0.4, 0.31, 0.007, 0.011); arch(0.3, 0, 0.4, 0.3, 0.007, 0.011); for (const s of [1, -1]) tube([[s * 0.315, 0.13, -0.56], [s * 0.33, 0.15, 0.3]], 0.006, 0.008, 6, [0, 1, 0]); } else arch(0.5, 0, 0.36, 0.28, 0.016, 0.018); }
    // canopy glass around the head
    out = gA; mat = 0; sheet(24, 16, (u, v) => { const t = Math.PI * (0.02 + 0.96 * u), q = -1 + v * 1.6, w = Math.sqrt(Math.max(0, 1 - Math.pow(Math.abs(q), 2.6))); return [Math.cos(t) * (eyeW - 0.004) * w, -0.18 + Math.sin(t) * (K.prop ? 0.47 : 0.62) * w, q * 1.35]; });
    // HUD glass (or the reflector plate of the gun sight)
    out = hA; { const Z = -0.6, w = K.prop ? 0.05 : HUDG.w * 0.6, y0 = K.prop ? -0.07 : -HUDG.dn * 0.6, y1 = K.prop ? 0.05 : HUDG.up * 0.6, ln = K.prop ? 0.05 : 0.035, r = w * 0.22, pts = []; const cn = (cx, cy, a0) => { for (let i = 0; i <= 5; i++) { const t = a0 + i / 5 * Math.PI / 2; pts.push([cx + Math.cos(t) * r, cy + Math.sin(t) * r]); } }; pts.push([w, y0]); cn(w - r, y1 - r, 0); cn(-w + r, y1 - r, Math.PI / 2); pts.push([-w, y0]);
      const at = p => [p[0], p[1], Z + (p[1] - y0) / (y1 - y0) * ln], n = vnorm([0, -ln, y1 - y0]), uv = p => [(p[0] / w + 1) / 2, (p[1] - y0) / (y1 - y0)], c = [0, (y0 + y1) / 2]; for (let i = 0; i < pts.length; i++) { const p = pts[i], q = pts[(i + 1) % pts.length]; [c, p, q].forEach(x => vtx(at(x), n, uv(x)[0], uv(x)[1])); } }
    const mk = d => R.mesh(new Float32Array(d), 'cock'); return { K, main: mk(a), glass: mk(gA), hud: mk(hA) };
  },
  screen(name, c, half, D) { D.setMat(4); D.plate(c, [half, 0, 0], vmul(D.tilt, half), (u, v) => this.uv(name, u, v)); },
  // display unit: frame, screen, five keys on each side
  mfdUnit(name, x, y, s, D) {
    const h = s / 2, f = h * 0.17, z = D.pz(y) + 0.012, r = [1, 0, 0], T = D.tilt; D.setMat(2); const n = vcross(r, T); const at = (a, b, d) => vadd(vadd([x, y, z], [a, 0, 0]), vadd(vmul(T, b), vmul(n, d)));
    for (const k of [1, -1]) { D.box(at(0, k * (h + f / 2), 0), s + f * 2, f, 0.026, 0.004, r, T); D.box(at(k * (h + f / 2), 0, 0), f, s, 0.026, 0.004, r, T); } this.screen(name, at(0, 0, 0.004), h, D);
    D.setMat(1); for (let i = 0; i < 5; i++) { const q = (i - 2) * s * 0.17; for (const k of [1, -1]) { D.box(at(q, k * (h + f * 0.55), 0.0145), s * 0.075, f * 0.46, 0.006, 0.0014, r, T); D.box(at(k * (h + f * 0.55), q, 0.0145), f * 0.46, s * 0.075, 0.006, 0.0014, r, T); } }
    D.setMat(6); for (const [a, b] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { const p = at(a * (h + f * 0.55), b * (h + f * 0.55), 0.012); D.knob(p[0], p[1], p[2], f * 0.22, 0.008); }
  },
  dialUnit(name, x, y, r, D) { const z = D.pz(y) + 0.006, T = D.tilt, n = vcross([1, 0, 0], T), at = d => vadd([x, y, z], vmul(n, d)), P = []; D.setMat(2); for (let i = 0; i <= 28; i++) { const t = i / 28 * TAU; P.push(vadd(at(0.003), vadd([Math.cos(t) * r, 0, 0], vmul(T, Math.sin(t) * r)))); } D.tube(P, 0.0035, 0.006, 6, n); this.screen(name, at(0.002), r * 0.98, D); D.setMat(3); for (const [a, b] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { const p = vadd(at(0.001), vadd([a * r * 0.86, 0, 0], vmul(T, b * r * 0.86))); D.knob(p[0], p[1], p[2], 0.0028, 0.002); } },
  lightRow(x, y, w, h, z, D) { D.setMat(2); D.box([x, y, z], w + 0.01, h + 0.01, 0.02, 0.003); D.setMat(4); D.plate([x, y, z + 0.0105], [w / 2, 0, 0], [0, h / 2, 0], (u, v) => this.uv('lights', u, v)); },
  jetPanel(K, id, D) {
    const { box, plate, tube, setMat, pz } = D;
    // HUD: projector block on the coaming, support arms, control panel with the text display under it
    setMat(0); box([0, -0.146, -0.665], 0.2, 0.05, 0.2, 0.012); box([0, -0.121, -0.64], 0.13, 0.012, 0.11, 0.004); setMat(5); { const w = HUDG.w * 0.6 + 0.004; setMat(0); for (const s of [1, -1]) tube([[s * w * 0.9, -0.15, -0.61], [s * w, -HUDG.dn * 0.6 + 0.012, -0.6], [s * w, HUDG.up * 0.05, -0.583]], 0.0022, 0.007, 6, [0, 0, 1]); }
    const cw = K.mfd === 3 ? 0.15 : 0.17; setMat(2); box([0, -0.206, -0.668], cw, 0.074, 0.05, 0.006); setMat(4); plate([0, -0.188, -0.6425], [cw * 0.42, 0, 0], [0, 0.017, 0], (u, v) => this.uv('ded', u, v)); setMat(1); for (let i = 0; i < 6; i++) for (let j = 0; j < 2; j++) box([(i - 2.5) * cw * 0.145, -0.217 - j * 0.0155, -0.6415], cw * 0.11, 0.0115, 0.007, 0.002);
    this.lightRow(-0.21, -0.212, 0.13, 0.036, -0.69, D); setMat(2); box([0.21, -0.212, -0.7], 0.13, 0.04, 0.03, 0.005); setMat(1); for (let i = 0; i < 5; i++) for (let j = 0; j < 2; j++) box([0.21 + (i - 2) * 0.024, -0.204 - j * 0.016, -0.683], 0.018, 0.011, 0.008, 0.002);
    if (K.mfd === 3) { this.mfdUnit('hsd', -0.222, -0.335, 0.155, D); this.mfdUnit('sms', 0.222, -0.335, 0.155, D); this.mfdUnit('fcr', 0, -0.345, 0.15, D); this.mfdUnit('eng', 0, -0.56, 0.13, D); this.dialUnit('rwr', 0.355, -0.27, 0.036, D); this.dialUnit('rwr', -0.355, -0.27, 0.036, D); }
    else if (K.mfd === 2) { this.mfdUnit('hsd', -0.185, -0.335, 0.165, D); this.mfdUnit('sms', 0.185, -0.335, 0.165, D); this.mfdUnit(K.ped ? 'eng' : 'fcr', 0, -0.335, 0.095, D); this.dialUnit('rwr', -0.34, -0.285, 0.044, D); this.dialUnit('rwr', 0.34, -0.285, 0.044, D); this.mfdUnit('fcr', 0, -0.52, 0.13, D); }
    else { this.mfdUnit('hsd', 0.2, -0.33, 0.15, D); this.dialUnit('asi', -0.27, -0.285, 0.046, D); this.dialUnit('alt', -0.16, -0.285, 0.046, D); this.dialUnit('hdg', -0.27, -0.392, 0.046, D); this.dialUnit('rwr', -0.16, -0.392, 0.046, D); this.dialUnit('att', -0.02, -0.325, 0.068, D); this.mfdUnit('sms', 0, -0.52, 0.12, D); this.dialUnit('eng', 0.345, -0.285, 0.044, D); this.dialUnit('eng', -0.355, -0.33, 0.034, D); }
    setMat(3); for (const s of [1, -1]) for (let i = 0; i < 3; i++) { const y = -0.42 - i * 0.05; D.knob(s * 0.365, y, pz(y), 0.009, 0.016); }
  },
  propPanel(K, id, D) {
    const { box, tube, setMat, knob, pz } = D, r = 0.05; [['asi', -0.17, -0.28], ['hdg', -0.055, -0.28], ['att', 0.06, -0.28], ['alt', 0.175, -0.28], ['rpm', -0.17, -0.395], ['vsi', -0.055, -0.395], ['rpm', 0.175, -0.395], ['asi', 0.06, -0.395]].forEach(([n, x, y], i) => this.dialUnit(i === 7 ? 'vsi' : n, x, y, r, D));
    setMat(3); for (let i = 0; i < 7; i++) knob(-0.3 + i * 0.022 + (i > 3 ? 0.48 : 0), -0.32, pz(-0.32), 0.006, 0.014); setMat(6); knob(-0.3, -0.25, pz(-0.25), 0.017, 0.012); knob(0.3, -0.25, pz(-0.25), 0.017, 0.012); setMat(3); tube([[-0.31, -0.42, -0.66], [-0.31, -0.36, -0.6]], 0.006, 0.006, 8, [1, 0, 0]);
    // reflector gun sight: body, lens, pad
    setMat(2); box([0, -0.137, -0.625], 0.07, 0.07, 0.12, 0.014); box([0, -0.098, -0.61], 0.056, 0.016, 0.075, 0.006); setMat(3); tube([[0, -0.094, -0.61], [0, -0.086, -0.61]], 0.02, 0.02, 20, [0, 0, 1]); setMat(6); tube([[-0.028, -0.125, -0.562], [0.028, -0.125, -0.562]], 0.013, 0.013, 12, [0, 1, 0]); setMat(3); for (const s of [1, -1]) tube([[s * 0.051, -0.09, -0.6], [s * 0.051, 0.02, -0.57]], 0.0016, 0.0045, 6, [0, 0, 1]); box([0.046, -0.13, -0.61], 0.016, 0.024, 0.024, 0.004);
  },
  get(id) { return this.cache[id] || (this.cache[id] = this.build(id)); },
  // ---------- drawing ----------
  // the cockpit has its own projection (it starts a few centimetres from the eye) and sits in front of the scene's depth
  matrices(me) {
    const C = R.cam, V = this.v || (this.v = M4.create()), P = this.p || (this.p = M4.create()), e = _a.copy(this.sway), q = _q.copy(me.q).conj().mul(C.q); _c.copy(e).rot(me.q); M4.fromQP(this.m, me.q, this.org.copy(C.pos).sub(_c)); M4.fromQP(this.mr, me.q, _c.scale(-1));
    M4.persp(P, C.fov, C.aspect, PIT_NEAR, PIT_FAR); M4.view(V, q, e); R.nudge(M4.mul(this.cvp, P, V));
  },
  // the aircraft's own model is left out this close to the eye (a ball: centre, radius); in the two-seaters it ends in front of the other crew member
  cut(pl) {
    const c = this.ball || (this.ball = new Float32Array(4)), a = pl.st.prop ? 1.15 : 1.75, b = (COCK[pl.def.id] || 0).back || a, p = pl.fwd(_a).scale((a - b) / 2).add(R.cam.pos); c[0] = p.x; c[1] = p.y; c[2] = p.z; c[3] = (a + b) / 2; return c;
  },
  uniforms(p) { const gl = R.gl, u = p.u; gl.uniformMatrix4fv(u.uModel, false, R.direct ? this.m : this.mr); gl.uniformMatrix4fv(u.uCVP, false, this.cvp); if (u.uSunVis) gl.uniform1f(u.uSunVis, this.sun); },
  shadow(me) { this.mod = this.get(me.def.id); this.matrices(me); if (Shadow.on) Shadow.add(R.cam.pos, 1.55, vp => { const gl = R.gl, p = R.use(R.P.cockZ); gl.uniformMatrix4fv(p.u.uCVP, false, vp); gl.uniformMatrix4fv(p.u.uModel, false, this.m); p.frame = -1; R.bind(p, this.mod.main); gl.drawArrays(gl.TRIANGLES, 0, this.mod.main.n); }, 2); this.sun = me.sunK; },
  draw(me, now) {
    this.update(me, now); if (!this.mod) this.shadow(me); const gl = R.gl, K = this.mod.K, p = R.use(R.direct ? R.P.cock : R.P.cockS); this.uniforms(p); if (!R.direct) { R.motion(this, me.q, this.org); gl.uniformMatrix4fv(p.u.uMot, false, R.mot); const n = me.up(_a); gl.uniform3f(p.u.uUpA, n.x, n.y, n.z); } R.bindTex(0, this.tex); gl.uniform3fv(p.u.uPaint, K.col); gl.uniform3fv(p.u.uSide, K.side || K.col); gl.uniform1f(p.u.uGlow, 0.13);
    gl.depthRange(0, 0.02); R.blend(null); gl.disable(gl.CULL_FACE); gl.depthMask(true); R.bind(p, this.mod.main); gl.drawArrays(gl.TRIANGLES, 0, this.mod.main.n); gl.depthRange(0.02, 1);
  },
  drawGlass(me) {
    const gl = R.gl, p = R.use(R.P.cockG); this.uniforms(p); gl.depthRange(0, 0.02); R.blend('over'); gl.depthMask(false); gl.disable(gl.CULL_FACE); gl.uniform3f(p.u.uTint, 0.75, 1, 0.85); gl.uniform1f(p.u.uKind, 0); R.bind(p, this.mod.glass); gl.drawArrays(gl.TRIANGLES, 0, this.mod.glass.n);
    gl.uniform1f(p.u.uKind, 1); R.bind(p, this.mod.hud); gl.drawArrays(gl.TRIANGLES, 0, this.mod.hud.n); gl.depthRange(0, 1); gl.depthMask(true); R.blend(null);
  },
};
