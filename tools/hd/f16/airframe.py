"""F-16V: all parts of the airframe as patches (kit/geom.py). The engine nozzle is fitted afterwards (tools/hd/nozzles.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, ZD, ZW, ZH, ZT, ZN, ZB, ZG0, ZG1, ZF0, ZF1, ZS, XR, XK, XT, NOZ
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, foil, tail_edge

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
GW = np.array([0, .0015, .006, .016, .036, .07, .12, .19, .28, .38, .49, .60, .71, .82, .92, 1.])          # along the chord of the wing, from the leading edge to the hinge
GT = np.array([0, .10, .28, .5, .72, .89, 1.])                                                                 # along the chord of a control surface
E = 1e-4
R_NOSE = [0, .004, .012, .03, .06, .11, .18, .28, .42, .6, .82, 1.08, 1.36, 1.6, 1.835, 2.05, 2.24, ZG0]
R_COCK = [ZG0, 2.363, 2.375, 2.40, 2.44, 2.50, ZS, 2.58, 2.70, 2.85, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0, 4.2, 4.36, 4.48, ZF0, 4.60, 4.63, 4.69, 4.79, 4.90, 5.0, 5.1, 5.2, 5.3, 5.36, 5.42, ZD - E, 5.55, 5.62, 5.67, 5.70, 5.714, ZG1]
R_MID = [ZG1, 5.82, 5.95, 6.1, 6.25, 6.4, 6.55] + [float(z) for z in ZW + GW * (ZH - ZW)]
R_AFT = [ZH + E, 10.1, 10.35, 10.6, 10.85, 11.05, 11.2, 11.30, 11.36, 11.39, 11.41, ZF1, 11.6, 11.85, 12.1, 12.35, 12.6, 12.8, ZB]
R_END = [ZB + E, 13.0, 13.05, 13.09, ZN]


# ---------------------------------------------------------------- chart coordinates across the body (see kit/geom.py loft); along it: z. The way under the conformal tank counts, not the one over it
def over(f, t): return np.where(np.asarray(t) > f['I'] + 1e-6, f['X'], 0.)
def c_front(z, f, t): return f['E'] - t - (f['X'] - over(f, t))          # forebody, upwards from the edge of the strake
def c_top(z, f, t): return t - over(f, t)                                  # back, deck, root of the wing: the distance from the centre line
def c_tank(z, f, t): return f['O'] - t                                     # conformal tank: from its outer edge upwards
def c_under(z, f, t): return f['C'] - t                                    # underside of strake, root of the wing and shelf: from the body outwards
def c_belly(z, f, t): return f['B'] - t                                    # air duct and engine bay: from the bottom line upwards


def loft(zs, groups, chart): return G.loft(zs, groups, S.outline, chart)
def edge(name, a, b, obj='Body', flip=False, chart='dark'): W = np.stack([a, b]); both(name, W, W[..., [0, 2]] * .3, chart, obj, split=False, flip=flip)
def rows(x, z0, z1, g): x = np.asarray(x, float); return np.repeat(x[None], len(g), 0), z0 + g[:, None] * (z1 - z0)
def length(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def nose_of(name, a, b, obj, r=1.0, n=7, chart='dark'):
    """rounded front of a control surface between the front edges a (above) and b"""
    m, h = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(h, axis=1)[:, None]; f = np.array([0, 0, -1.]) * k * r; P = np.array([m + h * np.sin(t) + f * np.cos(t) for t in np.radians(np.linspace(90, -90, n))]); both(name, P, P[..., [0, 1]] * .3, chart, obj, split=False, flip=True)


NV = 13          # columns from the shoulder of the air duct to the bottom line


def body():
    lo = [('E2', 'C', 7), ('C', 'B', 9)]; N, UN = loft(R_NOSE, [('T', 'I', 10), ('O', 'K', 4), ('K', 'L', 1), ('L', 'E', 4)] + lo, c_front); N[0] = [0, 0, -.001]; both('nose', N, UN, 'front')
    F, UF = loft(R_COCK, [('G', 'I', 10)], c_front); both('front', F, UF, 'front'); F, UF = loft(R_COCK, [('O', 'K', 4), ('K', 'L', 1), ('L', 'E', 4)], c_front); both('strake', F, UF, 'front'); zd = [z for z in R_COCK if z < ZD]; F, UF = loft(zd, lo, c_front); both('keel', F, UF, 'front')
    zs = R_MID + R_AFT; T, UT = loft(zs + R_END, [('T', 'I', 10)], c_top); both('spine', T, UT, 'top')
    W, UW = loft(R_MID, [('O', 'K', 4), ('K', 'L', 1), ('L', 'E', 4)], c_top); both('deck', W, UW, 'top'); H, UH = loft(R_AFT, [('O', 'K', 4)], c_top); both('shelf', H, UH, 'top')
    zu = [ZD] + [z for z in R_COCK if z > ZD]; U, UU = loft(zu[:-1] + R_MID, [('E2', 'J', 3), ('J', 'C', 4)], c_under); both('under', U, UU, 'under', split=False); A, UA = loft(R_AFT, [('E2', 'C', 4)], c_under); A[0] = U[-1, 3:]; both('undera', A, UA, 'under', split=False)
    B, UB = loft(zu[:-1] + zs + R_END, [('C', 'V', 4), ('V', 'B', NV)], c_belly); both('belly', B, UB, 'belly', split=False)
    zt = [z for z in R_COCK + R_MID[1:] + R_AFT if ZF0 - E <= z <= ZF1 + E]; C, UC = loft(zt, [('I', 'O', 20)], c_tank); both('tank', C, UC, 'tank')
    # the front of the flaperon's bay, the side of the shelf, its rear end
    q = W[-1, 4:]; l = U[-1, 3::-1]; r = np.stack([q[:, 0], np.interp(q[:, 0], l[:, 0], l[:, 1]), q[:, 2]], 1); edge('bay_f', q, r)
    a, b = H[:, -1], A[:, 0]; P = np.stack([a, b], 1); both('side', P, P[..., [2, 1]], 'side', split=False); edge('shelf_e', H[-1], A[-1, ::-1])
    R, _ = loft(R_END, [('I', 'C', 3)], c_top); both('bay_s', R, R[..., [2, 1]] * .3, 'dark', split=False)
    # rear end round the nozzle
    e = np.concatenate([T[-1], R[-1, 1:], B[-1, 1:]]); d = e[:, :2] - NOZ; i = np.c_[NOZ + d / np.linalg.norm(d, axis=1)[:, None] * .588, e[:, 2]]; j = i - [0, 0, .20]; both('rim', np.stack([e, i]), np.stack([e, i])[..., :2] * .3, 'dark', split=False); both('gap', np.stack([i, j]), np.stack([i, j])[..., [2, 1]] * .3, 'dark', split=False); fan('gap_e', np.array([*NOZ, ZN - .20]), j, 'dark', flip=True)
    return F[-1, 7:], B[0], F[-1, :8], U[0]


# ---------------------------------------------------------------- air intake: a wide mouth under the forebody; its upper lip is a thin plate that reaches further forward and keeps the slow air along the body out
LIP = np.array([(.706, -.096, 4.135), (.727, -.116, 4.132), (.737, -.150, 4.132), (.734, -.195, 4.135), (.692, -.270, 4.147), (.624, -.350, 4.165), (.500, -.455, 4.187), (.345, -.538, 4.205), (.190, -.585, 4.215), (.080, -.602, 4.220), (0, -.605, 4.220)])
PLATE = np.array([(0, -.066, 3.900), (.13, -.066, 3.900), (.26, -.067, 3.901), (.39, -.068, 3.904), (.50, -.069, 3.909), (.575, -.070, 3.917), (.612, -.072, 3.930), (.660, -.084, 4.030)])          # its front edge and the slanting side edge
RISE = K({3.9: 0, 4.15: 0, 4.4: .03, 4.75: .42, 5.2: .83, ZD: 1})
FAN, RF, ZF = np.array([0, .20]), .455, 8.9                                 # face of the engine's fan


def inset(p, off):
    """a closed ring of points (seen in the plane of a section) moved inwards"""
    n = len(p); d = np.zeros((n, 2)); q = p[:, :2]
    for k in range(n): u, v = q[k] - q[k - 1], q[(k + 1) % n] - q[k]; u, v = u / np.hypot(*u), v / np.hypot(*v); m = u + v; m /= max(np.hypot(*m), .5); d[k] = np.array([m[1], -m[0]]) / max(float(m @ u), .5)
    r = p.copy(); r[:, :2] += d * np.broadcast_to(np.asarray(off, float), (n,))[:, None]; return r


def intake(top, side, edge0, under):
    """top: the last row of the forebody's underside from the corner to the middle; side: the first row of the body behind the step; edge0, under: the same two rows further out, below the strake"""
    end = side[4:]; s = length(LIP); u = length(end); q = np.stack([np.interp(u / u[-1], s / s[-1], LIP[:, k]) for k in range(3)], 1); m = len(PLATE); px = PLATE[:, 0]
    A = np.concatenate([PLATE, q]); roof = np.stack([px / LIP[0, 0] * end[0, 0], np.full(m, end[0, 1]) - .004 * (1 - px / .7), np.full(m, ZD)], 1); D = np.concatenate([roof, end]); n = len(A)
    ring = lambda P: np.concatenate([P, P[-2:0:-1] * [-1, 1, 1]])          # with the left half
    def full(z): w = RISE(z)[:, None]; r = lerp(A, D, w); r[:, 2] = z; return r
    T, IN = .010, .030; e = lambda g, w: 1 - np.sqrt(1 - (1 - min(g / w, 1)) ** 2); Q = [inset(ring(full(A[:, 2] + g)), T * e(g, .034))[:n] for g in (0, .002, .007, .017, .034)]; lip = Q[0]; Q += [full(lerp(A[:, 2] + .034, ZD, g)) for g in (.08, .18, .30, .42, .55, .68, .84, 1.)]; Q = np.array(Q); Q[-1] = D
    v = length(D); both('cowl', Q[:, m:], np.stack([Q[:, m:, 2], np.repeat(v[None, m:], len(Q), 0) * -1 + v[-1]], -1), 'belly', split=False, soft=('row0',)); both('plate', Q[:, :m + 1], Q[:, :m + 1][..., [2, 0]] * .3, 'skin', split=False, soft=('row0',))
    # step in front of the fairing beside the air duct, wedge that parts the slow air above the intake
    b = np.concatenate([side[[0, 2, 4]], np.stack([np.interp(np.linspace(1, 0, len(top) - 2)[1:] * end[0, 0], roof[:, 0], roof[:, k]) if k else np.linspace(1, 0, len(top) - 2)[1:] * end[0, 0] for k in range(3)], 1)]); edge('step', top, b, chart='skin'); edge('step_o', edge0, under, chart='skin')
    z = np.array([4.10, 4.13, 4.25, 4.45, 4.7, 5.0, 5.25, ZD]); x = np.interp(z, [4.10, 4.13, 4.25, 4.7, ZD], [0, .05, .14, .38, .600]); P = np.array([[(a, lerp(-.080, end[0, 1] - .004, float(RISE(c))) - .004, c), (a, float(S.keel(c, a)) + .012, c)] for a, c in zip(x, z)]); both('wedge', P, P[..., [2, 1]] * .3, 'skin', split=False, flip=True)
    # inside: from the lips to the round face of the engine
    W = [lip]; deep = np.where(np.arange(n) < m, .056, IN); deep[m:m + 3] = [.046, .038, .033]
    for g in (.004, .015, .035): W.append(inset(ring(full(A[:, 2] + g)), np.concatenate([d := T + (IN - T) * np.sqrt(1 - (1 - min(g / .035, 1)) ** 2) * np.ones(n), d[-2:0:-1]]))[:n])
    F0 = inset(ring(full(np.full(n, 4.6))), np.concatenate([deep, deep[-2:0:-1]]))[:n]; F1 = inset(ring(D), np.concatenate([deep + .012, (deep + .012)[-2:0:-1]]))[:n]
    W.append(inset(ring(full(A[:, 2] + .15)), np.concatenate([deep, deep[-2:0:-1]]))[:n]); base = A[:, 2] + .15
    for g in (.3, .65, 1.): z = lerp(base, 5.0, g); r = lerp(F0, F1, RISE(z)[:, None] * .9); r[:, 2] = z; W.append(r)
    X = W[-1]; C = np.array([0, -.20]); o = X[:, :2] - C; h = np.unwrap(np.arctan2(o[:, 1], o[:, 0]))
    for g in (.10, .22, .36, .50, .64, .78, .90, 1.): w = float(smooth(.05, 1, g)); r = lerp(o, np.stack([RF * np.cos(h), RF * np.sin(h)], 1), float(smooth(0, .9, g))); W.append(np.c_[lerp(C, FAN, w) + r, np.full(n, lerp(5.0, ZF, g))]); W[-1][[0, -1], 0] = 0
    W = np.array(W); v = length(W[5]); both('duct', W, np.stack([W[..., 2], np.repeat(v[None], len(W), 0)], -1), 'ductin', split=False, flip=True)
    a = np.linspace(np.pi / 2, -np.pi / 2, 19); P = np.array([np.stack([FAN[0] + r * np.cos(a), FAN[1] + r * np.sin(a), np.full(19, c)], 1) for r, c in ((RF + .02, ZF), (.36, ZF - .01), (.20, ZF - .02), (.12, ZF - .12), (0, ZF - .22))]); P[..., 0] = np.maximum(P[..., 0], 0); both('fan', P, P[..., :2] - FAN, 'fan', split=False)


# ---------------------------------------------------------------- wings: fixed part up to the hinge, one flaperon on each side, outer part behind it
XJ, GAP = 3.69, .006          # outer end of the flaperon
XW = np.array([XR, 1.62, 1.95, 2.3, 2.7, 3.1, 3.42, XJ])
XO = np.array([XJ, 3.9, 4.12, 4.35, 4.5, XT])
def hinge(x): return ZH + np.maximum(np.asarray(x, float) - XR, 0) * .134


def surface(name, X, Z, obj='Body', soft=(), flip=False):
    """both sides of the wing over the plan points (X, Z)"""
    u, l = S.wing_y(X, Z); out = []
    for up, c in ((True, 'wingU'), (False, 'wingL')): P = np.stack([X, u if up else l, Z], -1); both(name + '_' + 'lu'[up], P, P[..., [2, 0]], c, obj, flip=(not up) != flip, soft=soft, split=up); out.append(P)
    return out


def wing():
    X, Z = rows(XW, S.wing_le(XW), hinge(XW), GW); u, l = surface('wing', X, Z, soft=('row0',)); a, c = u[-1], l[-1]; both('wing_spar', np.stack([a, (a + c) / 2 + [0, 0, -.03], c]), np.stack([a, a, c])[..., [0, 1]] * .3, 'dark', split=False)
    h = hinge(XO); X = np.repeat(XO[None], 21, 0); Z = np.concatenate([S.wing_le(XO) + GW[:, None] * (h - S.wing_le(XO)), h + np.array([.28, .52, .76, .92, 1.])[:, None] * (S.wing_te(XO) - h)]); U, L = surface('tip', X, Z, soft=('row0',)); edge('tip_in', U[15:, 0], L[15:, 0]); edge('tip_te', U[-1], L[-1], chart='skin'); edge('tip_end', U[:, -1], L[:, -1], flip=True, chart='skin')
    x = np.array([XK + GAP, 1.39, 1.75, 2.15, 2.55, 2.95, 3.35, XJ - GAP]); X, Z = rows(x, hinge(x) + .012, S.wing_te(x), GT); u, l = surface('ail', X, Z, 'Ail'); nose_of('ail_n', u[0], l[0], 'Ail', .55); edge('ail_e0', u[:, 0], l[:, 0], 'Ail', chart='skin'); edge('ail_e1', u[:, -1], l[:, -1], 'Ail', True, 'skin'); edge('ail_te', u[-1], l[-1], 'Ail', chart='skin')


# ---------------------------------------------------------------- tailplanes: one piece each, 10 degrees of anhedral, outer rear corner cut off
XS, XE = 1.097, 2.91
STAB_G = np.array([0, .002, .008, .022, .05, .10, .17, .26, .36, .47, .58, .69, .80, .89, .96, 1.])
def stab_y(x): return .365 - .1763 * (np.asarray(x, float) - XK)
def stab_le(x): return 11.70 + (np.asarray(x, float) - XS) * .8391          # 40 degrees, like the wing
def stab_te(x): return np.interp(x, [1.0, 2.57, XE], [14.13, 14.13, 13.92])
def stab_h(x, z): f = np.clip((z - stab_le(x)) / np.maximum(stab_te(x) - stab_le(x), 1e-6), 0, 1); return np.interp(x, [XS, XE], [.138, .026]) * .5 * foil(f) + .003 * tail_edge(f)


def stab():
    x = np.array([XS, 1.3, 1.55, 1.85, 2.15, 2.4, 2.58, 2.70, 2.80, 2.87, 2.898, XE]); X, Z = rows(x, stab_le(x), stab_te(x), STAB_G); H = stab_h(X, Z) * np.sqrt(np.clip(1 - np.clip(1 - (XE - X) / .014, 0, 1) ** 2, .02, 1)); U, L = np.stack([X, stab_y(X) + H, Z], -1), np.stack([X, stab_y(X) - H, Z], -1)
    both('stab_u', U, U[..., [2, 0]], 'stabU', 'Stab', soft=('row0',), split=False); both('stab_l', L, L[..., [2, 0]], 'stabL', 'Stab', flip=True, soft=('row0',), split=False); edge('stab_e0', U[:, 0], L[:, 0], 'Stab', chart='skin'); edge('stab_e1', U[:, -1], L[:, -1], 'Stab', True, 'skin'); edge('stab_te', U[-1], L[-1], 'Stab', chart='skin')


# ---------------------------------------------------------------- base of the fin: a ridge that grows out of the spine and ends behind the engine as the housing of the brake parachute
RIDGE_T = K({8.92: 1.030, 9.0: 1.050, 9.2: 1.083, 9.4: 1.120, 9.77: 1.200, 10.13: 1.300, 10.5: 1.400, 10.8: 1.488, 11.0: 1.545, 11.11: 1.568, 11.28: 1.568, 11.8: 1.545, 12.27: 1.540, 13.35: 1.552, 13.8: 1.558, 14.05: 1.547, 14.18: 1.520})
RIDGE_W = K({8.92: .020, 9.2: .066, 9.6: .108, 10.2: .145, 10.8: .165, 11.5: .178, 12.5: .183, 13.2: .180, 13.8: .160, 14.18: .142})
RIDGE_B = K({8.92: .98, 12.4: .98, 12.7: 1.015, 12.95: 1.052, 13.3: 1.052, 13.76: 1.075, 14.05: 1.095, 14.18: 1.118})
RIDGE_M = K({8.92: 1.02, 9.6: 1.03, 12.4: 1.04, 13.0: 1.20, 13.6: 1.32, 14.18: 1.33})          # height of the widest place
ZR = 14.18


def ridge_ring(z, k=0, n=19):
    """outline of the ridge from the top centre to the bottom centre, k metres inside its surface"""
    t, w, b, m = (float(f(z)) for f in (RIDGE_T, RIDGE_W, RIDGE_B, RIDGE_M)); a = np.radians(np.linspace(90, -90, n)); c, s = np.cos(a), np.sin(a); e = lerp(2.25, 2.9, float(smooth(11, 13.4, z))); q = np.where(s > 0, e, 3.0); return np.stack([(w - k) * np.abs(c) ** (2 / q), m + np.where(s > 0, t - m - k, m - b - k) * np.sign(s) * np.abs(s) ** (2 / q), np.full(n, z)], 1)


def ridge():
    Z = np.array([8.92, 8.96, 9.03, 9.15, 9.3, 9.5, 9.75, 10.0, 10.3, 10.6, 10.85, 11.0, 11.12, 11.3, 11.6, 12.0, 12.4, 12.7, 12.95, 13.2, 13.45, 13.65, 13.85, 14.0, 14.10, 14.155, ZR]); P = np.array([ridge_ring(z) for z in Z]); s = length(P[14]); both('ridge', P, np.stack([P[..., 2], 1.545 - np.repeat(s[None], len(P), 0)], -1), 'ridge', flip=False)
    a, b = ridge_ring(ZR), ridge_ring(ZR, .016); c = b - [0, 0, .10]; both('ridge_r', np.stack([a, b]), np.stack([a, b])[..., :2] * .3, 'skin', split=False); both('ridge_i', np.stack([b, c]), np.stack([b, c])[..., [2, 1]] * .3, 'dark', split=False)
    p = np.linspace(0, 1, 4)[:, None, None]; C = np.array([0, 1.32, ZR - .035]); W = C + (c - C) * (1 - p) ** .7; W[..., 2] = ZR - .10 + .07 * np.sqrt(np.clip(1 - (1 - p[..., 0]) ** 2, 0, 1)); both('chute', W, W[..., :2], 'chute', split=False)


# ---------------------------------------------------------------- fin, rudder, cap
YR0, YR1 = 1.572, 3.488          # rudder: lower and upper end
def fin_le(y): return 11.112 + (np.asarray(y, float) - 1.572) * 1.0578
def fin_te(y): return 13.505 + (np.asarray(y, float) - 1.568) * .4665
def fin_cut(y): return 12.807 + (np.asarray(y, float) - 1.552) * .612          # hinge of the rudder
FIN_T = K({1.4: .134, 1.572: .128, 2.2: .098, 2.9: .066, 3.65: .042})


def fin_skin(y, z):
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); le, te = fin_le(y), fin_te(y); f = np.clip((z - le) / (te - le), 0, 1); return np.stack([FIN_T(y) * .5 * foil(f) + .003 * tail_edge(f), y, z], -1)


def fin():
    g = np.array([0, .0015, .006, .016, .038, .08, .14, .22, .32, .43, .55, .67, .79, .90, 1.]); h = np.array([0, .12, .3, .5, .72, .9, 1.]); y = np.array([1.44, 1.572, 1.85, 2.2, 2.55, 2.9, 3.2, 3.50])
    z = fin_le(y) + g[:, None] * (fin_cut(y) - fin_le(y)); P = fin_skin(y, z); both('fin', P, P[..., [2, 1]], 'fin', soft=('row0',), flip=True); q = P[-1]; both('fin_spar', np.stack([q * [0, 1, 1] - [0, 0, .03], q]), np.stack([q, q])[..., [2, 1]] * .3, 'dark', split=False)
    # above the rudder: the tip, whose edge is round in front and goes over into the cap
    v = np.array([0, .35, .7, .88, .96, 1.]); g2 = np.array([0, .003, .012, .035, .08, .15, .25, .37, .50, .64, .78, .90, .97, 1.]); Y = 3.50 + v * .150; Z = fin_le(Y) + g2[:, None] * (fin_te(3.50) - fin_le(Y)); P = fin_skin(Y, Z); P[..., 0] *= np.sqrt(np.clip(1 - np.clip(1 - (3.6505 - P[..., 1]) / .018, 0, 1) ** 2, 0, 1)); both('fint', P, P[..., [2, 1]], 'fin', soft=('row0',), flip=True); q = P[-1]; both('fint_t', np.stack([q * [0, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'skin', split=False)
    y = np.array([YR0, 1.85, 2.2, 2.55, 2.9, 3.2, YR1]); z0 = fin_cut(y) + .010; z = z0 + h[:, None] * (fin_te(y) - z0); P = fin_skin(y, z); a = Patch('rud_R', P, P[..., [2, 1]], 'fin_R', 'Rudder', flip=True); add(a, a.mirror('fin_L', 'Rudder', 'rud_L')); r = P[0, :, 0]; N = np.array([np.stack([r * np.sin(t), y, z[0] - .8 * r * np.cos(t)], 1) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); add(Patch('rud_n', N, N[..., [2, 1]] * .3, 'dark', 'Rudder'))
    q = P[-1]; add(Patch('rud_t', np.stack([q * [-1, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'skin', 'Rudder'))
    for k, fl in ((0, False), (-1, True)): q = P[:, k]; W = np.stack([q * [-1, 1, 1], q]); add(Patch('rud_e', W, W[..., [2, 0]] * .3, 'dark', 'Rudder', flip=fl))
    # cap: a box with round edges, blunt at the rear
    Z = np.array([13.36, 13.42, 13.52, 13.66, 13.80, 13.92, 14.1, 14.35, 14.49, 14.518, 14.53]); lo = K({13.36: 3.640, 13.66: 3.600, 13.92: 3.525, 14.1: 3.512, 14.53: 3.520}); w = K({13.36: .008, 13.66: .028, 13.92: .042, 14.2: .046, 14.49: .046, 14.53: .036}); a = np.radians(np.linspace(90, -90, 13)); R = []
    for c in Z: u, d = 3.652 + (c - 13.36) * .015, float(lo(c)); m, b = (u + d) / 2, (u - d) / 2 * (1 if c < 14.5 else .97 if c < 14.525 else .86); R.append(np.stack([float(w(c)) * np.cos(a) ** .55, m + b * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .55, np.full(13, c)], 1))
    P = np.array(R); P[..., 0][:, [0, -1]] = 0; s = length(P[6]); both('cap', P, np.stack([P[..., 2], 3.66 - np.repeat(s[None], len(P), 0)], -1), 'fin', split=True); fan('cap_e', np.array([0, 3.596, 14.532]), P[-1], 'skin', flip=True)


def ventral():
    """the two fins under the rear body"""
    A, B, C, D = (np.array(p) for p in ((.490, -.330, 10.060), (.420, -.235, 11.447), (.606, -.988, 10.429), (.550, -.768, 11.448)))          # root in front and behind, lower edge in front and behind
    g, v = STAB_G, np.array([-.12, 0, .3, .6, .85, .96, .99, 1.]); G_, V = g[:, None, None], v[None, :, None]; M = lerp(lerp(A, B, G_), lerp(C, D, G_), V); n = np.cross(C - A, B - A); n /= np.linalg.norm(n); n = n if n[0] > 0 else -n
    H = .5 * lerp(.050, .030, v)[None] * foil(g)[:, None] + .003 * tail_edge(g)[:, None]; H = H * np.sqrt(np.clip(1 - np.clip(1 - (1 - v) * .62 / .012, 0, 1) ** 2, 0, 1)); U = np.stack([M[..., 2], M[..., 1]], -1)
    for s, c in ((1, 'O'), (-1, 'I')): P = M + (s * H)[..., None] * n; both('vent' + c, P, U, 'vent', split=False, flip=s < 0, soft=('row0',))
    a, b = (M[-1] + (s * H[-1])[:, None] * n for s in (-1, 1)); edge('vent_te', b, a, chart='skin')


def brakes():
    """the split air brakes behind the shelves, beside the nozzle: an upper and a lower plate on each side, closed (moving parts)"""
    z = np.array([0, .03, .12, .3, .5, .7, .86, .96, 1.]); x1 = 1.070; H, A = (S.outline(ZB) for _ in 'ab'); P, s, f = H; yu = lambda x: np.interp(x, *at(P, s, np.linspace(f['O'], f['K'], 12)).T); q = at(P, s, np.linspace(f['C'], f['E2'], 12)); yl = lambda x: np.interp(x, *q[np.argsort(q[:, 0])].T); Z = ZB + .010 + z * .99; mid = lerp(.372, .368, z)
    xi = lambda c: np.interp(c, [ZB, 13.3, 13.95], [.655, .662, .690]); g = np.array([0, .04, .2, .5, .8, .96, 1.])
    for name, y0, y1, o in (('BrakeU', yu, .384, 1), ('BrakeD', yl, .352, -1)):
        X = np.array([lerp(xi(c), x1, g) for c in Z]); Y = np.array([lerp(y0(x), y1, k) for x, k in zip(X, z)]) + o * (.018 * np.sin(np.pi * np.clip(z, 0, 1)) ** .8)[:, None]; O = np.stack([X, Y, np.repeat(Z[:, None], len(g), 1)], -1); both(name.lower(), O, O[..., [2, 0]], 'brakeU' if o > 0 else 'brakeL', name, flip=o < 0, split=False)
        I = O.copy(); I[..., 1] = np.where((O[..., 1] - mid[:, None]) * o > .018, O[..., 1] - o * .018, mid[:, None] + o * .001); I[..., 1] = np.where(z[:, None] < .05, mid[:, None] + o * .001, I[..., 1]); both(name.lower() + '_in', I, O[..., [2, 0]], 'brakein', name, flip=o > 0, split=False)
        for a, b, fl in ((O[:, 0], I[:, 0], o < 0), (O[:, -1], I[:, -1], o > 0), (O[0], I[0], o > 0), (O[-1], I[-1], o < 0)): edge(name.lower() + '_e', a, b, name, fl, 'skin')


def build(): PATCHES.clear(); intake(*body()); wing(); stab(); ridge(); fin(); ventral(); brakes(); return PATCHES
