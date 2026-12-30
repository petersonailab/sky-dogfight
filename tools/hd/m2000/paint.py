"""Mirage 2000-5: the paint work (tools: kit/coat.py): a single-seater of the Republic of China Air Force, "2040 / E140". Two light greys in large soft waves, a darker grey radome, black number,
the script "Mirage 2000-5" on the nose. The emblem is blue and white and larger than on the real aircraft (see DISC).
The borders of the two greys and the places of all markings were read off photographs that had been laid out on these charts with the cameras worked out for the shape (shape.py);
the right side differs from the left. In linear light the greys are as 1 : .54, the radome is .42."""
import os, hashlib
import numpy as np, cv2
import shape as S, airframe as A
from shape import smooth, lerp, ZD, ZH, ZN
from kit import geom, coat
from kit.coat import BLACK, WHITE, T8, blend, bmap, decal, detail, gap, path, picture, rect, rgb, ring, rivet_rows, streaks, swatches, text, weather

PALE, GREY, RADOME, BELLY = rgb('bdbfc3'), rgb('8b8f98'), rgb('7a7f87'), rgb('b6b7b8')
PAPER, INK, LAMP = rgb('e4e5e4'), rgb('1f2226'), rgb('74786f')          # white markings, number, formation lights
DISC, SUN = rgb('123fb0'), rgb('ffffff')                        # the emblem in full colour, as conspicuous as possible: the player's wish (see f16/paint.py). The real aircraft wears it in two greys
RED, YELLOW = rgb('a8242c'), rgb('d9a51c')
# How strongly things show (see rafale/paint.py), fainter than on the photographs on purpose (see kit/coat.py). JOINTS: joints, small covers and rivets, GAPS: edges of doors and flaps, SCREWS: rows of screws, PRINT: stencils
JOINTS, GAPS, SCREWS, PRINT = .10, .30, .20, .55

# ---------------------------------------------------------------- places on the charts
CH = None                     # the chart that is being painted


def feat(z):
    """features of the section at z for the chart that is being painted"""
    r = round(float(z) / .02) * .02; a, b = (.004, ZD - .004) if CH.name.startswith('front') else (ZD + .004, ZN - .004)
    for e in (2.36, S.ZG0, S.ZG1, S.ZW, ZH, S.ZE): r = min(r, e - .004) if z <= e else max(r, e + .004)
    return bmap(min(max(r, a), b))[2]


def find(z, ax, q, a, b):
    """Chart.find between two columns of pixels; a point beyond the chart's end counts as one at its end, so that lines may run across the border of two charts"""
    c = min(max((z - CH.lo[0]) * CH.s, .5), (CH.hi[0] - CH.lo[0]) * CH.s - .5); i = np.floor(c - .5) + .5; u, v = [CH.find(CH.lo[0] + k / CH.s, ax, q, a, b) for k in (i, i + 1)]; return u + (v - u) * (c - i) if abs(u - v) < .1 else (u if c - i < .5 else v)


def v_nose(z, x): f = feat(z); return find(z, 0, x, f['W'] - f['B'], 0.) - (.05 if x == 0 else 0)          # nose and cockpit from below, by the distance from the middle
def v_low(z, x): return find(z, 0, x, 0., CH.hi[1]) - (.05 if x == 0 else 0)                              # underside


def closed(P): P = np.asarray(P, float); return np.concatenate([P, P[:1]])
def F(*q): return np.array(q, float)
def circle(z, v, r, n=33): t = np.linspace(0, 2 * np.pi, n); return np.stack([z + r * np.cos(t), v + r * np.sin(t)], 1)
def bx(fn, a, b, c, d): return path(fn, closed([(a, c), (b, c), (b, d), (a, d)]))
def cover(a, b, c, d, r=.03, n=6):
    """outline of a cover with round corners"""
    r = min(r, (b - a) / 2.01, (d - c) / 2.01); t = np.linspace(0, np.pi / 2, n); q = [np.stack([x + r * np.cos(t + k), y + r * np.sin(t + k)], 1) for x, y, k in ((b - r, d - r, 0), (a + r, d - r, np.pi / 2), (a + r, c + r, np.pi), (b - r, c + r, np.pi * 1.5))]; return closed(np.concatenate(q))


def geom_curve(P, n=8):
    """smooth curve through the points (their first coordinate may turn round)"""
    P = np.asarray(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.unique(np.concatenate([np.linspace(a, b, n) for a, b in zip(s[:-1], s[1:])])); k = [geom.K({float(a): float(b) for a, b in zip(s, P[:, i])}) for i in (0, 1)]; return np.stack([[float(f(q)) for q in t] for f in k], 1)


def grid(ch):
    """chart coordinates of every pixel"""
    h, w = ch.cov.shape; return ch.lo[0] + (np.arange(w) + .5 - 3.5 * coat.SS)[None] / ch.s + np.zeros((h, 1)), ch.lo[1] + (np.arange(h) + .5 - 3.5 * coat.SS)[:, None] / ch.s + np.zeros((1, w))


def half(ch): return 1 if ch.name.endswith('_R') else -1          # sign of x on the chart: those that both halves of the aircraft share show the left one
def patch(ch, c, *L, blur=.007): ch.mix(ch.poly([np.asarray(q, float) for q in L], blur), c)          # an area of the camouflage: its edge is sprayed


# ---------------------------------------------------------------- wear: well kept aircraft over the sea
def wear(ch, joints=(), amount=.7, fade=.20):
    """slightly uneven sheen, a trace of dirt along the joints. It fades out towards the edges of the chart, so that charts of the same colour meet in the same tone"""
    old = ch.col.copy(); g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); area = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(area * .9)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.05, .26), g.uniform(.04, .14); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.012, .012, (4, 2)); f += ch.poly([q], .008).astype(np.float32) / 255 * float(g.choice([-.022, -.015, .015, .022]))
    ch.mul(f + .022 * ch.noise(.34, 1.5, 72) + .012 * ch.noise(.07, 2., 73))
    if len(joints): m = cv2.GaussianBlur(ch.lines(joints, .028), (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.2, 2, 31), 0, 1); ch.mix(m * .06 * amount, rgb('2a2927'))
    d = np.clip(ch.noise(.055, 9, 32) * .75 + ch.noise(.016, 3, 34) * .45 - .60, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .2, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .05 * amount, rgb('45413a')); weather(ch, .55 * amount, .35 * amount)
    e = smooth(.0, fade, cv2.distanceTransform(ch.cov, cv2.DIST_L2, 5) / ch.s).astype(np.float32); ch.col[:] = old + (ch.col - old) * e[..., None]


# ---------------------------------------------------------------- markings
def lay(ch, im, du, dv, h, rot=0., a=1.):
    """a picture on the chart: du, dv: for every pixel the way from the picture's middle to its right and upwards in metres; h its height"""
    im, r = im if isinstance(im, tuple) else (im, im.shape[1] / im.shape[0]); c, n = np.cos(np.radians(rot)), np.sin(np.radians(rot)); H, W = im.shape[:2]; u, w = du * c + dv * n, dv * c - du * n
    m = cv2.remap(im.astype(np.float32), ((u / (h * r) + .5) * W - .5).astype(np.float32), ((.5 - w / h) * H - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0); k = m[..., 3] * a * (ch.cov > 0); ch.col += (m[..., :3] / np.maximum(m[..., 3:], 1e-4) - ch.col) * k[..., None]


def stick(ch, im, z, v, h, up=1, rot=0., a=1.):
    """a picture laid on the chart: its middle (z, v), its height h; up: 1 where the chart's second coordinate runs upwards on the aircraft, -1 where it runs downwards. The charts of the right side are seen with the nose to the right"""
    Z, V = grid(ch); lay(ch, im, (Z - z) * -half(ch), (V - v) * up, h, rot, a)


def label(ch, t, z, v, h, col=INK, up=1, rot=0., a=.8): stick(ch, text(t, col, h=48), z, v, h, up, rot, a * PRINT)          # h: height of the letters
def label_x(ch, t, z, x, h, col, a, side=1): im, r = text(t, col, h=48); decal(ch, im, z, x, h * r, h, side, 0, 0, a * PRINT)
def screws(ch, L, step=.035, r=.0030, a=.5, off=0., c=BLACK): ch.mix(ch.dots(rivet_rows([np.asarray(q, float) for q in L], step, off), r), c, a * SCREWS)


def emblem(n=420):
    """the emblem of the Republic of China: blue disc, white sun with twelve rays, white rim"""
    def dr(d, k):
        R = n * k / 2; c = R; d.ellipse([0, 0, 2 * R, 2 * R], fill=T8(SUN)); d.ellipse([.075 * R, .075 * R, 1.925 * R, 1.925 * R], fill=T8(DISC))
        for i in range(12): t = np.pi * i / 6; d.polygon([(c + R * r * np.sin(t + q), c - R * r * np.cos(t + q)) for r, q in ((.775, 0), (.475, .190), (.475, -.190))], fill=T8(SUN))
        d.ellipse([c - R * .395, c - R * .395, c + R * .395, c + R * .395], fill=T8(SUN))
    return picture(n, n, dr, 3)


def strokes(L, w, h, col, thick, px, slant=0.):
    """picture of strokes of the given thickness with round ends; w, h: size of the field in units, px: pixels per unit; returns the picture and its aspect"""
    m = thick * .75; W, H = int((w + 2 * m) * px), int((h + 2 * m) * px)
    def dr(d, k):
        for q in L:
            q = np.asarray(q, float); p = [((m + x + slant * y) * px * k, (h + m - y) * px * k) for x, y in q]; d.line(p, fill=T8(col), width=int(thick * px * k), joint='curve'); r = thick * px * k / 2
            for x, y in (p[0], p[-1]): d.ellipse([x - r, y - r, x + r, y + r], fill=T8(col))
    return picture(W, H, dr, 3), W / H


def arc_(cx, cy, rx, ry, a, b, n=15): t = np.radians(np.linspace(a, b, n)); return [(cx + rx * np.cos(q), cy + ry * np.sin(q)) for q in t]
OVAL = arc_(.5, .72, .5, .28, 0, 180) + arc_(.5, .28, .5, .28, 180, 360) + [(1, .72)]
FIG = {'0': [OVAL], '1': [[(.12, .76), (.55, 1), (.55, 0)]], '4': [[(.80, 0), (.80, 1), (.74, 1), (0, .26), (1.04, .26)]], 'E': [[(.95, 1), (0, 1), (0, 0), (.95, 0)], [(0, .52), (.82, .52)]],
       '2': [arc_(.5, .71, .5, .29, 172, -28) + [(.02, .02), (0, 0), (1.02, 0)]]}


def number(t, col, stroke, w=.47, pitch=.74, px=300):
    """number in upright strokes with round corners, as on the photographs; stroke, width of a figure and distance between them as shares of the height"""
    L = [[(i * pitch + x * w, y * (1 - stroke)) for x, y in q] for i, c in enumerate(t) for q in FIG[c]]; im, r = strokes(L, (len(t) - 1) * pitch + w, 1 - stroke, col, stroke, px); return im, r


def script():
    """the maker's lettering "Mirage 2000-5": one running stroke for the word, figures that lean the same way. Unit: height of the small letters"""
    c = lambda *p: geom_curve([(x * 1.32, y) for x, y in p], 6); o = lambda x: closed([(x * 1.32 + .33 * np.cos(t), .68 + .68 * np.sin(t)) for t in np.linspace(.6, 6.6, 26)])
    M = c((-.34, .92), (-.22, 1.30), (.02, 1.66), (.14, 1.50), (.10, .80), (.02, .0), (.20, .60), (.44, 1.30), (.62, 1.68), (.70, 1.50), (.64, .80), (.58, .06), (.76, .64), (1.00, 1.32), (1.18, 1.68), (1.26, 1.50), (1.18, .74), (1.14, .16), (1.22, .0), (1.36, .22))
    a = c((1.34, .22), (1.46, .66), (1.53, .98), (1.50, .50), (1.52, .10), (1.62, .0), (1.76, .28), (1.90, .80), (1.96, 1.04), (2.02, .86), (2.16, .92), (2.18, .60), (2.12, .16), (2.22, .0), (2.36, .16))
    b = c((2.86, .84), (2.70, 1.0), (2.50, .74), (2.44, .30), (2.54, .02), (2.70, .14), (2.86, .58), (2.93, .96), (2.88, .44), (2.92, .06), (3.04, .04), (3.16, .24)); g = c((3.60, .84), (3.44, 1.0), (3.24, .74), (3.18, .30), (3.28, .02), (3.44, .14), (3.60, .58), (3.67, .96), (3.58, .20), (3.40, -.50), (3.10, -.84), (2.90, -.76), (3.10, -.44), (3.50, -.16), (3.84, .14))
    e = c((3.84, .14), (4.02, .44), (4.22, .80), (4.16, 1.0), (4.02, .84), (3.93, .40), (4.02, .04), (4.24, .06), (4.50, .24)); two = c((4.72, 1.02), (4.86, 1.32), (5.06, 1.32), (5.12, 1.04), (4.92, .56), (4.62, .06), (4.80, .04), (5.14, .02)); five = [c((7.86, 1.34), (7.48, 1.32)), c((7.48, 1.32), (7.38, .82), (7.58, .88), (7.78, .74), (7.76, .30), (7.56, .02), (7.32, .06))]
    L = [M, a, b, g, e, c((1.66, 1.36), (1.68, 1.42)), two, o(5.52), o(6.06), o(6.60), c((6.98, .62), (7.18, .64))] + five; L = [q - [-.60, -.86] for q in L]; return strokes(L, 11.8, 2.7, rgb('33383e'), .150, 70, .42)


def warn(n=300):
    """white triangle pointing down with a red one in it: ejection seat"""
    def dr(d, k):
        P = lambda s, y=0.: [((.5 + a * s) * n * k, (.42 + b * s + y) * n * k) for a, b in ((-.5, -.40), (.5, -.40), (0, .56))]; d.polygon(P(1.), fill=T8(PAPER)); d.polygon(P(.66), fill=T8(rgb('b32a26'))); d.polygon(P(.30, -.02), fill=T8(PAPER)); d.polygon(P(.15, -.02), fill=T8(rgb('2a2526')))
    return picture(n, n, dr, 3)


def placard(w=360, h=130):
    """black placard with yellow frame and lines of text"""
    def dr(d, k):
        Y = T8(rgb('c8a63a')); d.rectangle([0, 0, w * k, h * k], fill=T8(rgb('1c1d1b'))); d.rectangle([6 * k, 6 * k, (w - 6) * k, (h - 6) * k], outline=Y, width=5 * k); f = coat.font('sans', 30 * k)
        for i, t in enumerate(('DANGER', 'EJECTION SEAT', 'CANOPY')): d.text((w * k / 2, (30 + 35 * i) * k), t, font=f, fill=Y, anchor='mm')
    return picture(w, h, dr, 3), w / h


# ---------------------------------------------------------------- the arrow RESCUE and the grey of the spine run over two charts: t = way from the centre line along the skin
def way(ch):
    z, v = grid(ch)
    if not ch.name.startswith('front'): return z, v
    q = np.linspace(4.5, ZD, 25); w = np.interp(z[0], q, [feat(k)['W'] for k in q]); return z, w[None] - v


def arrow(ch):
    z, t = way(ch); back = lambda P: P if not ch.name.startswith('front') else np.stack([P[:, 0], [feat(min(max(a, 4.5), ZD))['W'] - b for a, b in P]], 1); c = lambda q: .395 - (q - 4.90) * .150; n = 9; a, b = 4.905, 5.60; h = 5.075
    P = [(a, c(a)), (h, c(h) + .098), (h, c(h) + .056)] + [(q, c(q) + .056) for q in np.linspace(h, b, n)[1:]] + [(q, c(q) - .056) for q in np.linspace(b, h, n)] + [(h, c(h) - .098)]; P = back(closed(P)); ch.mix(ch.poly([P]), YELLOW, .95); ch.mix(ch.lines([P], .008), INK, .75); s = -half(ch); im = text('RESCUE', INK, h=60); lay(ch, im, (z - 5.32) * s, c(5.32) - t, .058, np.degrees(np.arctan(.150)) * s, .92)


# ---------------------------------------------------------------- nose and cockpit (upwards from the widest point, the underside negative)
def front(ch, side):
    L = side == 'L'; z, v = grid(ch); ch.col[:] = PALE; lo, hi = ch.lo[1] - .02, ch.hi[1] + .02; s = -half(ch)
    e = F((2.47, 1.6), (2.47, .80), (2.48, .60), (2.50, .42), (2.55, .25), (2.62, .10), (2.70, -.02), (2.80, -.13), (2.95, -.20), (3.2, -.24), (3.6, -.26), (4.0, -.28), (4.4, -.30), (5.3, -.31)) if L else F((2.42, 1.6), (2.42, .80), (2.42, .60), (2.41, .40), (2.46, .20), (2.56, .06), (2.66, -.06), (2.74, -.15), (2.87, -.21), (3.2, -.25), (3.8, -.27), (5.3, -.30))
    patch(ch, GREY, np.concatenate([e[:1], geom_curve(e[1:]), F((5.3, 1.6))])); ch.mix(smooth(-.34, -.50, v), BELLY); ch.mix(smooth(.004, -.004, z - 1.888 + .040 * v), RADOME)
    # radome: strips that lead lightning away, the ring behind it
    for q in (F((1.21, -.150), (1.55, -.140), (1.868, -.126)), F((1.19, .215), (1.55, .300), (1.852, .362))): ch.mix(ch.lines([q], .007), rgb('3c4046'), .30); ch.mix(ch.dots([q[-1] + [-.012, 0]], .008), PAPER, .5)
    jt = lambda a: F((a - .040 * lo, lo), (a, 0), (a - .040 * hi, hi)); joint = [jt(1.888)]; N = lambda *p: path(v_nose, p)
    hoods = [F((2.36, lo), (2.36, .66)), F((3.40, lo), (3.40, -.02)), F((4.40, lo), (4.40, .52))]; sill = [geom_curve(F((3.70, .548), (3.75, .512), (4.20, .530), (4.55, .562), (4.625, .625), (4.665, .80), (4.725, 1.02), (4.76, 1.24)))]; doors = [N((3.50, .0), (3.50, .17), (5.10, .17)), N((3.50, 0), (3.50, .17))]
    small = [cover(2.80, 3.00, -.09, .24, .02), cover(2.345, 2.56, -.115, .02, .02), cover(2.345, 2.56, .075, .235, .02), cover(1.96, 2.28, -.52, -.30, .03), cover(2.70, 3.10, -.50, -.33, .03), cover(4.44, 4.60, .08, .30, .02)]
    detail(ch, hoods, small, hoods[:1], (), [(2.49, -.215), (3.43, .31), (3.82, .36), (2.0, .30), (2.12, -.10)], small[:1] + small[3:5]); gap(ch, joint, .0050, .34); gap(ch, [q + [.052, 0] for q in joint], .0036, .18); gap(ch, sill, .0052, .55); gap(ch, doors[:1], .0056, .40)
    screws(ch, [q + [.030, 0] for q in joint], .045, a=.7); screws(ch, [hoods[0] + [.022, 0]], .045); gap(ch, [F((4.95, .60), (4.95, hi))], .0046, .30)
    # ejection seat, exploding canopy, placard and badge behind the canopy, slots of the ventilation
    stick(ch, warn(), 4.000, .335, .255); q = closed([(3.50, .312)] + [(3.62 + .118 * np.cos(t), .312 + .070 * np.sin(t)) for t in np.linspace(np.pi, 0, 15)] + [(3.74, .312)]); ch.mix(ch.poly([q]), PAPER, .85); ch.mix(ch.lines([q], .0085), RED, .9); ch.mix(ch.poly([closed([(3.62 + .060 * np.cos(t), .320 + .036 * np.sin(t)) for t in np.linspace(np.pi, 0, 9)])]), RED, .55)
    ch.mix(ch.lines([F((3.62 + .10 * c, .398), (3.62 + .16 * c, .455)) for c in (-.55, 0, .55)], .0075), RED, .65); stick(ch, placard(), 4.795, .665, .092, a=.96); ch.mix(ch.dots([(4.775, .835)], .056), rgb('8f7434'), .9); ch.mix(ch.lines([circle(4.775, .835, .050)], .006), rgb('2c2a22'), .7); ch.mix(ch.dots([(4.775, .835)], .020), rgb('d9c48a'), .8)
    ch.mix(ch.poly([cover(a, a + .082, .360, .374, .005) for a in (4.20, 4.30)]), rgb('17191b'), .85); ch.mix(ch.dots([(2.49, -.215)], .013), rgb('17191b'), .9)
    for k, t in enumerate(('NE PAS TOUCHER', 'NO TOUCH')): label(ch, t, 2.585, .395 - .034 * k, .020, RED, a=1.1)
    lamp(ch, cover(2.705, 3.065, -.232, -.152, .034)); stick(ch, script(), 3.56 if L else 3.50, -.060, .300, a=.80); arrow(ch); wear(ch, joint + hoods[:2])


def lamp(ch, q):
    """formation light: a strip that glows faintly green at night, grey-olive by day"""
    ch.mix(ch.poly([q]), LAMP, .92); ch.mix(ch.lines([q], .006), rgb('2c2f2f'), .45)


# ---------------------------------------------------------------- back, trunks of the intakes, roots of the wings (outwards from the centre line)
TOP_L = (F((4.3, -.1), (6.02, -.1), (6.02, .0), (6.035, .15), (6.11, .32), (6.24, .47), (6.42, .60), (6.65, .80), (6.86, 1.0), (6.98, 1.2), (7.03, 1.35), (7.08, 1.5), (7.15, 1.627), (7.24, 1.8), (7.28, 2.0), (4.3, 2.0)),
         F((7.245, -.1), (7.245, .10), (7.26, .30), (7.33, .37), (7.6, .41), (8.0, .45), (8.35, .53), (8.7, .64), (9.05, .72), (9.45, .765), (9.78, .755), (9.97, .68), (10.10, .55), (10.21, .36), (10.27, .15), (10.29, -.1)),
         F((10.78, 2.0), (10.78, 1.6), (10.79, 1.4), (10.83, 1.2), (10.89, 1.03), (10.98, .92), (11.15, .81), (11.42, .755), (11.68, .72), (11.88, .61), (12.0, .47), (12.07, .28), (12.10, .10), (12.11, -.1), (13.42, -.1), (13.36, .1), (13.28, .28), (13.15, .5), (13.02, .69), (12.84, .87), (12.63, 1.0), (12.47, 1.13), (12.38, 1.28), (12.35, 1.5), (12.35, 2.0)))
TOP_R = (F((4.3, -.1), (6.02, -.1), (6.03, .46), (5.6, .53), (5.1, .615), (4.3, .615)),
         F((7.245, -.1), (7.245, .08), (7.26, .22), (7.31, .36), (7.36, .5), (7.41, .7), (7.45, .9), (7.46, 1.05), (7.44, 1.2), (7.45, 1.36), (7.52, 1.48), (7.62, 1.55), (7.70, 1.592), (7.80, 1.75), (7.82, 2.0), (9.34, 2.0), (9.31, 1.8), (9.235, 1.642), (9.12, 1.5), (9.01, 1.3), (8.96, 1.1), (8.95, .9), (8.97, .72), (9.04, .59), (9.15, .51), (9.30, .48), (9.46, .50), (9.60, .60), (9.71, .76), (9.78, .95), (9.82, 1.15), (9.90, 1.35), (10.04, 1.52), (10.20, 1.65), (10.35, 1.752), (10.42, 2.0), (11.06, 2.0), (11.05, 1.6), (11.06, 1.4), (11.08, 1.15), (11.06, .92), (11.0, .72), (10.90, .55), (10.75, .40), (10.56, .27), (10.40, .17), (10.32, .05), (10.30, -.1)),
         F((12.11, -.1), (12.12, .10), (12.19, .29), (12.32, .47), (12.48, .63), (12.66, .73), (12.80, .82), (12.89, .97), (12.92, 1.2), (12.92, 2.0), (13.5, 2.0), (13.5, -.1)))


def top(ch, side):
    L = side == 'L'; z, v = grid(ch); ch.col[:] = PALE; hi = ch.hi[1] + .02; H = lambda q, a=-.05, b=None: F((q, a), (q, hi if b is None else b))
    for P in TOP_L if L else TOP_R: patch(ch, GREY, geom_curve(P) if len(P) > 6 else P)
    if L: d = v - np.interp(z, [ZD, 5.4, 6.0, 6.9], [.62, .57, .48, .41]); ch.mix(smooth(.02, -.02, d) * smooth(6.0, 5.96, z), GREY)
    ch.mix(smooth(.055, .045, z - (4.565 + .090 * smooth(.62, .56, v))) * (v > .55), PALE * 1.04, .8)          # rim of the lip
    hoops = [H(7.02, .42, 1.36), H(8.41, .36, .92), H(8.86, .55, 1.15), H(9.64, .55, 1.25), H(10.97, .20, 1.50), H(11.96, .22, 1.40), F((12.92, .30), (12.94, .70), (12.92, 1.45))]; along = [F((5.95, 1.10), (7.02, 1.03), (8.41, .90), (9.64, .945), (10.97, 1.09)), F((11.0, 1.13), (12.0, 1.36), (12.9, 1.48))]
    small = [cover(6.73, 6.93, .62, .77, .02), cover(7.10, 7.22, .56, .74, .02), cover(8.10, 8.26, .60, .75, .02), cover(9.70, 9.94, .39, .57, .03), cover(9.25, 9.46, .15, .28, .03), cover(10.30, 10.42, .38, .56, .04), cover(10.06, 10.34, .13, .28, .03), cover(11.16, 11.35, .16, .36, .03), cover(12.46, 12.88, .38, .66, .03), cover(11.19, 11.38, .52, .67, .02), circle(11.30, .98, .13)]
    detail(ch, hoops, small + along, hoops[:3], (), [(7.27, .62), (8.6, .30), (9.9, .20), (11.7, .45), (12.2, .80)], small[8:9]); gap(ch, [geom_curve(F((5.08, .615), (5.6, .532), (6.0, .468), (6.5, .418), (6.86, .395), (6.93, .33), (6.955, .15), (6.965, -.05)))], .0060, .85); screws(ch, [circle(11.30, .98, .118)], .062, .0055, 1.6); screws(ch, [q + [.018, 0] for q in hoops], .042, a=.22); gap(ch, [F((7.8, .02), (7.8, .28), (8.35, .20))], .004, .25)
    # auxiliary air door with its red frame, the slot in it; on the left side the outlet behind it; bolts
    q = cover(5.365, 5.545, .725, 1.035, .030); ch.mix(ch.lines([q], .013), RED, .80); ch.mix(ch.poly([geom_curve(F((5.385, 1.0), (5.383, .88), (5.388, .79), (5.42, .752), (5.52, .744), (5.52, .772), (5.45, .790), (5.424, .84), (5.420, .94), (5.422, 1.0), (5.385, 1.0)))]), rgb('141517'), .96); ch.mix(ch.dots([(5.485, .885)], .016), RED, .7)
    if L: q = cover(5.70, 5.89, .835, .965, .012); ch.mix(ch.poly([q]), rgb('55585c'), .90); ch.mix(ch.lines([q], .008), rgb('1b1d20'), .75); ch.mix(ch.lines([F((5.73 + .032 * k, .85), (5.73 + .032 * k, .95)) for k in range(5)], .006), rgb('232528'), .7)
    ch.mix(ch.dots([(6.13, .625)], .024), rgb('2b2e32'), .85); ch.mix(ch.dots([(6.13, .625)], .011), rgb('8c9094'), .8); ch.mix(ch.dots([(7.165, .635)], .020), rgb('34373b'), .55 if L else .25); ch.mix(ch.lines([circle(13.17, .36, .036)], .010), RED, .8)
    if not L: ch.mix(ch.poly([cover(7.90, 7.99, .025, .095, .008), cover(8.01, 8.10, .025, .095, .008)]), rgb('2e3135'), .85)
    arrow(ch); lamp(ch, cover(12.47, 12.83, 1.215, 1.280, .030)); stick(ch, emblem(), 12.36, .905, .560, -1); label(ch, 'NO STEP', 9.15, .36, .026, INK, -1, a=.6); label(ch, 'NO STEP', 11.60, .30, .026, INK, -1, a=.6); wear(ch, hoops)
    # a little soot in front of the nozzle, dust at the foot of the fin
    ch.mix(smooth(13.02, 13.36, z) * np.clip(.45 + ch.noise(.16, 1.5, 81) * .4, 0, 1) * .18, rgb('38352f')); ch.mix(smooth(.42, .22, v) * smooth(9.6, 11.0, z) * np.clip(.2 + ch.noise(.12, 3, 82) * .5, 0, 1) * .16, rgb('6b6353'))


# ---------------------------------------------------------------- underside
def low(ch):
    ch.col[:] = BELLY; z, v = grid(ch); hi = ch.hi[1] + .02; J = [ring(q, -.02, hi) for q in (5.77, 7.04, 8.41, 9.69, 11.0, 11.96, 12.97)]; P = lambda *p: path(v_low, p); B = lambda a, b, c, d: bx(v_low, a, b, c, d); ch.mix(smooth(.055, .045, z - 4.655) * (v > .2), PALE * 1.04, .8)
    nose = [P((5.08, .17), (5.45, .17), (5.45, .0))]; main = [B(7.65, 8.55, .24, 1.10), P((7.65, .66), (8.55, .66))]; along = [P((5.77, .50), (7.04, .52), (9.69, .54), (11.0, .50)), P((11.0, .30), (12.97, .26))]
    small = [B(6.45, 6.75, .08, .30), B(6.85, 7.0, .60, .90), B(8.70, 9.0, .10, .34), B(8.70, 8.95, .62, .92), B(9.80, 10.15, .12, .40), B(10.20, 10.50, .55, .74), B(9.15, 9.50, .62, .86), B(12.35, 12.55, .06, .20), B(5.95, 6.25, .60, .82)]
    detail(ch, J + along, small, J, (), [(q, v_low(q, r)) for q, r in ((6.1, .35), (7.3, .3), (9.3, .3), (10.3, .30), (11.4, .22), (12.8, .10), (9.6, .85))], small); gap(ch, nose + main, .0058, .42); screws(ch, [q + [.02, 0] for q in J], .045)
    # cooling air outlet with its bars, drain and the round recess behind it, hole in the side of the intake
    q = B(12.02, 12.26, .265, .385); ch.mix(ch.poly([q]), rgb('1b1d1f'), .95); a, b = v_low(12.14, .265), v_low(12.14, .385); ch.mix(ch.lines([F((12.02 + .24 * k / 5, a), (12.02 + .24 * k / 5, b)) for k in range(1, 5)], .009), rgb('8b8d8c'), .8); ch.mix(ch.lines([q], .008), rgb('9b9c9a'), .6)
    c = v_low(12.66, .27); t = np.linspace(0, 6.2832, 25); ch.mix(ch.poly([np.stack([12.66 + .085 * np.cos(t), c + .040 * np.sin(t)], 1)]), rgb('202224'), .92); c = v_low(5.48, .90); ch.mix(ch.dots([(5.48, c)], .017), rgb('17191b'), .9)
    for a, b, w in ((9.98, .12, .05), (11.25, .34, .04)): c = v_low(a, b); ch.mix(ch.poly([cover(a, a + .13, c, c + w, .010)]), rgb('1d1f21'), .88)
    label(ch, 'NO STEP', 9.40, v_low(9.4, .74), .026, INK, a=.5); wear(ch, J + along); ch.mix(smooth(.55, .1, v) * smooth(8.9, 9.6, z) * np.clip(.15 + ch.noise(.06, 12, 82) * .55, 0, 1) * .20, rgb('5c5447')); ch.mix(smooth(12.85, 13.34, z) * np.clip(.45 + ch.noise(.16, 1.5, 81) * .4, 0, 1) * .24, rgb('38352f'))
    for q in (8.57, 9.70, 11.02): streaks(ch, q, .18)


# ---------------------------------------------------------------- wings
HINGE = lambda x: 6.437 + (np.asarray(x, float) - 1.18) * 1.494          # rear edge of the slats
WING_L = (F((5.4, .9), (7.14, .9), (7.15, 1.18), (7.27, 1.30), (7.36, 1.45), (7.31, 1.60), (7.12, 1.75), (6.90, 1.84), (6.70, 1.92), (6.2, 2.1), (5.4, 1.9)),
          F((7.85, 3.0), (8.06, 2.72), (8.28, 2.48), (8.50, 2.40), (8.80, 2.38), (9.12, 2.42), (9.50, 2.52), (9.88, 2.57), (10.20, 2.52), (10.45, 2.36), (10.62, 2.10), (10.72, 1.80), (10.77, 1.50), (10.78, 1.18), (10.78, .8), (12.3, .8), (12.3, 2.02), (11.78, 2.10), (11.40, 2.32), (11.12, 2.48), (11.02, 2.72), (10.90, 2.95), (10.65, 3.10), (10.40, 3.22), (10.20, 3.38), (9.99, 3.43), (9.86, 3.53), (9.72, 3.74), (9.55, 4.0)))
WING_R = (F((6.1, 1.95), (6.45, 1.77), (6.70, 1.735), (6.95, 1.72), (7.20, 1.66), (7.42, 1.55), (7.56, 1.42), (7.65, 1.30), (7.70, 1.18), (7.72, .8), (9.22, .8), (9.24, 1.18), (9.29, 1.32), (9.30, 1.50), (9.25, 1.75), (9.11, 2.03), (8.94, 2.21), (8.68, 2.35), (8.36, 2.44), (8.07, 2.68), (7.85, 3.0)),
          F((10.33, .8), (10.35, 1.18), (10.46, 1.35), (10.55, 1.55), (10.62, 1.77), (10.65, 2.0), (10.66, 2.28), (10.71, 2.43), (10.85, 2.50), (11.05, 2.53), (11.16, 2.56), (11.30, 2.65), (11.50, 2.78), (11.72, 2.85), (12.3, 2.90), (12.3, 1.95), (11.82, 1.87), (11.66, 1.82), (11.55, 1.70), (11.44, 1.50), (11.30, 1.30), (11.18, 1.15), (11.08, .95), (11.05, .8)))


def wing(ch, up, side):
    z, x = grid(ch); h = half(ch); W = F; L = side == 'L'; ch.col[:] = PALE if up else BELLY; le, te = S.wing_le, S.wing_te; line = lambda f, a, b, n=9: W(*[(float(f(q)), q) for q in np.linspace(a, b, n)])
    if up: [patch(ch, GREY, geom_curve(P)) for P in (WING_L if L else WING_R)]
    lead = [line(HINGE, 1.40, 4.02)]; split = [W((8.10, 2.69), (8.235, 2.57), (8.385, 2.475))]; spars = [line(lambda q: lerp(HINGE(q), ZH, k), 1.22, 3.9) for k in (.36, .72)]; ribs = [W((float(HINGE(q)), q), (ZH - .01, q)) for q in (1.86, 2.33, 2.92, 3.42)]; small = [cover(9.42, 9.72, 2.22, 2.46, .10), cover(10.60, 10.90, 2.58, 2.76, .03), cover(10.48, 10.76, 3.30, 3.46, .03), cover(10.42, 10.70, 3.56, 3.74, .03), cover(9.05, 9.32, 1.62, 1.84, .03)]
    detail(ch, spars[:1] + ribs[1:3], spars[1:] + ribs[::3] + small + [W((float(le(q)) + .02, q), (float(HINGE(q)), q)) for q in (1.95, 3.35)], spars[:1] + ribs[1:3], (), [(8.9, 1.55), (8.9, 1.72), (9.78, 3.22), (9.95, 3.42), (10.15, 3.13), (11.30, 3.56), (11.34, 3.20), (11.50, 1.55), (11.48, 1.90)], small[:1]); gap(ch, lead + split, .0062, .62); screws(ch, [line(lambda q: HINGE(q) + .028, 1.45, 4.0), W((ZH - .035, 1.25), (ZH - .035, 4.25))], .042)
    brake = [W((7.72, 1.26), (8.24, 1.26), (8.24, 1.80), (7.72, 1.80), (7.72, 1.26))]; gap(ch, brake, .0050, .40)
    # the gaps round the elevons
    ch.mix(np.exp(-((z - ZH - .006) / .012) ** 2) * (x < 4.31), BLACK, .42 * GAPS); ch.mix(ch.lines([W((ZH, q), (float(te(q)), q)) for q in (2.334, 4.306)], .009), BLACK, .40 * GAPS)
    if up:
        # "no step": a thin row of red dashes round the part of the wing that may be walked on
        g = geom_curve(W((6.86, 1.325), (7.5, 1.285), (8.05, 1.225), (8.20, 1.34), (8.25, 1.50), (8.13, 1.72), (8.06, 1.93), (8.14, 1.98), (8.50, 1.98), (8.55, 1.87), (9.0, 1.86), (9.12, 1.80), (9.18, 1.55), (9.14, 1.33), (9.06, 1.215)), 5); dash(ch, g); dash(ch, W((9.10, 1.205), (10.98, 1.205))); dash(ch, W((10.985, 1.22), (10.985, 4.20)))
        if L: decal(ch, emblem(), 10.02, h * 2.87, .76, .76, 1, 0)
        label_x(ch, 'NO STEP', 11.52, h * 3.05, .034, INK, .55); label_x(ch, 'NO STEP', 11.52, h * 1.62, .034, INK, .55)
    else:
        if not L: decal(ch, emblem(), 9.98, h * 2.83, .74, .74, -1, 0)
        ch.mix(ch.poly([W((ZH - .015, q - r), (ZH + .13, q - r * .45), (ZH + .13, q + r * .45), (ZH - .015, q + r)) for q, r in ((2.24, .060), (2.53, .060), (3.72, .052), (1.09, .066))], .002), rgb('1c1e20'), .80); ch.mix(ch.dots([(a, b) for b, c in ((2.33, 7.7), (3.32, 9.0)) for a in (c, c + .5, c + 1.0)], .016), INK, .5); label_x(ch, 'NO STEP', 11.52, h * 3.05, .034, INK, .5, -1)
    wear(ch, spars[:1] + ribs[1:3]); d = (z - le(x)) * .53; ch.mix(smooth(.016, .002, d) * (z < ZH) * .22, rgb('d2d3d3')); streaks(ch, np.where(x < 4.3, ZH + .016, 99), .26)


def dash(ch, P, step=.070, k=.55):
    """row of short dashes along a line"""
    P = np.asarray(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); at_ = lambda q: np.array([np.interp(q, s, P[:, i]) for i in (0, 1)]); ch.mix(ch.lines([np.array([at_(q), at_(min(q + step * k, s[-1]))]) for q in np.arange(0, s[-1], step)], .009), RED, .34)


def strake(ch, up, side): ch.col[:] = (GREY if side == 'L' else PALE) if up else (GREY if side == 'L' else BELLY); wear(ch, [], .8, .03)


# ---------------------------------------------------------------- fin, rudder and the fillet in front of it (z, y); housing of the braking parachute
def fin(ch, side):
    L = side == 'L'; ch.col[:] = PALE; z, y = grid(ch); le, te, cut = A.fin_le, A.fin_te, A.fin_cut
    patch(ch, GREY, F((8.7, .9), (10.44, .9), (10.44, 2.2), (8.7, 2.2)), np.concatenate([F((11.95, .9)), geom_curve(F((11.95, 1.40), (11.95, 1.75), (12.0, 2.0), (12.12, 2.16), (12.28, 2.30), (12.40, 2.44), (12.44, 2.57), (12.40, 2.68), (12.28, 2.755), (12.08, 2.81), (11.7, 2.84))), F((11.7, 3.3), (12.45, 3.275)), geom_curve(F((12.45, 3.275), (12.60, 3.258), (12.80, 3.235), (13.0, 3.19), (13.15, 3.11), (13.30, 3.01), (13.45, 2.90), (13.70, 2.80))), F((14., 2.8), (14., .9))]))
    spar = [F((10.98, 1.16), (10.98, 2.08)), F((11.20, 1.68), (12.40, 3.0)), F((12.42, 3.222), (13.60, 3.222))]; ribs = [F((float(le(q)) + .10, q), (float(cut(q)) - .02, q)) for q in (1.98, 2.50)] + [np.array([(float(cut(q)) - .14, q) for q in (1.46, 2.84)])]; rud = [F((float(cut(q)) + .03, q), (float(te(q)) - .02, q)) for q in (1.86, 2.34)]
    detail(ch, spar, ribs + rud + [cover(11.05, 11.22, 1.46, 1.62, .03), cover(12.10, 12.30, 3.02, 3.16, .02)], spar[:2], (), [(12.86, 2.05), (12.9, 1.75), (13.35, 3.10), (11.5, 1.6), (13.43, 3.16)]); gap(ch, [F((10.985, 1.06), (10.985, 2.12))], .0050, .30); screws(ch, [spar[0] + [.02, 0], spar[1] + [.02, 0]], .042)
    gap(ch, [np.array([(float(cut(q)) + .006, q) for q in np.linspace(1.42, 2.85, 5)])], .010, .55); gap(ch, [F((float(cut(2.846)), 2.846), (float(te(2.846)), 2.846))], .008, .45)
    stick(ch, number('2040', INK, .168), 12.295, 1.925, .285, a=.95); stick(ch, number('E140', INK, .125, .44, .66), 12.290, 1.612, .162, a=.90); q = F((11.72, 2.375), (11.985, 2.655)); t = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0]); n = np.array([-t[1], t[0]]) * .040; lamp(ch, closed(np.array([q[0] - n, q[1] - n, q[1] + n * .9 + t * .01, q[0] + n * .9 + t * .01])))
    label(ch, 'MIRAGE 2000-5', 13.31, 2.69, .030, INK, a=1.2); stick(ch, script(), 13.02, 1.585, .085, a=.62); ch.mix(ch.dots([(12.86, 2.055), (12.885, 2.055)], .010), INK, .7); ch.mix(ch.lines([circle(10.72, 1.30, .022)], .007), RED, .6)
    wear(ch, spar, .7, .12); d = (z - le(np.minimum(y, 3.4))) * .62; ch.mix(smooth(.020, .003, d) * (z > 10.2) * .30, rgb('d2d3d3')); ch.mix(smooth(1.62, 1.40, y) * smooth(10.3, 10.8, z) * np.clip(.2 + ch.noise(.10, 4, 83) * .5, 0, 1) * .16, rgb('6b6353'))


def house(ch):
    ch.col[:] = PALE; z, v = grid(ch); hi = ch.hi[1] + .02; ch.mix(smooth(11.73, 11.75, z + .10 * v), GREY); ch.mix(smooth(13.225, 13.235, z), PALE); J = [F((q, -.02), (q, hi)) for q in (11.0, 12.05, 13.23)]; detail(ch, J, [], J); gap(ch, J[2:], .0060, .60); screws(ch, [q + [.018, 0] for q in J], .035); ch.mix(ch.lines([circle(12.18, .235, .030)], .009), RED, .8); wear(ch, J, .8, .05); ch.mix(smooth(13.62, 13.78, z) * .25, rgb('5d5c58'))


# ---------------------------------------------------------------- small parts
def pylon(ch):
    ch.col[:] = rgb('6d7279'); a, b = ch.lo[1], ch.hi[1]; J = [ring(q, a, b) for q in (7.95, 8.55, 9.0, 9.35, 9.9, 10.3)]; detail(ch, J, [F((7.3, w), (10.9, w)) for w in np.linspace(a, b, 5)[1:-1]], J); ch.mix(ch.dots([(q, w) for q in np.arange(7.7, 10.7, .30) for w in np.linspace(a, b, 9)[1::2]], .008), INK, .5); wear(ch, [], 1., .02)


def panel(ch):
    """instrument panel of the 2000-5: the head-level display with its hood in the middle, a colour screen under it and one at each side"""
    ch.col[:] = rgb('25282b'); ln = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a); G_, C, Y_, B_ = rgb('4fd07a'), rgb('d8dad6'), rgb('d9b23c'), rgb('3b8fb0'); ch.mul((1 + .05 * ch.noise(.05, 1, 3)).astype(np.float32)); g = np.random.default_rng(9)
    def screen(x, y, w, h, keys=5, bg='0a1512'):
        ch.mix(ch.poly([cover(x - w / 2 - .016, x + w / 2 + .016, y - h / 2 - .016, y + h / 2 + .016, .006)]), rgb('15171a')); ch.mix(ch.poly([np.array(rect(x - w / 2, x + w / 2, y - h / 2, y + h / 2))]), rgb(bg)); t = np.linspace(-.8, .8, keys)
        ch.mix(ch.dots([(x + k * w / 2, y + s * (h / 2 + .008)) for k in t for s in (1, -1)] + [(x + s * (w / 2 + .008), y + k * h / 2) for k in t for s in (1, -1)], .0034), rgb('8d9196'), .8)
    ch.mix(ch.poly([cover(-.098, .098, .176, .300, .014)]), rgb('101113')); screen(0, .240, .132, .088, 0, '0b1a14'); c = F((0, .208)); ln([c + .034 * k * np.stack([np.sin(q := np.linspace(-1., 1., 15)), np.cos(q)], 1) for k in (.8, 1.6)], .0018, G_, .8); ln([np.array([c, c + [.045 * np.sin(k), .066 * np.cos(k)]]) for k in (-.6, .6)], .0014, G_, .7); ch.mix(ch.dots([(-.018, .252), (.022, .262)], .0036), Y_, .9)
    for s in (-1, 1): screen(s * .196, .180, .100, .100)
    ch.mix(ch.poly([np.array(rect(-.246, -.146, .130, .176))]), rgb('5d4a33'), .85); ch.mix(ch.poly([np.array(rect(-.246, -.146, .176, .230))]), rgb('2f6e93'), .85); ln([F((-.215, .176), (-.203, .176)), F((-.189, .176), (-.177, .176))], .0024, Y_); ln([circle(.196, .180, r) for r in (.018, .036)] + [np.array([(.196, .140), (.196, .220)]), np.array([(.156, .180), (.236, .180)])], .0015, G_, .7); ch.mix(ch.dots([(.212, .200), (.184, .166)], .0032), Y_, .9)
    screen(0, .100, .112, .096, 5); ln([np.array([(-.044, .064 + .012 * k), (-.044 + w, .064 + .012 * k)]) for k, w in enumerate((.050, .070, .044, .062, .054, .036))], .0024, B_, .8); ln([np.array([(.030, .062), (.030, .062 + h)]) for h in (.05,)] + [np.array([(.040, .062), (.040, .062 + h)]) for h in (.036,)], .0050, G_, .8)
    for x, y, r in ((-.160, .062, .024), (.160, .062, .024), (.232, .062, .024), (-.232, .062, .024), (-.110, .285, .015), (.110, .285, .015), (.262, .285, .013), (-.262, .285, .013)): ch.mix(ch.dots([(x, y)], r), rgb('121416')); ln([circle(x, y, r * .82)], .0018, C, .6); k = g.uniform(-2, 2); ln([np.array([(x, y), (x + r * .62 * np.sin(k), y + r * .62 * np.cos(k))])], .0024, C)
    ch.mix(ch.dots(np.stack([g.uniform(-.29, .29, 50), g.choice([.012, .024, .312], 50)], 1), .0036), rgb('c9cbc8'), .5); ch.mix(ch.dots(np.stack([np.linspace(-.10, .10, 6), np.full(6, .322)], 1), .0046), rgb('b03328'), .85)


COLOURS = dict(black='15171a', cockpit='4a4f54', console='2a2d30', seat='26282a', cushion='454438', suit='5d6350', glove='44483b', helmet='a5a9ab', visor='14120f', mask='34373a', metal='75726c', light_l='c01818', light_r='14a048', light_w='e6e4d4', dark='2d3034', rail='57504e', white='d9dbd8', probe='6f7376', yellow='c9a43a', harness='a8502c', boot='1b1a19',
               skin='bdbfc3', frame='b1b3b7', belly='b6b7b8', lens='141d29', red='a01c1c', amber='a8662a', radome='2b2d30', rubber='1c1d1e', steel='777168', pylon='6d7279', finskin='8b8f98', tan='b0985c')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n in ('front', 'top', 'fin'): globals()[n](ch, side)
    elif n in ('low', 'house', 'pylon'): globals()[n](ch)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('strakeU', 'strakeL'): strake(ch, n[-1] == 'U', side)
    elif n == 'cone': ch.col[:] = GREY; z, _ = grid(ch); ch.mix(smooth(4.95, 5.4, z), rgb('3a3d42'), .8); detail(ch, [ring(4.535, -1, 1), ring(4.98, -1, 1)], (), [np.zeros((2, 2))]); wear(ch, [], .8, .03)
    elif n == 'ductin': z = ch.pos[..., 2]; c = blend(np.broadcast_to(GREY * 1.02, ch.col.shape).copy(), rgb('9b9d9f'), smooth(4.72, 4.95, z)); ch.col[:] = blend(c, rgb('1a1b1d'), smooth(5.6, 7.2, z)); detail(ch, [ring(q, -1, 9) for q in (5.3, 6.0, 6.7)], (), [np.zeros((2, 2))]); weather(ch, 1.5, 1.5)
    elif n == 'panelF': panel(ch)
    elif n == 'sw': swatches(ch)
    elif n in ('dark', 'skin'): ch.col[:] = {'dark': rgb('232528'), 'skin': PALE}[n]; ch.cov[:] = 1
    else: ch.col[:] = PALE


coat.setup(atlas={'nose': ('front', 'fin', 'panelF', 'strake', 'cone'), 'wing': ('wingU', 'wingL'), 'body': None}, dmax=420, dens=dict(wingL=.72, low=.85, ductin=.30, sw=1.6, panelF=2.2, pylon=.55, cone=.6, strake=.7, dark=.2, skin=.4), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS, gaps=GAPS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'm2000_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
