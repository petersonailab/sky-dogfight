"""F-14A Tomcat: the shape of the airframe. Measurements: the NASA Dryden three-view drawing, the cross-sections of a wind tunnel model,
Grumman's table of wing sections (NASA CR-3992) and photographs.

Frame while building: metres, x right, y up, z aft of the tip of the radome (the nose probe reaches z = -0.42); the same axes as in the game.
The body is a loft of cross-sections. Every section is the outline of a few blended shapes: forward fuselage with canopy, the flat roof with
the wing glove, the engine nacelle. In front of z = ZD the air intakes are parts of their own (airframe.py).
"""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, d_super, d_ellipse, d_box, d_poly, rounded, smin, put, arc, at, near, cross_x

ZI, ZD = 6.055, 9.0             # front edge of the intake roof; here the intake boxes join the body
ZG, ZW = 7.03, 10.56            # beginning of the glove's leading edge, its end (the wing comes out behind it)
ZX, ZP = 12.75, 13.91           # rear end of the wing slot at the body's side, rear edge of the plate over the wing
ZWS, ZCR = 2.83, 7.62           # foot of the windscreen, rear end of the canopy
ZN = 17.72                      # end of the nacelles; the beaver tail between the nozzles goes on to
ZEND = 19.06

# ---------------------------------------------------------------- tables (z: value)
TOP = {0: .004, .02: .032, .06: .062, .13: .10, .25: .148, .4: .202, .8: .383, 1.2: .546, 1.6: .689, 2: .812, 2.4: .910, 2.8: .981, 2.9: 1.01, 3.05: 1.092, 3.2: 1.178, 3.6: 1.366, 4: 1.508, 4.4: 1.596, 4.8: 1.625, 5.2: 1.628, 5.6: 1.615, 6: 1.587, 6.4: 1.546,
       6.8: 1.492, 7.2: 1.424, 7.6: 1.341, 8: 1.265, 8.4: 1.187, 8.8: 1.108, 9.2: 1.028, 9.6: .945, 10: .858, 10.4: .773, 10.7: .715, 11.24: .635, 12: .588, 13: .545, 13.5: .53, 14: .47, 14.6: .36, 15.2: .22, 15.8: .11, 16.7: -.01, 17.5: -.09, 18.2: -.14, 18.8: -.178, 19.0: -.20, 19.06: -.222}
BOT = {0: -.004, .02: -.045, .05: -.08, .15: -.15, .4: -.243, .8: -.344, 1.2: -.416, 1.6: -.470, 2.17: -.51, 2.99: -.56, 3.57: -.60, 4: -.612, 5.6: -.601, 7.2: -.576, 8.42: -.555, 9.9: -.555, 10.7: -.53, 11.3: -.50, 12: -.46, 12.7: -.41, 13.3: -.355, 14: -.315, 15: -.32, 16: -.34, 17.5: -.335, 18.2: -.31, 18.8: -.282, 19.0: -.268, 19.06: -.25}
HALF_W = {0: .004, .02: .034, .06: .068, .13: .11, .29: .185, .72: .335, 1.28: .463, 1.92: .566, 2.61: .650, 3.32: .714, 4.02: .762, 4.66: .792, 5.22: .812, 5.66: .824, 6.06: .83, 8: .825, 9: .815}
WIDE_Y = {0: 0., .8: .02, 1.2: .055, 1.73: .105, 2.4: .13, 2.83: .115, 3.75: .02, 4.9: -.08, 6.1: -.18, 9: -.18}        # height of the widest point
N_DN = {0: 2., 1: 2.02, 1.73: 2.15, 2.83: 2.55, 3.75: 2.8, 4.9: 3.3, 9: 3.4}
# what is left of the forward fuselage without the canopy, then the hump behind the canopy: an ellipse (half width, height of its middle, top)
HUMP_W = {6.055: .83, 7: .785, 7.6: .745, 8.2: .705, 8.8: .69, 9.36: .665, 10: .60, 10.5: .53, 10.9: .46, 11.24: .38, 11.6: .28, 11.95: .213, 13.0: .213, 13.6: .20, 14.6: .18}
HUMP_Y = {6.055: -.18, 7.: .02, 7.6: .19, 8.2: .30, 10: .30, 10.5: .32, 11.24: .38, 12: .44, 13.5: .44, 13.92: .36, 14.6: .22, 15.5: .02, 16.7: -.12, 19.06: -.24}
HUMP_N = {0: 2., 8.2: 2., 9.6: 2.1, 10.5: 2.3, 11.24: 2.6, 12: 3.2, 19.06: 3.4}
VTOP = {2.8: .981, 2.83: .985, 3.2: 1.065, 3.6: 1.14, 4: 1.20, 5: 1.315, 6: 1.345, 7: 1.30, 7.6: 1.265, 8.0: 1.235, 8.4: 1.187}
# canopy: an ellipse from the glass base upwards (half width, height of its middle, exponent)
CAN_W = {2.83: .02, 2.88: .15, 2.94: .235, 3.02: .295, 3.12: .335, 3.3: .372, 3.6: .405, 3.9: .432, 4.2: .465, 4.6: .497, 5.0: .518, 5.4: .527, 5.8: .521, 6.2: .505, 6.6: .485, 7.0: .462, 7.4: .43, 7.7: .395, 8.0: .345, 8.3: .28}
CAN_Y = {2.83: .93, 3.1: .86, 3.5: .88, 4: .92, 5: .955, 6: .965, 7.2: .965, 7.7: .95, 8.3: .93}
CAN_N = {2.83: 2.0, 3.1: 2.45, 3.7: 2.35, 4.2: 2.12, 5: 2.08, 7: 2.05, 8.3: 2.0}

# flat roof between the hump and the glove: height at the foot of the hump and of the level part from x = 1.8 outwards
ROOF_F = {6.055: .36, 6.10: .393, 6.2: .415, 6.4: .435, 7.4: .485, 8.3: .485, 9.1: .49, 9.7: .48, 10.5: .46, 11.2: .47, 11.8: .50, 12.5: .525, 13.3: .515, 13.91: .487}
ROOF_P = {6.055: .475, 6.10: .498, 6.2: .511, 6.35: .522, 7: .553, 8: .59, 9: .625, 10: .655, 10.7: .672, 11.2: .67, 11.8: .66, 12.5: .632, 13.3: .59, 13.91: .56}
SLAB = {6.055: .03, 6.15: .055, 6.5: .075, 9: .09}                          # thickness of the roof in front of ZD
# outer edge of the glove, the slot of the wing and the body's side behind it
EDGE_X = {6.055: 1.790, 7.03: 1.795, 7.1: 1.8246, 10.49: 3.2603, 10.56: 3.29, 10.73: 3.305, 11.0: 3.29, 11.45: 3.235, 12.75: 2.2985}
SIDE_X = {6.055: 1.79, 7.17: 1.80, 9: 1.97, 10: 2.08, 11.08: 2.205, 11.6: 2.25, 12: 2.275, 12.8: 2.30, 13.4: 2.285, 13.91: 2.265, 14.55: 2.29, 16.45: 2.29, 17: 2.22, 17.4: 2.155, 17.72: 2.095}
LE_Y = {6.055: .455, 6.35: .47, 7.03: .452, 7.6: .425, 9: .39, 10: .37, 10.56: .358}        # height of the leading edge
LE_LO = {6.055: .440, 6.35: .44, 7.03: .43, 7.6: .398, 9: .31, 10: .232, 10.56: .196}       # lower end of its rounding
SLOT_U = {10.56: .50, 10.73: .545, 11: .580, 11.45: .610, 12: .613, 12.5: .613, 12.75: .612}
SLOT_L = {10.56: .196, 10.73: .20, 11: .222, 11.45: .238, 12: .240, 12.5: .250, 12.75: .255}
CREASE = {6.055: .43, 7.17: .43, 7.6: .40, 8: .335, 8.5: .235, 9: .15, 9.5: .085, 10: .02, 10.6: -.05, 11: -.09, 11.6: -.155, 12.4: -.215, 13: -.262, 14: -.325, 15.6: -.41, 17.4: -.465, 17.72: -.47}    # lower edge of the glove's root and of the shelf behind it
SHELF_T = {13.91: .30, 14.6: .275, 15.2: .18, 16.1: .065, 16.9: -.04, 17.6: -.08, 17.72: -.085}        # upper edge of the shelf that carries the tailplane

# engine nacelle: centre, half axes, tilt (the outer side is higher), exponent
NAC = {'x': {6: 1.429, 8.6: 1.429, 9: 1.425, 9.5: 1.415, 10: 1.40, 10.5: 1.39, 11.2: 1.375, 12.5: 1.365, 13.3: 1.38, 13.9: 1.385, 14.6: 1.40, 15.3: 1.42, 16: 1.44, 16.7: 1.46, 17.5: 1.482, 17.72: 1.488},
       'y': {6: -.1275, 8.4: -.1275, 9: -.178, 9.5: -.245, 10: -.292, 10.5: -.318, 11.2: -.342, 12.5: -.36, 13.3: -.366, 14.27: -.366, 15.3: -.3725, 16: -.3675, 17: -.3625, 17.72: -.36},
       'a': {6: .4325, 8.6: .4325, 9: .436, 9.5: .445, 10: .458, 10.5: .472, 11.2: .508, 12.5: .56, 13.3: .595, 13.9: .616, 14.6: .64, 15.3: .65, 16: .65, 16.7: .645, 17.5: .632, 17.72: .628},
       'b': {6: .555, 8.4: .565, 9: .60, 9.5: .617, 10: .625, 10.5: .645, 11.2: .678, 12.5: .742, 13.3: .784, 13.9: .81, 14.27: .814, 14.75: .802, 15.3: .7775, 16: .7425, 17: .6825, 17.72: .63},
       't': {6: 8.3, 9.5: 8.3, 10: 8., 11.2: 7., 12.5: 4.5, 13.3: 3.5, 14.6: 1.5, 15.5: 0.},
       'n': {6: 14, 8.6: 14, 9: 11, 9.5: 8, 10: 6.2, 10.5: 5.0, 11.2: 4.0, 12.5: 3.0, 13.3: 2.5, 13.9: 2.2, 14.6: 2.1, 16: 2.06, 17: 2.}}
K_NAC = {9: .012, 9.5: .05, 10.5: .07, 12.5: .09, 14: .10, 16: .12, 17.72: .06}        # fillet between nacelle and body

_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, w=HALF_W, yw=WIDE_Y, nd=N_DN, hw=HUMP_W, hy=HUMP_Y, hn=HUMP_N, vt=VTOP, cw=CAN_W, cy=CAN_Y, cn=CAN_N, rf=ROOF_F, rp=ROOF_P, sl=SLAB, ex=EDGE_X, sx=SIDE_X, ly=LE_Y, ll=LE_LO,
                                su=SLOT_U, sl2=SLOT_L, cr=CREASE, st=SHELF_T, kn=K_NAC).items()}
_n = {k: K(v) for k, v in NAC.items()}


# ---------------------------------------------------------------- shapes in the plane of a section
def forward(z, X, Y):
    """forward fuselage; behind ZI only its lower part, under the roof"""
    w, yw, bot = _t['w'](z), _t['yw'](z), _t['bot'](z)
    return d_super(X, Y, 0, yw, w, (_t['vt'](z) if z > 2.8 else _t['top'](z)) - yw, max(yw - bot, .003), 2., _t['nd'](z))


def canopy_d(z, X, Y): return d_super(X, Y, 0, _t['cy'](z), _t['cw'](z), max(_t['top'](z) - _t['cy'](z), .01), .25, _t['cn'](z), 2.)


def hump(z, X, Y):
    t = _t['vt'](z) if z < 8.4 else _t['top'](z); y = _t['hy'](z); return d_super(X, Y, 0, y, _t['hw'](z), max(t - y, .02), .3, _t['hn'](z), 2.)


def roof_poly(z):
    """right half of the roof slab with the glove or the body's side: closed polygon"""
    xe, xs, yp, yf = float(_t['ex'](z)) if z <= ZX else 0, float(_t['sx'](z)), float(_t['rp'](z)), float(_t['rf'](z)); yc = float(_t['cr'](z))
    top = [(-.2, yf - .02), (.45, yf), (min(1.8, max(xe, xs) - .10), yp)]
    if z <= ZW + 1e-6:          # glove with a round leading edge
        y0, yl = float(_t['ly'](z)), float(_t['ll'](z)); L = min(1.0, .10 + (xe - 1.70) * .75) if z > ZG else .08; x0 = xe - L
        if x0 < 1.8: top[-1] = (x0, lerp(yf, yp, np.clip((x0 - .45) / 1.35, 0, 1)))
        u = np.sin(np.linspace(0, np.pi / 2, 28)); up = np.stack([x0 + L * u, y0 + (top[-1][1] - y0) * (1 - u ** 2.8) ** (1 / 2.8)], 1)
        b = max(.35 * (y0 - yl), .004); a = np.linspace(0, np.pi / 2, 9)[1:]; lo = np.stack([xe - b * (1 - np.cos(a)), y0 - (y0 - yl) * np.sin(a)], 1)
    else:                       # end of the glove where the wing comes out
        yu, yl = float(_t['su'](z)), float(_t['sl2'](z)); L = max(min(1.0, (xe - 1.9) * .75), .12); x0 = xe - L; u = np.sin(np.linspace(0, np.pi / 2, 18)); hh = max(yp - yu, .007)
        up = np.stack([x0 + L * u, yu + hh * (1 - u ** 2.6) ** (1 / 2.6)], 1); lo = np.array([(xe, yl)])
    u = np.linspace(0, 1, 14)[1:]; xl, yl = lo[-1]; xc = min(xs, xl - .01); under = np.stack([xl + (xc - xl) * u, yl + (min(yc, yl) - yl) * (1 - (1 - u) ** 1.7)], 1)
    return top, up, lo, under


def side_poly(z):
    """the body's side behind the wing slot, and the shelf with the tailplane behind the plate over the wing"""
    xs, yc = float(_t['sx'](z)), float(_t['cr'](z))
    if z <= ZP: yp, yf = float(_t['rp'](z)), float(_t['rf'](z)); return rounded([(-.2, yf - .02), (.45, yf), (1.8, yp), (xs, yp - .008), (xs, yc + .06), (xs - .07, yc), (1.5, yc - .10), (-.2, yc - .10)], [0, .3, .5, .045, .07, .07, 0, 0])
    st = float(_t['st'](z)); w = smooth(14.5, 15.4, z); yn = float(_n['y'](z) + _n['b'](z)); return rounded([(1.3, yn - .10), (1.55, lerp(st + .03, yn - .012, w)), (xs, lerp(st, st + .01, w)), (xs, yc + .05), (xs - .07, yc - .01), (1.6, yc - .12), (1.3, yc - .12)], [0, .1, .035, .06, .06, 0, 0])


def nac_d(z, X, Y): return d_ellipse(X, Y, *[float(_n[k](z)) for k in 'xyabtn'])


def section_field(z, X, Y):
    """distance to the outline of the section at z (right half and centre)"""
    if z <= ZI + 1e-9:
        d = forward(z, X, Y)
        return smin(d, canopy_d(z, X, Y), .035 + .03 * smooth(2.9, 3.6, z)) if z > ZWS else d
    y1 = float(_t['rf'](z))
    if z <= ZP:
        if z <= ZX: top, up, lo, un = roof_poly(z); xc, yc = un[-1]; top = top if top[2][0] < up[0][0] - .02 else top[:2]; q = np.concatenate([top, up, lo, un])
        if z < ZD:              # slab, open below: its lower side runs level under the roof, down to the outer wall of the intake
            t = float(_t['sl'](z)); yi = float(_t['rp'](z)) - t; xi = 1.771 + (.485 - min(yc, yi)) * .1345; k = np.flatnonzero(un[:, 0] > xi + .01) if z > ZG else []; q = np.concatenate([top, up, lo if z > ZG else lo[:0], un[k] if len(k) else np.zeros((0, 2)), [(xi, min(un[k[-1], 1], yi) if len(k) else yi)], [(xi, yi), (.5, y1 - t), (-.2, y1 - t)]])
        elif z <= ZX: q = np.concatenate([q, [(xc - .10, yc - .02 * smooth(8.8, 9.4, z)), (1.5, yc - .11), (-.2, yc - .11)]])
        else: q = side_poly(z)
        r = d_poly(X, Y, q); h = hump(z, X, Y)
        if z < 8.3: h = smin(h, canopy_d(z, X, Y), .065)
        kh = .003 + .047 * smooth(ZI, 6.2, z) + .13 * smooth(6.15, 7.2, z) - .10 * smooth(10.6, 12, z); d = smin(np.maximum(h, y1 - .05 - Y), r, kh)
        if z < ZD + .7: d = smin(d, np.maximum(forward(z, X, Y), Y - y1 + .02), .002 + .028 * smooth(ZI, 6.3, z))
    else:
        top = float(_t['top'](z)); d = d_box(X, Y, -.3, 1.36, float(_t['bot'](z)) + .05, top, .03)
        d = smin(d, d_poly(X, Y, side_poly(z)), .04)
    if z >= ZD:
        f = d_box(X, Y, -.3, float(_n['x'](z)) - .1, float(_t['bot'](z)), min(y1 if z < ZP else _t['top'](z), .3) - .02, .02); d = smin(d, f, .02)
        d = smin(d, nac_d(z, X, Y), float(_t['kn'](z)))
    return d


def tail_field(z, X, Y):
    """beaver tail between the nozzles"""
    x = np.interp(z, [ZN, 17.93, 19.06], [.995, .99, .545]); a, b = float(_t['bot'](z)), float(_t['top'](z)); r = (b - a) * .42
    return d_box(X, Y, -.3, x, a, b, r)


_cache = {}


def section(z, h=.007):
    """outline of the section from the top centre to the bottom centre: dense polyline (n, 2)"""
    if z > ZN + 1e-6: return G.trace(lambda X, Y: tail_field(z, X, Y), 1.1, _t['bot'](z) - .05, _t['top'](z) + .05, .004)
    top, bot = float(_t['top'](z)), float(_t['bot'](z))
    if z <= ZI + 1e-9:
        w = float(_t['w'](z)); h = min(h, max(.0006, .03 * w)); return G.trace(lambda X, Y: section_field(z, X, Y), w + 6 * h, bot - 6 * h, top + 6 * h, h)
    xm = max(float(_t['ex'](z)) if z <= ZX else 0, float(_t['sx'](z))); yb = min(bot, float(_n['y'](z) - _n['b'](z)) if z >= ZD else 9)
    P = G.trace(lambda X, Y: section_field(z, X, Y), xm + .06, yb - .06, max(top, .7 if z <= ZP else .5) + .06, h)
    if ZW < z <= ZX: P = put(P, [(_t['ex'](z), _t['su'](z)), (_t['ex'](z), _t['sl2'](z))], .014)
    return P


def outline(z):
    """outline at z with the arc lengths of its feature points: T top, G lower edge of the glass, S foot of the canopy, H foot of the hump on the
    roof, P bend of the roof (behind the plate over the wing: M, top of the nacelle), E edge (glove, side; in front: widest point), E2 lower end of
    the wing slot, C crease between glove and nacelle, N lowest point of the nacelle, R corner of the tunnel, B bottom; in front of ZD also
    Q, R under the roof and W, the widest point of the fuselage"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    P = section(z); s = arc(P); f = {'T': 0., 'B': float(s[-1])}; f['G'] = glass_foot(P, s, z)
    if z <= ZI + 1e-9:
        f['E'] = f['E2'] = f['W'] = float(s[np.argmax(P[:, 0])]); f['S'] = cross_x(P, s, float(_sill(z)), 0, f['E'] * .95) if z > ZWS else 0.; f['H'] = f['S'] + (f['E'] - f['S']) * .4588
    elif z <= ZN + 1e-6:
        if z <= ZW: f['E'] = f['E2'] = near(P, s, (_t['ex'](z), _t['ly'](z)))
        elif z <= ZX: f['E'] = near(P, s, (_t['ex'](z), _t['su'](z))); f['E2'] = near(P, s, (_t['ex'](z), _t['sl2'](z)), f['E'] + 1e-6)
        else: f['E'] = f['E2'] = near(P, s, (_t['sx'](z), _t['rp'](z) if z <= ZP else _t['st'](z)))
        if z <= ZP: f['H'] = cross_x(P, s, float(_hf(z)), 0, f['E']); f['P'] = cross_x(P, s, min(1.80, P[:, 0].max() - .12), f['H'], f['E'])
        else: i = np.flatnonzero((s < f['E']) & (P[:, 0] > 1.2) & (P[:, 0] < 1.75)); f['H'] = cross_x(P, s, .213, 0, f['E']); f['P'] = float(s[i[np.argmax(P[i, 1])]])
        if z >= ZD:
            nx, ny, a, b, t, n = [float(_n[k](z)) for k in 'xyabtn']; yc = float(_t['cr'](z)); i = np.flatnonzero(s >= f['E2']); f['N'] = float(s[i[np.argmin(P[i, 1])]])
            j = i[P[i, 1] > yc - .25]; j = j[s[j] < f['N']]; q = P[j]; e = np.hypot(q[:, 0] - (nx + a - .02), q[:, 1] - (yc - .06)); f['C'] = float(s[j[np.argmin(e)]]); f['R'] = near(P, s, (nx - a + .03, _t['bot'](z)), f['N'])
        else:
            y1 = float(_t['rf'](z) - _t['sl'](z)); i = np.flatnonzero((s > f['E2']) & (P[:, 0] < 1.771 + (.485 - P[:, 1]) * .1345 + .012)); f['C'] = float(s[i[0]]); f['Q'] = cross_x(P, s, 1.02, f['C'], s[-1])
            j = np.flatnonzero((s >= f['Q']) & (P[:, 1] < y1 - .012)); f['R'] = float(s[j[0]]); f['W'] = near(P, s, (_t['w'](z), _t['yw'](z)), f['R'])
    else: f['E'] = f['E2'] = float(s[np.argmax(P[:, 0])]); f['H'] = f['E'] * .3
    _cache[key] = (P, s, f); return _cache[key]


FOOT = {6.055: .80, 6.12: .825, 6.3: .845, 7: .84, 8: .815, 9: .79, 9.3: .775, 9.65: .745, 10: .70, 10.25: .66, 10.5: .61, 10.8: .55, 11: .505, 11.2: .46, 11.45: .385, 11.7: .29, 11.95: .213, 17.72: .213}
SILL = {2.83: 0., 2.832: .02, 2.85: .15, 2.9: .26, 3.0: .375, 3.12: .43, 3.5: .485, 4.0: .55, 4.5: .598, 5.0: .617, 5.5: .62, 6.055: .612}        # line at the foot of canopy and windscreen in the plan view
GLASS_X = {2.892: 0., 2.896: .03, 2.905: .075, 2.92: .12, 2.94: .165, 2.97: .215, 3.0: .252, 3.05: .298, 3.10: .328, 3.17: .353, 3.25: .372}     # lower edge of the glass: half width in front ...
GLASS_Y = {3.17: .895, 3.25: .892, 3.6: .92, 4: .955, 5.25: 1., 7.15: 1.02}                                                                    # ... height along the side ...
GLASS_R = {7.15: .438, 7.22: .418, 7.28: .385, 7.33: .335, 7.37: .27, 7.40: .20, 7.42: .13, 7.432: .06, 7.438: 0.}                              # ... half width at the back
_hf, _sill, _gx, _gy, _gr = K(FOOT), K(SILL), K(GLASS_X), K(GLASS_Y), K(GLASS_R)
ZG0, ZG1 = 2.892, 7.438


def glass_foot(P, s, z):
    if z <= ZG0 or z >= ZG1: return 0.
    m = s[-1] * .5
    if z < 3.25: a = cross_x(P, s, float(_gx(z)), 0, m)
    if z >= 3.17:
        i = np.flatnonzero((P[:, 1] < _gy(z)) & (s < m)); k = i[0]; t = (P[k - 1, 1] - _gy(z)) / (P[k - 1, 1] - P[k, 1]); b = float(s[k - 1] + t * (s[k] - s[k - 1]))
    if z < 3.17: return a
    if z < 3.25: w = (z - 3.17) / .08; return a * (1 - w) + b * w
    if z <= 7.15: return b
    w = smooth(7.15, 7.22, z); return b * (1 - w) + cross_x(P, s, float(_gr(z)), 0, m) * w


# ---------------------------------------------------------------- wing (at 20 degrees sweep), Grumman's sections
WBL = {127.23: (502.905, 629.370, 159.930), 200.80: (529.586, 632.644, 158.074), 274.37: (556.381, 635.918, 155.656), 347.94: (583.175, 639.192, 153.245), 384.70: (596.564, 640.828, 152.036)}
XC = np.array([0, .0019, .0049, .01, .02, .04, .08, .14, .22, .32, .42, .52, .6, .7, .8, .9, 1])
UPPER = np.array([[.0076, .0136, .0171, .0210, .0267, .0348, .0458, .0560, .0629, .0649, .0617, .0549, .0472, .0357, .0225, .0083, -.0063], [.0072, .0133, .0166, .0203, .0256, .0330, .0430, .0529, .0608, .0642, .0621, .0555, .0477, .0357, .0221, .0077, -.0069],
                  [-.0021, .0041, .0075, .0113, .0168, .0244, .0349, .0455, .0551, .0611, .0616, .0576, .0517, .0417, .0295, .0162, .0025], [-.0191, -.0129, -.0094, -.0054, .0004, .0084, .0196, .0315, .0429, .0524, .0571, .0576, .0553, .0495, .0410, .0308, .0197],
                  [-.0345, -.0282, -.0244, -.0203, -.0143, -.0059, .0059, .0185, .0311, .0426, .0501, .0539, .0545, .0526, .0482, .0421, .0352]])
LOWER = np.array([[.0076, .0018, -.0018, -.0055, -.0101, -.0157, -.0218, -.0266, -.0299, -.0316, -.0313, -.0295, -.0271, -.0232, -.0187, -.0138, -.0088], [.0072, .0016, -.0017, -.0050, -.0090, -.0136, -.0186, -.0228, -.0261, -.0285, -.0295, -.0287, -.0269, -.0234, -.0188, -.0133, -.0075],
                  [-.0021, -.0079, -.0112, -.0143, -.0180, -.0223, -.0267, -.0302, -.0328, -.0344, -.0340, -.0317, -.0283, -.0226, -.0153, -.0071, .0017], [-.0191, -.0253, -.0285, -.0314, -.0347, -.0382, -.0412, -.0429, -.0435, -.0423, -.0390, -.0334, -.0273, -.0180, -.0069, .0055, .0186],
                  [-.0345, -.0410, -.0440, -.0466, -.0493, -.0513, -.0515, -.0504, -.0485, -.0449, -.0394, -.0315, -.0234, -.0114, .0026, .0179, .0338]])
PIVOT = (2.718, 11.14)
_wx = np.array([k * .0254 for k in WBL]); _w = np.array(list(WBL.values())); _wle, _wte, _wy = _w[:, 0] * .0254 - 2.215, _w[:, 1] * .0254 - 2.215, .375 + (_w[:, 2] - 159.93) * .0254


def lin(x, xs, v):
    """straight lines through the stations, going on beyond the first and the last one"""
    x = np.asarray(x, float); r = np.interp(x, xs, v); r = np.where(x < xs[0], v[0] + (x - xs[0]) * (v[1] - v[0]) / (xs[1] - xs[0]), r); return np.where(x > xs[-1], v[-1] + (x - xs[-1]) * (v[-1] - v[-2]) / (xs[-1] - xs[-2]), r)


def wing_le(x): return lin(x, _wx, _wle)
def wing_te(x): return lin(x, _wx, _wte)


from scipy.interpolate import PchipInterpolator
_fu = [PchipInterpolator(np.sqrt(XC), r) for r in UPPER]; _fl = [PchipInterpolator(np.sqrt(XC), r) for r in LOWER]


def wing_y(x, z):
    """upper and lower surface of the wing at 20 degrees"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); le, te = wing_le(x), wing_te(x); c = te - le; f = np.sqrt(np.clip((z - le) / c, 0, 1)); xx = np.clip(x, _wx[0] - 1.2, _wx[-1] + .1); u = np.array([g(f) for g in _fu]); l = np.array([g(f) for g in _fl])
    i = np.clip(np.searchsorted(_wx, xx) - 1, 0, len(_wx) - 2); w = np.where(xx < _wx[0], 0, (xx - _wx[i]) / (_wx[i + 1] - _wx[i])); pick = lambda a: np.take_along_axis(a, i[None], 0)[0] * (1 - w) + np.take_along_axis(a, i[None] + 1, 0)[0] * w
    y0 = lin(np.minimum(x, _wx[-1] + .1), _wx, _wy); y0 = np.where(x < _wx[0], _wy[0], y0); return y0 + pick(u) * c, y0 + pick(l) * c


if __name__ == '__main__':
    import sys, cv2
    out = sys.argv[1]; zs = [float(a) for a in sys.argv[2:]]; S = 330; n = 3; W, H = int(3.6 * S), int(3.1 * S); im = np.full((H * ((len(zs) + n - 1) // n), W * n, 3), 255, np.uint8)
    try:
        import json; ref = {float(k): np.array(v) for k, v in json.load(open(out + '.json')).items()}
    except OSError: ref = {}
    for i, z in enumerate(zs):
        ox, oy = (i % n) * W + 40, (i // n) * H + int(1.75 * S)
        for g in np.arange(0, 3.5, .1): cv2.line(im, (int(ox + g * S), oy - int(1.7 * S)), (int(ox + g * S), oy + int(1.3 * S)), (235, 235, 235) if round(g * 10) % 5 else (180, 200, 180), 1)
        for g in np.arange(-1.3, 1.71, .1): cv2.line(im, (ox, int(oy - g * S)), (ox + int(3.45 * S), int(oy - g * S)), (235, 235, 235) if round(g * 10) % 5 else (180, 200, 180), 1)
        for k, q in ref.items():
            if abs(k - z) < .06: cv2.polylines(im, [np.round(np.stack([ox + q[:, 0] * S, oy - q[:, 1] * S], 1) * 16).astype(np.int32)], False, (230, 150, 60), 2, cv2.LINE_AA, 4)
        P, s, f = outline(z); cv2.polylines(im, [np.round(np.stack([ox + P[:, 0] * S, oy - P[:, 1] * S], 1) * 16).astype(np.int32)], False, (30, 30, 30), 2, cv2.LINE_AA, 4)
        if ZI < z < ZD:
            X, Y = np.meshgrid(np.arange(.8, 2.1, .01), np.arange(-1, .7, .01)); import contourpy
            for L in contourpy.contour_generator(X[0], Y[:, 0], nac_d(z, X, Y)).lines(0.): cv2.polylines(im, [np.round(np.stack([ox + L[:, 0] * S, oy - L[:, 1] * S], 1) * 16).astype(np.int32)], True, (60, 120, 200), 1, cv2.LINE_AA, 4)
        for k, v in f.items(): x, y = at(P, s, v); cv2.circle(im, (int(ox + x * S), int(oy - y * S)), 4, (0, 0, 220), -1); cv2.putText(im, k, (int(ox + x * S) + 5, int(oy - y * S) - 5), 0, .5, (0, 0, 220), 1, cv2.LINE_AA)
        cv2.putText(im, f'z={z}', (ox + W - 150, oy - int(1.55 * S)), 0, .7, (200, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(out, im)
