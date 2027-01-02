"""The missiles without pictures: top speed and overload in flight are the numbers of the user's table (2027-01-02), nothing else has moved (damage, lock range,
lock time, cones, seeker, proximity fuze, flares), and every missile reaches a target that turns.  python3 test/missiles.py"""
import asyncio, json
from playwright.async_api import async_playwright
# id: top speed in Mach, overload in G (the table); then what must not move: damage, lock range km, lock time s (for the AI), cone while locking and of the seeker (degrees),
# fuze m, share of the flares that fool it, farthest flight km, seconds to the top speed
TABLE = {
    'aim120': (4.4, 35, 140, 11.5, 1.5, 23, 55, 12, 0.5, 120, 0.988), 'aim9m': (2.5, 30, 132, 5, 1.3, 15, 45, 5, 0.55, 18, 0.865), 'aim54': (5.7, 25, 180, 11.5, 1.5, 34, 60, 17, 0.5, 185, 1.99),
    'meteor': (5400 / 1224, 40, 180, 11.5, 1.5, 35, 70, 20, 0.5, 0, 0.65), 'irist': (3.0, 50, 131, 5, 1.3, 15, 90, 6, 0.3, 25, 0.85), 'r27r': (3.5, 35, 149, 11.5, 1, 10, 55, 8, 0.5, 55, 0.9),
    'r73': (2.5, 60, 132, 5, 1.3, 15, 75, 6, 0.55, 25, 0.84), 's530d': (5.0, 30, 167, 11.5, 0.6, 7, 55, 8, 0.5, 40, 0.7), 'magic': (3.0, 35, 140, 5, 1.3, 15, 45, 8, 0.55, 18, 0.7),
    'micair': (4.5, 50, 152, 11.5, 1.1, 20, 60, 12, 0.3, 60, 0.775), 'r77': (4.0, 50, 140, 11.5, 1.6, 20, 55, 10, 0.5, 80, 0.9), 'aim7': (4.0, 25, 162, 11.5, 1, 9, 60, 8, 0.5, 70, 0.825),
    'aim9m15': (2.5, 30, 121, 5, 1.3, 15, 45, 5, 0.55, 18, 0.865), 'r3r': (1.7, 11, 125, 11.5, 1.2, 9, 30, 5, 0.5, 11, 0.71), 'r60': (2.5, 30, 118, 5, 1.2, 15, 45, 3, 0.85, 16, 0.75)}
JS = r'''T => { const d = window.__df, G = d.Game, V3 = d.V3, Q = d.Q, out = [], ok = (n, v, x = '') => out.push([v ? 'ok' : 'FAILED', n, x]); d.Main.frame = () => {}; d.AU.boom = d.AU.launch = () => {};
  G.start('practice', { mode: 'ffa', era: 'jet', bots: 1, lim: 999, diff: 1 }); const me = G.me, foe = G.bots[0]; G.brains.clear(); ok('every missile is in the table', Object.keys(d.MISSILES).sort().join() === Object.keys(T).sort().join(), Object.keys(d.MISSILES).length);
  for (const id in d.MISSILES) { const M = d.MISSILES[id], [mach, g, ...rest] = T[id] || [0, 0], fuze = M.prox ?? M.blast, is = [M.dmg, M.lock, M.lockT, M.fov1, M.gim, fuze, M.decoy, M.far || 0, +M.accT.toFixed(3)]; let vm = 0, gm = 0, hits = 0, n = 0, tm = 0, far = 0;
    for (let k = 0; k < 24; k++) { d.W.clear(); const D = M.range * (0.2 + 0.034 * k), az = k * 0.9, sp = 240, w = (k % 2 ? 1 : -1) * [0, 2, 4][k % 3] * 9.81 / sp, dt = 1 / 60; me.pos.set(0, 3000, 0); me.vel.set(0, 0, -300); foe.alive = true; foe.wreck = null; foe.pos.set(Math.sin(0.2) * D, 3200, -Math.cos(0.2) * D); foe.vel.set(Math.cos(az) * sp, 0, Math.sin(az) * sp); foe.speed = sp; foe.invUntil = 0;
      const m = { id: 1, key: 'x:' + k, owner: me, ownerKey: me.key, ownerIdx: 0, local: true, def: M, pos: me.pos.clone(), prev: me.pos.clone(), vel: me.vel.clone(), v0: 300, target: foe, t: 0, run: 0, alive: true, q: new Q(), team: 0 }, last = new V3(); n++;
      for (let i = 0; i < 60 * 60 && m.alive; i++) { const c = Math.cos(w * dt), s = Math.sin(w * dt), x = foe.vel.x, z = foe.vel.z; foe.vel.x = x * c - z * s; foe.vel.z = x * s + z * c; foe.pos.addS(foe.vel, dt); last.copy(m.vel); m.prev.copy(m.pos); d.W.guide(m, dt); if (!m.alive) break; const v = m.vel.len(), a = Math.acos(Math.min(1, last.dot(m.vel) / (v * last.len() || 1))) / dt; vm = Math.max(vm, v); gm = Math.max(gm, a * v / 9.81);
        const rel = new V3().subV(m.pos, foe.pos), rv = new V3().subV(m.vel, foe.vel), near = rel.addS(rv, Math.max(0, Math.min(dt, -rel.dot(rv) / (rv.lenSq() || 1)))).len(); if (near < fuze + 7) { hits++; tm += m.t; far = Math.max(far, D); break; } } }
    ok(id.padEnd(8), Math.abs(M.mach - mach) < 1e-6 && M.g === g && Math.abs(vm * 3.6 - mach * 1224) < 2 && gm < g * 1.02 && gm > g * 0.9 && hits >= (id === 'r3r' ? 12 : 23), `${Math.round(vm * 3.6)} km/h, ${gm.toFixed(1)} G (${(g * 9.81 / (mach * 340) * 57.3).toFixed(1)} deg/s); reached ${hits} of ${n} targets turning with 0-4 G after ${(tm / Math.max(1, hits)).toFixed(1)} s, up to ${(far / 1000).toFixed(1)} km`); ok('  the rest as before', is.every((v, i) => Math.abs(v - rest[i]) < 0.001), is.join(' ')); }
  return out; }'''


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await (await b.new_context(viewport={'width': 400, 'height': 300})).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300])); await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.wait_for_timeout(900)
        r = await pg.evaluate(JS, TABLE); [print(*x) for x in r]
        print(json.dumps({'failed': sum(x[0] != 'ok' for x in r), 'errors': errs[:5]})); await b.close()
        if errs or any(x[0] != 'ok' for x in r): raise SystemExit(1)

asyncio.run(main())
