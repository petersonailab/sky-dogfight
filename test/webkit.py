"""The game in WebKit, the engine of Safari: loads twice (the second time without downloading a model), flies, looks into the cockpit.
Linux:  apt-get install -y --no-install-recommends webkit2gtk-driver xvfb libgl1-mesa-dri
python3 test/webkit.py [address [aircraft]]      pictures: test/shots/wk_*.png"""
import base64, json, os, subprocess, sys, time, urllib.error, urllib.request
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots'); os.makedirs(SHOTS, exist_ok=True); PORT = 4455
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8765/test/game.html'; AC = sys.argv[2] if len(sys.argv) > 2 else 'f22'
BIN = next((p for p in ('/usr/lib/x86_64-linux-gnu/webkitgtk-6.0/MiniBrowser', '/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser') if os.path.exists(p)), None)


def req(m, p, d=None, t=110):
    r = urllib.request.Request(f'http://127.0.0.1:{PORT}{p}', method=m, data=None if d is None else json.dumps(d).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=t) as f: return json.loads(f.read())['value']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode()[:500])


def main():
    env = dict(os.environ, DISPLAY=':97', LIBGL_ALWAYS_SOFTWARE='1', WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS='1', GDK_BACKEND='x11', NO_AT_BRIDGE='1', no_proxy='127.0.0.1,localhost', NO_PROXY='127.0.0.1,localhost'); no = subprocess.DEVNULL
    x = subprocess.Popen(['Xvfb', ':97', '-screen', '0', '1140x780x24', '+extension', 'GLX'], stdout=no, stderr=no); time.sleep(1.2); d = subprocess.Popen(['WebKitWebDriver', f'--port={PORT}'], env=env, stdout=no, stderr=no); time.sleep(1.2); s = None; bad = []
    try:
        v = req('POST', '/session', {'capabilities': {'alwaysMatch': {'webkitgtk:browserOptions': {'binary': BIN, 'args': ['--automation']}}}}); s = '/session/' + v['sessionId']; print('WebKit', v['capabilities'].get('browserVersion')); req('POST', s + '/timeouts', {'script': 100000, 'pageLoad': 100000})
        js = lambda c: req('POST', s + '/execute/sync', {'script': c, 'args': []}); go = lambda u: req('POST', s + '/url', {'url': u}); shot = lambda n: open(os.path.join(SHOTS, n), 'wb').write(base64.b64decode(req('GET', s + '/screenshot')))
        def frames(n):
            f, t = js('return __df.R.frame'), time.time()
            while js('return __df.R.frame') < f + n and time.time() - t < 40: time.sleep(0.15)
        go(URL); js("localStorage.setItem('skydogfight.v1', JSON.stringify({ quality: 3, autoQ: false, tab: 'practice', acJet: '%s', pBots: 3 }));" % AC)
        for visit in (1, 2):
            go(URL + f'?visit{visit}'); t = time.time(); js("window.__err = []; window.addEventListener('error', e => window.__err.push(String(e.message))); window.addEventListener('unhandledrejection', e => window.__err.push('rejected ' + e.reason)); const c = console.error; console.error = (...a) => { window.__err.push(a.join(' ').slice(0, 300)); c(...a); };")
            while not js('return !!(window.__df && __df.Main.ready)'): time.sleep(0.2)
            js("const g = __df.GFX; g.dynamic = false; g.setLevel = () => {}; window.__k = [g.scale, g.ss, g.msaa]; g.scale = g.ss = 0.12; g.msaa = 0;")   # tiny pictures while the models arrive
            while js('return Object.keys(__df.HD.models).length') < 15 and time.time() - t < 50: time.sleep(0.4)
            n, k = js('return Object.keys(__df.HD.models).length'), js("return performance.getEntriesByType('resource').filter(e => /models\\//.test(e.name)).length"); print(f'visit {visit}: {n} of 15 models after {time.time() - t:.0f} s, {k} asked for on the network')
            if n < 15 or (visit == 2 and k): bad.append(f'visit {visit}')
        js("const g = __df.GFX; [g.scale, g.ss, g.msaa] = window.__k;"); frames(3); shot('wk_menu.png'); js("document.getElementById('goBtn').click();"); frames(2)
        js("const G = __df.Game; G.brains.clear(); G.damageLocal = () => {}; __df.Input.apply = () => {}; G.me.pos.set(500, 2300, 800); G.bots.forEach((b, i) => { b.pos.set(300 + i * 260, 2350 + i * 40, -900 - i * 500); b.vel.set(0, 0, -200); }); __df.W.dropFlares(G.me, 0);"); frames(5); shot('wk_fly.png')
        if AC == 'f22': js("const me = __df.Game.me; me.mslCd = 0; me.wsel = 'rad'; __df.W.fire(me, performance.now());"); frames(4); shot('wk_bay.png'); bad += [] if js('return !!__df.HUD.bayR') else ['bay camera']; frames(20)   # the open weapon bay in its small picture
        js('__df.CAM.mode = 1;'); frames(8); shot('wk_cockpit.png')
        e = js('return __df.R.gl.getError()'), js('return window.__err'); print('WebGL error', e[0], 'script errors', e[1]); bad += ['errors'] if e[0] or e[1] else []
    finally:
        for f in (lambda: s and req('DELETE', s, None, 10), d.terminate, x.terminate):
            try: f()
            except Exception: pass
    print('ALL PASS' if not bad else 'FAILED: ' + '; '.join(bad))
main()
