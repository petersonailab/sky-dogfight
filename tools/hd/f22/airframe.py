"""F-22A: all parts of the airframe as patches (kit/geom.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, ZL, ZE, ZB, WR, ZWL, ZH0, XB, ZN, YB, XH
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, box, fan, at, arc, cross_x, foil, tail_edge

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
R_NOSE = [0, .003, .010, .025, .05, .09, .15, .24, .36, .52, .73, .97, 1.24, 1.53, 1.8, 1.99, 2.05, 2.10, 2.16, 2.25, 2.4, S.ZS0, 2.575, 2.62, 2.70, 2.735, 2.742, 2.76, 2.79, 2.84, 2.90, 2.98, 3.08, 3.2, 3.32, 3.45, 3.6, 3.78, 3.96, 4.18, 4.42, 4.65, ZL]
R_ROOF = [ZL, 4.89, 4.93, 5.0, 5.08, 5.15, 5.20, 5.24, 5.27, 5.288, 5.302, 5.312, 5.319, 5.322, 5.36, 5.41, 5.47, 5.53, 5.59, 5.64, 5.68, 5.705, ZE]
G_COWL = np.array([0, .075, .23, .49, .74, 1.])                       # from the lip of the air intake to ZC
ZC = 6.50
R_COWL = [ZE + g * (ZC - ZE) for g in G_COWL]
R_FORE = [ZC, 6.75, 7.09, 7.5, 8.0, ZWL]
R_WING = [ZWL, 8.535, 8.55, 8.58, 8.63, 8.71, 8.83, 9.0, 9.25, 9.55, 9.9, 10.30, 10.7, 11.1, 11.5, 11.9, 12.3, 12.7, 13.1, 13.45, 13.8, 14.15, ZH0]
R_TAIL = [ZH0 + 1e-4, 14.75, 15.0, ZN]
XI = 1.10                       # inner wall of the tail beams, outer end of the nozzles
XM = (.15, .45, .65, .90, XI)   # columns of the upper side that end on the corners of the zigzag in front of the nozzles


def feats(z):
    """outline with the places on the upper side at the distances XM from the centre"""
    P, s, f = S.outline(z)
    if 'M' not in f: f['M'] = max(f['S'], .30 * f['N'])
    if 'm0' not in f and z > ZL:
        for i, x in enumerate(XM): f[f'm{i}'] = cross_x(P, s, x, 0, f['E'])
        F = S.corner(z)[1]; f['F'] = G.near(P, s, F, f['E2'], f['C']); d = min(.075, .45 * (f['C'] - f['F'])); f['C0'] = f['C'] - d; f['C1'] = f['C'] + .06
        if z < ZC: g = feats(ZC)[2]; [f.__setitem__(k, f['F'] + (g[k] - g['F']) / (g['C'] - g['F']) * (f['C'] - f['F'])) for k in ('U', 'W')]
        f['W'] = min(f['W'], f['U'] + .9 * (f['C0'] - f['U'])); f['V'] = f['U'] + .43 * (f['W'] - f['U'])
    return P, s, f


# ---------------------------------------------------------------- chart coordinates across the body; along it: z
def c_up(z, f, t): return f['N'] - t                     # nose: upwards from the chine; the hump goes on from there, the roof of the intakes has negative values
def c_low(z, f, t): return t - f['E2']                   # below the chine and the wing
def c_top(z, f, t): return t                             # from the centre line
def c_bel(z, f, t): return f['B'] - t


def loft(zs, groups, chart): return G.loft(zs, groups, feats, chart)


def skin(Z, cols, chart):
    """points of the skin: Z (rows, columns) and for every column its place (feature a, feature b, fraction)"""
    Z = np.asarray(Z, float); P = np.zeros(Z.shape + (3,)); U = np.zeros(Z.shape + (2,))
    for i in range(Z.shape[0]):
        for j, (a, b, q) in enumerate(cols): z = Z[i, j]; p, s, f = feats(z); t = f[a] + q * (f[b] - f[a]); P[i, j] = (*at(p, s, t), z); U[i, j] = z, chart(z, f, t)
    return P, U


SIDE = [('E2', 'F', q) for q in (0, .4, .75, .93)] + [('F', 'U', q) for q in (.06, .25, .55, 1.)] + [('U', 'V', q) for q in (.5, 1.)] + [('V', 'W', q) for q in (.5, 1.)] + [('W', 'C0', 1.)] + [('C0', 'C1', q) for q in (.25, .5, .75, 1.)] + [('C1', 'H', 1.)]
JU, JV, JW = [k for k, c in enumerate(SIDE) if c in (('F', 'U', 1.), ('U', 'V', 1.), ('V', 'W', 1.))]
X_BEL = np.array([XH, .95, .864, .80, .725, .61, .496, .38, .267, .15, .06])        # columns of the belly: the corners of the bay's saw-toothed front edge


# ---------------------------------------------------------------- what is left of the nose between the air intakes, the inner walls of the intakes
_kk = K({4.87: 1, 4.95: .965, 5.1: .91, 5.3: .835, 5.5: .73, 5.8: .55, 6.1: .36, 6.4: .16, 6.56: .05, ZB: .012}); _gap = K({4.87: .0, 4.95: .035, 5.1: .070, 5.4: .095, 5.9: .085, 6.3: .05, 6.5: .03})
def _base(): P, s, f = S.outline(ZL); i = s >= f['E'] - 1e-9; q = P[i][::-1]; return (q[:, 1] - q[0, 1]) / (q[-1, 1] - q[0, 1]), q[:, 0]
_KY, _KX = _base()


def keel_x(z, y): b = _t['bot'](z); return np.interp((np.asarray(y, float) - b) / (.30 - b), _KY, _KX) * _kk(z)
def wall_x(z, y): return keel_x(z, y) + _gap(z)
def plane(x, y): return 4.6231 + .6474 * x - 1.0306 * y           # the lips of the air intake lie in this plane


def lip_z(fn, lo=4.88, hi=6.6):
    """z at which the point fn(z) = (x, y) passes the plane of the lips"""
    for _ in range(40):
        m = (lo + hi) / 2; x, y = fn(m)
        if m < plane(x, y): lo = m
        else: hi = m
    return (lo + hi) / 2


def deck_y(z, x): P, s, f = feats(z); i = s <= f['E'] + 1e-9; return float(np.interp(x, np.maximum.accumulate(P[i, 0]), P[i, 1]))


def body():
    F, U = loft(R_NOSE + R_ROOF[1:] + R_COWL[1:] + R_FORE[1:], [('G', 'M', 6), ('M', 'N', 13)], c_up); both('nose', F, U, 'up')
    D, UD = loft(R_ROOF + R_COWL[1:] + R_FORE[1:], [('N', 'E', 8)], c_up); D[:, 0] = F[len(R_NOSE) - 1:, -1]; both('deck', D, UD, 'up')
    L, UL = loft(R_NOSE, [('E2', 'B', 14)], c_low); L[:, 0] = F[:len(R_NOSE), -1]; both('chin', L, UL, 'low')
    # upper side from the wing's leading edge to the nozzles; it starts a little under the patch in front of it
    T, UT = loft(R_WING, [('T', 'm0', 1), ('m0', 'm1', 2), ('m1', 'm2', 1), ('m2', 'm3', 2), ('m3', 'm4', 1), ('m4', 'E', 9)], c_top)
    R, UR = loft(R_TAIL, [('T', 'm0', 1), ('m0', 'm1', 2), ('m1', 'm2', 1), ('m2', 'm3', 2), ('m3', 'm4', 1), ('m4', 'E', 9)], c_top)
    k = T[:1].copy(); k[..., 2] -= .012; k[..., 1] -= .0025; u = UT[:1].copy(); u[..., 0] -= .012; both('top', np.concatenate([k, T]), np.concatenate([u, UT]), 'top'); root_u = T[:, -1]
    k = R[:1].copy(); k[..., 2] -= .012; k[..., 1] -= .002; u = UR[:1].copy(); u[..., 0] -= .012; both('back', np.concatenate([k, R]), np.concatenate([u, UR]), 'top')
    # the slanted side, with the opening of the side bay
    n = len(SIDE); zlip = np.array([lip_z(lambda z: at(*feats(z)[:2], feats(z)[2][a] + q * (feats(z)[2][b] - feats(z)[2][a])), 5.45, 6.45) if a != 'E2' else 0 for a, b, q in SIDE]); zf = lip_z(lambda z: at(*feats(z)[:2], feats(z)[2]['F']), 5.45, 6.45)
    for j in range(4): zlip[j] = lerp(ZE, zf, SIDE[j][2])
    dz = lambda: np.interp(np.arange(n), [JU, JV, JW], [0, 1, 0], left=0, right=0); Z = [zlip + g * (ZC - zlip) for g in G_COWL] + [np.full(n, z) - (.115 * dz() if z == 7.09 else 0) for z in R_FORE[1:]] + [np.full(n, z) + (.09 * dz() if z == 10.30 else 0) for z in R_WING[1:]]
    Z = np.array(Z); B, UB = skin(Z, SIDE, c_low); i0, i1 = len(G_COWL) - 1 + R_FORE.index(7.09), len(G_COWL) + len(R_FORE) - 2 + R_WING.index(10.30); m = np.zeros((len(Z) - 1, n - 1), bool); m[i0:i1, JU:JW] = True; B[:len(G_COWL), 0] = D[len(R_ROOF) - 1:len(R_ROOF) + len(R_COWL) - 1, -1]; both('side', B, UB, 'side', skip=m)
    Q, UQ = skin(np.repeat(np.array(R_TAIL)[:, None], n, 1), SIDE, c_low); both('side2', Q, UQ, 'side'); W = np.stack([Q[0, :12], B[-1, :12]]); both('side_step', W, W[..., :2] * .3, 'dark', split=False, flip=True)
    # belly in front of the bay, from the lower lip of the air intake; behind the bay; the parts round the nozzles
    q = (XH - X_BEL) / (XH - X_BEL[-1]); xd = lambda z: float(wall_x(z, _t['low'](z))); X = lambda z: XH - q * (XH - xd(z)); zl = np.array([lip_z(lambda z: (X(z)[j], _t['low'](z)), 5.3, 6.45) for j in range(len(q))]); zl[0] = zlip[-1]; ZZ = np.array([zl + g * (ZC - zl) for g in G_COWL])
    P = np.array([[(X(z)[j], _t['low'](z), z) for j, z in enumerate(r)] for r in ZZ]); P[:, 0] = B[:len(G_COWL), -1]; f = bay_front(X_BEL); P = np.concatenate([P, [np.stack([lerp(P[-1, :, 0], X_BEL, g), [_t['low'](v) for v in lerp(ZC, f, g)], lerp(ZC, f, g)], 1) for g in (.5, 1.)]]); P[-1, :, 1] = YB; both('belly', P, P[..., [2, 0]], 'bel'); LIPB = P[0]
    P = belly_back(); both('belly2', P, P[..., [2, 0]], 'bel')
    z = np.array([6.46, ZC, 6.56, 6.62, 6.67]); xi = np.interp(z, [6.46, ZC, 6.67], [xd(6.46), xd(ZC), .06]); G_ = np.array([[(x * k, _t['low'](q), q) for k in (1, .5, 0)] for q, x in zip(z, xi)]); both('gore', G_, G_[..., [2, 0]], 'bel')          # the gap beside the nose ends in front of the bay
    return dict(deck=D, side=B, lipb=LIPB, zlip=zlip, side2=Q, back=R, root_u=root_u, root_l=B[len(G_COWL) + len(R_FORE) - 2:, 0], belly2=P)


# ---------------------------------------------------------------- the openings of the main bay: saw-toothed front edge, one large tooth at the rear
def bay_front(x): return np.interp(np.abs(x), [0, .035, .06, .15, .267, .38, .496, .61, .725, .80, .864, XH], [6.655, 6.655, 6.67, 6.72, 6.60, 6.72, 6.60, 6.72, 6.60, 6.675, 6.722, 6.815])
def bay_back(x): return np.interp(np.abs(x), [0, .035, .50, XH], [10.88, 10.90, 11.25, 10.86])
XK = .035                       # half width of the keel between the two bays
XB2 = np.array([XH, .95, .80, .65, .50, .40, .28, .15, .06, XK, 0.])


def belly_back():
    """belly behind the bay up to ZN"""
    z0 = bay_back(XB2); rows = [z0, lerp(z0, 11.6, .5)] + [np.full(len(XB2), z) for z in (11.6, 11.8, 12.0, 12.25, 12.5, 12.75, 13.0, 13.3, 13.6, 14.0, 14.5, ZN)]; return np.array([[(x, _t['low'](z), z) for x, z in zip(XB2, r)] for r in rows])


# ---------------------------------------------------------------- air intakes
def intake(b):
    B, LB, zlip = b['side'], b['lipb'], b['zlip']; C = np.concatenate([B[0], LB[1:]]); nF = 4        # outer side of the outer wall and of the floor along the lip, from the corner of the roof
    out = C[nF - 1:]; out[0] = lerp(C[nF - 1], C[nF], .5) if False else out[0]
    # inner wall: its side towards the nose, from the lip back to where it meets the nose
    q = np.linspace(0, 1, 8); roof = lambda z, x: min(deck_y(max(z, ZL + .002), x), float(_t['ny'](z))) - .030; yw = lambda z: (float(_t['low'](z)), roof(z, min(.93 * float(_kk(z)) + .03, EXz(z) - .01)))
    zi = np.array([lip_z(lambda z: (wall_x(z, lerp(*yw(z), k)), lerp(*yw(z), k)), 4.885, 5.8) for k in q]); W = []
    for g in (0, .012, .04, .12, .3, .6, 1.): Z = zi + g * (ZC - zi); W.append([(wall_x(z, lerp(*yw(z), k)), lerp(*yw(z), k), z) for k, z in zip(q, Z)])
    W = np.array(W); W[:, 0, :2] = [(wall_x(z, _t['low'](z)), _t['low'](z)) for z in W[:, 0, 2]]; both('divert', W, W[..., [2, 1]], 'divert', split=False)
    # the nose between them
    qs = np.array([0, .06, .14, .24, .36, .5, .66, .82, 1.]); N = []
    for z in [ZL + 1e-4, 4.93, 5.0, 5.1, 5.25, 5.4, 5.6, 5.85, 6.1, 6.3, 6.45, 6.56, ZB]:
        bt = float(_t['bot'](z)); yr = roof(z, min(.94 * float(_kk(z)), EXz(z) - .01)) + .012; s_ = np.linspace(0, 1, 60); yy = bt + (yr - bt) * s_; xx = keel_x(z, yy); a = np.concatenate([[0], np.cumsum(np.hypot(np.diff(np.r_[0, xx]), np.diff(np.r_[bt, yy])))])[1:]; t = np.interp(qs, a / a[-1], s_); y = bt + (yr - bt) * t; N.append(np.stack([np.where(t <= 0, 0, keel_x(z, y)), y, np.full(len(qs), z)], 1)[::-1])
    N = np.array(N); a = np.concatenate([np.zeros((len(N), 1)), np.cumsum(np.linalg.norm(np.diff(N, axis=1), axis=2), 1)], 1); both('keel', N, np.stack([N[..., 2], a], -1), 'low', split=True)
    # the duct: a closed ring of points along the lip, moved inwards by the thickness of the walls
    def inset(P, t): d = np.gradient(P[:, :2], axis=0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; n = np.stack([d[:, 1], -d[:, 0]], 1); return n * t
    t = .024; o = out.copy(); no = -inset(o, 1.); no = np.where((no[:, :1] * (.95 - o[:, :1]) + no[:, 1:] * (-.15 - o[:, 1:2])) < 0, -no, no); oi = o.copy(); oi[:, :2] += no * t; w = W[0]; nw = np.array([.85, -.53]) * t; wi = w.copy(); wi[:, :2] += nw; corner = lerp(oi[-1], wi[0], .5); oi[-1] = wi[0] = corner
    ur = np.linspace(0, 1, 9); ez = lerp(wi[-1, 2] - .035, zf_of(zlip) - .02, ur); le = np.array([(EXz(z), float(_t['ey'](z)), z) for z in ez]); ri = le + [0, -.032, .036]; ri[0] = lerp(ri[0], wi[-1], .6); wi[-1] = ri[0]; ri[-1] = oi[0] = lerp(ri[-1], oi[0], .5)
    ring = np.concatenate([oi, wi[1:], ri[1:]]); nr = len(ring)
    # noses of the walls between the two sides of the sheet, closing strip under the edge of the roof
    m = lerp(o, oi, .5); m[:, 2] -= .010; both('lip_o', np.stack([o, m, oi]), np.stack([np.repeat(np.arange(len(o))[None] * .05, 3, 0), np.repeat(np.array([[0], [.012], [.024]]), len(o), 1)], -1), 'lip', split=False, flip=True)
    m = lerp(w, wi, .5); m[:, 2] -= .010; both('lip_i', np.stack([w, m, wi]), np.stack([np.repeat(np.arange(len(w))[None] * .05 + 2, 3, 0), np.repeat(np.array([[0], [.012], [.024]]), len(w), 1)], -1), 'lip', split=False, flip=True)
    a = np.concatenate([[(EXz(ZL), float(_t['ey'](ZL)), ZL)], le, D_edge(C[:nF][::-1])[1:]]); c = np.concatenate([[ri[0] + [-.07, 0, .0]], ri, C[:nF][::-1][1:]]); both('brow', np.stack([a, c]), np.stack([np.repeat(np.arange(len(a))[None] * .1 + 3, 2, 0), np.repeat(np.array([[0], [.05]]), len(a), 1)], -1), 'lip', split=False, flip=True)
    # lining of the roof between the nose and the inner wall, from the edge of the roof
    Z = np.array([ri[0, 2], 4.95, 5.0, 5.1, 5.25, 5.4, 5.6, 5.85, 6.1, 6.3, 6.5, ZB]); R = np.array([[(x, roof(z, max(x, .02)) + .006, z) for x in np.linspace(max(keel_x(z, .2) - .10, 0), min(wall_x(z, .2) + .10, EXz(z) - .012), 5)] for z in Z]); R[0, :, 1] = ri[0, 1] + .0005; both('gaproof', R, R[..., [2, 0]] * .3, 'dark', split=False, flip=True)
    # backwards: inwards, upwards, dark
    rows = [ring]
    cen = ring.mean(0)
    for d, sh, sc in ((.03, 0, 1.), (.10, 0, 1.), (.24, .02, .99), (.42, .07, .97), (.62, .15, .94), (.82, .24, .90)):
        r = ring.copy(); r[:, :2] = cen[:2] + (r[:, :2] - cen[:2]) * sc + [-.62 * sh, .55 * sh]; zc = 6.70; w_ = smooth(.12, .82, d); r[:, 2] = lerp(ring[:, 2] + d, zc, w_) ; rows.append(r)
    R = np.array(rows); per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring[:, :2], axis=0), axis=1))]); both('duct', R, np.stack([R[..., 2], np.repeat(per[None], len(R), 0)], -1), 'ductin', split=False, flip=True)
    e = R[-1]; W2 = np.stack([e, np.repeat(e.mean(0)[None], nr, 0)]); both('duct_end', W2, W2[..., :2] * .3, 'black', split=False, flip=True)


def EXz(z): return float(S._ex(max(z, ZL)))
def zf_of(zlip): return float(zlip[3])
def D_edge(C):
    """the edge of the roof above the points C"""
    return np.array([(EXz(min(z, ZE)), float(_t['ey'](min(z, ZE))), min(z, ZE)) for z in C[:, 2]])


# ---------------------------------------------------------------- wings
XJ = 4.55                       # between flaperon and aileron; the aileron is shorter, so the edge of the wing makes a step here
XW = np.array([WR, 2.5, 2.85, 3.3, 3.8, 4.3, XJ, XJ + 1e-4, 5.0, 5.5, 5.97])        # columns of the wing in front of the hinge lines
XT = np.array([5.97, 6.0, 6.2, 6.42, 6.58, 6.69, 6.745, 6.77, S.XT])                  # the tip
GW = (np.array(R_WING) - ZWL) / (ZH0 - ZWL)
def hinge(x): return np.where(np.asarray(x) <= XJ, 14.25 - (np.asarray(x, float) - 3) * .3213, 14.36 - (np.asarray(x, float) - XJ) * .2852)          # hinge lines of flaperon and aileron
def tip_back(x): return S.ZTC - (np.asarray(x, float) - S.XTC) * (S.ZTC - S.ZTT) / (S.XT - S.XTC)
def flap_back(x): return np.minimum(S.wing_te(x), 15.19 + (np.asarray(x, float) - 1.99) * .797)       # trailing edge of the flaperon, its inner end cut off in front of the tailplane
GAP = .003


def surface(name, X, Z, charts, obj='Body', soft=(), flip=False):
    """both sides of a wing-like surface over the plan points (X, Z)"""
    u, l = S.wing_y(X, Z); out = []
    for up, c in ((True, charts[0]), (False, charts[1])): P = np.stack([X, u if up else l, Z], -1); both(name + '_' + 'lu'[up], P, np.stack([X, Z - S.wing_le(X)], -1), c, obj, flip=(not up) != flip, soft=soft); out.append(P)
    return out


def edge(name, a, b, obj='Body', flip=False, chart='dark'): W = np.stack([a, b]); both(name, W, W[..., [0, 2]] * .3, chart, obj, split=False, flip=flip)


def nose_of(name, a, b, obj, r=1.0, n=7):
    """rounded front of a control surface between the front edges a (above) and b (below)"""
    m, h = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(h, axis=1)[:, None]; f = np.array([0, 0, -1.]) * k * r; P = np.array([m + h * np.sin(t) + f * np.cos(t) for t in np.radians(np.linspace(90, -90, n))]); both(name, P, P[..., [0, 1]] * .3, 'dark', obj, split=False, flip=True)


def wing(b):
    X = np.repeat(XW[None], len(GW), 0); Z = S.wing_le(XW) + GW[:, None] * (hinge(XW) - S.wing_le(XW)); u, l = surface('wing', X, Z, ('wingU', 'wingL'), soft=('row0',)); PATCHES[-4].P[:, 0] = b['root_u']; PATCHES[-2].P[:, 0] = b['root_l']; m = [1, 0]
    for p in (PATCHES[-3], PATCHES[-1]): p.P[:, 0] = p.P[:, 0]          # left side: mirrored below
    for k, r in ((-3, b['root_u']), (-1, b['root_l'])): PATCHES[k].P[:, 0] = r * [-1, 1, 1]
    # trailing face of the fixed wing, hollow for the round noses of the control surfaces
    a, c = u[-1], l[-1]; q = (a + c) / 2 + [0, 0, -.05]; both('wing_spar', np.stack([a, q, c]), np.stack([a, q, c])[..., [0, 1]] * .3, 'dark', split=False)
    # tip, with the piece behind the aileron's outer end
    z1 = np.interp(XT, [5.97, S.XT], [float(hinge(5.97)), 13.42]); g2 = np.array([.25, .5, .72, .88, .96, 1.]); Zt = np.concatenate([S.wing_le(XT) + GW[:, None] * (z1 - S.wing_le(XT)), z1 + g2[:, None] * (tip_back(XT) - z1)]); Xt = np.repeat(XT[None], len(Zt), 0); yu, yl = S.wing_y(Xt, Zt); e = np.sqrt(np.clip(1 - ((np.clip(XT - 6.66, 0, 1)) / (XT[-1] - 6.66)) ** 2, 0, 1)); mid, h = (yu + yl) / 2, (yu - yl) / 2 * e
    for up in (True, False): P = np.stack([Xt, mid + h if up else mid - h, Zt], -1); both('tip_' + 'lu'[up], P, np.stack([Xt, Zt - S.wing_le(Xt)], -1), 'wing' + 'LU'[up], flip=not up, soft=('row0',))
    i = len(GW) - 1; edge('tip_in', np.stack([Xt[i:, 0], (mid + h)[i:, 0], Zt[i:, 0]], 1), np.stack([Xt[i:, 0], (mid - h)[i:, 0], Zt[i:, 0]], 1)); P = np.stack([Xt[-1], (mid + h)[-1], Zt[-1]], 1); Q = np.stack([Xt[-1], (mid - h)[-1], Zt[-1]], 1); edge('tip_te', P, Q, chart='skin')
    # flaperon and aileron
    for n, x, back in (('Flap', np.array([1.99 + .004, WR, 2.612, 3.0, 3.5, 4.0, XJ - GAP]), flap_back), ('Ail', np.array([XJ + GAP, 5.0, 5.5, 5.97 - GAP]), S.wing_te)):
        g = np.array([0, .12, .3, .5, .7, .87, 1.]); z0 = hinge(x) + .012; Zf = z0 + g[:, None] * (back(x) - z0); Xf = np.repeat(x[None], len(g), 0); u, l = surface(n.lower(), Xf, Zf, ('wingU', 'wingL'), n); nose_of(n.lower() + '_n', u[0], l[0], n, .55); edge(n.lower() + '_e0', u[:, 0], l[:, 0], n); edge(n.lower() + '_e1', u[:, -1], l[:, -1], n, True); edge(n.lower() + '_te', u[-1], l[-1], n, False, 'skin')
    # wall of the body beside the flaperon
    Z = np.array([ZH0, 14.75, 15.0, ZN]); P = np.stack([b['back'][:, -1], b['side2'][:, 0]]); both('beam_side', P, np.stack([P[..., 2], P[..., 1] - .3], -1), 'beam', split=False, flip=True)
    a = b['root_u'][-1], b['root_l'][-1]; c = b['back'][0, -1], b['side2'][0, 0]; W = np.array([[c[0], a[0]], [c[1], a[1]]]); both('beam_step', W, W[..., :2] * .3, 'dark', split=False)


# ---------------------------------------------------------------- tailplanes
YS = .20
XSR = 1.985
XS = np.array([XSR, 2.1, 2.35, 2.79, 3.2, 3.65, 4.05, 4.28, 4.38, 4.42, 4.44])
def stab_le(x): return 15.2 + (np.asarray(x, float) - 1.97) * .7976
def stab_te(x): return np.interp(x, [1.97, 2.79, 4.44], [18.19, 18.92, 18.42])


def stab():
    g = np.array([0, .002, .008, .022, .05, .10, .17, .26, .36, .47, .58, .69, .80, .89, .96, 1.]); le, te = stab_le(XS), stab_te(XS); z = le + g[:, None] * (te - le); t = np.interp(XS, [1.97, 4.3, 4.38, 4.44], [.135, .046, .040, .010]); f = (z - le) / np.maximum(te - le, 1e-6); h = t * .5 * foil(f) + .003 * tail_edge(f); X = np.repeat(XS[None], len(g), 0)
    U, L = np.stack([X, YS + h, z], -1), np.stack([X, YS - h, z], -1); both('stab_u', U, U[..., [2, 0]], 'stabU', 'Stab', soft=('row0',), split=False); both('stab_l', L, L[..., [2, 0]], 'stabL', 'Stab', flip=True, soft=('row0',), split=False)
    for k, fl in ((0, False), (-1, True)): W = np.stack([U[:, k], L[:, k]]); both('stab_e', W, W[..., [2, 1]] * .3, 'dark' if k == 0 else 'skin', 'Stab', split=False, flip=fl)


# ---------------------------------------------------------------- fins with rudders
def fin_le(y): return 13.03 + (np.asarray(y, float) - .53) * .4536
def fin_te(y): return 17.0 - (np.asarray(y, float) - .42) * .4605
def fin_hinge(y): return 16.05 - (np.asarray(y, float) - .68) * .479
def fin_x(y): return 1.55 + (np.asarray(y, float) - .53) * .507
FIN_T = K({.2: .215, .6: .20, 1.5: .15, 2.6: .095, 3.33: .062})
YT, YR = 3.33, .70


def fin_skin(y, z, s):
    """point of the fin's outer (s = 1) or inner side"""
    f = np.clip((z - fin_le(y)) / (fin_te(y) - fin_le(y)), 0, 1); h = FIN_T(y) * .5 * foil(f) + .003 * tail_edge(f); h = h * np.sqrt(np.clip(1 - (np.clip(np.asarray(y, float) - (YT - .035), 0, 1) / .035) ** 2, 0, 1)); c = .892; return np.stack([fin_x(y) + s * h * c, np.broadcast_to(y, np.shape(z)) - s * h * .452, z], -1)


def fin():
    g = np.array([0, .002, .008, .022, .05, .10, .18, .28, .40, .54, .68, .82, .93, 1.]); h = np.array([0, .10, .28, .5, .72, .9, 1.]); y = np.array([.25, .45, YR - .008, 1.0, 1.4, 1.8, 2.2, 2.6, 3.0, 3.2, 3.295, 3.318, 3.33])
    for s, c in ((1, 'finO'), (-1, 'finI')):
        sp = s > 0; z = np.array([fin_le(y) + q * (fin_hinge(y) - fin_le(y)) for q in g]); P = fin_skin(y, z, s); both('fin' + c, P, P[..., [2, 1]], c, soft=('row0',), flip=sp, split=sp)
        yy = y[:3]; z = np.array([fin_hinge(yy) + q * (fin_te(yy) - fin_hinge(yy)) for q in h]); P = fin_skin(yy, z, s); both('finroot' + c, P, P[..., [2, 1]], c, flip=sp, split=sp)
        yy = np.concatenate([[YR], y[3:]]); hz = fin_hinge(yy) + .012; z = np.array([hz + q * (fin_te(yy) - hz) for q in h]); P = fin_skin(yy, z, s); both('rud' + c, P, P[..., [2, 1]], c, 'Rud', flip=sp, split=sp)
    yy = np.concatenate([[YR - .008], y[3:]]); z = fin_hinge(yy); a, b = fin_skin(yy, z, -1), fin_skin(yy, z, 1); m = (a + b) / 2 - [0, 0, .04]; W = np.stack([a, m, b]); both('fin_spar', W, W[..., :2] * .3, 'dark', split=False)
    yb = np.full(len(h), YR - .008); z = fin_hinge(yb) + h * (fin_te(yb) - fin_hinge(yb)); W = np.stack([fin_skin(yb, z, -1), fin_skin(yb, z, 1)]); both('fin_under', W, W[..., [2, 0]] * .3, 'dark', split=False, flip=True)
    yb = np.full(len(h), YR); z = fin_hinge(YR) + .012 + h * (fin_te(YR) - fin_hinge(YR) - .012); W = np.stack([fin_skin(yb, z, -1), fin_skin(yb, z, 1)]); both('rud_e', W, W[..., [2, 0]] * .3, 'dark', 'Rud', split=False)
    yy = np.concatenate([[YR], y[3:]]); z = fin_hinge(yy) + .012; a, b = fin_skin(yy, z, 1), fin_skin(yy, z, -1); m = (a + b) / 2; r = (a - b) / 2; k = np.linalg.norm(r, axis=1)[:, None]; N = np.array([m + r * np.sin(t) - [0, 0, 1.] * k * .55 * np.cos(t) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); both('rud_n', N, N[..., [2, 1]] * .3, 'dark', 'Rud', split=False)


# ---------------------------------------------------------------- tail beams, centre boom, nozzles
def zig(x): return np.interp(np.abs(x), [0, .15, .45, .65, .90, XI], [15.45, 15.47, 15.72, 15.50, 15.72, 15.49])       # rear edge of the skin above the nozzles
def zag(x): return np.interp(np.abs(x), [.15, .40, .65, .93, XI], [15.42, 15.65, 15.47, 15.65, 15.44])                   # below
def beam_in(z): return XI + np.maximum(np.asarray(z, float) - 17.5, 0) * 1.232
B_TOP = {ZN: 0, 15.5: -.018, 15.7: -.045, 16.2: -.105, 16.9: -.19, 17.4: -.262, 17.8: -.33, 18.19: -.40}          # how far the upper side of the beam lies below the section at ZN
B_BOT = {ZN: 0, 15.46: .006, 15.7: .040, 16.0: .10, 16.5: .20, 17.0: .32, 17.4: .42, 17.8: .52, 18.19: .60}


def beams(b):
    top, low = b['back'][-1, 7:], b['side2'][-1, :15][::-1]          # sections at ZN: upper side from XI outwards, lower side from the corner to the outer edge
    t0 = arc(top[:, :2]) + feats(ZN)[2]['m4']; zs = [ZN, 15.35, 15.5, 15.75, 16.0, 16.3, 16.6, 16.9, 17.2, 17.5, 17.75, 17.95, 18.08, 18.15, 18.19]; bt, bb = K(B_TOP), K(B_BOT); U, L = [], []
    for z in zs:
        xi = beam_in(z); k = (XB - xi) / (XB - XI); u, l = top.copy(), low.copy(); u[:, 0] = XB - (XB - top[:, 0]) * k; l[:, 0] = XB - (XB - low[:, 0]) * k; w = smooth(ZN, 17.6, z); ce = .20
        u[:, 1] = np.maximum(lerp(top[:, 1], top[:, 1].mean() * .35 + top[:, 1] * .65, w) + bt(z), ce + .012 + .0 * w); l[:, 1] = np.minimum(low[:, 1] + bb(z) * np.clip((ce - low[:, 1]) / .7, 0, 1.2), ce - .012); u[:, 2] = l[:, 2] = z; h = .075 * smooth(15.45, 16.4, z) * (1 - smooth(16.9, 18.05, z)) * np.exp(-((l[:, 0] - lerp(XI, XB, .52)) / .16) ** 2); l[:, 0] += .55 * h; l[:, 1] -= .8 * h; U.append(u); L.append(l)
    U, L = np.array(U), np.array(L); both('beam_t', U, np.stack([U[..., 2], np.repeat(t0[None], len(zs), 0)], -1), 'top'); a = feats(ZN)[2]; v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(low[::-1, :2], axis=0), axis=1))])[::-1]; both('beam_b', L, np.stack([L[..., 2], np.repeat(v[None], len(zs), 0)], -1), 'side', flip=True)
    W = np.stack([U[:, 0], L[:, 0]]); both('beam_i', W, np.stack([W[..., 2], W[..., 1] + 1.0], -1), 'beam', split=False); W = np.stack([U[:, -1], L[:, -1]]); both('beam_o', W, np.stack([W[..., 2], W[..., 1] - .3], -1), 'beam', split=False, flip=True); r = np.concatenate([U[-1], L[-1][::-1], U[-1][:1]]); fan('beam_e', r.mean(0), r, 'dark', flip=True)
    # boom between the nozzles
    zs = np.array([ZN - .3, ZN, 15.6, 16.0, 16.5, 17.0, 17.3, 17.42, 17.52, 17.58]); w = np.array([.15, .15, .15, .15, .15, .15, .147, .125, .075, .02]); yt = np.interp(zs, [14.9, ZN, 16.0, 17.0, 17.4, 17.58], [.60, .592, .475, .275, .185, .128]); yb = np.interp(zs, [14.9, ZN, 15.6, 16.0, 16.5, 17.0, 17.4, 17.58], [-.48, -.49, -.40, -.22, -.12, -.035, .025, .085]); R = []
    for z, a, t, d in zip(zs, w, yt, yb): c = min(.05, a * .45, (t - d) * .3); R.append([(0, t, z), (a - c, t, z), (a - c * .3, t - c * .3, z), (a, t - c, z), (a, d + c, z), (a - c * .3, d + c * .3, z), (a - c, d, z), (0, d, z)])
    R = np.array(R); p = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R[1], axis=0), axis=1))]); both('boom', R, np.stack([R[..., 2], np.repeat(p[None], len(R), 0)], -1), 'boom', split=False); fan('boom_end', R[-1].mean(0) * [0, 1, 1], R[-1], 'dark', flip=True)


YTE, YBE = .415, .035           # trailing edges of the nozzle flaps
def te_z(x): return 16.87 - np.abs(np.asarray(x, float) - .625) * .80


def nozzle(b):
    # skin above: from the section at ZN to the zigzag edge, below: to the W-shaped edge
    xs = b['back'][-1, 1:8, 0]; xs = np.interp(np.arange(len(xs)), np.arange(len(xs)), xs); g = np.array([0, .35, .7, 1.]); Z = ZN + g[:, None] * (zig(xs) - ZN); P = np.array([[(x, float(S.surf_y(x, min(z, 15.74))), z) for x, z in zip(xs, r)] for r in Z]); P[0] = b['back'][-1, 1:8]; tt = np.array([feats(ZN)[2][f'm{k}'] for k in range(5)]); v = np.interp(xs, XM, tt); both('cover', P, np.stack([P[..., 2], np.repeat(v[None], 4, 0)], -1), 'top'); hot_t = P[-1]
    e = P[-1] * [1, 1, 1] - [0, .022, 0]; e[:, 2] -= .0; both('cover_e', np.stack([P[-1], e]), np.stack([P[-1], e])[..., [0, 1]] * .3, 'dark', split=False)
    xb = np.array([XI, 1.02, .93, .80, .65, .52, .40, .28, .15]); c = b['side2'][-1]; Z = ZN + g[:, None] * (zag(xb) - ZN); P = np.array([[(x, float(_t['low'](z)), z) for x, z in zip(xb, r)] for r in Z]); both('cover2', P, np.stack([P[..., 2], P[..., 0]], -1), 'bel'); e = P[-1] + [0, .026, 0]; both('cover2_e', np.stack([P[-1], e]), np.stack([P[-1], e])[..., [0, 1]] * .3, 'dark', split=False)
    # what closes the slit between the skin and the beam in the middle
    q = np.array([[(x, float(S.surf_y(x, z)) - .012, z) for x in (.10, .20)] for z in (ZN - .05, 15.30, 15.40, 15.475)]); both('slit', q, q[..., [0, 2]] * .3, 'dark', split=False)
    # flaps: outside, trailing edge, inside to the throat, then the duct to the round end of the engine
    xf = np.linspace(.152, XI - .002, 13); gf = np.array([0, .25, .5, .75, .93, 1.]); hump = lambda x: np.interp(x, hot_t[:, 0], hot_t[:, 1])
    for up in (True, False):
        ob = 'NozT' if up else 'NozB'   # (the flaps turn: tools/hd/nozzles.py, GLSL_NOZ in src/15_draw.js)
        z0 = (zig(xf) if up else zag(xf)) - .10; y0 = (hump(xf) - .020) if up else np.array([_t['low'](z) for z in z0]) + .020; y1 = YTE if up else YBE; Z = z0 + gf[:, None] * (te_z(xf) - z0); k = gf[:, None] ** 1.15; Y = y0 + (y1 - y0) * k; P = np.stack([np.repeat(xf[None], 6, 0), Y, Z], -1); both('flap' + 'BT'[up], P, np.stack([P[..., 2] - 15., P[..., 0] + (0 if up else 1.1)], -1), 'noz', obj=ob, split=False, flip=not up)
        s = -1 if up else 1; yi = np.interp([0, .04, .35, .75, 1.1, 1.5], [0, .04, .35, .75, 1.1, 1.5], [y1 + s * .012, y1 + s * .022, y1 + s * .035, y1 + s * .055, y1 + s * .03, y1 - s * .03]); I = np.array([np.stack([xf, np.full(13, y), te_z(xf) - d * (te_z(xf) - 15.37 + .0) / 1.5], 1) for d, y in zip((0, .04, .35, .75, 1.1, 1.5), yi)]); E = np.stack([P[-1], I[0]]); both('flap_te' + 'BT'[up], E, np.stack([E[..., 0], E[..., 1] * .3 + 2.4], -1), 'noz', obj=ob, split=False, flip=not up); both('flap_in' + 'BT'[up], I, np.stack([17. - I[..., 2], I[..., 0] + (0 if up else 1.1)], -1), 'nozin', obj=ob, split=False, flip=not up)
        for j in (0, -1): z = P[:, j, 2]; q = np.interp(z, I[::-1, j, 2], I[::-1, j, 1]); W = np.stack([P[:, j], np.stack([P[:, j, 0], q, z], 1)]); both('flap_s' + 'BT'[up] + '01'[j], W, W[..., [2, 1]] * .3, 'dark', obj=ob, split=False, flip=(j == 0) != up)
    # inner side walls: the boom and the beam carry them; behind the throat a duct from the rectangle to the circle
    cy, r = .20, .47; hx, hy = (XI - .002 - .152) / 2, (YTE - YBE) / 2 + .03; cx = (XI - .002 + .152) / 2; q = np.arctan2(hy, hx); a = np.concatenate([np.linspace(u, v, k, endpoint=False) for u, v, k in ((-q, q, 6), (q, np.pi - q, 10), (np.pi - q, np.pi + q, 6), (np.pi + q, 2 * np.pi - q, 10))] + [[2 * np.pi - q]]); cs, sn = np.cos(a), np.sin(a); k = 1 / np.maximum(np.abs(cs) / hx, np.abs(sn) / hy); D = []
    for z, w in ((15.37, 0), (15.1, .25), (14.8, .7), (14.5, 1), (13.9, 1), (13.5, 1)): R = (1 - w) * k + w * r; D.append(np.stack([lerp(cx, .62, w) + R * cs, lerp((YTE + YBE) / 2, cy, w) + R * sn, np.full(33, z)], 1))
    D = np.array(D); both('nozduct', D, np.stack([17. - D[..., 2], np.repeat(a[None] * .48 + 2.3, len(D), 0)], -1), 'nozin', obj='NozD', split=False, flip=True)
    F = np.array([np.stack([.62 + q * cs, cy + q * sn, np.full(33, z)], 1) for q, z in ((r, 13.5), (.36, 13.53), (.24, 13.58), (.10, 13.80), (0, 13.88))]); both('holder', F, F[..., :2] - [.62, cy], 'holder', obj='NozD', split=False, flip=True)


def build():
    PATCHES.clear(); b = body(); intake(b); wing(b); stab(); fin(); beams(b); nozzle(b); return PATCHES
