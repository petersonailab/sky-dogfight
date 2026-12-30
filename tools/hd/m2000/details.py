"""Mirage 2000-5: canopy, cockpit with pilot, probes and antennas, the parts at the top of the fin, scoops, tail hook, pylons and launchers, lights and other small parts.
The places were measured in the photographs that the shape comes from (shape.py)."""
import numpy as np
import shape as S
import airframe as A
from shape import K, smooth, lerp, _t, ZN
from kit import bits, crew, geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, cross_x, outward
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'skin', 'frame', 'belly', 'lens', 'red', 'amber', 'radome', 'rubber', 'steel', 'pylon', 'finskin', 'tan']


def top_y(z, x):
    """height of the upper side at a distance x from the centre"""
    P, s, f = S.outline(z); return float(at(P, s, cross_x(P, s, abs(x), 0, f['E'] if 'E' in f else f['W']) if x else 0)[1])


def low_y(z, x):
    """height of the lower side"""
    if z > S.ZD and abs(x) > S.edge(z)[0]: return float(S.wing_y(abs(x), z)[1])
    P, s, f = S.outline(z); i = np.flatnonzero(s >= f['E2' if 'E2' in f else 'W']); d = P[i, 0] - abs(x); k = i[np.flatnonzero(d[:-1] * d[1:] <= 0)]; return float(P[k, 1].min()) if len(k) else float(P[-1, 1])


def side(z, y, s=1, lo=.05):
    """point of the body's side at the height y and the outward direction"""
    P, a, f = S.outline(z); i = np.flatnonzero((a >= f['V']) & (a <= f['B'] * .8) & (P[:, 0] > lo)); return out(z, float(a[i[np.argmin(np.abs(P[i, 1] - y))]]), s)


def out(z, t, s=1):
    """the same for the arc length t of the section"""
    P, a, f = S.outline(z); p, d = at(P, a, t), at(P, a, min(t + .01, a[-1])) - at(P, a, max(t - .01, 0)); n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-12); return np.array([p[0] * s, p[1], z]), np.array([n[0] * s, n[1], 0.])


# ---------------------------------------------------------------- canopy: windscreen in one piece, a bow, the hood that opens
def glass(z, u):
    """point of the glass at z; u = -1 left edge, 0 top, 1 right edge"""
    P, s, f = S.outline(z); x, y = at(P, s, abs(u) * f['G']); return np.array([x * np.sign(u) if u else 0., y, z])


def normal(z, u):
    e = 4e-3; z = np.clip(z, S.ZG0 + .02, S.ZG1 - .03); a = glass(z, min(u + e, 1)) - glass(z, max(u - e, -1)); b = glass(z + e, u) - glass(z - e, u); n = np.cross(b, a); return n / max(np.linalg.norm(n), 1e-9)


def bar(name, p, n, w, o0, o1, col='frame', feet=None):
    """a flat bar along the points p, n = outward directions; it reaches from o0 inside to o1 outside; feet: directions along which its two ends are cut"""
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]; n = n - np.sum(n * t, 1)[:, None] * t; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(n, t); h = b * np.reshape(w, (-1, 1)) / 2; P = np.array([p - h + n * o1, p + h + n * o1, p + h + n * o0, p - h + n * o0, p - h + n * o1]).transpose(1, 0, 2); w = np.broadcast_to(w, len(p))
    if feet:
        for j, d in zip((0, -1), feet): P[j] += t[j] * (w[j] / 2 * (d @ t[j]) / (d @ b[j]) * np.array([-1, 1, 1, -1, -1]))[:, None]
    c = P[:-1, :-1]; g = np.cross(P[1:, :-1] - c, P[:-1, 1:] - c)[:, 0]; f = bool(np.sum(g * n[:-1]) < 0); e = lambda q: np.repeat(q[:4].mean(0)[None], 5, 0); q = one(name, np.concatenate([[e(P[0])], P, [e(P[-1])]]), col); q.flip = f; return q


def band(name, path, w, o0, o1, col='frame', foot=True):
    """the same along a line on the glass, path = [(z, u), ...]; foot: its ends are cut parallel to the edge of the glass"""
    return bar(name, np.array([glass(z, u) for z, u in path]), np.array([normal(z, u) for z, u in path]), w, o0, o1, col, [glass(path[j][0] + .01, path[j][1]) - glass(path[j][0] - .01, path[j][1]) for j in (0, -1)] if foot else None)


def bow(u, dz=0.):
    """the bow lies in a plane that leans forward: z of its middle line at u"""
    z = 3.55
    for _ in range(12): z = 3.46 + dz + (1.24 - glass(z, u)[1]) * .53
    return float(z)


def canopy():
    Z = [z for z in A.R_COCK if S.ZG0 <= z <= S.ZG1]; U = np.linspace(-1, 1, 27); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    # the bow: rim of the windscreen and rim of the hood with a dark joint between them, a black seal behind; dark inside
    U = np.concatenate([-np.linspace(1, 0, 13) ** .85, (np.linspace(0, 1, 13) ** .85)[1:]]); B = lambda dz: [(bow(u, dz), u) for u in U]
    band('bow', B(0), .088, -.030, .0055); band('bowj', B(.002), .006, -.02, .0066, 'rubber'); band('bowr', B(.052), .017, -.034, .0045, 'black'); band('bowi', B(.010), .115, -.046, -.027, 'black'); band('bowk', B(.075), .030, -.075, -.040, 'dark')
    # seal along the foot of the glass
    zs = np.concatenate([S.ZG0 + np.array([.0006, .002, .005, .010, .018, .030, .048, .072, .11, .17]), np.linspace(2.80, 4.42, 17), [4.50, 4.55, 4.585, 4.61, 4.63, 4.648, 4.660, 4.668, 4.6725, 4.6745]]); w = np.minimum(np.minimum(.017, .008 + (zs - S.ZG0) * .1), .008 + (S.ZG1 - zs) * .1)
    band('sill', [(zs[-1], 0)] + [(z, .992) for z in zs[::-1]] + [(zs[0], 0)] + [(z, -.992) for z in zs] + [(zs[-1], 0)], np.concatenate([[w[-1]], w[::-1], [w[0]], w, [w[-1]]]), -.010, .0030, 'rubber', foot=False)
    for x, y in ((0, 1.168), (.150, 1.122), (-.150, 1.122)): slab('mirror', (x, y, 3.560 + abs(x) * .20), (.105, .042, .024), 'black', bevel=.010)          # three mirrors behind the bow
    for s in (1, -1): p = [np.array([s * .055 * k, 0, 0]) + [0, float(S.TOP and _t['top'](z)) + .005, z] for k, z in ((1, 4.26), (1, 4.34), (1, 4.52), (1.05, 4.70))]; bar('strip', np.array(p), np.repeat([[0, 1., 0]], 4, 0), .012, -.012, .010, 'white')          # two thin strips on the rear part of the glass


# ---------------------------------------------------------------- cockpit
OY, OZ = .388, -.615          # pilot: up and aft from the layout in kit/crew.py
CONS = K({2.54: .60, 2.7: .575, 2.9: .560, 4.18: .575, 4.28: .70, 4.38: .815, 4.50: .845, 4.68: .90})          # upper side of the consoles, behind the seat the shelf under the end of the glass
FLOOR = K({2.54: .585, 2.68: .45, 2.85: .25, 3.0: .20, 4.16: .20, 4.27: .62, 4.38: .80, 4.50: .838, 4.68: .895})


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    R = []
    for z in [z for z in A.R_COCK if S.ZG0 < z < S.ZG1] + [4.22, 4.29]:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xc = max(xs - .042, .012); yc = min(float(CONS(z)), ys - .045); xi = min(.212, xc * .6); yf = min(float(FLOOR(z)), yc - .008)
        R.append([(xs, ys, z), (max(xs - .014, .010), ys + .003, z), (max(xs - .031, .008), ys - .014, z), (xc, yc + .025, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R = sorted(R, key=lambda r: r[0][2]); y1 = float(_t['top'](S.ZG1)); R.append([(0, y1 - .02 * (k > 1), S.ZG1 - .0004) if k < 4 else (0, R[-1][k][1], S.ZG1 - .0004) for k in range(8)]); R = np.array(R); M = np.array([-1, 1, 1])          # (closed behind the glass)
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    for z, l, h in ((3.66, .15, .020), (3.86, .17, .026), (4.04, .12, .020)): slab('sw', (.300, float(CONS(z)) + h / 2, z), (.15, h, l), 'black', bevel=.006, mirror=True)          # switches on the consoles
    # glare shield, instrument panel
    H = K({2.56: .640, 2.7: .735, 2.9: .820, 3.1: .872, 3.3: .930, 3.42: .958, 3.54: .972, 3.60: .968, 3.635: .955, 3.655: .930}); V = np.linspace(-1, 1, 11); R = []
    for z in (2.560, 2.575, 2.595, 2.625, 2.67, 2.74, 2.84, 2.96, 3.10, 3.24, 3.38, 3.50, 3.59, 3.635, 3.655): P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); y = max(min(float(H(z)), P[0, 1] - .030), ys - .012); R.append(np.stack([(xs - min(.022, xs * .4)) * V, ys - .012 + (y - ys + .012) * (1 - np.abs(V) ** 2.8), np.full(11, z)], 1))
    R.append(R[-1] + [0, -.05, .006]); one('shield', np.array(R), 'black'); q = one('shieldu', np.array(R)[1:] * [.985, 1, 1] - [0, .010, .004], 'black'); q.flip = True; x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5)
    e = R[-1]; top = lambda a: min(.918 - .055 * abs(a / .325) ** 2.8, float(np.interp(a, e[:, 0], e[:, 1])) + .035)          # upper edge of the panel: under the shield
    P = np.array([[(.325 * u * (1 - .08 * (1 - v) ** 2), lerp(.600, top(.325 * u), v), lerp(3.705, 3.665, v)) for u in x] for v in y]); one('panelr', P - [0, 0, .004], 'black'); add(Patch('panelF', P, np.stack([np.repeat(x[None] * .325, 5, 0), np.repeat(y[:, None] * .345, 9, 1)], -1), 'panelF', flip=True))
    slab('panelb', (0, .750, 3.645), (.615, .28, .04), 'black'); slab('pedestal', (0, .44, 3.70), (.17, .34, .14), 'console', rot=-8, bevel=.01)
    # head-up display: housing on the shield, a curved glass between two arms that carry a hood
    slab('hud', (0, .985, 3.46), (.205, .075, .30), 'black', bevel=.02); slab('hudf', (0, .945, 3.665), (.21, .080, .05), 'dark', bevel=.012); slab('hudl', (0, 1.022, 3.50), (.15, .012, .16), 'lens', bevel=.004); slab('cam', (0, .868, 3.00), (.050, .050, .075), 'black', bevel=.010)
    for s in (1, -1): slab('huda', (s * .116, 1.055, 3.632), (.012, .175, .080), 'black', rot=-6, bevel=.004)
    P = np.array([[(x, .985 + v * .150, 3.590 + v * .062 - .012 * (1 - (x / .110) ** 2)) for x in (-.110, -.055, 0, .055, .110)] for v in (0, .5, 1)]); add(Patch('hudg', P, P[..., :2], 'glass', 'Canopy', 'glass', flip=True)); slab('hudb', (0, 1.140, 3.655), (.246, .009, .022), 'black', bevel=.003)
    # stick in the middle, throttle on the left
    tube('stick', [(0, .24, 3.60), (0, .45, 3.565), (0, .62, 3.540), (.004, .69, 3.500)], [.026, .017, .017, .023], 'black', 6, up=(1, 0, 0)); tube('throttle', [(-.300, .57, 3.555), (-.300, .665, 3.535), (-.296, .690, 3.59)], [.016, .026, .026], 'black', 6)
    # pilot, Mk 10 seat
    y, z = OY, OZ; o = (0, OY + .02, OZ + .34); crew.seat(o); n0 = len(PATCHES); slab('chute', (0, .690, 4.560), (.285, .23, .17), 'seat', rot=14, bevel=.035); slab('chute2', (0, .800, 4.42), (.20, .035, .20), 'cushion', rot=14, bevel=.012)
    for s in (1, -1): slab('side', (s * .196, .13, 4.10), (.024, .20, .44), 'seat', rot=8, bevel=.006); slab('lap', (s * .10, .185, 4.10), (.05, .012, .26), 'harness', rot=6, bevel=.004); tube('drogue', [(s * .150, .52, 4.545), (s * .152, .86, 4.605)], .021, 'metal', 7, up=(0, 0, 1))
    crew.move(n0, o)
    crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.258, .37 + y, 4.47 + z), (.250, .285 + y, 4.36 + z), (.150, .275 + y, 4.215 + z), (.060, .295 + y, 4.145 + z)], [(-.19, .49 + y, 4.51 + z), (-.262, .37 + y, 4.48 + z), (-.292, .285 + y, 4.38 + z), (-.302, .275 + y, 4.26 + z), (-.300, .290 + y, 4.215 + z)]], [(.030, .305 + y, 4.125 + z), (-.298, .305 + y, 4.190 + z)])
    # behind the seat: jack of the hood, oxygen, pipes
    slab('deck', (0, .845, 4.52), (.58, .04, .22), 'cockpit', bevel=.01); slab('unit', (-.135, .92, 4.52), (.15, .13, .16), 'dark', bevel=.02); slab('unit2', (.140, .905, 4.53), (.14, .10, .15), 'black', bevel=.015); tube('jack', [(0, .86, 4.56), (0, 1.17, 4.50)], [.020, .014], 'metal', 7, up=(0, 0, 1))
    tube('hoses', [(-.17, .98, 4.42), (-.15, 1.06, 4.50), (.02, 1.09, 4.54), (.16, 1.03, 4.52), (.19, .93, 4.44)], .012, 'dark', 6, up=(0, 0, 1)); slab('tag', (-.205, .885, 4.40), (.012, .11, .05), 'red', rot=20, bevel=.003); slab('tag2', (.205, .885, 4.40), (.012, .11, .05), 'red', rot=20, bevel=.003)


# ---------------------------------------------------------------- nose
def nose():
    tube('pitot', [(0, .0005, .022), (0, 0, .004), (0, 0, -.012), (0, -.001, -.030), (0, -.002, -.090), (0, -.002, -.102)], [.0225, .0155, .0120, .0095, .0085, .0055], 'steel', 10)
    for s in (1, -1):
        p, n = side(2.518, .459, s); tube('vane', [p - n * .010, p + n * .008, p + n * .010], [.030, .030, .024], 'dark', 10, up=(0, 0, 1)); b = np.cross(n, [0, 0, 1.]); q = np.array([[p + n * .004 + b * h + [0, 0, d], p + n * .055 + b * h * .5 + [0, 0, d + .010 * (d > 0)]] for d, h in ((-.055, .0), (-.030, .004), (.012, .005), (.032, .0), (.012, -.005), (-.030, -.004), (-.055, .0))]); outward(one('vane2', q, 'black'))          # angle of attack
        p, n = side(2.493, .168, s); tube('probe', [p - n * .01, p + n * .010, p + n * .012, p + n * .050 + [0, 0, -.018], p + n * .075 + [0, 0, -.052], p + n * .078 + [0, 0, -.090]], [.028, .026, .014, .011, .008, .006], 'steel', 8, up=(0, 0, 1))          # air data
    y = lambda z: float(_t['bot'](z)); blade('ant', (0, y(3.56) + .010, 3.500), .135, .125, .085, .055, .020, 'probe', d=(0, -1, 0)); blade('ant2', (0, y(2.17) + .010, 2.130), .140, .070, .040, .035, .014, 'steel', d=(0, -1, 0))
    for x, z in ((.10, 2.80), (-.10, 2.80)): ball('drain', (x, low_y(z, x) - .002, z), (.012, .012, .018), 'dark', 6, 5)


def gun():
    """the two 30 mm guns: open troughs in the lower corners of the fuselage under the air intakes, the muzzles in them"""
    z = np.array([4.20, 4.23, 4.30, 4.42, 4.60, 4.80, 4.98, 5.09]); w = np.array([.006, .020, .034, .042, .044, .044, .044, .044]); a = np.linspace(-1, 1, 7); R = []
    for q, k in zip(z, w): P, s, f = S.outline(q); t = near_x(P, s, .300); p, n = out(q, t); d = np.array([-n[1], n[0], 0]); R.append([p + d * k * v + n * .0015 for v in a])
    R = np.array(R); both('trough', R, sw('black', R), 'sw', split=False, flip=True); p, n = out(4.62, near_x(*S.outline(4.62)[:2], .300)); tube('muzzle', [p + n * .004 + [0, 0, -.13], p + n * .004 + [0, 0, -.125], p + n * .004 + [0, 0, .20], p - n * .006 + [0, 0, .46]], [.018, .026, .026, .026], 'metal', 10, mirror=True)


def near_x(P, s, x):
    """arc length of the point of the lower side at x"""
    i = np.flatnonzero((s > s[-1] * .5) & (P[:, 1] < .1)); return float(s[i[np.argmin(np.abs(P[i, 0] - x))]])


# ---------------------------------------------------------------- scoops, antennas, lamps, tail hook
def scoops():
    # on the back in front of the fin: flat, open at the rear
    z = np.array([8.43, 8.46, 8.52, 8.60, 8.70, 8.80]); w = np.array([.060, .072, .086, .098, .106, .108]); h = np.array([.003, .013, .028, .040, .048, .050]); v = np.array([1, .995, .97, .88, .5, .2, 0]); q = np.concatenate([v, -v[-2::-1]]); e = np.array([0, .55, .90, .99, 1, 1, 1]); e = np.concatenate([e, e[-2::-1]]); ring = lambda a, W, H, d=0.: np.stack([W * q, np.array([top_y(a, abs(k) * W) for k in q]) - .006 + (H + .006) * e - d, np.full(13, a)], 1)
    P = np.array([ring(*k) for k in zip(z, w, h)]); outward(one('scoop', P, 'finskin')); I = np.array([P[-1], P[-1] * [.93, 1, 1] - [0, .007, .002], P[-1] * [.93, 1, 1] - [0, .008, .10]]); one('scoopi', I, 'black', True); one('scoope', np.stack([I[-1], np.repeat(I[-1].mean(0)[None], 13, 0)]), 'black', True)
    # half-round ones on the roots of the wings, open at the rear
    z = np.array([8.195, 8.205, 8.225, 8.27, 8.36, 8.50, 8.705]); k = np.array([.10, .45, .72, .90, .98, 1, 1]); r = np.interp(z, [8.2, 8.7], [.050, .066]) * k; h = np.interp(z, [8.2, 8.36, 8.7], [.060, .085, .100]) * k; a = np.radians(np.linspace(0, 180, 11)); X = .884; ring = lambda q, u, v: np.stack([X + u * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8, top_y(q, X) + (v + .012) * np.sin(a) ** .8 - .012, np.full(11, q)], 1); P = np.array([ring(*c) for c in zip(z, r, h)]); P[..., 1] = np.maximum(P[..., 1], [[top_y(q[2], q[0]) - .010 for q in row] for row in P])
    add(Patch('rscoop_R', P, sw('finskin', P), 'sw', flip=True), Patch('rscoop', P, sw('skin', P), 'sw', flip=True).mirror('sw', 'Body', 'rscoop_L'));          # (the camouflage differs between the two sides)
    c = np.array([X, top_y(8.705, X), 8.705]); I = np.array([P[-1], c + (P[-1] - c) * .86 - [0, 0, .003], c + (P[-1] - c) * .84 - [0, 0, .16]]); both('rscoopi', I, sw('black', I), 'sw', split=False, flip=True); E = np.stack([I[-1], np.repeat((c - [0, 0, .16])[None], 11, 0)]); both('rscoope', E, sw('black', E), 'sw', split=False, flip=True)


def antennas():
    y = lambda z: float(max(_t['top'](z), _t['tt'](z)) if z > 7.4 else _t['top'](z))
    # amber lamp, blade, small housing on the back
    z = np.array([5.160, 5.175, 5.215, 5.265, 5.310, 5.325]); k = np.array([.12, .45, .92, 1, .80, .25]); a = np.linspace(-1, 1, 9); P = np.array([np.stack([.050 * q ** .5 * a, y(c) - .006 + .056 * q * (1 - np.abs(a) ** 2.6), np.full(9, c)], 1) for c, q in zip(z, k)]); outward(one('beacon', P, 'amber')); slab('beaconb', (0, y(5.24) - .002, 5.240), (.115, .012, .215), 'frame', bevel=.004)
    blade('ant3', (0, y(6.70) - .010, 6.655), .215, .125, .070, .075, .022, 'probe'); slab('ant3b', (0, y(6.70) - .003, 6.69), (.070, .014, .22), 'skin', bevel=.005, taper=((.5, 1), 1)); slab('ant5', (0, y(7.76) + .014, 7.790), (.075, .058, .130), 'white', bevel=.018, taper=((.6, .35), (.9, 1))); slab('ant5b', (0, y(7.76) - .003, 7.785), (.100, .012, .20), 'frame', bevel=.004)
    # small probe beside the foot of the fin
    p = np.array([.284, top_y(10.81, .284), 10.81])
    for s in (1, -1): q = p * [s, 1, 1]; tube('tee', [q - [0, .01, 0], q + [s * .012, .075, 0]], .0065, 'dark', 5); tube('tee2', [q + [s * .012, .072, -.030], q + [s * .012, .072, .024]], .0075, 'dark', 5)
    ball('beacond', (0, float(_t['bot'](7.35)) + .004, 7.35), (.042, .042, .062), 'amber', 10, 7)
    for s, c in ((1, 'light_r'), (-1, 'light_l')):          # position lights near the wing tips, above and below
        for up in (0, 1): x = 4.35; q = float(S.wing_y(x, 10.62)[1 - up]); zz = np.array([10.44, 10.47, 10.54, 10.64, 10.74, 10.82, 10.86]); r = np.array([.1, .55, .95, 1, .8, .45, .08]); v = np.linspace(-1, 1, 7); P = np.array([np.stack([s * (x + .024 * e * v), np.array([float(S.wing_y(x, max(b, S.wing_le(x) + .02))[1 - up])] * 7) + (1 if up else -1) * (.026 * e * (1 - v * v) - .004), np.full(7, b)], 1) for b, e in zip(zz, r)]); outward(one('navl', P, c))


def blister():
    """small bump under the fuselage between the wheel bays"""
    z = np.array([5.68, 5.70, 5.76, 5.86, 5.98, 6.10, 6.20, 6.27]); d = np.array([.002, .018, .044, .064, .068, .054, .026, .002]); w = np.array([.02, .055, .085, .100, .104, .094, .066, .02]); a = np.linspace(-1, 1, 11); P = np.array([np.stack([q * a, np.array([low_y(c, abs(q * k)) for k in a]) + .006 - (h + .006) * np.sqrt(np.maximum(1 - np.abs(a) ** 2.2, 0)), np.full(11, c)], 1) for c, h, q in zip(z, d, w)]); outward(one('blister', P, 'belly'))


def lens():
    """fairing under the rear body: a long lens; tail hook"""
    z = np.array([10.60, 10.64, 10.75, 10.92, 11.12, 11.35, 11.60, 11.85, 12.05, 12.18]); d = np.array([.002, .022, .058, .098, .132, .145, .128, .090, .045, .003]); w = .092 * np.array([.12, .45, .72, .90, 1, 1, .95, .80, .55, .12]); a = np.linspace(-1, 1, 11); P = np.array([np.stack([q * v, np.array([low_y(c, abs(q * k)) for k in v]) + .006 - (h + .006) * np.sqrt(np.maximum(1 - np.abs(v) ** 2.4, 0)), np.full(11, c)], 1) for c, h, q, v in zip(z, d, w, [a] * 10)]); outward(one('lens', P, 'belly'))
    b = lambda q: low_y(q, .16); q = [11.40, 11.55, 11.9, 12.3, 12.7, 13.00, 13.20]; k = [.030, -.035, -.052, -.056, -.052, -.048, -.052]; tube('hook', [(.0, b(v) + e if v > 11.8 else low_y(v, 0) - .11 + e, v) for v, e in zip(q, k)], [.024, .023, .021, .020, .020, .020, .022], 'black', 8)
    for v in (11.89, 12.36): slab('clamp', (0, low_y(v, 0) - .020, v), (.075, .075, .05), 'black', bevel=.010)
    slab('hookh', (0, b(13.26) - .052, 13.265), (.085, .055, .17), 'black', rot=-6, bevel=.018); slab('hookf', (0, low_y(13.02, 0) - .010, 13.02), (.12, .05, .15), 'dark', bevel=.012)


def dispenser():
    """flare dispensers in the edges of the fairings beside the engine bay: a light cap, behind it a dark ribbed block"""
    for s in (1, -1):
        e = lambda z: (S.edge(z)[0], sum(S.edge(z)[1:]) / 2)
        for z0, z1, c, o in ((12.30, 12.455, 'dark', .006), (12.46, 12.675, 'white', .010), (12.685, 12.835, 'black', .012)):
            (xa, ya), (xb, yb) = e(z0), e(z1); zs = np.array([z0, z0 + .008, z1 - .008, z1]); k = np.array([.5, 1, 1, .5]); c4 = np.array([[-1, .9], [.55, 1], [1, .5], [1, -.5], [.55, -1], [-1, -.9], [-1, .9]]); P = np.array([np.stack([s * (lerp(xa, xb, (q - z0) / (z1 - z0)) - .030 + c4[:, 0] * (.030 + o * m)), lerp(ya, yb, (q - z0) / (z1 - z0)) + c4[:, 1] * (.026 + o * .5) * (.6 + .4 * m), np.full(7, q)], 1) for q, m in zip(zs, k)]); m = lambda q: np.repeat(q[:6].mean(0)[None], 7, 0); outward(one('disp', np.concatenate([[m(P[0])], P, [m(P[-1])]]), c))
        for q in (12.72, 12.76, 12.80): x, y = e(q); slab('rib', (s * (x - .010), y, q), (.050, .056, .007), 'dark', bevel=.002)


# ---------------------------------------------------------------- top of the fin
def fin_top():
    t = lambda y, z: float(A.fin_skin(y, z)[0])
    # antenna housing on the leading edge: as thick as the fin, its front upright and flat, with a radome strip
    v = np.array([0, .12, .5, .88, 1.]); y0, y1 = 2.850, 3.105; z0 = lambda k: 11.930 + .012 * k; w = .036; R = []
    for d, e in ((0, .62), (.010, .92), (.022, 1), (.050, 1), (.16, .98), (.28, .84), (.40, .52), (.48, .15)): R.append([(w * e, y0 + (y1 - y0) * k + (.012 if k == 0 else -.012 if k == 1 else 0) * (d < .01), z0(k) + d) for k in v])
    P = np.array(R); P[..., 0][:, [0, -1]] *= .72; c = np.concatenate([P, P[:, ::-1] * [-1, 1, 1], P[:, :1]], 1); outward(one('fant', c, 'finskin')); one('fantf', np.stack([c[0], np.repeat(c[0][:10].mean(0)[None], 11, 0)]), 'tan'); q = np.stack([c[0], c[1] - [0, 0, .001], c[2]]) * [1.012, 1, 1]; outward(one('fants', q, 'tan'))
    # level plate: a slender triangle on each side
    z = np.array([12.37, 12.45, 12.65, 12.85, 13.05, 13.20, 13.262]); x1 = np.array([.052, .064, .092, .118, .143, .160, .160]); g = np.array([0, .4, .75, .93, 1.]); Y = lambda q: 2.918 + (q - 12.37) * .046; U = []
    for up in (1, -1): U.append(np.array([np.stack([.012 + (b - .012) * g, Y(q) + up * np.array([.013, .012, .010, .006, .001]) * (.25 if q in (z[0], z[-1]) else 1), np.full(5, q)], 1) for q, b in zip(z, x1)]))
    P = np.concatenate([U[0], U[1][:, ::-1]], 1); both('fplate', P, sw('finskin', P), 'sw', split=False); e = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 10, 0)]); both('fplate_e', e, sw('finskin', e), 'sw', split=False, flip=False)
    # round housing at the trailing edge, its dark radome
    c = [(0, 2.972, z) for z in (12.985, 13.000, 13.035, 13.09, 13.17, 13.30, 13.431)]; tube('faft', c, [.018, .040, .066, .086, .098, .101, .101], 'finskin', 18, cap=False); tube('faftr', [(0, 2.972, z) for z in (13.430, 13.433, 13.55, 13.640, 13.668, 13.681, 13.684)], [.101, .1035, .1045, .1035, .095, .078, .040], 'radome', 18)
    # strobe lamps, slim rods with yellow tips
    for s in (1, -1):
        for a, b, y, tip, hx in ((12.80, 12.545, 3.350, 12.500, .032), (12.12, 11.80, 2.756, 11.750, .036), (13.40, 13.675, 3.322, 13.728, .020)):
            x = lambda z: s * (max(t(y, z), 0) + .010); m = lerp(a, b, .5); xf = x(a); tube('rod', [(xf * .6, y, a), (xf, y, lerp(a, b, .12)), (s * hx, y, m), (s * hx, y, b)], [.010, .020, .022, .021], 'finskin', 8); tube('rodt', [(s * hx, y, b), (s * hx, y, lerp(b, tip, .6)), (s * hx, y, tip)], [.022, .022, .010], 'yellow', 8)
        z, y = 13.350, 3.145; x = t(y, z); ball('strobe', (s * (x + .001), y, z), (.012, .024, .042), 'light_w', 10, 7)


# ---------------------------------------------------------------- pylons and launchers
XP1, XP2 = 2.33, 3.32          # stations under the wing
ZP1, ZP2 = 8.38, 9.38          # middle of the missiles there
XF1, XF2, ZF1, ZF2 = .740, .950, 5.75, 9.91          # stations at the corners of the fuselage


def pylon(name, x, layers, chart):
    """layers: (height or function of z, front end, rear end, thickness) from the wing downwards"""
    g = np.array([0, .010, .035, .09, .20, .45, .72, .90, 1.]); w = np.array([.06, .40, .70, .94, 1, 1, .86, .45, .06]); R = []
    for y, z0, z1, t in layers: z = z0 + g * (z1 - z0); y = np.array([y(q) for q in z]) if callable(y) else np.full(9, y); k = w * t / 2; R.append(np.concatenate([np.stack([x + k, y, z], 1), np.stack([x - k, y, z], 1)[::-1], [[x + k[0], y[0], z[0]]]]))
    P = np.array(R); h = .30; both(name, P, np.stack([P[..., 2], P[..., 1] + np.where(np.arange(19) < 9, 0, h)], -1), chart, split=False, flip=True); W = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 19, 0)]); both(name + '_b', W, sw('pylon', W), 'sw', split=False, flip=True)


def launcher(name, x, y, z0, z1, a, b, col='pylon', nose=.30, tail=.16, end='black'):
    """launch rail: a bar with chamfered edges, a slanted front and a black rear end"""
    zs = np.array([z0, z0 + .02, z0 + nose * .5, z0 + nose, z1 - tail, z1 - tail * .4, z1]); k = np.array([.16, .34, .76, 1, 1, .84, .46]); c = np.array([[-1, -.7], [-.7, -1], [.7, -1], [1, -.7], [1, .7], [.7, 1], [-.7, 1], [-1, .7], [-1, -.7]]); P = np.array([np.stack([x + c[:, 0] * a * (.4 + .6 * q), y + b * (1 - q) * .9 + c[:, 1] * b * q, np.full(9, z)], 1) for z, q in zip(zs, k)])
    for Q, col in ((P[:5], col), (P[4:], end)): both(name, Q, sw(col, Q), 'sw', split=False, flip=True)
    for Q, fl in ((P[0], False), (P[-1], True)): W = np.stack([Q, np.repeat(Q[:8].mean(0)[None], 9, 0)]); both(name + '_e', W, sw(end if fl else col, W), 'sw', split=False, flip=fl)


def weapons():
    for x, zc, nm in ((XP1, ZP1, 'pyl1'), (XP2, ZP2, 'pyl2')):
        u = lambda z, x=x: float(S.wing_y(x, z)[1]) + .02; l = float(S.wing_le(x)); y = float(S.wing_y(x, zc + .4)[1]); a, b = zc - .78, zc + 1.42
        pylon(nm, x, ((u, max(l + .12, a), b, .088), (y - .055, max(l + .02, a - .05), b, .094), (y - .125, max(l - .12, a - .12), b - .06, .094), (y - .175, max(l - .16, a - .10), b - .16, .076)), 'pylon'); launcher('rail', x, y - .225, zc - 1.02, zc + 1.52, .040, .055)
    # launchers of the four stations at the corners of the fuselage
    for x, zc in ((XF1, ZF1), (XF2, ZF2)):
        yb = low_y(zc, x); launcher('shoe', x, FY[zc] + .131 + .062, zc - 1.30, zc + 1.38, .046, .060, 'pylon')
        for q in (-.62, .78): h = low_y(zc + q, x) + .03; c = FY[zc] + .131 + .10; slab('foot', (x, (h + c) / 2, zc + q), (.060, max(h - c, .02), .34), 'pylon', bevel=.012, mirror=True)


FY = {ZF1: -.475, ZF2: -.440}          # height of the missiles there


# ---------------------------------------------------------------- underside of the wing: fairings of the actuators, tracks of the slats
def wing_bits():
    for x, a, b, r in ((1.090, 10.52, 11.36, .046), (2.240, 10.62, 11.40, .040), (2.530, 10.62, 11.38, .040), (3.720, 10.68, 11.34, .034)):
        z = np.linspace(a, b, 10); f = (z - a) / (b - a); t = np.sin(np.pi * np.clip(f, .004, .996) ** .72) ** .66; h = np.linspace(-90, 90, 9); y = np.array([low_y(v, x) if x < S.XR else float(S.wing_y(x, min(v, 11.6))[1]) for v in z]); P = np.array([np.stack([x + r * q * np.sin(np.radians(h)), w_ + .012 - (r * 1.35 * q + .012) * np.cos(np.radians(h)) ** .8, np.full(9, v)], 1) for v, q, w_ in zip(z, t, y)]); both('actu', P, sw('belly', P), 'sw', split=False, flip=True)
    for x in (1.42, 1.95, 2.50, 2.92, 3.40, 3.86): z = float(S.wing_le(x)) + .20; slab('track', (x, float(S.wing_y(x, z)[1]) - .004, z), (.030, .022, .20), 'dark', rot=2, bevel=.005, mirror=True)
    p = np.array([-(.975), .33, 5.53]); q, n = out(5.53, S.outline(5.53)[2]['W'], -1); P, s, f = S.outline(5.53); j = np.flatnonzero((s > f['V']) & (s < f['E'])); k = j[np.argmin(np.abs(P[j, 1] - .33))]; q = np.array([-P[k, 0], P[k, 1], 5.53]); tube('temp', [q + [.01, 0, 0], q + [-.030, 0, 0], q + [-.052, -.002, -.010], q + [-.056, -.002, -.045]], [.017, .013, .011, .010], 'white', 7, up=(0, 0, 1))          # temperature probe on the left intake


def build():
    n = len(PATCHES); canopy(); cockpit(); nose(); gun(); scoops(); antennas(); blister(); lens(); dispenser(); fin_top(); weapons(); wing_bits(); return PATCHES[n:]
