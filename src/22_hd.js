// ===================== hi-detail aircraft models =====================
// Textured models converted from third-party GLB files (credits in each file's header and the README).
// They are optional: they stream in after the game starts, and until one has arrived (or if the files are
// missing, e.g. inside the Claude artifact) the procedural model is drawn instead.
const HD_IDS = ['f16', 'f22', 'f15', 'f14', 'f4', 'su27', 'su30', 'typhoon', 'rafale', 'm2000', 'idf', 'mig21', 'p51', 'spit', 'bf109', 'missiles'];
const HD_CREDIT = {
  f16: ['F-16V 毒蛇'],      // made for this game (tools/hd/f16)
  f22: ['F-22A 猛禽'],            // made for this game (tools/hd/f22)
  f15: ['F-15EX 鷹 II'],          // made for this game (tools/hd/f15)
  f14: ['F-14A 雄貓'],            // made for this game (tools/hd/f14)
  f4: ['F-4E 幽靈 II'],           // made for this game (tools/hd/f4)
  su30: ['Su-30 側衛'],            // made for this game (tools/hd/su30)
  typhoon: ['颱風戰鬥機'],          // made for this game (tools/hd/typhoon)
  rafale: ['陣風 F3-R'],          // made for this game (tools/hd/rafale)
  m2000: ['幻象 2000-5'],          // made for this game (tools/hd/m2000)
  idf: ['F-CK-1 經國號'],      // made for this game (tools/hd/idf)
  mig21: ['1972 MiG-21bis', 'OUTPISTON', 'CC BY-NC-SA 4.0'],
  p51: ['P-51 Mustang', 'ACshibu', 'CC BY-NC 4.0'],
  spit: ["Isn'treal Spitfire Mk.IX (CW) (War Thunder)", 'KojfDiscord', 'CC BY 4.0'],
  bf109: ['BF 109 F-2 Messerschmitt', 'GRIP420', 'CC BY 4.0'],
};
// what each type is painted with: metal, smoothness, depth of the relief, brightness of the paint. Parts with a name of their own in the file are of another material (HD_PART)
// (the relief is kept shallow: the player does not want to see the panels)
const HD_MAT = { def: [0.04, 0.4, 0.25, 1], idf: [0.04, 0.4, 0.3, 1], f14: [0.04, 0.4, 0.32, 1], f16: [0.04, 0.4, 0.3, 1], f15: [0.04, 0.4, 0.3, 1], f4: [0.04, 0.3, 0.32, 1], typhoon: [0.04, 0.4, 0.3, 1], rafale: [0.04, 0.4, 0.3, 1], m2000: [0.04, 0.4, 0.3, 1], f22: [0.3, 0.46, 0.26, 1], su27: [0.04, 0.4, 0.3, 1], su30: [0.04, 0.4, 0.3, 1], missiles: [0.05, 0.55, 0.6, 0.9], mig21: [0.72, 0.6, 0.25, 1], p51: [0.8, 0.62, 0.3, 1] };
const HD_PART = [[/plume|engine|exhaust/i, [0.85, 0.5, 1, 1]], [/gold/i, [0.95, 0.68, 0, 1]], [/screen/i, [0, 0.88, 0, 1]], [/dark|black/i, [0.02, 0.28, 0.5, 1]], [/pil(ot)?$/i, [0, 0.2, 0.5, 1]]];
// the exhaust nozzles (tools/hd/nozzles.py): bare metal outside, scorched and sooty inside
const HD_NOZ = { noz_out: [0.86, 0.56, 1, 1], noz_in: [0.3, 0.3, 1, 1] };
// corrections to the nozzle data stored in the files: flat two-dimensional nozzles (F-22)
const HD_FLAME = { f22: f => ({ p: f.p, r: f.r, kx: 1.7, ky: 0.72 }) };
// fingerprint and size of each file in models/, filled in by build.py
const HD_FILES = {};
const HD = {
  models: {}, state: {}, queue: [], busy: 0, base: 'models/', ready: false, ext32: null, aniso: null, maxAniso: 1, off: false,
  init() {
    const gl = R.gl;
    this.ext32 = R.gl2 || gl.getExtension('OES_element_index_uint');
    this.aniso = R.ext.aniso; this.maxAniso = R.maxAniso;
    try { if (new URLSearchParams(location.search).has('lowpoly')) this.off = true; } catch (e) { /* ignore */ }
    if (typeof window.__HD_BASE__ === 'string') this.base = window.__HD_BASE__;
    this.ready = true;
  },
  // at the '流暢' (smooth) setting only the types that are close enough to matter are loaded, with smaller textures
  lite() { return this.off; },
  get(id) { return this.lite() ? null : (this.models[id] || null); },
  // ask for a model; `first`: the player is looking at this type or flying it, so it goes before all others
  want(id, first) {
    if (this.lite() || !this.ready || HD_IDS.indexOf(id) < 0) return; if (first) this.top = id;
    const s = this.state[id]; if (first && (s === 'failed' || s === 'waiting')) { this.tries[id] = 0; this.state[id] = ''; }   // chosen again: another chance right away
    else if (s) { if (first && s === 'queued') { this.queue.splice(this.queue.indexOf(id), 1); this.queue.unshift(id); this.pump(); } return; }
    this.state[id] = 'queued';
    if (first) this.queue.unshift(id); else this.queue.push(id);
    this.pump();
  },
  wantAll(firstId) { if (firstId) this.want(firstId, true); this.want('missiles'); if (GFX.q > 1) for (const id of HD_IDS) this.want(id); },
  // two at a time in the background. The type in view does not wait for them, and while its file comes in nothing new is
  // started, so that it gets the whole line; should it not answer within 2.5 seconds, the others go on.
  room() { const t = this.top; return this.queue[0] === t ? 4 : this.state[t] !== 'loading' ? 2 : this.got[t] >= 1 || (!this.got[t] && performance.now() - this.topT > 2500) ? 3 : 1; },
  pump() {
    while (this.queue.length && this.busy < this.room()) {
      const id = this.queue.shift(); this.state[id] = 'loading'; this.got[id] = 0; this.busy++; if (id === this.top) { this.topT = performance.now(); setTimeout(() => this.pump(), 2600); }
      Promise.race([this.load(id), this.watch(id)]).then(() => { this.state[id] = 'ready'; }, e => this.trouble(id, e)).finally(() => { this.busy--; this.pump(); });
    }
  },
  // Should a file have arrived and yet not turn into a model (for twenty seconds and three hundred pictures nothing moves): once more,
  // the plain way, everything in one go
  watch(id) {
    return new Promise((ok, no) => { let t = 0, f = 0; const q = setInterval(() => {
      if (this.state[id] !== 'loading') { clearInterval(q); return; } const now = performance.now(); if (!t || (this.got[id] || 0) < 1) { t = now; f = R.frame; return; }
      if (now - Math.max(t, this.beat) > 20000 && R.frame - f > 300) { clearInterval(q); this.plain = true; while (this.gate.length) this.gate.shift()[1](); no(new Error('stuck')); } }, 1000); });
  },
  // a broken connection is tried again a few times; files that are not there (Claude artifact, file://) are given up at once
  trouble(id, e) {
    const m = String((e && e.message) || e), n = this.tries[id] = (this.tries[id] || 0) + 1; this.error = id + ': ' + m;
    if (n < 5 && /^http/.test(location.protocol) && (!window.claude || window.__HD_BASE__) && !/HTTP 4|model file|indices/.test(m)) {
      this.state[id] = 'waiting'; setTimeout(() => { if (this.state[id] === 'waiting') { this.state[id] = ''; this.want(id, id === this.top); } }, [0, 1, 3, 8, 20][n] * 1000); return;
    }
    this.state[id] = 'failed'; this.fails = (this.fails || 0) + 1; if (!this.off && this.fails > 1 && !Object.keys(this.models).length) this.fallback(); else this.stand(id);
    if (!this.warned) { this.warned = true; console.info('hi-detail models unavailable, using procedural ones', m); }
  },
  // the files cannot be read here (e.g. inside a Claude artifact): build the finer versions of the coded models instead
  fallback() {
    this.off = true; this.queue.length = 0; for (const k in AC_MODELS) delete AC_MODELS[k];
    for (const p of Game.planes.concat(UI.hangarPlane || [])) p.setAircraft(p.def);
  },
  // the same for a single type whose file is late or missing
  own: {},
  stand(id) { if (this.own[id] || !AC_BY_ID[id]) return; this.own[id] = true; delete AC_MODELS[id]; for (const p of Game.planes.concat(UI.hangarPlane || [])) if (p.def.id === id) p.setAircraft(p.def); },
  // Model files stay in a store of their own in the browser, under a name with the fingerprint of their content. (The web
  // server marks every file as new with each release of the game: without this, all 13 MB would come over the line again.)
  async file(id) {
    const F = HD_FILES[id], url = this.base + id + '.bin' + (F ? '?v=' + F[0] : ''); let C = null; this.got[id] = 0;
    try { C = F && window.caches ? await caches.open('skydogfight-models') : null; const r = C && await C.match(url), b = r && await r.arrayBuffer(); if (b && b.byteLength === F[1]) { this.got[id] = 1; this.pump(); return b; } } catch (e) { C = null; }   // not allowed here (embedded pages)
    const stop = new AbortController(); let t = 0, buf; const alive = () => { clearTimeout(t); t = setTimeout(() => stop.abort(), 12000); }; alive();   // nothing for twelve seconds: start over
    try {
      const res = await fetch(url, { signal: stop.signal, priority: id === this.top ? 'high' : 'low' }); if (!res.ok) throw new Error('HTTP ' + res.status);
      if (res.body && res.body.getReader) {
        const rd = res.body.getReader(), P = []; let k = 0; for (;;) { const q = await rd.read(); if (q.done) break; alive(); P.push(q.value); k += q.value.length; if (F) this.got[id] = Math.min(1, k / F[1]); }
        const u = new Uint8Array(k); k = 0; for (const q of P) { u.set(q, k); k += q.length; } buf = u.buffer;
      } else buf = await res.arrayBuffer();
    } finally { clearTimeout(t); }
    this.got[id] = 1; this.pump(); if (C && buf.byteLength === F[1]) C.put(url, new Response(buf)).then(() => C.keys()).then(K => Promise.all(K.filter(q => q.url.includes('/' + id + '.bin') && !q.url.endsWith(F[0])).map(q => C.delete(q)))).catch(() => {});   // and the older version of the file goes
    return buf;
  },
  top: '', topT: 0, got: {}, tries: {}, error: '', plain: false,
  // Everything a model hands over to the graphics card goes through here, one piece per picture: a model that arrives in the
  // middle of a fight must not make the game stutter. pulse() is called once per picture; the type in view goes first, and in
  // the menu, where a short pause does no harm, there is more at a time. A slow graphics card gets the next piece only when it is done with
  // the one before the last: they would pile up and come out as one long pause.
  gate: [], beat: 0, marks: [],
  turn(id) { return this.plain ? Promise.resolve() : new Promise(r => this.gate.push([id, r])); },
  share(id) { return Game.active ? 6e5 : id === this.top ? 4.2e6 : 1e6; },   // pixels per piece
  pulse() {
    const gl = R.gl, Q = this.marks; while (Q.length && gl.clientWaitSync(Q[0], 0, 0) !== gl.TIMEOUT_EXPIRED) gl.deleteSync(Q.shift()); if (Q.length > (Game.active ? 1 : 3) || !this.gate.length) return; this.beat = performance.now();
    for (let n = Game.active ? 1 : 3; n > 0 && this.gate.length; n--) this.gate.splice(Math.max(0, this.gate.findIndex(g => g[0] === this.top)), 1)[0][1]();
    if (R.gl2) queueMicrotask(() => { Q.push(gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)); gl.flush(); });   // (after the pieces themselves, which wait for the same moment)
  },
  // big pictures are cut into strips of about a million pixels
  async strips(im) {
    if (!R.gl2 || this.plain || im.width * im.height <= 1.5e6 || typeof createImageBitmap !== 'function') return [im]; const n = Math.ceil(im.width * im.height / 1.1e6), h = Math.ceil(im.height / n), out = [];
    try { for (let y = 0; y < im.height; y += h) out.push(await createImageBitmap(im, 0, y, im.width, Math.min(h, im.height - y))); } catch (e) { return [im]; } if (im.close) im.close(); return out;
  },
  // '流暢': textures above 1024 px are halved to save memory
  shrink(im) { if (GFX.q > 1 || im.width <= 1024) return im; const c = document.createElement('canvas'); c.width = im.width >> 1; c.height = im.height >> 1; const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, c.width, c.height); if (im.close) im.close(); return c; },
  async load(id) {
    if (location.protocol === 'file:') throw new Error('file://');
    const buf = await this.file(id);
    const dv = new DataView(buf);
    if (dv.getUint32(0, true) !== 0x314d4453) throw new Error('bad model file'); // 'SDM1'
    const hl = dv.getUint32(4, true);
    const H = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hl)));
    const base = 8 + hl;
    if (H.idx32 && !this.ext32) throw new Error('32-bit indices unsupported');
    // textures first (decoding is async), then the GPU buffers in one go
    const imgs = await Promise.all(H.tex.map(t => decodeImage(new Blob([new Uint8Array(buf, base + t.off, t.len)], { type: t.mime || 'image/webp' })).then(im => (t.nearest ? [im] : this.strips(this.shrink(im))))));
    const V = new Int16Array(buf, base, H.nv * 8); let top = 0; for (let i = 0; i < V.length; i += 8) if (V[i + 2] > 0 && V[i + 1] > V[top + 1]) top = i;   // highest point of the rear half: the tip of a fin, place of the strobe light
    const gl = R.gl; await this.turn(id);
    const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(buf, base, H.vbytes), gl.STATIC_DRAW);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, H.idx32 ? new Uint32Array(buf, base + H.ioff, H.ni) : new Uint16Array(buf, base + H.ioff, H.ni), gl.STATIC_DRAW);
    const tex = [], maps = [], sizes = []; let free = this.share(id);   // pixels that may still go with this picture
    for (let i = 0; i < imgs.length; i++) {
      const P = imgs[i], t = gl.createTexture(), nearest = !!H.tex[i].nearest, W2 = P[0].width, H2 = P.reduce((s, p) => s + p.height, 0); let y = 0;
      for (const im of P) {
        if (free <= 0) { await this.turn(id); free = this.share(id); } free -= im.width * im.height; const h = im.height; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
        if (P.length === 1) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
        else { if (!y) gl.texStorage2D(gl.TEXTURE_2D, Math.floor(Math.log2(Math.max(W2, H2))) + 1, gl.RGBA8, W2, H2); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, gl.RGBA, gl.UNSIGNED_BYTE, im); }
        y += h; if (im.close) im.close();
      }
      if (nearest) { // colour palette: every cell must keep its exact colour at any distance
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      } else {
        gl.generateMipmap(gl.TEXTURE_2D);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
        if (this.aniso) gl.texParameterf(gl.TEXTURE_2D, this.aniso.TEXTURE_MAX_ANISOTROPY_EXT, this.maxAniso);
      }
      tex.push(t); maps.push(nearest ? Mat.flat : null); sizes.push([W2, H2]);   // the pictures themselves are gone by now
    }
    for (let i = 0; i < tex.length; i++) if (!maps[i]) {
      await this.turn(id); if (this.plain || (!Game.active && id === this.top)) { maps[i] = Mat.of(tex[i], sizes[i][0], sizes[i][1]); continue; }
      const g = Mat.steps(tex[i], sizes[i][0], sizes[i][1], false, Game.active ? 256 : 1024); let s = g.next(); while (!s.done) { await this.turn(id); s = g.next(); } maps[i] = s.value;
    }
    if (Game.active) await this.turn(id);
    const M = H.meta;
    // metalness, smoothness, relief taken from the texture (m), brightness of the paint
    const mats = HD_MAT[id] || HD_MAT.def;
    const m = {
      id, vb, ib, tex, maps, idx32: !!H.idx32, credit: H.credit, tris: H.ni / 3, nv: H.nv,
      pc: new Float32Array(H.pc), ph: new Float32Array(H.ph), uvo: new Float32Array(H.uvmin), uvs: new Float32Array(H.uvrange),
      groups: H.groups.map(g => ({ inner: g.name === 'noz_in', start: g.start, count: g.count, tex: g.tex, color: new Float32Array(g.color), mode: g.mode, double: !!g.double, cutoff: g.cutoff,
        mat: new Float32Array(g.mode === 2 ? [0, 0.95, 0, 1] : HD_NOZ[g.name] || ((g.tex < 0 || H.tex[g.tex].w < 512) && HD_PART.find(q => q[0].test(g.name || '')) || [0, mats])[1]), name: g.name })),
      radius: M.radius || 3, accY: M.accY !== undefined ? M.accY : 99, top: M.lamps ? M.lamps[1] : [0, 1, 2].map(k => H.pc[k] + H.ph[k] * V[top + k] / 32767),
    };
    if (id === 'missiles') { m.missiles = M.missiles; this.msl = m; this.models[id] = m; return; }
    const st = buildStores(M.stores || []);
    Object.assign(m, {
      stores: st.data ? R.mesh(st.data, 'plane') : null, storeList: st.list,
      // hinged parts: [null, { kind: stab|canard|elevon|ail|rud|swing|prop|door|slide, side, pivot, axis, rest? }, ...] (index = bone byte)
      bones: (M.bones || [null]).slice(0, BONES),
      propBone: (M.bones || []).findIndex(b => b && b.kind === 'prop'),
      noz: M.noz ? nozzleData(M.noz) : null,
      vm: {
        flames: (M.flames || []).map(HD_FLAME[id] || (f => ({ p: f.p, r: f.r }))),
        props: (M.props || []).map(p => ({ z: p.z, y: p.y, r: p.r })),
        // wingtips (vortex trails) follow the swing-wing bone they belong to
        tips: M.tips.map(t => ({ p: [t[0], t[1], t[2]], bone: t[3] || 0 })),
        lamps: M.lamps && [1, -1].map(s => ({ p: [s * M.lamps[0][0], M.lamps[0][1], M.lamps[0][2]], bone: 0 })),   // position lights that are not at the end of the wingtips
        pylR: M.internal ? M.internal.rad : st.pylR,
        pylI: M.internal ? M.internal.ir : st.pylI,   // one place for every missile the type carries (test/stores.py)
      },
    });
    m.bones.forEach(b => { if (b && b.kind === 'slide') (m.slides = m.slides || [])[b.bay] = b.move; });   // launchers that move out of their weapon bay
    const nb = new Float32Array(IDENT_BONES); m.bones.forEach((b, k) => { if (b && b.kind === 'hide') { const o = k * 16; nb.fill(0, o, o + 16); nb[o + 12] = b.pivot[0]; nb[o + 13] = b.pivot[1]; nb[o + 14] = b.pivot[2]; nb[o + 15] = 1; } });
    let open = null; if (m.bones.some(b => b && b.kind === 'door')) { open = new Float32Array(nb); Plane.prototype.poseBays.call({ bay: [1, 1, 1, 1] }, open, m.bones); }
    if (m.bones.some(b => b && b.kind === 'brake')) Plane.prototype.poseBones.call({ cs: ZERO3, brake: 1, def: {} }, open = new Float32Array(nb), m.bones);
    AO.model(m, nb, open);
    this.models[id] = m; Shape.file(id, H, buf, base);
  },
  // hi-detail missile for a game missile id: { m, g0, g1, sc, tint, len, r } or null (not loaded / light mode)
  missile(id) {
    const m = this.lite() ? null : this.msl;
    if (!m) return null;
    let c = this.mslCache[id];
    if (c === undefined) {
      const spec = MSL_HD[id], e = spec && m.missiles[spec[0]];
      c = e ? { m, g0: e.g[0], g1: e.g[1], sc: spec[1] ? spec[1] / e.len : 1, tint: spec[2] ? new Float32Array([spec[2][0], spec[2][1], spec[2][2], 1]) : null, len: 0, r: 0 } : null;
      if (c) { c.len = e.len * c.sc; c.r = e.r * c.sc; }
      this.mslCache[id] = c;
    }
    return c;
  },
  mslCache: {},
};

const MSL_CREDIT = {
  aim120c: ['AIM-120C AMRAAM', 'Jeyhun1985'], aim9l: ['Missiles', 'Civorsky'], aim54c: ['Missiles', 'Civorsky'], s530d: ['Missiles', 'Civorsky'],
  aim120d: ['Missiles', 'Civorsky'], r27r: ['Russian weapon pack', 'Rhine_Lab_Muelsyse'], r73: ['Russian weapon pack', 'Rhine_Lab_Muelsyse'],
  p2_aim7: ['Missile & Bomb Collection - Fighter Jets - Free', 'bohmerang', 'CC BY-NC-SA 4.0'], p2_aim9: ['Missile & Bomb Collection - Fighter Jets - Free', 'bohmerang', 'CC BY-NC-SA 4.0'],
  p2_r77: ['Missile & Bomb Collection - Fighter Jets - Free', 'bohmerang', 'CC BY-NC-SA 4.0'],
};
// which hi-detail missile model stands in for each game missile: [model, length (m) if rescaled, colour tint]
const MSL_HD = {
  aim120: ['aim120c'], aim9m: ['aim9l', 0, [0.8, 0.82, 0.84]], aim54: ['aim54c'], meteor: ['meteor'], irist: ['irist'],
  r27r: ['r27r'], r73: ['r73'], s530d: ['s530d'], magic: ['aim9l', 2.75], r3r: ['aim9l', 3.1, [0.74, 0.76, 0.77]], r60: ['r73', 2.09],
  micair: ['mica'], r77: ['p2_r77'], aim7: ['p2_aim7'], aim9m15: ['p2_aim9'],
};

// measures of the exhaust nozzles for the shaders (GLSL_NOZ) and the flames. exit: radius inside at the end, wide open and closed; holder: z of the flame holder; dz: how far the end moves aft when it closes; turn: the points round which the nozzles swivel
function nozzleData(q) {
  const A = q.axes, L = A[0], R1 = A[A.length - 1];
  return { u: new Float32Array([L[0], R1[0], R1[1], q.z[0], q.lean[0], q.lean[1], q.n, q.z[1], q.z[2], q.z[3], q.turn || 0, 0, q.tip[0], q.tip[1], q.throat[0], q.throat[1]]), exit: q.exit, holder: q.holder, dz: q.tip[1], flat: q.flat,
    turn: q.turn ? A.map(a => new V3(a[0] + Math.sign(a[0]) * q.lean[0] * (q.turn - q.z[0]), a[1] + q.lean[1] * (q.turn - q.z[0]), q.turn)) : null };
}

function decodeImage(blob) {
  if (typeof createImageBitmap === 'function') return createImageBitmap(blob);
  return new Promise((res, rej) => { const url = URL.createObjectURL(blob); const im = new Image(); im.onload = () => { URL.revokeObjectURL(url); res(im); }; im.onerror = rej; im.src = url; });
}
