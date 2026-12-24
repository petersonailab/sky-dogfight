"""Tools for aircraft that are built by program: tables along the fuselage, outlines of cross-sections made of blended primitives,
grids of points ("patches") and the simplest solid parts.

Frame while building: metres, x right, y up, z aft; the same axes as in the game. A patch belongs to an object (moving parts are
objects of their own) and to a chart, a flat piece of the paint work; the chart coordinates are true lengths on the surface, so
everything drawn on a chart has its real size on the aircraft."""
import numpy as np
from scipy.interpolate import PchipInterpolator
import contourpy


def K(tab):
    """smooth function of z through the points of a table {z: value}"""
    z = np.array(sorted(tab), float); v = np.array([tab[k] for k in sorted(tab)], float)
    if len(z) == 1: return lambda t: np.full(np.shape(t), v[0]) if np.ndim(t) else v[0]
    f = PchipInterpolator(z, v, extrapolate=False)
    lo, hi, a, b = z[0], z[-1], v[0], v[-1]

    def g(t):
        t = np.clip(t, lo, hi); r = f(t)
        return float(r) if np.ndim(r) == 0 else r
    return g


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t): return a + (b - a) * t


# ---------------------------------------------------------------- distance functions in the plane of a section
def d_super(X, Y, xc, yc, a, bu, bd, nu, nd):
    x = np.abs(X - xc) / a; up = Y >= yc
    y = np.where(up, (Y - yc) / bu, (yc - Y) / bd); n = np.where(up, nu, nd); b = np.where(up, bu, bd)
    x = np.maximum(x, 1e-9); y = np.maximum(y, 1e-9)
    s = x ** n + y ** n; f = s ** (1 / n)
    gx = s ** (1 / n - 1) * x ** (n - 1) / a; gy = s ** (1 / n - 1) * y ** (n - 1) / b
    return (f - 1) / np.maximum(np.hypot(gx, gy), 1e-6)


def d_ellipse(X, Y, xc, yc, a, b, tilt, n):
    c, s = np.cos(np.radians(tilt)), np.sin(np.radians(tilt)); u = (X - xc) * c + (Y - yc) * s; v = -(X - xc) * s + (Y - yc) * c
    return d_super(u, v, 0, 0, a, b, b, n, n)


def d_box(X, Y, x0, x1, y0, y1, r=0.0):
    qx = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + r; qy = np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def d_poly(X, Y, P):
    P = np.asarray(P, float); d = np.full(X.shape, 1e9); ins = np.zeros(X.shape, bool)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]; ex, ey = b - a; wx, wy = X - a[0], Y - a[1]
        h = np.clip((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-12), 0, 1); d = np.minimum(d, np.hypot(wx - ex * h, wy - ey * h))
        c = (a[1] > Y) != (b[1] > Y)
        with np.errstate(divide='ignore', invalid='ignore'): ins ^= c & (X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1] + (b[1] == a[1])) + a[0])
    return np.where(ins, -d, d)


def rounded(P, R, n=5):
    """closed polygon with its corners replaced by arcs; R: one radius or one for each corner"""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)); out = []
    for i, (p, r) in enumerate(zip(P, R)):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p; la, lb = np.hypot(*a), np.hypot(*b)
        if r <= 0 or min(la, lb) < 1e-9: out.append(p[None]); continue
        a, b = a / la, b / lb; w = np.arccos(np.clip(a @ b, -1, 1)) / 2
        if w > 1.52 or w < .02: out.append(p[None]); continue
        t = min(r / np.tan(w), .48 * la, .48 * lb); r = t * np.tan(w); m = (a + b) / np.hypot(*(a + b)); c = p + m * r / np.sin(w); u, v = p + a * t - c, p + b * t - c; q = np.linspace(0, 1, n + 1)[:, None]; th = np.pi - 2 * w
        out.append(c + (u * np.sin((1 - q) * th) + v * np.sin(q * th)) / np.sin(th))
    return np.concatenate(out)


def softened(P, D, n=5):
    """like rounded, but with parabolas: always the same number of points, however flat a corner is. D: how far from the corner they begin (0: a sharp corner), n: pieces; one value or one for each corner"""
    P = np.asarray(P, float); D = np.broadcast_to(np.asarray(D, float), (len(P),)); n = np.broadcast_to(n, (len(P),)); out = []
    for i, (p, d) in enumerate(zip(P, D)):
        if d <= 0: out.append(p[None]); continue
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p; a, b = (v * min(d / max(np.hypot(*v), 1e-9), .48) for v in (a, b)); q = np.linspace(0, 1, n[i] + 1)[:, None]; out.append(p + (1 - q) ** 2 * a + q ** 2 * b)
    return np.concatenate(out)


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / np.maximum(k, 1e-6)
    return np.minimum(a, b) - h * h * k * .25


# ---------------------------------------------------------------- wing section: half thickness over the chord
def foil(f):
    """half thickness over the chord as a fraction of the greatest one: a thin supersonic section, thickest at 40 % chord, sharp trailing edge"""
    f = np.clip(f, 0, 1)
    a = 2.969 * np.sqrt(f) - 1.260 * f - 3.516 * f ** 2 + 2.843 * f ** 3 - 1.036 * f ** 4
    g = np.where(f < .4, 1 - np.maximum(.4 - f, 0) ** 2.4 / .4 ** 2.4, 1 - np.maximum(f - .4, 0) ** 1.75 / .6 ** 1.75)
    return .4 * a + .6 * g


def tail_edge(f):
    """a little extra thickness towards the trailing edge, which itself is sharp"""
    return smooth(.6, .93, f) * (1 - smooth(.955, 1, f))


# ---------------------------------------------------------------- outlines of cross-sections
def trace(field, xmax, ybot, ytop, h=.006):
    """outline of the right half of a section, field(X, Y) = 0, from the top centre to the bottom centre: dense polyline (n, 2)"""
    x = np.arange(-6, int(xmax / h) + 1) * h; y = np.arange(ybot, ytop, h); X, Y = np.meshgrid(x, y); D = field(X, Y); best = None
    for L in contourpy.contour_generator(x, y, D).lines(0.0):
        if len(L) > 8 and (best is None or np.ptp(L[:, 0]) + np.ptp(L[:, 1]) > np.ptp(best[:, 0]) + np.ptp(best[:, 1])): best = L
    P = best
    for _ in range(2):          # on to the exact outline
        e = 1e-4; f = field(P[:, 0], P[:, 1]); gx = (field(P[:, 0] + e, P[:, 1]) - f) / e; gy = (field(P[:, 0], P[:, 1] + e) - f) / e
        g = np.maximum(gx * gx + gy * gy, .25); s = np.clip(f / g, -.01, .01); P = P - np.stack([s * gx, s * gy], 1)
    if P[0, 1] < P[-1, 1]: P = P[::-1]
    i = np.flatnonzero(P[:, 0] >= 0); P = P[i[0] - 1:i[-1] + 2] if i[0] > 0 else P[i[0]:i[-1] + 2]          # cut at x = 0
    def cut(a, b): t = a[0] / (a[0] - b[0]) if a[0] != b[0] else 0; return np.array([0., a[1] + (b[1] - a[1]) * t])
    if P[0, 0] < 0: P[0] = cut(P[0], P[1])
    if P[-1, 0] < 0: P[-1] = cut(P[-1], P[-2])
    P[0, 0] = P[-1, 0] = 0; return P


def put(P, pts, r):
    """replace the stretch of the outline around sharp corners by the corners themselves"""
    pts = np.asarray(pts, float); d = np.min(np.hypot(P[:, None, 0] - pts[None, :, 0], P[:, None, 1] - pts[None, :, 1]), 1)
    i = np.flatnonzero(d < r)
    if len(i) == 0: i = np.array([np.argmin(d)])
    return np.concatenate([P[:i[0]], pts, P[i[-1] + 1:]])


def arc(P): return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])


def at(P, s, t):
    """points of the outline at arc lengths t"""
    return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], -1)


def near(P, s, p, lo=0, hi=None):
    """arc length of the point of the outline nearest to p, between the arc lengths lo and hi"""
    m = (s >= lo) & (s <= (s[-1] if hi is None else hi)); i = np.flatnonzero(m); j = i[np.argmin(np.hypot(P[i, 0] - p[0], P[i, 1] - p[1]))]
    return float(s[j])


def cross_x(P, s, x, lo, hi):
    """first place between two arc lengths where the outline passes x"""
    i = np.flatnonzero((s >= lo) & (s <= hi)); q = P[i, 0] - x
    k = np.flatnonzero(q[:-1] * q[1:] <= 0)
    if len(k) == 0: return float(s[i[np.argmin(np.abs(q))]])
    k = i[k[0]]; t = (x - P[k, 0]) / (P[k + 1, 0] - P[k, 0] + 1e-12); return float(s[k] + t * (s[k + 1] - s[k]))


def spread(P, s, a, b, n, c=.10):
    """n + 1 arc lengths from a to b, closer together where the outline bends (c: weight of the bend, metres per radian)"""
    m = 160; t = np.linspace(a, b, m + 1); Q = at(P, s, t); d = np.diff(Q, axis=0); th = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); k = np.abs(np.diff(th)); k = np.concatenate([[0], k, [0]])
    k = np.minimum(k, .6); w = np.exp(-.5 * (np.arange(-14, 15) / 5.) ** 2); w /= w.sum(); k = np.convolve(np.pad(k, 14, mode='reflect'), w, 'valid')
    h = (b - a) / m + c * k; g = np.concatenate([[0], np.cumsum(.5 * (h[1:] + h[:-1]))]); return np.interp(np.linspace(0, g[-1], n + 1), g, t)


def loft(zs, groups, outline, chart, c=.10, blend=1):
    """Grid of points (rows zs, all columns of the groups) with chart coordinates; the spacing of the columns is evened out from row to row.
    groups: (from, to, number of columns); outline(z): points, arc lengths and the arc lengths of the feature points; chart(z, features, t)"""
    R = []
    for z in zs:
        P, s, f = outline(z); q = []
        for a, b, n in groups:
            L = f[b] - f[a]; q.append((spread(P, s, f[a], f[b], n, c)[1:] - f[a]) / L if L > 1e-5 else np.linspace(0, 1, n + 1)[1:])
        R.append(q)
    out, uv = [], []
    for i, z in enumerate(zs):
        P, s, f = outline(z); t = [np.array([f[groups[0][0]]])]
        for g, (a, b, n) in enumerate(groups):
            j = [k for k in range(max(0, i - blend), min(len(zs), i + blend + 1)) if abs(zs[k] - z) < .5]; w = np.array([1. if k != i else 2. for k in j]); r = sum(R[k][g] * x for k, x in zip(j, w)) / w.sum()
            t.append(f[a] + r * (f[b] - f[a]))
        t = np.concatenate(t); Q = at(P, s, t); out.append(np.stack([Q[:, 0], Q[:, 1], np.full(len(t), z)], 1)); uv.append(np.stack([np.full(len(t), z), chart(z, f, t)], 1))
    return np.array(out), np.array(uv)


# ---------------------------------------------------------------- patches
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


def fan(name, c, path, chart, flip=False, obj='Body', mat='paint', scale=.3):
    W = np.stack([np.repeat(np.asarray(c)[None], len(path), 0), path]); both(name, W, W[..., :2] * scale, chart, obj, mat, flip, split=False)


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
