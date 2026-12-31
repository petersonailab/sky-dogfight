"""Flying with the keyboard alone, worked out with the real flight model and without pictures (about 30 s).

python3 test/keys.py [-v]       every aircraft at 60 pictures per second, some also at 20 and 144; -v prints the figures of all

- D (or the right arrow, if set to fly): the nose moves at once, a hard turn within half a second, the climb angle is kept; letting go ends the turn
- a tap is a small correction; S goes up (held: a whole loop), W down (never over the vertical); both together with a turn
- the camera follows without jumps, also when the mouse and the keys take turns; the throttle keys; the other two ways to use the keys
- the hand on the gun: the nose follows an enemy it is nearly pointing at, and leaves all others alone"""
import asyncio, json, sys
from playwright.async_api import async_playwright
JS = r'''() => { const d = window.__df, G = d.Game, UI = d.UI, I = d.Input, K = d.Keys, C = d.CAM, V = d.V3, D = 180 / Math.PI; d.Main.frame = () => {}; d.GFX.most = () => 0.05; UI.prefs.pBots = 1; UI.prefs.pMode = 'ffa'; UI.prefs.kaid = false; UI.prefs.reduceMotion = false; UI.prefs.karr = true;   // (the arrow keys fly, too; usually they turn the head: hmstest.py head)
 
  document.getElementById('tabPractice').click(); document.getElementById('goBtn').click(); const me = G.me, foe = G.bots[0]; G.brains.clear(); foe.pos.set(0, 1000, 20000); I.scheme = 'keys'; I.locked = false; C.mode = 0; UI.paused = false; let now = performance.now();
  const ang = (a, b) => Math.acos(Math.min(1, Math.max(-1, a.dot(b)))) * D, wrap = a => { while (a > 180) a -= 360; while (a < -180) a += 360; return a; };
  const start = (def, o = {}) => { me.setAircraft(def); me.alive = true; me.wreck = null; me.pos.set(0, o.alt || 3000, 0); me.q.ident(); if (o.up) me.q.axisAngle(1, 0, 0, o.up / D); const P = me.perf; me.speed = o.v || Math.min(P.vmax, P.vc); me.fwd(me.vel).scale(me.speed); me.rate.set(0, 0, 0); Object.assign(me.ctrl, { pitch: 0, roll: 0, yaw: 0, thr: 0.85, ab: false }); I.keys = Object.create(null); I.stale = Object.create(null); I.cruise = 0.85; I.dev = 'keys'; C.reset(); };
  // seq: [from, to, key]; log: time, heading flown, climb angle, altitude, bank, angle between view and nose, turn of the view since the last picture, roll of the view
  const run = (def, seq, T, fps = 60, o = {}) => { if (!o.go) start(def, o); I.keys = Object.create(null); const dt = 1 / fps, log = []; let hd = 0, f0 = me.fwd(new V()), last = Math.atan2(f0.x, -f0.z) * D, v0 = C.vd.clone();
    for (let i = 0, t = 0; i < Math.round(T * fps); i++, t += dt) { now += dt * 1000; for (const [a, b, k] of seq) if (k) I.keys[k] = seq.some(s => s[2] === k && t >= s[0] - 1e-6 && t < s[1] - 1e-6); if (o.each) o.each(t, dt); I.apply(me, dt, now); const n = Math.max(1, Math.ceil(dt / 0.02)); for (let j = 0; j < n; j++) me.physics(dt / n); I.updateLook(me, dt); C.update(dt, now);
      const f = me.fwd(new V()), h = Math.atan2(f.x, -f.z) * D, r = me.right(new V()), u = me.up(new V()), cu = new V(0, 1, 0).rot(C.q), cr = new V(1, 0, 0).rot(C.q); hd += wrap(h - last); last = h; log.push({ t: t + dt, h: hd, th: Math.asin(f.y) * D, y: me.pos.y, bank: Math.atan2(-r.y, u.y) * D, off: ang(C.vd, f), cam: ang(C.vd, v0) / dt, tilt: Math.atan2(-cr.y, cu.y) * D, f, r: me.rate.x, v: me.speed }); v0 = C.vd.clone(); }
    return log; };
  const at = (L, k, v, t0 = 0) => { const q = L.find(r => Math.abs(r[k]) >= v); return q ? +(q.t - t0).toFixed(2) : 99; }, max = (L, g) => Math.max(...L.map(g)), end = L => L[L.length - 1], out = { ac: {} };
  for (const a of d.AC_DEFS) for (const fps of ['f16', 'su27', 'zero'].includes(a.id) ? [60, 20, 144] : [60]) { const o = {}; UI.prefs.kmode = 'easy'; const P = a.perf || d.perfOf(a);
    let L = run(a, [[0, 6, 'KeyD']], 8, fps); const T = L.filter(r => r.t <= 6); o.t1 = at(T, 'h', 1); o.t5 = at(T, 'h', 5); o.t30 = at(T, 'h', 30); o.t90 = at(T, 'h', 90); o.best = +(90 / (P.wb * D)).toFixed(2); o.climb = +max(T, r => Math.abs(r.th)).toFixed(1); o.alt = Math.round(max(T, r => Math.abs(r.y - 3000))); o.bank = Math.round(max(T, r => r.bank)); o.cam1 = at(T.map(r => ({ t: r.t, c: r.off })), 'c', 0.5);
    { const i = L.findIndex(r => r.t > 6), R = L.slice(i), f0 = L[i - 1].f; o.after = +max(R, r => ang(r.f, f0)).toFixed(1); const rest = end(R).f; o.back = +(max(R, r => ang(r.f, f0)) - ang(rest, f0)).toFixed(2); o.stop = +(((R.find((r, j) => R.slice(j).every(q => ang(q.f, rest) < 0.4)) || end(R)).t) - 6).toFixed(2); o.level = +((R.find((r, j) => R.slice(j).every(q => Math.abs(q.bank) < 5)) || { t: 99 }).t - 6).toFixed(2); o.rest = +ang(end(R).f, R[Math.floor(R.length * 0.75)].f).toFixed(2); }
    L = run(a, [[0, 3, 'ArrowLeft']], 3, fps); o.left = +end(L).h.toFixed(0); L = run(a, [[0, 3, 'KeyD']], 3, fps); o.right = +end(L).h.toFixed(0);
    for (const [k, ms] of [['tap50', 0.05], ['tap100', 0.1], ['tap200', 0.2]]) { L = run(a, [[0, ms, 'KeyD']], 2, fps); o[k] = +end(L).h.toFixed(2); L = run(a, [[0, ms, 'KeyS']], 2, fps); o[k + 'u'] = +end(L).th.toFixed(2); }
    L = run(a, [[0, 1.2, 'KeyS']], 3, fps); o.up = Math.round(max(L, r => r.th)); o.upT = at(L, 'th', 5); o.upKeep = +Math.abs(end(L).th - L.find(r => r.t > 1.7).th).toFixed(1); L = run(a, [[0, 1.2, 'KeyW']], 3, fps); o.down = Math.round(end(L).th);
    L = run(a, [[0, 16, 'KeyS'], [0, 16, 'ShiftLeft']], 16, fps, { v: Math.min(P.vmax, P.vc) * 1.05 }); { let s = 0, f = L[0].f, i = 0; for (; i < L.length && s < 360; i++) { s += ang(L[i].f, f); f = L[i].f; } o.loop = i < L.length ? +L[i].t.toFixed(1) : 99; o.loopCam = Math.round(max(L, r => r.cam)); o.loopSide = +max(L.slice(0, i), r => Math.abs(r.f.x)).toFixed(2); }
    L = run(a, [[0, 9, 'KeyW']], 9, fps, { alt: 9000 }); o.dive = Math.round(Math.min(...L.map(r => r.th))); o.diveX = +max(L, r => Math.abs(r.h)).toFixed(1);
    L = run(a, [[0, 2, 'KeyS'], [0, 2, 'KeyA']], 2, fps); o.SA = [Math.round(end(L).h), Math.round(end(L).th)]; L = run(a, [[0, 2, 'KeyW'], [0, 2, 'KeyA']], 2, fps, { alt: 6000 }); o.WA = [Math.round(end(L).h), Math.round(end(L).th)];
    L = run(a, [[0, 2.5, 'KeyD']], 2.5, fps, { up: 35 }); o.climbTurn = [Math.round(end(L).h), Math.round(end(L).th)];
    // quick changes: right, left, right; the camera must not jerk and the bank not swing about at the end
    L = run(a, [[0, 0.7, 'KeyD'], [0.7, 1.6, 'KeyA'], [1.6, 2.2, 'KeyD']], 5, fps); o.camMax = Math.round(max(L, r => r.cam)); { let n = 0, s = 0; for (const r of L) if (r.t > 2.5 && Math.abs(r.bank) > 1.5) { const g = Math.sign(r.bank); if (s && g !== s) n++; s = g; } o.wobble = n; }
    out.ac[a.id + (fps === 60 ? '' : '@' + fps)] = o; }
  // ----- the rest with one aircraft each
  const F = d.AC_BY_ID.f16, X = out.x = {}, ok = (n, v, x) => { X[n] = [!!v, x]; }; let L;
  { // any keys at any time: nothing breaks, the picture never jumps, the aircraft is always under control again afterwards
    const ks = ['KeyA', 'KeyD', 'KeyW', 'KeyS', 'ArrowLeft', 'ArrowUp', 'ShiftLeft', 'KeyZ']; let seed = 7; const R = () => (seed = seed * 16807 % 2147483647) / 2147483647; let worst = 0, spin = 0, bad = 0, lost = 0;
    for (const id of ['f16', 'su30', 'mig21', 'zero']) for (let n = 0; n < 12; n++) { const seq = ks.flatMap(k => [0, 1, 2, 3, 4].map(i => { const t = i * 3 + R() * 3; return [t, t + R() ** 2 * 3, k]; })); L = run(d.AC_BY_ID[id], seq, 21, 60, { alt: 9000 }); worst = Math.max(worst, max(L, r => r.cam)); for (let i = 1; i < L.length; i++) spin = Math.max(spin, Math.abs(wrap(L[i].tilt - L[i - 1].tilt)) * 60 * Math.cos(Math.asin(Math.max(-1, Math.min(1, C.vd.y)))));
      if (L.some(r => !isFinite(r.h + r.th + r.y + r.off))) bad++; const e = end(L); if (Math.abs(e.bank) > 6 && Math.abs(e.th) < 80 || Math.abs(me.rate.x) > 0.15) lost++; }
    ok('any keys: no jumps, under control again afterwards', !bad && !lost && worst < 140, [Math.round(worst), bad, lost]); }
  { // let go upside down at the top of a loop: rolls upright, keeps going where it pointed
    start(F); L = run(F, [[0, 20, 'KeyS'], [0, 20, 'ShiftLeft']], 9, 60, {}); const q = []; for (const th of [75, 40, 10]) { const i = L.findIndex(r => Math.abs(r.bank) > 90 && r.th < th), t = i > 0 ? L[i].t : 5; const M = run(F, [[0, t, 'KeyS'], [0, t, 'ShiftLeft']], t + 3.5, 60), a = M.find(r => r.t > t), e = end(M); q.push([Math.round(a.th), Math.round(a.bank), +e.bank.toFixed(1), +ang(e.f, a.f).toFixed(1), at(M.filter(r => r.t > t).map(r => ({ t: r.t, b: 180 - Math.abs(r.bank) })), 'b', 170, t)]); }
    ok('let go upside down: turns upright and flies on where it pointed', q.every(r => Math.abs(r[1]) > 100 && Math.abs(r[2]) < 3 && r[3] < 12 && r[4] < 2.5), q); }
  { // straight up, then right; very slow; upside down and then D
    L = run(F, [[0, 2.4, 'KeyD']], 4, 60, { up: 84 }); ok('a turn while going straight up', max(L, r => ang(r.f, L[0].f)) > 30 && max(L, r => r.cam) < 130, [Math.round(max(L, r => ang(r.f, L[0].f))), Math.round(max(L, r => r.cam))]);
    L = run(F, [[0, 3, 'KeyD']], 6, 60, { v: F.perf.vs * 0.8, up: 25 }); ok('too slow to fly: still turns, the nose goes down by itself', end(L).h > 15 && L.every(r => isFinite(r.th)), [Math.round(end(L).h), Math.round(end(L).th), Math.round(end(L).v * 3.6)]); }
  { // left and right, up and down are mirror images; W and S swapped by the setting; arrows the same as WASD
    const q = (k, o) => { L = run(F, [[0, 1.5, k]], 1.5, 60, o); return [end(L).h, end(L).th]; }, a = q('KeyA'), b = q('KeyD'), s = q('KeyS'), w = q('KeyW'); UI.prefs.kinv = true; const w2 = q('KeyW'), s2 = q('ArrowDown'); UI.prefs.kinv = false; const s3 = q('ArrowDown');
    ok('mirror images; up and down can be swapped; the arrow keys do the same', Math.abs(a[0] + b[0]) < 0.2 && Math.abs(w2[1] - s[1]) < 0.01 && Math.abs(s2[1] - w[1]) < 0.01 && Math.abs(s3[1] - s[1]) < 0.01, [a[0], b[0], s[1], w[1]].map(v => +v.toFixed(1))); }
  { // the other two ways
    UI.prefs.kmode = 'stick'; L = run(F, [[0, 0.5, 'KeyD']], 0.5, 60); const r1 = end(L).bank; L = run(F, [[0, 1, 'KeyS']], 1, 60); const p1 = end(L).th; UI.prefs.kmode = 'old'; L = run(F, [[0, 1, 'KeyD'], [0, 1, 'KeyS']], 1, 60); const o1 = [end(L).h, end(L).bank, me.ctrl.thr]; L = run(F, [[0, 0.5, 'ArrowRight']], 0.5, 60); const o2 = end(L).bank; UI.prefs.kmode = 'easy';
    ok('stick: D rolls, S pulls; old: D is the rudder, S the throttle, the arrow keys roll', r1 > 60 && p1 > 20 && o1[0] > 5 && Math.abs(o1[1]) < 8 && o1[2] < 0.3 && o2 > 60, [r1, p1, ...o1, o2].map(v => +v.toFixed(1))); }
  { // throttle
    L = run(F, [[0, 3, 'KeyZ']], 3, 60); const z = [me.ctrl.thr, me.speed]; L = run(F, [], 1.5, 60, { go: 1 }); const z2 = me.ctrl.thr; L = run(F, [[0, 0.5, 'Minus']], 0.6, 60); const m = me.ctrl.thr; L = run(F, [[0, 3, 'ShiftLeft']], 3, 60); ok('Z slows down for as long as it is held, - lowers the throttle, Shift lights the burner', z[0] < 0.16 && z2 > 0.84 && m < 0.6 && me.abOn && me.speed > z[1] * 1.3, [z[0], z[1], z2, m, me.speed].map(v => +v.toFixed(2))); }
  { // mouse and keys in turn: the picture goes on without a jump
    const cv = document.getElementById('gl'), mv = (x, y) => cv.dispatchEvent(new MouseEvent('mousemove', { movementX: x, movementY: y, bubbles: true })); I.scheme = 'mouse'; let jump = 0, dev = [], nose = 0;
    for (const mode of [0, 1]) { C.mode = mode; start(F); I.dev = 'mouse'; I.locked = true; I.syncAim(); L = run(F, [[1.2, 2.2, 'KeyA'], [3.4, 3.9, 'KeyS'], [5.5, 6.1, 'KeyD']], 7.5, 60, { go: 1, each: (t, dt) => { if (t < 0.6 || t > 2.8 && t < 3.3 || t > 4.6 && t < 5.2) mv(9, -2); dev.push(I.dev); if (t > 3.95 && t < 4) nose = ang(I.aimDir, me.fwd(new V())); } }); jump = Math.max(jump, max(L, r => r.cam)); }
    const at = t => dev[Math.round(t * 60)]; ok('mouse and keys take turns, the picture never jumps', at(0.3) === 'mouse' && at(1.3) === 'keys' && at(2.5) === 'keys' && at(3.2) === 'mouse' && at(3.6) === 'keys' && at(5) === 'mouse' && jump < 150, [Math.round(jump), at(0.3), at(1.3), at(2.5), at(3.2), at(5)]);
    C.mode = 0; start(F); I.dev = 'keys'; I.locked = true; L = run(F, [[0, 0.5, 'KeyD']], 3, 60, { go: 1, each: t => { if (t > 1.5 && t < 1.53) mv(2, 1); } }); ok('a nudge of the mouse changes nothing', I.dev === 'keys'); I.scheme = 'keys'; I.locked = false; }
  { // nobody at the stick (scoreboard, flight menu online): upright, level, not into the sea
    const q = []; for (const [b, up, alt] of [[170, 5, 3000], [-100, -50, 2500], [60, 70, 3000], [0, -30, 900]]) { start(F, { alt, up }); me.q.mul(new d.Q().axisAngle(0, 0, -1, b / D)); me.fwd(me.vel).scale(me.speed); I.dev = 'mouse'; I.syncAim(); let low = 1e9, worst = 0, v0 = null; for (let i = 0; i < 480; i++) { now += 1000 / 60; I.idle(me, 1 / 60); me.physics(1 / 60); C.update(1 / 60, now); low = Math.min(low, me.pos.y); if (v0 && i > 30) worst = Math.max(worst, ang(C.vd, v0) * 60); v0 = C.vd.clone(); } const r = me.right(new V()), f = me.fwd(new V()); q.push([+(Math.asin(r.y) * D).toFixed(1), +(Math.asin(f.y) * D).toFixed(1), Math.round(low), Math.round(worst)]); }
    ok('nobody at the stick: upright and level again, calm picture', q.every(r => Math.abs(r[0]) < 2 && r[1] > -1 && r[1] < 20 && r[2] > 250 && r[3] < 120), q); I.dev = 'keys'; }
  { // the hand on the gun
    UI.prefs.kaid = true; G.rstate = 'live'; const T = foe, fly = (off, R, w) => { start(F); T.alive = true; T.wreck = null; const at = new V(Math.sin(off / D) * R, 3000, -Math.cos(off / D) * R); T.pos.copy(at); T.vel.set(w, 0, -me.speed); T.speed = T.vel.len(); T.physics = () => {}; let last = 0, sum = 0, n = 0; L = run(F, [], 3, 60, { go: 1, each: (t, dt) => { T.pos.addS(T.vel, dt); const to = T.pos.clone().addS(T.vel.clone().sub(me.vel), T.pos.dist(me.pos) / (F.st.bullet || 1000)).sub(me.pos).norm(); last = ang(to, me.fwd(new V())); if (t > 1.5) { sum += last; n++; } } }); return +(sum / n).toFixed(2); };
    const near = fly(2.5, 700, 0), cross = fly(0, 700, 45), far = fly(9, 700, 0), out_ = fly(2.5, 1500, 0); UI.prefs.kaid = false; const off = fly(2.5, 700, 0); ok('gun: follows an enemy it nearly points at, not one further off, and not when switched off', near < 0.3 && cross < 0.4 && far > 8 && out_ > 2 && off > 2, [near, cross, far, out_, off]); }
  return out; }'''


async def main():
    bad = []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = await b.new_page(viewport={'width': 320, 'height': 180}); pg.on('pageerror', lambda e: bad.append('script error ' + str(e)[:400]))
        await pg.goto('http://127.0.0.1:8765/test/game.html?lowpoly'); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000)
        R = await pg.evaluate(JS); await b.close()
    A = R['ac']; ks = list(next(iter(A.values()))); V = '-v' in sys.argv
    for k in ks if V else []: print(f'{k:9}', ' '.join(f"{(','.join(map(str, o[k])) if isinstance(o[k], list) else o[k])!s:>7}" for o in A.values()))
    if V: print(f"{'':9}", ' '.join(f'{k[:7]:>7}' for k in A))
    # what is asked for, for every aircraft and picture rate
    for k, o in A.items():
        def need(n, ok, x):
            if not ok: bad.append(f'{k}: {n} {x}')
        need('the nose moves at once', o['t1'] <= 0.21 and o['cam1'] <= 0.06, [o['t1'], o['cam1']]); need('hard turn', o['t5'] <= 0.52 and o['t30'] <= 1.5 and o['t90'] <= o['best'] * 1.5 + 0.35, [o['t5'], o['t30'], o['t90'], o['best']]); need('level in the turn', o['climb'] <= 3 and o['alt'] <= 25, [o['climb'], o['alt']])
        need('stops when let go', o['after'] <= 4.6 and o['back'] <= 1.6 and o['stop'] <= 0.95 and o['level'] <= 1 and o['rest'] <= 0.1, [o['after'], o['back'], o['stop'], o['level'], o['rest']]); need('left = right', abs(o['left'] + o['right']) <= 2, [o['left'], o['right']]); need('taps', 0.3 <= o['tap50'] <= 1.2 and 0.8 <= o['tap100'] <= 2.2 and o['tap200'] <= 4 and 0.4 <= o['tap50u'] <= 1.4 and o['tap100u'] <= 2.6, [o[q] for q in ('tap50', 'tap100', 'tap200', 'tap50u', 'tap100u')])
        need('up and down', o['up'] >= 25 and o['upT'] <= 0.45 and o['upKeep'] <= 2 and o['down'] <= -18 and -88 <= o['dive'] <= -75, [o['up'], o['upT'], o['upKeep'], o['down'], o['dive']]); need('loop with the burner', o['loop'] <= 16 and o['loopCam'] <= 90, [o['loop'], o['loopCam']]); need('turn and climb or dive', o['SA'][0] <= -30 and o['SA'][1] >= 20 and o['WA'][0] <= -30 and o['WA'][1] <= -12, [o['SA'], o['WA']]); need('climb angle kept', abs(o['climbTurn'][1] - 35) <= 4, o['climbTurn']); need('calm picture', o['camMax'] <= 90 and o['wobble'] <= 1, [o['camMax'], o['wobble']])
    for k, (good, x) in R['x'].items():
        print('PASS' if good else 'FAIL', k, json.dumps(x));
        if not good: bad.append(k)
    for e in bad: print('FAIL', e)
    print('ok' if not bad else f'{len(bad)} FAILED'); sys.exit(1 if bad else 0)
asyncio.run(main())
