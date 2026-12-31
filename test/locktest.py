"""How a lock begins, holds, moves on and ends, without 3-D pictures (about 20 s).  python3 test/locktest.py
Lock times, distances and cones are those of the missile table; what is new since 2026-12-31: a target that slips out of the cone for a blink costs nothing,
a complete lock holds as far as the seeker can turn, the key for the next target, the change of the missile keeps the target, and the symbol never jumps."""
import asyncio
from playwright.async_api import async_playwright
JS = r"""async () => { const d = window.__df, G = d.Game, W = d.W, V = d.V3, I = d.Input, H = d.HUD, D = Math.PI / 180, out = [], ok = (n, v, x) => out.push([v ? 'ok' : 'FAILED', n, x === undefined ? '' : typeof x === 'string' ? x : JSON.stringify(x)]); d.Main.frame = () => {};
  G.start('practice', { mode: 'ffa', lim: 99, era: 'jet', bots: 3, diff: 1 }); const me = G.me, [a, b, c] = G.bots, L = me.lock; G.brains.clear(); G.damageLocal = () => {}; let now = performance.now() + 9000; for (const p of [me, a, b, c]) { p.physics = () => {}; p.visual = () => {}; }
  // the enemies stand at given angles off the nose (degrees) and distances (m), as seen from an aircraft that flies straight on
  const at = (p, az, el, R) => { p.alive = true; p.wreck = null; p.team = 0; p.invUntil = 0; p.pos.set(Math.sin(az * D) * Math.cos(el * D) * R, 4000 + Math.sin(el * D) * R, -Math.cos(az * D) * Math.cos(el * D) * R); p.vel.set(0, 0, -230); }, away = p => at(p, 175, 0, 9500);
  const run = (s, fps = 60, each) => { for (let i = 0, n = Math.round(s * fps); i < n; i++) { now += 1000 / fps; W.updateLock(me, 1 / fps, now); if (each) each(i / fps); } };
  const set = (ac, sel) => { W.clear(); me.setAircraft(d.AC_BY_ID[ac]); me.alive = true; me.pos.set(0, 4000, 0); me.q.ident(); me.vel.set(0, 0, -230); me.speed = 230; me.team = 0; me.invUntil = 0; me.mslCd = 0; me.hms = me.gaze = null; me.mI = me.def.wI ? me.def.wI.n : 0; me.mR = me.def.wR ? me.def.wR.n : 0; me.wsel = sel; W.unlock(L); L.w = null; L.again = 0; L.had.length = 0; for (const p of [a, b, c]) away(p); };
  // --- the table: time, distance and cone of every missile, at three frame rates
  const jets = d.AC_DEFS.filter(x => x.era === 'jet'), all = jets.flatMap(x => [[x.id, 'rad', x.wR], [x.id, 'ir', x.wI]]).filter(q => q[2]), bad = [], held = []; let n = 0;
  for (const [ac, sel, w] of all) { const M = w.m, R = Math.min(4300, M.range * 0.9), t = fps => { set(ac, sel); at(a, 1, 0, R); let k = 0; while (!L.locked && k < 9 * fps) { run(1 / fps, fps); k++; } return k / fps; }; n++;
    for (const f of [20, 60, 144]) if (Math.abs(t(f) - d.lockTime(M, R)) > 1.6 / f) bad.push(`${ac} ${M.short}: ${t(f).toFixed(2)} s at ${f} fps instead of ${d.lockTime(M, R).toFixed(2)}`);
    const begins = (az, r) => { set(ac, sel); at(a, az, 0, r); run(0.1); return !!L.t; }; if (!begins(0, M.range * 0.99) || begins(0, M.range * 1.01) || !begins(M.fov0 * 0.97, R) || begins(M.fov0 * 1.05, R)) bad.push(`${ac} ${M.short}: distance or start ring`);
    // a complete lock holds while the seeker can still turn to the target, and 2 s longer
    const far = Math.max(M.gim, M.fov1); set(ac, sel); at(a, 0, 0, R); run(d.lockTime(M, R) + 0.1); const on = L.locked; at(a, far - 1, 0, R); run(5); const holds = L.locked && L.out === 0; at(a, far + 8, 0, R); run(1.8); const mem = L.locked; run(0.4); if (!on || !holds || !mem || L.t) held.push(`${ac} ${M.short} ${[on, holds, mem, !L.t]}`); }
  ok('lock time, distance and start ring as in the table, at 20, 60 and 144 pictures a second', !bad.length, bad.length ? bad.slice(0, 6) : n + ' missiles on ' + jets.length + ' jets'); ok('a complete lock holds as far as the seeker turns, and 2 s without its target', !held.length, held.slice(0, 6));
  // --- a target that slips away
  set('f16', 'ir'); at(a, 0, 0, 2500); run(0.8); const p0 = L.p; at(a, 25, 0, 2500); let step = 0, last = L.p; const watch = () => { step = Math.max(step, Math.abs(L.p - last)); last = L.p; }; run(0.35, 60, watch); const p1 = L.p; at(a, 3, 0, 2500); run(0.6, 60, watch); ok('out of the cone for 0.35 s: the lock goes on where it was', p0 > 0.5 && p1 === p0 && L.locked, [p0.toFixed(2), p1.toFixed(2)]);
  set('f16', 'ir'); at(a, 0, 0, 2500); run(0.8); last = L.p; step = 0; at(a, 25, 0, 2500); let t = 0; while (L.t && t < 5) { run(1 / 60, 60, watch); t += 1 / 60; } ok('... for good: it fades and is given up', step < 0.03 && t > 0.7 && t < 1.6, `${t.toFixed(2)} s, ${(step * 100).toFixed(1)} % a picture at most`);
  set('f16', 'ir'); at(a, 0, 0, 2500); run(1.5); at(a, 0, 0, 90); run(1.5); const close = L.locked; at(a, 0, 0, 800); run(0.1); ok('flying past closer than 150 m does not break a complete lock', close && L.locked && L.out === 0);
  set('f16', 'ir'); at(a, 0, 0, 2500); run(1.5); a.alive = false; run(1 / 60); ok('shot down: gone at once', !L.t && !L.locked);
  // --- who is taken when there are several
  set('f16', 'ir'); at(a, 0, 0, 2500); at(b, 30, 0, 2500); run(1.5); at(a, 35, 0, 2500); at(b, 1, 0, 2500); run(0.3); const passing = L.t === a && L.locked; run(0.4); ok('another one ahead takes over after half a second, not when just passing', passing && L.t === b && !L.locked);
  set('f16', 'ir'); at(a, 0, 0, 2500); run(1.5); at(a, 11, 0, 2500); at(b, 0, 0, 2000); run(3); ok('a complete lock is not lost to somebody who flies in front', L.t === a && L.locked);
  // --- the key: T, U or the wheel pressed down; real events
  const press = code => window.dispatchEvent(new KeyboardEvent('keydown', { code, bubbles: true })), lift = code => window.dispatchEvent(new KeyboardEvent('keyup', { code, bubbles: true })), tick = (s, each) => { for (let i = 0; i < s * 60; i++) { now += 1000 / 60; I.apply(me, 1 / 60, now); G.stepLocal(me, 1 / 60, now); if (each) each(i / 60); } }, T = code => { if (code === 'mouse') document.getElementById('gl').dispatchEvent(new MouseEvent('mousedown', { button: 1, bubbles: true, cancelable: true })); else { press(code); lift(code); } tick(1 / 60); return L.t; };
  I.locked = true; I.scheme = I.dev = 'mouse'; d.UI.paused = false; const four = () => { set('f16', 'ir'); at(a, 2, 0, 3000); at(b, 20, 0, 3000); at(c, -35, 5, 3000); I.syncAim(); me.ctrl.msl = me.ctrl.swap = me.ctrl.next = false; };
  four(); run(1.5); const order = [L.t, T('KeyT'), T('KeyU'), T('mouse')]; ok('T, U and the wheel button: from one enemy to the next, and round again', order[0] === a && order[1] === b && order[2] === c && order[3] === a, order.map(p => p && p.name)); ok('... the wheel button does not change the missile', me.wsel === 'ir');
  four(); run(1.5); T('KeyT'); tick(2); ok('chosen with the key: locked 20 degrees off the nose, and kept although another one is right ahead', L.t === b && L.locked);
  four(); at(b, 60, 0, 3000); at(c, 20, 0, 6000); away(a); H.nobody = 0; const none = T('KeyT'); ok('nobody within reach of the seeker: nothing happens but a note', !none && H.nobody > 0); at(b, 20, 0, 3000); b.team = me.team = 1; ok('... friends are never taken', !T('KeyT')); me.team = 0;
  four(); me.mI = 0; me.mR = 0; ok('... and nothing without a missile', !T('KeyT') && !L.locked);
  // --- the other missile
  set('f16', 'rad'); at(a, 0, 0, 4000); run(1.7); const r1 = L.locked; me.wsel = 'ir'; run(1 / 60); const r2 = L.t === a && !L.locked; run(1.4); const r3 = L.locked; me.wsel = 'rad'; run(1 / 60); ok('changing the missile keeps the target; back again it is still locked', r1 && r2 && r3 && L.t === a && L.locked);
  set('f16', 'rad'); at(a, 5, 0, 8000); run(1.7); me.wsel = 'ir'; run(5); const wait = L.t === a && L.p === 0; at(a, 20, 0, 4500); run(1.5); ok('too far for the short one: it waits, and locks by itself as soon as it can', wait && L.t === a && L.locked);
  set('mig21', 'rad'); at(a, 0, 0, 3000); run(1.4); me.mR = 1; me.mslCd = 0; const m = W.fire(me, now); run(1 / 60); const same = L.t === a, kind = me.wsel; run(1.4); ok('after the last missile of its kind the other one goes for the same target', m && m.target === a && kind === 'ir' && same && L.locked);
  // --- looking around
  const dir = p => new V().subV(p.pos, me.pos).norm(), eyes = (p, s) => { for (let i = 0; i < s * 60; i++) { me.hms = dir(p); run(1 / 60); } }; set('f16', 'ir'); at(a, 40, 0, 2000); eyes(a, 1.5); const seen = L.locked; me.hms = null; run(5); ok('found with the eyes: kept after looking ahead again', seen && L.locked && L.t === a);
  set('f16', 'ir'); at(a, 40, 0, 2000); at(b, 20, 0, 2000); I.keys.KeyR = true; d.CAM.vd.copy(me.fwd(new V())); L.t = a; let other = false; for (let i = 0; i < 90; i++) { I.updateLook(me, 1 / 60); run(1 / 60); other = other || (L.t && L.t !== a); } I.keys.KeyR = false; I.updateLook(me, 1 / 60); ok('the head turns to one enemy past another one: only the first is taken', !other && L.t === a);
  // --- AI pilots: as before, a target that leaves the cone is lost at once
  { const q = b.lock; b.setAircraft(d.AC_BY_ID.f16); b.wsel = 'ir'; b.mI = 2; b.pos.set(0, 4000, 0); b.q.ident(); b.alive = true; me.pos.set(0, 4000, -2500); W.unlock(q); q.w = null; for (let i = 0; i < 84; i++) W.updateLock(b, 1 / 60, now); const on = q.locked && q.t === me; me.pos.set(1200, 4000, -2100); W.updateLock(b, 1 / 60, now); ok('AI pilots lose the lock with the target, as before', on && !q.t && q.p === 0); }
  // --- the symbol: always somewhere sensible, at every frame rate the same way, never a jump
  d.CAM.mode = 0; const P = {}, K = H.sk, film = (fps, sel, secs, scene) => { set('f16', sel); K.a = 0; K.key = ''; d.CAM.reset(); const dt = 1 / fps, rec = []; let T0 = null; for (let i = 0; i < secs * fps; i++) { const s = i * dt; scene(s, i, dt); now += dt * 1000; W.updateLock(me, dt, now); d.R.time = now / 1000; d.CAM.update(dt, now); d.R.setCamera(); H.draw(now, dt); const on = L.t && d.R.project(L.t.pos, P) && P.on; rec.push({ s, a: K.a, x: K.at[0], y: K.at[1], r: K.at[2], tx: on ? P.x : null, ty: on ? P.y : null, key: K.key, ex: K.at[0] - K.d[0], ey: K.at[1] - K.d[1] }); } return rec; };
  const once = (fps, when, fn) => { let done = false; return s => { if (!done && s >= when) { done = true; fn(); } }; }, res = {};
  for (const fps of [20, 60, 144]) {
    let arrive = [], off = 0, jump = 0, size = 0, way = 0; const e1 = once(fps, 1, () => at(a, 4, 1, 2600)), e2 = once(fps, 3, () => W.nextTarget(me)), e3 = once(fps, 4.6, () => { away(a); away(b); });
    const rec = film(fps, 'ir', 7.6, s => { if (s < 0.01) { at(b, -14, 3, 3000); } e1(s); e2(s); e3(s); });
    // jump: the longest step, as a part of the way it has to go (a spring of this kind never does more than 5.9 ways a second)
    for (let i = 1; i < rec.length; i++) { const q = rec[i], o = rec[i - 1]; if (q.key !== o.key) way = Math.max(Math.hypot(o.x - q.ex, o.y - q.ey), 20); if (q.s > 0.5 && q.a > 0.02 && o.a > 0.02) { jump = Math.max(jump, (Math.hypot(q.x - o.x, q.y - o.y) - 2) / way * fps); size = Math.max(size, Math.abs(q.r - o.r) * fps); } }
    for (const [from, to] of [[1, 2.9], [3, 4.5]]) { const seg = rec.filter(q => q.s >= from - 1e-6 && q.s < to), far = q => (q.tx === null ? 1e9 : Math.hypot(q.x - q.tx, q.y - q.ty)), k = seg.findIndex(q => far(q) < 6); arrive.push(k < 0 ? 9 : seg[k].s - from); off = Math.max(off, ...seg.filter(q => q.s > from + 0.8).map(far)); }
    const end = rec.filter(q => q.s > 7.2); res[fps] = { arrive: arrive.map(v => +v.toFixed(2)), off: +off.toFixed(2), jump: +jump.toFixed(1), size: Math.round(size), gone: end.every(q => q.a < 0.05 && !q.key) }; }
  const R = Object.values(res); ok('the symbol reaches its target in about 0.3 s at every frame rate', R.every(r => r.arrive.every(v => v > 0.15 && v < 0.45)), res); ok('... sits exactly on it', R.every(r => r.off < 0.3)); ok('... moves without a jump', R.every(r => r.jump < 6.2 && r.size < 400)); ok('... and goes back to the middle when the target is gone', R.every(r => r.gone));
  { // the pitch lines: no piece of them inside the symbol, the figures or the word (and there would be, if nobody cut them)
    const lad = H.ladder, whole = H.cut, count = () => { let lines = 0, through = 0; H.ladder = function (...x) { const n = this.pen, own = Object.prototype.hasOwnProperty.call(n, 'l'), l = n.l; n.l = (x0, y0, x1, y1) => { lines++; if ((this.gap || []).some(g => { for (let i = 1; i < 40; i++) { const X = x0 + (x1 - x0) * i / 40, Y = y0 + (y1 - y0) * i / 40; if (X > g[0] && X < g[2] && Y > g[1] && Y < g[3]) return true; } return false; })) through++; return l.call(n, x0, y0, x1, y1); }; lad.apply(this, x); if (own) n.l = l; else delete n.l; };
      film(30, 'ir', 5, t => at(a, 4 * Math.sin(t * 2), 6 * Math.cos(t * 3), 2600)); H.ladder = lad; return [lines, through]; };
    const cut = count(); H.cut = function (x0, y0, x1, y1) { this.pen.l(x0, y0, x1, y1); }; const uncut = count(); H.cut = whole; ok('the pitch lines keep clear of the target, its figures and its word', cut[0] > 1000 && cut[1] === 0 && uncut[1] > 50, { cut, uncut }); }
  { // the tone follows the lock: silent, building up, complete, silent
    const real = d.AU.setLock, tones = []; d.AU.setLock = (s, k, p) => { const o = tones[tones.length - 1]; if (!o || o[0] !== s) tones.push([s, k, p]); }; film(60, 'rad', 6.6, s => at(a, s > 1 && s < 4 ? 2 : 175, 0, 5000)); d.AU.setLock = real; ok('the tone: silent, building up, complete, silent', tones.map(t => t[0]).join('') === '0120' && tones[1][1] === 'rad', tones.map(t => t[0] + (t[0] ? ' ' + t[1] : '')).join(', ')); }
  return out; }"""


async def main():
    bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = await b.new_page(viewport={'width': 1280, 'height': 720}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.add_init_script("localStorage.setItem('skydogfight.v1', JSON.stringify({ quality: 1 }))"); await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000)
        for s, name, x in await pg.evaluate(JS): print(f'{s:6s} {name}' + (f': {x}' if x else '')); bad += s != 'ok'
        for e in errs[:5]: print('FAILED page error', e); bad += 1
        await b.close()
    print('ALL PASS' if not bad else f'{bad} FAILED'); return bad
raise SystemExit(1 if asyncio.run(main()) else 0)
