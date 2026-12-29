"""F-16V (Block 70, single-seater with conformal fuel tanks): the shape of the airframe. Plan view, side view and ten cross-sections come from drawings of the F-16C;
nose, canopy, spine, belly, tail and the conformal tanks were measured in four photographs of the Taiwanese aircraft whose cameras were worked out from points seen in all of them.

Frame while building: metres, x right, y up, z aft of the tip of the radome (y = 0 at the tip); 15.05 m from the tip of the probe to the end of the fin's cap, span 9.45 m over the launchers.
The sections are made of a hump (cockpit, spine, engine), a deck beside it that ends in the sharp edge of the strake or in the root of the wing, and what hangs below: in front of z = ZD only
the shallow underside of the forebody (the air intake under it is a part of its own, airframe.py), behind it the body with air duct and engine. The conformal tanks are laid on top of the finished outline."""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, d_super, d_poly, softened, smin, put, arc, at, near, cross_x

ZG0, ZG1 = 2.36, 5.72                            # foot of the canopy in front, end of its glass
ZS = 2.53                                        # tip of the strake
ZD = 5.47                                        # here the intake has joined the body
ZW, ZH, ZT, XR = 6.70, 9.87, 10.55, 1.39         # root of the wing: leading edge, hinge of the flaperon, trailing edge
ZF0, ZF1 = 4.58, 11.42                           # conformal tank
ZB, ZN = 12.95, 13.13                            # hinge of the air brakes, rear end of the body (the dark ring in front of the petals belongs to the nozzle)
XK = 1.09                                        # side of the shelf that carries the tailplanes
NOZ = np.array([0., .382])                       # centre of the nozzle

# ---------------------------------------------------------------- top (without the canopy), bottom (behind ZD: of the body with its air duct), half width of the nose and height of its widest point
TOP = {0: .003, .004: .012, .012: .020, .03: .029, .06: .043, .1: .063, .2: .110, .32: .160, .45: .207, .6: .256, .77: .309, .97: .366, 1.19: .428, 1.43: .492, 1.66: .550, 1.89: .604, 2.1: .661, 2.24: .715, 2.36: .764, 2.53: .796, 2.74: .837, 3.2: .915, 3.6: .990, 4.0: 1.072,
       4.6: 1.165, 5.25: 1.225, 5.72: 1.190, 5.95: 1.150, 6.2: 1.120, 6.4: 1.096, 6.65: 1.072, 6.9: 1.056, 7.2: 1.046, 7.8: 1.041, 8.5: 1.045, 9.1: 1.052, 10.4: 1.052, 11.65: 1.045, 12.3: 1.032, 12.8: 1.018, 13.0: 1.004, 13.3: .967}
BOT = {0: -.003, .004: -.010, .012: -.017, .03: -.025, .06: -.035, .1: -.047, .2: -.068, .32: -.090, .45: -.108, .6: -.122, .77: -.133, .97: -.139, 1.2: -.140, 1.45: -.134, 1.7: -.124, 2.0: -.108, 2.4: -.086, 2.8: -.066, 3.2: -.050, 4.0: -.030, 4.8: .010, 5.5: .060, 6.0: .09}
HALF_W = {0: .003, .004: .011, .012: .019, .03: .029, .06: .045, .1: .066, .2: .114, .35: .176, .5: .230, .75: .300, 1.0: .358, 1.4: .436, 1.8: .497, 2.1: .533, 2.53: .566, 2.8: .578, 3.2: .575, 4.0: .56}
WIDE_Y = {0: 0., .1: .008, .3: .034, .6: .071, 1.0: .114, 1.4: .152, 1.8: .183, 2.1: .200, 2.53: .218, 3.0: .236, 3.6: .251, 4.0: .261, 4.4: .274, 5.0: .294, 5.7: .312, 6.2: .322, 6.7: .333}          # further aft: height of the strake's edge
BELLY = {5.47: -.606, 5.9: -.608, 6.5: -.612, 7.1: -.598, 7.8: -.567, 8.4: -.537, 9.0: -.505, 9.6: -.472, 10.1: -.448, 10.8: -.426, 11.4: -.406, 11.8: -.388, 12.2: -.351, 12.6: -.303, 12.95: -.252, 13.3: -.203}
# ---------------------------------------------------------------- hump: half width, height of its middle, exponent; deck: height where it would meet the centre, size of the hollow between the two
HUMP_A = {2.53: .566, 3.2: .556, 4.0: .537, 4.6: .600, 5.25: .672, 5.8: .635, 6.56: .558, 7.4: .540, 8.4: .532, 9.13: .530, 10.38: .580, 11.3: .636, 11.8: .652, 12.3: .656, 12.95: .634, 13.3: .586}
HUMP_Y = {2.53: .218, 3.2: .385, 4.0: .478, 4.6: .470, 5.25: .447, 6.56: .460, 7.84: .478, 9.13: .486, 10.38: .472, 11.65: .472, 12.3: .430, 12.95: .385, 13.3: .382}
HUMP_N = {2.53: 2., 4.0: 2.05, 5.25: 1.75, 6.4: 1.98, 7.2: 2.05, 12.3: 2.05, 12.95: 2.}
DECK0 = {2.53: .46, 3.2: .52, 4.0: .58, 5.25: .690, 6.56: .790, 7.84: .785, 9.13: .800, 10.38: .735, 11.65: .720, 12.3: .640, 12.95: .52, 13.3: .47}
HOLLOW = {2.53: .01, 2.9: .10, 3.5: .26, 4.0: .33, 11.65: .34, 12.3: .24, 12.8: .10, 12.95: .06, 13.3: .02}
# ---------------------------------------------------------------- edge: strake; behind the flaperon's hinge the shelf beside the engine (upper and lower edge of its side)
EDGE_X = {2.53: .566, 2.7: .588, 2.9: .621, 3.2: .682, 3.5: .737, 4.0: .800, 4.5: .875, 5.0: .982, 5.25: 1.048, 5.5: 1.118, 5.7: 1.180, 6.0: 1.272, 6.2: 1.326, 6.35: 1.358, 6.5: 1.377, 6.6: 1.385, 6.70: 1.390}
SHELF_X = {9.87: 1.09, 11.8: 1.09, 12.4: 1.083, 12.95: 1.072}
SHELF_T = {9.0: .525, 11.2: .528, 11.8: .530, 12.2: .522, 12.6: .502, 12.95: .478}
SHELF_B = {9.87: .243, 11.2: .238, 11.8: .238, 12.3: .246, 12.95: .268}
CORNER_X = {5.47: .690, 6.0: .735, 6.56: .762, 7.2: .780, 7.84: .785, 8.5: .762, 9.13: .735, 10.38: .717, 11.65: .708, 12.3: .690, 12.95: .652, 13.3: .60}          # underside: where the body begins below strake, wing and shelf
CORNER_Y = {5.47: .180, 6.0: .202, 6.56: .213, 7.2: .193, 7.84: .168, 9.13: .148, 10.38: .132, 11.0: .150, 11.65: .186, 12.3: .222, 12.95: .268, 13.3: .29}
# ---------------------------------------------------------------- body with air duct and engine: half width, height of the widest point, exponents of the shoulder and of the bottom, height of the shoulder
LOW_A = {5.47: .738, 6.0: .753, 6.56: .766, 7.2: .774, 7.84: .772, 8.5: .763, 9.13: .752, 10.38: .735, 11.0: .727, 11.65: .713, 12.3: .684, 12.95: .634, 13.3: .586}
LOW_Y = {5.47: -.172, 6.0: -.140, 6.56: -.095, 7.2: .02, 7.84: .14, 8.5: .24, 9.13: .29, 10.38: .325, 11.65: .345, 12.3: .365, 12.95: .383, 13.3: .382}
LOW_N = {5.47: 2.02, 6.56: 2.14, 7.84: 2.08, 9.13: 2.12, 10.38: 2.22, 11.65: 2.10, 12.3: 2.04, 12.95: 2., 13.3: 2.}
PANEL_X = {5.47: .640, 5.9: .682, 6.4: .722, 6.9: .752, 7.3: .770}          # the panel between strake and air duct behind the step: where its foot meets the duct's shoulder
VALLEY_Y = {5.47: .034, 6.0: .022, 6.42: .0, 6.8: -.03, 7.4: -.03, 8.5: -.02, 10.38: -.02, 11.65: .04, 12.3: .10, 12.95: .16, 13.3: .16}          # height of that foot; further aft just a line on the side
_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, w=HALF_W, yw=WIDE_Y, bel=BELLY, ha=HUMP_A, hy=HUMP_Y, hn=HUMP_N, d0=DECK0, ku=HOLLOW, ex=EDGE_X, kx=SHELF_X, kt=SHELF_T, kb=SHELF_B, cx=CORNER_X, cy=CORNER_Y, la=LOW_A, ly=LOW_Y, ln=LOW_N, px=PANEL_X, vy=VALLEY_Y).items()}


# ---------------------------------------------------------------- wing: 40 degrees of sweep, straight trailing edge, 4 per cent thick, twisted by 3 degrees at the tip, which carries a launch rail
XT = 4.60
def wing_le(x): return 6.70 + (np.asarray(x, float) - XR) * .8350
def wing_te(x): return np.full(np.shape(x), ZT) if np.ndim(x) else ZT
def wing_mid(x, f):
    """middle of the wing's section: a little camber, towards the tip the trailing edge is higher"""
    k = np.clip((np.asarray(x, float) - XR) / (XT - XR), 0, 1); return .335 + .040 * (1 - .72 * k) * 4 * f * (1 - f) + k * (.012 + .058 * f)


def wing_y(x, z):
    """upper and lower surface of the wing"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); le = wing_le(x); c = ZT - le; f = np.clip((z - le) / c, 0, 1); h = .5 * .0395 * c * G.foil(f) + .0032 * G.tail_edge(f); m = wing_mid(x, f); return m + h, m - h


# ---------------------------------------------------------------- shapes in the plane of a section
def edge(z):
    """the outer edge: strake, root of the wing, side of the shelf: x, upper and lower height"""
    if z <= ZW: y = float(_t['yw'](z)); return float(_t['ex'](z)), y, y
    if z <= ZH: u, l = wing_y(XR, z); return XR, float(u), float(l)
    return float(_t['kx'](z)), float(_t['kt'](z)), float(_t['kb'](z))


def deck_y(z, x):
    """upper side of strake, wing root and shelf without the hollow beside the hump"""
    x = np.asarray(x, float); xe, yu, _ = edge(z); d0 = float(_t['d0'](z)); ye = yu
    if 6.35 < z < 7.45: ye = lerp(yu, lerp(float(_t['yw'](z)), float(wing_y(XR, max(z, 7.0))[0]), float(smooth(6.35, 7.45, z))), smooth(0, .22, xe - x))          # the round nose of the wing fades out in the deck instead of running across it as a step
    y = ye + (d0 - ye) * (1 - np.clip(x / xe, 0, 1) ** 1.25)
    if 9.1 < z <= ZH:          # in front of the flaperon the side of the shelf grows out of the wing's root
        g = float(smooth(9.1, ZH, z)); t = float(_t['kt'](z)); h = lerp(t, yu, np.clip((x - XK) / .028, 0, 1)) + (yu - lerp(yu, .5 * (t + yu), .25)) * 0; y = np.where(x > XK, lerp(y, h, g), lerp(y, t + (d0 - t) * (1 - np.clip(x / XK, 0, 1) ** 1.25), g))
    return y


def keel(z, x):
    """height of the shallow underside of forebody and strake (in front of the intake's step)"""
    xe, yu, _ = edge(z); u = np.clip(1 - np.asarray(x, float) / xe, 0, 1); m = float(np.interp(z, [ZS, 4.0, 5.25], [2., 1.85, 1.22])); b = float(_t['bot'](z)); return yu - (yu - b) * (1 - (1 - u) ** m) ** (1 / m)


def section_field(z, X, Y):
    """distance to the outline of the section at z (right half and centre), without canopy and conformal tank"""
    yw, top = float(_t['yw'](z)), float(_t['top'](z))
    if z <= ZS: w, b = float(_t['w'](z)), float(_t['bot'](z)); return d_super(X, Y, 0, yw, w, max(top - yw, .003), max(yw - b, .003), 2., 2.)
    hy, n = float(_t['hy'](z)), float(_t['hn'](z)); hump = d_super(X, Y, 0, hy, float(_t['ha'](z)), top - hy, max(hy - (yw - .10 if z < ZD else 0), .1), n, 2.)
    if z > ZB: ly = float(_t['ly'](z)); return smin(hump, d_super(X, Y, 0, ly, float(_t['la'](z)), .30, ly - float(_t['bel'](z)), 2., 2.), .02)
    xe, yu, yl = edge(z); x = xe * (1 - np.linspace(0, 1, 33) ** 1.7); up = np.stack([x, deck_y(z, x)], 1)[::-1]; k = float(_t['ku'](z)); q = [(-.3, up[0, 1])]
    if z < ZD: x = xe * (1 - np.linspace(0, 1, 41) ** 1.7); lo = np.stack([x, keel(z, x)], 1); return smin(hump, d_poly(X, Y, np.concatenate([q, up, lo[1:], [(-.3, lo[-1, 1])]])), k)
    cx, cy, b = float(_t['cx'](z)), float(_t['cy'](z)), float(_t['bel'](z)); x = np.linspace(xe, cx, 9); y = lerp(yl, cy, (xe - x) / (xe - cx)); g = float(smooth(ZD, 6.4, z)); y = lerp(keel(z, x) + (cy - float(keel(z, cx))) * (xe - x) / (xe - cx), y, g) if g < 1 else y
    plate = d_poly(X, Y, np.concatenate([q, up, np.stack([x, y], 1)[0 if yu - yl > .003 else 1:], [(-.3, cy - .1)]])); ly = float(_t['ly'](z)); body = d_super(X, Y, 0, ly, float(_t['la'](z)), lerp(.26, .62, float(smooth(6.4, 7.8, z))), ly - b, 2.4, float(_t['ln'](z))); d = smin(hump, plate, k)
    if z < 7.3: p, v = float(_t['px'](z)), float(_t['vy'](z)); d = np.minimum(d, d_poly(X, Y, [(-.3, cy + .02), (cx - .02, cy + .02), (cx, cy), (p, v), (p - .1, v - .2), (-.3, v - .2)]))
    return smin(d, body, float(np.interp(z, [ZD, 7.2, 8.5, 12.3, ZB], [.012, .04, .06, .06, .03])))


_cache = {}


def section(z, h=.006):
    """outline of the section from the top centre to the bottom centre, without canopy and tank: dense polyline (n, 2)"""
    top, bot = float(_t['top'](z)), float(_t['bot' if z < ZD else 'bel'](z)); f = lambda X, Y: section_field(z, X, Y)
    if z <= ZS: w = float(_t['w'](z)); h = min(h, max(.0006, .03 * w)); return G.trace(f, w + 6 * h, bot - 6 * h, top + 6 * h, h)
    xe, u, l = edge(z); P = G.trace(lambda X, Y: np.maximum(f(X, Y), X - xe), xe + .05, bot - .06, max(top, 1.) + .06, h); return put(P, [(xe, u), (xe, l)] if u - l > .003 else [(xe, u)], .010)


# ---------------------------------------------------------------- conformal tanks: they lie on the shoulders between spine and wing. x of the inner and of the outer edge, corner between top and side, how far that is rounded
TANK_I = {4.58: .532, 4.75: .532, 5.0: .518, 5.25: .486, 5.5: .442, 5.7: .402, 6.0: .358, 6.5: .315, 7.0: .300, 8.0: .300, 9.0: .322, 9.5: .350, 10.0: .392, 10.5: .462, 10.9: .560, 11.15: .660, 11.30: .738, 11.37: .790, 11.405: .830, 11.42: .872}
TANK_O = {4.58: .532, 4.63: .560, 4.69: .590, 4.79: .632, 4.9: .672, 5.0: .710, 5.1: .750, 5.2: .796, 5.3: .850, 5.36: .890, 5.42: .938, 5.5: .992, 5.62: 1.045, 5.85: 1.10, 6.2: 1.150, 6.6: 1.190, 7.0: 1.220, 7.4: 1.235, 7.8: 1.225, 8.2: 1.190, 8.6: 1.150, 9.0: 1.105, 9.5: 1.058, 10.0: 1.018, 10.5: .988, 11.0: .960, 11.25: .938, 11.36: .920, 11.40: .903, 11.42: .872}
TANK_X = {4.58: .532, 4.75: .600, 5.05: .700, 5.43: .860, 5.62: .930, 6.0: .985, 6.5: 1.030, 7.0: 1.055, 7.6: 1.060, 8.4: 1.030, 9.0: .990, 9.75: .945, 10.5: .920, 11.0: .905, 11.3: .890, 11.42: .872}
TANK_Y = {4.58: .770, 4.75: .815, 5.05: .905, 5.43: 1.0, 5.62: 1.030, 5.85: 1.062, 6.26: 1.085, 6.7: 1.098, 7.15: 1.10, 7.6: 1.093, 8.0: 1.088, 8.45: 1.082, 8.9: 1.070, 9.3: 1.052, 9.75: 1.020, 10.1: .985, 10.5: .930, 10.85: .850, 11.1: .775, 11.30: .700, 11.42: .610}
TANK_R = {4.58: .02, 5.05: .12, 5.43: .20, 5.62: .22, 8.0: .24, 10.0: .24, 11.0: .16, 11.42: .02}
# ---------------------------------------------------------------- places on the outline: x of the lines that the grids of points follow
GLASS_X = {2.36: 0., 2.363: .030, 2.375: .062, 2.40: .100, 2.44: .138, 2.50: .175, 2.58: .213, 2.70: .256, 2.85: .302, 3.0: .341, 3.15: .374, 3.3: .405}          # lower edge of the glass: half width in front ...
GLASS_Y = {2.6: .742, 2.8: .748, 3.15: .776, 3.45: .808, 3.8: .857, 4.13: .915, 4.45: .982, 4.6: 1.012, 4.8: 1.046, 5.1: 1.090, 5.4: 1.128, 5.72: 1.172}           # ... height along the side ...
GLASS_R = {5.2: .335, 5.3: .300, 5.45: .245, 5.55: .195, 5.62: .150, 5.67: .105, 5.70: .062, 5.714: .030, 5.72: 0.}                                            # ... half width at the back
VALLEY_X = {0: 0., .03: .022, .1: .052, .3: .125, .6: .20, 1.0: .285, 1.4: .350, 1.8: .400, 2.1: .430, 2.53: .468, 3.2: .515, 4.0: .530, 4.58: .532, 11.42: .872, 11.8: .815, 12.3: .735, 12.6: .690, 12.95: .640, 13.3: .60}          # line on the shoulder in front of the tank and behind it
_x = {k: K(v) for k, v in dict(i=TANK_I, o=TANK_O, x=TANK_X, y=TANK_Y, r=TANK_R, gx=GLASS_X, gy=GLASS_Y, gr=GLASS_R, v=VALLEY_X).items()}


def tank(z, a, b):
    """outline of the tank between its inner foot a and its outer foot b"""
    p = np.array([float(_x['x'](z)), max(float(_x['y'](z)), a[1] + .1 * (b[1] - a[1]), b[1])]); P = softened([a, p, b], [0, float(_x['r'](z)), 0], [1, 24, 1]); n = [np.linspace(P[i], P[i + 1], 12, endpoint=False) for i in (0, len(P) - 2)]; return np.concatenate([n[0], P[1:-2], n[1], P[-1:]])


def glass_foot(P, s, z):
    """arc length of the glass's lower edge: soft minimum of its front (or rear) end, given by the half width, and its side, given by the height"""
    if z <= ZG0 or z >= ZG1: return 0.
    m = s[-1] * .5; y = float(_x['gy'](z)); i = np.flatnonzero((P[:, 1] < y) & (s < m)); k = i[0]; t = (P[k - 1, 1] - y) / (P[k - 1, 1] - P[k, 1]) if k else 0; b = float(s[k - 1] + t * (s[k] - s[k - 1])) if k else 0.
    if 3.3 <= z <= 5.2: return b
    a = cross_x(P, s, float(_x['gx' if z < 4 else 'gr'](z)), 0, m); k = min(.06, 1.2 * a) * float(1 - smooth(2.85, 3.28, z) if z < 4 else smooth(5.2, 5.34, z)); return float(smin(np.array(a), np.array(b), max(k, 1e-4))) if b > 0 else a


def outline(z):
    """outline at z with the arc lengths of its feature points: T top, G lower edge of the glass, I and O inner and outer foot of the conformal tank (elsewhere: a line on the shoulder), K upper edge of the shelf and L its foot on the wing,
    E upper and E2 lower edge outside (strake, root of the wing, side of the shelf), J the place under the wing's root where that side will begin, C the corner under it, V the shoulder of the air duct, B bottom; X: how much longer the way over the tank is than the way under it"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    P = section(z); s = arc(P); f = {'T': 0.}; F = {}
    if z <= ZS or z > ZB: E = F['E'] = F['E2'] = float(s[int(np.argmax(P[:, 0]))])
    else: xe, u, l = edge(z); E = F['E'] = near(P, s, (xe, u)); F['E2'] = near(P, s, (xe, l), E + 1e-6) if u - l > .003 else E
    F['G'] = glass_foot(P, s, z); on = ZF0 < z < ZF1; F['I'] = cross_x(P, s, float(_x['i' if on else 'v'](z)), F['G'], E); F['O'] = cross_x(P, s, float(_x['o'](z)), F['I'], E) if on else F['I']; f['X'] = 0.
    if z <= ZH: e = float(at(P, s, E)[0]); j = float(at(P, s, F['O'])[0]); xk = XK if z > 7.6 else lerp(j, e, .5); g = float(smooth(7.2, 8.6, z)); F['K'] = cross_x(P, s, max(lerp(lerp(j, e, .55), XK, g), j + .02 * (e - j)) if z > 3 else lerp(j, e, .5), F['O'], E); F['L'] = cross_x(P, s, max(lerp(lerp(j, e, .62), XK + .028, g), j + .06 * (e - j)) if z > 3 else lerp(j, e, .6), F['K'], E)
    else: F['K'] = F['L'] = E
    if z > ZB: F['I'] = F['O'] = near(P, s, (.62, .49), 0, E); F['K'] = F['L'] = E
    if z >= ZD:
        F['J'] = cross_x(P, s, min(XK, lerp(float(at(P, s, F['E2'])[0]), float(_t['cx'](z)), .3)), F['E2'], s[-1]) if z <= ZH else F['E2']
        F['C'] = near(P, s, (float(_t['cx'](z)), float(_t['cy'](z))), F['E2'], s[-1]) if z <= ZB else near(P, s, (.63, .275), E, s[-1]); i = np.flatnonzero((s > F['C']) & (P[:, 0] > .4)); y = float(_t['vy'](z)); F['V'] = float(s[i[np.argmin(np.abs(P[i, 1] - y))]])
    else: F['C'] = cross_x(P, s, lerp(.7 * at(P, s, E)[0], .69, float(smooth(3, ZD, z))), F['E2'], s[-1])
    if on:          # the tank takes the place of the shoulder
        a, b = at(P, s, F['I']), at(P, s, F['O']); Q = tank(z, a, b); i, j = np.searchsorted(s, F['I'] - 1e-6), np.searchsorted(s, F['O'] + 1e-6); P = np.concatenate([P[:i], Q, P[j:]]); t = arc(P); d = float(t[i + len(Q) - 1]) - F['O']; F = {k: (v if v <= F['I'] + 1e-9 else v + d) for k, v in F.items()}; f['X'] = d; s = t
    f.update(F); f['B'] = float(s[-1]); _cache[key] = (P, s, f); return _cache[key]


if __name__ == '__main__':
    import sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    zz = [float(q) for q in sys.argv[2:]] or [.5, 1.6, 2.5, 2.74, 3.2, 4.01, 4.6, 5.25, 5.48, 6.0, 6.56, 7.2, 7.84, 8.6, 9.13, 9.6, 9.86, 10.38, 11.0, 11.65, 12.3, 12.6, 12.94, 13.1, 13.3]
    n = 5; m = -(-len(zz) // n); fig, ax = plt.subplots(m, n, figsize=(4.4 * n, 4.4 * m))
    for a, z in zip(np.ravel(ax), zz): P = section(z); a.plot(P[:, 0], P[:, 1], 'k', lw=1); a.plot(-P[:, 0], P[:, 1], 'b', lw=.6); a.set_title(f'z {z}', fontsize=8); a.set_xlim(-.3, 1.5); a.set_ylim(-.7, 1.3); a.set_aspect('equal'); a.grid(alpha=.3); a.tick_params(labelsize=6)
    fig.tight_layout(); fig.savefig(sys.argv[1], dpi=70)
