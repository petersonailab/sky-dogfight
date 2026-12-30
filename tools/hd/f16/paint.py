"""F-16V: the paint work (tools: kit/coat.py): the first single-seater of the new Block 70 aircraft of the Republic of China Air Force, "6728". Light grey nose, sides, underside and fin, a medium grey patch
beside the canopy, dark blue-grey back, conformal tanks and upper sides of wings and tailplanes; a narrow angular number and hardly any other marking. The emblem is blue and white (see DISC).
Places and tones were read off photographs whose cameras had been worked out for the shape (shape.py): in linear light the three greys are as 1 : .5 : .25."""
import os, hashlib
import numpy as np, cv2
import shape as S, airframe as A
from shape import smooth, lerp, ZD, ZH, ZN, ZT, ZW
from kit import geom, coat
from kit.coat import BLACK, WHITE, T8, blend, bmap, decal, detail, gap, path, picture, rect, rgb, ring, rivet_rows, streaks, swatches, text, weather

LIGHT, MEDIUM, DARK, RADOME = rgb('9fa5a9'), rgb('747a81'), rgb('515963'), rgb('9da2a4')
PAPER, INK, SEAL = rgb('dfe3e5'), rgb('4b545e'), rgb('b9c1c6')          # white markings, number and stencils, sealing strips of the tanks
DISC, SUN = rgb('123fb0'), rgb('ffffff')                        # the emblem in full colour, as conspicuous as possible: the player's wish. The real aircraft wears it in two light greys, which looked like a white dot in the game
RED = rgb('a8242c')
# How strongly things show (see rafale/paint.py). Joints on the photographs: 7-18 % darker than the light paint beside them, 25-36 % on the tanks, with a width of about 2 mm.
# They are set fainter than that on purpose (see kit/coat.py). JOINTS: joints, small covers and rivets, GAPS: edges of doors and flaps, COVERS: outlines of the covers on the tanks,
# SCREWS: rows of screws, PRINT: stencils
JOINTS, GAPS, COVERS, SCREWS, PRINT = .10, .30, .12, .20, .55

# ---------------------------------------------------------------- places on the charts
CH = None                     # the chart that is being painted


def feat(z):
    """features of the section at z for the chart that is being painted"""
    r = round(float(z) / .02) * .02; n = CH.name; a, b = (.004, S.ZG1 - .004) if n.startswith('front') else (S.ZG1 + .004, ZN - .004)
    for e in (S.ZS, S.ZG0, ZD, ZW, ZH, S.ZF0, S.ZF1, S.ZB): r = min(r, e - .004) if z <= e else max(r, e + .004)
    return bmap(min(max(r, a), b))[2]


def find(z, ax, q, a, b):
    """Chart.find between two columns of pixels; a point beyond the chart's end counts as one at its end, so that lines may run across the border of two charts"""
    c = min(max((z - CH.lo[0]) * CH.s, .5), (CH.hi[0] - CH.lo[0]) * CH.s - .5); i = np.floor(c - .5) + .5; u, v = [CH.find(CH.lo[0] + k / CH.s, ax, q, a, b) for k in (i, i + 1)]; return u + (v - u) * (c - i) if abs(u - v) < .1 else (u if c - i < .5 else v)


def v_low(z, x): f = feat(z); return find(z, 0, x, f['E'] - f['B'], 0.) - (.05 if x == 0 else 0)          # forebody from below, by the distance from the middle
def v_top(z, x): return find(z, 0, x, 0., feat(z)['E']) - (.05 if x == 0 else 0)                          # back
def v_bel(z, x): return find(z, 0, x, 0., CH.hi[1]) - (.05 if x == 0 else 0)                              # air duct and engine bay from below
def v_bsd(z, y): return find(z, 1, y, .05, CH.hi[1])                                                       # the same by height
def v_un(z, x): return find(z, 0, x, 0., CH.hi[1])                                                         # underside of strake, wing root and shelf


def closed(P): P = np.asarray(P, float); return np.concatenate([P, P[:1]])
def F(*q): return np.array(q, float)
def circle(z, v, r, n=33): t = np.linspace(0, 2 * np.pi, n); return np.stack([z + r * np.cos(t), v + r * np.sin(t)], 1)
def bx(fn, a, b, c, d): return path(fn, closed([(a, c), (b, c), (b, d), (a, d)]))
def cover(a, b, c, d, r=.03, n=6):
    """outline of a cover with round corners"""
    r = min(r, (b - a) / 2.01, (d - c) / 2.01); t = np.linspace(0, np.pi / 2, n); q = [np.stack([x + r * np.cos(t + k), y + r * np.sin(t + k)], 1) for x, y, k in ((b - r, d - r, 0), (a + r, d - r, np.pi / 2), (a + r, c + r, np.pi), (b - r, c + r, np.pi * 1.5))]; return closed(np.concatenate(q))


def bar(ch, a, b, w, c, k=1.): a, b = np.asarray(a, float), np.asarray(b, float); t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]]) * w / 2; ch.mix(ch.poly([np.array([a - n, b - n, b + n, a + n])]), c, k)          # with square ends
def grid(ch):
    """chart coordinates of every pixel"""
    h, w = ch.cov.shape; return ch.lo[0] + (np.arange(w) + .5 - 3.5 * coat.SS)[None] / ch.s + np.zeros((h, 1)), ch.lo[1] + (np.arange(h) + .5 - 3.5 * coat.SS)[:, None] / ch.s + np.zeros((1, w))


def half(ch): return 1 if ch.name.endswith('_R') else -1          # sign of x on the chart: those that both halves of the aircraft share show the left one


# ---------------------------------------------------------------- wear: these aircraft are new, there is little of it
def wear(ch, joints=(), amount=1., fade=.20):
    """slightly uneven sheen, a trace of dirt along the joints. It fades out towards the edges of the chart, so that charts of the same colour meet in the same tone"""
    old = ch.col.copy(); g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); area = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(area * .9)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.05, .26), g.uniform(.04, .14); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.012, .012, (4, 2)); f += ch.poly([q], .008).astype(np.float32) / 255 * float(g.choice([-.026, -.018, .018, .028]))
    ch.mul(f + .022 * ch.noise(.34, 1.5, 72) + .012 * ch.noise(.07, 2., 73))
    if len(joints): m = cv2.GaussianBlur(ch.lines(joints, .028), (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.2, 2, 31), 0, 1); ch.mix(m * .06 * amount, rgb('26272a'))
    d = np.clip(ch.noise(.055, 9, 32) * .75 + ch.noise(.016, 3, 34) * .45 - .60, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .2, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .055 * amount, rgb('3a3937')); weather(ch, .55 * amount, .35 * amount)
    e = smooth(.0, fade, cv2.distanceTransform(ch.cov, cv2.DIST_L2, 5) / ch.s).astype(np.float32); ch.col[:] = old + (ch.col - old) * e[..., None]


# ---------------------------------------------------------------- markings
def stick(ch, im, z, v, h, up=1, rot=0., a=1.):
    """a picture laid on the chart: its middle (z, v), its height h; up: 1 where the chart's second coordinate runs upwards on the aircraft, -1 where it runs downwards. The charts of the right side are seen with the nose to the right"""
    im, r = im if isinstance(im, tuple) else (im, im.shape[1] / im.shape[0]); s = -half(ch); Z, V = grid(ch); du, dv = (Z - z) * s, (V - v) * up; c, n = np.cos(np.radians(rot)), np.sin(np.radians(rot)); H, W = im.shape[:2]; u, w = du * c + dv * n, dv * c - du * n
    m = cv2.remap(im.astype(np.float32), ((u / (h * r) + .5) * W - .5).astype(np.float32), ((.5 - w / h) * H - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0); k = m[..., 3] * a * (ch.cov > 0); ch.col += (m[..., :3] / np.maximum(m[..., 3:], 1e-4) - ch.col) * k[..., None]


def label(ch, t, z, v, h, col=INK, up=1, rot=0., a=.8): stick(ch, text(t, col, h=48), z, v, h, up, rot, a * PRINT)          # h: height of the letters
def screws(ch, L, step=.035, r=.0030, a=.5, off=0., c=BLACK): ch.mix(ch.dots(rivet_rows([np.asarray(q, float) for q in L], step, off), r), c, a * SCREWS)


def emblem(n=420):
    """the emblem of the Republic of China: blue disc, white sun with twelve rays, white rim"""
    def dr(d, k):
        R = n * k / 2; c = R; d.ellipse([0, 0, 2 * R, 2 * R], fill=T8(SUN)); d.ellipse([.075 * R, .075 * R, 1.925 * R, 1.925 * R], fill=T8(DISC))
        for i in range(12): t = np.pi * i / 6; d.polygon([(c + R * r * np.sin(t + q), c - R * r * np.cos(t + q)) for r, q in ((.775, 0), (.475, .190), (.475, -.190))], fill=T8(SUN))
        d.ellipse([c - R * .395, c - R * .395, c + R * .395, c + R * .395], fill=T8(SUN))
    return picture(n, n, dr, 3)


NUM = {'6': [(1, .80), (1, .85), (.74, 1), (.27, 1), (0, .85), (0, .15), (.27, 0), (.74, 0), (1, .16), (1, .40), (.76, .545), (.02, .545)], '7': [(0, 1), (.72, 1), (.98, .83), (.17, 0)], '2': [(0, .80), (0, .84), (.27, 1), (.73, 1), (1, .85), (1, .66), (.76, .525), (.25, .49), (0, .35), (0, 0), (1.02, 0)],
       '8': [(.26, 1), (.74, 1), (1, .85), (1, .67), (.80, .525), (1, .39), (1, .15), (.74, 0), (.26, 0), (0, .15), (0, .39), (.20, .525), (0, .67), (0, .85), (.26, 1)]}


def number(t, col, px=300, w=.622, stroke=.170, pitch=.962):
    """the number in strokes with chamfered corners and square ends; heights and widths refer to the middle of the strokes (height 1)"""
    m = stroke / 2; W = px * ((len(t) - 1) * pitch + w + 2 * m + .02); H = px * (1 + 2 * m)
    def dr(d, k):
        for i, a in enumerate(t):
            L = [((m + i * pitch + u * w) * px * k, (m + 1 - v) * px * k) for u, v in NUM[a]]; d.line(L + (L[:2] if a == '8' else []), fill=T8(col), width=int(stroke * px * k), joint='curve')
            if a in '27': j = 2 if a == '2' else 0; (d.line([L[-2], (L[-1][0] + m * .5 * px * k, L[-1][1])], fill=T8(col), width=int(stroke * px * k)) if a == '2' else d.polygon([(L[-1][0] - m * 1.1 * px * k, H * k), (L[-1][0] + m * 1.15 * px * k, H * k), (L[-1][0] + m * 1.4 * px * k, L[-1][1] - m * px * k), (L[-1][0] - m * .2 * px * k, L[-1][1] - m * px * k)], fill=T8(col)))
            if a == '7': d.line([(L[0][0] - m * .6 * px * k, L[0][1]), L[1]], fill=T8(col), width=int(stroke * px * k))
    return picture(int(W), int(H), dr, 3), W / H


# ---------------------------------------------------------------- nose and cockpit (upwards from the edge of the strake, the underside negative)
def front(ch, side):
    L = side == 'L'; z, v = grid(ch); ch.col[:] = LIGHT; ch.mix(smooth(1.768, 1.764, z - .012 * np.clip(v, 0, 1)), RADOME); lo, hi = ch.lo[1] - .02, ch.hi[1] + .02
    a = F((3.985, -.012), (3.90, .10), (3.845, .20), (3.82, .30), (3.82, .42), (3.86, .52), (3.93, .60), (4.05, .70), (4.23, .82), (4.45, .95)) if L else F((4.02, -.012), (3.98, .10), (3.965, .30), (3.97, .50), (4.02, .60), (4.15, .77), (4.30, .88), (4.45, .95))
    b = F((4.58, 1.6), (4.58, .60), (4.61, .45), (4.69, .30), (4.79, .13), (4.90, .065), (5.02, .025), (5.30, -.012)) if L else F((4.575, 1.6), (4.575, .43), (4.61, .25), (4.70, .13), (4.82, .07), (5.04, .035), (5.50, -.012))
    a, b = geom_curve(a), np.concatenate([b[:2], geom_curve(b[1:])[1:]]); ch.mix(ch.poly([np.concatenate([a, b])], .005), MEDIUM); ch.mix(ch.poly([np.concatenate([b, F((6., -.012), (6., 1.6))])], .005), DARK)
    joint = [F((1.755, lo), (1.755, 0), (1.765, .28), (1.775, .55), (1.785, hi))]; N = lambda *p: path(v_low, p)
    sill = [F((2.365, .655), (2.45, .462), (2.70, .470), (3.0, .482), (3.35, .530), (3.8, .578), (4.106, .580), (4.6, .612))]; bay = [F((4.106, .02), (4.106, .574)), F((4.436, .10), (4.436, .594)), F((4.106, .574), (4.436, .594))]
    under = [F((2.32, .02), (2.33, .62)), F((2.36, lo), (2.36, -.02)), F((2.94, lo), (2.94, -.10)), N((3.26, .20), (3.88, .20)), N((3.26, 0), (3.26, .20)), N((3.88, 0), (3.88, .20))]; doors = [cover(1.86, 2.31, -.440, -.110), cover(2.42, 2.89, -.470, -.105), cover(3.02, 3.42, -.36, -.10), cover(3.50, 3.86, -.36, -.10)]
    small = [cover(4.65, 4.815, .665, .860, .025), circle(2.41, .37, .045), circle(2.405, .005, .050), F((1.80, .02), (2.34, .02)), F((2.47, .015), (3.25, .015)), N((2.12, .0), (2.12, .10)), cover(2.55, 2.72, .02, .12, .015) if not L else cover(3.05, 3.17, .03, .115, .015)]
    detail(ch, bay + under, small + doors, bay + under[:2], (), [(3.25, .44), (3.82, .46), (4.715, .155), (2.41, .37), (2.62, -.20), (3.30, -.05)], doors[:2]); gap(ch, joint, .0046, .30); gap(ch, [q + [.018, 0] for q in joint], .0036, .16); gap(ch, sill, .0046, .30)
    screws(ch, [q + [.045, 0] for q in joint], .045, a=.7); screws(ch, [bay[1] + [.02, 0], bay[0] - [.02, 0]], .045)
    # stencils: the rescue arrow with its text, instructions behind it
    q = closed(F((2.47, .233), (2.90, .261), (2.90, .306), (3.08, .230), (2.90, .124), (2.90, .170), (2.47, .142))); ch.mix(ch.lines([q], .0060), INK, .80); label(ch, 'RESCUE', 2.655, .199, .056, rot=3.7 * (1 if L else -1), a=1.25); ch.mix(ch.lines([circle(2.405, .005, .049)], .0070), INK, .75); ch.mix(ch.dots([(2.405, .005)], .012), PAPER, .8)
    for t, c, w in (('1. PUSH BUTTON TO OPEN DOOR', 3.500, .252), ('2. PULL RING OUT 6 FEET TO', 3.490, .206), ('JETTISON CANOPY', 3.418, .155)): label(ch, t, c if L else 6.95 - c, w, .026, rot=3.4 * (1 if L else -1), a=1.05)
    label(ch, 'NO STEP', 3.05, .055, .022, a=.7); stick(ch, text('DO NOT PAINT', PAPER, h=48), 1.700, .02, .017, 1, 90, .75); ch.mix(ch.lines([F((.80, .030), (1.51, .030))], .006), PAPER, .22); ch.mix(ch.lines([F((1.02, .322), (1.52, .372))], .008), PAPER, .28)
    if L:          # two curved gas slots behind the gun's port
        ch.mix(ch.lines([F((4.925, .225), (4.945, .28), (4.940, .345)), F((4.975, .215), (4.997, .28), (4.990, .350))], .016), rgb('15171a'), .95)
    else: ch.mix(ch.poly([np.array(rect(q, q + .013, .180, .236)) for q in np.linspace(4.27, 4.467, 6)]), rgb('15171a'), .95)
    J = joint + bay + under; wear(ch, J)


def geom_curve(P, n=8):
    """smooth curve through the points (their first coordinate may turn round)"""
    P = np.asarray(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.unique(np.concatenate([np.linspace(a, b, n) for a, b in zip(s[:-1], s[1:])])); from_ = geom.K({float(a): float(b) for a, b in zip(s, P[:, 0])}), geom.K({float(a): float(b) for a, b in zip(s, P[:, 1])}); return np.stack([[float(f(q)) for q in t] for f in from_], 1)


# ---------------------------------------------------------------- back (outwards from the centre line)
def top(ch, side):
    L = side == 'L'; z, v = grid(ch); ch.col[:] = DARK; hi = ch.hi[1] + .02; X = lambda z: float(feat(z)['E'] - feat(z)['X']); H = lambda q, a=-.05, b=None: F((q, a), (q, hi if b is None else b))
    hoops = [H(6.24, -.05, .42), H(6.90, -.05, .42), H(8.62, -.05, .40), H(9.56, -.05, .42), F((10.40, -.05), (10.40, 1.4)), F((11.47, .60), (11.47, 1.4)), F((11.60, .45), (11.60, .98)), F((12.12, -.05), (12.12, 1.5)), F((12.72, -.05), (12.72, hi))]; fore = [F((10.40, .52), (11.10, .56)), F((11.60, .72), (12.72, .70)), F((11.47, .96), (12.72, .94))]
    slip = [F((7.02, .125), (7.86, .125)), F((7.02, -.05), (7.02, .125)), F((7.86, -.05), (7.86, .125)), F((7.40, -.05), (7.40, .125))]; small = [cover(6.02, 6.18, .10, .28, .02), cover(6.36, 6.62, .14, .32, .02), cover(9.02, 9.22, .22, .36, .02), cover(10.62, 10.86, .22, .40, .03), cover(11.72, 12.00, .18, .42, .03), cover(12.22, 12.60, .28, .56, .03), circle(11.42, .27, .030)]
    detail(ch, hoops, small + fore, hoops, (), [(6.5, .22), (8.1, .3), (9.8, .18), (10.9, .30), (11.9, .60), (12.4, .20)], small[3:6]); gap(ch, slip, .0052, .34); screws(ch, [q + [.018, 0] for q in hoops], .042, a=.22); ch.mix(ch.lines([np.stack([11.70 + .13 * np.cos(q := np.linspace(0, 6.2832, 33)), .765 + .048 * np.sin(q)], 1)], .0045), BLACK, .16); ch.mix(ch.dots([(11.65, 1.07)], .016), rgb('1b1d20'), .85)
    # guide marks for the refuelling boom
    M = [[(7.39, .285), (7.50, .290)], [(7.392, .285), (7.42, .060)], [(7.68, .250), (7.77, .252)], [(7.684, .250), (7.71, .095)], [(7.97, .212), (8.035, .236)], [(7.974, .212), (8.00, .090)], [(7.44, .052), (8.02, .098)], [(8.03, .234), (8.45, .165), (9.00, .100)], [(8.78, .245), (8.82, .115)]]; ch.mix(ch.lines([F(*q) for q in M], .020), PAPER, .78)
    if L or True: stick(ch, emblem(), 11.415, .555, .550, -1)
    for q, w, t in ((9.92, .16, 'NO STEP'), (12.30, .12, 'NO STEP'), (6.70, .26, 'NO STEP')): label(ch, t, q, w, .024, PAPER, -1, a=.7)
    J = hoops + fore; wear(ch, J); ch.mix(smooth(12.80, 13.10, z) * np.clip(.3 + ch.noise(.05, 7, 81) * .5, 0, 1) * .25, rgb('2a2928'))


# ---------------------------------------------------------------- conformal tanks (from the outer edge upwards)
def triangle(n=260):
    def dr(d, k): q = n * k / 100; d.polygon([(2 * q, 6 * q), (98 * q, 6 * q), (50 * q, 97 * q)], fill=T8(rgb('c6cdd1')))
    return picture(n, n, dr, 3)


def tank(ch, side):
    L = side == 'L'; z, v = grid(ch); ch.col[:] = DARK; hi = ch.hi[1] + .02; seam = geom_curve(F((5.605, -.02), (5.615, .15), (5.638, .42), (5.66, .70), (5.695, 1.0), (5.74, hi))); hoop = lambda a: F((a, -.02), (a + .044, .52), (a + .075, .90), (a + .09, hi))
    doors = [(5.69, 5.97, .117, .450), (6.22, 6.487, .117, .450), (6.873, 7.123, .103, .433), (7.40, 7.65, .117, .410), (7.683, 7.95, .117, .410), (8.327, 8.633, .120, .430), (9.00, 9.277, .120, .400), (9.59, 9.87, .110, .390)] + ([] if L else [(6.585, 6.745, .070, .380)]); C = [cover(*q, .045) for q in doors]
    J = [hoop(7.983), hoop(8.26), F((10.87, -.02), (10.91, .60), (10.94, hi))]; nose = [geom_curve(F((5.0, .08), (5.007, .21), (5.07, .275), (5.20, .32), (5.377, .377), (5.567, .383)))]; up = [cover(6.05, 6.42, .62, .86, .04), cover(7.05, 7.42, .66, .90, .04), cover(8.75, 9.12, .60, .80, .04), cover(9.95, 10.25, .20, .42, .04)]
    detail(ch, J, up, J, (), [(6.1, .53), (6.98, .52), (8.48, .50), (9.14, .47), (10.4, .28), (7.31, .273)], k=JOINTS); gap(ch, C, .0046, COVERS); gap(ch, J, .0046, COVERS * .8); gap(ch, nose, .0044, COVERS * .7); screws(ch, [F((9.62, .372), (9.84, .372)), F((11.0, .10), (11.04, .55)), J[2] - [.02, 0]], .034, .0032, 1.1); screws(ch, C, .055, .0026, .55, 0.)
    # sealing strip and screws where the front section joins, seal along its foot
    ch.mix(ch.lines([seam], .016), SEAL, .90); screws(ch, [seam - [.028, 0], seam + [.028, 0]], .034, .0040, 1.6, 0., SEAL); ch.mix(ch.lines([F((4.66, .006), (5.60, .006))], .010), SEAL, .70); ch.mix(ch.lines([F((4.985, .19), (4.985, .33))], .006), SEAL, .55)
    stick(ch, triangle(), 5.424, .185, .205, 1, -11 * (1 if L else -1), .92); label(ch, 'DANGER', 5.424, .245, .022, INK, 1, 11 * (1 if L else -1), 1.2); label(ch, 'EJECT', 5.424, .213, .020, INK, 1, 11 * (1 if L else -1), 1.1); label(ch, 'WARNING', 5.430, .318, .022, PAPER, 1, 11 * (1 if L else -1), .8); label(ch, 'CANOPY', 5.345, .150, .020, PAPER, 1, -64 * (1 if L else -1), .7); label(ch, 'SEAT', 5.500, .175, .020, PAPER, 1, 70 * (1 if L else -1), .7)
    if L:          # vent of the auxiliary power unit's compartment: a white frame round a black opening with cut corners
        q = cover(6.523, 6.840, .103, .460, .030); ch.mix(ch.poly([q]), PAPER, .95); ch.mix(ch.lines([q], .006), BLACK, .45); a, b, c, d = 6.570, 6.792, .145, .425; n, m = .030, .045; o = F((a + n, c), (b - n, c), (b - n, c + m), (b, c + m), (b, d - m), (b - n, d - m), (b - n, d), (a + n, d), (a + n, d - m), (a, d - m), (a, c + m), (a + n, c + m)); ch.mix(ch.poly([o]), rgb('0f1012')); ch.mix(ch.dots([(6.545, .125), (6.818, .125), (6.545, .440), (6.818, .440), (6.545, .28), (6.818, .28)], .006), INK, .8)
    ch.mix(ch.dots([(7.31, .273)], .011), PAPER, .8); [label(ch, t, 7.31, .235 - .026 * k, .017, PAPER, a=.75) for k, t in enumerate(('GROUND HERE', 'BEFORE FUELING'))]
    q = F((9.46, .352), (9.476, .322), (9.46, .290), (9.444, .322)); ch.mix(ch.poly([q + (q - q.mean(0)) * .35]), PAPER, .9); ch.mix(ch.poly([q]), RED, .95); [label(ch, t, 9.46, .250 - .026 * k, .018, PAPER, a=.85) for k, t in enumerate(('SERVICE ONLY WITH', 'JP-8 FUEL'))]
    for a, b, c, _ in doors: label(ch, 'FUEL ACCESS', (a + b) / 2, c - .034, .014, PAPER, a=.55)
    wear(ch, J)


# ---------------------------------------------------------------- underside
def under(ch):
    ch.col[:] = LIGHT; z, v = grid(ch); hi = ch.hi[1] + .02; J = [ring(q, -.02, hi) for q in (6.27, 7.17, 7.85, 8.82, 9.94, 11.37, 12.30)]; B = lambda a, b, c, d: bx(v_un, a, b, c, d); small = [B(7.28, 7.52, 1.12, 1.30), B(7.60, 7.84, 1.12, 1.30), B(7.0, 7.12, .92, 1.10), B(9.28, 9.48, .84, 1.02), B(9.58, 9.78, .84, 1.02), B(10.30, 10.62, .84, 1.0), B(11.98, 12.20, .84, 1.0)]
    detail(ch, J, small, J, (), [(q, v_un(q, r)) for q, r in ((8.2, 1.0), (10.1, .92), (11.1, .95), (12.5, .92))], small); q = B(11.50, 11.72, .845, 1.015); ch.mix(ch.poly([q]), rgb('2a2d31'), .96); a, b = v_un(11.61, .845), v_un(11.61, 1.015); ch.mix(ch.lines([F((11.50 + .055 * k, a), (11.50 + .055 * k, b)) for k in (1, 2, 3)] + [F((11.50, lerp(a, b, k / 4)), (11.72, lerp(a, b, k / 4))) for k in (1, 2, 3)], .006), rgb('8a9096'), .75); ch.mix(ch.lines([q], .008), SEAL, .7)          # flares and chaff
    wear(ch, J)


def belly(ch):
    """air duct and engine bay, from the bottom line upwards"""
    ch.col[:] = LIGHT; z, v = grid(ch); hi = ch.hi[1] + .02; R = lambda q, a=-.05, b=hi: F((q, a), (q, b)); P = lambda *p: path(v_bel, p); Q = lambda *p: path(v_bsd, p); B = lambda a, b, c, d: bx(v_bel, a, b, c, d); D = lambda a, b, c, d: bx(v_bsd, a, b, c, d)
    J = [R(4.87), R(5.59), R(6.27, .28), R(7.17), R(8.82), R(9.94), R(11.37), R(12.55)]; along = [Q((4.87, -.32), (7.17, -.30)), Q((8.82, -.05), (11.37, .02)), P((9.94, .30), (12.55, .28)), Q((11.37, -.02), (12.55, .06))]
    nose = [P((4.72, .0), (4.72, .235), (6.25, .235), (6.25, .0))]; main = [P((7.17, .12), (8.80, .12)), Q((7.20, -.19), (8.80, -.14)), R(7.20, float(v_bel(7.20, .12)), float(v_bsd(7.2, -.19))), R(8.80, float(v_bel(8.80, .12)), float(v_bsd(8.8, -.14))), P((7.98, .12), (7.98, .52))]
    small = [D(5.05, 5.32, -.12, .02), D(5.72, 6.02, -.46, -.22), D(6.40, 6.72, -.42, -.18), D(6.80, 7.08, -.42, -.18), B(8.90, 9.18, .40, .58), B(9.28, 9.50, .40, .58), B(9.58, 9.84, .40, .58), D(8.95, 9.35, .02, .13), D(10.10, 10.46, -.16, .0), D(10.60, 10.90, -.16, .0), D(11.50, 11.86, -.10, .10), D(11.98, 12.36, -.06, .12), B(11.55, 11.85, .10, .28), B(12.00, 12.34, .10, .26), D(12.62, 12.98, .0, .2)]
    detail(ch, J + along, small, J + along, (), [(q, v_bel(q, r)) for q, r in ((5.4, .35), (6.5, .3), (9.1, .2), (9.7, .22), (10.6, .2), (11.2, .34), (12.4, .34), (12.8, .2))] + [(q, v_bsd(q, r)) for q, r in ((5.9, -.1), (7.6, .0), (9.7, -.12), (10.98, -.1), (12.9, .1))], small + [np.concatenate([nose[0], nose[0][:1]])]); gap(ch, nose + main, .0056, .36); screws(ch, [q + [.02, 0] for q in J], .045)
    for a, b, c, d, n in ((6.45, 6.66, .02, .12, 5), (9.98, 10.12, .05, .15, 4)): g = np.array([(a, v_bsd(a, c)), (b, v_bsd(b, c)), (b, v_bsd(b, d)), (a, v_bsd(a, d))]); ch.mix(ch.poly([g]), rgb('23262a'), .95); ch.mix(ch.lines([np.array([g[0] + (g[1] - g[0]) * k, g[3] + (g[2] - g[3]) * k]) for k in (np.arange(n) + .5) / n], .007), rgb('83898e'), .85)          # cooling air
    for q, r in ((8.98, .16), (10.7, .10)): c = v_bsd(q, -r); ch.mix(ch.poly([cover(q, q + .10, c, c + .045, .010)]), rgb('1b1d20'), .9)
    J = J + along; wear(ch, J); ch.mix(smooth(.78, .3, v) * smooth(8.9, 9.4, z) * np.clip(.15 + ch.noise(.05, 12, 82) * .55, 0, 1) * .22, rgb('5a5348')); ch.mix(smooth(12.6, 13.1, z) * np.clip(.35 + ch.noise(.05, 7, 81) * .5, 0, 1) * .28, rgb('3a3734'))
    for q in (8.84, 9.96, 11.39): streaks(ch, q, .16)


def shelf(ch):
    """side of the shelf behind the wing (z, y)"""
    ch.col[:] = LIGHT; J = [ring(q, ch.lo[1], ch.hi[1]) for q in (10.42, 11.37, 12.20)]; detail(ch, J, [F((9.8, .49), (12.95, .47))], J); ch.mix(ch.poly([cover(a, a + .075, .338, .350, .006) for a in (10.52, 11.57)]), rgb('1b1d20'), .9); wear(ch, J, .8, .06)


# ---------------------------------------------------------------- tail
def ridge(ch, side):
    L = side == 'L'; ch.col[:] = LIGHT; z, v = grid(ch); lo, hi = ch.lo[1] - .02, ch.hi[1] + .02; J = [F((q, lo), (q, hi)) for q in (10.42, 11.375, 12.98, 13.60)]; small = [cover(11.95, 12.35, 1.34, 1.50, .025), cover(12.45, 12.86, 1.12, 1.26, .025), cover(10.55, 10.85, 1.08, 1.24, .025)]; detail(ch, J, small + [F((11.375, 1.10), (13.60, 1.16))], J, (), [(10.9, 1.35), (12.7, 1.45), (13.3, 1.18)], small); gap(ch, [F((13.60, lo), (13.60, hi))], .005, .25); screws(ch, [q + [.018, 0] for q in J], .040)
    label(ch, 'DRAG CHUTE', 13.90, 1.485, .020, a=.8); wear(ch, J, .8, .10); ch.mix(smooth(14.08, 14.16, z) * .35, rgb('6f7478'))


def fin(ch, side):
    """fin, rudder and cap (z, y)"""
    L = side == 'L'; s = 1 if L else -1; ch.col[:] = LIGHT; z, y = grid(ch); le, te, cut = A.fin_le, A.fin_te, A.fin_cut; d = (z - le(y)) * .687
    lead = np.array([(float(le(q)) + k, q) for q, k in ((1.50, .415), (1.55, .40), (2.0, .30), (2.45, .26), (2.75, .24), (3.10, .175), (3.14, .27), (3.22, .20), (3.48, .30))]); lead = F((11.43, 1.50), (11.45, 1.55), (11.85, 2.0), (12.3, 2.45), (12.6, 2.75), (12.9, 3.09), (13.05, 3.10), (13.0, 3.22), (13.34, 3.50))
    spar = [np.array([(float(cut(q)) - .10, q) for q in (1.50, 3.48)]), np.array([(float(cut(q)) - .62, q) for q in (1.50, 2.72)])]; ribs = [F((float(le(q)) + .30, q), (float(cut(q)) - .02, q)) for q in (2.13, 2.72, 3.24)]; tip = [F((13.0, 3.505), (14.6, 3.505))]
    rud = [F((float(cut(q)) + .03, q), (float(te(q)) - .02, q)) for q in (2.05, 2.62, 3.10)]; detail(ch, spar + tip, ribs + rud + [circle(12.05, 1.78 + .70, .05)], spar, (), [(12.9, 2.2), (13.3, 2.5), (12.4, 2.05)]); ch.mix(ch.lines([lead], .0075), SEAL, .75); ch.mix(ch.lines([lead + [.010, 0]], .004), BLACK, .16); screws(ch, [lead[:6] + [.03, 0], spar[0] + [.03, 0]], .042)
    gap(ch, [np.array([(float(cut(q)) + .004, q) for q in np.linspace(1.56, 3.49, 5)])], .010, .45); gap(ch, [F((float(cut(k)), k), (float(te(k)), k)) for k in (1.572, 3.492)], .008, .40)
    stick(ch, number('6728', INK), 12.200, 1.806, .310, 1, 1.4 * s, .96); label(ch, '2', 12.62, 2.53, .040, a=.9); ch.mix(ch.dots([(12.54, 2.62), (12.62, 2.62), (12.62, 2.70)], .008), INK, .55)
    if not L: ch.mix(smooth(-.004, .004, z - cut(y)) * (y < 3.492) * (y > 1.572), LIGHT * 1.05, .8)          # the rudder on the right side is a little lighter
    wear(ch, spar + tip, .7, .12); ch.mix(smooth(.030, .004, d) * .35, SEAL)


def vent(ch):
    ch.col[:] = LIGHT; z, y = grid(ch); J = [F((10.2, -.44), (11.45, -.36)), F((10.75, -.40), (10.85, -.90))]; detail(ch, J, (), J); wear(ch, J, .8, .06); ch.mix(np.clip(ch.noise(.06, 8, 9) * .5, 0, 1) * smooth(-.6, -.35, y) * .15, rgb('5a554e'))


# ---------------------------------------------------------------- wings
HINGE = lambda x: 7.45 + (np.asarray(x, float) - 1.39) * .7072          # leading-edge flap: its rear edge
def wing(ch, up, side):
    z, x = grid(ch); h = half(ch); W = F; ch.col[:] = DARK if up else LIGHT; le = S.wing_le; line = lambda f, a, b, n=9: W(*[(float(f(q)), q) for q in np.linspace(a, b, n)]); hz = A.hinge
    spars = [line(lambda q: lerp(HINGE(q), hz(q), k), 1.40, 4.58) for k in (.30, .62, .88)]; ribs = [W((float(HINGE(q)), q), (float(hz(q)) - .01, q)) for q in (1.78, 2.40, 3.05, 3.69, 4.25)]; slat = [W((float(le(q)) + .02, q), (float(HINGE(q)), q)) for q in (2.15, 2.95, 3.72)]; small = [closed(W((9.0, 1.95), (9.3, 1.95), (9.3, 2.15), (9.0, 2.15))), closed(W((8.55, 2.60), (8.80, 2.60), (8.80, 2.78), (8.55, 2.78)))]
    te = [W((hz(3.69) + .02, 3.695), (ZT, 3.695)), W((10.02, 3.95), (10.5, 3.95))]; flap = [W((10.10, 1.75), (10.52, 1.75)), W((10.16, 2.55), (10.52, 2.55)), W((10.22, 3.20), (10.52, 3.20)), W((10.42, 1.15), (10.42, 3.66))]
    detail(ch, spars[:1] + ribs[1:4] + te[:1], spars[1:] + slat + flap + small + te[1:], spars[:1] + ribs[1:4], (), [(8.9, 1.7), (9.3, 2.2), (9.55, 2.8), (9.6, 3.6), (9.8, 4.2), (8.4, 2.2)], small); gap(ch, [line(HINGE, 1.39, 4.60)], .0056, .34); screws(ch, [line(lambda q: HINGE(q) + .028, 1.45, 4.55), line(lambda q: hz(q) - .03, 1.45, 4.55)], .042)
    ch.mix(np.exp(-((z - hz(x) - .004) / .012) ** 2) * (x > A.XK) * (x < A.XJ), BLACK, .42 * GAPS); ch.mix(ch.lines([W((float(hz(k)), k), (ZT, k)) for k in (A.XK + .002, A.XJ)], .009), BLACK, .40 * GAPS)          # around the flaperon
    if up:
        ch.mix(ch.lines([line(lambda q: float(HINGE(q)) - .055, 1.60, 3.30)], .0070), SEAL, .30)
        if side == 'L': decal(ch, emblem(), 9.40, h * 3.15, .72, .72, 1, 0)
        label_x(ch, 'NO STEP', 10.36, h * 2.60, .030, PAPER, .6); label_x(ch, 'NO STEP', 7.62, h * 2.05, .026, PAPER, .5)
    else:
        for q in (1.80, S_XP1, S_XP2): gap(ch, [W((8.55 + (q - 1.8) * .12, q), (10.0, q))], .004, .20)
        ch.mix(ch.dots([(a, b) for b in (1.80, S_XP1, S_XP2) for a in (8.75 + (b - 1.8) * .12, 9.15, 9.62)], .016), INK, .55); label_x(ch, 'NO STEP', 10.36, h * 2.60, .030, INK, .5, -1)
    wear(ch, spars[:1] + ribs[1:4]); d = (z - le(x)) * .768; ch.mix(smooth(.020, .003, d) * (z < hz(x)) * .30, SEAL if up else PAPER); streaks(ch, np.where(x < 3.69, hz(x) + .012, 99), .30)


S_XP1, S_XP2 = 3.05, 3.99          # pylons (details.py)


def label_x(ch, t, z, x, h, col, a, side=1): im, r = text(t, col, h=48); decal(ch, im, z, x, h * r, h, side, 0, 0, a * PRINT)


def tailplane(ch, up):
    z, x = grid(ch); h = half(ch); ch.col[:] = DARK if up else LIGHT; le, te = A.stab_le, A.stab_te; W = F; at_ = lambda k, a=1.08, b=2.93: W(*[(float(le(q)) + k(q), q) for q in np.linspace(a, b, 9)])
    J = [at_(lambda q: np.interp(q, [1.1, 2.9], [.62, .30])), at_(lambda q: np.interp(q, [1.1, 2.9], [1.75, .55]))]; ribs = [W((float(le(q)) + .5, q), (float(te(q)) - .03, q)) for q in (1.55, 2.10, 2.57)]; detail(ch, J, ribs, J); screws(ch, J, .042)
    if up:          # white lines: along the leading edge and behind it
        d = z - le(x); ch.mix(smooth(.046, .040, d), PAPER, .90); c = le(x) + np.interp(x, [1.1, 2.91], [.430, .105]); ch.mix(smooth(.0385, .0325, np.abs(z - c)), PAPER, .92); label_x(ch, 'NO STEP', 13.4, h * 1.95, .030, PAPER, .55)
    wear(ch, J, .8, .10)


# ---------------------------------------------------------------- small parts
def brake(ch, up): ch.col[:] = DARK if up else LIGHT; detail(ch, [], [ring(q, ch.lo[1], ch.hi[1]) for q in (13.25, 13.6)]); screws(ch, [F((13.02, ch.lo[1]), (13.02, ch.hi[1]))], .04); wear(ch, [], .9, .05)
def brakein(ch):
    """inner side of the air brakes: light primer, lightening holes in two rows"""
    z, x = grid(ch); ch.col[:] = rgb('b9bdb9'); a, b = ch.lo[1], ch.hi[1]; L = [F((13.0, q), (13.92, q)) for q in (a + .035, (a + b) / 2, b - .035)] + [ring(q, a, b) for q in (13.02, 13.25, 13.48, 13.70, 13.90)]; ch.mix(ch.lines(L, .012), rgb('8b908e'), .7); q = [(13.365, .25), (13.59, .25), (13.80, .25), (13.135, .25), (13.135, .75), (13.365, .75), (13.59, .75)]; ch.mix(ch.dots([(c, lerp(a, b, k)) for c, k in q], .046), rgb('151719'), .95); ch.mix(np.clip(ch.noise(.10, 2, 4), 0, 1) * .18, rgb('4a4b48'))


def launch(ch):
    """missile launchers: at the wing tips bare brown-grey metal with light fittings (u < 2.8), under the wings painted"""
    u, w = grid(ch); a, b = ch.lo[1], ch.hi[1]; tip = u < 2.8; ch.col[:] = blend(np.broadcast_to(LIGHT * .98, ch.col.shape).copy(), rgb('57504e'), tip.astype(np.float32)); m = (a + b) / 2
    J = [ring(q + o, a, b) for o in (0, 3.0) for q in (.30, .62, 1.05, 1.62, 2.10, 2.42)]; detail(ch, J, [F((0, q), (2.75, q)) for q in np.linspace(a, b, 7)[1:-1]] + [F((3.0, q), (5.75, q)) for q in np.linspace(a, b, 7)[1:-1]], J, k=.6)
    g = np.random.default_rng(4); ch.mix(ch.dots(np.stack([g.uniform(.05, 2.65, 44), g.choice(np.linspace(a, b, 7)[1:-1] + .012, 44)], 1), .0042), rgb('b5b0a7'), .50); ch.mix(ch.poly([cover(q, q + r, w0, w0 + .030, .006) for q, r in ((.38, .16), (.86, .10), (1.30, .22), (1.92, .12)) for w0 in np.linspace(a + .02, b - .05, 5)]), rgb('1c1b1b'), .80); ch.mix(ch.poly([np.array(rect(q, q + .035, a, b)) for q in (.02, 2.52)]), rgb('b8b3aa'), .55)
    ch.mix(ch.poly([cover(3.0 + q, 3.0 + q + r, w0, w0 + .024, .005) for q, r in ((.40, .14), (1.32, .20)) for w0 in (a + .06, b - .10)]), rgb('2a2c2f'), .8); wear(ch, [], 1.1, .02)


def pylon(ch):
    ch.col[:] = LIGHT * .99; a, b = ch.lo[1], ch.hi[1]; J = [ring(q, a, b) for q in (8.75, 9.10, 9.72, 10.10)]; detail(ch, J, [F((8.2, w), (10.6, w)) for w in np.linspace(a, b, 5)[1:-1]], J); ch.mix(ch.dots([(q, w) for q in np.arange(8.5, 10.3, .30) for w in np.linspace(a, b, 9)[1::2]], .008), INK, .6); wear(ch, [], 1., .02)


def frame(ch):
    """black frame of the canopy with its light screws (z - or the way from the top - along, two rows)"""
    u, w = grid(ch); ch.col[:] = rgb('15171a'); bow = w < .35; ch.mix(ch.dots([(q, .20 + s * r) for s in (1, -1) for r, o in ((.047, 0), (.022, .017)) for q in np.arange(.02 + o, .90, .034)], .0062), rgb('c4c8c9'), .88)
    q = np.arange(4.56, 5.70, .034); y = lambda z: float(np.interp(z, [4.50, 4.75, 5.05, 5.30, 5.50, 5.62, 5.70, 5.72], [.058, .060, .064, .054, .040, .028, .012, .004])); ch.mix(ch.dots([(c, .45 + y(c) * k) for c in q for k in ((.26, .74) if y(c) > .045 else (.5,))], .0060), rgb('c4c8c9'), .85)


def panel(ch):
    """instrument panel of the F-16V: two screens at the sides, the large one in the middle that this version is known for, the key pad under the head-up display"""
    ch.col[:] = rgb('2b2e31'); ln = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a); G_, C, Y_, B_ = rgb('4fd07a'), rgb('d8dad6'), rgb('d9b23c'), rgb('3b8fb0'); ch.mul((1 + .05 * ch.noise(.05, 1, 3)).astype(np.float32)); g = np.random.default_rng(9)
    def screen(x, y, w, h, keys=5):
        ch.mix(ch.poly([cover(x - w / 2 - .017, x + w / 2 + .017, y - h / 2 - .017, y + h / 2 + .017, .006)]), rgb('17191b')); ch.mix(ch.poly([np.array(rect(x - w / 2, x + w / 2, y - h / 2, y + h / 2))]), rgb('0a1512')); t = np.linspace(-.8, .8, keys)
        ch.mix(ch.dots([(x + k * w / 2, y + s * (h / 2 + .008)) for k in t for s in (1, -1)] + [(x + s * (w / 2 + .008), y + k * h / 2) for k in t for s in (1, -1)], .0034), rgb('8d9196'), .8)
    for s in (-1, 1): screen(s * .190, .150, .104, .104)
    c = F((-.190, .118)); ln([c + .040 * k * np.stack([np.sin(q := np.linspace(-1.1, 1.1, 15)), np.cos(q)], 1) for k in (.8, 1.6)] + [np.array([c, c + [.055 * np.sin(k), .078 * np.cos(k)]]) for k in (-.7, 0, .7)], .0016, G_, .75); ch.mix(ch.dots([(-.205, .172), (-.176, .160)], .0032), G_, .9); ln([circle(.190, .150, r) for r in (.018, .036)] + [np.array([(.190, .112), (.190, .188)])], .0016, G_, .7); ch.mix(ch.dots([(.205, .170), (.178, .140)], .0032), Y_, .9)
    screen(0, .076, .150, .112, 6); m = np.array(rect(-.072, .072, .024, .078)); ch.mix(ch.poly([m]), rgb('5d4a33'), .85); ch.mix(ch.poly([np.array(rect(-.072, .072, .078, .128))]), rgb('2f6e93'), .85); ln([F((-.040, .078), (-.010, .078)), F((.010, .078), (.040, .078))], .0024, Y_); ln([F((-.052, .036), (-.052, .118)), F((.052, .036), (.052, .118))], .0016, C, .8); ln([circle(0, .032, .022)], .0016, C, .6)
    ch.mix(ch.poly([cover(-.070, .070, .165, .245, .008)]), rgb('3a3e42')); ch.mix(ch.dots([(-.045 + .022 * i, .182 + .018 * j) for i in range(5) for j in range(3)], .0062), rgb('16181a')); ch.mix(ch.poly([np.array(rect(-.055, .055, .230, .240))]), rgb('1f4a2c'), .9)
    for x, y in ((.105, .230), (-.105, .230), (.250, .055), (-.250, .055)): ch.mix(ch.dots([(x, y)], .019), rgb('15171a')); ln([circle(x, y, .015)], .0018, C, .6); k = g.uniform(-2, 2); ln([np.array([(x, y), (x + .012 * np.sin(k), y + .012 * np.cos(k))])], .0024, C)
    ch.mix(ch.dots(np.stack([g.uniform(-.27, .27, 46), g.choice([.010, .020, .262], 46)], 1), .0036), rgb('c9cbc8'), .5); ch.mix(ch.dots(np.stack([np.linspace(-.10, .10, 6), np.full(6, .264)], 1), .0046), rgb('b03328'), .85)


COLOURS = dict(black='15171a', cockpit='565c60', console='2c2f32', seat='2b2c2d', cushion='4b4a3e', suit='5d6350', glove='44483b', helmet='5c625e', visor='14120f', mask='34373a', metal='75726c', light_l='c01818', light_r='14a048', light_w='e6e4d4', dark='2d3034', rail='57504e', white='d9dbd8', probe='8f9496', yellow='c29a22', harness='6f6d55', boot='1b1a19', skin='9fa5a9', frame='15171a', belly='9fa5a9', lens='141d29',
               red='a01c1c', top='515963', seal='b9c1c6', rubber='1c1d1e', steel='777168', tank='515963', tip='9da2a4')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n in ('front', 'top', 'tank', 'ridge', 'fin'): globals()[n](ch, side)
    elif n in ('under', 'belly', 'vent', 'brakein', 'launch', 'pylon', 'frame'): globals()[n](ch)
    elif n == 'side': shelf(ch)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('stabU', 'stabL'): tailplane(ch, n[-1] == 'U')
    elif n in ('brakeU', 'brakeL'): brake(ch, n[-1] == 'U')
    elif n == 'ductin': z = ch.pos[..., 2]; c = blend(np.broadcast_to(LIGHT * .98, ch.col.shape).copy(), rgb('c9c5b6'), smooth(4.22, 4.40, z)); ch.col[:] = blend(c, rgb('1a1b1d'), smooth(7.0, 8.7, z)); detail(ch, [ring(q, -1, 9) for q in (5.4, 6.4, 7.4)], (), [np.zeros((2, 2))]); weather(ch, 1.5, 1.5)
    elif n == 'fan': u, v = grid(ch); r, t = np.hypot(u, v), np.arctan2(v, u); ch.col[:] = rgb('17181a'); m = smooth(.120, .135, r) * smooth(.455, .435, r); ch.mix(m * (.5 + .5 * np.sin(t * 24 + r * 11)), rgb('6d7072'), .75); ch.mix((np.abs(np.sin(t * 12)) < .10) * m, rgb('8d9092'), .5); ch.mix(smooth(.120, .105, r), rgb('8b8e90'), .8)
    elif n == 'chute': x, y = grid(ch); ch.col[:] = rgb('4d5347'); ch.mul((1 + .30 * ch.noise(.03, 1, 5)).astype(np.float32)); ch.mix(ch.lines([F((-.02, 1.10), (.16, 1.52)), F((.16, 1.12), (-.02, 1.50)), F((.05, 1.08), (.06, 1.54))], .020), rgb('8d8a5a'), .8); ch.mix(ch.dots([(.05, 1.42)], .026), rgb('b8602c'), .85)
    elif n == 'panelF': panel(ch)
    elif n == 'sw': swatches(ch)
    elif n in ('dark', 'skin'): ch.col[:] = {'dark': rgb('232528'), 'skin': LIGHT}[n]; ch.cov[:] = 1
    else: ch.col[:] = LIGHT


coat.setup(atlas={'nose': ('front', 'brakeU', 'brakein'), 'wing': ('wingU', 'wingL', 'fin', 'stabU', 'side', 'launch', 'pylon', 'ductin'), 'body': None}, dmax=360, dens=dict(ductin=.30, fan=.5, sw=1.6, panelF=2.2, pylon=.7, launch=.8, dark=.2, skin=.4, brakein=.7, brakeU=.8, brakeL=.8, wingL=.85, stabL=.85, under=.85, vent=.7, side=.8), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS, gaps=GAPS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'f16_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
