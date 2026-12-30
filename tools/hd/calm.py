"""Fainter panel lines on the aircraft that other people made: their pictures are full of dark joints, and the game makes a groove of every
thin dark line (SH.height in src/16_light.js), so that the whole aircraft looked as if a grid had been drawn on it.

    python3 tools/hd/calm.py m2000 mig21 …        (afterwards: python3 build.py)      --look out.png: only shows what would change

Works on the finished files models/<id>.bin; only their pictures change. A file remembers that it has been done (meta.calm) and is left alone the next
time; to do it again with other values, take the older file from git first. build_hd.py calls this after converting such a model.
What counts as a line: darker than both sides, narrow, and running on for a while. Lettering, rivets and spots are too short, coloured marks
have another hue than the paint around them, broad dark areas have no two sides: all of these stay as they are."""
import io, json, os, struct, sys
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
VERT = np.dtype([('p', '<i2', 3), ('slot', '<i2'), ('n', 'i1', 3), ('bone', 'u1'), ('uv', '<u2', 2)])
# MARKS: places that stay as they are (picture: boxes x0, y0, x1, y1, for a picture of 1024 pixels), because their lettering is as thin and long as a line
MARKS = {7: ((130, 640, 150, 746), (146, 688, 198, 736), (133, 763, 149, 802), (211, 784, 233, 816), (776, 970, 882, 992), (774, 924, 848, 971), (720, 972, 758, 990), (710, 884, 740, 907),          # the fins: lettering and the stork
             (620, 46, 637, 78), (657, 56, 673, 92), (638, 616, 653, 647), (674, 596, 689, 638), (417, 84, 431, 126), (432, 81, 443, 99), (432, 111, 443, 127), (420, 150, 434, 186), (420, 202, 434, 222), (420, 239, 434, 255),          # NE PAS MARCHER
             (434, 437, 448, 477), (434, 490, 448, 510), (434, 528, 448, 543), (432, 571, 446, 612), (445, 567, 457, 587), (445, 599, 457, 615))}
# PLAN: the pictures (by number) that show the outside of the aircraft, and how much of the lines goes (1 = all of it)
PLAN = {'m2000': dict(tex=(7,), k=.80, keep=MARKS), 'mig21': dict(tex=(6, 5), k=.80), 'typhoon': dict(tex=(0,), k=.85), 'spit': dict(tex=(1, 2), k=.85), 'bf109': dict(tex=(0,), k=.70), 'p51': dict(tex=(0, 1), k=.5)}
T0, T1 = .025, .07          # a line is this much darker than its sides
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lum = lambda c: c @ np.float32([.30, .59, .11])


def shift(a, dx, dy): return cv2.warpAffine(a, np.float32([[1, 0, -dx], [0, 1, -dy]]), a.shape[1::-1], flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def runs(d, dx, dy, n, m=7):
    """how dark the line is over the next n pixels in this direction, its two faintest places of m left out: gaps between letters or rivets end a line"""
    return np.partition(np.stack([shift(d, -dx * t, -dy * t) for t in np.linspace(0, n, m)]), 2, 0)[2]


def lines(c, u, dirs=16):
    """how much every pixel belongs to a line (0..1); c: colours 0..1, u: size of the picture / 1024"""
    y = cv2.GaussianBlur(lum(c), (0, 0), .5 * u); n = 15 * u; best = np.zeros_like(y)
    for i in range(dirs):
        a = np.pi * i / dirs; dx, dy = np.cos(a), np.sin(a)
        for r in (2., 3.2, 5.):          # half the distance between the two sides that are compared
            p, q = shift(y, dx * r * u, dy * r * u), shift(y, -dx * r * u, -dy * r * u); d = np.minimum(p, q); d = (d - y) / (d + .03)
            on = np.maximum(runs(d, -dy, dx, n), runs(d, dy, -dx, n)); best = np.maximum(best, np.minimum(smooth(T0, T1, on), smooth(T0 * .5, T1 * .7, d)))
    return best


def coverage(H, V, I, t, w, h):
    """pixels that the model really shows"""
    m = np.zeros((h, w), np.uint8); lo, rng = np.array(H['uvmin']), np.array(H['uvrange']); uv = (lo + rng * V['uv'] / 65535.0) % 1.0000001 * (w, h)
    for g in H['groups']:
        if g['tex'] != t: continue
        q = uv[I[g['start'] // 3:(g['start'] + g['count']) // 3]]; q = q[np.ptp(q, axis=1).max(1) < w * .5]; cv2.fillPoly(m, list(np.round(q * 16).astype(np.int32)), 1, cv2.LINE_8, 4) if len(q) < 1 else [cv2.fillConvexPoly(m, k, 1, cv2.LINE_8, 4) for k in np.round(q * 16).astype(np.int32)]
    return m


def calm(c, cov, k, u, keep=()):
    y = lum(c); big = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(n * u) | 1,) * 2); soft = lambda m, s=1.: cv2.GaussianBlur(m.astype(np.float32), (0, 0), s * u)
    m = np.clip(soft(cv2.dilate(lines(c, u), big(3)), .7) * 1.15, 0, 1); small = lambda a: cv2.resize(a, None, fx=.25 / u, fy=.25 / u, interpolation=cv2.INTER_AREA)
    med = lambda a, n: cv2.resize(cv2.medianBlur((small(a) * 255).clip(0, 255).astype(np.uint8), n), m.shape[::-1], interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255
    hue = c - y[..., None]; mark = smooth(.05, .11, np.abs(hue + .5 - np.stack([med(hue[..., i] + .5, 15) for i in range(3)], -1)).max(2)); m = m * (1 - np.clip(soft(cv2.dilate(mark, big(3))) * 1.2, 0, 1))          # coloured marks stay
    hole = cv2.morphologyEx((y < .45 * np.maximum(med(y, 15), .12)).astype(np.uint8), cv2.MORPH_OPEN, big(4.5)); m = m * (1 - np.clip(soft(cv2.dilate(hole, big(9))) * 1.1, 0, 1))          # so do openings and everything else that is dark and has some width
    n, lab, st, _ = cv2.connectedComponentsWithStats((y < .66 * med(y, 15)).astype(np.uint8), connectivity=8); s = st[:, 2:4] / u; ink = ((s.max(1) <= 20) & (s.min(1) >= 3) & (st[:, 4] / u ** 2 >= 7) & (np.arange(n) > 0))[lab]; m = m * (1 - np.clip(soft(cv2.dilate(ink.astype(np.uint8), big(3))) * 1.3, 0, 1))          # and black lettering: small, but thick in both directions
    for x0, y0, x1, y1 in keep: m[int(y0 * u):int(y1 * u), int(x0 * u):int(x1 * u)] = 0
    lamp = cv2.dilate((y > 1.35 * med(y, 15) + .04).astype(np.uint8), big(3)); w = (1 - m) ** 2 * (.02 + .98 * cv2.dilate(cov, big(3))) * (1 - soft(cv2.dilate(hole, big(3)), .5)) * (1 - .97 * soft(lamp, .5)); bg = np.zeros_like(c); have = np.zeros_like(m)
    for s in (2.2, 4.5, 10.):          # the paint beside the line, from as close by as possible
        a = cv2.GaussianBlur(w, (0, 0), s * u); b = cv2.GaussianBlur(c * w[..., None], (0, 0), s * u) / np.maximum(a, 1e-5)[..., None]; t = np.clip(smooth(.05, .30, a) - have, 0, 1); bg += b * t[..., None]; have += t
    bg = (bg + c * np.clip(1 - have, 0, 1)[..., None]); d = (bg - c) * (m * k)[..., None]; return np.clip(c + d * (lum(d) > 0)[..., None], 0, 1), m


def run(name, path=None, look=None, k=None):
    path = path or os.path.join(HERE, '..', '..', 'models', name + '.bin'); P = PLAN[name]; raw = open(path, 'rb').read(); assert raw[:4] == b'SDM1'; n = struct.unpack('<I', raw[4:8])[0]; H = json.loads(raw[8:8 + n]); body = raw[8 + n:]
    if H['meta'].get('calm') and not look: print(f'  {name}: has faint lines already'); return
    V = np.frombuffer(body, VERT, H['nv']); I = np.frombuffer(body, '<u4' if H['idx32'] else '<u2', H['ni'], H['ioff']).reshape(-1, 3).astype(np.int64); new = {}; k = P['k'] if k is None else k
    for i in P['tex']:
        t = H['tex'][i]; im = Image.open(io.BytesIO(body[t['off']:t['off'] + t['len']])); assert im.mode == 'RGB', im.mode; c = np.asarray(im, np.float32) / 255; o, m = calm(c, coverage(H, V, I, i, *im.size), k, max(im.size) / 1024, P.get('keep', {}).get(i, ())); im2 = Image.fromarray((o * 255 + .5).astype(np.uint8))
        b = io.BytesIO(); im2.save(b, 'WEBP', quality=P.get('q', 88), method=6); new[i] = b.getvalue(); print(f'  {name} picture {i}: {im.size[0]} x {im.size[1]}, {t["len"]} -> {len(new[i])} bytes, lines on {100 * (m > .3).mean():.1f} %')
        if look: Image.fromarray(np.hstack([np.asarray(im), np.asarray(im2), np.repeat((m * 255).astype(np.uint8)[..., None], 3, 2)])).save(look.replace('.png', f'_{name}_{i}.png'))
    if look: return
    # the same file with the new pictures; everything before them stays where it is
    first = min(t['off'] for t in H['tex']); out = [body[:first]]; at = first
    for i, t in enumerate(H['tex']): b = new.get(i) or body[t['off']:t['off'] + t['len']]; t['off'], t['len'] = at, len(b); b += b'\0' * (-len(b) % 4); out.append(b); at += len(b)
    H['meta']['calm'] = k; h = json.dumps(H, separators=(',', ':'), ensure_ascii=False).encode(); h += b' ' * (-len(h) % 4); open(path, 'wb').write(b'SDM1' + struct.pack('<I', len(h)) + h + b''.join(out))


if __name__ == '__main__':
    A = sys.argv[1:]; look = None
    if '--look' in A: i = A.index('--look'); look = A[i + 1]; del A[i:i + 2]
    for q in A or PLAN: run(q, look=look)
