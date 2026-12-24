"""F-15EX: canopy, cockpit with two crew, probes, antennas, gun, pylons and launchers, pods, lights and other small parts."""
import numpy as np
import shape as S
import airframe as A
from shape import K, smooth, lerp, _t
from kit import bits, crew, geom as G
from kit.geom import PATCHES, Patch, add, both, at, cross_x, outward, softened, box
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'skin', 'frame', 'belly', 'lens', 'hook', 'red', 'pod', 'podgrey', 'tip', 'rubber', 'steel']


def top_y(z, x):
    """height of the upper side at a distance x from the centre"""
    P, s, f = S.outline(z); return float(at(P, s, cross_x(P, s, abs(x), 0, f['E']))[1])


def low_y(z, x):
    """height of the lower side"""
    P, s, f = S.outline(z); i = np.flatnonzero(s >= f['E2']); d = P[i, 0] - abs(x); k = i[np.flatnonzero(d[:-1] * d[1:] <= 0)]; return float(P[k, 1].min()) if len(k) else float(_t['bot'](z))


# ---------------------------------------------------------------- canopy
def glass(z, u):
    """point of the glass at z; u = -1 left edge, 0 top, 1 right edge"""
    P, s, f = S.outline(z); x, y = at(P, s, abs(u) * f['G']); return np.array([x * np.sign(u) if u else 0., y, z])


def normal(z, u):
    e = 4e-3; z = np.clip(z, 3.23, 7.24); a = glass(z, min(u + e, 1)) - glass(z, max(u - e, -1)); b = glass(z + e, u) - glass(z - e, u); n = np.cross(b, a); return n / max(np.linalg.norm(n), 1e-9)


def band(name, path, w, o0, o1, col='frame'):
    """a frame of the canopy: a flat bar along a line on the glass, path = [(z, u), ...]; it reaches from o0 inside to o1 outside"""
    p = np.array([glass(z, u) for z, u in path]); n = np.array([normal(z, u) for z, u in path]); t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]; n = n - np.sum(n * t, 1)[:, None] * t; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(n, t); h = b * w / 2; P = np.array([p - h + n * o1, p + h + n * o1, p + h + n * o0, p - h + n * o0, p - h + n * o1]).transpose(1, 0, 2)
    c = P[:-1, :-1]; g = np.cross(P[1:, :-1] - c, P[:-1, 1:] - c)[:, 0]; f = bool(np.sum(g * n[:-1]) < 0); e = lambda q: np.repeat(q[:4].mean(0)[None], 5, 0); q = one(name, np.concatenate([[e(P[0])], P, [e(P[-1])]]), col); q.flip = f; return q


BOW = lambda u: 4.16 + .145 * abs(u) ** 1.8          # rear frame of the windscreen, frame in front of the rear seat
BOW2 = lambda u: 5.77 + .06 * abs(u) ** 1.9


def canopy():
    Z = A.R_COCK[2:] + [z for z in A.R_HUMP[1:] if z <= S.ZG1]; U = np.linspace(-1, 1, 25); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    U = np.concatenate([-np.linspace(1, 0, 15) ** .85, (np.linspace(0, 1, 15) ** .85)[1:]])
    band('bow', [(BOW(u), u) for u in U], .070, -.034, .0060); band('bowr', [(BOW(u) + .046, u) for u in U], .024, -.028, .0045, 'rubber'); band('bowi', [(BOW(u) + .02, u) for u in U], .110, -.044, -.030, 'black')
    band('bow2', [(BOW2(u), u) for u in U], .055, -.034, -.0015); band('bow2i', [(BOW2(u), u) for u in U], .080, -.046, -.032, 'black')
    for x, y in ((0, -.066), (.215, -.115), (-.215, -.115)): slab('mirror', (x, S.outline(4.20)[0][0, 1] + y, 4.235), (.150, .058, .026), 'black', bevel=.010)
    for z in (5.70, 6.98): slab('canlock', (0, S.outline(z)[0][0, 1] - .040, z), (.07, .04, .06), 'black', bevel=.01)


# ---------------------------------------------------------------- cockpit
CREW = ((.850, .085), (1.005, 1.665))           # pilot and weapon systems officer: up and aft from the layout in kit/crew.py
CONS = K({3.24: 1.09, 3.6: 1.0, 5.15: 1.0, 5.45: 1.14, 6.5: 1.16, 6.9: 1.30, 7.26: 1.5})          # upper side of the consoles
FLOOR = K({3.24: 1.05, 3.55: .92, 3.75: .62, 5.18: .62, 5.24: .77, 6.6: .77, 6.75: 1.05, 7.26: 1.45})


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    Z = [z for z in A.R_COCK if z >= 3.24] + [5.18, 5.24] + [z for z in A.R_HUMP[1:] if z <= 7.243]; R = []
    for z in sorted(Z):
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xc = max(xs - .050, .015); yc = min(float(CONS(z)), ys - .055); xi = min(.215, xc * .6); yf = min(float(FLOOR(z)), yc - .01)
        R.append([(xs, ys, z), (max(xs - .014, .012), ys + .004, z), (max(xs - .034, .010), ys - .014, z), (xc, yc + .03, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R = np.array(R); M = np.array([-1, 1, 1])
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    # boxes with switches on the consoles
    for z, l, h in ((4.20, .20, .030), (4.44, .22, .022), (4.70, .22, .030), (4.95, .18, .022), (5.86, .20, .026), (6.12, .22, .022), (6.38, .20, .030)): slab('sw', (.325, float(CONS(z)) + h / 2, z), (.18, h, l), 'black', bevel=.006, mirror=True)
    # glare shield in front of the pilot, instrument panels of both places, screen between them
    Z = np.array([3.26, 3.32, 3.42, 3.56, 3.70, 3.84, 3.94, 3.98, 4.01]); V = np.linspace(-1, 1, 11); R = []
    for z in Z:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); h = K({3.26: ys - .012, 3.42: 1.245, 3.6: 1.335, 3.8: 1.410, 3.94: 1.435, 3.98: 1.430, 4.01: 1.405})(z); R.append(np.stack([(xs - .024) * V, ys - .014 + (h - ys + .014) * (1 - np.abs(V) ** 2.8), np.full(11, z)], 1))
    R.append(R[-1] + [0, -.05, .008]); one('shield', np.array(R), 'black'); x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5)
    for n, w, y0, y1, z0, z1 in (('panelF', .37, 1.10, 1.385, 4.02, 3.97), ('panelR', .40, 1.255, 1.56, 5.66, 5.60)):
        P = np.array([[(w * u * (1 - .10 * (1 - v) ** 2), lerp(y0, y1 - .05 * abs(u) ** 2.8, v), lerp(z0, z1, v)) for u in x] for v in y]); add(Patch(n, P, np.stack([np.repeat(x[None] * w, 5, 0), np.repeat(y[:, None] * (y1 - y0), 9, 1)], -1), n, flip=True))
    slab('panelb', (0, 1.225, 3.950), (.70, .25, .04), 'black'); slab('panelc', (0, 1.40, 5.575), (.76, .30, .05), 'black'); slab('pedestal', (0, .92, 4.10), (.17, .34, .20), 'console', rot=-10); slab('pedestalR', (0, 1.08, 5.70), (.16, .30, .16), 'console', rot=-10); slab('wallR', (0, 1.18, 5.24), (.84, .78, .05), 'cockpit', bevel=.02)
    slab('coam', (0, 1.545, 5.44), (.80, .085, .40), 'black', bevel=.035); slab('coam2', (0, 1.600, 5.47), (.44, .070, .26), 'black', bevel=.025); tube('grip', [(-.13, 1.62, 5.52), (-.12, 1.665, 5.51), (.12, 1.665, 5.51), (.13, 1.62, 5.52)], .010, 'dark', 6, up=(0, 0, 1))
    # head-up display: housing, posts, glass
    slab('hud', (0, 1.455, 3.86), (.22, .10, .28), 'black', bevel=.02); slab('hudl', (0, 1.505, 3.90), (.15, .03, .15), 'lens', bevel=.008)
    for s in (1, -1): slab('hudp', (s * .104, 1.555, 3.95), (.012, .175, .085), 'black', rot=22, bevel=.004)
    P = np.array([[(x, 1.475 + v * .185, 4.005 - v * .088) for x in (-.098, .098)] for v in (0, 1)]); add(Patch('hudg', P, P[..., :2], 'glass', 'Canopy', 'glass', flip=True)); slab('hudb', (0, 1.658, 3.915), (.215, .010, .014), 'black', bevel=.003)
    # sticks, throttles, hand controls of the rear place
    y, z = CREW[0]; tube('stick', [(0, .95, 4.10), (0, 1.03, 4.115), (0, 1.105, 4.085)], [.014, .016, .019], 'black', 6); tube('throttle', [(-.33, 1.00, 4.13), (-.33, 1.085, 4.115), (-.32, 1.10, 4.17)], [.016, .024, .022], 'black', 6)
    for x in (.24, -.24): tube('handR', [(x, 1.15, 5.77), (x, 1.255, 5.75), (x, 1.285, 5.73)], [.020, .024, .018], 'black', 6)
    for o, e in zip(CREW, (.150, .060)):
        crew.seat((0, o[0] + .02, o[1] + .34)); n0 = len(PATCHES)
        slab('chute', (0, .690 + e, 4.545), (.255, .26, .27), 'seat', rot=14, bevel=.04); slab('chute2', (0, .700 + e, 4.40), (.17, .20, .05), 'cushion', rot=14, bevel=.02)
        for s in (1, -1): tube('sensor', [(s * .135, .60 + e, 4.44), (s * .142, .775 + e, 4.475), (s * .142, .800 + e, 4.455)], [.012, .012, .015], 'dark', 6); slab('side', (s * .195, .12, 4.12), (.022, .24, .42), 'seat', rot=8, bevel=.006); slab('eject', (s * .195, .27, 4.02), (.03, .05, .13), 'yellow', rot=8, bevel=.01)
        crew.move(n0, (0, o[0] + .02, o[1] + .34))
    y, z = CREW[0]; crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.255, .37 + y, 4.47 + z), (.25, .25 + y, 4.36 + z), (.14, .235 + y, 4.12 + z), (.03, .24 + y, 4.02 + z)], [(-.19, .49 + y, 4.51 + z), (-.27, .37 + y, 4.48 + z), (-.31, .25 + y, 4.38 + z), (-.325, .23 + y, 4.18 + z), (-.325, .245 + y, 4.07 + z)]], [(.012, .245 + y, 3.985 + z), (-.322, .25 + y, 4.04 + z)])
    y, z = CREW[1]; crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.265, .37 + y, 4.47 + z), (.275, .27 + y, 4.36 + z), (.26, .26 + y, 4.18 + z), (.24, .265 + y, 4.09 + z)], [(-.19, .49 + y, 4.51 + z), (-.265, .37 + y, 4.47 + z), (-.275, .27 + y, 4.36 + z), (-.26, .26 + y, 4.18 + z), (-.24, .265 + y, 4.09 + z)]], [(.24, .27 + y, 4.06 + z), (-.24, .27 + y, 4.06 + z)])
    # deck behind the rear seat
    slab('deck', (0, 1.49, 6.98), (.56, .05, .46), 'cockpit', bevel=.02); slab('unit1', (-.11, 1.545, 6.90), (.17, .08, .20), 'black', bevel=.02); slab('unit2', (.12, 1.54, 6.93), (.15, .07, .24), 'dark', bevel=.015); tube('strut', [(-.13, 1.50, 6.78), (-.115, 1.735, 6.86), (.115, 1.735, 6.86), (.13, 1.50, 6.78)], .011, 'dark', 6, up=(0, 0, 1))


# ---------------------------------------------------------------- nose: probes and blade antennas
def side(z, y, s=1):
    """point of the nose's side at the height y, the outward direction and the arc length"""
    P, a, f = S.outline(z); i = np.flatnonzero((a >= f['H'] * .6) & (P[:, 0] > .1)); j = i[np.argmin(np.abs(P[i, 1] - y))]; t = float(a[j]); d = at(P, a, t + .01) - at(P, a, t - .01); n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-12); return np.array([P[j, 0] * s, P[j, 1], z]), np.array([n[0] * s, n[1], 0.]), t


def nose():
    for s in (1, -1):
        p, n, _ = side(3.30, .06, s); q = p + n * .105; tube('pitot', [p - n * .01, p + n * .05 + [0, 0, -.02], q + [0, 0, -.075], q + n * .004 + [0, 0, -.18], q + n * .006 + [0, 0, -.30]], [.022, .019, .015, .012, .008], 'dark', 8)          # air data probe
        p, n, _ = side(2.98, -.01, s); tube('alpha', [p - n * .01, p + n * .012, p + n * .014, p + n * .055 + [0, 0, .010], p + n * .10 + [0, 0, .018]], [.045, .042, .022, .014, .005], 'steel', 10, up=(0, 0, 1))
        p, n, _ = side(3.62, .50, s); tube('temp', [p - n * .01, p + n * .035, p + n * .06 + [0, 0, -.01]], [.020, .016, .014], 'steel', 7, up=(0, 0, 1))          # air temperature
        p, n, _ = side(5.02, 1.06, s); ball('warn', p - n * .010, (.028, .040, .040), 'lens', 10, 7); tube('warnr', [p - n * .010, p + n * .008], .052, 'dark', 12, up=(0, 0, 1))          # missile warning window below the canopy
    y = lambda z: float(_t['bot'](z))
    for z, h, c in ((2.96, .27, .17), (3.98, .27, .17)): blade('ant', (0, y(z) + .010, z), h, c, .115, .085, .026, 'belly', d=(0, -1, 0)); blade('antt', (0, y(z) - h * .62, z + .055), h * .40, .135, .112, .034, .022, 'tip', d=(0, -1, 0))
    blade('ant3', (0, y(5.02) + .006, 5.02), .075, .13, .08, .04, .016, 'dark', d=(0, -1, 0)); blade('ant4', (0, top_y(7.92, 0) - .010, 7.92), .17, .24, .13, .10, .024, 'tip')


def gun():
    """fairing of the 20 mm gun in the right wing root with its muzzle"""
    Z = np.array([8.80, 8.90, 8.955, 8.968, 8.98, 9.0, 9.05, 9.15, 9.3, 9.5, 9.75, 10.0, 10.2]); V = np.linspace(-1, 1, 15); H = K({8.955: 0., 8.968: .040, 8.98: .060, 9.0: .068, 9.05: .074, 9.3: .068, 9.75: .040, 10.1: .008, 10.2: 0.}); C = K({8.8: .165, 10.2: .20}); P = np.zeros((len(Z), 15, 3)); U = np.zeros((len(Z), 15, 2))
    for i, z in enumerate(Z):
        q, s, f = S.outline(z)
        for j, v in enumerate(V):
            t = f['E'] - float(C(z)) + v * .125; p = at(q, s, t); d = at(q, s, t + .01) - at(q, s, t - .01); n = np.array([-d[1], d[0]]) / np.linalg.norm(d); e = i in (0, len(Z) - 1) or j in (0, 14); h = float(H(z)) * np.sqrt(max(1 - abs(v) ** 2.2, 0)) if z > 8.956 else -.030 * max(1 - (v / .62) ** 2, 0) * smooth(8.80, 8.92, z); P[i, j] = (*(p + n * (h + (.0025 if not e else -.004))), z); U[i, j] = (z, A.c_top(z, f, t))
    add(Patch('gun', P, U, 'top_R')); c = P[4, 7]; n = np.array([.35, .94, 0]); tube('muzzle', [c - n * .034 + [0, 0, -.016], c - n * .034 + [0, 0, .05]], .030, 'black', 12); tube('muzzle2', [c - n * .034 + [0, 0, -.010], c - n * .034 + [0, 0, .05]], .038, 'steel', 12)


# ---------------------------------------------------------------- pylons, launch rails, pods
XP1, XP2 = 2.93, 4.10


def pylon(name, x, layers, chart):
    """layers: (height, front end, rear end, thickness) from the wing downwards"""
    g = np.array([0, .010, .035, .09, .20, .45, .72, .90, 1.]); w = np.array([.06, .40, .70, .94, 1, 1, .86, .45, .06]); R = []
    for y, z0, z1, t in layers: z = z0 + g * (z1 - z0); k = w * t / 2; R.append(np.concatenate([np.stack([x + k, np.full(9, y), z], 1), np.stack([x - k, np.full(9, y), z], 1)[::-1], [[x + k[0], y, z[0]]]]))
    P = np.array(R); h = layers[0][0] - layers[-1][0] + .08; both(name, P, np.stack([P[..., 2], P[..., 1] + np.where(np.arange(19) < 9, 0, h)], -1), chart, split=False, flip=True); W = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 19, 0)]); both(name + '_b', W, W[..., [2, 0]] * .3, 'skin', split=False, flip=True)


def rail(x, y, z0, z1, a=.036, b=.040, col='rail'):
    """launch rail: a bar with chamfered edges and a pointed front"""
    zs = np.array([z0, z0 + .03, z0 + .12, z0 + .26, z1 - .16, z1 - .03, z1]); k = np.array([.08, .42, .76, 1, 1, .84, .30]); c = np.array([[-1, -.7], [-.7, -1], [.7, -1], [1, -.7], [1, .7], [.7, 1], [-.7, 1], [-1, .7], [-1, -.7]]); P = np.array([np.stack([x + c[:, 0] * a * q, y + c[:, 1] * b * q, np.full(9, z)], 1) for z, q in zip(zs, k)]); both('rail', P, sw(col, P), 'sw', split=False, flip=True)


def block(name, c, d, col, angle, mirror=True, bevel=.012, taper=None):
    """a box turned about the fore-aft axis"""
    q = np.radians(angle); R = np.array([[np.cos(q), -np.sin(q), 0], [np.sin(q), np.cos(q), 0], [0, 0, 1]]); n = len(PATCHES); box(name, c, d, 'sw', mirror=mirror, rot=R, bevel=bevel, taper=taper)
    for p in PATCHES[n:]: p.UV = sw(col, p.P)


def turned(name, pts, col, mirror=False, n=16, sq=1.0, cy=1.0):
    """a pod: (z, y, radius) along its axis at x; sq > 1: flattened facets"""
    x0 = pts[0]; a = np.radians(np.linspace(90, -270, n + 1)); P = np.array([np.stack([x0 + r * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** sq, y + r * cy * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** sq, np.full(n + 1, z)], 1) for z, y, r in pts[1]]); outward(one(name, P, col)); return P


def weapons():
    # inner wing pylon with a launch rail on each side, outer pylon with a rail below
    pylon('pyl', XP1, ((.70, 10.72, 13.55, .130), (.585, 10.58, 13.56, .135), (.40, 10.36, 13.50, .140), (.20, 10.18, 13.36, .140), (.085, 10.12, 13.16, .120), (.050, 10.22, 13.05, .080)), 'pylon')
    for s in (1, -1):
        rail(XP1 + s * .300, .325, 9.98, 12.62)
        for z in (10.95, 12.05): slab('arm', (XP1 + s * .175, .335, z), (.25, .070, .34), 'belly', bevel=.014, taper=((1, .6), (1, .6)), mirror=True)
    pylon('pyo', XP2, ((.70, 12.10, 13.98, .100), (.60, 11.98, 13.96, .105), (.47, 11.86, 13.86, .105), (.39, 11.82, 13.74, .090)), 'pylon'); rail(XP2, .350, 11.10, 13.80, .040, .042)
    # launchers at the lower corner of the fuel tanks
    for z0 in MISSILE_Z:
        for d in (-.62, .42):
            z = z0 + d; c = corner(z); block('foot', (c[0] + .012, c[1] - .012, z), (.105, .050, .30), 'dark', 45, bevel=.012, taper=((.8, .7), (.8, .7)))
    # sensor pod below the left air intake: faceted nose
    P = turned('sniper', (-1.10, [(6.42, -.60, .001), (6.425, -.60, .045), (6.50, -.602, .078), (6.62, -.605, .112), (6.80, -.608, .140), (6.98, -.610, .152), (7.4, -.610, .152), (8.3, -.610, .152), (8.62, -.608, .146), (8.80, -.605, .120), (8.88, -.603, .080), (8.89, -.602, .001)]), 'pod', n=12); slab('sniperw', (-1.10, -.590, 6.565), (.085, .055, .10), 'lens', rot=32, bevel=.012)
    slab('sniperp', (-1.10, -.445, 7.93), (.13, .15, 1.15), 'podgrey', bevel=.03, taper=((.8, .9), (.8, .9))); slab('sniperb', (-1.10, -.600, 7.30), (.316, .03, .05), 'steel', bevel=.01)
    # pylon and sensor pod on the centre line
    z = np.array([7.75, 7.78, 7.9, 8.15, 9.9, 10.35, 10.55, 10.6]); w = np.array([.005, .03, .062, .080, .080, .055, .022, .005]); R = []
    for q, k in zip(z, w): t = low_y(q, 0) + .02; R.append([(-k, t, q), (-k, -.56, q), (-k * .8, -.60, q), (k * .8, -.60, q), (k, -.56, q), (k, t, q)])
    P = np.array(R); one('cpyl', P, 'belly', True); turned('legion', (0, [(7.32, -.80, .001), (7.325, -.80, .060), (7.36, -.80, .098), (7.44, -.80, .138), (7.58, -.80, .170), (7.78, -.80, .190), (8.1, -.80, .200), (9.9, -.80, .200), (10.15, -.80, .190), (10.36, -.795, .150), (10.46, -.79, .100), (10.47, -.79, .001)]), 'podgrey', n=16); ball('legionw', (0, -.80, 7.42), (.088, .088, .088), 'lens', 12, 9); slab('legionf', (0, -.985, 9.2), (.12, .05, 1.0), 'podgrey', bevel=.02, taper=((1, .4), (1, .4)))
    for q in (8.02, 8.9, 9.75): turned('legionr', (0, [(q, -.80, .2015), (q + .035, -.80, .2015)]), 'dark', n=16)


MISSILE_Z = (9.72, 13.62)          # middles of the missiles at the tank's corner


def corner(z):
    """point of the tank's lower outer corner that lies furthest out at 45 degrees"""
    q = S.tank(z); return q[np.argmax(q[:, 0] - q[:, 1])]


# ---------------------------------------------------------------- outside
def outside():
    # arrester hook with black and white bands between the engines
    y = lambda z: float(_t['bot'](z)) - .040; q = [13.95, 14.3, 15.2, 15.95]; tube('hook', [(0, y(z) + (.05 if z < 14 else 0), z) for z in q], [.034, .032, .030, .030], 'belly', 8); zs = np.linspace(15.95, 17.15, 9); yy = lambda z: y(min(z, 16.6)) + max(z - 16.6, 0) * .10
    for i, (a, b) in enumerate(zip(zs[:-1], zs[1:])): tube('hookb', [(0, yy(a), a), (0, yy(b), b)], .028, 'white' if i % 2 else 'black', 8, cap=False)
    slab('shoe', (0, yy(17.2) - .020, 17.22), (.105, .10, .14), 'steel', rot=-16, bevel=.03); slab('hookh', (0, y(13.95) + .03, 13.95), (.17, .09, .34), 'belly', bevel=.025)
    # antennas of the warning system: two tubes at the end of each boom, sensor windows, white blisters on wing tips and fin pods
    for x, yt, r, z1 in ((1.655, .488, .066, 18.98), (1.645, .318, .066, 18.90)):
        tube('epw', [(x, yt, 18.45), (x, yt, 18.62), (x, yt, z1 - .14)], [r, r, r], 'skin', 14, mirror=True, cap=False); tube('epwt', [(x, yt, z1 - .14), (x, yt, z1 - .05), (x, yt, z1 - .015), (x, yt, z1)], [r + .001, r + .001, r * .86, r * .50], 'tip', 14, mirror=True)
    for s, c in ((1, 'light_r'), (-1, 'light_l')): ball('lightg', (s * 1.972, float(_t['ly'](9.26)), 9.27), (.016, .016, .055), 'light_l', 8, 5); z = 14.20; ball('lightw', (s * 6.572, float(np.mean(S.wing_y(6.55, z))), z), (.020, .016, .10), c, 8, 5)
    x = 6.44; z = float(S.wing_le(x)); ball('wt', (x, float(np.mean(S.wing_y(x, z + .02))), z + .035), (.050, .032, .085), 'white', 10, 7, rot=0, mirror=True)
    zz = 16.985; ball('fpt', (float(A.fin_mid(zz)), A.YF + .040, zz), (.034, .038, .062), 'white', 10, 7, mirror=True); zz = 18.29; ball('fpr', (float(A.fin_mid(zz)), A.YF + .040, zz), (.044, .049, .060), 'white', 10, 7, mirror=True)
    zz = 18.16; tube('fpl', [(float(A.fin_mid(zz)), 3.575, zz - .10), (float(A.fin_mid(zz)), 3.575, zz + .05), (float(A.fin_mid(zz)), 3.575, zz + .16)], [.030, .034, .026], 'tip', 10, mirror=True)
    ball('taill', (1.70, .405, 18.63), (.030, .030, .028), 'light_w', 8, 5, mirror=True); ball('mawt', (0, top_y(12.84, 0) - .010, 12.84), (.050, .045, .050), 'lens', 12, 7); ball('mawb', (0, y(12.6) + .046, 12.6), (.050, .045, .050), 'lens', 12, 7); ball('mawe', (1.60, .600, 18.05), (.036, .036, .044), 'lens', 10, 7, mirror=True)
    for s, c in ((1, 'light_l'), (-1, 'light_w')): zz = float(A.fin_te(3.50)); ball('lightf', (s * float(A.fin_mid(zz)), 3.50, zz + .012), (.018, .030, .030), c, 8, 5)
    # scoops behind the intakes, on the engine bays; drain mast
    for x, z, l in ((1.18, 14.35, .20), (.70, 15.35, .16)): slab('scoop', (x, top_y(z, x) + .014, z), (.10, .045, l), 'skin', bevel=.006, taper=((1, .25), 1), mirror=True)
    for x, z in ((.92, 13.4), (1.02, 15.5)): slab('scoopb', (x, low_y(z, x) - .014, z), (.09, .045, .18), 'belly', bevel=.006, taper=((1, .25), 1), mirror=True)
    tube('drain', [(1.10, low_y(12.2, 1.10) + .01, 12.2), (1.10, low_y(12.2, 1.10) - .09, 12.26)], [.016, .012], 'dark', 6, mirror=True); blade('ant5', (0, y(8.95 + 2.6) + .044, 11.6), .12, .20, .11, .08, .020, 'dark', d=(0, -1, 0))
    # static dischargers
    for q in (4.45, 4.95, 5.35): n = len(PATCHES); z = float(S.wing_te(q)); a, b = S.wing_y(q, z); tube('wick', [(q, (a + b) / 2, z - .01), (q, (a + b) / 2 - .004, z + .13)], [.0045, .0028], 'black', 3, mirror=True); PATCHES[n].obj, PATCHES[n + 1].obj = 'AilR', 'AilL'
    for q in (5.70, 5.82): z = float(S.wing_te(q)); a, b = S.wing_y(q, z); tube('wick', [(q, (a + b) / 2, z - .01), (q, (a + b) / 2 - .004, z + .13)], [.0045, .0028], 'black', 3, mirror=True)
    for q in (2.9, 3.4, 3.8): n = len(PATCHES); z = float(A.stab_te(q)); tube('wicks', [(q, A.stab_y(q), z - .01), (q, A.stab_y(q) - .004, z + .13)], [.0045, .0028], 'black', 3, mirror=True); PATCHES[n].obj, PATCHES[n + 1].obj = 'StabR', 'StabL'
    for yy_ in (2.65, 2.95, 3.25): z = float(A.fin_te(yy_)); x = float(A.fin_mid(z)); tube('wickf', [(x, yy_, z - .01), (x, yy_ + .004, z + .12)], [.0045, .0028], 'black', 3, mirror=True)


def build():
    n = len(PATCHES); canopy(); cockpit(); nose(); gun(); weapons(); outside(); return PATCHES[n:]
