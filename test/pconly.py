"""Who may play: phones and tablets get a note (and load nothing), every kind of computer gets the game. python3 test/pconly.py"""
import asyncio, json, os
from playwright.async_api import async_playwright
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots'); os.makedirs(SHOTS, exist_ok=True); fails = []
WIN = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
TOUCH = dict(has_touch=True, is_mobile=True)
KINDS = [  # name, may play, context options, what the media queries answer (None: as the browser does), touch points
    ('iPhone', False, dict(viewport={'width': 393, 'height': 760}, user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/140.0 Mobile/15E148 Safari/604.1', **TOUCH), None, 5),
    ('Android phone', False, dict(viewport={'width': 412, 'height': 800}, user_agent='Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36', **TOUCH), None, 5),
    ('Android phone with a pen (says it has a fine pointer)', False, dict(viewport={'width': 412, 'height': 800}, user_agent='Mozilla/5.0 (Linux; Android 15; SM-S938B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36', **TOUCH), {'(pointer: coarse)': True, '(any-pointer: fine)': True}, 5),
    ('phone asking for the desktop site', False, dict(viewport={'width': 980, 'height': 1700}, user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36', **TOUCH), {'(pointer: coarse)': True, '(any-pointer: fine)': False}, 5),
    ('iPad', False, dict(viewport={'width': 1024, 'height': 700}, user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15', has_touch=True), {'(pointer: coarse)': True, '(any-pointer: fine)': False}, 5),
    ('Windows computer', True, dict(viewport={'width': 1366, 'height': 650}, user_agent=WIN), {'(pointer: coarse)': False, '(any-pointer: fine)': True}, 0),
    ('Windows laptop with a touch screen', True, dict(viewport={'width': 1366, 'height': 650}, user_agent=WIN, has_touch=True), {'(pointer: coarse)': False, '(any-pointer: fine)': True}, 10),
    ('the same folded into a tablet, touchpad still there', True, dict(viewport={'width': 1366, 'height': 650}, user_agent=WIN, has_touch=True), {'(pointer: coarse)': True, '(any-pointer: fine)': True}, 10),
    ('Mac', True, dict(viewport={'width': 1440, 'height': 800}, user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15'), {'(pointer: coarse)': False, '(any-pointer: fine)': True}, 0),
]


async def one(b, i, name, play, opt, media, tp):
    ctx = await b.new_context(**opt); pg = await ctx.new_page(); errs, asked = [], []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.on('request', lambda r: asked.append(r.url) if '/models/' in r.url else None)
    await pg.add_init_script("(() => { const M = %s; Object.defineProperty(Navigator.prototype, 'maxTouchPoints', { get: () => %d }); if (M) { const f = window.matchMedia.bind(window); window.matchMedia = q => (q in M ? { matches: M[q], addEventListener() {}, addListener() {} } : f(q)); } })()" % (json.dumps(media), tp))
    await pg.goto('http://127.0.0.1:8765/index.html?mqtt=ws://127.0.0.1:9/mqtt#ABCD'); await pg.wait_for_timeout(2500 if not play else 4000)
    st = await pg.evaluate("() => { const v = id => { const e = document.getElementById(id); return !!e && !e.hidden && getComputedStyle(e).display !== 'none'; }; return { note: v('pcOnly'), menu: v('menu'), chips: document.querySelectorAll('#chips button').length, url: document.getElementById('pcUrl').textContent }; }")
    ok = (st['note'] and not st['menu'] and not st['chips'] and not asked and st['url'].endswith('#ABCD')) if not play else (not st['note'] and st['menu'] and st['chips'] > 5)
    print('PASS' if ok and not errs else 'FAIL', name, '->', 'game' if play else 'note', '' if ok else st, errs or '')
    if not ok or errs: fails.append(name)
    if i < 1: await pg.screenshot(path=os.path.join(SHOTS, 'pconly.png'))
    await ctx.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        for i, k in enumerate(KINDS): await one(b, i, *k)
        await b.close()
    print('ALL PASS' if not fails else 'FAILED: ' + '; '.join(fails))
asyncio.run(main())
raise SystemExit(1 if fails else 0)
