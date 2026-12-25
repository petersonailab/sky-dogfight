"""F-4E: all parts of the airframe as patches (kit/geom.py). The engine nozzles are fitted afterwards (tools/hd/nozzles.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, ZD, ZN, ZE, XF, XT
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, foil, tail_edge
from kit.bits import sw

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
def ends(a, b): return [a - 2e-4, a + 5e-4, a + .012, a + .035, a + .08, a + .13], [b - .09, b - .05, b - .022, b - .008, b - 5e-4, b + 2e-4]          # steep ends of a recess
(A0, B0), (A1, B1) = (ends(*q[2:4]) for q in S.SLOTS)
R_NOSE = [0, .004, .012, .03, .06, .11, .18, .28, .42, .6, .8, 1.05, 1.37, 1.65, 1.95, 2.25, 2.55, 2.82, S.ZWS]
R_COCK = [S.ZWS, 3.082, 3.102, 3.13, S.ZG0, 3.1505, 3.155, 3.17, 3.20, 3.25, 3.32, 3.42, 3.55, 3.7, 3.86, 3.98] + A0 + [4.32, 4.48, 4.66, 4.85, 5.04, 5.2, 5.35, 5.5, 5.65, 5.8, 5.9, ZD]
R_HUMP = [ZD + 1e-4, 6.15, 6.3, 6.44, 6.55, 6.58, 6.62, 6.66, 6.69, 6.71, 6.725, 6.735, 6.7395, S.ZG1, 6.80, 6.90, 7.0, 7.12, 7.28, 7.42, S.ZCR]
R_TOP = [S.ZCR, 7.63] + B0 + [7.98, 8.2, 8.5, 8.8, 9.1, 9.3] + A1 + [9.9, 10.3, 10.75, 11.2, 11.65, 12.1, 12.5, 12.85] + B1 + [13.4, 13.55, 13.68, 13.79, 13.87, ZN]
R_CONE = [ZN + 1e-4, 13.95, 13.98, 14.02, 14.07, 14.13, 14.2, 14.3, 14.42, 14.56, 14.72, 14.88, 15.0, 15.06, 15.13, 15.2, 15.3, 15.45, 15.65, 15.85, 16.05, 16.27, 16.5, 16.75, 16.96, 17.03, 17.2, 17.4, 17.6, 17.8, 17.98, 18.12, 18.22, 18.30, 18.35, 18.385, 18.405, 18.4165]


# ---------------------------------------------------------------- chart coordinates across the body (see kit/geom.py loft); along it: z
V0 = S.outline(ZD)[2]['E'] - S.outline(ZD)[2]['H']
def c_front(z, f, t): return f['E'] - t if z <= ZD else V0 + f['H'] - t          # nose and cockpit, upwards from the widest point; behind ZD it goes on up to the canopy
def c_spine(z, f, t): return t                                                    # back: the distance from the centre line
def c_side(z, f, t): return f['L'] - t                                            # side of the air duct, further aft of the tail cone
def c_low(z, f, t): return f['B'] - t                                             # underside, from its centre line


def loft(zs, groups, chart): return G.loft(zs, groups, S.outline, chart)
def edge(name, a, b, obj='Body', flip=False, chart='dark'): W = np.stack([a, b]); both(name, W, sw('under', W) if chart == 'sw' else W[..., [0, 2]] * .3, chart, obj, split=False, flip=flip)


def lean(P):
    """the rear end of the engine bays is not upright: like the nozzles it leans back at the top"""
    P = P.copy(); y, z = P[..., 1], P[..., 2]; w = np.where(z <= ZN + 5e-5, smooth(13.25, ZN, z), 1 - smooth(ZN, 14.55, z)); P[..., 2] = z + w * .095 * (y - .2) * smooth(1.10, .74, y); return P


def nose_of(name, a, b, obj, r=1.0, n=7, chart='dark'):
    """rounded front of a control surface between the front edges a (above) and b"""
    m, h = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(h, axis=1)[:, None]; f = np.array([0, 0, -1.]) * k * r; P = np.array([m + h * np.sin(t) + f * np.cos(t) for t in np.radians(np.linspace(90, -90, n))]); both(name, P, P[..., [0, 1]] * .3, chart, obj, split=False, flip=True)


LOW = [('N', 'V', 4), ('V', 'U', 8), ('U', 'B', 7)]


def body():
    F, U = loft(R_NOSE + R_COCK[1:], [('G', 'H', 10), ('H', 'E', 5), ('E', 'V', 9), ('V', 'U', 8), ('U', 'B', 6)], c_front); A, UA = loft(R_HUMP, [('G', 'H', 10)], c_front); F[-1, :11] = A[0]; U[-1, :11] = UA[0]; both('front', F, U, 'front'); both('hump', A, UA, 'front')
    T, UT = loft(R_TOP + R_CONE[1:], [('T', 'H', 10)], c_spine); T[0] = A[-1]; T = lean(T); both('spine', T, UT, 'spine')
    zs = R_HUMP + R_TOP[1:]; D, UD = loft(zs, [('H', 'P', 2), ('P', 'L', 8), ('L', 'E', 4), ('E', 'N', 6)], c_side); D = lean(D); both('side', D, UD, 'side'); Q, UQ = loft(zs, LOW, c_low); Q[:, 0] = D[:, -1]; Q = lean(Q); both('belly', Q, UQ, 'belly', split=False)
    C, UC = loft(R_CONE, [('H', 'L', 10)], c_side); C = lean(C); C[0] = D[-1, :11]; UC[0] = UD[-1, :11]; C[1:, 0] = T[len(R_TOP):, -1]; both('boom', C, UC, 'side')
    H, UH = loft(R_CONE, [('L', 'K', 13), ('K', 'B', 2)], c_low); H = lean(H); H[:, 0] = C[:, -1]; W = np.concatenate([H[:1] - [0, 0, .13], H]); both('hollow', W, np.concatenate([UH[:1] - [.13, 0], UH]), 'heat', split=False)
    # rear end of the engine bays: the rim, the dark gap round the nozzle
    e = np.concatenate([D[-1, 10:], Q[-1, 1:]]); c = np.array([.66, .24]); d = e[:, :2] - c; r = np.linalg.norm(d, axis=1)[:, None]; i = np.c_[c + d * (1 - .014 / r), e[:, 2]]; i[-1, 0] = 0; both('rim', np.stack([e, i]), np.stack([e, i])[..., :2] * .3, 'dark', split=False); j = i - [0, 0, .13]; both('gap', np.stack([i, j]), np.stack([i, j])[..., [2, 1]] * .3, 'dark', split=False)
    h = W[0]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]); t = np.linspace(0, s[-1], len(j)); h = np.stack([np.interp(t, s, h[:, k]) for k in range(3)], 1); both('gap_e', np.stack([j, h]), np.stack([j, h])[..., :2] * .3, 'dark', split=False)
    fan('cone_e', T[-1, 0] * [0, .5, 1] + H[-1, -1] * [0, .5, 0], np.concatenate([T[-1], C[-1, 1:], H[-1, 1:]]), 'dark', flip=True)


# ---------------------------------------------------------------- air intakes: the splitter plate with the hinged ramp, the duct from its lips back to where it joins the body
XI = .742                                                                                 # inner side of the plate and of the duct in front of ZD
def slant(y): return .165 * (.95 - np.asarray(y, float))                                  # everything here leans back downwards
PLATE = K({4.71: .752, 4.73: .758, 5.225: .848, 5.55: .935, 5.70: .968, 5.85: .980, 6.2: .985, 6.8: .955, 7.4: .86})           # outer face of plate and ramp at the station z - slant(y)
ROOF = K({4.7: .985, 5.21: .985, 5.30: 1.000, 5.45: 1.070, 5.57: 1.1238, 5.578: 1.1315, 5.59: 1.136, 5.608: 1.1402, 5.63: 1.1432, 5.65: 1.145, 5.8: 1.1577, 5.9: 1.1658, 6.0: 1.174})             # upper edge of the plate, of the gap behind it and of the duct
FLOOR = K({4.7: -.128, 5.50: -.126, 5.60: -.104, 5.6876: -.0734, 5.6956: -.0806, 5.7076: -.0843, 5.7256: -.0873, 5.7476: -.0889, 5.8: -.0900, 5.9: -.0925, 6.0: -.0951})
RISE = np.array([0, .033, .066, .13, .25, .38, .51, .64, .76, .86, .92, .965, 1.])                    # places up the plate and the ramp


def lip(x, y):
    """front edge of the duct: leans back downwards, the upper outer corner reaches furthest forward"""
    x, y = np.asarray(x, float), np.asarray(y, float); return 5.515 + slant(np.minimum(y, .95)) + .055 * smooth(1.22, .85, x) * smooth(.6, 1.0, y)


def columns(P, z):
    """places of points on the polygon of the duct's section: (side, part of it)"""
    q = S.duct(z); out = []
    for p in P: a, d = q[:-1], np.diff(q, axis=0); t = np.clip(np.sum((p - a) * d, 1) / np.maximum(np.sum(d * d, 1), 1e-12), 0, 1); k = int(np.argmin(np.linalg.norm(a + d * t[:, None] - p, axis=1))); out.append((k, float(t[k])))
    return out


def skin(z, y):
    """the fuselage behind the plate at the height y, seen from the side; below its edge at the missile's recess: the wall of the recess. -> x, edge of the recess"""
    P, s, f = S.outline(min(float(z), ZD)); i = (s >= f['H']) & (s <= f['V'] + 1e-9); v = P[np.argmin(np.abs(s - f['V']))]; q = S.slot(min(float(z), ZD))
    return (float(np.interp(-y, -P[i, 1], P[i, 0])) if y >= v[1] or q is None else q[1] + float(np.sqrt(max(q[3] ** 2 - (y - q[2]) ** 2, 0)))), v


def intake():
    P, s, f = S.outline(ZD + 1e-4); side = at(P, s, np.concatenate([G.spread(P, s, f['P'], f['L'], 8), G.spread(P, s, f['L'], f['E'], 4)[1:], G.spread(P, s, f['E'], f['N'], 6)[1:]])); D, _ = loft(R_HUMP[:2], [('H', 'P', 2), ('P', 'L', 8), ('L', 'E', 4), ('E', 'N', 6)], c_side); Q, _ = loft(R_HUMP[:2], LOW, c_low); side = D[0, 2:, :2]; low = Q[0, 1:5, :2]; low = low[low[:, 0] > XI + .05]
    y1, y0 = float(_t['dt'](ZD)), float(_t['db'](ZD)); top = np.array([[XI, y1], [.83, y1]]); bot = np.array([[XI, y0]]); q = np.concatenate([top, side, low, bot]); col = columns(q, ZD); nt, n = len(top), len(q); per = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); kl = nt + 8; kn = nt + len(side) - 1

    def ring(z, off=0., x0=None):
        """points of the duct's outline, one for each column at its own z, moved inwards by off"""
        z = np.broadcast_to(np.asarray(z, float), (n,)); off = np.broadcast_to(np.asarray(off, float), (n,)); out = []
        for (k, t), w, o, x in zip(col, z, off, q[:, 0]):
            g = S.duct(float(w)); a, b = g[k], g[k + 1]; p = lerp(a, b, t)
            if k == 0 or k == len(g) - 2: p = np.array([x, p[1]])          # flat pieces above and below: they keep their distance from the centre
            d = b - a; d = d / max(np.linalg.norm(d), 1e-9)
            if 0 < k < len(g) - 2: e = lerp(g[k] - g[k - 1], g[k + 2] - g[k + 1], t); d = d + e / max(np.linalg.norm(e), 1e-9); d /= np.linalg.norm(d)
            out.append(p + np.array([d[1], -d[0]]) * o)          # to the right of the direction of travel is inwards
        out = np.array(out); return np.c_[out if x0 is None else np.c_[np.maximum(out[:, 0], x0), out[:, 1]], z]
    zl = lip(q[:, 0], q[:, 1]); zl = np.minimum(zl, lip(q[:, 0], np.maximum(q[:, 1], -.06))); T, L, I = .014, .060, .032; R = []
    for d in (0, .002, .008, .020, .038, .060, .11, .18): k = min(d / L, 1); R.append(ring(zl + d, T * (1 - np.sqrt(1 - (1 - k) ** 2))))
    for g in (.30, .55, .78, 1.): R.append(ring(lerp(zl + .18, ZD, g)))
    R = np.array(R); R[-1, nt:nt + len(side)] = np.c_[side, np.full(len(side), ZD)]; both('duct_o', R[:, :kn + 1], np.stack([R[:, :kn + 1, 2], np.repeat(per[None, kl] - per[None, :kn + 1], len(R), 0)], -1), 'side', soft=('row0',)); f = S.outline(ZD + 1e-4)[2]; v = f['B'] - f['N']; both('duct_u', R[:, kn:], np.stack([R[:, kn:, 2], np.repeat(v - (per[None, kn:] - per[kn]), len(R), 0)], -1), 'belly', split=False, soft=('row0',))
    # inside: the lip, the duct with the ramp as its inner wall, narrowing to the round face of the engine
    def loop(z, off):
        x = np.array([float(PLATE(w - slant(y))) for w, y in zip(z, q[:, 1])]); a = ring(z, off, x); w = lerp(a[-1][None], a[0][None], RISE[1:, None]); w[:, 0] = [float(PLATE(c - slant(b))) for _, b, c in w]; w[-1] = a[0]; return np.concatenate([a, w])
    R = []
    for d in (0, .010, .030, .065): k = min(d / .03, 1); R.append(loop(zl + d, T + (I - T) * np.sqrt(1 - (1 - k) ** 2)))
    for g, o in ((.12, .034), (.28, .040), (.48, .055), (.72, .075), (1., .10)): R.append(loop(lerp(zl + .065, 7.3, g), o))
    c0 = np.array([R[-1][:, 0].min() * .5 + R[-1][:, 0].max() * .5, .52]); cf, rf, zf = np.array([.645, .33]), .375, 10.2; E = R[-1][:, :2] - c0; a = np.arctan2(E[:, 1], E[:, 0])
    for g in (.12, .28, .48, .72, 1.): z = lerp(7.3, zf, g); w = smooth(0, 1, g); R.append(np.c_[lerp(c0, cf, w) + lerp(E, np.stack([rf * np.cos(a), rf * np.sin(a)], 1), smooth(-.1, .7, g)), np.full(len(a), z)])
    R = np.array(R); p = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R[8], axis=0), axis=1))]); both('duct_i', R, np.stack([R[..., 2], np.repeat(p[None], len(R), 0)], -1), 'ductin', split=False, flip=True); wall = R[0, n - 1:]
    h = np.linspace(0, 2 * np.pi, 33); F = np.array([np.stack([cf[0] + r * np.cos(h), cf[1] + r * np.sin(h), np.full(33, z)], 1) for r, z in ((rf + .01, zf), (.25, zf - .01), (.15, zf - .02), (.09, zf - .10), (0, zf - .16))]); both('fan', F, F[..., :2] - cf, 'fan', split=False)
    # splitter plate: outer side with the hinge of the ramp up to the inner wall of the duct, upper edge, inner side, lower edge; its upper front corner is rounded
    O = []
    for w in (4.71, 4.716, 4.73, 4.78, 4.90, 5.06, 5.212, 5.226, 5.36, 5.48):
        y = lerp(-.128, .985, RISE)
        for _ in range(4): z = w + slant(y) + .085 * np.clip((y - .85) / .135, 0, 1) ** 2.6 * max(1 - (w - 4.71) / .22, 0); y = np.array([lerp(float(FLOOR(c)), float(ROOF(c)), t) for c, t in zip(z, RISE)])
        O.append(np.stack([[float(PLATE(c - slant(b))) for c, b in zip(z, y)], y, z], 1))
    O = np.array(O + [wall]); N = O.copy(); N[..., 0] = XI; both('plate_o', O, O[..., [2, 1]], 'plate', flip=True); both('plate_i', N, N[..., [2, 1]] * .3, 'skin', split=False); edge('plate_t', O[:, -1], N[:, -1], chart='skin'); edge('plate_b', O[:, 0], N[:, 0], flip=True, chart='sw'); edge('plate_f', O[0], N[0], chart='skin')
    # the gap between plate and fuselage is closed by a wedge further aft; its roof rises to the top of the duct, its floor meets the recess for the missile
    W, h = [], np.array([0, .3, .65, 1.])
    for t in RISE:
        r = []
        for u in h:
            z = 5.20 + .24 * u; y = lerp(-.12, .985, t)
            for _ in range(4): zz = z + float(slant(y)); y = lerp(float(FLOOR(zz)), float(ROOF(zz)), t)
            r.append((lerp(skin(zz, y)[0] - .008, XI, u), y, zz))
        W.append(r)
    W = np.array(W); both('wedge', W, W[..., [0, 1]] * .3, 'skin', split=False); X, Y = [], []
    for t in (0, .12, .28, .46, .64, .82, 1.):
        z = lerp(W[-1][:, 2], ZD, t); y = np.array([float(ROOF(c)) for c in z]); X.append(np.stack([[lerp(skin(c, b)[0] - .008, XI, u) for c, b, u in zip(z, y, h)], y, z], 1))
        z = lerp(W[0][:, 2], ZD, t); y = np.array([float(FLOOR(c)) for c in z]); r = np.stack([[lerp(skin(c, b)[0], XI, u) for c, b, u in zip(z, y, h)], y, z], 1); q_ = S.slot(z[0]); v = skin(z[0], y[0])[1]; m = np.array([q_[1], q_[2]]); a0, a1 = (np.arctan2(p[1] - m[1], p[0] - m[0]) for p in (v, r[0, :2])); Y.append(np.concatenate([[[*(m + q_[3] * np.array([np.cos(b), np.sin(b)])), z[0]] for b in lerp(a0 + .06, a1, np.array([0, .5]))], r]))
    X, Y = np.array(X), np.array(Y); X[0] = W[-1]; Y[0, 2:] = W[0]; both('gaproof', X, np.stack([X[..., 2], np.broadcast_to(per[kl] + (XI - X[..., 0]), X.shape[:2])], -1), 'side'); both('gapfloor', Y, sw('under', Y), 'sw', split=False, flip=True)


# ---------------------------------------------------------------- wings: thick inner panel with flap and aileron, outer panel turned up, further forward (saw tooth), with a curved tip
XR, XJ0, XJ1, XJ2, XJ3, GAP = 1.10, 1.285, 2.572, 2.628, 3.905, .005          # root inside the body; ends of flap and aileron
def hinge(x): return 11.77 + (np.asarray(x, float) - 1.29) * .2945
GW = np.array([0, .0015, .006, .016, .036, .07, .12, .19, .28, .38, .49, .60, .71, .82, .92, 1.])
GT = np.array([0, .10, .28, .5, .72, .89, 1.])


def surface(name, X, Z, obj='Body', soft=(), flip=False, outer=None, thin=1.0):
    """both sides of a wing-like surface over the plan points (X, Z)"""
    u, l = S.wing_y(X, Z, outer); m, h = (u + l) / 2, (u - l) / 2 * thin; out = []
    for up, c in ((True, 'wingU'), (False, 'wingL')): P = np.stack([X, m + h if up else m - h, Z], -1); both(name + '_' + 'lu'[up], P, P[..., [2, 0]], c, obj, flip=(not up) != flip, soft=soft); out.append(P)
    return out


def rows(x, z0, z1, g): return np.repeat(x[None], len(g), 0), z0 + g[:, None] * (z1 - z0)


def wing():
    x = np.array([XR, XJ0, 1.62, 2.05, XJ1, XJ2, 2.95, 3.4, XJ3, XF]); X, Z = rows(x, S.wing_le(x, False), hinge(x), GW); u, l = surface('wing', X, Z, soft=('row0',), outer=False); edge('fold_i', u[:, -1], l[:, -1], flip=True)
    a, c = u[-1], l[-1]; both('spar', np.stack([a, (a + c) / 2 + [0, 0, -.04], c]), np.stack([a, a, c])[..., [0, 1]] * .3, 'dark', split=False)
    for nm, xx in (('tea', np.array([XR, XJ0])), ('teb', np.array([XJ1, XJ2])), ('tec', np.array([XJ3, XF]))): X, Z = rows(xx, hinge(xx), S.wing_te(xx), GT); u, l = surface(nm, X, Z, outer=False); edge(nm + '0', u[:, 0], l[:, 0]); edge(nm + '1', u[:, -1], l[:, -1], flip=True); edge(nm + 't', u[-1], l[-1], chart='skin')
    for nm, xx, obj in (('flap', np.array([XJ0 + GAP, 1.62, 2.05, XJ1 - GAP]), 'Body'), ('ail', np.array([XJ2 + GAP, 2.95, 3.4, XJ3 - GAP]), 'Ail')):
        X, Z = rows(xx, hinge(xx) + .010, S.wing_te(xx), GT); u, l = surface(nm, X, Z, obj, outer=False); nose_of(nm + '_n', u[0], l[0], obj, .55); edge(nm + '0', u[:, 0], l[:, 0], obj); edge(nm + '1', u[:, -1], l[:, -1], obj, True); edge(nm + 't', u[-1], l[-1], obj, chart='skin')
    # outer panel
    x = np.array([XF, 4.25, 4.6, 5.0, 5.35, 5.6, 5.74]); g = np.concatenate([GW * .74, [.80, .87, .94, .98, 1.]]); X, Z = rows(x, S.wing_le(x, True), S.wing_te(x + 1e-9), g); u, l = surface('outer', X, Z, soft=('row0',), outer=True); edge('fold_o', u[:, 0], l[:, 0], chart='skin'); edge('outer_t', u[-1], l[-1], chart='skin')
    # tip: its edge is an arc in the plan view
    b = .112 * np.clip(1 - (2 * g - 1) ** 2, 0, 1) ** .72; T = np.array([0, .35, .65, .85, .96, 1.]); X = 5.74 + b[:, None] * T; Z = np.repeat(Z[:, -1:], len(T), 1); X[0], X[-1] = 5.74, 5.74
    k = np.sqrt(np.clip(1 - T ** 2, 0, 1)); base = np.full_like(X, 5.74); u, l = S.wing_y(base, Z, True); m, h = (u + l) / 2 + (X - 5.74) * .2055, (u - l) / 2 * k
    for up, c in ((True, 'wingU'), (False, 'wingL')): P = np.stack([X, m + h if up else m - h, Z], -1); both('tip_' + 'lu'[up], P, P[..., [2, 0]], c, flip=not up, soft=('row0',))


# ---------------------------------------------------------------- tailplanes: one piece, turned down 23 degrees; in front of them, below, a fixed slat with a slot
def stab_le(x): return 15.785 + (np.asarray(x, float) - .52) * 1.030                       # front edge of the slat
def stab_te(x): return 18.075 + (np.asarray(x, float) - .19) * .1165
def stab_y(x, z=None): return 1.205 - (np.asarray(x, float) - .45) * .4296
def stab_t(x): return np.interp(x, [.3, .6, 1.5, 2.3, 2.47, 2.51], [.125, .115, .075, .042, .030, .010])
def slot_w(x): return np.interp(x, [.4, .52, 2.15, 2.30, 2.31], [.185, .175, .085, .070, .0])          # how far the main surface begins behind the slat's front edge
STAB_G = np.array([0, .003, .012, .03, .06, .11, .18, .27, .37, .48, .59, .70, .80, .89, .96, 1.])
def tail_side(z, y):
    """half width of the tail cone at the height y"""
    P, s, f = S.outline(float(z)); i = s <= f['L'] + 1e-9; return float(np.interp(-y, -P[i, 1], P[i, 0]))


def stab():
    x = np.array([.45, .62, .85, 1.10, 1.455, 1.75, 2.05, 2.30, 2.312, 2.40, 2.46, 2.495, 2.51]); le = stab_le(x) + slot_w(x); te = stab_te(x); le = np.where(x > 2.46, le + np.array([0, .03, .10])[np.clip(np.searchsorted([2.46, 2.495, 2.51], x), 0, 2)], le); te = np.where(x > 2.50, te - .04, te); X, Z = rows(x, le, te, STAB_G)
    for _ in range(12): X[:, 0] = [tail_side(z, float(stab_y(q))) + .014 for q, z in zip(X[:, 0], Z[:, 0])]; Z[:, 0] = lerp(float(stab_le(X[0, 0]) + slot_w(.45)), float(stab_te(X[-1, 0])), STAB_G)
    f = np.repeat(STAB_G[:, None], len(x), 1); t = stab_t(X); h = t * .5 * foil(f) + .003 * tail_edge(f); y = stab_y(X); n = np.array([.3947, .9188]); U = np.stack([X + n[0] * h, y + n[1] * h, Z], -1); L = np.stack([X - n[0] * h, y - n[1] * h, Z], -1)
    both('stab_u', U, np.stack([U[..., 2], X / .9188], -1), 'stabU', 'Stab', soft=('row0',)); both('stab_l', L, np.stack([L[..., 2], X / .9188], -1), 'stabL', 'Stab', flip=True, soft=('row0',), split=False); edge('stab_e0', U[:, 0], L[:, 0], 'Stab', chart='skin'); edge('stab_e1', U[:, -1], L[:, -1], 'Stab', True, 'skin'); edge('stab_t', U[-1], L[-1], 'Stab', chart='skin')
    # slat: turned upside down, a little lower than the main surface, on short brackets
    x = np.array([.53, .8, 1.10, 1.455, 1.8, 2.05, 2.27]); w = slot_w(x) + .030; g = np.array([0, .012, .05, .13, .26, .42, .6, .78, .92, 1.]); X, Z = rows(x, stab_le(x), stab_le(x) + w, g); f = np.repeat(g[:, None], len(x), 1); c = w[None]; h = c * .055 * foil(f) + .0012; m = stab_y(X) - .012 - .20 * c * (f - .35) ** 2 + .05 * c - .030 * f * c / .2
    U, L = np.stack([X, m + h, Z], -1), np.stack([X, m - h, Z], -1); both('slat_u', U, np.stack([Z, X / .9188], -1), 'stabU', 'Stab', soft=('row0',)); both('slat_l', L, np.stack([Z, X / .9188], -1), 'stabL', 'Stab', flip=True, soft=('row0',), split=False); edge('slat_e0', U[:, 0], L[:, 0], 'Stab', chart='skin'); edge('slat_e1', U[:, -1], L[:, -1], 'Stab', True, 'skin'); edge('slat_t', U[-1], L[-1], 'Stab', chart='skin')
    for q in (.56, .84, 1.00, 1.21, 1.66, 1.86, 2.02, 2.24):          # brackets: upright plates between slat and main surface
        z0, b = float(stab_le(q)) + .035, float(slot_w(q)); zz = np.array([z0, z0, z0 + .02, z0 + b * .7, z0 + b + .16, z0 + b + .16]); yy = float(stab_y(q)); hh = float(stab_t(q)); P = np.array([[(q - .006, yy - d - .004, z), (q + .006, yy - d - .004, z), (q + .006, yy + e, z), (q - .006, yy + e, z), (q - .006, yy - d - .004, z)] for z, d, e in zip(zz, (.0, .012, .030, .030 + hh * .3, hh * .45, hh * .3), (-.004, .004, .010, .012, .0, -.004 - hh * .3))]); both('slat_b', P, P[..., [2, 1]] * .3, 'skin', 'Stab', split=False, flip=True)


# ---------------------------------------------------------------- fin with a curved cap, rudder with a balance horn
YB, YR0, YH0, YH1, YR1 = 1.44, 1.708, 2.78, 2.942, 3.162          # foot inside the tail cone; lower end of the rudder, of the horn, its upper end, upper end of the rudder
_cap_l = K({3.335: 16.90, 3.370: 17.0, 3.400: 17.11, 3.425: 17.24, 3.445: 17.44, 3.457: 17.74})
_cap_t = K({3.150: 18.348, 3.165: 18.385, 3.200: 18.425, 3.250: 18.455, 3.320: 18.470, 3.380: 18.440, 3.410: 18.36, 3.430: 18.24, 3.445: 18.02, 3.457: 17.76})
def fin_le(y): y = np.asarray(y, float); return np.where(y < 3.335, 13.50 + (y - 1.765) * 2.1656, _cap_l(np.maximum(y, 3.335)))
def fin_te(y): y = np.asarray(y, float); return np.where(y < 3.150, 18.272 + (y - 1.70) * .0525, _cap_t(np.maximum(y, 3.150)))
def fin_cut(y, k): y = np.asarray(y, float); return (17.29 + (y - 1.705) * .474 if k == 0 else 17.525 + (y - 2.78) * .68 if k == 1 else 17.87 + (y - 2.942) * .50)
FIN_T = K({1.44: .230, 1.70: .205, 1.80: .178, 2.0: .164, 2.5: .126, 3.0: .088, 3.3: .066, 3.40: .050, 3.44: .030, 3.457: .006})


def fin_skin(y, z):
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); le, te = fin_le(y), fin_te(y); f = np.clip((z - le) / np.maximum(te - le, 1e-6), 0, 1); return np.stack([FIN_T(y) * .5 * (foil(f) * .85 + .15 * np.sqrt(np.clip(1 - (2 * f - 1) ** 4, 0, 1))) + .003 * tail_edge(f) * (y < 3.4), y, z], -1)


def fin():
    g = np.array([0, .0015, .006, .016, .038, .08, .14, .22, .32, .43, .55, .67, .79, .90, 1.]); h = np.array([0, .12, .3, .5, .72, .9, 1.]); o = .008
    low = np.array([YB, 1.56, YR0 - o]); z = fin_le(low) + np.concatenate([g * .86, [.92, .97, 1.]])[:, None] * (fin_te(low) - fin_le(low)); P = fin_skin(low, z); both('fin_foot', P, P[..., [2, 1]], 'fin', soft=('row0',), flip=True)
    for k, yy in enumerate((np.array([YR0 - o, 1.85, 2.05, 2.3, 2.55, YH0 - o]), np.array([YH0 - o, 2.86, YH1 + o]), np.array([YH1 + o, 3.05, YR1 + o]))): z = fin_le(yy) + g[:, None] * (fin_cut(yy, k) - fin_le(yy)); P = fin_skin(yy, z); both(f'fin{k}', P, P[..., [2, 1]], 'fin', soft=('row0',), flip=True); q = P[-1]; both('fin_spar', np.stack([q * [0, 1, 1] - [0, 0, .03], q]), np.stack([q, q])[..., [2, 1]] * .3, 'dark', split=False)
    yy = np.array([YR1 + o, 3.20, 3.25, 3.30, 3.335, 3.365, 3.395, 3.42, 3.438, 3.45, 3.457]); gg = np.concatenate([g * .8, [.86, .92, .97, 1.]]); z = fin_le(yy) + gg[:, None] * (fin_te(yy) - fin_le(yy)); P = fin_skin(yy, z); both('fin_cap', P, P[..., [2, 1]], 'fin', soft=('row0',), flip=True); q = P[-1]; both('fin_cape', np.stack([q * [0, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'skin', split=False)
    # walls of the cut-out above and below the rudder and beside the horn
    for yk, z0, z1, fl in ((YR0 - o, fin_cut(YR0, 0), fin_te(YR0), True), (YR1 + o, fin_cut(YR1, 2), fin_te(YR1), False), (YH0 - o, fin_cut(YH0, 1), fin_cut(YH0, 0), True), (YH1 + o, fin_cut(YH1, 1), fin_cut(YH1, 2), False)): q = np.full(8, yk); P = fin_skin(q, np.linspace(float(z0), float(z1), 8)); both('fin_wall', np.stack([P * [0, 1, 1], P]), np.stack([P, P])[..., [2, 0]] * .3, 'dark', split=False, flip=fl)
    # rudder
    for k, yy in enumerate((np.array([YR0, 1.95, 2.25, 2.55, YH0]), np.array([YH0, 2.86, YH1]), np.array([YH1, 3.05, YR1]))):
        z0 = fin_cut(yy, k) + .012; z = z0 + h[:, None] * (np.minimum(fin_te(yy), 18.35) - z0); P = fin_skin(yy, z); a = Patch('rud_R', P, P[..., [2, 1]], 'fin_R', 'Rudder', flip=True); add(a, a.mirror('fin_L', 'Rudder', 'rud_L')); r = P[0, :, 0]; N = np.array([np.stack([r * np.sin(t), yy, z[0] - .8 * r * np.cos(t)], 1) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); add(Patch('rud_n', N, N[..., [2, 1]] * .3, 'skin', 'Rudder'))
        q = P[-1]; add(Patch('rud_t', np.stack([q * [-1, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'skin', 'Rudder'))
    for yk, z0, z1, fl in ((YR0, fin_cut(YR0, 0), fin_te(YR0), False), (YR1, fin_cut(YR1, 2), fin_te(YR1), True), (YH0, fin_cut(YH0, 1), fin_cut(YH0, 0), False), (YH1, fin_cut(YH1, 1), fin_cut(YH1, 2), True)): q = np.full(8, yk); P = fin_skin(q, np.linspace(float(z0) + .012, float(z1), 8)); W = np.stack([P * [-1, 1, 1], P]); add(Patch('rud_e', W, W[..., [2, 0]] * .3, 'dark', 'Rudder', flip=fl))


def build():
    PATCHES.clear(); body(); intake(); wing(); stab(); fin(); return PATCHES
