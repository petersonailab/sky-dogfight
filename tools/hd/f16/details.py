"""F-16V: canopy, cockpit with pilot, probes and antennas, gun port, air scoops, intake struts, pylons and launchers, lights and other small parts.
The places were measured in the photographs that the shape comes from (shape.py)."""
import numpy as np
import shape as S
import airframe as A
from shape import K, smooth, lerp, _t, ZN
from kit import bits, crew, geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, cross_x, outward
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'skin', 'frame', 'belly', 'lens', 'red', 'top', 'seal', 'rubber', 'steel', 'tank', 'tip']


def top_y(z, x):
    """height of the upper side at a distance x from the centre"""
    P, s, f = S.outline(z); return float(at(P, s, cross_x(P, s, abs(x), 0, f['E']) if x else 0)[1])


def low_y(z, x):
    """height of the lower side"""
    P, s, f = S.outline(z); i = np.flatnonzero(s >= f['E2']); d = P[i, 0] - abs(x); k = i[np.flatnonzero(d[:-1] * d[1:] <= 0)]; return float(P[k, 1].min()) if len(k) else float(P[-1, 1])


def side(z, y, s=1):
    """point of the body's side at the height y and the outward direction"""
    P, a, f = S.outline(z); i = np.flatnonzero(P[:, 0] > .04); t = float(a[i[np.argmin(np.abs(P[i, 1] - y))]]); return out(z, t, s)


def out(z, t, s=1):
    """the same for the arc length t of the section"""
    P, a, f = S.outline(z); p, d = at(P, a, t), at(P, a, min(t + .01, a[-1])) - at(P, a, max(t - .01, 0)); n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-12); return np.array([p[0] * s, p[1], z]), np.array([n[0] * s, n[1], 0.])


# ---------------------------------------------------------------- canopy: one bubble without a frame in front, a bow behind the pilot, a fixed glass behind that
GLASS_T = K({2.36: .765, 2.48: .869, 2.62: .962, 2.76: 1.054, 2.90: 1.144, 3.05: 1.224, 3.20: 1.293, 3.37: 1.349, 3.53: 1.387, 3.70: 1.418, 3.88: 1.433, 4.08: 1.436, 4.26: 1.430, 4.43: 1.417, 4.60: 1.400, 4.77: 1.374, 4.94: 1.343, 5.11: 1.311, 5.28: 1.278, 5.45: 1.242, 5.62: 1.206, 5.72: 1.190})          # its top line
BULGE = .13                                                                    # the widest place lies this part of the height above the foot


def glass(z, u):
    """point of the glass at z; u = -1 left edge, 0 top, 1 right edge"""
    P, s, f = S.outline(z); x, y = at(P, s, f['G']); t = max(float(GLASS_T(z)), y + 2e-4); q = BULGE / (1 - BULGE); c = y + BULGE * (t - y); a = abs(u) * np.arccos(-q); return np.array([np.sign(u) * x / np.sqrt(1 - q * q) * np.sin(a), c + (t - c) * np.cos(a), z])


def normal(z, u):
    e = 4e-3; z = np.clip(z, S.ZG0 + .012, S.ZG1 - .012); a = glass(z, min(u + e, 1)) - glass(z, max(u - e, -1)); b = glass(z + e, u) - glass(z - e, u); n = np.cross(b, a); return n / max(np.linalg.norm(n), 1e-9)


def band(name, path, w, o0, o1, col='frame', foot=True):
    """a flat bar along a line on the glass, path = [(z, u), ...]; it reaches from o0 inside to o1 outside; foot: its ends are cut parallel to the edge of the glass"""
    p = np.array([glass(z, u) for z, u in path]); return bar(name, p, np.array([normal(z, u) for z, u in path]), w, o0, o1, col, [glass(path[j][0] + .01, path[j][1]) - glass(path[j][0] - .01, path[j][1]) for j in (0, -1)] if foot else None)


def bar(name, p, n, w, o0, o1, col='frame', feet=None):
    """the flat bar itself: along the points p, n = outward directions; feet: directions along which its two ends are cut"""
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]; n = n - np.sum(n * t, 1)[:, None] * t; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(n, t); h = b * np.reshape(w, (-1, 1)) / 2; P = np.array([p - h + n * o1, p + h + n * o1, p + h + n * o0, p - h + n * o0, p - h + n * o1]).transpose(1, 0, 2); w = np.broadcast_to(w, len(p))
    if feet:
        for j, d in zip((0, -1), feet): P[j] += t[j] * (w[j] / 2 * (d @ t[j]) / (d @ b[j]) * np.array([-1, 1, 1, -1, -1]))[:, None]
    c = P[:-1, :-1]; g = np.cross(P[1:, :-1] - c, P[:-1, 1:] - c)[:, 0]; f = bool(np.sum(g * n[:-1]) < 0); e = lambda q: np.repeat(q[:4].mean(0)[None], 5, 0); q = one(name, np.concatenate([[e(P[0])], P, [e(P[-1])]]), col); q.flip = f; return q


BOW = lambda u: 4.722 - .227 * np.abs(u) ** 1.7          # middle of the bow, .13 m wide
LINE = K({4.50: .058, 4.75: .060, 5.05: .064, 5.30: .054, 5.50: .040, 5.62: .028, 5.70: .012, 5.72: .004})          # how far the dark edge of the rear glass reaches up


def above(z, t):
    """right half of the glass at z: the point t metres above its foot (measured along the glass) and the outward direction"""
    u = np.linspace(1, 0, 41); P = np.array([glass(z, k) for k in u]); s = A.length(P); k = float(np.interp(t, s, u)); return glass(z, k), normal(z, k)


def strip(name, rows, chart, uv, both_sides=False):
    """a thin plate on the glass from rows of (point, outward direction): lifted by 5 mm, with edges that go down into the glass"""
    P = np.array([[p + n * .0048 for p, n in r] for r in rows]); E = lambda j: np.array([r[j][0] - r[j][1] * .004 for r in rows]); P = np.concatenate([E(0)[:, None], P, E(-1)[:, None]], 1); U = np.array(uv); U = np.concatenate([U[:, :1], U, U[:, -1:]], 1); n = rows[len(rows) // 2][0][1]; m = len(rows) // 2; c = np.cross(P[m + 1, 1] - P[m, 1], P[m, 2] - P[m, 1]); fl = bool(c @ n < 0); p = Patch(name, P, U, chart, flip=fl); add(p)
    Q = np.array([[a - n * .006 for a, n in r] for r in rows]); q = Patch(name + 'i', Q, sw('black', Q), 'sw', flip=not fl); add(q)          # its inner side, seen through the glass
    if both_sides: add(p.mirror(chart, None, name + '_L')); add(q.mirror('sw', None, name + 'i_L'))


def canopy():
    Z = [z for z in A.R_COCK if S.ZG0 <= z <= S.ZG1]; U = np.linspace(-1, 1, 31); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    # the bow: a wide dark band with two rows of screws (painted) and a light seam in the middle; inside it the black frame of the opening part
    U = np.concatenate([-np.linspace(1, 0, 15) ** .85, (np.linspace(0, 1, 15) ** .85)[1:]]); m = np.array([glass(BOW(u), u) for u in U]); s = A.length(m); s = np.abs(s - s[14]); V = np.array([-.066, -.040, -.012, .012, .040, .066]); strip('bow', [[(glass(BOW(u) + v, u), normal(BOW(u) + v, u)) for v in V] for u in U], 'frame', [[(a, v + .20) for v in V] for a in s])
    band('bows', [(BOW(u) + .004, u) for u in U], .010, -.004, .0072, 'seal'); band('bowe', [(BOW(u) + .066, u) for u in U], .008, -.004, .0056, 'seal'); band('bowi', [(BOW(u) - .012, u) for u in U], .120, -.040, -.006, 'black')
    for k, (dz, o) in enumerate(((-.105, -.075), (-.17, -.10))): band('bowa', [(BOW(u) + dz * (1 - abs(u) ** 6), u) for u in U], .030, o, -.030 if k == 0 else o + .03, 'black')          # its two inner arches
    # black edge round the foot of the glass, behind the bow wider and with screws
    e = np.array([.0004, .0016, .004, .0075, .012, .018, .026, .037, .052, .072, .10, .135, .185]); zs = np.concatenate([S.ZG0 + e, np.linspace(S.ZG0 + .26, 5.50, 24), S.ZG1 - np.array([.16, .135, .11, .085, .062, .044, .030, .019, .011, .005, .0015])]); w = np.minimum(np.minimum(.074, .030 + (zs - S.ZG0) * .20), .024 + (S.ZG1 - zs) * .15)
    band('sill', [(S.ZG1 - .0006, 0)] + [(z, .995) for z in zs[::-1]] + [(zs[0], 0)] + [(z, -.995) for z in zs] + [(S.ZG1 - .0006, 0)], np.concatenate([[w[-1]], w[::-1], [w[0]], w, [w[-1]]]), -.010, .0036, 'black', foot=False)
    zs = np.array([4.53, 4.62, 4.72, 4.84, 4.98, 5.12, 5.26, 5.38, 5.48, 5.56, 5.62, 5.66, 5.69, 5.706]); T = np.array([-.012, .012, .5, 1.]); strip('rear', [[above(z, max(float(LINE(z)) * t, .0005)) for t in (0, .35, .7, 1)] for z in zs], 'frame', [[(z, float(LINE(z)) * t + .45) for t in (0, .35, .7, 1)] for z in zs], True)
    z = np.linspace(2.50, 4.42, 17); R = np.array([[above(c, t)[0] - above(c, t)[1] * d for t, d in ((.036, .003), (.036, .030), (-.0, .036), (-.0, .003), (.036, .003))] for c in z])          # rail inside along the opening part
    R = np.concatenate([[[R[0][:4].mean(0)] * 5], R, [[R[-1][:4].mean(0)] * 5]])
    for m in (1, -1): outward(one('raili', R * [m, 1, 1], 'black'))


# ---------------------------------------------------------------- cockpit
OY, OZ, RAKE = .440, -.870, .25          # pilot: up and aft from the layout in kit/crew.py; how much further back every metre of height lies: the seat leans back by 30 degrees
SY, SZ = .470, -.630                     # seat
CONS = K({2.36: .66, 2.7: .640, 3.0: .640, 3.9: .680, 4.10: .72, 4.22: .95, 4.45: .985, 4.8: 1.030, 5.1: 1.065, 5.45: 1.105, 5.72: 1.160})          # upper side of the consoles, behind the seat the shelf under the rear glass
FLOOR = K({2.36: .62, 2.52: .50, 2.70: .30, 2.9: .25, 3.98: .25, 4.12: .70, 4.22: .93, 4.45: .975, 4.8: 1.022, 5.1: 1.058, 5.45: 1.100, 5.72: 1.155})


def lean(n0, y0, y1):
    """everything since n0 leans back with the seat; above y1 it only moves"""
    for p in PATCHES[n0:]: P = p.P.copy(); P[..., 2] += RAKE * (np.clip(P[..., 1], y0, y1) - y0); p.P = P


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    R = []
    for z in [z for z in A.R_COCK if S.ZG0 < z < S.ZG1]:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xc = max(xs - .040, .012); yc = min(float(CONS(z)), ys - .045); xi = min(.205, xc * .6); yf = min(float(FLOOR(z)), yc - .008)
        R.append([(xs, ys, z), (max(xs - .014, .010), ys + .003, z), (max(xs - .030, .008), ys - .014, z), (xc, yc + .025, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R.append([(0, S.outline(S.ZG1)[0][0, 1] - .02 * (k > 1), S.ZG1 - .0005) if k < 4 else (0, R[-1][k][1], S.ZG1 - .0005) for k in range(8)]); R = np.array(R); M = np.array([-1, 1, 1])          # (closed behind the glass)
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    for z, l, h in ((3.12, .15, .018), (3.62, .17, .024), (3.82, .15, .018)): slab('sw', (.285, float(CONS(z)) + h / 2, z), (.15, h, l), 'black', bevel=.006, mirror=True)          # switches on the consoles
    slab('armrest', (.300, .735, 3.56), (.085, .070, .30), 'black', bevel=.02)
    # glare shield, instrument panel
    H = K({2.42: .775, 2.5: .815, 2.6: .855, 2.7: .888, 2.8: .915, 2.9: .934, 2.98: .941, 3.03: .938, 3.06: .922}); V = np.linspace(-1, 1, 11); R = []
    for z in (2.42, 2.435, 2.455, 2.485, 2.53, 2.58, 2.65, 2.73, 2.81, 2.89, 2.96, 3.01, 3.04, 3.06): P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); y = max(min(float(H(z)), float(GLASS_T(z)) - .035), ys - .012); R.append(np.stack([(xs - min(.022, xs * .4)) * V, ys - .012 + (y - ys + .012) * (1 - np.abs(V) ** 2.8), np.full(11, z)], 1))
    R.append(R[-1] + [0, -.05, .006]); one('shield', np.array(R), 'black'); q = one('shieldu', np.array(R)[1:] * [.985, 1, 1] - [0, .010, .004], 'black'); q.flip = True; x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5)
    e = R[-1]; top = lambda a: min(.905 - .050 * abs(a / .285) ** 2.8, float(np.interp(a, e[:, 0], e[:, 1])) + .035)          # upper edge of the panel: under the shield
    P = np.array([[(.285 * u * (1 - .06 * (1 - v) ** 2), lerp(.625, top(.285 * u), v), lerp(3.125, 3.070, v)) for u in x] for v in y]); one('panelr', P - [0, 0, .004], 'black', True); add(Patch('panelF', P, np.stack([np.repeat(x[None] * .285, 5, 0), np.repeat(y[:, None] * .28, 9, 1)], -1), 'panelF', flip=True))
    slab('panelb', (0, .770, 3.050), (.54, .24, .04), 'black'); slab('pedestal', (0, .490, 3.17), (.17, .29, .16), 'console', rot=-10, bevel=.01)
    # head-up display: housing on the shield, a tilted glass between two curved arms
    slab('hud', (0, .968, 2.95), (.185, .085, .30), 'black', bevel=.02); slab('hudf', (0, .930, 3.095), (.20, .080, .05), 'dark', bevel=.012); slab('hudl', (0, 1.012, 2.98), (.13, .012, .16), 'lens', bevel=.004)
    for s in (1, -1): tube('huda', [(s * .098, .960, 2.90), (s * .101, 1.050, 2.985), (s * .100, 1.122, 3.080), (s * .096, 1.176, 3.175)], [.034, .026, .018, .009], 'black', 6, flat=.22, up=(0, 1, 0))
    P = np.array([[(x, 1.000 + v * .184, 3.020 + v * .130) for x in (-.093, .093)] for v in (0, 1)]); q = add(Patch('hudg', P, P[..., :2], 'glass', 'Canopy', 'glass', flip=True)); slab('hudb', (0, 1.186, 3.151), (.195, .007, .010), 'black', bevel=.002)
    # side stick on the right, throttle on the left
    tube('stick', [(.300, .755, 3.395), (.302, .820, 3.395), (.300, .895, 3.370)], [.017, .017, .021], 'black', 6); tube('throttle', [(-.300, .650, 3.33), (-.300, .760, 3.31), (-.295, .785, 3.37)], [.016, .026, .026], 'black', 6)
    # pilot in an ACES II seat that leans back
    n0 = len(PATCHES); crew.seat((0, SY, SZ)); y, z = SY, SZ; slab('chute', (0, .665 + y, 4.545 + z), (.240, .20, .20), 'seat', rot=14, bevel=.035)
    for s in (1, -1): slab('side', (s * .196, .13 + y, 4.10 + z), (.024, .20, .44), 'seat', rot=8, bevel=.006); tube('pitot', [(s * .118, .77 + y, 4.52 + z), (s * .122, .835 + y, 4.475 + z), (s * .122, .845 + y, 4.415 + z)], [.010, .010, .008], 'metal', 5, up=(1, 0, 0)); slab('lap', (s * .10, .185 + y, 4.10 + z), (.05, .012, .26), 'harness', rot=6, bevel=.004)
    lean(n0, SY + .10, 9.); n0 = len(PATCHES); y, z = OY, OZ
    crew.pilot((0, y, z), [], []); lean(n0, OY + .17, OY + .56); d = RAKE * .32
    for p, h in (([(.19, .49 + y, 4.51 + z + d), (.262, .385 + y, 4.47 + z + d * .8), (.292, .330 + y, 4.38 + z + d * .5), (.300, .350 + y, 4.26 + z + .02), (.300, .400 + y, 4.225 + z)], (.300, .425 + y, 4.225 + z)), ([(-.19, .49 + y, 4.51 + z + d), (-.264, .37 + y, 4.47 + z + d * .8), (-.292, .290 + y, 4.38 + z + d * .5), (-.298, .270 + y, 4.26 + z), (-.298, .300 + y, 4.19 + z)], (-.298, .320 + y, 4.185 + z))): tube('arm', p, [.062, .058, .050, .042, .034], 'suit', 8); ball('hand', h, (.036, .036, .05), 'glove', 8, 5)
    # behind the seat: actuator and boxes on the shelf
    slab('unit', (0, 1.115, 4.265), (.250, .240, .175), 'dark', bevel=.03); slab('unit2', (0, 1.115, 4.40), (.10, .10, .16), 'black', bevel=.02); slab('unit3', (.12, 1.045, 4.60), (.11, .060, .20), 'black', bevel=.015); tube('hoses', [(-.10, 1.03, 4.34), (-.13, 1.08, 4.46), (-.12, 1.07, 4.62), (-.08, 1.03, 4.76)], .014, 'dark', 6)


# ---------------------------------------------------------------- nose
def wart(name, path, prof, w, h, col, s=1, sharp=2.2, n=9):
    """a streamlined bump on the side of the nose: path = [(z, y), ...] of its middle line, prof = [(place 0..1, size 0..1), ...], half width w, height h"""
    k = np.array(prof, float); d = np.linspace(0, 1, len(path)); V = np.linspace(-1, 1, n); R = []
    for g, q in k:
        z = float(np.interp(g, d, [p[0] for p in path])); y = float(np.interp(g, d, [p[1] for p in path])); p, m = side(z, y, s); b = np.cross(m, [0, 0, 1.]); b /= np.linalg.norm(b); q = max(q, .02); R.append([p + b * w * q * v + m * (h * min(q * 1.1, 1) * (1 - abs(v) ** sharp) ** (1 / sharp) - .005 - .5 * (w * q * v) ** 2 / .5) for v in V])
    outward(one(name, np.array(R), col))


def fence(name, x, z0, z1, h, t=.012, col='dark', sweep=.03):
    """a low plate on the upper side along the flight direction"""
    g = np.linspace(0, 1, 7); a = np.array([[(x, top_y(lerp(z0, z1, k), x) - .006, lerp(z0, z1, k)) for k in g], [(x, top_y(lerp(z0 + sweep, z1 - .012, k), x) + h, lerp(z0 + sweep, z1 - .012, k)) for k in g]]); e = np.array([.1, 1, 1, 1, 1, 1, .1])[:, None] * [t / 2, 0, 0]; P = np.array([a[0] - e, a[1] - e * .7, a[1] + e * .7, a[0] + e, a[0] - e]).transpose(1, 0, 2); m = lambda q: np.repeat(q[:4].mean(0)[None], 5, 0); outward(one(name, np.concatenate([[m(P[0])], P, [m(P[-1])]]), col))


def nose():
    # probe on the radome: a stepped boom that points a little downwards
    a = np.array([0, 0, 0.]); d = np.array([0, -.031, -.527]) / np.hypot(.031, .527); q = lambda t: a + d * t; tube('boom', [q(-.10), q(-.02), q(.03), q(.09), q(.095), q(.30), q(.305), q(.500), q(.528)], [.040, .024, .0205, .0195, .0165, .0155, .0125, .0110, .0055], 'probe', 10)
    for s in (1, -1):
        p, n = side(1.606, .19, s); c = n + [0, 0, -.10]; c /= np.linalg.norm(c); tube('aoa', [p - n * .010, p + n * .006, p + n * .008, p + c * .030, p + c * .128, p + c * .134], [.026, .025, .017, .015, .006, .002], 'steel', 8, up=(0, 0, 1))          # angle of attack
        wart('rwr', [(1.935, .358), (2.05, .376), (2.335, .390)], [(0, .0), (.012, .30), (.05, .60), (.12, .84), (.22, .98), (.34, 1.), (.50, .84), (.66, .58), (.82, .31), (.94, .11), (1, .0)], .055, .052, 'skin', s)          # antenna of the radar warning receiver
    # air data probe low on the right side
    p, n = side(1.89, .040); e = p + n * .060; tube('data', [p - n * .010, p + n * .030, e + [0, 0, -.012], e + [0, -.003, -.035]], [.024, .019, .014, .012], 'white', 8, up=(0, 0, 1), flat=.6); tube('data2', [e + [0, -.002, -.020], e + [0, -.006, -.080], e + [0, -.016, -.255], e + [0, -.018, -.285]], [.012, .0125, .0095, .003], 'white', 8)
    for x in (.066, .200): [fence('iff', s * x, 1.955 + .03 * (x > .1), 2.20 + .03 * (x > .1), .040) for s in (1, -1)]          # four blades of the interrogator in front of the canopy
    b = lambda z: float(_t['bot'](z)); slab('chin', (0, b(1.85) - .028, 1.850), (.088, .092, .118), 'dark', bevel=.008); slab('chin2', (0, b(1.85) - .030, 1.853), (.084, .088, .120), 'belly', bevel=.008)
    t = lambda z: float(_t['top'](z)); R = [[(x * w, t(z) - .006 + h * q, z) for x, q in ((-1, 0), (-.9, .7), (-.5, 1), (.5, 1), (.9, .7), (1, 0), (-1, 0))] for z, w, h in ((6.62, .010, .002), (6.64, .018, .012), (6.72, .026, .046), (6.82, .031, .086), (6.90, .033, .112))]; R.append([np.mean(R[-1][:6], 0)] * 7); outward(one('wedge2', np.array(R), 'dark'))          # scoop on the back, light in front of it
    slab('beacon', (0, float(_t['top'](6.39)) + .008, 6.39), (.052, .030, .125), 'skin', bevel=.010, taper=((1, .4), 1)); ball('beacon2', (0, float(_t['top'](6.41)) + .020, 6.41), (.017, .013, .034), 'light_w', 8, 5)


def gun():
    """port of the 20 mm gun in the left strake: a streamlined rim, a dark trough that opens to the front, two gas slots behind it (painted); six small slots on the right side (painted)"""
    Z = np.array([4.44, 4.46, 4.50, 4.56, 4.64, 4.72, 4.80, 4.87, 4.92, 4.95]); X = np.interp(Z, [4.44, 4.95], [.690, .735]); W = K({4.44: .012, 4.46: .024, 4.56: .046, 4.72: .058, 4.86: .057, 4.92: .046, 4.95: .024}); H = K({4.44: .002, 4.5: .010, 4.7: .018, 4.88: .016, 4.95: .002}); V = np.array([-1, -.86, -.72, -.5, 0, .5, .72, .86, 1]); R, I = [], []
    for z, x in zip(Z, X):
        P, a, f = S.outline(float(z)); t = cross_x(P, a, float(x), f['O'], f['E']); r, q = [], []
        for v in V: p, n = out(float(z), t + v * float(W(z)), -1); e = np.interp(abs(v), [0, .5, .72, .86, 1], [.0025, .0025, float(H(z)), float(H(z)), -.004]); r.append(p + n * e)
        R.append(r)
    R = np.array(R); outward(one('gunr', R[:, :3], 'skin')); outward(one('gunr2', R[:, -3:], 'skin')); q = one('gunt', R[:, 2:-2], 'black'); q.flip = bool(np.cross(R[5, 4] - R[4, 4], R[4, 5] - R[4, 4])[1] < 0)
    p, n = out(4.90, 0, -1); m = R[8, 4]; tube('barrel', [m + [0, -.006, -.06], m + [0, -.004, .010]], [.012, .014], 'steel', 8)


def scoops():
    """air scoops under the strakes, struts of the intake, lights on its sides"""
    for s in (1, -1):
        x = .735; z = np.array([4.70, 4.705, 4.72, 4.80, 4.90, 5.00, 5.08]); R = []; a = np.radians(np.linspace(0, 360, 13)); base = np.array([(s * x, float(S.keel(c, x)), c) for c in z])
        for c, b, r, g in zip(z, base, (.034, .044, .046, .046, .038, .020, .003), (.034, .034, .034, .030, .018, .006, .0)): R.append(np.stack([b[0] + r * 1.25 * np.cos(a), b[1] - g - r * .8 * np.sin(a) + .004, np.full(13, c)], 1))
        R = np.array(R); outward(one('scoop', R, 'belly')); i = np.stack([R[0], R[0] * [1, 1, 0] * .86 + R[0].mean(0) * [1, 1, 0] * .14 + [0, 0, 4.79]]); q = one('scoopi', i, 'black'); q.flip = not PATCHES[-2].flip; q = one('scoope', np.stack([i[1], np.repeat(i[1].mean(0)[None], 13, 0)]), 'dark'); q.flip = PATCHES[-2].flip
        slab('plate', (s * .755, float(S.keel(4.84, .755)) - .001, 4.86), (.20, .008, .30), 'belly', bevel=.003)
        # position light in the side of the intake: a streamlined housing with a window
        c = np.array([s * .795, -.170, 4.70]); ball('navb', c, (.046, .043, .245), 'belly', 14, 8); ball('nav', c + [s * .010, 0, -.005], (.040, .033, .100), 'light_r' if s > 0 else 'light_l', 12, 6)
    tube('strut', [(0, -.050, 4.79), (0, -.10, 4.755), (0, -.46, 4.575), (0, -.60, 4.505)], [.040, .036, .036, .044], 'dark', 8, flat=.38, up=(0, 0, 1))
    for x in (.13, .33): tube('post', [(x, -.074, 4.02), (x, float(S.keel(4.05, x)) + .008, 4.05)], .020, 'dark', 6, flat=.35, up=(0, 0, 1), mirror=True)


# ---------------------------------------------------------------- pylons and launchers (from the wing root outwards: AIM-120, AIM-9, at the tip AIM-120)
XP1, XP2 = 3.05, 3.99
TIP = np.array([4.745, .263 + .010, 8.090]), np.array([4.745, .436 - .004, 10.670])          # middle line of the launcher at the wing tip


def pylon(name, x, layers, chart):
    """layers: (height, front end, rear end, thickness) from the wing downwards"""
    g = np.array([0, .010, .035, .09, .20, .45, .72, .90, 1.]); w = np.array([.06, .40, .70, .94, 1, 1, .86, .45, .06]); R = []
    for y, z0, z1, t in layers: z = z0 + g * (z1 - z0); k = w * t / 2; R.append(np.concatenate([np.stack([x + k, np.full(9, y), z], 1), np.stack([x - k, np.full(9, y), z], 1)[::-1], [[x + k[0], y, z[0]]]]))
    P = np.array(R); h = layers[0][0] - layers[-1][0] + .08; both(name, P, np.stack([P[..., 2], P[..., 1] + np.where(np.arange(19) < 9, 0, h)], -1), chart, split=False, flip=True); W = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 19, 0)]); both(name + '_b', W, W[..., [2, 0]] * .3, 'skin', split=False, flip=True); W = np.stack([P[0], np.repeat(P[0].mean(0)[None], 19, 0)]); both(name + '_t', W, W[..., [2, 0]] * .3, 'skin', split=False)


def launcher(name, a, b, w, h, outer, nose='dark'):
    """missile launcher LAU-129: a long bar from a (front) to b, w wide, h high, with chamfered edges and a blunt front end. Chart 'launch': z along, the way round across; outer: the rail that carries the missile
    is on the outer side (wing tip) or below"""
    L = np.linalg.norm(b - a); d = (b - a) / L; g = np.array([0, .004, .012, .05, .30, .33, 1.0, 1.7, 2.35, L - .10, L - .02, L]); k = np.array([.90, .96, 1, 1, 1, 1, 1, 1, 1, 1, .90, .82]); r = np.array([.70, .86, 1, 1, 1, 1, 1, 1, 1, .96, .74, .60])
    c = np.array([[-1, -.82], [-.80, -1], [.70, -1], [.84, -.80], [.84, -.62], [1, -.62], [1, .62], [.84, .62], [.84, .80], [.70, 1], [-.80, 1], [-1, .82], [-1, -.82]]); c = c if outer else np.stack([c[:, 1], -c[:, 0]], 1); P = np.array([a + d * q + np.stack([c[:, 0] * w / 2 * m, c[:, 1] * h / 2 * n, 0 * c[:, 0]], 1) for q, m, n in zip(g, k if outer else r, r if outer else k)]); s = A.length(P[4]); m = P[:, 5:7].mean(1); c = P.mean((0, 1)); f = np.cross(P[5, 5] - P[4, 5], P[4, 6] - P[4, 5]) @ (m[4] - c) < 0
    both(name, P, np.stack([np.repeat(g[:, None], 13, 1) + (0 if outer else 3.0), np.repeat(s[None], len(g), 0)], -1), 'launch', split=False, flip=bool(f)); e = P[0].mean(0); R = np.array([e + (P[0] - e) * k - d * q for q, k in ((0, .96), (.012, .95), (.030, .84), (.042, .60), (.046, 0))]); both(name + '_n', R, sw(nose, R), 'sw', split=False, flip=not f); fan(name + '_r', P[-1].mean(0), P[-1], 'dark', flip=not f)


def weapons():
    # wing tip: the launcher lies on its side, its rail points outwards
    a, b = TIP; launcher('tipl', a, b, .165, .092, True, 'white'); slab('tipc', (4.625, float(lerp(a[1], b[1], .70)), 10.0), (.10, .050, .95), 'skin', bevel=.02, mirror=True)
    # outer station: a short pylon with a round nose above the launcher
    x = XP2; u = float(S.wing_y(x, 9.7)[1]); pylon('pyl2', x, ((u + .030, 8.96, 10.42, .050), (u - .035, 8.90, 10.40, .060), (u - .150, 9.10, 10.18, .054), (u - .180, 9.16, 10.10, .050)), 'pylon'); tube('pyln', [(x, u - .012, 8.830), (x, u - .010, 8.845), (x, u - .008, 8.90), (x, u - .002, 9.30), (x, u, 9.50)], [.012, .026, .036, .036, .020], 'belly', 10, mirror=True)
    y = u - .180 - .082; launcher('rail2', np.array([x, y, 8.00]), np.array([x, y, 10.70]), .088, .165, False)
    # inner station: a deep pylon with the same launcher
    x = XP1; u = float(S.wing_y(x, 9.4)[1]); pylon('pyl1', x, ((u + .030, 8.38, 10.50, .095), (u - .050, 8.30, 10.48, .115), (u - .230, 8.42, 10.12, .115), (u - .300, 8.52, 9.98, .095)), 'pylon'); [slab('foot', (x, u - .010, z), (.16, .030, .12), 'belly', bevel=.010, mirror=True) for z in (8.62, 9.95)]
    y = u - .300 - .082; launcher('rail1', np.array([x, y, 7.92]), np.array([x, y, 10.62]), .088, .165, False)


HANG = dict(tip=(4.745 + .0825 + .020 + .090, float((TIP[0] + TIP[1])[1] / 2)), p2=(XP2, float(S.wing_y(XP2, 9.7)[1]) - .180 - .165 - .018 - .065), p1=(XP1, float(S.wing_y(XP1, 9.4)[1]) - .300 - .165 - .018 - .090))          # x and height of the middle of the missiles (build_hd.py)


# ---------------------------------------------------------------- outside
WICKS = (2.30, 2.72, 3.12)          # heights of the static dischargers of the rudder


def capsule(name, pts, col, n=12):
    """a round body along the flight direction: (x, y, z, radius)"""
    a = np.radians(np.linspace(90, -270, n + 1)); P = np.array([np.stack([x + r * np.cos(a), y + r * np.sin(a), np.full(n + 1, z)], 1) for x, y, z, r in pts]); outward(one(name, P, col))


def outside():
    # blade antennas: on the back in front of the fin, under the intake
    y = float(A.RIDGE_T(9.36)); blade('ant1', (0, y - .012, 9.300), .245, .165, .100, .120, .026, 'dark'); slab('ant1f', (0, y + .002, 9.375), (.052, .022, .20), 'skin', rot=-12, bevel=.006, taper=((1, .4), 1)); b = lambda z: float(_t['bel'](z)); blade('ant2', (0, b(5.75) + .012, 5.75), .150, .185, .115, .075, .024, 'belly', d=(0, -1, 0)); blade('ant3', (0, b(9.60) + .012, 9.60), .115, .165, .10, .06, .020, 'dark', d=(0, -1, 0))
    # ridge: light, scoops, end of the fairing at its foot, warning antennas beside the brake parachute, light above it
    y = float(A.RIDGE_T(10.26)); capsule('ridgel', [(0, y + .020, 10.205, .002), (0, y + .020, 10.206, .018), (0, y + .022, 10.225, .022), (0, y + .024, 10.330, .022), (0, y + .024, 10.340, .018), (0, y + .024, 10.342, .002)], 'white', 10); slab('ridgelf', (0, y - .002, 10.255), (.024, .030, .100), 'dark', rot=-14, bevel=.004); m = float(A.RIDGE_T(14.05))
    for s in (1, -1):
        capsule('warn', [(s * x, y, z, r) for x, y, z, r in ((.176, 1.385, 13.300, .006), (.178, 1.385, 13.42, .028), (.180, 1.385, 13.55, .050), (.181, 1.384, 13.70, .066), (.180, 1.383, 13.88, .073), (.178, 1.382, 14.05, .073), (.176, 1.381, 14.18, .072), (.176, 1.381, 14.225, .066), (.176, 1.381, 14.258, .050), (.176, 1.381, 14.275, .028), (.176, 1.381, 14.280, .002))], 'skin')
        x = [A.ridge_ring(z, n=61) for z in (11.155, 11.275)]; x = [float(np.interp(-1.26, -q[8:, 1], q[8:, 0])) for q in x]; R = np.array([[(s * (a + d), y, z) for d, y in ((-.004, 1.222), (h, 1.226), (h, 1.294), (-.004, 1.298), (-.004, 1.222))] for a, h, z in ((x[0], -.002, 11.155), (x[1], .026, 11.275))]); outward(one('flap', np.concatenate([[[R[0][:4].mean(0)] * 5], R, [[R[-1][:4].mean(0)] * 5]]), 'skin')); slab('flapd', (s * (x[1] + .008), 1.260, 11.2755), (.024, .060, .004), 'black', bevel=.001); slab('foot', (s * .168, 1.030, 12.60), (.040, .070, .26), 'skin', bevel=.008); slab('footd', (s * .168, 1.030, 12.727), (.030, .054, .012), 'black', bevel=.002); wart2('flat', s, 11.74, 12.24, 1.280, .036, .020)
    slab('chl', (0, m + .008, 14.02), (.050, .030, .15), 'skin', bevel=.008); ball('chl2', (0, m + .034, 14.06), (.020, .024, .026), 'light_w', 8, 5)
    # fin: probe on the leading edge, light and rod on the cap
    y = 3.127; z = float(A.fin_le(y)); tube('finp', [(0, y, z + .06), (0, y, z - .02), (0, y, z - .10), (0, y, z - .115), (0, y, z - .165), (0, y, z - .175)], [.018, .017, .015, .011, .010, .004], 'white', 8); slab('capl', (0, 3.664, 13.81), (.040, .014, .20), 'white', bevel=.003); ball('capl2', (0, 3.690, 13.83), (.020, .046, .034), 'light_w', 8, 5); tube('capr', [(0, 3.660, 13.985), (0, 3.700, 14.005), (0, 3.742, 14.040)], [.009, .005, .003], 'black', 5, up=(0, 0, 1))
    # arrestor hook under the engine
    tube('hook', [(0, b(10.95) - .012, 10.95), (0, b(11.6) - .034, 11.60), (0, b(12.4) - .044, 12.40), (0, b(12.92) - .060, 12.92)], [.030, .028, .026, .022], 'dark', 6, flat=1.5); slab('hookp', (0, b(12.95) - .072, 12.965), (.070, .044, .100), 'metal', rot=-14, bevel=.010); slab('hookb', (0, b(10.92) - .014, 10.90), (.10, .050, .17), 'dark', bevel=.012)
    # small covers over the ends of the flaperon's hinge, drains
    for x in (1.92, 2.90): slab('hinge', (x, float(S.wing_y(x, float(A.hinge(x)))[1]) - .006, float(A.hinge(x)) - .02), (.055, .030, .26), 'belly', bevel=.008, taper=((1, .4), 1), mirror=True)
    tube('drain', [(.36, low_y(8.9, .36) + .01, 8.90), (.36, low_y(8.9, .36) - .055, 8.95)], [.014, .010], 'dark', 6, mirror=True)
    # static dischargers
    def wick(p, l, objs): n = len(PATCHES); tube('wick', [p, np.asarray(p) + [0, -.004, .01 + l]], [.0045, .0028], 'black', 3, mirror=True); PATCHES[n].obj, PATCHES[n + 1].obj = objs
    for x in (3.86, 4.10, 4.34): wick((x, float(np.mean(S.wing_y(x, S.ZT))), S.ZT - .01), .13, ('Body', 'Body'))
    for x in (2.05, 2.30, 2.53): wick((x, float(A.stab_y(x)), float(A.stab_te(x)) - .01), .13, ('StabR', 'StabL'))
    for y in WICKS: tube('wickf', [(0, y, float(A.fin_te(y)) - .01), (0, y - .004, float(A.fin_te(y)) + .13)], [.0045, .0028], 'black', 3, obj='Rudder')


def wart2(name, s, z0, z1, y, w, h):
    """a flat streamlined cover on the side of the ridge"""
    R = []; V = np.linspace(-1, 1, 7)
    for g, q in ((0, .02), (.04, .22), (.12, .50), (.25, .82), (.42, 1), (.58, 1), (.75, .82), (.88, .50), (.96, .22), (1, .02)):
        z = lerp(z0, z1, g); P = A.ridge_ring(z, n=121); r = []
        for v in V: c = y + v * w * q; i = int(np.argmin(np.abs(P[:, 1] - c))); r.append((s * (P[i, 0] + h * q * np.sqrt(1 - v * v) - .003), c, z))
        R.append(r)
    outward(one(name, np.array(R), 'skin'))


def build():
    n = len(PATCHES); canopy(); cockpit(); nose(); gun(); scoops(); weapons(); outside(); return PATCHES[n:]
