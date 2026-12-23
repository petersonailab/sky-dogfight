"""Small parts made of simple solids in plain colours: rods, ellipsoids, boxes, blades."""
import numpy as np
from . import geom as G
from .geom import Patch, add, box, lerp, outward

# plain colours: small cells of the chart 'sw'; every aircraft fills in the names (coat.JOB['colours'] holds the colours)
SW = []
CELL = .05


def sw(name, P):
    """chart coordinates inside the colour cell `name`"""
    i = SW.index(name); q = P.reshape(-1, 3); lo, hi = q.min(0), q.max(0); u = (q - lo) / np.maximum(hi - lo, 1e-6); r = np.stack([u[:, 2], (u[:, 0] + u[:, 1]) / 2], 1).reshape(*P.shape[:-1], 2)
    return np.array([(i % 8 + .25) * CELL, (i // 8 + .25) * CELL]) + r * CELL * .5


def one(name, P, col, flip=False, obj='Body', mat='paint', UV=None, chart=None): P = np.asarray(P, float); return add(Patch(name, P, sw(col, P) if UV is None else UV, chart or 'sw', obj, mat, flip))


def tube(name, pts, rad, col, n=8, mirror=False, cap=True, flat=1.0, up=(0, 1, 0), obj='Body'):
    """a round (or flattened) rod through the points"""
    p = np.asarray(pts, float); r = np.broadcast_to(np.asarray(rad, float), (len(p),)); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.linspace(0, 2 * np.pi, n + 1); u = np.asarray(up, float); R = []
    for q, d, k in zip(p, t, r):
        s = np.cross(d, u); s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-4 else np.array([1., 0, 0]); w = np.cross(s, d); R.append(q + k * (np.cos(a)[:, None] * s * flat + np.sin(a)[:, None] * w))
    if cap: R = [np.repeat(p[:1], n + 1, 0)] + R + [np.repeat(p[-1:], n + 1, 0)]
    P = np.array(R); outward(one(name, P, col, True, obj))
    if mirror: Q = P * [-1, 1, 1]; outward(one(name + '_L', Q, {'light_r': 'light_l'}.get(col, col), False, obj))
    return P


def ball(name, c, r, col, n=10, m=7, lat=(-90, 90), lon=(0, 360), rot=0, mirror=False):
    """an ellipsoid or part of one; latitude about the y axis, longitude 0 = forward"""
    la = np.radians(np.linspace(*lat, m)); lo = np.radians(np.linspace(*lon, n + 1)); r = np.broadcast_to(np.asarray(r, float), (3,)); P = np.stack([np.cos(la)[:, None] * np.sin(lo), np.repeat(np.sin(la)[:, None], n + 1, 1), -np.cos(la)[:, None] * np.cos(lo)], -1) * r
    q = np.radians(rot); R = np.array([[1, 0, 0], [0, np.cos(q), -np.sin(q)], [0, np.sin(q), np.cos(q)]]); P = P @ R.T + np.asarray(c); f = one(name, P, col, False)
    if mirror: one(name + '_L', P * [-1, 1, 1], {'light_r': 'light_l'}.get(col, col), True)


def slab(name, c, d, col, rot=0, bevel=.01, taper=None, mirror=False):
    q = np.radians(rot); R = np.array([[1, 0, 0], [0, np.cos(q), -np.sin(q)], [0, np.sin(q), np.cos(q)]]); L = box(name, c, d, 'sw', mirror=mirror, taper=taper, rot=R, bevel=bevel)
    for p in L: p.UV = sw(col, p.P)
    if mirror:
        for p in G.PATCHES[-6:]: p.UV = sw(col, p.P)


def blade(name, base, h, c0, c1, sweep, t, col, mirror=False, d=(0, 1, 0)):
    """blade antenna: foot, height, root and tip chord, sweep back of the tip, thickness"""
    g = np.array([0, .08, .25, .5, .75, 1.]); th = np.array([0, .55, .95, 1, .6, .05]) * t / 2; d = np.asarray(d, float); d /= np.linalg.norm(d); s = np.cross(d, [0, 0, 1.]); s /= np.linalg.norm(s); b = np.asarray(base, float); R = []
    for k in (0, .5, 1): c = lerp(c0, c1, k); o = b + d * h * k + np.array([0, 0, sweep * k]); R.append(np.concatenate([[o + s * w * (1 - .4 * k) + np.array([0, 0, q * c]) for q, w in zip(g, th)], [o - s * w * (1 - .4 * k) + np.array([0, 0, q * c]) for q, w in zip(g[::-1], th[::-1])]]))
    R.append(np.repeat(R[-1].mean(0)[None], len(R[-1]), 0)); P = np.array(R); outward(one(name, P, col))
    if mirror: outward(one(name + '_L', P * [-1, 1, 1], col))
