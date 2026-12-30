"""F-22A: the paint work (tools: kit/coat.py). Two shades of grey with soft patches after a photograph from above, lighter bands along the edges
of the upper side, darker ones below, saw-toothed panel joints, low-visibility markings, white weapon bays, heat-stained nozzles."""
import os, hashlib, functools
from scipy.interpolate import CubicSpline
import numpy as np, cv2
import shape as S, airframe as A, bays as B
from shape import smooth, lerp, _t, ZL, ZE, WR, ZWL, ZH0, ZN
from kit import geom, coat
from kit.coat import BLACK, WHITE, T8, View, blend, decal, gap, number, path, picture, rect, rgb, ring, simple, streaks, swatches, text, weather

UP, DARK, EDGE, LOW, LEDGE = rgb('84888a'), rgb('5c6064'), rgb('a8aba9'), rgb('807e7a'), rgb('63686c')
INK, PALE, SCREEN, BAY, SEAL = rgb('3d434a'), rgb('9da2a3'), rgb('9a8f73'), rgb('d6d1c4'), rgb('4a4b49')
NO = [np.zeros((2, 2))]       # no rivets: the skin is smooth
detail = functools.partial(coat.detail, w=.0056)
# Measured on photographs: on the wings the joints cannot be made out (0-4 % darker than the coating beside them, only the broad strips over them show), on the nose they are 1-10 %,
# on the underside 12-27 %, for that is where the panels are opened. They are set fainter than that on purpose (see kit/coat.py). JOINTS: see coat.detail, GAPS: see coat.gap,
# WINGS, UNDER: the same as JOINTS for these parts, TAPE: strips over the joints, STRIPS: the light strips beside the hinges, PRINT: stencils
JOINTS, GAPS, WINGS, UNDER, TAPE, STRIPS, PRINT = .14, .30, .09, .26, .28, .30, .7


# ---------------------------------------------------------------- places on the charts of the body: (z, distance from the centre) or (z, height)
CH = None                     # the chart that is being painted


def feat(z):
    r = min(round(z / .02) * .02, 15.7)
    for e in (ZL, ZE, ZWL, ZH0): r = min(r, e - .005) if z <= e else max(r, e + .005)
    return A.feats(r)[2]


def find(z, ax, q, a, b):
    """Chart.find between two columns of pixels"""
    c = (z - CH.lo[0]) * CH.s; i = np.floor(c - .5) + .5; u, v = [CH.find(CH.lo[0] + k / CH.s, ax, q, a, b) for k in (i, i + 1)]; return u + (v - u) * (c - i) if abs(u - v) < .1 else (u if c - i < .5 else v)


def v_up(z, x): f = feat(z); n = f['N']; return find(z, 0, x, 0., n) if z <= ZL or x <= float(_t['nx'](z)) else find(z, 0, x, 0., n - f['E'])
def v_upy(z, y): return find(z, 1, y, 0., feat(z)['N'])
def v_low(z, y): f = feat(z); return find(z, 1, y, 0., f['B'] - f['E2'])
def v_lowx(z, x): f = feat(z); return find(z, 0, x, 0., f['B'] - f['E2'])
def v_top(z, x): return find(z, 0, x, 0., feat(z)['E'])
def v_side(z, y): f = feat(z); return find(z, 1, y, 0., f['H'] - f['E2'])
def over(fn, d): return lambda z, x: fn(z, x) + (d if x == 0 else 0)          # what reaches the centre line goes on beyond it, so that no seam shows
v_up0, v_top0, v_low0 = over(v_up, .05), over(v_top, -.05), over(v_lowx, .05)
def rim(k, z0, z1, off=0.): return np.array([(q, (lambda f: f['N'] - f[k])(A.feats(q)[2]) + off) for q in np.arange(z0, z1, .02)])          # edge of the glass (G) or of its frame (S)


def L(fn, *p): return path(fn, p)
def closed(P): P = np.asarray(P, float); return np.concatenate([P, P[:1]])
def saw(a, b, n, h):
    """zigzag from a to b with n teeth of height h"""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); m = np.array([-d[1], d[0]]); t = np.linspace(0, 1, 2 * n + 1); return a + (b - a) * t[:, None] + m * h * (np.arange(2 * n + 1) % 2)[:, None]


# ---------------------------------------------------------------- soft patches: plan view (z, x), seen from above; fins (z, y)
PATCHES = [
    [(10.35, -2.35), (10.4, -3.1), (10.62, -3.9), (11.3, -4.15), (11.8, -4.55), (12.02, -5.2), (12.4, -5.75), (13.0, -6.02), (13.55, -6.0), (13.95, -5.5), (13.95, -4.85), (13.75, -4.35), (13.75, -3.9), (13.9, -3.4), (13.85, -2.8), (13.5, -2.3), (13.0, -2.08), (12.5, -2.05), (12.0, -2.3), (11.55, -2.45), (11.05, -2.35), (10.7, -2.1)],
    [(10.45, 3.3), (10.85, 3.95), (11.5, 4.3), (11.9, 4.9), (12.4, 5.62), (12.95, 6.0), (13.5, 5.95), (13.85, 5.45), (13.85, 4.8), (13.65, 4.2), (13.8, 3.6), (13.65, 3.1), (13.2, 2.92), (12.6, 3.1), (12.0, 2.95), (11.4, 3.15), (10.85, 2.98)],
    [(9.3, 1.25), (10.1, 1.02), (11.2, 1.08), (12.2, 1.15), (12.75, 1.5), (12.75, 2.05), (12.3, 2.55), (11.5, 2.62), (10.8, 2.3), (10.2, 1.92), (9.6, 1.7)],
    [(6.85, -1.30), (7.25, -.98), (7.8, -1.08), (8.35, -.98), (8.85, -1.30), (8.72, -1.62), (8.2, -1.72), (7.75, -1.95), (7.15, -1.78)],
    [(6.75, 1.20), (7.15, .95), (7.7, 1.05), (8.2, .90), (8.7, 1.12), (8.9, 1.55), (8.5, 1.90), (7.95, 1.80), (7.45, 1.93), (6.95, 1.62)],
    [(10.0, -.12), (10.18, -.55), (10.65, -.62), (11.05, -.86), (11.55, -.70), (11.72, -.30), (11.95, .10), (11.55, .52), (11.05, .40), (10.6, .55), (10.2, .28)],
    [(12.95, -.48), (13.3, -.80), (13.85, -.78), (14.4, -1.05), (15.0, -.95), (15.3, -.58), (14.85, -.36), (14.3, -.45), (13.6, -.33)], [(12.75, .55), (13.2, .36), (13.8, .46), (14.35, .36), (14.95, .62), (14.85, 1.0), (14.3, 1.02), (13.85, 1.20), (13.2, 1.0)],
    [(2.9, .60), (3.6, .78), (4.6, .86), (5.0, .82), (4.6, .68), (3.6, .60)], [(2.7, -.58), (3.5, -.78), (4.4, -.86), (4.9, -.80), (4.4, -.66), (3.4, -.58)], [(.35, -.10), (.7, -.22), (1.15, -.20), (1.35, 0), (1.15, .20), (.7, .22), (.35, .10)]]
STAB = [[(16.35, 2.42), (16.75, 2.62), (17.05, 3.1), (17.2, 3.7), (17.5, 3.98), (18.0, 4.08), (18.22, 3.95), (18.3, 3.5), (18.42, 3.05), (18.15, 2.68), (17.85, 2.4), (17.4, 2.22), (16.8, 2.2)]]
FIN_O = [[(13.72, .55), (13.85, 1.0), (14.15, 1.6), (14.4, 2.15), (14.68, 2.42), (14.95, 2.3), (15.15, 1.85), (15.42, 1.3), (15.68, .8), (15.75, .5), (14.8, .42)]]
FIN_I = [[(13.85, .98), (13.95, 1.22), (14.3, 1.45), (14.42, 1.88), (14.6, 2.17), (15.0, 2.14), (15.1, 1.7), (15.26, 1.32), (15.2, 1.04), (14.7, 1.0), (14.25, .88)]]
_views = {}


def uneven(L_, seed):
    """a rounded outline through the given points that wanders a little to both sides, like paint sprayed by hand"""
    P = np.array(L_, float); t = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0, append=P[:1]), axis=1))); P = np.concatenate([P, P[:1]]); T = np.linspace(0, t[-1], max(24, int(t[-1] / .06)), endpoint=False)
    q = np.stack([CubicSpline(t, P[:, i], bc_type='periodic')(T) for i in (0, 1)], 1); d = np.roll(q, -1, 0) - np.roll(q, 1, 0); n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    a = min(.078, .018 * t[-1]); r = np.random.default_rng(40 + seed); k = np.arange(2, max(4, int(t[-1] / .85)) + 1); w = sum(r.uniform(.5, 1) * np.sin(2 * np.pi * j * T / t[-1] + r.uniform(0, 6.3)) for j in k) / np.sqrt(len(k) * .3); return q + n * (a * w)[:, None]


def patches(ch, L_, axis=0, blur=.045):
    """the darker areas; the same drawing for all charts of a view"""
    k = id(L_)
    if k not in _views: v = View(axis, (0, -7) if axis == 0 else (12.5, 0), (19.2, 14) if axis == 0 else (5, 3.6)); _views[k] = v, v.mask([uneven(q, i) for i, q in enumerate(L_)], blur)
    v, m = _views[k]; return v.put(ch, m)


def grey(ch, under=False):
    """ground colour: lighter and cooler above, warmer below"""
    n = ch.nor[..., 1]; ch.col[:] = blend(np.broadcast_to(LOW, ch.col.shape).copy(), UP, smooth(-.15, .25, n)); m = patches(ch, PATCHES) * smooth(.05, .3, n)
    if not under: ch.mix(m * np.clip(.93 + .05 * ch.noise(.5, 1.5, 71), 0, 1), DARK)


def tape(ch, L_, w=.05, c=EDGE, a=.32): ch.mix(ch.lines(L_, w), c, a * TAPE)          # strips over the joints, of a slightly different shade


def wear(ch, joints=(), amount=1.):
    """uneven sheen of the coating, touched-up places, dirt"""
    g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); area = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(area * .8)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.05, .34), g.uniform(.03, .14); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.02, .02, (4, 2)); f += ch.poly([q], .008).astype(np.float32) / 255 * float(g.choice([-.035, -.025, .025, .035]))
    f += .020 * ch.noise(.22, 1.5, 72) + .012 * ch.noise(.07, 2., 73); ch.mul(f)
    if len(joints): m = cv2.GaussianBlur(ch.lines(joints, .030), (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.2, 2, 31), 0, 1); ch.mix(m * .08 * amount, rgb('55524d'))
    d = np.clip(ch.noise(.055, 8, 32) * .75 + ch.noise(.016, 3, 34) * .45 - .6, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .2, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .13 * amount, rgb("4b463f")); weather(ch, .8 * amount, .38 * amount)


def label(ch, t, z, y, w, s, col=INK, axis=1, rot=0, a=.8, h=40): im, r = text(t, col, h=h); decal(ch, im, z, y, w, w / r, s, axis, rot, a * PRINT)


def star(n=460, dark=True):
    """low-visibility insignia in one colour: a disc with the star left out, outlined bars with a stripe"""
    c = INK if dark else PALE
    def dr(d, k):
        R = n * k / 4.5; cx, cy = n * k / 2, R * 1.14; top = cy - R * .31; w = R / 7.5; X = lambda q: cx + q * R
        for s in (1, -1): a, b = sorted((X(s * .93), X(s * 2.1))); d.rectangle([a, top - w * .5, b, top + R / 2 + w * .5], fill=T8(c)); [d.rectangle([a + (w if s < 0 else 0), top + u * R, b - (w if s > 0 else 0), top + v * R], fill=(0, 0, 0, 0)) for u, v in ((.06, .19), (.31, .44))]
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=T8(c)); d.polygon([(cx + R * r * np.sin(t), cy - R * r * np.cos(t)) for r, t in ((.93 if i % 2 == 0 else .355, np.pi * i / 5) for i in range(10))], fill=(0, 0, 0, 0))
    h = int(n / 4.5 * 2.28); return picture(n, h, dr, 3), n / h


# ---------------------------------------------------------------- upper side
def up(ch, side):
    s = 1 if side == 'L' else -1; grey(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; P = lambda *p: path(v_up0, p); poly = lambda *p: path(v_up0, closed(p))
    sill, glass = rim('S', 2.565, 5.718), rim('G', 2.738, 5.32); m = ch.poly([np.concatenate([sill, glass[::-1]])]); ch.mix(m, EDGE, .75)
    rad = P((1.40, .645), (1.64, .41), (1.50, .20), (1.64, .0)); m = ch.poly([np.concatenate([rad, [(1.66, 9), (-1, 9), (-1, -1), (1.40, -1)]])], .003); ch.mix(m, rgb('808486'), .55)
    band = lambda w: 1 - smooth(w - .004, w + .004, (z - (ZL + (x - .95) * (ZE - ZL) / 1.05)) * .777); deck = (z > ZL) * smooth(.94, .96, x); ch.mix(band(.17) * deck, EDGE, .9)
    hexa = poly((5.90, 1.46), (6.02, 1.60), (6.44, 1.60), (6.63, 1.30), (6.48, 1.10), (6.18, 1.10)); small = poly((5.40, .985), (5.72, .965), (5.78, .80), (5.45, .815)); vent = poly((6.10, .0), (6.10, .155), (6.60, .15), (6.60, .0)); vent2 = poly((6.17, .0), (6.17, .10), (6.53, .10), (6.53, .0)); a, b = .33, .72
    by = np.concatenate([path(v_up, saw((6.70, a), (6.70, b), 4, -.035)), path(v_up, saw((7.22, b), (7.22, a), 4, -.035)), path(v_up, [(6.70, a), (6.70, a + .001)])])
    maj = [rad, P((2.60, .70), (2.72, .42), (2.47, .0)), P((1.64, .41), (2.72, .415)), P((1.52, .57), (2.6, .665), (3.6, .72), (4.4, .755), (5.6, .765), (6.65, .765)), sill, P((5.57, .43), (5.88, .42), (6.07, .19), (5.90, .0)), P((6.65, .0), (6.65, 2.06)), P((5.08, 1.10), (5.96, 2.02)), hexa, small, by, vent]
    mnr = [P((5.28, 1.12), (6.13, 2.03)), P((5.12, .78), (5.40, 1.12), (5.52, .98)), P((5.75, .96), (6.25, .98), (6.60, 1.27)), P((5.55, 1.50), (5.90, 1.50)), P((4.46, .62), (4.55, .755)), P((6.65, .25), (8.52, .245)), P((7.44, .25), (7.44, 1.30), (6.66, 1.42)), P((7.44, 1.30), (8.52, 1.32)), P((6.66, 1.92), (8.52, 1.92)), P((8.02, 1.80), (8.02, 1.92)), vent2, P((3.5, .74), (3.5, .86)), P((3.02, .70), (3.02, .81)), P((5.4, .775), (5.4, .81))]
    tape(ch, [maj[1], rad], .07, a=.34); tape(ch, [sill, P((6.65, .0), (6.65, 2.06)), maj[3], hexa], .055, a=.30); detail(ch, maj, mnr, NO, (), [(q, v_up(q, w)) for q, w in ((2.0, .5), (7.2, 1.6), (8.0, .7), (6.9, 1.1))], [hexa, by, poly((6.70, .78), (7.42, .78), (7.42, 1.28), (6.70, 1.38)), poly((7.48, .28), (8.5, .28), (8.5, 1.28), (7.48, 1.26)), poly((1.70, .02), (2.42, .02), (2.68, .38), (1.70, .38))])
    q = poly((6.05, 1.545), (6.14, 1.56), (6.53, 1.20), (6.44, 1.165)); ch.mix(ch.poly([q]), rgb('1b1c1e'), .96); ch.mix(ch.lines([path(v_up, [(6.05 + k * .39 + .03, 1.55 - k * .37), (6.09 + k * .39 + .02, 1.555 - k * .37)]) for k in np.linspace(.06, .94, 9)], .006), rgb('5b5e60'), .7)          # exhaust of the heat exchanger
    q = poly((5.46, .955), (5.68, .945), (5.72, .825), (5.50, .835)); ch.mix(ch.poly([q]), rgb('3a352b'), .92); ch.mix(ch.lines([path(v_up, [(u, .84), (u - .02, .945)]) for u in np.arange(5.52, 5.72, .035)], .006), SCREEN, .7)
    ch.mix(ch.poly([by]), SCREEN, .42); ch.mix(ch.lines([path(v_up, [(u, a + .02), (u, b - .02)]) for u in np.arange(6.76, 7.19, .055)], .006), rgb('4e4a40'), .55); ch.mix(ch.poly([vent2]), rgb('2a2c2e'), .85); ch.mix(ch.lines([path(v_up, [(u, .0), (u, .09)]) for u in np.arange(6.20, 6.53, .045)], .007), rgb('777b7d'), .8)
    if side == 'R': gun(ch, P, v_up)
    ch.mix(ch.lines([rim('G', 2.745, 5.318, -.004)], .0100), rgb('2a2c2d'), .58); ch.mix(ch.lines([L(v_upy, (2.62, .30), (2.62, .335))], .012), INK, .6)
    label(ch, 'RESCUE', 3.42, .585, .20, s); arrow = L(v_upy, (3.22, .565), (3.30, .60), (3.30, .53), (3.22, .565)); ch.mix(ch.poly([arrow]), INK, .75); label(ch, 'NO STEP', 6.35, -s * 1.86, .17, 1, axis=0, a=.6); label(ch, 'NO STEP', 7.9, -s * 1.66, .17, 1, PALE, axis=0, a=.5); label(ch, 'CUT HERE FOR EMERGENCY RESCUE', 4.35, .62, .40, s, a=.65)
    wear(ch, maj); streaks(ch, np.where(x > .8, 6.55, 99), .5); streaks(ch, np.where(x < .8, 7.24, 99), .5); ch.mix(np.exp(-((v_of(ch) - .012) / .010) ** 2) * (z < ZL) * np.clip(.4 + ch.noise(.1, 4, 74) * .4, 0, 1) * .22, rgb('b4b6b2'))


def v_of(ch): return ((np.arange(ch.cov.shape[0]) + .5 - 3.5 * coat.SS) / ch.s + ch.lo[1])[:, None].repeat(ch.cov.shape[1], 1)
def u_of(ch): return ((np.arange(ch.cov.shape[1]) + .5 - 3.5 * coat.SS) / ch.s + ch.lo[0])[None].repeat(ch.cov.shape[0], 0)


def gun(ch, P, fn):
    """door in front of the gun's muzzle, on the right shoulder"""
    lo, hi = ch.lo[0] + .02, ch.hi[0] - .02; c = lambda *p: path(fn, [(np.clip(a, lo, hi), b) for a, b in p])
    o = c((7.78, 1.64), (7.92, 1.545), (8.2, 1.52), (9.33, 1.52), (9.37, 1.56), (9.37, 1.72), (9.33, 1.76), (8.2, 1.77), (7.92, 1.74), (7.78, 1.64)); ch.mix(ch.poly([o]), EDGE, .30); gap(ch, [o], .0056, .34)
    if lo < 8.4 < hi: gap(ch, [path(fn, saw((8.40, 1.53), (8.40, 1.76), 3, -.05))], .005, .30)
    if hi > 9.3: ch.mix(ch.poly([c((8.60, 1.60), (9.2, 1.60), (9.2, 1.68), (8.60, 1.68), (8.60, 1.60))]), rgb('6d7072'), .25)


def top(ch, side):
    s = 1 if side == 'L' else -1; grey(ch); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; T = lambda *p: path(v_top0, p); poly = lambda *p: path(v_top0, closed(p))
    # raised strip along the spine, lighter; a dark hole at its front end
    strip = poly((11.62, .0), (11.62, .20), (11.80, .265), (14.80, .27), (14.96, .0)); ch.mix(ch.poly([strip], .002), EDGE, .72); hexa = poly((10.37, 1.63), (10.62, 1.385), (10.82, 1.385), (11.03, 1.63), (10.80, 1.86), (10.60, 1.86)); light = poly((10.86, 1.38), (11.65, 1.36), (11.95, 1.60), (11.80, 1.86), (10.92, 1.86), (11.09, 1.63))
    if side == 'L': ch.mix(ch.poly([light], .002), EDGE, .85)
    chev = [T((14.86, .26), (15.10, .0)), T((14.86, .26), (15.07, .62), (14.82, .98), (15.06, 1.30))]; chev += [c + [.10, 0] for c in chev]; rec = poly((9.72, .13), (9.80, .165), (10.10, .165), (10.28, .0), (9.72, .0)); eng = T((10.55, .27), (10.55, 1.30), (12.9, 1.30), (15.05, 1.30))
    maj = [T((8.56, .245), (10.55, .245)), T((9.36, .245), (9.36, 1.43)), T((9.48, .245), (9.48, 1.43)), eng, T((11.80, .27), (11.80, 1.30)), T((11.89, .27), (11.89, 1.30)), hexa, strip, rec, T((8.56, 1.92), (9.86, 1.92), (11.5, 1.90), (12.28, 1.83), (13.12, 1.83)), T((9.84, 1.92), (10.16, 2.22))] + chev
    zz = [path(v_top, saw((q, .38), (q, .88), 5, .035)) for q in (9.70, 9.90, 10.06, 10.24)]; mnr = zz + [T((9.70, .38), (10.24, .38)), T((9.70, .88), (10.24, .88)), T((8.56, 1.32), (9.36, 1.32)), T((9.22, 1.44), (10.55, 1.44)), T((9.37, 1.79), (10.52, 1.79)), T((11.1, 1.31), (11.5, 1.89)), T((12.28, 1.31), (12.28, 1.83)), path(v_top0, saw((13.56, .0), (13.56, .255), 2, -.08)), T((8.60, .0), (8.60, .245)), T((12.9, .28), (12.9, 1.30)), T((14.15, .28), (14.15, 1.30)), light, T((12.12, 2.22), (12.22, 2.08), (12.0, 1.86)), T((13.3, 1.62), (13.3, 2.2))]
    P = [poly((10.58, .30), (11.78, .30), (11.78, 1.27), (10.58, 1.27)), poly((11.92, .30), (12.88, .30), (12.88, 1.27), (11.92, 1.27)), poly((12.93, .30), (14.12, .30), (14.12, 1.27), (12.93, 1.27)), poly((9.52, 1.46), (10.4, 1.46), (10.35, 1.77), (9.52, 1.77)), poly((8.6, .27), (9.34, .27), (9.34, 1.30), (8.6, 1.30)), hexa]
    tape(ch, [eng, maj[1], maj[4], strip, hexa] + chev[:2], .055, a=.30); detail(ch, maj, mnr, NO, (), [(q, v_top(q, w)) for q, w in ((9.0, .9), (10.2, 1.15), (13.6, 1.2), (12.4, 1.6), (11.2, 2.1))], P)
    ch.mix(ch.poly([poly((11.66, .0), (11.66, .15), (11.92, .15), (12.05, .06), (12.05, .0))]), rgb('16171a'), .97); ch.mix(ch.dots([(12.85, v_top(12.85, .82))], .075), rgb('54585b'), .6); ch.mix(ch.dots([(12.85, v_top(12.85, .82))], .05), rgb('a0a3a2'), .5)
    # marks for the tanker's crew
    for q in (poly((8.60, .215), (8.60, .47), (9.56, .235), (9.52, .115)), poly((8.66, .0), (8.66, .15), (9.44, .075), (9.44, .0))): ch.mix(ch.poly([q]), rgb('d9d9d2'), .92)
    ch.mix(ch.poly([poly((8.65, .275), (8.65, .415), (9.40, .245), (9.38, .185))]), rgb('1d1e20'), .92); ch.mix(ch.poly([poly((8.72, .0), (8.72, .10), (9.38, .045), (9.38, .0))]), DARK, .9); [ch.mix(ch.lines([T((q, .0), (q, .14 - (q - 8.66) * .08))], .035), rgb('d9d9d2'), .9) for q in (8.86, 9.06, 9.26)]
    ch.mix(ch.poly([poly((10.02, .0), (10.44, .29), (10.36, .06), (10.44, .0))]), rgb('c9cac5'), .55); ch.mix(ch.lines([T((9.82, .06), (10.08, .06))], .012), rgb('d9d9d2'), .6)
    if side == 'L': c = (10.72, v_top(10.72, 1.62)); ch.mix(ch.dots([c], .205), rgb('d4d4cd'), .95); ch.mix(ch.poly([np.array([(c[0] + .165 * np.cos(t), c[1] + .135 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)])]), rgb('17181a'), .97)
    else: gun(ch, T, v_top); ch.mix(ch.dots([(10.72, v_top(10.72, 1.62))], .06), rgb('17181a'), .9)
    if side == 'R': label(ch, 'AERIAL REFUEL', 9.02, .60, .42, 1, PALE, 0, a=.55)
    label(ch, 'NO STEP', 11.3, -s * 2.02, .18, 1, PALE, axis=0, a=.55); label(ch, 'NO STEP', 13.4, -s * 1.95, .18, 1, axis=0, a=.55)
    wear(ch, maj); streaks(ch, 10.58, .8); streaks(ch, 12.05, .7); streaks(ch, np.where(x < 1.3, 14.9, 99), .5)
    # heat and soot towards the nozzles, dirt in the corner of the fins
    ch.mix(smooth(14.7, 15.7, z) * smooth(1.35, 1.1, x) * np.clip(.35 + ch.noise(.06, 8, 75) * .5, 0, 1) * .42, rgb('4b4640')); ch.mix(np.exp(-((x - A.fin_x(np.clip(y, .3, .7)) + .10) / .035) ** 2) * smooth(13.0, 13.4, z) * smooth(16.9, 16.5, z) * .30, rgb('3a3835')); ch.mix(smooth(17.72, 17.74, z - np.abs(x - 1.5) * 0) * .8, EDGE)


# ---------------------------------------------------------------- lower side
def low(ch, side):
    s = 1 if side == 'L' else -1; ch.col[:] = LOW; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; P = lambda *p: path(v_low0, p); Y = lambda *p: path(v_low, p); B = lambda q: float(feat(q)['B'] - feat(q)['E2'])
    rad = np.concatenate([[(1.40, 0.)], P((1.38, .60), (1.24, .40), (1.30, .28), (1.10, .12), (1.16, .0))]); m = ch.poly([np.concatenate([rad, [(1.16, 9), (-1, 9), (-1, -1), (1.40, -1)]])], .003); ch.mix(m, rgb('8a8c89'), .8)
    door = Y((2.0, .04), (2.55, .095), (2.75, -.02), (2.66, -.28), (2.15, -.30)); big = Y((2.92, .09), (4.35, .13), (4.72, -.42), (4.60, -.55), (2.86, -.44), (2.78, -.18), (2.92, .09)); gear = P((3.9, .0), (3.9, .30), (4.2, .42), (6.1, .28), (6.35, .0)); fw = P((2.6, .20), (3.86, .21))
    maj = [rad, door, big, gear, fw, np.array([(4.80, .0), (4.80, .3), (5.02, .55)])]; mnr = [Y((3.42, .10), (3.40, -.47)), Y((3.98, .115), (4.0, -.51)), Y((2.86, -.50), (4.6, -.62)), P((4.25, .0), (4.25, .40)), P((6.0, .0), (6.0, .28)), np.array([(2.35, .03), (2.35, .25)]), P((3.3, .0), (3.3, .20)), P((4.7, .20), (6.0, .16))]
    tape(ch, maj[:4], .05, LEDGE, .28); detail(ch, maj, mnr, NO, (), [(q, v_low(q, w)) for q, w in ((2.4, .0), (3.2, -.1), (3.7, -.3), (4.2, -.2), (5.4, -.1))], [big, door])
    ch.mix(ch.poly([Y((1.92, -.115), (2.10, -.10), (2.13, -.205), (1.95, -.225), (1.92, -.115))]), rgb('2b2622'), .92); ch.mix(ch.poly([Y((3.62, .155), (4.02, .175), (4.02, .150), (3.62, .130), (3.62, .155))]), rgb('8f8d6d'), .75); gap(ch, [Y((3.62, .155), (4.02, .175), (4.02, .150), (3.62, .130), (3.62, .155))], .005, .42)          # sensor window; formation light
    ch.mix(ch.poly([Y((2.76, -.02), (2.85, -.02), (2.85, -.055), (2.76, -.055), (2.76, -.02))]), rgb('26272a'), .85); gap(ch, [np.array([(q, B(q) - .02) for q in np.arange(4.3, 6.0, .03)])], .0085, .36)
    label(ch, 'NO STEP', 2.42, -.10, .13, s, a=.6); label(ch, 'DANGER', 4.72, .06, .14, s, a=.65); label(ch, 'INTAKE', 4.72, .02, .12, s, a=.65); label(ch, 'JACK', 3.72, -.55, .07, s, a=.6); label(ch, 'GROUND HERE', 5.05, -.45, .16, s, a=.6); im, r = number('09', INK, .16, .40); decal(ch, im, 4.55, -.665, .085 * r, .085, s, a=.75, facing=.1)
    wear(ch, maj); m = smooth(-.45, -.75, y) * np.clip(.1 + ch.noise(.06, 14, 76) * .6, 0, 1) * smooth(3.8, 4.6, z); ch.mix(m * .30, rgb('3f3a34')); ch.mix(smooth(5.4, 6.3, z) * .55, rgb('4a4a49'))


def side_(ch, side):
    """the slanted side from the edge of the roof or the wing's root down to the corner of the belly"""
    s = 1 if side == 'L' else -1; ch.col[:] = LOW; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; P = lambda *p: path(v_side, p); d = z - (4.6231 + .6474 * x - 1.0306 * y)          # distance behind the lip of the air intake
    c = lambda a, b: smooth(a - .003, a + .003, d) * (1 - smooth(b - .003, b + .003, d)); ch.mix(c(-1, .30), rgb('7d8283'), .9); ch.mix(c(.30, .62), LEDGE, .55)
    door = P((11.00, .12), (11.65, .12), (11.97, -.08), (12.06, -.18), (11.98, -.27), (12.06, -.37), (11.95, -.52), (11.62, -.60), (11.05, -.60), (10.90, -.42), (10.99, -.30), (10.90, -.18), (10.99, -.06), (10.90, .03), (11.00, .12)); d2 = P((10.42, -.14), (10.63, -.15), (10.75, -.34), (10.62, -.56), (10.44, -.60), (10.50, -.47), (10.42, -.34), (10.50, -.24), (10.42, -.14))
    maj = [door, d2, P((10.55, -.12), (10.62, .02), (10.89, .02)), P((12.08, .02), (13.4, .06), (15.1, .10)), P((12.05, -.52), (13.3, -.37), (14.78, -.20), (15.5, -.05)), P((13.32, .09), (13.32, -.36)), P((14.76, .12), (14.76, -.20))]; mnr = [P((10.44, -.36), (10.74, -.36)), P((7.2, .02), (10.3, .05)), P((6.95, -.72), (10.5, -.73)), P((12.6, .04), (12.6, -.45)), P((14.05, .10), (14.05, -.28)), P((11.2, .20), (12.7, .20)), P((14.80, -.02), (15.2, -.02), (15.32, -.12))]
    rnd = [np.array([(q, v_side(q, w)) for q, w in ((6.72 + .17 * np.cos(t), -.33 + .17 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 33))])]; tape(ch, maj[:2] + maj[3:], .05, LEDGE, .28); detail(ch, maj + rnd, mnr, NO, (), [(q, v_side(q, w)) for q, w in ((6.6, -.55), (10.8, -.5), (12.3, -.2), (13.0, -.1), (13.7, -.2), (14.4, .0), (8.0, .1))], [door, d2], k=UNDER)
    e = [(lambda q: np.array([B.side_pt(z_, q)[1] for z_ in np.linspace(*B.side_ends(q), 40)]))(q) for q in (.0, B.UPV, 1.)]; k = [np.array([B.side_pt(B.side_ends(q)[i], q)[1] for q in np.linspace(0, 1, 21)]) for i in (0, 1)]
    tape(ch, [e[0], e[2]] + k, .045, LEDGE, .30); gap(ch, e + k, .0072, .52); ch.mix(ch.dots([(q, B.side_pt(q, w)[1][1]) for q in np.arange(7.15, 10.25, .10) for w in (.035, .965)], .004), BLACK, .28)
    im, r = star(); decal(ch, im, 13.22, -.13, .56, .56 / r, s, facing=.1); label(ch, 'NO PUSH', 11.5, -.02, .15, s, a=.6); label(ch, 'WARNING', 6.98, -.05, .13, s, a=.6); label(ch, 'WEAPONS BAY DOOR', 6.98, -.085, .19, s, a=.6); label(ch, 'KEEP CLEAR', 10.42, .10, .15, s, a=.6); label(ch, 'HYDRAULIC SERVICE', 12.32, -.12, .20, s, a=.55); label(ch, 'FUEL', 13.6, -.12, .09, s, a=.6)
    ch.mix(ch.poly([P((9.02, .11), (9.40, .115), (9.40, .09), (9.02, .085), (9.02, .11))]), rgb('8f8d6d'), .55)
    wear(ch, maj); streaks(ch, 12.08, .8); streaks(ch, 10.76, .4); streaks(ch, 14.78, .6); ch.mix(smooth(-.45, -.70, y) * smooth(7, 11, z) * np.clip(.1 + ch.noise(.08, 12, 77) * .6, 0, 1) * .30, rgb('3f3a34'))
    ch.mix(smooth(15.0, 16.5, z) * smooth(1.55, 1.15, x) * np.clip(.4 + ch.noise(.06, 9, 78) * .5, 0, 1) * .5, rgb('3c3833')); ch.mix(smooth(17.62, 17.64, z + .0 * x), LEDGE, .7)


def bel(ch, side):
    """belly, outside of the main doors (plan: z, x)"""
    s = 1 if side == 'L' else -1; ch.col[:] = LOW; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; F = lambda *p: np.array([(a, b if b else -.05) for a, b in p], float); dia = lambda z0, x0, a, b: closed([(z0 - a, x0), (z0, x0 + b), (z0 + a, x0), (z0, x0 - b)]); d = z - (4.6231 + .6474 * x - 1.0306 * y)
    ch.mix((1 - smooth(.297, .303, d)), rgb('7d8283'), .9); ch.mix(smooth(.297, .303, d) * (1 - smooth(.617, .623, d)), LEDGE, .55)
    hexa = closed([(14.62, .98), (14.98, 1.10), (15.6, 1.10), (15.6, .16), (14.98, .16), (14.62, .45)]); maj = [F((13.72, .0), (12.88, .96), (12.88, 1.3)), F((12.34, .0), (11.80, .52), (11.80, 1.05)), F((11.10, 1.04), (11.80, 1.04), (12.42, 1.3)), F((12.88, .96), (14.62, .94)), hexa, F((11.45, .10), (11.45, .30))]; mnr = [closed([(12.42, .16), (12.52, .27), (12.74, .27), (12.84, .16), (12.74, .05), (12.52, .05)]), F((12.0, .90), (12.9, .92)), F((13.0, .40), (14.6, .42)), F((13.72, .02), (14.62, .45)), F((13.6, .42), (13.6, .92)), F((11.05, .10), (11.78, .10)), F((6.5, .30), (6.58, 1.0)), F((6.2, .60), (6.62, .45))]
    X = np.array([A.XK, .06, .15, .267, .38, .496, .61, .725, .80, .864, S.XH]); ends = [np.stack([f(X), X], 1) for f in (A.bay_front, A.bay_back)]; long_ = [np.array([(A.bay_front(q), q), (A.bay_back(q), q)], float) for q in (A.XK, B.XF, S.XH - .005)]
    tape(ch, ends, .06, LEDGE, .45); gap(ch, ends + long_, .0078, .56); ch.mix(ch.dots([(q, w) for q in np.arange(6.85, 10.8, .11) for w in (.075, B.XF - .04, B.XF + .04, S.XH - .045)], .0045), BLACK, .30); gap(ch, [np.stack([A.bay_front(X[1:-1]) + .05, X[1:-1]], 1), np.stack([A.bay_back(X[1:-1]) - .05, X[1:-1]], 1)], .004, .22)
    ch.mix(ch.poly([hexa]), LEDGE, .45); tape(ch, maj, .05, LEDGE, .26); detail(ch, maj, mnr, NO, (), [(11.3, .95), (12.2, .3), (13.2, .6), (14.2, .25), (12.7, .6), (6.45, .85)], [maj[2]], k=UNDER)
    ch.mix(ch.poly([dia(11.46, .66, .17, .19), dia(12.03, .57, .12, .135), dia(12.52, .55 if side == 'R' else .72, .088, .095)]), rgb('141517'), .96); ch.mix(ch.poly([dia(6.47, .66, .105, .125)]), rgb('33302d'), .85); ch.mix(ch.poly([closed([(11.60, .32), (11.52, .44), (11.68, .44)])]), rgb('4e5a66'), .75)
    ch.mix(ch.dots([(11.78, q) for q in np.arange(.12, .78, .035)] + [(11.05 + q, .98) for q in np.arange(0, .7, .035)], .0045), BLACK, .32); [gap(ch, [F((q, .12), (q + .02, .20))], .010, .4) for q in np.arange(12.6, 13.4, .1)]
    q = closed([(11.36, .20), (11.44, .245), (11.56, .245), (11.60, .20), (11.56, .155), (11.44, .155)]); ch.mix(ch.poly([q]), rgb('4b5663'), .8 if side == 'L' else 0)
    label(ch, 'WEAPONS BAY DOOR', 8.75, -s * .97, .34, -1, axis=0, a=.6); label(ch, 'KEEP CLEAR', 8.75, -s * .91, .22, -1, axis=0, a=.6); label(ch, 'NO STEP', 11.25, -s * .28, .13, -1, axis=0, a=.5); label(ch, 'JACK POINT', 12.65, -s * .84, .14, -1, axis=0, a=.55)
    [ch.mix(ch.lines([F((q, a), (q + .10, b))], .02), rgb('5c5f60'), .5) for q in (7.6, 9.4) for a, b in ((.60, .60), (.99, .99))]; wear(ch, maj); streaks(ch, 11.5, .9); streaks(ch, 12.1, .9); streaks(ch, 13.0, .8); m = smooth(12.5, 14.8, z) * np.clip(.1 + ch.noise(.07, 12, 79) * .65, 0, 1); ch.mix(m * .42, rgb('3a342d')); m = smooth(11.0, 11.3, z) * np.clip(ch.noise(.10, 9, 80) - .1, 0, 1); ch.mix(m * .25, rgb('4a3f33'))
    ch.mix(smooth(14.9, 15.5, z) * np.clip(.4 + ch.noise(.05, 8, 81) * .5, 0, 1) * .4, rgb('2f2c29'))


# ---------------------------------------------------------------- wings, tailplanes, fins
def dist(p, q, a, b, c):
    """distance of (p, q) from the line a-b, positive on the side of the point c"""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); f = lambda p, q: (p - a[0]) * d[1] - (q - a[1]) * d[0]; return f(p, q) * np.sign(f(*c))



def band(d, w): return 1 - smooth(w - .0025, w + .0025, d)


def wing(ch, up, side):
    s = 1 if side == 'L' else -1; x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; le = lambda q: float(S.wing_le(q)); F = lambda *q: np.array([(b, a - le(b)) for a, b in q], float); C = lambda *q: closed(F(*q)); hz = lambda q: float(A.hinge(q))
    ch.col[:] = UP if up else LOW; c = (z - S.wing_le(x)) * .7387; tip, cut = S.XT - x, dist(z, x, (S.ZTC, S.XTC), (S.ZTT, S.XT), (12, 4)); te = (S.wing_te(x) - z) * .953; hd = A.hinge(x) - z; flap = (hd < 0) * (x < 5.97)
    if up:
        ch.mix(patches(ch, PATCHES) * np.clip(.93 + .05 * ch.noise(.5, 1.5, 71), 0, 1) * (1 - flap), DARK); ch.mix(np.maximum.reduce([band(c, .36), band(tip, .30), band(cut, .30), band(te, .19) * flap]), EDGE, .9); ch.mix(flap * (1 - band(te, .19)), rgb('7b7f82'), .75); ch.mix(np.maximum(band(-hd, .10) * flap, band(np.abs(hd - .16), .055) * (x < 5.97) * (x > 2.25)), EDGE, STRIPS); ch.mix(band(np.abs(c - .60), .045), EDGE, .6 * STRIPS)
    else: ch.mix(np.maximum.reduce([band(c, .40), band(tip, .36), band(cut, .36), band(te, .30) * flap]), LEDGE, .92); ch.mix(band(np.abs(-hd - .09), .075) * flap, LEDGE, STRIPS); ch.mix(band(np.abs(c - .52), .055), rgb('75777a'), .6 * STRIPS)
    h0, h1 = (9.34, 2.50), (12.95, 6.40); off = lambda d: F(*[(lerp(h0[0], h1[0], t) - d, lerp(h0[1], h1[1], t)) for t in (0, 1)]); teeth = np.concatenate([saw(a, b, 1, .035) for a, b in zip(*(lambda q: (q[:-1], q[1:]))(np.array([F((lerp(h0[0], h1[0], t) - .30, lerp(h0[1], h1[1], t)))[0] for t in np.linspace(.03, .97, 12)])))])
    maj = [off(0), F((le(2.51) + .03, 2.51), (9.33, 2.51)), F((12.95, 6.40), (13.26, 6.74)), F((13.10, 6.24), (12.82, 6.50), (13.68, 6.50), (14.20, 6.02))]; mnr = [off(.10), teeth, F((14.10, 2.85), (hz(4.5) - .30, 4.5)), F((13.76, 4.6), (13.36, 5.9)), F((13.02, 6.20), (13.27, 5.98), (13.66, 6.42)), F((10.02, 2.24), (10.17, 2.36), (11.95, 2.36), (12.10, 2.24)), F((11.95, 2.36), (13.9, 2.62)), F((hz(3.4) + .08, 3.4), (15.3, 3.4))]
    if not up: mnr = mnr[:4] + [F((10.95, 2.24), (11.05, 2.40), (10.95, 2.56), (11.35, 2.75), (11.45, 2.56), (11.35, 2.40), (11.45, 2.24)), F((12.55, 2.24), (12.7, 2.5), (13.5, 2.62), (14.05, 2.5)), F((14.0, 3.02), (13.75, 3.05), (13.5, 2.62))]; maj = maj[:3] + [C((13.05, 6.32), (13.30, 6.10), (13.62, 6.32), (13.36, 6.52))]
    tape(ch, [off(0), off(.10)], .06, EDGE if up else LEDGE, .30); detail(ch, maj, mnr, NO, (), [tuple(F((a, b))[0]) for a, b in ((11.0, 3.0), (12.2, 4.4), (13.0, 5.3), (12.6, 3.3))], [], k=WINGS); gap(ch, [off(0)], .0085, .30); gap(ch, [maj[1]], .010, .45)
    for a, b, r in ((10.86, 2.52, .055), (11.72, 3.82, .055), (12.96, 5.42, .055), (13.28, 2.40, .07)): ch.mix(ch.dots([tuple(F((a, b))[0])], r), rgb('55595c'), .55); ch.mix(ch.dots([tuple(F((a, b))[0])], r * .7), EDGE if up else LEDGE, .8)
    if up:
        ch.mix(ch.lines([F((13.50, 5.80), (13.72, 5.14))], .055), rgb('55595b'), .75); ch.mix(ch.dots([tuple(F((13.34, 6.28))[0])], .045), rgb('3a3c3e'), .8)
        if side == 'L': im, r = star(dark=False); decal(ch, im, 13.0, -4.95, 1.08, 1.08 / r, 1, 0, 132.4)
        if side == 'R': ch.mix(ch.poly([C((9.52, 2.44), (9.72, 2.26), (10.05, 2.42), (9.80, 2.70))]), EDGE, .6)
        for a, b in ((11.2, 3.35), (12.9, 3.6), (13.5, 5.6)): label(ch, 'NO STEP', a, -s * b, .20, 1, PALE, 0, 0, .5)
    else:
        ch.mix(ch.dots([tuple(F((13.33, 6.31))[0])], .05), rgb('c9c6bb'), .9); ch.mix(ch.dots([tuple(F((13.33, 6.31))[0])], .026), rgb('3b3f44'), .8)
        if side == 'R': im, r = star(); decal(ch, im, 12.66, 5.24, 1.10, 1.10 / r, -1, 0, -47.6)
        for a, b in ((11.6, 3.2), (13.2, 4.2)): label(ch, 'NO STEP', a, -s * b, .18, -1, INK, 0, 0, .5)
    wear(ch, maj[:2]); ch.mix(smooth(.05, .012, c) * np.clip(.5 + ch.noise(.014, 9, 41) * .3 + ch.noise(.10, 3, 40) * .2, 0, 1), rgb('b1b2ae'), .35); streaks(ch, A.hinge(np.minimum(x, 5.97)) + .02, .45); ch.mix(smooth(2.55, 2.22, x) * .18, rgb('4e5052'))


def stab(ch, up):
    x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; ch.col[:] = UP if up else LOW; E = [((15.2, 1.97), (17.17, 4.44)), ((17.17, 4.44), (18.42, 4.44)), ((18.42, 4.44), (18.92, 2.79)), ((18.92, 2.79), (18.19, 1.97))]; d = [dist(z, x, *e, (17.6, 3)) for e in E]; w = .27 if up else .36
    if up: ch.mix(patches(ch, STAB), DARK, .95)
    ch.mix(np.maximum.reduce([band(q, w) for q in d]), EDGE if up else LEDGE, .9); ch.mix(band(x - 1.985, .07), EDGE if up else LEDGE, .6); F = lambda *q: np.array(q, float); piv = [(16.95 + .13 * np.cos(t), 2.10 + .10 * np.sin(t)) for t in np.linspace(0, 6.3, 25)]
    detail(ch, [F((16.55, 1.99), (17.05, 2.34), (17.75, 2.36), (18.35, 2.12))], [F((16.75, 2.9), (18.1, 2.9)), F(*piv)], NO, (), [(17.2, 2.6), (17.9, 3.3)], [], k=WINGS); label(ch, 'NO STEP', 17.4, 3.0, .18, 1 if up else -1, PALE if up else INK, 0, 0, .5); wear(ch, ())
    m = np.minimum.reduce(d); ch.mix(smooth(.035, .01, m) * np.clip(.5 + ch.noise(.05, 2, 41) * .4, 0, 1), rgb('b1b2ae'), .3); ch.mix(smooth(2.45, 2.0, x) * smooth(16.2, 17.2, z) * np.clip(.35 + ch.noise(.06, 6, 46) * .5, 0, 1), rgb('48443e'), .4)


def emblem(n=300):
    """round badge: a ring, a bird of prey from the front"""
    def dr(d, k):
        q = n * k / 100; c = T8(PALE); d.ellipse([3 * q, 3 * q, 97 * q, 97 * q], outline=c, width=int(5 * q)); d.ellipse([14 * q, 14 * q, 86 * q, 86 * q], outline=c, width=int(2 * q)); d.polygon([(x * q, y * q) for x, y in ((50, 26), (55, 40), (80, 34), (74, 46), (62, 52), (57, 60), (60, 74), (50, 68), (40, 74), (43, 60), (38, 52), (26, 46), (20, 34), (45, 40))], fill=c)
    return picture(n, n, dr, 3)


def fin(ch, outer, side):
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = UP; F = lambda *q: np.array(q, float); ch.mix(patches(ch, FIN_O if outer else FIN_I, 1, .035), DARK, .95); fl, ft, hz = A.fin_le, A.fin_te, A.fin_hinge
    le, te, tp = (z - fl(y)) * .911, (ft(y) - z) * .908, (A.YT - y) * 1.12; ch.mix(np.maximum.reduce([band(le, .27), band(te, .24), band(tp, .32)]), EDGE if not outer else rgb('747a7e'), .85); ch.mix(band(np.abs(z - hz(y) - .13), .05) * (y > .7), EDGE, .6 * STRIPS)
    maj = [F((13.42, .62), (14.52, 3.03), (15.60, 3.03)), F((hz(3.03), 3.03), (hz(3.31), 3.31)), F((16.92, .62), (15.62, 3.03))]; mnr = [F((fl(.62) + .1, .62), (16.9, .62)), F((hz(.70) - .16, .70), (hz(3.0) - .16, 3.0)), F((hz(1.75) + .02, 1.75), (ft(1.75) - .02, 1.75)), F((13.75, .64), (14.72, 3.02))]
    tape(ch, maj, .05, EDGE, .25); detail(ch, maj, mnr, NO, (), [(14.3, .8), (15.2, .8), (14.8, 2.7), (15.6, 1.4)], [], k=WINGS); ch.mix(ch.lines([F((14.30, 2.27), (14.62, 2.96))], .035), rgb('17181a'), .93); ch.mix(ch.lines([F((14.30, 2.27), (14.62, 2.96)) + [.030, 0]], .012), EDGE, .5)
    if outer:
        im, r = text('ED', PALE, h=220); h = .56; decal(ch, im, 14.66, 1.62, h * r * .98, h, s, a=.92); label(ch, '411 FLTS', 14.66, 1.10, 1.22, s, PALE, a=.9, h=90); decal(ch, emblem(), 14.70, 2.17, .33, .33, s, a=.85); label(ch, 'AF', 14.42, .80, .15, s, PALE, a=.85, h=60); im, r = number('09', PALE, .15, .36); decal(ch, im, 14.60, .80, .09 * r, .09, s, a=.85); im, r = number('4', PALE, .15, .36); label(ch, '172', 14.82, .80, .22, s, PALE, a=.85, h=60)
    else: label(ch, 'NO STEP', 15.0, .72, .16, -s, a=.5)
    wear(ch, ()); streaks(ch, hz(y) + .02, .35); ch.mix(smooth(.03, .008, le) * np.clip(.5 + ch.noise(.05, 2, 47) * .5, 0, 1) * .35, rgb('b1b2ae')); ch.mix(smooth(.95, .45, y) * smooth(15.2, 16.4, z) * np.clip(.2 + ch.noise(.05, 8, 82) * .5, 0, 1) * .4, rgb('48443e'))


# ---------------------------------------------------------------- parts round the nozzles
def noz(ch):
    """flaps: burnt metal, faceted plates, dark edges; above with golden stains, below black with soot"""
    u, v = u_of(ch), v_of(ch); up = v < 1.1; x = np.where(up, v, v - 1.1); edge = v > 2.3; te = 1.87 - np.abs(x - .625) * .80; d = np.where(edge, 0, (te - u) * .78); a, b = ch.noise(.02, 9, 51), ch.noise(.12, 1.3, 52); t = np.clip(1 - d / .9 + .10 * b, 0, 1)
    c = blend(np.broadcast_to(rgb('5f5b56'), ch.col.shape).copy(), rgb('76695a'), smooth(.35, .75, t)); c = blend(c, rgb('9c8258'), smooth(.72, .88, t) * .75); c = blend(c, rgb('4b4a55'), smooth(.90, .97, t) * .7); lo = blend(np.broadcast_to(rgb('3a3633'), ch.col.shape).copy(), rgb('554c43'), smooth(.45, .85, t)); ch.col[:] = np.where(up[..., None], c, lo); ch.mul((1 + .10 * a + .06 * b).astype(np.float32))
    for o in (0, 1.1):
        Q = lambda *p: np.array([(q, w + o) for q, w in p], float); tri = [Q((1.02, .28), (1.28, .625), (1.02, .97)), Q((1.02, .28), (1.02, .97)), Q((1.28, .625), (1.80, .625)), Q((.84, .18), (1.02, .28)), Q((.84, 1.07), (1.02, .97)), Q((.62, .17), (.70, .40), (.62, .625), (.70, .85), (.62, 1.08))]
        ch.mix(ch.poly([Q((1.02, .30), (1.26, .625), (1.02, .95), (1.02, .30))], .004), rgb('867a69') if o == 0 else rgb('6d6255'), .45); ch.mix(ch.lines(tri, .007), BLACK, .55); ch.mix(ch.lines([Q(*[(1.87 - abs(w - .625) * .80 - .085, w) for w in np.linspace(.16, 1.09, 25)])], .006), BLACK, .55); ch.mix(ch.dots([(q, w + o) for q in (.55, .78, 1.4) for w in np.arange(.22, 1.06, .07)], .006), BLACK, .35)
    ch.mix(smooth(.075, .068, d) * (~edge), rgb('4a4743'), .55); ch.mix(np.clip(ch.noise(.05, 9, 53) - .1, 0, 1) * .45, rgb('1d1b1a')); ch.mix(edge * 1., rgb('57524c'), .9)


def nozin(ch):
    u, v = u_of(ch), v_of(ch); c = blend(np.broadcast_to(rgb('8e867a'), ch.col.shape).copy(), rgb('4d463f'), smooth(.15, .9, u)); c = blend(c, rgb('241f1c'), smooth(1.0, 1.9, u)); ch.col[:] = blend(c, rgb('0e0d0d'), smooth(1.9, 3.0, u)); ch.mul((1 + .15 * ch.noise(.02, 18, 61)).astype(np.float32)); ch.mix(ch.lines([ring(q, -.1, 2.25) for q in (.55, .92, 1.25, 1.62)], .008), BLACK, .5); ch.mix(ch.lines([np.array([(-.1, q), (1.62, q)]) for q in np.arange(.15, 2.2, .118)], .005), BLACK, .45); ch.mix(np.clip(ch.noise(.06, 8, 62), 0, 1) * smooth(.9, .2, u) * .5, rgb('2a2623'))


def holder(ch): p = ch.pos; r = np.hypot(np.abs(p[..., 0]) - .62, p[..., 1] - .20); ch.col[:] = rgb('141211'); ch.mix((np.abs(np.sin(r * 44)) > .86) * smooth(.04, .08, r), rgb('4a3c30'), .8)


def beam(ch):
    z = ch.pos[..., 2]; ch.col[:] = blend(np.broadcast_to(LOW, ch.col.shape).copy(), rgb('3f3c39'), smooth(1.35, 1.12, np.abs(ch.pos[..., 0])) * .85); detail(ch, [ring(q, ch.lo[1], ch.hi[1]) for q in (15.6, 16.4, 17.2)], [np.array([(14.6, .6), (18.1, .6)]), np.array([(15.2, 1.2), (18.1, 1.2)])], NO); weather(ch, 1.8, 2); ch.mix(smooth(15.2, 16.0, z) * np.clip(.3 + ch.noise(.05, 7, 83) * .5, 0, 1) * smooth(1.35, 1.12, np.abs(ch.pos[..., 0])) * .6, rgb('1f1d1c'))


def boom(ch):
    z = ch.pos[..., 2]; ch.col[:] = blend(np.broadcast_to(rgb('6b6a67'), ch.col.shape).copy(), rgb('33312f'), smooth(15.6, 16.2, z)); ch.mix(smooth(16.9, 16.92, z), rgb('4a4845'), .7); detail(ch, [ring(q, ch.lo[1], ch.hi[1]) for q in (15.45, 16.1, 16.9, 17.38)], [np.array([(15.0, q), (17.4, q)]) for q in (.25, .55, .9)], NO); weather(ch, 2, 2.5); ch.mix(np.clip(ch.noise(.05, 8, 84), 0, 1) * .4, rgb('1b1a19'))


def hook(ch):
    z, v = ch.pos[..., 2], v_of(ch); ch.col[:] = LOW; ch.mix(smooth(14.93, 14.94, z) * smooth(15.52, 15.51, z), EDGE, .25); detail(ch, [ring(14.93, -1, 1), ring(15.42, -1, 1)], [np.array([(14.3, .11), (15.6, .11)])], NO); ch.mix(ch.poly([rect(14.16, 14.27, -.03, .035)[:4]]), rgb('2a2725'), .9); weather(ch, 1.6, 2); ch.mix(smooth(14.8, 15.6, z) * .4, rgb('34312e'))


# ---------------------------------------------------------------- air intakes
def ductin(ch): z = ch.pos[..., 2]; c = blend(np.broadcast_to(rgb('b9bbb8'), ch.col.shape).copy(), rgb('8b8d8c'), smooth(5.4, 6.1, z)); ch.col[:] = blend(c, rgb('17181a'), smooth(5.9, 6.65, z)); weather(ch, 1.5, 1.5)
def lip(ch): ch.col[:] = rgb('7d8283'); weather(ch, 1.2); ch.mix(np.clip(ch.noise(.03, 2, 85) - .6, 0, 1) * .5, rgb('b9bab5'))
def divert(ch): ch.col[:] = rgb('6f716f'); detail(ch, [ring(q, -1, 1) for q in (5.35, 5.9)], (), NO); weather(ch, 1.6, 2); ch.mix(smooth(5.3, 6.4, ch.pos[..., 2]) * .6, rgb('2c2d2e'))


# ---------------------------------------------------------------- weapon bays
def white(ch, dirt=1.):
    ch.col[:] = BAY; ch.mul((1 + .035 * ch.noise(.25, 1.5, 91) + .025 * ch.noise(.05, 1.3, 92)).astype(np.float32)); m = np.clip(ch.noise(.05, 3, 93) * .7 + ch.noise(.012, 2, 94) * .5 - .55, 0, 1) * np.clip(ch.noise(.5, 1.3, 95) + .4, 0, 1.2); ch.mix(np.clip(m, 0, 1) * .5 * dirt, rgb('5b5042'))


def bay(ch):
    white(ch, 1.2); u, v = u_of(ch), v_of(ch); F = lambda *p: np.array(p, float); g = np.random.default_rng(3); FR = (7.30, 7.58, 7.86, 8.14, 8.43, 9.72, 10.02, 10.32, 10.58); ch.mix(np.exp(-(np.min([np.abs(u - q) for q in FR], 0) / .035) ** 2) * (v < 2.2) * .35, rgb('6b6252'))          # dirt in the corners of the frames
    lines = [F((q, 0), (q, 1.05)) for q in (7.16, 7.72, 8.28, 8.95, 9.4, 9.86, 10.18)] + [F((7.05, q), (10.7, q)) for q in (.20, .46, .74, .95)] + [F((6.8, q), (10.9, q)) for q in (1.32, 1.5, 1.92, 2.1)]; ch.mix(ch.lines(lines, .005), BLACK, .5)
    for _ in range(46):          # boxes, plates, small dark openings
        a, b = g.uniform(7.08, 10.55), g.choice([g.uniform(.08, .98), g.uniform(1.2, 1.6), g.uniform(1.8, 2.2)]); w, h = g.uniform(.04, .13), g.uniform(.03, .08); q = np.array(rect(a - w, a + w, b - h, b + h)); ch.mix(ch.poly([q[:4]]), rgb(g.choice(['b9b2a2', 'c9c4b6', 'a59d8b', '8b8474', '3a372f'])), .75); ch.mix(ch.lines([q], .004), BLACK, .55)
    ch.mix(ch.dots([(g.uniform(7.05, 10.7), g.uniform(.05, 2.25)) for _ in range(420)], .006), rgb('4a4438'), .6); ch.mix(ch.dots([(q, w) for q in np.arange(7.1, 10.7, .06) for w in (.03, 1.02, 1.16, 1.68, 2.27)], .0055), rgb('6b6455'), .7)
    for q, w, t in ((7.9, 1.40, 'CAUTION'), (8.7, 1.42, 'NO STEP'), (9.6, 1.40, 'BAY 2'), (8.1, 2.0, 'ORDNANCE'), (9.3, 2.0, 'HYD RETURN'), (10.2, 2.02, 'FUEL VENT')): flat(ch, t, q, w, .16, rgb('7a2a22') if t == 'CAUTION' else INK)
    ch.mix((v > 2.3) * (np.abs(v - 2.42) < .01) * .5, BLACK); ch.mix(ch.dots([(6.6 + q, 2.62) for q in np.arange(.08, 1.0, .06)] + [(8.0 + q, 2.60) for q in np.arange(.08, 1.0, .06)], .007), rgb('4a4438'), .7); weather(ch, .8, 0); ch.mix(np.maximum(band(np.abs(v - 1.15), .034), band(np.abs(v - 1.75), .034)), SEAL)


def flat(ch, t, u, v, w, col, a=.8, mirror=False):
    """words placed by chart coordinates"""
    im, r = text(t, col, h=40); im = im[:, ::-1] if mirror else im; h = w / r; du, dv = u_of(ch) - u, v_of(ch) - v; H, W = im.shape[:2]; m = cv2.remap(im.astype(np.float32), ((du / w + .5) * W - .5).astype(np.float32), ((.5 - dv / h) * H - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0); k = m[..., 3] * a; ch.col += (m[..., :3] / np.maximum(m[..., 3:], 1e-4) - ch.col) * k[..., None]


def doorin(ch):
    white(ch, .9); F = lambda *p: np.array(p, float); Z = (7.10, 7.62, 8.14, 8.66, 9.18, 9.70, 10.22, 10.72); P = []
    for a, b in zip(Z[:-1], Z[1:]):
        for c, d in ((.10, .50), (.59, 1.0)): q = np.array(rect(a + .06, b - .06, c + .03, d - .03)); P.append(q); ch.mix(ch.poly([q[:4]], .004), rgb('c4bfb0'), .55)
    ch.mix(ch.lines(P, .005), BLACK, .42); ch.mix(ch.dots([(q, w) for q in np.arange(6.8, 11.1, .055) for w in (.075, .53, .565, 1.025)], .005), rgb('5b5547'), .65); ch.mix(ch.lines([F((6.9, q), (10.5, q)) for q in (1.55, 1.8, 2.05)] + [ring(q, 1.4, 2.4) for q in (7.6, 8.45, 9.0, 9.7)], .005), BLACK, .4)
    flat(ch, 'WARNING  DOOR OPENS WITH FORCE', 8.4, .30, .40, rgb('7a2a22'), mirror=True); flat(ch, 'NO STEP', 9.4, .80, .14, INK); weather(ch, .8, 0)


def lau(ch):
    white(ch, .5); F = lambda *p: np.array(p, float); ch.mix(ch.lines([ring(q, -.1, .5) for q in (.03, .18, .33, .67, .82, .97)] + [F((.0, .115), (1.0, .115)), F((.0, .21), (1.0, .21))], .005), BLACK, .5); ch.mix(ch.poly([np.array(rect(.40, .60, .13, .20)[:4]), np.array(rect(.215, .29, .135, .195)[:4]), np.array(rect(.71, .785, .135, .195)[:4])]), rgb('2a2a2b'), .9); ch.mix(ch.dots([(.36, .165), (.64, .165), (.10, .165), (.90, .165)], .016), rgb('1d1d1f'), .9)
    ch.mix(ch.dots([(q, w) for q in np.arange(.05, 1, .05) for w in (.05, .29)], .005), rgb('4a4438'), .8); flat(ch, 'LAU-142/A', .50, .055, .14, INK); flat(ch, 'LAU-142/A', .50, .275, .14, INK)


def sbay(ch): white(ch, 1.3); ch.mix(ch.lines([ring(q, 0, 1.5) for q in (7.6, 8.3, 9.1, 9.8)] + [np.array([(7.0, q), (10.4, q)]) for q in (.18, .45, .75, 1.05)], .005), BLACK, .45); ch.mix(ch.dots([(q, w) for q in np.arange(7.05, 10.4, .06) for w in (.10, .50, .95)], .0055), rgb('5b5547'), .65); flat(ch, 'AIM-9 ONLY', 8.6, .60, .20, INK); weather(ch, .9, 0); ch.mix((band(v_of(ch), .03) + smooth(B.RIM['v'] - .034, B.RIM['v'] - .030, v_of(ch))) * (v_of(ch) < 1.6), SEAL); ch.mix(ch.lines([np.array(B.RIM[1]), np.array(B.RIM[-1])], .06), SEAL)


# ---------------------------------------------------------------- cockpit
def panel(ch):
    """six flat screens: three small ones in a row, three large ones below, a fourth between the pilot's knees"""
    ch.col[:] = rgb('2d2f32'); R = lambda x0, x1, y0, y1: np.array(rect(x0, x1, y0, y1)); G, C, Y_, M = rgb('4fd07a'), rgb('55b7d8'), rgb('d9c25a'), rgb('c05bb8'); g = np.random.default_rng(5); mx = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a)
    def screen(x0, x1, y0, y1, bg='0a1119'): ch.mix(ch.poly([R(x0 - .014, x1 + .014, y0 - .014, y1 + .014)[:4]]), rgb('121315')); ch.mix(ch.dots([(x, y) for x in np.linspace(x0 + .012, x1 - .012, 6) for y in (y0 - .008, y1 + .008)], .003), rgb('85888b')); ch.mix(ch.poly([R(x0, x1, y0, y1)[:4]]), rgb(bg))
    screen(-.092, .092, .275, .455); screen(-.27, -.125, .29, .435); screen(.125, .27, .29, .435); screen(-.075, .075, .075, .225); screen(-.235, -.15, .49, .56); screen(.15, .235, .49, .56); screen(-.10, .10, .505, .565, '0b1a12')
    c = np.array([0, .35]); mx([np.array([(c[0] + r * np.cos(t), c[1] + r * np.sin(t)) for t in np.linspace(0, 6.3, 40)]) for r in (.03, .055, .08)], .0018, C, .7); mx([np.array([(0, .35), (0, .44)]), np.array([(-.012, .335), (0, .36), (.012, .335)])], .003, WHITE); ch.mix(ch.dots([(-.04, .41), (.05, .40), (.03, .43)], .005), rgb('d8503f')); ch.mix(ch.dots([(-.06, .31), (.055, .33)], .005), G)
    ch.mix(ch.poly([R(-.27, -.125, .36, .435)[:4]]), rgb('2a5d8c')); ch.mix(ch.poly([R(-.27, -.125, .29, .36)[:4]]), rgb('6b4a2a')); mx([np.array([(-.22, .36), (-.205, .36)]), np.array([(-.19, .36), (-.175, .36)])], .004, Y_); mx([np.array([(.14 + .11 * t, .30 + .02 * k) for t in (0, g.uniform(.4, 1))]) for k in range(7)], .004, G, .8); mx([np.array([(-.06, .09 + .022 * k), (-.06 + .12 * g.uniform(.4, 1), .09 + .022 * k)]) for k in range(6)], .004, C, .7)
    for x in (-.192, .192): mx([np.array([(x - .03, .505 + .014 * k), (x - .03 + .06 * g.uniform(.4, 1), .505 + .014 * k)]) for k in range(4)], .003, Y_ if x > 0 else G, .85)
    mx([np.array([(-.085, .52 + .015 * k), (-.085 + .16 * g.uniform(.5, 1), .52 + .015 * k)]) for k in range(3)], .005, G, .9); ch.mix(ch.dots(np.stack([g.uniform(-.37, .37, 90), g.choice([g.uniform(.02, .06), g.uniform(.23, .27), g.uniform(.46, .485)], 90)], 1), .0045), rgb('9a9c9e'), .7); ch.mix(ch.dots([(-.33, .40), (.33, .40)], .022), rgb('0c0c0d')); ch.mix(ch.dots([(-.31, .52), (-.29, .52)], .007), rgb('b03328')); ch.mix(ch.lines([ring(-.112, .06, .58), ring(.112, .06, .58)], .003), BLACK, .6)


COLOURS = dict(black='141517', cockpit='4a4e51', console='26282b', seat='2b2c2d', cushion='41443a', suit='4f5341', glove='44473a', helmet='8e9190', visor='15130f', mask='34373a', metal='6f6c68', light_l='b01818', light_r='14a048', light_w='e6e4d4', dark='303337', rail='a8a79f', white='cfcfc9', probe='8f8c86', yellow='c29a22', harness='6a6b52', boot='1b1a19', skin='84888a', frame='7d8184', belly='807e7a', lens='1a2430', bay='cdc8ba', pipe='b9b4a4', wire='26262a', brown='6e4a2c', gray='8b8b86', red='a01c1c', seal='4a4b49')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n in ('up', 'low', 'top', 'bel'): globals()[n](ch, side)
    elif n == 'side': side_(ch, side)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('stabU', 'stabL'): stab(ch, n[-1] == 'U')
    elif n in ('finO', 'finI'): fin(ch, n[-1] == 'O', side or 'R')
    elif n in ('noz', 'nozin', 'holder', 'beam', 'boom', 'hook', 'ductin', 'lip', 'divert', 'bay', 'doorin', 'lau', 'sbay', 'panel'): globals()[n](ch)
    elif n == 'sw': swatches(ch)
    elif n in ('dark', 'skin', 'black'): ch.col[:] = {'dark': rgb('26282a'), 'skin': UP, 'black': rgb('101113')}[n]; ch.cov[:] = 1
    else: ch.col[:] = UP


coat.setup(atlas={'body': ('up', 'top', 'low'), 'rear': ('side', 'bel', 'fin', 'stab', 'noz', 'beam', 'hook'), 'wing': None}, dens=dict(bay=.75, doorin=.6, sbay=.6, lau=1.6, panel=2., ductin=.35, nozin=.45, noz=1.0, holder=.4, sw=1.6, beam=.6, boom=.7, divert=.5, lip=.5, hook=1., black=.2, stabL=.85), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS, gaps=GAPS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'f22_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, A.__file__, geom.__file__))).hexdigest())
