"""Rafale C: all parts of the airframe as patches (kit/geom.py). The engine nozzles are fitted afterwards (tools/hd/nozzles.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, ZI, ZD, ZW, ZH, ZN, XR, XF, XT, NOZ
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, foil, softened
from kit.bits import sw

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
GW = np.array([0, .0015, .006, .016, .036, .07, .12, .19, .28, .38, .49, .60, .71, .82, .92, 1.])          # along the chord of the wing, from the leading edge to the hinge
GT = np.array([0, .10, .28, .5, .72, .89, 1.])                                                                 # along the chord of a control surface
R_NOSE = [0, .003, .01, .022, .04, .07, .115, .18, .27, .40, .57, .78, 1.02, 1.26, 1.405, 1.44, 1.70, 1.90, 2.03, 2.16, 2.27, S.ZWS]
R_COCK = [S.ZWS, 2.343, 2.35, 2.365, 2.39, S.ZG0, 2.418, 2.426, 2.44, 2.46, 2.49, 2.53, 2.6, 2.7, 2.82, 2.98, 3.15, 3.32, 3.5, 3.68, 3.86, 4.05, 4.25, 4.45, 4.65, 4.85, 5.0, 5.14, 5.28, 5.42, ZD]
R_BODY = [ZD + 1e-4, 5.63, 5.71, 5.80, 5.88, 5.95, 6.01, 6.06, 6.10, 6.13, 6.15, S.ZG1, 6.23, 6.32, 6.42, 6.52, 6.62, 6.72, 6.82, 6.92, 7.02]
R_MID = [7.02, 7.14, 7.28, 7.42, 7.56, 7.68] + [float(z) for z in ZW + GW * (ZH - ZW)]
R_AFT = [ZH + 1e-4, 12.18, 12.35, 12.55, 12.78, 13.02, 13.22, 13.38, 13.49, 13.57, ZN]
MROOT = R_MID.index(ZW)                    # row in which the wing begins


# ---------------------------------------------------------------- chart coordinates across the body (see kit/geom.py loft); along it: z
def c_front(z, f, t): return f['W'] - t          # nose and cockpit, upwards from the widest point
def c_top(z, f, t): return t                     # back and wing roots: the distance from the centre line
def c_low(z, f, t): return f['B'] - t            # underside, from its centre line


def loft(zs, groups, chart): return G.loft(zs, groups, S.outline, chart)
def edge(name, a, b, obj='Body', flip=False, chart='dark'): W = np.stack([a, b]); both(name, W, W[..., [0, 2]] * .3, chart, obj, split=False, flip=flip)
def rows(x, z0, z1, g): x = np.asarray(x, float); return np.repeat(x[None], len(g), 0), z0 + g[:, None] * (z1 - z0)
def length(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def nose_of(name, a, b, obj, r=1.0, n=7, chart='dark'):
    """rounded front of a control surface between the front edges a (above) and b"""
    m, h = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(h, axis=1)[:, None]; f = np.array([0, 0, -1.]) * k * r; P = np.array([m + h * np.sin(t) + f * np.cos(t) for t in np.radians(np.linspace(90, -90, n))]); both(name, P, P[..., [0, 1]] * .3, chart, obj, split=False, flip=True)


CG, CS, CW, CJ, CX, CL, CN, CM, CI = 9, 9, 5, 4, 3, 14, 7, 6, 12          # numbers of columns; where patches meet they are the same
UP = [('G', 'R', CG - 2), ('R', 'S', 2), ('S', 'U', 2), ('U', 'W', CS - 2), ('W', 'J', CW)]; IJ = CG + CS + CW; NU = IJ + CJ + CX + 1
LO = [('Y', 'L', CL), ('L', 'N', CN)]; NL = CX + CL + CN + 1
KEEL = ('M', 'B', 4)


def body():
    N, UN = loft(R_NOSE, [('T', 'W', CG + CS), ('W', 'J', CW), ('J', 'M', CM), KEEL], c_front); F, UF = loft(R_COCK, UP + [('J', 'M', CM), KEEL], c_front)
    T, UT = loft(R_BODY + R_MID[1:], UP + [('J', 'X', CJ), ('X', 'E', CX)], c_top); m = len(R_BODY) - 1 + MROOT; T[m:, -1] = np.stack([np.full(len(GW), XR), S.wing_y(XR, np.array(R_MID[MROOT:]))[0], R_MID[MROOT:]], 1)
    Q, UQ = loft(R_BODY, [('E2', 'Y', CX)] + LO + [('N', 'M', 6), KEEL], c_low); V, UV = loft(R_MID, [('E2', 'Y', CX)] + LO + [('N', 'M', 1), KEEL], c_low); V[MROOT:, 0] = np.stack([np.full(len(GW), XR), S.wing_y(XR, np.array(R_MID[MROOT:]))[1], R_MID[MROOT:]], 1)
    N[0] = [0, 0, -.001]; F[-1, :IJ + 1] = T[0, :IJ + 1]; F[-1, -5:] = Q[0, -5:]; both('nose', N, UN, 'front'); both('front', F, UF, 'front')
    both('top', T, UT, 'top'); both('low', Q, UQ, 'side'); both('mid', V, UV, 'low', split=False)
    B, UB = loft(R_AFT, UP + [('J', 'E', CJ)], c_top); B[0] = T[-1, :IJ + CJ + 1]; both('back', B, UB, 'top'); C, UC = loft(R_AFT, [('E2', 'L', CL), ('L', 'N', CN), ('N', 'M', 1), KEEL], c_low); C[0] = V[-1, CX:]; both('tail', C, UC, 'low', split=False)
    a, b = T[:m + 1, -1], np.concatenate([Q[:, 0], V[1:MROOT + 1, 0]]); both('strake_e', np.stack([a, b]), np.stack([a, b])[..., [2, 1]] * .3, 'skin', split=False, flip=True)          # the sharp edge in front of the wing
    a, b = B[:, -1], C[:, 0]; both('chine_e', np.stack([a, b]), np.stack([a, b])[..., [2, 1]] * .3, 'skin', split=False, flip=True); a, b = T[-1, IJ + CJ:], V[-1, CX::-1]; edge('hinge_r', a, b)          # behind the hinge of the elevons the body is narrower
    # rear end of the engine bays: the wall round the nozzles and between them, the dark gap round the nozzle
    e = np.concatenate([B[-1, CG:], C[-1]]); h = np.linspace(0, 1, 7)[1:, None]; e = np.concatenate([e, e[-1] + (np.array([0, e[0, 1], ZN]) - e[-1]) * h, (np.array([0, e[0, 1], ZN]) + (e[0] - [0, e[0, 1], ZN]) * np.linspace(0, 1, 4)[1:, None])]); d = e[:, :2] - NOZ; r = np.linalg.norm(d, axis=1)[:, None]; i = np.c_[NOZ + d / r * .4385, e[:, 2]]
    both('rim', np.stack([e, i]), np.stack([e, i])[..., :2], 'rear', split=False); j = i - [0, 0, .16]; both('gap', np.stack([i, j]), np.stack([i, j])[..., [2, 1]] * .3, 'dark', split=False); fan('gap_e', np.array([*NOZ, ZN - .16]), j, 'dark', flip=True)
    # housing of the braking parachute: carries the back on behind the engines
    A = B[-1, :CG + 1]; P = [np.concatenate([A, A[-1] * np.stack([np.linspace(1, 0, 6), np.ones(6), np.ones(6)], 1)[1:]])]
    for z in (13.68, 13.80, 14.0, 14.16, 14.30, 14.38, 14.43, 14.462, 14.478, 14.483):
        q = max((z - 14.40) / .085, 0); o = .055 * (1 - np.sqrt(max(1 - q * q, 0))); w = np.interp(z, [13.62, 14.0, 14.48], [.205, .196, .172]) - o; q = softened([(0, 1.0 - o), (w, 1.0 - o), (w, .705 + o), (0, .705 + o)], [0, .060, .045, 0], 6); s = length(q); k = s[int(np.argmax(q[:, 0] - q[:, 1] * .2))]; t = np.concatenate([np.linspace(0, k, CG + 1), np.linspace(k, s[-1], 6)[1:]]); P.append(np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1]), np.full(CG + 6, z)])
    P = np.array(P); both('tailbox', P, np.stack([P[..., 2], np.repeat(length(P[3])[None], len(P), 0)], -1), 'top'); fan('tailbox_e', np.array([0, .8525, 14.485]), P[-1], 'skin', flip=True)
    return F, T, Q


# ---------------------------------------------------------------- air intakes: from the lip to where they join the body, the duct inside
def lip(x): return ZI + .20 * smooth(.40, 1.25, np.asarray(x, float))          # front edge: the outer side is further back
FAN, RF, ZF = np.array([.715, .070]), .345, 9.3                                 # face of the engine's fan


def intake(F, T, Q):
    top = [('J', 'X', CJ), ('X', 'E', CX)]; low = [('E2', 'Y', CX)] + LO; inner = [('N', 'Z', CI)]; Z = np.concatenate([[4.95], np.arange(4.99, ZD - .01, .035), [ZD]]); c = lambda z, f, t: t
    def ring(edge_):          # columns of the closed outline at the stations Z
        return np.concatenate([G.loft(Z, g, lambda z: S.nacelle(z, edge_), c, blend=2)[0][:, (0 if k != 1 else 0):] for k, g in enumerate((top, low, inner))], 1)
    O, I = ring(True), ring(False); nt, nl = CJ + CX + 1, NL; n = O.shape[1]; fo, fi = (([K({z: v for z, v in zip(Z, A[:, k, 0])}) for k in range(n)], [K({z: v for z, v in zip(Z, A[:, k, 1])}) for k in range(n)]) for A in (O, I))

    def line(f, z, off=0.):
        """the columns at their own heights z, moved inwards by off"""
        p = np.array([[f[0][k](w), f[1][k](w)] for k, w in enumerate(z)]); q = np.array([p[0], *p]); d = np.zeros_like(p); a = np.roll(p, 1, 0); b = np.roll(p, -1, 0)
        for k in range(n):          # neighbours that are not the same point
            i = k - 1
            while np.linalg.norm(p[k] - p[i % n]) < .004: i -= 1
            j = k + 1
            while np.linalg.norm(p[k] - p[j % n]) < .004: j += 1
            u, v = p[k] - p[i % n], p[j % n] - p[k]; u, v = u / np.linalg.norm(u), v / np.linalg.norm(v); m = u + v; m /= max(np.linalg.norm(m), .5); d[k] = np.array([m[1], -m[0]]) / max(float(m @ u), .45)
        return np.c_[p + d * np.asarray(off, float), z]
    z0 = lip(O[4, :, 0])
    for _ in range(4): z0 = lip(np.array([fo[0][k](w) for k, w in enumerate(z0)]))
    T0, L0, IN = .012, .060, .028; R = [line(fo, z0 + d, T0 * (1 - np.sqrt(1 - (1 - min(d / L0, 1)) ** 2))) for d in (0, .002, .008, .020, .038, .060)] + [line(fo, lerp(z0 + .060, ZD, g)) for g in (.22, .45, .72, 1.)]; R = np.array(R); ro = R[0]
    R[-1, :nt] = T[0, IJ:]; R[-1, nt:nt + nl] = Q[0, :nl]; R[-1, -1] = T[0, IJ]; P = R[:, :nt]; s = length(P[-1]); v = S.outline(ZD + 1e-4)[2]; both('duct_t', P, np.stack([P[..., 2], np.repeat(v['J'] + s[None], len(P), 0)], -1), 'top', soft=('row0',))
    P = R[:, nt:nt + nl]; s = length(P[-1]); both('duct_l', P, np.stack([P[..., 2], np.repeat(v['B'] - v['E2'] - s[None], len(P), 0)], -1), 'side', soft=('row0',)); P = R[:, nt - 1:nt + 1]; both('duct_e', P, P[..., [2, 1]] * .3, 'skin', split=False)
    P = R[:, nt + nl:]; both('duct_g', P, P[..., [2, 1]] * .3, 'skin', split=False, soft=('row0',))
    # wedge that closes the gap above the open channel: between the fuselage and the inner side of the intake
    a = F[-1, IJ:IJ + CM + 1]; q = R[-1, nt + nl:][::-1]; s = length(q); k = s[int(np.argmin(np.linalg.norm(q - a[-1], axis=1)))]; b = np.stack([np.interp(np.linspace(0, k, CM + 1), s, q[:, i]) for i in range(3)], 1); b[-1] = a[-1]; both('wedge', np.stack([a, (a + b) / 2 - np.outer(np.sin(np.linspace(0, np.pi, CM + 1)) ** .6, [0, 0, .16]), b]), np.stack([a, a, b])[..., [0, 1]] * .3, 'skin', split=False)
    # inside: rounded lip, then the duct, narrowing to the round face of the engine
    W = [ro] + [line(fi, z0 + d, T0 + (IN - T0) * np.sqrt(1 - (1 - min(d / .035, 1)) ** 2)) for d in (.004, .015, .035)] + [line(fi, lerp(z0 + .035, ZD, g), o) for g, o in ((.25, .032), (.60, .040), (1., .050))]; E = W[-1]; C = E[:, :2].mean(0); e = E[:, :2] - C; a = np.arctan2(e[:, 1], e[:, 0])
    for g in (.05, .12, .22, .35, .5, .66, .83, 1.): w = float(smooth(0, 1, g)); W.append(np.c_[lerp(C, FAN, w) + lerp(e, np.stack([RF * np.cos(a), RF * np.sin(a)], 1), float(smooth(-.05, .75, g))), np.full(n, lerp(ZD, ZF, g))])
    W = np.array(W); s = length(W[6]); both('duct_i', W, np.stack([W[..., 2], np.repeat(s[None], len(W), 0)], -1), 'ductin', split=False, flip=True)
    h = np.linspace(0, 2 * np.pi, 33); P = np.array([np.stack([FAN[0] + r * np.cos(h), FAN[1] + r * np.sin(h), np.full(33, z)], 1) for r, z in ((RF + .01, ZF), (.25, ZF - .01), (.15, ZF - .02), (.09, ZF - .10), (0, ZF - .16))]); both('fan', P, P[..., :2] - FAN, 'fan', split=False)


# ---------------------------------------------------------------- wings: fixed part up to the hinge, two elevons on each side
XE = [(XF + .018, 2.725), (2.735, XT - .022)]          # inner and outer end of the elevons


def surface(name, X, Z, obj='Body', soft=(), flip=False):
    """both sides of the wing over the plan points (X, Z)"""
    u, l = S.wing_y(X, Z); out = []
    for up, c in ((True, 'wingU'), (False, 'wingL')): P = np.stack([X, u if up else l, Z], -1); both(name + '_' + 'lu'[up], P, P[..., [2, 0]], c, obj, flip=(not up) != flip, soft=soft, split=up); out.append(P)
    return out


def wing():
    x = np.array([XR, 2.10, 2.30, 2.73, 3.2, 3.75, 4.3, 4.8, XT]); X, Z = rows(x, S.wing_le(x), ZH, GW); u, l = surface('wing', X, Z, soft=('row0',)); edge('tip_e', u[:, -1], l[:, -1], flip=True, chart='skin'); edge('hinge_w', u[-1], l[-1])
    for nm, (a, b) in zip('IO', XE):
        x = np.array([a, 1.88, 2.3, b] if nm == 'I' else [a, 3.2, 3.75, 4.3, 4.8, b]); o = 'Elevon' + nm; X, Z = rows(x, ZH + .012, S.wing_te(x), GT); u, l = surface('elev' + nm, X, Z, o); nose_of('elev_n', u[0], l[0], o, .6); edge('elev_0', u[:, 0], l[:, 0], o); edge('elev_1', u[:, -1], l[:, -1], o, True); edge('elev_t', u[-1], l[-1], o, chart='skin')


# ---------------------------------------------------------------- canards: one piece each, turned up a little
CY = lambda x: .668 + (np.asarray(x, float) - 1.36) * .105
def canard_le(x): x = np.asarray(x, float); return np.where(x < 2.48, 5.30 + (x - 1.43) * .876, 6.22 + 1.0 * (x - 2.48) + 5.0 * np.maximum(x - 2.56, 0) ** 2 * 2)
def canard_te(x): return np.minimum(6.55 + (np.asarray(x, float) - 1.55) * .40, 6.95)
def canard():
    x = np.array([1.36, 1.55, 1.8, 2.1, 2.35, 2.48, 2.56, 2.62, 2.655]); g = np.array([0, .0025, .010, .028, .065, .13, .22, .33, .45, .57, .69, .80, .89, .96, 1.]); X, Z = rows(x, canard_le(x), canard_te(x), g); f = np.repeat(g[:, None], len(x), 1); c = (canard_te(x) - canard_le(x))[None]
    h = .5 * np.interp(X, [1.36, 2.6, 2.655], [.050, .044, .030]) * c * foil(f) + .0025 * G.tail_edge(f) * (X < 2.6); y = CY(X)
    for up in (True, False): P = np.stack([X, y + h if up else y - h, Z], -1); both('canard_' + 'lu'[up], P, P[..., [2, 0]], 'canardU' if up else 'canardL', 'Canard', split=False, flip=not up, soft=('row0',)); q = P if up else q; r = P
    edge('canard_0', q[:, 0], r[:, 0], 'Canard', chart='skin'); edge('canard_1', q[:, -1], r[:, -1], 'Canard', True, chart='skin'); edge('canard_t', q[-1], r[-1], 'Canard', chart='skin')


# ---------------------------------------------------------------- fin with the dorsal fillet, rudder, pod on its top
YB, YR0, YT = .965, 1.030, 3.035          # foot inside the back, lower end of the rudder, underside of the pod
_fle = K({.965: 9.86, 1.03: 10.12, 1.08: 10.36, 1.15: 10.63, 1.24: 10.87, 1.35: 11.09, 1.5: 11.36, 1.75: 11.715})
def fin_le(y): y = np.asarray(y, float); return np.where(y < 1.75, _fle(np.minimum(y, 1.75)), 11.715 + (y - 1.75) * 1.4365)
def fin_te(y): return 14.075 + (np.asarray(y, float) - 1.02) * .4525
def fin_cut(y): return 13.175 + (np.asarray(y, float) - 1.02) * .628          # hinge of the rudder
FIN_T = K({.965: .250, 1.1: .236, 1.35: .222, 1.63: .206, 2.0: .172, 2.4: .134, 2.78: .100, 3.05: .080})


def fin_skin(y, z):
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); le, te = fin_le(y), fin_te(y); f = np.clip((z - le) / np.maximum(te - le, 1e-6), 0, 1); return np.stack([FIN_T(y) * .5 * foil(f) + .003 * G.tail_edge(f), y, z], -1)


def fin():
    g = np.array([0, .0015, .006, .016, .038, .08, .14, .22, .32, .43, .55, .67, .79, .90, 1.]); h = np.array([0, .12, .3, .5, .72, .9, 1.]); y = np.array([YB, 1.03, 1.09, 1.16, 1.25, 1.36, 1.5, 1.75, 2.05, 2.4, 2.75, YT + .02])
    z = fin_le(y) + g[:, None] * (fin_cut(y) - fin_le(y)); P = fin_skin(y, z); both('fin', P, P[..., [2, 1]], 'fin', soft=('row0',), flip=True); q = P[-1]; both('fin_spar', np.stack([q * [0, 1, 1] - [0, 0, .03], q]), np.stack([q, q])[..., [2, 1]] * .3, 'dark', split=False)
    y = np.array([YR0, 1.3, 1.63, 2.0, 2.4, 2.75, YT - .010]); z0 = fin_cut(y) + .012; z = z0 + h[:, None] * (fin_te(y) - z0); P = fin_skin(y, z); a = Patch('rud_R', P, P[..., [2, 1]], 'fin_R', 'Rudder', flip=True); add(a, a.mirror('fin_L', 'Rudder', 'rud_L')); r = P[0, :, 0]; N = np.array([np.stack([r * np.sin(t), y, z[0] - .8 * r * np.cos(t)], 1) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); add(Patch('rud_n', N, N[..., [2, 1]] * .3, 'dark', 'Rudder'))
    q = P[-1]; add(Patch('rud_t', np.stack([q * [-1, 1, 1], q]), np.stack([q, q])[..., [2, 1]] * .3, 'skin', 'Rudder'))
    for k, fl in ((0, False), (-1, True)): q = P[:, k]; W = np.stack([q * [-1, 1, 1], q]); add(Patch('rud_e', W, W[..., [2, 0]] * .3, 'dark', 'Rudder', flip=fl))


def pod():
    """fairing on top of the fin with the antennas of the warning system, the thin comb above it"""
    Z = np.array([13.405, 13.41, 13.43, 13.47, 13.54, 13.66, 13.82, 14.05, 14.30, 14.60, 14.90, 15.05, 15.16, 15.225, 15.255, 15.268]); k = np.array([0, .18, .34, .52, .70, .86, .96, 1, 1, 1, .97, .92, .84, .74, .62, .48]); a = np.linspace(90, -90, 15); R = []
    for z, q in zip(Z, k): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); m = 2 / 2.5; yc = 3.150 - .02 * (1 - q); R.append(np.stack([.090 * q * np.abs(c) ** m, yc + (.128 if q == 1 else .128 * (.30 * q + .70 * q)) * np.sign(s) * np.abs(s) ** m, np.full(15, z)], 1))
    P = np.array(R); s = length(P[8]); both('pod', P, np.stack([P[..., 2], 3.278 - np.repeat(s[None], len(P), 0)], -1), 'pod'); fan('pod_e', np.array([0, 3.14, 15.272]), P[-1], 'dark', flip=True)


def build():
    PATCHES.clear(); q = body(); intake(*q); wing(); canard(); fin(); pod(); return PATCHES
