"""F-4E Phantom II: the shape of the airframe. Measured on a dimensioned three-view of the F-4E, a drawing of the underside and the rear, and photographs.

Frame while building: metres, x right, y up, z aft of the tip of the radome; the back and the belly are level (the drawing stands on its wheels, 0.9 degrees nose down).
Three stretches: the fuselage alone (z < ZD, the air intakes beside it are parts of their own), the body with the air ducts and engines (ZD .. ZN) and the
tail cone behind the nozzles (ZN .. ZE), hollow underneath where the exhaust passes."""
import numpy as np
from kit import geom as G
from kit.geom import K, smooth, lerp, d_super, d_poly, softened, smin, arc, at, near, cross_x

ZD, ZN, ZE = 6.0, 13.92, 18.42         # here the air ducts have joined the fuselage; rear end of the engine bays; end of the tail cone
ZWS, ZCR = 3.07, 7.55                  # foot of the windscreen, end of the fairing behind the canopy
ZG0, ZG1 = 3.15, 6.74                  # glass

# ---------------------------------------------------------------- nose: the radome
_zn = np.array([0, .004, .012, .03, .06, .11, .18])
def _r(z): return (.030 ** 4 + (.435 * z ** .70) ** 4) ** .25
def _c(z): return .16 * z * z
# ---------------------------------------------------------------- tables {z: value}
TOP = {**{float(z): float(_c(z) + _r(z)) for z in _zn}, .25: .176, .5: .298, .75: .402, 1.0: .488, 1.36: .591, 2.0: .741, 2.5: .823, 3.07: .908, 3.2: .973, 3.5: 1.128, 3.8: 1.281, 4.02: 1.393, 4.25: 1.486, 4.5: 1.571, 4.75: 1.636, 5.0: 1.689, 5.3: 1.745, 5.6: 1.788, 5.9: 1.816, 6.2: 1.832, 6.5: 1.835, 6.9: 1.826, 7.25: 1.803, 7.55: 1.777, 7.9: 1.765,
       13.5: 1.763, 14: 1.757, 15: 1.745, 16: 1.730, 17: 1.677, 17.5: 1.625, 18: 1.563, 18.2: 1.533, 18.3: 1.505, 18.37: 1.465, 18.41: 1.415, 18.42: 1.385}
BOT = {**{float(z): float(_c(z) - _r(z)) for z in _zn}, .25: -.158, .5: -.242, .75: -.288, 1.0: -.313, 1.4: -.328, 2: -.300, 3: -.225, 4: -.207, 5.5: -.195, 9: -.193, 10: -.180, 11: -.160, 12: -.185, 13.2: -.243, 13.92: -.253}
HALF_W = {**{float(z): float(_r(z)) for z in _zn}, .25: .167, .5: .270, .75: .345, 1.0: .402, 1.36: .460, 2.0: .500, 2.66: .530, 3.1: .553, 3.5: .580, 4: .610, 4.4: .640, 4.8: .668, 5.2: .690, 5.6: .702, 6: .710, 6.7: .708, 7.5: .695, 9: .690, 13.5: .690, 14.2: .690, 14.6: .672, 15: .622,
          15.25: .560, 15.5: .508, 15.75: .464, 16: .432, 16.5: .390, 17: .344, 17.5: .288, 18: .212, 18.2: .172, 18.3: .143, 18.37: .105, 18.41: .055, 18.42: .012}
WIDE_Y = {0: 0., .5: .028, 1.0: .086, 1.36: .131, 2: .215, 2.6: .290, 3.1: .350, 4: .460, 5: .560, 5.5: .590, 6: .620, 6.4: .740, 6.8: .920, 7.2: 1.050, 7.55: 1.10, 14.2: 1.10, 15.2: 1.13, 16: 1.19, 17: 1.27, 18: 1.31, 18.42: 1.385}          # height of the widest point
N_UP = {0: 2., 1.36: 2., 2: 2.08, 3.1: 2.3, 4.3: 2.4, 5.2: 2.6, 6: 2.95, 6.7: 2.6, 7.2: 2.12, 7.6: 2.0, 14.5: 2.0, 16: 2.05, 18.42: 2.05}
N_DN = {0: 2., 1.36: 2., 2: 2.15, 3.1: 2.5, 4: 2.9, 5: 3.2, 8: 3.4, 14: 3.4, 16.4: 9, 17: 7, 17.3: 4, 17.7: 2.7, 18.1: 2.2, 18.42: 2.}
VTOP = {3.07: .908, 3.35: .950, 3.7: .985, 4.0: 1.020, 4.3: 1.082, 4.75: 1.178, 5.2: 1.272, 5.6: 1.342, 6: 1.418, 6.4: 1.492, 6.7: 1.560, 7: 1.672, 7.3: 1.742, 7.55: 1.766}          # top of the fuselage without the canopy
# windscreen and canopy: an ellipse from its base upwards (half width, height of the base, exponent)
CAN_W = {3.07: .02, 3.085: .075, 3.11: .125, 3.16: .175, 3.23: .222, 3.35: .268, 3.6: .309, 4.0: .338, 4.3: .360, 5.0: .369, 5.3: .374, 5.7: .392, 6.2: .415, 6.7: .425, 7.0: .412, 7.3: .360, 7.55: .26}
CAN_Y = {3.07: .855, 3.35: .868, 3.6: .905, 4.0: 1.0, 4.3: 1.062, 5.0: 1.235, 5.3: 1.295, 5.7: 1.375, 6.2: 1.460, 6.7: 1.540, 7.0: 1.580, 7.55: 1.620}
CAN_N = {3.07: 2., 3.5: 2.2, 4.2: 2.3, 5.3: 2.3, 6.2: 2.2, 7.55: 2.}
# air duct beside the fuselage, further aft the engine bay: half width of the body, height of its shoulder, where the shoulder begins to bend down, how far down the bend reaches, exponent; underside and its corner
DUCT_X = {5.3: 1.352, 5.5: 1.370, 5.65: 1.387, 5.9: 1.400, 6.3: 1.392, 6.7: 1.365, 7: 1.335, 7.5: 1.272, 8: 1.228, 8.5: 1.207, 9: 1.200, 10: 1.195, 12.6: 1.190, 13.3: 1.174, 13.92: 1.150}
DUCT_T = {5.3: 1.112, 5.65: 1.145, 6: 1.174, 6.5: 1.215, 7: 1.240, 8: 1.268, 9: 1.267, 11: 1.262, 12.5: 1.248, 13.1: 1.212, 13.5: 1.158, 13.92: 1.070, 14.25: 1.035, 14.6: 1.060, 15: 1.120, 16: 1.190, 17: 1.270}
DUCT_S = {5.3: .945, 6: .925, 7: .890, 8: .825, 9: .800, 12.5: .800, 13.92: .720}
DUCT_H = {5.3: .500, 6: .550, 8: .580, 12.5: .580, 13.92: .550}
DUCT_N = {5.3: 2.05, 12.5: 2., 13.5: 1.8, 13.92: 1.65}
DUCT_B = {5.3: -.080, 5.8: -.090, 6.5: -.110, 7: -.125, 7.7: -.142, 8.5: -.175, 9: -.193, 10: -.180, 11: -.160, 12: -.185, 13.2: -.243, 13.92: -.253}
DUCT_R = {5.3: .290, 6.5: .270, 7.3: .215, 8.2: .165, 12.5: .165, 13.3: .230, 13.92: .300}
# tail cone: its lower edge above the nozzles, the hollow under it, the keel with the hook between the exhausts
EDGE_X = {13.92: 1.122, 13.96: 1.010, 14.02: .950, 14.10: .900, 14.25: .838, 14.5: .756, 14.75: .682, 15: .621, 15.25: .559, 15.5: .507, 15.75: .463, 16: .431, 16.5: .389, 17: .343}
EDGE_Y = {13.92: .660, 14: .712, 14.1: .757, 14.2: .790, 14.35: .826, 14.5: .850, 15: .902, 15.7: .930, 16.3: .915, 17: .935}
KEEL_Y = {13.92: -.215, 14.3: -.165, 14.6: -.140, 14.98: -.140, 15.06: -.105, 15.13: -.030, 15.2: .062, 15.3: .108, 16.05: .355, 16.5: .600, 16.75: .760, 17: .930}
KEEL_X = {13.92: .130, 14.6: .118, 15.2: .108, 16: .098, 17: .070}
HOLLOW = {13.92: 3.2, 14.6: 3.0, 15.5: 2.3, 17: 2.}
TAIL_B = {16.4: .905, 17: .935, 17.5: 1.0, 18: 1.090, 18.2: 1.143, 18.3: 1.195, 18.37: 1.255, 18.41: 1.325, 18.42: 1.372}          # underside of the solid end of the cone
_t = {k: K(v) for k, v in dict(top=TOP, bot=BOT, w=HALF_W, yw=WIDE_Y, nu=N_UP, nd=N_DN, vt=VTOP, cw=CAN_W, cy=CAN_Y, cn=CAN_N, dx=DUCT_X, dt=DUCT_T, ds=DUCT_S, dh=DUCT_H, dn=DUCT_N, db=DUCT_B, dr=DUCT_R, ex=EDGE_X, ey=EDGE_Y, ky=KEEL_Y, kx=KEEL_X, ho=HOLLOW, tb=TAIL_B).items()}


# ---------------------------------------------------------------- wing: 51.4 degrees of sweep, 6.4 % thick at the body; the outer panels are turned up 12 degrees and reach further forward (saw tooth)
XF, XT = 4.03, 5.855                   # joint of the folding outer panel, wing tip
def wing_le(x, outer=None): x = np.asarray(x, float); i = 7.0 + (x - 1.35) * 1.2734; o = 10.085 + (x - XF) * 1.394; return np.where((x > XF) if outer is None else outer, o, i)
def wing_te(x): x = np.asarray(x, float); return np.where(x <= XF, 12.80 + (x - 1.22) * .2518, 13.5076 + (x - XF) * .2156)
def wing_tc(x): return np.interp(x, [1.2, 1.4, 4.03, 5.86], [.0645, .064, .041, .031])
def wing_yle(x): x = np.asarray(x, float); return np.where(x <= XF, .080 + (x - 1.375) * (.020 - .080) / (XF - 1.375), .020 + (x - XF) * (.395 - .020) / (XT - XF))
def wing_yte(x): x = np.asarray(x, float); return np.where(x <= XF, -.020 + (x - 1.375) * (.010 + .020) / (XF - 1.375), .010 + (x - XF) * (.375 - .010) / (XT - XF))


def wing_y(x, z, outer=None):
    """upper and lower surface of the wing"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); le, te = wing_le(x, outer), wing_te(x); c = te - le; f = np.clip((z - le) / c, 0, 1); h = .5 * wing_tc(x) * c * G.foil(f) + .003 * G.tail_edge(f); m = lerp(wing_yle(x), wing_yte(x), f) + .010 * 4 * f * (1 - f); return m + h, m - h


# ---------------------------------------------------------------- shapes in the plane of a section
def forward(z, X, Y):
    """fuselage, further aft the spine and the tail cone"""
    w, yw = _t['w'](z), _t['yw'](z); bot = _t['bot'](z) if z <= 16.4 else _t['tb'](z); return d_super(X, Y, 0, yw, w, max((_t['vt'](z) if ZWS < z < ZCR else _t['top'](z)) - yw, .003), max(yw - bot, .003), _t['nu'](z), _t['nd'](z))


def canopy_d(z, X, Y): return d_super(X, Y, 0, _t['cy'](z), _t['cw'](z), max(_t['top'](z) - _t['cy'](z), .01), .14 + .16 * smooth(3.4, 4.3, z), _t['cn'](z), 2.)


def bend(z, xo, m=22):
    """the shoulder and the side of the duct: from the top inwards of the bend to the widest point"""
    xs, ys, h, n = [float(_t[k](z)) for k in ('ds', 'dt', 'dh', 'dn')]; u = np.sin(np.linspace(0, np.pi / 2, m)); return np.stack([xs + (xo - xs) * u, ys - h + h * (1 - u ** n) ** (1 / n)], 1)


def duct(z):
    """right half of the air duct with the belly under it: polygon from the centre along the shoulder, down the side, along the underside; always the same number of points"""
    xo, yb, r = [float(_t[k](z)) for k in ('dx', 'db', 'dr')]; a = np.radians(np.linspace(0, 90, 12)); c = np.stack([xo - r + r * np.cos(a), yb + r - r * np.sin(a)], 1); b = bend(z, xo); return np.concatenate([[(-.2, b[0, 1])], b, c, [(-.2, yb)]])


def tail(z):
    """right half of the tail cone with the hollow under it: polygon"""
    xe, ye, yk, kx, m = [float(_t[k](z)) for k in ('ex', 'ey', 'ky', 'kx', 'ho')]; xs, ys, h, n = [float(_t[k](z)) for k in ('ds', 'dt', 'dh', 'dn')]; xs = min(xs, xe * .9); ys = max(ys, ye + .02)
    v = np.clip((ye - (ys - h)) / h, 0, .999); a = (xe - xs) / (1 - v ** n) ** (1 / n); q = np.linspace(1, v, 14); up = np.stack([xs + a * (1 - q ** n) ** (1 / n), ys - h + h * q], 1); kx = min(kx, xe * .4)
    s = np.sin(np.linspace(0, np.pi / 2, 22)); lo = np.stack([xe - (xe - kx) * s, yk + (ye - yk) * (1 - s ** m) ** (1 / m)], 1)[1:]; return np.concatenate([[(-.2, ys)], up, lo, [(kx - .012, yk - .012), (-.2, yk - .012)]])


def section_field(z, X, Y):
    """distance to the outline of the section at z (right half and centre)"""
    d = forward(z, X, Y)
    if ZWS < z < ZCR: d = smin(d, canopy_d(z, X, Y), .02 + .06 * smooth(3.2, 4.2, z))
    if z <= ZD: return groove(z, X, Y, d)
    if z <= ZN: d = np.maximum(d, float(_t['bot'](z)) + .20 * smooth(8.2, 9.4, z) - Y); return groove(z, X, Y, smin(d, d_poly(X, Y, duct(z)), .012 + .060 * smooth(ZD, 7.5, z)))
    if z < 17: e = float(_t['ey'](z)); w = 1 - smooth(14.4, 15.2, z); return smin(np.maximum(d, lerp(e, float(_t['yw'](z)), .55 * w) - Y), d_poly(X, Y, tail(z)), .060 * w + .002)
    return d


# recesses for the four Sparrows: (centre x, y, first and last z, radius); their ends are steep
SLOTS = ((.50, -.150, 4.06, 7.80, .112), (1.055, -.195, 9.46, 13.22, .112))


def slot(z):
    for i, (x, y, a, b, r) in enumerate(SLOTS):
        if a < z < b: k = float(np.sqrt(np.clip(min((z - a) / .10, (b - z) / .06), 0, 1))); return i, x, y, r * (.72 + .28 * k)
    return None


def groove(z, X, Y, d):
    q = slot(z); return d if q is None else np.maximum(d, q[3] - np.hypot(X - q[1], Y - q[2]))


_cache = {}


def section(z, h=.007):
    """outline of the section from the top centre to the bottom centre: dense polyline (n, 2)"""
    top = float(_t['top'](z)); f = lambda X, Y: section_field(z, X, Y)
    if z <= ZD: w = float(_t['w'](z)); h = min(h, max(.0006, .03 * w)); bot = float(_t['bot'](z)); return G.trace(f, w + 6 * h, bot - 6 * h, top + 6 * h, h)
    if z <= ZN: return G.trace(f, float(_t['dx'](z)) + .05, min(float(_t['bot'](z)), float(_t['db'](z))) - .05, top + .05, h)
    w = max(float(_t['w'](z)), float(_t['ex'](z)) if z < 17 else 0); h = min(h, max(.0006, .03 * w)); return G.trace(f, w + 6 * h, (float(_t['ky'](z)) if z < 17 else float(_t['tb'](z))) - 6 * h - .02, top + 6 * h, h)


def outline(z):
    """outline at z with the arc lengths of its feature points: T top, G lower edge of the glass, S foot of the canopy, H where the shoulder of the duct begins (in front of ZD: the
    same height on the fuselage), E widest point, B bottom; between ZD and ZN also P, where the shoulder bends, N lower corner, L the height at which the tail cone's
    lower edge begins; V and U edges of the recess for a missile; behind ZN: L lower edge of the tail cone, K corner of the keel"""
    key = round(float(z), 5)
    if key in _cache: return _cache[key]
    P = section(z); s = arc(P); f = {'T': 0., 'B': float(s[-1])}; f['G'] = glass_foot(P, s, z)
    if z <= ZN:          # edges of the recess for a missile, elsewhere the same places on the smooth skin
        q = slot(z); m = s[-1] * .5; x = min(lerp(SLOTS[0][0], SLOTS[1][0], smooth(7.85, 9.4, z)), float(P[:, 0].max()) * .72); r = min(SLOTS[0][4], x * .22)
        if q is None: f['V'], f['U'] = (cross_x(P, s, x + e * r * .95, m, s[-1]) for e in (1, -1))
        else: j = np.flatnonzero(np.abs(np.hypot(P[:, 0] - q[1], P[:, 1] - q[2]) - q[3]) < 1.5e-3); f['V'], f['U'] = float(s[j[0]]), float(s[j[-1]])
    if z <= ZD:
        f['E'] = float(s[np.argmax(P[:, 0])]); f['S'] = cross_x(P, s, float(_sill(z)), 0, f['E'] * .95) if z > ZWS else 0.; y = float(_hy(z)); i = np.flatnonzero((P[:, 1] < y) & (s < f['E'])); f['H'] = float(s[i[0]]) if len(i) else f['E'] * .7
    elif z <= ZN:
        x, xo, yb, r = [float(_t[k](z)) for k in ('ds', 'dx', 'db', 'dr')]; y = float(_t['dt'](z)); i = np.flatnonzero(P[:, 0] > .3); f['H'] = near(P, s, (float(_hx(z)), y + .012)); f['P'] = near(P, s, (x, y), f['H'] + .01); f['E'] = near(P, s, (xo, float(_ye(z))), f['P']); f['N'] = min(near(P, s, (xo - r * .4, yb + r * .1), f['E']), lerp(f['E'], f['V'], .55)); f['S'] = cross_x(P, s, float(_sill(z)), 0, f['H']) if z < ZCR else f['H'] * .5
        f['L'] = float(s[np.flatnonzero((s > f['P']) & (P[:, 1] < _yl(z)))[0]])
    elif z < 17: ex, ey, ky, kx = [float(_t[k](z)) for k in ('ex', 'ey', 'ky', 'kx')]; f['L'] = near(P, s, (ex, ey)); f['H'] = float(at(s[:, None] * [1, 0] + P[:, 1:] * [0, 1], -P[:, 1], np.array([-_yh(z)]))[0, 0]) if P[0, 1] > _yh(z) else 0.; f['H'] = min(f['H'], f['L'] * .75); f['K'] = near(P, s, (min(kx, ex * .4), ky), f['L']); f['E'] = f['L']
    else: f['E'] = float(s[np.argmax(P[:, 0])]); w = smooth(17, 18.1, z); y = lerp(float(_t['ey'](17)) + .025, float(_t['yw'](z)) - .02, w); i = np.flatnonzero(P[:, 1] < y); f['L'] = float(s[i[0]]); i = np.flatnonzero(P[:, 1] < _yh(z)); f['H'] = min(float(s[i[0]]) if len(i) else 0., f['L'] * .75); f['K'] = f['B'] - (f['B'] - f['L']) * .25
    _cache[key] = (P, s, f); return _cache[key]


_hy = K({0: .02, 1.36: .30, 3: .62, 4.3: .88, 5.2: 1.05, 6: 1.17})                       # height on the fuselage in front of the ducts from which the paint chart is divided
_hx = K({6: .622, 6.3: .650, 7: .690, 8: .715, 13: .715, 13.92: .690})                              # foot of the spine on the shoulder of the duct
_yl = K({6: .70, 9: .72, 12.5: .72, 13.92: .660})                                         # height at which the side of the duct is divided
_ye = K({6: .10, 7: .085, 12.8: .03, 13.92: .10})                                        # height of the wing on the side of the body
_yh = K({13.92: 1.09, 14.5: 1.10, 16: 1.22, 17: 1.33, 18.42: 1.37})                      # side of the tail cone at which its paint chart is divided
SILL = {3.07: 0., 3.085: .10, 3.11: .150, 3.16: .200, 3.23: .245, 3.35: .290, 3.6: .333, 4.0: .368, 4.3: .425, 5.3: .432, 5.7: .442, 6.7: .447, 7: .440, 7.3: .39, 7.55: .30}          # line at the foot of canopy and windscreen in the plan view
GLASS_X = {3.15: 0., 3.155: .035, 3.17: .075, 3.20: .125, 3.25: .175, 3.32: .222, 3.42: .262}                                                              # lower edge of the glass: half width in front ...
GLASS_Y = {3.32: .900, 3.42: .908, 3.6: .957, 4.0: 1.053, 4.28: 1.107, 5.17: 1.282, 5.45: 1.342, 5.73: 1.396, 6.58: 1.560, 6.74: 1.592}                               # ... height along the side ...
GLASS_R = {6.58: .372, 6.62: .345, 6.66: .305, 6.69: .260, 6.71: .215, 6.725: .165, 6.735: .10, 6.74: 0.}                                                  # ... half width at the back
_sill, _gx, _gy, _gr = K(SILL), K(GLASS_X), K(GLASS_Y), K(GLASS_R)


def glass_foot(P, s, z):
    if z <= ZG0 or z >= ZG1: return 0.
    m = s[-1] * .5
    if z < 3.42: a = cross_x(P, s, float(_gx(z)), 0, m)
    if z >= 3.32: i = np.flatnonzero((P[:, 1] < _gy(z)) & (s < m)); k = i[0]; t = (P[k - 1, 1] - _gy(z)) / (P[k - 1, 1] - P[k, 1]); b = float(s[k - 1] + t * (s[k] - s[k - 1]))
    if z < 3.32: return a
    if z < 3.42: w = (z - 3.32) / .10; return a * (1 - w) + b * w
    if z <= 6.56: return b
    w = smooth(6.56, 6.63, z); return b * (1 - w) + cross_x(P, s, float(_gr(z)), 0, m) * w


if __name__ == '__main__':          # pictures of cross-sections: shape.py out.png columns z...
    import sys, cv2
    out = sys.argv[1]; n = int(sys.argv[2]); zs = [float(a) for a in sys.argv[3:]]; S = 250; W, H = int(1.65 * S), int(2.4 * S); im = np.full((H * ((len(zs) + n - 1) // n), W * n, 3), 255, np.uint8)
    pt = lambda ox, oy, q: np.round(np.stack([ox + np.asarray(q)[:, 0] * S, oy - np.asarray(q)[:, 1] * S], 1) * 16).astype(np.int32)
    for i, z in enumerate(zs):
        ox, oy = (i % n) * W + 20, (i // n) * H + int(1.95 * S)
        for g in np.arange(0, 1.55, .1): cv2.line(im, (int(ox + g * S), oy - int(1.9 * S)), (int(ox + g * S), oy + int(.4 * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        for g in np.arange(-.4, 1.95, .1): cv2.line(im, (ox, int(oy - g * S)), (ox + int(1.5 * S), int(oy - g * S)), (238, 238, 238) if round(g * 10) % 5 else (180, 205, 180), 1)
        P, s, f = outline(z); cv2.polylines(im, [pt(ox, oy, P)], False, (30, 30, 30), 2, cv2.LINE_AA, 4)
        for k, v in f.items(): x, y = at(P, s, v); cv2.circle(im, (int(ox + x * S), int(oy - y * S)), 3, (0, 0, 220), -1); cv2.putText(im, k, (int(ox + x * S) + 4, int(oy - y * S) - 4), 0, .45, (0, 0, 220), 1, cv2.LINE_AA)
        cv2.putText(im, f'z={z}', (ox + W - 130, oy - int(1.8 * S)), 0, .6, (200, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(out, im)
