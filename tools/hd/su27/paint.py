"""Su-27: the paint work (tools: kit/coat.py). Charcoal grey above and pale blue-grey below, the engine bays in bare metal, as worn by the Su-35S "02" of the
Russian Air Force on the picture this was made after: light radome, fin tips and strips along the fins, red number with a white edge, stars, flag on the rudders.
Places and colours were read off photographs (the camera of each worked out from known points of the airframe)."""
import os, hashlib
import numpy as np, cv2
import shape as S, airframe as A
from shape import smooth, lerp, ZD, ZH, ZN, ZT, NOZ
from kit import geom, coat
from kit.coat import BLACK, WHITE, T8, blend, bmap, decal, detail, gap, path, picture, rect, rgb, ring, rivet_rows, streaks, swatches, text, weather

DARK, FIN, LIGHT, RADOME = rgb('40464c'), rgb('363b41'), rgb('9aa9b1'), rgb('bfc0b4')
PALE = rgb('98978a')                                            # tips and strips of the fins, covers of antennas
METAL, WARM, BURNT, BLUED = rgb('9a9187'), rgb('9d8b74'), rgb('5a544f'), rgb('434752')
RED, PAPER, INK, STRIP = rgb('a8242c'), rgb('d6d7d2'), rgb('3f484f'), rgb('d08a3c')
SOOT, TEAL = rgb('1b1a19'), rgb('4d8584')
R1 = 2.70                                                       # rear edge of the radome
# How strongly things show (see rafale/paint.py): joints of the dark skin measured on the picture are 6-9 % darker than the paint beside them, on the light one 8-12 %.
# JOINTS: joints, small covers and rivets, BOLTS: rows of screws, PRINT: stencils
JOINTS, BOLTS, PRINT = .30, .45, .62

# ---------------------------------------------------------------- places on the charts
CH = None                     # the chart that is being painted


def feat(z):
    """features of the section at z for the chart that is being painted"""
    r = round(float(z) / .02) * .02; n = CH.name; a, b = (.004, 7.276) if n.startswith('front') else (ZN + .004, S.ZE - .004) if n == 'sting' else (ZD + .004, ZN - .004) if n == 'nac' else (7.284, ZN - .004)
    for e in (S.ZWS, S.ZG0, S.ZG1, S.ZW, ZD, ZH, ZT): r = min(r, e - .004) if z <= e else max(r, e + .004)
    return bmap(min(max(r, a), b))[2]


def find(z, ax, q, a, b):
    """Chart.find between two columns of pixels; a point beyond the chart's end counts as one at its end, so that lines may run across the border of two charts"""
    c = min(max((z - CH.lo[0]) * CH.s, .5), (CH.hi[0] - CH.lo[0]) * CH.s - .5); i = np.floor(c - .5) + .5; u, v = [CH.find(CH.lo[0] + k / CH.s, ax, q, a, b) for k in (i, i + 1)]; return u + (v - u) * (c - i) if abs(u - v) < .1 else (u if c - i < .5 else v)


# nose and cockpit: upwards from the edge of the strakes (or the widest place)
def v_side(z, y): f = feat(z); g = f['G'] if S.ZG0 < z < S.ZG1 else 0; return find(z, 1, y, f['E'] - g, 0.) if y >= float(S._t['yw'](z)) else find(z, 1, y, 0., f['E'] - f['B'])          # by height
def v_nose(z, x): f = feat(z); return find(z, 0, x, f['E'] - (f['G'] if S.ZG0 < z < S.ZG1 else 0), 0.)                 # from above
def v_low(z, x): f = feat(z); return find(z, 0, x, f['E'] - f['B'], 0.)                           # from below
def v_gl(z, d): f = feat(z); return f['E'] - f['G'] - d                                            # d below the edge of the glass
# back: from the centre line outwards
def v_top(z, x): return find(z, 0, x, 0., feat(z)['E'])
def v_hump(z, y): f = feat(z); return find(z, 1, y, 0., f['H'])                                    # side of the hump, by height
# underside: from the edge inwards
def v_un(z, x): f = feat(z); return find(z, 0, x, 0., (f['C'] if z > ZD else f['B']) - f['E2'])
# engine bay: from its outer lower corner, the outer wall negative
def v_out(z, y): return find(z, 1, y, CH.lo[1], .02)                                               # outer wall, by height
def v_bot(z, x): return find(z, 0, x, 0., .80)                                                     # from below
def v_in(z, y): f = feat(z); return find(z, 1, y, f['M'] - f['N'], CH.hi[1])                       # inner wall, by height
# sting: from the top round to the bottom
def v_st(z, x): f = feat(z); return find(z, 0, x, 0., f['E'])
def v_sb(z, x): f = feat(z); return find(z, 0, x, f['B'], f['E'])
def over(fn, d): return lambda z, x: fn(z, x) + (d if x == 0 else 0)          # what reaches the centre line goes on beyond it, so that no seam shows
v_nose0, v_low0, v_top0, v_un0, v_st0, v_sb0 = over(v_nose, .05), over(v_low, -.05), over(v_top, -.05), over(v_un, .05), over(v_st, -.05), over(v_sb, .05)


def closed(P): P = np.asarray(P, float); return np.concatenate([P, P[:1]])
def F(*q): return np.array(q, float)
def circle(z, v, r, n=33): t = np.linspace(0, 2 * np.pi, n); return np.stack([z + r * np.cos(t), v + r * np.sin(t)], 1)
def bx(fn, a, b, c, d): return path(fn, closed([(a, c), (b, c), (b, d), (a, d)]))
def quad(fn, *P): return np.array([(z, fn(z, q)) for z, q in P])
def box4(fn, a, b, c, d): return quad(fn, (a, c), (b, c), (b, d), (a, d))
def bar(ch, a, b, w, c, k=1.): a, b = np.asarray(a, float), np.asarray(b, float); t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]]) * w / 2; ch.mix(ch.poly([np.array([a - n, b - n, b + n, a + n])]), c, k)          # with square ends
def oval(fn, z, v, a, b, n=28): return np.array([(z + a * np.cos(t), fn(z + a * np.cos(t), max(v + b * np.sin(t), 0))) for t in np.linspace(0, 2 * np.pi, n)])


# ---------------------------------------------------------------- wear
def wear(ch, joints=(), amount=1., fade=.22):
    """uneven sheen, touched-up places, dirt along the joints and oily stains. It fades out towards the edges of the chart, so that charts of the same colour meet in the same tone"""
    old = ch.col.copy(); g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); area = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(area * 1.6)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.05, .28), g.uniform(.04, .14); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.015, .015, (4, 2)); f += ch.poly([q], .006).astype(np.float32) / 255 * float(g.choice([-.050, -.032, .036, .060]))
    ch.mul(f + .036 * ch.noise(.30, 1.5, 72) + .020 * ch.noise(.07, 2., 73))
    if len(joints): m = cv2.GaussianBlur(ch.lines(joints, .028), (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.2, 2, 31), 0, 1); ch.mix(m * .10 * amount, rgb('26272a'))
    d = np.clip(ch.noise(.055, 9, 32) * .75 + ch.noise(.016, 3, 34) * .45 - .55, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .25, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .22 * amount, rgb('3a3733')); weather(ch, 1.2 * amount, .7 * amount)
    e = smooth(.0, fade, cv2.distanceTransform(ch.cov, cv2.DIST_L2, 5) / ch.s).astype(np.float32); ch.col[:] = old + (ch.col - old) * e[..., None]


def label(ch, t, z, y, w, s, col=PAPER, axis=1, rot=0, a=.55, h=40): im, r = text(t, col, h=h); decal(ch, im, z, y, w, w / r, s, axis, rot, a * PRINT)
def half(ch): return 1 if ch.name.endswith('_R') else -1          # sign of x on the chart: those that both halves of the aircraft share show the left one
def bolts(ch, L, step=.05, r=.0032, a=.45, off=.012): ch.mix(ch.dots(rivet_rows([np.asarray(q) for q in L], step, off), r), BLACK, a * BOLTS)
def studs(ch, L, r=.0058, a=.50, c=PAPER): ch.mix(ch.dots(L, r), c, a)
def louvre(ch, q, n, along=False, c='6b7278', edge=PAPER, a=.35):
    """dark opening with slats, q: corners; along: the slats run along the chart's first axis"""
    q = np.asarray(q)[:4]; ch.mix(ch.poly([q]), rgb('15171a'), .96); t = (np.arange(n) + .5) / n; p = q if not along else q[[1, 2, 3, 0]]; ch.mix(ch.lines([np.array([p[0] + (p[1] - p[0]) * k, p[3] + (p[2] - p[3]) * k]) for k in t], .008), rgb(c), .85); ch.mix(ch.lines([closed(q)], .010), edge, a)


def tiles(ch, m, turn, a, b, cols, seed, k=1.):
    """a patchwork of sheets of metal which the heat has coloured differently, turned by an angle: strips about b wide, cut into tiles about a long; m: where (0-1), cols: [(colour, weight), ...]"""
    z, y = grid(ch); c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); u, v = z * c + y * s, y * c - z * s; g = np.random.default_rng(seed); n = 900; V = v.min() - .1 + np.cumsum(b * g.uniform(.6, 1.4, n)); j = np.searchsorted(V, v); e = np.minimum(V[np.minimum(j, n - 1)] - v, v - V[np.maximum(j - 1, 0)]); w0 = np.clip((v - V[np.maximum(j - 1, 0)]) / np.maximum(V[np.minimum(j, n - 1)] - V[np.maximum(j - 1, 0)], 1e-3), 0, 1); p = np.array([q[1] for q in cols]); C = np.array([rgb(q[0]) for q in cols]); C = lerp((C * (p / p.sum())[:, None]).sum(0), C, .45); q = np.zeros(ch.col.shape, np.float32); f = np.zeros(z.shape, np.float32)
    for r in range(j.min(), j.max() + 1):
        w = j == r; U = u.min() - .5 + np.cumsum(a * g.choice([.5, .8, 1.3, 2.2, 3.6], 400)); i = np.searchsorted(U, u[w]); T = C[g.choice(len(cols), 402, p=p / p.sum())] * g.uniform(.92, 1.08, (402, 1)); q[w] = T[i]; f[w] = np.minimum(e[w], np.minimum(U[np.minimum(i, 399)] - u[w], u[w] - U[np.maximum(i - 1, 0)]))
    q = q * (.80 + .46 * w0 ** 1.6)[..., None].astype(np.float32); q = blend(q, q * np.array([.90, .92, 1.16], np.float32), smooth(.55, .0, w0).astype(np.float32))          # every strip is darker and bluer along one edge
    q *= (1 + .09 * ch.noise(.05, 1.5, seed) + .13 * ch.noise(.22, 1, seed + 1))[..., None].astype(np.float32); q *= (1 - .22 * k * smooth(.0055, .001, f))[..., None].astype(np.float32); ch.col[:] = blend(ch.col, q, m)


def grid(ch):
    """chart coordinates of every pixel"""
    h, w = ch.cov.shape; return ch.lo[0] + (np.arange(w) + .5 - 3.5 * coat.SS)[None] / ch.s + np.zeros((h, 1)), ch.lo[1] + (np.arange(h) + .5 - 3.5 * coat.SS)[:, None] / ch.s + np.zeros((1, w))


def bare(ch, m, rings, along, seed=0):
    """bare sheets round the engines: panels between rings (z) and lengthwise joints, each of another tone, warm from the heat, darker towards the nozzle; m: where (0-1)"""
    z, v = grid(ch); g = np.random.default_rng(40 + seed); i, j = np.searchsorted(rings, z), np.searchsorted(along, v) if len(along) else np.zeros(z.shape, int); T = g.uniform(-1, 1, (len(rings) + 1, len(along) + 1))[i, j].astype(np.float32); n1, n2, n3 = ch.noise(.25, 1.5, 52 + seed), ch.noise(.020, 12, 51 + seed), ch.noise(.07, 7, 53 + seed)
    c = np.broadcast_to(METAL, ch.col.shape).copy(); c = blend(c, WARM, np.clip(.30 + .45 * T + .30 * n1, 0, 1) * .85); c = blend(c, rgb('6e665e'), np.clip(-.35 * T + .35 * n1 + .25 * n3 - .05, 0, 1) * .8); c *= (1 + .10 * T + .05 * n2 + .05 * n3)[..., None].astype(np.float32); h = smooth(17.1, 18.5, z + .25 * n1); c = blend(c, BURNT, h * .72); c = blend(c, BLUED, np.clip(h * (.35 + .5 * n1), 0, 1) * .6); ch.col[:] = blend(ch.col, c.astype(np.float32), m)


# ---------------------------------------------------------------- pictures
def star(n=420):
    """red star with a white and a thin red edge"""
    def dr(d, k):
        c = n * k / 2; P = lambda R: [(c + R * (1 if j % 2 == 0 else .382) * np.sin(np.pi * j / 5), c * 1.05 - R * (1 if j % 2 == 0 else .382) * np.cos(np.pi * j / 5)) for j in range(10)]
        for r, q in ((1., RED), (.93, PAPER), (.70, RED)): d.polygon(P(c * r), fill=T8(q))
    return picture(n, n, dr, 3)


NUM = {'0': ([(.22, 0), (.78, 0), (1, .16), (1, .84), (.78, 1), (.22, 1), (0, .84), (0, .16)], True), '2': ([(0, .74), (0, .86), (.20, 1), (.80, 1), (1, .85), (1, .62), (.06, .10), (0, 0), (1.02, 0)], False)}


def number(t, px=300, w=.54, stroke=.18, gap_=.58, rim=.042):
    """number in red strokes with chamfered corners and a thin light edge"""
    m = stroke / 2 + rim; W = px * (len(t) * w + (len(t) - 1) * gap_ + 2 * m); H = px * (1 + 2 * m)
    def dr(d, k):
        for q, c in ((stroke + 2 * rim, rgb('d9c9c4')), (stroke, RED)):
            for i, a in enumerate(t):
                P, shut = NUM[a]; L = [((m + i * (w + gap_) + u * w) * px * k, (m + 1 - v) * px * k) for u, v in P]; d.line(L + L[:2] if shut else L, fill=T8(c), width=int(q * px * k), joint='curve')
                if not shut:          # square ends
                    for (x0, y0), (x1, y1) in ((L[1], L[0]), (L[-2], L[-1])): u = np.array([x1 - x0, y1 - y0]); u /= np.hypot(*u); e = np.array([x1, y1]) + u * rim * px * k * (c is not RED); d.line([(x0, y0), tuple(e)], fill=T8(c), width=int(q * px * k))
    return picture(int(W), int(H), dr, 3), W / H


def sign(n=300):
    """sign on the strake: a red bar in a white frame"""
    def dr(d, k): q = n * k / 100; d.polygon([(0, 22 * q), (18 * q, 4 * q), (82 * q, 4 * q), (100 * q, 22 * q), (82 * q, 40 * q), (18 * q, 40 * q)], fill=T8(PAPER)); d.polygon([(12 * q, 22 * q), (24 * q, 12 * q), (76 * q, 12 * q), (88 * q, 22 * q), (76 * q, 32 * q), (24 * q, 32 * q)], fill=T8(RED)); d.rectangle([32 * q, 19 * q, 68 * q, 25 * q], fill=T8(PAPER))
    return picture(n, int(n * .44), dr, 3)


def triangle(n=220):
    """red triangle: ejection seat"""
    def dr(d, k): q = n * k / 100; d.polygon([(2 * q, 5 * q), (98 * q, 5 * q), (50 * q, 94 * q)], fill=T8(RED)); d.polygon([(20 * q, 15 * q), (80 * q, 15 * q), (50 * q, 70 * q)], fill=T8(PAPER)); d.polygon([(30 * q, 21 * q), (70 * q, 21 * q), (50 * q, 58 * q)], fill=T8(RED))
    return picture(n, n, dr, 3)


def put(ch, im, z, y, h, s, a=.95, facing=.3, rot=0, axis=1): im, r = im; decal(ch, im, z, y, h * r, h, s, axis, rot, a, facing)
def frame_(ch, q, c=PAPER, a=.55, w=.009, fill=None): (ch.mix(ch.poly([q]), fill, .95) if fill is not None else None); ch.mix(ch.lines([q], w), c, a)


# ---------------------------------------------------------------- nose and cockpit
def front(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; zc, v = grid(ch); ch.col[:] = DARK
    P = lambda *p: path(v_side, p); N = lambda *p: path(v_nose0, p); B = lambda *p: path(v_low0, p); V = lambda q, a, b: P((q, a), (q, b)); hoop = lambda q: np.array([(q, ch.lo[1]), (q, ch.hi[1])]); f0 = np.arange(3.46, S.ZG1 - .01, .04)
    line = np.interp(zc, [2.70, 3.0, 3.41, 3.9, 4.5, 7.28], [-.150, -.115, -.070, -.030, -.014, -.012]); low = smooth(line + .006, line - .006, v); ch.mix(low, LIGHT)
    nw = [B((5.40, .0), (5.40, .255), (7.26, .255)), B((5.98, .0), (5.98, .255)), np.array([(7.0, v_low(7.0, .255)), (7.276, v_low(7.27, .255))])]          # doors of the nose wheel
    fr = np.array([(q, v_gl(q, .075)) for q in f0]); back = np.array([(q, v_gl(q, .075)) for q in f0[-1:]] + [(6.50, ch.hi[1])]); bay = [V(4.02, 1.02, .52), P((2.98, .16), (2.98, .92)), P((2.98, .92), (4.60, .93)), V(4.60, 1.02, .52), P((4.60, .93), (6.6, .98)), V(5.46, 1.18, .56), V(6.16, 1.0, .54)]
    maj = [*bay, V(6.86, 1.30, .50), P((2.98, .30), (3.6, .43)), *nw[:1], hoop(2.98), B((2.98, .30), (5.40, .335), (7.26, .42)), B((4.02, .0), (4.02, .55)), B((6.86, .26), (6.86, .95)), N((6.86, .30), (6.86, .62)), N((6.62, .0), (6.62, .30))]
    mnr = [P((3.10, .55), (3.10, .82), (3.62, .84), (3.62, .55), (3.10, .55)), P((4.72, .60), (4.72, .88), (5.30, .89), (5.30, .60), (4.72, .60)), P((5.62, .62), (5.62, .92), (6.05, .93), (6.05, .62), (5.62, .62)), P((6.30, 1.02), (6.30, 1.25), (6.72, 1.30), (6.72, 1.02), (6.30, 1.02)), B((3.20, .0), (3.20, .30)), B((4.6, .0), (4.6, .32)), B((4.9, .36), (4.9, .70), (5.30, .72), (5.30, .36)), B((6.1, .44), (6.1, .86), (6.7, .90)), circle(3.30, v_low(3.30, .34), .080), circle(4.44, v_low(4.44, .30), .075), B((3.55, .12), (3.95, .12)), N((3.05, .0), (3.05, .50))]
    st = [np.array([(1.55, ch.lo[1]), (1.55, ch.hi[1])]), *[P((.45, a), (R1, b)) for a, b in ((.20, .74), (-.02, .14))], N((.6, .0), (R1, .0))]; ch.mix(smooth(R1 + .0015, R1 - .0015, zc), RADOME); ch.mix(ch.lines(st, .004) * (zc < R1), BLACK, .06)
    ch.mix(smooth(R1, R1 + .004, zc) * smooth(R1 + .125, R1 + .118, zc) * (1 - low), rgb('2c3138'), .75)          # ring behind the radome
    detail(ch, maj, mnr, [*bay, maj[10], maj[13]], (), [(q, v_side(q, w)) for q, w in ((3.36, .32), (3.8, .74), (4.3, .60), (5.05, .74), (5.80, .74), (6.5, .72), (6.95, 1.12), (4.86, 1.05), (3.86, .40))], [mnr[0], mnr[1], mnr[2], P((3.0, .18), (3.0, .90), (3.99, .90), (3.99, .48)), P((4.62, .55), (4.62, .90), (5.44, .92), (5.44, .58)), P((5.48, .58), (5.48, .93), (6.14, .96), (6.14, .56)), nw[0]])
    gap(ch, [hoop(R1)], .0050, .42); bolts(ch, [hoop(R1 + .045)], .05, .0036, .5, 0.); gap(ch, nw, .0055, .40); ch.mix(ch.lines(nw, .026), rgb('4c5257'), .10); gap(ch, [fr], .0050, .30)
    ch.mix(ch.lines([np.array([(q, v_gl(q, .004)) for q in f0])], .014), rgb('141517'), .85)                                                     # seal of the glass
    # openings: vents on the nose and the strake, slits below
    louvre(ch, quad(v_low, (3.16, .52), (3.66, .545), (3.66, .625), (3.16, .60)), 3, True, edge=rgb('4d565c')); [ch.mix(ch.poly([q]), rgb('17181a'), .93) for q in (closed([(4.58 + a, v_low(4.58, .30) + b) for a, b in ((-.055, 0), (0, .055), (.055, 0), (0, -.055))]), closed([(5.24 + a, v_low(5.24, .36) + b) for a, b in ((-.05, 0), (0, .05), (.05, 0), (0, -.05))]))]
    for q, w, a, b in ((7.18, .90, .038, .070), (7.02, .885, .030, .062)): ch.mix(ch.poly([oval(v_nose, q, w, a + .012, b + .012)]), PALE, .30); ch.mix(ch.poly([oval(v_nose, q, w, a, b)]), rgb('121315'), .96)
    # bare sheets round the muzzle of the gun, right side only
    if side == 'R':
        q = np.concatenate([P((7.05, .80), (6.23, .69), (4.81, .575)), P((4.81, .575), (4.81, .485)), np.array([(4.81, .004), (7.05, .004)]), P((7.05, .50), (7.05, .80))]); m = ch.poly([q]).astype(np.float32) / 255; c = np.broadcast_to(rgb('b3a893'), ch.col.shape).copy(); c *= (1 + .05 * ch.noise(.10, 3, 11) + .04 * ch.noise(.02, 9, 12))[..., None]; c = blend(c, rgb('77706a'), smooth(6.35, 7.0, zc) * np.clip(.45 + ch.noise(.09, 5, 13) * .6, 0, 1) * .75); ch.col[:] = blend(ch.col, c.astype(np.float32), m); k = [V(5.55, .62, .50), V(6.30, .69, .50)]; ch.mix(ch.lines(k, .004), BLACK, .28); bolts(ch, [q, *k], .05, .0036, .8); ch.mix(ch.lines([q], .0045), BLACK, .30)
    # number, light covers of antennas, signs, stencils
    put(ch, number('02'), 4.360, .795, .550, s, .97, .10); ch.mix(ch.poly([oval(v_side, 3.22, .52, .095, .062)]), PALE * 1.12, .95); ch.mix(ch.lines([oval(v_side, 3.22, .52, .095, .062)], .006), BLACK, .25); ch.mix(ch.dots([(3.44, v_side(3.44, .535)), (2.92, v_side(2.92, .62)), (2.92, v_side(2.92, .50))], .026), PALE, .75)
    q = P((6.05, 1.085), (6.27, 1.10), (6.27, 1.185), (6.05, 1.170), (6.05, 1.085)); frame_(ch, q, PALE * 1.15, .95, .022, rgb('2a2e32'))          # framed window under the canopy's end
    old = ch.col.copy(); put(ch, (sign(), 1 / .44), 6.98, -.955 * s, .13, 1, .92, .2, 90 - 90 * s, 0); ch.col[:] = np.where((v > 0)[..., None], ch.col, old)
    decal(ch, triangle(), 5.02, 1.135, .155, .155, s, a=.92, facing=.12); label(ch, 'ОПАСНО', 5.02, 1.030, .20, s, rgb('c0504c'), a=.9); label(ch, 'КАТАПУЛЬТА', 5.02, .995, .24, s, rgb('c0504c'), a=.8)
    for t, a, b, w in (('НЕ СТАНОВИТЬСЯ', 5.80, .965, .26), ('НЕ КРАСИТЬ', 3.56, .665, .18), ('КИСЛОРОД', 5.02, .640, .17), ('ФОНАРЬ  ОТКРЫТЬ', 4.10, 1.120, .22), ('РЭО', 3.34, .865, .09), ('ЗАЗЕМЛЕНИЕ', 6.42, .640, .18), ('ТРАП', 4.72, .955, .10), ('НЕ ТРОГАТЬ', 6.30, .905, .16)): label(ch, t, a, b, w, s)
    for t, a, b, w in (('СТВОРКА ШАССИ', 6.35, .32, .24), ('НЕ КРАСИТЬ', 3.92, .38, .17), ('БУКСИРОВКА', 5.12, .14, .20), ('СЛИВ', 4.70, .44, .08)): im, r = text(t, INK, h=40); decal(ch, im, a, b if s < 0 else -b, w, w / r, -1, 0, 0, .6, .25)
    a, b = (5.26, v_side(5.26, 1.0)), (5.56, v_side(5.56, 1.015)); bar(ch, a, b, .058, rgb('24272a'), .7); bar(ch, a, b, .034, STRIP, .92)          # formation light
    studs(ch, [(a, v_side(a, b)) for a, b in ((3.12, .74), (3.52, .74), (4.78, .82), (5.24, .82), (5.68, .86), (6.00, .86), (6.40, 1.18), (3.74, .56), (6.64, .60), (2.90, .92))])
    # wear
    k = zc > R1 + .002; old = ch.col.copy(); wear(ch, maj); ch.col[:] = np.where(k[..., None], ch.col, old + (ch.col - old) * .45); streaks(ch, np.where(v > 0, 4.61, 99), .5); m = smooth(-.10, -.40, v) * smooth(3.2, 4.4, zc) * np.clip(.15 + ch.noise(.07, 10, 79) * .7, 0, 1); ch.mix(m * .30, rgb('5a5c5b')); ch.mix(smooth(.05, .008, zc) * .5, rgb('6b6a64')); ch.mix(np.exp(-zc / .6) * np.clip(ch.noise(.018, 1.2, 80) - .5, 0, 1) * .35, rgb('77766f'))
    e = np.exp(-(v / .012) ** 2) * (zc > 3.6) * np.clip(.35 + ch.noise(.05, 6, 81) * .5, 0, 1); ch.mix(e * .40, rgb('8a9298'))          # worn edge of the strake


# ---------------------------------------------------------------- back: hump with the air brake, deck, upper side of the engine bays and the booms
def top(ch, side):
    s = 1 if side == 'L' else -1; x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; z, t = grid(ch); ch.col[:] = DARK; T = lambda *p: path(v_top0, p); H = lambda *p: path(v_hump, p); edge = np.interp(z[0], np.arange(7.3, ZN, .1), [feat(q)['E'] for q in np.arange(7.3, ZN, .1)])[None]
    # bare metal over the engines: a slightly slanted front edge, between shelf and boom
    zi = np.arange(15.6, ZN, .1); a0, a1 = [np.interp(z[0], zi, [v_top(q, w) for q in zi])[None] for w in (.60, 1.795)]; rings = [16.22, 16.60, 16.98, 17.36, 17.80, 18.20, 18.52]; lng = [float(v_top(17., w)) for w in (.86, 1.17, 1.48)]; mb = smooth(15.940, 15.952, z + .10 * (x - 1.17)) * smooth(a0 - .003, a0 + .003, t) * smooth(a1 + .003, a1 - .003, t); bare(ch, mb, rings, lng, 1 + (s > 0)); arc = lambda q, a=.60, b=1.795: np.array([(q, v_top(q, w)) for w in np.linspace(a, b, 15)]); fe = np.array([(15.946 - .10 * (w - 1.17), v_top(15.95, w)) for w in np.linspace(.60, 1.795, 15)])
    # joints: across, along the hump, on the deck and the engine bays
    b0, b1 = A.BRAKE; vb = lambda q: float(np.interp(q, zb, tb)); zb = np.arange(b0, b1 + .05, .1); tb = [feat(q)['A'] for q in zb]; brk = [np.array([(q, vb(q)) for q in zb]), np.array([(b0, -.05), (b0, vb(b0))]), np.array([(b1, -.05), (b1, vb(b1))])]
    foot = [np.array([(q, feat(q)['H'] - .02) for q in np.arange(7.3, 14.3, .1)])]; cross = [T((q, .0 if not b0 < q < b1 else .62), (q, w)) for q, w in ((8.06, 1.32), (8.86, 1.56), (10.46, 2.02), (13.20, 2.18), (14.72, 2.18), (15.30, 2.18))] + [T((q, .66), (q, 2.17)) for q in (11.36, 12.26)]; length_ = [T((7.29, .70), (8.86, .80), (10.46, .98), (14.72, .98)), T((8.86, 1.18), (10.46, 1.54), (15.94, 1.58)), T((14.72, .56), (18.74, .56)), T((10.46, 2.02), (15.70, 2.14))]
    maj = [*foot, *cross, *length_]; hood = oval(v_top, 15.32, 1.17, .56, .44); mnr = [hood, bx(v_top, 11.12, 11.60, 1.12, 1.48), bx(v_top, 12.44, 12.94, 1.10, 1.50), bx(v_top, 13.44, 14.10, 1.06, 1.48), bx(v_top, 12.42, 13.02, 1.66, 2.04), bx(v_top, 10.60, 11.20, 1.62, 1.96), bx(v_top, 7.52, 7.98, .74, 1.08), T((12.62, .0), (12.62, .34)), T((13.36, .0), (13.36, .34)), T((14.0, .0), (14.0, .30)), *[oval(v_top, q, w, .075, .075) for q, w in ((9.6, 1.22), (10.1, 1.30), (13.62, 1.80), (14.36, 1.78), (12.1, 1.30))], T((9.2, .62), (9.2, 1.56)), T((16.4, 1.86), (16.4, 2.20)), T((17.6, 1.86), (17.6, 2.20))]
    detail(ch, maj, mnr, [*cross, *length_], (), [(q, v_top(q, w)) for q, w in ((8.4, 1.12), (9.4, 1.34), (10.9, 1.30), (12.0, 1.80), (13.0, .80), (14.4, 1.34), (15.1, 1.90), (17.0, .46))], [*mnr[1:7], T((7.32, .72), (7.32, 1.18), (8.04, 1.30), (8.04, .76)), T((8.10, .78), (8.10, 1.32), (8.82, 1.50), (8.82, .82)), T((10.5, 1.0), (10.5, 1.52), (11.34, 1.52), (11.34, 1.0)), T((11.40, 1.0), (11.40, 1.52), (12.22, 1.52), (12.22, 1.0)), T((13.24, 1.0), (13.24, 1.54), (14.68, 1.54), (14.68, 1.0)), hood])
    ch.mix(ch.lines([arc(q) for q in rings[:-1]], .0052), BLACK, .32); ch.mix(ch.lines([np.array([(q, v_top(q, w)) for q in np.arange(15.98, 18.5, .1)]) for w in (.86, 1.17, 1.48)], .0042), BLACK, .22); bolts(ch, [arc(q) for q in rings], .036, .0036, .8, .014); ch.mix(ch.lines([fe, arc(18.52)], .007), BLACK, .55); bolts(ch, [fe + [.022, 0]], .036, .0040, .9, 0.)
    gap(ch, brk, .0060, .38); bolts(ch, [q + [0, .02] for q in brk[:1]], .06, .0032, .5, 0.)
    # openings: louvres in the strake, over the engine bays
    for q, w, a, b in ((8.64, .96, .085, .085), (8.22, .94, .080, .080)): louvre(ch, box4(v_top, q - a, q + a, w - b, w + b), 4, edge=PALE, a=.55)
    for q, w, a, b in ((7.86, .94, .026, .062), (7.70, .93, .026, .062), (7.54, .91, .040, .070)): ch.mix(ch.poly([oval(v_top, q, w, a + .012, b + .012)]), PALE, .30); ch.mix(ch.poly([oval(v_top, q, w, a, b)]), rgb('121315'), .96)
    louvre(ch, box4(v_top, 8.55, 8.81, 1.235, 1.475), 5, edge=PALE, a=.35); louvre(ch, box4(v_top, 14.80, 15.0, 1.07, 1.27), 4, a=.20)
    # light covers of antennas (one across the middle, one beside it), framed window, patch at the edge, light rectangles on the shelves
    big = oval(v_top0, 12.99, 0, .36, .235 if side == 'R' else .165); ch.mix(ch.poly([np.concatenate([[(12.60, -.05)], big[:15], [(13.38, -.05)]])]), PALE * 1.10, .96); ch.mix(ch.lines([big[:15]], .006), BLACK, .30)
    if side == 'R': q = oval(v_top, 8.46, .150, .17, .085); ch.mix(ch.poly([q]), PALE * 1.10, .95); ch.mix(ch.lines([q], .006), BLACK, .28)
    frame_(ch, bx(v_top, 7.60, 7.90, .375, .455), PALE * 1.15, .95, .020, rgb('2a2e32')); [bar(ch, (q, v_top(q, a)), (q + .05, v_top(q + .05, b)), .028, PALE, .85) for q, a, b in ((9.71, .10, .16), (9.15, .10, .18), (8.82, .10, .18), (7.44, .10, .17), (11.5, .28, .36))]
    ch.mix(ch.poly([np.array([(9.02, float(edge[0, np.argmin(np.abs(z[0] - 9.02))]) - .012), (9.02, v_top(9.02, 1.36)), (9.24, v_top(9.24, 1.46)), (9.46, float(edge[0, np.argmin(np.abs(z[0] - 9.46))]) - .012)])]), PALE, .90)
    for a, b in ((15.70, 16.14), (16.24, 16.68)): q = bx(v_top, a, b, .385, .545); ch.mix(ch.poly([q]), rgb('767c80'), .90); ch.mix(ch.lines([q], .005), BLACK, .35); bolts(ch, [q], .04, .0034, .8, -.012)
    # red lines of the places where nobody may step, stencils
    lim = [T((10.62, 1.02), (12.18, 1.02)), T((12.18, 1.02), (12.18, 1.94)), T((10.62, 1.94), (12.18, 1.94)), T((10.62, 1.02), (10.62, 1.94))]; ch.mix(ch.lines(lim, .012), RED, .50)
    for u, a, b, w in (('НЕ СТАНОВИТЬСЯ', 10.90, 1.55, .34), ('НЕ СТАНОВИТЬСЯ', 13.80, 1.70, .34), ('ТОПЛИВО', 11.36, 1.30, .18), ('ТОПЛИВО', 12.70, 1.30, .18), ('МАСЛО', 13.76, 1.26, .13), ('ДВИГАТЕЛЬ', 15.10, 1.52, .22), ('ТОРМОЗНОЙ ЩИТОК', 11.60, .30, .30), ('СПАРКА', 8.36, 1.18, .12), ('ПОДЪЕМ', 9.62, 1.36, .13), ('ПОДЪЕМ', 14.36, 1.92, .13)): label(ch, u, a, -s * b, w, 1, PAPER, 0, 90 - 90 * s, .60)
    label(ch, 'ОПАСНО  СТРУЯ', 15.62, -s * 1.17, .34, 1, rgb('c0504c'), 0, 90 - 90 * s, .85); studs(ch, [(q, v_top(q, w)) for q, w in ((7.6, 1.0), (8.3, .80), (9.0, 1.10), (10.2, 1.20), (11.0, 1.08), (11.9, 1.44), (12.6, 1.80), (13.4, 1.30), (14.5, 1.12), (14.5, 1.84), (15.5, 1.96), (16.9, 2.02), (17.9, 2.02))])
    # wear: brown stains behind the bare metal's front edge, soot towards the nozzles, dirt in the hollows
    wear(ch, maj, 1., .16); streaks(ch, np.where((x > .62) & (x < 1.75), 15.96, 99), .8); streaks(ch, np.where((x > .7) & (x < 1.6), 14.74, 99), .6); m = smooth(16.6, 18.6, z) * np.clip(.25 + ch.noise(.06, 7, 76) * .6, 0, 1) * (x > .2); ch.mix(m * .40, rgb('2c2825')); ch.mix(smooth(18.45, 18.74, z) * mb * np.clip(.4 + ch.noise(.04, 3, 78) * .5, 0, 1) * .6, SOOT)
    e = np.exp(-((t - edge) / .012) ** 2) * (z < 10.5) * np.clip(.35 + ch.noise(.05, 6, 81) * .5, 0, 1); ch.mix(e * .40, rgb('8a9298'))


# ---------------------------------------------------------------- underside
def under(ch):
    """strakes, wing roots with the doors of the main wheels, booms; in front of ZD as far as the centre line"""
    x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; z, v = grid(ch); ch.col[:] = LIGHT; ch.mix(smooth(.014, .008, v) * (z < 10.5), DARK, .95); U = lambda *p: path(v_un0, p); s = -1
    nw = [np.array([(7.284, v_un(7.29, .255)), (7.44, v_un(7.44, .255))]), U((7.44, .255), (7.86, .255)), U((7.86, .0), (7.86, .255)), U((7.44, .0), (7.44, .255))]; door = [bx(v_un, 10.72, 12.16, 1.62, 2.04), bx(v_un, 12.18, 13.30, 1.60, 2.10)]
    maj = [U((8.30, .0), (8.30, 1.40)), U((9.16, .0), (9.16, 1.68)), U((9.90, .0), (9.90, .56)), U((7.29, .42), (8.30, .46), (10.5, .50)), *[U((q, 1.66), (q, 2.18)) for q in (13.90, 14.72)], U((8.30, .92), (9.16, 1.06), (9.9, 1.50)), *[U((q, 1.90), (q, 2.20)) for q in (15.9, 16.7, 17.6)]]; mnr = [bx(v_un, 8.44, 8.92, .56, .84), bx(v_un, 7.62, 8.12, .52, .90), bx(v_un, 9.36, 9.80, .10, .40), bx(v_un, 14.0, 14.5, 1.80, 2.08), bx(v_un, 16.0, 16.5, 1.96, 2.12), oval(v_un, 8.70, 1.16, .085, .085), oval(v_un, 9.50, 1.42, .085, .085), U((8.60, .0), (8.60, .42))]
    detail(ch, maj, mnr, maj, (), [(q, v_un(q, w)) for q, w in ((7.6, .32), (8.1, .20), (8.9, .30), (9.6, .70), (13.6, 1.84), (15.2, 1.92))], [*door, *mnr[:5]]); gap(ch, [*nw, *door], .0058, .42); ch.mix(ch.lines([*nw, *door], .028), rgb('4c5257'), .10); bolts(ch, door, .05, .0036, .6, .020)
    louvre(ch, box4(v_un, 9.52, 9.86, .66, .86), 6, edge=rgb('4d565c')); ch.mix(ch.dots([(8.02, v_un(8.02, .40)), (9.96, v_un(9.96, .30)), (13.52, v_un(13.52, 1.90))], .024), rgb('17181a'), .92)
    q = oval(v_un, 8.05, 0.62, .13, .055); ch.mix(ch.poly([q]), rgb('c9cbc6'), .85)
    for t, a, b, w in (('СТВОРКА ШАССИ', 11.4, 1.84, .30), ('НЕ КРАСИТЬ', 8.66, .70, .20), ('ДОМКРАТ', 14.66, 1.94, .16), ('СЛИВ', 9.5, .30, .10)): label(ch, t, a, half(ch) * b, w, -1, INK, 0, 0, .9)
    studs(ch, [(q, v_un(q, w)) for q, w in ((7.8, .70), (8.5, 1.24), (9.3, 1.20), (12.9, 1.72), (14.3, 1.9))], .0065, .7, rgb('5b6469'))
    wear(ch, maj, 1.); streaks(ch, np.where(z > 9.9, 13.32, 7.88), 1.); m = np.clip(ch.noise(.05, 14, 63) * .8 - .05, 0, 1.2) * smooth(9.5, 13, z); ch.mix(np.clip(m, 0, 1) * .30, rgb('5a554e')); ch.mix(smooth(17.4, 18.7, z) * np.clip(.35 + ch.noise(.05, 4, 67) * .5, 0, 1) * .4, rgb('3a3632'))


def nac(ch):
    """engine bays with the air intakes: outer wall, underside, inner wall"""
    x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; z, v = grid(ch); ch.col[:] = LIGHT; O = lambda *p: path(v_out, p); B = lambda *p: path(v_bot, p); I = lambda *p: path(v_in, p); lo, hi = ch.lo[1] + .02, ch.hi[1] - .02; hoop = lambda q, a=lo, b=hi: np.array([(q, a), (q, b)])
    rings = [15.62, 16.30, 16.86, 17.40, 17.86, 18.30, 18.56]; al = [-.32, .08, .50, .92, 1.28]; f = 14.90 + .06 * ch.noise(.5, 1, 9); mb = smooth(14.896, 14.908, z); bare(ch, mb, rings, al, 5); q = smooth(16.30, 16.31, z) * smooth(17.41, 17.40, z) * smooth(-.70, -.55, v) * smooth(1.45, 1.30, v); c = blend(np.broadcast_to(BLUED, ch.col.shape).copy(), rgb('4e4a55'), np.clip(.4 + ch.noise(.12, 2, 71), 0, 1)); c = blend(c, rgb('6a5f56'), np.clip(ch.noise(.09, 3, 72) * .8 - .15, 0, 1)); ch.col[:] = blend(ch.col, c.astype(np.float32), (q * .82).astype(np.float32))          # darker, blue band
    q = np.array([(15.50, .92), (15.50, 1.28), (16.30, 1.28), (16.30, .92)]); ch.mix(ch.poly([q]), rgb('5c5752'), .8)
    lip = z < 10.9; maj = [hoop(q) for q in (11.42, 12.40, 13.30, 14.12)] + [np.array([(10.62, w), (14.9, w)]) for w in (-.36, .0, .64)]; mnr = [B((12.02, .92), (12.02, 1.40), (12.34, 1.40), (12.34, .92), (12.02, .92)), B((13.44, .90), (13.44, 1.42), (14.0, 1.42), (14.0, .90), (13.44, .90)), O((11.7, -.30), (11.7, .0), (12.2, .0), (12.2, -.30), (11.7, -.30)), O((13.5, -.32), (13.5, -.05), (14.0, -.05), (14.0, -.32), (13.5, -.32)), circle(12.8, .30, .085), circle(12.8, .48, .085), circle(14.46, .34, .10), circle(14.46, .80, .10), I((11.6, -.45), (11.6, -.20), (12.1, -.20), (12.1, -.45), (11.6, -.45))]
    detail(ch, maj, mnr, maj, (), [(q, w) for q, w in ((11.9, .42), (13.1, .22), (13.9, .74), (14.6, .12), (12.6, -.20))], [mnr[0], mnr[1], mnr[2], mnr[3], np.array([(11.44, .02), (11.44, .62), (12.38, .62), (12.38, .02)]), np.array([(13.32, .02), (13.32, .62), (14.10, .62), (14.10, .02)])])
    ch.mix(ch.lines([hoop(q) for q in rings], .0055), BLACK, .34); ch.mix(ch.lines([np.array([(14.92, w), (18.5, w)]) for w in al], .0042), BLACK, .22); bolts(ch, [hoop(q) for q in rings], .036, .0038, .9, .014); ch.mix(ch.lines([hoop(14.902)], .007), BLACK, .50); bolts(ch, [hoop(14.93)], .034, .0040, .9, 0.)
    ch.mix(ch.lines([closed([(a, b), (a + .22, b), (a + .22, b + .14), (a, b + .14)]) for a, b in ((15.10, .14), (15.12, .56), (15.42, .30), (17.56, .60))], .005), BLACK, .28); ch.mix(ch.lines([circle(q, w, .10) for q, w in ((16.10, .90), (16.36, 1.02), (15.40, .82), (15.75, -.12))], .005), BLACK, .30)
    vents = [(a, b) for a in np.arange(16.40, 17.36, .096) for b in np.arange(-.40, 1.10, .125)]; ch.mix(ch.poly([np.array([(a, b), (a + .045, b), (a + .045, b + .022), (a, b + .022)]) for a, b in vents]), rgb('15161a'), .55)          # rows of small vents
    ch.mix(ch.dots([(16.34, .30), (15.40, -.10), (14.96, .66)], .034), rgb('0f1012'), .95); ch.mix(ch.poly([closed([(17.50, .22), (17.68, .22), (17.68, .29), (17.50, .29)])]), rgb('9a7a35'), .6)
    # behind the lips: transverse slots in the floor, grids of small louvres in both walls
    sl = np.linspace(10.54, 11.34, 10); ch.mix(ch.poly([B((q, .90), (q, 1.40), (q + .040, 1.40), (q + .040, .90)) for q in sl]), rgb('1b1f23'), .93); ch.mix(ch.lines([B((q - .010, .90), (q - .010, 1.40)) for q in sl], .008), rgb('c9b765'), .35)
    for fn, P in ((O, [(9.65, .20), (10.52, .16), (10.56, -.10), (10.02, -.08)]), (I, [(9.60, .06), (10.46, .02), (10.50, -.20), (10.08, -.18)])):
        q = np.array([fn((a, b), (a + 1e-3, b))[0] for a, b in P]); n = 13
        for r in range(4):
            for c in range(n): e = lambda u, w: (q[0] * (1 - u) + q[1] * u) * (1 - w) + (q[3] * (1 - u) + q[2] * u) * w; k = np.array([e((c + a) / n, (r + b) / 4) for a, b in ((.18, .16), (.82, .16), (.82, .84), (.18, .84))]); ch.mix(ch.poly([k]), rgb('1a1e22'), .92)
        ch.mix(ch.lines([closed(q)], .0055), BLACK, .30)
    # stencils on the outer wall
    for t, a, b, w, c in (('ОПАСНО  ВОЗДУХОЗАБОРНИК', 10.98, .06, .52, RED), ('НЕ ПОДХОДИТЬ', 10.98, .015, .26, RED), ('ТОПЛИВО', 12.0, -.12, .16, INK), ('МАСЛО', 13.7, -.18, .12, INK), ('ЗАПУСК', 13.0, -.02, .14, INK)):
        for s in (1, -1): im, r = text(t, c, h=40); decal(ch, im, a, b, w, w / r, s, 1, 0, .65 if s == 1 else 0, .25)
    for t, a, b, w in (('ДВИГАТЕЛЬ', 14.4, 1.16, .24), ('НЕ КРАСИТЬ', 12.60, 1.16, .20), ('СЛИВ', 13.12, 1.30, .09)): label(ch, t, a, half(ch) * b, w, -1, INK, 0, 0, .9)
    wear(ch, maj, 1.1, .12); streaks(ch, 14.92, 1.); streaks(ch, 12.41, .8); m = np.clip(ch.noise(.055, 15, 63) * .8 + ch.noise(.022, 18, 64) * .3 - .1, 0, 1.3) * np.clip(ch.noise(.5, 2, 65) + .5, 0, 1.2); ch.mix(np.clip(m, 0, 1) * smooth(11.4, 14.6, z) * .36, rgb('3b342e')); ch.mix(smooth(18.4, 18.74, z) * np.clip(.45 + ch.noise(.05, 4, 67) * .5, 0, 1) * .6, SOOT)


def sting(ch):
    x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; z, t = grid(ch); zi = np.arange(ZN + .02, S.ZE - .02, .06); ed = np.interp(z[0], zi, [feat(q)['E'] for q in zi])[None]; ch.col[:] = LIGHT; up = smooth(ed + .006, ed - .006, t); ch.mix(up, DARK); T = lambda *p: path(v_st0, p); D = lambda *p: path(v_sb0, p); lo, hi = ch.lo[1], ch.hi[1]; hoop = lambda q: np.array([(q, lo - .05), (q, hi + .05)])
    maj = [hoop(q) for q in (19.40, 20.40, 21.05)] + [T((18.77, .30), (21.0, .30))]; mnr = [T((20.62, .0), (20.62, .30)), D((19.0, .0), (19.0, .3)), D((19.0, .20), (20.36, .20)), D((20.5, .0), (20.5, .24))]; detail(ch, maj, mnr, maj, (), [(19.7, .18), (20.8, .15)]); gap(ch, [hoop(21.05)], .005, .30)
    ch.mix(smooth(21.050, 21.056, z) * up, rgb('252c36'), .9); ch.mix(smooth(21.050, 21.056, z) * (1 - up), rgb('7d878c'), .7)          # cover of the antenna at the end
    # flare dispensers along the edge: rows of light caps; orange lights; white marks
    for a in (18.92, 19.28): t0 = v_st(a + .15, .455); q = [(a + .045 * i, t0 + .045 * j) for i in range(7) for j in range(3)]; ch.mix(ch.poly([np.array(rect(a - .032, a + .302, t0 - .030, t0 + .120))]), rgb('24282c'), .85); ch.mix(ch.dots(q, .0155), rgb('b9b6a8'), .85)
    a, b = (21.10, v_st(21.10, .235)), (21.42, v_st(21.42, .205)); bar(ch, a, b, .058, rgb('1a1d20'), .7); bar(ch, a, b, .036, STRIP, .92); [bar(ch, (q, v_st(q, .06)), (q + .05, v_st(q + .05, .16)), .026, PALE, .9) for q in (19.10, 19.86, 20.52)]
    label(ch, 'ТОРМОЗНОЙ ПАРАШЮТ', 20.15, .0, .40, 1, PAPER, 0, 0, .6); wear(ch, maj, 1.1, .12); streaks(ch, 19.60, .8); ch.mix(smooth(19.2, 18.76, z) * np.clip(.3 + ch.noise(.05, 4, 6) * .5, 0, 1) * .30, SOOT)


# ---------------------------------------------------------------- wings, tailplanes, fins
FLAP = lambda x: 11.03 + (np.asarray(x, float) - 2.05) * .7933          # rear edge of the leading-edge flap


def wing(ch, up, side):
    s = 1 if side == 'L' else -1; x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; z2, x2 = grid(ch); ch.col[:] = DARK if up else LIGHT; le = S.wing_le(x2); d = z2 - le; hz = A.hinge(x2); L = lambda f, a, b, n=9: np.array([(float(f(q)), q) for q in np.linspace(a, b, n)])
    if not up: ch.mix(smooth(.135, .125, d) * (x2 > 2.5) * (x2 < 6.62), DARK, .92); ch.mix(smooth(.020, .012, d), DARK, .9)          # front edge of the flap in the colour of the upper side
    flap = [L(FLAP, 2.21, 6.55), F((float(S.wing_le(6.55)), 6.55), (float(FLAP(6.55)), 6.55))]; spar = [F((12.42, 2.21), (15.30, 7.0)), F((13.62, 2.21), (15.72, 6.6)), L(lambda q: A.hinge(q) - .16, 2.23, 5.29)]; ribs = [F((float(FLAP(q)), q), (float(A.hinge(q)) - .16, q)) for q in (2.92, 3.62, 4.30, 4.98)] + [F((float(FLAP(q)), q), (float(S.wing_te(q)) - .02, q)) for q in (5.36, 6.0)] + [F((15.05, 6.72), (16.80, 6.72))]
    mnr = [closed(F((12.72, 3.10), (13.22, 3.10), (13.50, 3.48), (13.0, 3.48))), closed(F((13.10, 3.78), (13.58, 3.78), (13.80, 4.16), (13.34, 4.16))), closed(F((14.20, 5.05), (14.54, 5.05), (14.70, 5.30), (14.36, 5.30))), *[circle(q, w, .078) for q, w in ((12.10, 2.55), (13.24, 2.56), (14.24, 3.25), (14.36, 3.95), (14.85, 4.65), (15.62, 5.68), (15.95, 6.35))], F((15.02, 5.68), (15.02, 6.0)), *[F((float(A.hinge(q)) + .03, q), (float(S.wing_te(q)) - .02, q)) for q in (2.9, 3.7, 4.5)], F((15.9, 5.36), (16.35, 6.72))]
    detail(ch, [*flap, *spar, *ribs], mnr, [*flap, *spar, *ribs], (), [(12.6, 2.7), (13.9, 4.0), (14.6, 5.6), (15.6, 6.2), (13.3, 3.3)], [closed(F((float(FLAP(a)), a), (float(FLAP(b)), b), (12.42 + (b - 2.21) * .6013, b), (12.42 + (a - 2.21) * .6013, a))) for a, b in ((2.23, 2.90), (2.94, 3.60), (3.64, 4.28), (4.32, 4.96))] + [closed(F((13.62 + (a - 2.21) * .4784, a), (13.62 + (b - 2.21) * .4784, b), (float(A.hinge(b)) - .16, b), (float(A.hinge(a)) - .16, a))) for a, b in ((2.23, 2.90), (3.64, 4.28), (4.32, 4.96))] + mnr[:3])
    gap(ch, flap, .0060, .36); ch.mix(np.exp(-((z2 - hz - .004) / .012) ** 2) * (x2 > 2.22) * (x2 < 5.30), rgb('1b1c1e'), .50); ch.mix(ch.lines([F((float(A.hinge(5.293)), 5.293), (float(S.wing_te(5.293)), 5.293))], .010), rgb('1b1c1e'), .5)
    decal(ch, star(), 14.86, half(ch) * 5.444, .80, .80, 1, 0, 90, .97)          # one point forward
    if up:
        ch.mix(ch.lines([L(lambda q: FLAP(q) - .012, 2.25, 6.50)], .013), PALE, .42); [bar(ch, (float(FLAP(a)) - .045, a), (float(FLAP(b)) - .045, b), .055, PALE, .50) for a, b in ((3.02, 3.48), (4.02, 4.24))]          # light edge of the flap, worn places
        [bar(ch, (a, b), (a + .24, b + c), .040, PALE * 1.1, .9) for a, b, c in ((13.18, 3.35, .10), (15.62, 6.70, .0))]
        for a, b, w in ((12.9, 2.40, .34), (15.4, 2.62, .34), (15.75, 3.8, .34), (14.7, 6.35, .30)): label(ch, 'НЕ СТАНОВИТЬСЯ', a, -s * b, w, 1, PAPER, 0, 90 - 90 * s, .65)
        lim = [F((float(A.hinge(2.3)) - .22, 2.3), (float(A.hinge(5.2)) - .22, 5.2))]; ch.mix(ch.lines(lim, .012), RED, .42)
        # smudges where the covers meet the stream, wear along the edge
        wear(ch, [*flap, *spar]); ch.mix(smooth(.030, .004, d) * np.clip(.35 + ch.noise(.020, 7, 41) * .4 + ch.noise(.12, 3, 40) * .3, 0, 1), rgb('8d9396'), .45)
    else:
        for a, b, w in ((13.6, 2.7, .30), (15.4, 3.4, .28)): label(ch, 'НЕ КРАСИТЬ', a, half(ch) * b, w, -1, INK, 0, 0, .8)
        ch.mix(ch.dots([(q, w + k) for w in (4.64, 6.21) for q in np.arange(13.5 + (w > 5) * 1.3, 15.2 + (w > 5) * 1.0, .20) for k in (-.17, .17)], .0065), rgb('6a7378'), .6); wear(ch, [*flap, *spar], 1.); m = np.clip(ch.noise(.06, 11, 63) - .2, 0, 1) * smooth(.3, 1.2, d); ch.mix(m * .24, rgb('6a665f'))
    streaks(ch, np.where((x2 > 2.25) & (x2 < 5.28), hz + .02, 99), .35); streaks(ch, np.where(x2 < 6.5, FLAP(x2) + .01, 99), .45)


HEAT = [('5f5751', 3), ('6d6158', 2.6), ('4b4847', 2.4), ('7c6a59', 1.7), ('505462', 1.5), ('3e414c', 1.6), ('8d7a65', .8), ('63514a', 1.5), ('454a55', 1.2)]


def tailplane(ch, up):
    """the front half is covered with sheets of metal which the heat of the engines has coloured, the rear half is painted"""
    x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; z2, x2 = grid(ch); le, te = A.stab_le(x2), A.stab_te(x2); ch.col[:] = DARK * 1.02 if up else LIGHT; b = 18.24 + (x2 - 2.57) * .6455; m = smooth(b + .004, b - .004, z2); tiles(ch, m, 43.5, .20, .120, HEAT, 21 + up, 1.); ln = np.array([(18.24 + (q - 2.57) * .6455, q) for q in np.linspace(2.26, 4.60, 9)])
    lead = np.array([(float(A.stab_le(q)) + .10, q) for q in np.linspace(2.3, 4.9, 9)]); rib = [F((18.24 + (q - 2.57) * .6455, q), (float(A.stab_te(q)) - .02, q)) for q in (2.75, 3.3, 3.85, 4.35)]; detail(ch, rib, [np.array([(float(A.stab_te(q)) - .14, q) for q in np.linspace(2.3, 4.40, 6)])], rib, (), [(19.2, 2.6), (19.5, 3.6)], [closed(F((18.6, 2.80), (18.9, 3.26), (19.8, 3.26), (19.7, 2.80)))]); ch.mix(ch.lines([ln], .010), BLACK, .55); bolts(ch, [ln], .04, .0040, .9); bolts(ch, [lead], .04, .0036, .8)
    ch.mix(smooth(.040, .012, z2 - le) * .75, rgb('9c958a')); ch.mix(smooth(.020, .010, te - z2) * .3, BLACK); label(ch, 'НЕ СТАНОВИТЬСЯ', 19.25, half(ch) * 3.0, .28, 1 if up else -1, PAPER if up else INK, 0, 0, .6)
    wear(ch, rib, 1.1, .10); ch.mix(m * np.clip(ch.noise(.10, 2, 87) * .7 - .1, 0, 1) * .40, rgb('29272a')); streaks(ch, np.where(z2 > b, b + .02, 99), .5)


def fin(ch, outer, side):
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = FIN; le, te, hz, ft = A.fin_le, A.fin_te, A.fin_hinge, A.fin_top; ft0 = lambda q: ft(q) - .40; fr = lambda k, a, b: np.array([(float(le(q)) + k, q) for q in np.linspace(a, b, 9)])
    cap = F((17.0, 3.62), (19.0, 3.62), (19.0, 4.2), (17.0, 4.2)); ch.mix(ch.poly([cap]), PALE)          # light cap of the tip
    if outer: st = F((float(le(.86)) - .1, .86), (float(le(.86)) + .66, .86), (float(le(2.40)) + .40, 2.40), (float(le(2.52)) - .1, 2.52)); ch.mix(ch.poly([st]), PALE, .97); ch.mix(ch.lines([st[1:3], F(st[2], st[3])], .005), BLACK, .30)
    lead = [fr(.16, .95, 3.60)]; maj = [*lead, F((15.45, 1.30), (hz(1.30) - .02, 1.30)), F((16.2, 2.12), (hz(2.12) - .02, 2.12)), F((16.95, 2.92), (te(2.92) - .02, 2.92)), F((16.35, .60), (16.35, 1.30)), F((16.35, 1.30), (17.0, 2.92))]; mnr = [closed(F((15.66, .72), (16.18, .72), (16.18, 1.10), (15.66, 1.10))), F((hz(1.4) + .02, 1.4), (te(1.4) - .02, 1.4)), F((hz(2.2) + .02, 2.2), (te(2.2) - .02, 2.2)), np.array([(float(te(q)) - .10, q) for q in np.linspace(.66, 2.88, 6)]), F((17.40, 2.95), (17.40, 3.58)), circle(16.75, .95, .075), F((17.95, 2.95), (17.95, 3.58))]
    detail(ch, maj, mnr, maj, (), [(16.0, 1.5), (17.0, 2.5), (17.9, 1.8), (17.7, 3.25)], [closed(F((15.60, 1.32), (17.45, 1.32), (17.62, 2.10), (16.30, 2.10))), mnr[0]]); gap(ch, [F((17.0, 3.62), (19.0, 3.62))], .006, .40); bolts(ch, [F((17.2, 3.585), (18.4, 3.585))], .045, .0036, .6, 0.)
    ch.mix(ch.lines([np.array([(float(hz(q)) + .002, q) for q in np.linspace(.60, 2.92, 7)])], .012), rgb('121315'), .65); ch.mix(ch.lines([F((float(hz(k)), k), (float(te(k)), k)) for k in (.622, 2.905)], .011), rgb('121315'), .55)
    a, b = (17.445, 2.70), (17.615, 3.05); bar(ch, a, b, .056, rgb('1d2023'), .7); bar(ch, a, b, .034, STRIP, .95)          # formation light
    if outer:
        for k, c in enumerate((PAPER, rgb('2a3f7a'), RED)): a, b = 2.85 - .12 * k, 2.73 - .12 * k; ch.mix(ch.poly([F((float(hz(a)) + .012, a), (float(te(a)) + .02, a), (float(te(b)) + .02, b), (float(hz(b)) + .012, b))]), c, .97)
        decal(ch, star(), 16.98, 2.37, .80, .80, s, a=.97, facing=.2); put(ch, number('02'), 17.01, 1.680, .440, s, .96, .2); im, r = text('RF-95002', rgb('8b8f92'), h=60); decal(ch, im, 16.40, 1.185, .62, .62 / r, s, a=.50); im, r = text('ВВС РОССИИ', rgb('b4b7b6'), 'sans', 90); h, w = im.shape[:2]; im = cv2.warpAffine(im, np.float32([[1, -.22, .22 * h], [0, 1, 0]]), (int(w + .22 * h), h)); decal(ch, im, 16.40, .970, 1.20, .150, s, a=.80)
    else: label(ch, 'НЕ КРАСИТЬ', 16.9, 1.7, .22, 1, a=.6)
    label(ch, 'НЕ ДАВИТЬ', 17.85, 1.02, .22, s, a=.6); d = (z - le(y)) * .757; wear(ch, maj); ch.mix(smooth(.030, .006, d) * np.clip(.45 + ch.noise(.05, 2, 47) * .5, 0, 1) * .40, rgb('8b9094')); streaks(ch, hz(y) + .02, .35); ch.mix(smooth(.85, .55, y) * np.clip(.2 + ch.noise(.06, 7, 82) * .5, 0, 1) * .35, rgb('211f1e'))


def vent(ch):
    y, z = ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = LIGHT; maj = [F((16.2, -.10), (17.8, -.10)), F((17.2, -.10), (17.2, -.85))]; detail(ch, maj, [F((16.6, -.55), (17.8, -.55))], maj); wear(ch, maj); ch.mix(smooth(.04, .0, z - (15.86 - y * .796)) * .4, rgb('c6cac9')); ch.mix(np.clip(ch.noise(.06, 8, 9) * .6, 0, 1) * smooth(-.4, -.05, y) * .3, rgb('5a554e'))


# ---------------------------------------------------------------- small parts
def tiprail(ch):
    z, t = grid(ch); n = ch.nor[..., 1]; ch.col[:] = LIGHT; ch.mix(smooth(-.05, .15, n), DARK * 1.12); a, b = ch.lo[1], ch.hi[1]; J = [14.3, 15.0, 15.8, 16.5]; detail(ch, [ring(q, a, b) for q in J], [], [ring(q, a, b) for q in J]); ch.mix(smooth(13.86, 13.84, z), rgb('24282c'), .85); ch.mix(smooth(16.76, 16.78, z), rgb('8d9296'), .8); wear(ch, [], .9, .05)


def pylon(ch):
    ch.col[:] = LIGHT * .97; z, y = grid(ch); a, b = ch.lo[1], ch.hi[1]; J = (11.4, 11.9, 12.4, 12.9, 13.7, 14.2, 14.7, 15.2, 15.7, 16.2); detail(ch, [ring(q, a, b) for q in J], [np.array([(10.9, w), (16.6, w)]) for w in np.linspace(a, b, 5)[1:-1]]); ch.mix(ch.dots([(q, w) for q in np.arange(11.2, 16.4, .37) for w in np.linspace(a, b, 9)[1::2]], .010), BLACK, .5); wear(ch, [], 1.2, .02)


def panel(ch):
    """instrument panel of the Su-27: turquoise, round dials, a small screen at the upper right"""
    ch.col[:] = TEAL * .80; g = np.random.default_rng(9); H = float(ch.hi[1]); ln = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a); ch.mul((1 + .05 * ch.noise(.05, 1, 3)).astype(np.float32)); G_, C, Y_ = rgb('4fd07a'), rgb('d8dad6'), rgb('d9b23c')
    def dial(x, y, r, kind=0):
        ch.mix(ch.dots([(x, y)], r + .007), rgb('1a1c1e')); ch.mix(ch.dots([(x, y)], r), rgb('0c0d0f')); t = np.linspace(-2.4, 2.4, 11); ln([np.array([(x + r * .74 * np.sin(k), y + r * .74 * np.cos(k)), (x + r * .93 * np.sin(k), y + r * .93 * np.cos(k))]) for k in t], .0022, C, .85); k = g.uniform(-2, 2); ln([np.array([(x, y), (x + r * .68 * np.sin(k), y + r * .68 * np.cos(k))])], .0034, C)
        if kind: q = np.array([(x + r * .66 * np.cos(k), y + r * .66 * np.sin(k)) for k in np.linspace(0, 6.3, 30)]); m = ch.poly([q]); up = grid(ch)[1] > y; ch.mix(m * up, rgb('5b93b5')); ch.mix(m * ~up, rgb('7a5230')); ln([np.array([(x - r * .4, y), (x + r * .4, y)])], .004, Y_)
    for x, y, r, k in ((-.02, .205, .050, 1), (-.02, .090, .046, 0), (-.145, .215, .038, 0), (-.145, .125, .036, 0), (-.245, .195, .036, 0), (-.245, .105, .034, 0), (-.325, .150, .028, 0), (.085, .125, .032, 0), (.085, .050, .028, 0), (.165, .050, .028, 0), (.245, .050, .028, 0), (-.09, .040, .024, 0), (-.20, .035, .024, 0), (.315, .055, .024, 0)): dial(x, y, r, k)
    q = np.array(rect(.125, .300, .115, .270))[:4]; ch.mix(ch.poly([q + np.array([[-.016, -.016], [.016, -.016], [.016, .016], [-.016, .016]])]), rgb('17191b')); ch.mix(ch.poly([q]), rgb('0c1a14')); ln([np.array([(.145, .19), (.28, .19)]), np.array([(.2125, .135), (.2125, .255)])], .002, G_, .7); ch.mix(ch.dots([(.18, .225), (.25, .215), (.225, .245)], .005), G_, .9)
    ch.mix(ch.dots(np.stack([g.uniform(-.36, .36, 70), g.choice([.010, H - .014, H - .028], 70)], 1), .0050), rgb('1a1b1c'), .9); ch.mix(ch.dots(np.stack([np.linspace(-.12, .08, 9), np.full(9, H - .035)], 1), .0060), rgb('b03328'), .9)


COLOURS = dict(black='17181a', cockpit='4a7e7e', console='3b4043', seat='2c2d2e', cushion='4c4a3c', suit='4a5a55', glove='47463a', helmet='c6c8c4', visor='14120f', mask='34373a', metal='75726c', light_l='c01818', light_r='14a048', light_w='e6e4d4', dark='2b2e32', rail='8b979d', white='d6d6cf', probe='a5a69e', yellow='c29a22', harness='6f6d55', boot='1b1a19', skin='40464c', frame='40464c', belly='9aa9b1', lens='141d29',
               red='a01c1c', cover='8f9a86', rib='6b7566', rubber='1c1d1e', steel='777168', bronze='5a3a1c', tip='98978a')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n in ('front', 'top'): globals()[n](ch, side)
    elif n in ('under', 'nac', 'sting', 'vent', 'tiprail', 'pylon'): globals()[n](ch)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('stabU', 'stabL'): tailplane(ch, n[-1] == 'U')
    elif n in ('finO', 'finI'): fin(ch, n[-1] == 'O', side)
    elif n == 'ductin': z = ch.pos[..., 2]; c = blend(np.broadcast_to(LIGHT * .98, ch.col.shape).copy(), rgb('80878a'), smooth(9.3, 10.4, z)); ch.col[:] = blend(c, rgb('16171a'), smooth(10.4, 12.3, z)); detail(ch, [ring(q, -1, 9) for q in (10.15, 10.9, 11.6)], (), [np.zeros((2, 2))]); weather(ch, 1.5, 2); ch.mix(np.clip(ch.noise(.10, 3, 4), 0, 1) * .25, rgb('4d463e'))
    elif n == 'fan': u, v = grid(ch); r, t = np.hypot(u, v), np.arctan2(v, u); ch.col[:] = rgb('17181a'); m = smooth(.115, .13, r) * smooth(.37, .355, r); ch.mix(m * (.5 + .5 * np.sin(t * 23 + r * 12)), rgb('6d7072'), .75); ch.mix((np.abs(np.sin(t * 11.5)) < .10) * m, rgb('8d9092'), .5); ch.mix(smooth(.115, .10, r), rgb('8b8e90'), .8)
    elif n in ('brakein', 'well'): z, t = grid(ch); ch.col[:] = rgb('8d9a98'); L = [ring(q, ch.lo[1], ch.hi[1]) for q in np.arange(9.4, 12.1, .24)]; ch.mix(ch.lines(L, .030), rgb('717d7c'), .8); ch.mix(ch.lines(L, .006), BLACK, .35); ch.mix(ch.lines([np.array([(9.2, w), (12.2, w)]) for w in np.linspace(ch.lo[1], ch.hi[1], 5)[1:-1]], .024), rgb('717d7c'), .7); weather(ch, 2, 1); ch.mix(np.clip(ch.noise(.12, 2, 4), 0, 1) * .3, rgb('474a48'))
    elif n == 'panelF': panel(ch)
    elif n == 'sw': swatches(ch)
    elif n in ('dark', 'skin'): ch.col[:] = {'dark': rgb('26282a'), 'skin': DARK}[n]; ch.cov[:] = 1
    else: ch.col[:] = DARK


coat.setup(atlas={'body': ('front', 'top', 'sting', 'brakein', 'well', 'panelF', 'sw', 'dark', 'skin'), 'under': ('under', 'nac', 'fin', 'vent', 'tiprail', 'pylon', 'ductin', 'fan'), 'wing': None}, dens=dict(ductin=.30, fan=.5, sw=1.6, panelF=2.2, pylon=.6, dark=.2, skin=.4, brakein=.45, well=.35, wingL=.85, stabL=.85, finI=.85, under=.85, nac=.95, vent=.7), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'su27_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
