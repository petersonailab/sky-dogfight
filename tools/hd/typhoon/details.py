"""Eurofighter Typhoon (single-seater of the German Air Force, without the infrared sensor in front of the windscreen): canopy, cockpit with pilot, probes, strakes, gun port, launchers, pylons, fairings of the flaperons' actuators, fittings in the missiles' hollows, lights and other small parts."""
import numpy as np
import shape as S
import airframe as A
from shape import K, smooth, lerp, _t, ZD
from kit import bits, crew, geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, cross_x, outward, box
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'skin', 'frame', 'belly', 'lens', 'red', 'pod', 'tip', 'rubber', 'steel', 'bronze', 'ochre', 'strap', 'burnt', 'screen', 'hud']


def top_y(z, x):
    """height of the upper side at a distance x from the centre"""
    P, s, f = S.outline(z); return float(at(P, s, cross_x(P, s, abs(x), 0, f['E'] if 'E' in f else f['W']))[1])


def low_y(z, x):
    """height of the lower side"""
    P, s, f = S.outline(z); i = np.flatnonzero(s >= f['E2' if 'E2' in f else 'W']); d = P[i, 0] - abs(x); k = i[np.flatnonzero(d[:-1] * d[1:] <= 0)]; return float(P[k, 1].min()) if len(k) else float(P[-1, 1])


def side(z, y, s=1, lo='S', hi='B'):
    """point of the body's side at the height y (between two of the outline's features) and the outward direction"""
    P, a, f = S.outline(z); i = np.flatnonzero((a >= f[lo]) & (a <= f[hi]) & (P[:, 0] > .03)); j = i[np.argmin(np.abs(P[i, 1] - y))]; t = float(a[j]); d = at(P, a, t + .01) - at(P, a, t - .01); n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-12); return np.array([P[j, 0] * s, P[j, 1], z]), np.array([n[0] * s, n[1], 0.])


def facing(p, d):
    """turn an open patch so that it faces the direction d (or d(points): a direction for every cell)"""
    P = p.P; a = P[:-1, :-1]; n = np.cross(P[1:, :-1] - a, P[:-1, 1:] - a); p.flip = bool(np.sum(n * (d(a) if callable(d) else np.asarray(d, float))) < 0); return p


# ---------------------------------------------------------------- canopy: windscreen in one piece, a broad arch, the hood without a rear frame
def glass(z, u):
    """point of the glass at z; u = -1 left edge, 0 top, 1 right edge"""
    P, s, f = S.outline(z); x, y = at(P, s, abs(u) * f['G']); return np.array([x * np.sign(u) if u else 0., y, z])


def normal(z, u):
    e = 4e-3; z = np.clip(z, S.ZG0 + .012, S.ZG1 - .02); a = glass(z, min(u + e, 1)) - glass(z, max(u - e, -1)); b = glass(z + e, u) - glass(z - e, u); n = np.cross(b, a); return n / max(np.linalg.norm(n), 1e-9)


def band(name, path, w, o0, o1, col='frame', foot=True):
    """a frame of the canopy: a flat bar along a line on the glass, path = [(z, u), ...]; it reaches from o0 inside to o1 outside; foot: its ends are cut parallel to the edge of the glass"""
    p = np.array([glass(z, u) for z, u in path]); n = np.array([normal(z, u) for z, u in path]); t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]; n = n - np.sum(n * t, 1)[:, None] * t; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(n, t); h = b * np.reshape(w, (-1, 1)) / 2; P = np.array([p - h + n * o1, p + h + n * o1, p + h + n * o0, p - h + n * o0, p - h + n * o1]).transpose(1, 0, 2); w = np.broadcast_to(w, len(p))
    if foot:
        for j in (0, -1): z, u = path[j]; d = glass(z + .01, u) - glass(z - .01, u); P[j] += t[j] * (w[j] / 2 * (d @ t[j]) / (d @ b[j]) * np.array([-1, 1, 1, -1, -1]))[:, None]
    c = P[:-1, :-1]; g = np.cross(P[1:, :-1] - c, P[:-1, 1:] - c)[:, 0]; f = bool(np.sum(g * n[:-1]) < 0); e = lambda q: np.repeat(q[:4].mean(0)[None], 5, 0); q = one(name, np.concatenate([[e(P[0])], P, [e(P[-1])]]), col); q.flip = f; return q


BOW = lambda u: 3.505 + .130 * abs(u) ** 1.8          # middle of the arch: leans back towards its foot


def corner(name, edge, s, dz, du, n=7):
    """rounded corner of a window at the foot of a frame: edge(u) = the frame's edge; the rounding reaches dz along the sill (its sign tells the side) and du up the frame"""
    a = np.linspace(0, np.pi / 2, n); P = []
    for k in (0, .5, 1.):
        q = []
        for t in a: u = 1 - du * (1 - np.cos(t)) * k; z = edge(u) + dz * (1 - np.sin(t)) * k; q.append(glass(z, s * u) + normal(z, s * u) * .0050)
        P.append(q)
    q = one(name, np.array(P), 'frame'); c = q.P; q.flip = bool(np.cross(c[2, 3] - c[1, 3], c[1, 4] - c[1, 3]) @ normal(edge(1), s) < 0); return q


def canopy():
    Z = A.R_COCK[A.R_COCK.index(S.ZG0):] + A.R_BODY[1:A.R_BODY.index(S.ZG1) + 1]; U = np.linspace(-1, 1, 27); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    U = np.concatenate([-np.linspace(1, 0, 15) ** .85, (np.linspace(0, 1, 15) ** .85)[1:]]); w = .078 + .018 * np.abs(U) ** 2.
    band('bow', [(BOW(u), u) for u in U], w, -.030, .0055); band('bowr', [(BOW(u) + .010, u) for u in U], .007, -.02, .0068, 'rubber'); band('bowi', [(BOW(u) - .022, u) for u in U], w + .062, -.050, -.026, 'black')
    for s in (1, -1): corner('cor1', lambda u: BOW(u) - .039 - .009 * u ** 2, s, -.115, .170); corner('cor2', lambda u: BOW(u) + .039 + .009 * u ** 2, s, .050, .080)
    zs = np.concatenate([[2.4152, 2.4165, 2.419, 2.4225, 2.427, 2.433, 2.441, 2.452, 2.467, 2.487, 2.515, 2.55, 2.60], np.linspace(2.66, 5.62, 22), [5.74, 5.84, 5.93, 6.00, 6.06, 6.105, 6.14, 6.162, 6.174]])          # dark seal along the edge of the glass, round both of its tips
    w = np.minimum(.013, .010 + (zs - 2.41) * .06) + .020 * smooth(5.4, 6.1, zs); r = list(zip(zs, w)); band('seal', [(z, .990) for z in zs[::-1]] + [(zs[0], 0)] + [(z, -.990) for z in zs], np.concatenate([w[::-1], [w[0]], w]), -.012, .0036, 'rubber', foot=False)
    for u, z, d, t in ((0, 3.60, (.130, .055, .028), .088), (.62, 3.655, (.030, .085, .050), .105), (-.62, 3.655, (.030, .085, .050), .105)): p = glass(z, u) - normal(z, u) * t; slab('mirror', tuple(p), d, 'black', bevel=.010)
    for u in np.concatenate([np.linspace(-.97, -.10, 13), np.linspace(.10, .97, 13)]): p = glass(BOW(u) - .072, u) - normal(BOW(u), u) * .027; ball('bolt', p, (.007, .007, .007), 'steel', 5, 3)          # the arch's bolts, seen through the windscreen


# ---------------------------------------------------------------- cockpit
OY, OZ = .570, .025          # pilot: up and aft from the layout in kit/crew.py; the helmet's place was measured in a photograph
CONS = K({2.44: .700, 2.8: .720, 4.62: .720, 4.80: .82, 5.0: .90, 6.16: 1.02})          # upper side of the consoles
FLOOR = K({2.44: .66, 2.75: .52, 3.0: .38, 4.56: .38, 4.64: .52, 4.80: .80, 5.0: .885, 6.16: 1.00})


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    Z = [z for z in A.R_COCK if z > S.ZG0] + [4.58, 4.70] + [z for z in A.R_BODY[1:] if z <= 6.02]; R = []
    for z in sorted(Z):
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xc = max(xs - .046, .012); yc = min(float(CONS(z)), ys - .045); xi = min(.235, xc * .6); yf = min(float(FLOOR(z)), yc - .008)
        R.append([(xs, ys, z), (max(xs - .014, .010), ys + .003, z), (max(xs - .032, .008), ys - .014, z), (xc, yc + .025, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R = np.array(R); M = np.array([-1, 1, 1])
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    for z, l, h in ((3.86, .20, .026), (4.09, .16, .022), (4.30, .20, .030), (4.50, .12, .022)): slab('sw', (.350, float(CONS(z)) + h / 2, z), (.17, h, l), 'black', bevel=.006, mirror=True)          # switches on the consoles
    # glare shield, instrument panel with three displays
    H = K({2.46: .775, 2.6: .840, 2.8: .915, 3.0: .975, 3.2: 1.020, 3.4: 1.045, 3.52: 1.045, 3.56: 1.030}); V = np.linspace(-1, 1, 11); R = []
    for z in (2.422, 2.44, 2.46, 2.49, 2.53, 2.6, 2.7, 2.82, 2.98, 3.15, 3.32, 3.44, 3.52, 3.56): P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); y = max(min(float(H(z)), P[0, 1] - .035), ys - .012); R.append(np.stack([(xs - min(.022, xs * .4)) * V, ys - .012 + (y - ys + .012) * (1 - np.abs(V) ** 2.8), np.full(11, z)], 1))
    R.append(R[-1] + [0, -.05, .006]); q = one('shield', np.array(R), 'black'); q = one('shieldu', np.array(R)[1:] * [.985, 1, 1] - [0, .010, .004], 'black'); q.flip = True; x = np.linspace(-1, 1, 11); y = np.linspace(0, 1, 5)
    e = R[-1]; top = lambda a: min(1.010 - .055 * abs(a / .42) ** 2.8, float(np.interp(a, e[:, 0], e[:, 1])) + .035); P = np.array([[(.420 * u * (1 - .10 * (1 - v) ** 2), lerp(.655, top(.420 * u), v), lerp(3.665, 3.575, v)) for u in x] for v in y]); one('panelr', P - [0, 0, .004], 'black'); add(Patch('panelF', P, np.stack([np.repeat(x[None] * .420, 5, 0), np.repeat(y[:, None] * .365, 11, 1)], -1), 'panelF', flip=True))
    slab('panelb', (0, .82, 3.555), (.78, .30, .04), 'black'); slab('pedestal', (0, .50, 3.86), (.17, .24, .20), 'console', rot=-10, bevel=.01)
    # head-up display: deep housing on the shield, one curved oval glass on two arms
    slab('hud', (0, 1.045, 3.40), (.225, .115, .34), 'black', bevel=.025); slab('hudf', (0, 1.010, 3.585), (.215, .130, .030), 'black', rot=-10, bevel=.012); slab('hudk', (0, 1.018, 3.601), (.150, .055, .010), 'screen', rot=-10, bevel=.003); slab('hudl', (0, 1.106, 3.41), (.17, .012, .20), 'lens', bevel=.004); a = np.linspace(0, 2 * np.pi, 25); c = lambda r, t: np.array([.150 * r * np.sin(t), 1.200 + .098 * r * np.cos(t) - .012 * (r * np.sin(t)) ** 2, 3.425 + .098 * r * np.cos(t) - .030 * (1 - (r * np.sin(t)) ** 2)])
    P = np.array([[c(r, t) for t in a] for r in (0, .5, .8, 1.)]); g = np.array([[(.150 * r * np.sin(t), .13 * r * np.cos(t)) for t in a] for r in (0, .5, .8, 1.)]); add(Patch('hudg', P, g, 'glass', 'Canopy', 'glass')); add(Patch('hudg2', P - [0, .0015, -.0015], g, 'glass', 'Canopy', 'glass', flip=True)); tube('hudr', [c(1.01, t) for t in a], .0035, 'dark', 4, up=(0, 1, -1), cap=False)
    for s in (1, -1): tube('huda', [(s * .108, 1.060, 3.53), (s * .118, 1.120, 3.475), c(1.02, s * 1.75)], [.010, .008, .009], 'black', 6, up=(0, 0, 1))
    # stick in the middle, throttles on the left
    tube('stick', [(0, .56, 3.96), (0, .68, 3.985), (.004, .775, 3.965)], [.014, .015, .024], 'black', 6); slab('grip', (.004, .795, 3.957), (.045, .060, .055), 'black', rot=-16, bevel=.014); slab('throttle', (-.345, .775, 3.90), (.075, .070, .100), 'black', bevel=.018)
    crew.seat((0, OY + .02, OZ + .34)); n0 = len(PATCHES); slab('chute', (0, .655, 4.545), (.300, .25, .18), 'seat', rot=14, bevel=.04); slab('chute2', (0, .675, 4.425), (.20, .18, .05), 'cushion', rot=14, bevel=.02)
    for s in (1, -1): tube('sensor', [(s * .150, .56, 4.44), (s * .165, .745, 4.480), (s * .165, .775, 4.455)], [.014, .014, .017], 'dark', 6); slab('side', (s * .195, .12, 4.12), (.022, .24, .42), 'seat', rot=8, bevel=.006); slab('strap2', (s * .085, .50, 4.300), (.045, .30, .014), 'strap', rot=14, bevel=.004)
    slab('red', (.150, .52, 4.40), (.030, .16, .05), 'red', rot=14, bevel=.01); crew.move(n0, (0, OY + .02, OZ + .34)); y, z = OY, OZ
    n0 = len(PATCHES); crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.255, .36 + y, 4.44 + z), (.235, .265 + y, 4.28 + z), (.115, .245 + y, 4.08 + z), (.045, .240 + y, 3.985 + z)], [(-.19, .49 + y, 4.51 + z), (-.285, .36 + y, 4.46 + z), (-.335, .265 + y, 4.32 + z), (-.345, .240 + y, 4.10 + z), (-.345, .235 + y, 3.98 + z)]], [(.030, .235 + y, 3.95 + z), (-.345, .235 + y, 3.92 + z)])
    # helmet of the helmet-mounted sight: large, dark visor, small knobs on the shell, a box on each side
    PATCHES[n0:] = [p for p in PATCHES[n0:] if not p.name.startswith(('helmet', 'visor', 'ear'))]; c = np.array([0, .705 + y, 4.485 + z]); ball('helmet', c, (.137, .150, .168), 'helmet', 18, 12); ball('visor', c + [0, -.004, -.012], (.141, .142, .176), 'visor', 16, 9, lat=(-22, 46), lon=(-82, 82)); ball('visorrim', c + [0, .004, -.006], (.144, .148, .176), 'dark', 14, 4, lat=(44, 56), lon=(-72, 72))
    for la, n, o in ((38, 9, 0), (56, 7, .5), (74, 4, 0)):
        for i in range(n):
            lo = np.radians(100 + 160 * (i + .5) / n); l = np.radians(la); ball('knob', c + np.array([.137 * np.cos(l) * np.sin(lo), .150 * np.sin(l), -.168 * np.cos(l) * np.cos(lo)]) * 1.004, (.011, .011, .011), 'helmet', 6, 4)
    for s in (1, -1): ball('ear', c + [s * .128, -.040, .010], (.024, .056, .058), 'helmet', 10, 6); tube('camera', [c + [s * .128, .030, -.020], c + [s * .158, .030, -.020], c + [s * .160, .030, -.020]], [.026, .026, .014], 'black', 9, up=(0, 1, 0))
    # shelf behind the seat with two boxes, dark liner under the rear part of the glass
    slab('deck', (0, .905, 5.10), (.78, .05, .64), 'cockpit', bevel=.02); slab('unit1', (-.16, .965, 5.05), (.20, .09, .28), 'black', bevel=.02); slab('unit2', (.16, .960, 5.08), (.18, .08, .32), 'dark', bevel=.015); tube('strut', [(-.19, .92, 4.93), (-.165, 1.245, 5.10), (.165, 1.245, 5.10), (.19, .92, 4.93)], .012, 'dark', 6, up=(0, 0, 1)); R = []; V = np.linspace(-1, 1, 13)
    for z in np.linspace(5.30, 6.06, 14): P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); k = float(smooth(5.24, 5.50, z)); w = max(xs - .030, .012); h = min((P[0, 1] - ys) * .55, (P[0, 1] - ys) - .045) * k; R.append(np.stack([w * np.sin(V * np.pi / 2), ys - .02 + max(h, .004) * np.cos(V * np.pi / 2) ** .8, np.full(13, z)], 1))
    outward(one('liner', np.array(R), 'cockpit'))


# ---------------------------------------------------------------- nose: air-data probes, aerials, small vanes; strakes; the round ends of the slot above the intake; port of the gun
def nose():
    for s in (1, -1):
        p, n = side(2.565, .200, s); a = p + n * .058; tube('probe', [p - n * .01, p + n * .030, a + [0, 0, -.010], a + [0, 0, -.045], a + [0, 0, -.140]], [.020, .015, .013, .010, .006], 'dark', 8, up=(0, 0, 1)); tube('probeb', [p - n * .004, p + n * .006], [.034, .028], 'skin', 12, up=(0, 0, 1))          # L-shaped probe
        for z, y, h, l, col in ((2.29, -.140, .055, .130, 'white'), (2.35, -.222, .030, .080, 'white'), (3.07, -.180, .055, .085, 'dark')): p, n = side(z, y, s); blade('vane', p - n * .006, h, l, l * .35, l * .45, .012, col, d=n)
        p, n = side(2.50, -.205, s); blade('vane2', p - n * .006, .050, .070, .045, .010, .016, 'black', d=n); p, n = side(2.93, -.215, s); ball('drop', p, (.020, .014, .040), 'white', 8, 5)
        # cover of the canard's shaft above its root
        p, n = side(2.93, .200, s); ball('shaft', p - n * .012, (.040, .038, .125), 'frame', 12, 7)
        # strake below the canopy: a thin plate
        Z = np.array([4.415, 4.425, 4.445, 4.48, 4.53, 4.60, 4.75, 4.95, 5.15, 5.32, 5.42, 5.465, 5.49, 5.505]); W = np.array([.004, .028, .052, .082, .112, .136, .150, .152, .152, .152, .152, .150, .128, .070]); T = np.array([.003, .006, .008, .010, .011, .012, .012, .012, .012, .012, .011, .010, .007, .003]); R = []
        for z, w, t in zip(Z, W, T): y = lerp(.352, .368, (z - 4.415) / 1.09); p, n = side(z, y, s); d = np.array([s, -.10, 0]); q = p - d * .012; R.append([q + [0, t, 0], q + d * (w * .6) + [0, t * .8, 0], q + d * w + [0, t * .35, 0], q + d * (w + .004), q + d * w - [0, t * .35, 0], q + d * (w * .6) - [0, t * .8, 0], q - [0, t, 0]])
        outward(one('strake', np.array(R), 'frame'))
        # the slot between forebody and intake ends in an oval opening for cooling air, flush with the wall
        a = np.linspace(0, 2 * np.pi, 21); w = lambda r, h: np.array([(lambda p, n: p + n * h)(*side(5.292 + r * .112 * np.cos(t), -.080 + r * .060 * np.sin(t), s, 'W', 'J')) for t in a]); facing(one('duct1', np.array([w(r, .0025) for r in (.001, .5, .8, 1.)]), 'black'), [s, 0, 0]); q = w(1.02, .003)[np.r_[14:20, 0:8]]; tube('duct2', q, [.002, .006, .009, .011, .012, .013, .013, .013, .012, .011, .009, .007, .005, .002], 'frame', 6, up=(0, 0, 1))
    y = lambda z: float(_t['top'](z)); blade('ant', (0, y(1.96) - .006, 1.94), .052, .100, .055, .030, .014, 'dark')
    # gun: a round port in the front of the wing root's cover, on the right only
    c = np.array([.998, -.352, 5.845]); tube('gunr', [c + [0, 0, -.016], c + [0, 0, -.010], c + [0, 0, .060]], [.044, .054, .056], 'steel', 16, cap=False); tube('gun', [c + [0, 0, -.015], c + [0, 0, -.004]], [.043, .040], 'black', 16)
    # below the intake: blade aerials, hinge of the movable lower lip
    blade('ant2', (.28, low_y(5.62, .28) + .006, 5.60), .165, .150, .085, .070, .016, 'dark', d=(.12, -1, 0)); blade('ant3', (-.46, low_y(6.35, .46) + .006, 6.35), .085, .130, .08, .045, .014, 'probe', d=(-.10, -1, 0))
    slab('hinge', (.815, -.858, 4.985), (.055, .040, .245), 'skin', rot=0, bevel=.012, taper=((.5, .8), (.7, .8)), mirror=True)


# ---------------------------------------------------------------- hollows of the half-buried missiles: launcher with its two feet, half rings that steady the missile, plugs
def hollows():
    e = np.array([S.OUT[1], -S.OUT[0]])          # across the opening
    for m, rings, feet, bar in ((S.MSL[0], (6.70, 7.30, 8.42), (6.92, 7.12), (6.62, 8.55)), (S.MSL[1], (11.52, 12.02, 13.02), (11.70, 11.90), (11.42, 13.12))):
        P = lambda z, a, r: np.array([*(np.array(S.axis(m, z)) + r * (np.cos(a) * -S.OUT + np.sin(a) * e)), z])
        for z in rings:
            r = S.depth(z, m); a = np.radians(np.linspace(-82, 82, 15)); q = np.array([[P(z + d, t, r - h) for t in a] for d, h in ((-.016, -.004), (-.014, .010), (.014, .010), (.016, -.004))]); c = np.array([*S.axis(m, z), z]); facing(one('ring', q, 'white'), lambda a: c - a); facing(one('ring_L', q * [-1, 1, 1], 'white'), lambda a: c * [-1, 1, 1] - a)
        z = np.linspace(*bar, 9); a = np.radians([-24, -20, 20, 24]); q = np.array([[P(v, t, S.depth(v, m) - h) for t, h in zip(a, (-.003, .016, .016, -.003))] for v in z]); facing(one('launch', q, 'dark'), [S.OUT[0], S.OUT[1], 0]); facing(one('launch_L', q * [-1, 1, 1], 'dark'), [-S.OUT[0], S.OUT[1], 0])
        for z in feet: c = P(z, 0, S.depth(z, m) - .022); slab('foot', tuple(c), (.060, .022, .075), 'black', bevel=.006, mirror=True)
        c = P(sum(feet) / 2, np.radians(34), S.depth(feet[0], m) - .008); slab('plug', tuple(c), (.040, .024, .165), 'ochre', bevel=.006, mirror=True)


# ---------------------------------------------------------------- under the wings: launchers at the outer stations, pylons, fairings of the flaperons' actuators
XL, XP = 4.620, 2.790          # stations with missiles


def bar(name, x, layers, chart, front=None):
    """a flat body below the wing: layers (height, front end, rear end, thickness) from the wing downwards"""
    g = np.array([0, .006, .022, .055, .13, .35, .65, .86, .965, 1.]) if front is None else np.asarray(front, float); n = len(g); w = np.array([.10, .46, .74, .93, 1, 1, 1, .96, .80, .52]); R = []
    for y, z0, z1, t in layers: z = z0 + g * (z1 - z0); k = w * t / 2; R.append(np.concatenate([np.stack([x + k, np.full(n, y), z], 1), np.stack([x - k, np.full(n, y), z], 1)[::-1], [[x + k[0], y, z[0]]]]))
    P = np.array(R); h = layers[0][0] - layers[-1][0] + .08; both(name, P, np.stack([P[..., 2], P[..., 1] + np.where(np.arange(2 * n + 1) < n, 0, h)], -1), chart, split=False, flip=True); W = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 2 * n + 1, 0)]); both(name + '_b', W, W[..., [2, 0]] * .3, 'skin', split=False, flip=True)


def weapons():
    y = lambda x, z: float(S.wing_y(x, z)[1])
    bar('launch', XL, ((y(XL, 11.4) + .045, 10.92, 12.52, .074), (-.450, 10.84, 12.62, .090), (-.466, 10.46, 12.68, .098), (-.482, 10.16, 12.71, .102), (-.505, 9.96, 12.73, .106), (-.540, 9.82, 12.74, .108), (-.585, 9.755, 12.74, .108), (-.630, 9.765, 12.74, .106), (-.668, 9.86, 12.72, .088), (-.684, 9.98, 12.68, .056)), 'pylon'); slab('chaff', (XL, -.575, 12.735), (.088, .110, .020), 'dark', bevel=.004, mirror=True); slab('shoe', (XL, -.690, 11.10), (.034, .024, 1.55), 'rail', bevel=.006, mirror=True)
    bar('pylon', XP, ((y(XP, 9.8) + .050, 8.72, 10.92, .095), (-.500, 8.62, 10.92, .104), (-.590, 8.55, 10.86, .110), (-.660, 8.52, 10.74, .104), (-.690, 8.60, 10.62, .080)), 'pylon'); slab('rail', (XP, -.722, 9.55), (.062, .062, 2.55), 'rail', bevel=.014, taper=((.9, .8), (.9, .5)), mirror=True)
    for x, a, b, w, d in ((2.100, 9.62, 12.74, .092, .245), (3.810, 10.90, 12.78, .080, .165)):
        f = np.array([0, .004, .018, .045, .09, .16, .26, .40, .56, .70, .82, .91, .97, 1.]); t = np.sin(np.pi * np.clip(f, .002, .998) ** .82) ** .60; q = np.radians(np.linspace(-90, 90, 13)); R = []; U = []
        for v, k in zip(a + f * (b - a), t): h = S.wing_y(x + w * np.sin(q) * k, min(v, 12.30))[1] + .012 - max(v - 12.30, 0) * -.045; c = np.cos(q); R.append(np.stack([x + w * k * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** .8, h - (d * k + .012) * np.abs(c) ** .55, np.full(13, v)], 1)); U.append(np.stack([np.full(13, v), np.degrees(q) * .0024], 1))
        both('actu', np.array(R), np.array(U), 'actu' if x < 3 else 'actuo', split=False, flip=True)
    # lights and small aerials on the pods, bolts of the towed decoy's door at the rear
    for s, col in ((1, 'light_r'), (-1, 'light_l')):
        c = lambda z, a, r=.129: np.array([s * (A.POD[0] + r * np.sin(np.radians(a))), float(A.pod_y(z)) + r * np.cos(np.radians(a)), z]); ball('nav', c(12.03, 62, .124), (.027, .027, .075), col, 10, 6); ball('navf', c(12.16, 62, .121), (.024, .024, .150), 'pod', 10, 6); ball('navw', c(12.10, 118, .126), (.018, .018, .026), 'light_w', 8, 5)
        for z, a in ((11.45, 30), (12.95, 24)): ball('drop2', c(z, a, .122), (.030, .030, .075), 'pod', 10, 6); ball('drop3', c(z - .046, a, .133), (.014, .010, .012), 'dark', 7, 4)
        slab('joint', tuple(c(12.00, -52, .127)), (.020, .010, .110), 'black', rot=0, bevel=.003)


# ---------------------------------------------------------------- outside
def outside():
    y = low_y
    # underside: transverse outlet, two boxes with cooling-air outlets, small scoops, drains, aerials
    for s in (1, -1):
        z0, z1 = 9.86, 10.50; x = .665 * s; h = lambda z: y(z, .665); P = np.array([[(x + s * a * w, h(z) + .010 - d, z) for a, d in ((-.095, 0), (-.090, t), (-.075, t + .008), (.075, t + .008), (.090, t), (.095, 0))] for z, w, t in ((z0, .55, .000), (z0 + .05, .80, .030), (z0 + .16, .96, .062), (z0 + .34, 1, .074), (z1, 1, .074))]); facing(one('outlet', P, 'belly'), [0, -1, 0]); q = P[-1]; facing(one('outlete', np.stack([q, q * [1, 0, 1] + [0, h(z1) + .012, 0]]), 'black'), [0, 0, 1])
        for v, a, l in ((11.10, .30, .15), (11.72, .62, .12), (12.20, .34, .12), (12.62, .66, .12), (13.02, .50, .10)): slab('scoop', (s * a, y(v, a) - .008, v), (.070, .034, l), 'belly', bevel=.005, taper=((1, .25), 1))
        for v, a in ((10.72, .16), (11.42, .52), (12.45, .22)): tube('drain', [(s * a, y(v, a) + .008, v), (s * a, y(v, a) - .050, v + .035)], [.012, .009], 'dark', 6)
    slab('slot', (0, y(6.97, 0) + .004, 6.97), (.36, .012, .13), 'black', bevel=.004); blade('ant4', (.05, y(10.60, .05) + .006, 10.60), .075, .130, .08, .045, .014, 'white', d=(0, -1, 0)); blade('ant5', (0, y(8.15, 0) + .006, 8.15), .100, .170, .10, .060, .018, 'probe', d=(0, -1, 0)); ball('beaconb', (0, y(9.15, 0) + .010, 9.15), (.036, .040, .060), 'light_l', 10, 6)
    # arrester hook between the engines: its housing in front, the arm, the hook under the plate between the nozzles
    b = lambda z: y(z, 0); P = np.array([[(w * a, b(z) + .02 - h * c, z) for a, c in ((-1, 0), (-1, .7), (-.7, 1), (.7, 1), (1, .7), (1, 0))] for z, w, h in ((12.05, .035, .02), (12.10, .075, .060), (12.25, .095, .085), (12.75, .092, .085), (13.10, .080, .075), (13.30, .064, .055))]); facing(one('hookb', P, 'belly'), [0, -1, 0]); tube('hook', [(0, b(13.05) - .035, 13.05), (0, b(13.50) - .030, 13.50), (0, -.480, 14.02), (0, -.478, 14.40)], [.030, .027, .024, .024], 'steel', 8); slab('hookh', (0, -.485, 14.44), (.062, .062, .120), 'dark', rot=8, bevel=.018)
    slab('beaver', (0, .330, 14.10), (.250, .030, .92), 'burnt', bevel=.010, taper=((1, 1), (.86, .55))); slab('shield2', (0, .205, 14.33), (.100, .250, .80), 'burnt', bevel=.012, taper=((.7, .8), (1, 1))); slab('shield3', (0, .068, 14.66), (.100, .040, .130), 'burnt', rot=-12, bevel=.012)          # plate and web between the nozzles
    a = np.linspace(0, 2 * np.pi, 25); e = lambda v: np.sign(v) * np.abs(v) ** .62; outward(one('housing', np.array([np.stack([.122 * k * e(np.sin(a)), .495 + .094 * k * e(np.cos(a)), np.full(25, z)], 1) for z, k in ((14.765, 1), (14.800, 1), (14.826, .95), (14.842, .84), (14.850, .62), (14.853, .02))]), 'burnt'))          # cover at the end of the parachute's housing
    # upper side: outlets with a hood, beacon, fuel dump and lamp on the fin, dischargers
    ball('beacon', (0, float(_t['top'](8.70)) - .006, 8.70), (.036, .042, .060), 'light_l', 10, 6); blade('ant6', (0, float(_t['top'](7.55)) - .010, 7.50), .110, .190, .110, .080, .020, 'frame')
    tube('dump', [(0, 3.190, 15.72), (0, 3.190, 15.86), (0, 3.190, 15.875)], [.030, .028, .022], 'dark', 10, up=(0, 1, 0)); ball('taill', (0, 3.335, 15.882), (.022, .030, .032), 'light_w', 10, 6)
    for x, z, l in ((.52, 13.02, .14), (.76, 11.55, .12)): slab('hood', (x, top_y(z, x) + .008, z), (.070, .030, l), 'skin', bevel=.005, taper=((1, .25), 1), mirror=True)
    for o, xs in (('ElevonO', (3.9, 4.45, 5.0)), ('ElevonI', (2.4, 3.0))):
        for x in xs: n = len(PATCHES); z = float(S.wing_te(x)); a, b_ = S.wing_y(x, z); tube('wick', [(x, (a + b_) / 2, z - .01), (x, (a + b_) / 2 - .004, z + .11)], [.0045, .0028], 'black', 3, mirror=True); PATCHES[n].obj, PATCHES[n + 1].obj = o + 'R', o + 'L'
    for v in (2.0, 2.4, 2.8): n = len(PATCHES); z = float(A.fin_te(v)); tube('wickf', [(0, v, z - .01), (0, v + .004, z + .11)], [.0045, .0028], 'black', 3); PATCHES[n].obj = 'Rudder'


def build():
    n = len(PATCHES); canopy(); cockpit(); nose(); hollows(); weapons(); outside(); return PATCHES[n:]
