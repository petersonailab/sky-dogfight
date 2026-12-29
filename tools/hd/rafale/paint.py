"""Rafale C (F3-R): the paint work (tools: kit/coat.py). Medium grey all over as worn by the French Air Force, the radome a little warmer, a lavender ring behind it;
code 30-VE in dark grey, small roundels, stencils in French. The colours were sampled from a photograph, the panel lines measured on drawings. The badges are drawn for this game."""
import os, hashlib
import numpy as np, cv2
import shape as S, airframe as A
from shape import smooth, lerp, ZD, ZH, ZN, XR
from kit import geom, coat
from kit.coat import BLACK, WHITE, T8, blend, bmap, decal, detail, gap, path, picture, rect, rgb, ring, rivet_rows, streaks, swatches, text, weather

GREY, RADOME, RING, FRAME = rgb('868a8b'), rgb('8d8b85'), rgb('8e8f97'), rgb('8b8a87')
CODE_INK = rgb('565e68')
INK, PAPER, RED, YELLOW, STRIP = rgb('4a4e52'), rgb('d8d7d1'), rgb('a72b26'), rgb('d6b542'), rgb('dcb63a')
BLUE, CRIMSON, STEEL, SOOT, HOT = rgb('23376f'), rgb('a81f2c'), rgb('7d7871'), rgb('1c1a18'), rgb('655d56')
R1, R2 = 1.450, 2.040          # rear edge of the radome and of the ring behind it
# The skin of the real aircraft looks nearly smooth: the panels fit closely, the joints are filled and painted over. Measured on photographs, a closed joint is only 2-3 %
# darker than the paint beside it, the edge of a door about 12 %, the edge of the canopy 22 %. Every thin dark line also becomes a groove in the game (SH.height in
# src/16_light.js), the darker the deeper, so a little goes a long way. JOINTS: joints, small covers and rivets, BOLTS: rows of screws, PRINT: stencils
JOINTS, BOLTS, PRINT = .20, .38, .70

# ---------------------------------------------------------------- places on the charts
CH = None                     # the chart that is being painted


def feat(z):
    """features of the section at z, for the chart that is being painted: the one in front of ZD or the one behind it"""
    r = round(float(z) / .02) * .02; r = min(max(r, .004), ZD - .004) if CH.name.startswith('front') else min(max(r, ZD + .004), ZN - .004)
    for e in (S.ZWS, S.ZG0, S.ZG1, S.ZW, ZH): r = min(r, e - .004) if z <= e else max(r, e + .004)
    return bmap(r)[2]


def find(z, ax, q, a, b):
    """Chart.find between two columns of pixels"""
    c = (z - CH.lo[0]) * CH.s; i = np.floor(c - .5) + .5; u, v = [CH.find(CH.lo[0] + k / CH.s, ax, q, a, b) for k in (i, i + 1)]; return u + (v - u) * (c - i) if abs(u - v) < .1 else (u if c - i < .5 else v)


narrow = geom.K({6.5: 1., 7: .982, 8: .948, 9: .912, 10: .873, 11: .833, 12: .797, 12.5: .790, 13.62: .805})          # the places on the body were measured on drawings, which show its rear too wide (shape.py)


# nose and cockpit
def v_side(z, y): f = feat(z); return find(z, 1, y, 0., f['W'] - f['G']) if y >= float(S._t['yw'](z)) else find(z, 1, y, 0., f['W'] - f['B'])          # by height
def v_nose(z, x): f = feat(z); return find(z, 0, x, f['W'] - f['G'], 0.)                 # from above
def v_low(z, x): f = feat(z); return find(z, 0, x, f['W'] - f['B'], 0.)                   # from below
def v_gl(z, d): f = feat(z); return f['W'] - f['G'] - d                                     # d below the edge of the glass
# back
def v_top(z, x): f = feat(z); return find(z, 0, x * float(narrow(z)), f['G'] if z < S.ZG1 else 0., f['W'])     # from above, as far as the shoulder
def v_out(z, x): f = feat(z); return find(z, 0, x, f['E'], f['J'])                         # strake and root of the wing, from the edge inwards
def v_sh(z, y): f = feat(z); return find(z, 1, y, f['S'] + .6 * (f['W'] - f['S']), f['E'])          # side of the shoulder, by height
def v_spi(z, y): f = feat(z); return find(z, 1, y, f['G'], f['S'] + .05)                      # side of the spine, by height
def v_edge(z, d): return feat(z)['G'] + d
# underside
def v_bel(z, x): f = feat(z); x = x * float(narrow(z)); a = f['B'] - f['L']; return find(z, 0, x, a, f['B'] - f['E2']) if x > float(S._t['nx'](max(z, ZD))) else find(z, 0, x, a, 0.)          # from below
def v_nac(z, y): f = feat(z); return find(z, 1, y, f['B'] - f['L'], f['B'] - f['E2'])        # outer side of the intake and the engine bay, by height
def v_root(z, x): f = feat(z); return find(z, 0, x, f['B'] - f['E2'], f['B'] - f['L'])
def over(fn, d): return lambda z, x: fn(z, x) + (d if x == 0 else 0)          # what reaches the centre line goes on beyond it, so that no seam shows
v_nose0, v_low0, v_top0, v_bel0 = over(v_nose, .05), over(v_low, -.05), over(v_top, -.05), over(v_bel, -.05)


def closed(P): P = np.asarray(P, float); return np.concatenate([P, P[:1]])
def F(*q): return np.array(q, float)
def circle(z, v, r, n=33): t = np.linspace(0, 2 * np.pi, n); return np.stack([z + r * np.cos(t), v + r * np.sin(t)], 1)


# ---------------------------------------------------------------- wear
def wear(ch, joints=(), amount=1.):
    """uneven sheen, touched-up places, dirt along the joints and oily stains. It fades out towards the edges of the chart, so that the charts of the plain grey skin meet in the same tone"""
    old = ch.col.copy(); g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); area = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(area * 1.6)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.04, .24), g.uniform(.03, .11); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.015, .015, (4, 2)); f += ch.poly([q], .006).astype(np.float32) / 255 * float(g.choice([-.040, -.028, .028, .045]))
    ch.mul(f + .024 * ch.noise(.26, 1.5, 72) + .014 * ch.noise(.07, 2., 73))
    if len(joints): m = cv2.GaussianBlur(ch.lines(joints, .028), (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.2, 2, 31), 0, 1); ch.mix(m * .08 * amount, rgb('4b4640'))
    d = np.clip(ch.noise(.055, 9, 32) * .75 + ch.noise(.016, 3, 34) * .45 - .55, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .25, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .20 * amount, rgb('48423a')); weather(ch, amount, .6 * amount)
    e = smooth(.0, .22, cv2.distanceTransform(ch.cov, cv2.DIST_L2, 5) / ch.s).astype(np.float32); ch.col[:] = old + (ch.col - old) * e[..., None]


def label(ch, t, z, y, w, s, col=INK, axis=1, rot=0, a=.78, h=40): im, r = text(t, col, h=h); decal(ch, im, z, y, w, w / r, s, axis, rot, a * PRINT)
def bolts(ch, L, step=.05, r=.0032, a=.45, off=.012): ch.mix(ch.dots(rivet_rows([np.asarray(q) for q in L], step, off), r), BLACK, a * BOLTS)
def studs(ch, L, r=.0055, a=.62): ch.mix(ch.dots(L, r), PAPER, a)          # light heads of quick-release fasteners


def bare(ch, a, seed=0):
    """grey-brown stains of heat and oil on the sheets round the engines; a: 0 clean, 1 full"""
    n1, n2, n3 = ch.noise(.22, 1.5, 52 + seed), ch.noise(.022, 9, 51 + seed), ch.noise(.07, 8, 53 + seed); c = np.broadcast_to(HOT, ch.col.shape).copy(); c = blend(c, rgb('7f776d'), np.clip(n1 * .6 + .2, 0, 1) * .75); c = blend(c, rgb('4a433e'), np.clip(-n1 * .6 + n3 * .3, 0, 1) * .6); c *= (1 + .05 * n2 + .04 * n1)[..., None].astype(np.float32); ch.col[:] = blend(ch.col, c, a)


# ---------------------------------------------------------------- pictures
def roundel(ch, z, v, r):
    """drawn on the unrolled surface, so that it is round there"""
    for q, c in ((r, CRIMSON), (r * .715, rgb('d3d5d6')), (r * .385, BLUE)): ch.mix(ch.dots([(z, v)], q), c, .96)


CODE = {'3': ([[(0, .84), (.17, 1), (.83, 1), (1, .85), (1, .66), (.84, .525), (.42, .525)], [(.84, .525), (1, .36), (1, .15), (.83, 0), (.17, 0), (0, .16)]], .62), '0': ([[(.42, 1), (.18, 1), (0, .84), (0, .16), (.18, 0), (.42, 0)], [(.58, 0), (.82, 0), (1, .16), (1, .84), (.82, 1), (.58, 1)]], .62),
        '-': ([[(0, .5), (1, .5)]], .30), 'V': ([[(0, 1), (.46, .03)], [(1, 1), (.54, .03)]], .70), 'E': ([[(0, 0), (0, 1)], [(.16, 1), (1, 1)], [(.16, .52), (.84, .52)], [(.16, 0), (1, 0)]], .54), '1': ([[(0, .74), (.8, 1), (.8, 0)]], .26), '5': ([[(1, 1), (.06, 1), (.02, .56), (.80, .60), (1, .44), (1, .16), (.82, 0), (.16, 0), (0, .15)]], .58), '2': ([[(0, .82), (.18, 1), (.82, 1), (1, .84), (1, .62), (0, .02), (1.02, .02)]], .58)}


def code(t, col=CODE_INK, px=240, stroke=.165, gap=.20):
    """stencilled letters with gaps in the strokes, sprayed: soft edges"""
    W = int(px * (sum(CODE[c][1] for c in t) + gap * (len(t) - 1) + stroke * 1.05)); H = int(px * (1 + stroke * 1.05))
    def dr(d, k):
        x = stroke * .52 * px
        for c in t:
            for l in CODE[c][0]: d.line([((x + a * CODE[c][1] * px) * k, (stroke * .52 + 1 - b) * px * k) for a, b in l], fill=T8(col), width=int(stroke * px * k), joint='curve')
            x += (CODE[c][1] + gap) * px
    return cv2.GaussianBlur(picture(W, H, dr, 3), (0, 0), px * .011), W / H


def seat_mark(n=220):
    """red triangle with a white edge: ejection seat"""
    def dr(d, k): q = n * k / 100; d.polygon([(1 * q, 4 * q), (99 * q, 4 * q), (50 * q, 95 * q)], fill=T8(PAPER)); d.polygon([(14 * q, 11 * q), (86 * q, 11 * q), (50 * q, 78 * q)], fill=T8(rgb('a93028'))); [d.line([(a * q, y * q), ((100 - a) * q, y * q)], fill=T8(PAPER), width=int(3.4 * q)) for a, y in ((33, 24), (38, 34))]
    return picture(n, n, dr, 3)


def rescue(s, n=420):
    """yellow arrow of the rescue handle, pointing aft on both sides"""
    def dr(d, k): q = n * k / 100; X = lambda x: (x if s > 0 else 100 - x) * q; P = [(X(x), y * q) for x, y in ((1, 3.5), (84, 3.5), (84, .8), (99, 8), (84, 15.2), (84, 12.5), (1, 12.5), (1, 3.5))]; d.polygon(P, fill=T8(YELLOW)); f = coat.font('sans', int(8.6 * q)); t = 'SAUVETAGE'; b = f.getbbox(t); d.text(((44 if s > 0 else 56) * q - (b[2] + b[0]) / 2, 8 * q - (b[3] + b[1]) / 2), t, font=f, fill=T8(rgb('3a3a36')))
    return picture(n, int(n * .16), dr, 3)


def badge(side, n=300):
    """squadron badges on the fin: left a blue shield with a golden star over a white delta, right a red one with a bird of prey"""
    def dr(d, k):
        q = n * k / 100; P = lambda *p: [(x * q, y * q) for x, y in p]; o = P((10, 6), (90, 6), (92, 48), (80, 74), (50, 97), (20, 74), (8, 48)); d.polygon(o, fill=T8(PAPER)); i = P((15, 11), (85, 11), (87, 47), (76, 71), (50, 91), (24, 71), (13, 47)); d.polygon(i, fill=T8(rgb('2b4a86') if side == 'L' else rgb('98282a')))
        if side == 'L':
            d.polygon(P((50, 30), (56, 52), (80, 68), (57, 68), (50, 78), (43, 68), (20, 68), (44, 52)), fill=T8(PAPER)); d.polygon([((50 + r * np.sin(t)) * q, (22 - r * np.cos(t)) * q) for r, t in ((8.5 if j % 2 == 0 else 3.5, np.pi * j / 5) for j in range(10))], fill=T8(rgb('d9b13c')))
        else:
            d.polygon(P((50, 24), (55, 33), (62, 38), (82, 26), (78, 48), (62, 56), (56, 70), (50, 80), (44, 70), (38, 56), (22, 48), (18, 26), (38, 38), (45, 33)), fill=T8(rgb('d9b13c'))); d.polygon(P((50, 40), (54, 52), (50, 66), (46, 52)), fill=T8(rgb('7a5a1c')))
        d.line(o + o[:2], fill=T8(rgb('33363a')), width=int(1.8 * q), joint='curve')
    return picture(n, n, dr, 3)


def put(ch, im, z, y, h, s, a=.95, facing=.3, rot=0, axis=1): im, r = im; decal(ch, im, z, y, h * r, h, s, axis, rot, a, facing)


# ---------------------------------------------------------------- nose and cockpit
def front(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; e2 = R2 - .030 * np.clip((y - .2) / .5, -1, 1); ch.mix(smooth(e2 + .002, e2 - .002, z), RING); ch.mix(smooth(R1 + .0015, R1 - .0015, z), RADOME)
    P = lambda *p: path(v_side, p); N = lambda *p: path(v_nose0, p); B = lambda *p: path(v_low0, p); V = lambda q, a, b: P((q, a), (q, b)); hoop = lambda q: np.array([(q, ch.lo[1]), (q, ch.hi[1])]); f0 = np.arange(2.50, ZD - .01, .04)
    band = np.array([(q, v_gl(q, .115 * float(smooth(2.36, 2.62, q)) + .012)) for q in np.concatenate([[2.36, 2.40, 2.45], f0])]); fr = ch.poly([np.concatenate([band, np.array([(q, v_gl(q, 0) + .02) for q in f0[::-1]])])]); ch.mix(fr, FRAME, .55)
    box = N((3.93, .915), (3.93, .725), (4.40, .835), (4.86, .935)); hat = P((2.66, .72), (2.66, .35), (2.90, .35)); adp = P((2.15, .14), (2.46, .14), (2.46, -.035), (2.15, -.035), (2.15, .14)); ovl = P((2.55, .20), (2.60, .225), (2.77, .225), (2.82, .20), (2.82, .06), (2.77, .035), (2.60, .035), (2.55, .06), (2.55, .20)); sq = P((3.70, .845), (3.70, .35), (4.16, .35), (4.16, .52))
    gear = [B((2.97, .0), (2.97, .28), (4.64, .28), (4.64, .0)), B((4.64, .28), (5.17, .28), (5.17, .0))]; keel = [B((2.12, .30), (2.97, .30)), B((5.17, .29), (5.54, .29))]; low = B((3.37, .42), (4.2, .44), (5.0, .43)); osf = N((1.70, .0), (1.70, .245), (2.02, .255))
    maj = [V(3.345, .80, -.17), sq, V(4.865, .90, .06), V(5.085, .90, .42), P((3.345, .06), (5.0, .06)), P((3.345, .46), (4.2, .50), (5.0, .545), (5.5, .56)), band, *gear, V(2.50, .72, .10), *keel]
    mnr = [box, N((4.40, .835), (4.40, .99)), hat, adp, ovl, low, osf, B((3.37, .42), (3.37, .28)), P((4.18, .70), (4.86, .72)), V(2.25, .60, .30), P((2.10, .30), (2.50, .30)), B((2.62, .0), (2.62, .30)), B((2.30, .0), (2.30, .30)), P((4.42, .42), (4.86, .42)), V(4.42, .53, .42), N((5.085, .97), (5.54, .97)), V(3.02, .30, -.05), P((2.90, -.05), (3.34, -.04))]
    st = [P((1.13, a), (R1, a)) for a in (.030, .345)] + [N((1.26, .27), (R1, .275)), N((1.26, .0), (R1, .0))]; ch.mix(ch.lines(st, .004), BLACK, .09); ch.mix(ch.lines([P((1.13, .030), (1.13, .345))], .003), BLACK, .05)
    pts = [(q, v_side(q, w)) for q, w in ((2.32, .52), (2.42, .44), (2.90, .12), (3.20, .60), (3.56, .20), (4.02, .24), (4.55, .30), (4.72, .62), (5.20, .30), (3.10, .74))]
    detail(ch, maj, mnr, [*maj[:4], maj[5], *gear, keel[0]], (), pts, [sq, box, P((3.36, .08), (3.36, .45), (3.69, .465), (3.69, .08)), P((3.72, .08), (3.72, .34), (4.85, .40), (4.85, .08)), P((2.08, .31), (2.08, .60), (2.49, .66), (2.49, .31)), gear[0], adp, ovl, P((5.10, .43), (5.10, .55), (5.53, .56), (5.53, .43))])
    gap(ch, [hoop(R1)], .0045, .26); ch.mix(ch.lines([hoop(R1 + .020)], .026), rgb('5f5e5c'), .12); e = np.array([(R2 - .030 * np.clip((w - .2) / .5, -1, 1), v_side(R2, w)) for w in np.linspace(.665, -.20, 14)]); e = np.concatenate([[e[0] + [0, .4]], e, [e[-1] - [0, .4]]]); gap(ch, [e], .0065, .30); bolts(ch, [e + [.028, 0]], .045, .0036, .4, .0); gap(ch, gear); ch.mix(ch.lines([gear[0]], .030), rgb('3c3833'), .08); gap(ch, [band[band[:, 0] > 3.33], np.array([(3.345, v_gl(3.345, -.01)), (3.345, v_gl(3.345, .127))])], .0056, .42)
    ch.mix(ch.lines([np.array([(q, v_gl(q, .004)) for q in f0])], .014), rgb('1d1e20'), .8)                                          # seal of the glass
    # markings
    q = P((2.80, .378), (3.18, .378)); ch.mix(ch.lines([q], .092), rgb('6c6a62'), .8); ch.mix(ch.lines([q], .070), STRIP); ch.mix(ch.lines([q + [0, .010]], .020), rgb('f0d873'), .5); put(ch, code('30-VE'), 4.30, -.045, .285, s, .80, .12)
    decal(ch, seat_mark(), 4.18, .495, .205, .205, s, a=.96, facing=.12); label(ch, 'SNE + PITOT +', 2.99, .565, .40, s, a=.72); label(ch, 'DANGER', 4.18, .345, .15, s, RED, a=.8); label(ch, 'SIEGE EJECTABLE', 4.18, .312, .23, s, RED, a=.8)
    c = (3.46, v_side(3.46, .42)); r = lambda k: closed([(c[0] + a * k, c[1] + b * k) for a, b in ((-.7, -1), (.7, -1), (1, -.7), (1, .7), (.7, 1), (-.7, 1), (-1, .7), (-1, -.7))]); ch.mix(ch.poly([r(.066)]), rgb('b9b8b3'), .9); ch.mix(ch.poly([r(.048)]), GREY * .72, .95); ch.mix(ch.poly([r(.034)]), rgb('141517'), .97)          # vent in a light frame
    for t, a, b, w in (('PRESSION STATIQUE', 2.36, .235, .26), ('NE PAS PEINDRE', 1.80, .24, .22), ('NE PAS POUSSER', .98, .17, .17), ('OXYGENE', 4.62, .59, .14), ('PRISE DE PARC', 3.93, .245, .22), ('TERRE', 3.16, -.085, .09), ('MARCHEPIED', 3.52, .64, .17), ('VERRIERE  OUVERTURE', 3.00, .725, .24), ('28 V', 2.68, .13, .08), ('HYDRAULIQUE', 4.62, .205, .19), ('ATTENTION', 5.28, .49, .15)): label(ch, t, a, b, w, s, a=.70)
    for a, b, w, h in ((2.20, .52, .055, .10), (2.30, .56, .05, .05), (2.44, .36, .05, .07)): ch.mix(ch.lines([P((a, b), (a + w, b), (a + w, b + h), (a, b + h), (a, b))], .005), rgb('b5b4ae'), .42)          # light frames
    ch.mix(ch.lines([P((2.30, .47), (2.265, .45), (2.30, .43)), P((2.56, .44), (2.525, .42), (2.56, .40))], .006), INK, .5); studs(ch, [(a, v_side(a, b)) for a, b in ((3.60, .13), (3.28, .28), (2.46, -.06), (3.92, .60), (4.04, .155), (5.02, .34), (4.98, .27), (3.62, .69), (4.44, .47), (2.30, -.09))], .0065, .8)
    n = ch.noise(.045, 1.2, 90); q = np.hypot((z - 3.02) / 1.25, y - .035); ch.mix(smooth(.095, .06, q) * np.clip(.45 + n * .5, 0, 1) * .55, INK)          # a worn badge
    decal(ch, rescue(s), 5.76, .937, .52, .083, s, a=.94, facing=.2)          # goes on behind ZD
    # soot and dirt
    wear(ch, maj); streaks(ch, 3.355, .6); streaks(ch, 4.875, .28); m = smooth(-.10, -.26, y) * smooth(2.2, 3.4, z) * np.clip(.20 + ch.noise(.07, 10, 79) * .7, 0, 1); ch.mix(m * .50, rgb('3a352f')); g = np.clip(ch.noise(.10, 2, 77) - .35, 0, 1) * smooth(3.4, 4.6, z) * smooth(.62, .3, y); ch.mix(g * .22, rgb('55504a')); ch.mix(smooth(.05, .008, z) * .55, rgb('5b5a56')); ch.mix(np.exp(-z / .5) * np.clip(ch.noise(.018, 1.2, 80) - .5, 0, 1) * .4, rgb('b9bab6'))


# ---------------------------------------------------------------- back: canopy's foot, spine, engine bays from above, strakes and roots of the wings, housing at the end
def top(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; T = lambda *p: path(v_top0, p); O = lambda *p: path(v_out, p); H = lambda *p: path(v_sh, p); Y = lambda *p: path(v_spi, p); bx = lambda fn, a, b, c, d: path(fn, closed([(a, c), (b, c), (b, d), (a, d)])); cir = lambda q, w, r: circle(q, v_top(q, w), r)
    f1 = np.arange(ZD + .02, 6.24, .04); band = np.array([(q, v_edge(q, .127) if q < 5.9 else lerp(v_edge(q, .127), v_edge(q, .10), float(smooth(5.9, 6.24, q)))) for q in f1]); end = np.array([(6.24, v_edge(6.24, k)) for k in np.linspace(.10, .0, 5)] + [(6.24, -.05)])
    ch.mix(ch.poly([np.concatenate([band, end, np.array([(q, v_edge(q, -.02)) for q in f1[::-1]])])]), FRAME, .5)
    foot = Y((6.24, 1.0), (7.0, .955), (7.9, .905), (8.9, .905)); foot2 = Y((8.9, .905), (11.4, .905), (13.6, .885)); cross = lambda q, a, b=None: np.array([(q, v_top(q, a)), (q, v_top(q, b) if b else feat(q)['W'])])
    # joints: across the back, along it, round the big covers over the engines
    maj = [T((5.785, .50), (5.785, 1.28)), T((5.955, .48), (5.955, 1.29)), T((6.47, .44), (6.47, 1.31)), T((5.56, .97), (5.785, .97)), T((6.47, .97), (8.0, .955), (10.32, .945)), T((7.53, .43), (7.53, 1.22)), T((8.88, .29), (8.88, .95)), T((10.32, .29), (10.32, 1.10)), T((10.60, .44), (10.60, 1.10)), T((6.9, .43), (7.86, .43), (7.86, .27)), T((11.35, .32), (13.60, .32)), foot, foot2, band, end, T((11.66, .32), (11.66, 1.03)), T((12.75, .32), (12.75, .99))]
    edge = [H((8.2, .56), (10.45, .575)), H((11.40, .545), (12.4, .50), (13.60, .42))]; root = [O((q, a), (q, b)) for q, a, b in ((7.12, 1.70, 1.46), (8.42, 1.88, 1.46), (9.52, 1.88, 1.46), (10.73, 1.88, 1.46), (11.80, 1.88, 1.46))]; lng = O((7.12, 1.47), (8.4, 1.515), (9.5, 1.52), (11.8, 1.49)); jo = O((7.90, 1.845), (9.5, 1.825), (12.03, 1.815)); maj += edge + root + [lng, jo]
    lou = bx(v_top, 5.80, 5.93, 1.00, 1.17), bx(v_top, 5.80, 5.93, .62, .85); big = bx(v_top, 6.03, 6.41, .53, 1.17); mnr = [big, bx(v_top, 8.90, 9.28, 1.0, 1.08), bx(v_top, 10.80, 10.98, .90, 1.02), T((8.6, .29), (8.6, .20)), O((6.85, 1.62), (6.85, 1.45), (7.12, 1.46)), O((7.12, 1.60), (7.75, 1.72)), *[cir(q, w, r) for q, w, r in ((6.82, .60, .105), (7.40, .82, .095), (7.81, .61, .095), (9.03, .38, .085), (9.30, .38, .085), (9.34, .66, .085), (10.11, .46, .095), (11.46, .50, .095))], T((12.75, .66), (13.60, .66)), H((12.35, .47), (12.35, .28)), H((13.23, .42), (13.23, .26))]
    spin = [np.array([(q, -.05), (q, v_spi(q, .92))]) for q in (6.66, 7.46, 8.80, 9.73, 10.17, 10.72, 11.38, 12.42, 13.32)]; mnr += spin + [Y((6.75, 1.14), (7.9, 1.01)), Y((8.9, .955), (13.6, .945))]
    detail(ch, maj, mnr, [*maj[:9], maj[12], maj[15], maj[16], *edge, *root, lng, jo, *spin[3:]], (), [(q, v_top(q, w)) for q, w in ((6.62, .75), (7.2, 1.10), (8.3, .70), (8.7, 1.08), (9.7, .62), (10.0, .82), (11.0, .55), (12.2, .55), (13.1, .80), (12.9, .45))], [big, T((6.49, .46), (6.49, .95), (7.51, .95), (7.51, .46)), T((7.55, .45), (7.55, .94), (8.86, .94), (8.86, .31), (7.9, .31)), T((8.90, .31), (8.90, .93), (10.30, .92), (10.30, .31)), T((10.62, .34), (10.62, 1.0), (11.64, 1.0), (11.64, .34)), T((11.68, .34), (11.68, 1.0), (12.73, .96), (12.73, .34)), O((8.44, 1.80), (8.44, 1.53), (9.50, 1.54), (9.50, 1.81)), O((9.54, 1.81), (9.54, 1.54), (10.71, 1.53), (10.71, 1.81)), T((5.97, .5), (5.97, 1.27), (6.45, 1.29), (6.45, .46))])
    gap(ch, [band, end], .0056, .42)
    # openings: louvres beside the canopy and over the engines, cooling air outlet in the spine
    for q in lou: ch.mix(ch.poly([q]), rgb('17181a'), .95); ch.mix(ch.lines([q], .010), rgb('9a9b98'), .6)
    [ch.mix(ch.lines([T((5.81, w), (5.925, w)) for w in np.arange(a, b, .042)], .010), rgb('70757a'), .85) for a, b in ((1.02, 1.16), (.645, .84))]
    q = bx(v_top, 10.345, 10.575, .47, .74); ch.mix(ch.poly([q]), rgb('17181a'), .94); ch.mix(ch.lines([T((10.35, w), (10.57, w)) for w in np.arange(.50, .73, .040)], .013), rgb('6e7377'), .9); ch.mix(ch.lines([q], .010), BLACK, .6); bolts(ch, [bx(v_top, 10.335, 10.585, .455, .755)], .04, .0034, .55, 0.)
    q = np.array([(a, b) for a, b in ((7.90, -.05), (7.90, v_top(7.90, .165)), (8.26, v_top(8.26, .165)), (8.26, -.05))]); ch.mix(ch.poly([q]), rgb('131416'), .97); ch.mix(ch.lines([np.array([(a, -.05), (a, v_top(a, .160))]) for a in np.arange(7.945, 8.25, .045)], .015), rgb('757a7d'), .92); ch.mix(ch.lines([closed(q)], .012), rgb('4c4f51'), .8); m = np.exp(-np.maximum(z - 8.28, 0) / .55) * (z > 8.27) * smooth(.21, .13, x) * np.clip(.55 + ch.noise(.03, 9, 75) * .5, 0, 1); ch.mix(m * .55, rgb('3a3631'))
    ch.mix(ch.dots([(7.12, 0.)], .080), rgb('4a4e52'), .9); ch.mix(ch.lines([circle(7.12, 0., .088)], .008), rgb('b1b2ae'), .55); ch.mix(ch.dots([(6.22, v_spi(6.22, 1.075))], .060), rgb('b2aea4'), .55); ch.mix(ch.dots([(6.225, v_spi(6.22, 1.075))], .034), rgb('1a1b1c'), .95); q = (6.31, v_spi(6.31, 1.02)); ch.mix(smooth(.10, .02, np.hypot(z - q[0], (y - 1.03) * 1.0)) * np.clip(ch.noise(.03, 1.5, 91) + .1, 0, 1) * .6 * (x > .1) * (z < 6.6), rgb('b9a68c'))          # small vent behind the glass, worn round about
    ch.mix(ch.poly([bx(v_out, 9.86, 10.05, 1.485, 1.555)]), rgb('17181a'), .94); [ch.mix(ch.poly([bx(v_spi, a, b, c, d)]), rgb('17181a'), .93) for a, b, c, d in ((10.52, 10.72, .955, .985), (9.60, 9.66, .94, .965))]
    ch.mix(ch.dots([(9.03, v_top(9.03, .38)), (9.30, v_top(9.30, .38))], .030), rgb('3b3d3f'), .55)
    # rear: formation light, ring mark, brown plate of the parachute's housing
    q = H((12.755, .478), (13.085, .462)); ch.mix(ch.lines([q], .122), rgb('55585a'), .95); ch.mix(ch.lines([q], .092), rgb('2f3133'), .5); ch.mix(ch.lines([q], .076), rgb('d8982f')); ch.mix(ch.lines([q[len(q) // 2:]], .050), rgb('e2b36c'), .7); r = rivet_rows([q], .046, .052); ch.mix(ch.dots(r, .0062), rgb('c9c9c4'), .75)
    c = (12.80, v_spi(12.80, .955)); ch.mix(ch.lines([circle(*c, .036)], .010), PAPER, .75); ch.mix(ch.lines([np.array([(12.60, v_sh(12.60, .44)), (12.62, v_sh(12.62, .34)), (12.60, v_sh(12.60, .24))])], .005), BLACK, .12)
    tb = z > ZN; t = ch.lo[1] + (np.arange(ch.cov.shape[0]) + .5 - 3.5 * coat.SS)[:, None] / ch.s
    if tb.any():
        h = lambda q, w: ch.find(q, 1, w, .15, ch.find(q, 1, .71, .15, .60)); k = [(14.115, h(14.115, .735)), (14.215, h(14.215, .885)), (14.395, h(14.395, .835)), (14.465, h(14.44, .735))]; b = h(14.2, .712); pl = np.array([(14.09, b + .03), *k, (14.47, b + .03)]); m = ch.poly([pl]); ch.mix(m, rgb('544a42'), .95); r = rivet_rows([closed(pl)], .030, .018); ch.mix(ch.dots(r, .0045) * (m > 0), rgb('a39a8e'), .7); gap(ch, [ring(q, -.1, 1) for q in (13.66, 14.075)], .0052, .30); bolts(ch, [ring(q + .02, 0, .5) for q in (13.66, 14.075)], .035, .0034, .45, 0.); label(ch, 'PARACHUTE FREIN', 13.88, .90, .24, s, a=.65)
    # markings
    decal(ch, rescue(s), 5.76, .937, .52, .083, s, a=.94, facing=.2)
    zc = 6.98; ro = v_out(zc, float(S.edge_x(zc)) - .02); jj = feat(zc)['W']; roundel(ch, zc, jj + (ro - jj) * .47, .215)
    for u, a, b, w in (('NE PAS MARCHER', 6.22, .86, .22), ('NE PAS MARCHER', 9.1, .78, .24), ('CARBURANT', 7.40, .665, .16), ('LEVAGE', 7.81, .47, .11), ('LEVAGE', 11.46, .355, .11), ('HUILE', 10.90, .82, .08), ('MOTEUR  ACCES', 11.2, .74, .24), ('SORTIE AIR CHAUD', 10.46, .83, .24), ('ATTENTION', 5.88, .92, .12)): label(ch, u, a, -s * b, w, 1, INK, 0, 90 - 90 * s, .68)
    for u, a, b, w in (('RAFALE C', 13.05, .965, .20), ('N 152', 13.30, .965, .12)): label(ch, u, a, b, w, s, INK, a=.8)
    studs(ch, [(q, v_top(q, w)) for q, w in ((5.70, .72), (6.12, 1.22), (6.60, 1.12), (7.05, .78), (8.2, .52), (8.55, .98), (9.75, .92), (10.75, .72), (11.9, .92), (12.4, .72))], .0065, .7); studs(ch, [(q, v_spi(q, w)) for q, w in ((6.9, 1.06), (7.5, .99), (12.2, .95))], .0065, .7)
    wear(ch, maj); streaks(ch, np.where((x > .4) & (x < 1.2), 10.60, 99), .8); streaks(ch, np.where((x > .47) & (x < 1.2), 6.42, 99), .5); m = smooth(12.6, 13.6, z) * (z < ZN + .01) * (x > .2) * np.clip(.22 + ch.noise(.06, 7, 76) * .6, 0, 1); ch.mix(m * .45, rgb('4e463e')); ch.mix(smooth(13.52, 13.62, z) * (z < ZN + .01) * (x > .24) * np.clip(.5 + ch.noise(.04, 3, 78) * .4, 0, 1) * .45, SOOT); k = np.exp(-((t - np.interp(z, np.arange(6.4, 13.6, .1), [feat(q)['S'] for q in np.arange(6.4, 13.6, .1)])) / .035) ** 2) * (z > 6.4) * (z < 13.6); ch.mix(k * np.clip(.35 + ch.noise(.09, 7, 79) * .5, 0, 1) * .40, rgb('46413a'))
    if side == 'R': m = np.exp(-((y - .30) / .05) ** 2) * smooth(7.3, 6.9, z) * smooth(5.9, 6.7, z) * (x > 1.28); ch.mix(m * .25, SOOT)


# ---------------------------------------------------------------- underside
def low(ch, side=''):
    """from the centre line outwards: keel, doors of the main wheels, engine bays, outer side of the air ducts, underside of strakes and wing roots; the front part (z < 7.02) with the intakes has a chart for each side, the rest one for both"""
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; w = x / narrow(z).astype(np.float32); ch.col[:] = GREY; B = lambda *p: path(v_bel0, p); C = lambda *p: path(v_nac, p); O = lambda *p: path(v_root, p); bx = lambda fn, a, b, c, d: path(fn, closed([(a, c), (b, c), (b, d), (a, d)])); door = path(v_bel0, closed([(7.62, .52), (7.62, .90), (8.02, 1.215), (9.14, 1.265), (9.26, 1.21), (9.14, .66), (8.96, .54)]))
    # stained sheets behind the wheel bays
    a = smooth(9.05, 9.30, z + .10 * ch.noise(.25, 1.2, 61)) * smooth(1.42, 1.24, w) * (.80 + .20 * smooth(9.6, 11.2, z)); a = a * (1 - .30 * smooth(12.7, 12.9, z)); a = np.maximum(a, .40 * smooth(7.5, 8.6, z) * smooth(.60, .25, w)); bare(ch, np.clip(a * (.86 + .16 * ch.noise(.35, 1.6, 62)), 0, 1)); ch.mix(ch.poly([door]), GREY * 1.03, .97)
    g = np.random.default_rng(7); f = np.ones(ch.cov.shape, np.float32)
    for q in [bx(v_bel0, p, r, c, d) for p, r in ((9.24, 9.86), (9.88, 10.44), (10.46, 11.10), (11.12, 11.86), (11.88, 12.40), (12.42, 12.90)) for c, d in ((.14, .42), (.42, .72), (.72, 1.0))]: f += ch.poly([q]).astype(np.float32) / 255 * float(g.uniform(-.12, .16))
    ch.mul(f); lp = bx(v_bel0, 9.90, 10.40, .74, 1.0); ch.mix(ch.poly([lp]), rgb('8d877e'), .75)
    maj = [door, B((7.55, .0), (7.55, 1.16)), B((8.65, .0), (8.65, .66)), B((9.18, .12), (9.18, .78)), B((9.87, .0), (9.87, 1.18)), B((10.45, .0), (10.45, 1.20)), B((11.87, .0), (11.87, 1.24)), B((12.91, .0), (12.91, 1.20)), B((7.0, .14), (9.87, .13), (11.6, .11)), B((7.018, .0), (7.018, .20)), C((6.14, -.44), (6.14, .20)), C((7.018, -.44), (7.018, .19)), B((7.018, .20), (7.018, .66)), B((10.45, .62), (11.87, .62)), B((8.65, 1.27), (9.87, 1.24))]
    ln = [O((q, w), (q, c)) for q, w, c in ((8.88, 1.87, 1.46), (10.42, 1.87, 1.46), (11.88, 1.87, 1.46))]; jo = O((7.75, 1.855), (12.03, 1.845)); cr = O((7.2, 1.45), (9.0, 1.475), (10.5, 1.45), (11.9, 1.44)); maj += ln + [jo, cr]
    mnr = [bx(v_bel0, 6.30, 6.52, .60, 1.02), bx(v_bel0, 6.94, 7.50, .74, 1.14), bx(v_bel0, 10.68, 10.98, .44, .92), circle(11.32, v_bel(11.32, .43), .135), bx(v_bel0, 13.05, 13.25, .16, .42), bx(v_root, 8.40, 8.74, 1.58, 1.73), bx(v_root, 10.16, 10.36, 1.52, 1.70), C((6.42, -.24), (6.42, -.02), (6.66, -.02), (6.66, -.24), (6.42, -.24)), C((6.94, -.24), (6.94, -.02), (7.30, -.02), (7.30, -.24), (6.94, -.24)), B((5.72, .0), (5.72, .22)), B((9.87, .42), (11.87, .42)), B((11.10, .14), (11.10, 1.1)), B((12.40, .14), (12.40, 1.15)), B((11.87, .66), (13.6, .66)), C((8.08, -.22), (8.08, .0)), C((9.80, -.30), (9.80, -.02))]
    detail(ch, maj, mnr, [door, *maj[1:8], maj[10], maj[11], *ln, jo, cr, mnr[2]], (), [(q, v_bel(q, w)) for q, w in ((6.0, .60), (7.2, .60), (8.3, .35), (9.5, .50), (10.2, .25), (12.2, .45), (13.35, .62), (7.75, .92))], [mnr[0], mnr[1], mnr[2], *mnr[5:9]]); gap(ch, [door], .0056, .36); gap(ch, [*maj[4:8], maj[12]], .0042, .16); bolts(ch, [door], .045, .0036, .45, .022); bolts(ch, [*maj[4:8], maj[12]], .032, .0040, .5, .016)
    # openings
    ch.mix(ch.dots([(10.62, v_bel(10.62, .30)), (11.05, v_bel(11.05, 1.04))], .042), rgb('121314'), .96); ch.mix(ch.poly([[(11.41 + .07 * np.cos(t), v_bel(11.41, .74) + .030 * np.sin(t)) for t in np.linspace(0, 6.28, 24)]]), rgb('121314'), .95); ch.mix(ch.dots([(6.06, v_bel(6.06, .82)), (9.55, v_bel(9.55, .98))], .024), rgb('17181a'), .92)
    q = bx(v_bel0, 12.02, 12.24, .67, .78); ch.mix(ch.poly([q]), rgb('141517'), .95); ch.mix(ch.lines([B((c, .68), (c, .77)) for c in np.arange(12.05, 12.24, .038)], .009), rgb('70757a'), .85); q = bx(v_bel0, 9.90, 9.965, .76, .98); ch.mix(ch.poly([q]), rgb('121314'), .95)
    q = bx(v_bel0, 5.42, 5.50, .54, .90); ch.mix(ch.poly([q]), rgb('17181a'), .93); q = bx(v_bel0, 5.98, 6.24, .50, .64); ch.mix(ch.poly([q]), rgb('17181a'), .9); ch.mix(ch.lines([B((c, .505), (c, .635)) for c in np.arange(6.01, 6.24, .04)], .008), rgb('70757a'), .8)          # slit and vent below the intake
    # triangular outlet on the outer side of the intake, faceted antenna of the warning system in front of it
    q = np.concatenate([C((5.62, -.055), (5.62, -.215)), C((5.62, -.215), (6.10, -.150)), C((6.10, -.150), (5.62, -.055))]); m = ch.poly([q]); ch.mix(m, GREY * .90, .9); ch.mix(m.astype(np.float32) / 255 * smooth(5.74, 5.63, z), rgb('141517'), .95); ch.mix(ch.lines([closed(q)], .0055), BLACK, .6)
    c0 = (5.375, v_nac(5.375, -.285)); hx = lambda k: np.array([(c0[0] + a * k, c0[1] + b * k) for a, b in ((-1.0, -.42), (-.40, -1.0), (.86, -.86), (1.0, .55), (.40, 1.0), (-.62, .72), (-1.0, -.42))]); ch.mix(ch.poly([hx(.150)]), rgb('a9aaa6'), .95); ch.mix(ch.lines([hx(.150)], .005), BLACK, .6); ch.mix(ch.poly([hx(.126)]), rgb('1a202a'), .97); dt = [(c0[0] + i * .024 + (j % 2) * .012, c0[1] + j * .021) for i in range(-6, 7) for j in range(-6, 7)]; ch.mix((ch.dots(dt, .0072) > 0) * (ch.poly([hx(.118)]) / 255.), rgb('3f4958'), .85)
    # lip of the intake, stencils
    d = z - A.lip(x); ch.mix(smooth(.042, .036, d) * smooth(-.01, .0, d) * (z < 5.6) * (x < 1.42), rgb('a3a4a0'), .55); ch.mix(ch.lines([np.array([(float(A.lip(w)) + .045, v_bel(5.3, w)) for w in np.linspace(.75, 1.20, 9)])], .0045), BLACK, .24)
    for t, a, b, w in (('ENTREE D AIR', 5.62, .10, .24), ('DANGER', 5.60, .145, .16), ('VIDANGE', 6.72, -.30, .11), ('CARBURANT', 6.40, .08, .15), ('HUILE', 6.52, -.13, .07)): im, r = text(t, RED if t[0] in 'ED' else INK, h=40); decal(ch, im, a, b, w, w / r, s, 1, 0, .8, .25)
    for t, a, b, w in (('TRAIN PRINCIPAL', 8.40, .98, .30), ('NE PAS PEINDRE', 10.82, .84, .2), ('VERIN', 7.28, .92, .12), ('DEMARREUR', 11.0, .52, .2), ('PURGE', 12.65, .80, .10)): label(ch, t, a, b, w, -1, rgb('2f3133'), 0, 0, .65)
    studs(ch, [(q, v_nac(q, w)) for q, w in ((5.90, .05), (6.02, -.05), (6.30, .12), (6.55, .08), (7.6, .06), (8.3, .05), (9.1, -.04))], .0070, .85); ch.mix(ch.dots([(q, v_nac(q, w)) for q, w in ((6.08, .0), (6.12, .03), (7.5, .10))], .006), rgb('c98f94'), .8); ch.mix(ch.dots([(8.42, v_root(8.42, 1.80)), (11.3, v_root(11.3, 1.80))], .02), rgb('c9a53a'), .8)
    wear(ch, maj, 1.2); streaks(ch, np.where(w < 1.3, 9.24, 99), 1.); streaks(ch, np.where(w < 1.3, 10.46, 99), 1.2); streaks(ch, np.where(w < 1.3, 11.88, 99), 1.); streaks(ch, 6.86, .5)
    n = np.clip(ch.noise(.055, 15, 63) * .8 + ch.noise(.022, 18, 64) * .3 - .1, 0, 1.3) * np.clip(ch.noise(.5, 2, 65) + .5, 0, 1.2); ch.mix(np.clip(n, 0, 1) * smooth(6.5, 9.6, z) * smooth(1.55, 1.2, w) * .42, rgb('342e29')); m = np.exp(-((y + .05) / .10) ** 2) * smooth(6.7, 7.4, z) * smooth(9.8, 8.2, z) * (w > 1.1); ch.mix(m * np.clip(.2 + ch.noise(.08, 5, 66) * .6, 0, 1) * .40, rgb('51473e')); ch.mix(smooth(13.35, 13.62, z) * np.clip(.45 + ch.noise(.05, 4, 67) * .5, 0, 1) * .55, SOOT); ch.mix(np.exp(-((x - lerp(.33, .20, smooth(6.6, 9., z))) / .07) ** 2) * smooth(6.4, 7.6, z) * np.clip(.4 + ch.noise(.1, 8, 68) * .5, 0, 1) * .4, rgb('332d28'))


# ---------------------------------------------------------------- wings, canards, fin
def wing(ch, up, side):
    s = 1 if side == 'L' else -1; x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; ch.col[:] = GREY; le = S.wing_le(x); d = z - le; bx = lambda a, b, c, e: closed(F((a, c), (b, c), (b, e), (a, e))); L = lambda k, a, b, n=2: np.array([(float(S.wing_le(q)) + k, q) for q in np.linspace(a, b, n)])
    slat = [L(.330, 2.28, 5.02), F((float(S.wing_le(2.28)), 2.28), (float(S.wing_le(2.28)) + .330, 2.28)), F((float(S.wing_le(3.75)) - .01, 3.76), (float(S.wing_le(3.75)) + .165, 3.585)), F((float(S.wing_le(5.02)), 5.02), (float(S.wing_le(5.02)) + .330, 5.02))]
    saw = F((8.42, 1.88), (8.55, 1.98), (8.66, 2.16), (9.06, 2.50), (9.27, 2.74), (9.62, 3.07), (9.98, 3.42), (10.30, 3.84), (10.52, 4.03), (10.76, 4.34), (11.05, 4.62), (11.24, 4.84), (11.28, 5.02)); mid = F((9.06, 2.515), (12.0, 2.49)); tip = F((11.28, 5.02), (12.0, 5.02)); hard = [bx(10.60, 11.42, 4.03, 4.33), bx(11.68, 11.985, 4.03, 4.33), bx(9.42, 10.78, 2.735, 3.075), bx(10.80, 11.37, 2.72, 2.98), bx(11.65, 11.97, 2.71, 2.98), bx(8.66, 9.28, 1.94, 2.19), bx(11.63, 11.95, 1.94, 2.17)]; bo = [(10.97, 4.11), (10.97, 4.25), (11.86, 4.18), (9.88, 2.81), (9.88, 2.94), (10.63, 2.86), (11.83, 2.85), (8.83, 2.0), (8.83, 2.12), (9.10, 2.07), (11.81, 2.055)]
    ribs = [F((float(S.wing_le(q)) + .55, q), (12.0, q)) for q in (3.42, 3.76, 4.62)] + [F((10.15, 2.735), (10.15, 3.075)), F((11.37, 2.84), (11.65, 2.84)), F((11.55, 5.02), (11.55, 5.18)), F((12.22, 1.6), (12.22, 5.15)), F((12.40, 3.2), (12.9, 3.2)), F((12.40, 4.2), (12.8, 4.2)), F((12.45, 2.1), (12.9, 2.1))]; vis = [q for q in hard]
    detail(ch, slat + [saw, mid, tip], ribs + vis, [slat[0], saw, mid, tip, *ribs[:3], ribs[6]], (), [(10.2, 2.2), (11.3, 3.55), (11.6, 4.5), (9.6, 2.35), (10.9, 3.25)], [*hard, F((9.1, 2.53), (11.98, 2.51), (11.98, 3.4), (9.98, 3.4)), F((10.56, 4.04), (11.98, 4.04), (11.98, 5.0), (11.3, 5.0)), F((8.7, 1.9), (11.98, 1.9), (11.98, 2.48), (9.06, 2.48))]); ch.mix(ch.dots(bo, .014), rgb('33363a'), .42); ch.mix(ch.dots(bo, .007), rgb('a0a19e'), .45); bolts(ch, hard, .045, .0034, .42)
    gap(ch, [slat[0]], .0062, .32); q = F((8.00, 2.03), (8.17, 2.25), (8.27, 2.25), (8.12, 2.05)); ch.mix(ch.poly([q], .004), rgb('1f2022'), .75); ch.mix(smooth(.022, .015, d) * (x > 2.28), rgb('a5a6a2'), .55); ch.mix(np.exp(-((d - .335) / .02) ** 2) * (x > 2.28) * .07, SOOT)
    zc, xc, r = 11.05, 4.52 if up else 4.36, .285; roundel(ch, zc if up else 11.02, xc, r)
    if up:
        for a, b, w in ((9.55, 2.62, .24), (11.55, 3.55, .24), (12.55, 2.2, .20), (12.55, 4.0, .20)): label(ch, 'NE PAS MARCHER', a, -s * b, w, 1, INK, 0, 90 - 90 * s, .7)
        for q in (2.7, 4.3): label(ch, 'NE PAS MARCHER', float(S.wing_le(q)) + .175, -s * q, .20, 1, INK, 0, 45.4 * s, .7)
    else:
        for a, b, w in ((11.55, 3.55, .22), (12.55, 4.0, .18)): label(ch, 'NE PAS PEINDRE', a, b, w, -1, INK, 0, 0, .7)
        ch.mix(ch.dots([(q, 2.95 + k) for q in np.arange(9.4, 11.9, .18) for k in (-.16, .16)], .0055), rgb('c9b46a'), .55)
    wear(ch, slat + [saw, mid]); ch.mix(smooth(.045, .008, d) * np.clip(.3 + ch.noise(.014, 9, 41) * .4 + ch.noise(.10, 3, 40) * .2, 0, 1), rgb('b4b5b0'), .40); streaks(ch, np.where(z > ZH, ZH + .02, 99), .35); streaks(ch, np.where((x > 2.3) & (d > .33), le + .335, 99), .30); ch.mix(smooth(.018, .002, np.abs(z - ZH - .004)) * .46, rgb('2a2b2d'))
    if not up: m = np.exp(-((x - XR) / .25) ** 2) * smooth(9.0, 11, z); ch.mix(m * np.clip(.3 + ch.noise(.08, 6, 47) * .5, 0, 1) * .30, rgb('463f38'))


def canard(ch, up):
    x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; ch.col[:] = GREY; le, te = A.canard_le(x), A.canard_te(x); g = np.linspace(1.40, 2.46, 9); tipl = F((float(A.canard_le(2.46)) + .01, 2.46), (float(A.canard_te(2.46)) - .01, 2.43)); lead = np.array([(float(A.canard_le(q)) + .13, q) for q in g]); trail = np.array([(float(A.canard_te(q)) - .16, q) for q in g])
    detail(ch, [tipl, trail], [lead, F((6.0, 1.42), (6.55, 2.42)), circle(5.95, 1.52, .09)], [tipl, trail, lead], (), [(6.1, 1.8), (6.4, 2.2)], [F((5.75, 1.45), (6.3, 1.45), (6.75, 2.4), (6.35, 2.4))]); ch.mix(smooth(.026, .018, z - le) * .55, rgb('a5a6a2')); ch.mix(ch.dots([(5.95, 1.52)], .035), rgb('55595c'), .8); label(ch, 'NE PAS MARCHER', 6.28, -1.95, .22, 1, INK, 0, -26, .7); label(ch, 'NE PAS MARCHER', 6.28, 1.95, .22, 1 if up else -1, INK, 0, 26 if up else -26, .7); wear(ch, [tipl, trail]); ch.mix(smooth(.05, .01, z - le) * np.clip(.35 + ch.noise(.05, 2, 41) * .4, 0, 1), rgb('b4b5b0'), .35); ch.mix(smooth(.03, .015, te - z) * .25, rgb('4a4d50')); ch.mix(smooth(1.50, 1.38, x) * np.clip(.3 + ch.noise(.05, 3, 44) * .5, 0, 1) * .35, rgb('4a443d'))


def fin(ch, side):
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; le, te, hz = A.fin_le, A.fin_te, A.fin_cut; fr = lambda k, a, b: np.array([(float(le(q)) + k, q) for q in np.linspace(a, b, 12)]); X = lambda q, k: F((float(le(q)), q), (float(le(q)) + k, q - k * .55))
    lead = np.concatenate([[(11.40, 1.02)], fr(.30, 1.52, 3.0)]); vert = F((11.38, 1.0), (11.38, 1.505)); cr = [X(2.27, .27), X(2.52, .27), X(2.60, .27), X(2.82, .27)]; mnr = [F((10.72, 1.0), (10.72, 1.16)), F((11.08, 1.0), (11.08, 1.32)), *cr, F((12.05, 1.55), (hz(1.55) - .02, 1.55)), F((12.75, 2.05), (hz(2.05) - .02, 2.05)), F((hz(1.75) + .03, 1.75), (te(1.75) - .02, 1.75)), F((hz(2.45) + .03, 2.45), (te(2.45) - .02, 2.45)), np.array([(float(hz(q)) - .16, q) for q in np.linspace(1.04, 3.0, 6)]), np.array([(float(te(q)) - .10, q) for q in np.linspace(1.06, 3.0, 6)]), F((13.55, 1.02), (13.55, 1.35)), F((12.42, 1.0), (12.42, 1.30), (hz(1.30) - .16, 1.30))]
    detail(ch, [lead, vert], mnr, [lead, vert, *mnr[6:8], mnr[10], mnr[11]], (), [(11.9, 1.25), (12.6, 1.42), (13.0, 2.3), (13.8, 1.5), (14.2, 2.1)], [F((11.6, 1.32), (12.05, 1.32), (12.7, 2.02), (12.4, 2.02)), F((12.44, 1.02), (13.1, 1.02), (13.25, 1.29), (12.44, 1.29))]); ch.mix(ch.lines([np.array([(float(hz(q)) - .003, q) for q in np.linspace(1.02, 3.03, 6)])], .0080), BLACK, .40)
    q = F((10.96, 1.10), (10.96, 1.245), (11.02, 1.275), (11.02, 1.10)); ch.mix(ch.poly([q]), rgb('17181a'), .93)
    d = (z - le(y)) * .572; ch.mix(smooth(.020, .013, d) * .55, rgb('a5a6a2'))
    decal(ch, badge(side), 13.02, 2.10, .44, .44, s, a=.95); put(ch, code('152', stroke=.17), 13.92, 1.36, .125, s, .8); label(ch, 'NE PAS POUSSER', 14.30, 1.92, .20, s, rot=0, a=.65); label(ch, 'FEU ANTICOLLISION', 11.95, 1.10, .22, s, a=.6); label(ch, 'VOR', 13.86, 2.66, .09, s, a=.65)
    wear(ch, [lead, vert]); ch.mix(smooth(.030, .006, d) * np.clip(.45 + ch.noise(.05, 2, 47) * .5, 0, 1) * .38, rgb('b4b5b0')); streaks(ch, hz(y) + .02, .35); ch.mix(smooth(1.20, 1.0, y) * np.clip(.2 + ch.noise(.06, 7, 82) * .5, 0, 1) * .35, rgb('48433c'))


def pod(ch):
    z = ch.pos[..., 2]; y = ch.pos[..., 1]; ch.col[:] = GREY; J = [13.52, 13.80, 14.0, 14.29, 14.65, 14.97]; detail(ch, [ring(q, ch.lo[1], ch.hi[1]) for q in J], [F((14.32, 3.235), (14.95, 3.235)), F((14.32, 3.07), (14.95, 3.07))], [ring(q, ch.lo[1], ch.hi[1]) for q in J]); ch.mix(smooth(13.522, 13.518, z), rgb('5f6468'), .75); ch.mix(smooth(14.968, 14.972, z), rgb('5f6468'), .6); c = closed([(14.065, 3.095), (14.215, 3.095), (14.215, 3.205), (14.065, 3.205)]); ch.mix(ch.lines([c], .016), rgb('a6a7a3'), .8); ch.mix(ch.poly([c]), rgb('16181b'), .96); ch.mix(ch.dots([(14.14, 3.15)], .030), rgb('3a4657'), .9); wear(ch, [], .8)


def tiprail(ch):
    z = ch.pos[..., 2]; ch.col[:] = GREY; J = [10.62, 11.36, 12.05, 12.70]; a, b = ch.lo[1], ch.hi[1]; detail(ch, [ring(q, a, b) for q in J], [F((10.62, a + .07), (12.70, a + .07))], [ring(q, a, b) for q in J]); ch.mix(smooth(10.445, 10.435, z), rgb('3b3e41'), .93); ch.mix(smooth(12.90, 12.91, z), rgb('5d6165'), .8); ch.mix(ch.dots([(q, a + .035) for q in np.arange(10.7, 12.7, .16)], .008), rgb('c9b46a'), .6); label(ch, 'MICA', 11.72, -.05, .16, 1, a=.6); wear(ch, [], .9)


def pylon(ch):
    ch.col[:] = GREY; y, z = ch.pos[..., 1], ch.pos[..., 2]; a, b = ch.lo[1], ch.hi[1]; J = (9.45, 10.0, 10.55, 11.25, 11.62); detail(ch, [ring(q, a, b) for q in J], [np.array([(8.9, w), (12.0, w)]) for w in np.linspace(a, b, 6)[1:-1]]); ch.mix(ch.dots([(q, w) for q in (9.6, 9.8, 10.8, 11.0, 11.45) for w in np.linspace(a, b, 9)[1::2]], .013), BLACK, .65); ch.mix(ch.dots([(q, w) for q in (10.2, 10.9) for w in np.linspace(a, b, 7)[1::2]], .009), rgb('c9b46a'), .7); wear(ch, [], 1.1)


# ---------------------------------------------------------------- small parts
def rear(ch):
    """the wall round the nozzles: bare metal, sooty"""
    x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; r = np.hypot(x - S.NOZ[0], y - S.NOZ[1]); ch.col[:] = rgb('625d57'); ch.mul((1 + .08 * ch.noise(.30, 1, 3) + .05 * ch.noise(.012, 1, 5)).astype(np.float32)); ch.mix(np.clip(.25 + .5 * ch.noise(.16, .35, 4), 0, 1) * .45, rgb('433d38')); ch.mix(smooth(.52, .44, r) * .55, SOOT); t = np.arctan2(y - S.NOZ[1], x - S.NOZ[0]); ch.mix((np.abs(np.sin(t * 9)) < .06) * smooth(.46, .47, r) * .6, SOOT); weather(ch, 2, 0)


def ductin(ch): z = ch.pos[..., 2]; c = blend(np.broadcast_to(GREY * .96, ch.col.shape).copy(), rgb('6e7172'), smooth(5.4, 6.2, z)); ch.col[:] = blend(c, rgb('17181a'), smooth(6.2, 8.4, z)); detail(ch, [ring(q, -1, 9) for q in (5.40, 6.1, 6.9)], (), [np.zeros((2, 2))]); weather(ch, 1.5, 2); ch.mix(np.clip(ch.noise(.10, 3, 4), 0, 1) * .25, rgb('4d463e'))


def fan(ch):
    p = ch.pos; u, v = np.abs(p[..., 0]) - A.FAN[0], p[..., 1] - A.FAN[1]; r, t = np.hypot(u, v), np.arctan2(v, u); ch.col[:] = rgb('17181a'); m = smooth(.085, .11, r) * smooth(.345, .335, r); b = .5 + .5 * np.sin(t * 32 + r * 11); ch.mix(m * b, rgb('6d7072'), .75); ch.mix((np.abs(np.sin(t * 7.5)) < .10) * m, rgb('8d9092'), .5); ch.mix(smooth(.09, .08, r), rgb('8b8e90'), .8)


def panel(ch):
    """instrument panel: a large screen in the middle, a smaller one on each side"""
    ch.col[:] = rgb('232527'); R = lambda x0, x1, y0, y1: np.array(rect(x0, x1, y0, y1)); G_, C, Y_, M = rgb('4fd07a'), rgb('55b7d8'), rgb('d9c25a'), rgb('c05bb8'); g = np.random.default_rng(9); ln = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a); H = float(ch.hi[1])
    def screen(x0, x1, y0, y1, bg='0a1119'): ch.mix(ch.poly([R(x0 - .013, x1 + .013, y0 - .013, y1 + .013)[:4]]), rgb('111214')); ch.mix(ch.dots([(x, y) for x in np.linspace(x0 + .012, x1 - .012, 7) for y in (y0 - .0075, y1 + .0075)], .003), rgb('85888b')); ch.mix(ch.poly([R(x0, x1, y0, y1)[:4]]), rgb(bg))
    screen(-.135, .135, .050, .262, '0d2138'); circ = lambda r, o: np.array([(o[0] + r * np.cos(t), o[1] + r * np.sin(t)) for t in np.linspace(0, 6.3, 40)]); o = (0, .115); ch.mix(ch.poly([np.array([(-.135, .20), (-.09, .185), (-.05, .21), (-.01, .195), (.03, .225), (.03, .262), (-.135, .262)])]), rgb('3b5a38'), .8); ch.mix(ch.poly([np.array([(.06, .05), (.09, .08), (.135, .09), (.135, .05)])]), rgb('5c5a36'), .8)
    ln([circ(r, o) for r in (.032, .062, .095)], .0018, C, .75); ln([np.array([o, (-.055, .245)]), np.array([o, (.055, .245)])], .0018, C, .6); ln([np.array([(-.012, .100), (0, .125), (.012, .100)])], .0032, WHITE); ch.mix(ch.dots([(-.045, .195), (.040, .215), (.012, .23)], .0055), rgb('e05444')); ch.mix(ch.dots([(-.070, .09), (.062, .12)], .0055), G_); ln([np.array([(0, .115), (.03, .165), (.075, .19), (.11, .235)])], .0024, M, .9)
    for a in (-.300, .172): screen(a, a + .128, .085, .215)
    a = -.300; ch.mix(ch.poly([R(a, a + .128, .150, .215)[:4]]), rgb('2a5d8c')); ch.mix(ch.poly([R(a, a + .128, .085, .150)[:4]]), rgb('6b4a2a')); ln([np.array([(a + .030, .150), (a + .052, .150)]), np.array([(a + .076, .150), (a + .098, .150)])], .004, Y_); ln([np.array([(a + .044 + k, .150 + d), (a + .084 - k, .150 + d)]) for d, k in ((.02, .006), (.036, 0.), (-.02, .006), (-.036, 0.))], .002, WHITE, .8)
    a = .172; ln([np.array([(a + .010, .097 + .016 * k), (a + .010 + .062 * g.uniform(.4, 1), .097 + .016 * k)]) for k in range(7)], .0038, G_, .85); ln([circ(.021, (a + .100, .185)), circ(.021, (a + .100, .125))], .0022, C, .85); ln([np.array([(a + .100, .185), (a + .112, .199)]), np.array([(a + .100, .125), (a + .114, .134)])], .003, WHITE)
    screen(-.090, .090, .277, .295, '0b1a12'); ch.mix(ch.dots(np.stack([g.uniform(-.35, .35, 60), g.choice([.012, .024, H - .012], 60)], 1), .0045), rgb('9a9c9e'), .7); ch.mix(ch.dots([(-.335, .245), (.335, .245)], .018), rgb('0c0c0d')); ch.mix(ch.dots([(-.325, .195), (.325, .195)], .0075), rgb('b03328')); ch.mix(ch.poly([R(-.155, .155, .026, .036)[:4]]), rgb('3a3d40'))


COLOURS = dict(black='17181a', cockpit='474b4e', console='26282b', seat='2b2c2d', cushion='4b4d40', suit='5b6246', glove='4a4a3e', helmet='b9bab5', visor='14120f', mask='34373a', metal='6f6c68', light_l='c01818', light_r='14a048', light_w='e6e4d4', dark='34373a', rail='7f8486', white='d6d6cf', probe='8b8d89', yellow='c29a22', harness='6f6d55', boot='1b1a19', skin='868a8b', frame='85888a', belly='7c7e7c', lens='141d29',
               red='a01c1c', pod='7f8383', tip='6d7275', rubber='1c1d1e', steel='777168', bronze='6d5227', teal='1c9a90', purple='43298a', curtain='1b1b1d', collar='b9a58c', burnt='59524a')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n in ('front', 'top', 'fin'): globals()[n](ch, side)
    elif n in ('low', 'side'): low(ch, side)
    elif n == 'gun': ch.col[:] = GREY; detail(ch, [ring(q, ch.lo[1], ch.hi[1]) for q in (7.42, 7.95)], ()); weather(ch, 1.2); ch.mix(smooth(7.12, 6.93, ch.pos[..., 2]) * .55, SOOT)
    elif n in ('pod', 'tiprail', 'pylon', 'rear', 'ductin', 'fan'): globals()[n](ch)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('canardU', 'canardL'): canard(ch, n[-1] == 'U')
    elif n == 'panelF': panel(ch)
    elif n == 'sw': swatches(ch)
    elif n in ('dark', 'skin'): ch.col[:] = {'dark': rgb('26282a'), 'skin': GREY}[n]; ch.cov[:] = 1
    else: ch.col[:] = GREY


coat.setup(atlas={'body': ('front', 'side', 'low', 'rear', 'panelF', 'sw', 'dark', 'skin', 'gun'), 'back': ('top', 'fin', 'pod', 'ductin', 'fan'), 'wing': None}, dens=dict(ductin=.30, fan=.6, sw=1.6, panelF=2.2, pylon=.8, dark=.2, skin=.4, rear=.6, wingL=.9), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'rafale_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
