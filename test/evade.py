"""Getting rid of missiles: the three-nine manoeuvre and flare salvos (needs the server on port 8765).
python3 test/evade.py       one player, every case        python3 test/evade.py net   two players in one room"""
import asyncio, json, sys
from playwright.async_api import async_playwright
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]
fails = []


def check(name, ok, st=None):
    print(('PASS ' if ok else 'FAIL ') + name, json.dumps(st, ensure_ascii=False) if st is not None else '')
    if not ok: fails.append(name)


JS = r"""async () => { const d = window.__df, G = d.Game, V = d.V3, D = Math.PI / 180, out = [], ok = (n, v, x) => out.push([n, !!v, x]); d.Main.frame = () => {}; d.UI.banner = () => {}; let told = 0; const ev = d.AU.evade; d.AU.evade = () => { told++; };
  G.start('practice', { mode: 'ffa', lim: 99, era: 'jet', bots: 2, diff: 1 }); const me = G.me, [b, c] = G.bots; G.brains.clear(); let hit = null; G.damageLocal = (pl, dmg, k, w) => { if (w === 1) hit = pl; }; for (const p of [me, b, c]) p.physics = () => {};
  const put = (p, x, y, z, hdg, sp = 230) => { p.alive = true; p.wreck = null; p.invUntil = 0; p.pos.set(x, y, z); p.vel.set(Math.sin(hdg * D) * sp, 0, -Math.cos(hdg * D) * sp); p.q.lookDir(p.vel.clone().norm(), new V(0, 1, 0)); p.speed = sp; };
  // `from` fires at `to`, who starts with heading h0 and turns at `rate` degrees per second until heading h1
  const duel = (from, to, ac, sel, R, h0, h1, rate, dt = 1 / 60) => { d.W.clear(); from.setAircraft(d.AC_BY_ID[ac]); put(from, 0, 4000, 0, 0); put(to, 0, 4000, -R, h0); put(c, 9000, 9000, 9000, 0); from.mI = from.def.wI ? 4 : 0; from.mR = from.def.wR ? 4 : 0; from.mslCd = 0; from.wsel = sel; const M = from.curW().m; Object.assign(from.lock, { t: to, p: 1, locked: true, w: M, hms: false, keep: 0 }); hit = null; const m = d.W.fire(from, 0); let h = h0, lost = -1, i = 0;
    for (; i < 14 / dt && !hit && d.W.missiles.length; i++) { const k = Math.min(Math.abs(h1 - h), rate * dt) * Math.sign(h1 - h); h += k; to.vel.set(Math.sin(h * D) * 230, 0, -Math.cos(h * D) * 230); to.pos.addS(to.vel, dt); d.W.updateMissiles(dt, i * 1000 * dt); if (lost < 0 && !m.target && !hit) lost = i * dt; } return { hit: hit === to, lost: lost < 0 ? null : +lost.toFixed(2), end: +(i * dt).toFixed(2) }; };
  // the missile comes from behind (heading 0 = flying away from the shooter), so 90 degrees puts it at 3 or 9 o'clock
  let r = duel(b, me, 'f16', 'rad', 9000, 0, 90, 40); ok('radar missile from 9 km: player turns abeam, the missile loses them', !r.hit && r.lost, r); ok('the player is told, once', told === 1 && me.evaded > 0, told);
  r = duel(b, me, 'rafale', 'ir', 8000, 180, 90, 40); ok('infrared missile head-on from 8 km: works too', !r.hit && r.lost, r); r = duel(b, me, 'f16', 'rad', 9000, 0, 90, 40, 0.1); ok('also at 10 pictures per second', !r.hit && r.lost, r);
  r = duel(b, me, 'f16', 'rad', 9000, 0, 0, 40); ok('player flies straight away: hit', r.hit, r); r = duel(b, me, 'f16', 'rad', 9000, 180, 180, 40); ok('player flies towards it: hit', r.hit, r); r = duel(b, me, 'f16', 'rad', 9000, 0, 40, 40); ok('turned only 40 degrees: hit', r.hit, r);
  r = duel(b, me, 'f16', 'ir', 1500, 0, 90, 40); ok('fired from 1.5 km: too close to get abeam in time', r.hit, r); r = duel(me, b, 'f16', 'rad', 9000, 0, 90, 40); ok('AI pilots cannot do it', r.hit, r);
  // the same with the game's own flight model: a pilot who reacts after 0.7 s and pulls hard with the afterburner on
  { const steer = i => { const t = i / 60, C = me.ctrl, m = d.W.missiles[0]; Object.assign(C, { pitch: 0, roll: 0, yaw: 0, thr: 1, ab: true }); if (t < 0.7 || !m) return; const l = new V().subV(m.pos, me.pos); l.y = 0; l.norm(); const s = new V(-l.z, 0, l.x); if (s.dot(me.vel) < 0) s.scale(-1); d.steerTo(me, me.pos.clone().addS(s, 1500), C, 1); };
    const fly = (mine, R, h0) => { d.W.clear(); delete me.physics; me.setAircraft(d.AC_BY_ID[mine]); put(b, 0, 3000, 0, 0); put(me, 0, 3000, -R, h0, 236); me.rate.set(0, 0, 0); b.setAircraft(d.AC_BY_ID.f16); b.mR = 4; b.mslCd = 0; b.wsel = 'rad'; Object.assign(b.lock, { t: me, p: 1, locked: true, w: b.curW().m, hms: false, keep: 0 }); hit = null; const m = d.W.fire(b, 0); let lost = null; for (let i = 0; i < 800 && !hit && d.W.missiles.length; i++) { steer(i); me.physics(1 / 60); d.W.updateMissiles(1 / 60, i * 17); if (!lost && !m.target && !hit) lost = +(i / 60).toFixed(2); } return hit ? 'hit' : lost; };
    const far = {}, near = {}; for (const mine of ['f16', 'su27', 'm2000', 'mig21']) { far[mine] = [fly(mine, 9500, 0), fly(mine, 9500, 180), fly(mine, 5500, 45), fly(mine, 5500, 135)]; near[mine] = [fly(mine, 2000, 0), fly(mine, 2000, 180)]; } ok('real flight: works from 9.5 km (ahead, behind) and 5.5 km (45 degrees off)', Object.values(far).every(a => a.every(x => x !== 'hit')), far); ok('real flight: from 2 km only flares help', Object.values(near).every(a => a.every(x => x === 'hit')), near); me.setAircraft(d.AC_BY_ID.f16); me.physics = () => {}; }
  // somebody else's missile (online): judged on the side of the aircraft under attack
  { d.W.clear(); put(me, 0, 4000, 0, 90); hit = null; let x = 0, now = 0, m = null; for (let i = 0; i < 90; i++) { now += 50; const z = 6000 - i * 100; m = d.W.remoteMissile('peer:1', 'peer.0', 0, me.pos.x, 4000, z, 0, 0, -2000, me.key, now, 0, 'aim120', 0.05); if (!m) break; for (let k = 0; k < 3; k++) { me.pos.addS(me.vel, 1 / 60); d.W.updateMissiles(1 / 60, now + k * 16); } if (z < -500) break; } ok('online: a missile kept abeam does no harm and the warning ends', m && m.broke && !hit && d.HUD.incoming(me).n === 0, { broke: !!(m && m.broke), hit: !!hit }); }
  // flares: many per press, one chance per salvo and missile, cooldown unchanged
  { d.FX.budget = 1; d.R.cam.pos.copy(me.pos); d.W.clear(); put(me, 0, 4000, 0, 0); me.flareCdT = 0; const f1 = d.W.dropFlares(me, 0), f2 = d.W.dropFlares(me, 0); let n = 0, left = 0, right = 0; const seen = new Set(); for (let i = 0; i < 100; i++) { me.pos.addS(me.vel, 1 / 60); d.W.updateFlares(1 / 60); for (const f of d.W.flares) if (!seen.has(f)) { seen.add(f); n++; if (f.pos.x > me.pos.x) right++; else left++; } } ok('one press: a salvo of 48 flares to both sides, cooldown 1.5 s', f1 && !f2 && n === 48 && left === 24 && right === 24 && me.flareCdT === 1.5, { n, left, right, cd: me.flareCdT }); for (let i = 0; i < 400; i++) d.W.updateFlares(1 / 60); ok('all burnt out after a while', !d.W.flares.length); }
  { d.W.clear(); put(me, 0, 4000, 0, 0); told = 0; const m = { local: true, alive: true, target: me, def: { ...d.MISSILES.aim120, decoy: 1 }, pos: new V(0, 4000, 2500), prev: new V(), vel: new V(0, 0, -900), t: 3, run: 0, v0: 900, q: new d.Q() }; d.W.missiles.push(m); d.W.updateMissiles(1 / 60, 1); d.W.salvo(me); d.W.updateFlares(1 / 60); for (let i = 0; i < 3; i++) d.W.updateMissiles(1 / 60, 20 + i); ok('fooled by a flare: the player is told', m.target && m.target.flare && told === 1, told); }
  { const res = {}; for (const id of ['aim120', 'aim9m', 'irist', 'r60']) { let n = 0; const N = 300; for (let i = 0; i < N; i++) { d.W.clear(); put(me, 0, 4000, 0, 0); const m = { local: true, alive: true, target: me, def: d.MISSILES[id], pos: new V(0, 4000, 2500), prev: new V(), vel: new V(0, 0, -900), t: 3, run: 0 }; d.W.missiles.push(m); me.salvo = null; d.W.salvo(me); for (let k = 0; k < 70; k++) d.W.updateFlares(1 / 60); if (m.target !== me) n++; } res[id] = [+(n / N).toFixed(2), d.MISSILES[id].decoy]; } ok('chance per salvo as in the table', Object.values(res).every(([a, b]) => Math.abs(a - b) < 0.1), res); }
  return out; }"""


async def net():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS); ctx = await b.new_context(viewport={'width': 420, 'height': 260}); errs = []; P = []
        for n in ('Alpha', 'Bravo'):
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.wait_for_function('window.__df && __df.Env.ready && __df.Net.status === "ready"', timeout=60000)
            await pg.evaluate("""n => { const d = window.__df; d.Main.renderWorld = () => {}; d.UI.renderHangar = () => {}; d.HUD.draw = () => {}; d.Input.apply = () => {}; document.getElementById('nameIn').value = n; document.getElementById('tabOnline').click(); document.getElementById('codeIn').value = 'EVA1'; document.getElementById('codeIn').dispatchEvent(new Event('input')); d.UI.prefs.acJet = 'f16'; d.UI.setEra('jet'); }""", n); await pg.click('#goBtn'); P.append(pg)
        A, B = P
        for pg in P: await pg.wait_for_function('__df.Game.planes.length > 1', timeout=20000)
        for pg in P: await pg.wait_for_function('!__df.HD.gate.length && __df.HD.models[__df.Game.me.def.id] && __df.Main.done', timeout=60000)   # models and cockpit are there: from now on the clocks of both run smoothly
        # Bravo flies away from Alpha; from 1 s after the launch he turns until the missile is at 3 o'clock (or flies on, if told so)
        await B.evaluate("""() => { const d = window.__df, me = d.Game.me, D = Math.PI / 180; window.__hits = 0; window.__told = 0; window.__turn = true; d.Game.damageLocal = (pl, dmg, k, w) => { if (w === 1) window.__hits++; }; const ev = d.AU.evade; d.AU.evade = () => { window.__told++; }; let h = 0, last = performance.now(), seen = 0;
          me.physics = () => { const n = performance.now(), dt = Math.min(0.1, (n - last) / 1000); last = n; me.invUntil = 0; const inc = d.HUD.incoming(me).n; if (inc && !seen) seen = n; if (!d.W.missiles.length) { seen = 0; h = 0; if (Math.abs(me.pos.z) > 500 || Math.abs(me.pos.x) > 500) me.pos.set(0, 4000, 0); } if (seen && n - seen > 1000 && window.__turn) h = Math.min(90, h + 38 * dt); me.vel.set(Math.sin(h * D) * 230, 0, -Math.cos(h * D) * 230); me.pos.addS(me.vel, dt); me.speed = 230; me.q.lookDir(me.vel.clone().norm(), new d.V3(0, 1, 0)); }; }""")
        shoot = """async n => { const d = window.__df, G = d.Game, me = G.me, wait = ms => new Promise(r => setTimeout(r, ms)); me.invUntil = 1e15; me.physics = () => {}; let fired = 0; const T = G.planes.find(p => !p.local);
          for (let i = 0; i < n; i++) { me.mR = 4; me.mslCd = 0; me.wsel = 'rad'; me.pos.copy(T.pos); me.pos.z = 9000; me.vel.set(0, 0, -230); me.speed = 230; me.q.lookDir(new d.V3(0, 0, -1), new d.V3(0, 1, 0)); Object.assign(me.lock, { t: T, p: 1, locked: true, w: me.curW().m }); if (d.W.fire(me, performance.now())) fired++; const t0 = performance.now(); while (d.W.missiles.length && performance.now() - t0 < 9000) await wait(50); await wait(900); } return fired; }"""
        await A.wait_for_timeout(800); n = await A.evaluate(shoot, 4); r = await B.evaluate('[__hits, __told]'); check('online: 4 missiles, Bravo turns abeam', n == 4 and r[0] == 0 and r[1] == 4, {'fired': n, 'hits': r[0], 'shaken off': r[1]})
        await B.evaluate('window.__turn = false; window.__hits = 0'); n = await A.evaluate(shoot, 3); r = await B.evaluate('__hits'); check('online: 3 missiles, Bravo flies straight on', n == 3 and r == 3, {'fired': n, 'hits': r})
        await A.evaluate("() => { const d = window.__df, me = d.Game.me; me.flareCdT = 0; d.W.dropFlares(me, performance.now()); }"); await B.evaluate("() => { window.__fl = 0; const d = window.__df, f = d.W.throwFlare.bind(d.W); d.W.throwFlare = (...a) => { window.__fl++; return f(...a); }; }"); await B.wait_for_timeout(2500); r = await B.evaluate('__fl'); check("online: Bravo sees Alpha's whole salvo", r >= 12, r)
        for e in errs[:5]: check('page error: ' + e, False)
        await b.close()
    print('ALL PASS' if not fails else 'FAILED: ' + '; '.join(fails))


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS); pg = await b.new_page(viewport={'width': 420, 'height': 260}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.add_init_script("localStorage.setItem('skydogfight.v1', JSON.stringify({ quality: 1 }))"); await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000)
        for name, ok, x in await pg.evaluate(JS): check(name, ok, x)
        for e in errs[:5]: check('page error: ' + e, False)
        await b.close()
    print('ALL PASS' if not fails else 'FAILED: ' + '; '.join(fails))
asyncio.run(net() if sys.argv[1:] == ['net'] else main())
raise SystemExit(1 if fails else 0)
