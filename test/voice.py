"""Warning receiver (and the cockpit voice, when its words are in the game: see tools/voice/make.py), heard with the game's own mixer (computed off-line, no pictures, no loudspeaker): aimed at = slow alarm,
locked = "lock lock lock" without end, missile = "missile missile missile" at once and a faster alarm, and silence when there is no reason
any more, in the menu and after being shot down.  python3 test/voice.py [webkit] [out.wav]      webkit: in the engine of Safari (setup: see test/webkit.py)
python3 test/voice.py net      two players in one room: what one of them does to the other is heard over there"""
import asyncio, base64, json, os, subprocess, sys, time, urllib.request, wave
import numpy as np
from playwright.async_api import async_playwright
JS = r'''async () => { const d = window.__df, G = d.Game, AU = d.AU, H = d.HUD, W = d.W, UI = d.UI; d.Main.frame = () => {}; const R = 48000, secs = 30, C = window.OfflineAudioContext || window.webkitOfflineAudioContext, o = new C(1, secs * R, R), go = o.resume.bind(o); if (!o.suspend) return { skip: 'no OfflineAudioContext.suspend' };
  window.AudioContext = function () { return o; }; G.start('practice', { mode: 'ffa', lim: 999, era: 'jet', bots: 2, diff: 1 }); const me = G.me, [b, c] = G.bots, now0 = performance.now(); AU.ctx = null; const t0 = performance.now(); AU.init(); const init = performance.now() - t0; AU.setVolume(0.7); AU.say = true;
  me.setAircraft(d.AC_BY_ID.idf); me.alive = true; me.invUntil = 0; me.g = 1; const fly = y => { me.pos.set(0, y, 0); me.vel.set(0, 0, -260); me.q.set(0, 0, 0, 1); }; fly(3000); for (const p of [b, c]) { p.alive = true; p.pos.set(0, 3000, -9000); p.vel.set(0, 0, 250); p.lock.t = null; p.lock.locked = false; }
  const aim = (p, s) => { p.lock.t = s ? me : null; p.lock.locked = s === 2; }, log = []; let M = null, k = 0; const shoot = (y, z, v) => { M = { alive: true, broke: false, t: 0.1, local: true, target: me, pos: me.pos.clone().set(0, y, z), vel: me.vel.clone().set(0, 0, v), def: {} }; W.missiles.push(M); }, gone = () => { W.missiles.length = 0; M = null; };
  // what happens when (s)
  const plan = [[1, () => aim(b, 1)], [2.5, () => aim(b, 2)], [7, () => shoot(3000, -6900, 2000)], [10, () => { gone(); me.evaded = now0 + 10000; }], [13, () => aim(b, 0)], [14.5, () => aim(b, 2)], [14.53, () => aim(b, 0)], [16, () => aim(b, 2)], [17.5, () => { UI.paused = true; }], [19, () => { UI.paused = false; }], [20, () => { me.alive = false; }], 
    [21.5, () => { me.alive = true; aim(b, 0); fly(60); me.vel.y = -40; }], [23.5, () => shoot(60, -9000, 900)], [27, () => { gone(); fly(3000); }], [27.5, () => { AU.say = false; aim(b, 2); }]];
  const tick = () => { const t = o.currentTime; while (k < plan.length && plan[k][0] <= t) plan[k++][1](); if (M) M.pos.z += M.vel.z / 60; H.draw(now0 + t * 1000, 1 / 60); log.push([t, AU.al.level]); };
  tick(); for (let t = 1 / 60; t < secs - 0.02; t += 1 / 60) o.suspend(t).then(() => { tick(); go(); });
  const said = AU.vo.said, all = []; const push = said.push.bind(said); said.push = q => { all.push(q); return push(q); }; const x = (await o.startRendering()).getChannelData(0), u = new Int16Array(x.length); for (let i = 0; i < x.length; i++) u[i] = Math.max(-1, Math.min(1, x[i])) * 32767; const by = new Uint8Array(u.buffer); let s = ''; for (let i = 0; i < by.length; i += 32768) s += String.fromCharCode(...by.subarray(i, i + 32768)); return { init, all, log, voice: !!AU.words, pcm: btoa(s) }; }'''


URL = 'http://127.0.0.1:8765/test/game.html?lowpoly'


async def chromium():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await (await b.new_context(viewport={'width': 900, 'height': 560})).new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Game', timeout=30000); await pg.wait_for_timeout(700); r = await pg.evaluate(JS); await b.close(); return r, errs


def webkit():
    env = dict(os.environ, DISPLAY=':96', LIBGL_ALWAYS_SOFTWARE='1', WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS='1', GDK_BACKEND='x11', NO_AT_BRIDGE='1', no_proxy='127.0.0.1,localhost', NO_PROXY='127.0.0.1,localhost'); no = subprocess.DEVNULL; BIN = next(p for p in ('/usr/lib/x86_64-linux-gnu/webkitgtk-6.0/MiniBrowser', '/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser') if os.path.exists(p))
    def req(m, p, d=None):
        with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:4456' + p, method=m, data=None if d is None else json.dumps(d).encode(), headers={'Content-Type': 'application/json'}), timeout=100) as f: return json.loads(f.read())['value']
    x = subprocess.Popen(['Xvfb', ':96', '-screen', '0', '1000x700x24'], stdout=no, stderr=no); time.sleep(1); d = subprocess.Popen(['WebKitWebDriver', '--port=4456'], env=env, stdout=no, stderr=no); time.sleep(1); s = None
    try:
        s = '/session/' + req('POST', '/session', {'capabilities': {'alwaysMatch': {'webkitgtk:browserOptions': {'binary': BIN, 'args': ['--automation']}}}})['sessionId']; req('POST', s + '/timeouts', {'script': 90000, 'pageLoad': 60000}); req('POST', s + '/url', {'url': URL}); time.sleep(1.5)
        return req('POST', s + '/execute/async', {'script': 'const done = arguments[arguments.length - 1]; (' + JS + ')().then(done, e => done({ skip: "FAILED " + e + " " + e.stack }));', 'args': []}), []
    finally:
        for f in (lambda: s and req('DELETE', s), d.terminate, x.terminate):
            try: f()
            except Exception: pass


async def net():
    ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required']; res = []
    def ok(name, v, x=''): res.append(bool(v)); print('ok    ' if v else 'FAILED', name, '|', x)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS); ctx = await b.new_context(viewport={'width': 420, 'height': 260}); errs = []; P = []
        for n in ('Alpha', 'Bravo'):
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); await pg.goto(URL); await pg.wait_for_function('window.__df && __df.Env.ready && __df.Net.status === "ready"', timeout=60000)
            await pg.evaluate("""n => { const d = window.__df; d.Main.renderWorld = () => {}; d.UI.renderHangar = () => {}; d.Input.apply = () => {}; document.getElementById('nameIn').value = n; document.getElementById('tabOnline').click(); document.getElementById('codeIn').value = 'VOI1'; document.getElementById('codeIn').dispatchEvent(new Event('input')); d.UI.prefs.acJet = 'f16'; d.UI.setEra('jet'); }""", n); await pg.click('#goBtn'); P.append(pg)
        A, B = P
        for pg in P: await pg.wait_for_function('__df.Game.planes.length > 1 && __df.Main.done', timeout=40000)
        # Bravo flies straight on and writes down what is heard; Alpha follows 9 km behind, his radar locks by itself, 3 s later he fires
        await B.evaluate("""() => { const d = window.__df, G = d.Game, me = G.me, AU = d.AU; G.damageLocal = () => {}; let last = performance.now(); me.pos.set(0, 4000, 0); me.physics = () => { const n = performance.now(), dt = Math.min(0.1, (n - last) / 1000); last = n; me.invUntil = 0; me.g = 1; me.vel.set(0, 0, -230); me.pos.addS(me.vel, dt); me.speed = 230; me.q.set(0, 0, 0, 1); };
          const H = window.__heard = { level: [], word: [] }, warn = AU.warn.bind(AU); let l = -1; AU.warn = (a, m) => { warn(a, m); if (AU.al.level !== l) { l = AU.al.level; H.level.push([l, Date.now()]); } }; const s = AU.vo.said, push = s.push.bind(s); s.push = q => { H.word.push([q[0], Date.now()]); return push(q); }; }""")
        t = await A.evaluate("""async () => { const d = window.__df, G = d.Game, me = G.me, W = d.W, wait = f => new Promise((r, no) => { const t0 = Date.now(), q = () => (f() ? r(Date.now()) : Date.now() - t0 > 20000 ? no(new Error('timeout ' + f)) : setTimeout(q, 8)); q(); }); const T = G.planes.find(p => !p.local); me.wsel = 'rad'; me.mR = 4; me.mslCd = 0; let gap = 14000;
          me.physics = () => { me.invUntil = 1e15; me.pos.copy(T.pos); me.pos.z += gap; me.vel.set(0, 0, -230); me.speed = 230; me.q.set(0, 0, 0, 1); }; await new Promise(r => setTimeout(r, 1500)); gap = 9000; const aim = await wait(() => me.lock.t === T), lock = await wait(() => me.lock.locked); await new Promise(r => setTimeout(r, 3000)); const m = W.fire(me, performance.now()), fire = Date.now(); if (!m && !W.missiles.length) throw new Error('no missile'); const end = await wait(() => !W.missiles.length); return { aim, lock, fire, end }; }""")
        await B.wait_for_timeout(300); H = await B.evaluate('__heard'); st = await B.evaluate('__df.AU.ctx.state'); L, S = H['level'], H['word']; at = lambda n, t0: next(((x[1] - t0) / 1000 for x in L if x[0] == n and x[1] > t0 - 100), None); w = lambda n, a, z: [x[1] for x in S if x[0] == n and a <= x[1] < z]
        q = at(1, t['aim']); ok('online: aimed at, the slow alarm', q is not None and q < 1, f'after {q} s'); q = at(2, t['lock']); k = w('lock', t['lock'], t['fire']); V = await B.evaluate('!!__df.AU.words'); ok('online: locked, ' + ('"lock" without end' if V else 'the faster alarm and no voice'), q is not None and q < 1 and (len(k) >= 3 if V else not S), f'after {q} s, {len(k)} words in 3 s')
        q = at(3, t['fire']); k = w('missile', t['fire'], t['end']); ok('online: the other one fires, ' + ('"missile"' if V else 'the hectic alarm'), q is not None and q < 0.6 and (len(k) >= 3 if V else not S), f'after {q} s, {len(k)} words during the {(t["end"] - t["fire"]) / 1000:.1f} s of its flight'); k = [x[0] for x in L if t['fire'] - 100 < x[1] < t['end'] + 100]; ok('online: faster just before it arrives, without wavering', ''.join(map(str, k)).startswith('34') and k.count(4) == 1, k); print(json.dumps({'failed': res.count(False), 'audio': st, 'errors': errs[:5]})); await b.close()


def main():
    if 'net' in sys.argv: return asyncio.run(net())
    kind = 'webkit' if 'webkit' in sys.argv else 'chromium'; out = next((a for a in sys.argv[1:] if a.endswith('.wav')), None); res = []
    def ok(name, v, x=''): res.append(bool(v)); print('ok    ' if v else 'FAILED', name, '|', x)
    r, errs = webkit() if kind == 'webkit' else asyncio.run(chromium())
    if r.get('skip'): print(r['skip'], errs[:3]); return
    x = np.frombuffer(base64.b64decode(r['pcm']), np.int16) / 32768; R = 48000; S = r['all']; L = r['log']
    if out: w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(base64.b64decode(r['pcm'])); w.close()
    db = lambda a, b: 20 * np.log10(np.sqrt(np.mean(x[int(a * R):int(b * R)] ** 2)) + 1e-9)
    V = r['voice']; at = lambda n, a: next((t - a for t, l in L if t >= a and l == n), 9)
    says = lambda a, b: [q for q in S if a <= q[1] < b]; ids = lambda a, b: ''.join(q[0][0] for q in says(a, b)); lev = lambda a, b: sorted({l for t, l in L if a <= t < b})
    ok('quiet while nobody cares', db(0, 1) < -80 and not says(0, 2.5), f'{db(0, 1):.0f} dB')
    ok('aimed at: the slow alarm, no words', lev(1.2, 2.45) == [1] and db(1.2, 2.45) > -40 and not says(1, 2.5), f'{db(1.2, 2.45):.0f} dB')
    if not V:
        ok('no voice at all', not S, S[:3]); ok('locked: the faster alarm', at(2, 2.5) < 0.2 and lev(2.75, 7) == [2] and db(2.75, 7) > -36, f'after {at(2, 2.5):.2f} s, {db(2.75, 7):.0f} dB'); ok('missile: the hectic alarm at once', at(3, 7) < 0.1 and db(7.1, 9.9) > -32, f'after {at(3, 7) * 1000:.0f} ms, {db(7.1, 9.9):.0f} dB'); ok('missile: faster still as it comes closer', lev(7.05, 9.9) == [3, 4], lev(7.05, 9.9))
        ok('missile shaken off, radar still on us: back to the slower one after the chime', 0.4 < at(2, 10) < 0.8 and lev(10.9, 13) == [2], f'after {at(2, 10):.2f} s'); ok('radar gone: silence', db(14, 14.5) < -80, f'{db(14, 14.5):.0f} dB'); ok('a lock of 0.03 s is not worth a sound', db(14.6, 16) < -80, f'{db(14.6, 16):.0f} dB')
        ok('paused: silence', db(18.2, 19) < -80, f'{db(18.2, 19):.0f} dB'); ok('goes on after the pause', lev(19.3, 20) == [2] and db(19.3, 20) > -36, lev(19.3, 20)); ok('shot down: silence', db(20.8, 21.5) < -80, f'{db(20.8, 21.5):.0f} dB')
        return rest(x, R, r, kind, errs, ok, res, db, lev)
    q = says(2.5, 7.02); gap = np.diff([w[1] for w in q]); ok('locked: "lock" without end', len(q) >= 7 and all(w[0] == 'lock' for w in q) and q[0][1] < 2.8 and gap.max() < 0.85, f'{len(q)} words in 4.5 s, the first after {q[0][1] - 2.5:.2f} s, at most {gap.max():.2f} s from one to the next' if len(q) > 1 else q)
    q = says(7, 10); ok('missile: at once, and nothing else', len(q) >= 4 and all(w[0] == 'missile' for w in q) and q[0][1] - 7 < 0.1, f'{len(q)} words, the first after {(q[0][1] - 7) * 1000:.0f} ms' if q else 'silent'); ok('missile: the alarm gets faster as it comes closer', lev(7.05, 9.9) == [3, 4], lev(7.05, 9.9))
    q = says(10, 13); k = [w[1] for w in q if w[0] == 'lock']; ok('missile shaken off, radar still on us: back to "lock" right after the chime', len(k) >= 3 and 0.4 < k[0] - 10 < 0.8 and all(w[0] == 'lock' for w in q if w[1] > 10.1), f'{ids(10, 13)}, after {k[0] - 10:.2f} s' if k else 'silent')
    ok('radar gone: silence', db(14, 14.5) < -80 and not says(13.3, 14.5), f'{db(14, 14.5):.0f} dB'); ok('a lock of 0.03 s is not worth a word', db(14.6, 16) < -80 and not says(14.5, 16), f'{db(14.6, 16):.0f} dB')
    ok('paused: silence', db(18.2, 19) < -80 and not says(17.7, 19), f'{db(18.2, 19):.0f} dB'); ok('goes on after the pause', 'l' in ids(19, 20), ids(19, 20)); ok('shot down: silence', db(20.8, 21.5) < -80 and not says(20.2, 21.5), f'{db(20.8, 21.5):.0f} dB')
    ok('close to the ground: "pull up"', ids(21.5, 23.5).startswith('pp'), ids(21.5, 23.5)); q = says(23.5, 27); m = [w[1] for w in q if w[0] == 'missile']; ok('missile and ground: in turn', 'mmmpp' in ids(23.5, 27) and m[0] - 23.5 < 0.65, f'{ids(23.5, 27)}, the missile after {m[0] - 23.5:.2f} s' if m else 'no word about the missile')
    ok('voice switched off: only the alarm', not says(27.6, 30) and lev(28, 29.9) == [2] and db(28, 29.9) > -36, f'{db(28, 29.9):.0f} dB')
    rest(x, R, r, kind, errs, ok, res, db, lev)


def rest(x, R, r, kind, errs, ok, res, db, lev):
    # the alarm is the one of the recording: C sharp 5 and F sharp 4 in turn, 0.2655 s a round
    z = x[int(28 * R):int(29.9 * R)]; F = np.abs(np.fft.rfft(z * np.hanning(len(z)))); f = np.fft.rfftfreq(len(z), 1 / R); peak = lambda c: f[(f > c - 40) & (f < c + 40)][np.argmax(F[(f > c - 40) & (f < c + 40)])]; p = [peak(c) for c in (554.4, 740, 1109.4)]
    n = int(0.012 * R); e = np.abs(np.convolve(z * np.exp(-2j * np.pi * 554.365 * np.arange(len(z)) / R), np.hanning(n), 'same')); e -= e.mean(); ac = np.correlate(e[::48], e[::48], 'full')[len(e[::48]) - 1:]; per = (150 + np.argmax(ac[150:400])) / 1000
    ok('the two notes and the rhythm of the recording', abs(p[0] - 554.4) < 4 and abs(p[1] - 740) < 4 and abs(per - 0.2655) < 0.004, f'{p[0]:.0f}, {p[1]:.0f}, {p[2]:.0f} Hz, one round {per * 1000:.0f} ms')
    ok('loud, but not distorted', 0.25 < np.abs(x).max() < 0.95, f'peak {np.abs(x).max():.2f}'); ok('prepared quickly', r['init'] < 250, f"{r['init']:.0f} ms"); print(json.dumps({'browser': kind, 'failed': res.count(False), 'errors': errs[:5]}))


main()
