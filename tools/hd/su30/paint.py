"""Su-30SM: the paint work. Very dark blue above and light blue below, as worn by the aircraft "38" of the Russian Naval Aviation on the picture this was made
after: white radome, fin tips and strips along the fins, black round the canopy, outlined numbers, bare steel round the muzzle of the gun, St Andrew's flag.
The tools and everything that is the same start from the Su-27's (../su27/paint.py, which is run first). Places and colours were read off the photograph (its camera
worked out from known points of the airframe); what cannot be seen on it follows drawings."""
from kit import like
exec(like('su27', 'paint', '\ncoat.setup('))

DARK, FIN, LIGHT, RADOME = rgb('293040'), rgb('363c4b'), rgb('78a4bb'), rgb('cbccc6')
PALE, HOOD, STEEL = rgb('cbc9c2'), rgb('1c1d21'), rgb('cac7c5')                              # tips, strips, covers of antennas; round the canopy; round the gun
METAL, WARM, BURNT, BLUED = rgb('655955'), rgb('77614d'), rgb('433b3d'), rgb('474f64')
RED, PAPER, INK, EDGE = rgb('a5262d'), rgb('dcdee0'), rgb('35505f'), rgb('b4bccb')
JOINTS, BOLTS, PRINT = .30, .42, .60
ZC = S.ZCH                                                      # here the charts of the front and of the back meet


def rr(y): return 2.715 + .086 * (1.05 - np.asarray(y, float))          # rear edge of the radome, slightly slanted


def feat(z):
    """features of the section at z for the chart that is being painted"""
    r = round(float(z) / .02) * .02; n = CH.name; a, b = (.004, ZC - .004) if n.startswith('front') else (ZN + .004, S.ZE - .004) if n == 'sting' else (ZD + .004, ZN - .004) if n == 'nac' else (ZC + .004, ZN - .004)
    for e in (S.ZWS, S.ZG0, S.ZG1, S.ZW, ZD, ZH, ZT): r = min(r, e - .004) if z <= e else max(r, e + .004)
    return bmap(min(max(r, a), b))[2]


def v_h(z, y): return find(z, 1, y, 0., feat(z)['E'])                                              # back, by height, from the top down to the edge
def v_sy(z, y): return find(z, 1, y, 0., feat(z)['B'])                                             # sting, by height
def rbox(fn, a, b, c, d, r=.03):
    """box with cut-off corners"""
    return path(fn, closed([(a + r, c), (b - r, c), (b, c + r), (b, d - r), (b - r, d), (a + r, d), (a, d - r), (a, c + r)]))


def slotted(fn, a, b, c, d):
    """long cover with round ends: a, b along the fuselage, c, d outwards"""
    r = (b - a) / 2; t = np.linspace(0, np.pi, 9); return path(fn, closed([((a + b) / 2 + r * np.cos(k), d - r * .8 + r * .8 * np.sin(k)) for k in t] + [((a + b) / 2 - r * np.cos(k), c + r * .8 - r * .8 * np.sin(k)) for k in t]))


# ---------------------------------------------------------------- pictures
def star(n=420):
    """red star with a white edge"""
    def dr(d, k):
        c = n * k / 2; P = lambda R: [(c + R * (1 if j % 2 == 0 else .382) * np.sin(np.pi * j / 5), c * 1.05 - R * (1 if j % 2 == 0 else .382) * np.cos(np.pi * j / 5)) for j in range(10)]
        for r, q in ((1., PAPER), (.76, RED)): d.polygon(P(c * r), fill=T8(q))
    return picture(n, n, dr, 3)


_R = [(.86, .57), (.98, .68), (.98, .88), (.80, 1), (.20, 1)]
NUM = {'3': [([(0, .22), (0, .13), (.20, 0), (.80, 0), (1, .13), (1, .46), (.86, .57)] + _R[1:] + [(.02, .88), (.02, .77)], False)],
       '8': [([(.14, .57), (0, .46), (0, .13), (.20, 0), (.80, 0), (1, .13), (1, .46), (.86, .57)], True), ([(.14, .57)] + _R + [(.02, .88), (.02, .68)], True)]}


def number(t, px=300, w=.60, stroke=.20, gap_=.333, rim=.038, fill=rgb('1e2641')):
    """number of thin light outlines, filled with a darker, bluer tone than the skin"""
    m = stroke / 2 + rim; W = px * (len(t) * w + (len(t) - 1) * gap_ + 2 * m); H = px * (1 + 2 * m)
    def dr(d, k):
        for q, c in ((stroke + 2 * rim, EDGE), (stroke, fill)):
            for i, a in enumerate(t):
                for P, shut in NUM[a]: L = [((m + i * (w + gap_) + u * w) * px * k, (m + 1 - v) * px * k) for u, v in P]; d.line(L + L[:2] if shut else L, fill=T8(c), width=int(q * px * k), joint='curve')
                if a == '3':          # closed ends of the strokes
                    for (x0, y0), (x1, y1) in ((L[1], L[0]), (L[-2], L[-1])): u = np.array([x1 - x0, y1 - y0]); u /= np.hypot(*u); e = np.array([x1, y1]) + u * rim * px * k * (c is EDGE); d.line([(x0, y0), tuple(e)], fill=T8(c), width=int(q * px * k))
    return picture(int(W), int(H), dr, 3), W / H


FLAG = [(7.56, 1.492), (7.44, 1.540), (7.35, 1.550), (7.25, 1.560), (7.28, 1.476), (7.30, 1.400), (7.34, 1.319), (7.345, 1.253), (7.47, 1.240), (7.56, 1.207), (7.66, 1.175), (7.81, 1.180), (7.805, 1.276), (7.80, 1.400), (7.71, 1.418), (7.62, 1.457)]
BARS = [[(7.25, 1.56), (7.42, 1.475), (7.59, 1.353), (7.70, 1.262), (7.81, 1.18)], [(7.34, 1.258), (7.47, 1.315), (7.59, 1.353), (7.70, 1.380), (7.80, 1.402)]]


def flag(ch, fn):
    """flag of the navy, waving: white with a blue diagonal cross; it lies across the border of two charts"""
    ch.mix(ch.poly([path(fn, closed(FLAG))]), PAPER, .96); ch.mix(ch.lines([path(fn, b) for b in BARS], .046), rgb('141d33'), .97)


def steel(ch, m, z, y, seed=11):
    """bare steel sheets round the gun, brushed along the airflow; m: where (0-1). Like a mirror they show the sky above and the haze below, with a dark band between them that climbs towards the tail (heights and tones measured on the photograph)"""
    d = y - (.89 + .20 * (z - 5.7)) + .025 * ch.noise(.40, 3, seed + 5); w = 1 - np.exp(-(d / np.where(d > 0, .215, .160)) ** 2); c = blend(np.broadcast_to(rgb('6f6c6e'), ch.col.shape), STEEL, w)
    c = c * (1 + .05 * ch.noise(.14, 4, seed) + .025 * ch.noise(.030, 16, seed + 1) + .012 * ch.noise(.012, 30, seed + 2))[..., None]; c = blend(c, rgb('a08c78'), np.clip(ch.noise(.25, 2, seed + 3), 0, 1) * .12)
    k = np.exp(-((y - .585) / .055) ** 2) * smooth(5.5, 6.55, z) * smooth(6.95, 6.7, z) * np.clip(.55 + ch.noise(.05, 6, seed + 4) * .6, 0, 1); c = blend(c, rgb('5a4c40'), k * .75); ch.col[:] = blend(ch.col, c.astype(np.float32), m)


# ---------------------------------------------------------------- nose and cockpit
SHEET = [(5.61, 1.245), (6.36, 1.404), (7.17, 1.363), (7.08, .915), (7.29, .931), (7.53, .951), (7.60, .60)]          # upper and rear border of the steel sheets
SHEET2 = [(4.78, .500), (4.74, .646), (5.52, .927)]                                                                   # front border
HOODL = [(2.55, .82), (2.79, .905), (3.27, 1.038), (3.78, 1.115), (4.44, 1.203), (5.10, 1.331), (5.73, 1.478), (6.39, 1.605), (6.93, 1.724), (7.32, 1.789), (7.445, 1.824), (7.470, 1.957), (7.445, 2.056), (7.410, 2.128), (7.410, 2.183), (7.440, 2.212)]          # border of the black round the canopy


def front(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; zc, v = grid(ch); ch.col[:] = DARK; hi = ch.hi[1] + .1
    P = lambda *p: path(v_side, p); N = lambda *p: path(v_nose0, p); B = lambda *p: path(v_low0, p); V = lambda q, a, b: P((q, a), (q, b)); hoop = lambda q: np.array([(q, ch.lo[1]), (q, ch.hi[1])]); f0 = np.arange(3.46, S.ZGR - .01, .04)
    line = np.interp(zc, [2.70, 3.0, 3.41, 3.9, 4.5, ZC], [-.150, -.115, -.070, -.030, -.014, -.012]); low = smooth(line + .006, line - .006, v); ch.mix(low, LIGHT)
    ch.mix(ch.poly([np.concatenate([P(*HOODL), [(7.44, hi), (2.55, hi)]])]), HOOD, .97)
    nw = [B((5.40, .0), (5.40, .255), (ZC, .255)), B((5.98, .0), (5.98, .255))]                                      # doors of the nose wheel
    fr = np.array([(q, v_gl(q, .085)) for q in f0]); bay = [V(4.02, 1.06, .52), P((2.98, .16), (2.98, .92)), P((2.98, .90), (4.60, 1.00)), V(4.60, 1.12, .52), P((4.60, 1.00), (5.65, 1.20)), V(5.46, 1.16, .56)]; rear = [P((7.30, 1.68), (7.05, .83), (7.05, .53)), P((ZC - .01, .725), (6.70, .62), (5.65, .50)), P((ZC - .01, 1.70), (6.60, 1.53), (5.65, 1.36), (4.60, 1.13)), V(6.32, .57, .47), V(6.70, .62, .50)]
    maj = [*bay, *rear, P((2.98, .30), (3.6, .43)), *nw[:1], hoop(2.98), B((2.98, .30), (5.40, .335), (ZC, .42)), B((4.02, .0), (4.02, .55)), B((6.86, .26), (6.86, .95))]
    mnr = [P((3.10, .55), (3.10, .82), (3.62, .84), (3.62, .55), (3.10, .55)), P((4.86, .60), (4.86, .88), (5.34, .89), (5.34, .60), (4.86, .60)), P((5.62, .62), (5.62, .92), (6.05, .93), (6.05, .62), (5.62, .62)), P((6.22, .98), (6.22, 1.20), (6.72, 1.26), (6.72, 1.02), (6.22, .98)), B((3.20, .0), (3.20, .30)), B((4.6, .0), (4.6, .32)), B((4.9, .36), (4.9, .70), (5.30, .72), (5.30, .36)), B((6.1, .44), (6.1, .86), (6.7, .90)), circle(3.30, v_low(3.30, .34), .080), circle(4.44, v_low(4.44, .30), .075), B((3.55, .12), (3.95, .12)), circle(6.20, v_side(6.20, 1.33), .060)]
    detail(ch, maj, mnr, [*bay, *rear], (), [(q, v_side(q, w)) for q, w in ((3.36, .60), (3.8, .74), (4.86, 1.05), (5.05, .74), (5.80, .74), (6.5, .80), (6.95, 1.12), (3.86, .62), (7.30, 1.20))], [mnr[0], mnr[1], mnr[2], P((3.0, .18), (3.0, .88), (3.99, .92), (3.99, .48)), P((4.62, .55), (4.62, .96), (5.44, 1.10), (5.44, .58)), P((5.48, .58), (5.48, 1.12), (6.30, 1.30), (6.30, .58)), P((6.34, .60), (6.34, 1.32), (7.02, 1.44), (6.98, .64)), nw[0]])
    q = smooth(.0022, -.0022, z - rr(y)); ch.mix(q, RADOME); st = [np.array([(1.55, ch.lo[1]), (1.55, ch.hi[1])]), *[P((.45, a), (2.70, b)) for a, b in ((.20, .74), (-.02, .14))], N((.6, .0), (2.70, .0))]; ch.mix(ch.lines(st, .004) * (z < rr(y)), BLACK, .05)
    ot = np.array([(float(rr(S.outline(2.76)[0][i, 1])), S.outline(2.76)[2]['E'] - S.outline(2.76)[1][i]) for i in range(0, len(S.outline(2.76)[1]), 6)]); gap(ch, [ot], .0055, .45); bolts(ch, [ot + [.045, 0]], .05, .0034, .45, 0.)          # joint behind the radome
    gap(ch, nw, .0055, .38); ch.mix(ch.lines(nw, .026), rgb('3f5c6d'), .10); gap(ch, [fr], .0050, .30); ch.mix(ch.lines([np.array([(q, v_gl(q, .010)) for q in f0])], .011), rgb('6b6f7a'), .70)          # light seal round the glass
    # openings: vents under the nose
    if side == 'L': ch.mix(ch.poly([quad(v_low0, (3.52, .668), (3.88, .682), (3.88, .708), (3.52, .694))]), rgb('15171a'), .95)
    [ch.mix(ch.poly([q]), rgb('17181a'), .93) for q in (closed([(4.58 + a, v_low(4.58, .30) + b) for a, b in ((-.055, 0), (0, .055), (.055, 0), (0, -.055))]), closed([(5.24 + a, v_low(5.24, .36) + b) for a, b in ((-.05, 0), (0, .05), (.05, 0), (0, -.05))]))]
    if side == 'R':          # bare steel round the gun
        a, b = P(*SHEET2), P(*SHEET); q = np.concatenate([[(4.78, .004)], a, b, [(7.60, .004)]]); m = ch.poly([q]).astype(np.float32) / 255; steel(ch, m, zc, y); k = [P((5.61, 1.245), (5.52, .927), (5.40, .59), (5.46, .455)), P((7.08, .915), (7.02, .64)), V(6.34, 1.39, .64)]; ch.mix(ch.lines(k[:2], .0052), BLACK, .42); ch.mix(ch.lines(k[2:], .004), BLACK, .16); bolts(ch, [a, b, *k[:2]], .045, .0034, .8); ch.mix(ch.lines([a, b], .005), BLACK, .40)
        q = quad(v_side, (7.41, .755), (7.41, .815), (7.20, .770), (7.20, .690)); ch.mix(ch.poly([q]), rgb('6b6761'), .85); ch.mix(ch.lines([closed(q)], .005), BLACK, .40)
    else: studs(ch, [(q, v_side(q, 1.24)) for q in (6.55, 6.95)], .018, .75, PALE)
    # number, white cover and dots, signs, stencils
    put(ch, number('38', w=.665), 4.300, .765, .572, s, .96, .10); ch.mix(ch.poly([oval(v_side, 3.14, .455, .100, .112)]), PALE * 1.03, .96); ch.mix(ch.lines([oval(v_side, 3.14, .455, .100, .112)], .005), BLACK, .25); ch.mix(ch.dots([(3.54, v_side(3.54, .54))], .021), PAPER, .92); ch.mix(ch.dots([(3.03, v_side(3.03, .985))], .020), PAPER, .85)
    q = circle(2.585, v_side(2.585, .325), .026); ch.mix(ch.poly([q]), rgb('9a7a35'), .85); ch.mix(ch.dots([(2.580, v_side(2.58, .33))], .010), BLACK, .8); flag(ch, v_side)
    if side == 'L':
        for a, b in ((4.72, 1.105), (5.96, 1.375)): q = box4(v_side, a, a + .17, b - .030, b + .030); ch.mix(ch.poly([q]), STRIP, .88); label(ch, 'АВАРИЙНО', a + .085, b, .13, s, INK * .4, a=1.2)          # emergency handles
    for t, a, b, w in (('НЕ СТАНОВИТЬСЯ', 5.80, 1.02, .26), ('НЕ КРАСИТЬ', 3.56, .700, .18), ('КИСЛОРОД', 5.10, .640, .17), ('ФОНАРЬ  ОТКРЫТЬ', 4.10, 1.075, .22), ('РЭО', 3.34, .865, .09), ('ЗАЗЕМЛЕНИЕ', 6.52, .690, .18), ('ТРАП', 4.92, .955, .10), ('НЕ ТРОГАТЬ', 6.50, 1.110, .16)):
        if s > 0 or a < 4.7: label(ch, t, a, b, w, s)
    for t, a, b, w in (('СТВОРКА ШАССИ', 6.35, .32, .24), ('НЕ КРАСИТЬ', 3.92, .38, .17), ('БУКСИРОВКА', 5.12, .14, .20), ('СЛИВ', 4.70, .44, .08)): im, r = text(t, INK, h=40); decal(ch, im, a, b if s < 0 else -b, w, w / r, -1, 0, 0, .6, .25)
    studs(ch, [(a, v_side(a, b)) for a, b in ((3.12, .74), (3.72, .72), (4.90, .82), (5.24, .82), (3.74, .56), (2.95, .80)) if s > 0 or a < 4.7])
    # wear
    k = z > rr(y) + .002; old = ch.col.copy(); wear(ch, maj, .8); ch.col[:] = np.where(k[..., None], ch.col, old + (ch.col - old) * .4); streaks(ch, np.where(v > 0, 4.61, 99), .4); ch.mix(smooth(.05, .008, zc) * .5, rgb('6b6a64')); ch.mix(np.exp(-zc / .6) * np.clip(ch.noise(.018, 1.2, 80) - .5, 0, 1) * .35, rgb('77766f'))
    e = np.exp(-(v / .010) ** 2) * (zc > 3.6) * np.clip(.35 + ch.noise(.05, 6, 81) * .5, 0, 1); ch.mix(e * .34, rgb('7d879b'))          # worn edge of the strake


# ---------------------------------------------------------------- back: hump with the air brake, deck, upper side of the engine bays and the booms
STEPS = [(11.97, 1.047), (11.55, .975), (11.22, 1.030), (11.11, 1.20), (11.12, 1.50), (11.18, 1.840), (11.26, 1.905), (11.64, 1.925), (11.97, 1.90), (12.04, 1.80), (12.04, 1.66), (11.99, 1.30)]          # here nobody may step
SHEETS = [(16.05, 16.22, 1.10, 1.33), (16.46, 16.62, 1.04, 1.25), (17.28, 17.47, .91, 1.16), (17.64, 17.94, .925, 1.17), (18.03, 18.14, .75, .905)]          # light covers on the engine bays
COVER = [(12.612, .0), (12.612, .165), (12.655, .230), (12.75, .275), (12.86, .280), (13.00, .245), (13.15, .185), (13.245, .148), (13.262, .130), (13.262, .0)]          # white cover behind the air brake
FLARES = [(18.13, .385, .490), (18.74, .360, .465), (19.27, .325, .432)]          # rows of flare dispensers: z, from, to


def dispensers(ch, fn):
    """two long light panels on the back between the nozzles, with darker marks across; they lie across the border of two charts"""
    q = np.concatenate([path(fn, [(z, b) for z, _, b in FLARES]), path(fn, [(z, a) for z, a, _ in FLARES])[::-1]]); ch.mix(ch.poly([q]), rgb('767e90'), .95); ch.mix(ch.lines([closed(q)], .006), BLACK, .35); z_, a, b = np.array(FLARES).T; g = np.random.default_rng(6); L = []
    for z in np.arange(18.20, 19.24, .052):
        A_, B_ = np.interp(z, z_, a), np.interp(z, z_, b); k = g.uniform(.2, .8); L.append(np.array([(z - .012, fn(z - .012, A_ + .014)), (z + .012, fn(z + .012, lerp(A_, B_, k))), (z - .006, fn(z - .006, B_ - .014))]))
    ch.mix(ch.lines(L, .0085), rgb('4a5163'), .75)


def top(ch, side):
    s = 1 if side == 'L' else -1; x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; z, t = grid(ch); ch.col[:] = DARK; T = lambda *p: path(v_top0, p); zi = np.arange(ZC + .02, ZN, .1); edge = np.interp(z[0], zi, [feat(q)['E'] for q in zi])[None]
    # bare metal over the engines: a slightly slanted front edge, between shelf and boom
    zi = np.arange(15.6, ZN, .1); a0, a1 = [np.interp(z[0], zi, [v_top(q, w) for q in zi])[None] for w in (.60, 1.795)]; rings = [16.34, 16.78, 17.20, 17.56, 17.99, 18.16, 18.30, 18.58]; lng = [float(v_top(17., w)) for w in (.86, 1.17, 1.48)]; mb = smooth(15.940, 15.952, z + .10 * (x - 1.17)) * smooth(a0 - .003, a0 + .003, t) * smooth(a1 + .003, a1 - .003, t); bare(ch, mb, rings, lng, 1 + (s > 0)); arc = lambda q, a=.60, b=1.795: np.array([(q, v_top(q, w)) for w in np.linspace(a, b, 15)]); fe = np.array([(15.946 - .10 * (w - 1.17), v_top(15.95, w)) for w in np.linspace(.60, 1.795, 15)])
    ch.col[:] = blend(ch.col, rgb('9a7b52') * (1 + .06 * ch.noise(.06, .4, 91))[..., None], (mb * smooth(17.5, 16.5, z) * smooth(1.5, .8, x) * np.clip(.15 + .7 * ch.noise(.16, .5, 92), 0, 1) * .60).astype(np.float32)); ch.mix(mb * np.clip(np.maximum(smooth(16.45, 15.95, z) * .95, .8 * np.maximum(smooth(.20, .0, t - a0), smooth(.24, .0, a1 - t))) + .16 * ch.noise(.07, 1.2, 94), 0, 1), rgb('26232a'), .68); tint = np.clip(.55 + .6 * ch.noise(.10, .5, 93), 0, 1)          # golden in front
    for a, b in ((18.16, 18.30), (18.58, 18.75)): ch.col[:] = blend(ch.col, np.broadcast_to(rgb('5a6f96'), ch.col.shape), (mb * smooth(a - .004, a + .004, z) * smooth(b + .004, b - .004, z) * tint * .75).astype(np.float32))          # rings which the heat has turned blue
    # joints: across, along the hump, on the deck and the engine bays
    b0, b1 = A.BRAKE; zb = np.arange(b0, b1 + .05, .1); tb = [feat(q)['A'] for q in zb]; vb = lambda q: float(np.interp(q, zb, tb)); brk = [np.array([(q, vb(q)) for q in zb]), np.array([(b0, -.05), (b0, vb(b0))]), np.array([(b1, -.05), (b1, vb(b1))])]
    foot = [np.array([(q, feat(q)['H'] - .02) for q in np.arange(8.98, 14.3, .1)])]; cross = [T((8.97, .0), (8.97, 1.80)), T((10.97, 1.05), (10.97, 1.80)), T((12.10, .62), (12.10, 2.18)), T((13.27, .0), (13.27, 2.18)), T((14.72, .0), (14.72, 2.18)), T((15.30, .0), (15.30, 2.18))]; length_ = [T((8.97, .98), (10.97, 1.02), (12.10, 1.05)), T((10.97, 1.80), (12.10, 1.98)), T((13.27, 1.30), (15.94, 1.40)), T((14.72, .56), (18.74, .56)), T((12.10, 2.04), (15.70, 2.14)), T((ZC + .01, 1.02), (8.97, 1.05)), T((8.52, 1.05), (8.52, 1.82))]
    hood = oval(v_top, 15.32, 1.17, .56, .44); mnr = [hood, slotted(v_top, 12.50, 12.85, .55, 2.00), slotted(v_top, 13.52, 13.88, .50, 1.66), bx(v_top, 12.60, 12.75, .88, 1.16), bx(v_top, 13.62, 13.78, .90, 1.15), bx(v_top, 8.56, 8.88, 1.42, 1.72), bx(v_top, 8.16, 8.48, 1.20, 1.70), bx(v_top, 7.86, 8.10, 1.18, 1.56), bx(v_top, 7.58, 7.80, 1.10, 1.34), bx(v_top, 9.00, 9.62, 1.40, 1.68), T((9.05, .0), (9.05, .30), (9.53, .30)), path(v_top, F((9.57, .337), (9.30, .313), (9.27, .389), (9.57, .400))), *[oval(v_top, q, w, .11, .11) for q, w in ((13.40, 1.76), (14.06, 1.88))], oval(v_top, 9.36, .56, .05, .05), T((16.4, 1.86), (16.4, 2.20)), T((17.6, 1.86), (17.6, 2.20)), T((14.0, .0), (14.0, .30))]
    maj = [*foot, *cross, *length_]; detail(ch, maj, mnr, [*cross, *length_], (), [(q, v_top(q, w)) for q, w in ((8.4, 1.12), (9.4, 1.34), (10.4, 1.30), (12.3, 1.80), (13.0, .80), (14.4, 1.34), (15.1, 1.90), (17.0, .46))], [*mnr[1:10], T((8.99, 1.0), (8.99, 1.38), (10.94, 1.75), (10.94, 1.04)), T((11.0, 1.05), (11.0, 1.78), (12.06, 1.96), (12.06, 1.07)), T((13.30, 1.0), (13.30, 1.54), (14.68, 1.54), (14.68, 1.0)), hood])
    ch.mix(ch.lines([arc(q) for q in rings], .0052), BLACK, .34); ch.mix(ch.lines([np.array([(q, v_top(q, w)) for q in np.arange(15.98, 18.5, .1)]) for w in (.86, 1.17, 1.48)], .0042), BLACK, .20); bolts(ch, [arc(q) for q in rings], .036, .0036, .8, .014); ch.mix(ch.lines([fe], .007), BLACK, .55); bolts(ch, [fe + [.022, 0]], .036, .0040, .9, 0.)
    for a in SHEETS: q = rbox(v_top, *a, .035); ch.mix(ch.poly([q]), rgb('98929a') * (1 + .10 * (a[0] % .3)), .94); ch.mix(ch.lines([q], .005), BLACK, .40); bolts(ch, [q], .045, .0030, .8, -.012)
    q = [oval(v_top, 16.60, .885, .080, .085), oval(v_top, 17.42, .755, .070, .068)]; ch.mix(ch.poly(q), rgb('aaa3a6'), .94); ch.mix(ch.lines(q, .005), BLACK, .40); ch.mix(ch.dots([(16.51, v_top(16.51, 1.20))], .016), rgb('2a2523'), .9)
    gap(ch, brk, .0060, .42); bolts(ch, [q + [0, .02] for q in brk[:1]], .06, .0032, .5, 0.); ch.mix(ch.lines([np.array([(S.ZB + .010, v_top(S.ZB, 1.815)), (S.ZB + .010, feat(S.ZB)['E'] + .05)])], .020), rgb('0a0b10'), .92)          # slot between the fin's foot and the wedge at the end of the boom
    # grille behind the canopy, framed windows on both sides of the back, white cover behind the air brake, white spots on the back
    q = np.concatenate([[(7.62, -.05)], quad(v_top, (7.62, .165), (8.08, .150)), [(8.08, -.05)]]); ch.mix(ch.poly([q]), rgb('191e2a'), .75); ch.mix(ch.lines([np.array([(k, -.05), (k, v_top(k, .155))]) for k in np.arange(7.66, 8.07, .045)], .007), rgb('363f55'), .7)
    for a, b, c, d in ((8.58, 8.825, .300, .362), (8.58, 8.855, .432, .492)): frame_(ch, rbox(v_top, a, b, c, d, .014), PAPER, .94, .021, rgb('272a33'))
    q = np.array([(a, v_top(a, b) if b else -.05) for a, b in COVER]); ch.mix(ch.poly([q]), PALE * 1.03, .96); ch.mix(ch.lines([q[1:-1]], .006), BLACK, .30); [ch.mix(ch.poly([oval(v_top0, a, 0., b, .044)]), PALE, .85) for a, b in ((16.52, .062), (18.22, .055))]; bar(ch, (9.96, v_top(9.96, .600)), (9.96, v_top(9.96, .678)), .034, PAPER, .92)
    ch.mix(ch.poly([oval(v_top0, 8.80, 0., .070, .045)]), rgb('6a5236'), .35)
    if side == 'R':          # openings behind the gun, each in a light frame; small outlined cover beside them
        for a, b, c, d in ((7.565, 7.675, .710, .835), (7.770, 7.885, .725, .855), (7.960, 8.065, .745, .872), (8.230, 8.430, .745, .925), (8.590, 8.750, .780, .930)): q = box4(v_h, a, b, d, c); ch.mix(ch.poly([box4(v_h, a - .055, b + .050, d + .004, c - .006)]), rgb('7d8294'), .60); ch.mix(ch.poly([q]), rgb('17191f'), .97)
        q = quad(v_top, (8.85, 1.222), (8.72, 1.196), (8.58, 1.190), (8.57, 1.300), (8.60, 1.360), (8.70, 1.374), (8.80, 1.350), (8.86, 1.300)); ch.mix(ch.lines([closed(q)], .012), EDGE, .65); steel(ch, ch.poly([np.concatenate([path(v_h, [(7.40, .945), (7.53, .951), (7.515, .60)]), [(7.40, feat(7.51)['E'] - .3)]])]).astype(np.float32) / 255, z, y)
    flag(ch, v_h); dispensers(ch, v_top); E = lambda q, d: (q, feat(q)['E'] - d); q = [E(7.505, -.05), E(7.505, .125), E(7.60, .120), E(7.70, .090), E(7.80, .050), E(7.91, -.05)]; ch.mix(ch.poly([np.array(q)]), PALE, .97); ch.mix(ch.lines([np.array(q[1:])], .006), BLACK, .30)          # cover of an antenna in the leading edge of the strake, in front of the canard
    k = smooth(2.168, 2.176, x) * smooth(14.93, 14.95, z) * smooth(15.96, 15.94, z); ch.col[:] = blend(ch.col, ch.col * (LIGHT / DARK), k.astype(np.float32))          # outside the fin the light blue of the boom's side reaches up to its foot
    # red line round the place where nobody may step, stencils
    ch.mix(ch.lines([path(v_top, closed(STEPS))], .013), RED, .55); label(ch, 'НЕ СТАНОВИТЬСЯ', 11.58, -s * 1.46, .40, 1, rgb('a8464c'), 0, 90 - 90 * s, .75); label(ch, 'СТОПОР', 12.10, -s * .60, .13, 1, rgb('b0545a'), 0, 90 - 90 * s, .9)
    for u, a, b, w in (('ТОПЛИВО', 10.36, 1.30, .18), ('ТОПЛИВО', 13.02, 1.30, .18), ('МАСЛО', 14.16, 1.26, .13), ('ДВИГАТЕЛЬ', 15.10, 1.52, .22), ('ТОРМОЗНОЙ ЩИТОК', 11.40, .30, .30), ('СПАРКА', 8.30, 1.46, .12), ('ПОДЪЕМ', 9.76, 1.36, .13), ('ПОДЪЕМ', 14.36, 1.92, .13)): label(ch, u, a, -s * b, w, 1, PAPER, 0, 90 - 90 * s, .60)
    label(ch, 'ОПАСНО  СТРУЯ', 15.62, -s * 1.17, .34, 1, rgb('b0545a'), 0, 90 - 90 * s, .8); studs(ch, [(q, v_top(q, w)) for q, w in ((9.2, 1.10), (10.2, 1.20), (12.9, 1.44), (13.4, 1.30), (14.5, 1.12), (14.5, 1.84), (15.5, 1.96), (16.9, 2.02), (17.9, 2.02))])
    # wear: brown stains behind the bare metal's front edge, soot towards the nozzles, dirt in the hollows
    wear(ch, maj, .8, .16); streaks(ch, np.where((x > .62) & (x < 1.75), 15.96, 99), .8); streaks(ch, np.where((x > .7) & (x < 1.6), 14.74, 99), .5); m = smooth(16.6, 18.6, z) * np.clip(.25 + ch.noise(.06, 7, 76) * .6, 0, 1) * (x > .2); ch.mix(m * .30, rgb('241f1e')); ch.mix(smooth(18.45, 18.74, z) * mb * np.clip(.4 + ch.noise(.04, 3, 78) * .5, 0, 1) * .35, SOOT)
    xi = np.interp(z[0], zi := np.arange(18.0, ZN + .05, .05), [float(S.FAIR['x'](q) - S.FAIR['a'](q)) for q in zi])[None]; ch.mix(smooth(S.ZB, S.ZB + .06, z) * smooth(1.72, 1.80, x) * smooth(xi + .035, xi - .005, x), rgb('12131a'), .82)
    e = np.exp(-((t - edge) / .010) ** 2) * (z < 7.7) * np.clip(.35 + ch.noise(.05, 6, 81) * .5, 0, 1); ch.mix(e * .34, rgb('7d879b'))


# ---------------------------------------------------------------- underside, engine bays
_under, _nac = under, nac


def under(ch):
    _under(ch); y, z = ch.pos[..., 1], ch.pos[..., 2]; x = np.abs(ch.pos[..., 0]); q = [(7.50, -.05), (7.50, .110), (7.62, .100), (7.76, .062), (7.91, -.05)]; ch.mix(ch.poly([np.array(q)]), PALE, .97); ch.mix(ch.lines([np.array(q[1:])], .006), BLACK, .30); a = np.interp(y, [-.2, .04, .292, .431, .509, .563, .600], [16.50, 16.38, 16.18, 16.02, 15.94, 15.94, 15.94]); m = smooth(a - .006, a + .006, z) * smooth(-.135, -.110, y) * (x > 1.9); ch.col[:] = blend(ch.col, ch.col * (DARK / LIGHT), m.astype(np.float32)); ch.mix(ch.lines([np.array([(S.ZB + .010, -.05), (S.ZB + .010, .60)])], .020), rgb('0a0b10'), .92)          # the outer side of the boom takes the dark of the fin, up to a slanted line


def nac(ch):
    _nac(ch); z, v = grid(ch); tint = np.clip(.55 + .6 * ch.noise(.10, .5, 93), 0, 1)
    for a, b in ((18.16, 18.30), (18.58, 18.75)): ch.col[:] = blend(ch.col, np.broadcast_to(rgb('5a6f96'), ch.col.shape), (smooth(a - .004, a + .004, z) * smooth(b + .004, b - .004, z) * tint * .6).astype(np.float32))
    for a, b, c, d in ((15.22, 15.44, .72, .98), (15.92, 16.12, .30, .52), (17.52, 17.80, .16, .42), (17.56, 17.80, .96, 1.20), (16.02, 16.20, 1.02, 1.24)): q = closed([(a, c), (b, c), (b, d), (a, d)]); ch.mix(ch.poly([q]), rgb('918b91'), .90); ch.mix(ch.lines([q], .005), BLACK, .40); bolts(ch, [q], .045, .0030, .8, -.012)


def sting(ch):
    x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; z, t = grid(ch); ch.col[:] = LIGHT; b = np.interp(z, [18.74, 19.05, 19.3, 19.6, 20.2, 20.9, 21.15, 21.32], [.955, .930, .900, .920, .945, .830, .825, .920]); ch.mix(smooth(b + .007, b - .007, t), DARK); T = lambda *p: path(v_st0, p); D = lambda *p: path(v_sb0, p); lo, hi = ch.lo[1], ch.hi[1]; hoop = lambda q: np.array([(q, lo - .05), (q, hi + .05)])
    maj = [hoop(q) for q in (19.40, 20.40, 21.05)] + [T((18.77, .22), (21.0, .20))]; mnr = [T((20.62, .0), (20.62, .30)), D((19.0, .0), (19.0, .3)), D((19.0, .20), (20.36, .20)), D((20.5, .0), (20.5, .24))]; detail(ch, maj, mnr, maj, (), [(19.7, .18), (20.8, .15)]); gap(ch, [hoop(21.05)], .005, .30); dispensers(ch, v_st)
    # light cover on the middle line, red lamp, light slit on a black base, white covers of the antennas at the end
    q = np.array([(19.85, -.05), (19.85, v_st(19.85, .078)), (20.18, v_st(20.18, .086)), (20.235, v_st(20.235, .062)), (20.235, -.05)]); ch.mix(ch.poly([q]), rgb('a4b0c0'), .93); ch.mix(ch.lines([q[1:-1]], .005), BLACK, .35); ch.mix(ch.poly([oval(v_st0, 20.66, 0., .032, .022)]), rgb('a04038'), .9); ch.mix(ch.poly([oval(v_st0, 21.28, 0., .13, .050)]), rgb('10131a'), .85); bar(ch, (21.21, .0), (21.34, .0), .024, PAPER, .95)
    q = path(v_sy, closed([(21.07, .425), (21.13, .475), (21.40, .455), (21.48, .420), (21.42, .375), (21.14, .365)])); ch.mix(ch.poly([q]), PALE, .95)
    label(ch, 'ТОРМОЗНОЙ ПАРАШЮТ', 20.90, .0, .34, 1, PAPER, 0, 0, .5); wear(ch, maj, .9, .12); streaks(ch, 19.60, .6); ch.mix(smooth(19.2, 18.76, z) * np.clip(.3 + ch.noise(.05, 4, 6) * .5, 0, 1) * .25, SOOT)


# ---------------------------------------------------------------- wings, tailplanes, canards, fins
FLAP = lambda x: 10.855 + (np.asarray(x, float) - 2.05) * .842          # rear edge of the leading-edge flap
PINK, OLIVE = rgb('96858f'), rgb('75713f')


def wing(ch, up, side):
    s = 1 if side == 'L' else -1; x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; z2, x2 = grid(ch); ch.col[:] = DARK if up else LIGHT; e = lambda q: float(S.wing_le(q)); le = S.wing_le(x2); d = z2 - le; hz = A.hinge(x2); L = lambda f, a, b, n=9: np.array([(float(f(q)), q) for q in np.linspace(a, b, n)])
    if not up: ch.mix(smooth(.034, .026, d), DARK, .92)
    flap = [L(FLAP, 2.21, 6.60), F((e(6.60), 6.60), (float(FLAP(6.60)), 6.60))]; spar = [F((12.42, 2.21), (15.30, 7.0)), F((13.62, 2.21), (15.72, 6.6)), L(lambda q: A.hinge(q) - .16, 2.23, 5.29)]; ribs = [F((float(FLAP(q)), q), (float(A.hinge(q)) - .16, q)) for q in (2.92, 3.62, 4.30, 4.98)] + [F((float(FLAP(q)), q), (float(S.wing_te(q)) - .02, q)) for q in (5.36, 6.0)] + [F((15.05, 6.72), (16.80, 6.72))]
    mnr = [closed(F((12.72, 3.10), (13.22, 3.10), (13.50, 3.48), (13.0, 3.48))), closed(F((13.10, 3.78), (13.58, 3.78), (13.80, 4.16), (13.34, 4.16))), closed(F((14.20, 5.05), (14.54, 5.05), (14.70, 5.30), (14.36, 5.30))), *[circle(q, w, .078) for q, w in ((12.10, 2.55), (13.24, 2.56), (14.24, 3.25), (14.36, 3.95), (14.85, 4.65), (15.72, 5.90), (15.95, 6.35))], *[F((float(A.hinge(q)) + .03, q), (float(S.wing_te(q)) - .02, q)) for q in (2.9, 3.7, 4.5)], F((15.9, 5.36), (16.35, 6.72))]
    detail(ch, [*flap, *spar, *ribs], mnr, [*flap, *spar, *ribs], (), [(12.6, 2.7), (13.9, 4.0), (14.6, 5.9), (15.6, 6.2), (13.3, 3.3)], [closed(F((float(FLAP(a)), a), (float(FLAP(b)), b), (12.42 + (b - 2.21) * .6013, b), (12.42 + (a - 2.21) * .6013, a))) for a, b in ((2.23, 2.90), (2.94, 3.60), (3.64, 4.28), (4.32, 4.96))] + [closed(F((13.62 + (a - 2.21) * .4784, a), (13.62 + (b - 2.21) * .4784, b), (float(A.hinge(b)) - .16, b), (float(A.hinge(a)) - .16, a))) for a, b in ((2.23, 2.90), (3.64, 4.28), (4.32, 4.96))] + mnr[:3])
    gap(ch, flap, .0060, .36); ch.mix(np.exp(-((z2 - hz - .004) / .012) ** 2) * (x2 > 2.22) * (x2 < 5.30), rgb('101218'), .60); ch.mix(ch.lines([F((float(A.hinge(5.293)), 5.293), (float(S.wing_te(5.293)), 5.293))], .010), rgb('101218'), .6)
    q = [F((e(3.945) - .1, 3.945), (e(3.945) + .089, 3.945), (e(4.26) + .077, 4.26), (e(4.434), 4.434), (e(4.46) - .1, 4.46)), F((e(4.845) + .085, 4.845), (e(5.002) + .079, 5.002), (e(5.142) - .02, 5.142), (e(5.17) - .12, 5.17), (e(4.97) - .12, 4.97), (e(4.93) - .02, 4.93))]; ch.mix(ch.poly(q), PAPER, .96); ch.mix(ch.lines([k[1:4] for k in (q[0], q[1][[5, 0, 1, 2, 3]])], .005), BLACK, .30)          # white covers of antennas in the leading edge
    decal(ch, star(), 15.13, half(ch) * 5.53, .74, .74, 1, 0, 90, .97)          # one point forward
    if up:
        ch.mix(ch.lines([L(lambda q: FLAP(q) - .016, 2.10, 6.53)], .026), PINK, .80); ch.mix(ch.lines([L(lambda q: FLAP(q) - .034, 2.10, 6.53)], .006), BLACK, .25)          # light seal along the flap
        for q, w, r, c in ((13.05, 3.07, .032, EDGE * .72), (12.50, 3.16, .028, OLIVE), (14.38, 5.87, .028, OLIVE), (15.00, 6.375, .020, EDGE * .8), (14.645, 3.18, .022, EDGE * .55)): ch.mix(ch.dots([(q, w)], r), c, .85)
        for a, b, w in ((12.9, 2.40, .30), (15.4, 2.62, .30), (14.7, 6.40, .26)): label(ch, 'НЕ СТАНОВИТЬСЯ', a, -s * b, w, 1, PAPER, 0, 90 - 90 * s, .45)
        wear(ch, [*flap, *spar], .8); ch.mix(smooth(.026, .004, d) * np.clip(.35 + ch.noise(.020, 7, 41) * .4 + ch.noise(.12, 3, 40) * .3, 0, 1), rgb('7d879b'), .34)
    else:
        for a, b, w in ((13.6, 2.7, .30), (15.4, 3.4, .28)): label(ch, 'НЕ КРАСИТЬ', a, half(ch) * b, w, -1, INK, 0, 0, .8)
        ch.mix(ch.dots([(q, w + k) for w in (3.60, 4.64, 6.21) for q in np.arange(12.7 + (w > 4) * .9 + (w > 5) * 1.2, 14.3 + (w > 4) * .9 + (w > 5) * 1.0, .20) for k in (-.17, .17)], .0065), rgb('4f6b7a'), .6); wear(ch, [*flap, *spar], .9); m = np.clip(ch.noise(.06, 11, 63) - .2, 0, 1) * smooth(.3, 1.2, d); ch.mix(m * .20, rgb('5a6468'))
    streaks(ch, np.where((x2 > 2.25) & (x2 < 5.28), hz + .02, 99), .3); streaks(ch, np.where(x2 < 6.5, FLAP(x2) + .01, 99), .35)


def tailplane(ch, up):
    x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; z2, x2 = grid(ch); le, te = A.stab_le(x2), A.stab_te(x2); ch.col[:] = DARK if up else LIGHT; e, f = lambda q: float(A.stab_le(q)), lambda q: float(A.stab_te(q)); N = lambda k, a, b: np.array([(lerp(e(q), f(q), k), q) for q in np.linspace(a, b, 7)])
    maj = [np.array([(e(q) + .13, q) for q in np.linspace(2.3, 4.85, 9)]), N(.42, 2.3, 4.5), N(.70, 2.3, 4.4)] + [F((e(q) + .13, q), (f(q) - .02, q)) for q in (2.75, 3.3, 3.85, 4.35)]; mnr = [np.array([(f(q) - .14, q) for q in np.linspace(2.3, 4.40, 6)]), closed(F((18.3, 2.42), (18.7, 2.42), (18.7, 2.62), (18.3, 2.62)))]; detail(ch, maj, mnr, maj, (), [(18.7, 2.6), (19.2, 3.1), (19.5, 3.6)], [closed(F((18.6, 2.80), (18.9, 3.26), (19.8, 3.26), (19.7, 2.80)))])
    if not up: ch.mix(smooth(.034, .026, z2 - le), DARK, .92)
    else: ch.mix(ch.dots([(19.35, 2.75), (18.62, 3.45), (19.85, 3.95)], .024), OLIVE, .8); ch.mix(ch.dots([(19.0, 2.36)], .020), EDGE * .7, .8)
    label(ch, 'НЕ СТАНОВИТЬСЯ', 19.25, half(ch) * 3.05, .26, 1 if up else -1, PAPER if up else INK, 0, 0, .45); wear(ch, maj, .8, .10); ch.mix(smooth(.026, .004, z2 - le) * np.clip(.35 + ch.noise(.020, 7, 41) * .4, 0, 1), rgb('7d879b'), .30); ch.mix(smooth(2.9, 2.3, x2) * np.clip(.2 + ch.noise(.07, 6, 88) * .5, 0, 1) * .25, SOOT)


def canard(ch, up):
    x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; z2, x2 = grid(ch); le = A.can_le(x2); ch.col[:] = DARK if up else LIGHT; e, f = lambda q: float(A.can_le(q)), lambda q: float(A.can_te(q)); N = lambda k, a, b: np.array([(lerp(e(q), f(q), k), q) for q in np.linspace(a, b, 7)])
    maj = [np.array([(e(q) + .10, q) for q in np.linspace(2.05, 3.16, 7)]), N(.42, 1.95, 3.10), N(.74, 1.95, 3.10), F((e(2.32) + .10, 2.32), (f(2.32) - .02, 2.32)), F((e(2.76) + .10, 2.76), (f(2.76) - .02, 2.76))]; detail(ch, maj, [circle(9.15, 2.02, .075)], maj, (), [(9.3, 2.5), (9.6, 2.9)]); ch.mix(smooth(.030, .022, z2 - le), DARK, .9 * (not up))
    label(ch, 'НЕ СТАНОВИТЬСЯ', 9.32, half(ch) * 2.42, .24, 1 if up else -1, PAPER if up else INK, 0, 0, .5); wear(ch, maj, .8, .08); ch.mix(smooth(.022, .004, z2 - le) * np.clip(.35 + ch.noise(.020, 7, 41) * .4, 0, 1), rgb('7d879b'), .30)


def fin(ch, outer, side):
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = FIN; le, te, hz = A.fin_le, A.fin_te, A.fin_hinge; fr = lambda k, a, b: np.array([(float(le(q)) + k, q) for q in np.linspace(a, b, 9)]); H = lambda q, k=0.: (float(hz(q)) + k, q)
    cap = F((16.4, 3.83), (19.0, 3.83), (19.0, 4.7), (16.4, 4.7)); ch.mix(ch.poly([cap]), PALE)          # white cap of the tip
    if outer: st = F((15.80, 2.573), (16.14, 2.26), (15.45, 1.32), (15.29, .79), (15.39, .36), (14.0, .36), (14.0, 1.0)); ch.mix(ch.poly([st]), PALE, .97); ch.mix(ch.lines([st[:5]], .005), BLACK, .28)          # white strip along the foot of the leading edge
    maj = [fr(.16, 1.0, 3.80), F((15.55, 1.72), H(1.72, -.02)), F((16.32, 2.62), H(2.62, -.02)), F((17.05, 3.33), (float(te(3.33)) - .02, 3.33)), F((16.35, .60), (16.35, 1.72)), F((16.35, 1.72), (17.05, 3.33))]; mnr = [closed(F((15.62, .72), (16.16, .72), (16.16, 1.10), (15.62, 1.10))), F(H(1.65, .02), (float(te(1.65)) - .02, 1.65)), F(H(2.45, .02), (float(te(2.45)) - .02, 2.45)), np.array([(float(te(q)) - .10, q) for q in np.linspace(1.12, 3.24, 6)]), F((17.50, 3.36), (17.50, 3.80)), circle(16.75, .92, .075), F((18.02, 3.36), (18.02, 3.80))]
    detail(ch, maj, mnr, maj, (), [(16.0, 1.9), (17.0, 2.6), (17.9, 1.9), (17.7, 3.55)], [closed(F((15.62, 1.74), (17.30, 1.74), (17.50, 2.60), (16.34, 2.60))), mnr[0]]); gap(ch, [F((16.6, 3.83), (19.0, 3.83))], .006, .45); bolts(ch, [F((17.1, 3.795), (18.4, 3.795))], .045, .0034, .6, 0.)
    ch.mix(ch.lines([np.array([H(q, .002) for q in np.linspace(.92, 3.24, 9)])], .013), rgb('0b0c10'), .80); ch.mix(ch.lines([F(H(.905), (float(te(1.075)), 1.075)), F(H(3.245), (float(te(3.295)), 3.295))], .013), rgb('0b0c10'), .75); ch.mix(ch.poly([F(H(1.35, -.055), H(1.35, .006), H(.94, .012), H(.94, -.060))]), rgb('07080b'), .97)          # rudder, slot at its foot
    [ch.mix(ch.dots([p], r), c, .85) for p, r, c in ((H(2.82, -.03), .026, OLIVE), (H(1.92, -.02), .022, EDGE * .8), (H(1.88, .0), .016, BLACK))]
    if outer:
        ch.mix(ch.dots([(17.46, 3.52)], .022), PAPER, .9); ch.mix(ch.dots([(17.49, 3.47)], .020), BLACK, .8); ch.mix(ch.lines([F((17.66, 3.40), (17.63, 3.17)), F((17.65, 2.44), (17.62, 2.12))], .008), EDGE, .45); decal(ch, star(), 17.09, 3.06, .74, .74, s, a=.97, facing=.2)
        im, r = text('МА ВМФ РОССИИ', rgb('c6ccd8'), 'sans', 90, 4); h, w = im.shape[:2]; im = cv2.warpAffine(im, np.float32([[1, -.25, .25 * h], [0, 1, 0]]), (int(w + .25 * h), h)); decal(ch, im, 16.36, 1.42, 1.48, .190, s, 1, -3.0 * s, 1.)          # outlined letters
    else: ch.mix(ch.dots([(15.66, 1.34)], .026), OLIVE, .8); ch.mix(ch.lines([F((15.92, .92), (16.25, .93))], .010), EDGE, .55); ch.mix(ch.poly([F((16.50, .60), (16.63, .58), (16.73, .80), (16.58, .82))]), rgb('07080b'), .92)
    label(ch, 'НЕ ДАВИТЬ', 17.85, 1.30, .20, s, a=.45); d = (z - le(y)) * .772; wear(ch, maj, .8); ch.mix(smooth(.026, .006, d) * np.clip(.45 + ch.noise(.05, 2, 47) * .5, 0, 1) * .34, rgb('8791a5')); streaks(ch, np.where(y < 3.83, hz(y) + .02, 99), .3); ch.mix(smooth(.80, .50, y) * np.clip(.2 + ch.noise(.06, 7, 82) * .5, 0, 1) * .30, rgb('17191f'))


def tiprail(ch):
    z, t = grid(ch); n = ch.nor[..., 1]; ch.col[:] = LIGHT; ch.mix(smooth(-.60, -.40, n), DARK * 1.05); a, b = ch.lo[1], ch.hi[1]; J = [14.3, 15.0, 15.8, 16.5]; detail(ch, [ring(q, a, b) for q in J], [], [ring(q, a, b) for q in J]); ch.mix(smooth(13.86, 13.84, z), rgb('17191f'), .85); ch.mix(smooth(16.76, 16.78, z), rgb('8d9296'), .7); wear(ch, [], .8, .05)


# ---------------------------------------------------------------- cockpits
def panel(ch):
    """instrument panel of both cockpits: three large screens between buttons, a dial and small displays below"""
    ch.col[:] = rgb('39474a'); g = np.random.default_rng(9); H = float(ch.hi[1]); ln = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a); ch.mul((1 + .05 * ch.noise(.05, 1, 3)).astype(np.float32)); G_, C, Y_, B_ = rgb('4fd07a'), rgb('d8dad6'), rgb('d9b23c'), rgb('59b7d8')
    def screen(x, y, w, h, kind):
        q = np.array(rect(x - w / 2, x + w / 2, y - h / 2, y + h / 2))[:4]; ch.mix(ch.poly([q + np.array([[-.017, -.017], [.017, -.017], [.017, .017], [-.017, .017]])]), rgb('16181a')); ch.mix(ch.poly([q]), rgb('0b1513')); ch.mix(ch.dots([(x + a * w / 2 * k, y + b * (h / 2 + .009)) for a in (-.7, -.35, 0, .35, .7) for b in (-1, 1) for k in (1,)] + [(x + a * (w / 2 + .009), y + b * h / 2) for a in (-1, 1) for b in (-.7, -.35, 0, .35, .7)], .0042), rgb('6f7577'), .9)
        if kind == 0: t = np.linspace(0, 2 * np.pi, 40); ln([np.stack([x + r * np.cos(t), y - .02 + r * np.sin(t)], 1) for r in (.022, .044, .064)], .0022, G_, .75); ln([np.array([(x, y - .02), (x - .03, y + .055)]), np.array([(x, y - .02), (x + .03, y + .055)])], .002, G_, .55); ch.mix(ch.dots([(x - .02, y + .03), (x + .035, y + .01)], .005), Y_, .95)
        elif kind == 1: up = grid(ch)[1] > y + .006; m = ch.poly([q * .94 + np.array([x, y]) * .06]); ch.mix(m * up, rgb('27597a'), .9); ch.mix(m * ~up, rgb('5a4430'), .9); ln([np.array([(x - .05, y + .006), (x + .05, y + .006)]), *[np.array([(x - k, y + .006 + j), (x + k, y + .006 + j)]) for k, j in ((.018, .022), (.028, .044), (.018, -.022), (.028, -.044))]], .0022, C, .85); ln([np.array([(x - .03, y), (x - .01, y), (x, y - .009), (x + .01, y), (x + .03, y)])], .004, Y_)
        else: ln([np.array([(x + k, y - .055), (x + k, y - .055 + j)]) for k, j in ((-.05, .07), (-.03, .072), (-.01, .05), (.012, .051), (.034, .085), (.054, .083))], .009, G_, .75); ln([np.array([(x - .062, y + k), (x + .062, y + k)]) for k in (.045, .060)], .0022, B_, .8)
    def dial(x, y, r): ch.mix(ch.dots([(x, y)], r + .007), rgb('1a1c1e')); ch.mix(ch.dots([(x, y)], r), rgb('0c0d0f')); t = np.linspace(-2.4, 2.4, 11); ln([np.array([(x + r * .74 * np.sin(k), y + r * .74 * np.cos(k)), (x + r * .93 * np.sin(k), y + r * .93 * np.cos(k))]) for k in t], .0022, C, .85); k = g.uniform(-2, 2); ln([np.array([(x, y), (x + r * .68 * np.sin(k), y + r * .68 * np.cos(k))])], .0034, C)
    screen(-.205, .205, .148, .160, 0); screen(0, .195, .140, .150, 1); screen(.205, .205, .148, .160, 2); [dial(x, y, r) for x, y, r in ((-.030, .065, .030), (.045, .065, .030), (-.110, .070, .024), (.125, .070, .024), (-.330, .150, .024), (.330, .150, .024))]
    for x in (-.205, .215): q = np.array(rect(x - .060, x + .060, .048, .090))[:4]; ch.mix(ch.poly([q]), rgb('101a16'), .95); ln([np.array([(x - .05, .062 + k), (x - .05 + .07 * g.uniform(.6, 1.4), .062 + k)]) for k in (0, .015)], .005, G_, .8)
    ch.mix(ch.dots(np.stack([g.uniform(-.36, .36, 60), g.choice([.010, .022, H - .014], 60)], 1), .0050), rgb('15171a'), .9); ch.mix(ch.dots(np.stack([np.linspace(-.12, .08, 9), np.full(9, H - .024)], 1), .0056), rgb('b03328'), .9)


COLOURS |= dict(cockpit='46666b', skin='293040', frame='1c1d21', belly='78a4bb', probe='b9bbb6', white='dcdcd6', steel='8f877c', dark='14161b')
_paint = paint


def paint(ch):
    global CH
    CH = ch; n = ch.name.partition('_')[0]
    if n in ('canU', 'canL'): canard(ch, n == 'canU')
    elif n == 'pale': ch.col[:] = PALE; ch.cov[:] = 1
    else: _paint(ch)


coat.setup(atlas={'body': ('front', 'top', 'sting', 'brakein', 'well', 'panelF', 'sw', 'dark', 'skin', 'pale'), 'under': ('under', 'nac', 'fin', 'vent', 'tiprail', 'pylon', 'ductin', 'fan'), 'wing': None}, dens=dict(ductin=.30, fan=.5, sw=1.6, panelF=2.2, pylon=.6, dark=.2, skin=.4, pale=.4, brakein=.45, well=.35, wingL=.85, stabL=.85, canL=.85, finI=.85, under=.85, nac=.95, vent=.7), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'su30_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, S._F, geom.__file__))).hexdigest())
