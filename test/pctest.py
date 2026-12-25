"""What only computers have: mouse capture, full screen, settings, displays that fit every window. python3 test/pctest.py"""
import asyncio, json, os
from playwright.async_api import async_playwright
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots'); os.makedirs(SHOTS, exist_ok=True); URL = 'http://127.0.0.1:8765/test/game.html'; fails = []


def check(name, ok, st=None):
    print(('PASS ' if ok else 'FAIL ') + name, json.dumps(st, ensure_ascii=False) if st is not None else '', flush=True)
    if not ok: fails.append(name)


NODRAW = "() => { const d = window.__df; d.Main.renderWorld = () => {}; d.UI.renderHangar = () => {}; }"
# a stand-in for the browser's mouse capture: refuses `no` times (as Chrome does for a second after Esc), then works
LOCK = """no => { const d = window.__df, cv = d.R.cv; let left = no, cur = null; window.__asked = 0; Object.defineProperty(document, 'pointerLockElement', { configurable: true, get: () => cur }); const say = n => document.dispatchEvent(new Event(n));
  window.__refuse = n => { left = n; }; cv.requestPointerLock = () => { window.__asked++; if (left > 0) { left--; setTimeout(() => say('pointerlockerror'), 5); return Promise.reject(new DOMException('no', 'SecurityError')); } cur = cv; setTimeout(() => say('pointerlockchange'), 5); return Promise.resolve(); };
  document.exitPointerLock = () => { cur = null; setTimeout(() => say('pointerlockchange'), 5); }; d.Input.autoLock = true; }"""
ST = "() => { const d = window.__df, I = d.Input; return { locked: I.locked, failed: I.lockFailed, paused: d.UI.paused, asked: window.__asked, toast: document.getElementById('toast').hidden ? '' : document.getElementById('toast').textContent.slice(0, 16) }; }"


async def page(b, w=1366, h=650, **k):
    ctx = await b.new_context(viewport={'width': w, 'height': h}, **k); pg = await ctx.new_page(); pg.on('pageerror', lambda e: check('page error: ' + str(e)[:200], False)); await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.ready && __df.Main.ready', timeout=60000); await pg.evaluate(NODRAW); return pg


async def mouse(b):
    pg = await page(b); await pg.evaluate(LOCK, 0); await pg.click('#tabPractice'); await pg.click('#goBtn'); await pg.wait_for_timeout(500); s = await pg.evaluate(ST); check('take-off captures the mouse without another click', s['locked'] and not s['paused'], s)
    await pg.evaluate("() => { window.__refuse(2); document.exitPointerLock(); }"); await pg.wait_for_timeout(300); s = await pg.evaluate(ST); check('Esc (capture lost) opens the flight menu', s['paused'] and not s['locked'], s)
    await pg.click('#resumeBtn'); await pg.wait_for_timeout(200); a = await pg.evaluate("() => { const me = __df.Game.me; return [me.ctrl.pitch, me.ctrl.roll]; }"); s = await pg.evaluate(ST); check('straight back: refused at first, the aircraft flies on level', not s['locked'] and not s['paused'] and abs(a[0]) < 0.01 and abs(a[1]) < 0.51, [s, a])
    await pg.wait_for_timeout(1600); s = await pg.evaluate(ST); check('... and captured by itself a moment later', s['locked'] and not s['failed'], s)
    await pg.evaluate("() => { window.__refuse(99); document.exitPointerLock(); }"); await pg.wait_for_timeout(200); await pg.click('#resumeBtn'); await pg.wait_for_timeout(3200); s = await pg.evaluate(ST); check('refused all the time: asks for a click, does not give up', not s['locked'] and not s['failed'] and '點一下' in s['toast'], s)
    await pg.evaluate('window.__refuse(0)'); await pg.mouse.click(600, 200); await pg.wait_for_timeout(200); s = await pg.evaluate(ST); check('one click captures it again', s['locked'], s); await pg.context.close()
    # an embedded page that never allows it: the aircraft follows the visible cursor
    pg = await page(b); await pg.evaluate(LOCK, 999); await pg.click('#tabPractice'); await pg.click('#goBtn'); await pg.wait_for_timeout(300); await pg.mouse.click(600, 200); await pg.wait_for_timeout(3000); s = await pg.evaluate(ST); n = s['asked']; await pg.mouse.click(620, 200); await pg.wait_for_timeout(300); s = await pg.evaluate(ST); check('never allowed: follows the cursor instead', s['failed'] and s['asked'] == n, s); await pg.context.close()


async def settings(b):
    pg = await page(b); await pg.click('#setBtn'); await pg.wait_for_timeout(1300); s = await pg.evaluate("() => ({ card: document.getElementById('cardNote').textContent, q: [...document.querySelectorAll('#qualSeg button')].map(b => b.textContent + (b.getAttribute('aria-pressed') === 'true' ? '*' : '')) })"); check('settings: four levels, graphics card and picture rate', len(s['q']) == 4 and '顯示卡' in s['card'] and '幀' in s['card'] and '×' in s['card'], s); await pg.screenshot(path=os.path.join(SHOTS, 'pc_settings.png'))
    r = await pg.evaluate("async () => { const d = window.__df, out = {}; for (const q of [1, 2, 3, 4]) { document.querySelector(`#qualSeg button[data-v='${q}']`).click(); d.R.resize(d.GFX.current()); out[q] = [d.R.W, d.R.H, d.R.cv.width, d.GFX.q]; } return out; }"); check('highest level draws 1.4 times the pixels of the screen', r['4'][0] == 1912 and r['4'][2] == 1366 and r['3'][0] == 1366, r)
    r = await pg.evaluate("async () => { const d = window.__df, P = d.Post, o = []; for (const [id, k, on] of [['blurIn', 'blur', 'blurOn'], ['dofIn', 'dof', 'dofOn']]) { const b = document.getElementById(id); o.push(b.checked && P[on] && d.UI.prefs[k]); b.click(); o.push(!P[on] && !d.UI.prefs[k]); await new Promise(r => setTimeout(r, 700)); o.push(d.R.gl.getError() === 0); b.click(); o.push(P[on]); } return o; }"); check('motion blur and depth of field: on, can be switched off and on again', all(r), r)
    r = await pg.evaluate("() => { const d = window.__df, C = d.Cockpit, was = d.GFX.q, o = []; d.GFX.q = 3; C.initTex(); let t = C.tex; for (const q of [1, 2, 3]) { d.GFX.q = q; C.initTex(); o.push([C.cell, C.tex !== t]); t = C.tex; } d.GFX.q = was; C.initTex(); return o; }")
    check('the cockpit displays are built again for another quality level', r == [[256, True], [384, True], [384, False]], r)
    await pg.evaluate("() => { document.querySelector(`#qualSeg button[data-v='1']`).click(); document.getElementById('fpsIn').click(); document.getElementById('setClose').click(); }"); await pg.click('#tabPractice'); await pg.click('#goBtn'); await pg.wait_for_timeout(1500); s = await pg.evaluate("() => document.getElementById('fpsOut').textContent"); check('picture rate shown in flight', s.endswith('FPS'), s)
    c = await pg.evaluate("""() => { const G = __df.GFX, U = __df.UI, t = window.__DF_TEST__; window.__DF_TEST__ = false; const card = s => { G.cardS = s; }, o = {}; const R = 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x2504) Direct3D11 vs_5_0 ps_5_0, D3D11)', I = 'ANGLE (Intel, Intel(R) UHD Graphics 620 (0x5917) Direct3D11 vs_5_0 ps_5_0, D3D11)'; card(R); o.newRtx = U.startLevel({}); o.oldRtx = U.startLevel({ quality: 2 }); o.chosen = U.startLevel({ quality: 2, autoQ: false }); o.lowered = U.startLevel({ quality: 2, gq: 1 }); card(I); o.newUhd = U.startLevel({}); o.oldUhd = U.startLevel({ quality: 2 }); o.was1 = U.startLevel({ quality: 1 }); window.__DF_TEST__ = t; return o; }""")
    check('start level follows the graphics card, never against a choice', c == {'newRtx': 3, 'oldRtx': 3, 'chosen': 2, 'lowered': 2, 'newUhd': 1, 'oldUhd': 2, 'was1': 1}, c)
    c = await pg.evaluate("() => { const G = __df.GFX, U = __df.UI, t = window.__DF_TEST__; window.__DF_TEST__ = false; U.prefs.autoQ = true; U.prefs.quality = 3; G.set(3); G.dynamic = true; const o = [[G.q, G.level]]; for (let i = 0; i < 12; i++) { G.tick(0.8); if (i % 4 === 3) o.push([G.q, +G.level.toFixed(2)]); } G.set(3); G.tick(3); G.tick(0.016); G.tick(3); o.push([G.q, G.level]); window.__DF_TEST__ = t; G.dynamic = false; return o; }"); check('less than two pictures per second: resolution, then the level goes down; single pauses do not count', c == [[3, 1], [3, 0], [2, 1], [2, 0], [3, 1]], c)
    await pg.evaluate("() => document.getElementById('pauseBtn').click()"); await pg.click('#fullBtn2'); await pg.wait_for_timeout(500); f = await pg.evaluate("() => [!!document.fullscreenElement, document.getElementById('fullBtn2').textContent]"); await pg.click('#fullBtn2'); await pg.wait_for_timeout(500); g = await pg.evaluate("() => [!!document.fullscreenElement, document.getElementById('fullBtn2').textContent]"); check('full screen on and off', f == [True, '離開全螢幕'] and g == [False, '全螢幕'], [f, g]); await pg.context.close()


# the corner displays stay clear of the status line, of each other, of the figures of the HUD and of the edges
FIT = """async () => { const d = window.__df, H = d.HUD, W = innerWidth, h = innerHeight, r = [...document.querySelectorAll('#disp canvas')].map(c => c.getBoundingClientRect()).filter((_, i) => i % 2), u = H.u, box = q => [q.left, q.top, q.right, q.bottom].map(Math.round), o = { left: r.slice(0, 2).map(box), right: r.slice(2).map(box), pct: Math.round(r[0].height / h * 100) }; const F = H.F, bad = [];
  if (r.length !== 4) bad.push('displays ' + r.length); if (r[1].left < r[0].right) bad.push('left ones overlap'); if (r[1].right > W / 2 - 172 * u) bad.push('status line'); if (r[3].left < W / 2 + 172 * u) bad.push('status line right'); for (const q of r) if (q.left < 0 || q.bottom > h || q.right > W) bad.push('outside'); const y0 = F.y + (104 + 22 + 17 * 3 + 6) * u, x0 = F.x - F.w - 80 * u; for (const q of r.slice(0, 2)) if (q.top < y0 && q.right > x0 && q.left < x0 + 80 * u) bad.push('data block'); o.bad = bad; o.hidden = document.getElementById('disp').hidden; return o; }"""


PROP = "() => { const d = window.__df, u = d.HUD.u, r = [...document.querySelectorAll('#disp canvas')].map(c => c.getBoundingClientRect()), e = Math.max(...r.map(q => q.right)); return { n: r.length, right: Math.round(e), bar: Math.round(innerWidth / 2 - 97 * u), small: Math.round(Math.min(...r.map(q => q.width))) }; }"


async def fit(b):
    for dpr, sizes in ((1, ((1920, 1080), (1920, 950), (1366, 650), (1280, 600), (1024, 700), (2560, 1300), (3440, 1300), (3840, 2000))), (1.25, ((1536, 730),))):
        pg = await page(b, *sizes[0], device_scale_factor=dpr); await pg.evaluate("() => { __df.UI.prefs.pBots = 0; __df.UI.setEra('jet'); }"); await pg.click('#tabPractice'); await pg.click('#goBtn')
        for w, h in sizes: await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(700); s = await pg.evaluate(FIT); check(f'{w} x {h}: displays fit, radar is {s["pct"]} % of the height', not s['bad'] and not s['hidden'], s if s['bad'] else s['left'])
        if dpr == 1:   # piston fighters: chart and three round dials left of the hull bar
            await pg.evaluate("() => { const d = __df; d.Game.me.setAircraft(d.AC_BY_ID.spit); }")
            for w, h in ((1920, 1080), (1366, 650), (1280, 720), (1024, 700)): await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(500); s = await pg.evaluate(PROP); check(f'{w} x {h}, piston fighter: dials clear of the hull bar', s['n'] == 4 and s['right'] <= s['bar'] and s['small'] > 48, s)
        await pg.context.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS); import sys
        for f in (mouse, settings, fit):
            if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: await f(b)
        await b.close()
    print('ALL PASS' if not fails else 'FAILED: ' + '; '.join(fails))
asyncio.run(main())
raise SystemExit(1 if fails else 0)
