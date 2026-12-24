"""F-15EX Eagle II: the shape of the airframe. Measurements: 24 cross-sections, plan and side view of a drawing of the F-15C, the side view of an
F-15D (two seats) and photographs of the F-15EX.

Frame while building: metres, x right, y up from the reference waterline, z aft of the tip of the radome; the same axes as in the game.
The body is a loft of cross-sections. Every section is the outline of a few blended shapes: forward fuselage with canopy, the flat roof over
the intakes with the wing glove, the engine nacelles with their domes, the tail booms. In front of z = ZD the air intakes are parts of their
own (airframe.py), and so are the conformal fuel tanks along the nacelles."""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, d_super, d_box, d_poly, rounded, softened, smin, put, arc, at, near, cross_x

ZC, ZI, ZD = 5.49, 6.95, 8.68          # front edge of the movable intake cowl; of the fixed roof behind it; here the intakes have joined the body
ZW, ZT = 9.31, 15.04                   # leading and trailing edge of the wing at the body's side
ZWS, ZCR = 3.14, 7.46                  # foot of the windscreen, rear end of the canopy's fairing
ZN, ZB = 16.62, 18.10                  # end of the nacelles, end of the tail booms


# ---------------------------------------------------------------- nose: curves instead of tables
def ogive(z, L=2.9, R=.60):
    r = (R * R + L * L) / (2 * R); return np.sqrt(np.maximum(r * r - (L - np.minimum(z, L)) ** 2, 0)) - r + R


def nose_top(z): return .10 + .474 * np.maximum(z, 0) ** .715
def nose_bot(z): z = np.maximum(z, 0); g = .312 * (1 - np.exp(-(z / .79) ** 1.2)); return .10 - (g ** 4 + (.105 * np.sqrt(z)) ** 4) ** .25
def nose_w(z): z = np.maximum(z, 0); return (ogive(z) ** 4 + (.115 * np.sqrt(z)) ** 4) ** .25


_zn = np.array([0, .004, .012, .03, .06, .11, .18, .28, .42, .6, .8, 1.05, 1.3, 1.6, 1.9, 2.2, 2.5])
# ---------------------------------------------------------------- tables (z: value)
TOP = {**{float(z): float(nose_top(z)) for z in _zn}, 2.8: 1.088, 3.0: 1.137, 3.14: 1.172, 3.3: 1.287, 3.53: 1.440, 3.77: 1.583, 4.01: 1.706, 4.34: 1.843, 4.74: 1.948, 5.15: 2.0, 5.47: 2.012, 5.8: 1.995, 6.29: 1.920, 6.77: 1.800, 7.1: 1.693, 7.3: 1.622,
       7.58: 1.535, 8.07: 1.440, 8.68: 1.372, 9.4: 1.292, 10.15: 1.218, 10.83: 1.152, 11.4: 1.10, 11.96: 1.052, 12.5: .995, 13: .945}
BOT = {**{float(z): float(nose_bot(z)) for z in _zn}, 3.3: -.212, 4.4: -.216, 5.1: -.220, 5.8: -.225, 6.8: -.234, 7.6: -.234, 8.1: -.222, 8.68: -.200, 9.4: -.172, 10.15: -.157}
HALF_W = {**{float(z): float(nose_w(z)) for z in _zn}, 2.8: .605, 3.27: .622, 3.8: .636, 4.4: .643, 5.1: .640, 5.8: .625, 6.8: .615, 7.6: .580, 8.2: .545, 8.68: .50, 9.4: .44}
WIDE_Y = {0: .10, .1: .118, .34: .165, .8: .215, 1.44: .275, 2.31: .39, 3.27: .545, 3.8: .64, 4.4: .72, 5.1: .77, 5.8: .77, 6.8: .74, 7.6: .68, 9.4: .60}          # height of the widest point
N_UP = {0: 2., 2.3: 2., 2.9: 1.92, 3.27: 1.95, 3.8: 2.5, 4.4: 3.0, 5.1: 3.8, 5.8: 3.1, 6.8: 2.6, 7.6: 2.3}
N_DN = {0: 2., 2.3: 2.04, 3.3: 2.05, 4.4: 1.88, 5.1: 1.90, 5.8: 2.1, 6.8: 2.22, 7.6: 2.35, 9.4: 2.6}
VTOP = {2.8: 1.088, 3.14: 1.160, 3.4: 1.178, 3.8: 1.192, 4.4: 1.222, 5.1: 1.275, 5.8: 1.395, 6.3: 1.475, 6.8: 1.550, 7.2: 1.575}                                 # top of the fuselage without the canopy
# canopy of the two-seater: an ellipse from its sill upwards (half width, height of its middle, exponent)
CAN_W = {3.14: .02, 3.18: .135, 3.24: .215, 3.33: .290, 3.5: .372, 3.7: .425, 4.0: .468, 4.37: .497, 5.08: .513, 5.6: .513, 6.0: .503, 6.4: .478, 6.8: .435, 7.1: .385, 7.3: .335, 7.58: .25}
CAN_Y = {3.14: 1.10, 3.35: 1.13, 3.7: 1.20, 4.0: 1.265, 4.37: 1.325, 5.08: 1.415, 5.6: 1.455, 6.0: 1.47, 6.4: 1.485, 6.8: 1.49, 7.1: 1.48, 7.58: 1.42}
CAN_N = {3.14: 2., 3.5: 2.15, 4.2: 2.05, 5.5: 2.02, 7.58: 2.}
# spine behind the canopy with the air brake on it: an ellipse (half width, height of its middle, exponent)
HUMP_W = {6.95: .610, 7.58: .582, 8.1: .555, 8.68: .530, 9.4: .505, 10.15: .485, 11.2: .43, 12: .34, 12.6: .24, 13: .15}
HUMP_Y = {6.95: .93, 8.68: .93, 13: .83}
HUMP_N = {6.95: 2.3, 7.58: 2.2, 8.68: 2.0, 9.4: 1.75, 10.15: 1.6, 11.2: 1.45, 13: 1.4}

# deck: height at the foot of the spine (behind z = 13 the floor of the valley between the engines), of its outer end and where the slope to the wing begins
ROOF_F = {6.95: 1.0, 7.58: 1.012, 8.68: 1.03, 9.4: 1.042, 10.15: 1.04, 11.21: 1.018, 12.13: .966, 12.92: .920, 13.4: .888, 13.82: .855, 14.4: .812, 14.88: .780, 15.32: .756, 15.76: .725, 16.32: .665, 16.62: .635}
ROOF_O = {6.95: 1.0, 7.58: 1.010, 8.68: 1.025, 9.4: 1.038, 10.15: 1.034, 11.21: 1.005, 12.13: .930, 12.92: .885, 13.82: .838, 14.4: .796, 14.88: .752, 15.32: .718, 15.76: .672, 16.32: .605, 16.62: .575}
ROOF_X = {6.95: 1.40, 7.6: 1.42, 8.68: 1.46, 9.4: 1.47, 10.15: 1.47, 11.21: 1.40, 12.13: 1.28, 13: 1.28, 16.62: 1.30}
SHOULDER = {6.95: 2.2, 8.68: 2.6, 9.4: 2.6, 10.15: 2.3, 11.21: 1.5, 12.13: 1.25, 15.04: 1.15}                                    # exponent of the slope between them and the wing
SLAB = {6.95: .03, 7.1: .05, 7.6: .07, 8.68: .09}                                                                                # thickness of the roof in front of ZD
# wing glove, then the side of the body and of the tail boom; round leading edge of the glove: its height and the lower end of the rounding
EDGE_X = {6.95: 1.520, 7.2: 1.540, 7.6: 1.605, 8.1: 1.708, 8.68: 1.836, 9.31: 1.970, 13: 1.970, 14.2: 1.995, 14.88: 2.035, 15.04: 2.045, 15.32: 2.05, 15.76: 2.04, 16.32: 1.985, 16.62: 1.940, 17.08: 1.895, 17.57: 1.86, 18.1: 1.835}
LE_Y = {6.95: .955, 7.2: .930, 7.6: .880, 8.1: .825, 8.68: .768, 9.31: .712}
LE_LO = {6.95: .900, 7.2: .840, 7.6: .755, 8.1: .685, 8.68: .635, 9.31: .690}
UNDER = {6.95: .80, 7.6: .66, 8.68: .49, 9.4: .40, 10.15: .32, 11.21: .25, 12.13: .205, 12.92: .172, 13.82: .145, 14.88: .160, 15.32: .160, 16.32: .135, 16.62: .140}       # where the underside of glove, wing and boom meets the nacelle
# tail boom: height of its outer upper edge, its lower outer corner; ridge that carries the fin
BOOM_T = {15.04: .715, 15.32: .705, 15.76: .672, 16.32: .632, 16.62: .612, 17.08: .590, 17.57: .578, 18.1: .565}
BOOM_B = {12.92: .575, 13.4: .500, 13.82: .410, 14.3: .295, 14.88: .195, 15.32: .168, 15.76: .162, 16.32: .143, 16.62: .140, 17.08: .142, 17.57: .165, 18.1: .195}
BOOM_I = {16.62: 1.265, 17.08: 1.285, 17.57: 1.31, 18.1: 1.38}                                                                    # inner side of the boom beside the nozzle ...
BOOM_H = {16.62: .540, 16.8: .445, 17.08: .345, 17.57: .325, 18.1: .350}                                                             # ... and the height at which the slope up to the fin begins

# lower part of the engine nacelle: tunnel between the engines (half width and height of its roof), inner and outer lower corner
TUN_X = {8.68: .43, 9.4: .44, 10.15: .28, 11.2: .165, 12.1: .14, 12.9: .115, 13.8: .07, 14.9: .04, 16.62: .02}
TUN_Y = {8.68: -.115, 9.4: -.168, 10.15: -.157, 11.2: -.170, 12.1: -.170, 12.9: -.150, 13.8: -.135, 14.9: -.105, 15.4: -.075, 16.0: -.02, 16.62: .06}
NAC_I = {8.68: .690, 9.4: .625, 10.15: .560, 11.2: .515, 12.1: .455, 12.9: .415, 13.8: .400, 14.9: .405, 16.62: .42}
NAC_O = {8.68: 1.500, 9.4: 1.445, 10.15: 1.430, 11.2: 1.395, 12.1: 1.375, 12.9: 1.345, 13.8: 1.330, 16.32: 1.330, 16.62: 1.295}
NAC_B = {8.68: -.380, 9.4: -.408, 10.15: -.415, 11.2: -.415, 12.1: -.398, 12.9: -.378, 13.8: -.358, 14.9: -.330, 15.32: -.306, 15.76: -.284, 16.32: -.238, 16.62: -.205}
# round rear part and the dome over the engine: centre, half axes (sides, up, down), exponent below
CIR = {'x': {12: .69, 14.9: .690, 15.76: .697, 16.32: .700, 16.62: .700}, 'y': {12: .385, 15.76: .388, 16.62: .395}, 'a': {12: .70, 15.3: .70, 15.76: .685, 16.32: .625, 16.62: .597},
       'u': {12: .50, 12.4: .548, 12.92: .612, 13.4: .656, 13.82: .686, 14.4: .710, 15.3: .710, 15.76: .690, 16.32: .625, 16.62: .597}, 'n': {14.2: 4.6, 14.9: 4.2, 15.32: 3.4, 15.76: 2.7, 16.32: 2.1, 16.62: 2.}}

_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, w=HALF_W, yw=WIDE_Y, nu=N_UP, nd=N_DN, vt=VTOP, cw=CAN_W, cy=CAN_Y, cn=CAN_N, hw=HUMP_W, hy=HUMP_Y, hn=HUMP_N, rf=ROOF_F, ro=ROOF_O, rx=ROOF_X, sh=SHOULDER, sl=SLAB, ex=EDGE_X, ly=LE_Y, ll=LE_LO,
                                un=UNDER, bt=BOOM_T, bb=BOOM_B, bi=BOOM_I, bh=BOOM_H, tx=TUN_X, ty=TUN_Y, ni=NAC_I, no=NAC_O, nb=NAC_B).items()}
_c = {k: K(v) for k, v in CIR.items()}


# ---------------------------------------------------------------- wing (45 degrees of sweep, raked tip), 5.9 % thick at the body, 3 % at the tip
XT = 6.58
def wing_le(x): x = np.asarray(x, float); return np.where(x > 6.36, 13.71 + .46 * (1 - np.sqrt(np.clip(1 - ((x - 6.36) / .222) ** 2, 0, 1))), x + 7.34)
def wing_te(x): return np.interp(x, [1.9, 2.1, 3.96, 5.60, 5.89, 6.52, 6.58], [15.04, 15.04, 15.10, 15.40, 15.47, 14.33, 14.18])
def wing_chord(x): return np.interp(x, [1.9, 2.1, 3.96, 5.89, 6.6], [15.04, 15.04, 15.10, 15.47, 15.62]) - (np.asarray(x, float) + 7.34)          # chord of the uncut wing
def wing_tc(x): return np.interp(x, [1.97, 3.0, 4.5, 6.6], [.057, .049, .039, .030])


def wing_mid(x, z):
    """middle surface: one degree of anhedral, a little camber, the leading edge droops towards the tip"""
    x = np.asarray(x, float); f = np.clip((z - x - 7.34) / wing_chord(x), 0, 1); q = np.clip((x - 1.97) / 4.4, 0, 1); return .713 - (x - 1.97) * .0175 + .030 * (1 - .4 * q) * 4 * f * (1 - f) - .050 * q ** 1.3 * np.clip(1 - f / .30, 0, 1) ** 2


def wing_y(x, z):
    """upper and lower surface of the wing"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); c = wing_chord(x); f = np.clip((z - x - 7.34) / c, 0, 1); h = .5 * wing_tc(x) * c * G.foil(f) + .003 * G.tail_edge(f)
    e = np.clip((z - wing_le(x)) / .30, 0, 1); g = np.clip((wing_te(x) - z) / .35, 0, 1); cut = np.clip((x - 5.9) / .5, 0, 1); h = h * (1 - cut * (1 - np.sqrt(np.clip(np.minimum(e, g) * (2 - np.minimum(e, g)), 0, 1)))); m = wing_mid(x, z); return m + h, m - h


# ---------------------------------------------------------------- shapes in the plane of a section
def forward(z, X, Y):
    """forward fuselage; behind ZI only its lower part, under the roof"""
    w, yw, bot = _t['w'](z), _t['yw'](z), _t['bot'](z); return d_super(X, Y, 0, yw, w, (_t['vt'](z) if z > 2.8 else _t['top'](z)) - yw, max(yw - bot, .003), _t['nu'](z), _t['nd'](z))


def canopy_d(z, X, Y): return d_super(X, Y, 0, _t['cy'](z), _t['cw'](z), max(_t['top'](z) - _t['cy'](z), .01), .20 + .32 * smooth(3.4, 4.3, z), _t['cn'](z), 2.)
def hump(z, X, Y): y = _t['hy'](z); return d_super(X, Y, 0, y, _t['hw'](z), max((_t['vt'](z) + .05 if z < 7.0 else _t['top'](z)) - y, .02), .3, _t['hn'](z), 2.)


def deck(z):
    """right half of the deck with the glove, the root of the wing or the tail boom: upper side, edge, lower side (three polylines)"""
    xe, yf, yo, xo = [float(_t[k](z)) for k in ('ex', 'rf', 'ro', 'rx')]; yu_ = float(_t['un'](z)); xw = float(_t['no'](max(z, ZD))); top = [(-.2, yf), (min(.95, xo - .1), yf), (xo, yo)]; u = np.sin(np.linspace(0, np.pi / 2, 26)); n = float(_t['sh'](min(z, ZT)))
    if z <= ZW + 1e-9:                # glove with a round leading edge
        y0, yl = float(_t['ly'](z)), float(_t['ll'](z)); up = np.stack([xo + (xe - xo) * u, y0 + (yo - y0) * (1 - u ** n) ** (1 / n)], 1); b = max(.42 * (y0 - yl), .004); a = np.linspace(0, np.pi / 2, 9)[1:]; lo = np.stack([xe - b * (1 - np.cos(a)), y0 - (y0 - yl) * np.sin(a)], 1)
        return top, up, lo, np.array([(xw, yu_)])
    if z <= ZT:                       # here the wing begins
        a, b = [float(q) for q in wing_y(xe, z)]; up = np.stack([xo + (xe - xo) * u, a + max(yo - a, .002) * (1 - u ** n) ** (1 / n)], 1); bb = float(_t['bb'](z)); lo = np.array([(xe, min(b, a - .002))]); un = [(xe, bb)] if bb < b - .02 else []; return top, up, lo, np.array(un + [(xw, yu_)])
    bt = float(_t['bt'](z)); up = np.array([(1.62, max(bt + .035, lerp(yo, bt, .55))), (xe, bt)]); return top, up, np.array([(xe, bt - .10)]), np.array([(xe - .02, float(_t['bb'](z))), (xw, yu_)])


def lower(z):
    """lower part of the nacelle with the tunnel between the engines: closed polygon"""
    tx, ty, xi, xo, yb = [float(_t[k](z)) for k in ('tx', 'ty', 'ni', 'no', 'nb')]; return rounded([(-.2, ty), (tx, ty), (xi, yb), (xo - .012, yb), (xo, .55), (-.2, .55)], [0, .20, .22, .11, 0, 0], 7)


def circle(z, X, Y):
    x, y, a, u, n = [float(_c[k](z)) for k in 'xyaun']; b = y - float(_t['nb'](z)); up = d_super(X, Y, x, y, a, u, .30, 2., 2.); return up, d_super(X, Y, lerp(float(_t['no'](z)) - a, x, smooth(14.6, 16.3, z)), y, a, .35, b, 2., n)


def section_field(z, X, Y):
    """distance to the outline of the section at z (right half and centre)"""
    if z <= ZI + 1e-9:
        d = forward(z, X, Y); return smin(d, canopy_d(z, X, Y), .03 + .04 * smooth(3.3, 6.8, z)) if z > ZWS else d
    top, up, lo, un = deck(z); y1 = float(_t['rf'](z))
    if z < ZD: t = float(_t['sl'](z)); xw = un[-1][0]; q = np.concatenate([top, up, lo, un, [(xw, max(y1 - t, un[-1][1] + .001)), (-.2, y1 - t)]])
    elif z <= ZT: q = np.concatenate([top, up, lo, un, [(1.1, un[-1][1] - .05), (-.2, un[-1][1] - .05)]])
    else: k = float(_t['un'](z)); q = rounded(np.concatenate([top, up, lo, un, [(1.1, k - .03), (1.0, y1 - .3), (-.2, y1 - .3)]]), [0, .2, .3, .1, .055, .05, .06, 0, 0, 0, 0])
    r = d_poly(X, Y, q)
    if z < 13.0:
        h = hump(z, X, Y)
        if z < ZCR: h = smin(h, canopy_d(z, X, Y), .07)
        r = smin(np.maximum(h, y1 - .06 - Y), r, .004 + .076 * smooth(ZI, 7.4, z) - .03 * smooth(9, 12, z))
    if z < ZD + 1.0: r = smin(r, np.maximum(forward(z, X, Y), Y - y1 + .02), .002 + .03 * smooth(ZI, 7.2, z))
    if z >= ZD:
        w = smooth(14.3, 15.5, z); up, dn = circle(z, X, Y) if z > 12 else (None, None); d = d_poly(X, Y, lower(z)) if w < 1 else 0; d = lerp(d, smin(dn, d_box(X, Y, -.3, .33, float(_t['ty'](z)), .5, .03), .10), w) if w > 0 else d
        r = smin(r, d, .03 + .05 * smooth(ZD, 9.4, z))
        if up is not None: r = smin(r, up, .05)
        if z > 12.7: e = float(rib(z)); r = smin(r, d_box(X, Y, -.3, .085, .3, e, .035), .04)
    return r


rib = K({12.7: .90, 12.92: .935, 13.4: .925, 13.82: .905, 14.4: .872, 14.88: .845, 15.32: .82, 15.76: .785, 16.32: .72, 16.62: .69})          # fairing on the centre line between the engines


def boom(z):
    """section of the tail boom beside the nozzle: closed outline from the inner side over the ridge with the fin to the outer side and back below"""
    xe, bt, bb, xi, yi = [float(_t[k](z)) for k in ('ex', 'bt', 'bb', 'bi', 'bh')]; w = smooth(ZN, 17.1, z); m = lerp(1.62, lerp(xi, xe, .62) - .02, w); t = bt + lerp(.036, .055, w); return softened([(xi, yi), (m, t), (m + .12, t - .004), (xe, bt - .02 * w), (xe - .015, bb), (xi + .03, bb)], [.05, .05, .05, .06, .05, .05], 5)


_cache = {}


def section(z, h=.007):
    """outline of the section from the top centre to the bottom centre: dense polyline (n, 2)"""
    top, bot = float(_t['top'](z)), float(_t['bot'](z))
    if z <= ZI + 1e-9: w = float(_t['w'](z)); h = min(h, max(.0006, .03 * w)); return G.trace(lambda X, Y: section_field(z, X, Y), w + 6 * h, bot - 6 * h, top + 6 * h, h)
    xm = float(_t['ex'](z)); P = G.trace(lambda X, Y: section_field(z, X, Y), xm + .05, min(bot, float(_t['nb'](z)) if z >= ZD else 9) - .06, max(top, 1.12) + .06, h)
    if ZW < z <= ZT: P = put(P, [tuple(deck(z)[1][-1]), tuple(deck(z)[2][0])], .012)
    return P


def outline(z):
    """outline at z with the arc lengths of its feature points: T top, G lower edge of the glass, S foot of the canopy, H foot of the spine on the deck
    (behind z = 13: valley beside the centre fairing), P outer end of the deck, E edge (glove, wing root, boom; in front: widest point), E2 lower end of the
    wing root, C crease between the underside and the nacelle, N lowest point of the nacelle's outer corner, R beginning of the tunnel, B bottom; in front of ZD
    also Q, R under the roof and W, the widest point of the fuselage"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    P = section(z); s = arc(P); f = {'T': 0., 'B': float(s[-1])}; f['G'] = glass_foot(P, s, z)
    if z <= ZI + 1e-9:
        f['E'] = f['E2'] = f['W'] = float(s[np.argmax(P[:, 0])]); f['S'] = cross_x(P, s, float(_sill(z)), 0, f['E'] * .95) if z > ZWS else 0.; f['H'] = f['S'] + (f['E'] - f['S']) * .30
    else:
        xe = float(_t['ex'](z))
        if z <= ZW + 1e-9: f['E'] = near(P, s, (xe, _t['ly'](z))); f['E2'] = f['E']
        elif z <= ZT: f['E'] = near(P, s, deck(z)[1][-1]); f['E2'] = near(P, s, deck(z)[2][0], f['E'] + 1e-6)
        else: f['E'] = f['E2'] = near(P, s, (xe, _t['bt'](z)))
        f['H'] = cross_x(P, s, float(_hf(z)), 0, f['E']); f['P'] = cross_x(P, s, float(_t['rx'](z)) + .02, f['H'], f['E'])
        if z >= ZD:
            yu_, xo, yb = [float(_t[k](z)) for k in ('un', 'no', 'nb')]; f['C'] = near(P, s, (xo + .01, yu_ - .03), f['E2']); i = np.flatnonzero(s > f['C']); f['N'] = near(P, s, (lerp(xo, 1.05, .4), yb), f['C']); f['R'] = near(P, s, (float(_t['ni'](z)) + .05, yb), f['N'])
        else:
            y1 = float(_t['rf'](z) - _t['sl'](z)); xw = float(_t['no'](ZD)); f['C'] = near(P, s, (xw, _t['un'](z)), f['E2']); f['Q'] = cross_x(P, s, .86, f['C'] + .02, s[-1]); j = np.flatnonzero((s >= f['Q']) & (P[:, 1] < y1 - .012)); f['R'] = float(s[j[0]]); f['W'] = near(P, s, (_t['w'](z), _t['yw'](z)), f['R'])
    _cache[key] = (P, s, f); return _cache[key]


FOOT = {6.95: .612, 7.58: .60, 8.1: .585, 8.68: .565, 9.4: .54, 10.15: .52, 11.2: .47, 12: .38, 12.6: .28, 13: .17, 13.4: .125, 16.62: .12}
SILL = {3.14: 0., 3.15: .06, 3.18: .15, 3.24: .235, 3.33: .312, 3.5: .395, 3.7: .447, 4.0: .488, 4.37: .512, 5.08: .520, 5.8: .513, 6.4: .505, 6.95: .49, 7.46: .45}      # line at the foot of canopy and windscreen in the plan view
GLASS_X = {3.206: 0., 3.21: .035, 3.22: .080, 3.24: .130, 3.27: .180, 3.31: .230, 3.36: .275, 3.43: .322, 3.51: .362}        # lower edge of the glass: half width in front ...
GLASS_Y = {3.43: 1.150, 3.51: 1.140, 3.7: 1.150, 4.2: 1.190, 4.83: 1.258, 5.3: 1.318, 5.8: 1.392, 6.29: 1.455, 6.85: 1.553}               # ... height along the side ...
GLASS_R = {6.85: .420, 6.95: .388, 7.07: .335, 7.14: .285, 7.19: .226, 7.225: .163, 7.243: .10, 7.253: .05, 7.26: 0.}            # ... half width at the back
_hf, _sill, _gx, _gy, _gr = K(FOOT), K(SILL), K(GLASS_X), K(GLASS_Y), K(GLASS_R)
ZG0, ZG1 = 3.206, 7.26


def glass_foot(P, s, z):
    if z <= ZG0 or z >= ZG1: return 0.
    m = s[-1] * .5
    if z < 3.51: a = cross_x(P, s, float(_gx(z)), 0, m)
    if z >= 3.43: i = np.flatnonzero((P[:, 1] < _gy(z)) & (s < m)); k = i[0]; t = (P[k - 1, 1] - _gy(z)) / (P[k - 1, 1] - P[k, 1]); b = float(s[k - 1] + t * (s[k] - s[k - 1]))
    if z < 3.43: return a
    if z < 3.51: w = (z - 3.43) / .08; return a * (1 - w) + b * w
    if z <= 6.85: return b
    w = smooth(6.85, 6.97, z); return b * (1 - w) + cross_x(P, s, float(_gr(z)), 0, m) * w


# ---------------------------------------------------------------- conformal fuel tank along the nacelle: outer side, lower edge, inner lower edge
TANK_X = {7.0: 1.532, 7.12: 1.578, 7.3: 1.630, 7.6: 1.706, 8.1: 1.828, 8.68: 1.932, 9.4: 2.030, 10.2: 2.078, 11.2: 2.070, 12.1: 2.045, 13: 2.020, 14: 2.000, 15: 1.985, 15.8: 1.965, 16.4: 1.925, 16.75: 1.89}
TANK_B = {7.0: -.180, 7.3: -.240, 7.6: -.295, 8.1: -.358, 8.68: -.405, 9.4: -.448, 10.2: -.465, 11.2: -.466, 12.1: -.466, 13: -.458, 13.8: -.428, 14.4: -.380, 14.9: -.330, 15.4: -.262, 15.8: -.190, 16.1: -.120, 16.4: -.030, 16.6: .055, 16.75: .125}
TANK_I = {7.0: 1.46, 7.6: 1.42, 8.68: 1.385, 9.4: 1.35, 11.2: 1.32, 13: 1.285, 15: 1.27, 16.4: 1.30, 16.75: 1.33}
_k = {k: K(v) for k, v in dict(x=TANK_X, b=TANK_B, i=TANK_I).items()}
ZK0, ZK1 = 7.0, 16.75          # ends


def tank_top(z):
    """the tank's upper edge lies under the glove, the wing or the boom"""
    x = float(_k['x'](z)); return float(np.interp(z, [7.0, 7.6, 8.1, 8.68, 9.31], [.925, .800, .725, .668, .690])) if z < ZW else float(wing_y(x, z)[1]) + .004 if z < 14.3 else lerp(float(wing_y(x, 14.3)[1]) + .004, .24, smooth(14.3, 15.7, z))


def tank(z):
    """section of the tank from the upper inner edge round the outside to the lower inner edge; z: the station, see tank_z"""
    x, b, i = [float(_k[k](z)) for k in 'xbi']; t = tank_top(z); h = t - b
    if z > 13.9:          # the inner edge follows the round engine bay
        P, s, f = outline(min(z, ZN)); k = np.flatnonzero((s > f['C']) & (P[:, 1] < b + .03)); i = min(i, float(P[k[0], 0]) - .02) if len(k) else i
    return softened([(min(i + .10, x - .10), t), (x - .045, t), (x, lerp(b, t, .60)), (x - .030, b), (i, b + .030), (i, b + .10)], [0, .045, .30 * h, min(.30, h * .40), .02, 0], [0, 4, 5, 9, 2, 0])


def tank_z(z, y):
    """the front edge of the tank leans back like the lips of the intake: how far aft of the station z a point at the height y lies"""
    t, b = tank_top(z), float(_k['b'](z)); return z + .72 * np.clip((t - np.asarray(y)) / (t - b), 0, 1) * (1 - smooth(7.0, 9.4, z))


# ---------------------------------------------------------------- measured points of the drawing (x, y), for the picture below
REF = {.34: [(0, .32), (.15, .17), (0, .02)], 1.44: [(0, .71), (.46, .32), (0, -.18)], 2.31: [(0, .97), (.57, .25), (.57, .5), (0, -.21)], 3.27: [(0, 1.24), (.27, 1.14), (.47, .97), (.57, .82), (.62, .62), (.62, .47), (.57, .22), (.47, .04), (.27, -.13), (0, -.21)],
       4.37: [(.17, 1.82), (.37, 1.64), (.47, 1.52), (.50, 1.37), (.49, 1.14), (.57, 1.07), (.63, .92), (.69, .77), (.67, .67), (.64, .47), (.52, .22), (.42, .05), (.27, -.08), (0, -.19)],
       5.08: [(.50, 1.47), (.46, 1.30), (.46, 1.22), (.57, 1.17), (.63, 1.02), (.64, .77), (.62, .52), (.55, .32), (.47, .10), (.37, -.01), (.22, -.15), (0, -.23)], 5.81: [(.42, 1.34), (.51, 1.24), (.61, 1.12), (.62, .77), (.60, .47), (.54, .24), (.44, .04), (.26, -.11), (0, -.20)],
       6.77: [(.44, 1.39), (.56, 1.22), (.61, 1.07), (.62, .57), (.58, .37), (.53, .12), (.44, -.03), (.31, -.13), (.16, -.20), (0, -.25)], 7.58: [(0, 1.51), (.31, 1.45), (.43, 1.33), (.50, 1.22), (.56, 1.07), (.58, .80), (.58, .45), (.52, .20), (.46, 0), (.36, -.10), (.20, -.20)],
       8.68: [(0, 1.38), (.17, 1.36), (.32, 1.27), (.44, 1.17), (.5, 1.0), (1.5, 1.0), (1.67, .97), (1.85, .90), (1.87, .62), (1.5, .47), (1.5, -.3), (1.4, -.38), (.72, -.38), (.62, -.23), (.56, -.13), (.44, -.10), (.31, -.18), (.06, -.20)],
       9.40: [(0, 1.27), (.27, 1.17), (.37, 1.07), (.47, 1.05), (1.57, 1.05), (1.67, 1.01), (1.82, .89), (1.97, .77), (1.97, .63), (1.87, .57), (1.67, .5), (1.47, .4), (1.43, -.28), (1.17, -.41), (.65, -.41), (.52, -.25), (.47, -.17), (0, -.17)],
       10.15: [(0, 1.22), (.17, 1.12), (.47, 1.09), (.55, 1.04), (1.52, 1.04), (1.67, 1.02), (1.92, .94), (1.97, .87), (1.97, .59), (1.57, .42), (1.44, .32), (1.43, -.28), (1.17, -.41), (.62, -.41), (.47, -.33), (.37, -.2), (.27, -.16), (0, -.15)],
       11.21: [(.12, 1.02), (1.47, 1.02), (1.67, .95), (1.97, .89), (1.97, .58), (1.39, .2), (1.07, -.42), (.62, -.42), (.47, -.38), (.37, -.33), (.17, -.18), (0, -.18)], 12.13: [(0, 1.02), (.07, .97), (1.07, .97), (1.07, .91), (2.07, .91), (1.97, .59), (1.38, .2), (1.38, -.3), (.47, -.4), (.37, -.33), (.17, -.2), (0, -.18)],
       12.92: [(0, .94), (.12, .87), (.27, .92), (.47, .95), (.57, .99), (.77, 1.0), (.97, .97), (1.07, .94), (1.12, .90), (1.27, .88), (1.97, .88), (1.97, .59), (1.72, .44), (1.57, .32), (1.42, .24), (1.34, .17), (1.32, -.23), (1.27, -.33), (.37, -.31), (.22, -.2), (.12, -.15)],
       13.82: [(.14, .87), (.27, .93), (.42, 1.01), (.57, 1.02), (.72, 1.07), (.87, 1.04), (.97, 1.0), (1.07, .95), (1.17, .88), (1.37, .84), (1.57, .82), (1.97, .82), (1.97, .52), (1.87, .39), (1.67, .32), (1.47, .22), (1.35, .14), (1.33, -.2), (1.17, -.36), (.42, -.36), (.32, -.28), (.17, -.18), (.07, -.15)],
       14.88: [(0, .77), (.17, .89), (.27, .97), (.42, 1.05), (.57, 1.10), (.72, 1.10), (.87, 1.06), (.97, 1.04), (1.07, .98), (1.17, .89), (1.27, .81), (1.37, .76), (1.47, .73), (2.07, .72), (2.02, .47), (2.0, .24), (1.37, .17), (1.32, .07), (1.32, -.18), (1.27, -.25), (1.07, -.33), (.42, -.33), (.27, -.25), (.07, -.11)],
       15.32: [(.13, .82), (.23, .92), (.33, 1.0), (.48, 1.07), (.58, 1.09), (.73, 1.09), (.88, 1.07), (1.03, 1.02), (1.18, .93), (1.28, .83), (1.38, .74), (1.48, .71), (2.08, .71), (2.08, .17), (.88, -.3), (.43, -.3)], 15.76: [(.08, .74), (.18, .89), (.33, 1.01), (.48, 1.08), (.68, 1.09), (.88, 1.07), (1.03, 1.01), (1.18, .89), (1.28, .76), (1.38, .67), (1.48, .645), (2.08, .645), (2.06, .17), (.7, -.29)],
       16.32: [(.71, 1.0), (.09, .38), (.71, -.24), (2.0, .56), (2.0, .14)], 16.6: [(.645, 1.01), (.645, -.185), (1.87, .53), (1.87, .18)], 17.08: [(1.87, .4), (1.87, .13), (1.67, .67), (1.37, .44), (1.29, .32)], 17.57: [(1.82, .4), (1.82, .18), (1.68, .68), (1.38, .41), (1.28, .31)], 18.07: [(1.38, .3), (1.83, .3), (1.71, .63), (1.6, .18)]}
REFT = {8.68: [(1.94, .5), (1.94, 0), (1.90, -.18), (1.82, -.33), (1.67, -.38)], 9.40: [(1.97, .57), (2.05, .42), (2.05, .02), (2.0, -.18), (1.97, -.26), (1.77, -.43), (1.62, -.45)], 10.15: [(2.07, .42), (2.12, .07), (2.04, -.18), (1.97, -.33), (1.87, -.40)], 11.21: [(1.97, .52), (2.02, .37), (2.07, .17), (2.07, -.03), (2.02, -.18), (1.94, -.33), (1.82, -.43), (1.67, -.43), (1.42, -.36)],
        12.13: [(1.97, .52), (1.97, .17), (1.94, -.03), (1.92, -.18), (1.87, -.33), (1.72, -.43), (1.57, -.48)], 12.92: [(2.0, .5), (2.0, -.18), (1.87, -.33), (1.72, -.45)], 13.82: [(2.0, .4), (2.0, -.18), (1.62, -.42)], 14.88: [(1.95, .17), (1.93, -.23), (1.82, -.28), (1.67, -.32), (1.32, -.27)], 15.32: [(2.0, -.13), (1.88, -.22)], 15.76: [(1.88, -.22), (1.28, -.16)], 7.58: [(1.675, .82), (1.675, 0)]}

if __name__ == '__main__':
    import sys, cv2
    out = sys.argv[1]; n = int(sys.argv[2]); zs = [float(a) for a in sys.argv[3:]] or sorted(REF); S = 250; W, H = int(2.35 * S), int(2.75 * S); im = np.full((H * ((len(zs) + n - 1) // n), W * n, 3), 255, np.uint8)
    pt = lambda ox, oy, q: np.round(np.stack([ox + np.asarray(q)[:, 0] * S, oy - np.asarray(q)[:, 1] * S], 1) * 16).astype(np.int32)
    for i, z in enumerate(zs):
        ox, oy = (i % n) * W + 24, (i // n) * H + int(2.12 * S)
        for g in np.arange(0, 2.25, .1): cv2.line(im, (int(ox + g * S), oy - int(2.05 * S)), (int(ox + g * S), oy + int(.55 * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        for g in np.arange(-.5, 2.05, .1): cv2.line(im, (ox, int(oy - g * S)), (ox + int(2.2 * S), int(oy - g * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        if z <= ZN: P, s, f = outline(z); cv2.polylines(im, [pt(ox, oy, P)], False, (30, 30, 30), 2, cv2.LINE_AA, 4)
        else: f = {}; q = boom(z); cv2.polylines(im, [pt(ox, oy, q)], True, (30, 30, 30), 2, cv2.LINE_AA, 4)
        if ZK0 + .1 < z < ZK1: cv2.polylines(im, [pt(ox, oy, tank(z))], False, (40, 140, 40), 2, cv2.LINE_AA, 4)
        for T, c in ((REF, (230, 120, 30)), (REFT, (200, 60, 200))):
            for k, q in T.items():
                if abs(k - z) < .03: [cv2.circle(im, tuple(int(v) for v in p), 4 * 16, c, -1, cv2.LINE_AA, 4) for p in pt(ox, oy, q)]
        for k, v in f.items(): x, y = at(P, s, v); cv2.circle(im, (int(ox + x * S), int(oy - y * S)), 3, (0, 0, 220), -1); cv2.putText(im, k, (int(ox + x * S) + 4, int(oy - y * S) - 4), 0, .45, (0, 0, 220), 1, cv2.LINE_AA)
        cv2.putText(im, f'z={z}', (ox + W - 130, oy - int(1.9 * S)), 0, .6, (200, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(out, im)
