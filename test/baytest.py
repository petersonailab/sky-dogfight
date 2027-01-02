"""The weapon bays of the F-22 (needs the server on port 8765).
python3 test/baytest.py                     the rules: which bay opens, when the missile leaves, when the doors close, being shot down meanwhile ...
python3 test/baytest.py net                 two players in one room: the doors and the missile as the other one sees them
python3 test/baytest.py cam                 the small picture of the open bay on the HUD: when it is there, the switch in the settings, WebGL errors
python3 test/baytest.py shots [rad|ir] [below|side|fly|cockpit] [quality 1-4]   pictures of one launch -> test/shots/bay_<kind>_<view>.png"""
import asyncio, io, json, os, sys
from playwright.async_api import async_playwright
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]
URL = 'http://127.0.0.1:8765/test/game.html'; SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots'); os.makedirs(SHOTS, exist_ok=True)
fails = []


def check(name, ok, st=None):
    print(('PASS ' if ok else 'FAIL ') + name, json.dumps(st, ensure_ascii=False) if st is not None else '')
    if not ok: fails.append(name)


RULES = r"""async () => { const d = window.__df, G = d.Game, V = d.V3, B = d.BAY, out = [], ok = (n, v, x) => out.push([n, !!v, x]); d.Main.frame = () => {}; d.UI.banner = () => {}; const snd = []; for (const k of ['bay', 'launch']) { const f = d.AU[k].bind(d.AU); d.AU[k] = (...a) => { snd.push(k); return f(...a); }; }
  G.start('practice', { mode: 'ffa', lim: 99, era: 'jet', bots: 1, diff: 1 }); const me = G.me, b = G.bots[0]; G.brains.clear(); let hits = 0; G.damageLocal = (p, dmg, k, w) => { if (w === 1) hits++; }; for (const p of [me, b]) p.physics = () => {}; const dt = 1 / 60; let now = 0;
  const wait = f => new Promise(r => { const t = Date.now(), q = () => (f() || Date.now() - t > 25000 ? r() : setTimeout(q, 30)); q(); }); d.HD.want('f22', true); await wait(() => { d.HD.pulse(); return d.HD.models.f22 && d.HD.models.missiles; }); const hd = d.HD.models.f22; ok('the detailed model with its bays is there', hd && hd.bones.filter(x => x && x.kind === 'door').length === 8, hd && hd.bones.length);
  const put = (p, x, y, z, sp = 230) => { p.alive = true; p.wreck = null; p.invUntil = 0; p.pos.set(x, y, z); p.vel.set(0, 0, -sp); p.q.ident(); p.speed = sp; };
  const ready = (ac = 'f22') => { d.W.clear(); me.setAircraft(d.AC_BY_ID[ac]); me.bay.fill(0); me.bayT.fill(0); put(me, 0, 4000, 0); put(b, 0, 4000, -6000); me.mR = me.def.wR ? me.def.wR.n : 0; me.mI = me.def.wI ? me.def.wI.n : 0; me.mslCd = 0; snd.length = 0; hits = 0; step(2); };
  const step = (n, f) => { for (let i = 0; i < n; i++) { now += 1000 * dt; me.mslCd = Math.max(0, me.mslCd - dt); for (const p of [me, b]) { p.pos.addS(p.vel, dt); p.visual(dt, now); } d.W.updateMissiles(dt, now); if (f) f(i); } };
  const fire = sel => { me.wsel = sel; const w = me.curW().m; Object.assign(me.lock, { t: b, p: 1, locked: true, w, hms: false, keep: 0 }); return d.W.fire(me, now); };
  const local = m => { const p = new V().subV(m.pos, me.pos).irot(me.q); return [p.x, p.y, p.z].map(x => +x.toFixed(2)); };
  // one launch from every place, in the order of the loadout
  for (const [sel, n] of [['rad', 6], ['ir', 2]]) { ready(); const got = []; for (let i = 0; i < n; i++) { me.mslCd = 0; const m = fire(sel), at = (sel === 'ir' ? hd.vm.pylI : hd.vm.pylR)[i], bay = (sel === 'ir' ? 2 : 0) + (at[0] > 0 ? 1 : 0); let inside = 0, open = 0, out = -1; step(240, k => { if (m.t < 0) { inside++; if (Math.hypot(...local(m).map((v, j) => v - at[j])) > 0.6) inside = -99; } else if (out < 0) { out = k; open = me.bay[bay]; } }); got.push({ bay, out: +((out + 1) * dt).toFixed(2), open: +open.toFixed(2), others: +Math.max(...me.bay).toFixed(2), kept: inside > 0 }); }
    ok(`${sel}: ${n} launches, each from its own bay, doors fully open when it leaves, closed again after 4 s`, got.every((g, i) => g.bay === (sel === 'ir' ? 2 : 0) + i % 2 && Math.abs(g.out - B.out) < 0.03 && g.open > 0.98 && g.others === 0 && g.kept), got); }
  // the course of one launch
  ready(); { const m = fire('rad'), log = []; let first = null, shut = null, peak = 0; const y = []; step(150, k => { const t = (k + 1) * dt; peak = Math.max(peak, me.bay[0]); if (first === null && me.bay[0] >= 0.999) first = +t.toFixed(2); if (first !== null && shut === null && me.bay[0] <= 0) shut = +t.toFixed(2); if (k % 6 === 5 && k < 60) log.push([+t.toFixed(1), +me.bay[0].toFixed(2), ...local(m)]); }); ok('only the left half of the main bay opens; the timing', me.bay[1] === 0 && me.bay[2] === 0 && first < B.out && shut > B.out + B.stay && shut < B.out + B.stay + B.shut + 0.05, { open: first, closed: shut, log }); ok('sound: doors at the trigger, launch when it leaves', snd.join() === 'bay,launch', snd); }
  ready(); { fire('rad'); step(31); const m2 = fire('rad'); let min = 1; step(30, () => { min = Math.min(min, me.bay[0]); }); ok('two in a row: left, then right', m2 && m2.bay === 1 && me.bay[0] > 0.9 && me.bay[1] > 0.9, me.bay.map(v => +v.toFixed(2))); }
  ready(); { fire('rad'); step(31); fire('rad'); step(31); fire('rad'); let min = 1; step(20, () => { min = Math.min(min, me.bay[0]); }); ok('the third one comes from the left again: its doors have stayed open', min > 0.99, +min.toFixed(2)); }
  // they reach their target like any other, straight ahead as well as after a turn of the aircraft while the doors open
  for (const sel of ['rad', 'ir']) { ready(); put(b, 0, 4000, sel === 'ir' ? -2500 : -6000); const m = fire(sel); step(20); me.q.axisAngle(0, 1, 0, 0.5); let near = 1e9; step(600, () => { near = Math.min(near, m.pos.dist(b.pos)); }); ok(`${sel}: hits, although the aircraft turned while the doors were opening`, hits === 1, { hits, near: Math.round(near) }); }
  ready(); { const m = fire('rad'); step(8); me.alive = false; step(3); ok('shot down while the doors open: the missile is gone too', !d.W.missiles.length && !m.alive, d.W.missiles.length); me.alive = true; }
  ready(); { const m = fire('rad'); step(5); const inc = m.t < 0, far = d.HUD.incoming(b).n; step(60); ok('nobody is warned before it has left', inc && far === 0, { before: far, after: d.HUD.incoming(b).n }); }
  ready(); { fire('rad'); step(12); const was = me.bay[0]; me.spawn(new V(0, 4000, 0), new d.Q(), now); ok('respawn: everything closed', was > 0 && me.bay.every(v => v === 0), +was.toFixed(2)); }
  ready('f15'); { const m = fire('rad'); ok('other aircraft: the missile drops at once as before', m.t === 0 && snd.join() === 'launch' && me.bay.every(v => v === 0), { t: m.t, snd: [...snd] }); }
  // without the detailed model (still loading): same timing, no doors
  { const k = d.HD.models.f22; delete d.HD.models.f22; ready(); me.hd = null; me.vm = null; let m = fire('rad'), n = 0; step(90, () => { if (m.t < 0) n++; }); ok('stand-in model: same timing', Math.abs(n * dt - B.out) < 0.05 && m.alive, { t: +(n * dt).toFixed(2), from: m.at }); d.HD.models.f22 = k; }
  // low frame rate
  { const keep = dt; ready(); const m = fire('rad'); let t = 0, left = -1; for (let i = 0; i < 80; i++) { t += 0.1; now += 100; for (const p of [me, b]) { p.pos.addS(p.vel, 0.1); p.visual(0.1, now); } d.W.updateMissiles(0.1, now); if (left < 0 && m.t >= 0) left = t; } ok('ten pictures per second: leaves in time and hits', left <= 0.5 && hits === 1, { left: +left.toFixed(1), hits }); }
  return out; }"""


async def rules():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS); pg = await b.new_page(viewport={'width': 420, 'height': 260}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.add_init_script("localStorage.setItem('skydogfight.v1', JSON.stringify({ quality: 1 }))"); await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.ready', timeout=60000)
        for name, ok, x in await pg.evaluate(RULES): check(name, ok, x)
        for e in errs[:5]: check('page error: ' + e, False)
        await b.close()


async def net():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS); ctx = await b.new_context(viewport={'width': 420, 'height': 260}); errs = []; P = []
        for n in ('Alpha', 'Bravo'):
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.ready && __df.Net.status === "ready"', timeout=60000)
            await pg.evaluate("""n => { const d = window.__df; d.Main.renderWorld = () => {}; d.UI.renderHangar = () => {}; d.HUD.draw = () => {}; d.Input.apply = () => {}; document.getElementById('nameIn').value = n; document.getElementById('tabOnline').click(); document.getElementById('codeIn').value = 'BAY1'; document.getElementById('codeIn').dispatchEvent(new Event('input')); d.UI.prefs.acJet = 'f22'; d.UI.setEra('jet'); }""", n); await pg.click('#goBtn'); P.append(pg)
        A, B = P
        for pg in P: await pg.wait_for_function('__df.Game.planes.length > 1', timeout=20000)
        fly = """x => { const d = window.__df, me = d.Game.me; let last = performance.now(); me.pos.set(x, 4000, 0); me.physics = () => { const n = performance.now(), dt = Math.min(0.1, (n - last) / 1000); last = n; me.invUntil = 1e15; me.vel.set(0, 0, -230); me.pos.addS(me.vel, dt); me.speed = 230; me.q.ident(); }; }"""
        await A.evaluate(fly, 0); await B.evaluate(fly, 40); await A.wait_for_timeout(1200)
        # Bravo writes down what Alpha's aircraft looks like
        await B.evaluate("""() => { const d = window.__df; window.__log = []; const up = d.W.updateMissiles.bind(d.W); d.W.updateMissiles = (dt, now) => { up(dt, now); const pl = d.Game.planes.find(p => !p.local); if (!pl) return; const m = d.W.missiles.find(q => q.alive && q.ownerKey === pl.key && q.def.type === window.__kind); let p = null; if (m) p = new d.V3().subV(m.pos, pl.pos).irot(pl.q); window.__log.push([now, ...pl.bay.map(v => +v.toFixed(2)), m ? +m.t.toFixed(2) : null, p ? [+p.x.toFixed(2), +p.y.toFixed(2), +p.z.toFixed(2)] : null]); }; }""")
        for sel, bay in (('rad', 0), ('ir', 2)):
            await B.evaluate('s => { window.__kind = s; window.__log.length = 0; }', sel); await A.evaluate("s => { const d = window.__df, me = d.Game.me; me.mslCd = 0; me.wsel = s; me.lock.locked = false; window.__t0 = performance.now(); d.W.fire(me, performance.now()); }", sel); await B.wait_for_timeout(3200)
            L = await B.evaluate('window.__log'); seen = [r for r in L if r[5] is not None]; t0 = seen[0][0] if seen else 0; inside = [r for r in seen if r[5] < 0]; after = [r for r in seen if r[5] >= 0]; jump = max([abs(a[6][k] - q[6][k]) for q, a in zip(inside, inside[1:]) for k in range(3)] or [9])
            check(f'online {sel}: the other player sees this bay open, and only this one', max(r[1 + bay] for r in L) > 0.95 and all(max(r[1 + k] for r in L) == 0 for k in range(4) if k != bay), {'most open': [max(r[1 + k] for r in L) for k in range(4)]})
            check(f'online {sel}: the missile stays in its bay until then, then flies away', bool(inside) and bool(after) and jump < 0.6 and after[0][1 + bay] > 0.8 and after[-1][6][2] < -40, {'inside': [round((inside[-1][0] - t0) / 1000, 2), inside[0][6], inside[-1][6]] if inside else None, 'open when it leaves': after[0][1 + bay] if after else None, 'after': [[round((r[0] - t0) / 1000, 2), r[6]] for r in after[:4]]})
            check(f'online {sel}: closed again', max(L[-1][1:5]) == 0, L[-1][1:5])
        # the throttle is closed (key Z): the other player sees the air brake come out (F-15EX) and the nozzles of an idling engine, and the opposite afterwards
        I = []
        for thr in (0.15, 0.9): await A.evaluate('t => { __df.Game.me.ctrl.thr = t; }', thr); await B.wait_for_timeout(1900); I.append(await B.evaluate('() => { const p = __df.Game.planes.find(p => !p.local); return [!!p.idle, +p.brake.toFixed(2), +p.nozC.toFixed(2)]; }'))
        check('online: air brake out while the throttle is closed', I[0][0] and I[0][1] > 0.95 and I[0][2] < 0.4 and not I[1][0] and I[1][1] == 0 and I[1][2] > 0.8, I)
        for e in errs[:5]: check('page error: ' + e, False)
        await b.close()


STAGE = r"""async ([kind, view, q]) => { const df = window.__df, wait = f => new Promise(r => { const t = Date.now(), k = () => (f() || Date.now() - t > 60000 ? r() : setTimeout(k, 40)); k(); }); df.UI.prefs.quality = q; df.GFX.set(q); df.GFX.dynamic = false; df.Env.fade = 1; df.UI.prefs.acJet = 'f22'; df.UI.setEra('jet');
  { const g = df.GFX, m = g.most; g.most = () => 0.08; df.HD.want('f22', true); await wait(() => df.HD.models.f22 && df.HD.models.missiles); await wait(() => { df.AO.step(60); return df.HD.models.f22.ao; }); g.most = m; }
  df.UI.prefs.pBots = 1; df.UI.prefs.pMode = 'ffa'; document.getElementById('tabPractice').click(); document.getElementById('goBtn').click(); await wait(() => df.Game.active); df.Env.load('day'); await wait(() => df.Env.have === 'day' && !df.Env.jobs.length);
  const G = df.Game, me = G.me, b = G.bots[0]; G.brains.clear(); G.damageLocal = () => {}; me.pos.set(500, 2300, 800); me.q.ident(); me.vel.set(0, 0, -me.speed); b.pos.set(500, 2500, -3000); b.q.ident(); b.vel.set(0, 0, -200); me.invUntil = b.invUntil = 0; df.Input.apply = pl => { const c = pl.ctrl; c.pitch = c.roll = c.yaw = 0; c.ab = false; }; document.getElementById('toast').hidden = true;
  df.CAM.mode = view === 'cockpit' ? 1 : 0; if (view === 'below' || view === 'side') { document.getElementById('ingame').style.display = 'none'; df.HUD.draw = () => df.HUD.clear(); const D = Math.PI / 180, [y0, p0, r] = view === 'below' ? [150, -42, 15] : kind === 'ir' ? [-62, -14, 13] : [70, -16, 15];
    df.CAM.update = () => { const C = df.R.cam, y = y0 * D, p = p0 * D; C.pos.set(me.pos.x + Math.sin(y) * Math.cos(p) * r, me.pos.y + Math.sin(p) * r, me.pos.z + Math.cos(y) * Math.cos(p) * r); C.fov = 40 * D; C.near = 0.3; C.far = 70000; C.ox = C.oy = 0; C.q.lookDir(new df.V3().subV(me.pos, C.pos).norm(), new df.V3(0, 1, 0)); }; }
  const M = df.Main, F = M.frame.bind(M); let left = 0, done = null; M.frame = () => { if (left > 0) { M.last = performance.now() - 1000 / 60; const n = performance.now; F(); if (!--left) done(); } else requestAnimationFrame(() => M.frame()); }; window.__step = n => new Promise(r => { left = n; done = r; }); requestAnimationFrame(() => M.frame());
  window.__fire = () => { me.wsel = kind; me.mslCd = 0; Object.assign(me.lock, { t: b, p: 1, locked: true, w: me.curW().m, hms: false, keep: 0 }); df.W.fire(me, performance.now()); }; return true; }"""


async def shots(kind='rad', view='below', quality='3'):
    from PIL import Image
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS); pg = await b.new_page(viewport={'width': 960, 'height': 540}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: errs.append(m.text[:300]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.volReady && !__df.Env.jobs.length', timeout=60000); await pg.evaluate(STAGE, [kind, view, int(quality)]); await pg.evaluate('__step(12)'); await pg.evaluate('__fire()'); I = []; k = 0
        for at in (6, 11, 16, 20, 23, 26, 30, 36, 50, 62, 74, 90): await pg.evaluate(f'__step({at - k})'); k = at; I.append(Image.open(io.BytesIO(await pg.screenshot(timeout=60000))).convert('RGB'))
        W, H = I[0].size; im = Image.new('RGB', (W * 3, H * 4))
        for i, q in enumerate(I): im.paste(q, ((i % 3) * W, (i // 3) * H))
        im.save(os.path.join(SHOTS, f'bay_{kind}_{view}.png')); print(json.dumps({'errors': errs[:5]})); await b.close()


CAM = r"""async sel => { const d = window.__df, H = d.HUD, M = d.Main, me = d.Game.me, gl = d.R.gl, out = [], ok = (n, v, x) => out.push([n, !!v, x]);
  d.GFX.most = () => 0.12;   // small pictures: nothing here looks at them, and there are more than 500
  let views = 0, diff = 0; const bv = M.bayView.bind(M); M.bayView = (...a) => { const C = d.R.cam, was = [...C.vp, C.pos.x, C.fov, C.px], fl = [...d.Env.flashP, ...d.Env.flashC]; bv(...a); views++; [...C.vp, C.pos.x, C.fov, C.px].forEach((v, i) => { diff = Math.max(diff, Math.abs(v - was[i])); }); [...d.Env.flashP, ...d.Env.flashC].forEach((v, i) => { diff = Math.max(diff, Math.abs(v - fl[i])); }); };
  const seen = () => !!H.bayR && !!H.bayEl && !H.bayEl.hidden && !H.disp.hidden && getComputedStyle(H.bayEl).display !== 'none', gone = () => !H.bayR && (!H.bayEl || H.bayEl.hidden || H.disp.hidden) && (!H.bayEl || H.disp.hidden || getComputedStyle(H.bayEl).display === 'none');
  const shot = async (w, n = 20) => { me.wsel = w; me.mslCd = 0; me.mR = 6; me.mI = 2; Object.assign(me.lock, { t: d.Game.bots[0], p: 1, locked: true, w: me.curW().m, hms: false, keep: 0 }); d.W.fire(me, performance.now()); await __step(n); };
  await __step(3); ok('not there before a shot', gone()); await shot('rad'); ok('radar missile: there while the doors are open', seen() && me.bayI === 0 && views > 5, { views, at: H.bayR });
  await __step(100); ok('gone when they are closed', gone() && me.bay.every(v => v === 0), me.bay);
  ok('the main camera and its lights are as before', diff === 0, diff); await shot('ir'); ok('infrared missile: there too', seen() && me.bayI === 2);
  d.CAM.mode = 1; await __step(3); ok('not in the cockpit', gone()); d.CAM.mode = 0; await __step(3); ok('back outside: there again', seen()); await __step(100);
  const box = document.getElementById('bayIn'); box.checked = false; box.dispatchEvent(new Event('change')); views = 0; await shot('rad'); ok('switched off in the settings', gone() && views === 0 && me.bay[1] + me.bay[0] > 0.9 && JSON.parse(localStorage.getItem('skydogfight.v1')).bayCam === false, { views, bay: me.bay }); await __step(100);
  box.checked = true; box.dispatchEvent(new Event('change')); await shot('rad'); ok('and on again', seen()); me.alive = false; me.respawnAt = 1e15; await __step(3); ok('not after being shot down', gone()); me.alive = true; await __step(100);
  me.setAircraft(d.AC_BY_ID.f15); await __step(3); await shot('rad'); ok('not with other aircraft', gone()); const e = gl.getError(); ok('no WebGL error', e === 0, e); return out; }"""


async def cam():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS); pg = await b.new_page(viewport={'width': 960, 'height': 540}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: errs.append(m.text[:300]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.volReady && !__df.Env.jobs.length', timeout=60000); await pg.evaluate(STAGE, ['rad', 'fly', 1])
        for n, v, x in await pg.evaluate(CAM): check(n, v, x)
        for e in errs[:5]: check('page error: ' + e, False)
        await b.close()


async def main():
    a = sys.argv[1:]
    if a[:1] == ['shots']: return await shots(*a[1:])
    await (net() if a == ['net'] else cam() if a == ['cam'] else rules()); print('ALL PASS' if not fails else 'FAILED: ' + '; '.join(fails))
asyncio.run(main())
raise SystemExit(1 if fails else 0)
