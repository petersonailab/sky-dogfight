"""The model files of the aircraft (models/*.bin), without a browser: nothing missing or in the wrong place after they were converted or got new nozzles.
python3 test/models.py [lines]  (1 s; lines: 15 s, also how clearly the panel lines show in the paint, because the player does not want to see a grid on the aircraft)"""
import glob, io, json, os, struct, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); bad = 0
VERT = np.dtype([('p', '<i2', 3), ('slot', '<i2'), ('n', 'i1', 3), ('bone', 'u1'), ('uv', '<u2', 2)]); JETS = 'f15 f16 f14 f4 f22 su27 su30 typhoon rafale m2000 idf mig21'.split()


# The panel lines: how much there is of them in the paint, see grid(). A little above what was measured on 2026-12-30, when they were toned down for the third time; before that:
# bf109 1.84, f14 0.72, f15 1.01, f16 0.91, f22 1.45, f4 1.06, idf 0.75, m2000 2.24 (another model), mig21 1.88, p51 0.05, rafale 0.91, spit 1.18, su27 1.18, su30 0.74, typhoon 1.83 (another model)
LINES = dict(bf109=2.05, f14=.42, f15=.62, f16=.32, f22=.68, f4=.50, idf=.22, m2000=.35, mig21=1.35, p51=.08, rafale=.35, spit=.42, su27=.65, su30=.40, typhoon=.34)


def grid(path):
    """for the paint of one aircraft: thin lines at least 15 pixels long (of 1024) that are darker than both sides, added up: share of the painted surface in per cent x how much darker they are in per cent / 10.
    The very dark ones (openings, letters) count as 30 % darker and black paint is left out, so that the joints decide."""
    raw = open(path, 'rb').read(); l = struct.unpack('<I', raw[4:8])[0]; H = json.loads(raw[8:8 + l]); body = raw[8 + l:]; V = np.frombuffer(body, VERT, H['nv']); I = np.frombuffer(body, '<u4' if H['idx32'] else '<u2', H['ni'], H['ioff']).reshape(-1, 3); total = area = 0
    for i, t in enumerate(H['tex']):
        if t['w'] < 1024: continue
        im = Image.open(io.BytesIO(body[t['off']:t['off'] + t['len']])).convert('RGB'); w = 1024; h = w * im.size[1] // im.size[0]; y = np.asarray(im.resize((w, h), Image.BOX), np.float32) @ np.float32([.30, .59, .11]) / 255
        cov = Image.new('1', (w, h)); d = ImageDraw.Draw(cov); uv = (np.array(H['uvmin']) + np.array(H['uvrange']) * V['uv'] / 65535.) % 1.0000001 * (w, h)
        for g in H['groups']:
            if g['tex'] == i and not g['name'].startswith('noz_'):
                for q in uv[I[g['start'] // 3:(g['start'] + g['count']) // 3]]:
                    if np.ptp(q[:, 0]) < w / 2: d.polygon([tuple(p) for p in q], fill=1)
        cov = np.asarray(cov); at = lambda a, x, z: np.roll(a, (-int(round(z)), -int(round(x))), (0, 1)); best = np.zeros_like(y)
        for k in range(8):
            c, s = np.cos(k * np.pi / 8), np.sin(k * np.pi / 8)
            q = np.minimum(at(y, c * 2, s * 2), at(y, -c * 2, -s * 2)); dark = np.clip((q - y) / (q + .03), 0, 1); best = np.maximum(best, np.sort(np.stack([at(dark, -s * n, c * n) for n in (-9, -6, -3, 0, 3, 6, 9)]), 0)[1])          # one of the seven places may be missing
        cov = cov & (y > .06); total += float((np.clip(best, .02, .30) - .02)[cov].sum()); area += int(cov.sum())
    return os.path.basename(path)[:-4], 1000 * total / max(area, 1)


def check(ok, name, what, more=''):
    global bad
    if not ok: bad += 1; print('FAIL', name, what, more)


for path in sorted(glob.glob(os.path.join(HERE, '..', 'models', '*.bin'))):
    was = bad; n = os.path.basename(path)[:-4]; raw = open(path, 'rb').read(); l = struct.unpack('<I', raw[4:8])[0]; H = json.loads(raw[8:8 + l]); body = raw[8 + l:]; M = H.get('meta', {})
    V = np.frombuffer(body, VERT, H['nv']); I = np.frombuffer(body, '<u4' if H['idx32'] else '<u2', H['ni'], H['ioff']).reshape(-1, 3); G = H['groups']; k = np.concatenate([np.full(g['count'] // 3, i) for i, g in enumerate(G)])
    check(raw[:4] == b'SDM1' and I.max() < H['nv'] and len(k) == len(I), n, 'triangles')
    check(not H['idx32'], n, 'more than 65535 corners: that makes the file half a megabyte larger', H['nv'])
    for t in H['tex']: im = Image.open(io.BytesIO(body[t['off']:t['off'] + t['len']])); check(im.size == (t['w'], t['h']), n, 'texture', im.size)
    if n == 'missiles': print('ok  ', n, len(I), 'triangles'); continue
    P = np.array(H['pc']) + np.array(H['ph']) * V['p'] / 32767; bone = V['bone'][I[:, 0]]; slot = V['slot'][I[:, 0]]; glass = np.array([g['mode'] == 2 for g in G])[k]; own = np.array([g['name'].startswith('noz_') for g in G])[k]
    c = P[I[glass]].reshape(-1, 3)
    if n != 'p51': check(glass.sum() > 40, n, 'no canopy', int(glass.sum())); check(len(c) and np.ptp(c[:, 2]) > .8 and abs(c[:, 0].mean()) < .1, n, 'canopy in the wrong place')   # (the P-51 came without glass)
    check(max(b for b in bone if b < 100) < max(len(M.get('bones') or [None]), 1), n, 'part without a hinge')
    check(((slot >= 1000) == (bone >= 100)).all(), n, 'glow of the nozzle'); check(n not in JETS or (bone >= 100).sum() > 1000, n, 'no nozzle'); f22 = M.get('noz', {}).get('flat')
    if not f22: check((own == (bone >= 100)).all(), n, 'parts of the aircraft among those of the nozzle', int((own != (bone >= 100)).sum()))
    if n in JETS:
        q = P[I[bone >= 100]].reshape(-1, 3); check(len(M['flames']) == len(M['noz']['axes']), n, 'number of engines')
        for f in M['flames']: check(abs(q[:, 2].max() - f['p'][2]) < .4 and np.hypot(q[:, 0] - f['p'][0], q[:, 1] - f['p'][1]).min() < f['r'] * 1.2, n, 'flame beside the nozzle', f)
    print('ok  ' if bad == was else '    ', n, len(I), 'triangles,', int(glass.sum()), 'glass,', int((bone >= 100).sum()), 'nozzle')
if 'lines' in sys.argv:
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as pool:
        for n, v in pool.map(grid, [p for p in sorted(glob.glob(os.path.join(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'models'), '*.bin'))) if 'missiles' not in p]): print(f'      lines {n:8s} {v:5.2f}  (limit {LINES.get(n, 0):.2f})'); check(v <= LINES.get(n, 0), n, 'panel lines too clear')
print('ALL PASS' if not bad else f'{bad} failed'); sys.exit(bool(bad))
