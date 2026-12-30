"""Su-27: canopy, cockpit with pilot, infrared sensor, probes, antennas, gun, pylons and launch rails, lights and other small parts."""
import numpy as np
from scipy.interpolate import PchipInterpolator
import shape as S
import airframe as A
from shape import K, smooth, lerp, _t, ZN
from kit import bits, crew, geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, cross_x, outward, box
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'skin', 'frame', 'belly', 'lens', 'red', 'cover', 'rib', 'rubber', 'steel', 'bronze', 'tip']


def top_y(z, x):
    """height of the upper side at a distance x from the centre"""
    P, s, f = S.outline(z); return float(at(P, s, cross_x(P, s, abs(x), 0, f['E']) if x else 0)[1])


def low_y(z, x):
    """height of the lower side"""
    P, s, f = S.outline(z); i = np.flatnonzero(s >= f['E2']); d = P[i, 0] - abs(x); k = i[np.flatnonzero(d[:-1] * d[1:] <= 0)]; return float(P[k, 1].min()) if len(k) else float(P[-1, 1])


# ---------------------------------------------------------------- canopy
def glass(z, u):
    """point of the glass at z; u = -1 left edge, 0 top, 1 right edge"""
    P, s, f = S.outline(z); x, y = at(P, s, abs(u) * f['G']); return np.array([x * np.sign(u) if u else 0., y, z])


def normal(z, u):
    e = 4e-3; z = np.clip(z, S.ZG0 + .012, S.ZG1 - .012); a = glass(z, min(u + e, 1)) - glass(z, max(u - e, -1)); b = glass(z + e, u) - glass(z - e, u); n = np.cross(b, a); return n / max(np.linalg.norm(n), 1e-9)


def band(name, path, w, o0, o1, col='frame', foot=True):
    """a frame of the canopy: a flat bar along a line on the glass, path = [(z, u), ...]; it reaches from o0 inside to o1 outside; foot: its ends are cut parallel to the edge of the glass"""
    p = np.array([glass(z, u) for z, u in path]); return bar(name, p, np.array([normal(z, u) for z, u in path]), w, o0, o1, col, [glass(path[j][0] + .01, path[j][1]) - glass(path[j][0] - .01, path[j][1]) for j in (0, -1)] if foot else None)


def bar(name, p, n, w, o0, o1, col='frame', feet=None):
    """the flat bar itself: along the points p, n = outward directions; feet: directions along which its two ends are cut"""
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]; n = n - np.sum(n * t, 1)[:, None] * t; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(n, t); h = b * np.reshape(w, (-1, 1)) / 2; P = np.array([p - h + n * o1, p + h + n * o1, p + h + n * o0, p - h + n * o0, p - h + n * o1]).transpose(1, 0, 2); w = np.broadcast_to(w, len(p))
    if feet:
        for j, d in zip((0, -1), feet): P[j] += t[j] * (w[j] / 2 * (d @ t[j]) / (d @ b[j]) * np.array([-1, 1, 1, -1, -1]))[:, None]
    c = P[:-1, :-1]; g = np.cross(P[1:, :-1] - c, P[:-1, 1:] - c)[:, 0]; f = bool(np.sum(g * n[:-1]) < 0); e = lambda q: np.repeat(q[:4].mean(0)[None], 5, 0); q = one(name, np.concatenate([[e(P[0])], P, [e(P[-1])]]), col); q.flip = f; return q


BOW = lambda u: 4.40 + .20 * abs(u) ** 1.6          # frame of the windscreen
BOW2 = lambda u: 5.66 + .03 * abs(u) ** 2           # frame between hood and rear glass
WB = lambda u: .084 + .040 * np.abs(u) ** 2.2


def corner(name, edge, s, dz, du, n=7):
    """rounded corner of a window at the foot of a frame: edge(u) = the frame's edge; the rounding reaches dz along the sill (its sign tells the side) and du up the frame"""
    a = np.linspace(0, np.pi / 2, n); P = []
    for k in (0, .5, 1.):
        q = []
        for t in a: u = 1 - du * (1 - np.cos(t)) * k; z = edge(u) + dz * (1 - np.sin(t)) * k; q.append(glass(z, s * u) + normal(z, s * u) * .0050)
        P.append(q)
    q = one(name, np.array(P), 'frame'); c = q.P; q.flip = bool(np.cross(c[2, 3] - c[1, 3], c[1, 4] - c[1, 3]) @ normal(edge(1), s) < 0); return q


def canopy():
    Z = [z for z in A.R_COCK if S.ZG0 <= z <= S.ZG1]; U = np.linspace(-1, 1, 27); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    U = np.concatenate([-np.linspace(1, 0, 15) ** .85, (np.linspace(0, 1, 15) ** .85)[1:]]); w = WB(U)
    band('bow', [(BOW(u), u) for u in U], w, -.034, .0055); band('bowr', [(BOW(u) + .010, u) for u in U], .010, -.02, .0070, 'rubber'); band('bowi', [(BOW(u), u) for u in U], w + .020, -.046, -.030, 'black')
    band('bow2', [(BOW2(u), u) for u in U], .082, -.034, .0055); band('bow2i', [(BOW2(u), u) for u in U], .10, -.044, -.030, 'black')
    for s in (1, -1): corner('cor1', lambda u: BOW(u) + WB(u) / 2 - .004, s, .200, .240); corner('cor2', lambda u: BOW2(u) - .038, s, -.200, .240); corner('cor3', lambda u: BOW2(u) + .038, s, .150, .200); corner('cor4', lambda u: BOW(u) - WB(u) / 2 + .004, s, -.120, .160)
    e = np.array([.0004, .0016, .004, .0075, .012, .018, .026, .037, .052, .072, .10, .135, .185]); zs = np.concatenate([S.ZG0 + e, np.linspace(S.ZG0 + .26, 6.24, 20), S.ZG1 - np.array([.16, .135, .11, .085, .062, .044, .030, .019, .011, .005, .0015])])          # rail around the foot of the glass
    w = np.minimum(np.minimum(.032, .020 + (zs - S.ZG0) * .06), .022 + (S.ZG1 - zs) * .10); band('sill', [(S.ZG1 - .0006, 0)] + [(z, .985) for z in zs[::-1]] + [(zs[0], 0)] + [(z, -.985) for z in zs] + [(S.ZG1 - .0006, 0)], np.concatenate([[w[-1]], w[::-1], [w[0]], w, [w[-1]]]), -.012, .0040, foot=False)
    for x, y in ((0, -.060), (.240, -.130), (-.240, -.130)): slab('mirror', (x, S.outline(4.46)[0][0, 1] + y, 4.505), (.130, .056, .026), 'black', bevel=.010)


# ---------------------------------------------------------------- cockpit
OY, OZ = 1.000, .645          # pilot: up and aft from the layout in kit/crew.py
CONS = K({3.43: 1.10, 3.8: 1.115, 4.3: 1.110, 5.30: 1.120, 5.48: 1.290, 5.7: 1.350, 6.44: 1.440})          # upper side of the consoles, behind them the shelf under the rear glass
FLOOR = K({3.43: 1.06, 3.7: .95, 3.95: .78, 5.34: .78, 5.45: 1.00, 5.60: 1.285, 5.9: 1.345, 6.44: 1.435})


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    R = []
    for z in [z for z in A.R_COCK if S.ZG0 < z < S.ZG1]:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xc = max(xs - .046, .012); yc = min(float(CONS(z)), ys - .045); xi = min(.225, xc * .6); yf = min(float(FLOOR(z)), yc - .008)
        R.append([(xs, ys, z), (max(xs - .014, .010), ys + .003, z), (max(xs - .032, .008), ys - .014, z), (xc, yc + .025, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R.append([(0, S.outline(S.ZG1)[0][0, 1] - .02 * (k > 1), S.ZG1 - .0005) if k < 4 else (0, R[-1][k][1], S.ZG1 - .0005) for k in range(8)]); R = np.array(R); M = np.array([-1, 1, 1])          # (closed behind the glass)
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    for z, l, h in ((4.72, .15, .020), (4.92, .17, .026), (5.12, .13, .020)): slab('sw', (.325, float(CONS(z)) + h / 2, z), (.16, h, l), 'black', bevel=.006, mirror=True)          # switches on the consoles
    # glare shield, instrument panel
    H = K({3.44: 1.250, 3.55: 1.300, 3.7: 1.352, 3.9: 1.405, 4.1: 1.445, 4.3: 1.470, 4.45: 1.480, 4.505: 1.476, 4.535: 1.455}); V = np.linspace(-1, 1, 11); R = []
    for z in (3.444, 3.457, 3.476, 3.505, 3.55, 3.62, 3.72, 3.84, 4.0, 4.15, 4.30, 4.42, 4.48, 4.515, 4.535): P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); y = max(min(float(H(z)), P[0, 1] - .035), ys - .012); R.append(np.stack([(xs - min(.022, xs * .4)) * V, ys - .012 + (y - ys + .012) * (1 - np.abs(V) ** 2.8), np.full(11, z)], 1))
    R.append(R[-1] + [0, -.05, .006]); one('shield', np.array(R), 'black'); q = one('shieldu', np.array(R)[1:] * [.985, 1, 1] - [0, .010, .004], 'black'); q.flip = True; x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5)
    e = R[-1]; top = lambda a: min(1.440 - .055 * abs(a / .390) ** 2.8, float(np.interp(a, e[:, 0], e[:, 1])) + .035)          # upper edge of the panel: under the shield
    P = np.array([[(.390 * u * (1 - .10 * (1 - v) ** 2), lerp(1.095, top(.390 * u), v), lerp(4.600, 4.545, v)) for u in x] for v in y]); one('panelr', P - [0, 0, .004], 'black', True); add(Patch('panelF', P, np.stack([np.repeat(x[None] * .390, 5, 0), np.repeat(y[:, None] * .345, 9, 1)], -1), 'panelF', flip=True))
    slab('panelb', (0, 1.255, 4.525), (.74, .28, .04), 'black'); slab('pedestal', (0, .970, 4.73), (.15, .34, .20), 'console', rot=-10, bevel=.01)
    # head-up display: housing on the shield, one tilted glass in a frame
    slab('hud', (0, 1.485, 4.34), (.185, .075, .25), 'black', bevel=.02); slab('hudl', (0, 1.523, 4.36), (.13, .010, .14), 'lens', bevel=.004)
    for s in (1, -1): slab('hudp', (s * .098, 1.580, 4.395), (.012, .190, .055), 'black', rot=24, bevel=.004)
    P = np.array([[(x, 1.505 + v * .190, 4.450 - v * .098) for x in (-.093, .093)] for v in (0, 1)]); add(Patch('hudg', P, P[..., :2], 'glass', 'Canopy', 'glass', flip=True)); slab('hudb', (0, 1.694, 4.351), (.200, .008, .012), 'black', bevel=.002)
    # control stick, throttles, pilot in a K-36 seat with its two stabilising booms
    y, z = OY, OZ; tube('stick', [(0, .08 + y, 4.00 + z), (0, .17 + y, 4.015 + z), (0, .245 + y, 3.985 + z)], [.014, .016, .019], 'black', 6); tube('throttle', [(-.33, .14 + y, 4.03 + z), (-.33, .225 + y, 4.015 + z), (-.32, .24 + y, 4.07 + z)], [.016, .024, .022], 'black', 6)
    o = (0, y + .02, z + .27); crew.seat(o); n0 = len(PATCHES)
    for s in (1, -1): tube('boom', [(s * .158, .50, 4.50), (s * .158, .800, 4.555), (s * .158, .815, 4.557)], [.030, .030, .018], 'metal', 8); slab('side', (s * .200, .12, 4.10), (.022, .22, .44), 'seat', rot=8, bevel=.006)
    slab('chute', (0, .755, 4.505), (.21, .10, .24), 'cushion', rot=14, bevel=.03); slab('red', (.090, .28, 3.86), (.030, .05, .05), 'red', bevel=.01); crew.move(n0, o)
    crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.255, .37 + y, 4.47 + z), (.25, .25 + y, 4.36 + z), (.14, .235 + y, 4.12 + z), (.03, .24 + y, 4.02 + z)], [(-.19, .49 + y, 4.51 + z), (-.27, .37 + y, 4.48 + z), (-.31, .25 + y, 4.38 + z), (-.325, .23 + y, 4.18 + z), (-.325, .245 + y, 4.07 + z)]], [(.012, .245 + y, 3.985 + z), (-.322, .25 + y, 4.04 + z)])
    # light cover with ribs under the rear glass, equipment in front of it
    R = []; V = np.linspace(-1, 1, 11); zs = np.array([5.62, 5.635, 5.66, 5.80, 5.95, 6.10, 6.22, 6.30, 6.36, 6.395])
    for z in zs: P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xs, ys = (xs, ys) if z < 6.25 else (float(np.interp(z, [6.24, 6.44], [.412, .30])), float(np.interp(z, [6.24, 6.44], [1.525, 1.55]))); h = min(.120, P[0, 1] - ys - .05) * float(smooth(5.60, 5.66, z)); R.append(np.stack([(xs - .034) * V, ys - .055 + h * (1 - np.abs(V) ** 2.4), np.full(11, z)], 1))
    R = np.array(R); outward(one('cover', R, 'cover'))
    for j in (2, 4, 6, 8): tube('rib', R[2:-1, j] + [0, .002, 0], .005, 'rib', 4, cap=False)
    for i in (3, 5, 6): tube('rib2', R[i, 1:-1] + [0, .002, 0], .005, 'rib', 4, cap=False, up=(0, 0, 1))
    slab('unit', (0, 1.370, 5.60), (.46, .16, .10), 'black', bevel=.02); slab('unit2', (-.20, 1.47, 5.575), (.13, .07, .09), 'dark', bevel=.015)


# ---------------------------------------------------------------- nose: infrared sensor, probes, antennas
def side(z, y, s=1):
    """point of the nose's side at the height y and the outward direction"""
    P, a, f = S.outline(z); i = np.flatnonzero((a >= f['S']) & (P[:, 0] > .04)); j = i[np.argmin(np.abs(P[i, 1] - y))]; t = float(a[j]); d = at(P, a, t + .01) - at(P, a, t - .01); n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-12); return np.array([P[j, 0] * s, P[j, 1], z]), np.array([n[0] * s, n[1], 0.])


def turned(name, x, pts, col, n=16, sq=1.0):
    """a round body: (z, y, radius[, x]) along its axis"""
    a = np.radians(np.linspace(90, -270, n + 1)); P = np.array([np.stack([(q[3] if len(q) > 3 else x) + q[2] * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** sq, q[1] + q[2] * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** sq, np.full(n + 1, q[0])], 1) for q in pts]); outward(one(name, P, col)); return P


def front():
    """pitot boom on the radome, infrared sensor"""
    tube('boom', [(0, 0, .14), (0, 0, .02), (0, 0, -.05), (0, 0, -.32), (0, 0, -.34), (0, 0, -.74), (0, 0, -.745)], [.050, .030, .021, .017, .011, .009, .004], 'probe', 10)          # pitot boom on the radome
    # infrared sensor: a ball in a streamlined housing in front of the windscreen, to the right of the middle. The housing runs from a rim round the ball
    # (a little further forward below than above) to a drop-shaped line on the skin; f: angle round the ball, 90 = above, -90 = the chin in front
    f = np.linspace(-90, 270, 33); u = np.where(f <= 90, f, 180 - f); sx = np.where(f <= 90, 1, -1); r = np.radians(f); w = ((1 + np.sin(r)) / 2)[:, None]; g = [-90, -60, -30, 0, 30, 60, 78, 90]; pc = lambda v: PchipInterpolator(g, v)(u)
    x, z = .31 + .012 * w[:, 0] ** 2 + sx * pc([0, .062, .106, .130, .128, .092, .046, 0]), pc([3.128, 3.142, 3.200, 3.320, 3.480, 3.655, 3.735, 3.760]); F = np.stack([x, [top_y(c, b) - .006 for b, c in zip(x, z)], z], 1); m = np.array([.31, 1.273, 0.])
    ring = lambda k, dz: m + np.stack([k * np.cos(r), k * np.sin(r), 3.203 + .047 * w[:, 0] + dz], 1); E = ring(.109, .009); d = F - E; up = w ** 2
    B = E + up * [0, .030, .170] + (1 - up) * (np.stack([np.cos(r), np.sin(r), 0 * r], 1) * .012 + d * [.10, .38, .20]); C = F + up * [0, .014, -.160] + (1 - up) * d * [-.10, -.24, -.12]; t = np.linspace(0, 1, 11)[:, None, None]
    outward(one('irst', np.concatenate([[ring(.097, 0), ring(.103, 0)], (1 - t) ** 3 * E + 3 * (1 - t) ** 2 * t * B + 3 * (1 - t) * t ** 2 * C + t ** 3 * F]), 'frame'))
    W = np.stack([ring(.0975, -.001), ring(.086, .030), np.repeat(m[None] + [0, 0, 3.262], len(f), 0)]); q = one('irstc', W, 'dark'); q.flip = bool(np.cross(W[1, 9] - W[0, 9], W[0, 10] - W[0, 9])[2] > 0)
    ball('irstb', (.31, 1.273, 3.240), (.092, .092, .092), 'lens', 18, 11); ball('irstw', (.31, 1.273, 3.240), (.0932, .0932, .0932), 'bronze', 12, 7, lat=(-24, 50), lon=(-42, 42))


def nose():
    front()
    for s in (1, -1):
        # air data probes on both sides behind the seat, small ones on the nose
        p, n = side(6.27, 1.150, s); q = p + n * .105 + [0, .075, .030]; tube('probel', [p - n * .015, p + n * .050 + [0, .030, .005], q], [.030, .022, .018], 'dark', 8, up=(0, 0, 1), flat=.55); tube('probea', [q + [0, 0, .050], q + [0, 0, .030], q + [0, .008, -.20], q + [0, .012, -.36], q + [0, .013, -.37], q + [0, .022, -.70], q + [0, .022, -.71]], [.004, .021, .020, .018, .012, .010, .004], 'probe', 8)
        for z, y in ((3.02, .270), (3.16, .100)): p, n = side(z, y, s); tube('aoa', [p - n * .01, p + n * .008, p + n * .010, p + n * .050 + [0, 0, .010], p + n * .085 + [0, 0, .022]], [.034, .032, .014, .010, .004], 'steel', 8, up=(0, 0, 1))
        p, n = side(4.62, .600, s); tube('temp', [p - n * .01, p + n * .050, p + n * .066 + [0, 0, -.045]], [.012, .011, .010], 'black', 6, up=(0, 0, 1))
    y = lambda z: float(_t['top'](z)); blade('ant1', (0, y(7.96) - .010, 7.96), .205, .185, .110, .110, .024, 'probe'); blade('ant2', (0, y(8.39) - .010, 8.39), .205, .185, .110, .110, .024, 'frame')
    b = lambda z: float(_t['bot'](z)); blade('ant3', (0, b(4.75) + .010, 4.75), .150, .200, .120, .085, .024, 'belly', d=(0, -1, 0)); blade('ant4', (0, b(6.55) + .010, 6.55), .120, .160, .100, .06, .020, 'black', d=(0, -1, 0)); ball('ant5', (0, b(3.62) + .012, 3.62), (.060, .040, .110), 'belly', 12, 6)


def gun():
    """the 30 mm gun in the root of the right strake: a low fairing, its open front end with the barrel in it"""
    Z = np.array([7.02, 7.025, 7.04, 7.08, 7.18, 7.35, 7.6, 7.9, 8.2, 8.45]); V = np.linspace(-1, 1, 13); H = K({7.02: .040, 7.025: .046, 7.04: .052, 7.08: .057, 7.35: .058, 7.7: .044, 8.1: .017, 8.45: -.004}); P = np.zeros((len(Z), 13, 3))
    for i, z in enumerate(Z):
        q, s, f = S.outline(float(z)); t0 = cross_x(q, s, .915, f['H'], f['E'])
        for j, v in enumerate(V): t = t0 + v * lerp(.082, .050, float(smooth(7.5, 8.45, z))); p = at(q, s, t); d = at(q, s, t + .01) - at(q, s, t - .01); n = np.array([-d[1], d[0]]) / np.linalg.norm(d); P[i, j] = (*(p + n * (float(H(z)) * np.sqrt(max(1 - abs(v) ** 2.4, 0)) - .004)), z)
    outward(one('gun', P, 'frame')); a = P[0]; m = a[[0, -1]].mean(0); W = np.stack([a, m + (a - m) * .86 + [0, 0, .002], m + (a - m) * .80 + [0, 0, .16]]); q = one('gunm', W, 'black'); q.flip = True; one('gunb', np.stack([W[-1], np.repeat(m[None] + [0, 0, .16], 13, 0)]), 'black').flip = True
    c = P[0, 6] * [1, 1, 0] - [0, .026, 0]; tube('barrel', [c + [0, 0, 6.985], c + [0, 0, 7.02], c + [0, 0, 7.20]], [.021, .023, .023], 'steel', 10); tube('bore', [c + [0, 0, 6.983], c + [0, 0, 6.99]], [.013, .013], 'black', 8)


# ---------------------------------------------------------------- pylons, launch rails
XP1, XP2, XP3 = 4.64, 6.21, 7.395          # under the wing: inner, outer; at the wing tip
XC, YC = 1.160, -1.070                     # missiles under the engine bays


def pylon(name, x, layers, chart):
    """layers: (height, front end, rear end, thickness) from the wing downwards"""
    g = np.array([0, .010, .035, .09, .20, .45, .72, .90, 1.]); w = np.array([.06, .40, .70, .94, 1, 1, .86, .45, .06]); R = []
    for y, z0, z1, t in layers: z = z0 + g * (z1 - z0); k = w * t / 2; R.append(np.concatenate([np.stack([x + k, np.full(9, y), z], 1), np.stack([x - k, np.full(9, y), z], 1)[::-1], [[x + k[0], y, z[0]]]]))
    P = np.array(R); h = layers[0][0] - layers[-1][0] + .08; both(name, P, np.stack([P[..., 2], P[..., 1] + np.where(np.arange(19) < 9, 0, h)], -1), chart, split=False, flip=True); W = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 19, 0)]); both(name + '_b', W, W[..., [2, 0]] * .3, 'skin', split=False, flip=True); W = np.stack([P[0], np.repeat(P[0].mean(0)[None], 19, 0)]); both(name + '_t', W, W[..., [2, 0]] * .3, 'skin', split=False)


def rail(x, y, z0, z1, a=.036, b=.040, col='rail'):
    """launch rail: a bar with chamfered edges and a pointed front"""
    zs = np.array([z0, z0 + .03, z0 + .12, z0 + .26, z1 - .16, z1 - .03, z1]); k = np.array([.08, .42, .76, 1, 1, .84, .30]); c = np.array([[-1, -.7], [-.7, -1], [.7, -1], [1, -.7], [1, .7], [.7, 1], [-.7, 1], [-1, .7], [-1, -.7]]); P = np.array([np.stack([x + c[:, 0] * a * q, y + c[:, 1] * b * q, np.full(9, z)], 1) for z, q in zip(zs, k)]); both('rail', P, sw(col, P), 'sw', split=False, flip=True)


def feet(x, y, L):
    """the streamlined feet by which a pylon's beam hangs from the wing"""
    for a, b in L: pylon('foot', x, ((y + .125, a - .06, b + .10, .150), (y + .060, a - .02, b + .03, .118), (y, a, b, .100)), 'pylon')


def tiprail():
    """launcher at the wing tip: a deep bar with a pointed nose, flush with the wing, with a paint chart of its own"""
    zs = np.array([13.560, 13.572, 13.61, 13.70, 13.86, 14.08, 14.4, 14.9, 15.5, 16.0, 16.4, 16.75, 17.02]); k = np.array([.06, .22, .42, .66, .86, .97, 1, 1, 1, .98, .84, .62, .36]); yc = np.interp(zs, [13.56, 14.1, 15.0, 17.02], [.425, .460, .478, .530]); c = np.array([[1, .45], [1, -.45], [.80, -.80], [.40, -1], [-.40, -1], [-.80, -.80], [-1, -.35], [-1, .35], [-.80, .80], [-.40, 1], [.40, 1], [.80, .80], [1, .45]])
    P = np.array([np.stack([XP3 + c[:, 0] * .070 * lerp(q, 1, .25), y + c[:, 1] * .098 * q, np.full(13, z)], 1) for z, q, y in zip(zs, k, yc)]); s = A.length(P[6]); both('tiprail', P, np.stack([P[..., 2], np.repeat(s[None], len(zs), 0)], -1), 'tiprail', split=False)
    for e, fl in ((0, False), (-1, True)): fan('tiprail_e', P[e].mean(0), P[e], 'dark', flip=fl)
    slab('tipshoe', (XP3, .362, 14.95), (.060, .040, 2.20), 'rail', bevel=.012, mirror=True)


def weapons():
    pylon('pyl1', XP1, ((.415, 13.22, 15.42, .098), (.360, 13.16, 15.44, .110), (.270, 13.18, 15.40, .110), (.215, 13.26, 15.30, .086)), 'pylon'); feet(XP1, .415, ((13.44, 13.96), (14.62, 15.16))); rail(XP1, .158, 12.62, 15.78, .052, .060)
    pylon('pyl2', XP2, ((.405, 14.42, 16.42, .088), (.350, 14.34, 16.44, .100), (.275, 14.36, 16.40, .100), (.225, 14.44, 16.28, .078)), 'pylon'); feet(XP2, .405, ((14.72, 15.20), (15.82, 16.26))); rail(XP2, .186, 13.98, 16.74, .038, .042)
    pylon('pyl3', XC, ((-.62, 10.98, 13.50, .135), (-.80, 10.98, 13.50, .140), (-.900, 11.02, 13.44, .135), (-.938, 11.12, 13.30, .100)), 'pylon'); [slab('eject', (XC, -.945, z), (.075, .040, .20), 'dark', bevel=.010, mirror=True) for z in (11.55, 12.85)]
    tiprail()


# ---------------------------------------------------------------- outside
WICKS = (3.48, 3.68)          # heights of the static dischargers of the fins


def fintips():
    """antennas behind the tip of each fin"""
    x = A.XF; te = lambda y: float(A.fin_te(y))
    for s in (1, -1):
        tube('rwr', [(s * x, 3.300, te(3.3) - .34), (s * x, 3.300, te(3.3) - .20), (s * x, 3.300, te(3.3) + .10), (s * x, 3.300, te(3.3) + .20), (s * x, 3.300, te(3.3) + .29)], [.010, .034, .040, .034, .008], 'probe', 10)
        for y, l in ((3.165, .23), (3.055, .27)): tube('rod', [(s * x, y, te(y) - .03), (s * x, y, te(y) + l * .55), (s * x, y, te(y) + l * .57), (s * x, y, te(y) + l)], [.016, .015, .026, .010], 'probe' if y > 3.1 else 'black', 7)


RWRT, FAIR, BEACON = ((.335, .400, 21.02), (.050, .105, .150), 'probe'), (19.02, 19.62, 20.18), (12.35, 'light_l')          # antennas at the end of the tail boom (place, size, colour), small covers on it, beacon on the back
DUCTS = ((1.02, 16.15, .16), (1.30, 14.62, .13), (.98, 13.30, .13))          # small air scoops on the engine bays: x, z, length


def outside():
    fintips()
    # end of the tail boom: warning antennas on both sides, light
    (x, y, z), r, c = RWRT; [ball('rwrt', (s * x, y, z), r, c, 12, 8) for s in (1, -1)]
    ball('taill', (0, .372, ZN + 3.19), (.030, .030, .030), 'light_w', 10, 6)
    for z in FAIR: slab('fair', (0, float(_t['top'](z)) + .004, z), (.075, .022, .13), 'probe', bevel=.006, taper=((1, .3), 1))
    # beacons, position lights
    t = lambda z: float(_t['top'](z)); ball('beacon', (0, t(BEACON[0]) - .004, BEACON[0]), (.040, .042, .065), BEACON[1], 10, 6); ball('beaconb', (0, low_y(9.3, 0) + .006, 9.3), (.040, .042, .065), 'light_l', 10, 6)
    for s, c in ((1, 'light_r'), (-1, 'light_l')): ball('navt', (s * (XP3 + .050), .500, 13.98), (.030, .036, .085), c, 10, 6)
    # small air scoops and outlets on the engine bays, drains below
    for a, z, l in DUCTS: slab('duct', (a, top_y(z, a) + .012, z), (.085, .036, l), 'skin', bevel=.005, taper=((1, .25), 1), mirror=True)
    for a, z in ((1.30, 14.4), (.98, 15.0), (1.20, 16.32)): slab('ductb', (a, low_y(z, a) - .010, z), (.090, .036, .17), 'belly', bevel=.005, taper=((1, .25), 1), mirror=True)
    tube('drain', [(1.38, low_y(15.4, 1.38) + .01, 15.40), (1.38, low_y(15.4, 1.38) - .07, 15.46)], [.015, .011], 'dark', 6, mirror=True); ball('blist', (0, low_y(10.2, 0) + .010, 10.2), (.10, .045, .30), 'belly', 12, 6)
    # hinges and jacks of the flaperons below the wing, joints of the leading-edge flaps
    for x, l in ((2.92, .66), (4.62, .56)):
        z = np.linspace(-.42, .30, 9) * l / .66 + float(A.hinge(x)); f = np.linspace(0, 1, 9); t = np.sin(np.pi * np.clip(f, .006, .994) ** .85) ** .6; h = np.radians(np.linspace(-90, 90, 9)); yw = [float(S.wing_y(x, v)[1]) for v in z]; P = np.array([np.stack([x + .042 * q * np.sin(h), b + .014 - (.066 * q + .014) * np.cos(h) ** .8, np.full(9, v)], 1) for v, q, b in zip(z, t, yw)]); both('jack', P, sw('belly', P), 'sw', split=False, flip=True)
    # static dischargers
    def wick(name, p, l, objs): n = len(PATCHES); tube(name, [p, np.asarray(p) + [0, -.004, .01 + l]], [.0045, .0028], 'black', 3, mirror=True); PATCHES[n].obj, PATCHES[n + 1].obj = objs
    for x in (5.75, 6.25, 6.75, 7.18): wick('wick', (x, float(np.mean(S.wing_y(x, float(S.wing_te(x))))), float(S.wing_te(x)) - .01), .13, ('Body', 'Body'))
    for x in (3.0, 3.5, 3.95, 4.36): wick('wicks', (x, A.YS, float(A.stab_te(x)) - .01), .13, ('StabR', 'StabL'))
    for y in WICKS: wick('wickf', (A.XF, y, float(A.fin_te(y)) - .01), .13, ('Body', 'Body'))


def build():
    n = len(PATCHES); canopy(); cockpit(); nose(); gun(); weapons(); outside(); return PATCHES[n:]
