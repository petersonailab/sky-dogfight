"""F-15EX: the paint work (tools: kit/coat.py). Two greys in soft waves after a photograph of the test squadron's aircraft, panel lines after the
three-view drawing, chequered band and letters on the fins, bare burnt metal round the engines. Badges are drawn for this game."""
import os, hashlib
import numpy as np, cv2
import shape as S, airframe as A
from shape import smooth, lerp, _t, ZI, ZD, ZW, ZN
from kit import geom, coat
from kit.coat import BLACK, WHITE, T8, View, blend, bmap, decal, detail, gap, grille, number, path, picture, rect, rgb, ring, simple, streaks, swatches, text, weather

LIGHT, DARK, NOSE, TANK, INK = rgb('80868a'), rgb('5a6671'), rgb('69717a'), rgb('868b8d'), rgb('1a1b1d')
SEAM, STRIP, STEEL, SOOT = rgb('3b4045'), rgb('b3a35a'), rgb('6d675f'), rgb('1e1c1b')
# Measured on photographs: the painted sides show next to nothing (joints 4-7 % darker than the paint beside them), the underside of the wings 3-10 %, the engine bays up to 15 %.
# They are set fainter than that on purpose (see kit/coat.py). JOINTS: see coat.detail, GAPS: see coat.gap, METAL: the same as JOINTS for the charts with the bare metal and the doors underneath, BOLTS: rows of screws, PRINT: stencils
JOINTS, GAPS, METAL, BOLTS, PRINT = .12, .30, .28, .25, .7

# ---------------------------------------------------------------- places on the charts of the body
CH = None                     # the chart that is being painted


def feat(z):
    r = round(float(z) / .02) * .02
    for e in (S.ZWS, ZI, S.ZCR, ZD, ZW, S.ZT): r = min(r, e - .004) if z <= e else max(r, e + .004)
    return bmap(np.clip(r, .004, ZN - .002))[2]


def find(z, ax, q, a, b):
    """Chart.find between two columns of pixels"""
    c = (z - CH.lo[0]) * CH.s; i = np.floor(c - .5) + .5; u, v = [CH.find(CH.lo[0] + k / CH.s, ax, q, a, b) for k in (i, i + 1)]; return u + (v - u) * (c - i) if abs(u - v) < .1 else (u if c - i < .5 else v)


def v_side(z, y):
    """nose, cockpit and fuselage side at the height y"""
    f = feat(z)
    if z > ZI: return find(z, 1, y, 0., A.c_side(z, f, f['B'])) if y < _side(z) else find(z, 1, y, A.c_front(z, f, f['H']), A.c_front(z, f, f['G']))
    return find(z, 1, y, 0., A.c_front(z, f, f['G'])) if y >= _side(z) else find(z, 1, y, 0., A.c_front(z, f, f['B']))
def _side(z): P, s, f = bmap(round(float(np.clip(z, .004, ZD - .004)) / .02) * .02); return float(np.interp(f['E'], s, P[:, 1])) if z <= ZI else .93
def v_nose(z, x): f = feat(z); return find(z, 0, x, A.c_front(z, f, f['G']), 0.)                                          # from above
def v_low(z, x): f = feat(z); return find(z, 0, x, A.c_front(z, f, f['B']) if z <= ZI else A.c_side(z, f, f['B']), 0.)     # from below
def v_top(z, x): f = feat(z); return find(z, 0, x, A.c_top(z, f, 0. if z >= S.ZCR else f['H']), A.c_top(z, f, f['E']))
def v_glove(z, x): f = feat(z); return find(z, 0, x, A.c_under(z, f, f['E2']), 0.)
def v_nac(z, y): f = feat(z); return find(z, 1, y, 0., A.c_under(z, f, f['N'])) if z >= ZD else find(z, 1, y, CH.lo[1], CH.hi[1])
def v_bel(z, x): f = feat(z); return find(z, 0, x, 0., A.c_inner(z, f, f['N']) if z >= ZD else 1.6)
def v_cft(z, y): return find(z, 1, y, -.75, .62)
def v_cfb(z, x): return find(z, 0, x, CH.hi[1], .55)
def over(fn, d): return lambda z, x: fn(z, x) + (d if x == 0 else 0)          # what reaches the centre line goes on beyond it, so that no seam shows
v_top0, v_bel0, v_low0 = over(v_top, -.05), over(v_bel, -.05), over(v_low, -.05)


def L(fn, *p): return path(fn, p)
def closed(P): P = np.asarray(P, float); return np.concatenate([P, P[:1]])
def F(*q): return np.array(q, float)
def u_of(ch): return ((np.arange(ch.cov.shape[1]) + .5 - 3.5 * coat.SS) / ch.s + ch.lo[0])[None].repeat(ch.cov.shape[0], 0)
def v_of(ch): return ((np.arange(ch.cov.shape[0]) + .5 - 3.5 * coat.SS) / ch.s + ch.lo[1])[:, None].repeat(ch.cov.shape[1], 1)


# ---------------------------------------------------------------- the camouflage: dark areas on the light grey; plan (z, x) from above, sides and fins (z, y)
CREST = [(2.515, .114), (2.65, .283), (2.80, .473), (2.97, .624), (3.18, .698), (3.40, .713), (3.59, .685), (3.70, .613), (3.82, .54), (3.97, .45), (4.155, .423), (4.39, .45), (4.58, .53), (4.77, .663), (4.93, .785), (5.09, .883), (5.24, .933), (5.40, .963), (5.56, 1.01), (5.67, 1.05), (5.95, 1.08), (6.23, 1.17), (6.36, 1.27), (6.45, 1.33), (6.53, 1.28), (6.65, 1.19), (6.80, 1.13), (7.17, 1.12), (7.42, 1.16), (7.52, 1.22), (7.62, 1.32), (7.75, 1.40), (7.88, 1.46)]
CREST_R = [(2.50, .02), (2.62, .20), (2.74, .43), (2.90, .60), (3.05, .66), (3.22, .62), (3.38, .50), (3.55, .40), (3.76, .37), (3.95, .44), (4.12, .58), (4.30, .74), (4.50, .85), (4.72, .89), (4.95, .85), (5.12, .74), (5.30, .66), (5.50, .69), (5.68, .82), (5.86, .98), (6.05, 1.11), (6.25, 1.19), (6.50, 1.20), (6.75, 1.14), (7.0, 1.10), (7.25, 1.11), (7.42, 1.16), (7.52, 1.22), (7.62, 1.32), (7.75, 1.40), (7.88, 1.46)]
SIDE = {k: [F((2.2, 2.3), (2.2, -.6), (2.40, -.6), (2.46, -.10), *c, (8.0, 2.3))] for k, c in (('L', CREST), ('R', CREST_R))}
COWL = {'L': [F((5.95, .60), (6.10, .55), (6.28, .53), (6.45, .59), (6.60, .67), (6.78, .60), (6.95, .55), (7.14, .68), (7.30, .82), (7.36, 1.3), (5.4, 1.3), (5.62, .74))], 'R': [F((5.6, .66), (5.85, .52), (6.10, .46), (6.38, .52), (6.58, .66), (6.80, .73), (7.02, .66), (7.25, .60), (7.45, .70), (7.55, 1.3), (5.2, 1.3), (5.4, .80))]}
PLAN = [
    [(7.2, -.64), (7.46, -.56), (7.62, -.42), (7.75, -.28), (7.86, -.12), (7.90, 0), (7.86, .12), (7.75, .28), (7.62, .42), (7.46, .56), (7.2, .64), (6.6, .5), (6.6, -.5)],
    [(5.3, -.60), (5.3, -1.65), (6.1, -1.65), (6.9, -1.62), (7.45, -1.72), (7.85, -1.95), (8.25, -2.05), (8.5, -1.80), (8.42, -1.45), (8.12, -1.18), (7.86, -.98), (7.5, -.82), (6.9, -.66), (6.1, -.60)],
    [(5.3, .60), (5.3, 1.65), (6.0, 1.66), (6.55, 1.60), (7.0, 1.42), (7.5, 1.36), (7.95, 1.46), (8.35, 1.44), (8.62, 1.20), (8.55, .92), (8.15, .76), (7.6, .70), (6.9, .64), (6.1, .6)],
    [(9.75, .05), (9.95, -.30), (10.35, -.52), (10.75, -.95), (10.95, -1.45), (11.0, -2.0), (11.35, -2.6), (11.95, -3.05), (12.5, -3.55), (12.9, -4.2), (13.35, -4.72), (13.95, -4.88), (14.35, -4.55), (14.42, -4.0), (14.12, -3.45), (13.72, -3.05), (13.52, -2.55), (13.62, -2.05), (13.95, -1.62), (14.35, -1.35), (14.75, -.95), (14.95, -.50), (14.85, -.05), (14.45, .28), (13.85, .42), (13.35, .72), (13.0, 1.15), (12.55, 1.42), (12.0, 1.38), (11.5, 1.12), (11.1, .72), (10.55, .55), (10.05, .42)],
    [(9.55, 1.55), (10.0, 1.42), (10.45, 1.62), (10.75, 2.05), (11.25, 2.42), (11.95, 2.52), (12.65, 2.42), (13.25, 2.62), (13.62, 3.05), (13.60, 3.55), (13.22, 3.92), (12.62, 3.98), (12.1, 3.78), (11.55, 3.72), (11.0, 3.5), (10.55, 3.05), (10.1, 2.6), (9.6, 2.2)],
    [(13.05, 5.55), (13.3, 5.05), (13.72, 4.62), (14.15, 4.42), (14.62, 4.55), (15.2, 4.9), (15.25, 5.6), (14.6, 5.72), (14.15, 6.05), (13.85, 6.8), (13.4, 6.8), (13.1, 6.3)],
    [(12.95, -5.50), (13.4, -5.62), (13.75, -5.95), (13.95, -6.7), (13.3, -6.9), (12.7, -6.2)], [(14.55, -2.35), (14.85, -2.75), (15.3, -3.3), (15.5, -2.6), (15.4, -1.9), (15.0, -1.75), (14.7, -1.95)],
    [(14.35, 1.75), (14.7, 1.38), (15.1, 1.18), (15.5, .85), (15.95, .72), (16.3, 1.0), (16.4, 1.45), (16.2, 1.95), (15.8, 2.2), (15.2, 2.25), (14.7, 2.2)], [(15.45, -1.15), (15.8, -.85), (16.2, -.95), (16.5, -1.4), (16.4, -1.95), (16.0, -2.15), (15.6, -1.9), (15.4, -1.5)],
    [(16.9, -2.55), (17.2, -2.25), (17.7, -2.15), (18.3, -2.35), (18.75, -2.75), (19.0, -3.3), (18.95, -3.85), (18.6, -4.0), (18.3, -3.65), (17.95, -3.25), (17.5, -3.05), (17.1, -2.9)], [(16.95, 2.95), (17.35, 2.7), (17.85, 2.62), (18.2, 2.3), (18.6, 1.9), (19.2, 1.8), (19.5, 2.3), (19.3, 2.8), (18.9, 3.1), (18.6, 3.5), (18.3, 3.9), (17.8, 3.7), (17.3, 3.3)]]
FIN_O = [[(17.00, 3.40), (16.90, 3.10), (16.72, 2.85), (16.45, 2.62), (16.30, 2.40), (16.27, 2.15), (16.12, 1.90), (15.98, 1.68), (15.70, 1.50), (15.56, 1.30), (15.52, 1.08), (15.60, .90), (15.80, .82), (16.05, .92), (16.18, .90), (16.33, .78), (16.52, .74), (16.70, .86), (16.76, 1.06), (16.70, 1.30), (16.78, 1.55), (16.90, 1.82), (16.98, 2.08), (17.12, 2.32), (17.32, 2.58), (17.47, 2.86), (17.58, 3.15), (17.62, 3.40)]]
FIN_I = [[(14.9, .55), (15.30, .60), (15.62, .60), (15.86, .98), (16.08, 1.32), (16.26, 1.78), (16.42, 2.10), (16.62, 2.38), (16.82, 2.68), (16.95, 3.0), (17.00, 3.30), (16.95, 3.9), (16.5, 3.9)], [(17.35, 3.15), (17.30, 2.85), (17.08, 2.62), (16.95, 2.35), (16.92, 2.05), (16.85, 1.75), (16.68, 1.48), (16.52, 1.20), (16.55, .95), (16.72, .72), (17.2, .5), (18.3, .5), (18.4, 1.6), (18.2, 2.4), (17.95, 2.9), (17.75, 3.2), (17.55, 3.3)], [(17.0, 3.62), (17.4, 3.50), (17.9, 3.55), (18.4, 3.6), (18.4, 4.0), (16.8, 4.0)]]
_views = {}


def patches(ch, L_, axis=0, blur=.022, smoothed=True):
    """the darker areas; the same drawing for all charts of a view"""
    k = id(L_)
    if k not in _views: v = View(axis, (0, -7.5) if axis == 0 else (0, -1), (20, 15) if axis == 0 else (20, 5.2)); _views[k] = v, v.mask(L_, blur, smoothed)
    v, m = _views[k]; return v.put(ch, m)


def base(ch, m): ch.col[:] = LIGHT; ch.mix(m * np.clip(.96 + .04 * ch.noise(.5, 1.5, 71), 0, 1), DARK)


def wear(ch, joints=(), amount=1.):
    """uneven sheen, touched-up places, dirt along the joints and oily stains"""
    g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); area = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(area * 1.2)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.05, .28), g.uniform(.03, .12); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.02, .02, (4, 2)); f += ch.poly([q], .008).astype(np.float32) / 255 * float(g.choice([-.045, -.03, .03, .045]))
    ch.mul(f + .022 * ch.noise(.22, 1.5, 72) + .012 * ch.noise(.07, 2., 73))
    if len(joints): m = cv2.GaussianBlur(ch.lines(joints, .030), (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.2, 2, 31), 0, 1); ch.mix(m * .09 * amount, rgb('4a4844'))
    d = np.clip(ch.noise(.055, 8, 32) * .75 + ch.noise(.016, 3, 34) * .45 - .55, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .25, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .17 * amount, rgb('443f39')); weather(ch, amount, .55 * amount)


def label(ch, t, z, y, w, s, col=INK, axis=1, rot=0, a=.75, h=40): im, r = text(t, col, h=h); decal(ch, im, z, y, w, w / r, s, axis, rot, a * PRINT)
def panel_(ch, q, k=.05, w=.004): q = closed(q); ch.mix(ch.poly([q]), BLACK if k > 0 else WHITE, abs(k)); gap(ch, [q], w, .30)
def bolts(ch, q, step=.05, r=.0032, a=.45): ch.mix(ch.dots(coat.rivet_rows([closed(q)], step, .012), r), BLACK, a * BOLTS)


# ---------------------------------------------------------------- pictures
def star(n=460):
    """low-visibility insignia: only the outlines of the star, its disc and the bars"""
    c = T8(SEAM)
    def dr(d, k):
        R = n * k / 4.5; cx, cy = n * k / 2, R * 1.14; w = int(R / 11); X = lambda q: cx + q * R
        for s in (1, -1):
            a, b = sorted((X(s * .97), X(s * 2.1))); d.rectangle([a, cy - R * .31, b, cy + R * .22], outline=c, width=w); d.line([(a, cy - R * .045), (b, cy - R * .045)], fill=c, width=w)
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(0, 0, 0, 0), outline=c, width=w); q = [(cx + R * r * np.sin(t), cy - R * r * np.cos(t)) for r, t in ((.95 if i % 2 == 0 else .365, np.pi * i / 5) for i in range(10))]; d.line(q + q[:2], fill=c, width=w, joint='curve')
    h = int(n / 4.5 * 2.28); return picture(n, h, dr, 3), n / h


def shield(n=300):
    """badge on the fins: a shield, blue above, with a golden bird over a red chevron, white scroll below"""
    def dr(d, k):
        q = n * k / 100; P = lambda *p: [(x * q, y * q) for x, y in p]; o = P((16, 8), (34, 12), (50, 4), (66, 12), (84, 8), (88, 40), (80, 66), (50, 88), (20, 66), (12, 40)); d.polygon(o, fill=T8(rgb('e9e7dc'))); i = P((20, 13), (35, 17), (50, 9), (65, 17), (80, 13), (83, 40), (76, 63), (50, 82), (24, 63), (17, 40)); d.polygon(i, fill=T8(rgb('4f93c4')))
        d.polygon(P((17.5, 46), (50, 60), (82.5, 46), (76, 63), (50, 82), (24, 63)), fill=T8(rgb('a32a26'))); d.polygon(P((50, 22), (55, 34), (72, 20), (68, 44), (57, 56), (50, 72), (43, 56), (32, 44), (28, 20), (45, 34)), fill=T8(rgb('e3bd3a'))); d.polygon(P((50, 30), (53, 40), (50, 62), (47, 40)), fill=T8(rgb('7a5a1c')))
        d.polygon(P((10, 76), (30, 88), (50, 93), (70, 88), (90, 76), (92, 84), (70, 97), (50, 100), (30, 97), (8, 84)), fill=T8(rgb('e9e7dc'))); d.line(P((16, 84), (32, 92), (50, 95.5), (68, 92), (84, 84)), fill=T8(rgb('5b5a55')), width=int(1.6 * q))
    return picture(n, n, dr, 3)


def roundel(n=340):
    """badge on the fuel tanks: red and white squares inside a golden ring"""
    def dr(d, k):
        q = n * k / 100; E = lambda r, **o: d.ellipse([(50 - r) * q, (50 - r) * q, (50 + r) * q, (50 + r) * q], **o); E(49, fill=T8(rgb('d6ab35'))); E(37, fill=T8(rgb('17181a')))
        c, s = np.cos(np.radians(38)), np.sin(np.radians(38)); R = lambda x, y: ((50 + x * c - y * s) * q, (50 + x * s + y * c) * q)
        for i in range(-2, 2):
            for j in range(-2, 2): d.polygon([R(i * 13 + a, j * 13 + b) for a, b in ((0, 0), (13, 0), (13, 13), (0, 13))], fill=T8(rgb('b8251f') if (i + j) % 2 else rgb('eceae2')))
        E(43.5, outline=T8(rgb('4a3a12')), width=int(1.2 * q)); E(37.5, outline=T8(rgb('4a3a12')), width=int(1.6 * q)); [d.line([((50 + r * np.cos(t)) * q, (50 + r * np.sin(t)) * q) for r in (39.5, 42)], fill=T8(rgb('4a3a12')), width=int(1.6 * q)) for t in np.radians(np.arange(25, 160, 9))]
    return picture(n, n, dr, 3)


def block(t, w=.62, h=1., stroke=.20, col=INK, px=260):
    """letters of the tail code: straight strokes with cut corners"""
    G = {'O': [[(.26, 0), (.74, 0), (1, .17), (1, .83), (.74, 1), (.26, 1), (0, .83), (0, .17), (.26, 0), (.74, 0)]], 'T': [[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]], '0': [[(.26, 0), (.74, 0), (1, .17), (1, .83), (.74, 1), (.26, 1), (0, .83), (0, .17), (.26, 0), (.74, 0)]], '4': [[(.74, 0), (.74, 1), (.0, .30), (1.04, .30)]], '2': [[(0, .80), (.22, 1), (.78, 1), (1, .82), (1, .60), (0, .02), (1.02, .02)]], 'A': [[(0, 0), (0, .78), (.24, 1), (.76, 1), (1, .78), (1, 0)], [(0, .42), (1, .42)]], 'F': [[(0, 0), (0, 1), (1, 1)], [(0, .52), (.78, .52)]]}
    gap = stroke * 1.9; W = int(px * (len(t) * w + (len(t) - 1) * gap * 1.0 + stroke * 1.05)); H = int(px * (1 + stroke * 1.05))
    def dr(d, k):
        x = stroke * .52 * px
        for c in t:
            for l in G[c]: P = [((x + a * w * px) * k, (stroke * .52 + 1 - b) * px * k) for a, b in l]; d.line(P, fill=T8(col), width=int(stroke * px * k), joint='curve')
            x += (w + gap) * px
    return picture(W, H, dr, 3), W / H


def put(ch, im, z, y, h, s, a=.96): im, r = im; decal(ch, im, z, y, h * r, h, s, a=a)


# ---------------------------------------------------------------- nose, cockpit, fuselage beside and below the air intakes
def front(ch, side):
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; base(ch, patches(ch, SIDE[side], 1, .020, False)); rad = 2.334; ch.mix(smooth(rad + .003, rad - .003, z), NOSE); P = lambda *p: path(v_side, p); B = lambda *p: path(v_low0, p); sill = np.array([(q, (lambda f: A.c_front(q, f, f['S']))(bmap(q)[2])) for q in np.arange(3.24, 6.93, .03)]); gl = np.array([(q, (lambda f: A.c_front(q, f, f['G']))(bmap(q)[2])) for q in np.arange(3.24, 7.24, .02)])
    vert = lambda q, a, b: P((q, a), (q, b)); lo = P((rad, -.06), (4.0, -.05), (5.6, -.05), (7.55, -.06)); door = P((2.42, .12), (2.42, .76), (3.44, .90), (3.44, .12), (2.42, .12)); door2 = P((3.53, .47), (3.53, .98), (4.74, 1.03), (4.74, .47), (3.53, .47)); door3 = P((3.53, .06), (3.53, .33), (4.72, .33), (4.72, .06), (3.53, .06)); arc = [P((4.76, -.18), (4.88, .22), (5.12, .39), (5.31, .16), (5.33, -.04)), P((5.02, -.04), (5.06, .10), (5.18, .12), (5.24, -.04))]
    gear = [B((4.60, .0), (4.60, .215), (5.98, .215), (5.98, .0)), B((5.35, .0), (5.35, .215))]; ladder = P((5.20, .55), (5.20, .92), (5.52, .94), (5.52, .55), (5.20, .55)); maj = [vert(3.477, 1.03, -.21), P((rad, .80), (3.18, 1.0), (3.477, 1.03)), P((3.477, .39), (4.93, .39), (6.5, .39)), lo, door, door2, vert(6.92, 1.45, 1.05)]; mnr = [door3, ladder, *arc, sill, vert(2.82, -.06, -.21), vert(4.15, .33, .06), vert(4.10, 1.0, .47), vert(5.75, .39, -.20), vert(6.35, .60, -.20), P((5.60, .70), (6.6, .72)), vert(6.0, 1.05, .72), P((4.95, .78), (5.18, .78)), P((2.42, .44), (3.44, .50)), vert(4.40, .06, -.20), P((3.53, .72), (4.74, .75))]
    vent = [P((a, .02), (a, -.055)) for a in (3.83, 4.34, 6.15, 6.47)]; holes = [(q, v_side(q, w)) for q, w in ((2.60, .02), (3.62, .42), (4.86, .62), (5.62, .20), (3.40, .06), (4.80, 1.05), (6.2, .88))]
    detail(ch, maj + gear[1:], mnr, [q for q in maj[:4]] + [door, door2, door3, gear[0]], (), holes, [door, door2, door3, ladder, P((5.6, .05), (5.6, .37), (6.3, .37), (6.3, .05))]); ch.mix(ch.lines(vent, .012), BLACK, .5); gap(ch, [ring(rad, ch.lo[1], ch.hi[1])], .0065, .30); gap(ch, [gear[0]], .0056, .36); ch.mix(ch.lines([ring(rad + .035, ch.lo[1], ch.hi[1])], .035), rgb('8b9094'), .14)
    ch.mix(ch.lines([gl + [0, -.012]], .026), rgb('1d1e20'), .72)                                             # seal of the canopy
    ch.mix(ch.lines([vert(5.143, 1.18, .77)], .034), INK, .95); ch.mix(ch.lines([P((2.52, .98), (2.70, 1.00))], .030), INK, .85); q = P((3.73, .245), (4.68, .245)); ch.mix(ch.lines([q], .078), rgb('54513f'), .9); ch.mix(ch.lines([q], .060), STRIP); ch.mix(ch.lines([q], .010), rgb('5b5434'), .7); ch.mix(ch.lines([P((2.95, .84), (3.42, .92))], .008), BLACK, .30)
    # markings
    im, r = star(); decal(ch, im, 5.80, .41, .84, .84 / r, s, a=.92); im, r = number('0004', SEAM, .17, .40); decal(ch, im, 2.53, .075, .085 * r, .085, s, a=.8); label(ch, 'PILOT  AF 20-0004', 4.12, 1.055, .62, s, a=.92); label(ch, 'WSO  EAGLE II', 4.05, .985, .48, s, a=.92)
    for z0, y0 in ((5.43, 1.205), (6.70, 1.345)): ch.mix(ch.poly([P((z0 - .045, y0 + .04), (z0 + .045, y0 + .04), (z0, y0 - .045), (z0 - .045, y0 + .04))]), rgb('c9cac6'), .92)
    for t, z0, y0, w in (('RESCUE', 4.98, .985, .20), ('DANGER  CANOPY JETTISON', 5.42, 1.105, .34), ('NO STEP', 6.35, 1.18, .15), ('STATIC PORT KEEP CLEAR', 3.95, -.085, .26), ('GROUND HERE', 4.52, -.085, .15), ('LOX', 5.45, .74, .08), ('PRESS TO OPEN', 2.93, .48, .16), ('NO PUSH', 1.9, .12, .15), ('HYD FLUID', 6.05, .16, .12), ('JACK POINT', 5.0, -.12, .13)): label(ch, t, z0, y0, w, s, SEAM if t != 'RESCUE' else INK, a=.75)
    ch.mix(ch.poly([P((4.80, .955), (4.86, 1.015), (4.86, .955), (4.80, .955))]), INK, .8); ch.mix(ch.dots([(q, v_side(q, w)) for q, w in ((3.30, .06), (2.98, -.01), (3.62, .50))], .062), rgb('5f656a'), .55); gap(ch, [closed([(3.95 + .035 * np.cos(t), v_side(3.95, .60) + .10 * np.sin(t)) for t in np.linspace(0, 6.3, 17)])], .007, .34)
    # below: gear doors, lights, stains; exhaust slots behind the canopy
    ch.mix(ch.poly([P((7.20, 1.20), (7.44, 1.22), (7.44, 1.36), (7.32, 1.33), (7.20, 1.20))]), rgb('17181a'), .93); ch.mix(ch.lines([P((q, 1.215), (q + .01, 1.34)) for q in (7.30, 7.35, 7.40)], .007), rgb('6d7276'), .8)
    wear(ch, maj); streaks(ch, 3.48, .7); streaks(ch, 6.94, .6); m = smooth(-.05, -.22, y) * smooth(4.4, 5.4, z) * np.clip(.15 + ch.noise(.07, 10, 79) * .6, 0, 1); ch.mix(m * .45, rgb('3a352f')); ch.mix(smooth(.35, .02, z) * .35, rgb('3c4044')); f = np.exp(-z / .5) * np.clip(ch.noise(.018, 1.2, 80) - .5, 0, 1); ch.mix(f * .5, rgb('b9bcbd'))


# ---------------------------------------------------------------- upper side: roof over the intakes, glove, spine with the air brake
def top(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; base(ch, patches(ch, PLAN)); T = lambda *p: path(v_top0, p); poly = lambda *p: path(v_top0, closed(p)); cowl = z < ZI - .002; C = lambda *p: F(*p)
    vent1, vent2, box1 = poly((7.59, .885), (7.59, 1.39), (7.92, 1.39), (7.92, .885)), poly((8.27, .885), (8.27, 1.39), (8.66, 1.39), (8.66, .885)), poly((6.99, .84), (6.99, 1.475), (7.28, 1.475), (7.28, .84)); br = np.array([(q, A.c_top(q, *(lambda f: (f, f['H']))(feat(q)))) for q in np.arange(9.33, 12.64, .05)]); gp = poly((8.12, 1.55), (8.12, 1.80), (8.69, 1.92), (8.69, 1.55))
    maj = [T((7.52, .74), (9.27, .74), (10.4, .74)), T((9.27, .0), (9.27, 1.485)), T((9.27, 1.08), (12.05, 1.005), (13.0, 1.0)), T((9.37, 1.365), (11.0, 1.345), (13.0, 1.32)), T((8.65, 1.485), (9.37, 1.485), (9.99, 1.605), (13.0, 1.605)), T((9.99, 1.08), (9.99, 1.97)), gp, vent2, vent1, T((7.99, .62), (7.99, 1.45)), T((11.35, 1.0), (11.35, 1.97)), T((12.05, .60), (12.05, 1.97))]
    mnr = [br, T((8.90, .74), (8.90, 1.95)), T((8.2, 1.50), (8.2, 1.74)), poly((10.28, 1.62), (10.28, 1.95), (10.62, 1.95), (10.62, 1.62)), T((10.6, .60), (10.6, 1.0)), T((12.65, .0), (12.65, 1.97)), T((11.15, 1.36), (11.15, 1.60)), T((12.55, 1.36), (12.55, 1.60)), [], [], T((10.75, .74), (10.75, 1.0)), T((8.02, .0), (8.02, .50)), T((8.55, .0), (8.55, .52)), T((7.52, .30), (8.45, .28)), T((8.45, .28), (9.27, .26)), T((9.31, .29), (12.65, .29)), T((10.4, .0), (10.4, .56)), T((11.6, .0), (11.6, .54))]; mnr = [q for q in mnr if len(q)]
    detail(ch, maj, mnr, maj + mnr[:4], (), [(q, v_top(q, w)) for q, w in ((8.39, 1.72), (9.6, 1.22), (10.9, 1.18), (11.9, 1.75), (9.0, .35), (12.3, .75))], [vent1, vent2, gp, poly((9.31, .02), (9.31, .42), (10.4, .55), (10.4, .02)), poly((10.4, .02), (10.4, .55), (11.6, .53), (11.6, .02)), poly((9.29, 1.10), (9.97, 1.10), (9.97, 1.47), (9.29, 1.47)), poly((10.0, .76), (10.7, .76), (10.7, .99), (10.0, .99)), poly((10.1, 1.63), (11.3, 1.63), (11.3, 1.95), (10.1, 1.95))])
    # openings: bleed air doors of the intakes, louvres, cooling exhaust behind the canopy
    ch.mix(ch.lines([box1], .015), rgb('1e2022'), .66); ch.mix(ch.poly([poly((7.01, .86), (7.01, 1.10), (7.27, 1.10), (7.27, .86))]), rgb('16171a'), .96); ch.mix(ch.lines([T((q, .87), (q, 1.09)) for q in np.arange(7.04, 7.27, .042)], .008), rgb('70767a'), .8)
    for a, b in ((7.62, 7.72), (7.79, 7.89)): [panel_(ch, poly((a, c), (a, c + .20), (b, c + .20), (b, c))[:-1], .82) for c in (.91, 1.165)]
    for q in (vent1, vent2): bolts(ch, q[:-1])
    ch.mix(ch.poly([poly((8.70, .885), (8.70, 1.365), (8.86, 1.365), (8.86, .885))]), rgb('17181a'), .95); ch.mix(ch.lines([T((8.70, q), (8.86, q)) for q in np.arange(.93, 1.35, .048)], .011), rgb('787e82'), .85)
    q = poly((7.55, .0), (7.55, .255), (7.92, .26), (7.92, .0)); ch.mix(ch.poly([q]), rgb('141518'), .97); ch.mix(ch.lines([T((7.55, w), (7.92, w)) for w in np.arange(.03, .25, .036)] + [T((q_, .0), (q_, .255)) for q_ in (7.67, 7.80)], .008), rgb('676d72'), .85); gap(ch, [q], .010, .55); ch.mix(ch.dots([(8.08, 0)], .09), rgb('34383b'), .9)
    if cowl.any():          # hinged cowl: chart coordinates are z and x
        R = [C((5.62, .78), (5.62, 1.47)), C((6.30, .75), (6.30, 1.50)), C((5.49, 1.12), (6.95, 1.12)), C((6.84, .75), (6.84, 1.51))]; gap(ch, R, .005, .20); ch.mix(ch.dots(coat.rivet_rows(R, .05), .003), BLACK, .14); ch.mix(smooth(5.545, 5.535, z) * cowl, rgb('6c7176'), .8); gap(ch, [C((6.945, .7), (6.945, 1.6))], .009, .44); label(ch, 'NO STEP', 6.05, -s * 1.30, .22, 1, SEAM, 0, 90 * s)
    if side == 'R':          # gun: louvres of its bay, soot in front of the muzzle
        q = poly((9.39, 1.60), (9.39, 1.84), (9.75, 1.86), (9.75, 1.62)); ch.mix(ch.poly([q]), rgb('1b1c1e'), .94); ch.mix(ch.lines([T((9.40, w), (9.74, w + .015)) for w in np.arange(1.63, 1.84, .036)], .010), rgb('777d81'), .85); ch.mix(np.exp(-((x - 1.86) / .075) ** 2) * smooth(9.02, 8.93, z) * np.exp(-np.maximum(8.95 - z, 0) / .40) * np.clip(.7 + ch.noise(.03, 6, 76) * .4, 0, 1) * .85, SOOT)
    else:          # receptacle for refuelling in flight with its marks
        q = poly((8.76, 1.60), (8.76, 1.80), (9.24, 1.80), (9.24, 1.60)); ch.mix(ch.poly([q]), rgb('4b5055'), .8); ch.mix(ch.lines([q], .016), rgb('d5d6d0'), .8); ch.mix(ch.dots([(9.10, v_top(9.10, 1.70))], .062), rgb('151618'), .96); ch.mix(ch.dots([(9.10, v_top(9.10, 1.70))], .030), rgb('8b8f91'), .8); ch.mix(ch.lines([T((8.80, 1.655), (9.02, 1.67)), T((8.80, 1.745), (9.02, 1.73))], .012), rgb('d5d6d0'), .8); ch.mix(ch.lines([T((9.50, 1.47), (10.15, 1.47)), T((9.50, 1.52), (10.15, 1.52))], .016), rgb('9a5a44'), .75); label(ch, 'AERIAL REFUEL', 9.02, -1.545, .40, 1, SEAM, 0)
    w = [T((8.42, 1.50), (8.56, 1.87)), T((8.50, 1.70), (8.80, 1.555)), T((8.80, 1.55), (8.96, 1.885), (9.62, 1.87), (9.70, 1.66), (9.58, 1.56))]; ch.mix(ch.lines(w if side == 'L' else w[:2], .022), INK, .9); label(ch, 'WALKWAY', 9.30, -s * 1.83, .26, 1, INK, 0, a=.7); label(ch, 'NO STEP', 7.75, -s * 1.44, .20, 1, SEAM, 0); label(ch, 'NO STEP', 11.7, -s * 1.80, .22, 1, SEAM, 0); label(ch, 'SPEED BRAKE  KEEP CLEAR', 11.0, -s * .43, .50, 1, SEAM, 0)
    gap(ch, [T((9.31, .0), (9.31, .53)), br, T((12.65, .30), (12.65, .0))], .0075, .38); ch.mix(ch.dots([(q, v_top(q, w)) for q in np.arange(9.36, 12.6, .06) for w in (.27, .31)] + [tuple(q - [0, .03]) for q in br], .0032), BLACK, .18); wear(ch, maj); streaks(ch, np.where(x > .8, 8.88, 99), .6); streaks(ch, np.where(x < .4, 7.94, 99), .8); streaks(ch, np.where(x < .6, 12.67, 99), .5)


# ---------------------------------------------------------------- engine bays from above
def heat(ch, a, lo=0.):
    """bare metal of the rear end: grey-brown sheets, blue and straw-coloured bands, soot; a: 0 painted, 1 bare"""
    z = ch.pos[..., 2]; n1, n2, n3 = ch.noise(.10, 1.3, 52), ch.noise(.02, 9, 51), ch.noise(.05, 7, 53); c = np.broadcast_to(STEEL, ch.col.shape).copy(); t = smooth(15.0, 16.6, z + n1 * .10); c = blend(c, rgb('7f7364'), smooth(.15, .55, t) * .8); c = blend(c, rgb('6a5a49'), smooth(.55, .75, t) * .7); c = blend(c, rgb('595c70'), smooth(.78, .90, t) * .75); c = blend(c, rgb('453d38'), smooth(.93, 1., t) * .8); c *= (1 + .06 * n2 + .08 * n1)[..., None].astype(np.float32)
    ch.col[:] = blend(ch.col, c, a); ch.mix(np.clip(n3 - .15, 0, 1) * a * .5, SOOT)


def sheets(ch, a, q):
    """the bare sheets differ a little from each other"""
    g = np.random.default_rng(coat.hash_(ch.name) + 9); f = np.ones(ch.cov.shape, np.float32)
    for p in q: f += ch.poly([p]).astype(np.float32) / 255 * float(g.uniform(-.13, .13)) * a
    ch.mul(f)


def back(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; base(ch, patches(ch, PLAN)); T = lambda *p: path(v_top0, p); poly = lambda *p: path(v_top0, closed(p)); edge = 15.62 + .10 * np.cos((x - .7) * 5); a = smooth(edge, edge + .012, z) * smooth(1.33, 1.30, x); heat(ch, a)
    rows = [(15.62, 15.95), (15.95, 16.25), (16.25, 16.60)]; cols = [(.13, .42), (.42, .70), (.70, .98), (.98, 1.30)]; sheets(ch, a, [poly((p, c), (p, d), (q, d), (q, c)) for p, q in rows for c, d in cols])
    maj = [T((13.0, 1.41), (14.95, 1.41)), T((13.16, 1.41), (13.16, 1.97)), T((13.87, 1.41), (13.87, 1.97)), T((14.93, .12), (14.93, 2.0)), T((13.0, .20), (13.6, .12), (16.6, .12)), T((14.2, .12), (14.2, 1.40)), T((13.0, 1.32), (14.93, 1.30), (16.6, 1.31)), T((15.62, .12), (15.62, 1.31)), T((16.25, .12), (16.25, 1.31)), T((13.05, 1.60), (14.14, 1.60))]
    mnr = [poly((13.58, .62), (13.58, .93), (13.85, .93), (13.85, .62)), T((13.37, 1.41), (13.37, 1.97)), T((14.4, 1.41), (14.4, 1.97)), T((13.0, .70), (15.6, .70)), T((14.93, 1.0), (15.62, 1.0)), T((15.3, 1.31), (15.3, 1.75)), T((15.95, .12), (15.95, 1.31)), *[T((15.62, q), (16.58, q)) for q in (.42, .70, .98)], T((13.0, .06), (16.3, .06)), T((15.1, 1.55), (16.2, 1.56))]
    P = [poly((13.02, .14), (13.02, .68), (14.18, .68), (14.18, .14)), poly((13.02, .72), (14.18, .72), (14.18, 1.29), (13.02, 1.29)), poly((14.22, .14), (14.91, .14), (14.91, .68), (14.22, .68)), poly((14.22, .72), (14.91, .72), (14.91, 1.28), (14.22, 1.28))]; detail(ch, maj, mnr, maj + mnr[3:5], (), [(q, v_top(q, w)) for q, w in ((13.3, .35), (14.6, 1.12), (13.95, 1.0), (15.2, .45))], P, k=.40); ch.mix(ch.dots(coat.rivet_rows([*maj[6:9], *mnr[6:10]], .035, .014), .0036), BLACK, .36)
    c = (15.29, v_top(15.29, 1.317)); ch.mix(ch.dots([c], .105), rgb('6b7074'), .6); gap(ch, [np.array([(c[0] + .10 * np.cos(t), c[1] + .10 * np.sin(t)) for t in np.linspace(0, 6.3, 25)])], .006, .36); q = poly((14.35, .32), (14.35, .56), (14.62, .56), (14.62, .32)); ch.mix(ch.poly([q]), rgb('1a1b1d'), .92); ch.mix(ch.lines([T((14.36, w), (14.61, w)) for w in np.arange(.35, .56, .04)], .009), rgb('72787c'), .85); label(ch, 'NO STEP', 14.05, -s * 1.75, .2, 1, SEAM, 0); label(ch, 'HOT EXHAUST', 15.35, -s * .85, .34, 1, SEAM, 0)
    wear(ch, maj, 1.1); ch.mix(smooth(14.8, 15.7, z) * (1 - a) * np.clip(.25 + ch.noise(.06, 8, 75) * .5, 0, 1) * .4, rgb('4b4640')); ch.mix(np.exp(-((x - A.fin_mid(z) + .10) / .04) ** 2) * smooth(15.2, 15.5, z) * .30, rgb('3a3835')); ch.mix(smooth(16.50, 16.62, z) * np.clip(.5 + ch.noise(.04, 3, 78) * .4, 0, 1) * smooth(1.33, 1.30, x) * .6, SOOT)


# ---------------------------------------------------------------- lower side
def under(ch):
    z = ch.pos[..., 2]; x = np.abs(ch.pos[..., 0]); ch.col[:] = LIGHT; G_ = lambda *p: path(v_glove, p); detail(ch, [G_((9.35, 1.95), (9.35, 1.50)), G_((11.0, 1.95), (11.0, 1.45)), G_((12.6, 1.95), (12.6, 1.40)), G_((14.2, 1.97), (14.2, 1.36)), G_((15.05, 2.0), (15.05, 1.36))], [G_((8.2, 1.70), (8.2, 1.52)), G_((9.4, 1.72), (14.1, 1.70))]); wear(ch, (), 1.2); ch.mix(smooth(14.6, 16.4, z) * smooth(1.75, 1.40, x) * np.clip(.4 + ch.noise(.06, 6, 77) * .5, 0, 1) * .6, rgb('4a443d'))


def nac(ch, side):
    """outer wall of the air intake, the nacelle beneath the wing (mostly behind the fuel tank)"""
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; m = patches(ch, COWL[side], 1); base(ch, m * smooth(7.6, 7.3, z)); N = lambda *p: path(v_nac, p); rake = (ZI - .0, .62); d = z - (S.ZC + (.885 - y) / A.RAKE); a = smooth(14.9, 15.0, z); heat(ch, a)
    ch.mix(smooth(.050, .044, d) * (z < 8), rgb('6c7176'), .75); hinge = [N((6.945, 1.0), (6.945, .40))]; maj = hinge + [N((6.25, .80), (6.85, .80)), N((8.66, .30), (8.66, -.33)), N((15.0, .10), (15.0, -.28)), N((15.8, .10), (15.8, -.15)), N((13.6, .10), (13.6, -.34))]; mnr = [N((7.75, .15), (8.1, .15)), N((6.30, .92), (6.30, .52)), N((7.45, .80), (7.45, .0)), N((14.3, .08), (14.3, -.30)), N((15.3, .02), (16.1, .0)), N((16.3, .10), (16.3, -.1))]
    detail(ch, maj, mnr, maj, (), [], []); gap(ch, hinge, .0085, .42); q = N((7.10, .52), (7.10, .64), (7.32, .64), (7.32, .52), (7.10, .52)); ch.mix(ch.poly([q]), rgb('1c1d1f'), .92); ch.mix(ch.lines([N((7.12, w), (7.30, w)) for w in (.545, .575, .605)], .010), rgb('7c8286'), .8)
    ch.mix(ch.poly([N((6.42, .60), (6.52, .72), (6.52, .60), (6.42, .60))]), rgb('8f2a22'), .8); label(ch, 'DANGER', 6.70, .645, .20, s, rgb('8f2a22'), a=.85); label(ch, 'JET INTAKE', 6.70, .59, .20, s, rgb('8f2a22'), a=.85); wear(ch, maj); streaks(ch, 6.96, .5)


def belly(ch):
    """from the centre line outwards: fuselage floor, doors of the main wheels, bottom of the nacelles; the floor of the intakes is on this chart too"""
    x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = LIGHT; a = smooth(14.88, 14.90, z) * smooth(.14, .17, x); heat(ch, a); B = lambda *p: path(v_bel0, p); poly = lambda *p: path(v_bel0, closed(p)); door = poly((10.35, .70), (10.35, 1.24), (12.35, 1.20), (12.45, .78), (12.2, .62), (10.7, .62)); rows = [(14.90, 15.32), (15.32, 15.75), (15.75, 16.2), (16.2, 16.6)]; cols = [(.18, .45), (.45, .72), (.72, 1.0)]; sheets(ch, a, [poly((p, c), (p, d), (q, d), (q, c)) for p, q in rows for c, d in cols])
    maj = [door, B((9.35, .0), (9.35, 1.27)), B((10.05, .0), (10.05, 1.26)), B((12.75, .0), (12.75, 1.22)), B((13.55, .0), (13.55, 1.20)), B((14.2, .0), (14.2, 1.20)), B((14.90, .0), (14.90, 1.18)), B((8.70, .33), (14.9, .33)), B((15.75, .12), (15.75, 1.1)), B((16.2, .12), (16.2, 1.1))]
    mnr = [B((9.35, .62), (10.05, .62)), B((9.35, .95), (10.05, .95)), B((12.75, .62), (14.9, .62)), B((12.75, .92), (14.9, .92)), B((8.75, .62), (9.35, .62)), B((8.75, .95), (9.35, .95)), poly((11.0, .06), (11.0, .28), (11.8, .28), (11.8, .06)), poly((13.7, .40), (13.7, .57), (14.05, .57), (14.05, .40)), B((10.05, .16), (12.75, .16)), B((15.32, .15), (15.32, 1.15)), *[B((14.92, q), (16.55, q)) for q in (.45, .72, 1.0)], poly((9.45, .67), (9.45, .90), (9.95, .90), (9.95, .67)), B((13.9, .62), (13.9, .92)), B((11.4, .66), (11.4, 1.2))]
    P = [poly((9.37, .64), (10.03, .64), (10.03, .93), (9.37, .93)), poly((12.77, .64), (13.53, .64), (13.53, .90), (12.77, .90)), poly((13.57, .64), (14.18, .64), (14.18, .90), (13.57, .90)), poly((12.77, .35), (14.18, .35), (14.18, .60), (12.77, .60)), door]; detail(ch, maj, mnr, maj[:8] + mnr[:4], (), [(q, v_bel(q, w)) for q, w in ((9.7, .45), (12.9, .75), (13.3, .5), (14.5, .75), (11.4, .45), (10.2, .2))], P, k=METAL); gap(ch, [door], .0060, .30); ch.mix(ch.dots(coat.rivet_rows([maj[8], maj[9], *mnr[9:13]], .035, .014), .0036), BLACK, .38)
    q = poly((9.02, .70), (9.02, .98), (9.30, .98), (9.30, .70)); ch.mix(ch.lines([q], .02), rgb('5a5f63'), .8); [ch.mix(ch.poly([poly((9.02 + i * .145, .705 + j * .14), (9.02 + i * .145, .835 + j * .14), (9.155 + i * .145, .835 + j * .14), (9.155 + i * .145, .705 + j * .14))]), rgb('101113'), .97) for i in (0, 1) for j in (0, 1)]          # flare dispenser
    for q, w, r in ((12.95, .48, .055), (14.45, .48, .06), (13.35, .78, .05), (14.62, .78, .055)): ch.mix(ch.poly([[(q + r * 1.5 * np.cos(t), v_bel(q, w) + r * np.sin(t)) for t in np.linspace(0, 6.28, 24)]]), rgb('17181a'), .95)
    for t, q, w, l in (('KEEP CLEAR', 11.2, .9, .3), ('NO STEP', 13.0, .5, .16), ('JACK POINT', 12.55, .45, .18), ('FUEL DRAIN', 9.85, .45, .18), ('CAUTION  HOT', 14.75, .75, .24)): label(ch, t, q, w, l, -1, SEAM, 0); label(ch, t, q, -w, l, -1, SEAM, 0)
    wear(ch, maj, .9); streaks(ch, 9.36, .7); streaks(ch, 12.76, 1.); streaks(ch, 14.2, .8); m = smooth(9.5, 13.5, z) * np.clip(ch.noise(.06, 9, 79) * .6, 0, 1) * (1 - a); ch.mix(m * .30, rgb('39332c')); ch.mix(smooth(13.8, 14.9, z) * (1 - a) * np.clip(.4 + ch.noise(.09, 5, 81) * .5, 0, 1) * .45, rgb('4f463b')); ch.mix(smooth(16.45, 16.62, z) * .6, SOOT)


def cft(ch, side):
    """conformal fuel tank: one lighter grey, many small doors along the lower edge"""
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = TANK; C = lambda *p: path(v_cft, p); bx = lambda a, b, c, d: C((a, c), (b, c), (b, d), (a, d), (a, c))
    maj = [C((q, .72), (q, -.33)) for q in (8.55, 10.35, 12.15, 13.95)] + [C((7.5, .02), (16.3, -.02)), C((15.4, .55), (15.4, -.12))]; mnr = [bx(7.9, 8.35, .25, .52), bx(9.0, 9.32, .22, .46), bx(10.6, 11.2, -.16, -.03), bx(12.4, 12.8, .18, .40), bx(14.2, 14.7, .15, .36), C((11.3, .72), (11.3, .02)), C((13.1, .66), (13.1, -.02)), C((9.45, .02), (9.45, -.33)), C((14.8, .02), (14.8, -.25))]
    detail(ch, maj, mnr, maj + mnr[:5], (), [(q, v_cft(q, w)) for q, w in ((8.1, -.15), (9.9, .55), (11.7, .3), (13.5, .5), (15.0, .3), (12.9, -.15))], [mnr[0], mnr[1], mnr[3], bx(8.57, 10.33, .04, .70), bx(12.17, 13.93, .04, .66)]); ch.mix(ch.dots([(q, v_cft(q, w)) for q in np.arange(7.6, 16.2, .055) for w in (.045, -.005)], .003), BLACK, .17)
    q = [(a + .20 * np.cos(t) * abs(np.cos(t)) ** .3, v_cft(a, -.19) + .10 * np.sin(t) * abs(np.sin(t)) ** .3) for a in (9.05,) for t in np.linspace(0, 6.28, 28)]
    for a in (9.10, 10.52, 12.98, 14.42): ch.mix(ch.poly([[(a + .22 * np.sign(np.cos(t)) * abs(np.cos(t)) ** .6, v_cft(a, -.19) + .085 * np.sign(np.sin(t)) * abs(np.sin(t)) ** .6) for t in np.linspace(0, 6.28, 32)]]), rgb('44494d'), .75); ch.mix(ch.dots([(a + d, v_cft(a, -.19)) for d in (-.12, 0, .12)], .022), rgb('17181a'), .9)          # recesses of the weapon stations
    im = roundel(); decal(ch, im, 8.93, .30, .52, .52, s, a=.95); label(ch, 'NO STEP', 9.68, .30, .13, s, INK, a=.8); label(ch, 'CFT  AF 20-0004', 9.68, .23, .22, s, INK, a=.8); ch.mix(ch.lines([C((9.64, .36), (9.72, .36))], .012), INK, .8)
    for t, a, b, l in (('REFUEL', 8.12, .56, .14), ('JACK PAD', 11.6, -.10, .16), ('NO STEP', 13.4, .05, .16), ('VENT', 15.1, .42, .10), ('LIFT HERE', 12.0, .10, .16), ('FUEL  JP-8', 14.45, .40, .18)): label(ch, t, a, b, l, s, SEAM)
    ch.mix(smooth(.03, .0, z - S.tank_z(7.0, y)) * .5, rgb('5e6468')); wear(ch, maj, .8); streaks(ch, 10.36, .6); streaks(ch, 13.96, .6); m = smooth(.0, -.35, y) * np.clip(ch.noise(.07, 4, 79) * .6, 0, 1); ch.mix(m * .22, rgb('403a33')); ch.mix(smooth(15.6, 16.7, z) * np.clip(.3 + ch.noise(.06, 5, 81) * .5, 0, 1) * .4, rgb('4f463b'))


def boom(ch):
    x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = LIGHT; inner = smooth(1.40, 1.33, x) * smooth(16.9, 16.6, z); detail(ch, [ring(q, ch.lo[1], ch.hi[1]) for q in (16.98, 17.75, 18.24)], [np.array([(16.7, q), (18.6, q)]) for q in (.18, .62, 1.05)], ()); wear(ch, (), 1.4); ch.mix(smooth(18.23, 18.25, z), rgb('73787c'), .7); ch.mix(np.clip(.25 + ch.noise(.05, 7, 83) * .6, 0, 1) * smooth(1.62, 1.42, x) * .6, rgb('4a433c'))


def keel(ch): ch.col[:] = STEEL; detail(ch, [ring(q, -1, 2) for q in (16.7, 17.05)], ()); weather(ch, 2, 2); ch.mix(np.clip(.35 + ch.noise(.05, 6, 84) * .6, 0, 1) * .6, SOOT)


# ---------------------------------------------------------------- wings, tailplanes, fins
def wing(ch, up, side):
    s = 1 if side == 'L' else -1; x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; W = lambda *q: np.array([(a - b - 7.34, b) for a, b in q], float); C = lambda *q: closed(W(*q)); c = z - x - 7.34
    if up: base(ch, patches(ch, PLAN))
    else: ch.col[:] = LIGHT
    rear = W((13.05, 1.97), (13.56, 3.91), (14.09, 4.97), (14.55, 5.62)); mid = W((13.42, 1.97), (13.82, 3.96)); lead = W((9.62, 1.97), (14.02, 6.35)); tip = W((14.23, 6.43), (14.92, 6.05))
    maj = [rear, lead, W((12.95, 5.28), (14.55, 5.62)), W((14.17, 1.97), (14.17, 3.95), (14.78, 5.62)), tip]; mnr = [mid] + [W((a, q), (14.14, q)) for a, q in ((13.65, 3.55), (13.60, 3.19), (13.30, 2.81), (13.45, 2.41), (13.35, 2.13))] + [W((12.0, 4.55), (13.95, 4.60)), W((9.75, 2.10), (13.0, 2.10)), W((13.79, 4.52), (14.35, 4.42)), W((11.0, 3.35), (13.40, 3.40)), W((10.4, 2.75), (13.25, 2.80)), W((14.35, 2.35), (14.9, 2.35)), W((14.40, 3.1), (14.95, 3.1)), W((14.75, 4.7), (15.0, 4.7))]
    el = lambda a, b, r1, r2: np.array([(a - b - 7.34 + r1 * np.sin(t), b + r2 * np.cos(t)) for t in np.linspace(0, 6.3, 25)]); ov = [el(12.25, 3.09, .085, .17), el(11.86, 2.25, .15, .15), el(12.63, 2.25, .13, .17)] + [el(a, 4.15 if up else 4.4, .07, .08) for a in (12.27, 12.68, 13.02, 13.37)]
    detail(ch, maj, mnr + ov, maj[:3] + mnr[1:6], (), [tuple(W((a, b))[0]) for a, b in ((11.31, 2.97), (12.5, 4.8), (13.6, 5.2), (10.9, 2.5))], [C((13.7, 3.22), (13.72, 3.52), (14.12, 3.52), (14.12, 3.22)), C((10.0, 2.0), (12.98, 2.0), (13.4, 3.38), (11.1, 3.38)), C((13.95, 5.40), (13.95, 5.68), (14.18, 5.68), (14.18, 5.40))])
    ch.mix(ch.dots([tuple(W((11.31, 2.97))[0])], .075), rgb('55595c'), .6); q = C((11.56, 3.95), (12.02, 4.40), (12.09, 4.32), (11.63, 3.87)); ch.mix(ch.poly([q]), STRIP if up else rgb('6b7074'), .75); gap(ch, [q], .006, .32)
    q = W((14.28, 6.40), (14.88, 6.10)); ch.mix(ch.lines([q], .055), rgb('54513f'), .9); ch.mix(ch.lines([q], .040), STRIP)          # strip lights near the tip
    ch.mix(smooth(.034, .028, c) * .75, rgb('9a9d9d')); t = 6.58 - x
    if up:
        if side == 'L': im, r = star(); decal(ch, im, 13.30, -5.18, 1.10, 1.10 / r, 1, 0, 90, .92)
        for a, b in ((11.2, 2.9), (13.2, 4.1), (14.6, 3.3)): label(ch, 'NO STEP', a, -s * b, .20, 1, SEAM, 0)
    else:
        if side == 'R': im, r = star(); decal(ch, im, 13.30, 5.18, 1.10, 1.10 / r, -1, 0, -90, .92)
        for a, b in ((12.1, 3.5), (13.5, 3.0)): label(ch, 'NO STEP', a, s * -b, .18, -1, SEAM, 0)
        ch.mix(ch.poly([C((10.6, 2.80), (13.3, 2.80), (13.3, 3.06), (10.75, 3.06))]), rgb('70757a'), .35); ch.mix(ch.poly([C((11.95, 4.02), (13.8, 4.02), (13.8, 4.18), (12.0, 4.18))]), rgb('70757a'), .35)
    wear(ch, maj); ch.mix(smooth(.05, .012, c) * np.clip(.3 + ch.noise(.014, 9, 41) * .4 + ch.noise(.10, 3, 40) * .2, 0, 1), rgb('b1b2ae'), .45); hz = np.where(x < 3.96, 14.18, 14.23 + (x - 3.96) * .331); streaks(ch, np.where(x < 5.62, hz + .01, 99), .45); ch.mix(smooth(.02, .0, np.abs(z - hz)) * (x < 5.62) * .30 * GAPS, rgb('2c2d2f'))


def stab(ch, up):
    x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]
    if up: base(ch, patches(ch, PLAN))
    else: ch.col[:] = LIGHT
    le, te = z - A.stab_le(x), A.stab_te(x) - z; maj = [F((16.52, 2.05), (18.62, 4.10)), F((18.75, 2.0), (19.25, 3.95)), F((17.0, 2.73), (18.98, 2.73)), F((18.35, 3.80), (19.30, 3.80))]; mnr = [F((17.6, 3.15), (19.05, 3.15)), F((17.3, 2.35), (18.8, 2.35))]; piv = [(17.62 + .16 * np.cos(t), 2.06 + .13 * np.sin(t)) for t in np.linspace(0, 6.3, 25)]
    detail(ch, maj, mnr + [np.array(piv)], maj, (), [(17.8, 2.9), (18.6, 3.4)], [F((17.4, 2.76), (18.8, 2.76), (18.9, 3.12), (17.75, 3.12))]); ch.mix(smooth(.05, .042, le) * .6, rgb('9a9d9d')); label(ch, 'NO STEP', 18.1, 2.5, .2, 1 if up else -1, SEAM, 0); label(ch, 'NO STEP', 18.1, -2.5, .2, 1 if up else -1, SEAM, 0); wear(ch, maj); ch.mix(smooth(.04, .01, le) * np.clip(.4 + ch.noise(.05, 2, 41) * .4, 0, 1), rgb('b1b2ae'), .35); ch.mix(smooth(2.35, 1.9, x) * smooth(16.2, 17.6, z) * np.clip(.35 + ch.noise(.06, 6, 46) * .5, 0, 1) * .45, rgb('48443e')); ch.mix(smooth(.03, .02, te) * .3, rgb('4a4d50'))


def fin(ch, outer, side):
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; L_ = FIN_O if outer else FIN_I; base(ch, patches(ch, L_, 1, .016)); fl, ft, hz = A.fin_le, A.fin_te, A.fin_hinge; Q = lambda *p: F(*p)
    # chequered band
    b0, h = 3.31, .062; k = np.floor((z - 16.9) / h) + np.floor((y - b0) / h); band = smooth(b0 - .003, b0 + .001, y) * smooth(b0 + 3 * h + .003, b0 + 3 * h - .001, y); chk = (k % 2 == 0).astype(np.float32); chk = cv2.GaussianBlur(chk, (0, 0), .7); ch.mix(band, rgb('17181a')); ch.mix(band * chk, rgb('dadbd6'))
    maj = [Q((15.62, .72), (17.52, 3.44), (17.60, 3.76)), Q((hz(1.) - .01, .99), (hz(2.38) - .01, 2.39), (ft(2.38), 2.39)), Q((hz(1.), .99), (ft(1.), .99)), Q((16.55, .70), (17.92, 3.72))]; mnr = [Q((fl(1.55) + .05, 1.55), (hz(1.55) - .03, 1.55)), Q((fl(2.55) + .05, 2.55), (18.10, 2.55)), Q((16.98, .72), (17.44, 2.38)), Q((15.42, 1.06), (15.62, .86), (15.76, .90), (15.62, 1.06), (15.42, 1.06)), Q((hz(1.7) + .04, 1.70), (ft(1.7) - .02, 1.70)), Q((17.05, 1.60), (17.05, 1.22)), Q((16.0, .72), (17.0, 2.2)), Q((17.2, 3.10), (18.1, 3.10)), Q((fl(3.62) + .03, 3.62), (18.16, 3.62))]
    detail(ch, maj, mnr, maj + mnr[:3], (), [(16.4, .95), (17.4, .85), (17.6, 2.7), (16.9, 1.9)], [Q((16.0, 1.58), (16.3, 1.58), (17.0, 2.52), (16.75, 2.52)), Q((17.35, 1.05), (18.0, 1.05), (18.0, 1.68), (17.5, 1.68)), Q((17.0, .74), (18.0, .74), (18.0, .96), (17.1, .96))]); gap(ch, [maj[1], maj[2]], .0090, .38)
    if outer:
        put(ch, block('OT'), 16.86, 2.19, .60, s); c = 16.62 if s > 0 else 16.24; put(ch, block('004', stroke=.21), c, 1.265, .40, s); a, b = c - s * .745, 1.265; put(ch, block('AF', stroke=.20), a, b + .105, .155, s); put(ch, block('20', stroke=.20), a, b - .105, .155, s); decal(ch, shield(), 17.10, 2.86, .44, .46, s, a=.96); label(ch, 'NO STEP', 16.2, .74, .16, s, SEAM)
    else: label(ch, 'NO STEP', 16.5, .74, .16, -s, SEAM); ch.mix(ch.lines([Q((17.1, 1.9), (17.18, 2.32))], .045), STRIP, .0)
    d = (z - fl(y)) * .816; ch.mix(smooth(.045, .038, d) * .55, rgb('9a9d9d')); wear(ch, maj); streaks(ch, np.where((y > 1) & (y < 2.38), hz(y) + .02, 99), .35); ch.mix(smooth(.035, .008, d) * np.clip(.5 + ch.noise(.05, 2, 47) * .5, 0, 1) * .40, rgb('b1b2ae')); ch.mix(smooth(.95, .55, y) * smooth(16.0, 17.6, z) * np.clip(.2 + ch.noise(.05, 8, 82) * .5, 0, 1) * .4, rgb('48443e'))


def pod(ch): z = ch.pos[..., 2]; ch.col[:] = blend(np.broadcast_to(LIGHT, ch.col.shape).copy(), DARK, smooth(17.15, 17.2, z) * smooth(17.95, 17.9, z)); ch.mix(smooth(17.02, 17.0, z), rgb('c9cac6'), .9); ch.mix(smooth(18.20, 18.22, z), rgb('c9cac6'), .8); detail(ch, [ring(q, -.1, .7) for q in (17.02, 17.6, 18.21)], (), [np.zeros((2, 2))]); weather(ch)


# ---------------------------------------------------------------- small parts
def ductin(ch): z = ch.pos[..., 2]; c = blend(np.broadcast_to(rgb('8d9396'), ch.col.shape).copy(), rgb('c3c5c1'), smooth(6.6, 6.75, z)); c = blend(c, rgb('777a7a'), smooth(8.2, 10.5, z)); ch.col[:] = blend(c, rgb('1b1c1d'), smooth(10.2, 12.2, z)); detail(ch, [ring(q, -1, 9) for q in (6.72, 7.35, 7.95, 8.6)], (), [np.zeros((2, 2))]); weather(ch, 1.6, 2)


def fan(ch):
    p = ch.pos; r, t = np.hypot(np.abs(p[..., 0]) - .70, p[..., 1] - .395), np.arctan2(p[..., 1] - .395, np.abs(p[..., 0]) - .70); ch.col[:] = rgb('17181a'); m = smooth(.10, .14, r) * smooth(.46, .45, r); b = .5 + .5 * np.sin(t * 38 + r * 9); ch.mix(m * b, rgb('6d7072'), .75); ch.mix((np.abs(np.sin(t * 6)) < .10) * m, rgb('8d9092'), .5); ch.mix(smooth(.10, .09, r), rgb('8b8e90'), .8)


def well(ch): ch.col[:] = rgb('b9bbb5'); detail(ch, [ring(q, -1, 2) for q in np.arange(9.7, 12.6, .36)], [np.array([(9.3, q), (12.7, q)]) for q in (.15, .30, .45)]); weather(ch, .6, .4); ch.mix(np.clip(ch.noise(.35, 2, 85), 0, 1) * .22, rgb('6b665c'))
def brakein(ch): ch.col[:] = rgb('c2c4be'); detail(ch, [ring(q, -1, 2) for q in np.arange(9.6, 12.6, .30)], [np.array([(9.3, q), (12.7, q)]) for q in (.12, .30, .45)]); weather(ch, .5, .3)
def wedge(ch): ch.col[:] = LIGHT; weather(ch, 1.4, 1.5); ch.mix(smooth(7.4, 8.6, ch.pos[..., 2]) * .35, rgb('3f4346'))


def pylon(ch): ch.col[:] = TANK; y, z = ch.pos[..., 1], ch.pos[..., 2]; detail(ch, [ring(q, -1, 3) for q in (10.75, 11.35, 12.35, 12.95)], [np.array([(10.0, .42), (13.9, .42)]), np.array([(10.0, 1.15), (13.9, 1.15)])]); ch.mix(ch.dots([(q, w) for q in (11.0, 11.7, 12.6) for w in (.30, 1.0)], .018), BLACK, .7); weather(ch, 1.3, 1.5)


def panel(ch, rear):
    """instrument panels: front with a screen as wide as the cockpit, rear with the same screen between two small ones"""
    ch.col[:] = rgb('26282b'); R = lambda x0, x1, y0, y1: np.array(rect(x0, x1, y0, y1)); G_, C, Y_, M = rgb('4fd07a'), rgb('55b7d8'), rgb('d9c25a'), rgb('c05bb8'); g = np.random.default_rng(5 + rear); ln = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a); H = float(ch.hi[1])
    def screen(x0, x1, y0, y1, bg='0a1119'): ch.mix(ch.poly([R(x0 - .014, x1 + .014, y0 - .014, y1 + .014)[:4]]), rgb('121315')); ch.mix(ch.dots([(x, y) for x in np.linspace(x0 + .012, x1 - .012, 12) for y in (y0 - .008, y1 + .008)], .003), rgb('85888b')); ch.mix(ch.poly([R(x0, x1, y0, y1)[:4]]), rgb(bg))
    w = .255 if not rear else .215; screen(-w, w, .035, .225); c = np.array([-.02, .13]); circ = lambda r, o=c: np.array([(o[0] + r * np.cos(t), o[1] + r * np.sin(t)) for t in np.linspace(0, 6.3, 40)]); ln([circ(r) for r in (.028, .052, .078)], .0018, C, .7); ln([np.array([(-.02, .13), (-.02, .215)]), np.array([(-.032, .115), (-.02, .14), (-.008, .115)])], .003, WHITE); ch.mix(ch.dots([(-.06, .19), (.03, .18), (.01, .205)], .005), rgb('d8503f')); ch.mix(ch.dots([(-.08, .09), (.035, .10)], .005), G_)
    x0 = w - .13; ch.mix(ch.poly([R(x0, w - .01, .135, .215)[:4]]), rgb('2a5d8c')); ch.mix(ch.poly([R(x0, w - .01, .045, .135)[:4]]), rgb('6b4a2a')); ln([np.array([(x0 + .03, .135), (x0 + .05, .135)]), np.array([(x0 + .07, .135), (x0 + .09, .135)])], .004, Y_); ln([np.array([(-w + .012, .05 + .021 * k), (-w + .012 + .10 * g.uniform(.4, 1), .05 + .021 * k)]) for k in range(8)], .004, G_, .8)
    if not rear: screen(-.095, .095, .245, .275, '0b1a12'); ln([np.array([(-.08, .252 + .011 * k), (-.08 + .15 * g.uniform(.5, 1), .252 + .011 * k)]) for k in range(2)], .004, G_)
    else: [screen(a, a + .10, .06, .17) for a in (-.365, .265)]; [ln([np.array([(a + .01, .075 + .018 * k), (a + .01 + .08 * g.uniform(.4, 1), .075 + .018 * k)]) for k in range(5)], .004, C, .8) for a in (-.365, .265)]
    ch.mix(ch.dots(np.stack([g.uniform(-.36, .36, 70), g.choice([g.uniform(.005, .018), g.uniform(H - .02, H - .008)], 70)], 1), .0045), rgb('9a9c9e'), .7); ch.mix(ch.dots([(-.31, .20), (.31, .20)], .024), rgb('0c0c0d')); ch.mix(ch.dots([(-.31, .255), (-.285, .255)], .007), rgb('b03328'))


COLOURS = dict(black='141517', cockpit='4a4e51', console='26282b', seat='2b2c2d', cushion='41443a', suit='5a6043', glove='50543f', helmet='8e9190', visor='15130f', mask='34373a', metal='6f6c68', light_l='c01818', light_r='14a048', light_w='e6e4d4', dark='303337', rail='8d9194', white='d6d6cf', probe='8f8c86', yellow='c29a22', harness='6a6b52', boot='1b1a19', skin='80868a', frame='7d8387', belly='7c8286', lens='1a2430', hook='3a3b3c', red='a01c1c', pod='1d1f21', podgrey='4e5357', tip='232527', rubber='1c1d1e', steel='777168')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n in ('front', 'top', 'back', 'nac', 'cft'): globals()[n](ch, side)
    elif n in ('under', 'belly', 'boom', 'keel', 'pod', 'ductin', 'fan', 'well', 'brakein', 'wedge', 'pylon'): globals()[n](ch)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('stabU', 'stabL'): stab(ch, n[-1] == 'U')
    elif n in ('finO', 'finI'): fin(ch, n[-1] == 'O', side)
    elif n in ('panelF', 'panelR'): panel(ch, n[-1] == 'R')
    elif n == 'sw': swatches(ch)
    elif n in ('dark', 'skin'): ch.col[:] = {'dark': rgb('26282a'), 'skin': LIGHT}[n]; ch.cov[:] = 1
    else: ch.col[:] = LIGHT


coat.setup(atlas={'body': ('front', 'top', 'back'), 'rear': ('nac', 'belly', 'under', 'cft', 'fin', 'boom', 'keel', 'pod'), 'wing': None}, dens=dict(ductin=.30, fan=.6, well=.45, brakein=.35, wedge=.5, sw=1.6, panelF=2., panelR=2., under=.7, keel=.6, pylon=.8, dark=.2, belly=.9, finI=.85, stabL=.8, wingL=.85), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS, gaps=GAPS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'f15_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
