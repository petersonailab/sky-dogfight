"""Mirage 2000-5 (single-seater): the shape of the airframe. Lengths, heights and the plan of the wing come from a three-view drawing; the cross-sections, the canopy, the lips of the
intakes and the rear body were measured in photographs whose cameras were worked out from points seen in several of them (the drawing shows fuselage and rear body too narrow).

Frame while building: metres, x right, y up, z aft of the tip of the radome (y = 0 at the tip); 14.0 m from the tip to the rim of the nozzle, span 9.13 m.
Two stretches: the fuselage alone (z < ZD; the half-round air intakes beside it are parts of their own, airframe.py) and the body that the two trunks form with it (ZD .. ZN),
with the root of the wing, whose leading edge runs on forward as a sharp line to the side of the intake and behind the hinge of the elevons fades out in the side of the engine bay."""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, d_super, d_poly, smin, put, arc, at, near, cross_x

ZG0, ZG1 = 2.545, 4.675                          # glass of the canopy: foot in front, end at the top
ZL, ZD = 4.66, 5.10                              # lips of the intakes, here they have joined the body
ZW, ZH, XR, XF = 5.664, 11.04, 1.18, .885        # root of the wing: leading edge, hinge of the elevons; side of the fairing behind the hinge
ZE, ZN = 13.12, 13.36                            # end of that fairing, rear end of the body
FLAT, GAP = .472, .060                           # inner side of the intakes; width of the slot between them and the fuselage
NOZ = np.array([0., .600])                       # centre of the nozzle
ZS = 1.89                                        # joint of the radome

# ---------------------------------------------------------------- the fuselage: outline in the side view with canopy and spine, without them; half width, height of the widest point, exponents above and below
TOP = {0: .003, .004: .011, .012: .018, .03: .027, .06: .038, .1: .051, .2: .084, .35: .135, .5: .185, .75: .262, 1.0: .332, 1.25: .397, 1.5: .457, 1.7: .499, 1.86: .528, 2.0: .555, 2.1: .580, 2.33: .670, 2.545: .757,
       2.6: .780, 2.75: .865, 2.985: .994, 3.2: 1.097, 3.4: 1.190, 3.5: 1.232, 3.62: 1.272, 3.85: 1.304, 4.09: 1.310, 4.34: 1.296, 4.67: 1.272, 4.83: 1.262, 5.14: 1.248, 5.85: 1.218, 6.6: 1.189, 7.0: 1.168, 7.5: 1.148, 8.03: 1.127, 8.3: 1.122, 8.85: 1.118, 13.36: 1.118}
BOT = {0: -.003, .004: -.010, .012: -.016, .03: -.022, .06: -.030, .1: -.038, .2: -.058, .35: -.080, .5: -.100, .75: -.140, 1.0: -.178, 1.25: -.212, 1.5: -.240, 1.9: -.262, 3.4: -.262, 4.0: -.240, 5.5: -.236, 6.6: -.246, 7.6: -.256, 8.64: -.266, 9.63: -.264, 10.2: -.243, 10.8: -.206,
       11.2: -.176, 11.69: -.138, 12.1: -.098, 12.49: -.062, 12.9: -.026, 13.36: .012}
DECK = {2.5: .738, 2.6: .772, 2.8: .84, 3.0: .905, 3.4: 1.03, 3.8: 1.11, 4.6: 1.13, 5.1: 1.10, 5.6: 1.05, 6.5: 1.0, 13.36: 1.0}          # top of the fuselage under canopy and spine
HALF_W = {0: .003, .004: .010, .012: .017, .03: .025, .06: .034, .1: .045, .2: .071, .35: .104, .5: .133, .75: .191, 1.0: .246, 1.25: .294, 1.5: .331, 1.7: .358, 1.89: .380, 2.1: .404, 2.33: .423, 2.6: .437, 3.0: .444, 3.8: .444, 4.2: .438, 4.6: .422, 5.1: .410, 6: .39, 13.36: .30}
WIDE_Y = {0: 0., .2: .010, .5: .036, 1.0: .076, 1.5: .108, 1.9: .132, 2.33: .185, 2.8: .205, 3.4: .215, 5.1: .22, 13.36: .4}
NU = {0: 2., 2.3: 2., 2.8: 2.2, 3.5: 2.4, 13.36: 2.4}
ND = {0: 2., 2.5: 2., 3.1: 2.5, 3.9: 3.3, 13.36: 3.3}
# ---------------------------------------------------------------- canopy, further aft the spine: half width, height of its base, exponent
CAN_W = {2.5: .02, 2.505: .060, 2.515: .095, 2.53: .130, 2.545: .157, 2.565: .184, 2.59: .210, 2.63: .242, 2.68: .270, 2.75: .296, 2.85: .318, 3.0: .338, 3.2: .354, 3.45: .365, 3.8: .371, 4.6: .372, 4.9: .386, 5.3: .404, 6.2: .408, 7.0: .412, 8.0: .420, 13.36: .42}
CAN_Y = {2.5: .60, 2.8: .640, 3.1: .690, 3.4: .745, 3.7: .785, 4.7: .800, 5.34: .805, 6.0: .800, 7.0: .755, 8.4: .690, 13.36: .69}
CAN_N = {2.5: 2., 3.0: 1.9, 3.5: 1.86, 3.9: 1.95, 4.4: 2., 13.36: 2.}
# ---------------------------------------------------------------- trunk of an intake, further aft the whole body: a superellipse (place of its centre, its outermost point, height of the centre, top, bottom, exponent)
TX = {4.5: .472, 5.34: .465, 5.6: .445, 5.9: .385, 6.3: .255, 6.7: .110, 7.0: .0, 13.36: 0.}
TW = {4.5: .915, 4.66: .945, 4.8: .964, 4.95: .980, 5.3: .985, 5.6: .974, 5.9: .960, 6.3: .938, 6.7: .912, 7.04: .892, 7.3: .855, 7.7: .784, 8.1: .720, 8.41: .690, 8.82: .681, 9.3: .666, 9.8: .652, 10.25: .650, 10.65: .668, 11.04: .694, 11.5: .708, 11.9: .710, 12.3: .702, 12.6: .688, 12.97: .652, 13.2: .622, 13.36: .598}
TY = {4.5: .345, 4.66: .345, 5.1: .355, 6.0: .360, 7.04: .380, 7.7: .420, 8.41: .455, 10.25: .475, 11.04: .500, 11.8: .525, 12.4: .555, 12.97: .585, 13.36: .600}
TT = {4.5: .735, 4.66: .757, 4.99: .815, 5.34: .880, 5.7: .930, 5.96: .966, 6.3: 1.010, 6.7: 1.070, 7.04: 1.106, 7.6: 1.110, 8.4: 1.114, 8.85: 1.120, 9.2: 1.130, 9.7: 1.138, 10.2: 1.145, 11.05: 1.160, 11.72: 1.184, 12.36: 1.196, 12.97: 1.202, 13.36: 1.192}
TB = {4.5: -.070, 4.66: -.078, 5.1: -.098, 5.5: -.115, 6.2: -.15, 7.0: -.18, 8.0: -.21, 9.6: -.23, 10.2: -.225, 10.8: -.200, 11.2: -.174, 11.69: -.138, 12.1: -.098, 12.49: -.062, 12.9: -.026, 13.36: .012}
TN = {4.5: 2., 7.0: 2.02, 7.7: 1.78, 8.1: 1.68, 8.41: 1.64, 8.82: 1.78, 9.3: 1.84, 10.2: 1.90, 11.4: 2.02, 12.97: 2.18, 13.36: 2.}
TM = {4.5: 2., 4.9: 2.05, 5.1: 2.2, 5.4: 2.6, 5.8: 2.9, 7.0: 2.6, 8.4: 2.4, 9.8: 2.8, 11.0: 3.2, 12.3: 3.0, 12.97: 2.3, 13.15: 2., 13.36: 2.}          # ... below its centre
SEAM = {5.1: .010, 6.2: .014, 6.7: .04, 7.1: .10, 7.8: .16, 8.4: .10, 8.7: .04}          # hollow between spine and trunk: sharp in front, further aft it fades away
# ---------------------------------------------------------------- outer edge: the sharp line in front of the wing's root, behind the hinge the fairing beside the engine bay (upper and lower corner)
EDGE_Y = {4.9: .000, 5.1: .012, 5.3: .024, ZW: .036}
FAIR_X = {ZH: XF, 11.9: XF, 12.3: .878, 12.46: .871, 12.60: .858, 12.70: .836, 12.78: .795, 12.86: .720, 12.97: .588, 13.05: .520, ZE: .475}
FAIR_U = {ZH: .137, 11.6: .124, 12.3: .108, 12.7: .108, 12.85: .118, 12.97: .144, ZE: .186}
FAIR_L = {ZH: .029, 11.4: .032, 11.6: .034, 11.87: .040, 12.3: .060, 12.7: .080, 12.85: .098, 12.97: .132, ZE: .183}
FILL = {ZH: 0., 11.5: .02, 12.0: .07, 12.4: .13, 12.7: .19, 12.97: .23, ZE: .21}          # towards its end the fairing's upper side rises to the body in a slope: height of the slope
KU = {5.1: .06, 5.3: .12, 5.6: .16, 6.2: .16, 7.0: .18, 7.8: .28, 8.4: .31, 9.2: .30, 10.0: .26, 11.0: .25, 11.8: .24, 12.4: .16, 12.8: .08, 13.0: .05, ZE: .03, 13.36: .02}          # size of the hollow between the body and the upper side of the root
KL = {5.1: .06, 5.6: .14, 7: .2, 11: .2, 12.6: .16, ZE: .05, 13.36: .02}
_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, dk=DECK, w=HALF_W, yw=WIDE_Y, nu=NU, nd=ND, cw=CAN_W, cy=CAN_Y, cn=CAN_N, tx=TX, tw=TW, ty=TY, tt=TT, tb=TB, tn=TN, tm=TM, seam=SEAM, ey=EDGE_Y, fx=FAIR_X, fu=FAIR_U, fl=FAIR_L, fi=FILL, ku=KU, kl=KL).items()}


# ---------------------------------------------------------------- wing: a delta with 58 degrees of sweep, rounded tip, cambered most at the root; 4.7 % thick
XT = 4.565                                       # wing tip
_tip = K({4.20: 10.514, 4.257: 10.605, 4.33: 10.700, 4.40: 10.792, 4.45: 10.872, 4.50: 10.985, 4.535: 11.110, 4.555: 11.235, XT: 11.37})
def wing_le(x): x = np.asarray(x, float); return np.where(x < 4.20, 5.60 + (x - 1.14) * 1.606, _tip(np.maximum(x, 4.20)))
def wing_te(x): return 11.870 - (np.asarray(x, float) - .90) * .0573
_le_y, _te_y = K({.8: .010, 1.0: .026, 1.26: .040, 1.85: .026, 2.4: -.002, 3.2: -.018, XT: -.042}), K({.9: .040, 2.3: .024, XT: -.018})
_cam = K({1.0: .102, 1.18: .100, 1.6: .080, 2.0: .060, 2.5: .040, 3.0: .027, 3.6: .014, 4.2: .006, XT: .003})
def wing_mid(x, f): return lerp(_le_y(x), _te_y(x), f) + _cam(x) * 4 * f * (1 - f)


def wing_y(x, z):
    """upper and lower surface of the wing"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); le, te = wing_le(x), wing_te(x); c = te - le; f = np.clip((z - le) / c, 0, 1); h = .5 * np.interp(x, [1.18, 3, 4.3, XT], [.0475, .046, .046, .038]) * c * G.foil(f) + .003 * G.tail_edge(f); m = wing_mid(x, f); return m + h, m - h


# ---------------------------------------------------------------- shapes in the plane of a section
def fuselage(z, X, Y): t = lambda k: float(_t[k](z)); y = t('yw'); u = t('top' if z < 2.5 else 'dk'); return d_super(X, Y, 0, y, t('w'), max(u - y, .003), max(y - t('bot'), .003), t('nu'), t('nd'))
def canopy_d(z, X, Y): t = lambda k: float(_t[k](z)); y = t('cy'); return d_super(X, Y, 0, y, t('cw'), max(t('top') - y, .01), .30, t('cn'), 2.)
def trunk(z, X, Y): t = lambda k: float(_t[k](z)); x, y = t('tx'), t('ty'); return d_super(X, Y, x, y, t('tw') - x, t('tt') - y, y - t('tb'), t('tn'), t('tm'))


def edge(z):
    """the outer edge: x, height of its upper and of its lower corner"""
    if z < ZW: y = float(_t['ey'](z)); return 1.14 + (z - 5.60) / 1.606, y + .005, y - .005
    if z <= ZH: u, l = wing_y(XR, z); m, h = float(u + l) / 2, max(float(u - l) / 2, .005); return XR, m + h, m - h
    return tuple(float(_t[k](z)) for k in ('fx', 'fu', 'fl'))


def keel(z, x):
    """the underside between the middle and the outer edge: a shallow bowl that runs out level in the wing, further and further inside towards the hinge, so that the elevon continues it"""
    xe, _, yl = edge(z); b = float(_t['bot'](z)); w = lerp(xe, XF, float(smooth(9.4, ZH, z))) if z <= ZH else xe; f = lambda x: .5 + .5 * np.cos(np.pi * np.clip(np.asarray(x, float) / w, 0, 1) ** lerp(1., 1.25, float(smooth(10.6, 11.8, z)))); c = float(f(xe)); return b + (yl - b) * (1 - f(x)) / (1 - c)


def plate(z, X, Y):
    """belly and root of the wing"""
    xe, u, l = edge(z); x = np.linspace(xe, 0, 40); lo = np.stack([x, keel(z, x)], 1); lo[0, 1] = l; a = np.linspace(.5, xe, 26)[:-1]
    if z <= ZH: up = np.stack([a, np.maximum(wing_y(a, z)[0], u if z < ZW else -9)], 1)
    else: t = lambda k: float(_t[k](z)); y1 = u + t('fi'); m = t('tm'); x1 = t('tw') * max(1 - (max(t('ty') - y1, 0) / (t('ty') - t('tb'))) ** m, 0) ** (1 / m) - .004; g = np.linspace(0, 1, 14)[:-1, None]; p0, p2 = np.array([x1, y1]), np.array([xe, u]); p1 = (p0 + p2) / 2 + .32 * float(1 - smooth(12.7, 13.1, z)) * (np.array([x1, u]) - (p0 + p2) / 2); up = (1 - g) ** 2 * p0 + 2 * g * (1 - g) * p1 + g * g * p2
    return d_poly(X, Y, np.concatenate([[(-.3, up[0, 1])], up, [(xe, u)], lo, [(-.3, float(_t['bot'](z)))]]))


def section_field(z, X, Y):
    """distance to the outline of the section at z (right half and centre)"""
    d = fuselage(z, X, Y) if z < 7.2 else None
    if z > 2.5: c = canopy_d(z, X, Y); d = c if d is None else smin(d, c, .012 + .03 * float(smooth(2.55, 3.1, z)))
    if z <= ZD: return d
    d = smin(d, trunk(z, X, Y), float(_t['seam'](z)) * smooth(.15, .34, X)) if z < 8.7 else trunk(z, X, Y)
    if z >= ZE: return d
    p = plate(z, X, Y); up = Y > float(_t['ey'](min(z, ZW))) if z < ZW else Y > sum(edge(z)[1:]) / 2; return smin(d, p, np.where(up, float(_t['ku'](z)), float(_t['kl'](z))))


def nacelle_field(z, X, Y):
    """the intake alone, between its lip and ZD: half round, flat on the side of the fuselage, with round corners"""
    a, b = trunk(z, X, Y), FLAT - X; k = .05; h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k * .25


_cache = {}


def section(z, h=.006):
    """outline of the section from the top centre to the bottom centre: dense polyline (n, 2)"""
    t = lambda k: float(_t[k](z)); f = lambda X, Y: section_field(z, X, Y)
    if z <= ZD: w = t('w'); h = min(h, max(.0006, .03 * w)); return G.trace(f, w + 6 * h, t('bot') - 6 * h, t('top') + 6 * h, h)
    top = max(t('top') if z < 8.7 else 0, t('tt')) + .05
    if z >= ZE: return G.trace(f, t('tw') + .05, t('bot') - .05, top, h)
    x, u, l = edge(z); P = G.trace(lambda X, Y: np.maximum(f(X, Y), X - x) if x > t('tw') else f(X, Y), max(x, t('tw')) + .05, t('bot') - .05, top, h)
    return put(P, [(x, u), (x, l)], .009) if z > ZD + .06 and P[:, 0].max() < x + .004 else P


SEAM_X = {5.1: .400, 5.44: .404, 5.85: .384, 6.3: .350, 6.7: .308, 7.04: .280, 7.4: .262, 8.0: .255, 9: .25, 10.2: .24, 11.5: .255, 12.4: .26, 13.36: .225}          # the line between spine and trunk; further aft just a line on the back
SHOULDER_Y = {2.0: .13, 5.1: .60, 5.6: .60, 7.0: .60, 8.4: .62, 13.36: .62}          # line along the side of the trunk above its widest point
KEEL_X = {5.1: .392, 5.5: .392, 6.8: .50, 9.0: .53, 11.04: .50, 12.0: .45, 12.6: .41, 13.0: .35, 13.36: .30}          # line on the underside
HOLLOW_X = {5.1: .965, 5.4: .972, 5.664: .985, 6.3: .965, 7.04: .925, 7.7: .850, 8.41: .790, 9.3: .765, 10.25: .755, 11.04: .755, 12.3: .748, 12.75: .705, 13.0: .635, 13.36: .60}          # line in the hollow between trunk and wing
GLASS_X = {ZG0: 0., 2.5465: .022, 2.550: .045, 2.558: .075, 2.570: .105, 2.588: .140, 2.61: .175, 2.64: .211, 2.67: .240, 2.72: .276, 2.80: .318}          # lower edge of the glass: half width in front ...
GLASS_Y = {2.6: .605, 2.66: .622, 2.8: .646, 3.0: .676, 3.4: .730, 3.77: .775, 4.1: .812, 4.4: .842, 4.5: .856, 4.56: .880, 4.60: .930, 4.63: 1.01}          # ... height along the side ...
GLASS_R = {4.55: .372, 4.575: .366, 4.60: .345, 4.62: .312, 4.64: .258, 4.655: .197, 4.665: .138, 4.671: .084, 4.674: .037, ZG1: 0.}          # ... half width at the back
_x = {k: K(v) for k, v in dict(v=SEAM_X, y=SHOULDER_Y, j=HOLLOW_X, m=KEEL_X, gx=GLASS_X, gy=GLASS_Y, gr=GLASS_R).items()}


def glass_foot(P, s, z):
    """arc length of the glass's lower edge: soft minimum of its front (or rear) end, given by the half width, and its side, given by the height"""
    if z <= ZG0 or z >= ZG1: return 0.
    m = s[-1] * .5; y = float(_x['gy'](z)); k = np.flatnonzero((P[:, 1] < y) & (s < m))[0]; t = (P[k - 1, 1] - y) / (P[k - 1, 1] - P[k, 1]) if k else 0; b = float(s[k - 1] + t * (s[k] - s[k - 1])) if k else 0.
    if 2.80 <= z <= 4.55: return b
    a = cross_x(P, s, float(_x['gx' if z < 4 else 'gr'](z)), 0, m); k = min(.05, 1.2 * a) * float(1 - smooth(2.70, 2.80, z) if z < 4 else smooth(4.55, 4.60, z)); return float(smin(np.array(a), np.array(b), max(k, 1e-4))) if b > 0 else a


def outline(z):
    """outline at z with the arc lengths of its feature points: T top, G lower edge of the glass, V line between spine and trunk (in front: at the sill of the cockpit), W line along the side
    (in front: the widest point), J in the hollow above the wing's root, E and E2 upper and lower corner of the outer edge, X and Y above and below where the body goes on behind the hinge, M where trunk and belly meet, B bottom; in front of ZD, W, J and M are the places that the slot beside the intake begins and ends at"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    P = section(z); s = arc(P); f = {'T': 0., 'B': float(s[-1])}; f['G'] = glass_foot(P, s, z); t = lambda k: float(_t[k](z)); i = int(np.argmax(P[:, 0]))
    if z <= ZD:
        w = f['W'] = near(P, s, (9., t('yw'))) if z < .01 else float(s[i]) if z < 2. else near(P, s, (t('w'), t('yw')))
        g = float(smooth(2.2, 3.0, z)); f['V'] = lerp(.5 * w, near(P, s, (.40, float(np.interp(z, [2.2, 3.0, 4.6, 5.1], [.55, .640, .772, .850]))), 0, w), g) if g > 0 else .5 * w
        f['M'] = lerp(lerp(w, f['B'], .55), near(P, s, (.40, -.085), w), float(smooth(2.6, 4.2, z))); f['J'] = lerp(w, f['M'], .5)
    else:
        x, u, l = edge(z)
        if z < ZE:
            a = near(P, s, (x, u)); f['E'], f['E2'] = (a, near(P, s, (x, l), a + 1e-6)) if u - l > .003 else (a, a)
            if f['E2'] - f['E'] > .4: f['E2'] = f['E'] + (u - l)
        else: g = near(P, s, (.475, .185)); f['E'] = f['E2'] = g
        v = cross_x(P, s, float(_x['v'](z)), 0, s[-1] * .5)
        if z < 7.4: j = np.flatnonzero((P[:, 0] > .2) & (P[:, 0] < .5) & (P[:, 1] > .7)); q = float(s[j[np.argmin(np.abs(canopy_d(z, P[j, 0], P[j, 1])) + np.abs(trunk(z, P[j, 0], P[j, 1])))]]); v = lerp(q, v, float(smooth(6.6, 7.3, z)))
        f['V'] = v; j = np.flatnonzero((s > v + .1) & (s < f['E'])); f['W'] = float(s[j[np.argmin(np.abs(P[j, 1] - float(_x['y'](z))))]]); q = float(np.clip(cross_x(P, s, float(_x['j'](z)), f['W'] + .05, f['E']) if z > 6.3 else near(P, s, (float(_x['j'](z)), .20), f['W'], f['E']), f['W'] + .05, max(f['E'] - .012, f['W'] + .05))); f['J'] = lerp(q, lerp(f['W'], f['E'], .62), float(smooth(12.2, 12.9, z)))
        f['M'] = cross_x(P, s, float(_x['m'](z)), f['E2'], s[-1]); f['X'], f['Y'] = f['E'], f['E2']
        if z <= ZH: f['X'] = lerp(lerp(f['J'], f['E'], .45), cross_x(P, s, XF, f['J'], f['E']), float(smooth(8.2, 10.2, z))); f['Y'] = lerp(lerp(f['E2'], f['M'], .35), cross_x(P, s, XF, f['E2'], f['B']), float(smooth(6.5, 8.5, z)))
    _cache[key] = (P, s, f); return _cache[key]


_nc = {}


def nacelle(z, h=.006):
    """closed outline of the intake at z, clockwise as seen from behind, beginning at its inner upper corner: points, arc lengths, features V, W, J, E, E2 as in outline(), N the inner lower corner, Z = V after the full round"""
    key = round(float(z), 5)
    if key in _nc: return _nc[key]
    import contourpy
    x, y = np.arange(.40, 1.06, h), np.arange(-.18, 1.0, h); X, Y = np.meshgrid(x, y); F = lambda a, b: nacelle_field(z, a, b); P = max(contourpy.contour_generator(x, y, F(X, Y)).lines(0.), key=len)[:-1]
    for _ in range(2): e = 1e-4; f = F(P[:, 0], P[:, 1]); gx, gy = (F(P[:, 0] + e, P[:, 1]) - f) / e, (F(P[:, 0], P[:, 1] + e) - f) / e; t = np.clip(f / np.maximum(gx * gx + gy * gy, .25), -.01, .01); P = P - np.stack([t * gx, t * gy], 1)
    a, b = P, np.roll(P, -1, 0)
    if np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]) > 0: P = P[::-1]          # clockwise
    i = int(np.argmax(P[:, 1] - .8 * P[:, 0])); P = np.roll(P, -i, 0); P = np.concatenate([P, P[:1]]); s = arc(P); m = float(s[-1])
    f = {'V': 0., 'Z': m}; j = np.flatnonzero((s > .1) & (s < m * .5)); f['W'] = float(s[j[np.argmin(np.abs(P[j, 1] - .60))]]); f['N'] = float(s[int(np.argmin(P[:, 1] + .8 * P[:, 0]))]); q = np.flatnonzero((s > m * .25) & (s < f['N'])); e = float(s[q[np.argmin(np.abs(P[q, 1] - float(_t['ey'](max(z, 4.9)))))]]); f['E'], f['E2'] = e - .005, e + .005
    f['J'] = near(P, s, (float(_x['j'](5.1)), .20), f['W'], f['E']); _nc[key] = P, s, f; return _nc[key]


if __name__ == '__main__':          # pictures of cross-sections: shape.py out.png columns z...
    import sys, cv2
    out = sys.argv[1]; n = int(sys.argv[2]); zs = [float(a) for a in sys.argv[3:]]; S = 300; W, H = int(1.45 * S), int(1.85 * S); im = np.full((H * ((len(zs) + n - 1) // n), W * n, 3), 255, np.uint8)
    # points measured on the frames seen in two photographs and in the drawings' sections
    REF = {2.34: [(.155, .69), (.309, .62), (.386, .55), (.432, .47), (.486, .33)], 3.55: [(.258, 1.077), (.127, 1.179), (.199, 1.137), (.311, .999), (.350, .913), (.368, .80)], 4.62: [(.123, 1.256), (.207, 1.189), (.266, 1.111), (.322, 1.023), (.353, .924)], 5.34: [(.43, .856), (.91, .61), (.97, .175), (.73, -.10)],
           7.04: [(.588, .927), (.679, .840), (.752, .753), (.804, .658), (.859, .535), (.892, .403), (.615, .894), (.696, .822), (.774, .712), (.830, .602), (.853, .491), (.876, .371), (1.07, .21), (.90, -.05), (.487, -.175), (.747, -.12)], 8.41: [(.281, 1.018), (.383, .948), (.484, .849), (.562, .750), (.618, .651), (.655, .578)],
           8.82: [(.556, .795), (.595, .738), (.628, .672), (.652, .587), (.673, .465), (.697, .381), (.475, .871), (.546, .809), (.602, .710), (.646, .601), (.671, .519), (.715, .401), (.93, .32)], 10.25: [(.41, .94), (.585, .69), (.636, .46), (.81, .255), (.66, -.165), (.97, -.04)], 11.8: [(.47, 1.03), (.65, .85), (.72, .55), (.75, .21), (.93, -.02)],
           12.97: [(.350, 1.123), (.505, 1.025), (.599, .912), (.660, .799), (.690, .632), (.680, .485), (.648, .329), (.396, 1.130), (.484, 1.044), (.559, .941), (.622, .818), (.661, .678), (.670, .544), (.644, .392)]}
    pt = lambda ox, oy, q: np.round(np.stack([ox + np.asarray(q)[:, 0] * S, oy - np.asarray(q)[:, 1] * S], 1) * 16).astype(np.int32)
    for i, z in enumerate(zs):
        ox, oy = (i % n) * W + 12, (i // n) * H + int(1.42 * S)
        for g in np.arange(0, 1.4, .1): cv2.line(im, (int(ox + g * S), oy - int(1.38 * S)), (int(ox + g * S), oy + int(.38 * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        for g in np.arange(-.3, 1.4, .1): cv2.line(im, (ox, int(oy - g * S)), (ox + int(1.35 * S), int(oy - g * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        for q in REF.get(z, []): cv2.circle(im, (int(ox + q[0] * S), int(oy - q[1] * S)), 4, (230, 150, 0), 1, cv2.LINE_AA)
        P, s, f = outline(z); cv2.polylines(im, [pt(ox, oy, P)], False, (30, 30, 30), 2, cv2.LINE_AA, 4)
        if 4.6 <= z <= ZD: Q, t, g = nacelle(z); cv2.polylines(im, [pt(ox, oy, Q)], True, (160, 90, 20), 2, cv2.LINE_AA, 4); f = {**f, **{'n' + k: None for k in g}}; [cv2.circle(im, (int(ox + p[0] * S), int(oy - p[1] * S)), 3, (0, 150, 0), -1) for p in (at(Q, t, v) for v in g.values())]
        for k, v in f.items():
            if v is None: continue
            x, y = at(P, s, v); cv2.circle(im, (int(ox + x * S), int(oy - y * S)), 3, (0, 0, 220), -1); cv2.putText(im, k, (int(ox + x * S) + 4, int(oy - y * S) - 4), 0, .42, (0, 0, 220), 1, cv2.LINE_AA)
        cv2.putText(im, f'z={z}', (ox + W - 110, oy - int(1.28 * S)), 0, .55, (200, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(out, im)
