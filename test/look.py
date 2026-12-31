"""Pictures of any scene from one page load (the clock runs at a steady 60 frames per second, however slow the drawing is).

python3 test/look.py [-s 1280x720] [-d pixel ratio] [-q 2] [-u query] <shot> [<shot> ...]   -> test/shots/look_<name>.png
shot = name:mode:aircraft[:options[:javascript]]
  mode     orbit    aircraft alone, camera around it          options yaw=30,pitch=14,dist=24,fov=40; tx,ty,tz = the point of the aircraft it turns around, noz=1 the nozzle (yaw 0 = from behind)
           fly      normal view with HUD, three AI aircraft ahead; yaw=80,pitch=20 the mouse points that far to the right and up, the aircraft turns there
           cockpit  the same from the cockpit
           menu     main menu
  options  also: sky=day|gold|noon|dawn, n=<frames to wait>, t=<seconds that pass before, not drawn, so they take no time>, ab=1 (afterburner), pull=1 (stick back), gun=1
  js       runs before the picture with df (test hooks) and me (own aircraft)
           (a tight turn as the player sees it: 1:fly:f15:yaw=80,t=0.4 2:fly:f15:yaw=80,t=0.9 3:fly:f15:yaw=80,t=2)
example: python3 test/look.py a:orbit:idf:yaw=150,dist=15 b:cockpit:su27 c:fly:rafale:pull=1,ab=1,n=60 d:menu:f22"""
import sys, os, asyncio, json, time
from playwright.async_api import async_playwright
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots'); os.makedirs(SHOTS, exist_ok=True)
args = sys.argv[1:]; size, quality, query, dpr = '1280x720', 2, '', 1
while args and args[0].startswith('-'):
    k, v = args[0], args[1]; args = args[2:]
    if k == '-s': size = v
    elif k == '-q': quality = int(v)
    elif k == '-u': query = '?' + v
    elif k == '-d': dpr = float(v)
W, H = map(int, size.split('x'))
CLOCK = """(() => { let T = 0; const real = performance.now.bind(performance), raf = window.requestAnimationFrame.bind(window); let on = false;
  performance.now = () => (on ? T : real()); window.requestAnimationFrame = f => raf(t => { if (on) T += 1000 / 60; f(t); }); window.__clock = v => { if (v && !on) T = real(); on = v; }; })();"""
SHOT = """async ([mode, ac, o, js]) => { const df = window.__df, D = Math.PI / 180, d = df.AC_BY_ID[ac] || df.UI.selectedFor('jet'), wait = f => new Promise(r => { const q = () => (f() ? r() : setTimeout(q, 40)); q(); }); window.__clock(false);
  df.CAM.update = window.__cam || (window.__cam = df.CAM.update); df.HUD.draw = window.__hud || (window.__hud = df.HUD.draw); if (df.Game.active) await df.UI.leave();
  if (d.era === 'prop') df.UI.prefs.acProp = d.id; else df.UI.prefs.acJet = d.id; df.UI.setEra(d.era); const sky = async s => { df.Env.load(s); await wait(() => df.Env.have === s && !df.Env.jobs.length); }; if (mode === 'menu') await sky(o.sky || 'day');
  // models arrive piece by piece, one per picture: tiny pictures while waiting for them
  if (!df.HD.off && d.id !== 'zero') { const g = df.GFX, full = g.most; g.most = () => 0.08; df.HD.want(d.id, true); const t = Date.now(), m = () => df.HD.models[d.id]; await wait(() => (m() && df.HD.models.missiles) || Date.now() - t > 30000); await wait(() => { df.AO.step(60); return !m() || m().ao || df.R.direct || Date.now() - t > 40000; }); g.most = full; }
  if (mode === 'menu') { df.UI.dragging = true; df.UI.yaw = o.yaw === undefined ? 2.6 : o.yaw * D; if (js) new Function('df', js)(df); window.__clock(true); return; }
  df.UI.prefs.pBots = mode === 'orbit' ? 0 : 3; df.UI.prefs.pMode = 'ffa'; document.getElementById('tabPractice').click(); document.getElementById('goBtn').click(); await wait(() => df.Game.active); await sky(o.sky || 'day');   // (the start of a round chooses a sky of its own)
  const G = df.Game, me = G.me; G.brains.clear(); G.damageLocal = () => {}; me.invUntil = 0; me.pos.set(500, 2300, 800); me.q.ident(); me.vel.set(0, 0, -me.speed); me.trails.length = 0; if (o.ab) { me.abK = 1; me.abOn = true; me.abT = 9; me.nozC = 0; me.nozHeat = 1; } document.getElementById('ingame').style.display = mode === 'orbit' ? 'none' : '';
  G.bots.forEach((b, i) => { b.pos.set(500 + (i - 1) * 420, 2350 + i * 160, -900 - i * 900); b.q.ident(); b.vel.set(0, 0, -200); b.invUntil = 0; });
  const I = df.Input, real = window.__apply || (window.__apply = I.apply), aim = mode !== 'orbit' && (o.yaw !== undefined || o.pitch !== undefined); I.locked = aim; if (aim) { I.dev = 'mouse'; I.aimYaw = -(o.yaw || 0) * D; I.aimPitch = (o.pitch || 0) * D; }
  I.apply = aim ? (pl, ...a) => { I.locked = true; real.call(I, pl, ...a); pl.ctrl.ab = !!o.ab; pl.ctrl.gun = !!o.gun; } : pl => { const c = pl.ctrl; c.pitch = o.pull ? 1 : 0; c.roll = 0; c.yaw = 0; c.ab = !!o.ab; c.gun = !!o.gun; }; df.CAM.mode = mode === 'cockpit' ? 1 : 0;
  if (mode === 'orbit') { df.HUD.draw = () => df.HUD.clear(); df.CAM.update = () => { const C = df.R.cam, y = (o.yaw || 30) * D, p = (o.pitch === undefined ? 14 : o.pitch) * D, r = o.dist || 24; F = o.noz ? me.vm.flames[0].p : [0, 0, 0], at = new df.V3(F[0] + (o.tx || 0), F[1] + (o.ty || 0), F[2] + (o.tz || 0)).rot(me.q).add(me.pos); C.pos.set(at.x + Math.sin(y) * Math.cos(p) * r, at.y + Math.sin(p) * r, at.z + Math.cos(y) * Math.cos(p) * r); C.fov = (o.fov || 40) * D; C.near = 0.3; C.far = 70000; C.ox = C.oy = 0; C.q.lookDir(new df.V3().subV(at, C.pos).norm(), new df.V3(0, 1, 0)); }; }
  if (js) await (new (Object.getPrototypeOf(async function () {}).constructor)('df', 'me', js))(df, me); if (o.t) { const M = df.Main, draw = M.renderWorld; let k = Math.round(o.t * 60); M.renderWorld = function () { if (k-- > 0) return df.R.setCamera(); M.renderWorld = draw; return draw.apply(M, arguments); }; }
  document.getElementById('toast').hidden = true; window.__clock(true); }"""


async def main():
    t0 = time.time()
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=dpr); errs = []
        pg.on('console', lambda m: errs.append(m.text[:400]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)[:400]))
        await pg.add_init_script(CLOCK); await pg.goto('http://127.0.0.1:8765/test/game.html' + query)
        await pg.wait_for_function('window.__df && __df.Env.volReady && !__df.Env.jobs.length', timeout=60000)
        await pg.evaluate('q => { const d = window.__df; d.UI.prefs.quality = q; d.GFX.set(q); d.GFX.dynamic = false; d.Env.fade = 1; }', quality)
        for a in args:
            q = a.split(':', 4); name, mode, ac = q[0], q[1], q[2]; o = {}
            for kv in filter(None, (q[3] if len(q) > 3 else '').split(',')):
                k, v = kv.split('='); o[k] = v if k == 'sky' else float(v)
            try:
                await pg.evaluate(SHOT, [mode, ac, o, q[4] if len(q) > 4 else '']); f0 = await pg.evaluate('__df.R.frame'); t = time.time()
                while time.time() - t < 45 * dpr and await pg.evaluate('__df.R.frame') - f0 < o.get('n', 14): await asyncio.sleep(0.05)
                await pg.evaluate('() => { const M = __df.Main; M._f = M.frame; M.frame = () => {}; }')   # hold the picture still: big ones take long to copy
                await pg.screenshot(path=os.path.join(SHOTS, 'look_' + name + '.png'), timeout=60000); await pg.evaluate('() => { const M = __df.Main; M.frame = M._f; M.last = performance.now(); M.frame(); }')
            except Exception as e: errs.append(name + ' ' + str(e)[:400])
        print(json.dumps({'seconds': round(time.time() - t0, 1), 'errors': errs[:6]}, ensure_ascii=False)); await b.close()
asyncio.run(main())
