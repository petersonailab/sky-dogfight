"""Eurofighter Typhoon: all parts of the airframe as patches (kit/geom.py). The engine nozzles with the steel shrouds in front of them are fitted afterwards (tools/hd/nozzles.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, ZD, ZW, ZH, ZN, XR, XF, XT, NOZ
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, foil, softened
from kit.bits import sw

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
GW = np.array([0, .0015, .006, .016, .036, .07, .12, .18, .25, .32, .385, .4035, .4115, .4150, .4170, .48, .5630, .5660, .5705, .5810, .60, .64, .70, .80, .90, 1.])          # along the chord of the wing, from the leading edge to the hinge (the ends of the missiles' hollows among them)
GT = np.array([0, .10, .28, .5, .72, .89, 1.])                                                                 # along the chord of a control surface
R_NOSE = [0, .003, .01, .03, .07, .12, .19, .29, .42, .60, .82, 1.08, 1.36, 1.64, 1.90, 2.05, 2.16, S.ZWS]
R_COCK = [S.ZWS, 2.253, 2.26, 2.272, 2.29, 2.32, 2.36, S.ZG0, 2.408, 2.42, 2.44, 2.47, 2.52, 2.60, 2.70, 2.82, 2.98, 3.15, 3.32, 3.48, 3.62, 3.76, 3.90, 4.05, 4.20, 4.35, 4.5, 4.64, 4.78, 4.9, ZD]
R_BODY = [ZD + 1e-4, 5.07, 5.12, 5.135, 5.17, 5.23, 5.32, 5.42, 5.52, 5.62, 5.71, 5.77, 5.805, 5.818, 5.835, 5.86, 5.90, 5.95, 6.0, 6.07, 6.12, 6.155, S.ZG1, 6.25, 6.33, 6.43, 6.53, 6.63]
R_MID = [6.63] + [float(z) for z in ZW + GW * (ZH - ZW)]
R_AFT = [ZH + 1e-4, 12.30, 12.50, 12.72, 12.92, 13.06, 13.115, 13.125, 13.20, 13.30, 13.36, 13.42, 13.48, 13.53, 13.57, 13.60, 13.614, 13.624, 13.65, ZN]
MROOT = R_MID.index(float(ZW))             # row in which the wing begins


# ---------------------------------------------------------------- chart coordinates across the body (see kit/geom.py loft); along it: z
def c_front(z, f, t): return f['W'] - t          # nose and cockpit, upwards from the widest point
def c_top(z, f, t): return t                     # back and wing roots: the distance from the centre line
def c_low(z, f, t): return f['B'] - t            # side and underside, from its centre line


def loft(zs, groups, chart): return G.loft(zs, groups, S.outline, chart)
def edge(name, a, b, obj='Body', flip=False, chart='dark'): W = np.stack([a, b]); both(name, W, W[..., [0, 2]] * .3, chart, obj, split=False, flip=flip)
def rows(x, z0, z1, g): x = np.asarray(x, float); return np.repeat(x[None], len(g), 0), z0 + g[:, None] * (z1 - z0)
def length(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def nose_of(name, a, b, obj, r=1.0, n=7, chart='dark'):
    """rounded front of a control surface between the front edges a (above) and b"""
    m, h = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(h, axis=1)[:, None]; f = np.array([0, 0, -1.]) * k * r; P = np.array([m + h * np.sin(t) + f * np.cos(t) for t in np.radians(np.linspace(90, -90, n))]); both(name, P, P[..., [0, 1]] * .3, chart, obj, split=False, flip=True)


CS, CW, CV, CJ, CX, CE, CY, CN, CM, CQ, CB = 8, 9, 4, 3, 3, 5, 5, 3, 4, 7, 9          # numbers of columns; where patches meet they are the same
UP = [('G', 'S', CS), ('S', 'W', CW), ('W', 'V', CV), ('V', 'J', CJ), ('J', 'X', CX), ('X', 'R', CE - 3), ('R', 'E', 3)]; IV = CS + CW + CV; IJ = IV + CJ; IE = IJ + CX + CE
LO = [('E2', 'R2', 3), ('R2', 'Y', CY - 3), ('Y', 'N', CN), ('N', 'M', CM), ('M', 'Q', CQ), ('Q', 'B', CB)]; NL = CY + CN + CM + CQ + CB + 1
BELLY = ('V', 'B', 12)


def body():
    N, UN = loft(R_NOSE, [('T', 'W', CS + CW), ('W', 'V', CV), BELLY], c_front); F, UF = loft(R_COCK, UP[:3] + [BELLY], c_front)
    T, UT = loft(R_BODY + R_MID[1:], UP, c_top); m = len(R_BODY) - 1 + MROOT; T[m:, -1] = np.stack([np.full(len(GW), XR), S.wing_y(XR, np.array(R_MID[MROOT:]))[0], R_MID[MROOT:]], 1)
    L, UL = loft(R_BODY + R_MID[1:], LO, c_low); L[m:, 0] = np.stack([np.full(len(GW), XR), S.wing_y(XR, np.array(R_MID[MROOT:]))[1], R_MID[MROOT:]], 1)
    N[0] = [0, 0, -.001]; F[-1, :IV + 1] = T[0, :IV + 1]; both('nose', N, UN, 'front'); both('front', F, UF, 'front'); both('top', T, UT, 'top'); both('low', L, UL, 'low')
    B, UB = loft(R_AFT, UP, c_top); C, UC = loft(R_AFT, LO, c_low); B[0, :IV + 1] = T[-1, :IV + 1]; C[0, CY + CN:] = L[-1, CY + CN:]
    k = np.argmin(np.abs(T[-1, :, 0] - XF)); both('back', B, UB, 'top'); both('tail', C, UC, 'low')
    a, b = T[:m + 1, -1], L[:m + 1, 0]; both('strake_e', np.stack([a, b]), np.stack([a, b])[..., [2, 1]] * .3, 'skin', split=False, flip=True)
    a, b = B[:, -1], C[:, 0]; w = np.radians([90, 45, 0, -45, -90])[:, None, None]; W = (a + b) / 2 + (a - b) / 2 * np.sin(w) + np.outer(np.interp(a[:, 2], [ZH, 12.9, 13.3, 13.5, ZN], [0, .012, .020, .045, 0]), [1, 0, 0]) * np.cos(w); both('fairing_e', W, np.stack([W[..., 2], np.repeat(UC[0, 0, 1] + np.arange(5)[:, None] * .025, len(a), 1)], -1), 'low', flip=True, soft=('row0',))
    q = np.concatenate([T[-1, IJ:], L[-1, :CY + CN + 1]]); w = np.concatenate([B[0, IJ:], C[0, :CY + CN + 1]]); edge('hinge_r', q, w, chart='skin')          # behind the hinge of the flaperons the body is narrower (a strip of this wall can be seen from behind: not dark)
    # rear end: the wall round the engines, the dark gap round their shrouds
    e = np.concatenate([B[-1, CS:], C[-1]]); h = np.linspace(0, 1, 9)[1:, None]; o = np.array([0, e[0, 1], ZN]); e = np.concatenate([e, e[-1] + (o - e[-1]) * h, (o + (e[0] - o) * np.linspace(0, 1, 5)[1:, None])]); d = e[:, :2] - NOZ; r = np.linalg.norm(d, axis=1)[:, None]; h = np.unwrap(np.arctan2(d[:, 0], d[:, 1])); h = np.maximum.accumulate(h) + np.arange(len(h)) * 1e-4; i = np.c_[NOZ[0] + .536 * np.sin(h), NOZ[1] + .536 * np.cos(h), e[:, 2]]; k = i[:, 0] < 0; c = np.sqrt(.536 ** 2 - NOZ[0] ** 2); i[k, 1] = NOZ[1] + np.where(i[k, 1] > NOZ[1], c, -c); i[k, 0] = 0; i[-1] = i[0]
    both('rim', np.stack([e, i]), np.stack([e, i])[..., :2], 'rear', split=False); j = i - [0, 0, .12]; both('gap', np.stack([i, j]), np.stack([i, j])[..., [2, 1]] * .3, 'dark', split=False, skip=((i[:-1, 0] < 1e-6) & (i[1:, 0] < 1e-6))[None]); fan('gap_e', np.array([*NOZ, ZN - .12]), j, 'dark', flip=True)
    return F, T, L, B


# ---------------------------------------------------------------- housing of the braking parachute: carries the spine on over the engines
def chute(B):
    A = B[-1, :CS + 1]; n = 8; P = [np.concatenate([A, A[-1] * np.stack([np.linspace(1, 0, n), np.ones(n), np.ones(n)], 1)[1:]])]
    for z in (13.70, 13.78, 13.95, 14.15, 14.34, 14.50, 14.62, 14.69, 14.73, 14.755, 14.768, 14.772):
        t = float(np.interp(z, [ZN, 13.98, 14.19, 14.344, 14.495, 14.646, 14.77], [.714, .710, .695, .680, .662, .638, .615])); w = float(np.interp(z, [ZN, 13.80, 14.2, 14.6, 14.77], [.158, .172, .172, .166, .158])); b = float(np.interp(z, [ZN, 13.8, 14.77], [.425, .385, .375])); q = max((z - 14.68) / .0925, 0); o = .075 * (1 - np.sqrt(max(1 - q * q, 0)))
        q = softened([(0, t - o), (w - o, t - o - .012), (w - o, b + o), (0, b + o)], [0, .085, .030, 0], 7); s = length(q); k = s[int(np.argmax(q[:, 0] - q[:, 1] * .10))]; t = np.concatenate([np.linspace(0, k, CS + 1), np.linspace(k, s[-1], n)[1:]]); P.append(np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1]), np.full(len(t), z)])
    P = np.array(P); s = length(P[3]); both('chute', P, np.stack([P[..., 2], np.repeat(s[None], len(P), 0)], -1), 'top'); fan('chute_e', np.array([0, .49, 14.774]), P[-1], 'skin', flip=True)


# ---------------------------------------------------------------- air intake: from the lips to where it joins the body, the slot above it, the two ducts
LIP = np.array([(0, -.337, 4.15), (.15, -.332, 4.15), (.308, -.318, 4.15), (.459, -.297, 4.15), (.58, -.262, 4.15), (.67, -.224, 4.15), (.709, -.213, 4.152),          # front edge of the plate, half of it
                (.7175, -.226, 4.26), (.728, -.241, 4.385), (.745, -.265, 4.59), (.758, -.284, 4.75), (.766, -.296, 4.845),                                                 # its side: straight back to the side lip
                (.773, -.350, 4.848), (.780, -.418, 4.852), (.798, -.544, 4.856), (.816, -.670, 4.860), (.832, -.765, 4.862), (.838, -.795, 4.863), (.834, -.820, 4.864), (.815, -.840, 4.866),          # side lip, corner
                (.75, -.861, 4.868), (.67, -.888, 4.871), (.52, -.927, 4.875), (.369, -.959, 4.878), (.218, -.977, 4.880), (0, -.985, 4.881)])                               # lower lip
FRONT, TOPC, LOWC = 6, 11, 18          # numbers of the plate's front corner, of the corner between plate and side, of the lower corner
FAN, RF, ZF, ZC = np.array([.4875, -.100]), .355, 10.1, 5.12                                 # face of the engine's fan; plane in which each duct is a closed box
SPLIT = np.array([(0, -.970, 4.868), (0, -.950, 4.822), (0, -.912, 4.780), (0, -.803, 4.680), (0, -.659, 4.592), (0, -.507, 4.524), (0, -.392, 4.477)])          # front edge of the wall between the ducts


def along(P, a, b, n):
    """n + 1 points evenly along a stretch (numbers of its ends) of a polyline"""
    q = P[a:b + 1]; s = length(q); t = np.linspace(0, s[-1], n + 1); return np.stack([np.interp(t, s, q[:, k]) for k in range(3)], 1)


def inset(p, off):
    """a closed ring of points (seen in the plane of a section) moved inwards"""
    n = len(p); d = np.zeros((n, 2)); q = p[:, :2]
    for k in range(n): u, v = q[k] - q[k - 1], q[(k + 1) % n] - q[k]; u, v = u / max(np.hypot(*u), 1e-9), v / max(np.hypot(*v), 1e-9); m = u + v; m /= max(np.hypot(*m), .5); d[k] = np.array([m[1], -m[0]]) / max(float(m @ u), .5)
    r = p.copy(); r[:, :2] += d * np.broadcast_to(np.asarray(off, float), (n,))[:, None]; return r


def intake(F, T, L):
    na = 9; J, side = T[0, IJ:], L[0]; s = length(side); c = int(np.argmin(np.hypot(side[:, 0] - .872, side[:, 1] + .800))); u = lambda a, b: (s[a:b + 1] - s[a]) / (s[b] - s[a])
    def part(a, b, t): q = LIP[a:b + 1]; w = length(q); return np.stack([np.interp(t * w[-1], w, q[:, k]) for k in range(3)], 1)
    A = np.concatenate([along(LIP, 0, FRONT, na), along(LIP, FRONT, TOPC, CX + CE)[1:], part(TOPC, LOWC, u(0, c))[1:], part(LOWC, len(LIP) - 1, u(c, len(side) - 1))[1:]])          # front edge, a point for every column
    x = np.linspace(0, J[0, 0], na + 1); roof = np.stack([x, lerp(-.300, J[0, 1], (x / J[0, 0]) ** 2), np.full(na + 1, ZD)], 1); D = np.concatenate([roof[:-1], J, side[1:]]); n = len(A); np_ = na + CX + CE          # the same points where the intake joins the body
    ring = lambda P: np.concatenate([P, P[-2:0:-1] * [-1, 1, 1]]); T0, IN = .009, .026; e = lambda g, w: 1 - np.sqrt(1 - (1 - min(g / w, 1)) ** 2)
    def outer(g, off=0.):          # g metres behind the front edge
        z = np.minimum(A[:, 2] + g, ZD); w = np.clip((z - A[:, 2]) / (ZD - A[:, 2]), 0, 1)[:, None]; r = lerp(A, D, w); r[:, 2] = z; return inset(ring(r), off)[:n] if off else r
    Q = [outer(g, T0 * e(g, .030)) for g in (0, .002, .007, .017, .030)]; f = lambda g: np.c_[lerp(A, D, g)[:, :2], lerp(A[:, 2], ZD, g)]; Q += [lerp(Q[4], f(g), 1.) for g in (.22, .40, .60, .80)] + [D]; Q = np.array(Q); lip = Q[0]
    v = length(D); both('plate', Q[:, :np_ + 1], Q[:, :np_ + 1][..., [2, 0]], 'plate', soft=('row0',)); both('cowl', Q[:, np_:], np.stack([Q[:, np_:, 2], np.repeat(v[-1] - v[None, np_:], len(Q), 0)], -1), 'low', soft=('row0',))
    # the slot between plate and forebody ends in a wall with a rounded front
    from scipy.interpolate import LinearNDInterpolator
    q = Q[:, :np_ + 1].reshape(-1, 3); fy = LinearNDInterpolator(q[:, [0, 2]], q[:, 1]); z = np.array([4.42, 4.425, 4.445, 4.48, 4.54, 4.62, 4.72, 4.82, 4.91, 4.97, ZD]); x = np.interp([0, .09, .21, .34, .49, .63, .75, .85, .93, .975, 1], [0, 1], [0, T[0, IV, 0]]); P = []
    for a, c_ in zip(x, z): o, w, f = S.outline(c_); k = o[:, 1][w > f['W']]; h = o[:, 0][w > f['W']]; top = float(np.interp(a, h[::-1], k[::-1])) + .012 * min((ZD - c_) / .05, 1); low = float(fy(a, c_)) - .012; P.append([(a, lerp(top, low, t), c_) for t in np.linspace(0, 1, CJ + 1)])
    P = np.array(P); P[-1] = T[0, IV:IJ + 1]; both('wedge', P, P[..., [2, 1]], 'plate')
    # one duct on each side of the dividing wall: rounded lips, the box behind them, then up and round to the face of the engine
    ns = 8; sp = along(SPLIT, 0, len(SPLIT) - 1, ns); A2 = np.concatenate([lip, sp[1:], lip[:1]]); m = len(A2); box_ = np.concatenate([[(.045, -.432)], G.rounded([(.045, -.432), (.768, -.345), (.828, -.672), (.725, -.780), (.34, -.885), (.045, -.905)], [0, .035, .07, .09, .10, .07], 6)[1:], [(.045, -.432)]]); w = length(box_)
    near = lambda p: float(w[int(np.argmin(np.hypot(*(box_ - p).T)))]); a0, a1, a2, a3 = near((.60, -.375)), near((.765, -.352)), near((.780, -.730)), near((.052, -.87)); ts = np.concatenate([np.linspace(0, a0, na + 1), np.linspace(a0, a1, CX + CE + 1)[1:], lerp(a1, a2, u(0, c))[1:], lerp(a2, a3, u(c, len(side) - 1))[1:], np.linspace(a3, w[-1], ns + 1)[1:], [w[-1]]]); E = np.stack([np.interp(ts, w, box_[:, 0]), np.interp(ts, w, box_[:, 1]), np.full(m, ZC)], 1)
    lead = lambda y: np.interp(y, SPLIT[:, 1], SPLIT[:, 2]); half = lambda y, z: .0035 * np.clip((z - lead(y)) / .01, 0, 1) + .0415 * np.clip((z - lead(y)) / .19, 0, 1); split = np.arange(m) >= n; split[0] = True; W = [A2]; far = ZC - A2[split, 2]          # (half thickness of the dividing wall: a wedge up to 19 cm behind its front edge; the middle of the plate opens exactly where that begins)
    for i, g in enumerate((.004, .013, .030, .128, .316, .355, .515, .73, 1.)):          # the first three: metres, the others: part of the way (the fifth in the middle of the plate: where the dividing wall begins)
        z = np.minimum(A2[:, 2] + g, ZC) if i < 3 else lerp(A2[:, 2] + .030, ZC, g); z[split] = A2[split, 2] + ((.004, .013, .030, .055, .11, .19)[i] if i < 6 else lerp(.19, far, (i - 5) / 3)); z[[0, -1]] = A2[0, 2] + (.004, .013, .030, .11, .22, .327, .517, .74, .97)[i]; k = np.clip((z - A2[:, 2]) / (ZC - A2[:, 2]), 0, 1); o = T0 + (IN - T0) * np.sqrt(1 - (1 - min(g / .030, 1)) ** 2); r = np.concatenate([inset(ring(lip), o)[:n], A2[n:]]); r = lerp(r, E, (k ** .8)[:, None]); r[:, 2] = z
        r[split, 0] = half(r[split, 1], z[split]); r[:n, 0] = np.maximum(r[:n, 0], half(r[:n, 1], z[:n])); r[-1] = r[0]; W.append(r)
    o = E[:, :2] - E[:-1, :2].mean(0); C = E[:-1, :2].mean(0); h = np.unwrap(np.arctan2(o[:, 1], o[:, 0]))
    for g in (.06, .13, .22, .32, .44, .56, .68, .80, .90, 1.): a = float(smooth(-.10, 1, g) - .026 * (1 - g)); r = lerp(o, np.stack([RF * np.cos(h), RF * np.sin(h)], 1), float(smooth(0, .75, g))); W.append(np.c_[lerp(C, FAN, a) + r, np.full(m, lerp(ZC, ZF, g))])
    W = np.array(W); v = length(W[9]); both('duct', W, np.stack([W[..., 2], np.repeat(v[None], len(W), 0)], -1), 'ductin', split=False, flip=True)
    a = np.linspace(0, 2 * np.pi, 33); P = np.array([np.stack([FAN[0] + r * np.cos(a), FAN[1] + r * np.sin(a), np.full(33, z)], 1) for r, z in ((RF + .01, ZF), (.26, ZF - .01), (.15, ZF - .02), (.09, ZF - .10), (0, ZF - .16))]); both('fan', P, P[..., :2] - FAN, 'fan', split=False)


# ---------------------------------------------------------------- wings: fixed part up to the hinge, two flaperons on each side
XE = [(XF - .012, 3.327), (3.331, XT - .014)]          # inner and outer end of the flaperons (the inner one begins inside the fairing: no gap; a wider one between the two shows as a dotted black line)


def surface(name, X, Z, obj='Body', soft=(), flip=False):
    """both sides of the wing over the plan points (X, Z)"""
    u, l = S.wing_y(X, Z); out = []
    for up, c in ((True, 'wingU'), (False, 'wingL')): P = np.stack([X, u if up else l, Z], -1); both(name + '_' + 'lu'[up], P, P[..., [2, 0]], c, obj, flip=(not up) != flip, soft=soft, split=up); out.append(P)
    return out


def wing():
    x = np.array([XR, 1.88, 2.25, 2.7, 3.2, 3.33, 3.8, 4.3, 4.8, 5.12, XT]); X, Z = rows(x, S.wing_le(x), S.hinge(x), GW); u, l = surface('wing', X, Z, soft=('row0',)); edge('tip_e', u[:, -1], l[:, -1], flip=True, chart='skin'); edge('hinge_w', u[-1], l[-1])
    for nm, (a, b) in zip('IO', XE):
        x = np.array([a, 1.6, 2.0, 2.5, 3.0, b] if nm == 'I' else [a, 3.8, 4.3, 4.8, b]); o = 'Elevon' + nm; X, Z = rows(x, S.hinge(x) + .012, S.wing_te(x), GT); u, l = surface('elev' + nm, X, Z, o); nose_of('elev_n', u[0], l[0], o, .6); edge('elev_0', u[:, 0], l[:, 0], o); edge('elev_1', u[:, -1], l[:, -1], o, True); edge('elev_t', u[-1], l[-1], o, chart='skin')


# ---------------------------------------------------------------- canards: one piece each, hanging down
CSL = -.2792          # their slope, metres down per metre outwards
def canard_y(x): return .172 + (np.asarray(x, float) - .67) * CSL
def canard_le(x): x = np.asarray(x, float); return np.where(x < 1.925, 2.706 + (x - .789) * 1.0262, 3.872 + 1.35 * (x - 1.925) + 14 * np.maximum(x - 1.935, 0) ** 2)
def canard_te(x): x = np.asarray(x, float); return np.where(x < 1.925, 4.005 + (x - .735) * .3138, 4.378 - 3.5 * np.maximum(x - 1.940, 0))
def canard():
    g = np.array([0, .0025, .010, .028, .065, .13, .22, .33, .45, .57, .69, .80, .89, .96, 1.]); q = np.array([0, .10, .24, .40, .56, .72, .86, .95, 1.]); P = []
    for t in g:          # the inner end runs beside the fuselage
        x0 = float(np.interp(lerp(2.60, 4.00, t), [2.4, 2.706, 3.038, 3.46, 3.85, 4.2], [.565, .600, .630, .676, .720, .742])) + .010; x = np.concatenate([lerp(x0, 1.925, q), [1.945, 1.960]]); le, te = canard_le(x), canard_te(x); f = t; c = te - le; h = .5 * np.interp(x, [.7, 1.9, 1.96], [.058, .042, .020]) * c * foil(f) + .0022 * G.tail_edge(np.array(f)) * (x < 1.95); P.append(np.stack([x, canard_y(x), le + f * c, h], -1))
    P = np.array(P); d = np.array([-CSL, 1]) / np.hypot(CSL, 1)
    for up in (True, False): sg = 1 if up else -1; R = np.stack([P[..., 0] + sg * P[..., 3] * d[0], P[..., 1] + sg * P[..., 3] * d[1], P[..., 2]], -1); both('canard_' + 'lu'[up], R, np.stack([P[..., 2], P[..., 0]], -1), 'canardU' if up else 'canardL', 'Canard', flip=not up, soft=('row0',)); u = R if up else u; l = R
    edge('canard_0', u[:, 0], l[:, 0], 'Canard', chart='skin'); edge('canard_1', u[:, -1], l[:, -1], 'Canard', True, chart='skin'); edge('canard_t', u[-1], l[-1], 'Canard', chart='skin')


# ---------------------------------------------------------------- fin with its rounded cap, rudder
YB, YR0, YR1, YT = .600, .742, 3.062, 3.567          # foot inside the spine, lower and upper end of the rudder, top
_cap = K({3.20: 14.590, 3.28: 14.690, 3.36: 14.792, 3.43: 14.888, 3.48: 14.966, 3.52: 15.040, 3.545: 15.105, 3.560: 15.170, YT: 15.250})
def fin_le(y): y = np.asarray(y, float); return np.where(y < 3.20, 12.168 + (y - 1.475) * 1.4035 , _cap(np.maximum(y, 3.20)))
def fin_te(y): y = np.asarray(y, float); return np.minimum(14.646 + (y - .783) * .4831, 15.965 - 3.2 * np.maximum(y - 3.44, 0) ** 1.0 * 1.6)
def fin_cut(y): return 14.193 + (np.asarray(y, float) - 1.32) * .6231          # hinge of the rudder
FIN_T = K({.6: .205, .9: .192, 1.3: .176, 1.8: .150, 2.4: .114, 3.0: .080, 3.3: .066, 3.45: .056, 3.52: .046, YT: .024})


def fin_skin(y, z):
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); le, te = fin_le(y), fin_te(y); f = np.clip((z - le) / np.maximum(te - le, 1e-6), 0, 1); return np.stack([FIN_T(y) * .5 * foil(f) + .003 * G.tail_edge(f), y, z], -1)


def foot(z): return np.interp(z, [13.870, 13.945, 13.98, 14.19, 14.344, 14.495, 14.646], [.800, .742, .738, .722, .706, .690, .668])          # lower edge of the rudder, its front corner is cut off


def fin():
    g = np.array([0, .0015, .006, .016, .038, .08, .14, .22, .32, .43, .55, .67, .79, .90, 1.]); h = np.array([0, .12, .3, .5, .72, .9, 1.]); y = np.array([YB, YR0 - .012, .95, 1.2, 1.5, 1.85, 2.2, 2.55, 2.85, YR1 + .010])
    z = fin_le(y) + g[:, None] * (fin_cut(y) - fin_le(y)); P = fin_skin(y, z); both('fin', P, P[..., [2, 1]], 'fin', soft=('row0',), flip=True); q = P[-1]; both('fin_spar', np.stack([q * [0, 1, 1] - [0, 0, .03], q]), np.stack([q, q])[..., [2, 1]] * .3, 'dark', split=False)
    y = np.array([YB, YR0 - .012]); z = fin_cut(y) + h[:, None] * (fin_te(y) - fin_cut(y)); z[0, 1] = fin_cut(.79); y = np.stack([np.full(len(h), YB), foot(z[:, 1]) - .012], 1); f = fin_skin(y, z); both('fin_b', f, f[..., [2, 1]], 'fin', flip=True); q = f[:, -1]; both('fin_be', np.stack([q * [0, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'dark', split=False, flip=True)
    # above the rudder: the fin in one piece, with the cap
    k = np.concatenate([g[:-1] * .72, .72 + h * .28]); y = np.array([YR1 + .010, 3.14, 3.20, 3.28, 3.36, 3.43, 3.48, 3.52, 3.545, 3.560, YT]); c = (fin_cut(y[0]) - fin_le(y[0])) / (fin_te(y[0]) - fin_le(y[0])); k = lerp(np.concatenate([g[:-1] * c, c + h * (1 - c)])[:, None], k[:, None], smooth(3.07, 3.20, y)); z = fin_le(y) + k * (fin_te(y) - fin_le(y))
    f = fin_skin(y, z); both('fin_t', f, f[..., [2, 1]], 'fin', soft=('row0',), flip=True); q = f[:, -1]; both('fin_te', np.stack([q * [0, 1, 1] + [0, .003, 0], q]), np.stack([q * [0, 1, 1] + [0, .003, 0], q])[..., [2, 1]], 'fin', flip=True); q = f[len(g) - 1:, 0]; both('fin_tb', np.stack([q * [0, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'dark', split=False)
    q = f[-1]; both('fin_tr', np.stack([q * [0, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'skin', split=False); q = P[-1]
    y = np.array([YR0, 1.05, 1.4, 1.8, 2.2, 2.6, YR1]); z0 = fin_cut(y) + .012; z = z0 + h[:, None] * (fin_te(y) - z0); y = np.repeat(y[None], len(h), 0); z[0, 0] = fin_cut(.80) + .012; y[:, 0] = foot(z[:, 0]); P = fin_skin(y, z); y = y[0]; a = Patch('rud_R', P, P[..., [2, 1]], 'fin_R', 'Rudder', flip=True); add(a, a.mirror('fin_L', 'Rudder', 'rud_L')); r = P[0, :, 0]; N = np.array([np.stack([r * np.sin(t), y, z[0] - .8 * r * np.cos(t)], 1) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); add(Patch('rud_n', N, N[..., [2, 1]] * .3, 'dark', 'Rudder'))
    q = P[-1]; add(Patch('rud_t', np.stack([q * [-1, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'skin', 'Rudder'))
    for k, fl in ((0, False), (-1, True)): q = P[:, k]; W = np.stack([q * [-1, 1, 1], q]); add(Patch('rud_e', W, W[..., [2, 0]] * .3, 'dark', 'Rudder', flip=fl))


# ---------------------------------------------------------------- cooling-air intake at the foot of the fin: a tube that stands clear of the spine, further aft a box; slots at its end, behind them a fairing that fades into the fin
def scoop():
    Z = [11.170, 11.174, 11.184, 11.205, 11.30, 11.42, 11.58, 11.76, 11.96, 12.18, 12.36, 12.47]; n = 25; R = []
    for z in Z:
        g = float(smooth(11.28, 11.86, z)); t = float(np.interp(z, [11.17, 11.35, 12.47], [1.152, 1.150, 1.092])); b = lerp(.882, .60, g); w = float(np.interp(z, [11.17, 11.5, 12.0, 12.47], [.137, .143, .152, .150])); o = .010 * (1 - np.sqrt(max(1 - max(1 - (z - 11.17) / .035, 0) ** 2, 0))); m = lerp((t + b) / 2, t - .150, g); a = np.radians(np.linspace(90, -90, n)); c, s = np.cos(a), np.sin(a); e = lerp(2., 6., g)
        up = np.stack([(w - o) * np.abs(c) ** (2 / lerp(2., 2.4, g)), m + (t - m - o) * np.abs(s) ** (2 / lerp(2., 2.4, g))], 1); lo = np.stack([(w - o) * np.abs(c) ** (2 / e), m - (m - b - o) * np.abs(s) ** (2 / e)], 1); R.append(np.c_[np.where((s >= 0)[:, None], up, lo), np.full(n, z)])
    P = np.array(R); s = length(P[5]); uv = lambda P: np.stack([P[..., 2], np.repeat(s[None], len(P), 0)], -1); both('scoop', P, uv(P), 'scoop', soft=('row0',)); a = P[-1]; b = a * [.62, 1, 1] + [0, 0, .004]; both('scoop_e', np.stack([a, b, b + [0, 0, -.10]]), np.stack([a, b, b])[..., [0, 1]] * .3, 'dark', split=False)
    f = P[0]; c = np.array([0, 1.017]); I = np.array([np.c_[c + (f[:, :2] - c) * k, np.full(n, z)] for k, z in ((1, 11.170), (.955, 11.174), (.93, 11.190), (.90, 11.24), (.86, 11.40), (.80, 11.60), (.74, 11.80))]); both('scoop_i', I, I[..., [2, 1]] * .3, 'dark', split=False, flip=True); fan('scoop_f', np.array([0, 1.017, 11.80]), I[-1], 'dark', flip=True)
    R = []          # the fairing behind the slots: short, it runs out on the fin, its rear edge leans forwards at the foot
    for g in (0, .01, .04, .2, .4, .6, .8, 1.):
        t = lerp(1.078, 1.058, g); m = t - .10; a = np.radians(np.linspace(90, 0, 9)); w = lerp(.140, .083, g); q = np.concatenate([np.stack([w * np.cos(a) ** .8, m + (t - m) * np.sin(a) ** .8], 1), np.stack([np.full(6, w), lerp(m, .56, np.linspace(0, 1, 7)[1:])], 1)]); z = 12.555 + g * (.44 - .20 * np.clip((1.05 - q[:, 1]) / .45, 0, 1)); f = fin_skin(q[:, 1], z)[:, 0]; k = smooth(.75, 1., g); q[:, 0] = np.minimum(q[:, 0], 9) if g < .75 else lerp(q[:, 0], np.minimum(q[:, 0], f - .004), k); R.append(np.c_[q, z])
    P = np.array(R); s = length(P[2]); both('foot', P, np.stack([P[..., 2], np.repeat(s[None], len(P), 0)], -1), 'scoop'); a = P[0]; fan('foot_f', np.array([0, .8, 12.552]), a, 'dark')


# ---------------------------------------------------------------- pods at the wing tips with the aerials of the warning system
POD = np.array([5.472, -.296])
def pod_y(z): return -.402 + (np.asarray(z, float) - 10.872) * .0508          # its axis: the front hangs lower
def pod():
    Z = np.array([10.872, 10.876, 10.89, 10.92, 10.975, 11.06, 11.18, 11.34, 11.60, 11.95, 12.35, 12.72, 13.00, 13.17, 13.28, 13.34, 13.365, 13.373]); r = np.array([.006, .024, .045, .067, .089, .107, .119, .126, .129, .129, .129, .129, .125, .114, .094, .068, .040, .008]); a = np.linspace(np.pi / 2, np.pi / 2 - 2 * np.pi, 29)
    P = np.stack([np.stack([POD[0] + q * np.cos(a), pod_y(z) + q * np.sin(a), np.full(29, z)], 1) for z, q in zip(Z, r)]); both('pod', P, np.stack([P[..., 2], np.repeat(((np.pi / 2 - a) * .129)[None], len(P), 0)], -1), 'pod', flip=False)


def build():
    PATCHES.clear(); F, T, L, B = body(); chute(B); intake(F, T, L); wing(); canard(); fin(); scoop(); pod(); return PATCHES
