"""F-22A: the weapon bays. The main bay under the belly has two chambers, left and right of a partition, each with three ejection launchers and a
two-piece folding door; next to each air intake there is a narrow bay for one Sidewinder, with two doors and a launcher that swings out.

Everything is built with the doors closed. The doors and the launchers are objects of their own; HINGE tells build_hd.py how they move."""
import numpy as np
if __name__ == '__main__': import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
import shape as S, airframe as A
from shape import YB, XH, lerp
from kit import coat, bits
from kit.geom import PATCHES, Patch, add, at
from kit.bits import sw, tube, ball, slab

bits.SW[:] = ['black', 'cockpit', 'console', 'seat', 'cushion', 'suit', 'glove', 'helmet', 'visor', 'mask', 'metal', 'light_l', 'light_r', 'light_w', 'dark', 'rail', 'white', 'probe', 'yellow', 'harness', 'boot', 'skin', 'frame', 'belly', 'lens', 'bay', 'pipe', 'wire', 'brown', 'gray', 'red', 'seal']

Z0, Z1 = 6.72, 11.25            # ends of the main bay
XF = .545                       # line at which the main doors fold
TH = .032                       # thickness of the doors
YR = -.30                       # roof of the main bay
UPV = .43                       # where the two doors of a side bay meet, from its upper edge to its lower edge
FRAMES = (7.30, 7.58, 7.86, 8.14, 8.43, 9.72, 10.02, 10.32, 10.58)
RACKS = ((.32, 9.10), (.60, 8.75), (.88, 9.10))          # launchers: x, middle z
MISSILES = dict(rad=[(x, -.56, z - .28) for x, z in RACKS], ir=(1.385, -.305, 8.66))         # where the missiles hang (middle)
OUT = np.array([.728, -.686])   # direction (x, y) in which the side launchers move out
RIM = {}                        # for paint.py: edges of the side bay on its chart


def face(name, P, chart, d, UV=None, obj='Body', col=None, mat='paint'):
    """a patch on the right side whose front looks in the direction d (one vector or one for every point)"""
    P = np.asarray(P, float); p = Patch(name, P, sw(col, P) if col else (P[..., [2, 0]] if UV is None else UV), 'sw' if col else chart, obj, mat); n = coat.normals(p); a = np.linalg.norm(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)), axis=-1); p.flip = bool(np.sum(n * np.asarray(d, float) * a[..., None]) < 0); return add(p)


def twin(n0, obj=None):
    """the same parts on the left side; obj: name of the moving object they belong to"""
    for p in list(PATCHES[n0:]):
        c = p.chart
        if obj: p.obj = obj + 'R'
        if c.endswith('_R'): q = p.mirror(c[:-1] + 'L', (obj + 'L') if obj else p.obj, p.name + '_L')
        else: q = p.mirror(c, (obj + 'L') if obj else p.obj, p.name + '_L')
        PATCHES.append(q)


def plate(name, O, n, co, uo, ci, ui, th=TH):
    """a door: the grid O is its outside, n points inwards"""
    O = np.asarray(O, float); n = np.append(n, 0.); I = O + n * th; face(name + '_o', O, co, -n, uo); face(name + '_i', I, ci, n, ui); m = O.reshape(-1, 3).mean(0)
    for k, (a, b) in enumerate(((O[0], I[0]), (O[-1], I[-1]), (O[:, 0], I[:, 0]), (O[:, -1], I[:, -1]))): W = np.stack([a, b]); d = W - m; d -= (d @ n)[..., None] * n; face(f'{name}_e{k}', W, None, d, col='seal')


# ---------------------------------------------------------------- main bay
EPS = .0012                     # the doors are this much larger than their openings: no light through the gaps
X_A = np.array([XH + EPS, .95, .864, .80, .725, .61, XF - EPS])
X_B = np.array([XF + EPS, .496, .38, .267, .15, .06, A.XK - EPS])


def doors():
    g = np.linspace(0, 1, 11)
    for nm, xs in (('DoorA', X_A), ('DoorB', X_B)):
        n0 = len(PATCHES); a, b = A.bay_front(xs) - EPS, A.bay_back(xs) + EPS; Z = a + g[:, None] * (b - a); O = np.stack([np.repeat(xs[None], len(g), 0), np.full(Z.shape, YB), Z], -1); U = O[..., [2, 0]]; plate(nm, O, (0, 1.), 'bel_R', U, 'doorin', U)
        xm, w = (xs[0] + xs[-1]) / 2, abs(xs[0] - xs[-1])          # stiffeners inside
        for x in (xs[0] - .045, xs[-1] + .045): slab('rib', (x, YB + TH + .008, 8.80), (.030, .018, 3.86), 'bay', bevel=.004)
        for z in (7.10, 7.62, 8.14, 8.66, 9.18, 9.70, 10.22, 10.72): slab('rib', (xm, YB + TH + .007, z), (w - .06, .016, .030), 'bay', bevel=.004)
        if nm == 'DoorA':           # goose-necked hinges
            for z in (7.02, 7.95, 8.88, 9.81, 10.66): slab('hinge', (XH - .055, YB + TH + .022, z), (.10, .045, .05), 'bay', bevel=.008)
        twin(n0, nm)


def roof(x): return YR - .045 * (1 - ((np.asarray(x, float) - .54) / .5) ** 2)


def chamber():
    n0 = len(PATCHES); xs = np.array([A.XK, .15, .30, .45, .60, .75, .90, 1.0, 1.055]); X = A.X_BEL; X = np.append(X, A.XK); zs = np.array([7.05, 7.4, 7.9, 8.4, 8.9, 9.4, 9.9, 10.3, 10.72])
    # the edge in front: the skin's saw teeth, a white landing for the door's teeth behind them, then the bulkhead
    zf = A.bay_front(X); o = np.ones(len(X)); P = np.array([np.stack([X, o * y, z], 1) for y, z in ((YB, zf), (YB + TH + .004, zf), (YB + TH + .004, 6.835 * o), (-.60, 6.915 * o), (-.42, 6.99 * o), (YR + .02, 7.05 * o))]); v = np.array([0, .036, .20, .42, .62, .75])
    face('front', P[1:], 'bay', (0, -.3, 1), np.stack([np.repeat(X[None] + 6.6, 5, 0), np.repeat(2.3 + v[1:, None], len(X), 1)], -1)); face('front_e', P[:2], None, (0, 0, 1), col='seal')
    X2 = A.XB2[:-1]; zb = A.bay_back(X2); o = np.ones(len(X2)); P = np.array([np.stack([X2, o * y, z], 1) for y, z in ((YB, zb), (YB + .022, zb), (YB + .030, zb - .012), (-.70, lerp(zb, 10.98, .75)), (-.62, 10.90 * o), (-.45, 10.81 * o), (YR + .02, 10.72 * o))]); v = np.array([0, .02, .035, .26, .38, .57, .74])
    face('back', P[1:], 'bay', (0, -1, -.6), np.stack([np.repeat(X2[None] + 8.0, 6, 0), np.repeat(2.3 + v[1:, None], len(X2), 1)], -1)); face('back_e', P[:2], None, (0, 0, -1), col='seal')
    # roof, outer wall, partition with its lower edge
    P = np.array([np.stack([xs, roof(xs), np.full(len(xs), z)], 1) for z in zs]); face('roof', P, 'bay', (0, -1, 0))
    ys = np.array([YB + .002, -.76, -.62, -.46, -.36, YR]); zw = np.array([6.80, 7.05, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.4, 10.72, 10.88]); x = np.array([XH + .001, XH + .010, 1.058, 1.058, 1.058, 1.055]); P = np.array([np.stack([x, ys, np.full(len(ys), z)], 1) for z in zw]); face('wall', P, 'bay', (-1, 0, 0), np.stack([P[..., 2], 1.15 + (P[..., 1] - YB)], -1))
    P = np.array([np.stack([np.full(len(ys), A.XK), ys, np.full(len(ys), z)], 1) for z in zw]); P[:, 0, 1] = YB; face('partition', P, 'bay', (1, 0, 0), np.stack([P[..., 2], 1.75 + (P[..., 1] - YB)], -1))
    z = np.array([6.655, 7.4, 8.2, 9.0, 9.8, 10.90]); P = np.array([[(0, YB, q), (A.XK, YB, q)] for q in z]); face('keelbar', P, 'bel_R', (0, -1, 0)); W = np.array([[(0, YB, q), (A.XK, YB, q)] for q in (10.90, 10.905)]); W[1, 0, 2] = 10.88
    # frames across the roof and down the wall
    path = np.array([(A.XK, float(roof(A.XK))), (.30, float(roof(.30))), (.55, float(roof(.55))), (.80, float(roof(.80))), (.97, float(roof(.97))), (1.055, -.40), (1.056, -.55), (1.056, -.72)]); nn = np.array([(0, -1), (0, -1), (0, -1), (0, -1), (-.45, -.9), (-.95, -.3), (-1, 0), (-1, 0)]); dep = np.array([.075, .066, .06, .066, .06, .055, .05, .03])[:, None]
    for z in FRAMES:
        t = .019; tip = path + nn * dep; Q = lambda p, q: np.concatenate([p, np.full((len(p), 1), q)], 1); P = np.array([Q(path, z - t), Q(tip, z - t), Q(tip, z + t), Q(path, z + t)]); d = np.zeros(P.shape); d[0, :, 2] = d[1, :, 2] = -1; d[2, :, 2] = d[3, :, 2] = 1; d[1:3, :, :2] += nn; face('frame', P, None, d, col='bay')
    for z in (7.16, 7.44, 7.72, 8.0, 8.3, 8.6, 8.9, 9.2, 9.5, 9.85, 10.15, 10.45): slab('web', (A.XK + .018, -.56, z), (.036, .46, .022), 'bay', bevel=.004)          # stiffeners of the partition
    # the launchers
    for x, z in RACKS: rack(x, z)
    # rotary actuators along the hinge line, pipes and hoses
    tube('shaft', [(1.012, -.755, 6.95), (1.012, -.755, 10.74)], .017, 'bay', 6, cap=False)
    for z in (7.02, 7.95, 8.88, 9.81, 10.66): tube('actuator', [(1.012, -.755, z - .11), (1.012, -.755, z + .11)], .034, 'bay', 8)
    tube('duct', [(.115, -.42, 6.99), (.115, -.43, 7.15), (.115, -.44, 7.35), (.125, -.44, 7.7), (.13, -.43, 8.2), (.13, -.42, 8.5), (.12, -.36, 8.62)], .040, 'pipe', 8); tube('collar', [(.115, -.435, 7.12), (.115, -.44, 7.26)], .049, 'bay', 8)
    tube('hose', [(.24, -.36, 7.02), (.25, -.45, 7.14), (.33, -.47, 7.24), (.42, -.43, 7.28), (.47, -.36, 7.36)], .034, 'bay', 8); ball('valve', (.45, -.40, 7.17), (.062, .055, .062), 'bay', 10, 6)
    for y, x, r, c in ((-.40, .20, .010, 'wire'), (-.385, .225, .008, 'brown'), (-.47, .055, .010, 'wire'), (-.52, .055, .009, 'wire'), (-.57, .056, .008, 'brown'), (-.405, .985, .009, 'wire'), (-.42, 1.0, .007, 'brown')): tube('line', [(x, y, 7.0), (x + .006, y - .012, 7.9), (x - .004, y + .004, 8.8), (x + .005, y - .008, 9.8), (x, y, 10.72)], r, c, 5, cap=False)
    for (a, b, q), c in ((((.22, -.40), (.92, -.40), 7.44), 'wire'), (((.12, -.45), (.70, -.39), 7.74), 'wire'), (((.30, -.38), (.98, -.42), 8.02), 'brown'), (((.12, -.44), (.98, -.42), 8.30), 'wire'), (((.10, -.44), (.96, -.42), 9.86), 'wire'), (((.14, -.46), (.80, -.39), 10.18), 'brown'), (((.20, -.41), (.98, -.44), 10.46), 'wire')):
        a, b = np.array(a), np.array(b); m = np.array([(*lerp(a, b, k), q + .022 * np.sin(5 * k + 9 * q)) for k in np.linspace(0, 1, 6)]); m[1:-1, 1] -= .008; tube('cable', m, .0055, c, 5, cap=False)
    slab('box', (.50, -.385, 7.72), (.24, .09, .20), 'black', bevel=.008); slab('box2', (.79, -.375, 7.72), (.20, .07, .20), 'bay', bevel=.01); slab('label', (.50, -.4315, 7.69), (.07, .003, .04), 'yellow', bevel=.001); slab('box3', (.36, -.385, 10.17), (.22, .08, .18), 'gray', bevel=.01); slab('box4', (.74, -.38, 10.17), (.26, .07, .17), 'bay', bevel=.01)
    twin(n0)


def rack(x, z):
    """LAU-142 ejection launcher"""
    y0, y1 = -.345, -.448; w, l = .068, .50; b = .012; X = np.array([-w, -w, -w + b, w - b, w, w]); Y = np.array([y0, y1 + b, y1, y1, y1 + b, y0]); zz = np.array([-l, -l + .02, -.17, .17, l - .02, l]); P = np.array([np.stack([x + X * (.93 if k in (0, 5) else 1), np.where(Y < y0, Y + (.008 if k in (0, 5) else 0), Y), np.full(6, z + q)], 1) for k, q in enumerate(zz)])
    v = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]); d = np.zeros(P.shape); d[..., 0] = np.sign(X) * (np.abs(X) > w - 1e-6); d[..., 1] = -1. * (Y < y1 + b + 1e-6); face('rack', P, 'lau', d, np.stack([np.repeat(zz[:, None] + l, 6, 1), np.repeat(v[None], 6, 0)], -1))
    for k, q in ((0, -1), (-1, 1)): e = P[k]; W = np.stack([e, np.repeat(np.array([[x, y0, z + zz[k]]]), 6, 0)]); face('rack_e', W, None, (0, 0, q), col='bay')
    for q, s in ((-l - .085, -1), (l + .05, 1)): slab('rack_h', (x, -.405, z + q), (.100, .070, .17 if s < 0 else .10), 'bay', bevel=.012); slab('rack_p', (x, -.40, z + q + s * (.10 if s < 0 else .06)), (.046, .036, .05), 'dark', bevel=.006)
    for q in (-.27, .30): slab('foot', (x, -.462, z + q), (.050, .030, .10), 'dark', bevel=.008); [slab('sway', (x + s * .058, -.468, z + q), (.014, .046, .05), 'metal', bevel=.004) for s in (1, -1)]
    tube('rack_t', [(x + .083, -.375, z - .42), (x + .085, -.385, z), (x + .083, -.375, z + .42)], .008, 'wire', 5)


# ---------------------------------------------------------------- side bays
def side_pt(z, q):
    """place on the slanted side between the upper (q = 0) and the lower edge (1) of the bay, with its chart coordinates"""
    P, s, f = A.feats(z); t = f['U'] + q * (f['W'] - f['U']); return np.append(at(P, s, t), z), (z, A.c_low(z, f, t))


def side_ends(q):
    """front and rear end of the opening"""
    k = np.interp(q, [0, UPV, 1], [0, 1, 0]); return 7.09 - .115 * k, 10.30 + .09 * k


def side_doors():
    g = np.linspace(0, 1, 9); n = -OUT
    for nm, qs in (('DoorC', (-.0015, .14, .28, UPV + .0015)), ('DoorD', (UPV - .0015, .60, .80, 1.0015))):
        n0 = len(PATCHES); R = [[side_pt(z, q) for q, z in ((q, lerp(side_ends(q)[0] - EPS, side_ends(q)[1] + EPS, k)) for q in qs)] for k in g]; O = np.array([[p for p, _ in r] for r in R]); U = np.array([[u for _, u in r] for r in R]); plate(nm, O, n, 'side_R', U, 'doorin', U + [0, 1.4], .026)
        a, b = O[4, 0, :2], O[4, -1, :2]
        for z in ((7.32, 8.2, 9.25, 10.12) if nm == 'DoorC' else (7.3, 7.95, 8.7, 9.45, 10.12)):
            m = lerp(a, b, .5) + n * .034; w = b - a; ang = np.array([w[0], w[1], 0]) / np.linalg.norm(w); L = np.array([np.append(lerp(a, b, k) + n * h, z) for k, h in ((.06, .030), (.3, .046), (.7, .046), (.94, .030))]); tube('srib', L, .013, 'bay', 5, flat=1.3)
        for k, r in ((.34, .016), (.66, .016)) if nm == 'DoorC' else ((.5, .012),): c = lerp(a, b, k) + n * .055; tube('srod', [np.append(c, 7.16), np.append(c, 8.7), np.append(c, 10.24)], r, 'bay', 6)
        twin(n0, nm)


def side_bay():
    n0 = len(PATCHES); Q = np.array([(1.165, -.605), (1.118, -.50), (1.115, -.35), (1.115, -.20), (1.20, -.075), (1.38, -.02), (1.62, -.03)]); zs = np.array([6.973, 7.09, 7.4, 7.9, 8.4, 8.9, 9.4, 9.9, 10.30, 10.389]); P = []
    for z in zs: P.append([side_pt(z, 1.)[0]] + [np.append(q, z) for q in Q] + [side_pt(z, 0.)[0]])
    P = np.array(P); c = np.array([1.42, -.33, 0]); d = (c - P) * [1, 1, 0]; v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[4], axis=0), axis=1))]); face('sbay', P, 'sbay', d, np.stack([P[..., 2], np.repeat(v[None], len(zs), 0)], -1)); RIM['v'] = v[-1]
    for k, s in ((0, 1), (-1, -1)): e = np.concatenate([P[k], P[k][:1]]); W = np.stack([e, np.repeat(np.array([[1.40, -.30, e[0, 2]]]), len(e), 0)]); face('sbay_e', W, 'sbay', (0, 0, s), np.stack([W[..., 0] + 6.0 + 1.2 * (s < 0), 1.55 + W[..., 1] + .8], -1)); RIM[s] = [(e[j, 0] + 6.0 + 1.2 * (s < 0), 1.55 + e[j, 1] + .8) for j in (-2, 0)]
    n = d[4] / np.linalg.norm(d[4], axis=1)[:, None]
    for z in (7.35, 7.92, 8.72, 9.52, 10.08): b = P[4, 1:-1] * [1, 1, 0]; tip = b + n[1:-1] * .034; t = np.array([0, 0, .014]); F = np.array([b + [0, 0, z] - t, tip + [0, 0, z] - t, tip + [0, 0, z] + t, b + [0, 0, z] + t]); w = np.zeros(F.shape); w[:2, :, 2] = -1; w[2:, :, 2] = 1; w[1:3] += n[1:-1]; face('sframe', F, None, w, col='bay')
    for x, y, r, c in ((1.150, -.45, .012, 'pipe'), (1.150, -.40, .009, 'wire'), (1.150, -.36, .008, 'brown'), (1.30, -.075, .010, 'wire')): tube('sline', [(x, y, 7.0), (x + .01, y - .008, 8.0), (x, y + .006, 9.2), (x + .004, y, 10.36)], r, c, 5, cap=False)
    slab('sbox', (1.19, -.30, 10.14), (.10, .22, .16), 'black', bevel=.01); slab('sbox2', (1.20, -.25, 7.16), (.12, .20, .12), 'gray', bevel=.01); twin(n0)
    # the launcher: rail with its head, two arms that come out of the wall behind it
    n0 = len(PATCHES); m = np.array(MISSILES['ir'][:2]); up = np.array([OUT[1], -OUT[0]]); a = np.degrees(np.arctan2(OUT[1], OUT[0]))
    def bar(name, c, w, h, z0, z1, col, b=.008):
        """a beam along z: middle c in the section, width w across and h along OUT"""
        X = np.array([(-w, -h + b), (-w, h - b), (-w + b, h), (w - b, h), (w, h - b), (w, -h + b), (w - b, -h), (-w + b, -h), (-w, -h + b)]); p = np.array([[np.append(c + up * x + OUT * y, z) for x, y in X] for z in (z0, z1)]); q = p - np.append(c, 0); q[..., 2] = 0; face(name, p, None, q, col=col)
        for k, s in ((0, -1), (1, 1)): e = np.stack([p[k], np.repeat(p[k].mean(0)[None], 9, 0)]); face(name + '_e', e, None, (0, 0, s), col=col)
    r = m - OUT * .098; bar('srail', r, .034, .027, 7.62, 9.86, 'rail'); bar('srail2', r - OUT * .042, .026, .020, 7.95, 9.50, 'gray'); bar('shead', r, .040, .036, 7.50, 7.63, 'dark'); bar('sshoe', m - OUT * .069, .012, .006, 7.80, 9.70, 'dark', .002)
    for z in (8.10, 9.32):
        for e in (-.045, .045): c = r - OUT * .05; tube('sarm', [np.append(c, z + e), np.append(c - OUT * .22, z + e * 1.3), np.append(c - OUT * .46, z + e * 1.6)], .017, 'rail', 6)
        tube('spin', [np.append(r - OUT * .06, z - .07), np.append(r - OUT * .06, z + .07)], .022, 'metal', 6)
    twin(n0, 'Arm')


# ---------------------------------------------------------------- how the parts move
def hinges():
    """hinge lines on the right side: {object: (point, point)}, for CFG in build_hd.py; the launcher's is only the place it moves from"""
    a, b = side_pt(7.2, 0.)[0], side_pt(10.2, 0.)[0]; c, d = side_pt(7.2, 1.)[0], side_pt(10.2, 1.)[0]; return dict(DoorA=((XH, YB, 7), (XH, YB, 11)), DoorB=((XF, YB + TH + .018, 7), (XF, YB + TH + .018, 11)), DoorC=(a, b), DoorD=(c, d))


def turn(P, a, b, deg):
    """points turned about the line a-b"""
    a, b = np.asarray(a, float), np.asarray(b, float); k = (b - a) / np.linalg.norm(b - a); t = np.radians(deg); q = P - a; return a + q * np.cos(t) + np.cross(k, q) * np.sin(t) + (q @ k)[..., None] * k * (1 - np.cos(t))


def pose(m=1., s=1.):
    """opens the bays for pictures (m main bay, s side bays, 0..1); the game does the same with bones (poseBones in src/50_plane.js)"""
    H = hinges(); fa = 128 * m; fb = -min(2 * fa, 174.)
    for p in PATCHES:
        n = p.obj[:-1]; left = p.obj.endswith('L')
        if n not in ('DoorA', 'DoorB', 'DoorC', 'DoorD', 'Arm'): continue
        q = p.P * [-1, 1, 1] if left else p.P
        if n == 'DoorB': q = turn(turn(q, *H[n], fb), *H['DoorA'], fa)
        elif n == 'Arm': q = q + np.append(OUT * .40 * s, 0)
        else: q = turn(q, *H[n], {'DoorA': fa, 'DoorC': 102 * s, 'DoorD': -72 * s}[n])
        p.P = q * [-1, 1, 1] if left else q


def build(): doors(); chamber(); side_doors(); side_bay()


if __name__ == '__main__': print({k: np.round(v, 4).tolist() for k, v in hinges().items()})
