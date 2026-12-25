"""Being shot down, choosing the next aircraft, taking off again. python3 test/respawn.py [webkit] [look]

(no argument)  real mouse and key events in Chromium, nothing is drawn (about 50 s): the mouse comes out by itself, the panel with
               all aircraft, by mouse and by keys, the way back into the air, a new round meanwhile, changing in flight
webkit         the same in Safari's engine (see webkit.py for how to install it)
look [cockpit] pictures of the panel, and of the fall and the first second after the take-off (test/shots/respawn_*.png)
Needs the web server on port 8765 like the other tests."""
import asyncio, json, os, sys
KIT = 'webkit' in sys.argv; SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots'); os.makedirs(SHOTS, exist_ok=True); fails = []


def check(name, ok, x=None):
    print(('PASS ' if ok else 'FAIL ') + name, json.dumps(x, ensure_ascii=False) if x is not None else '')
    if not ok: fails.append(name)


CLOCK = "(() => { let T = 0; const real = performance.now.bind(performance), raf = window.requestAnimationFrame.bind(window); let on = false; performance.now = () => (on ? T : real()); window.requestAnimationFrame = f => raf(t => { if (on) T += 1000 / 60; f(t); }); window.__clock = v => { if (v && !on) T = real(); on = v; }; })();"
START = """o => { const d = window.__df, G = d.Game, UI = d.UI; if (!o.draw) { d.Main.renderWorld = () => {}; d.HUD.draw = () => {}; } UI.prefs.pBots = o.bots; UI.prefs.pMode = 'ffa'; UI.prefs.acJet = 'f16'; UI.setEra('jet'); document.getElementById('tabPractice').click(); document.getElementById('goBtn').click(); G.brains.clear();
  G.bots.forEach((b, i) => { b.pos.set(9000 * i, 3000, -20000); b.physics = () => {}; }); const me = G.me; me.pos.set(0, 5000, 0); me.q.ident(); me.vel.set(0, 0, -me.speed); d.CAM.reset(); window.__req = 0; const r = d.Input.requestLock; d.Input.requestLock = function (...a) { window.__req++; return r.apply(this, a); }; }"""
KILL = "() => { const d = window.__df, G = d.Game; G.me.invUntil = 0; G.killLocal(G.me, G.bots[0] ? G.bots[0].key : null, 1, performance.now()); }"
STATE = """() => { const d = window.__df, G = d.Game, UI = d.UI, me = G.me, $ = i => document.getElementById(i), v = $('veil'); return { alive: me.alive, ac: me.def.id, paused: UI.paused, menu: !$('pauseOv').hidden, panel: !$('deathOv').hidden, locked: !!document.pointerLockElement, cursor: getComputedStyle($('gl')).cursor, chips: $('deathChips').querySelectorAll('.chip').length,
  marked: [...$('deathChips').querySelectorAll('[aria-pressed=true]')].map(c => c.dataset.id).join(), next: UI.next && UI.next.id, name: $('nextName').textContent, ready: UI.hangarPlane.def.id, board: !$('boardOv').hidden, picks: $('boardChips').children.length, picking: UI.picking, veil: v.classList.contains('on'), left: me.mR + me.mI, full: (me.def.wR ? me.def.wR.n : 0) + (me.def.wI ? me.def.wI.n : 0), msl: d.W.missiles.length, req: window.__req, round: G.round, deaths: me.deaths, dev: d.Input.dev, roll: me.ctrl.roll, wait: Math.round(me.respawnAt - performance.now()) }; }"""


async def main():
    URL, FIRST = 'http://127.0.0.1:8765/test/game.html?lowpoly', "localStorage.setItem('skydogfight.v1', JSON.stringify({ quality: 1, autoQ: false }))"; errs = []
    if KIT:
        import webkit; pg = webkit.Page()
        try: await pg.goto(URL); await pg.evaluate(FIRST); await pg.goto(URL); await flow(pg, errs); errs += await pg.evaluate('window.__err')
        finally: pg.stop()
    else:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = await b.new_page(viewport={'width': 960, 'height': 570} if 'look' in sys.argv else {'width': 1280, 'height': 760}); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            await pg.add_init_script((CLOCK if 'look' in sys.argv else '') + FIRST); await pg.goto(URL); await (look if 'look' in sys.argv else flow)(pg, errs); await b.close()
    for e in errs[:5]: check('page error: ' + e, False)


async def flow(pg, errs):
    await pg.wait_for_function('!!(window.__df && __df.Env.ready)', timeout=60000); st = lambda: pg.evaluate(STATE); up = lambda t=12000: pg.wait_for_function('window.__df.Game.me.alive', timeout=t); w = pg.wait_for_timeout
    await pg.evaluate(START, {'bots': 2}); await w(300)
    # a real capture once; from then on it is only pretended (a captured mouse makes the test browser crawl)
    await pg.mouse.move(640, 300); await pg.mouse.down(); await w(400); await pg.mouse.up(); s = await st(); real = s['locked']; print('real capture of the mouse:', real)
    await pg.evaluate(KILL); await w(500); s = await st(); check('shot down: the mouse is free, no menu in the way, the cursor can be seen, the panel is there', not s['locked'] and not s['paused'] and not s['menu'] and s['panel'] and s['cursor'] != 'none' and not s['alive'], s); check('all twelve jets are there, the own one is marked', s['chips'] == 12 and s['marked'] == 'f16' and s['next'] == 'f16', s['marked'])
    r0 = s['req']; await pg.mouse.click(640, 260); await w(150); s = await st(); check('a click on the picture does not capture the mouse now', s['req'] == r0 and not s['locked'] and s['panel'])
    if real: await pg.evaluate("window.__df.Input.autoLock = true")
    t = pg.locator('#deathChips .chip[data-id=rafale]'); await t.click(); await w(100); s = await st(); check('a click chooses: marked, named, made ready', s['marked'] == s['next'] == s['ready'] == 'rafale' and '陣風' in s['name'] and not s['alive'], [s['marked'], s['name']])
    await up(); s = await st(); check('... and it takes off by itself with the new aircraft and all its missiles', s['ac'] == 'rafale' and s['left'] == s['full'] == 8 and not s['panel'], [s['ac'], s['left']]); await w(700); s = await st(); check('the picture is clear again', not s['veil'] and s['cursor'] == 'none', [s['veil'], s['cursor']])
    if real: check('the mouse is captured again without a click', s['locked'], s['req'])
    await pg.evaluate("() => { const I = window.__df.Input; I.autoLock = false; I.requestLock = () => { window.__req++; }; if (document.pointerLockElement) { window.__df.UI.paused = true; document.exitPointerLock(); } }"); await w(300); await pg.evaluate("window.__df.UI.togglePause(false)"); await w(100)
    # hands off: the same aircraft, after three seconds
    await pg.mouse.move(640, 100); await pg.evaluate(KILL); s = await st(); wait = s['wait']; await up(); s = await st(); check('nothing touched: off again by itself with the same aircraft', s['ac'] == 'rafale' and 2500 < wait <= 3000, wait)
    # looking around holds the take-off, for a moment
    await pg.evaluate(KILL); await w(300); box = await t.bounding_box(); x, y = box['x'] + 20, box['y'] + 30
    for i in range(16): await pg.mouse.move(x + i % 2 * 9, y); await w(250)
    s = await st(); check('it waits while the mouse is over the aircraft', not s['alive'], s['wait']); await up(5000); s = await st(); check('... and goes a moment after that', s['alive'])
    # keys
    await pg.mouse.move(640, 100); await pg.evaluate(KILL); await pg.keyboard.press('Space'); await w(150); s = await st(); early = await pg.evaluate('window.__df.UI.armed'); check('firing at the moment of being shot down does not end the choice', not early)
    await w(400); await pg.keyboard.press('KeyD'); await pg.keyboard.press('ArrowRight'); await w(80); s = await st(); check('D and right arrow go on to the next aircraft', s['next'] == 'idf', s['next']); await pg.keyboard.press('KeyA'); await w(80); s = await st(); check('A goes back', s['next'] == 'm2000', s['next'])
    await pg.keyboard.press('Space'); s = await st(); w0 = s['wait']; await up(4000); s = await st(); check('Space: takes off as soon as the wait is over', s['ac'] == 'm2000' and w0 > -400, w0); await w(400); s = await st(); check('... and fires nothing', s['msl'] == 0 and s['left'] == s['full'], s['left'])
    await pg.evaluate(KILL); await w(600); await pg.keyboard.down('KeyD'); await w(60); await pg.keyboard.press('Enter'); await up(5000); await w(500); s = await st(); hold = s['roll']; await pg.keyboard.up('KeyD'); await pg.keyboard.down('KeyD'); await w(300); s = await st(); await pg.keyboard.up('KeyD'); check('a key still held from choosing does not steer until it is pressed again', s['ac'] == 'idf' and abs(hold) < 0.1 and s['roll'] > 0.5 and s['dev'] == 'keys', [s['ac'], hold, s['roll']])
    # the menu meanwhile; a new round meanwhile
    await pg.evaluate(KILL); await w(300); await pg.keyboard.press('Escape'); await w(3600); s = await st(); check('Esc opens the flight menu, nobody takes off behind it', s['menu'] and not s['alive'], s['wait']); await pg.locator('#pauseChips .chip[data-id=f15]').click(); await pg.locator('#resumeBtn').click(); await up(4000); s = await st(); check('chosen in the menu: takes off with it', s['ac'] == 'f15', s['ac'])
    await pg.evaluate(KILL); await w(300); await pg.locator('#deathChips .chip[data-id=su27]').click(); await pg.evaluate('() => { const G = window.__df.Game; G.beginRound(G.round + 1, performance.now()); }'); await w(500); s = await st(); check('a new round begins meanwhile: in the air with the new choice, the panel is gone', s['alive'] and s['ac'] == 'su27' and not s['panel'] and s['round'] == 2 and s['deaths'] == 0, [s['ac'], s['round']])
    # changing in flight
    async def menu(ac):
        await pg.keyboard.press('Escape'); await pg.locator(f'#pauseChips .chip[data-id={ac}]').click(); await w(120); return await pg.evaluate("() => { const b = document.getElementById('swapNow'); return [!document.getElementById('swapRow').hidden, b.disabled, b.textContent, document.getElementById('swapWhy').textContent]; }")
    q = await menu('f22'); check('flight menu: can be put on at once', q[0] and not q[1] and 'F-22' in q[2], q); p0 = await pg.evaluate("() => { const p = window.__df.Game.me.pos; return [p.x, p.z]; }"); await pg.locator('#swapNow').click(); await w(300); s = await st(); check('... the next picture is the new aircraft, no loss counted', s['ac'] == 'f22' and s['alive'] and not s['menu'] and s['deaths'] == 0 and s['left'] == s['full'], s['ac'])
    q = await menu('f14'); check('not again right away', q[0] and q[1] and '剛換過' in q[3], q); await pg.evaluate("() => { const G = window.__df.Game; G.swapT = -1e9; G.me.lastHitT = performance.now() - 2000; window.__df.UI.swapRow(performance.now()); }"); q = await pg.evaluate("[document.getElementById('swapNow').disabled, document.getElementById('swapWhy').textContent]"); check('not while under fire', q[0] and '擊中' in q[1], q)
    await pg.locator('#resumeBtn').click(); await pg.evaluate(KILL); await up(6000); s = await st(); check('the choice counts for the next take-off', s['ac'] == 'f14', s['ac'])
    # the end of a round: the scoreboard has the aircraft for the next one
    await pg.evaluate("() => { const d = window.__df, G = d.Game; G.me.pos.y = 6000; G.bots[0].kills = 99; window.__df.Input.autoLock = true; }"); await w(300); s = await st(); r0 = s['req']; check('end of a round: the scoreboard shows all aircraft, the mouse is free, no menu', s['board'] and s['picks'] == 12 and s['picking'] and not s['locked'] and not s['menu'] and s['alive'], [s['picks'], s['locked']])
    await pg.keyboard.press('KeyD'); await w(60); s = await st(); check('a key of the last moment of the fight does not change the aircraft', s['ac'] == 'f14' and await pg.evaluate("window.__df.UI.selectedFor('jet').id") == 'f14'); await pg.locator('#boardChips .chip[data-id=typhoon]').click(); await w(900); await pg.keyboard.press('KeyD'); await w(60); q = await pg.evaluate("[window.__df.UI.selectedFor('jet').id, document.querySelector('#boardChips [aria-pressed=true]').dataset.id]"); check('chosen by a click, then one further with D', q == ['rafale', 'rafale'], q)
    await pg.evaluate("window.__df.Game.nextAt = performance.now() + 500"); await w(1700); s = await st(); check('next round: with the new aircraft, no scoreboard, a clear picture, and the mouse is asked for again', s['round'] == 3 and not s['veil'] and s['alive'] and s['ac'] == 'rafale' and not s['board'] and not s['picking'] and s['req'] > r0, [s['round'], s['ac'], s['req'] - r0]); await pg.evaluate('window.__df.Input.autoLock = false')
    await pg.evaluate(KILL); await pg.evaluate("window.__df.Game.bots[0].kills = 99"); await w(400); q = await pg.evaluate("[getComputedStyle(document.getElementById('deathOv')).display, document.getElementById('boardOv').hidden]"); check('shot down at the end of a round: only the scoreboard', q == ['none', False], q); await pg.locator('#boardClose').click(); await w(100); q = await pg.evaluate("[getComputedStyle(document.getElementById('deathOv')).display, document.getElementById('boardOv').hidden]"); check('... closed: the panel is there', q[0] != 'none' and q[1], q); await up()
    await pg.evaluate(KILL); await w(200); await pg.evaluate("window.__df.UI.leave()"); await w(300); q = await pg.evaluate("[document.getElementById('menu').hidden, document.body.className, document.getElementById('deathOv').hidden]"); check('leaving while shot down', q[0] is False and 'down' not in q[1] and q[2], q)


async def look(pg, errs):
    await pg.wait_for_function('!!(window.__df && __df.Env.ready)', timeout=60000)
    # the clock goes from picture to picture, so the times are right however long the drawing takes
    async def at(name, what, n):
        await pg.evaluate('window.__pic(false)'); await pg.wait_for_function(f'window.{what} >= {n - 6}', timeout=40000); await pg.evaluate('window.__pic(true)'); await pg.wait_for_function(f'window.{what} >= {n}', timeout=40000); await pg.evaluate('() => { const M = __df.Main; M._f = M.frame; M.frame = () => {}; }'); await pg.screenshot(path=os.path.join(SHOTS, f'respawn_{name}.png')); await pg.evaluate('() => { const M = __df.Main; M.frame = M._f; M.last = performance.now(); M.frame(); }')
    await pg.evaluate(START, {'bots': 2, 'draw': True}); await pg.evaluate("c => { const d = window.__df, f = d.CAM.update; window.__INTRO__ = true; d.CAM.mode = c; d.GFX.set(2); d.GFX.dynamic = false; window.__n = 0; window.__up = 0; d.CAM.update = function (...a) { window.__n++; const u = d.Game.me.alive; if (u) window.__up++; else window.__up = 0; return f.apply(this, a); }; const w = d.Main.renderWorld; window.__pic = on => { d.Main.renderWorld = on ? w : () => {}; }; window.__clock(true); document.getElementById('veil').style.display = 'none'; }", 1 if 'cockpit' in sys.argv else 0)
    await pg.wait_for_function('window.__n > 8', timeout=40000); await pg.evaluate(KILL); await pg.evaluate("window.__n = 0; window.__df.Game.me.respawnAt = 1e12")
    for n in (3, 12, 30, 75): await at(f'fall{n}', '__n', n)
    await pg.evaluate("() => { const d = window.__df; d.UI.choose(d.AC_BY_ID.idf); d.Game.me.respawnAt = 0; d.UI.launch(); }")
    for n in (2, 10, 20, 35, 60): await at(f'up{n:02}', '__up', n)

asyncio.run(main()); print('ok' if not fails else f'{len(fails)} FAILED'); sys.exit(1 if fails else 0)
