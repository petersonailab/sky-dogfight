"""A real, drawn practice match played by the AI: rounds change quickly (and with them the sky), the view switches between
outside and cockpit, the helmet sight goes on and off. The two sides start near each other here, not 55 km apart. Reports script errors, WebGL errors and what happened.   python3 test/soak.py [seconds] [jet|prop] [quality] [own aircraft]"""
import sys, asyncio, json
from playwright.async_api import async_playwright
SECS, ERA, QUAL, AC = int(sys.argv[1]) if len(sys.argv) > 1 else 45, sys.argv[2] if len(sys.argv) > 2 else 'jet', int(sys.argv[3]) if len(sys.argv) > 3 else 1, sys.argv[4] if len(sys.argv) > 4 else ''
JS = r"""async ([secs, era, q, ac]) => { const d = window.__df, G = d.Game, gl = d.R.gl, ev = { kills: 0, msl: 0, flares: 0, rounds: 0, skies: [], maxFx: 0, maxTrails: 0, glErr: [], views: 0, looks: 0, hmsLocks: 0, frames: 0, types: {} };
  d.UI.prefs.quality = q; d.GFX.set(q); if (ac) d.UI.prefs[era === 'prop' ? 'acProp' : 'acJet'] = ac; d.AU.init(); d.WORLD.GATE = era === 'prop' ? 1500 : 4000; G.start('practice', { mode: 'tdm', lim: 1, era, bots: 7, diff: 2 }); d.UI.enterFlight(); G.brains.set(G.me, new d.Brain(G.me, 2)); d.Input.apply = () => {};
  const kl = G.killLocal.bind(G); G.killLocal = (...a) => { if (a[0].alive) ev.kills++; return kl(...a); }; const fire = d.W.fire.bind(d.W); d.W.fire = (...a) => { const m = fire(...a); if (m) ev.msl++; return m; }; const fl = d.W.dropFlares.bind(d.W); d.W.dropFlares = (...a) => { const r = fl(...a); if (r) ev.flares++; return r; };
  const br = G.beginRound.bind(G); G.beginRound = (...a) => { ev.rounds++; return br(...a); }; const f0 = d.R.frame, t0 = performance.now(); let n = 0;
  while (performance.now() - t0 < secs * 1000) { await new Promise(r => setTimeout(r, 400)); n++; if (n % 6 === 0) { d.CAM.toggle(); ev.views++; } if (n % 9 === 0) d.UI.showBoard(!d.UI.boardOpen); if (n % 4 === 0) d.Input.setHms(!d.Input.tHms); if (d.Input.look.on) { ev.looks++; if (n % 5 === 0) d.Input.look.dx += Math.random() - 0.5; if (G.me.lock.hms) ev.hmsLocks++; } if (G.rstate === 'over') G.nextAt = 0;
    for (const p of G.planes) { ev.types[p.def.id] = 1; if (!p.brainless && p.alive) p.invUntil = 0; } G.planes.forEach(p => { if (p.alive && p.hp > p.st.hp * 0.5 && n % 5 === 0) p.hp *= 0.75; }); if (!ev.skies.includes(d.Env.have)) ev.skies.push(d.Env.have); ev.maxFx = Math.max(ev.maxFx, d.FX.n); ev.maxTrails = Math.max(ev.maxTrails, d.Trails.list.length); const e = gl.getError(); if (e && ev.glErr.length < 5) ev.glErr.push(e); }
  ev.frames = d.R.frame - f0; ev.types = Object.keys(ev.types).join(' '); ev.nan = G.planes.some(p => !isFinite(p.pos.x + p.pos.y + p.pos.z)); d.UI.leave(); await new Promise(r => setTimeout(r, 500)); return ev; }"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 560, 'height': 320}); errs = []
        pg.on('console', lambda m: errs.append(m.type + ' ' + m.text[:300]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None); pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)[:300]))
        await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.wait_for_function('window.__df && __df.Env.volReady', timeout=60000)
        print(json.dumps(await pg.evaluate(JS, [SECS, ERA, QUAL, AC]), ensure_ascii=False)); print('errors:', len(errs), errs[:6]); await b.close()
asyncio.run(main())
