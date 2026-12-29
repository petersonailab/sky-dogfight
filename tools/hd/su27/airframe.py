"""Su-27: all parts of the airframe as patches (kit/geom.py). The engine nozzles are fitted afterwards (tools/hd/nozzles.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, ZD, ZW, ZH, ZT, ZN, ZE, XR, XT, NOZ
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, foil, tail_edge

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
GW = np.array([0, .0015, .006, .016, .036, .07, .12, .19, .28, .38, .49, .60, .71, .82, .92, 1.])          # along the chord of the wing, from the leading edge to the hinge
GT = np.array([0, .10, .28, .5, .72, .89, 1.])                                                                 # along the chord of a control surface
R_NOSE = [0, .004, .012, .03, .06, .11, .18, .28, .42, .6, .82, 1.08, 1.36, 1.66, 1.98, 2.3, 2.5, 2.67, 2.85, 3.02, 3.16, 3.28, S.ZWS]
R_COCK = [S.ZWS, 3.413, 3.42, S.ZG0, 3.434, 3.442, 3.455, 3.475, 3.505, 3.55, 3.61, 3.70, 3.82, 3.95, 4.1, 4.26, 4.42, 4.58, 4.75, 4.95, 5.2, 5.4, 5.6, 5.8, 6.0, 6.2, 6.30, 6.36, 6.40, 6.42, 6.432, 6.438, S.ZG1, 6.52, 6.65, 6.8, 6.93, 7.05, 7.13, 7.2, 7.25, 7.28]
R_MID = [7.28, 7.5, 7.75, 8.0, 8.25, 8.5, 8.7, 8.85, 9.0, 9.2, 9.4, 9.55, 9.7, 9.85, 9.97, 10.05, 10.11, 10.2, 10.3, 10.40, 10.475]
R_ROOT = [float(z) for z in ZW + GW * (ZH - ZW)] + [14.97, 15.21, 15.46, ZT]
R_AFT = [15.79, 15.93, 16.12, 16.4, 16.7, 17.0, 17.3, 17.6, 17.9, 18.15, 18.4, 18.6, ZN]
R_STING = [ZN + 1e-4, 18.95, 19.2, 19.45, 19.7, 20.0, 20.3, 20.6, 20.85, 20.95, 21.04, 21.06, 21.15, 21.3, 21.45, 21.6, 21.72, 21.81, 21.87, 21.91, ZE - 1e-3]
i_ = min(range(len(R_ROOT)), key=lambda i: abs(R_ROOT[i] - ZD)); R_ROOT[i_] = ZD
BRAKE = (9.2, R_ROOT[9])                   # the air brake covers the middle of the back between these rows


# ---------------------------------------------------------------- chart coordinates across the body (see kit/geom.py loft); along it: z
def c_front(z, f, t): return f['E'] - t            # nose and cockpit, upwards from the edge of the strakes
def c_top(z, f, t): return t                       # back, deck: the distance from the centre line
def c_under(z, f, t): return t - f['E2']           # underside of strake, root of the wing, boom: from the edge inwards
def c_nac(z, f, t): return t - f['N']              # engine bay: from its outer lower corner, up the outer wall negative


def loft(zs, groups, chart): return G.loft(zs, groups, S.outline, chart)
def edge(name, a, b, obj='Body', flip=False, chart='dark'): W = np.stack([a, b]); both(name, W, W[..., [0, 2]] * .3, chart, obj, split=False, flip=flip)
def rows(x, z0, z1, g): x = np.asarray(x, float); return np.repeat(x[None], len(g), 0), z0 + g[:, None] * (z1 - z0)
def length(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def nose_of(name, a, b, obj, r=1.0, n=7, chart='dark'):
    """rounded front of a control surface between the front edges a (above, or outboard) and b"""
    m, h = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(h, axis=1)[:, None]; f = np.array([0, 0, -1.]) * k * r; P = np.array([m + h * np.sin(t) + f * np.cos(t) for t in np.radians(np.linspace(90, -90, n))]); both(name, P, P[..., [0, 1]] * .3, chart, obj, split=False, flip=True)


def onto(q, L):
    """points of the sting's first row moved to the nearest place of the body's rear outline, where that is close by"""
    a, b = L[:-1], L[1:]; d = b - a; o = q.copy(); o[:, 2] = ZN
    for k, p in enumerate(q[:, :2]):
        t = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1)[:, None]; c = a + d * t; i = np.argmin(np.hypot(*(c - p).T))
        if np.hypot(*(c[i] - p)) < .03: o[k, :2] = c[i]
    return o


BOOM_C = (2.045, .24)                        # middle of the boom's end
LOW = [('E2', 'C', 6), ('C', 'Q', 5), ('Q', 'B', 4)]
UP = [('T', 'A', 6), ('A', 'H', 6), ('H', 'P', 4), ('P', 'V', 5), ('V', 'E', 5)]


def body():
    N, UN = loft(R_NOSE, [('T', 'H', 9), ('H', 'E', 5)] + LOW, c_front); F, UF = loft(R_COCK, [('G', 'S', 8), ('S', 'H', 9), ('H', 'E', 5)] + LOW, c_front); N[0] = [0, 0, -.001]; F[0, 8:] = N[-1]; F[0, :8] = N[-1, 0]; both('nose', N, UN, 'front'); both('front', F, UF, 'front')
    zs = R_MID + R_ROOT + R_AFT; T, UT = loft(zs, UP, c_top); i0, i1 = zs.index(BRAKE[0]), zs.index(BRAKE[1]); m = np.zeros((len(zs) - 1, T.shape[1] - 1), bool); m[i0:i1, :6] = True; both('top', T, UT, 'top', skip=m); brake(T[i0:i1 + 1, :7], UT[i0:i1 + 1, :7])
    zu = [z for z in zs if z < ZD - 1e-6] + [ZD - 1e-4]; U, UU = loft(zu, [('E2', 'F', 8), ('F', 'C', 5), ('C', 'Q', 5), ('Q', 'B', 4)], c_under); both('under', U, UU, 'under', split=False)
    zn = [z for z in zs if z >= ZD - 1e-6]; L, UL = loft(zn, [('E2', 'F', 8), ('F', 'C', 5)], c_under); D, UD = loft(zn, [('C', 'N', 8), ('N', 'M', 7), ('M', 'R', 7), ('R', 'B', 4)], c_nac); both('flank', L, UL, 'under', split=False); both('nac', D, UD, 'nac', split=False)
    k = [i for i, z in enumerate(zs) if ZH - 1e-6 <= z <= ZT + 1e-6]; j = [zn.index(zs[i]) for i in k]; W = np.stack([T[k, -1], L[j, 0]]); both('rootw', W, W[..., [2, 1]] * .3, 'dark', split=False, flip=True)          # the body's side beside the flaperon
    # rear end of the engine bay round the nozzle, black caps of the booms
    a, b = 10, 21; e = np.concatenate([T[-1, a:b + 1], L[-1, 13:], D[-1, 1:25], [[x, y, ZN] for x, y in ((.29, .10), (.28, .22), (.28, .34))], T[-1, a:a + 1]]); d = e[:, :2] - NOZ; r = np.linalg.norm(d, axis=1)[:, None]; i = np.c_[NOZ + d / r * .575, e[:, 2]]; both('rim', np.stack([e, i]), np.stack([e, i])[..., :2] * .3, 'dark', split=False); j = i - [0, 0, .20]; both('gap', np.stack([i, j]), np.stack([i, j])[..., [2, 1]] * .3, 'dark', split=False); fan('gap_e', np.array([*NOZ, ZN - .20]), j, 'dark', flip=True)
    p = np.concatenate([T[-1, b:], L[-1, 1:]]); p = np.concatenate([p, p[:1]]); m = np.array([*BOOM_C, ZN]); q = m + (p - m) * [.93, .93, 1] + [0, 0, .035]; w = m + (p - m) * [.80, .80, 1] + [0, 0, .055]; both('boom_e', np.stack([p, q, w]), np.stack([p, q, w])[..., :2] * .3, 'dark', split=False); fan('boom_f', m + [0, 0, .055], w, 'dark', flip=True)
    # sting
    Q, UQ = loft(R_STING, [('T', 'H', 7), ('H', 'E', 4), ('E', 'R', 4), ('R', 'B', 7)], c_top); Q[0] = onto(Q[0], S.outline(ZN)[0]); both('sting', Q, UQ, 'sting', split=False); fan('sting_e', np.array([0, .37, ZE]), Q[-1], 'skin', flip=True)
    return T, L, D


def brake(P, U):
    """the air brake on the back: the skin, its inner side, the well under it (object of its own, turns about its front edge)"""
    n = P.shape[1]; g = np.linspace(0, 1, len(P))[:, None]; O = P; P = P.copy(); P[:, -1] = lerp(P[:, -1], P[:, -2], .007 / np.linalg.norm(P[:, -1] - P[:, -2], axis=1)[:, None]); P[0] = lerp(P[0], P[1], .007 / (P[1, 0, 2] - P[0, 0, 2])); P[-1] = lerp(P[-1], P[-2], .010 / (P[-1, 0, 2] - P[-2, 0, 2])); both('brake', P, U, 'top', 'Brake'); PATCHES[-1].obj = PATCHES[-2].obj = 'Brake'
    I = P - np.stack([np.zeros((len(P), n)), .026 + .034 * np.sin(np.pi * np.clip(g, .03, .97)) * (1 - np.linspace(0, 1, n)[None] ** 4), np.zeros((len(P), n))], -1); I[:, -1, 0] -= .010; I[-1, :, 2] -= .010; both('brake_in', I, np.stack([I[..., 2], np.repeat(U[:1, :, 1], len(P), 0)], -1), 'brakein', split=False, flip=True); PATCHES[-1].obj = PATCHES[-2].obj = 'Brake'
    for a, b, fl in ((P[:, -1], I[:, -1], True), (P[-1], I[-1], False), (P[0], I[0], True)): edge('brake_e', a, b, flip=fl, chart='skin'); PATCHES[-1].obj = PATCHES[-2].obj = 'Brake'
    d = .075 + .11 * np.sin(np.pi * np.clip(g, .06, .94)) ** .6; e = O[:, -1:]; f = np.array([[(x * .97, O[i, -1, 1] - .02 - d[i, 0], z) for x, z in np.stack([O[i, ::-1, 0], O[i, ::-1, 2]], 1)] for i in range(len(O))]); W = np.concatenate([e, f], 1)
    p = length(W[3]); both('well', W, np.stack([W[..., 2], np.repeat(p[None], len(W), 0)], -1), 'well', split=False, flip=True)
    for i, fl in ((0, True), (-1, False)): edge('well_e', O[i, ::-1], W[i, 1:], flip=fl)


# ---------------------------------------------------------------- air intakes: the lips are raked back, the upper one is a plate a hand's breadth below the strake
ZLO, ZLI = K({-.80: 10.33, -.70: 10.315, -.65: 10.30, -.37: 10.26, -.29: 10.07, -.02: 9.455, .25: 8.83}), K({-.80: 10.36, -.74: 10.30, -.62: 10.14, -.48: 9.90, .14: 8.95})          # front edge of the outer and of the inner wall over the height
def wall_o(y): return 1.420 + (.24 - np.asarray(y, float)) * .137
def wall_i(y): return .603 + (.14 - np.asarray(y, float)) * .222
FAN, RF, ZF = np.array([1.105, -.240]), .375, 12.7                                 # face of the engine's fan


def plate(x): return .14 + (np.asarray(x, float) - .603) * .135


def inset(p, off):
    """a closed ring of points (seen in the plane of a section) moved inwards"""
    n = len(p); d = np.zeros((n, 2)); q = p[:, :2]
    for k in range(n):          # neighbours that are not the same point
        i = k - 1
        while np.hypot(*(q[k] - q[i % n])) < .004: i -= 1
        j = k + 1
        while np.hypot(*(q[k] - q[j % n])) < .004: j += 1
        u, v = q[k] - q[i % n], q[j % n] - q[k]; u, v = u / np.hypot(*u), v / np.hypot(*v); m = u + v; m /= max(np.hypot(*m), .5); d[k] = np.array([m[1], -m[0]]) / max(float(m @ u), .5)
    r = p.copy(); r[:, :2] += d * np.broadcast_to(np.asarray(off, float), (n,))[:, None]; return r


def intake():
    # columns: down the outer wall, along the floor, up the inner wall, back outwards under the roof; at ZD they are the points of the body's outline
    P, s, f = S.outline(ZD); a = at(P, s, G.spread(P, s, f['C'], f['N'], 8)); b = at(P, s, G.spread(P, s, f['N'], f['M'], 7))[1:]; c = at(P, s, G.spread(P, s, f['M'], f['R'], 7))[1:]; up = np.array([(wall_o(y), y) for y in (.50, .42)]); dn = np.array([(wall_i(y), y) for y in (.22, .31)]); q = np.concatenate([up, a, b, c, dn]); n = len(q); no, ni = 2 + 8, 2 + 8 + 7
    y = q[:, 1]; k = np.clip((np.arange(n) - no) / 7, 0, 1); zl = np.where(np.arange(n) <= no, ZLO(np.minimum(y, .25)), np.where(np.arange(n) >= ni, ZLI(np.minimum(y, .14)), 0)); zl[no:ni + 1] = lerp(zl[no], zl[ni], np.linspace(0, 1, 8))
    lim = np.where(np.arange(n) < (no + ni) / 2, .25, .14); wx = np.where(np.arange(n) < no - 2, wall_o(np.minimum(y, lim)), np.where(np.arange(n) > ni + 2, wall_i(np.minimum(y, lim)), q[:, 0])); T = .011

    def ring(z):
        """the columns, each at its own height z"""
        r = smooth(8.95, 9.65, z); yy = np.minimum(y, lerp(lim, .6, r)); xx = np.where(np.arange(n) < no - 2, wall_o(yy), np.where(np.arange(n) > ni + 2, wall_i(yy), q[:, 0])); xx = lerp(xx, q[:, 0], smooth(10.25, ZD, z)); lift = np.maximum(S.BOX['yb'](np.maximum(z, 10.2)) - S.BOX['yb'](ZD), 0) * smooth(-.45, -.70, y); return np.c_[xx, yy + lift, z]
    xt = np.linspace(wall_i(.14), wall_o(.25), 9)[1:-1]; zt = lerp(float(ZLI(.14)), float(ZLO(.25)), np.linspace(0, 1, 9)[1:-1]); Z2 = np.concatenate([zl, zt])

    def full(z): return np.concatenate([ring(z[:n]), np.c_[xt, plate(xt), z[n:]]])
    Q = []
    for g in (0, .002, .007, .018, .036): Q.append(inset(full(Z2 + g), T * (1 - np.sqrt(1 - (1 - min(g / .036, 1)) ** 2))))
    lip = Q[0]; Q = [r[:n] for r in Q] + [ring(lerp(zl + .036, ZD, g)) for g in (.12, .26, .40, .54, .68, .84, 1.)]; Q = np.array(Q); Q[-1, 2:2 + 23, :2] = np.concatenate([a, b, c]); v = length(np.c_[q, 0 * y]); both('box', Q, np.stack([Q[..., 2], np.repeat(v[None] - v[no], len(Q), 0)], -1), 'nac', split=False, soft=('row0',))
    # upper side of the plate: it rises to the underside of the strake and closes the gap
    x = np.concatenate([[wall_i(.14)], xt, [wall_o(.25)]]); z0 = np.concatenate([[Z2[n - 1]], zt, [Z2[0]]]); R = []
    for g in (0, .002, .007, .018, .036): e = T * (1 - np.sqrt(1 - (1 - min(g / .036, 1)) ** 2)); R.append(np.c_[x + e * np.linspace(1, -1, 9), plate(x) - e, z0 + g])
    for g in (.12, .26, .42, .60, .80, 1.): z = lerp(z0 + .036, 9.72, g); r = smooth(8.95, 9.65, z); R.append(np.c_[x, plate(x) + .34 * r, z])
    R = np.array(R); both('plate', R, R[..., [2, 0]] * .3, 'skin', split=False, soft=('row0',))
    # inside: from the lips to the round face of the engine; the roof slopes down (movable ramp)
    IN = .032; W = [lip]
    for g in (.004, .015, .035): W.append(inset(full(Z2 + g), T + (IN - T) * np.sqrt(1 - (1 - min(g / .035, 1)) ** 2)))
    low, wo, wi = ring(np.full(n, 10.3)), np.arange(n) < no - 2, np.arange(n) > ni + 2
    for g in (.10, .24, .40, .56, .72, .86, 1.):
        z = lerp(Z2 + .035, 11.0, g); drop = lambda q: .20 * smooth(9.0, 10.4, q); a, b = .62, 1.44
        for _ in range(8): a, b = float(wall_i(plate(a) - drop(z[n - 1]))), float(wall_o(plate(b) - drop(z[0])))          # corners between the roof and the walls
        yy = np.where(np.arange(n) < (no + ni) / 2, np.minimum(low[:, 1], plate(b) - drop(z[0])), np.minimum(low[:, 1], plate(a) - drop(z[n - 1]))); xx = np.where(wo, wall_o(yy), np.where(wi, wall_i(yy), q[:, 0])); xr = np.linspace(a, b, 9)[1:-1]
        W.append(inset(np.concatenate([np.c_[xx, yy, z[:n]], np.c_[xr, plate(xr) - drop(z[n:]), z[n:]]]), IN)); W[-1][:, 0] += .036 * smooth(9.8, 10.8, z) * np.clip((1.05 - W[-1][:, 0]) / .3, 0, 1)
    E = W[-1]; C = np.array([1.09, -.30]); e = E[:, :2] - C; h = np.arctan2(e[:, 1], e[:, 0])
    for g in (.10, .24, .42, .62, .82, 1.): w = float(smooth(0, 1, g)); W.append(np.c_[lerp(C, FAN, w) + lerp(e, np.stack([RF * np.cos(h), RF * np.sin(h)], 1), float(smooth(-.05, .8, g))), np.full(len(e), lerp(11.0, ZF, g))])
    W = np.array(W); W = np.concatenate([W, W[:, :1]], 1); v = length(W[7]); both('duct', W, np.stack([W[..., 2], np.repeat(v[None], len(W), 0)], -1), 'ductin', split=False, flip=True)
    h = np.linspace(0, 2 * np.pi, 33); P = np.array([np.stack([FAN[0] + r * np.cos(h), FAN[1] + r * np.sin(h), np.full(33, z)], 1) for r, z in ((RF + .01, ZF), (.32, ZF - .01), (.19, ZF - .02), (.12, ZF - .12), (0, ZF - .22))]); both('fan', P, P[..., :2] - FAN, 'fan', split=False)


# ---------------------------------------------------------------- wings: fixed part up to the hinge, one flaperon on each side, outer part behind it
XJ, GAP = 5.29, .006          # outer end of the flaperon
XW = np.array([XR, 2.45, 2.8, 3.25, 3.75, 4.27, 4.78, XJ])
XO = np.array([XJ, 5.7, 6.15, 6.6, 7.0, XT])
def hinge(x): return 14.74 + (np.asarray(x, float) - 2.23) * .3541


def surface(name, X, Z, obj='Body', soft=(), flip=False):
    """both sides of the wing over the plan points (X, Z)"""
    u, l = S.wing_y(X, Z); out = []
    for up, c in ((True, 'wingU'), (False, 'wingL')): P = np.stack([X, u if up else l, Z], -1); both(name + '_' + 'lu'[up], P, P[..., [2, 0]], c, obj, flip=(not up) != flip, soft=soft, split=up); out.append(P)
    return out


def wing():
    X, Z = rows(XW, S.wing_le(XW), hinge(XW), GW); Z[:, 0] = R_ROOT[:16]; u, l = surface('wing', X, Z, soft=('row0',)); a, c = u[-1], l[-1]; both('wing_spar', np.stack([a, (a + c) / 2 + [0, 0, -.04], c]), np.stack([a, a, c])[..., [0, 1]] * .3, 'dark', split=False)
    h = hinge(XO); X = np.repeat(XO[None], 21, 0); Z = np.concatenate([S.wing_le(XO) + GW[:, None] * (h - S.wing_le(XO)), h + np.array([.28, .52, .76, .92, 1.])[:, None] * (S.wing_te(XO) - h)]); U, L = surface('tip', X, Z, soft=('row0',)); edge('tip_in', U[15:, 0], L[15:, 0]); edge('tip_te', U[-1], L[-1], chart='skin'); edge('tip_end', U[:, -1], L[:, -1], flip=True, chart='skin')
    x = np.array([2.23 + GAP, 2.5, 2.9, 3.35, 3.85, 4.35, 4.82, XJ - GAP]); X, Z = rows(x, hinge(x) + .012, S.wing_te(x), GT); u, l = surface('ail', X, Z, 'Ail'); nose_of('ail_n', u[0], l[0], 'Ail', .55); edge('ail_e0', u[:, 0], l[:, 0], 'Ail'); edge('ail_e1', u[:, -1], l[:, -1], 'Ail', True); edge('ail_te', u[-1], l[-1], 'Ail', chart='skin')


# ---------------------------------------------------------------- tailplanes: flat, one piece each, beside the booms; behind the boom's end they reach further inwards
YS = -.010
STAB_G = np.array([0, .002, .008, .022, .05, .10, .17, .26, .36, .47, .58, .69, .80, .89, .96, 1.])
def stab_le(x): return 16.51 + (np.asarray(x, float) - 2.24) * .9481
def stab_te(x): return np.interp(x, [2.22, 4.42, 4.94], [19.80, 20.04, 19.075])
def stab_h(x, z): f = np.clip((z - stab_le(x)) / np.maximum(stab_te(x) - stab_le(x), 1e-6), 0, 1); return np.interp(x, [2.2, 2.9, 4.42, 4.94], [.128, .112, .052, .016]) * .5 * foil(f) + .003 * tail_edge(f)


def stab():
    def skin(name, X, Z, H, flip=False):
        U, L = np.stack([X, YS + H, Z], -1), np.stack([X, YS - H, Z], -1); both(name + '_u', U, U[..., [2, 0]], 'stabU', 'Stab', soft=('row0',), flip=flip); both(name + '_l', L, L[..., [2, 0]], 'stabL', 'Stab', flip=not flip, soft=('row0',), split=False); return U, L
    x = np.array([2.262, 2.5, 2.85, 3.3, 3.8, 4.2, 4.42, 4.58, 4.72, 4.83, 4.90, 4.937]); X, Z = rows(x, stab_le(x), stab_te(x), STAB_G); U, L = skin('stab', X, Z, stab_h(X, Z)); edge('stab_e0', U[:, 0], L[:, 0], 'Stab', chart='skin'); edge('stab_e1', U[:, -1], L[:, -1], 'Stab', True, 'skin'); edge('stab_te', U[-1], L[-1], 'Stab', chart='skin')
    # the corner behind the boom
    x = np.array([1.90, 1.98, 2.07, 2.16, 2.262]); te = 18.79 + (x - 1.90) / .32 * 1.01; te[-1] = stab_te(2.262); g = np.array([0, .12, .3, .5, .7, .86, .95, 1.]); X, Z = rows(x, np.full(5, 18.785), te, g); H = stab_h(np.full(X.shape, 2.262), Z) * np.sqrt(np.clip((te - Z) / .16 + .03, 0, 1)); H[:, -1] = stab_h(2.262, Z[:, -1]); U, L = skin('stabc', X, Z, H); edge('stabc_f', U[0], L[0], 'Stab', True, 'skin'); edge('stabc_t', U[-1], L[-1], 'Stab', chart='skin')


# ---------------------------------------------------------------- fins, rudders, cooling air scoops at their feet, ventral fins
XF, YR0, YR1 = 2.155, .625, 2.90
def fin_le(y): return 14.95 + (np.asarray(y, float) - .92) * .863
def fin_te(y): return 18.17 + (np.asarray(y, float) - .55) * .0717
def fin_hinge(y): return 17.33 + (np.asarray(y, float) - .55) * .2255
def fin_top(z): return 3.975 - (np.asarray(z, float) - 17.585) * .263          # the tip slopes down to the rear
FIN_T = K({.3: .150, .9: .140, 2.0: .108, 3.0: .076, 3.98: .050})


def fin_skin(y, z, s):
    """point of the fin's outer (s = 1) or inner side; the edge at the tip is round"""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); f = np.clip((z - fin_le(y)) / (fin_te(y) - fin_le(y)), 0, 1); h = FIN_T(y) * .5 * foil(f) + .003 * tail_edge(f); h = h * np.sqrt(np.clip(1 - np.clip(1 - (fin_top(z) - y) / .022, 0, 1) ** 2, 0, 1)); return np.stack([XF + s * h, y, z], -1)


def fin():
    g = np.array([0, .002, .008, .022, .05, .10, .18, .28, .40, .54, .68, .82, .93, 1.]); h = np.array([0, .10, .28, .5, .72, .9, 1.]); y = np.array([.42, YR0 - .008, .90, 1.25, 1.65, 2.05, 2.5, YR1 + .008]); yr = np.array([YR0, .90, 1.25, 1.65, 2.05, 2.5, YR1]); v = np.array([0, .25, .5, .75, .90, .965, .990, 1.])
    def above(q, z0, z1):          # rows of the part above the rudder: from its height up to the sloping tip
        Y = np.zeros((len(q), len(v))); Z = np.zeros_like(Y)
        for i, a in enumerate(q):
            for j, b in enumerate(v):
                w = YR1 + .008 + b * 1.0
                for _ in range(30): z = z0(w) + a * (z1(w) - z0(w)); w = YR1 + .008 + b * (fin_top(z) - YR1 - .008)
                Y[i, j], Z[i, j] = w, z
        return Y, Z
    for s, c in ((1, 'finO'), (-1, 'finI')):
        z = fin_le(y) + g[:, None] * (fin_hinge(y) - fin_le(y)); P = fin_skin(y, z, s); both('fin' + c, P, P[..., [2, 1]], c, soft=('row0',), flip=s > 0, split=s > 0); Y, Z = above(g, fin_le, fin_hinge); P = fin_skin(Y, Z, s); both('fint' + c, P, P[..., [2, 1]], c, soft=('row0',), flip=s > 0, split=s > 0); Y, Z = above(h, fin_hinge, fin_te); P = fin_skin(Y, Z, s); both('finr' + c, P, P[..., [2, 1]], c, flip=s > 0, split=s > 0)
        yy = np.array([.42, YR0 - .008]); z = fin_hinge(yy) + h[:, None] * (fin_te(yy) - fin_hinge(yy)); P = fin_skin(yy, z, s); both('finb' + c, P, P[..., [2, 1]], c, flip=s > 0, split=s > 0); z0 = fin_hinge(yr) + .010; z = z0 + h[:, None] * (fin_te(yr) - z0); P = fin_skin(yr, z, s); both('rud' + c, P, P[..., [2, 1]], c, 'Rud', flip=s > 0, split=s > 0)
    yy = y[1:]; z = fin_hinge(yy); a, b = fin_skin(yy, z, -1), fin_skin(yy, z, 1); W = np.stack([a, (a + b) / 2 - [0, 0, .035], b]); both('fin_spar', W, W[..., :2] * .3, 'dark', split=False)
    for yk, fl in ((YR0 - .008, True), (YR1 + .008, False)): q = np.full(7, yk); z = fin_hinge(q) + h * (fin_te(q) - fin_hinge(q)); edge('fin_slot', fin_skin(q, z, -1), fin_skin(q, z, 1), flip=fl)
    for yk, fl in ((YR0, False), (YR1, True)): q = np.full(7, yk); z = fin_hinge(q) + .010 + h * (fin_te(q) - fin_hinge(q) - .010); edge('rud_e', fin_skin(q, z, -1), fin_skin(q, z, 1), 'Rud', fl)
    z = fin_hinge(yr) + .010; a, b = fin_skin(yr, z, 1), fin_skin(yr, z, -1); m, r = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(r, axis=1)[:, None]; N = np.array([m + r * np.sin(t) - [0, 0, 1.] * k * .55 * np.cos(t) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); both('rud_n', N, N[..., [2, 1]] * .3, 'dark', 'Rud', split=False)


def scoop():
    """air scoop in the foot of the fin's leading edge"""
    Z = np.array([14.835, 14.838, 14.85, 14.88, 14.95, 15.05, 15.2, 15.4, 15.6]); w = K({14.835: .078, 14.838: .083, 14.85: .086, 14.95: .088, 15.2: .086, 15.6: .060}); t = K({14.835: .895, 14.838: .900, 14.85: .905, 14.88: .908, 15.05: .905, 15.2: .895, 15.4: .860, 15.6: .800}); a = np.radians(np.linspace(0, 180, 15)); c, s = np.cos(a), np.sin(a); m = .45; b = .60
    ring = lambda z, W, H: np.stack([XF + W * np.sign(c) * np.abs(c) ** m, b + H * s ** m, np.full(15, z)], 1); P = np.array([ring(z, float(w(z)), float(t(z)) - b) for z in Z]); both('scoop', P, P[..., [2, 1]] * .3, 'skin', split=False, flip=True)
    P = np.array([ring(14.835, .078, .295), ring(14.842, .070, .288), ring(14.90, .067, .285), ring(15.0, .064, .28)]); both('scoopi', P, P[..., [2, 1]] * .3, 'dark', split=False); fan('scoop_e', np.array([XF, .72, 15.0]), P[-1], 'dark', flip=True)


def ventral():
    """fins below the booms"""
    le, te = lambda y: 15.86 + (.0 - y) * .796, lambda y: np.full(np.shape(y), 17.86); bot = lambda z: -.985 + (np.asarray(z, float) - 16.64) * .200; g = STAB_G; v = np.array([0, .3, .6, .85, .95, .99, 1.]); Y = np.zeros((len(g), len(v))); Z = np.zeros_like(Y)
    for i, a in enumerate(g):
        for j, b in enumerate(v):
            w = -b
            for _ in range(30): z = float(le(w) + a * (te(w) - le(w))); w = b * float(bot(z)) + (1 - b) * .02
            Y[i, j], Z[i, j] = w, z
    f = (Z - le(Y)) / (te(Y) - le(Y)); H = .5 * np.interp(-Y, [0, 1], [.062, .034]) * foil(f) + .003 * tail_edge(f); H = H * np.sqrt(np.clip(1 - np.clip(1 - (Y - bot(Z)) / .016, 0, 1) ** 2, 0, 1))
    for s, c in ((1, 'ventO'), (-1, 'ventI')): P = np.stack([2.165 + s * H, Y, Z], -1); both('vent' + c, P, P[..., [2, 1]], 'vent', split=False, flip=s < 0, soft=('row0',))
    a, b = (np.stack([2.165 + s * H[-1], Y[-1], Z[-1]], -1) for s in (-1, 1)); edge('vent_te', b, a, chart='skin')


def build():
    PATCHES.clear(); q = body(); intake(); wing(); stab(); fin(); scoop(); ventral(); return PATCHES
