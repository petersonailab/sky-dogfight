"""F-14A: canopy, cockpit with two crew, gun, camera pod, missile pallets and pylons, antennas, probes, lights and other small parts."""
import numpy as np
import shape as S
import airframe as A
from shape import K, smooth, lerp, _t, _n
from kit import bits, crew
from kit.geom import PATCHES, Patch, add, both, at, cross_x, outward
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'skin', 'frame', 'belly', 'lens', 'hook', 'red']


def top_y(z, x):
    """height of the upper side at a distance x from the centre"""
    P, s, f = S.outline(z); return float(at(P, s, cross_x(P, s, abs(x), 0, f['E']))[1])


def low_y(z, x):
    """height of the lower side"""
    P, s, f = S.outline(z); i = np.flatnonzero(s >= f['E2']); d = P[i, 0] - abs(x); k = i[np.flatnonzero(d[:-1] * d[1:] <= 0)]; return float(P[k, 1].min()) if len(k) else float(_t['bot'](z))


# ---------------------------------------------------------------- canopy
PANE = (3.345, .435, .152)          # flat pane of the windscreen: an ellipse in the plan view (middle, half length, half width)


def glass(z, u):
    """point of the glass at z; u = -1 left edge, 0 top, 1 right edge"""
    P, s, f = S.outline(z); x, y = at(P, s, abs(u) * f['G']); q = ((z - PANE[0]) / PANE[1]) ** 2 + (x / PANE[2]) ** 2
    if q < 1: y = min(y, lerp(1.0125, 1.430, (z - 2.905) / .870))
    return np.array([x * np.sign(u) if u else 0., y, z])


def normal(z, u):
    e = 4e-3; z = np.clip(z, 2.90, 7.42); a = glass(z, min(u + e, 1)) - glass(z, max(u - e, -1)); b = glass(z + e, u) - glass(z - e, u); n = np.cross(b, a); return n / max(np.linalg.norm(n), 1e-9)


def band(name, path, w, o0, o1, col='frame', n=None):
    """a frame of the canopy: a flat bar along a line on the glass, path = [(z, u), ...]; it reaches from o0 inside to o1 outside; n: its direction"""
    p = np.array([glass(z, u) for z, u in path]); n = np.array([normal(z, u) for z, u in path]) if n is None else n; t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]; n = n - np.sum(n * t, 1)[:, None] * t; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(n, t); h = b * w / 2; P = np.array([p - h + n * o1, p + h + n * o1, p + h + n * o0, p - h + n * o0, p - h + n * o1]).transpose(1, 0, 2)
    c = P[:-1, :-1]; g = np.cross(P[1:, :-1] - c, P[:-1, 1:] - c)[:, 0]; f = bool(np.sum(g * n[:-1]) < 0); e = lambda q: np.repeat(q[:4].mean(0)[None], 5, 0); q = one(name, np.concatenate([[e(P[0])], P, [e(P[-1])]]), col); q.flip = f; return q


def pane_dir(path):
    """direction of the frame round the flat pane: half way between the pane and the curved side glass, the same all along it"""
    d = np.array([[np.sign(x) * .035 * abs(x / PANE[2]), (z - PANE[0]) / PANE[1] * .035] for z, x in path]); flat = np.array([0, .870, -.4175]) / .965; n = np.array([normal(z + e, u_of(z + e, x + c)) for (z, x), (c, e) in zip(path, d)]) + flat; k = np.ones(9) / 9
    n = np.stack([np.convolve(np.pad(n[:, i], 4, 'edge'), k, 'valid') for i in range(3)], 1); return n / np.linalg.norm(n, axis=1)[:, None]


def u_of(z, x):
    P, s, f = S.outline(z); return cross_x(P, s, abs(x), 0, f['G']) / max(f['G'], 1e-6) * np.sign(x)


def canopy():
    Z = [2.892] + A.R_COCK[5:] + [z for z in A.R_HUMP[1:] if z <= S.ZG1]; Z = sorted(set(Z) | {3.33, 3.49, 3.67, 3.84}); U = np.linspace(-1, 1, 23); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    # windscreen: frame of the flat pane, with a straight lower edge
    a = np.radians(np.linspace(-57, 237, 34)); c, s = np.cos(a), np.sin(a); n = 2 / 2.3; x = .150 * np.sign(c) * np.abs(c) ** n; z = 3.345 + .425 * np.sign(s) * np.abs(s) ** n; band('pane', [(zz, u_of(zz, xx)) for zz, xx in zip(z, x)], .050, -.018, .0070, n=pane_dir(list(zip(z, x))))
    x = np.linspace(-x[0], x[0], 7); band('paneb', [(z[0] - .004, u_of(z[0], q)) for q in x * 1.12], .050, -.016, .0066)
    U = np.concatenate([-np.linspace(1, 0, 13) ** .85, (np.linspace(0, 1, 13) ** .85)[1:]])
    f = lambda u: 3.818 + .140 * abs(u) ** 1.8; band('arch', [(f(u), u) for u in U], .078, -.030, .0065); f = lambda u: 3.888 + .140 * abs(u) ** 1.8; band('arch2', [(f(u), u) for u in U], .046, -.020, .0065)
    f = lambda u: 5.505 - .185 * abs(u) ** 1.9; band('bow', [(f(u), u) for u in U], .088, -.028, .0055); band('bow2', [(f(u), u) for u in U], .120, -.034, -.012, 'black')
    for s in (1, -1): slab('mirror', (s * .13, top_y(4.0, 0) - .085, 4.03), (.13, .055, .028), 'black', bevel=.01)
    slab('mirrorm', (0, top_y(4.0, 0) - .052, 4.03), (.13, .055, .028), 'black', bevel=.01)


# ---------------------------------------------------------------- cockpit
CREW = ((.60, .045), (.585, 1.655))           # pilot and radar intercept officer: up and aft from the layout in kit/crew.py


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    Z = [z for z in A.R_COCK if z >= 2.97] + [z for z in A.R_HUMP[1:] if z <= 7.40]; R = []
    for z in Z:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); w = smooth(3.0, 3.55, z); back = smooth(6.62, 6.80, z); xc = max(xs - .045, .02); yc = lerp(min(ys - .05, lerp(ys - .05, .74, w)), ys - .07, back); xi = min(.21, xc * .6); yf = min(lerp(lerp(yc - .02, .36, smooth(3.35, 3.7, z)), yc - .01, back), yc - .01)
        R.append([(xs, ys, z), (xs - .013, ys + .004, z), (max(xs - .032, .015), ys - .014, z), (xc, yc + .03, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R = np.array(R); M = np.array([-1, 1, 1])
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    # glare shields and instrument panels of both places
    Z = np.array([2.99, 3.06, 3.16, 3.3, 3.44, 3.56, 3.63, 3.66]); V = np.linspace(-1, 1, 11); R = []
    for z in Z:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); h = K({2.99: ys - .012, 3.2: .965, 3.4: 1.045, 3.56: 1.095, 3.63: 1.100, 3.66: 1.085})(z); R.append(np.stack([(xs - .022) * V, ys - .012 + (h - ys + .012) * (1 - np.abs(V) ** 2.8), np.full(11, z)], 1))
    R.append(R[-1] + [0, -.05, .015]); one('shield', np.array(R), 'black')
    x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5)
    for n, w, y0, y1, z0, z1 in (('panelF', .36, .50, 1.06, 3.80, 3.65), ('panelR', .40, .56, 1.10, 5.40, 5.30)):
        P = np.array([[(w * u * (1 - .16 * (1 - v) ** 2), lerp(y0, y1 - .06 * abs(u) ** 2.8, v), lerp(z0, z1, v)) for u in x] for v in y]); add(Patch(n, P, np.stack([np.repeat(x[None] * w, 5, 0), np.repeat(y[:, None] * (y1 - y0), 9, 1)], -1), n, flip=True))
    slab('pedestal', (0, .60, 3.95), (.17, .26, .26), 'console', rot=-18); slab('visorF', (0, 1.105, 3.60), (.26, .045, .16), 'black', bevel=.015)
    slab('visorR', (0, 1.10, 5.24), (.70, .085, .16), 'black', bevel=.03); slab('visorR2', (0, 1.145, 5.22), (.34, .06, .20), 'black', bevel=.02); slab('wallR', (0, .78, 5.24), (.82, .60, .06), 'cockpit', bevel=.02); slab('tid', (0, 1.02, 5.38), (.26, .24, .12), 'black', rot=-14, bevel=.02)
    # stick and throttles, hand control of the rear place
    tube('stick', [(0, .60, 3.98), (0, .78, 4.00), (0, .855, 3.975)], [.014, .015, .018], 'black', 6); tube('throttle', [(-.33, .72, 4.00), (-.33, .83, 3.985), (-.32, .84, 4.04)], [.014, .022, .020], 'black', 6); tube('handR', [(0, .66, 5.62), (0, .80, 5.60)], [.020, .024], 'black', 6)
    for o in CREW:
        crew.seat((0, o[0], o[1] + .27)); n0 = len(PATCHES)
        for s in (1, -1): tube('curtain', [(s * .030, .775, 4.40), (s * .034, .835, 4.375), (s * .088, .840, 4.375), (s * .094, .775, 4.40)], .010, 'yellow', 5, up=(0, 0, 1)); slab('side', (s * .185, .10, 4.10), (.02, .22, .40), 'seat', rot=8, bevel=.006)
        crew.move(n0, (0, o[0], o[1] + .27))
    y, z = CREW[0]; crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.255, .37 + y, 4.47 + z), (.25, .25 + y, 4.36 + z), (.14, .235 + y, 4.10 + z), (.03, .24 + y, 3.98 + z)], [(-.19, .49 + y, 4.51 + z), (-.27, .37 + y, 4.48 + z), (-.31, .25 + y, 4.38 + z), (-.325, .23 + y, 4.16 + z), (-.325, .245 + y, 4.03 + z)]], [(.012, .25 + y, 3.94 + z), (-.322, .25 + y, 3.99 + z)])
    y, z = CREW[1]; crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.265, .37 + y, 4.47 + z), (.275, .25 + y, 4.36 + z), (.24, .24 + y, 4.16 + z), (.20, .26 + y, 4.06 + z)], [(-.19, .49 + y, 4.51 + z), (-.265, .37 + y, 4.47 + z), (-.26, .25 + y, 4.36 + z), (-.14, .24 + y, 4.12 + z), (-.03, .25 + y, 3.99 + z)]], [(.19, .265 + y, 4.02 + z), (-.012, .255 + y, 3.95 + z)])
    # shelf behind the rear seat
    slab('shelf', (0, .985, 7.02), (.50, .07, .46), 'cockpit', bevel=.02); slab('unit1', (-.10, 1.06, 6.92), (.18, .10, .18), 'black', bevel=.02); slab('unit2', (.13, 1.045, 7.0), (.16, .08, .24), 'dark', bevel=.015); tube('strut', [(-.15, 1.0, 6.74), (-.13, 1.30, 6.84), (.13, 1.30, 6.84), (.15, 1.0, 6.74)], .012, 'dark', 6, up=(0, 0, 1))


# ---------------------------------------------------------------- outside
def side(z, y, s=1):
    """point of the nose's side at the height y, the outward direction and the arc length"""
    P, a, f = S.outline(z); i = np.flatnonzero(a >= f['H'] * .6); j = i[np.argmin(np.abs(P[i, 1] - y) + (P[i, 0] < .1))]; t = float(a[j]); d = at(P, a, t + .01) - at(P, a, t - .01); n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-12); return np.array([P[j, 0] * s, P[j, 1], z]), np.array([n[0] * s, n[1], 0.]), t


def nose():
    tube('probe', [(0, 0, .035), (0, 0, 0), (0, 0, -.035), (0, -.001, -.10), (0, -.003, -.28), (0, -.004, -.40), (0, -.004, -.42)], [.036, .027, .0195, .0135, .0105, .0085, .004], 'probe', 10)
    for s in (1, -1):
        p, n, _ = side(2.64, .17, s); q = p + n * .012; tube('alpha', [p - n * .01, p + n * .02, p + n * .06 + [0, 0, .008], p + n * .115 + [0, 0, .016]], [.030, .026, .013, .005], 'probe', 8, up=(0, 0, 1))
        p, n, _ = side(4.02, .13, s); q = p + n * .070; tube('pitot', [p - n * .01, p + n * .045 + [0, 0, -.015], q + [0, 0, -.06], q + n * .004 + [0, 0, -.17], q + n * .006 + [0, 0, -.30]], [.018, .016, .014, .012, .008], 'dark', 7)
    # pod below the nose with the television camera
    Z = np.array([1.755, 1.756, 1.763, 1.782, 1.815, 1.87, 1.96, 2.10, 2.30, 2.60, 2.81, 3.05, 3.25, 3.42, 3.53, 3.57]); r = np.array([.0, .034, .062, .084, .101, .114, .124, .131, .134, .134, .130, .115, .092, .060, .030, .0]); y = np.interp(Z, [1.75, 2.1, 2.7, 3.57], [-.598, -.617, -.617, -.590]); a = np.radians(np.linspace(90, -270, 19))
    P = np.array([np.stack([.95 * k * np.cos(a), v + k * np.sin(a), np.full(19, z)], 1) for z, k, v in zip(Z, r, y)]); l = np.concatenate([[0], np.cumsum(np.hypot(np.diff(Z), np.diff(r)))]); outward(add(Patch('chin', P, np.stack([np.repeat(l[:, None], 19, 1), np.repeat(-np.radians(np.linspace(-180, 180, 19))[None] * .13, len(Z), 0)], -1), 'chin')))
    slab('chin2', (0, -.752, 2.42), (.085, .05, .34), 'dark', bevel=.02, taper=((.5, .5), (.8, .6)))


GUN = (-.305, .165)          # height of the gun's axis on the left side, half height of the patch


def gun():
    """fairing of the 20 mm gun on the left side with the blast trough in front of its muzzle; replaces a piece of the nose"""
    Z = np.array([2.275, 2.33, 2.40, 2.48, 2.57, 2.67, 2.77, 2.84, 2.868, 2.878, 2.888, 2.90, 2.93, 2.99, 3.07, 3.16, 3.26, 3.36, 3.45, 3.53, 3.60]); V = np.linspace(-1, 1, 17); P = np.zeros((len(Z), 17, 3)); U = np.zeros((len(Z), 17, 2)); W = K({2.8: .100, 2.95: .105, 3.2: .125, 3.45: .100, 3.6: .07}); H = K({2.878: .006, 2.888: .058, 2.93: .066, 3.0: .067, 3.16: .058, 3.3: .037, 3.45: .013, 3.56: 0.})
    for i, z in enumerate(Z):
        q, s, f = S.outline(z); t0 = side(z, GUN[0])[2]
        for j, v in enumerate(V):
            t = t0 + v * GUN[1]; e = i in (0, len(Z) - 1) or j in (0, 16); p = at(q, s, t); d = at(q, s, t + .01) - at(q, s, t - .01); n = np.array([-d[1], d[0]]) / np.linalg.norm(d); r = v * GUN[1] / W(z); h = H(z) * np.sqrt(max(1 - min(abs(r), 1) ** 2.2, 0)) if z > 2.877 else -.046 * max(1 - (r / .74) ** 2, 0) ** .8 * smooth(2.30, 2.60, z)
            p = p + n * (h + (.003 if not e else -.004)); P[i, j] = (-p[0], p[1], z); U[i, j] = (z, A.c_front(z, f, t))
    add(Patch('gun', P, U, 'front_L', flip=True)); c, n, _ = side(2.88, GUN[0], -1)
    tube('muzzle', [c + n * .002 + [0, 0, -.010], c + n * .002 + [0, 0, .05]], .049, 'black', 12); tube('muzzle2', [c + n * .002 + [0, 0, -.004], c + n * .002 + [0, 0, .05]], .058, 'metal', 14)
    # the piece of the nose behind it goes away
    f = next(p for p in PATCHES if p.name == 'front_L'); m = np.zeros((f.P.shape[0] - 1, f.P.shape[1] - 1), bool)
    for i in range(m.shape[0]):
        for j in range(m.shape[1]): q = f.P[[i, i + 1, i + 1, i], [j, j, j + 1, j + 1]]; m[i, j] = all(Z[0] + .01 < p[2] < Z[-1] - .01 and abs(S.near(*S.outline(p[2])[:2], (-p[0], p[1])) - side(p[2], GUN[0])[2]) < GUN[1] - .006 for p in q) if 2 < q[0, 2] < 4 and q[0, 1] < .1 else False
    f.skip = m


PALLET, YG = .345, 2.52           # distance of the missile pallets under the belly and of the glove pylons from the centre


def weapons():
    # pallets for the four Phoenix missiles in the tunnel
    for n, x, zs, yb in (('palF', PALLET, (6.62, 6.75, 7.0, 7.35, 9.9, 10.32, 10.46), -.648), ('palR', PALLET, (11.02, 11.12, 11.3, 11.55, 14.2, 14.72, 14.86), -.602)):
        w = np.array([.02, .07, .115, .135, .135, .115, .02]); R = []
        for z, k in zip(zs, w):
            b = float(_t['bot'](z)); q = (z - zs[0]) / (zs[3] - zs[0]); e = smooth(0, 1, min(q, 1)) * (1 - smooth(zs[4], zs[6], z) * .75); y = b + .02 + (yb - b - .02) * e; c = min(.03, k * .5, max(b + .03 - y, .002) * .5); R.append([(x - k, b + .05, z), (x - k, y + c, z), (x - k + c, y, z), (x + k - c, y, z), (x + k, y + c, z), (x + k, b + .05, z)])
        P = np.array(R); both(n, P, sw('belly', P), 'sw', split=False, flip=True)
        for k in (.30, .66):          # sway braces
            z = lerp(zs[0], zs[-1], k); slab('brace', (x, yb - .012, z), (.21, .05, .10), 'dark', bevel=.012, mirror=True)
    # pylons under the glove: missile rails below and on the outer shoulder
    R = []
    for y, z0, z1, t in ((.34, 9.02, 11.10, .125), (.18, 8.78, 11.08, .130), (0, 8.50, 11.02, .130), (-.14, 8.30, 10.96, .120), (-.20, 8.24, 10.90, .100)):
        g = np.array([0, .012, .05, .12, .25, .5, .75, .92, 1.]); w = np.array([.03, .34, .66, .90, 1, 1, .85, .40, .05]) * t / 2; z = z0 + g * (z1 - z0); R.append(np.concatenate([np.stack([YG + w, np.full(9, y), z], 1), np.stack([YG - w, np.full(9, y), z], 1)[::-1], [[YG + w[0], y, z[0]]]]))
    P = np.array(R); both('pylon', P, np.stack([P[..., 2], P[..., 1] + np.where(np.arange(19) < 9, 0, .62)], -1), 'pylon', split=False, flip=True); W = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 19, 0)]); both('pylon_b', W, W[..., [2, 0]] * .3, 'dark', split=False, flip=True)
    zs = np.array([8.10, 8.13, 8.22, 8.36, 9.4, 10.5, 10.64, 10.68]); w = np.array([.004, .016, .028, .037, .037, .037, .030, .010]); h = np.array([.004, .015, .028, .036, .036, .036, .030, .010]); c = np.array([[-1, -.75], [-.75, -1], [.75, -1], [1, -.75], [1, .75], [.75, 1], [-.75, 1], [-1, .75], [-1, -.75]])
    for n, x, y in (('lau', YG, -.225), ('lau2', YG + .36, .085)): P = np.array([np.stack([x + c[:, 0] * a, y + c[:, 1] * b, np.full(9, z)], 1) for z, a, b in zip(zs, w, h)]); both(n, P, sw('rail', P), 'sw', split=False, flip=True)
    for z in (8.95, 10.05): slab('arm', (YG + .18, .105, z), (.34, .050, .30), 'belly', bevel=.012, taper=((1, .5), (1, .5)), mirror=True)


def outside():
    # raised beads on the plate over the wing, each with a teardrop at its front end
    for n, x0, x1, z0, z1 in (('beadi', .985, 1.02, 11.22, 13.62), ('beado', 2.07, 2.10, 10.38, 12.62)):
        g = np.array([0, .008, .03, .065, .11, .16, .4, .75, .96, 1.]); r = np.array([.002, .018, .034, .036, .024, .015, .015, .015, .012, .002]); q = [(lerp(x0, x1, k), top_y(lerp(z0, z1, k), lerp(x0, x1, k)) + .25 * w, lerp(z0, z1, k)) for k, w in zip(g, r)]; tube(n, q, r, 'skin', 8, mirror=True)
    # arrester hook below the beaver tail
    y = lambda z: float(_t['bot'](z)); tube('hook', [(0, y(16.75) - .02, 16.75), (0, y(17.0) - .045, 17.0), (0, y(18.0) - .055, 18.0), (0, y(18.8) - .045, 18.86)], [.030, .032, .028, .026], 'hook', 8); slab('shoe', (0, y(18.9) - .035, 18.93), (.13, .10, .11), 'metal', rot=-14, bevel=.025); slab('hinge', (0, y(16.85) - .01, 16.80), (.16, .08, .30), 'belly', bevel=.02)
    tube('dump', [(0, -.232, 19.03), (0, -.232, 19.15)], .030, 'dark', 8); ball('taillight', (.075, -.225, 19.062), (.024, .020, .020), 'light_w', 8, 5)
    # antennas
    blade('ant1', (0, top_y(8.45, 0) - .012, 8.45), .085, .30, .19, .09, .030, 'skin'); blade('ant2', (0, top_y(10.55, 0) - .012, 10.55), .17, .23, .12, .10, .024, 'dark'); blade('ant3', (0, y(4.35) + .008, 4.35), .16, .24, .13, .09, .022, 'dark', d=(0, -1, 0)); blade('ant4', (.0, y(5.75) + .008, 5.75), .09, .15, .09, .05, .016, 'dark', d=(0, -1, 0)); blade('ant5', (0, y(10.62) + .008, 10.62), .13, .20, .11, .08, .020, 'dark', d=(0, -1, 0))
    # lights: wing glove, wing tips, fins, red beacon
    for s, c in ((1, 'light_r'), (-1, 'light_l')): ball('lightg', (s * 1.778, .452, 6.16), (.018, .015, .06), c, 8, 5)
    z = 13.05; u, l = A.wing_skin(9.33, z)
    for s, c, o in ((1, 'light_r', 'WingR'), (-1, 'light_l', 'WingL')):
        n0 = len(PATCHES); ball('lightw', (s * 9.375, (u + l) / 2, z), (.040, .017, .11), c, 8, 5)
        for p in PATCHES[n0:]: p.obj = o
    ball('beacon', (0, y(6.9) - .004, 6.9), (.045, .045, .06), 'red', 10, 5); ball('formf', (float(S._hf(9.6)) * .0, top_y(9.55, 0) + .002, 9.55), (.040, .030, .055), 'red', 10, 5)
    # small scoops on the nacelles, static dischargers
    for x, z in ((1.30, 12.55), (1.62, 14.9)): n0 = len(PATCHES); slab('scoop', (x, low_y(z, x) - .012, z), (.09, .055, .20), 'belly', bevel=.006, taper=(1, (.8, .3)), mirror=True)
    for q in (7.4, 7.9, 8.4): z = float(S.wing_te(q)); a, b = A.wing_skin(q, z); one_side = len(PATCHES); tube('wick', [(q, (a + b) / 2, z - .01), (q, (a + b) / 2 - .004, z + .13)], [.0045, .0028], 'black', 3, mirror=True); PATCHES[one_side].obj, PATCHES[one_side + 1].obj = 'WingR', 'WingL'
    for q in (4.0, 4.4): z = float(A.stab_te(q)); one_side = len(PATCHES); tube('wicks', [(q, A.stab_y(q), z - .01), (q, A.stab_y(q) - .004, z + .13)], [.0045, .0028], 'black', 3, mirror=True); PATCHES[one_side].obj, PATCHES[one_side + 1].obj = 'StabR', 'StabL'


def build():
    n = len(PATCHES); canopy(); cockpit(); nose(); gun(); weapons(); outside(); return PATCHES[n:]
