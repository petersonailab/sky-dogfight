"""F-4E: windscreen and canopies, cockpit with two crew, gun fairing, probes, antennas, scoops, pylons and launch rails, hook, lights and other small parts."""
import numpy as np
import shape as S
import airframe as A
from shape import K, smooth, lerp, _t
from kit import bits, crew, geom as G
from kit.geom import PATCHES, Patch, add, both, at, cross_x, outward, box
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'dgreen', 'mgreen', 'tan', 'under', 'lens', 'hook', 'red', 'tip', 'rubber', 'steel', 'olive']


def top_y(z, x):
    """height of the upper side at a distance x from the centre"""
    P, s, f = S.outline(z); return float(at(P, s, cross_x(P, s, abs(x), 0, f['E']))[1])


def low_y(z, x):
    """height of the lower side"""
    P, s, f = S.outline(z); i = np.flatnonzero(s >= f['E']); d = P[i, 0] - abs(x); k = i[np.flatnonzero(d[:-1] * d[1:] <= 0)]; return float(P[k, 1].min()) if len(k) else float(_t['bot'](z))


# ---------------------------------------------------------------- windscreen and canopies
def glass(z, u):
    """point of the glass at z; u = -1 left edge, 0 top, 1 right edge"""
    P, s, f = S.outline(float(z)); x, y = at(P, s, abs(u) * f['G']); return np.array([x * np.sign(u) if u else 0., y, z])


def normal(z, u):
    e = 4e-3; z = np.clip(z, 3.165, 6.725); a = glass(z, min(u + e, 1)) - glass(z, max(u - e, -1)); b = glass(z + e, u) - glass(z - e, u); n = np.cross(b, a); return n / max(np.linalg.norm(n), 1e-9)


def frame(name, Z, U, col, out=.007, inn=-.030):
    """part of a frame lying on the glass over the places (Z, U): outer side with its edges, inner side"""
    Z, U = (np.asarray(q, float) for q in (Z, U)); m, n = Z.shape; g = np.array([[glass(Z[i, j], U[i, j]) for j in range(n)] for i in range(m)]); k = np.array([[normal(Z[i, j], U[i, j]) for j in range(n)] for i in range(m)]); O, I = g + k * out, g + k * inn
    P = np.zeros((m + 2, n + 2, 3)); P[1:-1, 1:-1] = O; P[0, 1:-1], P[-1, 1:-1], P[1:-1, 0], P[1:-1, -1] = I[0], I[-1], I[:, 0], I[:, -1]; P[0, 0], P[0, -1], P[-1, 0], P[-1, -1] = I[0, 0], I[0, -1], I[-1, 0], I[-1, -1]
    c = P[1:-2, 1:-2]; w = np.cross(P[2:-1, 1:-2] - c, P[1:-2, 2:-1] - c); one(name, P, col, bool(np.sum(w * k[:-1, :-1]) < 0)); c = I[:-1, :-1]; w = np.cross(I[1:, :-1] - c, I[:-1, 1:] - c); one(name + 'i', I, 'black', bool(np.sum(w * k[:-1, :-1]) > 0))


def arch(name, z0, z1, U, col, n=3, **k): U = np.asarray(U, float); t = np.linspace(0, 1, n); frame(name, np.array([[lerp(z0(abs(u)), z1(abs(u)), v) for u in U] for v in t]), np.repeat(U[None], n, 0), col, **k)
def sill(name, za, zb, u0, col, m=8, u1=1.0, **k):
    """lower edge of a canopy on both sides, the ends follow the arches"""
    for s in (1, -1): v = np.array([u0, (u0 + u1) / 2, u1]); frame(name, np.array([[lerp(za(q), zb(q), t) for q in v] for t in np.linspace(0, 1, m)]), np.repeat(v[None] * s, m, 0), col, **k)


WS1, WS2 = (lambda u: 3.985 + .19 * u ** 2.2), (lambda u: 4.035 + .20 * u ** 2.2)                    # rear frame of the windscreen
F1, F2 = (lambda u: 4.045 + .20 * u ** 2.2), (lambda u: 4.150 + .125 * u ** 2.2)                    # front canopy: front frame
F3, F4 = (lambda u: 5.27 - .13 * u ** 2), (lambda u: 5.385 - .14 * u ** 2)                          # its rear frame
M1, M2 = (lambda u: 5.395 - .14 * u ** 2), (lambda u: 5.545 + .10 * u ** 2)                         # fixed part between the canopies
B1, B2 = (lambda u: 5.555 + .10 * u ** 2), (lambda u: 5.612 + .10 * u ** 2)                         # rear canopy: front frame


def canopy():
    Z = [3.1505, 3.155] + A.R_COCK[7:] + [z for z in A.R_HUMP[1:] if z < S.ZG1]; U = np.linspace(-1, 1, 25); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    U = np.concatenate([-np.linspace(1, 0, 13) ** .85, (np.linspace(0, 1, 13) ** .85)[1:]])
    arch('ws', WS1, WS2, U, 'mgreen', 2, out=.009); arch('fa', F1, F2, U, 'dgreen'); arch('fb', F3, F4, U, 'dgreen'); arch('ra', B1, B2, U, 'tan', 2)
    # windscreen: posts between the flat front pane and the side panes, frame along the foot
    def at_x(z, x): P, s, f = S.outline(float(z)); return float(np.interp(x, P[s <= f['G'] + 1e-9, 0], s[s <= f['G'] + 1e-9]) / f['G'])
    z = np.linspace(3.235, 4.0, 9); c = np.interp(z, [3.235, 3.5, 3.92, 4.0], [.118, .128, .146, .150])
    for s in (1, -1): frame('post', np.stack([z, z]), np.array([[at_x(q, x + d) * s for q, x in zip(z, c)] for d in (-.016, .016)]), 'mgreen')
    z = np.array([3.172, 3.182, 3.196, 3.22, 3.27, 3.34, 3.42, 3.6, 3.8, 4.0, 4.17])
    for s in (1, -1): k = np.array([.034 / max(S.outline(float(q))[2]['G'], .05) for q in z]); frame('wsf', np.stack([z, z, z]), np.stack([(1 - np.clip(k, 0, .6)) * s, (1 - np.clip(k, 0, .6) / 2) * s, np.full(len(z), 1. * s)]), 'mgreen', out=.005)
    sill('fs', F1, F4, .868, 'dgreen', 10); sill('rs', B1, lambda u: 6.545, .868, 'tan', 9)
    # fixed part: roof, side windows with a frame round them
    v = np.linspace(-.46, .46, 9); arch('mid', M1, M2, v, 'tan', 3); sill('ms', M1, M2, .90, 'tan', 3)
    for s in (1, -1): t = np.linspace(.46, .90, 5); [frame('mw', np.array([[f(q) + d for q in t] for d in (0, w)]), np.repeat(t[None] * s, 2, 0), 'tan') for f, w in ((M1, .030), (M2, -.030))]
    # names of the crew below the canopies, mirrors, latches
    for z0, z1, y in ((4.52, 5.06, 0), (5.92, 6.42, 0)):
        for s in (1, -1): t = np.linspace(z0, z1, 6); frame('name', np.array([t, t]), np.array([np.full(6, .905 * s), np.full(6, .965 * s)]), 'white', out=.0085, inn=.002)
    for x, y in ((0, -.062), (.205, -.118), (-.205, -.118)): slab('mirror', (x, S.outline(4.16)[0][0, 1] + y, 4.200), (.130, .052, .024), 'black', bevel=.010)
    for z in (5.18, 6.60): slab('canlock', (0, S.outline(z)[0][0, 1] - .045, z), (.07, .04, .06), 'black', bevel=.01)


# ---------------------------------------------------------------- cockpit
CREW = ((.720, .325), (.810, 1.720))            # pilot and weapon systems officer: up and aft from the layout in kit/crew.py
CONS = K({3.24: .88, 3.6: .84, 4.2: .86, 5.0: .93, 5.25: 1.02, 5.5: 1.08, 6.3: 1.16, 6.55: 1.28, 6.70: 1.5})          # upper side of the consoles
FLOOR = K({3.24: .84, 3.55: .70, 3.8: .50, 5.1: .50, 5.2: .64, 6.35: .64, 6.5: 1.0, 6.70: 1.45})


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    Z = [z for z in A.R_COCK if z >= 3.24] + [z for z in A.R_HUMP[1:] if z <= 6.695]; R = []
    for z in sorted(Z):
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xc = max(xs - .030, .015); yc = min(float(CONS(z)), ys - .055); xi = min(.205, xc * .6); yf = min(float(FLOOR(z)), yc - .01)
        R.append([(xs, ys, z), (max(xs - .014, .012), ys + .004, z), (max(xs - .034, .010), ys - .014, z), (xc, yc + .03, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R = np.array(R); M = np.array([-1, 1, 1])
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    for z, l, h in ((4.18, .20, .030), (4.42, .22, .022), (4.67, .20, .030), (4.90, .18, .022), (5.80, .18, .026), (6.02, .20, .022), (6.26, .20, .030)): slab('sw', (.280, float(CONS(z)) + h / 2, z), (.13, h, l), 'black', bevel=.006, mirror=True)          # boxes with switches
    # glare shield in front of the pilot, instrument panels of both places
    Z = np.array([3.30, 3.38, 3.50, 3.64, 3.78, 3.90, 3.99, 4.03, 4.06]); V = np.linspace(-1, 1, 11); R = []
    for z in Z:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); h = K({3.30: ys - .012, 3.50: .985, 3.64: 1.055, 3.80: 1.115, 3.94: 1.145, 4.03: 1.140, 4.06: 1.115})(z); R.append(np.stack([(xs - .020) * V, ys - .014 + (h - ys + .014) * (1 - np.abs(V) ** 2.8), np.full(11, z)], 1))
    R.append(R[-1] + [0, -.05, .008]); one('shield', np.array(R), 'black'); x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5)
    for n, w, y0, y1, z0, z1 in (('panelF', .315, .800, 1.095, 4.07, 4.03), ('panelR', .345, 1.070, 1.420, 5.60, 5.55)):
        P = np.array([[(w * u * (1 - .10 * (1 - v) ** 2), lerp(y0, y1 - .05 * abs(u) ** 2.8, v), lerp(z0, z1, v)) for u in x] for v in y]); add(Patch(n, P, np.stack([np.repeat(x[None] * w, 5, 0), np.repeat(y[:, None] * (y1 - y0), 9, 1)], -1), n, flip=True))
    slab('panelb', (0, .93, 4.005), (.60, .24, .04), 'black'); slab('panelc', (0, 1.235, 5.520), (.66, .32, .05), 'black'); slab('pedestal', (0, .66, 4.15), (.15, .34, .18), 'console', rot=-10); slab('pedestalR', (0, .92, 5.66), (.15, .28, .15), 'console', rot=-10); slab('wallR', (0, .90, 5.30), (.66, .78, .05), 'cockpit', bevel=.02)
    slab('coam', (0, 1.445, 5.47), (.66, .07, .26), 'black', bevel=.030); slab('scope', (0, 1.360, 5.60), (.17, .15, .10), 'dark', bevel=.030); slab('scopeF', (0, 1.045, 4.075), (.155, .13, .05), 'dark', bevel=.028)
    # gun sight: housing, posts, glass
    slab('hud', (0, 1.150, 3.86), (.17, .07, .24), 'black', bevel=.02); slab('hudl', (0, 1.186, 3.86), (.10, .02, .10), 'lens', bevel=.008)
    for s in (1, -1): slab('hudp', (s * .064, 1.205, 3.93), (.009, .10, .05), 'black', rot=30, bevel=.003)
    P = np.array([[(x, 1.180 + v * .120, 3.985 - v * .075) for x in (-.060, .060)] for v in (0, 1)]); add(Patch('hudg', P, P[..., :2], 'glass', 'Canopy', 'glass', flip=True))
    # sticks, throttles
    tube('stick', [(0, .74, 4.34), (0, .86, 4.355), (0, .965, 4.325)], [.014, .016, .020], 'black', 6); tube('stickR', [(0, .92, 5.80), (0, 1.02, 5.81), (0, 1.115, 5.785)], [.013, .015, .018], 'black', 6)
    for q, y in ((4.35, .90), (5.86, 1.13)): tube('throttle', [(-.285, y - .02, q), (-.285, y + .075, q - .015), (-.275, y + .09, q + .035)], [.016, .024, .022], 'black', 6)
    for i, o in enumerate(CREW):
        crew.seat((0, o[0] + .02, o[1] + .34)); n0 = len(PATCHES)
        slab('chute', (0, .805, 4.540), (.27, .17, .25), 'olive', rot=14, bevel=.04); tube('drum', [(-.110, .880, 4.555), (.110, .880, 4.555)], .056, 'seat', 10, up=(0, 0, 1))          # parachute pack, drogues
        for s in (1, -1): tube('curtain', [(s * .025, .865, 4.42), (s * .030, .905, 4.385), (s * .085, .905, 4.385), (s * .090, .865, 4.42)], .009, 'yellow', 6, up=(0, 0, 1)); slab('side', (s * .190, .12, 4.12), (.022, .22, .42), 'seat', rot=8, bevel=.006)
        crew.move(n0, (0, o[0] + .02, o[1] + .34))
    y, z = CREW[0]; crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.235, .37 + y, 4.47 + z), (.225, .25 + y, 4.36 + z), (.13, .235 + y, 4.12 + z), (.03, .235 + y, 4.04 + z)], [(-.19, .49 + y, 4.51 + z), (-.240, .37 + y, 4.48 + z), (-.262, .25 + y, 4.38 + z), (-.275, .235 + y, 4.18 + z), (-.275, .255 + y, 4.07 + z)]], [(.012, .245 + y, 4.005 + z), (-.272, .26 + y, 4.04 + z)])
    y, z = CREW[1]; crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.235, .37 + y, 4.47 + z), (.230, .26 + y, 4.36 + z), (.15, .25 + y, 4.16 + z), (.04, .25 + y, 4.09 + z)], [(-.19, .49 + y, 4.51 + z), (-.240, .37 + y, 4.48 + z), (-.265, .27 + y, 4.38 + z), (-.280, .27 + y, 4.20 + z), (-.280, .285 + y, 4.13 + z)]], [(.012, .255 + y, 4.055 + z), (-.276, .29 + y, 4.10 + z)])
    slab('deck', (0, 1.50, 6.60), (.56, .05, .30), 'cockpit', bevel=.02); slab('unit1', (-.10, 1.555, 6.58), (.17, .08, .16), 'black', bevel=.02); slab('unit2', (.11, 1.55, 6.60), (.14, .06, .18), 'dark', bevel=.015)          # behind the rear seat


# ---------------------------------------------------------------- nose: gun fairing, probes, inlets of the cooling air, antennas
GUN_W = K({.285: .012, .290: .048, .305: .082, .335: .114, .385: .142, .46: .162, .60: .177, 1.0: .181, 2.0: .181, 2.6: .177, 3.0: .160, 3.3: .128, 3.48: .085, 3.56: .040})
GUN_B = K({.285: -.482, .290: -.518, .305: -.553, .335: -.585, .385: -.613, .46: -.635, .60: -.647, 1.2: -.643, 1.6: -.632, 2.0: -.609, 2.5: -.566, 3.0: -.505, 3.3: -.425, 3.48: -.320, 3.56: -.225})
GUN_T = K({.285: -.458, .290: -.422, .305: -.388, .335: -.355, .385: -.326, .46: -.296, .60: -.262, 1.0: -.230, 3.56: -.100})
GUN_C = K({.285: -.470, .60: -.462, 1.2: -.455, 1.6: -.450, 2.0: -.430, 2.5: -.390, 3.0: -.335, 3.3: -.290, 3.56: -.170})
GUN_Z = [.285, .290, .305, .335, .385, .46, .53, .60, .70, .82, .94, 1.08, 1.25, 1.42, 1.65, 1.95, 2.25, 2.55, 2.8, 3.0, 3.16, 3.3, 3.41, 3.49, 3.56]


def gun_ring(z, n=16):
    """half of the fairing's section from its top, or from where it comes out of the nose, down to the centre line; x, y and the arc length measured from the bottom"""
    a = np.linspace(0, np.pi, 181); w, c = float(GUN_W(z)), float(GUN_C(z)); h = np.where(a < np.pi / 2, float(GUN_T(z)) - c, c - float(GUN_B(z))); e = 2 / lerp(2.0, 2.5, float(smooth(.3, .7, z))); P = np.stack([w * np.sin(a) ** e, c + np.sign(np.cos(a)) * h * np.abs(np.cos(a)) ** e], 1); P[0, 0] = P[-1, 0] = 0
    if z > .40:
        q, s, f = S.outline(z); m = s >= f['E']; y = np.interp(P[:, 0], q[m][::-1, 0], q[m][::-1, 1]); i = np.flatnonzero(P[:, 1] < y + .006)
        if len(i): P = P[max(i[0] - 1, 0):]
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1), t - s[-1]


def gun():
    R = [gun_ring(z) for z in GUN_Z]; P = np.array([np.c_[q, np.full(len(q), z)] for (q, _), z in zip(R, GUN_Z)]); both('gun', P, np.stack([P[..., 2], np.array([-t for _, t in R])], -1), 'pod'); G.fan('gun_f', P[0, 0] * [0, 1, 1], P[0], 'dark', flip=False)
    a = np.linspace(0, 2 * np.pi, 17); one('muzzle', np.array([np.stack([.070 * np.cos(a), -.462 + .070 * np.sin(a), np.full(17, z)], 1) for z in (.271, .36, .46)]), 'black', False); tube('muzzle2', [(0, -.462, .272), (0, -.462, .285), (0, -.462, .34)], [.070, .079, .090], 'steel', 16, cap=False); [tube('barrel', [(.040 * np.cos(q), -.462 + .040 * np.sin(q), .46), (.040 * np.cos(q), -.462 + .040 * np.sin(q), .385)], .015, 'steel', 7) for q in np.arange(6) * np.pi / 3]; tube('barrels', [(0, -.462, .455), (0, -.462, .458)], .071, 'black', 16)


def side(z, y, s=1):
    """point of the nose's side at the height y, the outward direction and the arc length"""
    P, a, f = S.outline(z); i = np.flatnonzero((a >= f['H'] * .6) & (P[:, 0] > .1)); j = i[np.argmin(np.abs(P[i, 1] - y))]; t = float(a[j]); d = at(P, a, t + .01) - at(P, a, t - .01); n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-12); return np.array([P[j, 0] * s, P[j, 1], z]), np.array([n[0] * s, n[1], 0.]), t


def scoop(name, Z, H, Y, half, flat=5., lip=.010):
    """an inlet on the side of the nose: a flat box growing out of the skin, open in front. H, Y: height above the skin and middle height at the places Z"""
    V = np.array([-1, -.97, -.9, -.78, -.55, -.2, .2, .55, .78, .9, .97, 1.]); P, U, N = [], [], []
    for i, z in enumerate(Z):
        q, s, f = S.outline(z); _, _, t0 = side(z, float(Y(z))); r = []
        def off(t, h): p = at(q, s, t); d = at(q, s, t + .01) - at(q, s, t - .01); return p + np.array([-d[1], d[0]]) / np.linalg.norm(d) * h
        for v in V: t, k = t0 - v * half, t0 - v * (half - lip); h = float(H(z)) * (1 - abs(v) ** flat) ** (1 / 2.2) if abs(v) < 1 else -.004; r.append((*off(t, h if i < len(Z) - 1 else -.004), z, z, A.c_front(z, f, t), *off(k, max(h - lip, -.004)), *off(k, -.012)))
        r = np.array(r); P.append(r[:, :3]); U.append(r[:, 3:5]); N.append(r[:, 5:])
    P, U, N = np.array(P), np.array(U), np.array(N); both(name, P, U, 'front', flip=True); a = P[0]; b = np.c_[N[0][:, :2], np.full(len(V), Z[0] + .012)]; c = np.c_[N[0][:, 2:], np.full(len(V), Z[0] + .05)]; both(name + 'l', np.stack([a, b]), np.stack([a, b])[..., :2] * .3, 'skin', split=False); d = b + [0, 0, .10]; both(name + 'd', np.stack([b, d]), np.stack([b, d])[..., :2] * .3, 'dark', split=False); W = np.stack([d, c]); both(name + 'b', W, W[..., :2] * .3, 'dark', split=False)


def nose():
    tube('pitot', [(0, .004, .040), (0, -.002, -.02), (0, -.024, -.30), (0, -.031, -.395), (0, -.034, -.42), (0, -.050, -.655)], [.034, .034, .030, .0275, .017, .013], 'probe', 12); tube('pitoth', [(0, -.050, -.650), (0, -.0505, -.668)], [.0125, .010], 'black', 8)
    z = np.array([2.68, 2.687, 2.71, 2.78, 2.92, 3.06, 3.20, 3.32, 3.40]); scoop('acin', z, K({2.68: .074, 2.71: .083, 2.92: .080, 3.06: .066, 3.20: .042, 3.32: .016, 3.40: 0.}), K({2.68: -.055, 3.40: -.030}), .145)
    for s in (1, -1):
        p, n, _ = side(2.42, .10, s); tube('alpha', [p - n * .01, p + n * .012, p + n * .014, p + n * .055 + [0, 0, .010], p + n * .095 + [0, 0, .018]], [.045, .042, .020, .012, .005], 'steel', 10, up=(0, 0, 1))
        p, n, _ = side(3.46, .30, s); tube('temp', [p - n * .01, p + n * .035, p + n * .06 + [0, 0, -.01]], [.018, .014, .012], 'steel', 7, up=(0, 0, 1))
    y = lambda z: float(_t['bot'](z)); blade('ant1', (0, y(3.98) + .010, 3.98), .150, .13, .08, .06, .018, 'dark', d=(0, -1, 0)); blade('ant2', (0, y(4.42) + .010, 4.42), .175, .17, .10, .09, .020, 'under', d=(0, -1, 0))
    # exit of the boundary layer air on top of the ducts beside the fuselage: a row of louvres
    for z in (5.72, 5.89, 6.06, 6.23, 6.40): x = float(np.interp(z, [5.6, 6.5], [.785, .795])); slab('louvre', (x, top_y(z, x) + .010, z), (.115, .034, .135), 'dgreen', bevel=.006, taper=((1, .15), 1), mirror=True)


# ---------------------------------------------------------------- pylons, launch rails
XP1, XP2 = 2.13, 3.37
MY, MX = -.372, .272                             # Sidewinders: height of their axis, distance from the pylon


def pylon(name, x, layers, chart):
    """layers: (height, front end, rear end, thickness) from the wing downwards"""
    g = np.array([0, .010, .035, .09, .20, .45, .72, .90, 1.]); w = np.array([.06, .40, .70, .94, 1, 1, .86, .45, .06]); R = []
    for y, z0, z1, t in layers: z = z0 + g * (z1 - z0); k = w * t / 2; R.append(np.concatenate([np.stack([x + k, np.full(9, y), z], 1), np.stack([x - k, np.full(9, y), z], 1)[::-1], [[x + k[0], y, z[0]]]]))
    P = np.array(R); h = layers[0][0] - layers[-1][0] + .08; both(name, P, np.stack([P[..., 2], P[..., 1] + np.where(np.arange(19) < 9, 0, h)], -1), chart, split=False, flip=True); W = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 19, 0)]); both(name + '_b', W, W[..., [2, 0]] * .3, 'dark', split=False, flip=True)


def rail(x, y, z0, z1, a=.036, b=.040, col='rail'):
    """launch rail: a bar with chamfered edges and a pointed front"""
    zs = np.array([z0, z0 + .03, z0 + .12, z0 + .26, z1 - .16, z1 - .03, z1]); k = np.array([.08, .42, .76, 1, 1, .84, .30]); c = np.array([[-1, -.7], [-.7, -1], [.7, -1], [1, -.7], [1, .7], [.7, 1], [-.7, 1], [-1, .7], [-1, -.7]]); P = np.array([np.stack([x + c[:, 0] * a * q, y + c[:, 1] * b * q, np.full(9, z)], 1) for z, q in zip(zs, k)]); both('rail', P, sw(col, P), 'sw', split=False, flip=True)


def weapons():
    pylon('pyi', XP1, ((.0, 8.24, 10.16, .100), (-.13, 8.06, 10.18, .118), (-.26, 7.80, 10.14, .124), (-.42, 7.54, 10.00, .124), (-.54, 7.44, 9.84, .116), (-.585, 7.50, 9.74, .070)), 'pylon')
    for s in (1, -1):
        rail(XP1 + s * MX, MY + .118, 7.52, 10.02)
        for z in (8.35, 9.40): slab('arm', (XP1 + s * .150, MY + .125, z), (.20, .060, .32), 'dark', bevel=.014, taper=((1, .6), (1, .6)), mirror=True)
    pylon('pyo', XP2, ((.0, 10.16, 12.20, .080), (-.085, 10.02, 12.28, .095), (-.20, 9.93, 12.24, .100), (-.33, 9.88, 12.12, .096), (-.375, 9.94, 12.00, .060)), 'pylon'); slab('lug', (XP2, -.385, 11.0), (.05, .03, .55), 'dark', bevel=.008, mirror=True)


# ---------------------------------------------------------------- outside
def outside():
    top = lambda z: top_y(z, 0)
    tube('uhf', [(0, top(7.42) - .02, 7.42), (0, top(7.42) + .012, 7.42), (0, top(7.42) + .020, 7.42)], [.118, .118, .100], 'dark', 20, up=(0, 0, 1)); blade('ant3', (0, top(10.62) - .010, 10.62), .115, .17, .10, .07, .020, 'dgreen'); ball('beacon', (0, top(9.35) + .004, 9.35), (.042, .034, .055), 'light_l', 10, 7)
    # tail: fuel dump pipe below the rudder, warning receiver pods on the fin cap, probes on its leading edge, lights
    tube('dump', [(0, 1.645, 18.20), (0, 1.645, 18.42), (0, 1.648, 18.555)], [.052, .050, .044], 'dgreen', 12, cap=False); tube('dumpi', [(0, 1.647, 18.545), (0, 1.647, 18.550)], .043, 'black', 12)
    x = float(A.fin_skin(3.345, 18.05)[0]); tube('rwr', [(x + .010, 3.345, 17.90), (x + .012, 3.345, 17.96), (x + .012, 3.345, 18.22), (x + .012, 3.345, 18.255)], [.006, .024, .026, .016], 'dark', 10, mirror=True)
    for y_, l, r in ((2.655, .20, .017), (2.440, .07, .013)): z = float(A.fin_le(y_)); tube('finp', [(0, y_ + .012, z + .22), (0, y_ + .012, z + .02), (0, y_ + .012, z - l)], [r * 1.3, r, r * .7], 'probe', 8)
    ball('taill', (0, 1.42, 18.415), (.030, .036, .028), 'light_w', 8, 5)
    for s, c in ((1, 'light_r'), (-1, 'light_l')): x = 5.755; z = float(S.wing_le(x, True)); ball('nav', (s * x, float(np.mean(S.wing_y(5.74, z + .03, True))) + .003, z + .055), (.040, .020, .070), c, 10, 7)
    # arrester hook in the groove of the keel
    k = lambda z: float(_t['ky'](z)); q = [14.98, 15.25, 15.6, 16.0, 16.42]; tube('hook', [(0, k(z) - (.036 if z > 15.1 else .030), z) for z in q], [.040, .036, .033, .031, .030], 'hook', 8); slab('hooks', (0, k(16.5) - .035, 16.52), (.105, .09, .16), 'steel', rot=-26, bevel=.028); slab('hookp', (0, k(14.9) - .010, 14.93), (.15, .07, .20), 'steel', bevel=.02)
    # drain and fuel dump pipes, scoops
    for q in (3.965,): z = float(S.wing_te(q)); y_ = float(np.mean(S.wing_y(q, z - .02, False))); tube('wdump', [(q, y_, z - .06), (q, y_ - .004, z + .13)], [.020, .017], 'dark', 8, mirror=True)
    for x, z, l in ((.86, 12.72, .16), (.96, 9.05, .14)): slab('scoopt', (x, top_y(z, x) + .012, z), (.10, .040, l), 'dgreen', bevel=.006, taper=((1, .25), 1), mirror=True)
    for x, z in ((.40, 9.05), (.36, 13.5)): slab('scoopb', (x, low_y(z, x) - .012, z), (.09, .040, .16), 'under', bevel=.006, taper=((1, .25), 1), mirror=True)
    tube('drain', [(.62, low_y(13.2, .62) + .01, 13.2), (.62, low_y(13.2, .62) - .075, 13.26)], [.014, .011], 'dark', 6, mirror=True)
    # low bulges over the main wheels on the upper side of the wings; they start inside the body, or a dark gap shows along it
    X, Z = np.meshgrid(np.linspace(1.10, 2.20, 10), np.linspace(9.35, 11.45, 13)); f = np.clip(1 - np.abs((X - 1.60) / .60) ** 3, 0, 1) * np.clip(1 - np.abs((Z - 10.4) / 1.05) ** 2.6, 0, 1); f = f * f * (3 - 2 * f); u, _ = S.wing_y(X, Z, False); P = np.stack([X, u - .003 + .046 * f, Z], -1); both('bulge', P, P[..., [2, 0]], 'wingU')
    # static dischargers
    for q in (4.9, 5.3, 5.62): z = float(S.wing_te(q)); a, b = S.wing_y(q, z - .005, True); tube('wick', [(q, (a + b) / 2, z - .01), (q, (a + b) / 2 - .004, z + .12)], [.0045, .0028], 'black', 3, mirror=True)
    for q in (1.9, 2.3): n = len(PATCHES); z = float(A.stab_te(q)); tube('wicks', [(q, float(A.stab_y(q)), z - .01), (q, float(A.stab_y(q)) - .004, z + .12)], [.0045, .0028], 'black', 3, mirror=True); PATCHES[n].obj, PATCHES[n + 1].obj = 'StabR', 'StabL'
    for y_ in (2.2, 2.65, 3.05): n = len(PATCHES); z = float(A.fin_te(y_)); tube('wickf', [(0, y_, z - .01), (0, y_ + .004, z + .11)], [.0045, .0028], 'black', 3); PATCHES[n].obj = 'Rudder'


def build():
    n = len(PATCHES); canopy(); cockpit(); gun(); nose(); weapons(); outside(); return PATCHES[n:]
