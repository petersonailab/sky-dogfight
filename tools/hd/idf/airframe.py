"""F-CK-1: all parts of the airframe as grids of points ("patches") with chart coordinates in metres for the paint.

A patch belongs to an object (moving parts are objects of their own) and to a chart, a flat piece of the paint work; the chart
coordinates are true lengths on the surface, so everything drawn on a chart has its real size on the aircraft."""
import numpy as np
import shape as S
from shape import K, smooth, _t, _d

PATCHES = []


class Patch:
    def __init__(self, name, P, UV, chart, obj='Body', mat='paint', flip=False, soft=(), skip=None):
        self.name, self.P, self.UV, self.chart, self.obj, self.mat, self.flip, self.soft, self.skip = name, np.asarray(P, float), np.asarray(UV, float), chart, obj, mat, flip, soft, skip

    def mirror(self, chart=None, obj=None, name=None):
        P = self.P.copy(); P[..., 0] *= -1
        return Patch(name or self.name + '_L', P, self.UV.copy(), chart or self.chart, obj or self.obj, self.mat, not self.flip, self.soft, self.skip)


def add(*p):
    PATCHES.extend(p); return p[0]


def outward(p):
    """make a closed patch face outwards (sign of its volume)"""
    P = p.P - p.P.reshape(-1, 3).mean(0); a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    v = np.sum(a * np.cross(b, c)) + np.sum(a * np.cross(c, d)); p.flip = bool(v < 0); return p


def both(name, P, UV, chart, obj='Body', mat='paint', flip=False, soft=(), split=True, skip=None):
    """a patch on the right side and its mirror image on the left; charts and moving objects get the ending R / L"""
    a = Patch(name + '_R', P, UV, chart + ('_R' if split else ''), obj + ('' if obj == 'Body' else 'R'), mat, flip, soft, skip)
    add(a, a.mirror(chart + ('_L' if split else ''), obj + ('' if obj == 'Body' else 'L'), name + '_L')); return a


def lerp(a, b, t): return a + (b - a) * t


# ---------------------------------------------------------------- rows (z)
G = np.array([0, .002, .008, .02, .042, (S.ZD - S.WLE0) / (9.36 - S.WLE0), .115, .17, .235, .31, .39, .47, .55, .63, .71, .79, .87, .945, 1.])      # leading edge -> hinge line
H = np.array([0, .10, .26, .45, .64, .82, .94, 1.])                                                                                           # hinge line -> trailing edge
ZH = 9.36
R_NOSE = [0, .012, .035, .075, .13, .21, .32, .45, .6, .78, .97, 1.16, 1.34, 1.52, 1.72, 1.94, 2.17, 2.4, S.ZWS]
R_COCK = [S.ZWS, 2.635, 2.665, 2.715, 2.79, 2.89, 3.02, 3.18, 3.36, 3.54, 3.71, S.ZSTR, 4.02, 4.2, 4.27, 4.36, 4.48, 4.62, 4.78, 4.95, 5.12, 5.29, S.ZCR]
R_BACK = [S.ZCR, 5.6, 5.76, 5.93, 6.11, 6.3, 6.5, 6.66]
R_WING = [S.WLE0 + g * (ZH - S.WLE0) for g in G] + [ZH + h * (S.WTE0 - ZH) for h in H[1:]]
R_TAIL = [S.WTE0 + .0011, 10.45, 10.68, 10.9, 11.05, 11.2, 11.32, 11.45, 11.55, 11.8, 12.05, 12.3, 12.55, 12.78, S.ZEND]


def body():
    up = S.UP[1:]; lowN = [('C', 'G', 16), ('G', 'F', 1), ('F', 'B', 2)]
    # nose and cockpit: upper side from the canopy sill (in front of it: the centre line) to the strake edge
    P, U = S.loft(R_NOSE + R_COCK[1:], up, True); both('front_up', P, U, 'front')
    P, U = S.loft(R_NOSE + [z for z in R_COCK[1:] if z <= S.ZSTR], lowN, False); both('front_lo', P, U, 'front')
    zs = [z for z in R_COCK if z >= S.ZSTR]; P, U = S.loft(zs, S.LO_A, False, False); both('strake_lo', P, U, 'front')
    # behind the canopy, to the end of the wing root
    z1 = R_BACK + [z for z in R_WING]; P, U = S.loft(z1, S.UP, True); both('back_up', P, U, 'rear')
    z2 = R_BACK + [z for z in R_WING if z <= S.ZD + 1e-6]; A, UA = S.loft(z2, S.LO_A, False, False); both('back_lo', A, UA, 'rear')
    z3 = [z for z in R_WING if z >= S.ZD - 1e-6]; B, UB = S.loft(z3, S.LO_B, False, True); both('mid_lo', B, UB, 'rear')
    # behind the wing
    C, UC = S.loft(R_TAIL, S.UP[:3], True); C[0, :, 2] = S.WTE0; k = sum(g[2] for g in S.UP[:2]) + 1; C[0, :k] = P[-1, :k]; both('tail_up', C, UC, 'rear')
    D, UD = S.loft(R_TAIL, S.LO_B[1:], False); D[0, :, 2] = S.WTE0; both('tail_lo', D, UD, 'rear')
    # flat faces: behind the trailing edge of the wing root strip, in the boundary layer gap, at the end of the body
    k = sum(g[2] for g in S.UP[:2]); path = np.concatenate([P[-1, k:], B[-1, 1:7]]); c = D[0, 0]
    fan('strip_end', c, path, 'skin', flip=True)
    xd, yd, a, b, t = [float(_d[q](S.ZD)) for q in 'xyabt']; zd = S.ZD
    O, so, fo = S.outline(zd, False); s0 = S.cross_x(O, so, xd + .10, fo['V2'], fo['C']); s1 = S.near(O, so, (.47, -.40), fo['C']); m = 15; outer = S.at(O, so, np.linspace(s0, s1, m))
    ea = ellipse(zd, np.linspace(0, 360, 721)[:-1]); i0 = np.argmin(np.hypot(ea[:, 0] - (xd + .10), ea[:, 1] - .3)); i1 = np.argmin(np.hypot(ea[:, 0] - .47, ea[:, 1] + .40)); idx = np.linspace(i0, i1, m).astype(int); inner = ea[idx]
    W = np.stack([np.c_[outer, np.full(m, zd)], np.c_[inner[:, :2], np.full(m, zd)]]); both('gap', W, W[..., :2] * .3, 'dark', split=False)
    e = np.concatenate([C[-1], D[-1, 1:]]); cx, cy = _d['x'](S.ZEND), _d['y'](S.ZEND); an = np.arctan2(e[:, 1] - cy, e[:, 0] - cx); r = .385
    I = np.stack([cx + r * np.cos(an), cy + r * np.sin(an), np.full(len(an), S.ZEND)], 1)
    top = np.array([[0, cy + r * .0, S.ZEND]]); E = np.concatenate([top, e, top]); an = np.concatenate([[np.pi], an, [-np.pi]]); I = np.stack([cx + r * np.cos(an), cy + r * np.sin(an), np.full(len(an), S.ZEND)], 1)
    W = np.stack([E, I]); both('end', W, W[..., :2] * .3, 'dark', split=False)


def fan(name, c, path, chart, flip=False, obj='Body', mat='paint', scale=.3):
    W = np.stack([np.repeat(np.asarray(c)[None], len(path), 0), path]); both(name, W, W[..., :2] * scale, chart, obj, mat, flip, split=False)


def ellipse(z, deg, k=1.0, dr=0.0):
    """points of the air duct's outline at z; the angle is measured in the plane of the section, 0 = outboard, 90 = up"""
    x, y, a, b, t, n = [float(_d[q](z)) for q in 'xyabtn']; t = np.radians(t); w = np.radians(deg) - t
    c, s = np.cos(w), np.sin(w); r = (np.abs(c / a) ** n + np.abs(s / b) ** n) ** (-1 / n) * k + dr
    A = np.radians(deg); return np.stack([x + r * np.cos(A), y + r * np.sin(A), np.full(np.shape(A), z, float)], -1)


def lip_z(deg):
    """front edge of the air intake: the wall next to the body and the roof reach forward, the outer lower lip is cut back"""
    c = np.cos(np.radians(np.asarray(deg) + 32)); return 5.70 + .36 * smooth(-.25, .80, c) + .03 * smooth(.2, 1, np.cos(np.radians(np.asarray(deg) - 215)))


def intake():
    n = 40; deg = np.linspace(0, 360, n + 1) + 58; zl = lip_z(deg); T = .020; L = .07
    # outside: rounded lip, then back to where the duct joins the body
    d = np.array([0, .003, .012, .030, .055, .09, .16]); rows, uv = [], []; arcs = None
    def ring(z, dr): return np.array([ellipse(zz, a, 1.0, dr)[None][0] for zz, a in zip(z, deg)])
    f = np.clip(d / L, 0, 1); off = -T * (1 - np.sqrt(1 - (1 - f) ** 2))
    zz = [zl + q for q in d] + [lerp(zl + .16, S.ZD + .03, q) for q in (.16, .34, .54, .76, 1.)]; oo = list(off) + [0.] * 5
    P = np.array([ring(z, o) for z, o in zip(zz, oo)])
    per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ellipse(6.4, deg), axis=0), axis=1))]); V = np.repeat(per[None], len(P), 0); both('duct', P, np.stack([P[..., 2], V], -1), 'duct', soft=('row0',), flip=True)
    # inside: lip, then the duct narrows to the round face of the engine
    x0, y0 = _d['x'], _d['y']; zf = 8.35; rf = .262; cf = np.array([.70, -.17])
    rows = [ring(zl + q, -T - T * np.sqrt(max(0, 1 - (1 - min(q / L, 1)) ** 2)) * .9) for q in d]
    last = rows[-1]; ze = 6.35; A = np.radians(deg)
    for q in (.0, .12, .28, .46, .66, .84, 1.):
        z = lerp(ze, zf, q); w = smooth(0, 1, q); E = ellipse(min(z, 7.6), deg, 1, -T * 1.9); E[:, 2] = z; C = np.stack([cf[0] + rf * np.cos(A), cf[1] + rf * np.sin(A), np.full(n + 1, z)], 1); rows.append(E * (1 - w) + C * w)
    Q = np.array(rows); q = np.concatenate([np.zeros((1, n + 1)), np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=2), 0)]); both('duct_in', Q, np.stack([q, V[:1].repeat(len(Q), 0)], -1), 'ductin', split=False)
    # engine face: hub and fan
    R = np.array([rf, .185, .105, .06, .0]); Z = np.array([zf, zf + .0, zf - .01, zf - .085, zf - .12]); F = np.array([np.stack([cf[0] + r * np.cos(A), cf[1] + r * np.sin(A), np.full(n + 1, z)], 1) for r, z in zip(R, Z)])
    both('fan', F, F[..., :2] - cf, 'fan', split=False)


# ---------------------------------------------------------------- wing, flaperon, tip rail
XF0, XF1 = 1.452, 3.74            # inner and outer end of the flaperon


def wing():
    xs = np.array([S.WX0, XF0, 1.72, 2.05, 2.4, 2.75, 3.1, 3.42, XF1, 3.98, 4.18, 4.32])
    def skin(xs, z, up): X = np.repeat(xs[None], len(z), 0); u, l = S.wing_y(X, z); return np.stack([X, u if up else l, z], -1)
    zf = np.array([S.wing_le(xs) + g * (ZH - S.wing_le(xs)) for g in G])
    for up in (True, False): P = skin(xs, zf, up); both('wing_' + 'lu'[up], P, P[..., [2, 0]], 'wing' + 'LU'[up], flip=not up, soft=('row0',))
    zr = lambda x: np.array([ZH + h * (S.wing_te(x) - ZH) for h in H])
    for nm, x in (('in', xs[:2]), ('tip', xs[8:])):
        for up in (True, False): P = skin(x, zr(x), up); both('wing_' + nm + 'lu'[up], P, P[..., [2, 0]], 'wing' + 'LU'[up], flip=not up)
    # walls of the cut-out
    x = xs[1:9]; u, l = S.wing_y(x, np.full(len(x), ZH)); W = np.stack([np.stack([x, u, np.full(len(x), ZH)], 1), np.stack([x, l, np.full(len(x), ZH)], 1)]); both('spar', W, W[..., :2] * .3, 'dark', split=False)
    for x, fl in ((XF0, True), (XF1, False)):
        z = zr(np.array([x]))[:, 0]; u, l = S.wing_y(x, z); W = np.stack([np.stack([np.full(len(z), x), u, z], 1), np.stack([np.full(len(z), x), l, z], 1)]); both('rib', W, W[..., [2, 1]] * .3, 'dark', split=False, flip=fl)
    # flaperon: rounded nose, skins, end ribs
    g = .007; x = np.array([XF0 + g, 1.72, 2.05, 2.4, 2.75, 3.1, 3.42, XF1 - g]); z = ZH + g + np.array([h * (S.wing_te(x) - ZH - g) for h in H])
    U, Lw = skin(x, z, True), skin(x, z, False); both('flap_u', U, U[..., [2, 0]], 'wingU', 'Flaperon'); both('flap_l', Lw, Lw[..., [2, 0]], 'wingL', 'Flaperon', flip=True)
    th = np.radians([90, 60, 30, 0, -30, -60, -90]); r = (U[0, :, 1] - Lw[0, :, 1]) / 2; yc = (U[0, :, 1] + Lw[0, :, 1]) / 2
    N = np.array([np.stack([x, yc + r * np.sin(t), z[0] - .9 * r * np.cos(t)], 1) for t in th]); both('flap_n', N, N[..., [2, 0]] * [0, 1] + np.array([ZH - .02, 0]), 'wingU', 'Flaperon', flip=True)
    for k, fl in ((0, False), (-1, True)): W = np.stack([U[:, k], Lw[:, k]]); both('flap_e', W, W[..., [2, 1]] * .3, 'dark', 'Flaperon', split=False, flip=fl)
    rail()


def rail():
    """missile rail on the wingtip"""
    zs = np.array([6.93, 6.945, 6.99, 7.08, 7.22, 7.5, 8.0, 8.6, 9.2, 9.5, 9.66, 9.76, 9.80]); hw = np.array([.004, .012, .022, .034, .044, .05, .05, .05, .05, .05, .042, .028, .012]); hh = np.array([.004, .012, .024, .038, .048, .054, .054, .054, .054, .052, .04, .022, .010])
    a = np.radians(np.array([0, 22, 45, 68, 90, 112, 135, 158, 180, 202, 225, 248, 270, 292, 315, 338, 360])); c, s = np.cos(a), np.sin(a); q = (np.abs(c) ** 5 + np.abs(s) ** 5) ** (-1 / 5)
    P = np.array([np.stack([4.372 + w * c * q, .100 + h * s * q, np.full(len(a), z)], 1) for z, w, h in zip(zs, hw, hh)]); v = np.concatenate([[0], np.cumsum(np.hypot(np.diff(.05 * c * q), np.diff(.054 * s * q)))]); UV = np.stack([P[..., 2], np.repeat(v[None], len(zs), 0)], -1)
    both('rail', P, UV, 'rail', split=False, flip=True)
    # guide on the outer side that carries the missile
    box('railshoe', (4.424, .100, 8.35), (.012, .036, 1.9), 'metal')


def box(name, c, d, chart, obj='Body', mat='paint', mirror=True, taper=None, rot=None, uv=.3, bevel=0.0):
    """a box: centre, full size; `taper` scales the four corners at the front and at the back"""
    c, h = np.array(c, float), np.array(d, float) / 2; X = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]], float)
    if bevel: b = min(bevel, h[0] * .98, h[1] * .98); X = np.array([[-1 + b / h[0], -1], [1 - b / h[0], -1], [1, -1 + b / h[1]], [1, 1 - b / h[1]], [1 - b / h[0], 1], [-1 + b / h[0], 1], [-1, 1 - b / h[1]], [-1, -1 + b / h[1]], [-1 + b / h[0], -1]])
    f, r = taper or (1, 1); f, r = (np.array([q, q]) if np.ndim(q) == 0 else np.array(q) for q in (f, r))
    A = np.array([np.c_[X * h[:2] * f, np.full(len(X), -h[2])], np.c_[X * h[:2] * r, np.full(len(X), h[2])]])
    caps = [np.stack([np.repeat(A[k].mean(0)[None] * [0, 0, 1], len(X), 0), A[k]]) for k in (0, 1)]
    out = []
    for nm, W, fl in (('', A, True), ('f', caps[0], True), ('b', caps[1], False)):
        W = W if rot is None else W @ np.asarray(rot).T; W = W + c; per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A[1], axis=0), axis=1))]); U = np.stack([W[..., 2], np.repeat(per[None], 2, 0)], -1) if nm == '' else W[..., :2]
        out.append(both(name + nm, W, U * uv, chart, obj, mat, split=False, flip=fl) if mirror else add(Patch(name + nm, W, U * uv, chart, obj, mat, fl)))
    return out


# ---------------------------------------------------------------- tailplanes
def tail():
    x0, xt, xe = S.SHELF_X + .008, 2.86, 3.08; xs = np.array([x0, 1.3, 1.6, 1.95, 2.3, 2.6, xt, 2.95, 3.02, xe - .006]); le = 11.32 + (xs - x0) * (12.74 - 11.32) / (xe - x0)
    te = np.where(xs <= xt, 13.36 + (xs - x0) * (13.27 - 13.36) / (xt - x0), 13.27 + (xs - xt) * (12.80 - 13.27) / (xe - xt)); y = .022 - (xs - x0) * np.tan(np.radians(9.6)); t = np.interp(xs, [x0, xe], [.082, .030]) * np.where(xs <= xt, 1, np.clip((te - le) / .75, .1, 1))
    g = np.array([0, .003, .012, .03, .065, .12, .2, .3, .41, .52, .63, .74, .85, .94, 1.]); z = le + g[:, None] * (te - le); h = t * .5 * S.foil(g)[:, None] + .003 * S.tail_edge(g)[:, None]; X = np.repeat(xs[None], len(g), 0)
    U = np.stack([X, y + h, z], -1); Lw = np.stack([X, y - h, z], -1); both('stab_u', U, U[..., [2, 0]], 'stabU', 'Stab', soft=('row0',)); both('stab_l', Lw, Lw[..., [2, 0]], 'stabL', 'Stab', flip=True, soft=('row0',))
    for k, fl in ((0, False), (-1, True)): W = np.stack([U[:, k], Lw[:, k]]); both('stab_e', W, W[..., [2, 1]] * .3, 'dark', 'Stab', split=False, flip=fl)
    # shelf behind the end of the body, down to a thin edge
    zs = np.array([12.9, S.ZEND, 13.12, 13.27, 13.40]); st, sb = _t['st'](zs), _t['sb'](zs); xi = np.array([.80, .80, .80, .795, .79]); X = [(xi, st), (np.full(5, S.SHELF_X - .015), st), (np.full(5, S.SHELF_X), lerp(st, sb, .25)), (np.full(5, S.SHELF_X), lerp(st, sb, .75)), (np.full(5, S.SHELF_X - .015), sb), (xi, sb), (xi, st)]
    P = np.stack([np.stack([a, b, zs], 1) for a, b in X], 1); per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[1], axis=0), axis=1))]); both('shelf_end', P, np.stack([P[..., 2], np.repeat(per[None], 5, 0)], -1), 'shelf', split=False)
    W = np.stack([P[-1, [0, 1]], P[-1, [5, 4]]]); both('shelf_edge', W, W[..., :2] * .3, 'dark', split=False)
    # pivot fairings above and below the shelf
    for s in (1, -1):
        zs = np.linspace(11.72, 12.62, 9); q = np.linspace(-1, 1, 7); b = np.sqrt(np.clip(1 - ((zs - 12.1) / np.where(zs < 12.1, .385, .525)) ** 2, 0, 1)); base = np.where(s > 0, _t['st'](zs), _t['sb'](zs))
        P = np.array([[(1.0 + .075 * k * u, bs + s * (.045 * k * np.sqrt(max(0, 1 - u * u)) - .004), z) for u in q] for z, k, bs in zip(zs, b, base)]); both('pivot', P, np.stack([P[..., 2], P[..., 0]], -1), 'pivot_' + 'LU'[s > 0], split=False, flip=s < 0)


# ---------------------------------------------------------------- fin, rudder, tip fairing, spine fairing
def fin_le(y): return 10.1 + 1.1357 * (y - .76)
def fin_te(y): return 12.89 + .333 * (y - .723)
def fin_hinge(y): return 12.04 + .577 * (y - .742)


FIN_T = K({.7: .118, 1.7: .092, 2.8: .066})
YR0, YR1, YF = .735, 2.578, 2.80


def fin():
    def skin(y, z): le, te = fin_le(y), fin_te(y); f = (z - le) / (te - le); h = FIN_T(y) * .5 * S.foil(f) + .004 * S.tail_edge(f); return np.stack([h, np.broadcast_to(y, z.shape), z], -1)
    g = np.array([0, .003, .012, .03, .065, .12, .2, .31, .43, .55, .67, .79, .9, 1.]); h = np.array([0, .14, .34, .56, .78, .93, 1.])
    y = np.array([.66, YR0 - .008, 1.0, 1.3, 1.6, 1.9, 2.2, 2.42, YR1 + .008, 2.7, YF]); z = np.array([fin_le(y) + q * (fin_hinge(y) - fin_le(y)) for q in g]); P = skin(y, z); both('fin', P, P[..., [2, 1]], 'fin', soft=('row0',), flip=True)
    yy = y[8:]; z = np.array([fin_hinge(yy) + q * (fin_te(yy) - fin_hinge(yy)) for q in h]); P = skin(yy, z); both('fin_top', P, P[..., [2, 1]], 'fin', flip=True)
    yy = y[:9]; z = np.array([fin_hinge(yy)]); P = skin(yy, z)[0]; Q = P * [0, 1, 1]; W = np.stack([Q, P]); both('fin_spar', W, W[..., :2] * .3, 'dark', split=False)
    yb = np.full(len(h), YR1 + .008); z = fin_hinge(yb) + h * (fin_te(yb) - fin_hinge(yb)); P = skin(yb, z); W = np.stack([P * [0, 1, 1], P]); both('fin_under', W, W[..., [2, 0]] * .3, 'dark', split=False)
    # rudder with a rounded nose
    q = .008; yy = np.array([YR0, 1.0, 1.3, 1.6, 1.9, 2.2, 2.42, YR1]); hz = lambda y: fin_hinge(y) + q; z = np.array([hz(yy) + k * (fin_te(yy) - hz(yy)) for k in h]); P = skin(yy, z)
    a = Patch('rud_R', P, P[..., [2, 1]], 'fin_R', 'Rudder', flip=True); add(a, a.mirror('fin_L', 'Rudder', 'rud_L'))
    r = P[0, :, 0]; N = np.array([np.stack([r * np.sin(t), yy, z[0] - .9 * r * np.cos(t)], 1) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); add(Patch('rud_n', N, np.stack([N[..., 2] * 0 + ZH, N[..., 1]], -1) * .3, 'dark', 'Rudder', flip=False))
    for k, fl in ((0, False), (-1, True)): W = np.stack([P[:, k] * [-1, 1, 1], P[:, k]]); add(Patch('rud_e', W, W[..., [2, 0]] * .3, 'dark', 'Rudder', flip=fl))
    # tip fairing: thicker, blunt at the back
    yy = np.array([YF - .004, YF + .012, 2.88, 2.97, 3.05, 3.092, 3.10]); le = np.interp(yy, [YF - .004, 3.10], [12.405, 12.665]); te = np.interp(yy, [YF - .004, 2.905, 3.10], [13.605, 13.62, 12.95]); g = np.array([0, .01, .04, .1, .2, .35, .52, .7, .86, 1.])
    prof = np.interp(g, [0, .01, .04, .1, .2, .35, .52, .7, .86, 1.], [0, .16, .34, .56, .78, .95, 1., 1., .96, .88]); w = np.array([.030, .040, .044, .040, .031, .018, .004])
    z = le + g[:, None] * (te - le); P = np.stack([prof[:, None] * w, np.repeat(yy[None], len(g), 0), z], -1); both('cap', P, P[..., [2, 1]], 'fin', flip=True)
    W = np.stack([P[-1] * [0, 1, 1], P[-1]]); both('cap_end', W, W[..., :2] * .3, 'dark', split=False)
    W = np.stack([P[:, 0] * [0, 1, 1], P[:, 0]]); both('cap_base', W, W[..., [2, 0]] * .3, 'dark', split=False)
    # round antenna on top
    a = np.radians(np.linspace(0, 360, 25)); R = [(.0, .012), (.10, .012), (.135, .006), (.14, 0), (.13, -.006), (0, -.012)]; P = np.array([np.stack([r * .72 * np.cos(a), 3.108 + h_ + 0 * a, 12.74 + r * 1.15 * np.sin(a)], 1) for r, h_ in R]); add(Patch('disc', P, P[..., [2, 0]] * .5, 'metal', flip=True))
    # long fairing at the foot of the fin
    zs = np.array([8.45, 8.55, 8.65, 8.75, 8.85, 8.95, 9.05, 9.2, 9.36, 9.73, 10.1, 10.5, 11.0, 11.6, 12.2, 12.7, 12.92, 13.05, 13.15, 13.22, 13.26, 13.272]); top = K({8.45: .515, 8.65: .56, 9.0: .615, 9.36: .68, 9.73: .737, 10.1: .764, 11.36: .761, 12: .749, 12.89: .723, 13.08: .694, 13.2: .665, 13.272: .60})(zs)
    w = K({8.45: .02, 8.8: .062, 9.36: .090, 10.1: .106, 11: .118, 12: .122, 12.7: .115, 13.05: .095, 13.2: .072, 13.26: .045, 13.272: .008})(zs); bot = np.minimum(top - .02, np.where(zs < 10.2, .30, np.where(zs < 12.9, .22, .40))); a = np.radians(np.array([90, 75, 60, 45, 30, 14, 0]))
    drop = np.minimum(.20, (top - bot) * .6); P = np.array([[*[(ww * np.cos(t) ** .85, tt - d + d * np.sin(t) ** .85, z) for t in a], (ww * 1.06, lerp(tt - d, bb, .45), z), (ww * 1.10, bb, z)] for z, tt, ww, bb, d in zip(zs, top, w, bot, drop)]); P = np.concatenate([P, P[-1:] * [0, 1, 1]])
    s = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); s[-1] = s[-2]; both('spine', P, np.stack([P[..., 2], -s], -1), 'spine')


# ---------------------------------------------------------------- nozzles
def nozzle():
    n = 14; c0 = np.array([_d['x'](S.ZEND), _d['y'](S.ZEND)]); c1 = np.array([.402, .028]); z0, z1 = 12.94, 13.60
    def cen(z): return c0 + (c1 - c0) * ((np.asarray(z) - S.ZEND) / (z1 - S.ZEND))[..., None]
    an, lv = [], []
    for k in range(n):
        for u, l in ((0, 0), (.10, 0), (.13, 1), (.5, 1.25), (.87, 1), (.90, 0)): an.append((k + u) * 360 / n); lv.append(l)
    an.append(360); lv.append(0); an = np.radians(np.array(an)); lv = np.array(lv)
    zs = np.array([z0, 12.99, 13.02, 13.2, 13.38, 13.52, 13.585, 13.60]); R = np.array([.392, .398, .404, .403, .396, .386, .379, .374]); dep = np.array([0, .002, .011, .012, .012, .012, .012, .012])
    P = []
    for z, r, d in zip(zs, R, dep): c = cen(z); rr = r - d + d * lv; P.append(np.stack([c[0] + rr * np.cos(an), c[1] + rr * np.sin(an), np.full(len(an), z)], 1))
    P = np.array(P); per = an * .4; both('noz', P, np.stack([P[..., 2], np.repeat(per[None], len(zs), 0)], -1), 'noz', split=False, flip=True)
    # end of the petals and the inside: divergent petals, throat, afterburner liner, flame holder
    zi = np.array([13.60, 13.60, 13.575, 13.42, 13.25, 13.08, 12.95, 12.8, 12.55, 12.3]); Ri = np.array([.374, .360, .354, .338, .318, .296, .285, .30, .315, .315]); I = []
    for k, (z, r) in enumerate(zip(zi, Ri)): c = cen(z); e = (lv - 1) * (.012 if k == 0 else .006 if k < 6 else 0); I.append(np.stack([c[0] + (r + e) * np.cos(an), c[1] + (r + e) * np.sin(an), np.full(len(an), z)], 1))
    I = np.array(I); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zi), np.diff(Ri)))]); both('noz_in', I, np.stack([np.repeat(s[:, None], len(an), 1), np.repeat(per[None], len(zi), 0)], -1), 'nozin', split=False, flip=True)
    a = an[::3]; c = cen(12.3); F = np.array([np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(len(a), z)], 1) for r, z in ((.315, 12.3), (.23, 12.33), (.15, 12.38), (.06, 12.52), (0, 12.56))]); both('holder', F, F[..., :2] - c, 'holder', split=False, flip=True)


def build():
    PATCHES.clear(); body(); intake(); wing(); tail(); fin(); nozzle()
    return PATCHES
