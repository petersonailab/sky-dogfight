"""Helmet sight, free look and the keys that go with them. python3 test/hmstest.py [keys] [lock] [head] [phone]   (no argument: all four)
keys   real key and mouse events: Space = missile, F / left button = gun, right button = look around while the course is kept
lock   every jet and missile: locked by looking at the target up to the limit, not beyond; hits; other rules
head   turning the head without a mouse button while the keys fly: arrow keys, R tapped or held, the mouse; the key G (worked out with the real flight model, 10 s)
phone  helmet button and swipes on the right half of the screen (screenshot: test/shots/hms_phone.png)"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]
URL = 'http://127.0.0.1:8765/test/game.html'
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots'); os.makedirs(SHOTS, exist_ok=True)
fails = []


def check(name, ok, st=None):
    print(('PASS ' if ok else 'FAIL ') + name, json.dumps(st, ensure_ascii=False) if st is not None else '')
    if not ok: fails.append(name)


# drawing is switched off: in software it is far too slow for real key timing. Waiting is done in game time (gw), which runs
# slower than the clock on a busy computer
FLY = """(o) => { const d = window.__df, G = d.Game; d.Main._draw = d.Main._draw || d.Main.renderWorld; d.Main.renderWorld = () => {}; if (!G._up) { G._up = G.update; window.__gt = 0; G.update = function (dt, now) { window.__gt += dt; return G._up(dt, now); }; } d.UI.prefs.pBots = o.bots || 0; d.UI.prefs.pMode = 'ffa'; if (o.ac) { const a = d.AC_BY_ID[o.ac]; d.UI.prefs[a.era === 'prop' ? 'acProp' : 'acJet'] = o.ac; d.UI.setEra(a.era); }
  document.getElementById('tabPractice').click(); document.getElementById('goBtn').click(); G.brains.clear(); const me = G.me; me.pos.set(0, 5000, 0); me.q.ident(); me.vel.set(0, 0, -me.speed); me.invUntil = 0; d.CAM.mode = o.cam || 0; d.CAM.reset(); }"""
STATE = """() => { const d = window.__df, me = d.Game.me, f = me.fwd(new d.V3()), v = d.CAM.vd, D = 57.29578; return { msl: d.W.missiles.length, left: me.mR + me.mI, gun: me.firing, look: d.Input.look.on, hms: !!me.head,
  nose: [Math.atan2(f.x, -f.z) * D, Math.asin(f.y) * D].map(Math.round), view: [Math.atan2(v.x, -v.z) * D, Math.asin(v.y) * D].map(Math.round), lock: me.lock.locked, wsel: me.wsel, alive: me.alive }; }"""


LITE = "localStorage.setItem('skydogfight.v1', JSON.stringify({ quality: 1 }))"   # do not load every detailed model at the start
GW = "async s => { const t = window.__gt + s; while (window.__gt < t) await new Promise(r => setTimeout(r, 10)); }"


async def keys(b):
    pg = await b.new_page(viewport={'width': 900, 'height': 520}); errs = []; await pg.add_init_script(LITE)
    pg.on('pageerror', lambda e: errs.append(str(e)[:300])); await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000)
    await pg.evaluate(FLY, {'ac': 'f16'}); st = lambda: pg.evaluate(STATE); wait = lambda ms: pg.evaluate(GW, ms / 1000); await pg.mouse.move(450, 245); await wait(300)
    s0 = await st(); await pg.keyboard.press('Space'); await wait(250); s = await st(); check('Space fires a missile, not the gun', s['left'] == s0['left'] - 1 and not s['gun'], s)
    await pg.keyboard.down('KeyF'); await wait(250); s = await st(); await pg.keyboard.up('KeyF'); await wait(200); s2 = await st(); check('F fires the gun while held, no missile', s['gun'] and not s2['gun'] and s2['left'] == s['left'], s)
    await pg.mouse.down(); await wait(600); s = await st(); await pg.mouse.up(); await wait(200); check('left button: gun', s['gun'], s); check('mouse is captured after the click', await pg.evaluate('window.__df.Input.locked'))
    # a really captured mouse makes this test browser crawl and send random movements, so from here on the capture is only pretended
    await pg.evaluate("() => { const d = window.__df, I = d.Input; I.requestLock = () => { I.locked = true; }; document.exitPointerLock(); }"); await pg.wait_for_function('window.__df.UI.paused', timeout=20000); check('letting the mouse go opens the menu', True)
    await pg.evaluate("() => { const d = window.__df; d.UI.togglePause(false); d.Input.locked = true; d.Input.syncAim(); window.addEventListener('mousemove', e => { if (e.isTrusted) e.stopImmediatePropagation(); }, true); }")
    MOVE = """async ([dx, dy, n, b]) => { const cv = document.getElementById('gl'); for (let i = 0; i < n; i++) { cv.dispatchEvent(new MouseEvent('mousemove', { movementX: dx / n, movementY: dy / n, buttons: b, bubbles: true })); await new Promise(r => setTimeout(r, 16)); } }"""
    for cam in (0, 1):
        nm = 'cockpit' if cam else 'outside'; await pg.evaluate('c => { const d = window.__df, me = d.Game.me; d.CAM.mode = c; me.q.ident(); me.vel.set(0, 0, -me.speed); me.rate.set(0, 0, 0); d.CAM.reset(); }', cam); await wait(700); s0 = await st()
        await pg.mouse.down(button='right'); await wait(150); s = await st(); check(f'{nm}: right button looks around, no missile', s['look'] and s['hms'] and s['left'] == s0['left'], s)
        await pg.evaluate(MOVE, [400, -120, 12, 2]); await wait(1200); s = await st(); check(f'{nm}: the view turned right and up, the course is kept', 40 < s['view'][0] - s0['view'][0] < 80 and s['view'][1] - s0['view'][1] >= 5 and abs(s['nose'][0] - s0['nose'][0]) <= 2, [s0['view'], s['view'], s0['nose'], s['nose']])
        await pg.mouse.up(button='right'); await wait(1300); s = await st(); check(f'{nm}: released: looking ahead again', not s['look'] and not s['hms'] and abs(s['view'][0] - s['nose'][0]) <= 4, [s['view'], s['nose']])
    # keys pressed while dead or in the menu are forgotten
    left = await pg.evaluate("() => { const d = window.__df, me = d.Game.me; me.mR = 4; me.mI = 2; d.W.clear(); d.Game.killLocal(me, null, 2, performance.now()); return me.mR + me.mI; }"); await wait(300); await pg.keyboard.press('Space'); await pg.keyboard.press('KeyE')
    await pg.evaluate("() => { const d = window.__df; d.Game.me.respawnAt = 0; d.Game.spawnLocal(d.Game.me, performance.now()); }"); await wait(400); s = await st(); check('Space pressed while shot down does not fire after the respawn', s['alive'] and s['msl'] == 0 and s['left'] == left, s)
    await pg.mouse.down(button='right'); await wait(150); on = (await st())['look']; await pg.evaluate('window.__df.UI.togglePause(true)'); await pg.wait_for_timeout(200); s = await st(); await pg.keyboard.press('Space'); await pg.mouse.up(button='right'); await pg.evaluate('window.__df.UI.togglePause(false)'); await wait(300); s2 = await st(); check('menu: view goes back, Space there fires nothing', on and not s['look'] and not s2['look'] and s2['left'] == left, s2)
    await pg.evaluate("() => { const d = window.__df; d.CAM.mode = 0; d.Input.syncAim(); }"); await wait(300); await pg.mouse.down(button='right'); await pg.evaluate(MOVE, [500, 0, 6, 2]); await wait(200); await pg.evaluate("() => { const d = window.__df; d.Game.spawnLocal(d.Game.me, performance.now()); }"); await wait(250); s = await st(); await pg.mouse.up(button='right'); check('new aircraft while the right button is held: starts looking ahead', s['look'] and abs((s['view'][0] - s['nose'][0] + 180) % 360 - 180) <= 6, [s['view'], s['nose']]); await wait(700)
    # R: the head turns to the nearest enemy and follows it, also with the keyboard-only controls, while S pulls up
    await pg.evaluate("() => { const d = window.__df, G = d.Game; d.Input.scheme = 'keys'; d.Input.locked = false; G.setRules({ bots: 1 }, performance.now()); G.brains.clear(); const b = G.bots[0], me = G.me; me.q.ident(); me.vel.set(0, 0, -me.speed); b.pos.set(me.pos.x + 1200, me.pos.y + 700, me.pos.z - 1300); b.q.copy(me.q); b.vel.copy(me.vel); b.speed = me.speed; b.invUntil = 0; me.wsel = 'ir'; d.CAM.reset(); }")
    if await pg.evaluate('window.__df.UI.paused'): await pg.evaluate('window.__df.UI.togglePause(false)')
    ANG = "() => { const d = window.__df, me = d.Game.me, t = d.Game.bots[0]; return Math.round(Math.acos(new d.V3().subV(t.pos, me.pos).norm().dot(d.CAM.vd)) * 57.3); }"
    a0 = await pg.evaluate(ANG); await pg.keyboard.down('KeyR'); await wait(700); a1 = await pg.evaluate(ANG); await pg.keyboard.down('KeyS'); await wait(700); a2 = await pg.evaluate(ANG); s = await st(); await pg.keyboard.up('KeyS'); check('R: the head turns to the enemy and stays on it while pulling up', a0 > 30 and a1 <= 4 and a2 <= 4 and s['nose'][1] > 10, [a0, a1, a2, s['nose']])
    await wait(900); s = await st(); check('R: locked by looking', s['lock'], s); await pg.keyboard.up('KeyR'); await wait(900); s = await st(); check('R released: the view returns, the lock is kept', not s['look'] and s['lock'], s)
    await pg.evaluate("() => { const d = window.__df, me = d.Game.me, b = d.Game.bots[0], f = me.fwd(new d.V3()); b.pos.copy(me.pos).addS(f, -3000); }"); await wait(1000); a = (await st())['lock']; await wait(1800); s = await st(); check('... for two more seconds once the enemy is behind', a and not s['lock'], [a, s['lock']])
    for e in errs[:5]: check('page error: ' + e, False)
    await pg.close()


LOCK = r"""async () => { const d = window.__df, G = d.Game, V = d.V3, D = Math.PI / 180, out = [], ok = (n, v, x) => out.push([n, !!v, x]); d.Main.frame = () => {}; G.start('practice', { mode: 'ffa', lim: 99, era: 'jet', bots: 2, diff: 1 }); const me = G.me, [b, c] = G.bots; G.brains.clear();
  let hit = null; G.damageLocal = (pl, dmg, k, w) => { if (w === 1) hit = pl; }; for (const p of [me, b, c]) p.physics = () => {}; const at = (p, az, el, R) => { p.alive = true; p.wreck = null; p.invUntil = 0; p.pos.set(Math.sin(az * D) * Math.cos(el * D) * R, 4000 + Math.sin(el * D) * R, -Math.cos(az * D) * Math.cos(el * D) * R); p.vel.set(0, 0, -200); };
  const dir = p => new V().subV(p.pos, me.pos).norm(), far = p => at(p, 170, 0, 9000), run = (s, eyes) => { for (let t = 0; t < s; t += 1 / 60) { me.hms = eyes ? (eyes === true ? dir(b) : eyes) : null; d.W.updateLock(me, 1 / 60, 0); } };
  const set = (ac, sel) => { d.W.clear(); me.setAircraft(d.AC_BY_ID[ac]); me.pos.set(0, 4000, 0); me.q.ident(); me.speed = 230; me.vel.set(0, 0, -230); me.alive = true; me.mI = me.def.wI ? me.def.wI.n : 0; me.mR = me.def.wR ? me.def.wR.n : 0; me.mslCd = 0; me.wsel = sel; me.hms = me.gaze = null; d.W.unlock(me.lock); me.lock.w = null; far(b); far(c); };
  for (const a of d.AC_DEFS.filter(x => x.era === 'jet')) for (const [w, sel] of [[a.wR, 'rad'], [a.wI, 'ir']]) { if (!w) continue; const M = w.m, lim = Math.round(d.W.hmsLimit({ perf: a.perf }, M) / D), R = Math.min(4300, M.range * 0.9), r = {};
    r.inside = [-1, 1].every(s => { set(a.id, sel); at(b, s * (lim - 2), 0, R); run(2.2, true); return me.lock.locked && me.lock.t === b; }); r.up = (set(a.id, sel), at(b, 0, lim - 2, R), run(2.2, true), me.lock.locked); r.beyond = (set(a.id, sel), at(b, lim + 4, 0, R), run(2.5, true), !me.lock.t); r.noseOnly = (set(a.id, sel), at(b, Math.max(lim - 2, 28), 0, R), run(2.5, null), !me.lock.t);
    r.time = (() => { set(a.id, sel); at(b, lim - 3, 0, R); let t = 0; while (!me.lock.locked && t < 4) { run(1 / 60, true); t += 1 / 60; } return t; })(); r.want = d.lockTime(M, R) * d.SEEK.quick; hit = null; const ms = d.W.fire(me, 0); for (let i = 0; i < 1000 && !hit && d.W.missiles.length; i++) { b.pos.addS(b.vel, 1 / 60); d.W.updateMissiles(1 / 60, i * 16.7); } r.hit = hit === b;
    ok(a.id + ' ' + M.short + ' ±' + lim + '°', r.inside && r.up && r.beyond && r.noseOnly && Math.abs(r.time - r.want) < 0.06 && ms.target === b && r.hit, Object.fromEntries(Object.entries(r).filter(([k, v]) => v === false || k === 'time').map(([k, v]) => [k, typeof v === 'number' ? +v.toFixed(2) : v]))); }
  set('f16', 'ir'); at(b, 0, 0, 2000); run(2, null); let ms = d.W.fire(me, 0); ok('ordinary lock along the nose', me.lock.t === b && ms.target === b);
  set('typhoon', 'rad'); at(b, 0, 0, 6000); run(1.7, null); at(b, 30, 0, 6000); run(0.2, null); ms = d.W.fire(me, 0); ok('nose lock held 30 degrees off (Meteor)', ms.target === b);
  { // a target in a hard turn that keeps changing direction, no flares; also at 10 pictures per second. Radar missiles turn with 11 to 50 G only (the user's table): from 500 m they may miss, and the old R-3R (11 G) from anywhere
    const fly = (ac, sel, R, az, fps) => { set(ac, sel); at(b, az, 5, R); run(2.2, true); if (!me.lock.locked) return -1; hit = null; d.W.fire(me, 0); let h = 1, sgn = 1, t = 0; const dt = 1 / fps; for (let i = 0; i < 14 * fps && !hit && d.W.missiles.length; i++) { t += dt; if (t > 1.1) { t = 0; sgn = -sgn; } h += sgn * 0.7 * dt; b.vel.set(Math.sin(h) * 210, Math.sin(h * 1.7) * 90, -Math.cos(h) * 210); b.pos.addS(b.vel, dt); d.W.updateMissiles(dt, i * 1000 * dt); } return hit === b ? 1 : 0; };
    for (const fps of [60, 10]) { let n = 0, s = 0, no = 0; const bad = []; for (const a of d.AC_DEFS.filter(x => x.era === 'jet')) for (const [w, sel] of [[a.wR, 'rad'], [a.wI, 'ir']]) if (w) for (const R of [500, 1200, w.m.range * 0.85]) for (const az of [0, -28]) { const q = fly(a.id, sel, R, az, fps); if (q < 0) continue; n++; s += q; if (!q) { bad.push(a.id + ' ' + w.m.short + ' ' + Math.round(R) + 'm ' + az); if ((sel === 'ir' || R > 500) && w.m.id !== 'r3r') no++; } } ok(`missiles catch a hard-turning target at ${fps} pictures/s`, !no && s >= n * 0.9, [s + '/' + n].concat(bad.slice(0, 9))); } }
  set('f16', 'ir'); at(b, 40, 0, 2000); run(1.6, true); run(6, null); const k1 = me.lock.locked; at(b, 60, 0, 2000); run(1.5, null); const k2 = me.lock.locked; run(1, null); ok('looking away: the lock lasts as long as the seeker can turn to the target, and 2 s more', k1 && k2 && !me.lock.t);
  set('f16', 'ir'); at(b, 40, 0, 2000); at(c, -40, 0, 2000); run(1.6, true); const first = me.lock.t === b && me.lock.locked; run(0.45, dir(c)); ok('looking at another enemy: the lock changes over at once', first && me.lock.locked && me.lock.t === c);
  set('f16', 'ir'); at(b, 0, 0, 2000); at(c, -40, 0, 2000); run(1.6, null); run(0.6, dir(c)); ok('... also away from an enemy straight ahead', me.lock.t === c);
  set('f16', 'ir'); at(b, 45, 0, 4600); const blind = d.W.detects(me, b); me.hms = dir(b); const sees = d.W.detects(me, b); at(b, 45, 0, 5400); me.hms = dir(b); ok('an aircraft within 5 km shows up when looked at', !blind && sees && !d.W.detects(me, b));
  set('f16', 'ir'); at(b, 40, 0, 2000); b.team = me.team = 1; run(2, true); ok('team mates are never locked', !me.lock.t); b.team = me.team = 0;
  { // with the button held the view goes exactly where the hand moves it: no magnet, the lock is kept all the same
    const I = d.Input, S = I.look, L = n => { for (let i = 0; i < n; i++) { d.W.updateLock(me, 1 / 60, 0); I.updateLook(me, 1 / 60); } }, off = () => d.W.offAngle(me, b, S.dir) / D; d.CAM.mode = 0; d.UI.paused = false; I.dev = 'mouse'; set('typhoon', 'rad'); at(b, 0, 0, 6000); d.CAM.vd.copy(dir(b)); I.rmb = true; L(30); const on = me.lock.locked && me.lock.hms;
    const q = [3, 8, 20].map(a => { S.dir.copy(dir(b)).rot(new d.Q().axisAngle(0, 1, 0, a * D)); L(90); return +off().toFixed(2); }); I.rmb = false; L(1); ok('free look: the view stays exactly where it was moved to, nothing pulls it to the target; the lock is kept', on && q.every((v, i) => Math.abs(v - [3, 8, 20][i]) < 0.05) && me.lock.t === b && me.lock.locked, q); }
  ok('AI pilots do not use the helmet sight', G.bots.every(p => !p.hms)); return out; }"""


async def lock(b):
    pg = await b.new_page(viewport={'width': 400, 'height': 240}); await pg.add_init_script(LITE); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300])); await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000)
    for name, ok, x in await pg.evaluate(LOCK): check(name, ok, x)
    await pg.close(); pg = await b.new_page(viewport={'width': 900, 'height': 520}); pg.on('pageerror', lambda e: errs.append(str(e)[:300])); await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000)
    await pg.evaluate(FLY, {'ac': 'spit', 'bots': 1, 'cam': 1}); await pg.evaluate("() => { const d = window.__df, me = d.Game.me, b = d.Game.bots[0]; b.pos.set(900, 5200, -700); b.q.ident(); b.vel.set(0, 0, -120); b.invUntil = 0; d.Input.setHms(true); }"); await pg.evaluate(GW, 0.9)
    s = await pg.evaluate("() => { const d = window.__df, me = d.Game.me; return { look: d.Input.look.on, follows: d.Input.look.tgt === d.Game.bots[0], lock: !!me.lock.t }; }"); check('piston fighter: free look follows an enemy, nothing to lock', s['look'] and s['follows'] and not s['lock'], s)
    for e in errs[:5]: check('page error: ' + e, False)
    await pg.close()


HEAD = r"""() => { const d = window.__df, G = d.Game, V = d.V3, I = d.Input, C = d.CAM, S = I.look, UI = d.UI, W = d.W, D = 180 / Math.PI, out = [], ok = (n, v, x) => out.push([n, !!v, x]); d.Main.frame = () => {}; G.start('practice', { mode: 'ffa', lim: 99, era: 'jet', bots: 2, diff: 1 }); const me = G.me, [b, c] = G.bots, L = me.lock; G.brains.clear(); G.damageLocal = () => {}; let now = performance.now() + 9000, at = null; b.physics = c.physics = () => {};
  const cv = document.getElementById('gl'), press = k => window.dispatchEvent(new KeyboardEvent('keydown', { code: k, bubbles: true })), lift = k => window.dispatchEvent(new KeyboardEvent('keyup', { code: k, bubbles: true })), mouse = (x, y = 0) => cv.dispatchEvent(new MouseEvent('mousemove', { movementX: Math.round(x / D / 0.0021), movementY: Math.round(-y / D / 0.0021), bubbles: true }));
  const ang = (p, q) => Math.acos(Math.min(1, Math.max(-1, p.dot(q)))) * D, az = v => Math.atan2(v.x, -v.z) * D, nose = () => me.fwd(new V()), to = p => p.pos.clone().sub(me.pos).norm(), off = p => +ang(C.vd, to(p)).toFixed(1), wrap = a => ((a + 540) % 360) - 180;
  // o: scheme, view (1: cockpit), ac, foes: [degrees right, up, metres] of the two others, as seen at the start; they fly along on a straight course
  const start = (o = {}) => { for (const k of Object.keys(I.keys)) lift(k); W.clear(); me.setAircraft(d.AC_BY_ID[o.ac || 'f16']); me.alive = true; me.wreck = null; me.pos.set(0, 5000, 0); me.q.ident(); me.speed = 230; me.vel.set(0, 0, -230); me.rate.set(0, 0, 0); me.mI = me.def.wI ? me.def.wI.n : 0; me.mR = me.def.wR ? me.def.wR.n : 0; me.mslCd = 0; me.wsel = 'ir'; me.invUntil = 0; W.unlock(L); L.w = null; me.hms = me.gaze = null; me.head = false;
    UI.paused = false; UI.prefs.kmode = o.kmode || 'easy'; UI.prefs.karr = !!o.karr; UI.prefs.scheme = I.scheme = o.scheme || 'keys'; I.dev = o.scheme || 'keys'; I.locked = true; I.rmb = false; I.rest(); I.edge = Object.create(null); S.on = S.key = false; S.idle = 9; C.mode = o.view || 0; C.reset(); I.syncAim(); [b, c].forEach((p, i) => { const f = (o.foes || [])[i] || [170, 0, 40000]; p.alive = true; p.wreck = null; p.invUntil = 0; p.q.ident(); p.vel.set(0, 0, -230); const x = f[0] / D, e = f[1] / D; p.pos.set(Math.sin(x) * Math.cos(e) * f[2], 5000 + Math.sin(e) * f[2], -Math.cos(x) * Math.cos(e) * f[2]); }); run(0.3); };
  const run = (secs, fps = 60, each) => { const dt = 1 / fps; let most = 0; for (let i = 0, n = Math.round(secs * fps); i < n; i++) { now += dt * 1000; if (each) each(i * dt); const v = C.vd.clone(); I.apply(me, dt, now); const k = Math.max(1, Math.ceil(dt / 0.02)); for (let j = 0; j < k; j++) me.physics(dt / k); for (const p of [b, c]) p.pos.addS(p.vel, dt); W.updateLock(me, dt, now); I.updateLook(me, dt); C.update(dt, now); most = Math.max(most, ang(C.vd, v)); } return most; }, hold = (k, secs, fps, each) => { press(k); const m = run(secs, fps, each); lift(k); return m; };
  for (const view of [0, 1]) { const nm = view ? 'cockpit: ' : ''; start({ view }); hold('ArrowRight', 0.6); const v1 = az(C.vd), n1 = az(nose()), on1 = S.on && me.head && !!me.hms; run(1.4); const v2 = az(C.vd), still = S.on; run(1.6); ok(nm + 'arrow key: the head turns, the course is kept; with nobody to look at it turns back by itself', v1 > 25 && v1 < 75 && Math.abs(n1) < 0.5 && on1 && still && Math.abs(v2 - v1) < 6 && !S.on && ang(C.vd, nose()) < 4 && !me.head, [v1, n1, v2, ang(C.vd, nose())].map(v => +v.toFixed(1))); }
  { const q = [20, 60, 144].map(f => { start(); hold('ArrowLeft', 0.6, f); return +az(C.vd).toFixed(1); }); start(); hold('ArrowRight', 0.05); run(0.2); const tap = +az(C.vd).toFixed(1); start(); hold('ArrowUp', 0.5); const up = Math.asin(C.vd.y) * D; ok('... the same at every frame rate; a tap is a few degrees; up is up', Math.max(...q) - Math.min(...q) < 4 && q[0] < -25 && tap > 1 && tap < 7 && up > 18, [q, tap, up.toFixed(1)]); }
  { start({ foes: [[40, 4, 2500]] }); hold('ArrowRight', 1.5); const got = L.locked && L.t === b, on = off(b); run(3); const stay = off(b); hold('KeyS', 0.8); const pull = off(b), n = Math.asin(nose().y) * D; hold('KeyD', 1); const turn = off(b); ok('arrow key: the head stops at an enemy, locked; it goes with them while the aircraft climbs and turns', got && on < 4 && stay < 2 && pull < 2 && turn < 2 && n > 12 && L.locked, [on, stay, pull, turn, Math.round(n)]);
    run(0.5); const a0 = az(C.vd); press('Space'); lift('Space'); I.apply(me, 1 / 60, now); const m = W.fire(me, now); ok('... and the missile goes there', m && m.target === b, m && m.def && m.def.short); hold('ArrowRight', 0.7); ok('... pressed again: the head goes on, away from them', off(b) > 12, off(b)); }
  { start({ ac: 'su27', foes: [[40, 0, 2500], [62, 0, 2600]] }); hold('ArrowRight', 1.4); const one = L.t === b && L.locked && S.on; run(0.1); hold('ArrowRight', 1.4); ok('... on to the next enemy', one && L.t === c && L.locked && off(c) < 4, [one, off(c)]); }
  { start({ foes: [[38, 10, 2500], [-60, 0, 4000]] }); hold('KeyR', 0.1); run(0.7); const on = off(b), lk = L.t === b && L.locked; hold('KeyS', 0.7); const pull = off(b); run(4); const long = off(b) < 2 && S.on; hold('KeyR', 0.1); run(0.8); const ahead = ang(C.vd, nose()); hold('KeyR', 0.8); const h = off(b); run(0.7); const back = ang(C.vd, nose()); ok('R tapped: looks at the nearest enemy and stays on them, locked; tapped again: ahead. R held: as long as it is held', on < 2 && lk && pull < 2 && long && ahead < 4 && !S.on && h < 2 && back < 4, [on, lk, pull, long, +ahead.toFixed(1), h, +back.toFixed(1)]); }
  { start({ foes: [[32, 3, 2600]] }); let v0 = az(C.vd); for (let i = 0; i < 8; i++) { mouse(4, 0.6); run(1 / 60); } const v1 = az(C.vd) - v0, n1 = az(nose()); run(0.3); const lk = L.locked && L.t === b; hold('KeyA', 0.7); const n2 = az(nose()); ok('keys only, mouse: turns the head at once, no button; locked; A and D go on flying', Math.abs(v1 - 32) < 3 && Math.abs(n1) < 0.5 && lk && n2 < -8 && off(b) < 9 && I.dev === 'keys', [v1, n1, n2, off(b)].map(v => +v.toFixed(1)));
    start(); for (let i = 0; i < 8; i++) { mouse(5); run(1 / 60); } run(1); const w = S.on; run(1.9); ok('... and back ahead by itself when there is nobody', w && !S.on && ang(C.vd, nose()) < 4); start(); for (let i = 0; i < 20; i++) { if (i % 10 === 0) mouse(0.25); run(1 / 60); } ok('... a nudge of the table is not enough', !S.on); }
  { start({ scheme: 'mouse', foes: [[35, 0, 2600]] }); press('KeyA'); run(0.4); const m = I.dev; for (let i = 0; i < 8; i++) { mouse(5); run(1 / 60); } const looks = S.on && I.dev === 'keys'; lift('KeyA'); run(0.2); const v0 = C.vd.clone(); mouse(3); run(1 / 60); mouse(1); run(1 / 60); const jump = ang(C.vd, v0); ok('mouse to aim with: while A is held the mouse looks around; let go, it steers again from there, without a jump', m === 'keys' && looks && I.dev === 'mouse' && !S.on && jump < 9, [m, looks, I.dev, S.on, +jump.toFixed(1)]); }
  { start({ scheme: 'mouse' }); const said = []; const T = UI.toast; UI.toast = (...a) => said.push(a[0]); press('KeyG'); lift('KeyG'); const k = [I.scheme, UI.prefs.scheme]; run(0.2); const fly = I.dev; press('KeyG'); lift('KeyG'); run(0.1); UI.toast = T; ok('G changes between mouse and keys in the air, and says so', k[0] === 'keys' && k[1] === 'keys' && fly === 'keys' && I.scheme === 'mouse' && said.length === 2, said); }
  { start({ karr: true }); hold('ArrowRight', 1); const a1 = az(nose()), q = S.on; start({ kmode: 'old' }); hold('ArrowRight', 0.4); const r = me.right(new V()).y; ok('set to fly with the arrow keys as well: they turn the aircraft, not the head', a1 > 6 && !q && r < -0.4 && !S.on, [+a1.toFixed(1), q, +r.toFixed(2)]); }
  { start({ foes: [[70, 0, 2500]] }); hold('KeyR', 0.1); run(0.5); const on = S.on; me.alive = false; I.rest(); I.updateLook(me, 1 / 60); const gone = !S.on; me.alive = true; run(0.5); ok('shot down while looking around: the next aircraft starts looking ahead', on && gone && !S.on); start({ foes: [[70, 0, 2500]] }); hold('ArrowRight', 0.4); UI.paused = true; I.rest(); I.updateLook(me, 1 / 60); const m = !S.on; UI.paused = false; ok('... the same after the menu', m); }
  { start({ ac: 'spit', foes: [[45, 0, 1500]] }); hold('ArrowRight', 0.5); run(1); ok('piston fighter: the head follows whoever is in the middle, nothing to lock', S.on && off(b) < 3 && !L.t, [S.on, off(b)]); }
  { // the view never jumps, whatever is pressed (600 degrees a second are 10 in a picture)
    let seed = 5, worst = 0; const R = () => (seed = seed * 16807 % 2147483647) / 2147483647, ks = ['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'KeyA', 'KeyD', 'KeyS', 'KeyW', 'KeyR', 'KeyT', 'KeyG']; for (let n = 0; n < 6; n++) { start({ foes: [[40, 5, 2500], [-70, 10, 3500]], view: n % 2 }); for (let i = 0; i < 60; i++) { const k = ks[Math.floor(R() * ks.length)]; if (I.keys[k]) lift(k); else press(k); if (R() < 0.3) mouse(R() * 4 - 2, R() * 2 - 1); worst = Math.max(worst, run(0.05 + R() * 0.25)); if (!isFinite(C.vd.x + me.pos.x + S.dir.x)) worst = 999; } } ok('any keys in any order: no jump of the view, no broken numbers', worst < 15, +worst.toFixed(1)); for (const k of ks) lift(k); }
  return out; }"""


async def head(b):
    pg = await b.new_page(viewport={'width': 400, 'height': 240}); await pg.add_init_script(LITE); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300])); await pg.goto(URL + '?lowpoly'); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000)
    for name, ok, x in await pg.evaluate(HEAD): check(name, ok, x)
    for e in errs[:5]: check('page error: ' + e, False)
    await pg.close()


async def phone(b):
    ctx = await b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True); await ctx.add_init_script('window.__PHONES__ = true'); pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.volReady', timeout=60000); await pg.evaluate(FLY, {'ac': 'su27', 'bots': 1}); wait = lambda ms: pg.evaluate(GW, ms / 1000)
    PUT = "() => { const d = window.__df, me = d.Game.me, b = d.Game.bots[0]; b.q.ident(); b.vel.copy(me.vel); b.speed = me.speed; b.invUntil = 0; me.wsel = 'ir'; b.pos.set(me.pos.x - 1300, me.pos.y + 250, me.pos.z - 1000); d.Input.syncAim(); }"
    await pg.evaluate(PUT); st = lambda: pg.evaluate("() => { const d = window.__df, me = d.Game.me; return { look: d.Input.look.on, tgt: !!d.Input.look.tgt, act: document.getElementById('tHms').classList.contains('act'), lock: me.lock.locked, off: me.hms ? Math.round(Math.acos(me.hms.dot(me.fwd(new d.V3()))) * 57.3) : -1, left: me.mI, roll: +me.ctrl.roll.toFixed(2) }; }")
    await pg.tap('#tHms'); await pg.wait_for_function('window.__df.Game.me.lock.locked', timeout=30000); s = await st(); check('helmet button: looks at the enemy and locks it', s['look'] and s['act'] and s['tgt'] and s['lock'] and 40 < s['off'] < 62, s)
    await pg.evaluate("async () => { const d = window.__df, M = d.Main; M.renderWorld = M._draw; const n = d.R.frame + 4; while (d.R.frame < n) await new Promise(r => setTimeout(r, 20)); M._f = M.frame; M.frame = () => {}; }"); await pg.screenshot(path=os.path.join(SHOTS, 'hms_phone.png'), timeout=60000); await pg.evaluate("() => { const M = window.__df.Main; M.frame = M._f; M.last = performance.now(); M.renderWorld = () => {}; M.frame(); }")
    await pg.tap('#tMsl'); await wait(500); s = await st(); check('missile button fires at it', s['left'] == 3, s)
    await pg.tap('#tHms'); await wait(500); s = await st(); check('helmet button again: looks ahead', not s['look'] and not s['act'], s)
    # a swipe on the free part of the right half
    await pg.evaluate("() => { window.__df.Game.bots[0].pos.y += 60000; window.__df.Game.me.lock.t = null; }"); cdp = await ctx.new_cdp_session(pg); touch = lambda typ, pts: cdp.send('Input.dispatchTouchEvent', {'type': typ, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in pts.items()]})
    await touch('touchStart', {1: (520, 130)}); await wait(60); s = await st(); check('touching alone does not move the view', not s['look'], s)
    for i in range(1, 11): await touch('touchMove', {1: (520 + 14 * i, 130)}); await pg.wait_for_timeout(20)
    s = await st(); check('swipe turns the head', s['look'] and 25 < s['off'] < 60, s); await touch('touchEnd', {}); await wait(500); s = await st(); w = s['look']; await wait(1400); s = await st(); check('after the swipe the view waits a moment, then looks ahead', w and not s['look'], s)
    # stick and look at the same time (the emulator does not always tell two fingers apart, so these are sent as events)
    two = await pg.evaluate(r"""async () => { const d = window.__df, S = d.Input.stick, A = document.getElementById('stickArea'), L = document.getElementById('lookArea'), T = (id, el, x, y) => new Touch({ identifier: id, target: el, clientX: x, clientY: y }), fire = (el, type, ch, all) => el.dispatchEvent(new TouchEvent(type, { changedTouches: ch, touches: all, bubbles: true, cancelable: true })), wait = ms => new Promise(r => setTimeout(r, ms));
      let s = T(3, A, 200, 250), l = T(9, L, 600, 150); fire(A, 'touchstart', [s], [s]); fire(L, 'touchstart', [l], [s, l]); for (let i = 1; i <= 8; i++) { s = T(3, A, 200 + 7 * i, 250); l = T(9, L, 600 - 14 * i, 150); fire(A, 'touchmove', [s], [s, l]); fire(L, 'touchmove', [l], [s, l]); await wait(16); } await wait(200);
      const both = S.x > 50 && d.Game.me.ctrl.roll > 0.5 && d.Input.look.on; fire(L, 'touchend', [l], [s]); await wait(60); const one = S.on && S.id === 3 && !d.Input.drag.on; fire(A, 'touchend', [s], []); await wait(60); return [both, one && !S.on]; }"""); check('stick and look with two thumbs', two[0]); check('each finger releases only its own control', two[1])
    for e in errs[:5]: check('page error: ' + e, False)
    await ctx.close()


async def main():
    want = sys.argv[1:] or ['keys', 'lock', 'head', 'phone']
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        for w in want: await {'keys': keys, 'lock': lock, 'head': head, 'phone': phone}[w](b)
        await b.close()
    print('ALL PASS' if not fails else 'FAILED: ' + '; '.join(fails))
asyncio.run(main())
raise SystemExit(1 if fails else 0)
