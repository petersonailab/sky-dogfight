"""How directly the mouse is answered: by the aircraft, by the picture and by the missile. Real flight model, real mouse events, nothing drawn (about 40 s).

python3 test/aim.py [-v]        -v prints the figures of every aircraft

- the mouse is thrown to one side: when is the nose there, does it go too far, does it swing about; the same at 20, 60 and 144 pictures per second
- something crosses and the mouse goes along with it: how far the nose stays behind; a trembling hand does not make the wings flap
- the picture goes with the mouse one to one, whatever the aircraft does (2026-12-31: "why does it still feel sticky")
- an enemy off to one side: how long after the mouse has reached it can the missile be fired, without any button and with the right button held"""
import asyncio, sys
from playwright.async_api import async_playwright
JS = r'''fpsOf => { const d = window.__df, G = d.Game, UI = d.UI, I = d.Input, C = d.CAM, V = d.V3, D = 180 / Math.PI; d.Main.frame = () => {}; UI.prefs.pBots = 1; UI.prefs.pMode = 'ffa'; UI.prefs.sens = 1;
  document.getElementById('tabPractice').click(); document.getElementById('goBtn').click(); const me = G.me, foe = G.bots[0]; G.brains.clear(); foe.physics = () => {}; I.scheme = 'mouse'; C.mode = 0; UI.paused = false; let now = performance.now(); const cv = document.getElementById('gl');
  const ang = (a, b) => Math.acos(Math.min(1, Math.max(-1, a.dot(b)))) * D, px = a => a / D / 0.0021, left = [0, 0], mv = (x, y) => { const m = [px(x), -px(y)].map((v, i) => { v += left[i]; left[i] = v - Math.round(v); return Math.round(v); }); cv.dispatchEvent(new MouseEvent('mousemove', { movementX: m[0], movementY: m[1], bubbles: true })); };   // (whole counts, like a real mouse)
  const start = (def, o = {}) => { me.setAircraft(def); me.alive = true; me.wreck = null; me.pos.set(0, 5000, 0); me.q.ident(); if (o.up) me.q.axisAngle(1, 0, 0, o.up / D); const P = me.perf; me.speed = o.v ? o.v * P.vs : Math.min(P.vmax, P.vc); me.fwd(me.vel).scale(me.speed); me.rate.set(0, 0, 0); Object.assign(me.ctrl, { pitch: 0, roll: 0, yaw: 0, thr: 0.85, ab: false }); me.mI = def.wI ? def.wI.n : 0; me.mR = def.wR ? def.wR.n : 0; me.mslCd = 0; d.W.unlock(me.lock); me.lock.w = null;
    I.dev = 'mouse'; I.locked = true; I.rmb = false; I.keys = Object.create(null); I.look.on = false; d.Aim.reset(); C.reset(); I.syncAim(); foe.alive = true; foe.wreck = null; foe.pos.set(0, 5000, 30000); foe.vel.set(0, 0, -200); };
  const step = dt => { now += dt * 1000; I.apply(me, dt, now); const n = Math.max(1, Math.ceil(dt / 0.02)); for (let j = 0; j < n; j++) me.physics(dt / n); d.W.updateLock(me, dt, now); I.updateLook(me, dt); C.update(dt, now); };
  // o: x, y how far the mouse is thrown within 0.08 s (degrees); w: how fast it goes on after that (degrees per second); shake: a hand that trembles by so many degrees
  const fly = (def, fps, o) => { start(def, o); const dt = 1 / fps, n = Math.max(1, Math.round(0.08 * fps)), L = []; for (let i = 0; i < (o.T || 5) * fps; i++) { const t = i * dt; if (i < n && (o.x || o.y)) mv((o.x || 0) / n, (o.y || 0) / n); if (o.w) mv(o.w * dt, 0); if (o.shake) mv(Math.cos(t / 0.6 * 6.2832) * o.shake * 6.2832 / 0.6 * dt, 0); if (o.v) me.speed = Math.max(me.speed, o.v * me.perf.vs); step(dt);
      const r = me.right(new V()), u = me.up(new V()), f = me.fwd(new V()); L.push({ t: t + dt, off: ang(f, I.aimDir), bank: Math.abs(Math.atan2(-r.y, u.y) * D), roll: me.rate.z * D, view: ang(C.vd, I.aimDir), ok: Number.isFinite(f.x + me.pos.x + C.vd.x) }); }
    let at = 99; for (let i = L.length - 1; i >= 0 && L[i].off < 1; i--) at = L[i].t; const T = L[L.length - 1].t, tail = L.filter(r => r.t > T - 1.5), first = L.findIndex(r => r.t > 0.09 && r.off < 1); let flips = 0, s = 0; for (const r of tail) { const g = Math.abs(r.roll) > 6 ? Math.sign(r.roll) : 0; if (g && s && g !== s) flips++; if (g) s = g; } const most = (A, k) => Math.max(...A.map(r => Math.abs(r[k]))), views = L.filter(r => r.t > 0.3).map(r => r.view);
    return { at, over: first < 0 ? 99 : most(L.slice(first), 'off'), end: most(tail, 'off'), roll: most(tail, 'roll'), bank: most(tail, 'bank'), flips, view: Math.max(...views) - Math.min(...views), ok: L.every(r => r.ok) }; };
  // an enemy a degrees to the side: the mouse needs 0.1 s to it
  const shoot = (def, ty, a, rmb) => { start(def); me.wsel = ty; const dt = 1 / 60, R = ty === 'ir' ? 2500 : 6000; if (rmb) I.rmb = true; for (let i = 0; i < 300; i++) { foe.pos.copy(me.pos).addS(new V(Math.sin(a / D), 0, -Math.cos(a / D)), R); foe.vel.copy(me.vel); if (i < 6) mv(a / 6, 0); step(dt); if (me.lock.locked && me.lock.t === foe) { const f = me.fwd(new V()); I.rmb = false; return [+((i + 1) * dt - 0.1).toFixed(2), Math.round(ang(f, foe.pos.clone().sub(me.pos).norm()))]; } } I.rmb = false; return [99, 0]; };
  const out = {}; for (const a of d.AC_DEFS) for (const fps of ['f16', 'su27', 'zero'].includes(a.id) ? [60, 20, 144] : [60]) { const o = out[a.id + (fps === 60 ? '' : '@' + fps)] = { jet: a.era === 'jet' }; for (const x of [3, 8, 20, 45, 90]) o['x' + x] = fly(a, fps, { x, T: x > 30 ? 6.5 : 4 }); o.up = fly(a, fps, { y: 20 }); o.down = fly(a, fps, { y: -20 }); o.both = fly(a, fps, { x: 6, y: 4 }); o.go = fly(a, fps, { w: 8 }); o.still = fly(a, fps, { T: 2 }); o.shake = fly(a, fps, { shake: 1 }); o.slow = fly(a, fps, { x: 15, v: 1.15 }); o.steep = fly(a, fps, { x: 15, up: 70 }); o.top = fly(a, fps, { up: 84, T: 3 });
    if (o.jet && fps === 60) { o.msl = []; for (const [w, ty] of [[a.wI, 'ir'], [a.wR, 'rad']]) if (w) for (const [az, rmb] of [[25, 0], [25, 1]].concat(ty === 'ir' ? [[42, 1]] : [])) { const [t, off] = shoot(a, ty, az, rmb); o.msl.push([w.m.short, az, rmb, t, off]); } } }
  return out; }'''


async def main():
    bad = []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = await b.new_page(viewport={'width': 320, 'height': 180}); pg.on('pageerror', lambda e: bad.append('script error ' + str(e)[:400]))
        await pg.goto('http://127.0.0.1:8765/test/game.html?lowpoly'); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000); R = await pg.evaluate(JS); await b.close()
    flicks = ('x3', 'x8', 'x20', 'x45', 'x90', 'up', 'down', 'both')
    for k, o in R.items():
        if '-v' in sys.argv: print(f'{k:9}', ' '.join(f"{q} {o[q]['at']:.2f}/{o[q]['over']:.1f}" for q in flicks), '| behind', f"{o['go']['end']:.2f}", '| shaky: bank', f"{o['shake']['bank']:.0f} roll {o['shake']['roll']:.0f}", '| slow', f"{o['slow']['at']:.2f} steep {o['steep']['at']:.2f}", '| missile', ' '.join(f"{m[0]} {m[1]}{'R' if m[2] else ''}: {m[3]}s, nose {m[4]} off" for m in o.get('msl', [])))
        def need(n, ok, x):
            if not ok: bad.append(f'{k}: {n} {x}')
        j = o['jet']; lim = dict(zip(flicks, (0.4, 0.85, 1.35, 2.3, 4.5, 1.3, 1.6, 0.9) if j else (0.7, 1.3, 2.1, 3.4, 6, 2.2, 2.6, 1.4)))
        need('a flick of the mouse: the nose is there in time', all(o[q]['at'] <= lim[q] for q in flicks), {q: round(o[q]['at'], 2) for q in flicks if o[q]['at'] > lim[q]}); need('... and stays there', all(o[q]['over'] <= 1.05 and o[q]['end'] <= 0.15 and o[q]['flips'] <= 1 for q in flicks), {q: [round(o[q][z], 2) for z in ('over', 'end', 'flips')] for q in flicks if o[q]['over'] > 1.05 or o[q]['end'] > 0.15 or o[q]['flips'] > 1})
        need('the nose keeps up with a moving target', o['go']['end'] <= 0.4, o['go']); need('nothing moves by itself', o['still']['off'] <= 0.05 if 'off' in o['still'] else o['still']['end'] <= 0.05 and o['still']['roll'] <= 0.5, o['still']); need('a trembling hand: calm wings', o['shake']['bank'] <= 16 and o['shake']['roll'] <= 110, o['shake'])
        need('slow, steep, straight up: under control', o['slow']['end'] <= 0.6 and o['steep']['end'] <= 0.5 and o['top']['end'] <= 0.5 and o['top']['flips'] == 0, [o[q] for q in ('slow', 'steep', 'top')]); need('the picture goes with the mouse, one to one', max(o[q]['view'] for q in flicks + ('go', 'shake', 'steep')) <= 0.4, {q: round(o[q]['view'], 2) for q in flicks + ('go', 'shake', 'steep')}); need('numbers', all(v['ok'] for q, v in o.items() if isinstance(v, dict)), '')
        for m in o.get('msl', []): need('the missile is ready as soon as the enemy is under the mouse', m[3] <= 0.3, m)
    if not bad: q = [o['x20']['at'] for o in R.values() if o['jet']]; m = [x[3] for o in R.values() for x in o.get('msl', [])]; print(f'PASS {len(R)} cases: 20 degrees in {min(q):.2f} to {max(q):.2f} s (jets), missile ready {min(m):.2f} to {max(m):.2f} s after the mouse got there')
    for e in bad: print('FAIL', e)
    print('ok' if not bad else f'{len(bad)} FAILED'); sys.exit(1 if bad else 0)
asyncio.run(main())
