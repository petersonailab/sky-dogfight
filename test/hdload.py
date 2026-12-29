"""How the detailed models come over the line: slow, broken or silent connections, missing files, and the next visit. python3 test/hdload.py [slow] [again] [broken] [silent] [stuck] [missing]"""
import asyncio, json, os, sys, time
from playwright.async_api import async_playwright
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--use-gl=angle"]
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots'); os.makedirs(SHOTS, exist_ok=True); fails = []


def check(name, ok, st=None):
    print(('PASS ' if ok else 'FAIL ') + name, json.dumps(st, ensure_ascii=False) if st is not None else '', flush=True)
    if not ok: fails.append(name)


SMALL = "() => { const q = setInterval(() => { if (window.__df) { const g = __df.GFX; g.dynamic = false; g.setLevel = () => {}; g.most = () => 0.15; clearInterval(q); } }, 1); }"
ST = "() => { const H = __df.HD, n = document.getElementById('hdNote'), c = {}; for (const k in H.state) c[H.state[k]] = (c[H.state[k]] || 0) + 1; return { f22: H.state.f22, got: +(H.got.f22 || 0).toFixed(2), note: n.hidden ? '' : n.querySelector('span').textContent, retry: !n.hidden && !n.querySelector('button').hidden, fine: !!H.own.f22, all: c, error: H.error }; }"
PICK = "() => { [...document.querySelectorAll('#chips button')].find(b => /F-22/.test(b.textContent)).click(); }"


async def visit(ctx, asked, mbit=0, first='f15', gate=None):
    pg = await ctx.new_page(); pg.on('pageerror', lambda e: check('page error: ' + str(e)[:200], False)); pg.on('request', lambda r: asked.append(r.url.split('/models/')[1]) if '/models/' in r.url else None)
    await pg.add_init_script("if (!localStorage.getItem('skydogfight.v1')) localStorage.setItem('skydogfight.v1', JSON.stringify({ quality: 3, autoQ: false, tab: 'practice', acJet: '%s' }))" % first)
    if gate: await pg.route('**/models/**', gate)
    if mbit: cdp = await ctx.new_cdp_session(pg); await cdp.send('Network.enable'); await cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 40, 'downloadThroughput': mbit * 125000, 'uploadThroughput': 1e6})
    await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.evaluate(SMALL); await pg.wait_for_function('window.__df && __df.Main.ready', timeout=60000); return pg


async def new(b): return await b.new_context(viewport={'width': 1000, 'height': 560})


async def slow(b):
    ctx = await new(b); asked = []; pg = await visit(ctx, asked, 3); await pg.wait_for_timeout(1200); before = await pg.evaluate(ST); others = {a.split('?')[0] for a in asked}; await pg.evaluate(PICK); t = time.time(); notes = []; there = n = 0
    while time.time() - t < 30:
        s = await pg.evaluate(ST)
        if s['note'] and s['note'] not in notes: notes.append(s['note']); await pg.screenshot(path=os.path.join(SHOTS, 'hdnote.png')) if len(notes) == 2 else None
        if not there and (s['got'] >= 1 or s['f22'] == 'ready'): there = time.time() - t; n = len(set(asked))   # the file has arrived; making the model of it takes longer on a slow computer
        if s['f22'] == 'ready': break
        await pg.wait_for_timeout(120)
    size = lambda n: os.path.getsize(os.path.join(os.path.dirname(SHOTS), '..', 'models', n)); own = size('f22.bin'); most = 1 + (own + sum(min(own, size(n)) for n in others)) / 375000   # (it shares the line evenly with the files that were on their way when it was picked; all files together take a minute)
    check('slow line (3 Mbit/s): the chosen aircraft does not wait for the others', s['f22'] == 'ready' and 0 < there < most and n < 6, {'seconds': round(there, 1), 'at most': round(most, 1), 'model ready after': round(time.time() - t, 1), 'files asked for until then': n, 'state before': before['f22'], 'on their way before': sorted(others)})
    check('progress is shown, with the better stand-in', any('%' in x for x in notes) and s['fine'], notes[:6]); await ctx.close()


async def again(b):
    ctx = await new(b); a1, a2 = [], []
    pg = await visit(ctx, a1); await pg.evaluate("async () => { const C = await caches.open('skydogfight-models'); await C.put('../models/f22.bin?v=0ld', new Response('old')); }"); await pg.wait_for_function("Object.keys(__df.HD.models).length === 16", timeout=60000); await pg.wait_for_timeout(600)
    k = await pg.evaluate("async () => (await (await caches.open('skydogfight-models')).keys()).map(r => r.url.split('/models/')[1])"); check('all files are kept in the browser, older versions go', len(k) == 16 and all('?v=' in x for x in k) and not any('0ld' in x for x in k), len(k)); await pg.close()
    pg = await visit(ctx, a2); t = time.time(); await pg.wait_for_function("Object.keys(__df.HD.models).length === 16", timeout=60000); check('next visit: nothing is downloaded again', not a2 and len(set(a1)) == 16, {'first visit': len(a1), 'second': len(a2), 'seconds': round(time.time() - t, 1)}); await ctx.close()


async def broken(b):
    ctx = await new(b); n = {}
    async def gate(r):
        f = r.request.url.split('/')[-1].split('?')[0]; n[f] = n.get(f, 0) + 1
        if f == 'f22.bin' and n[f] <= 2: await r.abort('connectionreset')
        else: await r.continue_()
    pg = await visit(ctx, [], first='f22', gate=gate); await pg.wait_for_function("__df.HD.state.f22 === 'ready'", timeout=30000); await pg.wait_for_function("document.getElementById('hdNote').hidden", timeout=5000); s = await pg.evaluate(ST); check('connection lost twice: tried again by itself', n['f22.bin'] == 3 and s['f22'] == 'ready' and not s['note'], n['f22.bin']); await ctx.close()


async def silent(b):
    ctx = await new(b); n = {}
    async def gate(r):
        f = r.request.url.split('/')[-1].split('?')[0]; n[f] = n.get(f, 0) + 1
        if f in ('f22.bin', 'missiles.bin') and n[f] == 1: await asyncio.sleep(40); return
        await r.continue_()
    pg = await visit(ctx, [], first='f22', gate=gate); await pg.wait_for_timeout(7500); s = await pg.evaluate(ST); check('two files that never answer do not hold up the others', s['all'].get('ready', 0) >= 1, s['all']); await pg.wait_for_function("__df.HD.state.f22 === 'ready' && __df.HD.state.missiles === 'ready'", timeout=100000); check('no answer for twelve seconds: started over', n['f22.bin'] == 2 and n['missiles.bin'] == 2, [n['f22.bin'], n['missiles.bin']]); await ctx.close()


async def stuck(b):
    ctx = await new(b); pg = await ctx.new_page(); pg.on('pageerror', lambda e: check('page error: ' + str(e)[:200], False)); await pg.add_init_script("localStorage.setItem('skydogfight.v1', JSON.stringify({ quality: 3, autoQ: false, tab: 'practice', acJet: 'f16' })); const f = window.createImageBitmap.bind(window); window.createImageBitmap = (...a) => (a.length > 2 ? new Promise(() => {}) : f(...a));")   # cutting a picture never comes back
    await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.evaluate(SMALL); await pg.wait_for_function('window.__df && __df.Main.ready', timeout=60000); t = time.time(); await pg.wait_for_function("__df.HD.state.f16 === 'ready'", timeout=70000); check('a file that never turns into a model: done the plain way after a while', await pg.evaluate('__df.HD.plain'), round(time.time() - t, 1)); await ctx.close()


async def missing(b):
    ctx = await new(b); off = [True]
    async def gate(r):
        if 'f22.bin' in r.request.url and off[0]: await r.fulfill(status=404, body='')
        else: await r.continue_()
    pg = await visit(ctx, [], first='f22', gate=gate); await pg.wait_for_function("__df.HD.state.f22 === 'failed'", timeout=30000); await pg.wait_for_timeout(1500); s = await pg.evaluate(ST); check('file missing: said so, better stand-in, button to try again', s['retry'] and s['fine'] and '失敗' in s['note'], s); off[0] = False
    await pg.click('#hdNote button'); await pg.wait_for_function("__df.HD.state.f22 === 'ready' && (window.__f0 = window.__f0 || __df.R.frame) && __df.R.frame > window.__f0 + 1", timeout=30000); s = await pg.evaluate(ST); check('the button loads it', not s['note'], s['f22']); await pg.click('#setBtn'); await pg.wait_for_timeout(1300); c = await pg.evaluate("() => document.getElementById('cardNote').textContent"); check('settings show how many models are there', '精細模型' in c, c); await ctx.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        for f in (slow, again, broken, silent, stuck, missing):
            if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: await f(b)
        await b.close()
    print('ALL PASS' if not fails else 'FAILED: ' + '; '.join(fails))
asyncio.run(main())
raise SystemExit(1 if fails else 0)
