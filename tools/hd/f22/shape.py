"""F-22A Raptor: the shape of the airframe. Measurements: three photographs whose cameras were worked out from known points (two from below with
the weapon bays open, one from the side), a three-view drawing with a grid and the cross-sections of a magazine drawing.

Frame while building: metres, x right, y up, z aft of the tip of the nose; the same axes as in the game.
Two outlines describe the body at every z: upper(z) from the top centre to the outer edge (chine, wing root, tail beam) and lower(z) from there
down the slanted side to the middle of the belly. In front of ZL the edge is the chine of the nose; the air intakes and what is left of the
nose between them are parts of their own (airframe.py).
"""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, rounded, arc, at, near, cross_x, foil, tail_edge

ZL = 4.87                       # the roof of the air intakes begins
ZE = 5.72                       # outer corner of the roof
ZB = 6.62                       # behind it the belly is one flat piece
WR, ZWL, ZH0 = 2.22, 8.53, 14.50   # wing root: distance from the centre, leading edge, hinge line of the flaperon
XB, ZN = 1.97, 15.20            # outer side of the tail beam; here the parts round the nozzles begin
YB = -.83                       # the belly

# ---------------------------------------------------------------- tables (z: value)
TOP = {0: .0, .008: .016, .03: .032, .08: .058, .18: .105, .36: .185, .73: .335, 1.0: .405, 1.3: .472, 1.63: .54, 1.93: .605, 2.05: .637, 2.13: .672, 2.22: .718, 2.51: .866, 2.8: 1.038, 3.09: 1.216, 3.37: 1.385, 3.52: 1.45, 3.66: 1.49, 3.96: 1.53, 4.26: 1.54, 4.57: 1.52, 4.87: 1.475, 5.18: 1.42,
       5.41: 1.375, 5.79: 1.30, 6.09: 1.252, 6.39: 1.202, 6.69: 1.152, 7.07: 1.095, 7.44: 1.043, 7.82: .995, 8.19: .962, 8.6: .935, 9: .918, 10: .892, 11: .876, 12: .862, 13: .838, 13.8: .80, 14.5: .75, 15.2: .688, 15.75: .632}
BOT = {0: .0, .008: -.016, .03: -.032, .08: -.056, .18: -.104, .4: -.19, .8: -.315, 1.28: -.415, 1.74: -.488, 2.36: -.568, 3.13: -.655, 3.9: -.727, 4.65: -.787, 5.4: -.825, 6.0: -.836, 6.62: YB}
XC = {0: .0, .008: .026, .03: .058, .08: .108, .18: .192, .33: .292, .5: .382, .75: .488, 1: .57, 1.5: .666, 2: .74, 3: .84, 4: .903, 4.87: .95}
YC = {0: 0., .52: .04, .97: .07, 1.78: .122, 2.56: .178, 3.33: .222, 4.09: .268, 4.87: .30}
# curve from the top centre: length of its level start, slope and length of its straight end at the foot N; the deck from N to the outer edge
UA = {0: .0, .03: .03, .18: .09, .5: .20, 1: .30, 1.6: .355, 2.1: .35, 2.6: .285, 3.0: .275, 3.5: .315, 4.3: .358, 4.87: .34, 5.4: .30, 6: .268, 6.75: .27, 7.4: .33, 8: .42, 9: .54, 9.6: .62, 10.7: .90, 12: .95, 13: .88, 14: .84, 15.2: .86, 15.75: .88}
UT = {0: 50, 1.6: 50, 2.5: 55, 3.2: 62, 4.3: 66, 4.87: 66, 5.72: 61, 6.75: 44, 8: 33, 9: 29, 10.7: 30, 12: 34, 13: 41, 14: 50, 15.2: 58, 15.75: 62}
UB = {0: .0, .03: .02, .18: .07, .5: .155, 1.6: .27, 2.5: .42, 3.2: .62, 4.3: .75, 4.87: .72, 5.72: .60, 6.75: .55, 8: .50, 9: .50, 10.7: .42, 12: .36, 13: .24, 14: .17, 15.2: .13, 15.75: .11}
NX = {4.87: .95, 5.2: .985, 5.72: 1.02, 6.75: 1.03, 7.5: 1.10, 8: 1.19, 9: 1.42, 9.6: 1.53, 10.7: 1.60, 12: 1.52, 13: 1.41, 14: 1.33, 15.2: 1.285, 15.75: 1.27}
NY = {4.87: .30, 5.2: .355, 5.72: .43, 6.75: .505, 8: .52, 9: .50, 9.6: .49, 10.7: .495, 12: .515, 13: .535, 14: .535, 15.2: .51, 15.75: .495}
NR = {4.87: .0, 5.0: .03, 5.3: .10, 5.72: .17, 6.75: .24, 9: .28, 10.7: .24, 12: .18, 13: .11, 14: .08, 15.75: .06}                                        # softness of the bend at N
VAL = {10.8: 0., 11.6: .018, 12.4: .045, 13.4: .075, 14.5: .095, 15.2: .085, 15.75: .075}         # the middle lies lower than the humps over the engines
EX = {4.87: .95, 5.72: 2.00, 5.78: 2.018, 5.95: 2.032, 6.65: 2.07, 8: 2.17, 8.53: 2.22}
EY = {4.87: .30, 5.72: .163, 6.65: .192, 8: .235, 8.53: .25}
# the slanted side: distance from the centre at y = -0.70 and at y = 0.10; level of the lower side (in front the floor of the air intake)
W1 = {5.5: 1.075, 6.08: 1.136, 6.6: 1.212, 7.0: 1.268, 7.4: 1.28, 11.5: 1.28, 12: 1.275, 13: 1.17, 14: .97, 15.2: .805, 15.75: .79}
W2 = {5.5: 1.67, 5.6: 1.69, 6.08: 1.765, 6.6: 1.885, 7.0: 1.972, 7.4: 2.01, 8.5: 2.03, 11.5: 2.03, 13: 2.03, 14: 2.02, 15.75: 1.99}
LOW = {5.3: -.448, 5.398: -.482, 5.7: -.580, 6.08: -.700, 6.3: -.763, 6.5: -.810, 6.7: YB + .003, 7.0: YB, 11.6: YB, 12: -.812, 12.5: -.752, 13: -.670, 13.5: -.598, 14: -.547, 14.5: -.518, 15.2: -.502, 15.75: -.49}

_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, xc=XC, yc=YC, ua=UA, ut=UT, ub=UB, nx=NX, ny=NY, nr=NR, val=VAL, ey=EY, w1=W1, w2=W2, low=LOW).items()}
_ex = lambda z: np.interp(z, sorted(EX), [EX[k] for k in sorted(EX)])           # the leading edge of the roof is straight


def bez(a, b, c, d, n):
    t = np.linspace(0, 1, n)[:, None]; a, b, c, d = [np.asarray(q, float) for q in (a, b, c, d)]; return a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + d * t ** 3


# ---------------------------------------------------------------- wing
ZTL, XT = 12.69, 6.78           # leading edge at the tip
ZTT, XTC, ZTC = 13.83, 6.0, 14.6    # rear end of the tip; corner where the cut-off tip meets the trailing edge


def wing_le(x): return ZWL + (np.asarray(x, float) - WR) * (ZTL - ZWL) / (XT - WR)
def wing_te(x): return 15.55 - (np.asarray(x, float) - 3) * .3185          # goes on behind the cut-off tip
def wing_mid(x): return .25 - (np.asarray(x, float) - WR) * .0568


def wing_h(x, z):
    """half thickness of the wing"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); le, te = wing_le(x), wing_te(x); f = np.clip((z - le) / (te - le), 0, 1); t = lerp(.0565, .043, np.clip((x - WR) / (XT - WR), 0, 1)) * (te - le); h = t / 2 * foil(f) + .003 * tail_edge(f)
    b = ZTC - (x - XTC) * (ZTC - ZTT) / (XT - XTC); return np.where(x > XTC, np.minimum(h, .004 + .16 * np.clip(b - z, 0, 1)), h)


def wing_y(x, z):
    """upper and lower surface; the tip is turned down a little at the front"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); m = wing_mid(x) + np.clip((x - WR) / (XT - WR), 0, 1) ** 1.4 * .016 * (z - 13.3); h = wing_h(x, z); return m + h, m - h


# ---------------------------------------------------------------- outlines
def upper(z):
    """polyline from the top centre to the outer edge"""
    top = float(_t['top'](z)); a = np.radians(float(_t['ut'](z))); b, l = float(_t['ub'](z)), float(_t['ua'](z))
    if z <= ZL: N = np.array([_t['xc'](z), _t['yc'](z)], float)
    else: N = np.array([_t['nx'](z), _t['ny'](z)], float)
    P = bez((0, top), (l, top), N + b * np.array([-np.cos(a), np.sin(a)]), N, 90)
    if z <= ZL + 1e-9: return P, 0.
    if z <= ZWL: E = np.array([_ex(z), _t['ey'](z)], float)
    elif z <= ZH0 + 1e-6: E = np.array([WR, float(wing_y(WR, z)[0])])
    else: E = np.array([XB, float(np.interp(z, [ZH0, 15.75], [.398, .362]))])
    u = np.linspace(0, 1, 60)[1:, None]; sag = .012 * smooth(8.4, 9.6, z) * (1 - smooth(12.5, 14, z)); D = N + (E - N) * u; D[:, 1] -= sag * np.sin(np.pi * u[:, 0]); P = np.concatenate([P, D])
    v = float(_t['val'](z)); x = P[:, 0]
    if v > 1e-4: P[:, 1] -= v * (1 - smooth(.24, .62, x)); P[:, 1] += v * .25 * np.exp(-((x - .62) / .22) ** 2)
    # the bend at N: a running mean whose width grows towards N
    s = arc(P); q = np.linspace(0, s[-1], 400); Q = at(P, s, q); sn = s[89]; r = float(_t['nr'](z)); r = min(r, .85 * (s[-1] - sn))
    if r > .004:
        w = r * np.exp(-.5 * ((q - sn) / (r * 1.1)) ** 2); k = np.linspace(-1, 1, 21); g = (1 - k * k); g /= g.sum(); t = q[:, None] + w[:, None] * k; t = np.where(t > s[-1], s[-1], np.abs(t)); Q[1:-1] = np.stack([(at(P, s, t.ravel()).reshape(400, 21, 2)[..., i] * g).sum(1) for i in (0, 1)], 1)[1:-1]
    return Q, sn


def corner(z):
    """points of the slanted side: E outer edge, F its upper end, G corner of the belly"""
    lo = float(_t['low'](z)); x1, x2 = float(_t['w1'](z)), float(_t['w2'](z)); k = (x2 - x1) / .80; X = lambda y: x1 + (y + .70) * k
    if z <= ZWL: E = np.array([_ex(z), _t['ey'](z)], float)
    elif z <= ZH0 + 1e-6: E = np.array([WR, float(wing_y(WR, z)[1])])
    else: E = np.array([XB, float(np.interp(z, [ZH0, 15.75], [.165, .10]))])
    yf = E[1] - .035 if z > ZWL else lerp(E[1] - .05, E[1] - .085, smooth(5.6, 7.4, z)); return E, np.array([min(X(yf), E[0] - .02), yf]), np.array([X(lo), lo])


def lower(z):
    """polyline from the outer edge down the side and along the belly to the middle"""
    E, F, C = corner(z); return rounded([E, F, C, (0, C[1])], [0, .09 if z < ZWL else .16, .085, 0], 9)


_cache = {}
SPLIT = {'U': -.135, 'W': -.665}      # upper and lower edge of the side bays (height)
XH = 1.045                            # hinge line of the main bay's doors


def outline(z):
    """points, arc lengths and features of the whole right half: T top, G lower edge of the glass, S foot of the canopy's frame, N foot of the
    hump, E outer edge (with a second point just behind it: E2), U and W edges of the side bay, C corner of the belly, H hinge of the bay doors, B bottom"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    if z <= ZL + 1e-9:
        A, _ = upper(z); bot = float(_t['bot'](z)); E = A[-1]; a = np.radians(np.interp(z, [0, 1.6, 4.3, 5], [50, 50, 56, 57.5])); h = E[1] - bot; b = np.interp(z, [0, 1.6, 4.3, 5], [.40, .44, .58, .62]) * h / np.sin(a) if h > 0 else 0; l = E[0] * np.interp(z, [0, 1.6, 4.3, 5], [.52, .46, .34, .30])
        P = np.concatenate([A, bez(E, E - b * np.array([np.cos(a), np.sin(a)]), (l, bot), (0, bot), 90)[1:]]); s = arc(P); e = float(s[len(A) - 1]); f = {'T': 0., 'N': e, 'E': e, 'E2': e, 'B': float(s[-1])}
    else:
        A, sn = upper(z); B = lower(z); P = np.concatenate([A, B]); s = arc(P); e = float(s[len(A) - 1]); f = {'T': 0., 'N': sn, 'E': e, 'E2': float(s[len(A)]), 'B': float(s[-1])}; s2 = f['E2']; C = corner(z)[2]
        i = np.flatnonzero((s >= s2) & (P[:, 0] > 1.0 if z < 15.8 else s >= s2)); yy = P[i, 1]
        for n, y in SPLIT.items(): f[n] = float(np.interp(-y, -yy, s[i])) if z > 6.0 else s2 + (s[-1] - s2) * .3
        f['C'] = near(P, s, C, s2); f['H'] = float(s[-1]) - XH
    f['G'] = glass_foot(P, s, z); f['S'] = sill_foot(P, s, z, f); _cache[key] = (P, s, f); return _cache[key]


# ---------------------------------------------------------------- canopy
ZG0, ZG1, ZS0, ZS1 = 2.735, 5.322, 2.56, 5.72        # front and rear end of the glass, of the frame round it
GLASS_X = {2.735: 0., 2.742: .035, 2.76: .083, 2.79: .135, 2.84: .200, 2.90: .262, 2.98: .328, 3.08: .392, 3.2: .455, 3.35: .52, 3.55: .60, 3.8: .70}       # lower edge of the glass: half width in front ...
GLASS_Y = {3.0: .842, 3.31: .865, 3.76: .905, 4.20: .953, 4.65: 1.008, 5.09: 1.07, 5.4: 1.115}                              # ... height along the side ...
GLASS_R = {4.7: .82, 4.9: .70, 5.05: .60, 5.13: .535, 5.20: .463, 5.25: .385, 5.27: .340, 5.288: .275, 5.302: .20, 5.312: .125, 5.319: .055, 5.322: 0.}         # ... half width at the back
SILL_X = {2.56: 0., 2.575: .06, 2.62: .16, 2.70: .27, 2.80: .365, 2.92: .44, 3.05: .505, 3.25: .59, 3.5: .69, 3.8: .80}
SILL_Y = {2.9: .672, 3.19: .725, 3.93: .812, 4.68: .885, 5.41: .965, 5.6: .99}
SILL_R = {5.0: .84, 5.2: .70, 5.33: .585, 5.40: .515, 5.47: .43, 5.55: .32, 5.62: .205, 5.68: .10, 5.705: .045, 5.72: 0.}
_g = [K(q) for q in (GLASS_X, GLASS_Y, GLASS_R, SILL_X, SILL_Y, SILL_R)]


def _foot(P, s, z, z0, z1, X, Y, R, k0, k1):
    """arc length of the edge at z: soft minimum of its front (or rear) end, given by the half width, and its side, given by the height"""
    if z <= z0 or z >= z1: return 0.
    m = s[-1] * .5; hx = lambda f: cross_x(P, s, float(f(z)), 0, m); i = np.flatnonzero((P[:, 1] < Y(z)) & (s < m)); k = i[0]; t = (P[k - 1, 1] - Y(z)) / (P[k - 1, 1] - P[k, 1]) if k else 0; h = float(s[k - 1] + t * (s[k] - s[k - 1])) if k else 0.
    a, w = (hx(X), k0) if z < 4.2 else (hx(R), k1); return float(G.smin(np.array(a), np.array(h), min(w, 1.2 * a))) if h > 0 else a


def glass_foot(P, s, z): return _foot(P, s, z, ZG0, ZG1, *_g[:3], .20, .20)
def sill_foot(P, s, z, f): return max(_foot(P, s, z, ZS0, ZS1, *_g[3:], .20, .20), f['G'])


# ---------------------------------------------------------------- heights, for everything that is put on to the skin
_grid = {}


def _table(up):
    if up not in _grid:
        zs = np.concatenate([np.arange(.05, ZL, .05), [ZL - 1e-4, ZL + 1e-4], np.arange(4.9, 15.75, .05)]); xs = np.linspace(0, 2.3, 116); T = []
        for z in zs:
            P, s, f = outline(z); i = s <= f['E'] + 1e-9 if up else s >= f['E2'] - 1e-9; q = P[i]; q = q if up else q[::-1]; T.append(np.interp(xs, np.maximum.accumulate(q[:, 0]), q[:, 1]))
        _grid[up] = (zs, xs, np.array(T))
    return _grid[up]


def surf_y(x, z, up=True):
    """height of the skin above or below the point (x, z) of the plan view"""
    zs, xs, T = _table(up); x, z = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(z, float)); i = np.clip(np.searchsorted(zs, z) - 1, 0, len(zs) - 2); a = np.clip((z - zs[i]) / (zs[i + 1] - zs[i]), 0, 1); u = np.clip(x / (xs[1] - xs[0]), 0, len(xs) - 1.001); j = u.astype(int); b = u - j
    return (T[i, j] * (1 - b) + T[i, j + 1] * b) * (1 - a) + (T[i + 1, j] * (1 - b) + T[i + 1, j + 1] * b) * a


if __name__ == '__main__':
    import sys, cv2
    out = sys.argv[1]; zs = [float(a) for a in sys.argv[2:]]; S = 250; n = 4; W, H = int(2.6 * S), int(2.75 * S); im = np.full((H * ((len(zs) + n - 1) // n), W * n, 3), 255, np.uint8)
    for i, z in enumerate(zs):
        ox, oy = (i % n) * W + 25, (i // n) * H + int(1.65 * S)
        for g in np.arange(0, 2.5, .1): cv2.line(im, (int(ox + g * S), oy - int(1.6 * S)), (int(ox + g * S), oy + S), (235, 235, 235) if round(g * 10) % 5 else (180, 200, 180), 1)
        for g in np.arange(-1., 1.61, .1): cv2.line(im, (ox, int(oy - g * S)), (ox + int(2.45 * S), int(oy - g * S)), (235, 235, 235) if round(g * 10) % 5 else (180, 200, 180), 1)
        P, s, f = outline(z); cv2.polylines(im, [np.round(np.stack([ox + P[:, 0] * S, oy - P[:, 1] * S], 1) * 16).astype(np.int32)], False, (30, 30, 30), 2, cv2.LINE_AA, 4)
        for k, v in f.items(): x, y = at(P, s, v); cv2.circle(im, (int(ox + x * S), int(oy - y * S)), 4, (0, 0, 220), -1); cv2.putText(im, k, (int(ox + x * S) + 5, int(oy - y * S) - 5), 0, .5, (0, 0, 220), 1, cv2.LINE_AA)
        cv2.putText(im, f'z={z}', (ox + W - 130, oy - int(1.5 * S)), 0, .6, (200, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(out, im)
