"""F-15EX: all parts of the airframe as patches (kit/geom.py). The engine nozzles are fitted afterwards (tools/hd/nozzles.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, ZC, ZI, ZD, ZW, ZT, ZN, ZB
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, cross_x, foil, tail_edge, softened

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
R_NOSE = [0, .004, .012, .03, .06, .11, .18, .28, .42, .6, .8, 1.05, 1.3, 1.6, 1.9, 2.2, 2.5, 2.75, 2.95, S.ZWS]
R_COCK = [S.ZWS, 3.17, 3.206, 3.21, 3.22, 3.24, 3.27, 3.31, 3.36, 3.43, 3.51, 3.62, 3.75, 3.9, 4.05, 4.2, 4.35, 4.55, 4.8, 5.05, 5.3, 5.47, 5.65, 5.85, 6.1, 6.35, 6.6, 6.77, 6.85, ZI]
R_HUMP = [ZI + 1e-4, 7.0, 7.07, 7.14, 7.19, 7.225, 7.243, 7.253, 7.26, 7.32, 7.38, S.ZCR]
R_TOP = [S.ZCR, 7.6, 7.8, 8.05, 8.35, ZD, 8.9, 9.1, 9.25, ZW]
ZH = 14.17                    # hinge line of the flap at the root
R_ROOT = [ZW, 9.325, 9.36, 9.43, 9.55, 9.75, 10.0, 10.35, 10.7, 11.1, 11.5, 11.9, 12.3, 12.65, 13.0, 13.3, 13.6, 13.9, ZH, 14.4, 14.65, 14.9, ZT]
R_BACK = [ZT, 15.2, 15.4, 15.6, 15.8, 16.0, 16.2, 16.4, 16.53, ZN]
ZE = 13.0                     # here the chart of the engine bays begins
BRAKE = (ZW, 12.65)           # the air brake covers the spine between these rows


# ---------------------------------------------------------------- chart coordinates across the body (see kit/geom.py loft); along it: z
V0 = S.outline(ZI)[2]['E'] - S.outline(ZI + 1e-4)[2]['H']
def c_front(z, f, t): return f['E'] - t if z <= ZI + 1e-9 else V0 + f['H'] - t              # nose and cockpit, upwards from the widest point; the hump behind the canopy goes on from there
def c_side(z, f, t): return f['W'] - t                                                       # fuselage under the roof
def c_top(z, f, t): return S._hf(z) + t - f['H']                                             # upper side: about the distance from the centre line
def c_under(z, f, t): return t - f['C']                                                      # from the crease between the underside of the wing and the nacelle: outwards negative, down the nacelle positive
def c_inner(z, f, t): return f['B'] - t                                                      # belly, from its centre line


def loft(zs, groups, chart): return G.loft(zs, groups, S.outline, chart)
def edge(name, a, b, obj='Body', flip=False, chart='dark'): W = np.stack([a, b]); both(name, W, W[..., [0, 2]] * .3, chart, obj, split=False, flip=flip)


def nose_of(name, a, b, obj, r=1.0, n=7, chart='dark'):
    """rounded front of a control surface between the front edges a (above, or outboard) and b"""
    m, h = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(h, axis=1)[:, None]; f = np.array([0, 0, -1.]) * k * r; P = np.array([m + h * np.sin(t) + f * np.cos(t) for t in np.radians(np.linspace(90, -90, n))]); both(name, P, P[..., [0, 1]] * .3, chart, obj, split=False, flip=True)


def body():
    F, U = loft(R_NOSE + R_COCK[1:], [('G', 'H', 11), ('H', 'E', 6), ('E', 'B', 16)], c_front)
    A, UA = loft(R_HUMP, [('G', 'H', 11)], c_front); B, UB = loft(R_HUMP, [('H', 'P', 6), ('P', 'E', 9)], c_top)
    P, s, f = S.outline(ZI); t = np.linspace(S.near(P, s, A[0, -1, :2], f['S'], f['E']), f['E'], 7); F[-1, 11:18, :2] = at(P, s, t); U[-1, 11:18, 1] = f['E'] - t; F[-1, :12] = A[0]; U[-1, :11, 1] = UA[0, :-1, 1]; both('front', F, U, 'front'); both('hump', A, UA, 'front'); both('roof', B, UB, 'top')
    zt = R_TOP + [z for z in R_ROOT[1:] if z <= ZE]; T, UT = loft(zt, [('T', 'H', 11), ('H', 'P', 6), ('P', 'E', 9)], c_top); T[0] = np.concatenate([A[-1], B[-1][1:]])
    i0, i1 = zt.index(BRAKE[0]), zt.index(BRAKE[1]); m = np.zeros((len(zt) - 1, T.shape[1] - 1), bool); m[i0:i1, :11] = True; both('top', T, UT, 'top', skip=m); brake(T[i0:i1 + 1, :12], UT[i0:i1 + 1, :12])
    zb = [z for z in R_ROOT if z >= ZE] + R_BACK[1:]; C, UC = loft(zb, [('T', 'H', 3), ('H', 'P', 14), ('P', 'E', 7)], c_top); both('back', C, UC, 'back')
    # underside: of the glove, the root of the wing and the boom, up to the wall of the nacelle; the fuselage under the roof
    zu = R_HUMP + R_TOP[1:] + R_ROOT[1:] + R_BACK[1:]; E, UE = loft(zu, [('E2', 'C', 6)], c_under); top = {round(z, 4): p for z, p in zip(R_HUMP + zt[1:] + zb[1:], np.concatenate([B[:, -1], T[1:, -1], C[1:, -1]]))}
    for i, z in enumerate(zu):
        if z <= ZW or z > ZT: E[i, 0] = top[round(z, 4)]
    both('under', E, UE, 'under', split=False)
    k = [i for i, z in enumerate(zu) if ZH <= z <= ZT]; W = np.stack([np.array([top[round(zu[i], 4)] for i in k]), E[k, 0]]); both('rootw', W, W[..., [2, 1]] * .3, 'dark', split=False, flip=True)          # the body's side beside the flap
    zf = R_HUMP + [z for z in R_TOP[1:] if z <= ZD]; zf[-1] = ZD - 1e-4; D, UD = loft(zf, [('Q', 'R', 2), ('R', 'W', 5), ('W', 'B', 16)], c_side); D[0, 7:] = F[-1, 17:]; y = D[0, 2:8, 1]; D[0, 2:8, 0] = np.interp(-y, -F[-1, 11:18, 1], F[-1, 11:18, 0]); D[-1, :, 2] = ZD; both('side', D[:, 2:], UD[:, 2:], 'front'); q = np.concatenate([D[:, :3], D[:, 2:3] - [.05, 0, 0]], 1); both('ceil', q, q[..., [2, 0]] * .3, 'dark', split=False)
    # nacelle and belly
    zn = [z for z in R_TOP if z >= ZD] + R_ROOT[1:] + R_BACK[1:]; N, UN = loft(zn, [('C', 'N', 8)], c_under); both('nac', N, UN, 'nac'); O, UO = loft(zn, [('N', 'R', 9), ('R', 'B', 9)], c_inner); O[:, 0] = N[:, -1]; both('belly', O, UO, 'belly', split=False)
    # front edge of the fixed roof beside the movable cowl
    e = np.concatenate([B[0, :1] - [.05, 0, 0], B[0]]); W = np.stack([e, e - [0, float(_t['sl'](ZI)), 0]]); both('lip', W, W[..., :2] * .3, 'dark', split=False, flip=True)
    q = E[0]; W = np.stack([q, np.c_[q[:, 0], np.interp(q[:, 0], e[:, 0], e[:, 1]), q[:, 2]]]); both('lip2', W, W[..., :2] * .3, 'skin', split=False, flip=True)
    # rear end of the nacelles round the nozzle, fairing between the nozzles
    cx, cy = .70, .395; b = S.boom(ZN); w = np.stack([np.full(3, 1.262), np.linspace(.50, .19, 3)], 1); q = np.concatenate([C[-1, 2:18, :2], w, N[-1, :, :2], O[-1, 1:, :2]]); an = np.arctan2(q[:, 1] - cy, q[:, 0] - cx); W = np.stack([np.c_[q, np.full(len(q), ZN)], np.stack([cx + .50 * np.cos(an), cy + .50 * np.sin(an), np.full(len(an), ZN + .012)], 1)]); both('end', W, W[..., :2] * .3, 'dark', split=False)
    zs = np.array([ZN - .05, ZN, 16.8, 17.0, 17.15, 17.27, 17.33, 17.35]); w = np.array([.115, .110, .098, .086, .072, .050, .026, .004]); yt = np.interp(zs, [ZN - .05, ZN, 17.0, 17.27, 17.35], [.70, .69, .60, .52, .47]); yb = np.interp(zs, [ZN - .05, ZN, 17.0, 17.27, 17.35], [.055, .06, .22, .36, .43]); R = []
    for z, a, t, d in zip(zs, w, yt, yb): c = min(.045, a * .6, (t - d) * .4); R.append([(0, t, z), (a - c, t, z), (a - c * .3, t - c * .3, z), (a, t - c, z), (a, d + c, z), (a - c * .3, d + c * .3, z), (a - c, d, z), (0, d, z)])
    R = np.array(R); p = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R[1], axis=0), axis=1))]); both('keel', R, np.stack([R[..., 2], np.repeat(p[None], len(R), 0)], -1), 'keel', split=False)
    return C[-1], E[-1]


def brake(P, U):
    """the air brake on the back: the skin of the spine, its inner side, the well under it (object of its own, turns about its front edge)"""
    n = P.shape[1]; g = np.linspace(0, 1, len(P))[:, None]; O = P; P = P.copy(); P[:, -1] = lerp(P[:, -1], P[:, -2], .007 / np.linalg.norm(P[:, -1] - P[:, -2], axis=1)[:, None]); P[0] = lerp(P[0], P[1], .007 / (P[1, 0, 2] - P[0, 0, 2])); P[-1] = lerp(P[-1], P[-2], .010 / (P[-1, 0, 2] - P[-2, 0, 2])); both('brake', P, U, 'top', 'Brake'); PATCHES[-1].obj = PATCHES[-2].obj = 'Brake'
    I = P - np.stack([np.zeros((len(P), n)), .028 + .030 * np.sin(np.pi * np.clip(g, .03, .97)) * (1 - np.linspace(0, 1, n)[None] ** 4), np.zeros((len(P), n))], -1); I[:, -1, 0] -= .010; I[-1, :, 2] -= .010; both('brake_in', I, np.stack([I[..., 2], np.repeat(U[:1, :, 1], len(P), 0)], -1), 'brakein', split=False, flip=True); PATCHES[-1].obj = PATCHES[-2].obj = 'Brake'
    for a, b, fl in ((P[:, -1], I[:, -1], True), (P[-1], I[-1], False), (P[0], I[0], True)): edge('brake_e', a, b, flip=fl, chart='skin'); PATCHES[-1].obj = PATCHES[-2].obj = 'Brake'
    # the well: walls and floor
    d = .055 + .10 * np.sin(np.pi * np.clip(g, .06, .94)) ** .6; e = O[:, -1:]; f = np.array([[(x * .97, O[i, -1, 1] - .02 - d[i, 0], z) for x, z in np.stack([O[i, ::-1, 0], O[i, ::-1, 2]], 1)] for i in range(len(O))]); W = np.concatenate([e, f], 1)
    p = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(W[3], axis=0), axis=1))]); both('well', W, np.stack([W[..., 2], np.repeat(p[None], len(W), 0)], -1), 'well', split=False, flip=True)
    for i, fl in ((0, True), (-1, False)): edge('well_e', O[i, ::-1], W[i, 1:], flip=fl)


# ---------------------------------------------------------------- air intakes: rectangular, the lips lean back, the upper front part (the cowl) is hinged
XO, XI_ = K({5.49: 1.488, 6.0: 1.503, 6.95: 1.520, 7.6: 1.528, 8.2: 1.516, 8.68: 1.500}), K({5.49: .745, 7.0: .745, 7.6: .742, 8.68: .735})
YT, YB = K({5.49: .885, 5.8: .915, 6.3: .960, 6.95: 1.0, 8.68: 1.025}), K({5.49: -.165, 7.0: -.172, 7.62: -.190, 8.0: -.255, 8.35: -.325, 8.68: -.380})
RAMP = K({5.49: .872, 5.50: .861, 5.6: .846, 6.5: .705, 7.3: .520, 7.75: .455, 8.2: .455, 8.8: .52})          # movable ramps inside, from the upper lip down to the throat
RAKE = (.885 + .190) / (7.62 - ZC)                                                                # the lips: height lost for every metre aft


def box(z, u, v, ins=0.0, top=None):
    """point of the intake's rectangle at z: u from the inner to the outer wall, v from the floor to the roof; ins: distance inside it, top: greatest height"""
    z, u, v = np.broadcast_arrays(np.asarray(z, float), np.asarray(u, float), np.asarray(v, float)); a, b, c, d = XI_(z) + ins, XO(z) - ins, YB(z), YT(z); y = np.maximum(c + v * (d - c), c + ins); y = y if top is None else np.minimum(y, top); return np.stack([a + u * (b - a), y, z], -1)


def wall_top(z):
    """upper edge of the outer wall: beside the cowl flush with it, further aft just inside the underside of the glove"""
    if not _top:
        for q in [z for z in R_HUMP + R_TOP[1:] if z <= ZD]: P, s, f = S.outline(q); i = (s >= f['E2'] - 1e-9) & (s <= f['C'] + 1e-9); _top[q] = float(np.interp(XO(q), P[i, 0][::-1], P[i, 1][::-1])) + .010
    return np.where(np.asarray(z) <= ZI, YT(z) - .0125, np.interp(z, list(_top), list(_top.values())))


_top = {}


def lips(v):
    z = np.full(np.shape(v), 6.5)
    for _ in range(60): z = .6 * z + .4 * np.clip(ZC + (.885 - (YB(z) + v * (YT(z) - YB(z)))) / RAKE, ZC, 7.62)
    return z


def intake():
    # columns: from the roof down the outer wall, along the floor, up the inner wall; at ZD they are the points of the body's outline
    P, s, f = S.outline(ZD); a = at(P, s, G.spread(P, s, f['C'], f['N'], 8)); b = at(P, s, G.spread(P, s, f['N'], f['R'], 9))[1:]; q = np.concatenate([a, b]); up = np.array([(XO(ZD), y) for y in (YT(ZD), .92, .78, .62)]); dn = np.array([(XI_(ZD), y) for y in (-.34, -.27, -.15, .02, .24, .48, .70, .88, YT(ZD))]); q = np.concatenate([up, q, dn]); m0, m1 = len(up), len(up) + len(a) - 1
    u = (q[:, 0] - XI_(ZD)) / (XO(ZD) - XI_(ZD)); v = np.clip((q[:, 1] - YB(ZD)) / (YT(ZD) - YB(ZD)), 0, 1); u[m0 + len(a) + len(b) - 2:] = 0; zl = lips(v); T = .013; Q = []
    for g in (0, .003, .010, .022, .04): Q.append(box(zl + g, u, v, T * (1 - np.sqrt(1 - (1 - min(g / .04, 1)) ** 2)), wall_top(zl + g)))
    g0 = (ZI - ZC - .04) / (ZD - ZC - .04)          # here the upper edge passes from the cowl to the glove
    for g in (.10, .24, .36, g0 - .001, g0 + .001, .54, .66, .82, 1.): z = lerp(zl + .04, ZD, g); Q.append(box(z, u, v, 0, wall_top(z)))
    Q = np.array(Q); Q[-1, m0:m0 + len(a) + len(b), :2] = q[m0:m0 + len(a) + len(b)]; per = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); n0 = f['B'] - f['N']; j = m1
    both('box_o', Q[:, :j + 1], np.stack([Q[:, :j + 1, 2], np.repeat(per[None, :j + 1] - per[m0], len(Q), 0)], -1), 'nac'); both('box_i', Q[:, j:], np.stack([Q[:, j:, 2], np.repeat(n0 - (per[None, j:] - per[j]), len(Q), 0)], -1), 'belly', split=False)
    # upper side of the hinged cowl
    x = np.concatenate([[0, .004, .015], np.linspace(.08, .92, 6), [.985, .996, 1.]]); zz = ZC + np.array([0, .003, .010, .022, .04, .15, .4, .7, 1.0, 1.25, ZI - ZC - .004]); R = []
    for z in zz:
        k = min((z - ZC) / .04, 1); i = T * (1 - np.sqrt(1 - (1 - k) ** 2)); p = box(z, x, 1., i); p[:, 1] = YT(z) - np.maximum(i, .0125 * np.array([1, .35, 0, 0, 0, 0, 0, 0, 0, 0, .35, 1])); R.append(p)
    R = np.array(R); R[:, -1] = np.array([[np.interp(z, Q[:, 0, 2], Q[:, 0, k]) for k in (0, 1)] + [z] for z in zz]); both('cowl', R, R[..., [2, 0]], 'top'); W = np.stack([R[-1], R[-1] - [0, .05, 0]]); both('cowl_e', W, W[..., :2] * .3, 'dark', split=False)
    # inside: walls with the ramps above, to the round face of the engine
    x = np.linspace(1, 0, 9)[1:-1]; u2 = np.concatenate([u, x[::-1], u[:1]]); v2 = np.concatenate([v, np.ones(len(x)), v[:1]]); z2 = np.concatenate([zl, np.full(len(x), ZC), zl[:1]]); I = .034; R = []
    for g in (0, .010, .03): k = T + (I - T) * np.sqrt(1 - (1 - min(g / .03, 1)) ** 2); R.append(box(z2 + g, u2, v2, k, RAMP(z2 + g)))
    for g in (.05, .14, .26, .40, .55, .70, .84, 1.): z = lerp(z2 + .03, 8.2, g); R.append(box(z, u2, v2, I, RAMP(z)))
    c0, cf, rf, zf = np.array([1.12, .13]), np.array([.70, .395]), .455, 12.4
    for g in (.12, .28, .48, .72, 1.):
        z = lerp(8.2, zf, g); w = smooth(0, 1, g); E = R[10][:, :2] - c0; h = np.arctan2(E[:, 1], E[:, 0]); c = np.stack([rf * np.cos(h), rf * np.sin(h)], 1); R.append(np.c_[lerp(c0, cf, w) + lerp(E, c, smooth(0, .8, g)), np.full(len(h), z)])
    R = np.array(R); p = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R[8], axis=0), axis=1))]); both('duct', R, np.stack([R[..., 2], np.repeat(p[None], len(R), 0)], -1), 'ductin', split=False, flip=True)
    h = np.linspace(0, 2 * np.pi, 33); F = np.array([np.stack([cf[0] + r * np.cos(h), cf[1] + r * np.sin(h), np.full(33, z)], 1) for r, z in ((rf + .01, zf), (.30, zf - .01), (.16, zf - .02), (.10, zf - .10), (0, zf - .18))]); both('fan', F, F[..., :2] - cf, 'fan', split=False)
    # wedge that closes the gap between the fuselage and the intake: it runs down and aft
    P, s, f = S.outline(ZD); A, sa, fa = S.outline(ZD - 1e-4); d = np.min(np.hypot(P[:, None, 0] - A[None, sa > fa['R'], 0], P[:, None, 1] - A[None, sa > fa['R'], 1]), 1); i = np.flatnonzero((s > f['R']) & (d < .004))[0]; h = np.linspace(0, 1, 7); last = np.c_[at(P, s, np.linspace(s[i], f['R'], 7)), np.full(7, ZD)]; W = []
    for g in np.linspace(0, 1, 13)[:-1]:
        z = lerp(7.15, ZD, g ** .85); A, sa, fa = S.outline(z); ya, yb = lerp(.95, last[0, 1], g), lerp(.95, last[-1, 1], g); k = np.flatnonzero(sa >= fa['R']); xa = float(np.interp(-ya, -A[k, 1], A[k, 0])) - .012; xb = float(XI_(z)) + .012; W.append(np.c_[lerp(xa, xb, h), lerp(ya, yb, h) + .10 * np.sin(np.pi * h) * smooth(.5, 1, g) * 0, np.full(7, z)])
    W = np.array(W + [last]); both('wedge', W, np.stack([W[..., 2], W[..., 0]], -1), 'wedge', split=False, flip=True)


# ---------------------------------------------------------------- conformal fuel tanks
R_TANK = [7.0, 7.03, 7.08, 7.15, 7.25, 7.4, 7.6, 7.85, 8.1, 8.4, 8.68, 9.0, 9.31, 9.7, 10.2, 10.8, 11.5, 12.2, 12.9, 13.5, 14.0, 14.4, 14.75, 15.1, 15.4, 15.7, 16.0, 16.25, 16.45, 16.6, 16.7, S.ZK1]


def tanks():
    P = []
    for z in R_TANK: q = S.tank(z); P.append(np.c_[q, S.tank_z(z, q[:, 1])])
    P = np.array(P); L = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P[..., :2], axis=1), axis=2), 1)], 1); k = int(np.argmin(np.abs(P[14, :, 1] - .30))); L -= L[:, k:k + 1]; both('tank', P, np.stack([P[..., 2], L], -1), 'cft')
    W = np.stack([P[-1], P[-1] * [1, 0, 1] + [0, .15, 0]]); both('tank_e', W, W[..., :2] * .3, 'dark', split=False)


# ---------------------------------------------------------------- wings, flaps, ailerons
XJ, XA, GAP = 3.96, 5.62, .006          # joint between flap and aileron, outer end of the aileron
XW = np.array([1.97, 2.25, 2.6, 3.0, 3.45, XJ, 4.35, 4.8, 5.25, XA])
XTI = np.array([XA, 5.78, 5.92, 6.08, 6.22, 6.34, 6.42, 6.49, 6.54, 6.57, 6.58])
GW = (np.array([z for z in R_ROOT if z <= ZH]) - ZW) / (ZH - ZW)
def hinge(x): return np.interp(x, [1.97, XJ, XA], [ZH, 14.23, 14.78])


def surface(name, X, Z, obj='Body', soft=(), flip=False):
    """both sides of a wing-like surface over the plan points (X, Z)"""
    u, l = S.wing_y(X, Z); out = []
    for up, c in ((True, 'wingU'), (False, 'wingL')): P = np.stack([X, u if up else l, Z], -1); both(name + '_' + 'lu'[up], P, np.stack([Z - X - 7.34, X], -1), c, obj, flip=(not up) != flip, soft=soft); out.append(P)
    return out


def wing():
    X = np.repeat(XW[None], len(GW), 0); Z = S.wing_le(XW) + GW[:, None] * (hinge(XW) - S.wing_le(XW)); X[:, 0] = _t['ex'](Z[:, 0]); Z[0, 0] = ZW; u, l = surface('wing', X, Z, soft=('row0',))
    a, c = u[-1], l[-1]; both('wing_spar', np.stack([a, (a + c) / 2 + [0, 0, -.04], c]), np.stack([a, a, c])[..., [0, 1]] * .3, 'dark', split=False)
    # the raked tip with the piece behind the outer end of the aileron
    zh = np.interp(XTI, [XA, 6.58], [hinge(XA), 14.15]); g2 = np.array([.25, .5, .72, .88, .96, 1.]); Zt = np.concatenate([S.wing_le(XTI) + GW[:, None] * (zh - S.wing_le(XTI)), zh + g2[:, None] * (S.wing_te(XTI) - zh)]); Xt = np.repeat(XTI[None], len(Zt), 0); U, L = surface('tip', Xt, Zt, soft=('row0',)); i = len(GW) - 1; edge('tip_in', U[i:, 0], L[i:, 0]); edge('tip_te', U[-1], L[-1], chart='skin'); edge('tip_end', U[:, -1], L[:, -1], flip=True, chart='skin')
    for n, x, obj in (('flap', np.array([2.052, 2.25, 2.6, 3.0, 3.45, XJ - GAP]), 'Body'), ('ail', np.array([XJ + GAP, 4.35, 4.8, 5.25, XA - GAP]), 'Ail')):
        g = np.array([0, .10, .28, .5, .72, .89, 1.]); z0 = hinge(x) + .012; Zf = z0 + g[:, None] * (S.wing_te(x) - z0); Xf = np.repeat(x[None], len(g), 0)
        if n == 'flap': Xf[:, 0] = _t['ex'](Zf[:, 0]) - .004          # its inner end follows the side of the body, or a black gap shows between them
        u, l = surface(n, Xf, Zf, obj); nose_of(n + '_n', u[0], l[0], obj, .55); edge(n + '_e0', u[:, 0], l[:, 0], obj); edge(n + '_e1', u[:, -1], l[:, -1], obj, True); edge(n + '_te', u[-1], l[-1], obj, chart='skin')


# ---------------------------------------------------------------- tailplanes with the saw tooth in the leading edge
XSD = 2.73
def stab_le(x): return np.interp(x, [1.90, 2.08, XSD, XSD + 1e-6, 4.30, 4.37, 4.39], [16.02, 16.23, 17.0, 16.58, 18.49, 18.60, 18.68])
def stab_te(x): return np.interp(x, [1.78, 3.90, 3.98, 4.37, 4.39], [19.04, 19.47, 19.45, 18.80, 18.74])
def stab_y(x): return .335 - (np.asarray(x, float) - 2.0) * .028
def stab_root(z): return _t['ex'](np.minimum(z, 18.1)) + .016 - np.maximum(z - 18.1, 0) * .05
STAB_G = np.array([0, .002, .008, .022, .05, .10, .17, .26, .36, .47, .58, .69, .80, .89, .96, 1.])


def stab():
    def part(X, name, k0, k1):
        le, te = stab_le(X), stab_te(X); z = le + STAB_G[:, None] * (te - le); x = np.repeat(X[None], len(STAB_G), 0)
        if k0:
            for _ in range(20): x[:, 0] = stab_root(z[:, 0]); z[:, 0] = stab_le(x[:, 0]) + STAB_G * (stab_te(x[:, 0]) - stab_le(x[:, 0]))
        f = np.clip((z - stab_le(x)) / np.maximum(stab_te(x) - stab_le(x), 1e-6), 0, 1); h = np.interp(x, [1.9, 2.4, 4.3, 4.39], [.118, .104, .040, .012]) * .5 * foil(f) + .003 * tail_edge(f); y = stab_y(x)
        U, L = np.stack([x, y + h, z], -1), np.stack([x, y - h, z], -1); both(name + '_u', U, U[..., [2, 0]], 'stabU', 'Stab', soft=('row0',)); both(name + '_l', L, L[..., [2, 0]], 'stabL', 'Stab', flip=True, soft=('row0',), split=False); edge(name + '_e0', U[:, 0], L[:, 0], 'Stab', chart='skin'); edge(name + '_e1', U[:, -1], L[:, -1], 'Stab', True, 'skin')
    part(np.array([1.95, 2.12, 2.30, 2.52, XSD]), 'stab', True, False); part(np.array([XSD + 1e-6, 2.9, 3.2, 3.55, 3.85, 3.98, 4.12, 4.25, 4.33, 4.37, 4.39]), 'stab2', False, True)


# ---------------------------------------------------------------- fins, rudders, pods on the fin tips
YF, YR0, YR1 = 3.775, 1.00, 2.38
def fin_le(y): return 15.123 + (np.asarray(y, float) - .70) * .7079
def fin_te(y): return 18.08 + (np.asarray(y, float) - .66) * .0490
def fin_hinge(y): return 17.29 + (np.asarray(y, float) - 1.0) * .2246
def fin_mid(z): return 1.832 - (np.asarray(z, float) - 15.32) * .0473
FIN_T = K({.4: .150, .7: .138, 1.5: .108, 2.6: .072, 3.8: .046})


def fin_skin(y, z, s):
    """point of the fin's outer (s = 1) or inner side"""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); f = np.clip((z - fin_le(y)) / (fin_te(y) - fin_le(y)), 0, 1); h = FIN_T(y) * .5 * foil(f) + .003 * tail_edge(f); h = h * np.sqrt(np.clip(1 - (np.clip(y - (YF - .03), 0, 1) / .0302) ** 2, 0, 1)); return np.stack([fin_mid(z) + s * h, y, z], -1)


def fin():
    g = np.array([0, .002, .008, .022, .05, .10, .18, .28, .40, .54, .68, .82, .93, 1.]); h = np.array([0, .10, .28, .5, .72, .9, 1.]); y = np.array([.52, .72, .86, YR0 - .008, 1.35, 1.7, 2.05, YR1 + .008, 2.75, 3.1, 3.45, 3.65, 3.745, 3.765, YF]); yr = np.array([YR0, 1.35, 1.7, 2.05, YR1])
    for s, c in ((1, 'finO'), (-1, 'finI')):
        z = fin_le(y) + g[:, None] * (fin_hinge(y) - fin_le(y)); P = fin_skin(y, z, s); both('fin' + c, P, P[..., [2, 1]], c, soft=('row0',), flip=s > 0)
        for n, yy in (('finroot', y[:4]), ('fintop', y[7:])): z = fin_hinge(yy) + h[:, None] * (fin_te(yy) - fin_hinge(yy)); P = fin_skin(yy, z, s); both(n + c, P, P[..., [2, 1]], c, flip=s > 0)
        z0 = fin_hinge(yr) + .010; z = z0 + h[:, None] * (fin_te(yr) - z0); P = fin_skin(yr, z, s); both('rud' + c, P, P[..., [2, 1]], c, 'Rud', flip=s > 0)
    yy = y[3:8]; z = fin_hinge(yy); a, b = fin_skin(yy, z, -1), fin_skin(yy, z, 1); W = np.stack([a, (a + b) / 2 - [0, 0, .035], b]); both('fin_spar', W, W[..., :2] * .3, 'dark', split=False)
    for yk, fl in ((YR0 - .008, True), (YR1 + .008, False)): q = np.full(7, yk); z = fin_hinge(q) + h * (fin_te(q) - fin_hinge(q)); edge('fin_slot', fin_skin(q, z, -1), fin_skin(q, z, 1), flip=fl)
    for yk, fl in ((YR0, False), (YR1, True)): q = np.full(7, yk); z = fin_hinge(q) + .010 + h * (fin_te(q) - fin_hinge(q) - .010); edge('rud_e', fin_skin(q, z, -1), fin_skin(q, z, 1), 'Rud', fl)
    z = fin_hinge(yr) + .010; a, b = fin_skin(yr, z, 1), fin_skin(yr, z, -1); m, r = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(r, axis=1)[:, None]; N = np.array([m + r * np.sin(t) - [0, 0, 1.] * k * .55 * np.cos(t) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); both('rud_n', N, N[..., [2, 1]] * .3, 'dark', 'Rud', split=False)
    # pods on both tips (on the F-15EX they are alike)
    zs = np.array([16.93, 16.936, 16.955, 17.0, 17.08, 17.2, 17.4, 17.7, 18.0, 18.15, 18.25, 18.31, 18.335, 18.34]); w = np.array([.0, .010, .021, .034, .044, .050, .052, .053, .052, .049, .043, .033, .017, .0]); a = np.radians(np.linspace(90, -270, 19)); P = np.array([np.stack([fin_mid(z) + r * np.cos(a), YF + .040 + 1.12 * r * np.sin(a), np.full(19, z)], 1) for z, r in zip(zs, w)]); both('pod', P, np.stack([P[..., 2], np.repeat(-a[None] * .052, len(zs), 0)], -1), 'pod')


# ---------------------------------------------------------------- tail booms beside the nozzles, with the antennas of the warning system at their ends
def booms(up, lo):
    """up, lo: rear edges of the skin above and below, from which the booms go on"""
    zs = [ZN, 16.68, 16.76, 16.88, 17.08, 17.3, 17.57, 17.85, ZB]; b = S.boom(ZB); R = []; lo = lo[np.argsort(lo[:, 0])]
    for z, w in zip(zs, (1, .75, .35, .08, 0, 0, 0, 0, 0)):
        q = S.boom(z); m = (q[:, 1].max() + q[:, 1].min()) / 2; q[:, 1] = lerp(q[:, 1], np.where(q[:, 1] > m, np.interp(q[:, 0], up[:, 0], up[:, 1]), np.interp(q[:, 0], lo[:, 0], lo[:, 1])), w * smooth(0, .05, np.abs(q[:, 1] - m))); R.append(np.c_[q, np.full(len(q), z)])
    end = softened([(1.500, .345), (1.560, .585), (1.690, .585), (1.795, .560), (1.790, .235), (1.500, .235)], [.05, .05, .05, .06, .05, .05], 5)
    for z in (18.25, 18.42, 18.56, 18.60, 18.615): w = smooth(ZB, 18.44, z); q = lerp(b, end, w); k = 1 - .10 * smooth(18.55, 18.615, z); R.append(np.c_[end.mean(0) + (q - end.mean(0)) * k, np.full(len(q), z)])
    P = np.array(R); P = np.concatenate([P, P[:, :1]], 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[4], axis=0), axis=1))]); both('boom', P, np.stack([P[..., 2], np.repeat(L[None], len(P), 0)], -1), 'boom'); fan('boom_e', P[-1].mean(0), P[-1], 'dark', flip=True)


def build():
    PATCHES.clear(); b = body(); intake(); tanks(); wing(); stab(); fin(); booms(*b); return PATCHES
