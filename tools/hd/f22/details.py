"""F-22A: canopy, cockpit with pilot, fairings of the flap actuators, hook fairing, air data probes, lights and other small parts."""
import numpy as np
import shape as S, airframe as A
from shape import K, smooth, lerp, _t
from kit import crew
from kit.geom import PATCHES, Patch, add, both, at, outward
from kit.bits import sw, one, tube, ball, slab


# ---------------------------------------------------------------- canopy: one piece of glass without a frame
def glass(z, u):
    """point of the glass; u = -1 left edge, 0 top, 1 right edge"""
    P, s, f = S.outline(z); x, y = at(P, s, abs(u) * f['G']); return np.array([x * np.sign(u) if u else 0., y, z])


def canopy():
    Z = [2.7355] + [z for z in A.R_NOSE if z > 2.74] + [z for z in A.R_ROOF[1:] if z < 5.3215]; U = np.linspace(-1, 1, 25); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass'))
    # seal along its edge, on the inside
    R = []
    for z in Z[1:]:
        P, s, f = S.outline(z); w = min(.030, f['G'] * .5); a, b = at(P, s, np.array([f['G'], f['G'] - w])); d = (b - a) / max(np.linalg.norm(b - a), 1e-9); n = np.array([-d[1], d[0]]); n = n if n @ (np.array([0, .6]) - b) > 0 else -n; R.append([(*(a + n * .001), z), (*(b + n * .001), z), (*(b + n * .012), z), (*(a + n * .012), z)])
    R = np.array(R); one('seal', R, 'dark', True); one('seal_L', R * [-1, 1, 1], 'dark')


# ---------------------------------------------------------------- cockpit
PILOT = (.525, -.285)           # up and aft from the layout in kit/crew.py


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    Z = [z for z in A.R_NOSE if z >= 2.84] + [z for z in A.R_ROOF[1:] if z <= 5.312]; R = []
    for z in Z:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); w = smooth(2.95, 3.5, z); back = smooth(4.62, 4.85, z); xc = max(xs - .030, .02); yc = lerp(min(ys - .05, lerp(ys - .05, .70, w)), ys - .06, back); xi = min(.23, xc * .6); yf = min(lerp(lerp(yc - .02, .22, smooth(3.35, 3.62, z)), yc - .01, back), yc - .01)
        R.append([(xs, ys, z), (xs - .010, ys + .004, z), (max(xs - .026, .015), ys - .014, z), (xc, yc + .03, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R.append([(0, glass(5.3215, 0)[1] - .002, 5.3215)] * 8); R = np.array(R); M = np.array([-1, 1, 1])
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    # glare shield and instrument panel
    Z = np.array([2.752, 2.79, 2.85, 2.93, 3.03, 3.16, 3.3, 3.42, 3.52, 3.58, 3.61]); V = np.linspace(-1, 1, 13); R = []
    for z in Z:
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); h = K({2.752: ys - .004, 2.85: ys - .004, 3.0: .872, 3.2: .935, 3.4: .985, 3.52: 1.005, 3.58: 1.004, 3.61: .99})(z); R.append(np.stack([max(xs - .018, .004) * V, ys - .010 + max(h - ys + .010, .002) * (1 - np.abs(V) ** 3.2), np.full(13, z)], 1))
    R.append(R[-1] + [0, -.05, .012]); one('shield', np.array(R), 'black')
    x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5); P = np.array([[(.42 * u * (1 - .18 * (1 - v) ** 2), lerp(.36, .985 - .07 * abs(u) ** 3, v), lerp(3.76, 3.605, v)) for u in x] for v in y]); add(Patch('panel', P, np.stack([np.repeat(x[None] * .42, 5, 0), np.repeat(y[:, None] * .63, 9, 1)], -1), 'panel', flip=True))
    slab('pedestal', (0, .46, 3.88), (.18, .24, .22), 'console', rot=-18)
    # head-up display: housing, glass with a frame at its sides
    slab('hudbase', (0, .995, 3.47), (.20, .085, .26), 'black', rot=4, taper=((.7, .5), 1), bevel=.02); slab('hudbox', (0, 1.045, 3.555), (.21, .05, .12), 'black', bevel=.012)
    a = np.linspace(-1, 1, 9); P = np.array([np.stack([a * (.150 - .018 * v), np.full(9, 1.065 + .235 * v) - .02 * v * a ** 2, 3.475 + .175 * v - .018 * a ** 2], 1) for v in np.linspace(0, 1, 4)]); add(Patch('hudglass', P, P[..., [0, 1]], 'glass', 'Canopy', 'glass', flip=False)); [tube('hudarm', P[:, k], .006, 'black', 5) for k in (0, -1)]; tube('hudrim', P[-1], .004, 'black', 5)
    # stick on the right console, throttles on the left one
    tube('stick', [(.36, .69, 3.90), (.358, .78, 3.895), (.35, .85, 3.90)], [.017, .020, .017], 'black', 7); tube('throttle', [(-.36, .69, 3.92), (-.36, .775, 3.90), (-.35, .785, 3.97)], [.014, .024, .020], 'black', 6)
    y, z = PILOT; crew.seat((0, y, z + .27)); n0 = len(PATCHES)
    for s in (1, -1): slab('side', (s * .185, .10, 4.10), (.02, .22, .40), 'seat', rot=8, bevel=.006)
    crew.move(n0, (0, y, z + .27)); crew.pilot((0, y, z), [[(s * .19, .49 + y, 4.51 + z), (s * .275, .37 + y, 4.48 + z), (s * .335, .26 + y, 4.40 + z), (s * .355, .285 + y, 4.26 + z), (s * .355, .31 + y, hz + .06)] for s, hz in ((1, 3.92), (-1, 3.95))], [(.354, .835, 3.91), (-.354, .805, 3.94)])
    # behind the seat
    slab('shelf', (0, 1.00, 4.98), (.72, .05, .44), 'cockpit', bevel=.02); slab('unit1', (0, 1.08, 4.86), (.34, .13, .20), 'black', bevel=.025); slab('unit2', (.12, 1.07, 5.08), (.16, .08, .18), 'dark', bevel=.015); slab('unit3', (-.13, 1.06, 5.07), (.14, .07, .20), 'gray', bevel=.015); tube('strut', [(-.20, 1.02, 4.80), (-.18, 1.26, 4.90), (.18, 1.26, 4.90), (.20, 1.02, 4.80)], .012, 'dark', 6, up=(0, 0, 1))


# ---------------------------------------------------------------- outside
def side(z, dt, s=1):
    """point of the nose at the distance dt below (+) or above (-) the chine, with the outward direction"""
    P, a, f = S.outline(z); t = f['E'] + dt; d = at(P, a, t + .01) - at(P, a, t - .01); p = at(P, a, t); n = np.array([d[1], -d[0]]) / np.linalg.norm(d); n = n if n @ (p - np.array([0, .1])) > 0 else -n; return np.array([p[0] * s, p[1], z]), np.array([n[0] * s, n[1], 0.])


def fairing(name, x, z0, z1, w, h, cut, obj, tail):
    """teardrop over the actuator of a control surface, below the wing; cut: hinge line z(x), behind it the piece moves with the surface; tail: share of its height left at its end"""
    g = np.array([0, .02, .06, .12, .2, .3, .42, .54, .66, .78, .9, 1.]); zc = float(cut(x)); v = np.linspace(-1, 1, 9); a, b = z0 + g[g < .99] * (zc - z0), zc + np.linspace(0, 1, 7) * (z1 - zc)
    def pts(zz, off):
        R = []
        for z in zz:
            q = (z - z0) / (z1 - z0); k = np.sin(np.pi * min(q / .84, 1) ** .62) if q < .42 else 1.; k = (min(q / .40, 1) ** .55) * lerp(1, tail, smooth(.45, 1, q)); xx = x + v * w * min(q / .34, 1) ** .6 * lerp(1, .82, smooth(.5, 1, q)); zz_ = z + (cut(xx) - zc); R.append(np.stack([xx, S.wing_y(xx, zz_)[1] - h * k * (1 - v * v) ** 1.15 + .0015 - off, zz_], 1))
        return np.array(R)
    for n, zz, o in ((name, np.append(a, zc - .004), 'Body'), (name + '2', b + .008, obj)): P = pts(zz, 0); both(n, P, np.stack([P[..., 0], P[..., 2] - S.wing_le(P[..., 0])], -1), 'wingL', o, flip=True)


def outside():
    fairing('actA', 5.02, 13.05, 14.86, .27, .085, A.hinge, 'Ail', .10); fairing('actF', 2.88, 13.42, 15.42, .31, .10, A.hinge, 'Flap', .10)
    # fairing of the arrester hook below the engines, in front of the boom
    zs = np.array([14.02, 14.05, 14.15, 14.32, 14.6, 14.95, 15.25, 15.45, 15.62]); w = np.array([.004, .03, .075, .118, .148, .150, .150, .150, .150]); d = np.array([0, .010, .032, .058, .080, .092, .088, .070, .02]); R = []
    for z, a, h in zip(zs, w, d): y = float(_t['low'](min(z, 15.75))); R.append([(0, y - h, z), (a * .55, y - h, z), (a * .86, y - h * .8, z), (a, y + .004, z)])
    R = np.array(R); both('hook', R, np.stack([R[..., 2], np.repeat(np.array([[0, .09, .13, .20]]), len(zs), 0)], -1), 'hook', split=False, flip=True)
    # air data probes under the chine
    for s in (1, -1):
        p, n = side(1.80, .055, s); q = p + n * .055; tube('pitot', [p - n * .01, p + n * .035 + [0, 0, -.012], q + [0, 0, -.05], q + n * .003 + [0, 0, -.14], q + n * .004 + [0, 0, -.22]], [.017, .015, .012, .010, .005], 'dark', 7)
        p, n = side(1.52, -.16, s); tube('alpha', [p - n * .006, p + n * .030, p + n * .034 + [0, 0, -.06]], [.012, .009, .004], 'dark', 6)
    # lights: wing tips, sides of the air intakes, ends of the tail beams
    for s, c in ((1, 'light_r'), (-1, 'light_l')): u, l = S.wing_y(6.74, 13.05); ball('lightw', (s * 6.745, (u + l) / 2, 13.02), (.042, .018, .11), c, 8, 5); ball('lightt', (s * 6.62, float(S.wing_y(6.62, 13.4)[0]) - .001, 13.42), (.035, .010, .045), 'light_w', 8, 5)
    for s, c in ((1, 'light_r'), (-1, 'light_l')): ball('lighti', (s * 2.052, .150, 6.35), (.012, .022, .07), c, 8, 5)
    ball('beacon', (0, float(_t['bot'](4.2)) - .002, 4.2), (.04, .020, .06), 'red', 10, 5); ball('beacon2', (0, float(_t['top'](7.0)) + .001, 7.0), (.035, .014, .055), 'red', 10, 5)


def build(): canopy(); cockpit(); outside()
