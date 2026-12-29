"""Su-30SM: the small parts: the long canopy, two cockpits one behind the other with their crew, the gun's trough, probes, antennas, three pylons under each wing.
The helpers and everything that is the same start from the Su-27's (../su27/details.py, which is run first)."""
from kit import like
exec(like('su27', 'details'))

BOW = lambda u: 4.44 + .19 * abs(u) ** 1.6          # frame of the windscreen
BOW2 = lambda u: 5.60 + .10 * abs(u) ** 1.6         # frame between the two seats
WB = lambda u: .084 + .030 * np.abs(u) ** 2.2


# ---------------------------------------------------------------- canopy
def across(z, t):
    """point of the outline at arc length t from the top and the outward direction in the plane of the section"""
    P, s, f = S.outline(z); q = at(P, s, abs(t)); d = at(P, s, abs(t) + .010) - at(P, s, max(abs(t) - .010, 0)); n = np.array([-d[1], d[0]]) / np.linalg.norm(d); g = np.sign(t) if t else 1.; return np.array([q[0] * g, q[1], z]), np.array([n[0] * g, n[1], 0.])


def rim(half=1.):
    """the rear edge of the glass from the right foot over the top to the left one: heights z where the edge has a given half width"""
    zz = np.linspace(S.ZGR, S.ZG1, 3001); xx = S._x['gr'](zz); x = np.array([.442, .425, .395, .355, .31, .265, .215, .165, .11, .055, 0]); return np.interp(-x, -xx, zz)


def canopy():
    Z = [z for z in A.R_COCK if S.ZG0 <= z <= S.ZG1]; U = np.linspace(-1, 1, 27); P = np.array([[glass(z, u) for u in U] for z in Z]); add(Patch('glass', P, P[..., [2, 0]], 'glass', 'Canopy', 'glass', flip=False))
    U = np.concatenate([-np.linspace(1, 0, 15) ** .85, (np.linspace(0, 1, 15) ** .85)[1:]]); w = WB(U)
    band('bow', [(BOW(u), u) for u in U], w, -.034, .0055); band('bowr', [(BOW(u) + .010, u) for u in U], .010, -.02, .0070, 'rubber'); band('bowi', [(BOW(u), u) for u in U], w + .020, -.046, -.030, 'black')
    band('bow2', [(BOW2(u), u) for u in U], .074, -.034, .0055); band('bow2i', [(BOW2(u), u) for u in U], .092, -.046, -.030, 'black')
    for s in (1, -1): corner('cor1', lambda u: BOW(u) + WB(u) / 2 - .004, s, .130, .160); corner('cor2', lambda u: BOW2(u) - .035, s, -.140, .160); corner('cor3', lambda u: BOW2(u) + .035, s, .110, .140); corner('cor4', lambda u: BOW(u) - WB(u) / 2 + .004, s, -.120, .160)
    # rail around the foot of the glass: along both sides, over the top at the rear end
    e = np.array([.0004, .0016, .004, .0075, .012, .018, .026, .037, .052, .072, .10, .135, .185]); zs = np.concatenate([S.ZG0 + e, np.linspace(S.ZG0 + .26, S.ZGR - .06, 22)]); zr = rim(); p, n = [], []
    for z, s in [(z, 1) for z in zr[::-1]] + [(z, 1) for z in zs[::-1]] + [(zs[0], 0)] + [(z, -1) for z in zs] + [(z, -1) for z in zr[:-1]]:
        a, b = across(z, S.outline(z)[2]['G'] * .985 * s); p.append(a); n.append(b if z >= S.ZGR - .1 else normal(z, .985 * s))
    p, n = np.array(p), np.array(n); w = np.minimum(.030, .018 + np.maximum(p[:, 2] - S.ZG0, 0) * .06); bar('sill', p, n, w, -.012, .0040)
    H = [across(6.795, t) for t in np.linspace(1, -1, 21) * (S.outline(6.795)[2]['S'] - .02)]; bar('hoop', np.array([a for a, _ in H]), np.array([b for _, b in H]), .13, -.050, -.020, 'black')          # inner frame at the rear end
    for x, y in ((0, -.060), (.240, -.130), (-.240, -.130)): slab('mirror', (x, S.outline(4.50)[0][0, 1] + y, 4.545), (.130, .056, .026), 'black', bevel=.010)


# ---------------------------------------------------------------- cockpits: the rear one is higher
UP, AFT = .335, 1.36
CONS = K({3.43: 1.10, 3.8: 1.115, 4.3: 1.110, 5.26: 1.120, 5.46: 1.380, 5.62: 1.445, 6.62: 1.455, 6.76: 1.570, 6.85: 1.600})          # upper side of the consoles, the step between the cockpits, the shelf at the rear end
FLOOR = K({3.43: 1.06, 3.7: .95, 3.95: .78, 5.30: .78, 5.42: 1.05, 5.55: 1.112, 6.66: 1.115, 6.76: 1.500, 6.85: 1.590})


def station(y0, z0, H, Z):
    """instrument panel under its glare shield; y0, z0 = up and aft from the front one; H: height of the shield over z, Z: its rows (both as for the front one)"""
    V = np.linspace(-1, 1, 11); R = []
    for z in Z: P, s, f = S.outline(z + z0); xs, ys = at(P, s, f['G']) if z0 == 0 else (.452, float(H(z)) - .150); y = max(min(float(H(z)), P[0, 1] - .035), ys - .012); R.append(np.stack([(xs - min(.022, xs * .4)) * V, ys - .012 + (y - ys + .012) * (1 - np.abs(V) ** 2.8), np.full(11, z + z0)], 1))
    R.append(R[-1] + [0, -.05, .006]); one('shield', np.array(R), 'black'); q = one('shieldu', np.array(R)[1:] * [.985, 1, 1] - [0, .010, .004], 'black'); q.flip = True; x = np.linspace(-1, 1, 9); y = np.linspace(0, 1, 5)
    if z0: q = one('shieldf', np.stack([np.array(R)[0] - [0, .30, -.02], np.array(R)[0]]), 'black'); outward(q); q.flip = not q.flip          # it faces the front seat
    e = R[-1]; top = lambda a: min(1.440 + y0 - .055 * abs(a / .390) ** 2.8, float(np.interp(a, e[:, 0], e[:, 1])) + .035)          # upper edge of the panel: under the shield
    P = np.array([[(.390 * u * (1 - .10 * (1 - v) ** 2), lerp(1.095 + y0, top(.390 * u), v), lerp(4.600, 4.545, v) + z0) for u in x] for v in y]); one('panelr', P - [0, 0, .004], 'black', True); add(Patch('panelF', P, np.stack([np.repeat(x[None] * .390, 5, 0), np.repeat(y[:, None] * .345, 9, 1)], -1), 'panelF', flip=True))
    slab('panelb', (0, 1.255 + y0, 4.525 + z0), (.74, .28, .04), 'black'); slab('pedestal', (0, .970 + y0, 4.73 + z0), (.15, .34, .20), 'console', rot=-10, bevel=.01)


def crewman(y, z):
    """control stick, throttles, pilot in a K-36 seat with its two stabilising booms"""
    tube('stick', [(0, .08 + y, 4.00 + z), (0, .17 + y, 4.015 + z), (0, .245 + y, 3.985 + z)], [.014, .016, .019], 'black', 6); tube('throttle', [(-.33, .14 + y, 4.03 + z), (-.33, .225 + y, 4.015 + z), (-.32, .24 + y, 4.07 + z)], [.016, .024, .022], 'black', 6)
    o = (0, y + .02, z + .27); crew.seat(o); n0 = len(PATCHES)
    for s in (1, -1): tube('boom', [(s * .158, .50, 4.50), (s * .158, .800, 4.555), (s * .158, .815, 4.557)], [.030, .030, .018], 'metal', 8); slab('side', (s * .200, .12, 4.10), (.022, .22, .44), 'seat', rot=8, bevel=.006)
    slab('chute', (0, .755, 4.505), (.21, .10, .24), 'cushion', rot=14, bevel=.03); slab('red', (.090, .28, 3.86), (.030, .05, .05), 'red', bevel=.01); crew.move(n0, o)
    crew.pilot((0, y, z), [[(.19, .49 + y, 4.51 + z), (.255, .37 + y, 4.47 + z), (.25, .25 + y, 4.36 + z), (.14, .235 + y, 4.12 + z), (.03, .24 + y, 4.02 + z)], [(-.19, .49 + y, 4.51 + z), (-.27, .37 + y, 4.48 + z), (-.31, .25 + y, 4.38 + z), (-.325, .23 + y, 4.18 + z), (-.325, .245 + y, 4.07 + z)]], [(.012, .245 + y, 3.985 + z), (-.322, .25 + y, 4.04 + z)])


def cockpit():
    # inner wall from the edge of the glass down to the consoles, consoles, floor
    R = []
    for z in sorted([z for z in A.R_COCK if S.ZG0 < z < S.ZG1] + [5.46, 5.52]):
        P, s, f = S.outline(z); xs, ys = at(P, s, f['G']); xc = max(xs - .046, .012); yc = min(float(CONS(z)), ys - .045); xi = min(.225, xc * .6); yf = min(float(FLOOR(z)), yc - .008)
        R.append([(xs, ys, z), (max(xs - .014, .010), ys + .003, z), (max(xs - .032, .008), ys - .014, z), (xc, yc + .025, z), (xc, yc, z), (xi, yc, z), (xi, yf, z), (0, yf, z)])
    R.append([(0, S.outline(S.ZG1)[0][0, 1] - .02 * (k > 1), S.ZG1 - .0005) if k < 4 else (0, R[-1][k][1], S.ZG1 - .0005) for k in range(8)]); R = np.array(R); M = np.array([-1, 1, 1])          # (closed behind the glass)
    for n, i, j, col in (('tub', 0, 5, 'cockpit'), ('cons', 4, 6, 'console'), ('floor', 5, 8, 'black')): P = R[:, i:j]; one(n, P, col, True); one(n + '_L', P * M, col)
    for a in (0, AFT):
        for z, l, h in ((4.72, .15, .020), (4.92, .17, .026), (5.12, .13, .020)): slab('sw', (.325, float(CONS(z + a)) + h / 2, z + a), (.16, h, l), 'black', bevel=.006, mirror=True)          # switches on the consoles
    station(0, 0, K({3.44: 1.250, 3.55: 1.300, 3.7: 1.352, 3.9: 1.405, 4.1: 1.445, 4.3: 1.470, 4.45: 1.480, 4.505: 1.476, 4.535: 1.455}), (3.444, 3.457, 3.476, 3.505, 3.55, 3.62, 3.72, 3.84, 4.0, 4.15, 4.30, 4.42, 4.48, 4.515, 4.535))
    station(UP, AFT, K({4.21: 1.735, 4.26: 1.768, 4.33: 1.795, 4.42: 1.813, 4.48: 1.815, 4.505: 1.811, 4.535: 1.790}), (4.21, 4.235, 4.27, 4.33, 4.42, 4.48, 4.515, 4.535))
    # head-up display: housing on the shield, one tilted glass in a frame; in the rear cockpit a small screen that repeats it
    slab('hud', (0, 1.485, 4.34), (.205, .075, .25), 'black', bevel=.02); slab('hudl', (0, 1.523, 4.36), (.15, .010, .14), 'lens', bevel=.004)
    for s in (1, -1): slab('hudp', (s * .108, 1.580, 4.395), (.012, .190, .055), 'black', rot=24, bevel=.004)
    P = np.array([[(x, 1.505 + v * .190, 4.450 - v * .098) for x in (-.103, .103)] for v in (0, 1)]); add(Patch('hudg', P, P[..., :2], 'glass', 'Canopy', 'glass', flip=True)); slab('hudb', (0, 1.694, 4.351), (.220, .008, .012), 'black', bevel=.002)
    slab('mon', (0, 1.860, 5.820), (.190, .120, .10), 'black', bevel=.015); slab('mons', (0, 1.862, 5.871), (.150, .092, .006), 'lens', bevel=.002)
    crewman(OY, OZ); crewman(OY + UP, OZ + AFT); slab('unit', (0, 1.42, 5.545), (.50, .30, .05), 'black', bevel=.015)


# ---------------------------------------------------------------- nose, back
def nose():
    front()
    for s in (1, -1):
        # air data probes on both sides behind the canopy, small ones on the nose
        p, n = side(8.06, 1.475, s); q = p + n * .085 + [0, .060, -.04]; tube('probel', [p - n * .015 + [0, 0, .06], p + n * .045 + [0, .030, .02], q], [.050, .036, .022], 'dark', 8, up=(0, 0, 1), flat=.45); tube('probea', [q + [0, -.012, .150], q + [0, -.003, .060], q + [0, .002, -.16], q + [0, 0, -.40], q + [0, 0, -.41]], [.004, .022, .024, .020, .012], 'dark', 8); tube('probeb', [q + [0, 0, -.405], q + [0, -.002, -.41], q + [0, -.010, -.81], q + [0, -.010, -.82]], [.011, .012, .009, .004], 'probe', 8)
        for z, y in ((3.02, .270), (3.16, .100)): p, n = side(z, y, s); tube('aoa', [p - n * .01, p + n * .008, p + n * .010, p + n * .050 + [0, 0, .010], p + n * .085 + [0, 0, .022]], [.034, .032, .014, .010, .004], 'steel', 8, up=(0, 0, 1))
        p, n = side(3.68, .230, s); tube('temp', [p - n * .01, p + n * .13, p + n * .165 + [0, 0, -.045], p + n * .170 + [0, 0, -.21]], [.022, .017, .017, .012], 'white', 8, up=(0, 0, 1))
    y = lambda z: float(_t['top'](z))
    # on the back: a raked rod, a mast with an arm that points forward, a small light
    tube('ant1', [(0, y(8.80) - .01, 8.80), (0, y(8.80) + .012, 8.812), (0, y(8.80) + .33, 9.116), (0, y(8.80) + .335, 9.12)], [.030, .026, .010, .004], 'probe', 10); x = -.30; h = top_y(8.44, x); tube('mast', [(x, h - .02, 8.42), (x, h + .09, 8.455), (x, h + .175, 8.475), (x, h + .215, 8.44), (x, h + .220, 8.36), (x, h + .205, 7.90)], [.058, .046, .032, .024, .018, .008], 'black', 8, up=(1, 0, 0), flat=.35); ball('light', (-.06, top_y(8.50, .06), 8.50), (.050, .030, .070), 'white', 10, 6)
    b = lambda z: float(_t['bot'](z)); blade('ant3', (0, b(4.75) + .010, 4.75), .150, .200, .120, .085, .024, 'belly', d=(0, -1, 0)); blade('ant4', (0, b(6.55) + .010, 6.55), .120, .160, .100, .06, .020, 'black', d=(0, -1, 0)); ball('ant5', (0, b(3.62) + .012, 3.62), (.060, .040, .110), 'belly', 12, 6)
    ball('dome', (.81, top_y(11.16, .81) + .004, 11.16), (.074, .034, .088), 'white', 14, 7, mirror=True); [ball('lamp', (a, top_y(z, a) + .012, z), (.022, .020, .034), 'white', 8, 5, mirror=True) for a, z in ((1.569, 15.58), (.79, 15.66))]          # white domes on the deck, lamps on the engine bays


def gun():
    """the 30 mm gun in the root of the right strake: a trough in the steel sheets, long and pointed like a leaf, with a low lip round it; the muzzle lies inside"""
    a, b = np.array([6.64, .545]), np.array([7.44, .630]); wd = lambda k: .052 * np.sin(np.pi * np.clip(k, 0, 1) ** .85) ** .75          # ends (z, height), half the width

    def place(z, h, up):
        q, s, f = S.outline(round(float(z), 2)); x = float(np.interp(h, *zip(*sorted((p[1], p[0]) for p, t in zip(q, s) if f['H'] <= t <= f['E'])))); t = cross_x(q, s, x, f['H'], f['E']); p = at(q, s, t); d = at(q, s, t + .01) - at(q, s, t - .01); n = np.array([-d[1], d[0]]) / np.linalg.norm(d); return np.array([*(p + n * up), z])
    t = np.linspace(0, 2 * np.pi, 29); k = (1 - np.cos(t)) / 2; sg = np.where(t <= np.pi, 1, -1); c = a + (b - a) * k[:, None]; w = wd(k) * sg; L = lambda o, up: np.array([place(z + o * -np.cos(q), h + v + o * .8 * np.sin(q) * (abs(v) > 0), up) for (z, h), v, q in zip(c, w, t)])
    outward(one('gun', np.array([L(0, -.004), L(.004, .014), L(.022, .015), L(.060, -.006)]), 'steel')); m = np.array([place(z, h, .005) for z, h in c]); q = one('gunm', np.array([L(0, .006), m]), 'black'); outward(q); q.flip = not q.flip          # hollow
    q = [place(*(a + (b - a) * v), u) for v, u in ((.34, .016), (.62, .020), (.86, .004))]; tube('barrel', q, [.021, .023, .023], 'steel', 10); tube('bore', [q[0] - [0, 0, .003], q[0] + [0, 0, .004]], [.013, .013], 'black', 8)


# ---------------------------------------------------------------- three pylons under each wing, two under the engine bays, rails at the tips
XP0, DZ = 3.60, -.94


def weapons():
    for x, d in ((XP0, DZ), (XP1, 0.)):
        pylon('pyl1', x, ((.415, 13.22 + d, 15.42 + d, .098), (.360, 13.16 + d, 15.44 + d, .110), (.270, 13.18 + d, 15.40 + d, .110), (.215, 13.26 + d, 15.30 + d, .086)), 'pylon'); feet(x, .415, ((13.44 + d, 13.96 + d), (14.62 + d, 15.16 + d))); rail(x, .158, 12.62 + d, 15.78 + d, .052, .060)
    pylon('pyl2', XP2, ((.405, 14.42, 16.42, .088), (.350, 14.34, 16.44, .100), (.275, 14.36, 16.40, .100), (.225, 14.44, 16.28, .078)), 'pylon'); feet(XP2, .405, ((14.72, 15.20), (15.82, 16.26))); rail(XP2, .186, 13.98, 16.74, .038, .042)
    pylon('pyl3', XC, ((-.62, 10.98, 13.50, .135), (-.80, 10.98, 13.50, .140), (-.900, 11.02, 13.44, .135), (-.938, 11.12, 13.30, .100)), 'pylon'); [slab('eject', (XC, -.945, z), (.075, .040, .20), 'dark', bevel=.010, mirror=True) for z in (11.55, 12.85)]
    tiprail()


# ---------------------------------------------------------------- fins
WICKS = (3.94, 4.06)
RWRT, FAIR, BEACON, DUCTS = ((.300, .420, 21.27), (.055, .070, .195), 'white'), (), (13.45, 'white'), ()


def fintips():
    """three antenna rods on the outer side of each fin below its cap; the two upper ones reach beyond the rear edge"""
    for s in (1, -1):
        for y, l, q in ((3.690, .28, [(-.02, .004), (0, .012), (.26, .013), (.27, .022), (.36, .020), (.42, .008)]), (3.560, .32, [(-.02, .004), (0, .012), (.26, .013), (.29, .034), (.34, .038), (.40, .026), (.43, .008)]), (3.385, .37, [(-.02, .004), (0, .012), (.17, .013), (.18, .024), (.23, .020), (.235, .006)])):
            z0 = float(A.fin_te(y)) - l; tube('rod', [(s * (A.XF + .034 - .03 * (a < 0)), y - .06 * max(a - .2, 0), z0 + a) for a, _ in q], [r for _, r in q], 'probe', 8)
