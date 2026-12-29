"""Rafale C: canopy, cockpit with pilot, refuelling probe, optronic sensors, antennas, gun, pylons and rails, targeting pod, lights and other small parts."""
import numpy as np
import shape as S
import airframe as A
from shape import K, smooth, lerp, _t, ZD
from kit import bits, crew, geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, cross_x, outward, box
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'skin', 'frame', 'belly', 'lens', 'red', 'pod', 'tip', 'rubber', 'steel', 'bronze', 'teal', 'purple', 'curtain', 'collar', 'burnt']


def top_y(z, x):
    """height of the upper side at a distance x from the centre"""
    P, s, f = S.outline(z); return float(at(P, s, cross_x(P, s, abs(x), 0, f['E'] if 'E' in f else f['W']))[1])


def low_y(z, x):
    """height of the lower side"""
    P, s, f = S.outline(z); i = np.flatnonzero(s >= f['E2' if 'E2' in f else 'W']); d = P[i, 0] - abs(x); k = i[np.flatnonzero(d[:-1] * d[1:] <= 0)]; return float(P[k, 1].min()) if len(k) else float(P[-1, 1])


# ---------------------------------------------------------------- canopy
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


BOW = lambda u: 3.515 + .175 * abs(u) ** 1.7          # frame of the windscreen: leans back towards its foot
BOW2 = lambda u: 5.300 - .330 * abs(u) ** 1.6         # rear frame of the hood: leans forward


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
    U = np.concatenate([-np.linspace(1, 0, 15) ** .85, (np.linspace(0, 1, 15) ** .85)[1:]]); w = .078 + .050 * np.abs(U) ** 2.2
    band('bow', [(BOW(u), u) for u in U], w, -.034, .0055); band('bowr', [(BOW(u) + .008, u) for u in U], .010, -.02, .0070, 'rubber'); band('bowi', [(BOW(u), u) for u in U], w + .020, -.044, -.030, 'black')
    band('bow2', [(BOW2(u), u) for u in U], .112, -.034, .0055); band('bow2r', [(BOW2(u) + .012, u) for u in U], .010, -.02, .0070, 'rubber'); band('bow2i', [(BOW2(u), u) for u in U], .130, -.044, -.030, 'black')
    for s in (1, -1):
        corner('cor1', lambda u: BOW(u) + .038 + .025 * u ** 2.2, s, .230, .300); corner('cor2', lambda u: BOW2(u) - .054, s, -.250, .300); corner('cor3', lambda u: BOW2(u) + .054, s, .150, .200); corner('cor4', lambda u: BOW(u) - .038 - .025 * u ** 2.2, s, -.120, .160)
    zs = np.concatenate([[2.4152, 2.4165, 2.419, 2.4225, 2.427, 2.433, 2.441, 2.452, 2.467, 2.487, 2.515, 2.55, 2.60], np.linspace(2.66, 5.68, 23)])          # rail along the foot of the glass, around its tip
    w = np.minimum(.030, .020 + (zs - 2.41) * .06); band('sill', [(z, .985) for z in zs[::-1]] + [(zs[0], 0)] + [(z, -.985) for z in zs], np.concatenate([w[::-1], [w[0]], w]), -.012, .0040, foot=False)
    for x, y in ((0, -.062), (.205, -.112), (-.205, -.112)): slab('mirror', (x, S.outline(3.56)[0][0, 1] + y, 3.60), (.135, .056, .026), 'black', bevel=.010)


# ---------------------------------------------------------------- cockpit
OY, OZ = .620, -.295          # pilot: up and aft from the layout in kit/crew.py
CONS = K({2.44: .735, 2.8: .765, 4.50: .770, 4.66: .900, 5.0: .955, 6.16: 1.02})          # upper side of the consoles
FLOOR = K({2.44: .70, 2.75: .56, 3.0: .39, 4.42: .39, 4.50: .55, 4.66: .88, 5.0: .940, 6.16: 1.00})


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    Z = [z for z in A.R_COCK if z > S.ZG0] + [4.50, 4.58] + [z for z in A.R_BODY[1:] if z <= 6.02]; R = []
    for z in sorted(Z):
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xc = max(xs - .046, .012); yc = min(float(CONS(z)), ys - .045); xi = min(.215, xc * .6); yf = min(float(FLOOR(z)), yc - .008)
        R.append([(xs, ys, z), (max(xs - .014, .010), ys + .003, z), (max(xs - .032, .008), ys - .014, z), (xc, yc + .025, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R = np.array(R); M = np.array([-1, 1, 1])
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    for z, l, h in ((3.98, .16, .022), (4.18, .18, .028), (4.36, .12, .022)): slab('sw', (.315, float(CONS(z)) + h / 2, z), (.17, h, l), 'black', bevel=.006, mirror=True)          # switches on the consoles
    slab('armrest', (.320, .800, 4.02), (.10, .055, .26), 'black', bevel=.02)
    # glare shield, instrument panel
    H = K({2.46: .775, 2.6: .850, 2.8: .935, 3.0: 1.005, 3.2: 1.055, 3.4: 1.085, 3.50: 1.090, 3.545: 1.085, 3.575: 1.062}); V = np.linspace(-1, 1, 11); R = []
    for z in (2.422, 2.44, 2.46, 2.49, 2.53, 2.6, 2.7, 2.82, 2.98, 3.15, 3.32, 3.44, 3.52, 3.555, 3.575): P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); y = max(min(float(H(z)), P[0, 1] - .035), ys - .012); R.append(np.stack([(xs - min(.022, xs * .4)) * V, ys - .012 + (y - ys + .012) * (1 - np.abs(V) ** 2.8), np.full(11, z)], 1))
    R.append(R[-1] + [0, -.05, .006]); q = one('shield', np.array(R), 'black'); q = one('shieldu', np.array(R)[1:] * [.985, 1, 1] - [0, .010, .004], 'black'); q.flip = True; x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5)
    e = R[-1]; top = lambda a: min(1.050 - .055 * abs(a / .365) ** 2.8, float(np.interp(a, e[:, 0], e[:, 1])) + .035)          # upper edge of the panel: under the shield
    P = np.array([[(.365 * u * (1 - .10 * (1 - v) ** 2), lerp(.745, top(.365 * u), v), lerp(3.640, 3.585, v)) for u in x] for v in y]); q = one('panelr', P - [0, 0, .004], 'black'); q.flip = False; add(Patch('panelF', P, np.stack([np.repeat(x[None] * .365, 5, 0), np.repeat(y[:, None] * .305, 9, 1)], -1), 'panelF', flip=True))
    slab('panelb', (0, .885, 3.565), (.69, .26, .04), 'black'); slab('pedestal', (0, .60, 3.76), (.16, .30, .18), 'console', rot=-10, bevel=.01)
    # head-up display: housing on the shield, one wide glass in a thin frame
    slab('hud', (0, 1.100, 3.40), (.235, .075, .26), 'black', bevel=.02); slab('hudl', (0, 1.137, 3.43), (.17, .012, .15), 'lens', bevel=.004)
    for s in (1, -1): slab('hudp', (s * .126, 1.180, 3.475), (.012, .150, .075), 'black', rot=24, bevel=.004)
    P = np.array([[(x, 1.115 + v * .205, 3.540 - v * .100) for x in (-.120, .120)] for v in (0, 1)]); add(Patch('hudg', P, P[..., :2], 'glass', 'Canopy', 'glass', flip=True)); slab('hudb', (0, 1.319, 3.438), (.250, .008, .012), 'black', bevel=.002)
    # side stick on the right, throttle on the left
    tube('stick', [(.330, .775, 3.800), (.332, .850, 3.805), (.330, .935, 3.780)], [.017, .017, .021], 'black', 6); tube('throttle', [(-.330, .775, 3.82), (-.330, .865, 3.80), (-.325, .885, 3.85)], [.016, .024, .024], 'black', 6)
    crew.seat((0, OY + .02, OZ + .34)); n0 = len(PATCHES); slab('chute', (0, .720, 4.545), (.250, .27, .25), 'seat', rot=14, bevel=.04); slab('chute2', (0, .725, 4.41), (.18, .20, .05), 'cushion', rot=14, bevel=.02)
    for s in (1, -1): tube('sensor', [(s * .135, .60, 4.44), (s * .142, .800, 4.475), (s * .142, .825, 4.455)], [.012, .012, .015], 'dark', 6); slab('side', (s * .195, .12, 4.12), (.022, .24, .42), 'seat', rot=8, bevel=.006)
    slab('red', (.150, .52, 4.40), (.030, .16, .05), 'red', rot=14, bevel=.01); crew.move(n0, (0, OY + .02, OZ + .34)); y, z = OY, OZ
    crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.27, .37 + y, 4.47 + z), (.315, .285 + y, 4.36 + z), (.330, .275 + y, 4.20 + z), (.332, .285 + y, 4.12 + z)], [(-.19, .49 + y, 4.51 + z), (-.27, .37 + y, 4.48 + z), (-.315, .275 + y, 4.38 + z), (-.330, .255 + y, 4.22 + z), (-.330, .260 + y, 4.15 + z)]], [(.331, .290 + y, 4.085 + z), (-.328, .262 + y, 4.115 + z)])
    # shelf behind the seat, black curtain under the rear glass
    slab('deck', (0, .965, 4.98), (.70, .05, .62), 'cockpit', bevel=.02); slab('unit1', (-.14, 1.02, 4.93), (.19, .09, .26), 'black', bevel=.02); slab('unit2', (.15, 1.015, 4.96), (.17, .08, .30), 'dark', bevel=.015); tube('strut', [(-.17, .97, 4.86), (-.15, 1.30, 5.02), (.15, 1.30, 5.02), (.17, .97, 4.86)], .012, 'dark', 6, up=(0, 0, 1))
    R = []; V = np.linspace(-1, 1, 15)
    for i, z in enumerate(np.linspace(5.24, 6.05, 28)):
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); k = float(smooth(5.18, 5.36, z)); c = .006 * (-1) ** i; w = max(xs - .030 + c, .012); h = min((P[0, 1] - ys) * .66, (P[0, 1] - ys) - .035) * k + c; R.append(np.stack([w * np.sin(V * np.pi / 2), ys - .02 + max(h, .004) * np.cos(V * np.pi / 2) ** .8, np.full(15, z)], 1))
    outward(one('curtain', np.array(R), 'curtain'))


# ---------------------------------------------------------------- nose: probe, sensors, antennas
def side(z, y, s=1):
    """point of the nose's side at the height y and the outward direction"""
    P, a, f = S.outline(z); i = np.flatnonzero((a >= f['S']) & (P[:, 0] > .04)); j = i[np.argmin(np.abs(P[i, 1] - y))]; t = float(a[j]); d = at(P, a, t + .01) - at(P, a, t - .01); n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-12); return np.array([P[j, 0] * s, P[j, 1], z]), np.array([n[0] * s, n[1], 0.])


def nose():
    # refuelling probe: fixed, on the right in front of the windscreen
    q = [(.395, .615, 2.72), (.520, .760, 2.520), (.800, 1.010, 2.330), (1.030, 1.205, 2.205), (1.090, 1.250, 2.155), (1.115, 1.264, 2.080), (1.125, 1.265, 1.98), (1.140, 1.262, 1.80)]; tube('probe', q, [.066, .060, .052, .047, .045, .043, .041, .039], 'probe', 14)
    tube('probec', [(1.140, 1.262, 1.805), (1.1405, 1.262, 1.795), (1.143, 1.262, 1.735), (1.1435, 1.262, 1.728)], [.038, .045, .045, .036], 'collar', 14); tube('probet', [(1.143, 1.262, 1.732), (1.144, 1.262, 1.700), (1.145, 1.262, 1.690), (1.146, 1.262, 1.660), (1.147, 1.262, 1.640), (1.147, 1.262, 1.632)], [.034, .034, .040, .038, .024, .008], 'black', 14)
    p, n = side(2.54, .74); slab('probef', (.470, .735, 2.585), (.24, .06, .34), 'skin', rot=14, bevel=.025)
    # two optronic sensors in front of the windscreen
    for x, z, r, w, m in ((.130, 1.840, .078, 'lens', 'bronze'), (-.120, 1.900, .070, 'teal', 'white')):
        y = top_y(z, x); a = np.array([0, .32, -.95]); tube('osfb', [(x, y - .05, z + .02), (x, y + .018, z + .008), (x, y + .030, z + .005)], [r * 1.18, r * 1.14, r * 1.02], 'skin', 16, up=(0, 0, 1)); ball('osf', (x, y + .038, z), (r, r, r), 'frame', 16, 10); c = np.array([x, y + .038, z])
        tube('osfr', [c + a * r * .70, c + a * r * .94, c + a * r * .96], [r * .72, r * .64, r * .52], m, 16, up=(0, 1, 0)); ball('osfw', c + a * r * .24, (r * .78, r * .78, r * .78), w, 14, 9)
        for d in (.10, .20): tube('osft', [(x, y + .015 - d * .10, z + r * .5 + d - .10), (x, y + .035 - d * .33, z + r * .5 + d)], [r * .9 * (1 - d * 2.2), r * .7 * (1 - d * 2.6)], 'skin', 12, up=(0, 1, 0))
    for s in (1, -1):
        p, n = side(2.20, -.085, s); tube('pitot', [p - n * .01, p + n * .010, p + n * .012, p + n * .060 + [0, 0, -.022], p + n * .100 + [0, 0, -.055]], [.040, .038, .022, .016, .006], 'steel', 10, up=(0, 0, 1))          # air data probes
        p, n = side(2.30, -.035, s); a = p - n * .006; t = np.repeat((a + n * .061 + [0, 0, .115])[None], 3, 0); q = one('strake', np.array([[a, a + [0, .011, .10], a + [0, 0, .20]], t, [a, a + [0, -.011, .10], a + [0, 0, .20]]]), 'black'); q.flip = s > 0          # small vane: a flat wedge with a pointed plan
        p, n = side(2.42, -.175, s); tube('temp', [p - n * .01, p + n * .045, p + n * .062 + [0, 0, -.012]], [.018, .013, .012], 'white', 7, up=(0, 0, 1))
        # antenna boxes at the roots of the canards, stub of the canard behind them
        slab('cbox', (s * 1.272, .655, 5.175), (.235, .160, .250), 'black', bevel=.030); slab('cboxf', (s * 1.360, .655, 5.170), (.075, .118, .185), 'dark', bevel=.014)
        x = np.array([1.12, 1.348]); z0, z1 = np.array([5.24, 5.232]), np.array([6.50, 6.465]); g = np.array([0, .004, .02, .06, .14, .28, .45, .62, .78, .9, 1.]); h = .5 * .058 * 1.23 * G.foil(g) + .003 * g; Z = z0 + g[:, None] * (z1 - z0); X = np.repeat(x[None], 11, 0); y = A.CY(X); R = np.concatenate([np.stack([X, y + h[:, None], Z], -1), np.stack([X, y - h[:, None], Z], -1)[::-1]]); q = one('cstub', R * [s, 1, 1], 'skin'); q.flip = s < 0; e = np.concatenate([[R[:11, 1]], [R[11:, 1][::-1]]]); q = one('cstube', e * [s, 1, 1], 'skin'); q.flip = s > 0; tube('cshaft', [(s * 1.30, float(A.CY(1.33)), 5.95), (s * 1.375, float(A.CY(1.375)), 5.95)], .052, 'frame', 12)
    y = lambda z: float(_t['bot'](z)); blade('ant', (0, y(4.27) + .008, 4.27), .20, .165, .110, .070, .022, 'probe', d=(0, -1, 0)); blade('ant2', (0, y(2.62) + .008, 2.62), .060, .10, .06, .03, .014, 'dark', d=(0, -1, 0)); blade('ant3', (0, float(_t['top'](7.02)) - .010, 6.94), .235, .300, .150, .165, .028, 'frame')


def gun():
    """fairing of the 30 mm gun on the outer side of the right air duct, below the strake, with its muzzle"""
    Z = np.array([6.62, 6.78, 6.900, 6.935, 6.945, 6.96, 7.0, 7.1, 7.3, 7.6, 8.0, 8.4]); V = np.linspace(-1, 1, 15); H = K({6.935: 0., 6.945: .034, 6.96: .050, 7.0: .056, 7.3: .052, 7.8: .024, 8.2: .004, 8.4: 0.}); P = np.zeros((len(Z), 15, 3)); U = np.zeros((len(Z), 15, 2))
    for i, z in enumerate(Z):
        q, s, f = S.outline(z)
        for j, v in enumerate(V):
            t = f['Y'] + .205 + v * .110; p = at(q, s, t); d = at(q, s, t + .01) - at(q, s, t - .01); n = np.array([-d[1], d[0]]) / np.linalg.norm(d); e = i in (0, len(Z) - 1) or j in (0, 14); h = float(H(z)) * np.sqrt(max(1 - abs(v) ** 2.2, 0)) if z > 6.94 else -.028 * max(1 - (v / .60) ** 2, 0) * float(smooth(6.62, 6.86, z)); P[i, j] = (*(p + n * (h + (.0025 if not e else -.004))), z); U[i, j] = (z, f['B'] - t)
    g = Patch('gun', P, U, 'gun'); add(g); a, b = P[4, 7], P[3, 7]; c = (a + b) / 2 * [1, 1, 0] + [0, 0, 6.94]; n = (a - b) * [1, 1, 0]; n /= np.linalg.norm(n); c = c + n * .006
    tube('muzzle', [c + [0, 0, -.022], c + [0, 0, .05]], .024, 'black', 12); tube('muzzle2', [c + [0, 0, -.014], c + [0, 0, .05]], .032, 'steel', 12)


# ---------------------------------------------------------------- pylons, launch rails, targeting pod
XP1, XP2 = 2.95, 4.27          # stations under the wing
XM, YM, ZM = 5.548, -.100, 11.05          # missile on the rail at the wing tip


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


def turned(name, pts, col, n=16, sq=1.0):
    """a pod: (z, y, radius) along its axis at x"""
    x0 = pts[0]; a = np.radians(np.linspace(90, -270, n + 1)); P = np.array([np.stack([x0 + r * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** sq, y + r * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** sq, np.full(n + 1, z)], 1) for z, y, r in pts[1]]); outward(one(name, P, col)); return P


def tiprail():
    """launch rail at the wing tip: a deep bar, pointed at both ends, with a paint chart of its own"""
    zs = np.array([10.225, 10.24, 10.30, 10.42, 10.60, 10.85, 11.3, 11.9, 12.45, 12.70, 12.86, 12.96, 13.0]); k = np.array([.10, .28, .52, .78, .94, 1, 1, 1, 1, .92, .74, .50, .16]); c = np.array([[1, .45], [1, -.45], [.90, -.72], [.55, -1], [-.45, -1], [-.85, -.70], [-1, -.35], [-1, .35], [-.85, .70], [-.45, 1], [.55, 1], [.90, .72], [1, .45]])
    x, y = 5.335, -.095; P = np.array([np.stack([x + c[:, 0] * .115 * lerp(q, 1, .15), y - .035 * (1 - q) + c[:, 1] * .122 * q, np.full(13, z)], 1) for z, q in zip(zs, k)]); s = A.length(P[6]); both('tiprail', P, np.stack([P[..., 2], np.repeat(s[None], len(zs), 0)], -1), 'tiprail', split=False)
    for e, fl in ((0, False), (-1, True)): fan('tiprail_e', P[e].mean(0), P[e], 'dark', flip=fl)
    slab('tipjoin', (5.215, -.080, 11.85), (.10, .085, 1.55), 'skin', bevel=.02, mirror=True); slab('tipshoe', (5.458, -.095, 11.15), (.035, .060, 2.05), 'rail', bevel=.012, mirror=True)


def weapons():
    pylon('pyl1', XP1, ((.060, 9.22, 11.98, .100), (-.030, 9.14, 11.98, .105), (-.150, 9.00, 11.88, .108), (-.235, 8.94, 11.72, .104), (-.268, 8.99, 11.60, .076)), 'pylon'); rail(XP1, -.305, 8.55, 11.55, .038, .040)
    pylon('pyl2', XP2, ((-.010, 10.50, 12.00, .084), (-.090, 10.44, 12.00, .088), (-.200, 10.30, 11.92, .090), (-.275, 10.24, 11.78, .086), (-.305, 10.30, 11.66, .066)), 'pylon'); rail(XP2, -.340, 9.45, 12.40, .036, .038)
    tiprail()
    pylon('pyl3', XF3, ((.130, 9.15, 12.15, .115), (-.060, 9.15, 12.12, .125), (-.120, 9.20, 11.98, .125), (-.150, 9.32, 11.72, .085)), 'pylon'); [slab('foot', (XF3, YF + .098, z), (.070, .045, .26), 'dark', bevel=.010, mirror=True) for z in (10.12, 11.42)]          # launcher along the corner between engine bay and wing, its two ejectors
    slab('beaver', (0, -.066, 13.86), (.30, .026, .56), 'burnt', bevel=.010, taper=((1, 1), (.80, .55)))          # plate between the nozzles
    # laser designation pod below the outer corner of the right air intake
    x, y = 1.125, -.715; turned('tal', (x, [(5.36, y, .148), (5.36, y, .168), (5.40, y, .176), (6.2, y, .176), (7.05, y, .176), (7.40, y + .004, .168), (7.62, y + .010, .140), (7.72, y + .014, .100), (7.74, y + .015, .001)]), 'pod', 18); turned('talr', (x, [(5.335, y, .150), (5.36, y, .150)]), 'black', 18); turned('talr2', (x, [(7.10, y, .1775), (7.13, y, .1775)]), 'dark', 18)
    turned('talh', (x, [(4.900, y - .005, .001), (4.902, y - .005, .060), (4.930, y - .004, .100), (4.985, y - .002, .136), (5.06, y, .158), (5.16, y, .168), (5.338, y, .168), (5.338, y, .148)]), 'pod', 18); slab('talw', (x - .020, y + .020, 4.952), (.150, .135, .05), 'black', rot=-38, bevel=.012); slab('tall', (x - .020, y + .026, 4.944), (.118, .105, .045), 'purple', rot=-38, bevel=.010); slab('talw2', (x + .085, y - .045, 4.985), (.07, .07, .05), 'lens', rot=-30, bevel=.012)
    c = np.array([1.045, -.495, 6.35]); block('talp', c, (.105, .26, 1.30), 'skin', 28, mirror=False, bevel=.018, taper=((1, .75), (1, .75))); slab('talf', (x, y - .172, 6.55), (.09, .035, .70), 'pod', bevel=.012)


XF3, YF = 1.250, -.250          # missiles at the lower corners of the body, beside the engine bays


# ---------------------------------------------------------------- outside
def outside():
    # scoop in front of the fin
    Z = np.array([9.965, 9.968, 9.98, 10.01, 10.08, 10.2, 10.35, 10.5, 10.65, 10.78]); w = K({9.965: .078, 9.968: .083, 9.98: .087, 10.08: .090, 10.35: .080, 10.65: .058, 10.78: .040}); h = K({9.965: .098, 9.968: .104, 9.98: .109, 10.08: .114, 10.35: .116, 10.65: .095, 10.78: .060}); a = np.radians(np.linspace(0, 180, 15)); y0 = .990
    ring = lambda z, W, H: np.stack([W * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .7, y0 + H * np.sin(a) ** .7, np.full(15, z)], 1); outward(one('scoop', np.array([ring(z, float(w(z)), float(h(z))) for z in Z]), 'frame')); P = np.array([ring(9.965, .078, .098), ring(9.972, .070, .090), ring(10.03, .068, .088), ring(10.10, .066, .085)]); q = one('scoopi', P, 'dark'); one('scoope', np.stack([P[-1], np.repeat([[0, y0, 10.10]], 15, 0)]), 'dark')
    # comb above the pod of the fin
    z = np.array([13.945, 14.0, 14.09, 14.2, 14.34, 14.5, 14.66, 14.82, 14.96, 15.08, 15.16]); T = K({13.945: 3.268, 14.0: 3.335, 14.09: 3.420, 14.2: 3.505, 14.34: 3.580, 14.5: 3.618, 14.66: 3.606, 14.82: 3.548, 14.96: 3.462, 15.08: 3.372, 15.16: 3.300}); v = np.array([0, .4, .75, .93, 1.]); e = np.sin(np.linspace(.03, .998, 11) * np.pi) ** .5
    P = np.array([np.stack([.017 * e * (1 - k ** 2) + .0005, 3.262 + (T(z) - 3.262) * k, z], 1) for k in v]); q = Patch('comb', P, P[..., [2, 1]] * .3, 'skin'); add(q, q.mirror('skin', 'Body', 'combL')); q.UV = sw('tip', q.P); PATCHES[-1].UV = sw('tip', PATCHES[-1].P); q.chart = PATCHES[-1].chart = 'sw'
    for q in PATCHES[-2:]: c = q.P; g = np.cross(c[1, 5] - c[0, 5], c[0, 6] - c[0, 5]); q.flip = bool(g[0] * np.sign(c[0, 5, 0]) < 0)
    for s in (1, -1): slab('vor', (s * .130, 2.76, 13.86), (.19, .014, .30), 'frame', bevel=.004, taper=((1, 1), (1, .9))); slab('vort', (s * .222, 2.76, 13.88), (.020, .016, .24), 'tip', bevel=.004)
    ball('taill', (0, 3.150, 15.262), (.036, .036, .030), 'light_w', 10, 6); ball('tailb', (0, .86, 14.480), (.030, .030, .020), 'light_w', 8, 5); ball('mawf', (0, 3.148, 13.425), (.046, .050, .036), 'lens', 12, 7)
    # beacons, lights
    ball('beacon', (0, float(_t['top'](9.60)) - .006, 9.60), (.036, .042, .060), 'light_l', 10, 6); y = lambda z, x=0: low_y(z, x); ball('beaconb', (0, y(8.35) + .008, 8.35), (.036, .040, .060), 'light_l', 10, 6)
    for s, c in ((1, 'light_r'), (-1, 'light_l')): ball('navt', (s * 5.335, -.020, 10.62), (.030, .050, .085), c, 10, 6); ball('navi', (s * (S.edge_x(5.75) - .02), float(np.mean(S.edge_y(5.75))) - .004, 5.80), (.016, .022, .055), 'light_w', 8, 5)
    # arrester hook, drain mast, small scoops on the back and the underside
    q = [11.62, 11.9, 12.4, 12.9, 13.15]; k = lambda z: float(_t['bot'](z)) - .034; tube('hook', [(0, k(v) + (.04 if v < 11.8 else 0), v) for v in q], [.030, .028, .026, .025, .025], 'steel', 8); slab('hookh', (0, k(13.22) - .004, 13.24), (.070, .075, .16), 'dark', rot=10, bevel=.02); slab('hookb', (0, k(11.66) + .03, 11.62), (.13, .08, .26), 'belly', bevel=.02)
    for x, z, l in ((.62, 12.62, .15), (.30, 11.25, .15)): slab('duct', (x, top_y(z, x) + .010, z), (.075, .034, l), 'skin', bevel=.005, taper=((1, .25), 1), mirror=True)
    for x, z in ((1.02, 12.95), (.62, 9.05), (.50, 6.15)): slab('ductb', (x, y(z, x) - .010, z), (.090, .036, .16), 'belly', bevel=.005, taper=((1, .25), 1), mirror=True)
    tube('drain', [(.42, y(9.6, .42) + .01, 9.6), (.42, y(9.6, .42) - .07, 9.66)], [.015, .011], 'dark', 6, mirror=True); blade('ant5', (0, y(6.35) + .008, 6.35), .085, .15, .09, .05, .016, 'dark', d=(0, -1, 0)); blade('ant6', (0, y(10.55) + .008, 10.55), .11, .18, .10, .07, .018, 'probe', d=(0, -1, 0))
    # actuators of the elevons below the wing, tracks of the slats under the leading edge
    for x, a, b, r in ((3.785, 10.62, 12.62, .058), (2.02, 10.95, 12.55, .050)): z = np.linspace(a, b, 11); f = (z - a) / (b - a); t = np.sin(np.pi * np.clip(f, .004, .996) ** .8) ** .62; h = np.linspace(-90, 90, 9); yw = np.array([float(S.wing_y(x, min(v, 12.0))[1]) - max(v - 12.0, 0) * -.02 for v in z]); P = np.array([np.stack([x + r * q * np.sin(np.radians(h)), w_ + .02 - (.135 * q + .02) * np.cos(np.radians(h)) ** .8, np.full(9, v)], 1) for v, q, w_ in zip(z, t, yw)]); both('actu', P, sw('belly', P), 'sw', split=False, flip=True)
    for x in (2.42, 2.80, 3.20, 3.58, 3.95, 4.36, 4.74, 5.02): z = float(S.wing_le(x)) + .115; slab('track', (x, float(S.wing_y(x, z)[1]) - .006, z), (.034, .030, .17), 'dark', rot=3, bevel=.006, mirror=True)
    # static dischargers
    for o, xs in (('ElevonO', (4.15, 4.55, 4.92)), ('ElevonI', (2.2,))):
        for x in xs: n = len(PATCHES); z = float(S.wing_te(x)); a, b = S.wing_y(x, z); tube('wick', [(x, (a + b) / 2, z - .01), (x, (a + b) / 2 - .004, z + .12)], [.0045, .0028], 'black', 3, mirror=True); PATCHES[n].obj, PATCHES[n + 1].obj = o + 'R', o + 'L'
    for v in (2.2, 2.6, 2.95): n = len(PATCHES); z = float(A.fin_te(v)); tube('wickf', [(0, v, z - .01), (0, v + .004, z + .12)], [.0045, .0028], 'black', 3); PATCHES[n].obj = 'Rudder'


def build():
    n = len(PATCHES); canopy(); cockpit(); nose(); gun(); weapons(); outside(); return PATCHES[n:]
