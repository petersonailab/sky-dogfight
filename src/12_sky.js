// ===================== quality settings, environment data, sky + sea =====================
// GFX: what each quality level draws. The level is the player's choice; the resolution inside a level follows the frame time.
const GFX = {
  q: 2, msaa: 4, scale: 1, ss: 1, min: 0.6, k: 1, cloudDiv: 4, cloudSteps: 72, shadow: 1024, bloom: 6, fxaa: false, volN: 256, hdPx: 5, dynamic: true,
  LV: {
    1: { beams: false, msaa: 0, scale: 1.25, ss: 1, min: 0.62, cloudDiv: 5, cloudSteps: 44, shadow: 768, bloom: 4, fxaa: true, volN: 192, hdPx: 34 },
    2: { beams: false, msaa: 4, scale: 1.5, ss: 1, min: 0.62, cloudDiv: 4, cloudSteps: 64, shadow: 1024, bloom: 5, fxaa: false, volN: 256, hdPx: 5 },
    3: { msaa: 4, scale: 2, ss: 1, min: 0.8, cloudDiv: 3, cloudSteps: 92, shadow: 2048, bloom: 6, fxaa: false, volN: 256, hdPx: 3, beams: true },
    4: { msaa: 4, scale: 2, ss: 1.5, min: 0.66, cloudDiv: 3.4, cloudSteps: 110, shadow: 2048, bloom: 7, fxaa: false, volN: 256, hdPx: 3, beams: true },
  },
  set(q) { this.q = this.LV[q] ? q : 2; Object.assign(this, this.LV[this.q]); this.ok = -1; this.bad = 9; this.probe = 0; this.capped = 0; this.slow = this.fast = 0; this.hold = 2; this.setLevel(1); },
  // render scale: device pixels per CSS pixel, times the dynamic factor. ss: draw more pixels than the screen has and average
  // them ('極致'); never more than nine million pixels
  current() { const d = window.devicePixelRatio || 1; return Math.min(Math.max(Math.min(d, this.scale), Math.min(d * this.ss, 2)), Math.sqrt(9e6 / (innerWidth * innerHeight || 1))) * this.k; },
  // ---------- the graphics card ----------
  card() { if (this.cardS === undefined) { let s = ''; try { const gl = R.gl, x = gl.getExtension('WEBGL_debug_renderer_info'); s = String((x && gl.getParameter(x.UNMASKED_RENDERER_WEBGL)) || gl.getParameter(gl.RENDERER) || ''); } catch (e) { /* hidden by the browser */ } this.cardS = s; } return this.cardS; },
  // "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x00002504) Direct3D11 vs_5_0 ps_5_0, D3D11)" -> "NVIDIA GeForce RTX 3060"
  cardName(s = this.card()) { const m = /^ANGLE \([^,]+, (.+?)(?:, [^,]*)?\)$/.exec(s); return (m ? m[1] : s).replace(/^ANGLE Metal Renderer: /, '').replace(/\(0x[0-9a-f]+\)/ig, '').replace(/ (Direct3D|OpenGL|Vulkan|vs_).*$/i, '').replace(/\((R|TM|C)\)/gi, '').replace(/\s+/g, ' ').trim(); },
  // the level a computer starts with, by the name of its graphics card; what turns out too slow is lowered in flight
  guess(s = this.card()) {
    if (/swiftshader|llvmpipe|software|basic render/i.test(s)) return 1;
    if (/\brtx\b|quadro|\bgtx\s?(9[678]|1[06]\d)0|\brx\s?\d{3,4}|radeon pro|\barc\b.*\b[ab]\d{3}|apple (m\d|gpu)/i.test(s)) return 3;
    if (/intel.*\bu?hd graphics|intel.*\bhd\b/i.test(s)) return 1;
    return 2;
  },
  // workload inside a quality level, 1 = full .. 0 = lowest: first a little resolution, then multisampling is swapped for
  // the cheaper edge filter, then the rest of the resolution
  setLevel(l) {
    const L = this.LV[this.q]; this.level = clamp(l, 0, 1); const top = !L.msaa || this.level >= 0.5; this.msaa = top ? L.msaa : 0; this.fxaa = !this.msaa;
    this.k = !L.msaa ? lerp(this.min, 1, this.level) : top ? lerp(0.82, 1, this.level * 2 - 1) : lerp(this.min, 0.92, this.level * 2); this.slow = this.fast = 0; this.hold = 1.3;
  },
  // called once per frame with the real frame time (s): looks for the highest workload that still holds the frame rate
  slow: 0, fast: 0, crawl: 0, hold: 0, ema: 0.016, level: 1, ok: -1, bad: 9, probe: 0, capped: 0,
  tick(dt) {
    if (!this.dynamic || dt <= 0) return;
    if (dt > 0.5) { // a single pause (another tab, a long calculation) says nothing; one after the other means that this is far too much for the computer
      if (++this.crawl < 4 || window.__DF_TEST__) return; this.crawl = 0; if (this.level > 0) { this.bad = this.level; this.setLevel(0); } else if (this.q > 1) UI.lowerQuality(); return;
    }
    this.crawl = 0;
    this.ema += (dt - this.ema) * 0.08; this.hold = Math.max(0, this.hold - dt); this.bad += dt * 0.002;   // what was too much once may be fine later
    if (this.hold > 0 || (this.capped && this.ema < this.capped * 1.3)) return;
    if (this.ema > 0.0195) { this.slow += dt; this.fast = 0; } else if (this.ema < 0.0172) { this.fast += dt; this.slow = 0; } else { this.slow = Math.max(0, this.slow - dt); this.fast = 0; }
    if (this.slow > 1.2) {
      if (this.probe) { // already at the lowest: if that did not help, the graphics card is not what holds things up (30 Hz screen, busy processor)
        if (this.ema > this.probe * 0.9) { this.capped = this.ema; this.probe = 0; this.setLevel(this.back); return; }
        if (this.slow > 5 && this.q > 1 && typeof UI !== 'undefined' && UI.lowerQuality) { this.probe = 0; UI.lowerQuality(); } return;
      }
      this.bad = Math.min(this.bad, this.level); if (this.ok < 0 || this.ok >= this.bad) { this.probe = this.ema; this.back = this.level; this.ok = -1; this.setLevel(0); } else this.setLevel(this.bad - this.ok < 0.12 ? this.ok : (this.ok + this.bad) / 2);
    } else if (this.fast > 2.5) { this.probe = 0; this.fast = 0; this.ok = this.level; if (this.level < 1 && this.bad - this.level > 0.12) this.setLevel(Math.min(1, (this.level + Math.min(this.bad, 1.05)) / 2)); }
  },
};

// scenes: sun height and azimuth (deg), haze, how much cloud. The round number picks one, so every player sees the same sky.
const SKIES = [
  { id: 'day', name: '晴朗午後', sunEl: 37, sunAz: 38, haze: 1.7, cover: 1, seed: 5, expo: 9.4 },
  { id: 'gold', name: '黃昏', sunEl: 11.5, sunAz: 62, haze: 2.1, cover: 0.9, seed: 11, expo: 12 },
  { id: 'noon', name: '正午', sunEl: 61, sunAz: 20, haze: 1.3, cover: 1.15, seed: 23, expo: 8.6 },
  { id: 'dawn', name: '清晨', sunEl: 17, sunAz: -72, haze: 2.6, cover: 0.75, seed: 31, expo: 11 },
];

const Env = {
  sun: new V3(0.6, 0.6, 0.5).norm(), sky: SKIES[0], ready: false, volReady: false, want: '', have: '', atm: null, vol: null, expo: 7.4, expoK: 1,
  sunCol: new Float32Array([0.9, 0.8, 0.7]), ambU: new Float32Array(3), ambS: new Float32Array(3), ambD: new Float32Array(3), mie: new Float32Array([1.7, 1, 0.4]), seaRef: new Float32Array(3),
  bR: new Float32Array([5.802e-6, 13.558e-6, 33.1e-6]), skyA: new Float32Array([0, 1, 0, 0.02]), bM: new Float32Array([8e-6, 1 / 1300]), sunAz: new Float32Array([1, 0]),
  flashP: new Float32Array(8), flashC: new Float32Array(6), shSun: new Float32Array([1 / 32768, 0, 700, 1]), vb: new Float32Array([1 / 32768, 700, 1 / 2880, 3580]),
  tex: {}, jobs: [], pool: null, fade: 0, probe: null, probeI: 0, probeT: -1,
  // ---------- generation (worker, or in slices on the main thread) ----------
  init() {
    const blank = (r, g, b, a) => R.texture({ w: 1, h: 1, data: new Uint8Array([r, g, b, a]) });
    this.tex = { sky: blank(70, 90, 120, 60), noise: blank(128, 128, 128, 128), wave: R.gl2 ? R.texture({ w: 1, h: 1, fmt: 'f16', data: new Float32Array([0, 0, 0.45, 0.45]) }) : blank(128, 128, 60, 60), shadow: blank(255, 255, 255, 255) };
    if (R.gl2) { const w8 = new Uint8Array([255, 255, 255, 255]); this.tex.vol = R.texture({ w: 1, h: 1, d: 1, data: w8 }); this.tex.det = R.texture({ w: 1, h: 1, d: 1, data: w8 }); }
    this.job('noise2', {}, r => this.swap('noise', { w: r.N, h: r.N, data: r.data, mips: true, repeat: true }));
    this.job('waves', {}, r => {
      if (R.gl2) this.swap('wave', { w: r.N, h: r.N, fmt: 'f16', data: r.data, mips: true, repeat: true, aniso: true });
      else { const d = new Uint8Array(r.data.length); for (let i = 0; i < d.length; i++) d[i] = clamp(Math.round((i & 3) < 2 ? r.data[i] * 32 + 128 : r.data[i] * 16), 0, 255); this.swap('wave', { w: r.N, h: r.N, data: d, mips: true, repeat: true, aniso: true }); }
    });
    if (!R.direct) this.probe = [0, 1].map(() => R.target(256, 128, { fmt: 'f16', mips: true, repeat: true }));
  },
  swap(name, o) { const old = this.tex[name]; this.tex[name] = R.texture(o); if (old) R.gl.deleteTexture(old); },
  // choose the sky (by id or index); generation runs in the background and the scene switches when it is complete
  load(sel) {
    const S = typeof sel === 'number' ? SKIES[((sel % SKIES.length) + SKIES.length) % SKIES.length] : SKIES.find(s => s.id === sel) || SKIES[0];
    if (this.want === S.id) return; this.want = S.id;
    const el = S.sunEl * DEG, az = S.sunAz * DEG, sun = [Math.cos(el) * Math.cos(az), Math.sin(el), Math.cos(el) * Math.sin(az)];
    let atm = null, vol = null; const both = () => { if (this.want === S.id && atm && (vol || !this.ready)) this.apply(S, sun, atm, vol); };   // whichever comes first; a later sky switches when both are there
    this.job('atmosphere', { sunEl: S.sunEl, haze: S.haze }, r => { atm = r; both(); });
    const n = GFX.volN; if (!this.detReady && R.gl2 && !R.direct) this.job('noise3', {}, r => { this.swap('det', { w: r.N, h: r.N, d: r.N, data: r.data, mips: true, repeat: true }); this.detReady = true; });
    this.job('clouds', { N: R.direct ? 128 : n, NY: R.direct ? 32 : n / 4, seed: S.seed, cover: S.cover, sun }, r => { vol = r; both(); });
  },
  apply(S, sun, atm, vol) {
    this.sky = S; this.sun.set(sun[0], sun[1], sun[2]); this.atm = atm; this.expo = S.expo; this.have = S.id;
    const l = Math.hypot(sun[0], sun[2]) || 1; this.sunAz[0] = sun[0] / l; this.sunAz[1] = sun[2] / l;
    this.mie.set(atm.mie); this.bM[0] = 4.44e-6 * S.haze;
    // the sky map; the 8-bit version (no float textures) keeps the square root
    let d = atm.lut; if (!R.gl2) { d = new Uint8Array(atm.lut.length); for (let i = 0; i < d.length; i++) d[i] = clamp(Math.round(Math.sqrt(atm.lut[i] * 4) * 255), 0, 255); }
    this.swap('sky', { w: atm.W, h: atm.H * atm.alts.length, fmt: R.gl2 ? 'f16' : 'rgba8', data: d });
    // light that comes back from the sea (scattered in the water + the reflected sky)
    const E = i => atm.sun[0][i] * sun[1] + atm.ambUp[i] * 3.0, wat = [0.010, 0.026, 0.043];
    for (let i = 0; i < 3; i++) { this.ambU[i] = atm.ambUp[i]; this.ambS[i] = atm.ambSide[i]; this.seaRef[i] = E(i) / Math.PI * wat[i] + atm.ambSide[i] * 0.09; this.ambD[i] = this.seaRef[i] + atm.ambDn[i]; }
    this.ready = true; this.probeI = 0; this.probeAll = true;
    if (vol) {
      this.vol = vol; this.volReady = true;
      this.shSun[0] = 1 / vol.S; this.shSun[2] = vol.y0; this.shSun[3] = 1;
      this.vb[0] = 1 / vol.S; this.vb[1] = vol.y0; this.vb[2] = 1 / (vol.vy * vol.NY); this.vb[3] = vol.top;
      if (R.gl2 && !R.direct) this.swap('vol', { w: vol.N, h: vol.NY, d: vol.N, data: vol.data, repeat: true });
      this.fade = this.fade || 0; this.swap('shadow', { w: vol.N, h: vol.N, fmt: 'r8', data: vol.shadow, mips: true, repeat: true });
      Clouds.changed();
    }
  },
  // the jobs run side by side, one per processor core (up to four); without workers one after the other on the main thread
  job(fn, o, done) { this.jobs.push({ fn, o, done, sent: false }); this.pump(); },
  pump() {
    const finish = (J, r) => { this.jobs.splice(this.jobs.indexOf(J), 1); try { J.done(r); } catch (e) { console.error(e); } this.pump(); };
    if (this.pool === null) {
      this.pool = []; const src = 'const G=(' + envGen.toString() + ')();onmessage=e=>{const r=G[e.data.fn](e.data.o),t=[];for(const k in r)if(r[k]&&r[k].buffer)t.push(r[k].buffer);postMessage(r,t);};';
      try { const url = URL.createObjectURL(new Blob([src], { type: 'text/javascript' })); for (let i = 0; i < clamp((navigator.hardwareConcurrency || 2) - 1, 1, 4); i++) this.pool.push({ w: new Worker(url), J: null }); } catch (e) { this.pool = []; }
    }
    for (const P of this.pool) {
      if (P.J) continue; const J = this.jobs.find(q => !q.sent); if (!J) return; J.sent = true; P.J = J;
      P.w.onmessage = e => { P.J = null; finish(J, e.data); };
      P.w.onerror = e => { if (e.preventDefault) e.preventDefault(); this.pool = []; for (const q of this.jobs) q.sent = false; this.pump(); };   // e.g. workers from blobs are not allowed here
      P.w.postMessage({ fn: J.fn, o: J.o });
    }
    if (!this.pool.length && !this.inline && this.jobs.length) { this.inline = true; const J = this.jobs[0]; setTimeout(() => { if (!this.gen) this.gen = envGen(); const r = this.gen[J.fn](J.o); this.inline = false; finish(J, r); }, 30); }
  },
  // ---------- queries on the CPU copy ----------
  // cloud data at a world position: signed distance to the cloud surface (m, negative inside) and sunlight 0..1
  at(p, out) {
    const V = this.vol; out.d = 1000; out.sun = 1; if (!V) return out;
    const N = V.N, fx = p.x / V.S * N - 0.5, fz = p.z / V.S * N - 0.5, fy = (p.y - V.y0) / V.vy - 0.5;
    const x0 = Math.floor(fx), z0 = Math.floor(fz), y0 = clamp(Math.floor(fy), 0, V.NY - 2), u = fx - x0, w = fz - z0, v = clamp(fy - y0, 0, 1);
    let r = 0, g = 0;
    for (let c = 0; c < 8; c++) {
      const i = c & 1, j = (c >> 1) & 1, k = c >> 2, wt = (i ? u : 1 - u) * (j ? v : 1 - v) * (k ? w : 1 - w);
      const q = (((((z0 + k) % N) + N) % N * V.NY + y0 + j) * N + ((x0 + i) % N + N) % N) * 4; r += V.data[q] * wt; g += V.data[q + 1] * wt;
    }
    const t = Math.pow(g / 255, 6 * 0.7);
    r = r / 255 - 0.5; const ar = Math.abs(r); out.d = p.y > V.top || p.y < V.y0 ? 1000 : ar < 0.25 ? r * 512 : Math.sign(r) * (128 + (ar - 0.25) * 3488); out.sun = p.y > V.top ? 1 : p.y < V.y0 ? t : t; return out;
  },
  // ---------- per frame ----------
  frame() {
    const now = performance.now(), fd = Math.min(0.3, (now - (this.ft || now)) / 1300); this.ft = now; if (this.volReady && this.detReady && this.fade < 1) this.fade = Math.min(1, this.fade + fd);
    const C = R.cam, A = this.atm, h = clamp(C.pos.y / 1000, 0.002, 12); if (!A) return;
    const al = A.alts, i = h < al[1] ? 0 : 1; this.skyA[0] = i; this.skyA[1] = i + 1;
    this.skyA[2] = clamp((h - al[i]) / (al[i + 1] - al[i]), 0, 1); this.skyA[3] = Math.acos(6360 / (6360 + h));
    const hs = [0, 1, 2, 3, 4.5, 6, 8]; let k = 0; while (k < 5 && h > hs[k + 1]) k++;
    const f = clamp((h - hs[k]) / (hs[k + 1] - hs[k]), 0, 1); for (let c = 0; c < 3; c++) this.sunCol[c] = lerp(A.sun[k][c], A.sun[k + 1][c], f);
  },
  uniforms(u) {
    const gl = R.gl, S = this.sun;
    if (u.uExpo) gl.uniform1f(u.uExpo, this.expo * this.expoK);
    if (u.uSunDir) gl.uniform3f(u.uSunDir, S.x, S.y, S.z);
    if (u.uSunCol) gl.uniform3fv(u.uSunCol, this.sunCol);
    if (u.uSkyA) gl.uniform4fv(u.uSkyA, this.skyA);
    if (u.uSunAz) gl.uniform2fv(u.uSunAz, this.sunAz);
    if (u.uMie) gl.uniform3fv(u.uMie, this.mie);
    if (u.uBR) gl.uniform3fv(u.uBR, this.bR);
    if (u.uBM) gl.uniform2fv(u.uBM, this.bM);
    if (u.uAmbU) gl.uniform3fv(u.uAmbU, this.ambU);
    if (u.uAmbS) gl.uniform3fv(u.uAmbS, this.ambS);
    if (u.uAmbD) gl.uniform3fv(u.uAmbD, this.ambD);
    if (u.uSeaRef) gl.uniform3fv(u.uSeaRef, this.seaRef);
    if (u.uFlashP) gl.uniform4fv(u.uFlashP, this.flashP);
    if (u.uFlashC) gl.uniform3fv(u.uFlashC, this.flashC);
    if (u.uCSh) gl.uniform4fv(u.uCSh, this.shSun);
    if (u.uFade) gl.uniform1f(u.uFade, this.fade);
    if (u.uVB) gl.uniform4fv(u.uVB, this.vb);
  },
  // textures every scene shader may use, bound once per frame
  bind() {
    const T = this.tex; R.bindTex(1, T.sky); R.bindTex(2, T.noise); R.bindTex(3, T.wave); R.bindTex(4, T.shadow);
    if (R.gl2 && !R.direct) { R.bindTex(5, this.probe[this.probeI & 1].tex[0]); R.bindTex(7, T.vol, R.gl.TEXTURE_3D); R.bindTex(8, T.det, R.gl.TEXTURE_3D); }
    R.gl.activeTexture(R.gl.TEXTURE0);
  },
  // two moving lights (explosions, afterburner): position, radius^2 / intensity colour in scene units
  flash(i, p, soft, r, g, b) { const P = this.flashP, C = this.flashC; P[i * 4] = p.x; P[i * 4 + 1] = p.y; P[i * 4 + 2] = p.z; P[i * 4 + 3] = soft; C[i * 3] = r; C[i * 3 + 1] = g; C[i * 3 + 2] = b; },
  // surroundings as seen from the camera (equirectangular, with blurred levels): used for reflections and ambient light.
  // One eighth is redrawn per frame into the hidden copy, then the two swap.
  updateProbe() {
    if (R.direct || !this.ready) return;
    const gl = R.gl, all = this.probeAll, T = this.probe[(this.probeI + 1) & 1], p = R.use(R.P.probe);
    if (all) this.probeStrip = 0;
    R.bindTarget(T); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); R.blend(null);
    const n = 8, s = this.probeStrip || 0;
    if (!all) { gl.enable(gl.SCISSOR_TEST); gl.scissor(s * T.w / n, 0, T.w / n, T.h); }
    gl.uniform1f(p.u.uVolOn, this.volReady ? 1 : 0);
    R.full(p); gl.disable(gl.SCISSOR_TEST); gl.enable(gl.DEPTH_TEST);
    this.probeStrip = (s + 1) % n;
    if (all || s === n - 1) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, T.tex[0]); gl.generateMipmap(gl.TEXTURE_2D); this.probeI++; this.probeAll = false; R.bindTex(5, T.tex[0]); gl.activeTexture(gl.TEXTURE0); }
  },
};

// the sea surface: three scrolling layers of a wave field that carries its own statistics (mean slope and mean square),
// so far away the lost ripples become roughness; reflections, sun glitter (Cox-Munk slopes), whitecaps, cloud shadows
const GLSL_SEA = `
uniform sampler2D uWave; uniform sampler2D uNoise; uniform sampler2D uCShadow; uniform vec4 uCSh; uniform float uTime; uniform float uPx;
float cloudSun(vec3 P) { return texture2D(uCShadow, (P.xz + uSunDir.xz / max(uSunDir.y, 0.05) * (uCSh.z - P.y)) * uCSh.x).r; }
vec4 waveTap(vec2 q) { vec4 w = texture2D(uWave, q);
#ifndef GL2
  w = vec4(w.xy * 8.0 - 4.0, w.zw * 16.0);
#endif
  return w; }
vec3 sea(vec3 d, float s) {
  vec3 P = uCam + d * s; vec2 q = P.xz; float t = uTime;
  vec4 g0 = texture2D(uNoise, q / 7300.0 + vec2(t * 2e-4, 0.0)), g1 = texture2D(uNoise, q.yx / 1900.0 - vec2(0.0, t * 7e-4));
  float gust = clamp(g0.r * 1.5 + g1.r * 0.9 - 0.75, 0.0, 1.0);
  vec4 a = waveTap(q / 31.0 + vec2(0.043, 0.012) * t), b = waveTap(vec2(q.x * 0.83 + q.y * 0.55, q.y * 0.83 - q.x * 0.55) / 127.0 + vec2(-0.016, 0.02) * t), c = waveTap(vec2(q.x * 0.36 - q.y * 0.93, q.y * 0.36 + q.x * 0.93) / 610.0 + vec2(0.009, 0.004) * t);
  // a layer whose repeat is only a few pixels wide would show as a grid: it turns into roughness first
  vec3 fd = smoothstep(vec3(7.0), vec3(38.0), vec3(31.0, 127.0, 610.0) * uPx / s);
  a = mix(vec4(0.0, 0.0, 0.45, 0.45), a, fd.x); b = mix(vec4(0.0, 0.0, 0.45, 0.45), b, fd.y); c = mix(vec4(0.0, 0.0, 0.45, 0.45), c, fd.z);
  vec3 A = vec3(0.115, 0.1, 0.062) * (0.62 + 0.75 * gust);
  vec2 sl = a.xy * A.x + (vec2(b.x * 0.83 - b.y * 0.55, b.y * 0.83 + b.x * 0.55)) * A.y + vec2(c.x * 0.36 + c.y * 0.93, c.y * 0.36 - c.x * 0.93) * A.z;
  vec3 v3 = max(vec3(a.z + a.w - dot(a.xy, a.xy), b.z + b.w - dot(b.xy, b.xy), c.z + c.w - dot(c.xy, c.xy)), 0.0) * 0.5;
  float var = dot(v3, A * A) + 0.0011 + 0.0012 * gust, sg = sqrt(var);
  float cv = max(-d.y, 0.004); vec3 n = normalize(vec3(-sl.x, 1.0, -sl.y)); float nv = max(dot(-d, n), 0.015);
  float F = 0.02 + 0.98 * pow(1.0 - nv, 5.0 * exp(-2.69 * sg)) / (1.0 + 22.7 * pow(sg, 1.5));
  float sh = cloudSun(P);
  vec3 r = reflect(d, n); r.y = abs(r.y) + sg * 0.55 + 0.012; r = normalize(r);
#if defined(HDR) && !defined(PROBE)
  vec3 ref = textureLod(uProbe, probeUV(r), 1.6 + 6.0 * sg).rgb;
#else
  vec3 ref = skyRad(r, 0.4);
#endif
  vec3 E = uSunCol * uSunDir.y * (0.12 + 0.88 * sh) + uAmbU * 3.0;
  vec3 body = E * 0.3183 * mix(vec3(0.0065, 0.026, 0.049), vec3(0.012, 0.047, 0.062), clamp(g0.g * 0.7 + sl.x * 1.5, 0.0, 1.0));
  vec3 L = mix(body, ref, F);
#ifndef PROBE
  vec3 H = normalize(uSunDir - d); vec2 dz = -H.xz / H.y - sl;
  float p = exp(-0.5 * dot(dz, dz) / var) / (6.2832 * var), h2 = H.y * H.y, vh = max(dot(-d, H), 0.0);
  L += uSunCol * sh * (0.02 + 0.98 * pow(1.0 - vh, 5.0)) * p / (4.0 * max(cv, 0.09) * h2 * h2);
  // whitecaps: single breakers scattered at random (no repeating pattern), more of them where it is windy; each one
  // rises, streaks out and fades within a few seconds
  float cs = 21.0, wc = smoothstep(2.2, 9.0, cs * uPx / s); if (wc > 0.0) {
    vec2 k = q / cs, id = floor(k); vec3 h = fract(sin(vec3(dot(id, vec2(127.1, 311.7)), dot(id, vec2(269.5, 183.3)), dot(id, vec2(419.2, 371.9)))) * 43758.5453);
    float ph = fract(t * 0.16 + h.z), on = step(h.x, 0.02 + 0.15 * gust * gust) * smoothstep(0.0, 0.12, ph) * smoothstep(1.0, 0.35, ph); vec2 e = (fract(k) - 0.5 - (h.yz - 0.5) * 0.44) * cs; e = vec2(e.x * 0.8 + e.y * 0.6, e.y * 0.8 - e.x * 0.6);
    float sz = 1.1 + 2.1 * h.y, r = length(e * vec2(0.55 + 0.4 * ph, 1.25)) / sz + (texture2D(uNoise, q / 37.0).r - 0.5) * 2.2; L = mix(L, E * 0.3183 * 0.62, on * wc * smoothstep(1.0, 0.35, r) * 0.85); }
#endif
  return L;
}
`;
// high thin cloud (cirrus) on a shell 9.5 km up, and the sun itself
const GLSL_HIGH = `
vec3 cirrus(vec3 c, vec3 d) {
  float dy = d.y, h = 9500.0 - uCam.y, k = 7.85e-8; if (h < 50.0) return c;
  float s = 2.0 * h / (dy + sqrt(max(dy * dy + 4.0 * k * h, 0.0))); if (dy < -0.03 || s > 3.0e5) return c;
  vec2 q = uCam.xz + d.xz * s;
  float m = texture2D(uNoise, q / 71000.0 + 0.31).r, a = texture2D(uNoise, vec2(q.x * 0.8 + q.y * 0.6, q.y * 0.8 - q.x * 0.6) / 33000.0).b, f = texture2D(uNoise, vec2(q.x * 0.72 + q.y * 0.69, q.y * 0.72 - q.x * 0.69) / 9800.0).b;
  float w = smoothstep(0.47, 0.72, m) * smoothstep(0.36, 0.86, a * 0.72 + f * 0.3);
  w *= 0.62 * smoothstep(-0.01, 0.1, dy); if (w <= 0.0) return c;
  float ct = dot(d, uSunDir), g = 0.72, hg = (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * ct, 1.5) * 0.0796;
  vec3 l = uSunCol * (0.105 + 0.2 * min(hg, 1.4)) + uAmbU * 0.7;
  return mix(c, aerial(l, d, min(s, 6.0e4)), w);
}
vec3 sunDisc(vec3 d) { float ct = dot(d, uSunDir); return uSunCol * (smoothstep(0.9999840, 0.9999905, ct) * 900.0 + 22.0 * exp((ct - 1.0) * 16000.0) + 0.5 * exp((ct - 1.0) * 900.0)); }
`;
// clouds from the 3-D volume (see 11_envgen.js): shared by the main cloud pass and the reflection probe
const GLSL_VOL = `
uniform sampler3D uVol; uniform sampler3D uDet; uniform vec4 uVB;
const float CURV = 7.85e-8, SIG = 0.032;
vec4 volTap(vec3 p) { return textureLod(uVol, vec3(p.x * uVB.x, clamp((p.y - uVB.y) * uVB.z, 0.012, 0.988), p.z * uVB.x), 0.0); }
float volDist(float r) { float x = r - 0.5, a = abs(x); return a < 0.25 ? x * 512.0 : sign(x) * (128.0 + (a - 0.25) * 3488.0); }
float hg(float c, float g) { float g2 = g * g; return 0.0795775 * (1.0 - g2) / pow(1.0 + g2 - 2.0 * g * c, 1.5); }
// light scattered toward the eye at a point with sun transmittance g^6 and sky transmittance b^6, extra optical depth tl
vec3 cloudLight(vec3 V, float tl, float ct, float h) {
  float tau = -6.0 * log(max(V.y, 0.004)) + tl, back = hg(ct, -0.25);
  float s = (exp(-tau) * (0.62 * hg(ct, 0.82) + 0.38 * back) + 0.62 * exp(-tau * 0.34) * (0.55 * hg(ct, 0.42) + 0.45 * back) + 0.62 * exp(-tau * 0.115) * 0.0796);
  float up = pow(V.z, 1.7);
  return uSunCol * s * 2.05 + (uAmbU * 1.15 + uAmbS * 0.4) * (0.2 + 0.8 * up) + (uSeaRef + uAmbS * 0.12) * 0.55 * (1.0 - h);
}
`;

// ---------- the shared full-screen sky + sea pass ----------
const SKY_VS = `attribute vec2 aPos; uniform mat4 uIVP; varying vec3 vDir;
void main() { vec4 a = uIVP * vec4(aPos, 1.0, 1.0); vDir = a.xyz / a.w; gl_Position = vec4(aPos, 0.999999, 1.0); }`;
SH.sky = {
  vs: SKY_VS,
  fs: GLSL_ENV + `
#ifdef HDR
uniform sampler2D uProbe; uniform sampler2D uCloudC; uniform vec2 uInvRes;
vec2 probeUV(vec3 d) { return vec2(atan(d.z, d.x) * 0.15915494 + 0.5, asin(clamp(d.y, -1.0, 1.0)) * 0.31830989 + 0.5); }
` + CLOUD_TAP + `
#endif
` + GLSL_SEA + GLSL_HIGH + `
varying vec3 vDir;
void main() {
  vec3 d = normalize(vDir), c; float s = seaDist(d), dist = 6.0e4;
  if (s < 3.9e5) { c = aerial(sea(d, s), d, s); dist = s; }
  else { c = cirrus(skyRad(d, 1.0), d) + sunDisc(d); }
#ifdef HDR
  vec4 k = cloudTap(gl_FragCoord.xy * uInvRes); c = c * k.a + k.rgb;
#endif
  gl_FragColor = outSolid(c, dist);
}`,
};
// reflections: the same sky and sea drawn as a map of directions, with a coarse look at the clouds
SH.probe = {
  hdr: true,
  vs: `attribute vec2 aPos; varying vec2 vUV; void main() { vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }`,
  def: '#define PROBE 1\n',
  fs: GLSL_ENV + GLSL_SEA + GLSL_HIGH + GLSL_VOL + `
varying vec2 vUV; uniform float uVolOn;
void main() {
  float a = (vUV.x - 0.5) * 6.2831853, e = (vUV.y - 0.5) * 3.14159265; vec3 d = vec3(cos(a) * cos(e), sin(e), sin(a) * cos(e)), c;
  float sd = seaDist(d); if (sd < 3.9e5) c = aerial(sea(d, sd), d, sd); else c = cirrus(skyRad(d, 1.0), d);
  if (uVolOn > 0.5) {
    float s = 0.0, T = 1.0, w = 0.0, sm = 0.0, ct = dot(d, uSunDir); vec3 L = vec3(0.0);
    for (int i = 0; i < 40; i++) {
      vec3 p = uCam + d * s; p.y += s * s * CURV; float dy = d.y + 2.0 * s * CURV;
      if (p.y > uVB.w) { if (dy >= -1e-4) break; s += (p.y - uVB.w) / -dy + 5.0; continue; }
      if (p.y < uVB.y) { if (dy <= 1e-4) break; s += (uVB.y - p.y) / dy + 5.0; continue; }
      if (s > 28000.0 || T < 0.05) break;
      vec4 V = volTap(p); float q = volDist(V.r);
      if (q < 0.0) { float st = 160.0, al = 1.0 - exp(-clamp(-q / 90.0, 0.0, 1.0) * SIG * st); L += T * al * cloudLight(V.rgb, 0.4, ct, (p.y - uVB.y) * uVB.z); sm += T * al * s; w += T * al; T *= 1.0 - al; s += st; }
      else s += max(max(V.a * 4080.0, q * 0.9), 150.0);
    }
    if (w > 0.0) { vec3 Ta, La; air(d, sm / w, Ta, La); c = c * T + L * Ta + La * (1.0 - T); }
  }
  gl_FragColor = vec4(c, 1.0);
}`,
};
R.drawSky = function () {
  const gl = this.gl, p = this.use(this.P.sky);
  gl.enable(gl.DEPTH_TEST); gl.depthMask(false); this.blend(null); gl.disable(gl.CULL_FACE);   // behind the cockpit nothing is computed
  this.full(p); gl.depthMask(true);
};
