"""F-CK-1: canopy, cockpit with pilot, pylons, gun, antennas, probes, lights and other small parts."""
import numpy as np
import shape as S
import airframe as A
from airframe import Patch, add, both, box, lerp, outward
from shape import K, smooth, _t

# plain colours: small cells of the chart 'sw' (see paint.py)
SW = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'pitot', 'yellow', 'harness', 'boot', 'hud', 'skin']
CELL = .05


def sw(name, P):
    """chart coordinates inside the colour cell `name`"""
    i = SW.index(name); q = P.reshape(-1, 3); lo, hi = q.min(0), q.max(0); u = (q - lo) / np.maximum(hi - lo, 1e-6); r = np.stack([u[:, 2], (u[:, 0] + u[:, 1]) / 2], 1).reshape(*P.shape[:-1], 2)
    return np.array([(i % 8 + .25) * CELL, (i // 8 + .25) * CELL]) + r * CELL * .5


def one(name, P, col, flip=False, obj='Body', mat='paint', UV=None, chart=None): P = np.asarray(P, float); return add(Patch(name, P, sw(col, P) if UV is None else UV, chart or 'sw', obj, mat, flip))


def tube(name, pts, rad, col, n=8, mirror=False, cap=True, flat=1.0, up=(0, 1, 0), obj='Body'):
    """a round (or flattened) rod through the points"""
    p = np.asarray(pts, float); r = np.broadcast_to(np.asarray(rad, float), (len(p),)); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.linspace(0, 2 * np.pi, n + 1); u = np.asarray(up, float); R = []
    for q, d, k in zip(p, t, r):
        s = np.cross(d, u); s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-4 else np.array([1., 0, 0]); w = np.cross(s, d); R.append(q + k * (np.cos(a)[:, None] * s * flat + np.sin(a)[:, None] * w))
    if cap: R = [np.repeat(p[:1], n + 1, 0)] + R + [np.repeat(p[-1:], n + 1, 0)]
    P = np.array(R); outward(one(name, P, col, True, obj))
    if mirror: Q = P * [-1, 1, 1]; outward(one(name + '_L', Q, {'light_r': 'light_l'}.get(col, col), False, obj))
    return P


def ball(name, c, r, col, n=10, m=7, lat=(-90, 90), lon=(0, 360), rot=0, mirror=False):
    """an ellipsoid or part of one; latitude about the y axis, longitude 0 = forward"""
    la = np.radians(np.linspace(*lat, m)); lo = np.radians(np.linspace(*lon, n + 1)); r = np.broadcast_to(np.asarray(r, float), (3,)); P = np.stack([np.cos(la)[:, None] * np.sin(lo), np.repeat(np.sin(la)[:, None], n + 1, 1), -np.cos(la)[:, None] * np.cos(lo)], -1) * r
    q = np.radians(rot); R = np.array([[1, 0, 0], [0, np.cos(q), -np.sin(q)], [0, np.sin(q), np.cos(q)]]); P = P @ R.T + np.asarray(c); f = one(name, P, col, False)
    if mirror: one(name + '_L', P * [-1, 1, 1], {'light_r': 'light_l'}.get(col, col), True)


def slab(name, c, d, col, rot=0, bevel=.01, taper=None, mirror=False):
    q = np.radians(rot); R = np.array([[1, 0, 0], [0, np.cos(q), -np.sin(q)], [0, np.sin(q), np.cos(q)]]); L = box(name, c, d, 'sw', mirror=mirror, taper=taper, rot=R, bevel=bevel)
    for p in L: p.UV = sw(col, p.P)
    if mirror:
        for p in A.PATCHES[-6:]: p.UV = sw(col, p.P)


# ---------------------------------------------------------------- canopy
YC = K({2.62: .30, 2.64: .312, 2.70: .347, 2.76: .386, 2.854: .444, 3.083: .566, 3.317: .686, 3.435: .745, 3.58: .808, 3.70: .848, 3.85: .877, 4.05: .892, 4.3: .895, 4.56: .885, 4.82: .863, 5.09: .830, 5.36: .797, 5.45: .787})


def canopy(z, u, off=0.0):
    """surface of the canopy: u = -1 left sill, 0 top, 1 right sill"""
    P, s, f = S.outline(z); xs, ys = S.at(P, s, f['S']); yc = YC(z); t = np.minimum(np.abs(u), 1) * np.pi / 2; n = 2 / 2.2; q = np.stack([xs * np.sin(t) ** n, ys + (yc - ys) * np.maximum(np.cos(t), 0) ** n], -1)
    w = smooth(5.05, 5.45, z)
    if w > 0: b = S.at(P, s, np.abs(u) * f['S']); q = q * (1 - w) + b * w
    x = q[..., 0] * np.sign(u); y = q[..., 1]
    if off: e = 2e-3; a = canopy(z, np.maximum(u - e, -1)); b = canopy(z, np.minimum(u + e, 1)); d = (b - a)[..., :2]; d /= np.maximum(np.linalg.norm(d, axis=-1), 1e-9)[..., None]; x = x - d[..., 1] * off; y = y + d[..., 0] * off
    return np.stack([x, y, np.full(np.shape(x), float(z))], -1)


def canopy_parts():
    U = np.concatenate([-np.linspace(1, 0, 9) ** .9, (np.linspace(0, 1, 9) ** .9)[1:]]); zs = [2.6205] + A.R_COCK[1:]
    P = np.array([canopy(z, U) for z in zs]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    # frames: a band on the outside of the glass with an inner face
    def band(name, zf, w, o0, o1, col, us=U):
        def pt(dz, o): return np.array([canopy(float(np.clip(zf(u) + dz, 2.63, 5.4499)), np.array([u]), o)[0] for u in us])
        a, b, c, d = pt(-w / 2, o1), pt(w / 2, o1), pt(w / 2, o0), pt(-w / 2, o0); one(name, np.array([a, b, c, d, a]), col)
    band('bow', lambda u: 3.615 + .065 * abs(u) ** 1.5, .055, -.024, .007, 'dark'); band('arch', lambda u: 5.425, .05, -.02, .004, 'dark')
    for s in (1, -1):       # rail along the sill
        us = np.array([1.0, .93]) * s; Z = [2.66, 2.70] + A.R_COCK[4:]; Q = []
        for z in Z: a = canopy(z, us, .006); b = canopy(z, us, -.016); Q.append([a[0], a[1], b[1], b[0]])
        one('sill', np.array(Q), 'dark', flip=s > 0)


# ---------------------------------------------------------------- cockpit
def cockpit():
    # inner wall from the sill down to the consoles, consoles, floor
    Z = [z for z in A.R_COCK if z >= 2.715]; R = []
    for z in Z:
        P, s, f = S.outline(z); xs, ys = S.at(P, s, f['S']); w = smooth(2.75, 3.5, z); xc = max(xs - .035, .02); yc = min(ys - .06, lerp(ys - .06, .17, w)); xi = min(.20, xc * .6); yf = lerp(yc - .02, -.20, smooth(3.3, 3.62, z)); yf = lerp(yf, .10, smooth(4.75, 5.0, z)); yc = lerp(yc, .50, smooth(4.75, 5.05, z)); yf = min(yf, yc - .01)
        R.append([(xs, ys, z), (xs - .012, ys + .008, z), (xs - .030, ys - .012, z), (xc, yc + .06, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R = np.array(R); P = R[:, :5]; one('tub', P, 'cockpit', True); one('tub_L', P * [-1, 1, 1], 'cockpit'); P = R[:, 4:6]; one('cons', P, 'console', True); one('cons_L', P * [-1, 1, 1], 'console'); P = R[:, 5:]; one('floor', P, 'black', True); one('floor_L', P * [-1, 1, 1], 'black')
    P = R[-1][:, None].repeat(2, 1).transpose(1, 0, 2).copy(); P[1, :, 1] = .52; P[1, :, 0] = np.minimum(P[1, :, 0], .28); one('bulk', P, 'cockpit', True); one('bulk_L', P * [-1, 1, 1], 'cockpit')
    # glare shield: from the foot of the windscreen up to the head-up display
    Z = np.array([2.70, 2.8, 2.95, 3.12, 3.3, 3.46, 3.52]); V = np.linspace(-1, 1, 11); R = []
    for z in Z:
        P, s, f = S.outline(z); xs, ys = S.at(P, s, f['S']); top = K({2.70: ys - .004, 2.95: .395, 3.2: .475, 3.42: .56, 3.52: .572})(z); R.append(np.stack([(xs - .022) * V, ys - .012 + (top - ys + .012) * (1 - np.abs(V) ** 2.6), np.full(len(V), z)], 1))
    R.append(R[-1] * [1, 1, 1] + [0, -.03, .03]); one('shield', np.array(R), 'black')
    # instrument panel, screens towards the pilot
    x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5); P = np.array([[(.335 * u * (1 - .22 * (1 - v) ** 2), lerp(.02, .545 - .05 * abs(u) ** 2.5, v), lerp(3.70, 3.56, v)) for u in x] for v in y]); add(Patch('panel', P, np.stack([np.repeat(x[None] * .335, 5, 0), np.repeat(y[:, None] * .52, 9, 1)], -1), 'panel', flip=True))
    slab('pedestal', (0, .02, 3.80), (.15, .26, .20), 'console', rot=-18)
    # head-up display: housing and two glass plates
    slab('hudbase', (0, .555, 3.44), (.17, .075, .26), 'black', rot=6, taper=((.7, .55), 1), bevel=.02); slab('hudbox', (0, .605, 3.53), (.13, .06, .13), 'black', bevel=.012)
    for s in (1, -1): slab('hudarm', (s * .080, .675, 3.545), (.008, .15, .07), 'black', rot=20)
    P = np.array([[(-.076, .635, 3.50), (.076, .635, 3.50)], [(-.076, .785, 3.59), (.076, .785, 3.59)]]); add(Patch('hudglass', P, P[..., [0, 1]], 'glass', 'Canopy', 'glass', flip=False))
    # stick, throttle
    tube('stick', [(.27, .17, 3.86), (.268, .23, 3.855), (.262, .29, 3.865)], [.014, .016, .012], 'black', 6); tube('throttle', [(-.27, .17, 3.88), (-.27, .23, 3.87), (-.262, .235, 3.915)], [.012, .02, .018], 'black', 6)
    # ejection seat (reclined): back, pan, head box with the parachute, rails
    slab('pan', (0, .05, 4.06), (.36, .16, .46), 'seat', rot=8, bevel=.02); slab('pancush', (0, .135, 4.04), (.33, .05, .42), 'cushion', rot=8, bevel=.02)
    slab('back', (0, .33, 4.345), (.33, .11, .62), 'seat', rot=108, bevel=.02); slab('headbox', (0, .675, 4.47), (.27, .24, .32), 'seat', rot=14, bevel=.035); slab('headpad', (0, .665, 4.305), (.19, .15, .05), 'cushion', rot=14, bevel=.02)
    for s in (1, -1): slab('seatrail', (s * .172, .33, 4.42), (.03, .06, .72), 'metal', rot=108, bevel=.008); slab('horn', (s * .150, .70, 4.42), (.04, .15, .16), 'black', rot=14, bevel=.015)
    tube('handle', [(-.05, .15, 3.82), (-.045, .20, 3.80), (.045, .20, 3.80), (.05, .15, 3.82)], .011, 'yellow', 6, up=(0, 0, 1))
    # equipment behind the seat
    slab('deckbox', (0, .56, 5.10), (.26, .07, .40), 'black', bevel=.02); slab('unit', (.03, .635, 5.05), (.12, .08, .14), 'dark', bevel=.015); slab('unit2', (-.02, .665, 5.21), (.09, .10, .09), 'dark', bevel=.012); tube('strut', [(-.13, .54, 5.00), (-.12, .69, 4.94), (.12, .69, 4.94), (.13, .54, 5.00)], .010, 'dark', 6, up=(0, 0, 1))


ZP = -.27           # the pilot was laid out around a seat 0.27 m further aft


def pilot():
    n0 = len(A.PATCHES)
    # torso: stacked ellipses from the hips to the neck, leaning back with the seat
    T = [(.14, 4.42, .165, .115), (.22, 4.435, .172, .118), (.32, 4.46, .185, .122), (.42, 4.49, .205, .125), (.50, 4.51, .205, .115), (.545, 4.52, .150, .095), (.575, 4.525, .075, .070), (.61, 4.525, .062, .065)]
    a = np.radians(np.linspace(0, 360, 15)); P = np.array([np.stack([w * np.sin(a), np.full(15, y), z - d * np.cos(a)], 1) for y, z, w, d in T]); outward(one('torso', P, 'suit'))
    slab('vest', (0, .40, 4.375), (.27, .26, .06), 'harness', rot=-14, bevel=.02); slab('oxy', (.06, .36, 4.35), (.07, .09, .05), 'black', bevel=.01)
    for s in (1, -1): tube('strap', [(s * .07, .53, 4.42), (s * .085, .44, 4.355), (s * .07, .30, 4.335)], .016, 'harness', 5, flat=1.6)
    # legs to the pedals
    for s in (1, -1): tube('leg', [(s * .095, .17, 4.36), (s * .125, .215, 4.13), (s * .13, .225, 3.95), (s * .115, .10, 3.80), (s * .10, -.06, 3.68)], [.088, .080, .066, .052, .045], 'suit', 8); slab('boot', (s * .10, -.10, 3.62), (.085, .08, .24), 'boot', bevel=.02)
    # head: helmet, visor, oxygen mask with hose
    c = np.array([0, .700, 4.475]); ball('helmet', c, (.125, .137, .150), 'helmet', 16, 10, rot=0); ball('visor', c + [0, .006, -.006], (.129, .128, .155), 'visor', 12, 6, lat=(-14, 44), lon=(-72, 72)); ball('visorcover', c + [0, .012, -.002], (.131, .134, .157), 'helmet', 12, 5, lat=(40, 74), lon=(-62, 62)); ball('mask', c + [0, -.068, -.118], (.052, .058, .062), 'mask', 10, 7)
    tube('hose', [(0, .60, 4.33), (.03, .52, 4.31), (.07, .43, 4.32), (.10, .33, 4.35)], .017, 'mask', 6); ball('ear', c + [.118, -.02, .005], (.022, .045, .045), 'dark', 8, 5, mirror=True)
    for p in A.PATCHES[n0:]: p.P[..., 2] += ZP
    # arms to stick and throttle
    for s, hz in ((1, 3.88), (-1, 3.90)): tube('arm', [(s * .185, .49, 4.24), (s * .245, .40, 4.22), (s * .272, .285, 4.17), (s * .270, .25, 4.06), (s * .266, .255, hz + .06)], [.062, .058, .050, .042, .034], 'suit', 8); ball('hand', (s * .264, .262, hz + .015), (.036, .036, .05), 'glove', 8, 5)


# ---------------------------------------------------------------- outside
def blade(name, base, h, c0, c1, sweep, t, col, mirror=False, d=(0, 1, 0)):
    """blade antenna: foot, height, root and tip chord, sweep back of the tip, thickness"""
    g = np.array([0, .08, .25, .5, .75, 1.]); th = np.array([0, .55, .95, 1, .6, .05]) * t / 2; d = np.asarray(d, float); d /= np.linalg.norm(d); s = np.cross(d, [0, 0, 1.]); s /= np.linalg.norm(s); b = np.asarray(base, float); R = []
    for k in (0, .5, 1): c = lerp(c0, c1, k); o = b + d * h * k + np.array([0, 0, sweep * k]); R.append(np.concatenate([[o + s * w * (1 - .4 * k) + np.array([0, 0, q * c]) for q, w in zip(g, th)], [o - s * w * (1 - .4 * k) + np.array([0, 0, q * c]) for q, w in zip(g[::-1], th[::-1])]]))
    R.append(np.repeat(R[-1].mean(0)[None], len(R[-1]), 0)); P = np.array(R); outward(one(name, P, col))
    if mirror: outward(one(name + '_L', P * [-1, 1, 1], col))


def surf(z, y, side=1, lower=False):
    """point of the body surface at height y on the side of the fuselage and the outward direction in the section"""
    P, s, f = S.outline(z); lo, hi = (f['C'], f['G']) if lower else (f['S'], f.get('E', f['V'])); i = np.flatnonzero((s >= lo) & (s <= hi)); j = i[np.argmin(np.abs(P[i, 1] - y))]; a = float(s[j]); p = S.at(P, s, a); d = S.at(P, s, a + .01) - S.at(P, s, a - .01); n = np.array([-d[1], d[0]]); n /= np.linalg.norm(n) + 1e-12
    return np.array([p[0] * side, p[1], z]), np.array([n[0] * side, n[1], 0.]), a


def outside():
    # pitot tube
    a = np.radians(np.linspace(0, 360, 11)); Z = np.array([.06, .0, -.03, -.12, -.30, -.42, -.43, -.58, -.61, -.612]); r = np.array([.034, .024, .021, .017, .0135, .0125, .0085, .0075, .0055, .0]); y = np.interp(Z, [-.61, .06], [-.552, -.528]); P = np.array([np.stack([q * np.cos(a), yy + q * np.sin(a), np.full(11, z)], 1) for z, q, yy in zip(Z, r, y)]); one('pitot', P, 'pitot', False)
    # air data probes on the nose
    for s in (1, -1): p, n, _ = surf(2.36, .175, s); q = p + n * .075; tube('probe', [p - n * .01, p + n * .045 + [0, 0, -.01], q + [0, 0, -.05], q + n * .006 + [0, 0, -.15], q + n * .008 + [0, 0, -.27]], [.018, .016, .014, .012, .006], 'dark', 7); p, n, _ = surf(1.95, -.18, s); tube('vane', [p - n * .005, p + n * .05], [.013, .008], 'dark', 6, up=(0, 0, 1))
    # pylons with rails under the wing
    x = 2.10; zt = np.array([7.66, 9.62]); R = []
    for y, z0, z1, t in ((.095, 7.80, 9.66, .080), (.02, 7.68, 9.62, .084), (-.08, 7.50, 9.55, .088), (-.155, 7.40, 9.46, .088)):
        g = np.array([0, .02, .07, .16, .35, .65, .85, .96, 1.]); w = np.array([.02, .35, .7, .95, 1, 1, .8, .35, .04]) * t / 2; z = z0 + g * (z1 - z0); R.append(np.concatenate([np.stack([x + w, np.full(9, y), z], 1), np.stack([x - w, np.full(9, y), z], 1)[::-1], [[x + w[0], y, z[0]]]]))
    P = np.array(R); both('pylon', P, np.stack([P[..., 2], P[..., 1] + np.where(np.arange(P.shape[1]) < 9, 0, .30)], -1), 'pylon', split=False, flip=True); W = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], P.shape[1], 0)]); both('pylon_b', W, W[..., [2, 0]] * .3, 'dark', split=False, flip=True)
    zs = np.array([7.05, 7.08, 7.16, 7.3, 8.3, 9.3, 9.42, 9.45]); w = np.array([.004, .016, .028, .036, .036, .036, .030, .010]); h = np.array([.004, .014, .026, .034, .034, .034, .028, .010]); c = np.array([[-1, -.75], [-.75, -1], [.75, -1], [1, -.75], [1, .75], [.75, 1], [-.75, 1], [-1, .75], [-1, -.75]]); P = np.array([np.stack([x + c[:, 0] * a_, -.188 + c[:, 1] * b_, np.full(9, z)], 1) for z, a_, b_ in zip(zs, w, h)]); per = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c * [.036, .034], axis=0).T))]); both('lau', P, np.stack([P[..., 2], np.repeat(per[None], len(zs), 0)], -1), 'pylon2', split=False, flip=True)
    # antennas
    blade('ant1', (0, .60, 9.30), .30, .27, .13, .15, .030, 'dark'); blade('ant2', (0, .58, 6.70), .085, .10, .06, .05, .016, 'dark'); blade('ant3', (.80, -.545, 7.32), .13, .20, .10, .09, .018, 'dark', d=(.1, -1, 0)); blade('ant4', (0, -.585, 1.75), .075, .12, .07, .04, .014, 'dark', d=(0, -1, 0))
    # position lights on the air ducts, light at the end of the fin fairing
    e = A.ellipse(6.62, np.array([12.]))[0]; ball('light', e + [-.004, 0, 0], (.018, .022, .055), 'light_r', 8, 5, mirror=True); ball('taillight', (0, .60, 13.262), (.026, .026, .022), 'light_w', 8, 5)
    # arrester hook between the engines
    tube('hook', [(0, -.44, 11.52), (0, -.40, 11.9), (0, -.335, 12.6), (0, -.265, 13.2)], [.012, .020, .020, .018], 'white', 8); slab('shoe', (0, -.235, 13.24), (.12, .13, .06), 'white', rot=12, bevel=.02)
    # small air scoops under the belly
    for x, z in ((.32, 8.82), (.86, 9.10)):
        P, s, f = S.outline(z); i = np.flatnonzero(s >= f['C'])[::-1]; j = i[np.argmin(np.abs(P[i, 0] - x) + 9 * (P[i, 1] > 0))]; y = P[j, 1]; n = len(A.PATCHES); slab('scoop', (x, y - .012, z), (.075, .055, .17), 'skin', bevel=.006, taper=(1, (.8, .3)), mirror=True)
        for p in A.PATCHES[n:]:
            if p.name.startswith('scoopf'): p.UV = sw('black', p.P)
    # static dischargers
    for q in (3.84, 4.02, 4.2): z = S.wing_te(q); y = float(S._wy(q)); tube('wick', [(q, y, z - .01), (q, y - .004, z + .11)], [.004, .0025], 'black', 3, mirror=True)
    for y in (2.35, 2.5): z = A.fin_te(y); tube('wickf', [(0, y, z - .01), (0, y, z + .10)], [.004, .0025], 'black', 3, obj='Rudder')


def gun():
    """fairing of the 20 mm gun on the left side, with the blast trough in front"""
    Z = np.array([4.40, 4.46, 4.52, 4.58, 4.64, 4.70, 4.76, 4.83, 4.90, 4.98, 5.07, 5.17, 5.28, 5.38]); Y = np.linspace(.40, .190, 10); P = np.zeros((len(Z), len(Y), 3)); U = np.zeros((len(Z), len(Y), 2))
    for i, z in enumerate(Z):
        yc = lerp(.285, .297, (z - 4.4) / .98)
        for j, y in enumerate(Y):
            p, n, a = surf(z, y, -1); r = (y - yc) / .100; b = max(0, 1 - r * r) ** 1.2 * smooth(4.42, 4.66, z) * (1 - smooth(4.95, 5.38, z)); tr = max(0, 1 - (r / .42) ** 2) * smooth(4.42, 4.50, z) * (1 - smooth(4.72, 4.79, z)); h = .036 * b - .055 * tr; e = i in (0, len(Z) - 1) or j in (0, len(Y) - 1)
            q, s, f = S.outline(z); P[i, j] = p + n * (h + (.0025 if not e else -.002)); U[i, j] = (z, S.chart_v(z, f, a, True))
    add(Patch('gun', P, U, 'front_L', flip=True))


def build():
    n = len(A.PATCHES); canopy_parts(); cockpit(); pilot(); outside(); gun(); return A.PATCHES[n:]
