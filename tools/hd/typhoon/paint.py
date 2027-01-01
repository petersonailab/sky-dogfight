"""Eurofighter Typhoon of the German Air Force: the paint work (tools: kit/coat.py). One blue-grey all over (FS 35237), the radome and the leading edge of the fin in a paler, warmer grey (BS 626);
number 30+69 with the cross between the figures, crosses on and under both wings, the flag on the fin. Places and colours were measured in photographs; the badge on the fin is drawn for this game."""
import os, hashlib
import numpy as np, cv2
import shape as S, airframe as A
from shape import smooth, lerp, ZD, ZH, ZN, ZE, XR
from kit import geom, coat
from kit.coat import BLACK, WHITE, T8, blend, bmap, decal, detail, gap, path, picture, rect, rgb, ring, rivet_rows, streaks, swatches, text, weather

GREY, RADOME, LEAD, PALE = rgb('818e95'), rgb('929a98'), rgb('aeb0a6'), rgb('a3acb0')
INK, PAPER, RED, ORANGE, STRIP = rgb('3a4045'), rgb('d6d8d5'), rgb('c8402f'), rgb('d3b387'), rgb('cfd2bd')
CROSS, EDGE, STEEL, SOOT, HOT = rgb('1a1c1f'), rgb('dfe1de'), rgb('a7a69f'), rgb('1c1a18'), rgb('5c544c')
# The skin of the real aircraft (carbon fibre) looks nearly smooth, and the player wants the joints fainter still (see kit/coat.py).
# JOINTS: joints, small covers and rivets, GAPS: edges of doors and flaps, BOLTS: rows of screws, PRINT: stencils
JOINTS, GAPS, BOLTS, PRINT = .10, .30, .20, .62

# ---------------------------------------------------------------- places on the charts
CH = None                     # the chart that is being painted
STOPS = (S.ZWS, S.ZG0, S.ZG1, S.ZW, ZE, ZH)


def feat(z):
    """features of the section at z, for the chart that is being painted: the one in front of ZD or the one behind it"""
    r = round(float(z) / .02) * .02; r = min(max(r, .004), ZD - .004) if CH.name.startswith('front') else min(max(r, ZD + .004), ZN - .004)
    for e in STOPS: r = min(r, e - .004) if z <= e else max(r, e + .004)
    return bmap(r)[2]


def find(z, ax, q, a, b):
    """Chart.find between two columns of pixels"""
    c = (z - CH.lo[0]) * CH.s; i = np.floor(c - .5) + .5; u, v = [CH.find(CH.lo[0] + k / CH.s, ax, q, a, b) for k in (i, i + 1)]; return u + (v - u) * (c - i) if abs(u - v) < .1 else (u if c - i < .5 else v)


# nose and cockpit
def v_side(z, y): f = feat(z); return find(z, 1, y, 0., f['W'] - f['G']) if y >= float(S._t['yw'](z)) else find(z, 1, y, 0., f['W'] - f['B'])          # by height
def v_nose(z, x): f = feat(z); return find(z, 0, x, f['W'] - f['G'], 0.)                 # from above
def v_low(z, x): f = feat(z); return find(z, 0, x, f['W'] - f['B'], 0.)                   # from below
def v_gl(z, d): f = feat(z); return f['W'] - f['G'] - d                                     # d below the edge of the glass
# back
def v_top(z, x): f = feat(z); return find(z, 0, x, f['G'] if z < S.ZG1 else 0., f['W'])     # from above, as far as the shoulder
def v_sd(z, y): f = feat(z); return find(z, 1, y, f['S'], f['J'])                          # side of the body, by height
def v_spi(z, y): f = feat(z); return find(z, 1, y, f['G'], f['S'] + .05)                      # side of the spine, by height
def v_out(z, x): f = feat(z); return find(z, 0, x, f['E'], f['J'])                         # root of the wing, from the edge inwards
def v_edge(z, d): return feat(z)['G'] + d
def v_ch(z, y): return CH.find(z, 1, y, .10, .46)                                             # side of the parachute's housing, by height
# underside
def v_bel(z, x): f = feat(z); return find(z, 0, x, 0., f['B'] - f['Q'])                     # from below, as far as the missiles' hollows
def v_cow(z, y): f = feat(z); return find(z, 1, y, f['B'] - f['M'], f['B'] - f['E2'])        # outer side of the intake and the facet behind it, by height
def v_root(z, x): f = feat(z); return find(z, 0, x, f['B'] - f['E2'], f['B'] - f['N'])        # underside of the wing's root
def over(fn, d): return lambda z, x: fn(z, x) + (d if x == 0 else 0)          # what reaches the centre line goes on beyond it, so that no seam shows
v_nose0, v_low0, v_top0, v_bel0 = over(v_nose, .05), over(v_low, -.05), over(v_top, -.05), over(v_bel, -.05)


def closed(P): P = np.asarray(P, float); return np.concatenate([P, P[:1]])
def F(*q): return np.array(q, float)
def circle(z, v, r, n=33): t = np.linspace(0, 2 * np.pi, n); return np.stack([z + r * np.cos(t), v + r * np.sin(t)], 1)
def bx(fn, a, b, c, d, step=.03): return path(fn, closed([(a, c), (b, c), (b, d), (a, d)]), step)


# ---------------------------------------------------------------- wear
def wear(ch, joints=(), amount=1.):
    """uneven sheen, touched-up places, dirt along the joints and oily stains. It fades out towards the edges of the chart, so that the charts of the plain grey skin meet in the same tone"""
    old = ch.col.copy(); g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); area = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(area * 1.3)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.05, .26), g.uniform(.04, .13); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.015, .015, (4, 2)); f += ch.poly([q], .010).astype(np.float32) / 255 * float(g.choice([-.032, -.022, .022, .036]))
    ch.mul(f + .024 * ch.noise(.30, 1.5, 72) + .012 * ch.noise(.07, 2., 73))
    if len(joints): m = cv2.GaussianBlur(ch.lines(joints, .028), (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.2, 2, 31), 0, 1); ch.mix(m * .06 * amount, rgb('454440'))
    d = np.clip(ch.noise(.055, 7, 32) * .75 + ch.noise(.020, 3, 34) * .40 - .55, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .25, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .16 * amount, rgb('454440')); weather(ch, amount, .5 * amount)
    e = smooth(.0, .22, cv2.distanceTransform(ch.cov, cv2.DIST_L2, 5) / ch.s).astype(np.float32); ch.col[:] = old + (ch.col - old) * e[..., None]


def label(ch, t, z, y, w, s, col=INK, axis=1, rot=0, a=.80, h=40): im, r = text(t, col, h=h); decal(ch, im, z, y, w, w / r, s, axis, rot, a * PRINT)
def bolts(ch, L, step=.05, r=.0032, a=.45, off=.012): ch.mix(ch.dots(rivet_rows([np.asarray(q) for q in L], step, off), r), BLACK, a * BOLTS)
def dot(ch, L, r=.020, col=RED, a=.9): ch.mix(ch.dots(L, r), col, a)
def opening(ch, L, a=.95): ch.mix(ch.poly(L), rgb('141517'), a)
def louvre(ch, q, L, col='6c777d', w=.010): opening(ch, [q]); ch.mix(ch.lines(L, w), rgb(col), .85)


# ---------------------------------------------------------------- pictures
def _sp(P, n=10):
    """open smooth curve through the points"""
    P = np.asarray(P, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out + [P[-2]])


_o = lambda cx, cy, rx, ry, a, b, n=9: [(cx + rx * np.sign(np.cos(t)) * abs(np.cos(t)) ** .86, cy + ry * np.sign(np.sin(t)) * abs(np.sin(t)) ** .86) for t in np.radians(np.linspace(a, b, n))]
_six = [(.90, .845)] + _o(.5, .66, .5, .34, 55, 180, 7) + [(0, .48)] + _o(.5, .31, .5, .31, 180, 540, 21)
FIG = {'0': _o(.5, .5, .5, .5, 90, 450, 33), '6': _six, '9': [(1 - x, 1 - y) for x, y in _six], '3': _o(.49, .765, .46, .235, 158, -62, 13) + [(.44, .545)] + _o(.48, .285, .52, .285, 66, -158, 15)}


def figures(t, px=230, stroke=.125, rim=.024, aspect=.56, gap_=.235):
    """the numbers of the German forces: narrow, round, black with a thin pale edge"""
    m = stroke / 2 + rim + .01; w = len(t) * aspect + (len(t) - 1) * gap_ + 2 * m; W, H = int(px * w), int(px * (1 + 2 * m))
    def dr(d, k):
        for c, r in ((EDGE, stroke + 2 * rim), (CROSS, stroke)):
            for i, ch_ in enumerate(t):
                e = r * px * k / 2; [d.ellipse([x - e, y - e, x + e, y + e], fill=T8(c)) for x, y in (((m + i * (aspect + gap_) + a * aspect) * px * k, (m + 1 - b) * px * k) for a, b in _sp(FIG[ch_], 40))]
    return picture(W, H, dr, 3), W / H


def cross(n=300):
    """the cross of the Bundeswehr: black arms that widen outwards, pale edges along their sides, open at the ends"""
    def dr(d, k):
        for col, c, b in ((EDGE, .185, .405), (CROSS, .110, .315)):
            t = np.linspace(0, 1, 15); e = np.stack([c + (1 - c) * t, c + (b - c) * t ** 1.75], 1); arm = np.concatenate([e, (e * [1, -1])[::-1]]); q = [arm @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) for a in np.radians((0, 90, 180, 270))]
            for p in q: d.polygon([((.5 + .5 * x) * n * k, (.5 - .5 * y) * n * k) for x, y in np.concatenate([p, [[0, 0]]])], fill=T8(col))
            d.polygon([((.5 + .5 * x) * n * k, (.5 - .5 * y) * n * k) for x, y in ((c, c), (c, -c), (-c, -c), (-c, c))], fill=T8(col))
    return picture(n, n, dr, 3)


def flag(w=150, h=100):
    def dr(d, k): [d.rectangle([0, h * k * i // 3, w * k, h * k * (i + 1) // 3], fill=T8(rgb(c))) for i, c in enumerate(('1b1b1e', 'bb2420', 'e2ad27'))]
    return picture(w, h, dr, 2)


def badge(s, n=340):
    """badge on the fin: a white delta climbing over a blue oval with a golden edge, a star above it"""
    def dr(d, k):
        q = n * k / 100; X = lambda x: (x if s > 0 else 100 - x) * q; P = lambda *p: [(X(x), y * q) for x, y in p]; el = lambda rx, ry, c: d.polygon([((50 + rx * np.cos(t)) * q, (47 + ry * np.sin(t)) * q) for t in np.linspace(0, 2 * np.pi, 60)], fill=T8(rgb(c)))
        d.polygon(P((20, 78), (80, 78), (74, 97), (26, 97)), fill=T8(rgb('dcb93c'))); el(39, 46, 'dcb93c'); el(34.5, 41.5, 'e4e6e3'); el(32.5, 39.5, '2c74ad')
        d.polygon([((50 + 32.5 * np.cos(t)) * q, (47 + 39.5 * np.sin(t)) * q) for t in np.linspace(.12 * np.pi, .88 * np.pi, 30)], fill=T8(rgb('1d3a63')))
        d.polygon(P((31, 20), (74, 62), (58, 64), (52, 78)), fill=T8(rgb('eceeec'))); d.polygon(P((31, 20), (58, 64), (52, 78)), fill=T8(rgb('b9c6d0'))); d.polygon([((X(66) / q) + r * np.sin(t)) * q if i == 0 else (30 - r * np.cos(t)) * q for r, t in ((6.5 if j % 2 == 0 else 2.7, np.pi * j / 5) for j in range(10)) for i in (0, 1)], fill=T8(rgb('e6c64a')))
    return picture(n, n, dr, 3)


def seat_mark(n=220):
    """red triangle with a white edge: ejection seat"""
    def dr(d, k): q = n * k / 100; d.polygon([(1 * q, 4 * q), (99 * q, 4 * q), (50 * q, 95 * q)], fill=T8(PAPER)); d.polygon([(14 * q, 11 * q), (86 * q, 11 * q), (50 * q, 78 * q)], fill=T8(RED)); [d.line([(a * q, y * q), ((100 - a) * q, y * q)], fill=T8(PAPER), width=int(3.4 * q)) for a, y in ((33, 24), (38, 34))]
    return picture(n, n, dr, 3)


def trefoil(n=120, c=RED):
    """warning of radiation: three blades round a dot"""
    def dr(d, k):
        q = n * k / 100; d.ellipse([41 * q, 41 * q, 59 * q, 59 * q], fill=T8(c))
        for a in (-90, 30, 150): d.pieslice([4 * q, 4 * q, 96 * q, 96 * q], a - 29, a + 29, fill=T8(c)); d.ellipse([33 * q, 33 * q, 67 * q, 67 * q], fill=(0, 0, 0, 0)) if False else None
    return picture(n, n, dr, 3)


def warning(lines, w=260, h=120, col=RED):
    """a small framed notice, too small to read"""
    def dr(d, k):
        q = k; d.rectangle([3 * q, 3 * q, (w - 3) * q, (h - 3) * q], outline=T8(col), width=5 * q); f = coat.font('sans', int(min(h * .72 / len(lines), (w - 22) / max(coat.font('sans', 100).getlength(t) for t in lines) * 100)) * q)
        for i, t in enumerate(lines): b = f.getbbox(t); d.text((w * q / 2 - (b[2] + b[0]) / 2, h * q * (i + .5 + .18) / (len(lines) + .36) - (b[3] + b[1]) / 2), t, font=f, fill=T8(col))
    return picture(w, h, dr, 3), w / h


def put(ch, im, z, y, h, s, a=.95, facing=.2, rot=0, axis=1): im, r = im; decal(ch, im, z, y, h * r, h, s, axis, rot, a, facing)


def light(ch, q, w, a=.95):
    """a formation light: pale strip in a thin dark frame"""
    ch.mix(ch.lines([q], w + .016), rgb('5d676c'), .55); ch.mix(ch.lines([q], w), STRIP, a)


SILL = ((2.44, .790), (2.84, .740), (3.42, .780), (4.03, .840), (4.68, .890), (5.02, .930), (5.38, .970), (5.80, 1.010), (6.00, 1.040))          # lower line of the canopy's frame


def strip(ch): light(ch, path(v_side if ch.name.startswith('front') else v_sd, ((4.45, .538), (ZD - .002, .532)) if ch.name.startswith('front') else ((ZD + .002, .532), (5.41, .528))), .050)          # it crosses the joint of the two charts


# ---------------------------------------------------------------- nose and cockpit
def front(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; e = 2.065 - .035 * np.clip((y - .2) / .5, -1, 1); ch.mix(smooth(e + .0015, e - .0015, z), RADOME)
    P = lambda *p: path(v_side, p); N = lambda *p: path(v_nose0, p); B = lambda *p: path(v_low0, p); V = lambda q, a, b: P((q, a), (q, b)); f0 = np.arange(2.50, ZD - .01, .04); sill = P(*[q for q in SILL if q[0] < ZD], (ZD - .002, .930))
    bay = P((2.30, .56), (2.30, .03), (3.08, .03), (3.16, .46), (2.84, .56), (2.30, .56)); bay2 = P((3.24, .42), (3.24, .03), (4.02, .03), (4.02, .42), (3.24, .42)); bay3 = P((4.12, .44), (4.12, .04), (4.90, .04), (4.90, .44), (4.12, .44)); gear = [B((4.16, .0), (4.16, .44)), B((3.10, .0), (3.10, .48)), B((3.25, .0), (3.25, .48)), B((2.28, .36), (3.10, .36)), B((3.25, .33), (4.16, .29))]
    lad = P((3.54, .40), (3.54, .10), (3.80, .10), (3.80, .40), (3.54, .40)); maj = [V(2.28, .66, -.20), V(3.10, .74, -.10), V(4.31, .84, .44), bay, bay2, bay3, *gear, P((4.5, .0), (ZD - .01, .0))]
    mnr = [V(3.68, .76, .42), V(4.72, .86, .44), lad, circle(2.93, v_side(2.93, .200), .115), P((2.42, .17), (2.60, .17)), B((3.60, .0), (3.60, .31)), B((2.62, .0), (2.62, .36)), P((3.36, .58), (4.20, .64), (4.9, .70))]
    detail(ch, maj, mnr, [bay, bay2, bay3, *gear[1:3], maj[1], maj[2]], (), [(q, v_side(q, w)) for q, w in ((2.50, .62), (3.0, .60), (3.5, .52), (3.9, .58), (4.45, .24), (4.8, .60), (2.72, .30), (3.42, .18))], [bay, bay2, bay3, P((3.13, .48), (3.13, .72), (4.28, .80), (4.28, .46))])
    gap(ch, [np.array([(2.065 - .035 * np.clip((w - .2) / .5, -1, 1), v_side(2.065, w)) for w in np.linspace(.66, -.19, 14)])], .0050, .34); gap(ch, [np.array([(2.100, -2.), (2.100, 2.)])], .004, .06)
    gap(ch, [sill], .0058, .50); gap(ch, [np.array([(3.685, v_gl(3.685, -.01)), (3.700, v_side(3.70, .806))])], .0056, .42); ch.mix(ch.lines([np.array([(q, v_gl(q, .004)) for q in f0])], .014), rgb('1d1e20'), .8)          # lower edge of the frame, joint behind the windscreen, seal of the glass
    if side == 'R': q = N((2.20, .30), (2.20, .47), (3.30, .60), (3.44, .55), (3.44, .44), (2.60, .33), (2.20, .30)); gap(ch, [q], .0052, .42); ch.mix(ch.poly([q]), GREY * .985, .6)          # doors of the refuelling probe
    strip(ch)
    # markings
    decal(ch, seat_mark(), 4.10, .665, .150, .150, s, a=.96, facing=.12); label(ch, 'RESCUE', 4.10, .560, .15, s, RED, a=1.); im, r = text('RESCUE  ▸' if s < 0 else '◂  RESCUE', RED, h=40); decal(ch, im, 3.36, .66, .26, .26 / r, s, a=.7, facing=.1)
    for t, a, b, w in (('NO STEP', 2.62, .40, .11), ('NO STEP', 3.44, .55, .11), ('DO NOT PAINT', 1.80, .22, .18), ('NO PUSH', 1.10, .14, .11), ('GROUND', 3.95, -.04, .09), ('OXYGEN', 4.55, .36, .10), ('NO HANDHOLD', 2.58, .135, .15), ('CANOPY', 3.55, .70, .10), ('STEP', 3.67, .135, .07), ('28 V', 2.52, .08, .05), ('NO STEP', 4.72, .62, .11)): label(ch, t, a, b, w, s, a=.72)
    put(ch, warning(('ACHTUNG', 'SCHLEUDERSITZ')), 4.10, .490, .075, s, .62, .1); dot(ch, [(3.02, v_side(3.02, .66)), (4.40, v_side(4.40, .10)), (3.34, v_side(3.34, .52))], .014)
    for a, b in ((2.45, .46), (3.60, .24), (4.62, .18), (2.86, -.06), (4.25, .33)): ch.mix(ch.dots([(a, v_side(a, b))], .0065), rgb('b9c0c2'), .7)
    wear(ch, maj); m = smooth(-.08, -.24, y) * smooth(2.2, 3.4, z) * np.clip(.20 + ch.noise(.07, 8, 79) * .6, 0, 1); ch.mix(m * .30, rgb('45443f')); ch.mix(smooth(.05, .008, z) * .6, rgb('55575a')); ch.mix(np.exp(-z / .5) * np.clip(ch.noise(.018, 1.2, 80) - .5, 0, 1) * .3, rgb('bfc2bf'))


# ---------------------------------------------------------------- back: canopy's foot, spine with the airbrake, sides with the number, roots of the wings, housing of the parachute
def number(ch, s):
    """30 + 69 with the cross: seen from the left the 30 stands in front, from the right at the back"""
    a, b = (6.110, 7.170) if s > 0 else (7.170, 6.110); put(ch, figures('30'), a, .298, .300, s, .97, .1); put(ch, figures('69'), b, .298, .300, s, .97, .1); decal(ch, cross(), 6.640, .298, .430, .430, s, a=.98, facing=.1)


def top(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; T = lambda *p: path(v_top0, p); O = lambda *p: path(v_out, p); H = lambda *p: path(v_sd, p); Y = lambda *p: path(v_spi, p); f1 = np.arange(ZD + .02, 6.16, .04)
    sill = H((ZD + .002, .930), (5.38, .970)); sill = np.concatenate([path(v_top, ((ZD + .002, .300 + .17), (5.05, .47))) if False else np.array([(q, v_edge(q, .062 + .018 * float(smooth(5.0, 5.8, q)))) for q in f1]), np.array([(6.20, v_edge(6.20, k)) for k in (.075, .04, .0)])])
    rear = np.concatenate([Y((6.17, 1.15), (6.06, .86)), H((6.00, .66), (5.83, .0), (5.80, -.10))]); foot = Y((6.3, .86), (7.5, .80), (9.0, .745), (10.5, .69), (11.9, .64)); brk = T((6.62, .0), (6.62, .300), (8.28, .285), (8.28, .0))
    ribs = [H((q, a), (q, .0)) for q, a in ((7.51, .74), (8.96, .69), (9.87, .66), (10.72, .63), (11.50, .57))]; lng = H((6.0, .0), (7.5, .0)); lng = np.concatenate([lng, H((7.52, .0), (12.40, .0))]); aft = H((12.60, .50), (12.46, .10), (12.42, -.15)); eng = [H((10.72, .33), (11.50, .33)), H((11.50, .28), (12.50, .28)), H((13.35, .46), (13.35, -.22)), H((12.60, .20), (13.35, .18))]
    sq = [bx(v_sd, a, b, .25, .58) for a, b in ((7.72, 8.09), (8.33, 8.75), (9.30, 9.69), (10.10, 10.50))]; root = [O((q, a), (q, b)) for q, a, b in ((8.06, 1.54, 1.20), (9.30, 1.54, 1.22), (10.72, 1.54, 1.22), (11.50, 1.54, 1.22))]; jo = O((6.95, 1.50), (9.0, 1.52), (12.10, 1.52)); fair = np.array([(q, v_out(q, float(S.FAIR(q)) - .01)) for q in np.arange(6.9, 12.1, .1)])
    maj = [rear, *ribs, lng, aft, eng[2], *root, jo]; mnr = [*sq, *eng[:2], eng[3], Y((8.27, .92), (8.27, .78)), Y((9.50, .84), (9.50, .74)), fair, foot, T((10.9, .24), (10.9, .44), (11.4, .44), (11.4, .24)), T((11.6, .24), (11.6, .46), (12.3, .46), (12.3, .24)), H((6.72, .78), (6.72, .55), (7.35, .55)), circle(6.95, v_sd(6.95, .64), .07)]
    detail(ch, maj, mnr, [*ribs, aft, eng[2], *root, jo, rear], (), [(q, v_sd(q, w)) for q, w in ((6.3, .62), (7.0, .05), (7.9, .12), (8.6, .15), (9.2, .40), (10.3, .15), (11.1, .15), (12.0, .10), (12.9, .32), (13.1, -.05))], [*sq, H((7.55, .04), (7.55, .70), (8.92, .66), (8.92, .04)), H((9.00, .04), (9.00, .66), (9.84, .63), (9.84, .04)), H((9.91, .04), (9.91, .63), (10.68, .60), (10.68, .04)), H((10.76, .04), (10.76, .58), (11.46, .54), (11.46, .04)), H((11.54, .04), (11.54, .54), (12.38, .50), (12.38, .04)), T((6.62, .0), (6.62, .30), (8.28, .285), (8.28, .0)), O((8.10, 1.50), (8.10, 1.24), (9.26, 1.26), (9.26, 1.50)), O((9.34, 1.50), (9.34, 1.24), (10.68, 1.24), (10.68, 1.50))])
    gap(ch, [brk], .0062, .46); gap(ch, [sill], .0056, .44); gap(ch, [rear], .0052, .36); bolts(ch, [brk], .05, .0034, .5, .018)
    strip(ch); number(ch, s)
    # openings: louvre above the wing's root, outlet on it, strip on the spine, oval outlet on the shoulder
    up = [path(v_sd, ((5.905 + .050 * i, -.040), (5.925 + .050 * i, -.108))) for i in range(8)]; lo = [path(v_sd, ((5.900 + .036 * i, -.128), (5.912 + .036 * i, -.176))) for i in range(12)]
    if side == 'R': q = bx(v_sd, 5.842, 5.888, -.045, -.175); opening(ch, [q])
    ch.mix(ch.lines(up, .024), rgb('15171a'), .95); ch.mix(ch.lines([q + [.017, .004] for q in up], .007), rgb('b6bfc3'), .55); ch.mix(ch.lines(lo, .013), rgb('191b1e'), .92)
    c = (8.470, v_out(8.470, 1.165)); q = np.array([(c[0] + .088 * np.cos(t), c[1] + .060 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 33)]); ch.mix(ch.lines([closed(q)], .012), rgb('5f696e'), .6); opening(ch, [q], .97); vv = ch.lo[1] + (np.arange(ch.cov.shape[0]) + .5 - 3.5 * coat.SS)[:, None] / ch.s; m = np.exp(-np.maximum(z - 8.55, 0) / .42) * (z > 8.52) * np.exp(-((vv - c[1]) / (.050 + .05 * np.clip(z - 8.5, 0, 2))) ** 2) * np.clip(.62 + ch.noise(.04, 8, 75) * .4, 0, 1); ch.mix(m * .55, rgb('302e2b'))
    q = bx(v_spi, 7.56, 8.16, .898, .925); louvre(ch, q, [Y((a, .900), (a, .923)) for a in np.arange(7.60, 8.15, .05)])
    if side == 'R': c = (12.20, v_top(12.20, .50)); q = np.array([(c[0] + .105 * np.cos(t), c[1] + .040 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 33)]); ch.mix(ch.lines([closed(q)], .010), rgb('5f696e'), .6); opening(ch, [q], .96)
    # marks: red dots and notices, lines that show where the slings and jacks go, walkway
    dot(ch, [(6.72, v_top(6.72, .51)), (7.26, v_top(7.26, .56)), (10.22, v_top(10.22, .32))], .024); dot(ch, [(13.29, v_sd(13.29, -.150))], .040); ch.mix(ch.lines([circle(13.29, v_sd(13.29, -.150), .050)], .006), PAPER, .5)
    q = np.concatenate([T((10.62, .27), (10.62, .55)), H((10.622, .55), (10.63, .02))]); ch.mix(ch.lines([q], .010), rgb('33383b'), .62); q = np.concatenate([T((12.055, .50), (12.06, .63)), H((12.062, .52), (12.07, -.15))]); ch.mix(ch.lines([q], .016), RED, .82)
    for a, b in ((8.40, .15), (6.47, .15)): put(ch, warning(('ACHTUNG', 'BREMSKLAPPE')), a, -s * b, .085, 1, .62, .2, 90 - 90 * s, 0)
    for t, a, b, w in (('NO STEP', 6.50, .60, .11), ('NO STEP', 7.60, .58, .11), ('NO STEP', 9.10, .52, .11), ('NO STEP', 11.1, .46, .11), ('FUEL', 7.00, .60, .06), ('NO STEP', 6.25, .22, .10), ('NO STEP', 9.90, .20, .10)): label(ch, t, a, -s * b, w, 1, INK, 0, 90 - 90 * s, .72)
    for t, a, b, w in (('NO STEP', 8.05, 1.44, .12), ('NO STEP', 9.60, 1.44, .12), ('NO STEP', 11.1, 1.44, .12), ('NO STEP', 7.35, 1.36, .11)): label(ch, t, a, -s * b, w, 1, INK, 0, 90 - 90 * s, .75)
    for t, a, b, w in (('WALKWAY', 10.54, .34, .14), ('ENGINE ACCESS', 11.0, .24, .20), ('HYDRAULIC', 9.55, .17, .13), ('NO PUSH', 12.9, .30, .11), ('DO NOT PAINT', 6.75, .66, .16), ('NO STEP', 5.55, .70, .11), ('EARTH', 7.58, .10, .06)): label(ch, t, a, b, w, s, a=.70)
    # rear: ring with the cooling slots in front of the nozzle's steel shroud, scorched corner beside it, housing
    end = (z < ZN + .001); k = smooth(13.487, 13.492, z) * end * (x > .175); ch.mix(k, rgb('a2a9ab'), .9); n = v_top(13.60, .20), feat(13.60)['W'] + .22; ch.mix(ch.lines([np.array([(13.505, v), (13.645, v)]) for v in np.arange(n[0], n[1], .072)], .0060), rgb('3b3f42'), .72); gap(ch, [np.array([(13.490, v_top(13.50, .18)), (13.490, n[1])])], .0050, .8)
    q = np.array([(13.50, v_sd(13.50, -.205)), (13.60, v_sd(13.60, -.10)), (13.69, v_sd(13.67, -.06)), (13.69, v_sd(13.67, -.26)), (13.56, v_sd(13.56, -.27))]); ch.mix(ch.poly([q], .006), rgb('4b4844'), .85)
    if (z > ZN).any():
        q = bx(v_ch, 13.75, 13.83, .535, .573); louvre(ch, q, [path(v_ch, ((a, .538), (a, .570))) for a in (13.77, 13.79, 13.81)], w=.006); gap(ch, [ring(a, -.1, 1.2) for a in (13.985, 14.345)], .0046, .30); bolts(ch, [ring(a + .02, 0, .6) for a in (13.985, 14.345)], .035, .0034, .5, 0.); label(ch, 'DRAG CHUTE', 14.17, .59, .17, s, a=.7); put(ch, warning(('ACHTUNG', 'BREMSSCHIRM')), 14.52, .575, .070, s, .6, .1)
    wear(ch, maj); streaks(ch, np.where((x > .3) & (y > .0), 10.72, 99), .7); m = smooth(12.7, 13.5, z) * end * (x > .2) * np.clip(.16 + ch.noise(.06, 6, 76) * .5, 0, 1); ch.mix(m * .32, rgb('4c4741')); ch.mix(smooth(13.60, 13.675, z) * end * (x > .18) * np.clip(.4 + ch.noise(.04, 3, 78) * .4, 0, 1) * .35, SOOT)
    zz = np.arange(6.0, 13.6, .1); J = np.interp(z, zz, [feat(q)['J'] for q in zz]); k = np.exp(-((vv - J) / .045) ** 2) * (z > 6.2) * (z < 13.5); ch.mix(k * np.clip(.35 + ch.noise(.09, 7, 79) * .5, 0, 1) * .30, rgb('4b4a45'))          # dirt in the hollow between body and wing


# ---------------------------------------------------------------- underside and sides of the intake
def low(ch, side):
    s = 1 if side == 'L' else -1; x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; B = lambda *p: path(v_bel0, p); C = lambda *p: path(v_cow, p); O = lambda *p: path(v_root, p)
    nose = B((5.38, .0), (5.38, .200), (6.98, .200), (7.06, .150), (7.06, .0)); door = np.concatenate([B((9.02, .62), (9.02, .245), (9.79, .245), (9.79, .62))]); dooro = [O((9.24, 1.54), (9.26, 1.40)), O((9.79, 1.54), (9.79, 1.36))]
    hoop = [B((q, .0), (q, .74)) for q in (8.06, 8.42, 10.72, 12.20, 13.36)] + [B((7.07, .0), (7.07, .70))]; keel = B((7.07, .195), (9.00, .195)); keel2 = B((9.80, .20), (10.72, .14), (13.3, .11)); lip = [B((q, .0), (q, .70)) for q in (5.09, 5.37)]; sides = [C((q, -.42), (q, -.76)) for q in (6.45, 7.15, 8.09, 8.54)]; pan = C((5.99, -.44), (5.99, -.60), (6.40, -.60), (6.40, -.44), (5.99, -.44)); root = [O((q, 1.54), (q, 1.30)) for q in (8.06, 10.72, 11.5)]; jo = O((7.2, 1.52), (12.1, 1.52))
    maj = [*hoop, keel, keel2, *lip, *sides, *root, jo]; mnr = [pan, B((6.3, .28), (6.3, .74)), B((7.07, .46), (8.06, .46)), B((8.42, .46), (9.0, .46)), B((10.72, .66), (12.2, .66), (13.36, .60)), circle(11.38, v_bel(11.38, .33), .085), B((11.5, .14), (11.5, .66)), B((12.35, .24), (12.35, .52), (12.62, .52), (12.62, .24)), C((5.45, -.60), (5.45, -.86)), B((9.9, .42), (10.7, .42))]
    detail(ch, maj, mnr, [*hoop, *lip, keel, *root, jo, *sides[:3]], (), [(q, v_bel(q, w)) for q, w in ((5.7, .5), (6.6, .5), (7.5, .3), (8.2, .55), (10.3, .30), (11.9, .45), (12.9, .30))], [B((7.10, .0), (7.10, .18), (8.03, .18), (8.03, .0)), B((7.10, .21), (7.10, .68), (8.03, .68), (8.03, .21)), B((8.45, .21), (8.45, .58), (8.98, .58), (8.98, .21)), B((10.76, .16), (10.76, .64), (12.16, .64), (12.16, .16)), B((12.24, .14), (12.24, .64), (13.32, .58), (13.32, .14)), B((5.42, .22), (5.42, .70), (6.98, .68), (6.98, .22))])
    gap(ch, [nose, door, *dooro], .0062, .46); bolts(ch, [nose, door], .05, .0036, .5, .020)
    # side of the intake: pale front edge, two notices, strip, big red disc
    d = z - 4.850; ch.mix(smooth(.032, .026, d) * smooth(-.35, -.37, y) * smooth(-.80, -.77, y) * (z < 4.95), rgb('c6cac8'), .9); d = z - np.interp(x, [0, .218, .52, .67, .75, .83], [4.881, 4.880, 4.875, 4.871, 4.868, 4.864]); ch.mix(smooth(.026, .020, d) * (y < -.80) * (z < 4.95), rgb('aeb6b9'), .75)
    for a, b in ((-.402, -.462), (-.476, -.536)): q = bx(v_cow, 4.905, 5.190, b, a, .008); ch.mix(ch.poly([q]), ORANGE, .92); ch.mix(ch.lines([path(v_cow, ((4.93, (a + b) / 2 + k), (5.165, (a + b) / 2 + k)), .008) for k in (-.014, .004, .020)], .0055), rgb('7a5f44'), .60)
    c = (5.350, v_cow(5.350, -.462)); ch.mix(ch.dots([c], .036), rgb('40464a'), .9); ch.mix(ch.dots([(c[0] - .004, c[1] + .006)], .024), rgb('b9bfc1'), .8); ch.mix(ch.dots([(c[0] + .006, c[1] - .004)], .013), rgb('26292c'), .9)
    light(ch, C((5.440, -.462), (5.795, -.488)), .042); ch.mix(ch.lines([C((5.45, -.466), (5.79, -.490))], .008), rgb('c49a6c'), .5); put(ch, warning(('DANGER', 'INTAKE'), 250, 130, rgb('b9605c')), 5.335, -.322, .080, s, .60, .1)
    c = (5.895, v_cow(5.895, -.630)); ch.mix(ch.dots([c], .099), rgb('9b4a40'), .5); ch.mix(ch.dots([c], .092), rgb('d6493a'), .96); ch.mix(ch.dots([(c[0] - .17, c[1] + .012)], .011), INK, .7); ch.mix(ch.lines([C((5.70, -.572), (5.70, -.612))], .010), INK, .55)
    for t, a, b, w, c in (('NO STEP', 5.52, -.690, .12, INK), ('DO NOT PAINT', 5.15, -.660, .17, INK), ('EARTH', 6.52, -.52, .06, INK), ('FUEL DRAIN', 7.40, -.62, .12, INK)): label(ch, t, a, b, w, s, c, a=.72)
    # dots and notices below, outlets
    dot(ch, [(11.25, v_root(11.25, 1.30)), (6.62, v_cow(6.62, -.42)), (7.95, v_cow(7.95, -.44)), (8.15, v_cow(8.15, -.47))], .022, rgb('a8392d')); dot(ch, [(5.20, v_bel(5.20, .46))], .020, rgb('b83e30'))
    opening(ch, [circle(11.05, v_bel(11.05, .55), .032), circle(12.75, v_bel(12.75, .36), .028), circle(8.25, v_bel(8.25, .30), .020)], .93); q = bx(v_bel0, 11.86, 12.02, .24, .40); louvre(ch, q, [B((a, .25), (a, .39)) for a in np.arange(11.885, 12.02, .034)], w=.008); opening(ch, [bx(v_bel0, 10.90, 10.945, .22, .36)], .93)
    for t, a, b, w in (('NO STEP', 7.5, .58, .11), ('MAIN GEAR', 9.4, .45, .15), ('JACK HERE', 8.25, .40, .12), ('ENGINE OIL', 11.38, .45, .13), ('HOOK', 12.9, .18, .07), ('NOSE GEAR', 6.2, .30, .15), ('EXTERNAL POWER', 7.75, .32, .18)): label(ch, t, a, b, w, -1, rgb('343a3e'), 0, 0, .66)
    # edge of the missiles' hollows: small dark slots, launchers' plugs
    for a in (6.45, 7.95, 8.75, 11.25, 13.2): v = feat(a)['B'] - feat(a)['M'] + .030; ch.mix(ch.lines([np.array([(a, v), (a + .13, v)])], .012), rgb('1d1f21'), .85)
    f = ch.lo[1] + (np.arange(ch.cov.shape[0]) + .5 - 3.5 * coat.SS)[:, None] / ch.s
    # heat: ring with slots at the rear, brown sheets in front of it
    end = (z < ZN + .001); k = smooth(13.487, 13.492, z) * end * (x < .98) * (y < -.28); ch.mix(k, rgb('9ba2a4'), .9); ch.mix(ch.lines([np.array([(13.505, v), (13.645, v)]) for v in np.arange(.14, 1.05, .072)], .0065), rgb('3b3f42'), .75)
    q = np.array([(13.46, v_root(13.46, 1.20)), (13.69, v_root(13.67, 1.00)), (13.69, v_root(13.67, .90)), (13.50, v_root(13.50, 1.02))]); ch.mix(ch.poly([q], .006), rgb('4b4844'), .80)
    wear(ch, maj, 1.15); streaks(ch, np.where(x < .75, 9.82, 99), 1.); streaks(ch, np.where(x < .75, 12.22, 99), .8); n = np.clip(ch.noise(.055, 12, 63) * .7 + ch.noise(.022, 14, 64) * .25 - .15, 0, 1.3) * np.clip(ch.noise(.5, 2, 65) + .4, 0, 1.2); ch.mix(np.clip(n, 0, 1) * smooth(7.5, 10.2, z) * smooth(1.10, .80, x) * .30, rgb('3b3733')); ch.mix(smooth(12.9, 13.6, z) * end * np.clip(.35 + ch.noise(.05, 4, 67) * .5, 0, 1) * .35, rgb('3a3530'))
    zz = np.arange(5.10, 13.66, .07); M, Q = (np.interp(z, zz, [feat(q)['B'] - feat(q)[k] for q in zz]) for k in 'MQ'); k = np.interp(z, zz, [max(S.depth(q, m) for m in S.MSL) / S.RM for q in zz]) * smooth(-.02, .02, f - Q) * smooth(-.02, .02, M - f); ch.mix(k * .16, rgb('3a3d40'))          # the hollows are a little dirtier


# ---------------------------------------------------------------- wings, canards, fin
def wing(ch, up, side):
    s = 1 if side == 'L' else -1; x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; ch.col[:] = GREY; le = S.wing_le(x); hz = S.hinge(x); d = z - le; b4 = lambda a, b, c, e: closed(F((a, c), (b, c), (b, e), (a, e))); L = lambda k, a, b, n=2: np.array([(float(S.wing_le(q)) + k, q) for q in np.linspace(a, b, n)])
    KS = .50; slat = [L(KS, 2.02, 5.16), F((float(S.wing_le(2.02)), 2.02), (float(S.wing_le(2.02)) + KS, 2.02)), F((float(S.wing_le(3.50)) - .01, 3.50), (float(S.wing_le(3.50)) + .30, 3.27)), F((float(S.wing_le(5.16)), 5.16), (float(S.wing_le(5.16)) + KS, 5.16))]
    ribs = [F((float(S.wing_le(q)) + KS + .02, q), (float(S.hinge(q)) - .02, q)) for q in (2.45, 3.05, 3.65, 4.25, 4.85)]; spar = [F((a, b), (c, e)) for a, b, c, e in ((9.0, 1.62, 11.35, 4.35), (10.4, 1.62, 11.55, 4.85))]; acc = [b4(10.10, 10.44, 2.02, 2.30), b4(11.20, 11.52, 2.66, 2.94), b4(11.50, 11.80, 3.20, 3.46)]
    detail(ch, slat + spar, ribs + acc, [slat[0], *spar, *ribs], (), [(9.5, 1.9), (10.6, 2.75), (11.3, 3.35), (11.8, 2.2)], [*acc, F((8.4, 1.62), (10.6, 2.9), (12.0, 2.9), (12.0, 1.62))]); gap(ch, [slat[0]], .0056, .34); bolts(ch, acc, .045, .0034, .42)
    # pale strip along the hinge with its small joints, leading edge
    q = np.array([(float(S.hinge(v)) - .055, v) for v in (1.60, 5.30)]); ch.mix(ch.lines([q], .036 if up else .030), PALE, .50 if up else .34); gap(ch, [F((float(S.hinge(v)) - .09, v), (float(S.hinge(v)) - .01, v)) for v in (2.1, 2.9, 3.7, 4.5)], .010, .7); ch.mix(smooth(.020, .013, d) * (x > 2.02), rgb('a5adb0'), .5)
    if up:
        decal(ch, cross(), 11.300, -s * 4.050, .900, .900, 1, 0, 90 - 90 * s, a=.98)
        for a, b, w in ((11.95, 2.3, .15), (11.95, 3.2, .15), (12.15, 4.4, .15), (10.6, 2.35, .15), (9.6, 1.80, .13)): label(ch, 'NO STEP', a, -s * b, w, 1, INK, 0, 90 - 90 * s, .75)
        for q in (2.6, 3.3, 4.6): label(ch, 'NO STEP', float(S.wing_le(q)) + .22, -s * q, .14, 1, INK, 0, 90 - 90 * s + 37 * -s * 0, .72)
        dot(ch, [(11.55, 2.05), (12.02, 3.9)], .016)
    else:
        decal(ch, cross(), 11.270, 4.215, .620, .620, 1, 0, 0, a=.98); decal(ch, cross(), 11.270, -4.215, .620, .620, 1, 0, 0, a=.98); opening(ch, [b4(12.04, 12.075, 2.46, 2.72)], .9)
        for a, b, w in ((10.9, 2.5, .13), (11.9, 3.35, .13), (11.0, 3.3, .13)): label(ch, 'NO STEP', a, b, w, -1, INK, 0, 0, .7)
        dot(ch, [(10.0, 2.45), (11.35, 3.2), (11.9, 4.9)], .018, rgb('b04436')); opening(ch, [circle(a, b, .016) for a, b in ((9.3, 2.0), (10.9, 3.0), (11.7, 3.55))], .9)
    wear(ch, slat + spar); ch.mix(smooth(.050, .010, d) * np.clip(.3 + ch.noise(.014, 7, 41) * .3 + ch.noise(.10, 3, 40) * .2, 0, 1), rgb('b9bfc0'), .35); streaks(ch, np.where(z > hz, hz + .02, 99), .35); ch.mix(smooth(.018, .002, np.abs(z - hz - .006)) * .46 * GAPS, rgb('2a2b2d'))
    if not up: m = np.exp(-((x - XR) / .25) ** 2) * smooth(9.0, 11, z); ch.mix(m * np.clip(.3 + ch.noise(.08, 6, 47) * .5, 0, 1) * .22, rgb('46423d'))


def canard(ch, up):
    x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; ch.col[:] = GREY; le, te = A.canard_le(x), A.canard_te(x); g = np.linspace(.86, 1.90, 9); lead = np.array([(float(A.canard_le(q)) + .10, q) for q in g]); trail = np.array([(float(A.canard_te(q)) - .09, q) for q in g]); tipl = F((float(A.canard_le(1.86)) + .01, 1.86), (float(A.canard_te(1.86)) - .01, 1.86))
    detail(ch, [lead, trail, tipl], [F((3.05, .80), (3.70, 1.62)), circle(3.05, .84, .07)], [lead, tipl], (), [(3.4, 1.0), (3.8, 1.4)], [F((3.0, .8), (3.9, .8), (4.1, 1.8), (3.9, 1.8))]); ch.mix(smooth(.022, .015, z - le) * .5, rgb('a9b0b2')); label(ch, 'NO STEP', 3.66, -1.15, .13, 1, INK, 0, 0, .75); label(ch, 'NO STEP', 3.66, 1.15, .13, 1, INK, 0, 0, .75); dot(ch, [(3.55, .90), (3.55, -.90)], .014); wear(ch, [lead, trail]); ch.mix(smooth(.04, .01, z - le) * np.clip(.35 + ch.noise(.05, 2, 41) * .4, 0, 1), rgb('bcc1c2'), .30)


def fin(ch, side):
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; le, te, hz = A.fin_le, A.fin_te, A.fin_cut; d = z - le(y); fr = lambda k, a, b: np.array([(float(le(q)) + k, q) for q in np.linspace(a, b, 12)]); h = lambda k, a, b: np.array([(float(hz(q)) + k, q) for q in np.linspace(a, b, 8)])
    lead = fr(.215, 1.06, 3.20); cap = F((14.58, 3.222), (16.0, 3.222)); cur = np.array([(14.52, 3.06), (14.70, 3.045), (14.85, 3.01), (14.98, 2.96), (15.10, 2.89)]); mnr = [F((12.9, 1.05), (hz(1.05) - .05, 1.05)), F((13.35, 1.66), (hz(1.66) - .05, 1.66)), F((14.05, 2.36), (hz(2.36) - .05, 2.36)), F((hz(1.50) + .03, 1.50), (te(1.50) - .03, 1.50)), F((hz(2.20) + .03, 2.20), (te(2.20) - .03, 2.20)), F((14.0, 1.0), (13.72, .62)), h(-.15, .9, 2.9)]
    detail(ch, [lead, cur], mnr, [lead, mnr[0], mnr[1], mnr[2]], (), [(13.5, 1.3), (14.0, 2.0), (14.4, 2.2), (14.9, 1.9)], [F((13.0, 1.08), (14.0, 1.08), (14.3, 1.63), (13.42, 1.63)), F((14.1, 2.39), (14.7, 2.39), (14.98, 2.85), (14.5, 2.85))]); gap(ch, [cur], .0052, .42)
    # pale leading edge with its short joints, cap with the aerials, hinge of the rudder: a pale line beside a dark one
    m = smooth(.205, .199, d) * (y < 3.222) * smooth(1.07, 1.08, y); ch.mix(m, LEAD, .95); ch.mix(ch.lines([F((float(le(q)) + .07, q - .035), (float(le(q)) + .19, q - .035)) for q in np.arange(1.35, 3.15, .245)], .009), rgb('55595a'), .62); ch.mix(smooth(3.220, 3.224, y), rgb('7f807b')); n = ch.noise(.05, .25, 7); ch.mix(smooth(3.224, 3.24, y) * np.clip(n * .5 + .15, 0, 1) * .30, rgb('5a5751')); gap(ch, [cap], .0055, .6)
    ch.mix(ch.lines([h(-.036, .80, 2.98)], .024), rgb('bac1c3'), .75); gap(ch, [h(-.006, .76, 3.05)], .0085, .55); ch.mix(ch.lines([F((15.16, 3.066), (15.72, 3.066))], .012), rgb('16181a'), .6 * .8)
    decal(ch, flag(), 14.505, 2.600, .270, .180, s, a=.97); decal(ch, badge(s), 13.790, 1.880, .440, .440, s, a=.97)
    for t, a, b, w in (('NO PUSH', 14.95, 1.90, .12), ('NO STEP', 13.2, .96, .11), ('FUEL DUMP', 15.45, 3.14, .13), ('LIFT', 14.72, 2.75, .06), ('DO NOT PAINT', 15.1, 3.40, .16)): label(ch, t, a, b, w, s, a=.72)
    wear(ch, [lead]); ch.mix(smooth(.030, .006, d) * np.clip(.45 + ch.noise(.05, 2, 47) * .5, 0, 1) * .30, rgb('c6cac7')); streaks(ch, np.where(y < 3.05, hz(y) + .02, 99), .35); ch.mix(smooth(.95, .62, y) * np.clip(.2 + ch.noise(.06, 7, 82) * .5, 0, 1) * .28, rgb('48463f'))


def scoop(ch):
    y, z = ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; a, b = ch.lo[1], ch.hi[1]; detail(ch, [ring(q, a, b) for q in (11.42, 11.86)], [], [ring(q, a, b) for q in (11.42, 11.86)]); ch.mix(smooth(11.196, 11.190, z), rgb('b3b9ba'), .6); put(ch, (trefoil(c=rgb('c2665c')), 1.), 12.145, .885, .075, 1, .8, .1); im, r = warning(('VORSICHT', 'HEISSLUFT'), 260, 130, rgb('c2665c')); decal(ch, im, 11.95, .885, .15, .15 / r, 1, a=.65, facing=.1); gap(ch, [ring(12.455, a, b)], .006, .7); wear(ch, [], .8)


def pod(ch):
    """a chart for each side: seen from outside v = 0 is the top"""
    z, x, y = ch.pos[..., 2], np.abs(ch.pos[..., 0]), ch.pos[..., 1]; ch.col[:] = GREY; a, b = ch.lo[1], ch.hi[1]; J = [11.34, 11.86, 12.72]; s = 1 if ch.name.endswith('R') else 1; detail(ch, [ring(q, a, b) for q in J], [], [ring(q, a, b) for q in J]); ch.mix(smooth(11.20, 11.19, z), RADOME, .9); ch.mix(smooth(13.06, 13.07, z), RADOME, .9); gap(ch, [ring(11.195, a, b), ring(13.065, a, b)], .0046, .30)
    for u, v in ((12.300, 12.395), (12.490, 12.620)): ch.mix(ch.poly([closed(F((u, .030), (v, .030), (v, .100), (u, .100)))]), rgb('dcdcb4'), .92)
    for u, v in ((11.45, .165), (12.96, .165)): im = trefoil(); p = ch.px((u, v)); n = int(.075 * ch.s); q = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA); i, j = int(p[1] - n / 2), int(p[0] - n / 2); w = ch.col[i:i + n, j:j + n]; w += (q[..., :3] / np.maximum(q[..., 3:], 1e-4) - w) * q[..., 3:] * .85
    dot(ch, [(11.75, .12), (12.85, -.10)], .010); wear(ch, [], .8)


# ---------------------------------------------------------------- small parts
def plate(ch):
    """the intake's upper lip, seen from above, and the wall behind the slot above it"""
    x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = GREY; detail(ch, [F((4.60, 0), (4.60, .70))], [F((4.32, .0), (4.32, .70))]); q = closed(F((4.880, .695), (5.005, .695), (5.005, .775), (4.880, .775))); louvre(ch, q, [F((a, .70), (a, .77)) for a in np.arange(4.895, 5.0, .026)], w=.008); label(ch, 'NO STEP', 4.46, .36, .12, 1, INK, 0, 0, .7); wear(ch, [], 1.)
    ch.mix(smooth(.55, .1, x) * np.clip(.5 + ch.noise(.06, 4, 5) * .4, 0, 1) * .30, rgb('3c3a37'))


def pylon(ch):
    ch.col[:] = GREY; z = ch.pos[..., 2]; x = np.abs(ch.pos[..., 0]); a, b = ch.lo[1], ch.hi[1]; J = (10.30, 11.05, 11.90); o = x > 4; detail(ch, [ring(q, a, b) for q in J], [np.array([(8.9, w), (12.5, w)]) for w in np.linspace(a, b, 5)[1:-1]]); ch.mix(smooth(10.125, 10.115, z) * o, rgb('a5a896'), .95); gap(ch, [ring(10.12, a, b)], .005, .5); ch.mix(ch.dots([(q, w) for q in (9.4, 9.9, 10.8, 11.5, 12.1) for w in np.linspace(a, b, 9)[1::2]], .010), BLACK, .55); wear(ch, [], 1.)


def actu(ch, holes):
    """fairings of the flaperons' actuators; the inner ones hold the flares: a row of openings along their underside"""
    ch.col[:] = GREY; z = ch.pos[..., 2]; detail(ch, [ring(q, -.3, .3) for q in ((10.42, 11.36, 12.0) if holes else (11.5, 12.1))], ())
    if holes:
        ch.mix(ch.poly([closed(F((10.50, -.062), (11.28, -.062), (11.28, .062), (10.50, .062)))]), rgb('9aa3a6'), .7); gap(ch, [closed(F((10.50, -.062), (11.28, -.062), (11.28, .062), (10.50, .062)))], .005, .6); c = [10.555 + .0965 * i for i in range(8)]; ch.mix(ch.poly([closed(F((a - .036, -.040), (a + .036, -.040), (a + .036, .040), (a - .036, .040))) for a in c]), rgb('131415'), .97)
    wear(ch, [], 1.)


def rear(ch):
    """the wall round the nozzles: bare metal, sooty"""
    x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; r = np.hypot(x - S.NOZ[0], y - S.NOZ[1]); ch.col[:] = rgb('6a655e'); ch.mul((1 + .08 * ch.noise(.30, 1, 3) + .05 * ch.noise(.012, 1, 5)).astype(np.float32)); ch.mix(np.clip(.25 + .5 * ch.noise(.16, .35, 4), 0, 1) * .45, rgb('463f39')); ch.mix(smooth(.60, .54, r) * .45, SOOT); weather(ch, 2, 0)


def ductin(ch):
    """ducts: grey behind the lips, pale further in; rows of fine holes in the roof"""
    z = ch.pos[..., 2]; v = ch.lo[1] + (np.arange(ch.cov.shape[0]) + .5 - 3.5 * coat.SS)[:, None] / ch.s; c = blend(np.broadcast_to(GREY * .97, ch.col.shape).copy(), rgb('8d9294'), smooth(5.0, 5.7, z)); ch.col[:] = blend(c, rgb('17181a'), smooth(6.2, 8.6, z)); detail(ch, [ring(q, -1, 9) for q in (5.37, 6.1, 6.9)], (), [np.zeros((2, 2))])
    q = [closed(F((a, b), (a + .165, b), (a + .165, b + .185), (a, b + .185))) for a in (4.385, 4.580) for b in (.055, .270, .485)]; ch.mix(ch.poly(q), rgb('1d1f21'), .93); ch.mix(ch.dots([(a, b) for a in np.arange(4.40, 4.74, .024) for b in np.arange(.065, .67, .024)], .0045) * (ch.poly(q) > 0), rgb('626a6e'), .8)
    ch.mix(ch.lines([np.array([(w, 0), (w, .76)]) for w in (4.935, 5.030)], .012), rgb('c2c8c9'), .8); ch.mix(ch.lines([np.array([(4.982, 0), (4.982, .76)])], .060), rgb('232527'), .85); weather(ch, 1.5, 2); ch.mix(np.clip(ch.noise(.10, 3, 4), 0, 1) * .18, rgb('4d4a44'))


def fan(ch):
    p = ch.pos; u, v = np.abs(p[..., 0]) - A.FAN[0], p[..., 1] - A.FAN[1]; r, t = np.hypot(u, v), np.arctan2(v, u); ch.col[:] = rgb('17181a'); m = smooth(.085, .11, r) * smooth(.345, .335, r); b = .5 + .5 * np.sin(t * 26 + r * 11); ch.mix(m * b, rgb('6d7072'), .75); ch.mix((np.abs(np.sin(t * 7.5)) < .10) * m, rgb('8d9092'), .5); ch.mix(smooth(.09, .08, r), rgb('8b8e90'), .8)


def panel(ch):
    """instrument panel: three equal colour screens side by side, a small one below the head-up display, keys at the upper left"""
    ch.col[:] = rgb('26282a'); R = lambda x0, x1, y0, y1: np.array(rect(x0, x1, y0, y1)); G_, C, Y_, M = rgb('4fd07a'), rgb('55b7d8'), rgb('d9c25a'), rgb('c05bb8'); g = np.random.default_rng(9); ln = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a); circ = lambda r, o: np.array([(o[0] + r * np.cos(t), o[1] + r * np.sin(t)) for t in np.linspace(0, 6.3, 40)])
    def screen(x0, x1, y0, y1, bg='0a1119', keys=True):
        ch.mix(ch.poly([R(x0 - .022, x1 + .022, y0 - .020, y1 + .020)[:4]]), rgb('111214')); ch.mix(ch.poly([R(x0, x1, y0, y1)[:4]]), rgb(bg))
        if keys: ch.mix(ch.poly([R(x - .006, x + .006, y - .004, y + .004)[:4] for x in np.linspace(x0 + .010, x1 - .010, 6) for y in (y0 - .0105, y1 + .0105)] + [R(x - .004, x + .004, y - .006, y + .006)[:4] for y in np.linspace(y0 + .012, y1 - .012, 6) for x in (x0 - .012, x1 + .012)]), rgb('7f8487'), .9)
    W, y0, y1 = .150, .070, .225; L_, M_, R_ = -.290, -.075, .140
    for a, bg in ((L_, '0b1420'), (M_, '0d2138'), (R_, '0a1119')): screen(a, a + W, y0, y1, bg)
    a = L_ + W / 2; o = (a, y0 + .050); ln([circ(r, o) for r in (.022, .044, .066)], .0016, C, .75); ln([np.array([o, (a - .050, y1 - .012)]), np.array([o, (a + .050, y1 - .012)])], .0016, C, .6); ln([np.array([(a - .010, o[1] - .012), (a, o[1] + .008), (a + .010, o[1] - .012)])], .003, WHITE); ch.mix(ch.dots([(a - .034, y0 + .115), (a + .026, y0 + .128)], .0050), rgb('e05444')); ch.mix(ch.dots([(a - .050, y0 + .040), (a + .046, y0 + .062)], .0050), G_)
    a = M_; ch.mix(ch.poly([np.array([(a, y1 - .045), (a + .04, y1 - .058), (a + .08, y1 - .036), (a + W, y1 - .050), (a + W, y1), (a, y1)])]), rgb('3b5a38'), .8); ch.mix(ch.poly([np.array([(a + .09, y0), (a + .11, y0 + .03), (a + W, y0 + .04), (a + W, y0)])]), rgb('5c5a36'), .8); o = (a + W / 2, y0 + .055); ln([circ(r, o) for r in (.030, .060)], .0016, C, .7); ln([np.array([o, (o[0] + .02, o[1] + .035), (o[0] + .045, o[1] + .055), (o[0] + .062, o[1] + .090)])], .0024, M); ln([np.array([(o[0] - .009, o[1] - .010), (o[0], o[1] + .010), (o[0] + .009, o[1] - .010)])], .003, WHITE)
    a = R_; ln([circ(.021, (a + .036, y0 + .112)), circ(.021, (a + .036, y0 + .052)), circ(.021, (a + .104, y0 + .112)), circ(.021, (a + .104, y0 + .052))], .0022, C, .85); ln([np.array([(a + u, y0 + v), (a + u + .012, y0 + v + .014)]) for u, v in ((.036, .112), (.036, .052), (.104, .112), (.104, .052))], .003, WHITE); ln([np.array([(a + .012, y0 + .014 + .008 * k), (a + .012 + .070 * g.uniform(.4, 1), y0 + .014 + .008 * k)]) for k in range(2)], .0034, G_, .85)
    screen(-.060, .060, .276, .316, '0b1a12', False); ln([np.array([(-.050, .286 + .010 * k), (-.050 + .09 * g.uniform(.4, 1), .286 + .010 * k)]) for k in range(3)], .0034, G_, .85)
    ch.mix(ch.poly([R(x - .0085, x + .0085, y - .006, y + .006)[:4] for x in np.linspace(-.270, -.130, 6) for y in (.268, .286, .304)]), rgb('8b8f91'), .85); ch.mix(ch.poly([R(x - .012, x + .012, y - .007, y + .007)[:4] for x in np.linspace(.130, .270, 5) for y in (.276, .298)]), rgb('5a5e61'), .9); ch.mix(ch.dots([(-.345, .15), (.345, .15)], .016), rgb('0c0c0d')); ch.mix(ch.dots([(-.345, .205), (.345, .205)], .0075), rgb('b03328')); ch.mix(ch.poly([R(-.20, .20, .018, .032)[:4]]), rgb('3a3d40'))


COLOURS = dict(black='17181a', cockpit='4a5256', console='26282b', seat='2a2b2d', cushion='3d4239', suit='4f5742', glove='8a8468', helmet='a9adad', visor='14120f', mask='1f2022', metal='8b8d8e', light_l='c01818', light_r='14a048', light_w='e6e4d4', dark='303438', rail='7c878d', white='c9cecd', probe='8a949a', yellow='c29a22', harness='596048', boot='1b1a19',
               skin='818e95', frame='818e95', belly='7e8b92', lens='141d29', red='a01c1c', pod='818e95', tip='6d7275', rubber='1c1d1e', steel='837d74', bronze='6d5a3c', ochre='a5874a', strap='2c5c54', burnt='5d5044', screen='0d2a24', hud='20303a')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n in ('front', 'top', 'low', 'fin'): globals()[n](ch, side)
    elif n in ('pod', 'scoop', 'plate', 'pylon', 'rear', 'ductin', 'fan'): globals()[n](ch)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('canardU', 'canardL'): canard(ch, n[-1] == 'U')
    elif n in ('actu', 'actuo'): actu(ch, n == 'actu')
    elif n == 'panelF': panel(ch)
    elif n == 'sw': swatches(ch)
    elif n == 'dark': ch.col[:] = rgb('2b2f32')
    else: ch.col[:] = GREY


coat.setup(atlas={'body': ('front', 'low', 'plate', 'rear', 'panelF', 'sw', 'dark', 'skin', 'actu'), 'back': ('top', 'fin', 'scoop', 'pod', 'ductin', 'fan'), 'wing': None}, dens=dict(ductin=.30, fan=.6, sw=1.6, panelF=2.2, pylon=.8, dark=.2, skin=.4, rear=.6, wingL=.9), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS, gaps=GAPS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'typhoon_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
