"""F-14A: the paint work (tools: kit/coat.py). Weathered grey with black anti-glare panel, black fins with skull and crossbones and red
stripes, side number 101, full-colour star and bars. Panel lines after the three-view drawings and photographs."""
import os, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw
import shape as S
import airframe as A
from shape import smooth, lerp, _t, _n, ZI, ZD, ZP
from kit import geom, coat
from kit.coat import (BLACK, WHITE, T8, blend, bmap, decal, detail, grille, number, path, picture, rect, rgb, ring, simple, spline, streaks, swatches, text, weather)

UP, SIDE, LOW, RADOME = rgb('969b9c'), rgb('9fa3a3'), rgb('aaadab'), rgb('a5a69f')
TAR, RED, YELLOW, BLUE, INK, GOLD = rgb('232528'), rgb('9a2a2b'), rgb('cfa336'), rgb('1f2b45'), rgb('1d1e20'), rgb('c9c2a2')


# ---------------------------------------------------------------- places on the charts of the body
CH = None                     # the chart that is being painted


def feat(z):
    """features of the cross-section near z (they only tell where to look)"""
    r = round(z / .02) * .02
    for e in (ZI, ZD, S.ZG1): r = min(r, e - .005) if z <= e else max(r, e + .005)
    return bmap(r)[2]


def v_side(z, y):
    """nose, cockpit and hump at the height y; fuselage under the roof"""
    f = feat(z); c = lambda t: A.c_front(z, f, f[t])
    if z <= ZI: return CH.find(z, 1, y, c('G'), c('B'))
    return CH.find(z, 1, y, c('G' if z < S.ZG1 else 'T'), c('H')) if y > _t['rf'](z) else CH.find(z, 1, y, A.c_side(z, f, f['R']), A.c_side(z, f, f['B']))


def v_nose(z, x): f = feat(z); return CH.find(z, 0, x, A.c_front(z, f, 0.), A.c_front(z, f, f['E']))                     # upper side in front of the glass
def v_belly(z, x): f = feat(z); c, e = (A.c_front, 'E') if z <= ZI else (A.c_side, 'W'); return CH.find(z, 0, x, c(z, f, f['B']), c(z, f, f[e]))
def v_top(z, x): f = feat(z); return CH.find(z, 0, x, A.c_top(z, f, 0. if z >= S.ZCR else f['H']), A.c_top(z, f, f['E']))
def v_glove(z, x): f = feat(z); return CH.find(z, 0, x, A.c_under(z, f, f['E2']), 0.)
def v_flank(z, y): f = feat(z); return CH.find(z, 1, y, A.c_under(z, f, f['E2']), 0.)
def v_nac(z, y): f = feat(z); return CH.find(z, 1, y, 0., A.c_under(z, f, f['N']))
def v_in(z, x): f = feat(z); return CH.find(z, 0, x, 0., A.c_inner(z, f, f['N']))


def L(fn, *p): return path(fn, p)
def box(fn, a, b, c, d): return np.concatenate([path(fn, [(a, c), (b, c)]), path(fn, [(b, c), (b, d)]), path(fn, [(b, d), (a, d)]), path(fn, [(a, d), (a, c)])])


# ---------------------------------------------------------------- pictures
def star(n=460):
    """national insignia: blue disc with a white star, white bars with a red stripe"""
    def dr(d, k):
        R = n * k / 4.42; cx, cy = n * k / 2, R * 1.14; b = R / 8; top = cy - R * .309
        d.rectangle([cx - 2 * R - b, top - b, cx + 2 * R + b, top + R / 2 + b], fill=T8(BLUE)); d.ellipse([cx - R - b, cy - R - b, cx + R + b, cy + R + b], fill=T8(BLUE))
        d.rectangle([cx - 2 * R, top, cx + 2 * R, top + R / 2], fill=T8(WHITE)); d.rectangle([cx - 2 * R, top + R / 6, cx + 2 * R, top + R / 3], fill=T8(RED)); d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=T8(BLUE))
        d.polygon([(cx + R * r * np.sin(t), cy - R * r * np.cos(t)) for r, t in ((1. if i % 2 == 0 else .382, np.pi * i / 5) for i in range(10))], fill=T8(WHITE))
    h = int(n / 4.42 * 2.28); return picture(n, h, dr, 3), n / h


def skull(n=420):
    """skull and crossbones"""
    def dr(d, k):
        w = T8(rgb('dcdcd4')); b = T8(rgb('1b1c1e')); S_ = n * k / 100.; e = lambda x, y, r, c: d.ellipse([(x - r) * S_, (y - r) * S_, (x + r) * S_, (y + r) * S_], fill=c); g = lambda P, c: d.polygon([(x * S_, y * S_) for x, y in P], fill=c)
        for sx in (1, -1):              # crossed bones
            p = [(50 - sx * 35, 74), (50 + sx * 35, 114)]; d.line([(x * S_, y * S_) for x, y in p], fill=w, width=int(8 * S_)); u = np.array([sx * 70, 40.]) / np.hypot(70, 40); v = np.array([-u[1], u[0]])
            for q, o in ((p[0], -1), (p[1], 1)):
                for t in (1, -1): e(*(np.array(q) + u * o * 2.2 + v * t * 4.6), 5.8, w)
        half = [(0, 3), (13, 5), (23, 13), (28.5, 25), (28.5, 37), (24.5, 46), (26, 54), (23, 60), (16, 63), (14.5, 71), (13, 80), (7, 85), (0, 86)]; o = spline(half + [(-x, y) for x, y in half[-2:0:-1]], 8) + [50, 0]; g(o * [1.09, 1.03] - [4.5, 1.2], b); g(o, w)
        for sx in (1, -1):
            g(spline([(50 + sx * x, y) for x, y in ((5, 45), (6.5, 38), (14, 34.5), (21.5, 35), (23.5, 41), (20, 48.5), (12.5, 51), (7, 49.5))], 8), b); g(spline([(50 + sx * x, y) for x, y in ((.9, 51), (3.4, 55), (5.2, 60), (3, 61.5), (.9, 59.5))], 6), b); d.line([((50 + sx * x) * S_, y * S_) for x, y in ((23, 56), (17, 60.5), (15.5, 66))], fill=b, width=int(1.3 * S_), joint='curve')
        for x in (-10.5, -6.3, -2.1, 2.1, 6.3, 10.5): d.line([((50 + x) * S_, (67.2 - abs(x) * .06) * S_), ((50 + x * .96) * S_, (79.5 - abs(x) * .22) * S_)], fill=b, width=int(1.25 * S_))
        d.line([((50 + x) * S_, (73.6 - abs(x) * .10) * S_) for x in np.linspace(-13.5, 13.5, 12)], fill=b, width=int(1.5 * S_), joint='curve')
    return picture(n, int(n * 1.26), dr, 3)


CW, CH_ = 2.35, .88           # size of the warning mark, metres


def chevron(side, n=1100):
    """red warning mark on the outer wall of the air intake; side: 1 left, -1 right (the drawing is mirrored, its words are not)"""
    def dr(d, k):
        m = n * k / CW; X = lambda x: (x + .45 if side > 0 else CW - .45 - x) * m; Y = lambda y: (y + .12) * m; F = lambda h: coat.font('sans', int(h * m)); r, w = T8(RED), T8(WHITE)
        d.line([(X(x), Y(y)) for x, y in ((-.40, -.035), (1.80, .43), (.98, .68))], fill=r, width=int(.085 * m), joint='curve')
        for t, x, y, a in (('JET', .80, .220, -12), ('INTAKE', 1.40, .552, 17)):
            im = Image.new('RGBA', (int(.5 * m), int(.12 * m))); ImageDraw.Draw(im).text((im.width / 2, im.height / 2), t, font=F(.062), fill=w, anchor='mm'); im = im.rotate(a * side, expand=True, resample=Image.BICUBIC); d._image.paste(im, (int(X(x) - im.width / 2), int(Y(y) - im.height / 2)), im)
        d.text((X(1.165), Y(.408)), 'DANGER', font=F(.058), fill=r, anchor='mm')
    return picture(n, int(n * CH_ / CW), dr, 2)


def label(t, col=INK, h=40): return text(t, col, h=h)
def words(ch, t, z, y, w, s, col=INK, axis=1, rot=0, a=.85): im, r = label(t, col); decal(ch, im, z, y, w, w / r, s, axis, rot, a)


# ---------------------------------------------------------------- ground colour, wear
def base(ch):
    n = ch.nor[..., 1]; c = blend(np.broadcast_to(SIDE, ch.col.shape).copy(), UP, smooth(.35, .8, n)); ch.col[:] = blend(c, LOW, smooth(.35, .85, -n))


def wear(ch, joints=(), amount=1.0):
    """touched-up places, rubbed joints, dirt"""
    g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); A_ = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(A_ * 1.5)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.05, .42), g.uniform(.03, .16); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.02, .02, (4, 2)); f += ch.poly([q], .006).astype(np.float32) / 255 * float(g.choice([-.045, -.03, .03, .045, .06]))
    ch.mul(f)
    if len(joints): m = ch.lines(joints, .040); m = cv2.GaussianBlur(m, (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.22, 2, 31), 0, 1); ch.mix(m * .20 * amount, rgb('b9bcba'))
    d = np.clip(ch.noise(.055, 7, 32) * .75 + ch.noise(.016, 3, 34) * .45 - .5, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .3, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .30 * amount, rgb('4f4a43')); p = np.clip(ch.noise(.011, 1.3, 49) - 1.15, 0, 1) * np.clip(ch.noise(.5, 1.3, 50) + .1, 0, 1); ch.mix(p * .5 * amount, rgb('56504a')); weather(ch, 1.35 * amount, .95 * amount)


def tar(ch, m, a=.94):
    """matt black areas, rubbed through to the grey here and there"""
    m = np.asarray(m, np.float32) / (255 if np.asarray(m).dtype == np.uint8 else 1); ch.mix(m * a * (1 - np.clip(ch.noise(.016, 2.5, 35) + .5 * ch.noise(.09, 2, 36) - 1.5, 0, .45)), TAR)


# ---------------------------------------------------------------- the single charts
def front(ch, side):
    s = 1 if side == 'L' else -1; base(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; end = lambda q: (float(A.c_front(q, bmap(q)[2], bmap(q)[2]['G'])), v_belly(q, 0))
    joint = np.array([(1.84, v_nose(1.84, 0)), (1.87, v_nose(1.87, .17)), (1.95, v_nose(1.95, .33))] + [(a, v_side(a, b)) for a, b in ((2.06, .62), (2.14, .50), (2.18, .40), (2.17, .10), (2.15, -.15), (2.14, -.35))] + [(2.14, v_belly(2.14, .2)), (2.14, v_belly(2.14, 0))])
    cend = np.array([(7.46, v_side(7.46, .94)), (7.50, v_side(7.50, 1.08)), (7.60, CH.find(7.60, 0, .10, A.c_front(7.60, feat(7.60), 0.), A.V0)), (7.62, A.c_front(7.62, feat(7.62), 0.))])          # rear end of the canopy
    maj = [joint, L(v_side, (3.02, .70), (2.98, -.46)), np.array([(2.98, v_side(2.98, -.46)), (2.98, end(2.98)[1])]), L(v_side, (3.76, .775), (3.76, -.30)), L(v_side, (4.70, .83), (4.70, -.56)), ring(5.16, v_side(5.16, .30), end(5.16)[1]), L(v_side, (5.80, .88), (5.80, -.56)), L(v_side, (2.18, .31), (4.70, .33)), L(v_side, (2.17, -.09), (5.80, -.09)), L(v_side, (3.0, -.41), (6.0, -.41)),
           L(v_side, (3.10, .80), (3.6, .80), (4, .82), (5, .865), (6, .90)), L(v_side, (6.08, .903), (7.15, .93), (7.46, .94)), cend]
    gear = L(v_belly, (3.86, .215), (5.72, .225)); maj += [gear, ring(3.86, gear[0, 1], end(3.86)[1]), ring(5.72, gear[-1, 1], end(5.72)[1]), L(v_belly, (3.86, .004), (5.72, .004))]
    P = [box(v_side, *q) for q in ((2.30, 2.92, -.03, .25), (3.08, 3.70, -.03, .25), (3.84, 4.62, -.02, .27), (2.30, 2.92, .37, .60), (3.12, 3.70, .39, .66), (3.84, 4.10, .39, .64), (4.18, 4.64, .39, .70), (4.80, 5.10, .40, .74), (5.24, 5.74, .40, .72), (4.16, 4.38, .10, .245), (5.28, 5.52, .05, .24), (4.80, 5.10, -.36, -.16), (5.26, 5.72, -.36, -.16), (3.60, 3.90, -.37, -.16), (6.2, 6.9, -.36, .10), (7.0, 7.8, -.36, .05), (7.9, 8.7, -.34, -.05))]
    lad = L(v_side, (4.56, .12), (5.13, .12), (5.10, -.39), (4.60, -.39), (4.56, .12)); mnr = P + [lad, L(v_side, (6.2, -.42), (8.9, -.42)), L(v_side, (6.1, .16), (8.4, .10)), ring(6.98, v_side(6.98, .30), v_belly(6.98, 0)), ring(7.86, v_side(7.86, .24), v_belly(7.86, 0)), L(v_belly, (6.1, .30), (8.95, .30)), L(v_belly, (2.2, .30), (3.8, .30))]
    mnr += [L(v_side, (6.40, .92), (6.40, .52)), L(v_side, (7.05, .92), (7.05, .54))]; el = np.array([(q, v_side(q, w)) for q, w in ((4.13 + .18 * np.cos(t), -.355 + .072 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 25))])
    hole = [(2.03, v_nose(2.03, .20)), (4.44, v_side(4.44, .55)), (3.45, v_side(3.45, .12)), (5.62, v_side(5.62, .10)), (2.62, v_side(2.62, .47)), (5.0, v_side(5.0, .20)), (6.6, v_side(6.6, .72)), (3.3, v_belly(3.3, .4)), (6.4, v_belly(6.4, .5))]
    if side == 'L': gunplate(ch)
    detail(ch, maj, mnr, (), (), hole, P + [lad]); ch.mix(ch.dots([(2.01, v_nose(2.01, .03))], .030), BLACK, .9); ch.mix(ch.poly([el]), rgb('4a4d50'), .8); [ch.mix(ch.lines([L(v_side, (3.98, h), (4.28, h))], .006), BLACK, .7) for h in (-.40, -.37, -.34, -.31)]
    # radome: a plastic part of another shade, lightning strips, metal tip
    m = ch.poly([np.concatenate([joint, [(0, ch.lo[1] - .1), (0, ch.hi[1] + .1)]])], .0012); ch.mix(m, RADOME, .85); k = (m.astype(np.float32) / 255) * smooth(1.55, 2.1, z); ch.mix(k * .22, rgb('6f6d66')); ch.mix(np.exp(-(z / .05) ** 2), rgb('77736b'), .8)
    for h in (.2, .55, .82): ch.mix(ch.lines([np.array([(q, lerp(end(q)[1], float(A.c_front(q, bmap(q)[2], 0.)), h)) for q in np.linspace(.12, 1.9, 40)])], .008), rgb('8a8a84'), .35)
    # anti-glare panel from the radome round the windscreen, black frame along the canopy
    e = [(1.86, v_nose(1.86, .10)), (1.94, v_nose(1.94, .31)), (2.04, v_side(2.04, .60)), (2.30, v_side(2.30, .625)), (3.0, v_side(3.0, .695)), (3.40, v_side(3.40, .738)), (3.75, v_side(3.75, .780))]; e += [(q, v_side(q, w)) for q, w in ((4.1, .820), (4.5, .845), (5, .865), (5.5, .885), (6, .90))] + [(6.06, v_side(6.06, .903)), (6.5, v_side(6.5, .915)), (7.15, v_side(7.15, .93)), (7.46, v_side(7.46, .94)), (7.48, v_side(7.48, 1.035)), (7.15, v_side(7.15, 1.025)), (6.8, v_side(6.8, 1.02)), (6.62, 9), (1.80, 9)]; ch.mix(ch.poly([np.array([(6.62, 9), (6.62, v_side(6.62, .98)), (7.46, v_side(7.46, .98)), *cend[1:], (7.62, 9)])], .001), rgb('8b9091'), .9); tar(ch, ch.poly([np.array(e)], .0015))
    ch.mix(ch.lines([np.array([(q, float(A.c_front(q, bmap(q)[2], bmap(q)[2]['G'])) - .012) for q in list(np.arange(2.92, 6.04, .04)) + list(np.arange(6.08, 7.42, .03))])], .010), rgb('0e0f10'), .9); ch.mix(ch.lines([L(v_side, (4.0, .845), (5, .888), (6.05, .922))], .004), rgb('5b5e60'), .6)
    for t, q, w in (('LCDR J. "TOM" CATT', 4.62, .56), ('LT R. "FOX" BAKER', 6.42, .54)): words(ch, t, q, float(np.interp(q, [4, 5, 6, 7.15], [.905, .945, .975, .99])), w, s, YELLOW, a=.9)
    keep = ch.col.copy(); marks(ch, side, s); wear(ch, maj); ch.col += (keep - ch.col) * (m.astype(np.float32) / 255 * .62)[..., None]; soot(ch, side)


def gunplate(ch):
    """steel plate round the blast trough of the gun, vents of its fairing"""
    q = np.array([(a, v_side(a, b)) for a, b in ((2.24, -.17), (2.88, -.155), (2.88, -.455), (2.24, -.435))]); ch.mix(ch.poly([q], .002), rgb('4d4f50'), .92); q = np.array([(a, v_side(a, b)) for a, b in ((2.33, -.235), (2.90, -.225), (2.90, -.385), (2.33, -.375))]); ch.mix(ch.poly([q], .012), rgb('1c1b1b'), .8)
    for k in range(5): a = 3.06 + k * .075; ch.mix(ch.lines([L(v_side, (a, -.245), (a + .035, -.335))], .020), BLACK, .85)


def soot(ch, side):
    if side == 'L': z, y = ch.pos[..., 2], ch.pos[..., 1]; m = np.exp(-((y + .30) / .10) ** 2) * smooth(2.9, 3.0, z) * np.exp(-np.maximum(z - 3.0, 0) / .9) * np.clip(.45 + ch.noise(.05, 12, 36) * .5, 0, 1); ch.mix(m * .42, rgb('2d2a28'))


def marks(ch, side, s):
    P = lambda q: np.array([(a, v_side(a, b)) for a, b in q]); im, r = star(); decal(ch, im, 5.20, .035, 1.24, 1.24 / r, s, facing=.2); im, r = number('101', INK, .165, .40); h = .36; decal(ch, im, 2.68, .215, h * r, h, s)
    for q in (4.36, 6.28): ch.mix(ch.poly([P([(q - .095, .735 if q < 5 else .775), (q + .095, .74 if q < 5 else .78), (q, .575 if q < 5 else .615)])]), RED, .95); words(ch, 'DANGER', q, .700 if q < 5 else .740, .10, s, WHITE)
    im = picture(420, 130, arrow); decal(ch, im, 3.62, .345, .80, .25, s, rot=-33 * s if s > 0 else 33); q = rect(4.02, 4.15, -.005, .125); ch.mix(ch.poly([P(q[:4])]), YELLOW, .95); words(ch, 'RESCUE', 4.085, .085, .10, s); words(ch, 'PUSH', 4.085, .04, .07, s)
    for a, b, c, d in ((3.98, 4.50, -.285, -.215), (5.96, 6.0, 0, 0)): b > a + .1 and ch.mix(ch.poly([P(rect(a, b, c, d)[:4])]), YELLOW, .80)
    q = rect(5.76, 6.03, -.30, -.17); ch.mix(ch.poly([P(q[:4])]), YELLOW, .9); ch.mix(ch.lines([L(v_side, (6.90, .74), (6.90, .82))], .075), YELLOW, .92)
    for i, t in enumerate(('WARNING', 'AIRCRAFT CONTAINS', 'EJECTION SEATS')): words(ch, t, 5.895, -.202 - i * .033, .13 if i == 0 else .22, s)
    ch.mix(ch.poly([P(rect(3.04, 3.64, -.215, -.155)[:4])]), rgb('b9b692'), .9); ch.mix(ch.lines([P(rect(3.04, 3.64, -.215, -.155))], .006), rgb('6b6d66'), .8)              # formation light
    for t, a, b, w in (('NO STEP', 2.62, .555, .17), ('STATIC PORT', 2.5, -.12, .15), ('GROUND HERE', 4.42, .355, .17), ('EXTERNAL POWER', 5.62, .27, .22), ('HOIST', 5.0, .78, .09), ('OXYGEN', 4.27, .275, .11), ('CUT HERE FOR EMERGENCY RESCUE', 6.55, .565, .42), ('JACK', 6.4, -.445, .08), ('LADDER', 4.86, .150, .14)): words(ch, t, a, b, w, s, a=.75)


def arrow(d, k):
    q = lambda P: [(x * k, y * k) for x, y in P]; d.polygon(q([(4, 40), (270, 40), (270, 6), (414, 65), (270, 124), (270, 90), (4, 90)]), fill=T8(INK)); d.polygon(q([(9, 45), (276, 45), (276, 14), (402, 65), (276, 116), (276, 85), (9, 85)]), fill=T8(YELLOW)); d.text((140 * k, 65 * k), 'RESCUE', font=coat.font('sans', 36 * k), fill=T8(INK), anchor='mm')


VT = lambda z: (v_top(z, .0) if z >= S.ZCR else v_top(z, float(S._hf(z)) + .005), float(A.c_top(z, bmap(z)[2], bmap(z)[2]['E'])))


def top(ch, side):
    s = 1 if side == 'L' else -1; base(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; T = lambda *p: path(v_top, p); foot = lambda q: float(S._hf(q))
    maj = [T((6.10, 1.62), (10.38, 1.62)), T((9.02, 2.56), (9.31, 1.62), (9.31, foot(9.31))), T((10.62, 3.02), (10.36, .64), (10.36, .02)), T((11.24, 3.10), (11.24, .02)), ring(7.93, v_top(7.93, .03), v_top(7.93, 1.62)), T((6.96, 1.69), (7.4, 1.86), (9.06, 2.54), (9.15, 2.60)), T((12.22, 2.60), (12.22, .02)), T((12.80, .215), (12.80, .545), (13.90, 1.18)), T((9.02, .80), (9.70, .735), (10.36, .63)), T((13.30, .02), (13.30, 2.22))]
    maj += [T((6.10, foot(6.10) + .02), (6.6, foot(6.6) + .02), (7.6, foot(7.6) + .02), (8.6, foot(8.6) + .02), (9.6, foot(9.6) + .02), (10.36, foot(10.36) + .02))]; bleed = box(v_top, 9.89, 10.40 - .06, 1.02, 1.515); vent = box(v_top, 8.73, 9.27, .845, 1.02)
    P = [box(v_top, *q) for q in ((7.0, 7.86, .95, 1.55), (8.0, 8.62, 1.10, 1.55), (8.62, 9.24, 1.10, 1.55), (9.38, 9.82, .86, 1.55), (8.0, 9.2, 1.70, 1.95), (9.42, 10.26, 1.70, 2.45), (10.48, 11.16, .70, 1.30), (10.52, 11.16, 1.36, 1.92), (10.70, 11.16, 2.2, 2.9), (11.32, 12.14, .30, .90), (11.32, 12.14, 1.08, 1.98), (11.32, 12.0, 2.2, 2.75), (12.30, 13.2, 1.10, 2.0), (12.32, 12.74, .24, .90))]; P += [box(v_top, a, b, .10, .40) for a, b in ((7.98, 8.6), (8.7, 9.25), (9.36, 10.2), (10.44, 11.1))]
    mnr = P + [bleed, ring(6.48, v_top(6.48, .88), v_top(6.48, 1.62)), ring(6.87, v_top(6.87, .88), v_top(6.87, 1.62)), ring(8.52, v_top(8.52, .84), v_top(8.52, 1.62)), T((7.3, 1.62), (9.15, 2.22)), T((9.4, 2.62), (10.5, 3.05)), T((13.55, .02), (13.55, 2.15)), T((11.30, .47), (12.80, .44)), T((7.7, .12), (7.7, .36))]
    hole = [(q, v_top(q, w)) for q, w in ((7.1, 1.45), (8.3, 2.0), (9.6, 2.2), (10.8, .5), (11.5, 1.0), (12.6, 1.6), (13.1, .4), (7.5, 1.1), (8.9, 1.3), (10.9, 2.5), (13.7, 1.9), (9.2, .5))]
    detail(ch, maj, mnr, (), [box(v_top, 10.345, 10.40, 1.02, 1.515)], hole, P + [bleed]); grille(ch, np.array([(8.73, v_top(8.73, .845)), (8.73, v_top(8.73, 1.02)), (9.27, v_top(9.27, 1.02)), (9.27, v_top(9.27, .845))])[[0, 3, 2, 1]], 12)
    # walkway, seal round the wing root with its folds
    q = np.concatenate([T((6.14, .93), (7.2, .915), (8.33, .90)), T((8.33, 1.27), (7.2, 1.29), (6.14, 1.30))]); ch.mix(ch.poly([q], .0015), rgb('4a4d50'), .86); ch.mix(np.clip(ch.noise(.010, 1, 37) - .2, 0, 1) * (ch.poly([q]) / 255.) * .35, rgb('7d8081'))
    e = [(float(q), float(_t['ex'](q))) for q in np.linspace(10.98, 12.74, 14)] + [(13.0, 2.29), (13.4, 2.275), (13.88, 2.262)]; I = [(a, b - w) for (a, b), w in zip(e, np.interp([a for a, _ in e], [10.98, 11.4, 12.4, 13.88], [.02, .20, .30, .34]))]; q = np.array([(a, v_top(a, b - .006)) for a, b in e] + [(a, v_top(a, b)) for a, b in I[::-1]]); m = ch.poly([q], .003); ch.mix(m, rgb('7f8485'), .85); ch.mix(ch.lines([q[len(e):]], .010), BLACK, .55)
    for (a, b), (c, d) in zip(e[1:-1], I[1:-1]): ch.mix(ch.lines([np.array([(a, v_top(a, b - .01)), (c + .03, v_top(c + .03, d))])], .012), rgb('4c5052'), .6)
    ch.mix(ch.dots([(8.56, v_top(8.56, 2.03)), (8.60, v_top(8.60, 2.03))], .032), rgb('2a2c30'), .9); q = np.concatenate([T((6.16, 1.70), (6.62, 1.70)), T((6.62, 1.775), (6.16, 1.775))]); ch.mix(ch.poly([q]), rgb('bdb285'), .9)
    # turbine line, words, dirt that flows back from the wing's pivot
    im, r = text('NO STEP', INK, h=40); [decal(ch, im, a, -s * b, .20, .20 / r, 1, 0, a=.6) for a, b in ((7.6, 1.95), (9.75, 2.85), (12.5, 2.0), (12.95, 1.45))]; ch.mix(ch.lines([T((6.10, 1.72), (6.85, 1.72), (10.3, 3.02))], .010), rgb('55595b'), .5)
    for a in (.985, 2.07): z0 = 11.2 if a < 1.5 else 10.4; m = np.exp(-((x - a - .02) / .05) ** 2) * smooth(z0, z0 + .1, z); ch.mix(m * .16, BLACK)
    wear(ch, maj); streaks(ch, np.where((x > .55) & (x < 2.0), 11.26, 99), .7); streaks(ch, np.where(x > .8, 10.41, 99) * np.where((x > 1.02) & (x < 1.52), 1, 9), .6)


def back(ch, side):
    s = 1 if side == 'L' else -1; base(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; T = lambda *p: path(v_top, p); wid = lambda q: float(bmap(q)[0][:, 0].max()) - .05
    ax = lambda q: float(np.interp(q, [13.9, 14.6, 15.2, 16.0, 17.7], [2.2, 2.2, 2.15, 2.1, 2.0])); sb = T((16.82, .02), (16.82, .21), (16.98, .35), (16.98, .66), (16.84, .66), (16.84, .77), (17.70, .77)); maj = [T((q, .02), (q, ax(q))) for q in (14.50, 15.08, 15.60)] + [sb, T((13.93, .34), (16.80, .34)), T((13.93, .72), (16.80, .72)), T((14.1, 1.02), (17.1, 1.02)), T((17.10, .80), (17.10, 1.95)), T((16.2, 1.02), (16.2, 1.95))]
    P = [box(v_top, *q) for q in ((14.0, 14.42, .38, .68), (14.58, 15.0, .38, .68), (15.16, 15.52, .38, .68), (15.68, 16.12, .38, .68), (16.22, 16.72, .38, .66), (14.0, 14.42, .06, .30), (14.58, 15.0, .06, .30), (15.68, 16.7, .06, .30), (15.68, 16.12, 1.10, 1.30), (15.70, 16.10, 1.62, 1.92), (16.3, 17.0, 1.62, 1.90), (14.58, 15.0, 1.62, 2.05), (14.0, 14.42, 1.10, 1.32))]
    mnr = P + [T((17.35, .82), (17.35, 1.9)), T((17.2, .1), (17.2, .72))]; hole = [(q, v_top(q, w)) for q, w in ((14.7, .85), (15.8, .9), (16.6, .5), (17.3, .4), (15.3, 1.8), (14.2, 1.7))]; detail(ch, maj, mnr, (), (), hole, P)
    ch.mix(ch.lines([T((14.46, .80), (14.46, 2.22))], .035), RED, .85); words(ch, 'TURBINE', 14.53, -s * 1.10, .17, 1, RED, 0, a=.7); wear(ch, maj); streaks(ch, 15.10, .8); burnt(ch); root = np.abs(x - A.fin_x(.45)); ch.mix(np.exp(-((root - .09) / .03) ** 2) * smooth(14.8, 15.4, z) * .35, BLACK)
    ch.mix(smooth(.8, .6, np.abs(x - .75)) * smooth(16.6, 17.7, z) * np.clip(.3 + ch.noise(.06, 8, 38) * .5, 0, 1) * .35, rgb('3c3834'))


def burnt(ch, z0=16.98):
    """dark, scorched ring at the end of the nacelles, soot in front of it"""
    x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; r = np.hypot(x - _n['x'](np.clip(z, 9, 17.7)), y - _n['y'](np.clip(z, 9, 17.7))); m = smooth(z0 - .006, z0 + .006, z) * smooth(.78, .72, r); ch.mix(m * (1 - .12 * np.clip(ch.noise(.04, 6, 39), 0, 1)), rgb('2c2b2b'), .94); ch.mix(smooth(z0 - 1.6, z0, z) * smooth(.95, .75, r) * np.clip(.15 + ch.noise(.07, 9, 40) * .55, 0, 1) * .40, rgb('3b3733'))


def nac(ch, side):
    s = 1 if side == 'L' else -1; base(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; M = lambda *p: path(v_nac, p); e = lambda q: (0., float(A.c_under(q, bmap(q)[2], bmap(q)[2]['N'])))
    maj = [ring(q, *e(q)) for q in (9.40, 10.42, 12.42, 12.98, 13.90, 15.62, 17.0)] + [M((9.40, -.30), (12.42, -.40)), M((12.98, -.42), (17.0, -.50)), M((12.98, -.86), (17.0, -.80))]; P = [box(v_nac, *q) for q in ((9.6, 10.3, -.27, .0), (10.52, 11.4, -.33, -.12), (11.5, 12.32, -.34, -.2), (13.1, 13.8, -.80, -.48), (14.0, 14.75, -.82, -.48), (14.85, 15.52, -.80, -.48), (15.72, 16.3, -.78, -.54), (16.4, 16.9, -.76, -.54), (12.5, 12.9, -.8, -.45), (13.1, 13.5, -1.05, -.93), (15.7, 16.2, -.98, -.88))]
    mnr = P + [ring(11.45, *e(11.45)), ring(14.80, v_nac(14.80, -.50), e(14.80)[1]), ring(16.35, v_nac(16.35, -.50), e(16.35)[1])] + [ring(q, -.44, 1.60) for q in (8.72,)] + [np.array([(7.2, .10), (8.98, .10)]), np.array([(8.72, .60), (9.40, .62)])]
    hole = [(q, v_nac(q, w)) for q, w in ((9.8, -.5), (10.9, -.55), (12.7, -.3), (13.4, -.62), (14.4, -.9), (15.2, -.62), (16.6, -.62), (12.1, -.7))]; detail(ch, maj, mnr, (), [box(v_nac, 14.86, 14.98, -.95, -.90), box(v_nac, 13.62, 13.72, -.38, -.33), box(v_nac, 16.0, 16.10, -.44, -.39)], hole, P); g = lambda a, b, c, d: np.array([(a, v_nac(a, c)), (b, v_nac(b, c)), (b, v_nac(b, d)), (a, v_nac(a, d))]); grille(ch, g(12.56, 12.86, -.30, -.40), 5); grille(ch, g(15.74, 15.98, -.86, -.80)[[0, 3, 2, 1]], 6)
    for q in np.arange(13.15, 15.55, .30): ch.mix(ch.poly([np.array([(q, v_nac(q, -.845)), (q + .05, v_nac(q + .05, -.845)), (q + .05, v_nac(q + .05, -.875)), (q, v_nac(q, -.875))])]), rgb('5d6163'), .8)              # latches of the engine doors
    decal(ch, chevron(s), 6.98 - .45 + CW / 2, .495 + .12 - CH_ / 2, CW, CH_, s); im, r = text('NAVY', INK, h=150); decal(ch, im, 15.34, -.62, 1.42, .40, s, a=.93); words(ch, 'USS NIMITZ', 15.05, -.375, .62, s, a=.85); ch.mix((np.abs(z - 14.46) < .0175) * (z > 9), RED, .8)
    words(ch, 'NO PUSH', 13.45, -.52, .16, s, a=.6); words(ch, 'ENGINE ACCESS', 14.35, -.45, .24, s, a=.6); words(ch, 'HOT', 16.9, -.40, .07, s, a=.6); wear(ch, maj); burnt(ch)
    streaks(ch, 12.45, .7); streaks(ch, 15.65, .7); m = smooth(-.6, -.95, y) * np.clip(.1 + ch.noise(.09, 11, 42) * .6, 0, 1) * smooth(11, 13, z); ch.mix(m * .38, rgb('3f3a34')); u = chart_u(ch); lip = u - np.where(ch.cov > 0, u, 99).min(1, keepdims=True); ch.mix(smooth(.035, .004, lip) * (u < 8.95), rgb('c4c6c3'), .5)


def under(ch):
    base(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; e = lambda q: float(A.c_under(q, bmap(q)[2], bmap(q)[2]['E2'])); U = lambda *p: path(v_glove, p); F = lambda *p: path(v_flank, p)
    maj = [ring(q, e(q), -.004) for q in (8.0, 9.40, 10.42, 11.45, 13.30, 14.50, 15.60)] + [U((8.1, 2.05), (10.42, 2.32)), U((8.6, 2.36), (10.42, 2.95))]; P = [box(v_glove, *q) for q in ((8.1, 8.9, 1.90, 2.05), (9.5, 10.3, 2.42, 2.80), (9.5, 10.3, 2.14, 2.28), (10.5, 11.1, 2.36, 2.9))] + [box(v_flank, *q) for q in ((12.85, 13.2, .0, .35), (13.4, 13.86, -.05, .32), (14.0, 14.4, -.15, .18), (14.62, 15.4, -.25, .02))]
    detail(ch, maj, P + [F((12.80, .16), (13.88, .16)), F((14.0, .02), (15.5, -.10))], (), (), [(q, v_glove(q, w)) for q, w in ((8.4, 1.98), (9.2, 2.2), (10.0, 2.6), (10.9, 2.6))], P); ch.mix((np.abs(z - 14.46) < .0175), RED, .8)
    ch.mix(smooth(12.70, 12.80, z) * smooth(13.9, 13.8, z) * np.exp(-((y - .42) / .05) ** 2) * .0, BLACK); wear(ch, maj); streaks(ch, 13.32, .6); m = smooth(16.6, 17.6, z) * np.clip(.3 + ch.noise(.05, 7, 43) * .5, 0, 1); ch.mix(m * .5, rgb('37332f'))


def inner(ch):
    base(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; I = lambda *p: path(v_in, p); e = lambda q: (0., float(A.c_inner(q, bmap(q)[2], bmap(q)[2]['N'])))
    maj = [ring(q, *e(q)) for q in (9.40, 10.42, 11.45, 12.42, 13.90, 15.62, 17.0)] + [I((9.02, .16), (16.6, .16)), I((9.02, .60), (16.6, .58)), I((9.1, 1.18), (17.0, 1.24))]; P = [box(v_in, *q) for q in ((9.5, 10.3, .22, .54), (10.5, 11.36, .22, .54), (11.55, 12.3, .22, .54), (12.5, 13.8, .22, .52), (14.0, 14.8, .22, .52), (14.9, 15.5, .22, .52), (15.7, 16.5, .22, .52), (9.6, 10.3, 1.24, 1.38), (12.6, 13.7, 1.26, 1.40), (14.1, 15.4, 1.28, 1.42), (16.0, 16.5, .02, .12))]
    detail(ch, maj, P + [ring(14.80, *e(14.80)), ring(8.72, 1.0, 1.90)], (), [box(v_in, 12.05, 12.18, .30, .44), box(v_in, 15.05, 15.20, .28, .40), box(v_in, 10.0, 10.08, .66, .72)], [(q, v_in(q, w)) for q, w in ((9.8, .4), (11.0, .7), (13.2, .1), (14.4, .7), (15.8, .1), (16.3, .7), (10.8, 1.3), (13.0, 1.33), (15.0, 1.35))], P); wear(ch, maj, 1.2); burnt(ch)
    m = np.clip(.25 + ch.noise(.07, 10, 44) * .6, 0, 1) * smooth(9.5, 12.5, z); ch.mix(m * .36, rgb('453f38'))


def tail(ch):
    base(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; up = ch.nor[..., 1] > 0; w = lambda q: float(np.interp(q, [17.72, 17.93, 19.06], [.995, .99, .545])); T = lambda q, a: float(bmap(q)[2]['E']) * a / w(q)
    maj = [np.array([(17.73, T(17.73, .77)), (17.95, T(17.95, .77)), (18.17, T(18.17, .60)), (18.17, 0)]), np.array([(18.17, T(18.17, .60)), (18.60, T(18.60, .30)), (19.05, T(19.05, .28))]), np.array([(18.62, 0), (18.62, float(bmap(18.62)[2]['E']))])]; detail(ch, maj, [], (), (), [(18.4, .2), (18.8, .15)], []); ch.mix(smooth(18.93, 18.95, z) * .6, rgb('6d7071')); wear(ch, maj, 1.4)
    ch.mix(smooth(.45, .95, x / np.interp(z, [17.72, 17.93, 19.06], [.995, .99, .545])) * np.clip(.4 + ch.noise(.05, 8, 45) * .5, 0, 1) * .55, rgb('35312e'))


def wing(ch, up, side):
    s = 1 if side == 'L' else -1; base(ch); x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; le = lambda q: float(S.wing_le(q)); F = lambda *q: np.array([(b, a - le(b)) for a, b in q])                     # (z, x) -> chart
    def Q(*q): c = F(*q); return np.concatenate([c, c[:1]])
    maj = [F((10.69, 3.6), (11.13, 3.68), (12.92, 8.80), (12.66, 8.88)), F((11.46, 5.72), (11.80, 5.64)), F((12.88, 3.54), (13.66, 8.80)), F((12.52, 3.6), (13.78, 3.42)), F((13.66, 8.80), (14.10, 8.90)), F((13.27, 6.53), (13.96, 6.55)), F((13.02, 2.24), (13.09, 3.5)), F((12.66, 8.98), (14.12, 9.02))]
    sp = [Q((12.52, 3.62), (12.86, 5.70 - .02), (13.17, 5.62), (12.90, 3.56)), Q((12.87, 5.74), (13.13, 7.08), (13.38, 7.04), (13.19, 5.67)), Q((13.14, 7.13), (13.36, 8.40), (13.60, 8.36), (13.40, 7.08))] if up else []
    X = (3.1, 3.7, 4.4, 5.05, 5.7, 6.4, 7.1, 7.8, 8.4); back_ = lambda q: 12.52 + (q - 3.6) * .1767; fr = lambda q: 11.13 + (q - 3.68) * .3496; mnr = [F((fr(q) + .02, q), (back_(q) - .02, q - .03)) for q in X[1:]] + [F((le(q) + .04, q), (fr(q) - .02, q + .06)) for q in np.arange(3.9, 8.8, .62)] + [F((11.9, 3.68), (12.95, 8.6)), F((13.1, 4.4), (13.86, 4.4)), F((13.18, 5.4), (13.91, 5.42)), F((13.35, 7.6), (14.02, 7.6)), F((11.5, 2.5), (12.4, 3.5)), F((11.6, 2.9), (12.5, 2.3))]
    P = [Q((fr(a) + .05, a + .04), (fr(b) + .05, b - .04), (q0(b), b - .06), (q0(a), a + .02)) for a, b in zip(X[1:-1], X[2:]) for q0 in ((lambda q: fr(q) + .52 * (back_(q) - fr(q))),)]; hole = [tuple(F((a, b))[0]) for a, b in ((11.9, 4.1), (12.1, 5.3), (12.4, 6.7), (12.7, 7.9), (13.4, 4.9), (13.6, 6.9), (12.0, 3.2), (12.9, 9.2))]
    detail(ch, maj, mnr + sp, maj + mnr[:8], (), hole, P + sp); ch.mix(ch.lines([maj[2], maj[3], maj[4]], .013), BLACK, .62); ch.mix(ch.lines([maj[0]], .008), BLACK, .35)
    if up:
        ch.mix(ch.lines(sp, .008), BLACK, .55); [ch.mix(ch.poly([q]), rgb('a7abaa'), .35) for q in sp]; ch.mix(ch.lines([F((12.905, 3.6), (13.67, 8.6))], .030), rgb('6f7374'), .55)
        for q in (4.0, 4.9, 6.0, 6.8, 7.4, 8.1): a = 12.88 + (q - 3.54) * .1483; ch.mix(ch.poly([Q((a - .055, q - .03), (a - .055, q + .03), (a + .05, q + .04), (a + .05, q - .02))]), rgb('5b5f61'), .8)              # hinges
        im, r = number('101', INK, .165, .40); im = np.rot90(im, 1 if side == 'R' else -1); h = .62; decal(ch, im, 12.15, -s * 6.45, h, h * r, 1, 0) if side == 'R' else None
        if side == 'L': im, r = star(); im = np.rot90(im, 0); decal(ch, np.rot90(im, 1), 12.18, -s * 6.55, 1.42 / r, 1.42, 1, 0)
        for a, b in ((11.75, 4.2), (12.0, 5.2), (13.45, 5.0), (13.6, 7.1)): words(ch, 'NO STEP', a, -s * b, .20, 1, INK, 0, 0, .6)
    else:
        if side == 'R': im, r = star(); decal(ch, np.rot90(im, 1), 12.18, -s * 6.55, 1.42 / r, 1.42, 1, 0)
        else: im, r = number('101', INK, .165, .40); h = .62; decal(ch, np.rot90(im, -1), 12.15, -s * 6.45, h, h * r, 1, 0)
        for q in (4.6, 5.9, 7.3): a = F((back_(q) + .1, q), (back_(q) + 1.0, q)); ch.mix(ch.lines([a], .07), rgb('8b8f90'), .5); ch.mix(ch.lines([a + [.035, 0], a - [.035, 0]], .005), BLACK, .5)
    wear(ch, maj[:6]); c = ch.pos[..., 2] - S.wing_le(x); ch.mix(smooth(.075, .02, c) * np.clip(.62 + ch.noise(.014, 9, 41) * .3 + ch.noise(.10, 3, 40) * .2, 0, 1), rgb('b6b9b7'), .55); ch.mix(smooth(9.05, 9.07, x) * smooth(.60, .30, z - wingtip(x)), rgb('8a8d8d'), .3)
    streaks(ch, 12.9 + (x - 3.6) * .148, .5); ch.mix(smooth(2.95, 2.55, x) * .45, rgb('5e6263')); ch.mix((x > 9.50) * smooth(9.50, 9.51, x), rgb('b4a44a') if up else rgb('a9aca9'), .5)


def wingtip(x): return A.wing_front(np.clip(x, 3, 9.76))


def stab(ch, up, side):
    s = 1 if side == 'L' else -1; base(ch); x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; F = lambda *q: np.array(q, float); le, te = lambda q: float(A.stab_le(q)), lambda q: float(A.stab_te(q))
    maj = [F((15.05, 2.33), (15.75, 2.90), (18.05, 4.86), (18.62, 4.88)), F((18.25, 2.32), (18.40, 3.3), (18.70, 4.72)), F((17.80, 2.32), (18.62, 4.86)), F((18.10, 4.86), (18.85, 4.62))]; mnr = [F((le(q) + .16, q), (te(q) - .34, q)) for q in (2.75, 3.2, 3.65, 4.1, 4.5)] + [F((16.3, 2.32), (18.35, 4.4)), F((17.1, 2.32), (18.45, 4.1))]; P = [np.concatenate([q, q[:1]]) for q in (F((16.4, 2.8), (16.9, 3.2), (17.4, 3.2), (17.2, 2.8)), F((17.2, 3.25), (17.8, 3.62), (17.95, 3.62), (17.6, 3.25)))]
    detail(ch, maj, mnr, maj + mnr[:5], (), [(16.6, 2.6), (17.6, 3.0), (18.2, 3.9)], P); wear(ch, maj); ch.mix(smooth(.06, .015, z - A.stab_le(x)) * np.clip(.6 + ch.noise(.08, 1, 41) * .3, 0, 1), rgb('b6b9b7'), .5); ch.mix(smooth(2.75, 2.35, x) * smooth(16.6, 17.6, z) * np.clip(.4 + ch.noise(.06, 6, 46) * .5, 0, 1), rgb('3a3632'), .5); ch.mix(ch.poly([F((18.72, 4.40), (19.05, 4.62), (18.80, 4.86), (18.52, 5.05), (18.45, 4.95))], .001), rgb('8b8f8f'), .35)
    if up: words(ch, 'NO STEP', 17.2, -s * 3.9, .2, 1, INK, 0, 0, .6)


def fin(ch, outer, side):
    s = 1 if side == 'L' else -1; base(ch); y, z = ch.pos[..., 1], ch.pos[..., 2]; F = lambda *q: np.array(q, float); hz = A.fin_hinge(y)
    ch.mix(smooth(.40, .404, y) * smooth(2.500, 2.496, y), rgb('1e1f21'), .97)                      # black fin, light cap
    R = [F((16.02, .40), (16.44, .40), (18.98, 1.96), (18.98, 2.34)), F((16.80, .40), (17.18, .40), (18.98, 1.42), (18.98, 1.70)), F((17.52, .40), (17.86, .40), (18.98, .94), (18.98, 1.18))]; m = np.zeros(ch.cov.shape, np.uint8); [ch.poly([np.array([q[0], q[1], q[2], q[3]])], 0, m) for q in R]; ch.mix((m > 0) * (m / 255.).astype(np.float32) * smooth(.40, .404, y) * smooth(2.50, 2.496, y), RED, .95)
    ch.mix(smooth(2.496, 2.500, y), GOLD, .9)
    im = skull(); w = .80; decal(ch, im, 17.47, 1.83, w, w * 1.26, s)
    if outer:
        im, r = text('AJ', WHITE, h=120); decal(ch, im, 16.62, 1.06, .42, .42 / r, s, a=.95); im, r = number('101', INK, .17, .42); h = .085; decal(ch, im, 18.42, 2.548, h * r, h, s); words(ch, 'NAVY', 18.52, .56, .26, s, WHITE, a=.85); words(ch, 'F-14A', 18.50, .465, .16, s, WHITE, a=.8)
    maj = [F((15.62, .66), (17.92, 2.64), (18.05, 2.70)), F((14.95, .40), (18.28, .40)), F((A.fin_hinge(.31), .31), (A.fin_hinge(2.44), 2.44)), F((17.60, 2.50), (18.90, 2.50)), F((A.fin_hinge(2.44), 2.448), (18.92, 2.448))]; mnr = [F((15.9, .42), (17.95, 2.5)), F((16.5, .42), (18.15, 2.5)), F((17.25, .72), (18.36, .72)), F((17.62, 1.30), (18.54, 1.30)), F((18.02, 1.90), (18.70, 1.90)), F((17.98, 2.5), (18.0, 2.70))]
    lum = np.float32(.13) * smooth(.40, .404, y) * smooth(2.5, 2.496, y); ch.mix(ch.lines(maj + mnr, .005) / 255. * lum * 2.4, WHITE); detail(ch, maj, mnr, maj[:1] + maj[2:3] + mnr[:2], (), [(16.4, .75), (17.3, 1.4), (18.0, 2.2)], []); ch.mix(ch.lines([maj[2], maj[4]], .012), BLACK, .7)
    ch.mix(ch.lines([F((17.98, 2.575), (18.42, 2.575))], .055), rgb('aeb09a'), .9) if not outer else None; wear(ch, (), .9); ch.mix(smooth(.030, .0, z - A.fin_le(y)) * (y < 2.8) * np.clip(.4 + ch.noise(.05, 2, 47) * .5, 0, 1) * .45, rgb('85898a')); f = np.clip(ch.noise(.30, 1.6, 48) * .5 + .5, 0, 1) * .10 * (ch.col.mean(-1) < .25); ch.mix(f, rgb('8a8c8c'))


def pod(ch): ch.col[:] = GOLD; z = ch.pos[..., 2]; ch.mix(ch.lines([ring(q, -.1, .7) for q in (18.02, 18.95)], .005), BLACK, .6); ch.mix(smooth(18.96, 18.99, z), rgb('3a3b3c'), .85); ch.mix(smooth(17.93, 17.90, z), rgb('55595a'), .5); weather(ch)


def ventral(ch):
    base(ch); y, z = ch.pos[..., 1], ch.pos[..., 2]; F = lambda *q: np.array(q, float); detail(ch, [F((14.20, -1.6), (14.20, -1.0)), F((13.95, -1.50), (17.2, -1.0))], [F((15.0, -1.45), (15.0, -1.05)), F((15.9, -1.3), (15.9, -1.0)), F((16.6, -1.15), (16.6, -.95))], (), (), [(14.6, -1.3), (15.5, -1.2)], []); wear(ch, (), 1.2); ch.mix(smooth(-1.12, -1.02, y) * .35, rgb('3a3632'))


def nozzle(ch):
    """burnt metal: petals with bluish and brown bands"""
    z, u = ch.pos[..., 2], (ch.pos[..., 2] - 17.78) / .66; a = ch.noise(.018, 14, 51); b = ch.noise(.10, 1.2, 52); base_ = blend(np.broadcast_to(rgb('5a5651'), ch.col.shape).copy(), rgb('857a6c'), smooth(.0, .45, u + b * .10)); base_ = blend(base_, rgb('5e6272'), smooth(.45, .62, u + b * .1) * (1 - smooth(.72, .88, u + b * .1)) * .55); ch.col[:] = blend(base_, rgb('9b9184'), smooth(.80, 1., u) * .5); ch.mul((1 + .13 * a + .05 * b).astype(np.float32))
    n = 18; w = 2 * np.pi * .6 / n; lo, hi = ch.lo[0], ch.hi[0]; g = np.arange(n + 1) * w; D = []
    for p in g: ch.mix(ch.poly([np.array(rect(.10, hi, p - .07 * w, p + .07 * w)[:4])]), BLACK, .72); D += [np.array([(.12, p + q * w), (hi - .02, p + q * w)]) for q in (.10, .90)] + [np.array([(.14, p + .5 * w), (hi - .12, p + .5 * w)])]
    ch.mix(ch.lines(D, .004), BLACK, .45); ch.mix(ch.lines([ring(q, -.1, 3.9) for q in (.10, .30, .52)], .005), BLACK, .55); ch.mix(smooth(.10, .085, chart_u(ch)), rgb('2c2b2b'), .92); ch.mix(smooth(hi - .03, hi - .01, chart_u(ch)), rgb('a29a8e'), .55); ch.mix(np.clip(ch.noise(.05, 10, 53) - .2, 0, 1) * .4, rgb('2a2725'))


def chart_u(ch): return ((np.arange(ch.cov.shape[1]) + .5 - 3.5 * coat.SS) / ch.s + ch.lo[0])[None].repeat(ch.cov.shape[0], 0)
def chart_v(ch): return ((np.arange(ch.cov.shape[0]) + .5 - 3.5 * coat.SS) / ch.s + ch.lo[1])[:, None].repeat(ch.cov.shape[1], 1)


def nozin(ch):
    u = chart_u(ch); a = ch.noise(.02, 20, 61); c = blend(np.broadcast_to(rgb('9a8f80'), ch.col.shape).copy(), rgb('4a433c'), smooth(.10, .55, u)); c = blend(c, rgb('2a2623'), smooth(.55, 1.1, u)); ch.col[:] = blend(c, rgb('0f0e0e'), smooth(1.1, 2.0, u)); ch.mul((1 + .16 * a).astype(np.float32)); n = 18; per = np.arange(n + 1) * 2 * np.pi * .6 / n
    ch.mix(ch.lines([np.array([(-.1, p), (.64, p)]) for p in per] + [np.array([(-.1, p + .022), (.64, p + .022)]) for p in per], .006), BLACK, .6); ch.mix(ch.lines([ring(q, -.1, 3.9) for q in (.16, .36, .64, .95, 1.4)], .008), BLACK, .45); ch.mix(np.clip(np.sin(chart_v(ch) * 60), 0, 1) * smooth(.66, .72, u) * .16, BLACK)


def ductin(ch):
    z = ch.pos[..., 2]; c = blend(np.broadcast_to(rgb('b9bcba'), ch.col.shape).copy(), rgb('d3d5d2'), smooth(8.6, 8.9, z)); c = blend(c, rgb('8d908f'), smooth(9.2, 10.4, z)); ch.col[:] = blend(c, rgb('2a2b2d'), smooth(10.2, 11.9, z)); ch.mix(ch.lines([ring(q, -1, 5) for q in (6.35, 7.5, 8.55, 8.95, 10.2)], .008), BLACK, .55); weather(ch, 1.8, 2); ch.mix(ch.dots([(q, v) for q in np.arange(6.6, 8.5, .12) for v in np.arange(3.9, 4.6, .1)], .008), BLACK, .35)


def fan(ch):
    p = ch.pos; x, y = np.abs(p[..., 0]) - 1.39, p[..., 1] + .34; r, t = np.hypot(x, y), np.arctan2(y, x); b = .5 + .5 * np.cos(t * 28 + r * 12); ch.col[:] = blend(np.broadcast_to(rgb('1a1b1d'), ch.col.shape).copy(), rgb('777a7c'), (b ** 2 * smooth(.10, .13, r)).astype(np.float32)); ch.mix(smooth(.11, .10, r), rgb('4a4c4e'), .9); ch.mix(smooth(.43, .47, r), BLACK, .8)


def holder(ch):
    p = ch.pos; r = np.hypot(np.abs(p[..., 0]) - 1.488, p[..., 1] + .36); ch.col[:] = rgb('141211'); ch.mix((np.abs(np.sin(r * 44)) > .86) * smooth(.04, .08, r), rgb('4a3c30'), .8)


def panel(ch, rear):
    """instrument panels: screens, dials, knobs"""
    ch.col[:] = rgb('3a3d40') if not rear else rgb('2b2d30'); R = lambda x0, x1, y0, y1: np.array(rect(x0, x1, y0, y1)); G = rgb('49c06a'); g = np.random.default_rng(5 + rear)
    def dial(x, y, r): ch.mix(ch.dots([(x, y)], r), rgb('080809')); ch.mix(ch.lines([np.array([(x + r * .86 * np.cos(t), y + r * .86 * np.sin(t)) for t in np.linspace(-.6, 3.8, 20)])], .0025), WHITE, .7); ch.mix(ch.lines([np.array([(x, y), (x + r * .6, y + r * .45)])], .003), WHITE, .9)
    if rear:
        ch.mix(ch.dots([(0, .33)], .125), rgb('101113')); ch.mix(ch.dots([(0, .33)], .108), rgb('0b2014')); ch.mix(ch.lines([np.array([(.09 * np.cos(t), .33 + .09 * np.sin(t)) for t in np.linspace(0, 6.3, 40)]), np.array([(0, .33), (.05, .40)]), np.array([(-.07, .30), (-.03, .33)])], .003), G, .8); ch.mix(ch.poly([R(-.08, .08, .47, .53)]), rgb('0b2014'))
        for x, y, r in ((-.22, .40, .045), (.22, .40, .045), (-.30, .28, .035), (.30, .28, .035), (-.20, .27, .035), (.20, .27, .035), (-.32, .40, .03), (.32, .40, .03)): dial(x, y, r)
    else:
        for y0, y1 in ((.30, .47), (.07, .25)): ch.mix(ch.poly([R(-.095, .095, y0, y1)]), rgb('101113')); ch.mix(ch.poly([R(-.078, .078, y0 + .015, y1 - .015)]), rgb('0b2014')); m = (y0 + y1) / 2; ch.mix(ch.lines([np.array([(-.06, m), (.06, m)]), np.array([(-.03, m + .03), (.03, m + .03)]), np.array([(-.03, m - .03), (.03, m - .03)])], .003), G, .9)
        for x, y, r in ((-.16, .41, .042), (-.25, .41, .040), (-.16, .31, .040), (-.25, .31, .036), (.16, .41, .042), (.25, .41, .040), (.16, .31, .040), (.25, .31, .036), (-.16, .21, .036), (.16, .21, .036), (.24, .21, .03), (-.24, .21, .03)): dial(x, y, r)
    ch.mix(ch.dots(np.stack([g.uniform(-.33, .33, 70), g.uniform(.02, .14, 70)], 1), .005), rgb('9a9c9e'), .7); ch.mix(ch.dots([(-.31, .50), (-.29, .50)], .007), RED); ch.mix(ch.dots([(.31, .50), (.29, .50)], .007), YELLOW)


def chin(ch):
    ch.col[:] = LOW; u, v = chart_u(ch), chart_v(ch); detail(ch, [ring(1.18, -.5, .5), ring(.40, -.5, .5)], [ring(.75, -.5, .5), np.array([(.40, .12), (1.7, .12)]), np.array([(.40, -.12), (1.7, -.12)])], (), (), [(.6, .2), (.9, -.2)], []); wear(ch, ()); ch.mix(smooth(.165, .155, u), rgb('17181b'), .97); ch.mix(smooth(.075, .07, u), rgb('20324a'), .9); ch.mix(np.exp(-((u - .175) / .008) ** 2), rgb('8b8d8e'), .8)


COLOURS = dict(black='141517', cockpit='565b5e', console='26282b', seat='2b2c2d', cushion='4b4d38', suit='5d6149', glove='4d5040', helmet='d2d3d0', visor='15130f', mask='34373a', metal='6f6c68', light_l='b01818', light_r='14a048', light_w='e6e4d4', dark='34383d', rail='8d9192', white='cfcfc9', probe='8f8c86', yellow='c29a22', harness='6a6b52', boot='1b1a19', skin='969b9c', frame='8b9091', belly='a3a7a6', lens='1a2430', hook='c9c9c4', red='a01c1c')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n == 'front': front(ch, side)
    elif n == 'top': top(ch, side)
    elif n == 'back': back(ch, side)
    elif n == 'nac': nac(ch, side)
    elif n in ('under', 'inner', 'tail', 'nozin', 'ductin', 'fan', 'holder', 'chin'): globals()[n](ch)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('stabU', 'stabL'): stab(ch, n[-1] == 'U', side)
    elif n in ('finO', 'finI'): fin(ch, n[-1] == 'O', side)
    elif n in ('venO', 'venI'): ventral(ch)
    elif n == 'pod': pod(ch)
    elif n == 'noz': nozzle(ch)
    elif n in ('panelF', 'panelR'): panel(ch, n[-1] == 'R')
    elif n == 'sw': swatches(ch)
    elif n == 'pylon': simple(ch, LOW, 1.2, (8.9, 9.6, 10.3))
    elif n == 'ceil': simple(ch, rgb('b1b4b2'), 1.2, (6.4, 7.0, 7.9))
    elif n == 'wedge': simple(ch, rgb('8f9291'), 1.4)
    elif n == 'step': ch.col[:] = rgb('6b6f70')
    elif n in ('dark', 'skin'): ch.col[:] = rgb('2a2c2e') if n == 'dark' else SIDE; ch.cov[:] = 1
    else: ch.col[:] = SIDE


coat.setup(atlas={'body': ('front', 'top', 'back'), 'rear': ('nac', 'inner', 'under', 'finO', 'finI', 'stabU', 'tail', 'noz'), 'wing': None}, dens={'ductin': .34, 'fan': .7, 'nozin': .45, 'holder': .4, 'panelF': 2., 'panelR': 2., 'sw': 1.6, 'ceil': .5, 'wedge': .5, 'step': .5},
           paint=paint, outline=S.outline, colours=COLOURS, store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'f14_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
