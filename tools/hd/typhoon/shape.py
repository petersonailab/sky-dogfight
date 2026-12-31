"""Eurofighter Typhoon (single-seater): the shape of the airframe. Outlines were read off a three-view drawing by program (side, plan from above and below, front), the cross-sections off
two other drawings; where they disagree the side view counts. Lips of the air intake, wing root and tail were checked against photographs.

Frame while building: metres, x right, y up, z aft of the tip of the radome (y = 0 at the tip); 15.96 m from the tip to the rear corner of the fin, span 10.95 m over the pods.
Two stretches: the forebody alone (z < ZD; the wide air intake under it is a part of its own, airframe.py) and the body with air ducts and engines (ZD .. ZN). There the section is made of a dome (cockpit,
shoulders, at last round the two engines), the box with the ducts under it whose lower corners carry the half-buried missiles, and the root of the wing, whose leading edge grows out of the upper corner of the intake."""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, d_super, d_poly, softened, smin, put, arc, at, near, cross_x

ZWS, ZG0, ZG1 = 2.25, 2.40, 6.19                 # foot of the windscreen; glass
ZD = 5.02                                        # here the intake has joined the body
XR, ZH, XF, ZN = 1.56, 12.165, 1.268, 13.68       # root of the wing, hinge of the flaperons at the root, side of the fairing behind it, rear end of the painted body
ZT = 13.115                                      # trailing edge at the root
NOZ = np.array([.4875, -.108])                   # centre of the right nozzle
MSL = [((.863, -.8145, 5.12), (1.0005, -.766, 8.99)), ((1.007, -.789, 9.80), (1.090, -.528, 13.62))]          # hollows of the half-buried missiles on the lower corners of the body: front and rear end of the axis. They follow the body, so the missiles hang a little askew
RM, OUT = .105, np.array([.42, -.9075])          # radius; direction in which they are open

# ---------------------------------------------------------------- outline in the side view with canopy and spine; bottom of the forebody
TOP = {0: .004, .003: .010, .01: .018, .03: .034, .07: .058, .166: .097, .287: .154, .469: .233, .68: .314, .922: .402, 1.194: .493, 1.496: .580, 1.799: .656, 2.041: .701, 2.16: .720, ZWS: .752, 2.31: .784, 2.403: .838, 2.645: .964, 2.947: 1.115, 3.25: 1.267, 3.49: 1.372, 3.703: 1.445, 3.915: 1.499,
       4.157: 1.542, 4.398: 1.552, 4.64: 1.542, 4.912: 1.502, 5.215: 1.436, 5.517: 1.369, 5.819: 1.303, 6.122: 1.240, 6.424: 1.188, 6.877: 1.125, 7.482: 1.052, 8.087: .995, 8.691: .940, 9.296: .900, 9.9: .866, 10.505: .828, 11.11: .786, 11.865: .735, 12.168: .720, 12.77: .714, 13.68: .714}
BOT = {0: -.004, .003: -.009, .01: -.013, .03: -.017, .07: -.021, .166: -.030, .287: -.057, .469: -.097, .68: -.133, .922: -.169, 1.194: -.196, 1.496: -.218, 1.8: -.230, 2.04: -.233, 2.4: -.231, 2.95: -.227, 3.25: -.216, 3.55: -.200, 3.9: -.188, 4.3: -.182, ZD: -.180}
HALF_W = {0: .004, .003: .010, .01: .017, .03: .029, .07: .047, .196: .092, .378: .150, .589: .218, .892: .296, 1.194: .366, 1.496: .423, 1.799: .469, 2.101: .511, 2.403: .550, 2.706: .583, 3.038: .614, 3.46: .662, 3.85: .707, 4.2: .728, 4.55: .744, 4.97: .774, 5.275: .792, 5.73: .822, 6.2: .856, 6.64: .883, 7.09: .900, 7.845: .925,
          8.3: .943, 8.75: .964, 9.2: .989, 9.8: 1.013, 10.4: 1.040, 11.0: 1.066, 11.47: 1.079, 12.1: 1.088, 12.5: 1.084, 13.07: 1.072, 13.35: 1.058, 13.56: 1.044, ZN: 1.036}          # half width of forebody and dome, from above
WIDE_Y = {0: 0., .166: .033, .469: .068, .922: .117, 1.496: .181, 2.04: .234, 2.4: .272, 2.8: .295, 3.2: .284, 3.55: .262, 4.5: .234, 5.0: .200, 5.7: .140, 6.3: .110, 7.0: .078, 7.7: .050, 8.5: .0, 9.9: -.032, 11.2: -.062, 12.85: -.098, ZN: -.108}          # height of its widest place
# ---------------------------------------------------------------- foot of canopy and spine on the dome (half width, height); exponent of the dome above and below its widest place; half width of its flat top (far aft: centre of the round engine bay)
FOOT_X = {ZWS: 0., 2.253: .040, 2.26: .075, 2.28: .125, 2.31: .172, 2.36: .222, 2.45: .285, 2.6: .360, 2.8: .425, 3.0: .465, 3.4: .507, 3.8: .528, 4.3: .538, 4.8: .531, 5.2: .506, 5.6: .462, 5.9: .420, 6.2: .383, 6.6: .352, 7.2: .338, 7.8: .322, 8.5: .275, 9.3: .240, 10.5: .216, 11.5: .207, 12.85: .200, 13.4: .172, ZN: .155}
FOOT_Y = {ZWS: .745, 2.4: .752, 3.0: .753, 3.4: .760, 3.85: .786, 4.46: .825, 4.97: .842, 5.5: .838, 5.8: .828, 6.424: .804, 6.877: .792, 8.087: .753, 8.691: .735, 9.296: .713, 9.9: .692, 10.505: .665, 10.958: .644, 11.412: .617, 11.865: .593, 12.168: .572, 12.47: .552, 12.772: .529, 13.226: .490, ZN: .440}
NU = {0: 2., 5.3: 2., 6.3: 2.25, 7.0: 2.4, 7.7: 2.55, 8.5: 2.62, 10.0: 2.55, 11.2: 2.45, 12.0: 2.3, 12.85: 2.1, 13.4: 2., ZN: 2.}
ND = {0: 2., 2.4: 2., 2.9: 2.1, 3.5: 2.4, 4.5: 2.55, ZD: 2.55, 6.5: 2.5, 8.5: 2.4, 11.0: 2.2, 12.85: 2., ZN: 2.}
EX = {8.0: 0., 8.7: .02, 9.9: .15, 11.2: .29, 12.0: .385, 12.85: .455, 13.4: .482, ZN: .4875}
DOME_B = {ZD: -.180, 5.4: -.225, 6.0: -.36, 6.6: -.48, 8.5: -.56, 9.9: -.62, 11.2: -.65, 12.0: -.665, 12.85: -.682, 13.23: -.683, ZN: -.657}          # its bottom (hidden in the box until far aft)
# ---------------------------------------------------------------- canopy, further aft the spine: exponent
CAN_N = {ZWS: 2., 3.0: 2.05, 3.5: 2.3, 4.0: 2.25, 4.6: 2.2, 5.3: 2.1, 6.3: 2., 7.7: 1.95, 8.6: 1.75, 10.5: 1.7, ZN: 1.8}
# ---------------------------------------------------------------- the box with the air ducts: bottom at the centre and in the middle of a duct (place of that), lower corner before it is rounded, distance over which it is rounded, upper corner of its side
BOX_C = {ZD: -.972, 5.2: -.930, 5.5: -.905, 6.1: -.895, 7.5: -.874, 8.7: -.838, 9.9: -.785, 10.5: -.748, 11.2: -.693, 12.0: -.625, 12.85: -.555, 13.3: -.500, ZN: -.435}
BOX_L = {ZD: -.972, 5.2: -.930, 5.5: -.905, 6.1: -.895, 7.5: -.874, 8.7: -.842, 9.9: -.814, 10.5: -.793, 11.41: -.760, 12.47: -.728, 12.85: -.700, 13.23: -.672, ZN: -.630}
BOX_E = {ZD: 0., 7.5: .02, 8.7: .20, 9.9: .36, 11.2: .46, 12.85: .478, ZN: .4875}
CORNER_X = {ZD: .876, 5.4: .908, 5.7: .940, 6.1: .971, 6.3: .985, 7.0: 1.018, 7.7: 1.052, 8.5: 1.092, 9.7: 1.140, 11.2: 1.172, 12.2: 1.160, 12.85: 1.085, 13.3: .960, ZN: .800}
CORNER_Y = {ZD: -.812, 5.7: -.800, 6.3: -.790, 7.7: -.768, 8.5: -.752, 9.9: -.712, 11.2: -.655, 12.2: -.590, 12.85: -.530, 13.3: -.470, ZN: -.400}
CORNER_R = {ZD: .045, 5.4: .065, 6.3: .085, 8.5: .10, 11.2: .13, 12.85: .16, ZN: .16}
SIDE_X = {ZD: .786, 5.4: .842, 5.7: .889, 5.85: .911, 6.3: .970, 7.0: 1.030, 7.7: 1.087, 8.5: 1.140, 9.9: 1.200, 11.2: 1.240, 12.2: 1.215, 12.85: 1.120, 13.3: .980, ZN: .80}
SIDE_Y = {ZD: -.250, 5.3: -.262, 5.5: -.280, 5.68: -.306, 5.82: -.334, 6.0: -.350, ZN: -.350}
# ---------------------------------------------------------------- hollows: foot of canopy and spine, dome against box and wing (above), box against wing (below)
KC = {ZWS: .008, 3.0: .014, 5.6: .016, 6.6: .030, 9.0: .040, ZN: .04}
KV = {ZD: .030, 5.3: .06, 5.7: .10, 6.2: .12, 11.0: .10, 12.85: .05, ZN: .03}
KU = {5.6: .03, 6.0: .09, 6.5: .13, 7.1: .15, 8.3: .16, 9.2: .19, 10.4: .23, 11.9: .24, 12.6: .20, 13.2: .13, 13.5: .08, ZN: .05}
KL = {5.80: .001, 5.86: .002, 5.90: .022, 5.95: .085, 6.0: .158, 6.07: .262, 6.10: .31, 6.2: .36, 6.45: .36, 7.0: .28, 7.8: .16, 11.0: .12, 11.9: .065, ZH: .045, 12.5: .075, 12.85: .11, 13.2: .12, ZN: .05}          # (height of the flat facet that takes the corner off)
POST = {ZD: .700, 5.2: .745, 5.4: .780, 5.7: .808, 6.2: .84, ZN: .84}          # what fills the slot between the forebody and the intake: half width
_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, w=HALF_W, yw=WIDE_Y, fx=FOOT_X, fy=FOOT_Y, nu=NU, nd=ND, ex=EX, db=DOME_B, cn=CAN_N, bc=BOX_C, bl=BOX_L, be=BOX_E, cx=CORNER_X, cy=CORNER_Y, cr=CORNER_R, sx=SIDE_X, sy=SIDE_Y, kc=KC, kv=KV, ku=KU, kl=KL, po=POST).items()}


# ---------------------------------------------------------------- wing: a delta with 53 degrees of sweep. Its leading edge begins at the upper corner of the intake with the rounded cover of the missile warner; the lower side is almost flat
XT = 5.36                                        # wing tip, where the pod begins
_fx, _fz = np.array([.40, .900, .932, .970, 1.006, 1.040, 1.072, 1.100, 1.125, 1.142, 1.162, 1.190, 1.224]), np.array([5.30, 5.800, 5.820, 5.840, 5.863, 5.893, 5.930, 5.972, 6.022, 6.066, 6.121, 6.202, 6.2990])
_front = K(dict(zip(_fx, _fz)))
def wing_le(x): x = np.asarray(x, float); return np.where(x < 1.224, _front(np.minimum(x, 1.224)), 6.424 + (x - 1.321) / .7795)
def edge_front(z): return float(np.interp(z, *_edge)) if z < 6.299 else 1.321 + (z - 6.424) * .7795
_q = np.linspace(.40, 1.224, 400); _edge = (_front(_q), _q)
def wing_te(x): return ZT - (np.asarray(x, float) - 1.28) * .0500
def hinge(x): return ZH + np.maximum(np.asarray(x, float) - XR, 0) * .0745
_ley, _tey, _cam, _thk = K({.9: -.345, 1.3: -.360, 1.6: -.366, 3.3: -.366, XT: -.362}), K({.9: -.415, 1.6: -.410, 3.3: -.355, XT: -.300}), K({.9: .125, 1.4: .118, 2.0: .092, 2.8: .062, 3.8: .034, XT: .012}), K({.9: .315, 1.3: .312, 1.6: .300, 2.4: .244, 3.3: .184, 4.3: .118, 4.9: .082, XT: .062})


def camber(f): f = np.clip(f, 0, 1); return np.where(f < .30, 1 - ((.30 - np.minimum(f, .30)) / .30) ** 2, 1 - ((np.maximum(f, .30) - .30) / .70) ** 1.5)


def wing_y(x, z):
    """upper and lower surface of the wing"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); le = wing_le(x); c = wing_te(x) - le; f = np.clip((z - le) / c, 0, 1); d = np.clip(z - le, 0, None); m = lerp(_ley(x), _tey(x), f) + _cam(x) * camber(f)
    h = .5 * _thk(x) * G.foil(f) + .0032 * G.tail_edge(f); b = (1 - smooth(1.20, 1.60, x)) * (1 - smooth(.25, 1.1, d)) * .090 * np.sqrt(np.clip(1 - (1 - np.minimum(d / .14, 1)) ** 2, 0, 1)); h = np.sqrt(h * h + b * b); return m + h, m - h          # (b: blunt front of the missile warner's cover)


# ---------------------------------------------------------------- fairing beside the engine bay behind the hinge of the flaperons, it ends as a rounded body behind the trailing edge
FAIR_X = {ZH: XF, 13.30: XF, 13.40: 1.260, 13.48: 1.240, 13.55: 1.200, 13.61: 1.140, 13.65: 1.080, ZN: 1.036}
FAIR_U = {ZH: 0., 12.5: -.313, 12.85: -.326, 13.3: -.322, 13.5: -.316, ZN: -.312}          # upper and lower corner of its side (the first value: that of the wing)
FAIR_L = {ZH: 0., 12.5: -.424, 12.85: -.430, 13.3: -.430, 13.5: -.420, ZN: -.400}
_u, _l = wing_y(XF, ZH); FAIR_U[ZH], FAIR_L[ZH] = float(_u), float(_l); _t.update(ax=K(FAIR_X), au=K(FAIR_U), al=K(FAIR_L)); ZW = float(wing_le(XR)); ZE = 5.80          # leading edge at the root; there it leaves the side of the intake


# ---------------------------------------------------------------- shapes in the plane of a section
def edge(z):
    """the outer edge: leading edge in front of the wing's root, the root itself, side of the fairing: x, upper and lower height"""
    if z < ZW: x = edge_front(z); y = float(_ley(x)); return x, y, y
    if z <= ZH: u, l = wing_y(XR, z); return XR, float(u), float(l)
    return float(_t['ax'](z)), float(_t['au'](z)), float(_t['al'](z))


def dome(z, X, Y):
    t = lambda k: float(_t[k](z)); w, yc, e, n = t('w'), t('yw'), t('ex'), t('nu')
    if z <= ZWS: up = t('top') - yc
    else: q = max(t('fx') - e, 0) / (w - e); up = (t('fy') - yc) / (1 - q ** n) ** (1 / n)
    dn = yc - (t('bot') if z <= ZD else t('db')); return d_super(np.where(Y >= yc, np.maximum(X - e, 0), np.abs(X - e)), Y, 0, yc, w - e, max(up, .003), max(dn, .003), n, t('nd'))


def canopy_d(z, X, Y):
    t = lambda k: float(_t[k](z)); y0 = t('fy') - .06; h = t('top') - y0; n = t('cn'); q = max(1 - (.06 / h) ** n, .02) ** (1 / n); return d_super(X, Y, 0, y0, max(t('fx'), .004) / q, h, .30, n, 2.)


def box_bottom(z, x):
    """height of the box's underside: one shallow curve in front, further aft it follows the two engines"""
    t = lambda k: float(_t[k](z)); c, l, e, cx, cy = t('bc'), t('bl'), t('be'), t('cx'), t('cy'); x = np.asarray(x, float); a = np.clip((x - e) / (cx - e), 0, None); return np.where(x < e, lerp(c, l, smooth(0, max(e, 1e-6), x)), l + (cy - l) * a ** 2.)


def box(z, X, Y):
    t = lambda k: float(_t[k](z)); cx, cy, r, sx, sy = t('cx'), t('cy'), t('cr'), t('sx'), t('sy'); b = float(box_bottom(z, cx - r)); a = np.array([cx - r, b]); p = np.array([cx, cy]); s = np.array([sx, sy]); u = (s - p) / np.hypot(*(s - p)); q = np.linspace(0, 1, 9)[:, None]
    c = (1 - q) ** 2 * a + 2 * q * (1 - q) * p + q ** 2 * (p + u * r); x = np.linspace(-.3, cx - r, 34)[:-1]; return d_poly(X, Y, np.concatenate([[(-.3, sy - .03)], [(sx - .16, sy + .006), (sx - .015, sy), (sx, sy - .016)], c[::-1], np.stack([x, box_bottom(z, np.abs(x))], 1)[::-1]]))


def root(z, X, Y):
    """the wing between the body and its edge, further aft the fairing"""
    xe, u, l = edge(z)
    if z <= ZH: x = xe - (xe - .45) * np.linspace(0, 1, 40) ** 2; a, b = wing_y(x, z); P = np.concatenate([np.stack([x, a], 1), np.stack([x, b], 1)[::-1]])
    else: x = np.linspace(xe, .45, 24); a, b = wing_y(x, ZH); g = float(smooth(ZH, 12.8, z)); a, b = lerp(a - a[0] + u, u + .22 * (xe - x), g), lerp(b - b[0] + l, l - .11 * (xe - x), g); P = np.concatenate([np.stack([x, a], 1), np.stack([x, b], 1)[::-1]])          # (it begins as the wing ends)
    return d_poly(X, Y, P)


def facet(z, X, Y, b, w):
    """plane of the facet between the side of the box (distance b) and the lower side of the wing (distance w)"""
    xe, u, l = edge(z); kv = float(_t['kl'](z)); kh = min(kv, max(xe - float(_t['sx'](z)) - .012, .002)); a = 1 / kh, 1 / kv; m = (np.add(*wing_y(np.minimum(X, xe), z)) if z <= ZH else u + l) / 2; return np.where(Y < m, (b * a[0] + w * a[1] - 1) / np.hypot(*a), 9.)


def well(x, y):
    """distance from the middle of a hollow, which is open outwards: a half circle with straight sides"""
    a, c = x * OUT[0] + y * OUT[1], x * OUT[1] - y * OUT[0]; return np.where(a > 0, np.abs(c), np.hypot(a, c))


def axis(m, z): (x0, y0, a), (x1, y1, c) = m; t = (z - a) / (c - a); return lerp(x0, x1, t), lerp(y0, y1, t)
def depth(z, m): return RM * float(np.sqrt(np.clip(1 - (1 - min((z - m[0][2]) / .34, (m[1][2] - z) / .13, 1)) ** 2, 0, 1)))          # radius of a hollow at z: its front end is pointed, its rear end round


def lips(z):
    """the two edges of the missile's hollow, outer (upper) and inner one, exactly where its wall comes out of the body; None: no hollow here"""
    for m in MSL:
        if m[0][2] < z < m[1][2]:
            (x, y), r = axis(m, z), depth(z, m); e = np.array([OUT[1], -OUT[0]]); q = np.linspace(.36, 0, 91)[:-1, None]; w = np.radians(np.linspace(-90, 90, 91))[:, None]; p = np.concatenate([q * OUT - r * e, -r * np.cos(w) * OUT + r * np.sin(w) * e, q[::-1] * OUT + r * e]) + [x, y]; f = section_field(z, p[:, 0], p[:, 1], False); i = np.flatnonzero(f < 0)
            if len(i) < 3 or i[0] == 0 or i[-1] == len(p) - 1: return None
            u = lambda j, k: p[j] + (p[k] - p[j]) * (f[j] / (f[j] - f[k])); return u(i[0] - 1, i[0]), u(i[-1] + 1, i[-1])
    return None


def section_field(z, X, Y, hollow=True):
    """distance to the outline of the section at z (right half and centre)"""
    d = dome(z, X, Y)
    if z > ZWS: d = smin(d, canopy_d(z, X, Y), float(_t['kc'](z)))
    if z <= ZD: return d
    b = box(z, X, Y); t = lambda k: float(_t[k](z)); q = t('po')
    if z < 7: d = smin(d, d_poly(X, Y, np.array([(-.3, .10), (q - .10, .10), (q, -.05), (q, -.40), (-.3, -.40)])), float(np.interp(z, [ZD, 5.6], [.07, .018])))
    e = smin(d, b, t('kv'))
    if z > ZE + .002: w = root(z, X, Y); e = np.minimum(np.minimum(e, smin(d, w, t('ku'))), np.minimum(b, facet(z, X, Y, b, w)))
    if z > 12.2: q = np.array([(-.3, -.15), (.30, -.15), (.18, t('bc') + .035), (.0, t('bc')), (-.3, t('bc'))]); e = smin(e, d_poly(X, Y, q), .10 * float(1 - smooth(13.2, ZN, z)) + .04)
    if hollow:
        for m in MSL:
            if m[0][2] < z < m[1][2]: x, y = axis(m, z); e = np.maximum(e, depth(z, m) - well(X - x, Y - y))
    return e


_cache = {}


def section(z, h=.006, hollow=True):
    """outline of the section from the top centre to the bottom centre: dense polyline (n, 2)"""
    top, f = float(_t['top'](z)), lambda X, Y: section_field(z, X, Y, hollow)
    if z <= ZD: w, b = float(_t['w'](z)), float(_t['bot'](z)); h = min(h, max(.0006, .03 * w)); return G.trace(f, w + 6 * h, b - 6 * h, top + 6 * h, h)
    xe, u, l = edge(z); lo = min(float(_t['bc'](z)), float(_t['bl'](z)), float(_t['db'](z))) - .05
    q = lips(z) if hollow else None; cut = (lambda P: put(put(P, q[:1], .007), q[1:], .007)) if q else (lambda P: P)
    if z <= ZE + .01: return cut(G.trace(f, 1.1, lo, top + .05, h))
    P = cut(G.trace(lambda X, Y: np.maximum(f(X, Y), np.where(Y > l - .12, X - xe, -9.)), max(xe, float(_t['cx'](z))) + .05, lo, top + .05, h)); return put(P, [(xe, u), (xe, l)] if u - l > .003 else [(xe, u)], .010 if z > ZW else .006)


# ---------------------------------------------------------------- glass
GLASS_X = {ZG0: 0., 2.402: .028, 2.408: .058, 2.42: .092, 2.44: .130, 2.47: .172, 2.52: .222, 2.60: .285, 2.70: .338, 2.82: .383}          # lower edge of the glass: half width in front ...
GLASS_Y = {2.45: .778, 2.60: .800, 2.80: .818, 3.2: .826, 3.6: .832, 3.76: .852, 4.1: .884, 4.46: .915, 5.06: .970, 5.45: 1.012, 5.70: 1.050, 5.90: 1.090}           # ... height along the side ...
GLASS_R = {5.55: .440, 5.70: .402, 5.82: .362, 5.92: .312, 6.00: .260, 6.07: .200, 6.12: .146, 6.155: .096, 6.175: .058, 6.186: .027, ZG1: 0.}                              # ... half width at the back
_gx, _gy, _gr = K(GLASS_X), K(GLASS_Y), K(GLASS_R)


def glass_foot(P, s, z):
    """arc length of the glass's lower edge: soft minimum of its front (or rear) end, given by the half width, and its side, given by the height"""
    if z <= ZG0 or z >= ZG1: return 0.
    m = s[-1] * .5; y = float(_gy(z)); i = np.flatnonzero((P[:, 1] < y) & (s < m)); k = i[0]; t = (P[k - 1, 1] - y) / (P[k - 1, 1] - P[k, 1]) if k else 0; b = float(s[k - 1] + t * (s[k] - s[k - 1])) if k else 0.
    if 2.85 <= z <= 5.50: return b
    a = cross_x(P, s, float((_gx if z < 4 else _gr)(z)), 0, m); return float(smin(np.array(a), np.array(b), min(.08, 1.2 * a))) if b > 0 else a


# ---------------------------------------------------------------- feature points of the outline
def _most(P, s, i, v):
    """arc length of the place where v is largest among the points i (the middle of the flat part, so that it moves evenly from section to section)"""
    k = i[v[i] > v[i].max() - .0012]; k = k[np.abs(s[k] - s[i[np.argmax(v[i])]]) < .12]; return float((s[k[0]] + s[k[-1]]) / 2)


def _deep(P, s, a, b):
    """the deepest point of a hollow between two places of the outline"""
    i = np.flatnonzero((s > a) & (s < b))
    if len(i) < 3: return (a + b) / 2
    p, q = at(P, s, a), at(P, s, b); d = (q - p) / np.hypot(*(q - p)); return _most(P, s, i, (P[:, 0] - p[0]) * d[1] - (P[:, 1] - p[1]) * d[0])


def missile(z):
    """the axis of the missile that the corner of the box carries at z (between the two: on the way from one to the other)"""
    a, b = MSL; g = float(smooth(a[1][2], b[0][2], z)); p, q = axis(a, z), axis(b, z); return lerp(p[0], q[0], g), lerp(p[1], q[1], g)


FAIR = K({ZE: 1.0, 6.2: 1.06, 7.09: 1.232, 8.3: 1.262, 8.75: 1.330, 9.2: 1.395, 9.8: 1.465, 10.4: 1.500, 11.7: 1.500, ZH: 1.262})          # line on the root of the wing up to which the hollow beside the body reaches


def outline(z):
    """outline at z with the arc lengths of its feature points: T top, G lower edge of the glass, S foot of canopy and spine, W widest place of the dome, B bottom; behind ZD also V where the filling of the slot begins, J the hollow between body and wing, X a line on the wing's root,
    E upper and E2 lower edge (R and R2 close to them, for its rounded front), Y and N the edges of the facet under the wing, M and Q outer and inner edge of the missile's place; in front of ZD V is the place on the forebody where that will be"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    P = section(z); s = arc(P); f = {'T': 0., 'B': float(s[-1])}; f['G'] = glass_foot(P, s, z)
    if z <= ZD:
        f['W'] = _most(P, s, np.arange(len(P)), P[:, 0]); f['S'] = cross_x(P, s, float(_t['fx'](z)), 0, f['W'] * .95) if z > ZWS else 0.; f['V'] = f['W'] + (f['B'] - f['W']) * _slot()
    else:
        if z <= ZE + .01: i = np.flatnonzero(P[:, 1] < float(_t['sy'](z)) + .02); f['E'] = f['E2'] = near(P, s, (float(_t['sx'](z)), float(_t['sy'](z)) - .006))
        else: xe, u, l = edge(z); f['E'] = near(P, s, (xe, u)); f['E2'] = near(P, s, (xe, l), f['E'] + 1e-6) if u - l > .003 else f['E']
        q = lips(z)
        if q: f['M'], f['Q'] = near(P, s, q[0], f['E2']), near(P, s, q[1], f['E2'])
        else: ax, ay = missile(z); j = int(np.argmin(np.hypot(P[:, 0] - ax, P[:, 1] - ay) + 9 * ((P[:, 1] > -.36) | (s < f['E2'])))); f['M'], f['Q'] = float(s[j]) - .03, float(s[j]) + .03
        if f['Q'] - f['M'] < .06: m = (f['Q'] + f['M']) / 2; f['M'], f['Q'] = m - .03, m + .03
        if f['M'] < f['E2'] + .10: m = f['E2'] + .10 - f['M']; f['M'], f['Q'] = f['M'] + m, f['Q'] + m
        w, yw = float(_t['w'](z)), float(_t['yw'](z)); i = np.flatnonzero((s < f['E']) & (P[:, 1] < yw + .14) & (P[:, 1] > yw - .02)); f['W'] = near(P, s, (w, yw + .03), 0, f['E']); f['S'] = cross_x(P, s, float(_t['fx'](z)), 0, f['W'])
        f['J'] = float(np.clip(_deep(P, s, f['W'], f['E']), f['W'] + .02, f['E'] - .02)) if f['E'] - f['W'] > .06 else (f['W'] + f['E']) / 2
        g = float(smooth(5.35, 5.75, z)); v = lerp(f['W'], f['J'], .5); f['V'] = lerp(min(cross_x(P, s, float(_t['po'](z)) + .006, f['W'], f['J']), f['J'] - .03) if g < 1 else v, v, g)
        x = at(P, s, f['E'])[0]; q = float(FAIR(z)); f['X'] = cross_x(P, s, q, f['J'], f['E']) if q < x - .03 and z > 6.2 else lerp(f['J'], f['E'], .5); lo = f['M'] - f['E2']
        g = float(smooth(5.3, ZE, z)); f['N'] = f['E2'] + lo * lerp(.55, .07, g); f['Y'] = f['E2'] + lo * lerp(.30, .035, g)          # (they gather at the front end of the wing)
        if z > ZE + .01:          # both edges of the facet
            b = box(z, P[:, 0], P[:, 1]); w = root(z, P[:, 0], P[:, 1]); i = np.flatnonzero((np.abs(facet(z, P[:, 0], P[:, 1], b, w)) < 1.5e-3) & (s > f['E2']) & (s < f['M'] - .002)); y, n = (float(s[i[0]]), float(s[i[-1]])) if len(i) > 2 else (_deep(P, s, f['E2'], f['M']),) * 2
            f['N'] = float(np.clip(n, f['E2'] + .045 * lo, f['M'] - .05 * lo)); f['Y'] = float(np.clip(y, f['E2'] + .02 * lo, f['N'] - .015 * lo))
        f['R'] = f['E'] - min(.055, .4 * (f['E'] - f['X'])); f['R2'] = f['E2'] + min(.055, .4 * (f['Y'] - f['E2']))
    _cache[key] = (P, s, f); return _cache[key]


_slt = []


def _slot():
    """where on the forebody's underside the filling of the slot above the intake begins at ZD (fraction of the way from its widest place to the bottom)"""
    if not _slt: Q, a, g = outline(ZD + 1e-4); P = section(ZD); s = arc(P); w = float(s[int(np.argmax(P[:, 0]))]); _slt.append((near(P, s, at(Q, a, g['V']), w) - w) / (s[-1] - w))
    return _slt[0]


if __name__ == '__main__':          # pictures of cross-sections: shape.py out.png columns z...
    import sys, cv2
    out = sys.argv[1]; n = int(sys.argv[2]); zs = [float(a) for a in sys.argv[3:]]; S = 250; W, H = int(1.95 * S), int(2.85 * S); im = np.full((H * ((len(zs) + n - 1) // n), W * n, 3), 255, np.uint8)
    # points read off the drawings' sections: centre column, scale, height of the first row, points in pixels
    A, B = (.0255, 1), (.0265, 1)
    REF = {2.1: (.0255, 98.7, -.10, 17.5, [(17.5, 65.5), (25, 67.5), (31, 73), (35.5, 80), (37, 85), (36.2, 90), (33, 96), (28, 100.5), (22, 103.5), (17.5, 104)]),
           3.5: (.0255, 98, -.03, 115, [(115, 39.2), (121, 40.5), (127, 44.5), (131, 49), (133, 54), (133.4, 60), (133.8, 63.5), (136, 69), (138.5, 76), (140, 84), (139, 90), (136, 95), (130, 98.7), (124, 100.8), (115, 101.8)]),
           4.5: (.0255, 97.5, -.045, 162.5, [(162.5, 34.3), (170, 36), (176, 40.5), (180, 46), (181.8, 53), (182, 60), (186, 67), (189, 75), (190, 84), (189, 91), (186, 95.7), (180, 99.2), (174, 101), (162.5, 102)]),
           6.3: (.0265, 407.5, -.06, 90.4, [(90.4, 359.3), (96, 360.5), (100, 364.5), (102, 369), (102.7, 372.5), (108, 374.3), (114, 379), (118, 385), (121, 393), (122.7, 401), (123.5, 406), (126, 409.3), (130, 409.7), (130, 415.5), (127.5, 416.5), (128.3, 429), (90.4, 437.5), (105, 436.5), (122, 434.3)]),
           7.7: (.0265, 404.8, -.06, 15.8, [(15.8, 362.5), (21, 363.5), (25.5, 367), (28, 372), (29, 374.2), (36, 375.5), (43, 379), (48, 385), (50.5, 392), (51.5, 401), (54, 404.8), (61, 405.7), (61.5, 416.5), (57, 418), (56.5, 426), (15.8, 434.5), (30, 433.2), (50, 430.8)]),
           8.6: (.0265, 85.5, -.06, 670, [(670, 46.3), (675, 47.5), (678.5, 52), (680, 55), (690, 56.3), (698, 60.3), (703.5, 66.5), (707, 75), (707.8, 83), (709.5, 86.5), (720, 87.6), (720, 100), (712.5, 100.6), (712, 108), (670, 111.6), (690, 111), (705, 109.4)]),
           11.2: (.0265, 84.5, -.06, 596.5, [(604.5, 58.7), (617, 59.2), (625, 61.5), (631, 66.5), (635, 74), (636.4, 82), (636.6, 89), (640, 92.6), (650, 93.4), (650, 99.5), (644.5, 100), (643.5, 104), (596.5, 107.6), (605, 109), (614, 109.7), (625, 108)]),
           12.85: (.0265, 184.5, -.06, 670, [(670, 145.5), (677.5, 162.5), (688, 162.7), (697, 165), (703.5, 170.5), (708, 178), (709.7, 186), (710, 191.5), (713, 194), (717, 195.8), (716, 198.7), (670, 200.3), (675, 201.5), (681, 205), (688, 206.7), (695, 205.5), (703, 202.5)])}
    pt = lambda ox, oy, q: np.round(np.stack([ox + np.asarray(q)[:, 0] * S, oy - np.asarray(q)[:, 1] * S], 1) * 16).astype(np.int32)
    for i, z in enumerate(zs):
        ox, oy = (i % n) * W + 20, (i // n) * H + int(1.66 * S)
        for g in np.arange(0, 1.85, .1): cv2.line(im, (int(ox + g * S), oy - int(1.62 * S)), (int(ox + g * S), oy + int(1.10 * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        for g in np.arange(-1.1, 1.65, .1): cv2.line(im, (ox, int(oy - g * S)), (ox + int(1.8 * S), int(oy - g * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        if z in REF:
            m, y0, h0, x0, q = REF[z]
            for a, b in q: cv2.circle(im, (int(ox + (a - x0) * m * S), int(oy - (h0 + (y0 - b) * m) * S)), 4, (230, 150, 0), 1, cv2.LINE_AA)
        P, s, f = outline(z); cv2.polylines(im, [pt(ox, oy, P)], False, (30, 30, 30), 2, cv2.LINE_AA, 4)
        for k, v in f.items(): x, y = at(P, s, v); cv2.circle(im, (int(ox + x * S), int(oy - y * S)), 3, (0, 0, 220), -1); cv2.putText(im, k, (int(ox + x * S) + 4, int(oy - y * S) - 4), 0, .45, (0, 0, 220), 1, cv2.LINE_AA)
        cv2.putText(im, f'z={z}', (ox + W - 130, oy - int(1.5 * S)), 0, .6, (200, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(out, im)
