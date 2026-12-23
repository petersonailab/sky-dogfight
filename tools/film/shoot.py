"""Films the trailer inside the game, frame by frame. Shots: shots.js, camera crew: film.js.

python3 tools/film/shoot.py look <shot>[@seconds,seconds…] …     stills of moments, small, for a quick look -> <out>/look_<shot>.png
python3 tools/film/shoot.py try <shot>@seconds,… [sky:]x,y,z,heading …   one shot at several places (its `at`) -> <out>/try_<shot>.png
python3 tools/film/shoot.py draft [shot …]                       small moving pictures of whole shots -> <out>/draft/<shot>.mkv
python3 tools/film/shoot.py film [shot …]                        the real thing, 1920 x 804, 24 frames a second -> <out>/film/<shot>.mkv
python3 tools/film/shoot.py notes [shot …]                       what can be heard in each shot, for sound.py -> <out>/notes/<shot>.json
python3 tools/film/shoot.py turns [shot …]                       lists sudden turns of the camera and the aircraft (nothing is drawn; run it after changing a path)
options: -o folder for the pictures, -s 1920x804, -n (least) moments per frame, -j 2 (browsers at the same time), -t aircraft types to load, --again (film: also shots that are there already)"""
import asyncio, os, subprocess, sys, threading, time, json, http.server, queue
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cut
HERE = os.path.dirname(os.path.abspath(__file__)); ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--use-gl=angle', '--disable-background-timer-throttling', '--js-flags=--expose-gc']
CLOCK = """(() => { let T = null, held = false; const now = performance.now.bind(performance), raf = window.requestAnimationFrame.bind(window);
  performance.now = () => (T === null ? now() : T); window.__setT = x => { T = x; }; window.__real = now; window.__hold = x => { held = x; }; window.requestAnimationFrame = f => (held ? 0 : raf(f)); })();"""


class Box:   # receives the frames the page sends
    def __init__(self):
        self.q = {}; me = self
        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(s):
                d = s.rfile.read(int(s.headers['Content-Length'])); me.q.setdefault(s.path, queue.Queue()).put(d); s.send_response(200); s.send_header('Access-Control-Allow-Origin', '*'); s.send_header('Content-Length', '0'); s.end_headers()
            def log_message(s, *a): pass
        self.s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); self.port = self.s.server_address[1]; threading.Thread(target=self.s.serve_forever, daemon=True).start()
    def get(self, path): return self.q.setdefault(path, queue.Queue()).get(timeout=60)


def picture(d, w, h):   # half floats, bottom up -> display values 0..1, top down
    return np.nan_to_num(np.frombuffer(d, np.float16).reshape(h, w, 4)[::-1, :, :3].astype(np.float32))


def over(im, d):   # lays the instruments over the picture
    h, w = im.shape[:2]; o = np.frombuffer(d, np.uint8).reshape(h, w, 4).astype(np.float32) / 255; return im * (1 - o[:, :, 3:]) + o[:, :, :3] * o[:, :, 3:]


async def stage(pw, w, h, o, errs):
    b = await pw.chromium.launch(args=ARGS); pg = await b.new_page(viewport={'width': w, 'height': h}); pg.on('pageerror', lambda e: errs.append(str(e)[:600])); pg.on('console', lambda m: errs.append(m.text[:600]) if m.type == 'error' and 'ERR_' not in m.text else None)
    if o.get('models'):   # aircraft with finer paint (big.sh)
        for f in os.listdir(o['models']):
            if f.endswith('.bin'): await pg.route(f'**/models/{f}*', (lambda p: lambda r: r.fulfill(path=p, content_type='application/octet-stream'))(os.path.join(o['models'], f)))
    await pg.add_init_script(CLOCK); await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.wait_for_function('window.__df && __df.Main.ready && __df.Env.volReady', timeout=90000)
    for f in ('film.js', 'shots.js'):
        p = os.path.join(HERE, f)
        if os.path.exists(p): await pg.evaluate(open(p).read())
    size = await pg.evaluate('o => Film.begin(o)', o)
    if o.get('models'): await pg.unroute_all()   # while there is a route, Playwright keeps a copy of every picture that is sent
    return b, pg, size


async def look(pw, names, out, w, h, o, code=''):
    errs = []; box = Box(); b, pg, size = await stage(pw, w, h, o, errs); import cv2; done = []
    if code: await pg.evaluate(code)
    for name in names:
        shot, _, ts = name.partition('@'); info = await pg.evaluate('n => { const s = Film.shots[n]; return s ? [s.dur, Film.fps] : null; }', shot)
        if not info: print('no shot', shot); continue
        ts = [float(x) for x in ts.split(',')] if ts else [info[0] / info[1] * k for k in (.03, .35, .65, .95)]; t0 = time.time(); ims = []
        await pg.evaluate('n => Film.open(Film.shots[n])', shot); at = 0
        for k, t in enumerate(ts):
            n = round(t * info[1]); await pg.evaluate('k => { if (k > 0) Film.skip(k); Film.frame(); return Film.send(u = "%s"); }'.replace('u = "%s"', f'"http://127.0.0.1:{box.port}/{shot}{k}"'), n - at); at = n + 1; im = np.clip(picture(box.get(f'/{shot}{k}'), w, h), 0, 1)
            if await pg.evaluate('Film.hud'): await pg.evaluate('u => Film.sendOver(u)', f'http://127.0.0.1:{box.port}/over'); im = over(im, box.get('/over'))
            ims.append((im[:, :, ::-1] * 255).astype(np.uint8).copy())
            cv2.putText(ims[-1], f'{shot} {t:.2f}', (8, 20), 0, .5, (0, 255, 255), 1, cv2.LINE_AA)
        c = 1 if len(ims) == 1 else 2; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); im = np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)]); p = f'{out}/look_{shot}.png'; cv2.imwrite(p, im); done.append(p); print(shot, f'{time.time() - t0:.0f} s', p, flush=True)
    if errs: print('ERRORS', errs[:4])
    await b.close(); return done



async def tryout(pw, name, places, out, w, h, o):   # one shot at several places: a small picture of each
    errs = []; box = Box(); b, pg, size = await stage(pw, w, h, o, errs); import cv2; ims = []; shot, _, ts = name.partition('@'); ts = [float(x) for x in ts.split(',')]
    for i, at in enumerate(places):
        sky, _, at = at.rpartition(':'); await pg.evaluate('([n, a, s]) => { const S = Film.shots[n]; S.at = a; if (s) S.sky = s; return Film.open(S); }', [shot, [float(x) for x in at.split(',')], sky]); k0 = 0
        for k, t in enumerate(ts):
            n = round(t * 24); await pg.evaluate('([k, u]) => { if (k > 0) Film.skip(k); Film.frame(); return Film.send(u); }', [n - k0, f'http://127.0.0.1:{box.port}/{i}.{k}']); k0 = n + 1
            im = np.clip(picture(box.get(f'/{i}.{k}'), w, h), 0, 1)
            if await pg.evaluate('Film.hud'): await pg.evaluate('u => Film.sendOver(u)', f'http://127.0.0.1:{box.port}/over'); im = over(im, box.get('/over'))
            ims.append((im[:, :, ::-1] * 255).astype(np.uint8).copy()); cv2.putText(ims[-1], f'{sky} {at} t{t}', (5, 14), 0, .4, (0, 255, 255), 1, cv2.LINE_AA)
    c = len(ts) if len(ts) > 1 else 2; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); p = f'{out}/try_{shot}.png'; cv2.imwrite(p, np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])); print(p, errs[:3]); await b.close()


async def notes(pw, names, out, o):   # plays the shots without drawing them and writes down what a microphone at the camera would hear
    errs = []; b, pg, _ = await stage(pw, 320, 134, o, errs)
    for n in names: r = await pg.evaluate('n => Film.notes(n)', n); json.dump(r, open(f'{out}/{n}.json', 'w')); print(n, len(r['rows']), [(e['t'], e['k']) for e in r['ev']][:12], errs[:2] or '', flush=True); errs.clear()
    await b.close()


async def turns(pw, names, o):   # plays the shots without drawing them, four steps a frame, and lists where a turn begins, ends or changes at once: a path whose speed or curvature jumps makes the nose snap
    errs = []; b, pg, _ = await stage(pw, 320, 134, o, errs)
    for name in names:
        r = await pg.evaluate("""async n => { const F = Film, C = F.df.R.cam, s = F.shots[n], out = []; F.ear = []; await F.open(s); F.ear = null; const row = (q, d) => [q.x, q.y, q.z, q.w, d];
          for (let k = 0; k < s.dur * 4; k++) { F.lens(F.t); const o = { camera: row(C.q, 0) }; for (const c in F.cast) { const p = F.cast[c], g = F.place(p.pos); if (p.alive && !p.wreck && g[2] > 0) o[c] = row(p.q, Math.hypot(...g)); } out.push(o); F.advance(1 / 96); } return out; }""", name); found = []
        for who in sorted({k for x in r for k in x}):
            at = [i for i, x in enumerate(r) if who in x]; a = np.array([r[i][who] for i in at]); p, q = a[:-1], a[1:]; w = (p[:, :4] * q[:, :4]).sum(1); s = np.where(w < 0, -8, 8)[:, None]
            v = p[:, 3:4] * q[:, :3] - q[:, 3:4] * p[:, :3] - np.cross(p[:, :3], q[:, :3]); rate = np.degrees(v * s); jump = np.linalg.norm(np.diff(rate, axis=0), axis=1)   # degrees a frame
            for i in np.where((jump > 1) & (a[1:-1, 4] < 400))[0]: found.append((float(jump[i]), who, at[i + 1] / 4, a[i + 1, 4]))
        best = {}
        for j, who, f, d in found: best[(who, int(f / 6))] = max(best.get((who, int(f / 6)), (0,)), (j, f, d))
        print(name, ' '.join(f'{who}@{f:.0f}: {j:.1f}' + (f' ({d:.0f} m away)' if d else '') for (who, _), (j, f, d) in sorted(best.items(), key=lambda x: x[1][1])) or 'smooth', errs[:2] or '', flush=True); errs.clear()
    await b.close()


def encoder(path, w, h, fine):
    c = ['-c:v', 'ffv1', '-level', '3', '-slices', '4', '-pix_fmt', 'gbrp10le'] if fine else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p']
    return subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le' if fine else 'rgb24', '-s', f'{w}x{h}', '-r', '24', '-i', '-', *c, path], stdin=subprocess.PIPE)


def frames(p): return int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip() or 0)


def sheet(path, name, first):   # 20 small pictures of a finished shot
    import cv2
    n = frames(path); w, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip().split(',')[:2]); h = round(384 * h / w); d = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-vf', f'scale=384:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout; a = np.frombuffer(d, np.uint8).reshape(-1, h, 384, 3); tiles = []
    for k in sorted({round(q * (n - 1) / 19) for q in range(20)}): x = a[k].copy(); cv2.putText(x, f'{name} {(first + k) / 24:.2f}', (5, 14), 0, .4, (0, 255, 255), 1, cv2.LINE_AA); tiles.append(x)
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 5); cv2.imwrite(path[:-4] + '.jpg', np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]), [cv2.IMWRITE_JPEG_QUALITY, 90])


async def roll(pw, todo, out, w, h, o, fine):   # one browser: takes the next shot from the list until none is left. A film that stopped halfway goes on after its last frame
    pg = None; errs = []
    while todo:
        name = todo.pop(0); path = f'{out}/{name}.mkv'; t0 = time.time(); part = lambda k: f'{path}.part{k}.mkv'; have = []; shift = []; made = 0
        while fine and os.path.exists(part(len(have))) and frames(part(len(have))): have.append(frames(part(len(have))))
        for attempt in range(1, 7):
            errs.clear(); enc = None
            try:
                if not pg: box = Box(); b, pg, _ = await stage(pw, w, h, o, errs)
                plan = None; note = f'{out}/../draft/{name}.json'
                if fine and os.path.exists(note):   # as many moments per frame as the draft found necessary: steps of 5 pixels
                    m = json.load(open(note))['shift']; least = await pg.evaluate('n => Film.shots[n].least || 0', name); plan = [min(o['most'], max(o['S'], least, int(np.ceil(max(m[max(0, k - 1):k + 2]) * w / 5)))) for k in range(len(m))]
                dur = await pg.evaluate('async ([n, p]) => { Film.moments = p; await Film.open(Film.shots[n]); return Film.shots[n].dur; }', [name, plan]); first = 0
                if fine: first, dur = next(((a, a + k) for m, a, k, _ in cut.CUT if m == name), (0, dur)); assert not plan or dur <= len(plan), 'the shot is too short'   # only the frames the cut needs
                n = first + sum(have); await pg.evaluate('k => { if (k) Film.skip(k); }', n); enc = encoder(part(len(have)), w, h, fine) if n < dur else None
                while n < dur:
                    r = await pg.evaluate('async u => { Film.frame(); await Film.send(u); if (Film.hud) await Film.sendOver(u + "o"); return [Film.shift, Film.hud]; }', f'http://127.0.0.1:{box.port}/f'); shift.append(round(r[0], 4)); im = np.clip(picture(box.get('/f'), w, h), 0, 1)
                    if r[1]: im = over(im, box.get('/fo'))
                    enc.stdin.write((im * 65535 + 0.5).astype('<u2').tobytes() if fine else (im * 255 + 0.5).astype(np.uint8).tobytes()); n += 1; made += 1
                    if fine and n % 24 == 0: print(f'{name} {n}/{dur}  {(time.time() - t0) / made:.1f} s a frame', flush=True)
                if enc: enc.stdin.close(); assert enc.wait() == 0; have.append(frames(part(len(have)))); enc = None
                assert first + sum(have) == dur, f'{have} frames'
                if len(have) == 1: os.replace(part(0), path)
                else:
                    with open(path + '.txt', 'w') as f: f.writelines(f"file '{part(k)}'\n" for k in range(len(have)))
                    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', path + '.txt', '-c', 'copy', path], check=True); assert frames(path) == sum(have); [os.remove(p) for p in [path + '.txt', *(part(k) for k in range(len(have)))]]
                sheet(path, name, first); json.dump(dict(first=first, shift=shift), open(f'{out}/{name}.json', 'w'))
                print(f'{name} done {time.time() - t0:.0f} s', errs[:2] or '', flush=True); break
            except Exception as e:
                print(f'{name} failed ({attempt}): {str(e)[:300]}', errs[:2], flush=True)
                if enc:
                    try: enc.stdin.close(); enc.wait(20)
                    except Exception: enc.kill()
                    if fine and os.path.exists(part(len(have))) and frames(part(len(have))): have.append(frames(part(len(have))))
                    else: shift = []
                try: await b.close()
                except Exception: pass
                pg = None
    if pg: await b.close()


def main():
    a = sys.argv[1:]; o = dict(out='/tmp/film', size=None, n=None, j=2, types=None, models=os.environ.get('FILM_MODELS'), again=False); rest = []
    while a:
        k = a.pop(0)
        if k == '-o': o['out'] = a.pop(0)
        elif k == '-s': o['size'] = a.pop(0)
        elif k == '-n': o['n'] = int(a.pop(0))
        elif k == '-j': o['j'] = int(a.pop(0))
        elif k == '-t': o['types'] = a.pop(0).split(',')
        elif k == '--again': o['again'] = True
        else: rest.append(k)
    from playwright.async_api import async_playwright
    mode, names = rest[0], rest[1:]; os.makedirs(o['out'], exist_ok=True)
    async def go():
        async with async_playwright() as pw:
            if mode == 'try':
                w, h = map(int, (o['size'] or '768x322').split('x')); await tryout(pw, names[0], names[1:], o['out'], w, h, dict(q=3, div=2, steps=72, S=o['n'] or 1, types=o['types'] or TYPES[:4], models=o['models']))
            if mode == 'look':
                w, h = map(int, (o['size'] or '960x402').split('x')); await look(pw, names, o['out'], w, h, dict(q=3, div=2.4, steps=80, S=o['n'] or 4, types=o['types'] or TYPES, models=o['models']))
            if mode == 'notes': d = f"{o['out']}/notes"; os.makedirs(d, exist_ok=True); await notes(pw, names, d, dict(q=1, div=4, steps=24, S=1, types=o['types'] or TYPES, models=None))
            if mode == 'turns': await turns(pw, names or list(cut.AT), dict(q=1, div=4, steps=24, S=1, types=o['types'] or TYPES[:1], models=None))
            if mode in ('draft', 'film'):
                fine = mode == 'film'; w, h = map(int, (o['size'] or ('1920x804' if fine else '640x268')).split('x')); d = f"{o['out']}/{mode}"; os.makedirs(d, exist_ok=True)
                todo = [n for n in names if o['again'] or not fine or not os.path.exists(f'{d}/{n}.mkv')]; print(len(todo), 'shots', flush=True)
                await asyncio.gather(*[roll(pw, todo, d, w, h, dict(q=3, div=3 if fine else 2.4, steps=92 if fine else 64, S=o['n'] or (8 if fine else 3), most=36, types=o['types'] or TYPES, models=o['models'] if fine else None), fine) for _ in range(o['j'])])
    asyncio.run(go())


TYPES = ['idf', 'f14', 'f22', 'su30', 'f16', 'm2000', 'rafale', 'spit']
if __name__ == '__main__': main()
