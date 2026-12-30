"""Mirage 2000-5: all parts of the airframe as patches (kit/geom.py). The engine nozzle is fitted afterwards (tools/hd/nozzles.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, ZD, ZW, ZH, ZE, ZN, XR, XF, XT, NOZ, FLAT
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, fan, at, foil

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
GW = np.array([0, .0015, .006, .016, .036, .07, .12, .19, .28, .38, .49, .60, .71, .82, .92, 1.])          # along the chord of the wing, from the leading edge to the hinge
GT = np.array([0, .10, .28, .5, .72, .89, 1.])                                                                 # along the chord of a control surface
R_NOSE = [0, .003, .01, .022, .04, .07, .115, .18, .27, .40, .57, .78, 1.02, 1.28, 1.54, 1.75, S.ZS, 1.95, 2.05, 2.15, 2.25, 2.36]
R_COCK = [2.36, 2.45, 2.51, S.ZG0, 2.5465, 2.550, 2.558, 2.570, 2.588, 2.61, 2.64, 2.67, 2.72, 2.80, 2.92, 3.06, 3.22, 3.40, 3.58, 3.76, 3.95, 4.15, 4.35, 4.48, 4.55, 4.575, 4.60, 4.62, 4.64, 4.655, 4.665, 4.671, 4.674, S.ZG1, 4.75, 4.86, 4.98, ZD]
R_BODY = [ZD + 1e-4, 5.17, 5.25, 5.34, 5.43, 5.52, 5.60]
R_MID = [5.60] + [float(z) for z in ZW + GW * (ZH - ZW)]
R_AFT = [ZH + 1e-4, 11.2, 11.45, 11.7, 11.95, 12.2, 12.4, 12.56, 12.68, 12.76, 12.82, 12.87, 12.92, 12.97, 13.02, 13.07, ZE, 13.20, 13.28, ZN]
MROOT = R_MID.index(ZW)                    # row in which the wing begins


# ---------------------------------------------------------------- chart coordinates across the body (see kit/geom.py loft); along it: z
def c_front(z, f, t): return f['W'] - t          # nose and cockpit, upwards from the widest point
def c_top(z, f, t): return t                     # back, trunks and roots of the wing: the distance from the centre line
def c_low(z, f, t): return f['B'] - t            # underside, from its centre line


def loft(zs, groups, chart): return G.loft(zs, groups, S.outline, chart)
def edge(name, a, b, obj='Body', flip=False, chart='dark'): W = np.stack([a, b]); both(name, W, W[..., [0, 2]] * .3, chart, obj, split=False, flip=flip)
def rows(x, z0, z1, g): x = np.asarray(x, float); return np.repeat(x[None], len(g), 0), z0 + g[:, None] * (z1 - z0)
def length(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def nose_of(name, a, b, obj, r=1.0, n=7, chart='dark'):
    """rounded front of a control surface between the front edges a (above) and b"""
    m, h = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(h, axis=1)[:, None]; f = np.array([0, 0, -1.]) * k * r; P = np.array([m + h * np.sin(t) + f * np.cos(t) for t in np.radians(np.linspace(90, -90, n))]); both(name, P, P[..., [0, 1]] * .3, chart, obj, split=False, flip=True)


CV, CS, CJ, CX, CL, CM, CB, CI = 9, 9, 5, 3, 11, 5, 5, 10          # numbers of columns; where patches meet they are the same
UP = [('G', 'V', CV), ('V', 'W', CS), ('W', 'J', CJ)]; IV, IJ = CV, CV + CS + CJ
KEEL = ('M', 'B', CB)


def body():
    g = UP + [('J', 'M', CM), KEEL]; N, UN = loft(R_NOSE, g, c_front); F, UF = loft(R_COCK, g, c_front); m = len(R_BODY) - 1 + MROOT; zr = np.array(R_MID[MROOT:]); u, l = S.wing_y(XR, zr); x = np.full(len(zr), XR)
    T, UT = loft(R_BODY + R_MID[1:], UP + [('J', 'X', CX), ('X', 'E', CX)], c_top); T[m:, -1] = np.stack([x, u, zr], 1); Q, UQ = loft(R_BODY + R_MID[1:], [('E2', 'Y', CX), ('Y', 'M', CL), KEEL], c_low); Q[m:, 0] = np.stack([x, l, zr], 1)
    N[0] = [0, 0, -.001]; F[-1, :IV + 1] = T[0, :IV + 1]; F[-1, -CB - 1:] = Q[0, -CB - 1:]; both('nose', N, UN, 'front'); both('front', F, UF, 'front'); both('top', T, UT, 'top'); both('low', Q, UQ, 'low', split=False)
    B, UB = loft(R_AFT, UP + [('J', 'E', CX)], c_top); B[0] = T[-1, :IJ + CX + 1]; both('back', B, UB, 'top'); C, UC = loft(R_AFT, [('E2', 'M', CL), KEEL], c_low); C[0] = Q[-1, CX:]; both('tail', C, UC, 'low', split=False)
    a, b = T[:m + 1, -1], Q[:m + 1, 0]; both('root_e', np.stack([a, b]), np.stack([a, b])[..., [2, 1]] * .3, 'skin', split=False, flip=True)          # the edge that runs on in front of the wing
    a, b = B[:, -1], C[:, 0]; both('chine_e', np.stack([a, b]), np.stack([a, b])[..., [2, 1]] * .3, 'skin', split=False, flip=True); edge('hinge_r', T[-1, IJ + CX:], Q[-1, CX::-1])          # behind the hinge of the elevons the body is narrower
    # rear end round the nozzle
    e = np.concatenate([B[-1], C[-1, 1:]]); d = e[:, :2] - NOZ; i = np.c_[NOZ + d / np.linalg.norm(d, axis=1)[:, None] * .578, e[:, 2]]; j = i - [0, 0, .20]
    both('rim', np.stack([e, i]), np.stack([e, i])[..., :2] * .3, 'dark', split=False); both('gap', np.stack([i, j]), np.stack([i, j])[..., [2, 1]] * .3, 'dark', split=False); fan('gap_e', np.array([*NOZ, ZN - .20]), j, 'dark', flip=True)
    return F, T, Q


# ---------------------------------------------------------------- air intakes: from the lip to where they join the body, the duct inside, the half cone
def lip(x, y): x = np.asarray(x, float); return 4.565 + .090 * smooth(FLAT, .62, x) + (.355 - np.asarray(y, float)) * .055 * smooth(FLAT, .56, x)          # front edge; the flat inner side reaches a little further forward
FAN, RF, ZF = np.array([.40, .37]), .31, 7.6                                 # where the duct ends


def intake(F, T, Q):
    top = [('V', 'W', CS), ('W', 'J', CJ), ('J', 'E', 2 * CX)]; low = [('E2', 'N', CX + CL)]; inner = [('N', 'Z', CI)]; Z = np.concatenate([[4.5], np.arange(4.535, ZD - .01, .035), [ZD]])
    O = np.concatenate([G.loft(Z, g, S.nacelle, lambda z, f, t: t, blend=2)[0] for g in (top, low, inner)], 1); nt, nl = CS + CJ + 2 * CX + 1, CX + CL + 1; n = O.shape[1]; fx, fy = ([K({z: v for z, v in zip(Z, O[:, k, i])}) for k in range(n)] for i in (0, 1))

    def line(z, off=0.):
        """the columns at their own heights z, moved inwards by off"""
        p = np.array([[fx[k](w), fy[k](w)] for k, w in enumerate(z)]); d = np.zeros_like(p)
        for k in range(n):          # neighbours that are not the same point
            i, j = k - 1, k + 1
            while np.linalg.norm(p[k] - p[i % n]) < .004: i -= 1
            while np.linalg.norm(p[k] - p[j % n]) < .004: j += 1
            u, v = p[k] - p[i % n], p[j % n] - p[k]; u, v = u / np.linalg.norm(u), v / np.linalg.norm(v); m = u + v; m /= max(np.linalg.norm(m), .5); d[k] = np.array([m[1], -m[0]]) / max(float(m @ u), .45)
        return np.c_[p + d * np.asarray(off, float), z]
    z0 = lip(O[4, :, 0], O[4, :, 1])
    for _ in range(4): z0 = np.array([lip(fx[k](w), fy[k](w)) for k, w in enumerate(z0)])
    T0, L0, IN = .008, .050, .022; R = np.array([line(z0 + d, T0 * (1 - np.sqrt(1 - (1 - min(d / L0, 1)) ** 2))) for d in (0, .002, .007, .017, .032, .050)] + [line(lerp(z0 + .050, ZD, g)) for g in (.22, .45, .72, 1.)]); ro = R[0].copy(); v = S.outline(ZD + 1e-4)[2]
    R[-1, :nt] = T[0, IV:]; R[-1, nt:nt + nl] = Q[0, :nl]; R[-1, nt + nl] = Q[0, nl - 1]; R[-1, -1] = T[0, IV]
    P = R[:, :nt]; s = length(P[-1]); both('duct_t', P, np.stack([P[..., 2], np.repeat(v['V'] + s[None], len(P), 0)], -1), 'top', soft=('row0',)); P = R[:, nt:nt + nl]; s = length(P[-1]); both('duct_l', P, np.stack([P[..., 2], np.repeat(v['B'] - v['E2'] - s[None], len(P), 0)], -1), 'low', split=False, soft=('row0',))
    P = R[:, nt - 1:nt + 1]; both('duct_e', P, P[..., [2, 1]] * .3, 'skin', split=False); P = R[:, nt + nl:]; both('duct_g', P, P[..., [2, 1]] * .3, 'skin', split=False, soft=('row0',))
    # wedge at the end of the open channel between the fuselage and the inner side of the intake
    k = CS + CJ + CM; a = F[-1, IV:IV + k + 1]; q = R[-1, nt + nl:][::-1]; s = length(q); b = np.stack([np.interp(np.linspace(0, s[-1], k + 1), s, q[:, i]) for i in range(3)], 1); both('wedge', np.stack([a, (a + b) / 2 - np.outer(np.sin(np.linspace(0, np.pi, k + 1)) ** .6, [0, 0, .12]), b]), np.stack([a, a, b])[..., [0, 1]] * .3, 'dark', split=False)
    # inside: rounded lip, then the duct, narrowing to the round end
    W = [ro] + [line(z0 + d, T0 + (IN - T0) * np.sqrt(1 - (1 - min(d / .030, 1)) ** 2)) for d in (.004, .013, .030)] + [line(lerp(z0 + .030, ZD, g), o) for g, o in ((.25, .026), (.60, .034), (1., .044))]; E = W[-1]; C = E[:, :2].mean(0); e = E[:, :2] - C; a = np.arctan2(e[:, 1], e[:, 0])
    for g in (.05, .12, .22, .35, .5, .66, .83, 1.): w = float(smooth(0, 1, g)); W.append(np.c_[lerp(C, FAN, w) + lerp(e, np.stack([RF * np.cos(a), RF * np.sin(a)], 1), float(smooth(-.05, .75, g))), np.full(n, lerp(ZD, ZF, g))])
    W = np.array(W); s = length(W[6]); both('duct_i', W, np.stack([W[..., 2], np.repeat(s[None], len(W), 0)], -1), 'ductin', split=False, flip=True); fan('duct_b', np.array([*FAN, ZF + .02]), W[-1], 'dark', flip=False)
    # half cone on the inner side, its two steps; the flat back where it stands clear of the fuselage
    z = np.array([4.235, 4.238, 4.250, 4.29, 4.36, 4.45, 4.525, 4.54, 4.62, 4.72, 4.82, 4.91, 4.98, 5.06, 5.18, 5.34, 5.52]); r = np.array([.0, .0022, .0066, .0186, .0400, .0690, .0930, .0985, .140, .192, .243, .284, .300, .303, .285, .22, .12]); a = np.radians(np.linspace(90, -90, 15)); x, y = FLAT + .010, .335
    P = np.stack([x + r[:, None] * np.cos(a), y + r[:, None] * np.sin(a), np.repeat(z[:, None], len(a), 1)], -1); both('cone', P, np.stack([P[..., 2], r.max() * a * -np.ones_like(P[..., 0])], -1), 'cone', split=False); k = 10; P = P[:k][:, [-1, 0]]; both('cone_b', P, P[..., [2, 1]] * .3, 'skin', split=False)


# ---------------------------------------------------------------- strakes: small plates on the sides of the intakes
def strake():
    z = np.array([4.905, 4.915, 4.93, 4.96, 5.0, 5.05, 5.10, 5.16, 5.24, 5.34, 5.50, 5.66, 5.775, 5.785]); x1 = np.interp(z, [4.905, 4.93, 4.96, 5.0, 5.05, 5.10, 5.16, 5.24, 5.34, 5.785], [.880, .905, .935, .970, 1.003, 1.028, 1.046, 1.058, 1.064, 1.072]); f = np.array([0, .25, .5, .72, .88, .97, 1.]); X = .850 + f * (x1[:, None] - .850); Z = z[:, None] - np.clip((X - .96) / .11, 0, 1) * .10 * smooth(5.38, 5.77, z)[:, None]
    y = .553 + (Z - 4.93) * .046 + (X - .9) * .02; h = np.minimum(.013 * np.sqrt(np.clip((x1[:, None] - X) / .10, 0, 1)), .013 * np.clip((5.785 - z[:, None]) / .10, 0, 1) ** .5) * smooth(4.89, 5.05, Z) + .0015
    for up in (True, False): P = np.stack([X, y + (h if up else -h), Z], -1); both('strake_' + 'lu'[up], P, P[..., [2, 0]], 'strake' + 'LU'[up], flip=not up); a = P if up else a
    edge('strake_x', a[:, -1], P[:, -1], flip=True, chart='skin'); edge('strake_e', a[-1], P[-1], chart='skin')


# ---------------------------------------------------------------- wings: fixed part up to the hinge, two elevons on each side, fixed tip
XE = [(XF + .016, 2.328), (2.340, 4.300)]; XC = 4.312          # inner and outer end of the elevons; from here outwards the wing is one piece


def surface(name, X, Z, obj='Body', soft=(), flip=False):
    """both sides of the wing over the plan points (X, Z)"""
    u, l = S.wing_y(X, Z); out = []
    for up, c in ((True, 'wingU'), (False, 'wingL')): P = np.stack([X, u if up else l, Z], -1); both(name + '_' + 'lu'[up], P, P[..., [2, 0]], c, obj, flip=(not up) != flip, soft=soft); out.append(P)
    return out


def wing():
    x = np.array([XR, 1.55, 2.0, 2.334, 2.7, 3.15, 3.6, 3.95, 4.20, XC]); X, Z = rows(x, S.wing_le(x), ZH, GW); u, l = surface('wing', X, Z, soft=('row0',)); edge('hinge_w', u[-1], l[-1])
    x = np.array([XC, 4.38, 4.44, 4.49, 4.53, 4.553, XT]); a, b = S.wing_le(XC), S.wing_te(XC); f = (np.concatenate([a + GW * (ZH - a), ZH + GT[1:] * (b - ZH)]) - a) / (b - a); X, Z = rows(x, S.wing_le(x), S.wing_te(x), f); u, l = surface('tip', X, Z, soft=('row0',)); edge('tip_e', u[:, -1], l[:, -1], flip=True, chart='skin'); edge('tip_t', u[-1], l[-1], chart='skin'); edge('tip_i', u[len(GW) - 1:, 0], l[len(GW) - 1:, 0])
    for nm, (a, b) in zip('IO', XE):
        x = np.array([a, 1.3, 1.8, b] if nm == 'I' else [a, 2.8, 3.3, 3.8, b]); o = 'Elevon' + nm; X, Z = rows(x, ZH + .012, S.wing_te(x), GT); u, l = surface('elev' + nm, X, Z, o); nose_of('elev_n', u[0], l[0], o, .6); edge('elev_0', u[:, 0], l[:, 0], o); edge('elev_1', u[:, -1], l[:, -1], o, True); edge('elev_t', u[-1], l[-1], o, chart='skin')


# ---------------------------------------------------------------- fin: fillet on the back in front of it, housing of the braking parachute at its foot, rudder, tip
YB, YR0, YR1 = 1.06, 1.425, 2.850          # foot inside the back, lower and upper end of the rudder
_fle = K({1.06: 9.35, 1.20: 9.58, 1.39: 9.866, 1.462: 9.995, 1.535: 10.13, 1.614: 10.27, 1.70: 10.41, 1.78: 10.55, 1.87: 10.68, 1.96: 10.805, 2.06: 10.94, 2.156: 11.07, 2.252: 11.20, 2.348: 11.33, 2.452: 11.46, 2.548: 11.59, 2.643: 11.715, 2.74: 11.843, 3.0: 12.18, 3.23: 12.485, 3.40: 12.708})
_fil = K({8.80: 1.120, 8.90: 1.142, 9.0: 1.153, 9.1: 1.157, 9.22: 1.164, 9.36: 1.193, 9.42: 1.211, 9.52: 1.246, 9.61: 1.283, 9.71: 1.326, 9.86: 1.394, 10.0: 1.467, 10.13: 1.537, 10.20: 1.570})          # top of the fillet in front of it
def fin_le(y): return _fle(y)
def fin_te(y): return 13.217 + (np.asarray(y, float) - 1.448) * .2175
def fin_cut(y): return 12.653 + (np.asarray(y, float) - 1.46) * .3365          # hinge of the rudder
FIN_T = K({1.06: .176, 1.45: .168, 1.8: .146, 2.2: .118, 2.6: .092, 2.85: .078, 3.2: .060, 3.6: .038})
_tip = K({12.708: 3.40, 12.78: 3.463, 12.85: 3.520, 12.92: 3.563, 13.0: 3.593, 13.08: 3.607, 13.16: 3.608, 13.24: 3.600, 13.35: 3.580, 13.50: 3.545, 13.682: 3.500})          # line of the tip


def fin_skin(y, z, le=None, te=None):
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); le, te = fin_le(np.minimum(y, 3.4)) if le is None else le, fin_te(y) if te is None else te; f = np.clip((z - le) / np.maximum(te - le, 1e-6), 0, 1); return np.stack([FIN_T(y) * .5 * foil(f) + .003 * G.tail_edge(f), y, z], -1)


def dorsal():
    """the long fillet in front of the fin: a hood that ends in an air outlet on each side and fades away in the fin and in the parachute's housing further aft"""
    z = np.array([8.84, 8.9, 8.98, 9.08, 9.2, 9.35, 9.52, 9.68, 9.85, 10.02, 10.185, 10.19, 10.33, 10.55, 10.85, 11.25]); wb = np.interp(z, [8.84, 8.98, 9.2, 9.52, 9.85, 10.19, 10.33, 10.55, 10.85, 11.25], [.020, .047, .074, .112, .144, .172, .162, .146, .122, .085]); t = np.array([1, .985, .95, .88, .78, .64, .48, .30, .13, .0]); R = []
    for i, (q, w) in enumerate(zip(z, wb)):
        P, s, f = S.outline(q); yb = float(np.interp(w + .012, P[:40, 0], P[:40, 1])) - .004; yt = float(_fil(q)) if q < 10.02 else 1.476 + .20 * (q - 10.02); y = yb + (yt - yb) * t; x = w * np.maximum(1 - t ** 2.7, 0) ** .92 + .012 * (1 - t) ** 6; x[0] = 0
        if i > 10: x = np.maximum(x - .024 * (1 - smooth(1.36, 1.43, y)) * float(1 - smooth(10.3, 10.9, q)), 0)          # behind the outlet
        R.append(np.stack([x, y, np.full(len(t), q)], 1))
    P = np.array(R); c = lambda p: np.stack([p[..., 2], p[..., 1]], -1); both('dorsal', P[:11], c(P[:11]), 'fin'); both('dorsal2', P[11:], c(P[11:]), 'fin'); both('dorsal_s', P[10:12], c(P[10:12]) * .3, 'dark', split=False)


def house_top(z): return np.interp(z, [10.1, 11.0, 12.18, 13.2, 13.64], [1.352, 1.358, 1.384, 1.430, 1.434])


def housing():
    """the parachute's housing: a tube that grows out of the back and carries on behind it"""
    z = np.array([10.10, 10.4, 10.8, 11.2, 11.6, 12.0, 12.4, 12.75, 13.0, 13.2, ZN, 13.50, 13.62, 13.70, 13.745, 13.772, 13.785]); top = house_top(z); r = .114 * np.interp(z, [13.62, 13.70, 13.745, 13.772, 13.785], [1, .965, .885, .76, .60]); a = np.radians(np.linspace(90, 0, 8)); R = []
    for q, yt, k in zip(z, top, r):
        yc = yt - .114; A = np.stack([k * np.cos(a), yc + k * np.sin(a)], 1); b = np.linspace(0, 1, 8)[1:, None]; c = np.radians(-90 * b[:, 0]); low = np.stack([k * np.cos(c), yc + k * np.sin(c)], 1); w = float(smooth(12.6, 13.25, q))
        if w < 1: P, s, f = S.outline(q); x = lerp(np.interp(q, [10.1, 11.0], [.135, .205]), .10, w); y = float(np.interp(x, P[:80, 0], P[:80, 1])) - .004; p0, p1, p2 = np.array([k, yc]), np.array([k, y + .012]), np.array([x + .02 * (1 - w), y - .004]); low = lerp((1 - b) ** 2 * p0 + 2 * b * (1 - b) * p1 + b * b * p2, low, w)
        R.append(np.c_[np.concatenate([A, low]), np.full(15, q)])
    P = np.array(R); s = np.array([length(q) for q in P]); both('house', P, np.stack([P[..., 2], np.repeat(s[4][None], len(P), 0)], -1), 'house'); fan('house_e', np.array([0, 1.320, 13.789]), P[-1], 'skin', flip=True)


def fin():
    g = np.array([0, .0015, .006, .016, .038, .08, .14, .22, .32, .43, .55, .67, .79, .90, 1.]); h = np.array([0, .12, .3, .5, .72, .9, 1.]); y = np.array([YB, 1.16, 1.27, 1.40, 1.55, 1.8, 2.1, 2.4, 2.65, YR1]); q = lambda P: P[..., [2, 1]]
    P = fin_skin(y, fin_le(y) + g[:, None] * (fin_cut(y) - fin_le(y))); both('fin', P, q(P), 'fin', soft=('row0',), flip=True); e = P[-1]; both('fin_spar', np.stack([e * [0, 1, 1] - [0, 0, .03], e]), np.stack([q(e), q(e)]) * .3, 'dark', split=False)
    # above the rudder one piece up to the rounded tip
    v = np.array([0, .25, .5, .72, .88, .97, 1.])[None]; z0, z1 = fin_cut(YR1), fin_te(YR1); a = np.concatenate([fin_le(YR1) + g * (z0 - fin_le(YR1)), z0 + h[1:] * (z1 - z0)]); f = (a - a[0]) / (a[-1] - a[0]); zt = 12.708 + f * (13.682 - 12.708); yt = _tip(zt); Y = YR1 + (yt - YR1)[:, None] * v; le = lerp(a[0], zt[0], v); te = lerp(a[-1], zt[-1], v); P = fin_skin(Y, le + f[:, None] * (te - le), le, te); x = P[..., 0]; x[:, -2:] = x[:, -3:-2] * np.array([[.80, .30]]); x[1:-1, -1] += .0015; both('fintip', P, q(P), 'fin', soft=('row0',), flip=True); e = P[:, -1]; both('fintip_t', np.stack([e * [0, 1, 1], e]), np.stack([q(e), q(e)]) * .3, 'skin', split=False, flip=True)
    e = P[-1]; both('fintip_e', np.stack([e * [0, 1, 1], e]), np.stack([q(e), q(e)]) * .3, 'skin', split=False, flip=False); e = P[len(g) - 1:, 0]; both('fintip_b', np.stack([e * [0, 1, 1], e]), np.stack([q(e), q(e)]) * .3, 'dark', split=False)
    y = np.array([YR0, 1.8, 2.1, 2.4, 2.65, YR1 - .010]); z0 = fin_cut(y) + .012; Z = z0 + h[:, None] * (fin_te(y) - z0); y = np.repeat(y[None], len(h), 0); y[:, 0] = house_top(Z[:, 0]) + .010; P = fin_skin(y, Z); a = Patch('rud_R', P, q(P), 'fin_R', 'Rudder', flip=True); add(a, a.mirror('fin_L', 'Rudder', 'rud_L')); r = P[0, :, 0]; N = np.array([np.stack([r * np.sin(t), y[0], z0 - .8 * r * np.cos(t)], 1) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); add(Patch('rud_n', N, q(N) * .3, 'dark', 'Rudder'))
    e = P[-1]; add(Patch('rud_t', np.stack([e * [-1, 1, 1], e]), np.stack([q(e), q(e)]) * .3, 'skin', 'Rudder'))
    for k, fl in ((0, False), (-1, True)): e = P[:, k]; W = np.stack([e * [-1, 1, 1], e]); add(Patch('rud_e', W, W[..., [2, 0]] * .3, 'dark', 'Rudder', flip=fl))


def build():
    PATCHES.clear(); q = body(); intake(*q); strake(); wing(); dorsal(); housing(); fin(); return PATCHES
