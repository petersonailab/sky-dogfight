"""F-CK-1 Ching-kuo (single seat): the shape of the airframe, measured from the user's three-view drawing and checked against photographs.

Frame while building: metres, x right, y up, z aft of the radome tip (the pitot tube reaches z = -0.6); the same axes as in the game.
The fuselage is a loft of cross-sections. Every section is the outline of a few blended primitives (forward fuselage, strake or
wing root, air duct, engine housing, keel ...), cut at the same feature lines all along the aircraft, so the mesh lines follow the shape.
"""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, d_super, d_ellipse, d_box, d_poly, smin, foil, tail_edge, put, arc, at, near, cross_x


# ---------------------------------------------------------------- tables (z: value)
NOSE_TOP = {0: -.527, .03: -.497, .12: -.445, .25: -.39, .38: -.338, .63: -.242, .89: -.151, 1.15: -.067, 1.34: -.008, 1.66: .086, 1.91: .16, 2.17: .222, 2.43: .272, 2.62: .30,
            2.95: .392, 3.3: .468, 3.7: .557, 4.05: .611, 4.4: .662, 4.8: .722, 5.1: .765, 5.3: .788, 5.45: .787, 5.7: .755, 5.93: .722, 6.22: .673, 6.52: .622, 6.75: .588, 7.14: .555, 7.5: .54, 8.4: .53, 9.2: .51,
            10.0: .47, 11.0: .43, 12.0: .38, 12.98: .30}
BELLY = {0: -.533, .03: -.548, .12: -.566, .25: -.582, .63: -.60, 1.01: -.609, 1.33: -.605, 1.65: -.60, 2.0: -.575, 2.42: -.555, 2.93: -.535, 3.7: -.522, 4.2: -.52, 5.5: -.522, 7: -.522, 8.6: -.52, 9.8: -.505,
         10.4: -.465, 10.9: -.40, 11.5: -.33, 12.2: -.265, 12.98: -.20}
HALF_W = {0: .008, .012: .03, .04: .06, .09: .105, .18: .16, .37: .239, .55: .298, .74: .346, .92: .383, 1.10: .412, 1.29: .434, 1.47: .451, 1.66: .463, 2.0: .473, 2.4: .477, 3.86: .478, 5.2: .478, 6.0: .47, 7.0: .455, 9.8: .45, 10.6: .40, 11.5: .30, 12.98: .22}
WIDE_Y = {0: -.53, .4: -.47, 1.33: -.315, 2.0: -.19, 2.62: -.10, 3.86: -.02, 5.2: 0., 7: -.02, 10: -.02, 12.98: 0.}     # height of the widest point
N_UP = {0: 2.0, 1.3: 2.05, 2.6: 2.25, 3.7: 2.5, 5.2: 2.5, 5.8: 2.35, 6.4: 2.5, 7.2: 2.9, 8.5: 3.2, 12.98: 3}
N_DN = {0: 2.0, 1.3: 2.25, 2.6: 2.6, 4: 3.2, 5.2: 4.2, 6: 5, 9: 5, 12.98: 3}

# sharp edge of the strake in front of the wing (z: x, y)
EDGE_X = {3.87: .478, 4.05: .556, 4.23: .626, 4.6: .754, 4.97: .883, 5.34: 1.012, 5.7: 1.122, 6.07: 1.251, 6.26: 1.307, 6.44: 1.358, 6.81: 1.41}
EDGE_Y = {0: -.53, .6: -.40, 1.33: -.27, 2.0: -.12, 2.62: .02, 3.3: .13, 3.87: .172, 4.23: .162, 5: .145, 5.7: .136, 6.25: .138, 6.81: .140, 10.3: .125, 10.5: .055, 11: .035, 12.98: .0}
STRAKE_UP = {3.87: .0, 4.3: .02, 5.0: .05, 5.8: .075, 6.81: .10, 7.3: .10}          # thickness of the strake above / below its edge, at the fuselage side
STRAKE_DN = {3.87: .0, 4.3: .012, 5.0: .025, 5.8: .035, 6.81: .045, 7.3: .05}
K_UP = {3.8: .03, 4.2: .07, 4.8: .13, 5.4: .20, 6.0: .24, 6.6: .22, 7.5: .20, 9.0: .18, 10.0: .16, 10.5: .10, 12.98: .06}   # fillet radii above / below the strake and the wing
K_DN = {3.8: .02, 5: .035, 7: .04, 9: .06, 10.3: .05, 12.98: .04}

# straight shoulders between the spine and the wing: upper corner at x = SH_X0, lower end (x, y) on the strake or wing
SH_X0 = {5.45: .14, 6.0: .22, 6.5: .29, 7: .34, 8.5: .42, 10.3: .42}
SH_X1 = {5.45: .55, 6.0: .82, 6.5: 1.02, 7: 1.12, 8.5: 1.14, 9.4: 1.08, 10.3: 1.0}
SH_Y1 = {5.45: .27, 6.0: .20, 6.5: .168, 7: .175, 8.0: .205, 8.5: .21, 9.3: .20, 10.3: .15}

# wing root (x = 1.41): leading and trailing edge, thickness distribution in shape_wing()
WX0, WLE0, WTE0 = 1.41, 6.81, 10.25
ZD = 7.0                 # here the front tube of the air duct ends and the duct becomes part of the body
ZSTR = 3.87              # the strake begins
ZWS, ZCR = 2.62, 5.45    # front tip of the windscreen, rear edge of the canopy
ZEND = 12.98             # end of the body, start of the nozzles

# air duct and engine housing: centre, half axes, tilt (degrees, upper end outboard), exponent
DUCT = {'x': {5.6: .812, 7.0: .806, 7.6: .785, 8.2: .74, 8.9: .66, 9.6: .56, 10.2: .48, 10.84: .437, 12.0: .428, 12.98: .425},
        'y': {5.6: -.292, 7.0: -.285, 7.6: -.255, 8.2: -.205, 8.9: -.12, 9.6: -.035, 10.2: .03, 10.84: .060, 12.0: .083, 12.98: .068},
        'a': {5.6: .333, 7.0: .338, 7.6: .345, 8.2: .36, 8.9: .392, 9.6: .425, 10.2: .449, 10.84: .452, 12.0: .441, 12.98: .418},      # along the tilted axis
        'b': {5.6: .261, 7.0: .272, 7.6: .29, 8.2: .322, 8.9: .40, 9.6: .478, 10.2: .522, 10.84: .5135, 12.0: .468, 12.98: .418},
        't': {5.6: 40., 7.0: 37., 7.6: 31., 8.2: 22., 8.9: 10., 9.6: 2., 10.2: 0., 12.98: 0.},
        'n': {5.6: 2.0, 7.0: 2.05, 8.2: 2.25, 8.9: 2.4, 9.6: 2.5, 10.2: 2.45, 10.84: 2.3, 12.0: 2.06, 12.98: 2.0}}
K_DUCT = {7.0: .012, 7.25: .05, 7.8: .11, 8.6: .18, 9.6: .16, 10.4: .12, 11.5: .07, 12.98: .035}

# shelf beside the engines that carries the tailplanes
SHELF_X = 1.105
SHELF_T = {8.6: .16, 9.0: .215, 9.31: .226, 10.08: .184, 10.84: .14, 11.6: .108, 12.3: .085, 12.98: .062, 13.4: .045}
SHELF_B = {8.6: .06, 9.0: -.03, 9.31: -.064, 10.08: -.097, 10.84: -.127, 11.6: -.108, 12.3: -.062, 12.98: -.0, 13.4: .033}

GROOVE = {4.2: 0., 4.26: .012, 4.5: .085, 4.7: .10, 10.9: .10, 11.2: .085, 11.45: .012, 11.5: 0.}        # half-buried missiles: depth
GROOVE_W = {4.2: .03, 4.3: .07, 4.55: .105, 4.8: .112, 11.0: .112, 11.35: .09, 11.5: .05}
SILL_X = {2.62: 0., 2.63: .036, 2.66: .078, 2.71: .117, 2.78: .154, 2.88: .195, 3.05: .247, 3.3: .302, 3.6: .345, 3.9: .366, 4.3: .373, 4.7: .364, 5.1: .338, 5.45: .302, 5.8: .268, 6.4: .25, 7: .25, 12.98: .2}

_t = {k: K(v) for k, v in dict(top=NOSE_TOP, bot=BELLY, a=HALF_W, yc=WIDE_Y, nu=N_UP, nd=N_DN, ex=EDGE_X, ey=EDGE_Y, su=STRAKE_UP, sd=STRAKE_DN, ku=K_UP, kd=K_DN, x0=SH_X0, x1=SH_X1, y1=SH_Y1,
                                kn=K_DUCT, st=SHELF_T, sb=SHELF_B, gd=GROOVE, gw=GROOVE_W, sx=SILL_X).items()}
_d = {k: K(v) for k, v in DUCT.items()}


# ---------------------------------------------------------------- wing
WING_T = {1.41: .158, 2.4: .118, 3.35: .082, 4.31: .048}        # greatest thickness (m) along the span
WING_Y = {1.41: .140, 4.31: .098}                               # height of the chord plane
_wt, _wy = K(WING_T), K(WING_Y)


def wing_le(x): return WLE0 + (x - WX0) * (8.50 - WLE0) / (4.31 - WX0)
def wing_te(x): return WTE0 + (x - WX0) * (9.60 - WTE0) / (4.31 - WX0)


def wing_y(x, z):
    """upper and lower surface of the wing"""
    le, te = wing_le(x), wing_te(x); f = (z - le) / (te - le); h = _wt(x) * .5 * foil(f) + .004 * tail_edge(f)
    y = _wy(x) + .006 * np.sin(np.pi * np.clip(f, 0, 1)); return y + h, y - h


# ---------------------------------------------------------------- the section at z
def section_field(z, X, Y, duct=True):
    """distance to the outline of the fuselage section at z (right half and centre)"""
    top, bot, yc = _t['top'](z), _t['bot'](z), _t['yc'](z)
    d = d_super(X, Y, 0, yc, _t['a'](z), max(top - yc, .004), max(yc - bot, .004), _t['nu'](z), _t['nd'](z))
    ey = _t['ey'](z)
    if z > 5.45:            # shoulders
        k0 = smooth(5.45, 6.6, z) * (1 - smooth(9.6, 10.6, z))
        if k0 > 0:
            x0, x1, y1 = _t['x0'](z), _t['x1'](z), _t['y1'](z); r = .14; t = top - .012 - r
            p = d_poly(X, Y, [(-.3, t), (x0 - r * .35, t), (x1 - r * .5, y1 - r * .8), (-.3, y1 - r * .8 - .2)]) - r
            d = smin(d, np.maximum(p, ey + .005 - Y) + .12 * (1 - k0), .10)
    if duct and z >= ZD:    # behind the boundary layer gap the air duct is joined to the body: a block fills the space above and inboard of it
        xd, yd = _d['x'](z), _d['y'](z)
        if z < 9: d = smin(d, d_box(X, Y, .3, xd + .10, yd - .05, _t['ey'](z) - .01), .012)
        e = d_ellipse(X, Y, xd, yd, _d['a'](z), _d['b'](z), _d['t'](z), _d['n'](z)); d = smin(d, e, _t['kn'](z))
    if z > 10.2:            # filling between the engine housings, above and below
        k0 = smooth(10.2, 10.9, z); f = d_box(X, Y, -.3, .30, _t['bot'](z), _t['top'](z), .02); d = smin(d, f + .15 * (1 - k0), .10)
    k = _t['kd'](z) + (_t['ku'](z) - _t['kd'](z)) * smooth(ey - .03, ey + .06, Y)
    if 3.87 < z <= WLE0:    # strake, a thin wedge
        ex, u, l = _t['ex'](z), _t['su'](z), _t['sd'](z); w = d_poly(X, Y, [(-.2, ey - l * 1.3), (.45, ey - l), (ex, ey), (.45, ey + u), (-.2, ey + u * 1.3)]); d = smin(d, w, k)
    elif WLE0 < z < WTE0 + .001:
        yu, yl = wing_y(WX0, z); u, l = _t['su'](z), _t['sd'](z); q = 1 - smooth(WLE0, WLE0 + 1.2, z)   # the strake runs out into the wing root
        w = d_poly(X, Y, [(-.2, yl - l * q * 1.3), (.45, yl - l * q), (WX0, yl), (WX0, yu), (.45, yu + u * q), (-.2, yu + u * q * 1.3)]); d = smin(d, w, k)
    if z > 8.6:
        s = d_box(X, Y, .3, SHELF_X, _t['sb'](z), _t['st'](z), .018); d = smin(d, s, .035 + .05 * smooth(9.0, 10.3, z))
    gd = _t['gd'](z)
    if gd > 1e-4:
        g = d_box(X, Y, -_t['gw'](z), _t['gw'](z), bot - .3, bot + gd, .03); d = np.maximum(d, -g)
    return d


def section(z, duct=True, h=.006):
    """outline of the section from the top centre to the bottom centre: dense polyline (n, 2)"""
    xmax = 1.5 if z > 3.6 else .62; ytop, ybot = max(_t['top'](z), .6 if z > 8 else -9) + .12, min(_t['bot'](z), -.62) - .08
    if z < .3: h = min(h, max(.0006, .03 * _t['a'](z)))
    if z < .3: xmax = _t['a'](z) * 1.3 + .004; ytop = _t['top'](z) + .02; ybot = _t['bot'](z) - .02
    P = G.trace(lambda X, Y: section_field(z, X, Y, duct), xmax, ybot, ytop, h)
    # the grid cuts off sharp edges: put the exact corners back
    if 3.87 < z <= WLE0:
        w = _t['ex'](z) - .45; P = put(P, [(_t['ex'](z), _t['ey'](z))], float(np.clip(3.2 * h * w / (_t['su'](z) + _t['sd'](z) + 1e-6), .012, max(.012, w * .5))))
    elif WLE0 < z < WTE0 + .001: yu, yl = wing_y(WX0, z); P = put(P, [(WX0, yu), (WX0, yl)], .012)
    return P


# ---------------------------------------------------------------- feature lines and the body mesh
KLO = {7.0: (.915, .08), 7.7: (.955, .06), 8.0: (1.0, .05), 8.4: (1.045, .045), 8.8: (1.075, .02), 9.1: (1.10, -.045), 9.31: (1.10, -.062), 10.08: (1.103, -.096), 10.84: (1.103, -.126), 11.6: (1.103, -.107), 12.3: (1.103, -.061), 12.98: (1.103, .001)}
NLO = {7.0: (.475, -.40), 7.4: (.455, -.375), 7.7: (.44, -.42), 8.0: (.43, -.45), 8.4: (.42, -.485), 8.8: (.41, -.505), 9.6: (.38, -.51), 10.4: (.30, -.47), 11.0: (.26, -.41), 12.0: (.20, -.30), 12.98: (.16, -.215)}
_g = {n: (K({z: p[0] for z, p in t.items()}), K({z: p[1] for z, p in t.items()})) for n, t in dict(klo=KLO, nlo=NLO).items()}


_cache = {}


def outline(z, duct=None):
    """outline at z with the arc lengths of its feature points: T top, S canopy sill, KU shelf edge, V strake/wing strip, E/E2 edge (upper, lower), V2, C or KL, N, G groove edge, F, B"""
    if duct is None: duct = z >= ZD
    key = (round(z, 5), duct)
    if key in _cache: return _cache[key]
    P = section(z, duct); s = arc(P); f = {'T': 0., 'B': s[-1]}; ey = _t['ey'](z)
    if z <= ZSTR + 1e-6:
        k = np.flatnonzero(P[:, 1] <= ey)[0]; t = (ey - P[k - 1, 1]) / (P[k, 1] - P[k - 1, 1]); f['E'] = f['E2'] = float(s[k - 1] + t * (s[k] - s[k - 1]))
    elif z <= WLE0: f['E'] = f['E2'] = near(P, s, (_t['ex'](z), ey))
    elif z < WTE0 + .001: yu, yl = wing_y(WX0, z); f['E'] = near(P, s, (WX0, yu)); f['E2'] = near(P, s, (WX0, yl), f['E'] + 1e-6)
    f['S'] = cross_x(P, s, _t['sx'](z), 0, f.get('E', s[-1]) * .8) if z >= ZWS else 0.
    if 'E' in f:
        L = f['E'] - f['S']; w = smooth(ZSTR, 4.8, z); xv = 1.12 if z > 9 else .784 * max(_t['ex'](z), .5)
        a = f['S'] + .75 * L; b = cross_x(P, s, xv, f['S'] + .3 * L, f['E']); f['V'] = a + (b - a) * w
        f['KU'] = f['S'] + .88 * (f['V'] - f['S'])
        if z > 8.8: f['KU'] += (near(P, s, (SHELF_X - .004, _t['st'](z)), f['S'] + .3 * L, f['V']) - f['KU']) * smooth(8.8, 9.3, z)
        f['V2'] = f['E2'] if z <= ZSTR else (cross_x(P, s, xv, f['E2'], f['E2'] + .7) if z > 4.4 else f['E2'] + .28 * max(_t['ex'](z) - _t['a'](z), 0))
    else:
        f['V'] = f['V2'] = f['E'] = f['E2'] = near(P, s, (SHELF_X, ey)); f['KU'] = near(P, s, (SHELF_X - .003, _t['st'](z) - .003), 0, f['V'])
    G = near(P, s, (_t['gw'](z), _t['bot'](z)), s[-1] * .6); f['G'] = G; f['F'] = near(P, s, (_t['gw'](z) - .003, _t['bot'](z) + _t['gd'](z) - .003), G) if _t['gd'](z) > .004 else G + (s[-1] - G) * .3
    if duct: f['C'] = near(P, s, (_g['klo'][0](z), _g['klo'][1](z)), f['V2'], f['V2'] + .6); f['N'] = near(P, s, (_g['nlo'][0](z), _g['nlo'][1](z)), f['C'] + .3, G)
    else: f['C'] = f['E2'] if z <= ZSTR else near(P, s, (_t['a'](z), ey - _t['sd'](z) * .9), f['E2'], f['E2'] + 1.2)
    _cache[key] = (P, s, f); return _cache[key]


# columns between the feature lines
UP = [('T', 'S', 6), ('S', 'KU', 13), ('KU', 'V', 3), ('V', 'E', 3)]
LO_A = [('E2', 'V2', 3), ('V2', 'C', 5), ('C', 'G', 16), ('G', 'F', 1), ('F', 'B', 2)]
LO_B = [('E2', 'V2', 3), ('V2', 'C', 3), ('C', 'N', 14), ('N', 'G', 4), ('G', 'F', 1), ('F', 'B', 2)]


def chart_v(z, f, t, upper):
    """chart coordinate across the body: distance along the outline from the strake / wing edge, upwards positive"""
    t = np.asarray(t)
    if z < WTE0 + .001: return (f['E'] - t) if upper else (f['E2'] - t)
    return (f['V'] - t + STRIP) if upper else (f['V2'] - t - STRIP)


STRIP = WX0 - SHELF_X


def loft(zs, groups, upper, duct=None): return G.loft(zs, groups, lambda z: outline(z, duct), lambda z, f, t: chart_v(z, f, t, upper))


if __name__ == '__main__':
    import sys, cv2
    out = sys.argv[1]; zs = [float(a) for a in sys.argv[2:]] or [.3, 1.33, 2.62, 3.7, 4.6, 5.3, 5.7, 6.3, 6.81, 7.0, 7.4, 8.0, 8.8, 9.6, 10.1, 10.24, 10.4, 11.0, 12.0, 12.98]
    S = 210; W, H = int(3.1 * S), int(1.75 * S); n = 4; im = np.full((H * ((len(zs) + n - 1) // n), W * n, 3), 255, np.uint8)
    for i, z in enumerate(zs):
        ox, oy = (i % n) * W + W // 2, (i // n) * H + int(.98 * S)
        for g in np.arange(-1.4, 1.41, .2): cv2.line(im, (int(ox + g * S), oy - int(.95 * S)), (int(ox + g * S), oy + int(.7 * S)), (232, 232, 232) if abs(g) > .01 else (190, 190, 190), 1)
        for g in np.arange(-.6, .95, .2): cv2.line(im, (ox - int(1.5 * S), int(oy - g * S)), (ox + int(1.5 * S), int(oy - g * S)), (232, 232, 232) if abs(g) > .01 else (190, 190, 190), 1)
        P = section(z)
        for s in (1, -1): cv2.polylines(im, [np.round(np.stack([ox + s * P[:, 0] * S, oy - P[:, 1] * S], 1) * 16).astype(np.int32)], False, (40, 40, 40), 1, cv2.LINE_AA, 4)
        if 7.0 >= z > 5.6: 
            t = np.linspace(0, 2 * np.pi, 60); a, b, c = _d['a'](z), _d['b'](z), np.radians(_d['t'](z)); u, v = a * np.cos(t), b * np.sin(t); x = _d['x'](z) + u * np.cos(c) - v * np.sin(c); y = _d['y'](z) + u * np.sin(c) + v * np.cos(c)
            for s in (1, -1): cv2.polylines(im, [np.round(np.stack([ox + s * x * S, oy - y * S], 1) * 16).astype(np.int32)], True, (200, 90, 30), 1, cv2.LINE_AA, 4)
        cv2.putText(im, f'z={z}', (ox - W // 2 + 8, oy - int(.98 * S) + 20), 0, .5, (0, 0, 200), 1, cv2.LINE_AA)
    cv2.imwrite(out, im)
