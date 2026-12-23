"""F-CK-1: canopy, cockpit with pilot, pylons, gun, antennas, probes, lights and other small parts."""
import numpy as np
import shape as S
import airframe as A
from airframe import Patch, add, both, lerp
from shape import K, smooth, _t
from kit import bits, crew
from kit.geom import outward
from kit.bits import sw, one, tube, ball, slab, blade

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'pitot', 'yellow', 'harness', 'boot', 'hud', 'skin']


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
    crew.seat()
    # equipment behind the seat
    slab('deckbox', (0, .56, 5.10), (.26, .07, .40), 'black', bevel=.02); slab('unit', (.03, .635, 5.05), (.12, .08, .14), 'dark', bevel=.015); slab('unit2', (-.02, .665, 5.21), (.09, .10, .09), 'dark', bevel=.012); tube('strut', [(-.13, .54, 5.00), (-.12, .69, 4.94), (.12, .69, 4.94), (.13, .54, 5.00)], .010, 'dark', 6, up=(0, 0, 1))


def pilot():
    H = ((1, 3.88), (-1, 3.90)); crew.pilot((0, 0, -.27), [[(s * .185, .49, 4.24), (s * .245, .40, 4.22), (s * .272, .285, 4.17), (s * .270, .25, 4.06), (s * .266, .255, hz + .06)] for s, hz in H], [(s * .264, .262, hz + .015) for s, hz in H])


# ---------------------------------------------------------------- outside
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
