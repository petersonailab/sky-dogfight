"""Su-27: the shape of the airframe. Plan, side and front view come from two drawings of the Su-27; a picture taken from below, whose camera was worked
out from known points, decided where they and a third one (Su-35, flatter engine bays) disagree. The spacing of the engines comes from two photographs.

Frame while building: metres, x right, y up, z aft of the tip of the radome (y = 0 at the tip); published length 21.94 m without the probe, span 14.70 m.
In front of z = ZD the air intakes are parts of their own (airframe.py); the body there is the fuselage with its sharp-edged strakes. Behind it the sections
hold everything: the hump on the back, the deck with the roots of the wings, the engine bays under it with the tunnel between them, the fairings beside them
that turn into the tail booms, and the spine that goes on as the sting between the nozzles."""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, d_super, d_box, d_poly, d_ellipse, rounded, softened, smin, put, arc, at, near, cross_x

ZWS, ZG0, ZG1 = 3.41, 3.43, 6.44                 # foot of the windscreen, glass
ZGR, ZCE = 6.20, 7.28                            # where the lower edge of the glass leaves the side and bends over the back, end of the canopy
ZC = 5.6                                         # here the paint charts of the nose end
ZD = 10.611                               # here the intakes have joined the body (a row of the wing's grid)
XR, ZW, ZT = 2.20, 10.544, 15.7125               # root of the wing with its leading and trailing edge
ZH = 14.729                                      # hinge line of the flaperon at the root
ZN, ZE = 18.75, 21.94                            # end of engine bays and booms, tip of the sting
NOZ = np.array([1.175, .065])                    # centre of the right nozzle

# ---------------------------------------------------------------- forward fuselage: top line with canopy and hump, bottom line, half width of the round body, height of its widest point (further aft: of the strake's edge)
TOP = {0: .004, .004: .013, .012: .022, .03: .036, .06: .057, .1: .085, .2: .155, .3: .222, .45: .317, .77: .476, 1.08: .613, 1.40: .735, 1.72: .828, 2.04: .904, 2.46: .990, 2.67: 1.035, 3.0: 1.130, 3.2: 1.194, 3.41: 1.262,
       3.6: 1.376, 3.94: 1.580, 4.26: 1.765, 4.42: 1.838, 4.58: 1.888, 4.89: 1.938, 5.10: 1.948, 5.53: 1.922, 5.85: 1.882, 6.16: 1.830, 6.48: 1.765, 6.80: 1.693, 7.05: 1.642, 7.28: 1.622, 7.54: 1.617, 8.07: 1.607, 8.70: 1.585, 9.34: 1.545, 9.97: 1.490,
       10.61: 1.420, 11.3: 1.320, 12.0: 1.205, 12.5: 1.115, 13.0: 1.022, 13.47: .945, 14.1: .860, 14.6: .815, 15.4: .775, 16.2: .738, 17.0: .700, 18.0: .660, 18.75: .640, 19.5: .628, 20.2: .620, 20.8: .605, 21.2: .580, 21.45: .550, 21.6: .520, 21.75: .470, 21.88: .405, 21.94: .374}
BOT = {0: -.004, .004: -.010, .012: -.016, .03: -.024, .06: -.033, .1: -.044, .2: -.066, .3: -.084, .45: -.108, .77: -.166, 1.08: -.212, 1.40: -.243, 1.72: -.260, 2.04: -.264, 2.46: -.250, 2.67: -.238, 3.3: -.190, 3.94: -.125, 4.58: -.062, 5.21: 0., 5.85: .058, 6.48: .105, 7.12: .140, 7.75: .158,
       9.0: .165, 10.6: .165, 12: .160, 14: .150, 16: .125, 17: .105, 18: .085, 18.75: .072, 19.5: .064, 20.2: .066, 20.8: .082, 21.2: .112, 21.45: .150, 21.6: .188, 21.75: .245, 21.88: .325, 21.94: .366}
HALF_W = {0: .004, .004: .011, .012: .019, .03: .030, .06: .044, .1: .063, .2: .110, .3: .152, .45: .212, .77: .322, 1.08: .407, 1.40: .475, 1.72: .530, 2.04: .575, 2.46: .620, 2.67: .634, 3.0: .650, 3.41: .662, 4.0: .672, 4.6: .682, 5.5: .705, 6.4: .732, 7.28: .752, 8.0: .762, 9.0: .775, 10.0: .780, 10.62: .775,
          11.3: .765, 12.1: .735, 12.8: .650, 13.5: .530, 14.1: .430, 14.6: .385, 15.5: .350, 17: .335, 18.75: .335, 20: .345}
WIDE_Y = {0: 0., .1: .020, .3: .069, .45: .105, .77: .155, 1.08: .200, 1.40: .246, 2.04: .320, 2.67: .400, 3.0: .440, 3.41: .480, 4.0: .492, 5.27: .470, 6.4: .448, 7.4: .425, 8.0: .420, 8.6: .432, 9.2: .465, 10.07: .562, 10.4: .618, 10.62: .618}
DECK_T = {2.67: 1.035, 3.0: 1.130, 3.41: 1.262, 4.0: 1.345, 4.6: 1.415, 5.5: 1.520, 6.43: 1.600, 7.05: 1.620, 7.28: 1.622}          # top of the fuselage without the canopy
N_UP = {0: 2., 2.67: 2., 3.41: 2.2, 4.6: 2.55, 6.4: 2.9, 7.3: 3.3, 8.0: 3.5, 10.0: 3.2, 11.3: 2.8, 12.5: 2.3, 14.1: 2.}
N_DN = {0: 2., 2.67: 2., 3.41: 2.05, 4.6: 2.2, 6.0: 2.6, 7.75: 3.4, 10.6: 4.}
# canopy (half width, height of its middle, exponent), its foot in the plan view
CAN_W = {3.41: .02, 3.413: .065, 3.42: .115, 3.432: .167, 3.45: .220, 3.48: .275, 3.52: .323, 3.58: .366, 3.68: .405, 3.82: .432, 4.05: .449, 4.6: .456, 5.1: .458, 5.6: .452, 6.0: .438, 6.44: .405, 6.8: .345, 7.05: .280, 7.2: .200, 7.28: .10}
CAN_Y = {3.41: 1.16, 3.6: 1.10, 4.0: 1.13, 4.6: 1.21, 5.1: 1.28, 5.6: 1.355, 6.0: 1.415, 6.44: 1.475, 7.28: 1.55}
CAN_N = {3.41: 2., 3.7: 2.1, 4.4: 2.12, 5.5: 2.1, 7.28: 2.}
# ---------------------------------------------------------------- strakes and deck: the edge, the height of the upper side at x = .6 and how it bends down to the edge, the slope below
EDGE_X = {3.30: .662, 3.5: .694, 4.0: .748, 4.6: .810, 5.27: .889, 6.22: 1.050, 7.0: 1.175, 7.75: 1.305, 8.2: 1.395, 8.54: 1.490, 8.91: 1.605, 9.3: 1.745, 9.7: 1.893, 10.07: 2.030, 10.2: 2.040, 10.40: 2.043}
DECK_Y = {3.3: .60, 5.0: .625, 6.5: .665, 8.0: .730, 9.0: .815, 10.07: .895, 10.62: .915, 11.5: .915, 12.5: .895, 13.5: .855, 14.4: .800, 15.2: .745, 16.0: .690, 17.0: .600, 18.0: .500, 18.75: .420}
DECK_N = {3.3: 1.0, 6.5: 1.12, 8.0: 1.2, 9.0: 1.5, 10.07: 2.1, 10.62: 2.4, 11.5: 2.0, 12.5: 1.7, 15.7: 1.6}
SLOPE = {3.3: .75, 4.0: .62, 5.0: .48, 6.0: .37, 7.0: .28, 8.0: .20, 8.8: .15, 9.6: .15, 10.62: .19}
UNDER = {8.0: .30, 9.0: .315, 10.0: .330, 10.62: .335, 12: .320, 13: .270, 14: .190, 15: .110, 16: .070, 17: .050, 18.75: .060}          # height of the underside where it meets the engine bay
HOLLOW = {3.3: .02, 4.0: .10, 5.0: .18, 6.0: .24, 8.0: .34, 10.0: .42, 12.0: .40, 14.0: .28, 14.6: .20}          # size of the hollow between hump and deck
# ---------------------------------------------------------------- engine bay: a leaning box in front (four corners: upper and lower end of the inner and the outer wall), round at the engine
BOX = dict(xi=K({8.6: .600, 10.62: .600, 12.5: .585, 14.6: .555, 16: .54}), xl=K({8.6: .795, 10.62: .800, 11.5: .790, 12.5: .750, 13.5: .700, 14.6: .640, 16: .60}), xo=K({8.6: 1.420, 10.62: 1.425, 11.5: 1.445, 12.5: 1.500, 13.5: 1.590, 14.6: 1.690, 16: 1.75}),
           xm=K({8.6: 1.560, 10.62: 1.562, 11.5: 1.570, 12.5: 1.600, 13.5: 1.650, 14.6: 1.710, 16: 1.75}), yb=K({10.2: -.700, 10.4: -.745, 10.62: -.770, 11.2: -.778, 12.2: -.762, 13.0: -.732, 14.0: -.692, 14.8: -.664, 15.4: -.650, 16.2: -.635, 17.0: -.620, 17.9: -.592, 18.75: -.553}),
           r=K({10.2: .16, 10.62: .17, 12: .22, 13.5: .36, 15: .52, 16: .60}))
CIR = dict(x=K({13: 1.13, 14.6: 1.150, 16: 1.168, 17: 1.175}), y=K({13: .06, 18.75: .065}), a=K({13: .60, 14.6: .610, 15.5: .622, 16.2: .630, 17: .630, 18: .625, 18.75: .616}), u=K({13: .62, 14.0: .690, 14.8: .720, 15.5: .728, 16.2: .718, 17: .690, 18: .650, 18.75: .618}))
# ---------------------------------------------------------------- fairing of the main wheels under the root of the wing, which goes on as the tail boom: centre, half width, height above and below, exponent
FAIR = dict(x=K({9.55: 1.58, 10.0: 1.63, 10.62: 1.70, 11.5: 1.745, 12.2: 1.775, 13: 1.845, 14: 1.935, 15: 2.000, 15.71: 2.022, 16.3: 2.045, 18.75: 2.050}), a=K({9.55: .10, 10.0: .145, 10.62: .205, 11.5: .260, 12.2: .285, 13: .295, 14: .265, 15: .205, 15.71: .178, 16.3: .200, 18.0: .193, 18.75: .185}),
            y=K({9.55: .50, 10.62: .45, 13: .40, 15: .34, 16: .32, 18.75: .28}), b=K({9.55: .455, 9.8: .400, 10.2: .315, 10.62: .240, 11.3: .150, 12.2: .080, 13.5: .030, 14.7: -.005, 15.85: -.040, 17.9: -.050, 18.4: -.030, 18.75: -.005}),
            t=K({14.0: .55, 14.7: .640, 15.2: .690, 15.72: .690, 16.2: .665, 17: .615, 18: .545, 18.75: .485}), n=K({9.55: 2., 13: 2.1, 15: 2.7, 16: 3.4, 18.75: 3.6}))
# ---------------------------------------------------------------- the sting: barrel and the flat shelves beside it (half width, heights, exponent)
SHELF_X = {14.2: .50, 16.0: .56, 18.2: .57, 18.75: .565, 19.4: .535, 20.0: .495, 20.6: .445, 20.95: .40, 21.05: .36}
SHELF_T = {14.2: .70, 15: .62, 16: .53, 17: .46, 18: .415, 18.75: .395, 20.0: .385, 21.05: .375}
BAR_W = {13.2: .34, 14.0: .33, 15.5: .335, 17: .350, 18.75: .365, 20.0: .372, 20.8: .372, 21.2: .352, 21.45: .312, 21.6: .268, 21.75: .190, 21.88: .085, 21.94: .006}
_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, w=HALF_W, yw=WIDE_Y, vt=DECK_T, nu=N_UP, nd=N_DN, cw=CAN_W, cy=CAN_Y, cn=CAN_N, ex=EDGE_X, dy=DECK_Y, dn=DECK_N, sl=SLOPE, un=UNDER, hx=SHELF_X, ht=SHELF_T, bw=BAR_W, ku=HOLLOW).items()}


# ---------------------------------------------------------------- wing: 42 degrees of sweep, flat, tip with a launch rail
XT = 7.32
def wing_le(x): return 10.40 + (np.asarray(x, float) - 2.04) * .900
def wing_te(x): return 15.72 + (np.asarray(x, float) - 2.23) * .2500
def wing_tc(x): return np.interp(x, [2.2, 3.0, 4.5, 6.0, 7.4], [.0600, .0545, .0455, .0400, .0385])
def wing_mid(x, f):
    """middle of the wing's section: the underside is flat, the leading edge droops a little"""
    x = np.asarray(x, float); k = np.clip((x - 2.2) / 5.1, 0, 1); return lerp(.648, .516, k ** .85) + .016 * 4 * f * (1 - f) * (1 - .4 * k) - (.030 + .015 * k) * np.clip(1 - f / .28, 0, 1) ** 2 - .030 * (1 - .5 * k) * f ** 2


def wing_y(x, z):
    """upper and lower surface of the wing"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); le, te = wing_le(x), wing_te(x); c = te - le; f = np.clip((z - le) / c, 0, 1); h = .5 * wing_tc(x) * c * G.foil(f) + .0035 * G.tail_edge(f); m = wing_mid(x, f); return m + h, m - h


# ---------------------------------------------------------------- shapes in the plane of a section
def edge(z):
    """the outer edge: strake, root of the wing, side of the boom: x, upper and lower height"""
    if z <= 10.40: y = float(_t['yw'](z)); return float(_t['ex'](z)), y, y
    if z <= ZW: x = 2.04 + (z - 10.40) / .9; u, l = wing_y(x, z); return x, float(u), float(l)
    if z <= ZT: u, l = wing_y(XR, z); return XR, float(u), float(max(l, min(u - .004, l)))
    return None, None, None


def core(z, X, Y):
    """round nose, further aft the body between the strakes with the hump on its back"""
    yw, w = float(_t['yw'](z)), float(_t['w'](z)); top = float(_t['vt'](z)) if 2.67 < z < ZCE else float(_t['top'](z)) - .25 * float(smooth(13.2, 14.6, z)); bot = float(_t['bot'](z)); return d_super(X, Y, 0, yw, w, max(top - yw, .003), max(yw - bot, .003), float(_t['nu'](z)), float(_t['nd'](z)))


def canopy_d(z, X, Y): y = float(_t['cy'](z)); return d_super(X, Y, 0, y, float(_t['cw'](z)), max(float(_t['top'](z)) - y, .01), .30, float(_t['cn'](z)), 2.)


def canopy_k(z): return .020 + .05 * float(smooth(ZCE - .98, ZCE, z))          # how softly it grows out of the body


def deck_y(z, x):
    """upper side of strake and deck without the fillets"""
    x = np.asarray(x, float); xe, yu, _ = edge(z) if z <= ZT else (XR, None, None); d0 = float(_t['dy'](z)); u = np.clip((x - .6) / (xe - .6), 0, 1) if xe > .62 else 0 * x
    if z > ZT: yu = float(wing_y(XR, ZT)[0])
    return yu + (d0 - yu) * (1 - u ** float(_t['dn'](z)))


def section_field(z, X, Y):
    """distance to the outline of the section at z (right half and centre)"""
    d = core(z, X, Y) if z < 14.6 else None; bot = float(_t['bot'](z))
    if ZWS < z < ZCE: d = smin(d, canopy_d(z, X, Y), canopy_k(z))
    if z <= 3.30: return d
    if z > ZN: return sting(z, X, Y)
    w = deck(z, X, Y)
    if z < 10.7: d = np.where(Y > float(_t['yw'](z)), smin(d, w, float(_t['ku'](z))), smin(d, w, (.10 + .10 * float(smooth(4, 7, z))) * (1 - .95 * float(smooth(8.6, 10.5, z)))))          # the hollow between hump and strake is wide, the one below narrow
    elif d is not None: d = smin(np.maximum(d, .5 - Y), w, float(_t['ku'](z)))
    else: d = w
    if z > 13.2: d = smin(d, sting(z, X, Y), .10 * float(np.interp(z, [18.2, 18.75], [1, .15])))
    if z > 9.55: d = smin(d, fairing(z, X, Y), .02 + .10 * float(smooth(9.7, 11, z)))
    if z >= ZD: d = smin(d, bay(z, X, Y), float(np.interp(z, [ZD, 11.3, 13, 14.5, 16, 18.0, 18.75], [.006, .05, .10, .16, .16, .11, .015])))
    return d


def deck(z, X, Y):
    """strakes, further aft the deck with the roots of the wings, at last the plate that holds engine bays, booms and sting together"""
    un, bot = float(_t['un'](max(z, 8.0))), float(_t['bot'](z))
    if z > ZT: h = float(_t['dy'](z)); return d_poly(X, Y, softened([(-.3, h), (1.2, h), (2.10, h - .02), (2.10, un), (1.2, un), (.55, bot), (-.3, bot)], [0, 0, .05, .05, 0, 0, 0]))
    xe, yu, yl = edge(z); x = xe * (1 - np.linspace(0, 1, 29) ** 1.7); q = [(xe, yl)] if yu - yl > .003 else []; g = float(smooth(7.4, 8.8, z)); xc = lerp(.45 * xe, 1.45, float(smooth(8.4, 8.9, z))); y0 = yl - .55 * xe * float(_t['sl'](min(z, 8.)))
    yc = lerp(yl - (xe - xc) * float(_t['sl'](z)), un, g); x1 = lerp(.3 * xe, .62, g); g1 = float(smooth(9.4, ZD, z)); return d_poly(X, Y, np.concatenate([[(-.3, float(deck_y(z, 0.)))], np.stack([x, deck_y(z, x)], 1)[::-1], np.reshape(q, (-1, 2)), [(xc, yc), (x1, lerp(lerp(yc, .272, g), bot, g1)), (-.3, lerp(lerp(yc, .20, g), bot, g1))]]))


def fairing(z, X, Y):
    x, a, y, b, n = [float(FAIR[k](z)) for k in 'xaybn']; t = float(FAIR['t'](z)) if z > 14 else .56; return d_super(X, Y, x, y, a, max(t - y, .02), max(y - b, .01), n, n)


def bay(z, X, Y):
    """engine bay"""
    q = {k: float(f(z)) for k, f in BOX.items()}; g = float(smooth(13.0, 16.2, z)); box = d_poly(X, Y, rounded([(q['xi'], .45), (lerp(q['xi'], q['xl'], .30), .12), (q['xl'], q['yb']), (q['xm'], q['yb']), (q['xo'], .45)], [0, .10, q['r'], q['r'], 0], 9)) if g < 1 else 0
    if g == 0: return box
    x, y, a, u = [float(CIR[k](z)) for k in 'xyau']; c = d_super(X, Y, x, y, a, u, y - q['yb'], 2., 2.); return lerp(box, c, g)


def sting(z, X, Y):
    """the spine between the engine bays, which goes on as the sting, and the shelves on both sides of it"""
    g = .15 * (1 - float(smooth(13.2, 14.6, z))); top, bot = float(_t['top'](z)) - g, float(_t['bot'](z)) + g; w, h, s = float(_t['bw'](z)), float(_t['hx'](z)), float(_t['ht'](z)); y = lerp(.36, (top + bot) / 2, float(smooth(18.5, 21.4, z))); b = d_super(X, Y, 0, y, w, max(top - y, .003), max(y - bot, .003), 2.1, 2.3 + 1.2 * float(smooth(20.5, 18, z)))
    return smin(b, d_box(X, Y, -h, h, lerp(bot, .285, float(smooth(18.75, 20.2, z))), s, .035), .06) if z < 21.05 else b


BOOM_E = lambda z: .25          # the upper edge of the boom lies above this height
_cache = {}


def section(z, h=.007):
    """outline of the section from the top centre to the bottom centre: dense polyline (n, 2)"""
    top, bot = float(_t['top'](z)), float(_t['bot'](z)); f = lambda X, Y: section_field(z, X, Y)
    if z <= 3.30: w = float(_t['w'](z)); h = min(h, max(.0006, .03 * w)); return G.trace(f, w + 6 * h, bot - 6 * h, top + 6 * h, h)
    if z <= ZT:
        xe, u, l = edge(z); P = G.trace(lambda X, Y: np.maximum(f(X, Y), X - xe), xe + .05, (float(BOX['yb'](z)) if z >= ZD else bot) - .06, max(top, 1.0) + .06, h); return put(P, [(xe, u), (xe, l)] if u - l > .003 else [(xe, u)], .012)
    x = 2.30 if z <= ZN else .70; return G.trace(f, x, (float(BOX['yb'](z)) if z <= ZN else bot) - .06, max(top, .85) + .06, h)


# ---------------------------------------------------------------- places on the outline: x of the lines that the grids of points follow
SILL = {3.41: 0., 3.413: .065, 3.42: .117, 3.432: .170, 3.45: .224, 3.48: .280, 3.52: .330, 3.58: .374, 3.68: .414, 3.82: .442, 4.05: .461, 4.6: .472, 5.1: .476, 5.6: .474, 6.0: .464, 6.44: .435, 6.8: .372, 7.05: .300, 7.2: .200, 7.28: 0.}          # foot of canopy and windscreen
GLASS_X = {3.43: 0., 3.434: .055, 3.442: .105, 3.455: .155, 3.475: .210, 3.505: .262, 3.55: .308, 3.61: .347, 3.70: .380}          # lower edge of the glass: half width in front ...
GLASS_Y = {3.61: 1.235, 3.8: 1.222, 4.2: 1.245, 4.6: 1.282, 5.0: 1.330, 5.5: 1.412, 6.0: 1.492, 6.44: 1.550}                      # ... height along the side ...
GLASS_R = {6.20: .420, 6.30: .392, 6.36: .352, 6.40: .292, 6.42: .235, 6.432: .165, 6.438: .10, 6.44: 0.}                               # ... half width at the back
BRAKE_X = {7.28: .500, 9.2: .545, 12.1: .420, 13: .360, 14: .285, 15: .235, 18.75: .200}          # sides of the air brake on the back
HOLLOW_X = {3.0: .56, 3.41: .585, 4.0: .660, 5.0: .715, 6.0: .770, 7.0: .830, 8.0: .880, 9.0: .960, 10.0: 1.040, 10.62: 1.060, 11.5: 1.040, 12.5: .950, 13.3: .800, 14.0: .640, 14.7: .545, 15.7: .515, 17.0: .530, 18.75: .560}          # foot of the hump, further aft the valley beside the spine
CREASE_X = {3.3: .47, 4.0: .55, 5.0: .66, 6.0: .78, 7.0: .92, 8.0: 1.13, 8.6: 1.30, 9.0: 1.40, 9.5: 1.428, 10.62: 1.430}          # underside: where the outer wall of the intake will meet it ...
INNER_X = {3.3: .24, 4.0: .28, 5.0: .34, 6.0: .42, 7.0: .52, 8.0: .60, 8.6: .625, 10.62: .625}                                                       # ... and the inner one
_x = {k: K(v) for k, v in dict(s=SILL, gx=GLASS_X, gy=GLASS_Y, gr=GLASS_R, h=HOLLOW_X, c=CREASE_X, q=INNER_X, a=BRAKE_X).items()}


def glass_foot(P, s, z):
    """arc length of the glass's lower edge: soft minimum of its front (or rear) end, given by the half width, and its side, given by the height"""
    if z <= ZG0 or z >= ZG1: return 0.
    m = s[-1] * .5; i = np.flatnonzero((P[:, 1] < _x['gy'](z)) & (s < m)); k = i[0]; t = (P[k - 1, 1] - _x['gy'](z)) / (P[k - 1, 1] - P[k, 1]) if k else 0; b = float(s[k - 1] + t * (s[k] - s[k - 1])) if k else 0.
    if 3.70 <= z <= ZGR: return b
    a = cross_x(P, s, float(_x['gx' if z < 4 else 'gr'](z)), 0, m); return float(smin(np.array(a), np.array(b), min(.10, 1.2 * a))) if b > 0 else a


def _most(P, s, i, v): return float(s[i[np.argmax(v[i])]])


def outline(z):
    """outline at z with the arc lengths of its feature points: T top, G lower edge of the glass, S foot of the canopy, H foot of the hump (behind it: valley beside the spine), A side of the air brake, P crest above the engine, V valley beside
    the boom, E upper edge (strake, root of the wing, boom), E2 lower edge of the wing's root, F lowest point of the fairing beside the engine bay or of the boom, C crease between it and the bay, N outer and M inner lower
    corner of the bay, R corner of the tunnel's roof, B bottom; in front of ZD, C and Q are the places on the underside that the walls of the intake will touch"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    P = section(z); s = arc(P); f = {'T': 0., 'B': float(s[-1])}
    if z > ZN:
        i = np.arange(len(P)); f['E'] = f['E2'] = _most(P, s, i, P[:, 0]); f['H'] = cross_x(P, s, float(_t['bw'](z)) * .98, 0, f['E']); f['R'] = cross_x(P, s, float(_t['bw'](z)) * .98, f['E'] + 1e-6, s[-1]); _cache[key] = (P, s, f); return _cache[key]
    i = int(np.argmax(P[:, 0])) if z <= 3.30 else 0
    if z <= 3.30: f['E'] = f['E2'] = float(s[i])
    elif z <= ZT: xe, u, l = edge(z); f['E'] = near(P, s, (xe, u)); f['E2'] = near(P, s, (xe, l), f['E'] + 1e-6) if u - l > .003 else f['E']
    else: j = np.flatnonzero((P[:, 1] > BOOM_E(z)) & (P[:, 0] > 1.9)); f['E'] = _most(P, s, j, P[:, 0] + P[:, 1]); f['E2'] = f['E']
    w = float(_t['w'](z)); f['G'] = glass_foot(P, s, z); f['S'] = cross_x(P, s, float(_x['s'](z)), 0, f['E'] * .95) if ZWS < z < ZCE else 0.
    f['H'] = cross_x(P, s, lerp(.82 * w, float(_x['h'](z)), float(smooth(2.6, 3.6, z))), f['S'], f['E'])
    if z < ZD:
        g = float(smooth(2.6, 3.6, z)); f['C'] = cross_x(P, s, lerp(.72 * w, float(_x['c'](z)), g), f['E2'], s[-1]); f['Q'] = cross_x(P, s, lerp(.36 * w, float(_x['q'](z)), g), f['C'], s[-1])
        a, b = at(P, s, f['E2'])[0], at(P, s, f['C'])[0]; f['F'] = cross_x(P, s, lerp(lerp(a, b, .5), float(FAIR['x'](z)), float(smooth(8.8, 9.9, z))), f['E2'], f['C'])
    else:
        lo = s > f['E2']; i = np.flatnonzero(lo); xm = float(CIR['x'](z)); f['N'] = _most(P, s, np.flatnonzero(lo & (P[:, 0] > xm)), .62 * P[:, 0] - P[:, 1] - 9 * (P[:, 1] > -.05)); f['M'] = _most(P, s, np.flatnonzero(lo & (P[:, 0] < xm) & (s > f['N'])), -.62 * P[:, 0] - P[:, 1] - 9 * (P[:, 1] > -.05))
        f['C'] = _most(P, s, np.flatnonzero(lo & (s < f['N']) & (P[:, 0] < float(FAIR['x'](z)))), P[:, 1] - .25 * np.abs(P[:, 0] - 1.6)); f['F'] = _most(P, s, np.flatnonzero(lo & (s < f['C'])), -P[:, 1]); f['R'] = _most(P, s, np.flatnonzero(s > f['M']), P[:, 0] + P[:, 1])
    if z > 7.2: f['A'] = cross_x(P, s, float(_x['a'](z)), 0, f['H'])
    if z > 7.2: f['P'], f['V'] = (cross_x(P, s, lerp(a, b, float(smooth(14.5, 16, z))), f['H'], f['E']) for a, b in ((lerp(float(_x['h'](z)), at(P, s, f['E'])[0], .34), 1.17), (lerp(float(_x['h'](z)), at(P, s, f['E'])[0], .68), 1.80)))
    _cache[key] = (P, s, f); return _cache[key]


if __name__ == '__main__':
    import sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    zz = [float(q) for q in sys.argv[2:]] or [1, 2.5, 3.6, 4.6, 5.6, 6.6, 7.6, 8.6, 9.6, 10.4, 10.62, 11.5, 12.5, 13.5, 14.5, 15.7, 16.5, 17.5, 18.75, 20, 21.2]
    n = 7; m = -(-len(zz) // n); fig, ax = plt.subplots(m, n, figsize=(3.1 * n, 3.1 * m))
    for a, z in zip(np.ravel(ax), zz): P = section(z); a.plot(P[:, 0], P[:, 1], 'k', lw=1); a.plot(-P[:, 0], P[:, 1], 'b', lw=.6); a.set_title(f'z {z}', fontsize=8); a.set_xlim(-2.4, 2.4); a.set_ylim(-1.2, 2.1); a.set_aspect('equal'); a.grid(alpha=.3); a.tick_params(labelsize=6)
    fig.tight_layout(); fig.savefig(sys.argv[1], dpi=80)
