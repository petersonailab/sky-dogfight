"""Rafale C (F3-R): the shape of the airframe. Measured on three drawings with cross-sections (two of the two-seater, one of the rear and the underside); the canopy
and the back of the single-seater come from a photograph whose camera was worked out from known points. The drawings show the rear of the body far too wide and the
engines 1.47 m apart; a photograph of the underside, straightened in the same way, and a close-up of the nozzles give 1.0 m, so from z = 7 aft the widths follow the photographs.

Frame while building: metres, x right, y up, z aft of the tip of the radome (y = 0 at the tip).
Two stretches: the fuselage alone (z < ZD; the air intakes under its shoulders are parts of their own, airframe.py) and the body with air ducts, engines and the
roots of the wings (ZD .. ZN). The gap between intake and fuselage is filled up little by little behind ZD."""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, d_super, d_poly, softened, smin, arc, at, near, cross_x

ZI, ZD, ZC, ZN = 4.99, 5.55, 7.0, 13.62          # foremost point of the intakes' lips; the gap begins to close; end of the 'front' paint chart; rear end of the engine bays
ZW, ZH, XR, XF = 7.75, 12.05, 1.88, 1.325        # leading edge at the root, hinge of the elevons, wing root, side of the fairing at the hinge
ZWS, ZG0, ZG1 = 2.34, 2.415, 6.16                # foot of the windscreen, glass
NOZ = np.array([.505, .280])                     # centre of the right nozzle

# ---------------------------------------------------------------- nose
TOP = {0: .004, .003: .009, .01: .015, .03: .025, .07: .041, .15: .072, .3: .124, .5: .195, .75: .285, 1.0: .377, 1.25: .455, 1.4: .505, 1.6: .571, 1.8: .630, 2.0: .678, 2.2: .725, 2.34: .762,
       2.45: .818, 2.6: .903, 3.0: 1.130, 3.5: 1.392, 3.75: 1.486, 4.0: 1.543, 4.25: 1.570, 4.5: 1.572, 4.75: 1.556, 5.0: 1.522, 5.25: 1.478, 5.5: 1.431, 6.0: 1.335, 6.5: 1.250, 7.0: 1.178, 7.5: 1.115, 8.0: 1.060, 8.5: 1.022, 8.9: 1.004, 9.5: 1.0, 13.62: 1.0}
BOT = {0: -.004, .003: -.009, .01: -.013, .03: -.019, .07: -.027, .15: -.038, .3: -.052, .5: -.068, .75: -.098, 1.0: -.125, 1.25: -.155, 1.4: -.170, 1.6: -.185, 1.8: -.199, 2.0: -.213, 2.5: -.255, 3.0: -.288, 3.5: -.310, 4.0: -.325, 4.5: -.338, 5.0: -.355, 5.5: -.372, 6.0: -.383, 7.0: -.392, 8.5: -.392, 9.5: -.385, 10.5: -.350, 11.5: -.290, 12.5: -.205, 13.2: -.125, 13.62: -.060}
HALF_W = {0: .004, .003: .009, .01: .014, .03: .022, .07: .034, .15: .056, .3: .097, .5: .150, .75: .216, 1.0: .270, 1.25: .322, 1.4: .355, 1.6: .395, 1.8: .432, 2.0: .463, 2.25: .497, 2.5: .537, 2.75: .580, 3.0: .640, 3.25: .715, 3.5: .795, 4.0: .955, 4.5: 1.095, 5.0: 1.215, 5.5: 1.285, 6.0: 1.325, 6.5: 1.333, 6.9: 1.310, 7.29: 1.275, 7.5: 1.290, 8.0: 1.35, 8.5: 1.40, 9.5: 1.36, 10.5: 1.30, 11.6: 1.24, 12.1: 1.16, 12.6: 1.02, 13.1: .94, 13.62: .84}          # widest point (behind: the shoulder)
WIDE_Y = {0: 0., .5: .064, 1.0: .126, 1.4: .168, 2.0: .232, 2.5: .285, 3.0: .355, 3.55: .450, 4.0: .505, 4.5: .560, 5.2: .612, 5.6: .630, 6.4: .630, 6.8: .600, 7.2: .530, 7.6: .435, 8.0: .330, 8.5: .215, 8.9: .150, 10: .13, 13.62: .13}
# ---------------------------------------------------------------- the fuselage: a polygon with soft corners. Back beside the canopy (B), shoulder (its widest point is given above), bend of the underside (D), corner of the belly (E)
DECK = {2.0: .672, 2.34: .762, 2.6: .784, 3.0: .798, 3.55: .806, 4.5: .834, 5.2: .858, 6.0: .886, 7.0: .898, 8.0: .890, 8.87: .876, 10: .868, 11: .860, 11.8: .848, 12.4: .815, 12.9: .765, 13.3: .715, 13.62: .670}
BX = {2.0: .22, 2.5: .30, 3.0: .38, 3.55: .44, 4.5: .49, 5.2: .54, 6.0: .62, 6.5: .67, 7.0: .74, 7.5: .84, 8.0: .91, 8.87: .95, 10: .91, 11.5: .82, 12.4: .74, 13.0: .62, 13.62: .45}
BY = {2.0: -.030, 3.0: -.030, 3.55: -.034, 4.5: -.046, 5.2: -.060, 6.0: -.032, 7.0: -.010, 8.0: 0., 13.62: 0.}          # height of B below the middle of the deck
BD = {2.0: .10, 3.55: .10, 5.2: .12, 7: .16, 8: .22, 13.62: .22}
CD = {2.0: .20, 3.0: .28, 3.6: .34, 4.5: .32, 5.2: .29, 6.5: .26, 7.2: .20, 13.62: .20}
DY = {2.0: .010, 3.6: .010, 4.5: -.015, 5.2: -.040, 13.62: -.040}
DX = {2.0: 0., 3.6: 0., 4.0: -.050, 4.5: -.150, 5.0: -.270, 5.4: -.330, 6.5: -.340, 13.62: -.340}          # how far the underside is bent inwards from the straight line between shoulder and belly
EX = {2.0: .20, 3.0: .27, 3.55: .29, 4.5: .30, 5.2: .285, 6.0: .25, 7.0: .24, 13.62: .24}
# ---------------------------------------------------------------- windscreen, canopy, spine: a superellipse on the back (half width, height of its base, exponent)
CAN_W = {2.34: .02, 2.343: .060, 2.35: .102, 2.365: .148, 2.39: .190, 2.43: .228, 2.5: .262, 2.62: .293, 2.8: .322, 3.2: .374, 3.6: .420, 4.0: .450, 4.6: .464, 5.2: .458, 5.6: .444, 6.0: .421, 6.4: .388, 6.8: .345, 7.2: .299, 7.6: .256, 7.95: .228, 8.5: .217, 9.5: .213, 13.62: .205}
CAN_Y = {2.34: .735, 3.0: .765, 3.55: .770, 4.5: .790, 5.2: .800, 6.0: .835, 7.0: .85, 8.0: .84, 11.5: .82, 13.62: .60}
CAN_N = {2.34: 2., 3.3: 2., 3.7: 2.2, 4.3: 2.45, 5.2: 2.5, 6.0: 2.5, 6.8: 2.8, 7.6: 3.6, 8.4: 5.0, 9.0: 6., 13.62: 6.}
# ---------------------------------------------------------------- air duct and engine bay: a superellipse beside the keel (centre, half width, height above and below the centre, exponents)
NX = {4.9: .730, 5.5: .725, 7: .700, 8: .670, 9: .640, 10: .610, 11: .580, 12: .550, 12.8: .527, 13.3: .513, 13.62: .505}
NW = {4.9: .565, 5.5: .580, 7: .605, 8: .598, 9: .582, 10: .560, 11: .532, 12: .492, 12.8: .470, 13.3: .453, 13.62: .443}
NY = {4.9: -.005, 7: 0., 9: 0., 10: .020, 11: .060, 12: .125, 13: .220, 13.62: .280}
NT = {4.9: .470, 6: .500, 7: .540, 9: .700, 10: .800, 11: .848, 12: .850, 12.5: .830, 13.0: .792, 13.3: .762, 13.62: .723}
NB = {4.9: -.468, 5.5: -.486, 7: -.500, 8.5: -.503, 9: -.498, 10: -.468, 11: -.418, 12: -.350, 13: -.258, 13.3: -.214, 13.62: -.163}
NU = {4.9: 2.1, 9: 2.4, 11: 2.8, 12.3: 2.5, 13.2: 2.15, 13.62: 2.}
ND = {4.9: 2.15, 6: 2.2, 9: 2.25, 12: 2.15, 13.62: 2.}
FILL = {ZD: .31, 5.8: .235, 6.1: .15, 6.4: .075, 6.7: .012, 6.9: 0., 7.1: 0.}          # the gap is filled as far as this distance inside the duct's outline
GAP = .062
WEB = {ZD: .30, 5.9: .20, 6.3: .085, 6.65: .022, 6.95: 0., 7.6: 0., 8.0: .03, 8.6: .20}          # the hollow between shoulder and strake is filled as far as this distance below the straight line between the two
# ---------------------------------------------------------------- the strake from the intake's lip to the wing, then the root of the wing, at last the fairing behind the elevon's hinge: its edge
EDGE_X = {5.0: 1.10, 5.2: 1.150, 5.32: 1.225, 5.5: 1.325, 5.8: 1.418, 6.6: 1.608, 7.2: 1.750, ZW: XR}
EDGE_Y = {5.0: .335, 5.5: .290, 6.2: .245, 7.0: .212, ZW: .190}
KU = {5.0: .06, 6.0: .12, 7.0: .20, 8.5: .24, 12: .22, 12.6: .10, 13.1: .045, 13.62: .04}          # hollows between the edge and the back, the edge and the duct, the two ducts
KL = {5.0: .10, 5.5: .20, 6.5: .30, 8.0: .36, 11.5: .34, 12.1: .22, 12.6: .12, 13.1: .06, 13.62: .06}
KG = {5.5: .01, 6.4: .02, 6.9: .06, 7.4: .14, 8.0: .18, 13.62: .16}
_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, w=HALF_W, yw=WIDE_Y, dk=DECK, bx=BX, by=BY, bd=BD, cd=CD, dx=DX, dy=DY, ex=EX, cw=CAN_W, cy=CAN_Y, cn=CAN_N, nx=NX, nw=NW, ny=NY, nt=NT, nb=NB, nu=NU, nd=ND, fill=FILL, web=WEB, ku=KU, kl=KL, kg=KG, eyy=EDGE_Y).items()}
_edge_x = K(EDGE_X)


# ---------------------------------------------------------------- wing: a delta with 48 degrees of sweep, turned down a little; 4.6 % thick
XT = 5.20                                       # wing tip, where the launch rail begins
def wing_le(x): return ZW + (np.asarray(x, float) - XR) * 1.0135
def wing_te(x): return 12.945 - (np.asarray(x, float) - 1.50) * .0850
def wing_tc(x): return np.interp(x, [1.4, 1.88, 3.2, 5.2], [.0465, .0460, .0440, .0480])
def wing_mid(x, f):
    """middle of the wing's section: the outer part is turned down at the front"""
    x = np.asarray(x, float); k = np.clip((x - XR) / (XT - XR), 0, 1.02); return .190 - (x - XR) * .0790 - .020 * k * (1 - f) ** 2 - .034 * (1 - k) * f ** 1.5 + .012 * 4 * f * (1 - f)


def wing_y(x, z):
    """upper and lower surface of the wing"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); le, te = wing_le(x), wing_te(x); c = te - le; f = np.clip((z - le) / c, 0, 1); h = .5 * wing_tc(x) * c * G.foil(f) + .0035 * G.tail_edge(f); m = wing_mid(x, f); return m + h, m - h


# ---------------------------------------------------------------- shapes in the plane of a section
_poly = {}


def fus_poly(z):
    """right half of the fuselage: polygon; the shoulder's corner is moved until its widest point is where the table says"""
    key = round(float(z), 5)
    if key in _poly: return _poly[key]
    t = lambda k: float(_t[k](z)); yt, yb, w, yw = t('dk'), t('bot'), t('w'), t('yw'); B = np.array([t('bx'), yt + t('by')]); E = np.array([t('ex'), yb]); C = np.array([w * 1.12, yw + .045]); C0 = C; f = lambda C: softened([(-.4, yt), B, C, (C + E) / 2 + np.array([t('dx'), t('dy')]), E, (-.4, yb)], [0, t('bd'), t('cd'), .16, .17, 0], 9)
    for _ in range(9 if z < 7.29 else 0): C = C + [w - f(C)[:, 0].max(), 0]
    Q = f(lerp(C, C0, float(smooth(6.7, 7.29, z))))
    _poly[key] = Q; return Q


def round_nose(z, X, Y):
    yw = float(_t['yw'](z)); return d_super(X, Y, 0, yw, float(_t['w'](z)), max(min(float(_t['top'](z)), float(_t['dk'](z)) if z > 2.0 else 9) - yw, .002), max(yw - float(_t['bot'](z)), .002), 2., 2.)


def fuselage(z, X, Y):
    """nose, cockpit and shoulders, further aft the back between the wings"""
    s = float(smooth(1.95, 3.30, z)); d = round_nose(z, X, Y) if s < 1 else None; p = d_poly(X, Y, fus_poly(z)) if s > 0 else None
    return d if p is None else p if d is None else lerp(d, p, s)


def canopy_d(z, X, Y):
    y = float(_t['cy'](z)); return d_super(X, Y, 0, y, float(_t['cw'](z)), max(float(_t['top'](z)) - y, .01), .30, float(_t['cn'](z)), 2.)


def bay(z, X, Y): t = lambda k: float(_t[k](z)); y = t('ny'); return d_super(X, Y, t('nx'), y, t('nw'), t('nt') - y, y - t('nb'), t('nu'), t('nd'))


def edge_x(z): return float(_edge_x(z)) if z < ZW else XR if z <= ZH else float(np.interp(z, [ZH, 12.95, ZN], [XF, 1.303, 1.212]))
def side_x(z): return lerp(1.50, XF, float(smooth(8.0, ZH, z)))          # line on the root of the wing that runs into the side of the fairing
def edge_y(z):
    """upper and lower corner of the outer edge"""
    if z < ZW: y, h = float(_t['eyy'](z)), .0055; return y + h, y - h
    if z <= ZH: u, l = wing_y(XR, z); m, h = (u + l) / 2, max((u - l) / 2, .0055); return float(m + h), float(m - h)
    u, l = wing_y(XF, ZH); w = (z - ZH) / (ZN - ZH); m = lerp((u + l) / 2, .150, w); h = .007 + ((u - l) / 2 - .007) * (1 - float(smooth(ZH, 13.1, z))); return float(m + h), float(m - h)


def strake(z, X, Y):
    """the wedge between the body and its outer edge"""
    x, (u, l) = edge_x(z), edge_y(z)
    if z < ZW: a, b = float(np.interp(z, [5.0, 6.5, ZW], [.50, .40, .16])), .10
    elif z <= ZH: q = np.array([-.03, 0]); (u0, u1), (l0, l1) = wing_y(XR + q, z); a, b = min(max((u0 - u1) / .03, 0), .16), float(np.clip((l1 - l0) / .03, -.3, .10))
    else: a, b = .20, .16
    return d_poly(X, Y, [(.8, u + (x - .8) * a), (x, u), (x, l), (.8, l - (x - .8) * b)])


def web_top(z):
    """where the band above the strake begins at the shoulder: at its widest point, further aft where the back begins to fall off"""
    g = float(smooth(6.3, 8.2, z)); x = lerp(1.322, 1.10, g); Q = fus_poly(z); q = Q[:int(np.argmax(Q[:, 0])) + 1]; return x, min(lerp(.648, .755, g), float(np.interp(x, q[:, 0], q[:, 1])) - .006)


def _soft(z): return .012 + .03 * float(smooth(2.4, 3.2, z)) + .03 * float(smooth(5.6, 7, z))          # size of the hollow at the foot of canopy and spine


def section_field(z, X, Y):
    """distance to the outline of the section at z (right half and centre)"""
    d = fuselage(z, X, Y)
    if z > ZWS: d = smin(d, canopy_d(z, X, Y), _soft(z))
    if z <= ZD: return d
    b = bay(z, X, Y); n = np.maximum(b, GAP - d) if z < 7.1 else b; w = strake(z, X, Y); t = lambda k: float(_t[k](z)); g = float(smooth(6.6, 7.4, z))
    e = np.minimum(smin(d, w, t('ku')), smin(n, w, t('kl')))
    if z < 7.1: e = np.minimum(e, b + t('fill'))
    if g > 0: e = smin(e, smin(d, n, t('kg')), .02 * g)
    if z < 8.6: x, (u, l) = edge_x(z), edge_y(z); q = lerp(.02, .30, float(smooth(6.9, ZW, z))); e = smin(e, d_poly(X, Y, [(.55, .15), (.55, .70), web_top(z), (x - q, u + .006 + (q - .02) * .16), (x - .32, l + .02)]) + t('web'), .05 + .06 * float(smooth(6.5, 7.0, z)))
    return e


def nacelle_field(z, X, Y, edge=True):
    """the intake alone, between its lip and ZD; edge: with the beginning of the strake"""
    n = bay(z, X, Y); return np.maximum(smin(n, strake(z, X, Y), float(_t['kl'](z)) * float(smooth(5.0, 5.35, z)) + .004) if edge and z > 5.02 else n, GAP - fuselage(z, X, Y))


def edges(z):
    """upper and lower corner of the outer edge as they come out with the fillets"""
    u, l = edge_y(z)
    if ZW <= z <= ZH: return u, l
    x = edge_x(z); y = np.linspace(l - .25, u + .25, 1200); v = section_field(z, np.full_like(y, x - 2e-4), y); i = np.flatnonzero(v < 0); a = lambda j, k: float(y[j] + (y[k] - y[j]) * v[j] / (v[j] - v[k]))
    return (a(i[-1], i[-1] + 1), a(i[0], i[0] - 1)) if len(i) else (u, l)


_cache = {}


def section(z, h=.007):
    """outline of the section from the top centre to the bottom centre: dense polyline (n, 2)"""
    top, f = float(_t['top'](z)), lambda X, Y: section_field(z, X, Y)
    if z <= ZD: w = float(_t['w'](z)); h = min(h, max(.0006, .03 * w)); return G.trace(f, w + 6 * h, float(_t['bot'](z)) - 6 * h, top + 6 * h, h)
    x = edge_x(z); P = G.trace(lambda X, Y: np.maximum(f(X, Y), X - x), x + .05, min(float(_t['nb'](z)), float(_t['bot'](z))) - .05, top + .05, h); u, l = edges(z); return G.put(P, [(x, u), (x, l)], .012)


def _most(P, s, i, v):
    """arc length of the place where v is largest among the points i (the middle of the flat part, so that it moves evenly from section to section)"""
    k = i[v[i] > v[i].max() - .0012]; k = k[np.abs(s[k] - s[i[np.argmax(v[i])]]) < .12]; return float((s[k[0]] + s[k[-1]]) / 2)


def outline(z):
    """outline at z with the arc lengths of its feature points: T top, G lower edge of the glass, S foot of canopy and spine with R and U just above and below it, W widest point of the shoulder (further aft: where the back begins to
    fall off), J deepest point of the hollow under it, B bottom; behind ZD also E and E2, the outer edge, L lowest point of the duct, N its corner at the gap, M the hollow between duct and keel, X the
    line of the fairing's side on the upper and Y on the lower side of the wing root; in front of ZD, J and M are the places on the fuselage that the gap's filling will touch"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    P = section(z); s = arc(P); f = {'T': 0., 'B': float(s[-1])}; f['G'] = glass_foot(P, s, z)
    if z <= ZD:
        f['W'] = _most(P, s, np.arange(len(P)), P[:, 0]); f['S'] = cross_x(P, s, float(_sill(z)), 0, f['W'] * .95) if z > ZWS else 0.
        a, b = _hollow(); w = float(smooth(3.2, ZD, z)); q = f['B'] - f['W']; f['J'] = f['W'] + q * lerp(.30, a, w); f['M'] = f['W'] + q * lerp(.72, b, w)
    else:
        x = edge_x(z); u, l = edges(z); i = int(np.argmin(np.hypot(P[:, 0] - x, P[:, 1] - u))); f['E'] = float(s[i]); f['E2'] = float(s[i + 1]); f['S'] = cross_x(P, s, float(_sill(z)), 0, f['E'])
        up = (s > f['S']) & (s < f['E'] - .02); lo = (s > f['E2']) & (P[:, 1] < 0); j = np.flatnonzero(lo); f['L'] = _most(P, s, j, -P[:, 1])
        g = float(smooth(6.35, 6.95, z)); i = np.flatnonzero(up)
        if g < 1:          # shoulder and hollow are real
            a = near(P, s, (float(_t['w'](z)), float(_t['yw'](z))), f['S'], f['E']); b = _most(P, s, np.flatnonzero((s > a) & (s < f['E'])), -P[:, 0])
        if g > 0: a1, b1 = near(P, s, (_wx(z), float(np.interp(_wx(z), P[i, 0], P[i, 1]))), f['S'], f['E']), near(P, s, (_jx(z), float(np.interp(_jx(z), P[i, 0], P[i, 1]))), f['S'], f['E'])
        f['W'], f['J'] = (a, b) if g == 0 else (a1, b1) if g == 1 else (lerp(a, a1, g), lerp(b, b1, g)); g = float(smooth(7.2, 9, z)); f['J'] = lerp(f['J'], _deep(P, s, f['W'], cross_x(P, s, side_x(z), f['W'], f['E']) if z <= ZH else f['E']), g) if g else f['J']; f['J'] = f['W'] + (f['E'] - f['W']) * _between(z) if 6.25 < z < 7 else float(np.clip(f['J'], f['W'] + .02, f['E'] - .02))
        n = j[P[j, 0] < float(_t['nx'](z)) - .05]; q = _hump(P, s, f) if z < 6.9 else 0.; g = float(smooth(6.2, 6.8, z)); m1 = cross_x(P, s, .26, f['L'], s[-1]); f['M'] = lerp(q, m1, g) if g < 1 else m1
        g = float(smooth(6.75, 7.05, z)); c = np.flatnonzero((s > f['L'] + .05) & (s < f['M'])); k = 0.
        if g < 1: q = P[c]; k = float(s[c[np.argmin(np.abs(bay(z, q[:, 0], q[:, 1])) + np.abs(fuselage(z, q[:, 0], q[:, 1]) - GAP))]])
        f['N'] = min(lerp(k, f['M'] - .10, g), f['M'] - .012); q = min(side_x(z), x - .055) if z <= ZH else 0; f['X'] = cross_x(P, s, q, f['J'], f['E']) if q else f['E']; g = float(smooth(6.5, 7.3, z)); f['Y'] = f['E2'] if not q else f['E2'] + (f['E'] - f['X']) * 1.02 * (1 - g) + g * ((cross_x(P, s, q, f['E2'], f['L']) if g else f['E2']) - f['E2'])
    k = .8 * _soft(z); f['R'], f['U'] = max(f['S'] - k, lerp(f['G'], f['S'], .5)), min(f['S'] + k, lerp(f['S'], f['W'], .3)) if f['S'] else 0.; _cache[key] = (P, s, f); return _cache[key]


def _deep(P, s, a, b):
    """the deepest point of a hollow between two places of the outline"""
    p, q = at(P, s, a), at(P, s, b); d = (q - p) / np.hypot(*(q - p)); return _most(P, s, np.flatnonzero((s > a) & (s < b)), (P[:, 0] - p[0]) * d[1] - (P[:, 1] - p[1]) * d[0])


_bt = []


def _between(z):
    """where the hollow is given up as a feature (it fades away): the fraction of the way from W to E, led over from the last real one"""
    if not _bt: _bt.extend((f['J'] - f['W']) / (f['E'] - f['W']) for f in (outline(6.25)[2], outline(7.)[2]))
    return lerp(*_bt, float(smooth(6.25, 7, z)))


def _hump(P, s, f):
    """the hollow between duct and keel: the highest point of the underside inwards of the duct's lowest point"""
    i = np.flatnonzero((s > f['L']) & (P[:, 0] > .05) & (P[:, 0] < .86)); return _most(P, s, i, P[:, 1]) if len(i) else f['L'] + (s[-1] - f['L']) * .5


_hol = []


def _hollow():
    """where on the fuselage's underside the filling of the gap begins and ends at ZD (fractions of the way from the shoulder to the belly)"""
    if not _hol:
        Q, a, g = outline(ZD + 1e-4); P = section(ZD); s = arc(P); w = float(s[int(np.argmax(P[:, 0]))]); _hol.append(tuple((near(P, s, at(Q, a, g[k]), w) - w) / (s[-1] - w) for k in 'JM'))
    return _hol[0]


_wx = K({6.35: 1.325, 6.95: 1.290, 7.5: 1.200, 8.3: 1.050, 9: .990, 10: .945, 11: .890, 12.4: .825, 13: .785, 13.62: .71})          # where the back begins to fall off
_jx = K({6.35: 1.20, 6.95: 1.410, 7.5: 1.420, 8.3: 1.395, 9: 1.37, 11: 1.26, 12: 1.17, 13: 1.07, 13.62: .98})          # hollow between back and wing
SILL = {2.34: 0., 2.343: .075, 2.35: .120, 2.365: .168, 2.39: .212, 2.43: .250, 2.5: .285, 2.62: .317, 2.8: .347, 3.2: .400, 3.6: .447, 4.0: .477, 4.6: .491, 5.2: .486, 5.6: .473, 6.0: .452, 6.4: .422, 6.8: .382, 7.2: .334, 7.6: .288, 7.95: .252, 8.5: .236, 9.5: .231, 13.62: .223}          # line at the foot of canopy and spine in the plan view
GLASS_X = {2.415: 0., 2.418: .035, 2.426: .075, 2.44: .115, 2.46: .152, 2.49: .188, 2.53: .218, 2.6: .250, 2.7: .280}          # lower edge of the glass: half width in front ...
GLASS_Y = {2.40: .745, 2.44: .768, 2.50: .796, 2.55: .814, 2.6: .830, 2.8: .866, 3.1: .893, 3.5: .912, 4.0: .932, 4.6: .950, 5.2: .966, 5.8: .984, 6.2: .996}                   # ... height along the side ...
GLASS_R = {5.70: .44, 5.80: .400, 5.88: .355, 5.95: .300, 6.01: .240, 6.06: .180, 6.10: .125, 6.13: .075, 6.15: .035, 6.16: 0.}                  # ... half width at the back
_sill, _gx, _gy, _gr = K(SILL), K(GLASS_X), K(GLASS_Y), K(GLASS_R)


def glass_foot(P, s, z):
    """arc length of the glass's lower edge: soft minimum of its front (or rear) end, given by the half width, and its side, given by the height"""
    if z <= ZG0 or z >= ZG1: return 0.
    m = s[-1] * .5; i = np.flatnonzero((P[:, 1] < _gy(z)) & (s < m)); k = i[0]; t = (P[k - 1, 1] - _gy(z)) / (P[k - 1, 1] - P[k, 1]) if k else 0; b = float(s[k - 1] + t * (s[k] - s[k - 1])) if k else 0.
    if 2.7 <= z <= 5.70: return b
    a = cross_x(P, s, float((_gx if z < 4 else _gr)(z)), 0, m); return float(G.smin(np.array(a), np.array(b), min(.10, 1.2 * a))) if b > 0 else a


_nc = {}


def nacelle(z, edge=True, h=.006):
    """closed outline of the intake at z, clockwise as seen from behind, beginning at its inner upper corner: points, arc lengths, features J, X, E, E2, Y, L, N as in outline(), Z = J after the full round"""
    key = round(float(z), 5), edge
    if key in _nc: return _nc[key]
    import contourpy
    x, y = np.arange(.12, 1.52, h), np.arange(-.62, .72, h); X, Y = np.meshgrid(x, y); F = lambda a, b: nacelle_field(z, a, b, edge); P = max(contourpy.contour_generator(x, y, F(X, Y)).lines(0.), key=len)[:-1]
    for _ in range(2): e = 1e-4; f = F(P[:, 0], P[:, 1]); gx, gy = (F(P[:, 0] + e, P[:, 1]) - f) / e, (F(P[:, 0], P[:, 1] + e) - f) / e; t = np.clip(f / np.maximum(gx * gx + gy * gy, .25), -.01, .01); P = P - np.stack([t * gx, t * gy], 1)
    a = P; b = np.roll(P, -1, 0)
    if np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]) > 0: P = P[::-1]          # clockwise
    n = np.array([.42, -.40])          # corner beside the keel: on the duct's outline and at the distance of the gap
    for _ in range(12):
        g = lambda v: np.array([float(bay(z, np.array([v[0]]), np.array([v[1]]))[0]), float(fuselage(z, np.array([v[0]]), np.array([v[1]]))[0]) - GAP]); e = 1e-5; g0 = g(n); J = np.stack([(g(n + [e, 0]) - g0) / e, (g(n + [0, e]) - g0) / e], 1); n = n - np.clip(np.linalg.solve(J, g0), -.05, .05)
    i = int(np.argmin(np.hypot(P[:, 0] - 1.03, P[:, 1] - .62))); P = np.roll(P, -i, 0); P = np.concatenate([P, P[:1]])
    P = G.put(P, [n], .006); s = arc(P); m = s[-1]; k = lambda p, lo=0., hi=None: near(P, s, p, lo, hi); f = {'J': 0., 'Z': float(m), 'N': k(n, m * .3)}; e = k((edge_x(max(z, 5.0)) + .012, sum(edge_y(max(z, 5.0))) / 2), 0, m * .5); f['E'], f['E2'] = e - .0055, e + .0055; j = np.flatnonzero((s > f['E2']) & (s < f['N'])); f['L'] = float(s[j[np.argmin(P[j, 1])]])
    f['X'] = f['E'] - .060; f['Y'] = f['E2'] + .061; _nc[key] = P, s, f; return _nc[key]


if __name__ == '__main__':          # pictures of cross-sections: shape.py out.png columns z...
    import sys, cv2
    out = sys.argv[1]; n = int(sys.argv[2]); zs = [float(a) for a in sys.argv[3:]]; S = 250; W, H = int(2.15 * S), int(2.35 * S); im = np.full((H * ((len(zs) + n - 1) // n), W * n, 3), 255, np.uint8)
    # points read off the drawing's sections (B, C, D, E)
    REF = {3.55: [(0, 1.40), (.15, 1.37), (.28, 1.22), (.35, 1.02), (.40, .86), (.43, .77), (.5, .70), (.65, .65), (.75, .60), (.81, .52), (.83, .46), (.82, .38), (.78, .30), (.66, .18), (.55, .05), (.45, -.07), (.38, -.17), (.30, -.22), (.2, -.27), (.1, -.285), (0, -.29)],
           5.22: [(.35, 1.43), (.42, 1.25), (.47, 1.05), (.49, .87), (.52, .79), (.6, .76), (.9, .72), (1.1, .68), (1.3, .65), (1.45, .58), (1.3, .50), (1.1, .42), (.9, .32), (.75, .24), (.6, .18), (.53, .12), (.5, .02), (.42, -.12), (.32, -.25), (.2, -.34), (.1, -.38), (0, -.385)],
           8.87: [(0, 1.04), (.13, 1.04), (.2, .97), (.22, .87), (.4, .87), (.9, .87), (1.0, .83), (1.1, .76), (1.2, .68), (1.3, .575), (1.4, .48), (1.5, .405), (1.6, .35), (1.88, .31), (1.88, .08), (1.7, .06), (1.5, -.02), (1.35, -.19), (1.2, -.36), (1.0, -.46), (.8, -.51), (.65, -.51), (.4, -.44), (.2, -.40), (0, -.39)],
           13.6: [(.2, 1.0), (.2, .80), (.3, .745), (.5, .78), (.7, .83), (.9, .80), (1.05, .70), (1.2, .5), (1.25, .30), (1.45, .2), (1.3, .15), (1.15, .06), (1.0, -.07), (.85, -.14), (.7, -.15), (.4, -.12), (.2, -.08), (0, -.08)]}
    pt = lambda ox, oy, q: np.round(np.stack([ox + np.asarray(q)[:, 0] * S, oy - np.asarray(q)[:, 1] * S], 1) * 16).astype(np.int32)
    for i, z in enumerate(zs):
        ox, oy = (i % n) * W + 20, (i // n) * H + int(1.68 * S)
        for g in np.arange(0, 2.05, .1): cv2.line(im, (int(ox + g * S), oy - int(1.62 * S)), (int(ox + g * S), oy + int(.58 * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        for g in np.arange(-.5, 1.65, .1): cv2.line(im, (ox, int(oy - g * S)), (ox + int(2.0 * S), int(oy - g * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        for q in REF.get(z, []): cv2.circle(im, (int(ox + q[0] * S), int(oy - q[1] * S)), 4, (230, 150, 0), 1, cv2.LINE_AA)
        P, s, f = outline(z); cv2.polylines(im, [pt(ox, oy, P)], False, (30, 30, 30), 2, cv2.LINE_AA, 4)
        for k, v in f.items(): x, y = at(P, s, v); cv2.circle(im, (int(ox + x * S), int(oy - y * S)), 3, (0, 0, 220), -1); cv2.putText(im, k, (int(ox + x * S) + 4, int(oy - y * S) - 4), 0, .45, (0, 0, 220), 1, cv2.LINE_AA)
        cv2.putText(im, f'z={z}', (ox + W - 130, oy - int(1.5 * S)), 0, .6, (200, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(out, im)
