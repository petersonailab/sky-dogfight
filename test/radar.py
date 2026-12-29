"""Radar pictures and target markers, without 3-D pictures: every type has a shape of its own, the one in the middle is the aircraft that
is flown, nobody lies on top of anybody, nobody is shown who has not been found, no pilot's name stands beside an aircraft.  python3 test/radar.py"""
import asyncio, json
from playwright.async_api import async_playwright
JS = r'''() => { const d = window.__df, G = d.Game, S = d.Shape, M = d.MFD, H = d.HUD, W = d.W, V3 = d.V3, out = [], ok = (n, v, x) => out.push([v ? 'ok' : 'FAILED', n, x]); d.Main.frame = () => {}; d.AU.boom = () => {};
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646; const now = performance.now();
  // --- the shapes: all there, no two alike, wider or narrower as the type is
  for (const a of d.AC_DEFS) S.of(a); let n = 0; while (S.jobs.length && n++ < 5000) S.step(30); const mask = {}, N = 48;
  for (const a of d.AC_DEFS) { const e = S.cache[a.id]; if (!e) continue; const c = document.createElement('canvas'); c.width = c.height = N; const x = c.getContext('2d', { willReadFrequently: true }); S.draw(x, e.L[0], N / 2, N / 2, N, 0, { body: '#fff' }); const p = x.getImageData(0, 0, N, N).data; mask[a.id] = Array.from({ length: N * N }, (_, i) => p[i * 4 + 3] > 127); }
  const ids = Object.keys(mask); ok('a shape for every type', ids.length === d.AC_DEFS.length && ids.every(i => { const k = mask[i].filter(Boolean).length / N / N; return k > 0.12 && k < 0.6; }), ids.length + ' types, F-14 with ' + S.cache.f14.L.length + ' positions of the wings');
  let near = [0, '']; for (const a of ids) for (const b of ids) if (a < b && !(a === 'su27' && b === 'su30')) { let i = 0, u = 0; mask[a].forEach((v, k) => { if (v && mask[b][k]) i++; if (v || mask[b][k]) u++; }); if (i / u > near[0]) near = [i / u, a + ' and ' + b]; } ok('no two alike', near[0] < 0.9, 'most alike: ' + near[1] + ' ' + (near[0] * 100).toFixed(0) + ' %');
  { let l = 0, r = 0; for (let y = N * 0.25 | 0; y < N * 0.5; y++) for (let x = 0; x < N; x++) if (mask.su30[y * N + x] && !mask.su27[y * N + x]) x < N / 2 ? l++ : r++; ok('the Su-30 is a Su-27 with canards', l > 3 && r > 3, l + ' and ' + r + ' cells more ahead of the wing'); }   // from above the two really differ by little else
  { let bad = 0; for (const i of ids) for (let y = 0; y < N; y++) for (let x = 0; x < N / 2; x++) if (mask[i][y * N + x] !== mask[i][y * N + N - 1 - x]) bad++; ok('left and right alike', bad / ids.length < N * N * 0.02, (bad / ids.length).toFixed(0) + ' of ' + N * N + ' cells differ'); }
  // --- a fight: who is where
  G.start('practice', { mode: 'tdm', era: 'jet', bots: 9, lim: 999, diff: 1 }); const me = G.me; me.team = 1; me.alive = true; me.pos.set(500, 2600, -700); me.q.axisAngle(0, 1, 0, 0.4); const calls = [], dr = S.stamp; S.stamp = function (c, s, x, y, size, a, o) { calls.push([s, x, y, size]); return dr.call(S, c, s, x, y, size, a, o); };
  const put = (b, x, y, z, team, id) => { if (id) b.setAircraft(d.AC_BY_ID[id]); b.team = team; b.alive = true; b.invUntil = 0; b.lock.t = null; const f = me.fwd(new V3()), r = me.right(new V3()); b.pos.copy(me.pos).addS(f, z).addS(r, x); b.pos.y += y; b.vel.copy(f).scale(-240); };
  const page = (name, now2) => { calls.length = 0; M.pages = {}; M.shifts = {}; M.palette(false); return M.draw(name, 384, now2 || now, 0); };
  let wrong = [], least = 1e9, moved = 0, hidden = 0; const J = d.AC_DEFS.filter(a => a.era === me.def.era);
  for (const a of J) { me.setAircraft(a); G.bots.forEach((b, i) => put(b, i * 700 - 2800, 300, 5000, 2, J[(i + 1) % J.length].id)); for (const [q, x, y] of [['hsd', 128, 139], ['rwr', 128, 128], ['sms', 128, null]]) { page(q); const s = S.of(me); if (!calls.some(k => k[0] === s && Math.abs(k[1] - x) < 0.6 && (y === null || Math.abs(k[2] - y) < 0.6))) wrong.push(a.id + ' ' + q); } }
  ok('the aircraft in the middle is the one that is flown', !wrong.length, wrong.length ? wrong.join(', ') : J.length + ' jets on three pages');
  for (let k = 0; k < 60; k++) { const mx = (rnd() - 0.5) * 9000, mz = (rnd() - 0.3) * 11000, tight = rnd() * 3500; G.bots.forEach((b, i) => put(b, mx + (rnd() - 0.5) * tight, (rnd() - 0.5) * 900, mz + (rnd() - 0.5) * tight, i % 3 ? 2 : 1)); page('hsd');
    const should = G.bots.filter(b => Math.hypot(b.pos.x - me.pos.x, b.pos.z - me.pos.z) <= 12000 && (b.team === 1 || W.detects(me, b))), C = calls.filter(q => q[3] < 30); hidden += G.bots.length - should.length; if (C.length !== should.length) wrong.push(k + ': ' + C.length + ' instead of ' + should.length);
    for (let i = 0; i < C.length; i++) { least = Math.min(least, Math.hypot(C[i][1] - 128, C[i][2] - 139) - 5); for (let j = 0; j < i; j++) least = Math.min(least, Math.hypot(C[i][1] - C[j][1], C[i][2] - C[j][2])); } }
  ok('radar: everybody who has been found and nobody else', !wrong.length && hidden > 20, wrong.slice(0, 4).join('; ') || hidden + ' times somebody was left out who had not been found');
  ok('radar: nobody on top of anybody', least > 10, 'at least ' + least.toFixed(1) + ' apart (a symbol is 21 long)');
  { const L = [0, 1, 2].map(i => ({ x: 60, y: 60, t: {} })), F = { x: 129, y: 139, t: {} }; M.apart('x', L, 16, 20, 128, 139, 20); M.apart('x', [F], 16, 20, 128, 139, 20); ok('three in one place, one beside us', Math.min(Math.hypot(L[0].x - L[1].x, L[0].y - L[1].y), Math.hypot(L[0].x - L[2].x, L[0].y - L[2].y), Math.hypot(L[1].x - L[2].x, L[1].y - L[2].y)) > 15 && L.every(q => Math.hypot(q.x - 60, q.y - 60) < 14) && Math.abs(Math.hypot(F.x - 128, F.y - 139) - 20) < 0.01, L.map(q => q.x.toFixed(0) + '/' + q.y.toFixed(0)).join(' ')); }
  // --- the markers in the picture: type and distance, never a name
  const text = [], pen = [], c = H.c, ft = c.fillText, pt = H.pen.t; c.fillText = function (s, ...a) { text.push(String(s)); return ft.call(c, s, ...a); }; H.pen.t = function (s, ...a) { pen.push(String(s)); return pt.call(H.pen, s, ...a); };
  const picture = () => { text.length = pen.length = 0; for (let i = 0; i < 3; i++) { d.CAM.update(0.1, now); d.R.setCamera(); H.draw(now + i * 17, 0.017); } }; const names = () => G.planes.map(p => p.name).filter(s => s && s.length > 1), has = s => text.some(q => q.includes(s));
  me.setAircraft(d.AC_BY_ID.idf); me.q.axisAngle(0, 1, 0, 0); d.CAM.mode = 0; const T = ['f16', 'su27', 'rafale', 'mig21', 'f22']; G.bots.forEach((b, i) => (i < 5 ? put(b, (i - 2) * 900, (i - 2) * 220, 4200 + i * 500, i === 4 ? 1 : 2, T[i]) : put(b, (i - 6) * 300, 500, -9000, 2))); me.lock.t = null; picture(); const seen = text.join(' ');
  ok('markers: type and distance of everybody in view', T.every(i => has(d.AC_TAG[i][0])) && (seen.match(/\d(\.\d)? km/g) || []).length >= 5, [...new Set(text)].join(' | ').slice(0, 150)); ok('markers: no names', names().length > 5 && !names().some(s => seen.includes(s) || pen.join(' ').includes(s)), names().length + ' pilots, for example ' + names()[1]);
  me.wsel = 'rad'; me.lock.t = G.bots[1]; me.lock.p = 1; me.lock.locked = true; me.lock.w = me.curW().m; picture(); const km = (G.bots[1].pos.dist(me.pos) / 1000).toFixed(1) + ' KM'; ok('locked target: distance and closing speed', pen.includes(km) && pen.some(s => /^-?\d+ M\/S$/.test(s)) && !names().some(s => text.join(' ').includes(s)), km + ', ' + pen.find(s => / M\/S$/.test(s)));
  // --- nobody in view: only where the nearest one is
  me.lock.t = null; me.lock.locked = false; G.bots.forEach((b, i) => put(b, 400 + i * 200, 0, 14800 + i * 900, 2)); W.vecOf = null; picture(); const alone = text.filter(s => / km$/.test(s)); ok('nobody found yet: only where the nearest one is', W.vec === G.bots[0] && alone.length > 0 && alone.every(s => s === '15 km') && !T.some(i => has(d.AC_TAG[i][0])), [...new Set(text)].join(' | ').slice(0, 120));
  put(G.bots[0], 0, 0, -4000, 2); W.vecOf = null; picture(); ok('one within 5 km and still unseen stays a surprise', W.vec !== G.bots[0] && !text.some(s => /^4(\.0)? km$/.test(s)), W.vec ? 'the hint names another one' : 'no hint');
  c.fillText = ft; H.pen.t = pt; S.stamp = dr; return out; }'''


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = await (await b.new_context(viewport={'width': 1280, 'height': 720})).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300])); await pg.goto('http://127.0.0.1:8765/test/game.html?lowpoly'); await pg.wait_for_function('window.__df && __df.Game', timeout=30000); await pg.wait_for_timeout(700)
        r = await pg.evaluate(JS); [print(*x) for x in r]; print(json.dumps({'failed': sum(x[0] != 'ok' for x in r), 'errors': errs[:5]})); await b.close()
        if errs or any(x[0] != 'ok' for x in r): raise SystemExit(1)

asyncio.run(main())
