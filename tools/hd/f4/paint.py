"""F-4E: the paint work (tools: kit/coat.py). Southeast Asia camouflage of the US Air Force, 1965-73: dark tan (FS 30219), medium green (34102) and dark green
(34079) in large soft-edged areas over a light grey underside (36622). The areas, the shark's mouth and the letters follow photographs of the F-4Es of Korat in
Thailand, about 1970; the pattern of the right side is that of the technical order. All badges and stencils are drawn for this game."""
import os, hashlib
import numpy as np, cv2
import shape as S, airframe as A
from shape import smooth, lerp, _t, ZD, ZN, ZE, XF
from kit import geom, coat
from kit.geom import at
from kit.coat import BLACK, WHITE, T8, View, blend, bmap, decal, detail, gap, path, picture, rect, rgb, ring, rivet_rows, spline, streaks, swatches, text, weather

TAN, MED, DARK, UNDER = rgb('8d6f55'), rgb('596446'), rgb('3a4638'), rgb('b9bab1')
INK, PAPER, RED, STEEL, SOOT = rgb('16171a'), rgb('dcdbd3'), rgb('9c1f1c'), rgb('8a8377'), rgb('1b1917')
RADOME, INSIDE = rgb('1c1d1f'), rgb('c6c8c1')
# Measured on photographs of the war: the joints under the paint are next to invisible (0-3 % darker than the paint beside them), the gap of the rudder is 22 %, and the bare metal
# round the engines shows its rows of screws. They are set fainter than that on purpose (see kit/coat.py). JOINTS: see coat.detail, GAPS: see coat.gap, METAL: the same as JOINTS for the
# bare sheets, BOLTS, SCREWS: rows of screws in paint and in bare metal, PRINT: stencils
JOINTS, GAPS, METAL, BOLTS, SCREWS, PRINT = .17, .30, .32, .20, .38, .8

# ---------------------------------------------------------------- places on the charts
CH = None                     # the chart that is being painted


def feat(z):
    r = round(float(z) / .02) * .02
    for e in (S.ZWS, S.ZG0, ZD, S.ZG1, S.ZCR, ZN): r = min(r, e - .004) if z <= e else max(r, e + .004)
    return bmap(np.clip(r, .004, 18.40))[2]


def find(z, ax, q, a, b):
    """Chart.find between two columns of pixels"""
    c = (z - CH.lo[0]) * CH.s; i = np.floor(c - .5) + .5; u, v = [CH.find(CH.lo[0] + k / CH.s, ax, q, a, b) for k in (i, i + 1)]; return u + (v - u) * (c - i) if abs(u - v) < .1 else (u if c - i < .5 else v)


def v_side(z, y):
    """side of nose and cockpit at the height y"""
    f = feat(z)
    if z > ZD: return find(z, 1, y, A.V0, A.V0 + f['H'] - f['G'])
    P, s, _ = bmap(round(float(np.clip(z, .004, ZD - .004)) / .02) * .02); e = float(np.interp(f['E'], s, P[:, 1])); return find(z, 1, y, 0., f['E'] - f['G']) if y >= e else find(z, 1, y, 0., f['E'] - (f['V'] if z > 4 else f['B']))
def v_nose(z, x): f = feat(z); return find(z, 0, x, f['E'] - f['G'], 0.)                 # from above
def v_low(z, x): f = feat(z); return find(z, 0, x, f['E'] - f['B'], 0.)                   # from below
def v_top(z, x): return find(z, 0, x, 0., feat(z)['H'] * 1.02)                            # spine, from above
def v_topy(z, y): return find(z, 1, y, 0., feat(z)['H'] * 1.02)                           # spine, from the side
def v_duct(z, y): f = feat(max(z, ZD + .004)); return find(z, 1, y, f['L'] - f['P'], f['L'] - f['N']) if z <= ZN else find(z, 1, y, f['L'] - f['H'], 0.)
def v_roof(z, x): f = feat(max(z, ZD + .004)); return find(z, 0, x, f['L'] - f['H'], f['L'] - f['P'] - .45)          # shoulder of the duct, from above
def v_bel(z, x): return find(z, 0, x, 0., CH.hi[1])
def v_pod(z, y): return find(z, 1, y, 0., CH.hi[1])
def over(fn, d): return lambda z, x: fn(z, x) + (d if x == 0 else 0)          # what reaches the centre line goes on beyond it, so that no seam shows
v_nose0, v_low0, v_top0, v_bel0 = over(v_nose, .05), over(v_low, -.05), over(v_top, -.05), over(v_bel, -.05)


def closed(P): P = np.asarray(P, float); return np.concatenate([P, P[:1]])
def F(*q): return np.array(q, float)
def u_of(ch): return ((np.arange(ch.cov.shape[1]) + .5 - 3.5 * coat.SS) / ch.s + ch.lo[0])
def v_of(ch): return ((np.arange(ch.cov.shape[0]) + .5 - 3.5 * coat.SS) / ch.s + ch.lo[1])[:, None]


# ---------------------------------------------------------------- the camouflage. On the body the areas are given as seen from the side (z, y) with y = UP for the top line; they are laid out along the surface: (z, distance from the top line)
UP = 9.
TAN_L = [[(8.72, UP), (8.62, 1.70), (8.40, 1.58), (8.28, 1.44), (8.45, 1.33), (8.90, 1.262), (9.55, 1.22), (9.95, 1.02), (10.12, .75), (10.18, .45), (10.10, .12), (10.12, -.16), (7.96, -.16), (7.90, .20), (7.76, .48), (7.86, .76), (7.52, .95), (7.10, 1.03), (6.62, 1.10), (6.22, 1.05), (5.92, 1.10), (5.55, 1.05), (5.35, 1.12), (5.20, 1.22), (5.16, 1.5), (5.16, UP)],
         [(12.02, .36), (12.30, .50), (12.60, .47), (12.84, .25), (12.80, -.22), (11.92, -.22), (11.88, .10)], [(13.24, UP), (13.32, 1.70), (13.60, 1.60), (14.30, 1.55), (15.20, 1.56), (16.05, 1.50), (16.50, 1.58), (16.70, UP)]]
MED_L = [[(1.0, UP), (3.02, UP), (2.78, .81), (2.45, .69), (2.20, .56), (2.00, .42), (1.72, .29), (1.45, .24), (1.0, .22)], [(10.45, UP), (10.55, 1.70), (10.92, 1.60), (11.55, 1.57), (12.2, 1.63), (12.8, 1.60), (13.3, 1.66), (13.5, UP)],
         [(12.55, 1.50), (12.70, 1.22), (12.80, .95), (12.98, .65), (12.96, .35), (12.84, .10), (12.92, -.35), (14.40, -.35), (14.24, .20), (14.36, .60), (14.20, .86), (14.36, 1.08), (14.12, 1.28), (13.72, 1.42), (13.10, 1.52)], [(16.6, 1.46), (17.3, 1.52), (18.0, 1.50), (18.6, 1.60), (18.6, .9), (17.5, .9), (16.9, 1.16)]]
TAN_R = [[(2.26, -.45), (2.36, -.12), (2.54, .09), (2.80, .30), (3.10, .45), (3.42, .60), (3.64, .77), (3.86, .96), (4.1, 1.08), (4.5, 1.2), (5.1, 1.40), (5.16, UP), (8.72, UP), (8.60, 1.68), (8.32, 1.55), (7.98, 1.42), (7.62, 1.30), (7.15, 1.17), (6.98, .96), (6.70, .80), (6.54, .55), (6.72, .30), (6.62, .05), (6.40, -.25), (5.5, -.45), (4.0, -.45)],
         [(13.24, UP), (13.12, 1.62), (12.86, 1.32), (12.62, 1.05), (12.74, .65), (12.52, .24), (12.42, -.35), (14.04, -.35), (14.02, .45), (14.14, .80), (14.05, 1.05), (14.22, 1.28), (14.42, 1.50), (15.1, 1.60), (15.9, 1.58), (16.70, UP)]]
MED_R = [[(1.0, UP), (3.02, UP), (3.26, .905), (3.52, .82), (3.40, .67), (3.02, .53), (2.74, .37), (2.50, .16), (2.32, -.02), (2.15, -.12), (1.85, -.18), (1.5, -.22), (1.0, -.2)], [(7.35, 1.262), (8.10, 1.268), (8.78, 1.25), (9.06, 1.03), (8.93, .74), (8.56, .52), (8.22, .29), (7.62, .22), (7.10, .35), (6.86, .62), (6.98, .92)],
         [(9.75, -.25), (9.94, .15), (10.26, .42), (10.10, .72), (9.92, .98), (10.12, 1.19), (10.52, 1.32), (10.78, 1.50), (10.58, 1.68), (10.45, UP), (13.5, UP), (13.4, 1.4), (13.1, .9), (13.1, -.25)], [(14.55, 1.45), (14.25, 1.22), (14.22, .98), (14.55, .90), (15.35, 1.0), (16.05, 1.10), (16.46, 1.30), (16.30, 1.50), (15.5, 1.56)]]
GREY = {0: -9., 2.50: -9., 2.62: -.30, 2.80: -.205, 3.2: -.180, 4.0: -.150, 4.8: -.110, 5.5: -.060, 6: -.030, 7: .0, 8: -.02, 12.8: -.06, 13.92: -.12}          # height at which the light grey of the underside begins
# from above (z, x), right side x > 0
PLAN_T = [[(6.75, -.9), (6.88, -1.45), (7.95, -2.32), (8.85, -3.02), (9.55, -3.36), (10.05, -3.12), (9.94, -2.62), (10.36, -2.22), (10.30, -1.70), (10.12, -1.32), (10.10, -.9)], [(12.25, -3.18), (12.48, -3.82), (12.26, -4.42), (12.72, -4.70), (13.32, -4.46), (13.75, -4.1), (13.9, -3.2), (13.10, -2.88)], [(11.85, -.9), (11.92, -1.35), (12.25, -1.60), (12.72, -1.52), (12.95, -1.2), (12.85, -.9)],
          [(10.55, 4.45), (11.25, 4.56), (12.05, 4.34), (12.85, 4.44), (13.38, 4.86), (13.30, 5.34), (13.42, 6.2), (12.4, 6.2), (11.1, 5.3)], [(12.30, .9), (12.42, 1.46), (12.70, 1.92), (13.12, 2.06), (13.5, 1.6), (13.4, .9)], [(17.35, -2.12), (17.80, -1.90), (18.40, -2.02), (18.6, -2.7), (17.4, -2.7)]]
PLAN_M = [[(9.65, -4.08), (10.80, -4.28), (11.42, -4.66), (12.15, -4.98), (12.85, -5.02), (13.45, -4.80), (14.1, -4.9), (14.2, -6.2), (12.0, -6.2)], [(9.62, .9), (9.88, 1.48), (9.58, 2.02), (9.78, 2.52), (10.38, 2.92), (11.10, 3.48), (11.92, 3.80), (12.70, 3.64), (13.35, 3.30), (13.55, 2.6), (13.4, .9)], [(15.4, .3), (18.6, .3), (18.6, 2.7), (15.4, 2.7)]]
FIN_LT = [[(17.12, 1.2), (17.22, 1.58), (17.52, 1.82), (17.76, 1.95), (17.94, 2.28), (18.10, 2.26), (18.26, 1.98), (18.6, 1.92), (18.6, 1.2)]]
FIN_LM = [[(14.2, 1.2), (14.35, 1.66), (14.80, 1.86), (15.30, 2.02), (15.68, 2.34), (15.95, 2.64), (16.20, 2.74), (16.40, 2.56), (16.46, 2.30), (16.78, 2.02), (17.10, 1.66), (17.2, 1.2)]]
FIN_RT = [[(14.0, 1.2), (14.35, 1.66), (15.20, 1.95), (15.86, 2.16), (16.26, 2.58), (16.88, 2.98), (17.50, 3.12), (18.7, 3.20), (18.7, 2.56), (18.06, 2.50), (17.76, 2.30), (17.42, 2.36), (17.10, 2.16), (16.90, 1.94), (16.62, 1.75), (16.40, 1.2)]]
EDGE = .016                   # softness of the sprayed edges

_maps = {}
PMD, O_, SZ = 100, np.array([-1., -1.]), (2050, 560)          # drawings laid out along the surface: pixels per metre, origin, size


def lay(z, y, nose):
    """distance from the top line at which the side of the body reaches the height y; nose: the fuselage alone, else the body with the ducts"""
    if y > 5: return -.6
    z = float(np.clip(z, .02, ZD - .004) if nose else np.clip(z, ZD + .004, 18.38)); P, s, f = bmap(round(z / .02) * .02 if abs(z - ZD) > .012 else z); i = np.flatnonzero(P[:, 1] < y); return float(s[i[0]]) if len(i) else float(s[-1]) + .3


def tables():
    """distances of the feature lines along the body"""
    if 'k' not in _maps:
        a, b, c = np.linspace(.02, ZD - .004, 150), np.linspace(ZD + .004, ZN - .004, 160), np.linspace(ZN + .004, 18.38, 110); g = lambda Z, k: np.array([bmap(z)[2][k] for z in Z]); zs = np.concatenate([b, c]); _maps['k'] = {'E': (a, g(a, 'E')), 'H': (zs, g(zs, 'H')), 'L': (zs, g(zs, 'L')), 'B': (zs, g(zs, 'B'))}
    return _maps['k']


def girth(ch):
    """for every pixel of a chart of the body: place along it, distance from the top line, whether it belongs to the nose"""
    K, u, v, n = tables(), u_of(ch), v_of(ch), ch.name.split('_')[0]; look = lambda k: np.interp(u, *K[k])[None]
    if n == 'front': nose = (u <= ZD)[None]; t = np.where(nose, look('E') - v, A.V0 + look('H') - v)
    else: nose = np.zeros((1, len(u)), bool); t = np.broadcast_to(v, ch.cov.shape) if n == 'spine' else look('L') - v
    return np.broadcast_to(u[None], ch.cov.shape), t, np.broadcast_to(nose, ch.cov.shape)


def drawn(L_, nose, key):
    if key not in _maps:
        m = np.zeros(SZ[::-1], np.uint8)
        for q in L_: q = spline([(z, lay(z, y, nose)) for z, y in q]); cv2.fillPoly(m, [np.round((q - O_) * PMD * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        _maps[key] = cv2.GaussianBlur(m, (0, 0), EDGE * PMD)
    return _maps[key]


def look_up(m, z, t): return cv2.remap(m, ((z - O_[0]) * PMD - .5).astype(np.float32), ((t - O_[1]) * PMD - .5).astype(np.float32), cv2.INTER_LINEAR).astype(np.float32) / 255


def three(ch, med, tan):
    """the three colours, each a little uneven"""
    ch.col[:] = DARK; w = ch.noise(.045, 1.2, 70) * .10; ch.mix(np.clip(med + w * med * (1 - med) * 4, 0, 1), MED); ch.mix(np.clip(tan + w * tan * (1 - tan) * 4, 0, 1), TAN)


def camo(ch, side, grey=True):
    """body"""
    z, t, nose = girth(ch); r = []
    for L_, k in ((MED_L if side == 'L' else MED_R, 'm'), (TAN_L if side == 'L' else TAN_R, 't')): a, b = (look_up(drawn(L_, n, (k, side, n)), z, t) if (nose == n).any() else 0 for n in (True, False)); r.append(np.where(nose, a, b).astype(np.float32))
    three(ch, *r)
    if grey:
        u = u_of(ch); h = geom.K(GREY); q = np.array([lay(c, float(h(np.clip(c, 0, ZN))), c <= ZD and nose.any()) if c <= ZN else 9. for c in np.linspace(u[0], u[-1], 260)]); e = np.interp(u, np.linspace(u[0], u[-1], 260), q)[None] + ch.noise(.5, 2, 75) * .008; ch.mix(smooth(e - .016, e + .016, t), UNDER)
    return z, t


def flat(ch, med, tan, ax, key):
    """wings and tail: drawings in the plan or side view"""
    if key not in _maps: v = View(ax, (6.4, -6.5) if ax == 0 else (13.0, 1.0), (12.6, 13) if ax == 0 else (6, 2.7)); _maps[key] = v, v.mask(med, EDGE) if med else None, v.mask(tan, EDGE)
    v, m, t = _maps[key]; three(ch, v.put(ch, m) if m is not None else np.zeros(ch.cov.shape, np.float32), v.put(ch, t))


# ---------------------------------------------------------------- wear, stencils
def wear(ch, joints=(), amount=1., patch=1.):
    """faded and touched-up paint, dirt along the joints, oily stains"""
    g = np.random.default_rng(coat.hash_(ch.name) + 5); f = np.ones(ch.cov.shape, np.float32); area = float(np.prod(ch.hi - ch.lo))
    for _ in range(int(area * 1.3 * patch)):
        c = ch.lo + g.random(2) * (ch.hi - ch.lo); a, b = g.uniform(.05, .26), g.uniform(.03, .12); q = np.array([c + [x * a, y * b] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + g.uniform(-.02, .02, (4, 2)); f += ch.poly([q], .010).astype(np.float32) / 255 * float(g.choice([-.08, -.05, .05, .07]))
    k = int(.07 * ch.s) * 2 + 1; e = cv2.copyMakeBorder((ch.cov > 0).astype(np.uint8) * 255, 1, 1, 1, 1, cv2.BORDER_CONSTANT); e = cv2.blur(cv2.erode(e, np.ones((k, k), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0), (k // 2 | 1, k // 2 | 1))[1:-1, 1:-1]; f = 1 + (f - 1) * (e / 255.)
    ch.mul(f + .040 * ch.noise(.26, 1.6, 72) + .020 * ch.noise(.07, 2., 73)); fade = np.clip(ch.noise(.60, 1.8, 74) * .5 + .3, 0, 1); ch.mix(fade * .07 * amount, rgb('b9b3a4'))          # sun-bleached
    if len(joints): m = cv2.GaussianBlur(ch.lines(joints, .030), (0, 0), .012 * ch.s).astype(np.float32) / 255 * np.clip(.35 + ch.noise(.2, 2, 31), 0, 1); ch.mix(m * .13 * amount, rgb('201e1b'))
    d = np.clip(ch.noise(.055, 8, 32) * .75 + ch.noise(.022, 4, 34) * .30 - .55, 0, 1.4) * np.clip(ch.noise(.85, 1.6, 33) + .25, 0, 1.2); ch.mix(np.clip(d, 0, 1) * .22 * amount, rgb('211e1a')); weather(ch, amount, .7 * amount)


def chips(ch, m, c='a9a79f', a=.55, seed=0):
    """paint worn down to the metal where the mask m says"""
    n = ch.noise(.012, 1.6, 90 + seed) * .7 + ch.noise(.045, 1.4, 91 + seed) * .6; ch.mix(np.clip(m * (n + .15) * 2.2, 0, 1) * a, rgb(c))


def label(ch, t, z, y, w, s, col=INK, axis=1, rot=0, a=.85, h=40): im, r = text(t, col, h=h); decal(ch, im, z, y, w, w / r, s, axis, rot, a * PRINT)
def bolts(ch, q, step=.05, r=.0034, a=.5, k=None): ch.mix(ch.dots(rivet_rows(q, step, .012), r * .9), BLACK, a * (k or BOLTS))
NONE = [np.zeros((2, 2))]          # no rivets along the panel lines, where rows of bolts follow
def oval(z, y, rz, ry, n=24): return np.array([(z + rz * np.cos(t), y + ry * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n + 1)])
def lum(ch): return np.clip((ch.col.mean(2) - .16) / .25, 0, 1)


def lines_(ch, maj, mnr, riv=(), holes=(), panels=()):
    """panel lines on dark paint: the joints are dark, their edges a little worn"""
    detail(ch, maj, mnr, riv, (), holes, panels, .0048); m = ch.lines(maj, .0045); hl = cv2.warpAffine(m, np.float32([[1, 0, 0], [0, 1, coat.SS * 1.2]]), m.shape[::-1]); ch.mix(np.clip(hl.astype(np.int16) - m, 0, 255).astype(np.uint8), WHITE, .10 * JOINTS)


# ---------------------------------------------------------------- pictures
def star(n=520):
    """national insignia in full colours, with the red stripe on the bars"""
    blue, white, red = T8(rgb('263248')), T8(rgb('dfded7')), T8(rgb('9a2320'))
    def dr(d, k):
        R = n * k / 4.30; cx, cy = n * k / 2, R * 1.12; e = R * .125; X = lambda q: cx + q * R
        d.ellipse([cx - R - e, cy - R - e, cx + R + e, cy + R + e], fill=blue); d.rectangle([X(-2) - e, cy - R * .31 - e, X(2) + e, cy + R * .19 + e], fill=blue)
        for s in (1, -1): a, b = sorted((X(s * .95), X(s * 2))); d.rectangle([a, cy - R * .31, b, cy + R * .19], fill=white); d.rectangle([a, cy - R * .145, b, cy + R * .025], fill=red)
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=blue); d.polygon([(cx + R * r * np.sin(t), cy - R * r * np.cos(t)) for r, t in ((.985 if i % 2 == 0 else .376, np.pi * i / 5) for i in range(10))], fill=white)
    h = int(n / 4.30 * 2.26); return picture(n, h, dr, 3), n / h


def block(t, w=.60, stroke=.20, col=PAPER, px=260):
    """letters of the tail code and the serial number: straight strokes with cut corners"""
    O = [[(.26, 0), (.74, 0), (1, .17), (1, .83), (.74, 1), (.26, 1), (0, .83), (0, .17), (.26, 0), (.74, 0)]]
    G = {'J': [[(1, 1), (1, .20), (.74, 0), (.26, 0), (0, .20), (0, .34)]], 'V': [[(-.02, 1), (.44, 0), (.56, 0), (1.02, 1)]], 'A': [[(0, 0), (0, .78), (.24, 1), (.76, 1), (1, .78), (1, 0)], [(0, .42), (1, .42)]], 'F': [[(0, 0), (0, 1), (1, 1)], [(0, .52), (.78, .52)]], '0': O, '1': [[(.5, 0), (.5, 1), (.30, .84)]],
         '3': [[(0, .84), (.22, 1), (.78, 1), (1, .84), (1, .66), (.80, .53), (.40, .53)], [(.80, .53), (1, .40), (1, .16), (.78, 0), (.22, 0), (0, .16)]], '6': [[(1, .84), (.76, 1), (.24, 1), (0, .84), (0, .16), (.24, 0), (.76, 0), (1, .16), (1, .42), (.78, .56), (0, .56)]], '7': [[(0, 1), (1, 1), (1, .84), (.42, 0)]]}
    wd = {'1': .45}; gap = stroke * 1.75; W = int(px * (sum(w * wd.get(c, 1) for c in t) + (len(t) - 1) * gap + stroke * 1.10)); H = int(px * (1 + stroke * 1.05))
    def dr(d, k):
        x = stroke * .54 * px
        for c in t:
            q = w * wd.get(c, 1)
            for l in G[c]: P = [((x + a * q * px) * k, (stroke * .52 + 1 - b) * px * k) for a, b in l]; d.line(P, fill=T8(col), width=int(stroke * px * k), joint='curve')
            x += (q + gap) * px
    return picture(W, H, dr, 3), W / H


MZ0, MZ1, MY0, MY1 = 1.20, 3.00, -.72, .02                  # the picture of the mouth: its place on the side of the nose
def mouth(n=300):
    """the shark's mouth, seen from the left; n: pixels per metre"""
    up = spline_open([(1.330, -.262), (1.46, -.165), (1.66, -.090), (1.95, -.052), (2.25, -.070), (2.52, -.120), (2.84, -.212)]); lo = spline_open([(2.84, -.212), (2.66, -.330), (2.44, -.445), (2.20, -.535), (1.95, -.590), (1.66, -.625), (1.345, -.640)])
    def at_(q, v): s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); return np.array([np.interp(v * s[-1], s, q[:, k]) for k in (0, 1)])
    def row(q, m, d, flip, a0=0., a1=1.):
        """teeth along the edge q: m of them, length d in the middle"""
        T = []
        for i in range(m):
            a, b = a0 + (a1 - a0) * i / m, a0 + (a1 - a0) * (i + 1) / m; p, r, c = at_(q, a), at_(q, b), at_(q, (a + b) / 2); e = r - p; nrm = np.array([e[1], -e[0]]) / np.linalg.norm(e) * (1 if flip else -1); k = d * (.55 + .45 * np.sin(np.pi * min(max((a + b) / 2, .08), .95)) ** .7); T.append((p, c + nrm * k, r))
        return T
    def dr(d, k):
        P = lambda q: [((z - MZ0) * n * k, (MY1 - y) * n * k) for z, y in q]; body_ = np.concatenate([up, lo]); w = lambda m: int(m * n * k)
        d.line(P(np.concatenate([body_, body_[:2]])), fill=T8(INK), width=w(.040), joint='curve'); d.polygon(P(body_), fill=T8(rgb('701a18')))
        d.polygon(P(spline_open([(1.36, -.44), (1.60, -.335), (1.95, -.285), (2.28, -.270), (2.55, -.250), (2.36, -.350), (2.05, -.430), (1.70, -.500), (1.36, -.53)])), fill=T8(rgb('9b2d28')))          # tongue
        for T in (row(up, 13, .112, True, .015, .985), row(lo, 14, .098, True, .03, .97)):
            for t in T: d.polygon(P(t), fill=T8(PAPER)); d.line(P(t), fill=T8(INK), width=w(.010), joint='curve')
        d.line(P(up), fill=T8(PAPER), width=w(.026), joint='curve'); d.line(P(lo), fill=T8(PAPER), width=w(.022), joint='curve')
    return picture(int((MZ1 - MZ0) * n), int((MY1 - MY0) * n), dr, 3)


def spline_open(P, n=16):
    P = np.asarray(P, float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=i == len(Q) - 3): out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out)


def eye(n=300):
    def dr(d, k):
        q = n * k / 100; P = lambda *p: [(x * q, y * q) for x, y in p]; o = spline([(2, 30), (24, 14), (56, 6), (84, 10), (98, 22), (80, 36), (48, 44), (20, 42)]) * q; d.polygon([tuple(p) for p in o], fill=T8(PAPER)); d.line([tuple(p) for p in o] + [tuple(o[0])], fill=T8(INK), width=int(3.4 * q), joint='curve'); d.ellipse([34 * q, 10 * q, 62 * q, 38 * q], fill=T8(rgb('a3231d'))); d.ellipse([40 * q, 15 * q, 57 * q, 33 * q], fill=T8(INK))
    return picture(n, n // 2, dr, 3)


def warning(n=200):
    """round red sign beside the cockpit"""
    def dr(d, k): q = n * k / 100; d.ellipse([3 * q, 3 * q, 97 * q, 97 * q], outline=T8(rgb('b0302a')), width=int(9 * q)); [d.line([(a * q, 32 * q), (b * q, 68 * q)], fill=T8(rgb('b0302a')), width=int(7 * q)) for a, b in ((34, 66), (66, 34))]; d.line([(24 * q, 50 * q), (76 * q, 50 * q)], fill=T8(rgb('b0302a')), width=int(6 * q))
    return picture(n, n, dr, 3)


def seat_mark(n=220):
    """red triangle with a white edge: ejection seat"""
    def dr(d, k): q = n * k / 100; d.polygon([(2 * q, 4 * q), (98 * q, 4 * q), (50 * q, 92 * q)], fill=T8(PAPER)); d.polygon([(12 * q, 10 * q), (88 * q, 10 * q), (50 * q, 78 * q)], fill=T8(rgb('b2261f'))); d.line([(34 * q, 26 * q), (66 * q, 26 * q)], fill=T8(PAPER), width=int(5 * q)); d.line([(40 * q, 38 * q), (60 * q, 38 * q)], fill=T8(PAPER), width=int(5 * q))
    return picture(n, n, dr, 3)


def rescue(s, n=300):
    """yellow arrow with black letters, pointing aft on both sides"""
    def dr(d, k): q = n * k / 100; X = lambda x: (x if s > 0 else 100 - x) * q; P = [(X(x), y * q) for x, y in ((2, 6), (76, 6), (98, 20), (76, 34), (2, 34), (2, 6))]; d.polygon(P, fill=T8(rgb('d0a02c'))); d.line(P, fill=T8(INK), width=int(1.6 * q)); d.text(((8 if s > 0 else 24) * q, 11 * q), 'RESCUE', font=coat.font('sans', int(16 * q)), fill=T8(INK))
    return picture(n, int(n * .4), dr, 3)


def put(ch, im, z, y, h, s, a=.95, facing=.3, rot=0): im, r = im; decal(ch, im, z, y, h * r, h, s, 1, rot, a, facing)
def teeth(ch, s): decal(ch, mouth()[:, ::s], (MZ0 + MZ1) / 2, (MY0 + MY1) / 2, MZ1 - MZ0, MY1 - MY0, s, a=1., facing=.10)


# ---------------------------------------------------------------- nose and cockpit
def front(ch, side):
    s = 1 if side == 'L' else -1; z, t = camo(ch, side); y = ch.pos[..., 1]; P = lambda *p: path(v_side, p); B = lambda *p: path(v_low0, p); vert = lambda q, a, b: P((q, a), (q, b)); rad = 1.360 + np.clip((.59 - y) / .92, 0, 1) * .070; ch.mix(smooth(rad + .003, rad - .003, z), RADOME)
    top = lambda a, b, x: np.array([(q, v_nose(q, x)) for q in np.arange(a, b, .06)]); sill = np.concatenate([P((4.27, .965), (5.255, 1.180)), P((5.255, 1.180), (5.30, 1.30))]); sill2 = P((5.70, 1.285), (6.70, 1.478), (6.72, 1.530), (6.97, 1.580)); hump = np.array([(q, v_side(q, w)) for q, w in ((6.93, 1.80), (6.93, 1.70), (6.925, 1.62), (6.97, 1.580))])
    nd = P((1.50, .18), (1.50, .46), (2.34, .52), (2.34, .18), (1.50, .18)); av = P((3.30, -.08), (3.30, .40), (4.54, .52), (4.54, -.06), (3.30, -.08)); scp = P((2.68, .22), (2.68, .52), (3.22, .56), (3.22, .25), (2.68, .22)); step = P((4.02, .56), (4.02, .84), (4.30, .88), (4.30, .60), (4.02, .56)); gear = [B((3.85, .0), (3.85, .21), (5.65, .21), (5.65, .0)), B((4.62, .0), (4.62, .21))]
    maj = [np.array([(1.360 + np.clip((.59 - w) / .92, 0, 1) * .070, v_side(1.40, w)) for w in np.linspace(.56, -.28, 9)]), top(1.40, 3.04, .20), P((1.42, .10), (2.55, .13), (3.28, .16)), vert(2.52, .70, -.20), vert(3.24, .84, -.18), P((3.24, .66), (4.10, .94)), sill, sill2, hump, av, vert(4.62, .98, -.14), vert(5.12, 1.10, .1)]
    mnr = [nd, scp, vert(2.95, .54, .24), step, vert(1.92, .46, .18), P((3.30, .18), (4.54, .24)), vert(3.72, .44, -.08), vert(4.13, .48, -.07), vert(1.96, -.02, -.24), P((1.45, -.16), (2.50, -.14)), P((2.0, .10), (2.0, -.02), (2.40, -.01)), vert(3.05, .10, -.16), P((4.62, .62), (5.6, .78)), P((4.66, .25), (5.5, .30)), vert(5.6, .9, 0), P((6.1, 1.42), (6.1, 1.26)), P((6.45, 1.50), (6.45, 1.28))]; holes = [(q, v_side(q, w)) for q, w in ((1.62, .06), (2.10, .28), (2.44, .02), (3.12, .36), (3.95, .30), (4.42, .0), (4.72, .84), (3.45, -.02))]
    lines_(ch, maj, mnr + gear[1:], [*maj[1:6], nd, av, scp, step], holes, [nd, av, scp, step, P((3.72, -.06), (3.72, .44), (4.13, .48), (4.13, -.05)), P((2.54, -.12), (2.54, .10), (3.22, .13), (3.22, -.12))]); gap(ch, [maj[0]], .008, .44); gap(ch, [gear[0]], .006, .36); ch.mix(ch.dots(rivet_rows([maj[0] + [.022, 0]], .045, .0), .0042), rgb('8b8d88'), .32)
    f = lambda q: feat(q); gl = np.array([(q, f(q)['E'] - f(q)['G'] if q <= ZD else A.V0 + f(q)['H'] - f(q)['G']) for q in np.arange(3.24, 6.60, .03)]); ch.mix(ch.lines([gl + [0, -.010]], .024), rgb('191a1b'), .74)          # seal along the glass
    # shark's mouth and eye, then what the squadron painted beside the cockpit
    teeth(ch, s); decal(ch, eye()[:, ::s], 1.80, .440, .31, .155, s, a=1., rot=-14 * s)
    im = warning(); decal(ch, im, 3.98, .905, .150, .150, s, a=.9); decal(ch, im, 5.60, 1.205, .125, .125, s, a=.9); im = seat_mark(); [decal(ch, im, a, b, .120, .120, s, a=.95) for a, b in ((4.60, .975), (6.12, 1.300))]; decal(ch, rescue(s), 3.62, .700, .30, .12, s, a=.95, rot=-8 * s)
    for u, a, b, w in (('DANGER  EJECTION SEAT', 4.86, 1.040, .24), ('CANOPY JETTISON', 4.36, .905, .17), ('EXTERNAL ELECTRICAL POWER', 2.10, .125, .30), ('NO STEP', 5.05, .97, .11), ('LOX', 3.52, .52, .06), ('GROUND HERE', 4.36, .10, .13), ('PRESS TO OPEN', 2.95, .575, .14), ('NO PUSH', 1.14, .30, .13), ('AMMO  20 MM', 2.32, -.065, .15), ('HYD FLUID', 4.78, .44, .12), ('AIR INTAKE  KEEP CLEAR', 2.92, .195, .24)): label(ch, u, a, b, w, s, PAPER, a=.72)
    for a, b, w, h in ((3.50, .295, .30, .050), (3.86, .345, .12, .055), (4.12, .350, .20, .045)): ch.mix(ch.poly([P((a, b - h / 2), (a, b + h / 2), (a + w, b + h / 2 + w * .06), (a + w, b - h / 2 + w * .06), (a, b - h / 2))]), rgb('a9a28c'), .62); ch.mix(ch.lines([P((a + .02, b + k * h * .25 + .003), (a + w - .02, b + k * h * .25 + w * .055)) for k in (-1, 1)], .005), INK, .7)          # data blocks
    ch.mix(ch.dots([(q, v_side(q, w)) for q, w in ((2.42, .10), (3.46, .30), (1.70, .02))], .060), BLACK, .16); wear(ch, maj); streaks(ch, 3.25, .5); streaks(ch, 2.70, .4); streaks(ch, 6.94, .5)
    m = smooth(.10, -.10, y) * smooth(2.3, 3.2, z) * np.clip(.10 + ch.noise(.07, 10, 79) * .6, 0, 1); ch.mix(m * .45, rgb('1f1c19')); ch.mix(np.exp(-((y + .22) / .16) ** 2) * smooth(.5, 1.2, z) * smooth(5.0, 2.2, z) * np.clip(.25 + ch.noise(.05, 9, 78) * .5, 0, 1) * .40, SOOT)          # smoke of the gun
    n = smooth(1.36, 1.30, z); ch.mix(n * np.clip(ch.noise(.25, 1.6, 81), 0, 1) * .10, rgb('6b6a66')); chips(ch, smooth(.10, .02, z) * 1.2, '8f8c86', .6); chips(ch, smooth(.022, .0, np.abs(z - rad - .012)) * .45, 'a9a79f', .28, 2)


# ---------------------------------------------------------------- spine
def spine(ch, side):
    s = 1 if side == 'L' else -1; camo(ch, side, False); x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], u_of(ch)[None]; T = lambda *p: path(v_top0, p); Y = lambda *p: path(v_topy, p); poly = lambda *p: path(v_top0, closed(p)); cross = lambda q, a=.0: np.array([(q, -.05 if a == 0 else a), (q, feat(q)['H'] + .03)])
    maj = [cross(q) for q in (8.02, 9.14, 10.28, 11.42, 12.56, 13.42, 14.62, 15.56, 16.42, 17.22, 17.86)] + [T((7.60, .36), (13.42, .36)), Y((13.42, 1.42), (14.6, 1.42), (16.4, 1.46))]; edge = [T((7.60, .33), (13.42, .33))]; rec = poly((8.52, .0), (8.52, .175), (9.02, .175), (9.02, .0)); mnr = [T((9.05, .18), (9.13, .18)), *[cross(q, .36) for q in (8.6, 9.7, 10.85, 12.0, 13.0)], Y((7.7, 1.45), (13.4, 1.44)), poly((11.62, .08), (11.62, .27), (11.96, .27), (11.96, .08)), poly((10.02, .10), (10.02, .26), (10.22, .26), (10.22, .10)), Y((15.6, 1.58), (16.4, 1.56)), Y((16.45, 1.50), (17.8, 1.42))]
    pan = [T((a + .02, .02), (a + .02, .34), (b - .02, .34), (b - .02, .02)) for a, b in ((8.02, 9.14), (9.14, 10.28), (10.28, 11.42), (11.42, 12.56), (12.56, 13.42))]; lines_(ch, maj, mnr, [*maj[:7], maj[-2], *edge], [(q, v_top(q, w)) for q, w in ((8.3, .25), (9.9, .22), (11.1, .15), (12.3, .28), (7.8, .5), (13.2, .2))], pan); bolts(ch, [q + [d, 0] for q in maj[:6] for d in (-.028, .028)], .034, .0036, .5); bolts(ch, edge, .040, .0034, .5)
    ch.mix(ch.poly([rec]), DARK, .5); gap(ch, [rec], .010, .54); ch.mix(ch.lines([rec + np.where(rec[:, :1] < 8.7, -1, 1) * [.022, 0]], .010), PAPER, .55); ch.mix(ch.dots([(8.90, 0.)], .055), rgb('17181a'), .9); ch.mix(ch.lines([T((8.56, .10), (8.86, .035))], .012), PAPER, .5); label(ch, 'AIR REFUELING RECEPTACLE', 8.77, -s * .235, .42, 1, PAPER, 0, 0, .6)
    ch.mix(ch.lines([np.array([(11.68 + max(q, 0) ** 1.3 * .10, q) for q in np.linspace(-.05, 1.02, 24)])], .034), rgb('a02a22'), .88)          # plane of the turbine discs
    for q, w, l in ((8.40, .44, .18), (10.6, .44, .18), (12.2, .44, .18)): label(ch, 'NO STEP', q, -s * w, l, 1, PAPER, 0, 0, .55)
    for q, w, u in ((9.42, 1.60, 'FUEL CELL 2'), (10.86, 1.60, 'FUEL CELL 4'), (12.94, 1.50, 'JP-4')): label(ch, u, q, w, .15, s, PAPER, a=.55)
    f = np.maximum(A.fin_le(1.765) - z, 0); ch.mix(smooth(.17, .10, x) * smooth(13.35, 13.55, z) * .35, SOOT); wear(ch, maj); streaks(ch, np.where(x < .3, 9.03, 99), .7); streaks(ch, np.where(x < .3, 11.98, 99), .5); m = smooth(1.40, 1.28, y) * np.clip(.2 + ch.noise(.09, 7, 79) * .6, 0, 1) * (z < 13.9); ch.mix(m * .34, rgb('1e1b18'))          # dirt in the corner beside the ducts
    ch.mix(smooth(17.95, 18.25, z) * np.clip(.3 + ch.noise(.05, 3, 80) * .5, 0, 1) * .4, SOOT)


# ---------------------------------------------------------------- side: air ducts, engine bays, tail cone; bare metal where the exhaust passes
def bare(ch, a, seed=0):
    """unpainted heat-resistant sheets: grey-brown with straw-coloured and blue stains; a: 0 painted, 1 bare"""
    n1, n2, n3 = ch.noise(.24, 1.3, 52 + seed), ch.noise(.02, 9, 51 + seed), ch.noise(.06, 7, 53 + seed); c = np.broadcast_to(STEEL, ch.col.shape).copy(); c = blend(c, rgb('968a75'), np.clip(n1 * .5 + .1, 0, 1) * .45); c = blend(c, rgb('77757a'), np.clip(-n1 * .6, 0, 1) * .45); c *= (1 + .035 * n2 + .03 * n1)[..., None].astype(np.float32); ch.col[:] = blend(ch.col, c, a); ch.mix(np.clip(n3 - .45, 0, 1) * a * .28, rgb('2e2925'))


def side_(ch, side):
    s = 1 if side == 'L' else -1; z, t = camo(ch, side); x, y = np.abs(ch.pos[..., 0]), ch.pos[..., 1]; D = lambda *p: path(v_duct, p); R = lambda *p: path(v_roof, p); up = lambda q: lay(q, 1.262 if q < 12.6 else float(_t['dt'](q)) - .01, False); K = tables(); lv = lambda q: np.interp(q, *K['L'])
    def hoop(q, a, b): return np.array([(q, lv(q) - np.interp(q, *K['H']) + .02 if a > 5 else v_duct(q, a)), *[(q, v_duct(q, c)) for c in np.linspace(min(a, 1.10), b, 8)]])          # line round the duct from the spine down to the height b
    maj = [hoop(q, 9, b) for q, b in ((6.62, -.06), (7.62, .10), (8.90, .10), (10.12, .05), (11.30, .05), (12.62, .0), (13.34, -.18))] + [D((6.04, .74), (13.30, .74)), D((12.95, .22), (13.88, .22)), D((6.04, .26), (6.96, .24))]
    dr_ = D((9.73, .84), (9.73, 1.05), (10.45, 1.05), (10.45, .84), (9.73, .84)); mnr = [dr_, D((6.70, .30), (6.70, .62), (7.28, .62), (7.28, .30), (6.70, .30)), D((7.72, .34), (7.72, .66), (8.42, .66), (8.42, .34), (7.72, .34)), D((11.42, .82), (11.42, 1.04), (12.0, 1.04), (12.0, .82), (11.42, .82)), hoop(8.26, 9, .74), hoop(9.5, 9, .74), hoop(11.9, 9, .74), hoop(12.98, 9, -.12), D((10.30, .30), (12.55, .28)), D((8.95, .42), (10.08, .42)), hoop(7.12, .74, .02), D((13.38, .55), (13.88, .52))]
    cone = [np.array([(q, v_duct(q, w)) for w in np.linspace(1.36, b, 9)]) for q, b in ((14.62, .92), (15.56, 1.0), (16.42, 1.02), (17.22, 1.06), (17.86, 1.16))]; crease = np.array([(q, v_duct(q, float(np.interp(q, [14.3, 15.4, 16.2, 17.2, 18.2], [1.02, 1.14, 1.27, 1.32, 1.33])))) for q in np.arange(14.3, 18.2, .1)]); maj += cone[:4]; mnr += [cone[4], crease]
    lines_(ch, maj, mnr, [*maj[:10], *cone, dr_], [(q, v_duct(q, w)) for q, w in ((6.4, .5), (7.4, .9), (8.6, .5), (9.2, .95), (10.9, .52), (11.6, .45), (12.4, .92), (13.1, .6), (13.6, .9), (15.0, 1.15))], [dr_, *mnr[1:4], D((8.94, .44), (8.94, .72), (10.08, .72), (10.08, .44)), D((10.16, .32), (10.16, .72), (11.26, .72), (11.26, .32)), D((12.66, .24), (12.66, .72), (13.30, .72), (13.30, .24))]); bolts(ch, [q + [d, 0] for q in (maj[4], maj[5], maj[6]) for d in (-.026, .026)], .036, .0036, .5)
    # tail cone below: bare metal with many screws, painted above
    e = lv(z[0])[None] - t; lim = np.interp(z[0], [ZN, 14.2, 14.8, 15.6, 16.4, 17.3, 18.0, 18.42], [.10, .11, .13, .16, .20, .26, .20, .16])[None] + .012 * ch.noise(.4, 1.5, 55); a = smooth(ZN + .002, ZN + .012, z) * smooth(lim + .006, lim - .006, e); a = np.maximum(a, smooth(13.70, 13.712, z) * (z <= ZN) * smooth(1.12, 1.10, y)); bare(ch, a); bolts(ch, [np.array([(q, np.interp(q, [ZN, 14.2, 14.8, 15.6, 16.4, 17.3, 18.0], [.10, .11, .13, .16, .20, .26, .20]) - .02) for q in np.arange(13.96, 18.0, .1)]), *[c[-5:] for c in cone]], .034, .0040, .6, SCREWS); gap(ch, [np.array([(13.706, v_duct(13.706, w)) for w in np.linspace(1.10, -.2, 14)])], .006, .44)
    q = [D((a, .775), (a + .035, .895)) for a in (13.970, 14.015, 14.060, 14.105)]; ch.mix(ch.lines(q, .017), rgb('0f1011'), .95)          # louvres above the nozzle
    ch.mix(ch.lines([np.concatenate([[(11.78, lv(11.78) - np.interp(11.78, *K['H']) + .04)], [(11.79 + (1.2 - w) * .10, v_duct(11.80, w)) for w in np.linspace(1.18, .84, 9)]])], .034), rgb('a02a22'), .88); label(ch, 'TURBINE DISC', 11.58, .93, .20, s, rgb('a02a22'), a=.85, rot=0)
    # intake lip, warnings, insignia
    lp = lambda w: A.lip(1.3, w); d = z - lp(y); ch.mix(smooth(.030, .024, d) * smooth(-.006, .0, d) * (z < 6.2), rgb('a7a69e'), .70); label(ch, 'DANGER', 5.86, .62, .20, s, rgb('b0302a'), a=.9); label(ch, 'JET INTAKE', 5.87, .555, .20, s, rgb('b0302a'), a=.9)
    im, r = star(); decal(ch, im, 11.85, .55, 1.12, 1.12 / r, s, a=.97)
    for u, a, b, w in (('NO STEP', 6.35, 1.06, .16), ('FUEL DRAIN', 7.02, .18, .16), ('OIL  MIL-L-7808', 10.08, .79, .22), ('ENGINE FIRE ACCESS', 11.70, .785, .24), ('HYDRAULIC ACCESS', 8.07, .69, .22), ('CAUTION  HOT', 13.45, .62, .20), ('GROUND', 12.80, .45, .09), ('STARTER AIR', 9.12, .30, .16), ('ARRESTING HOOK', 15.9, 1.09, .22), ('DRAG CHUTE', 17.55, 1.24, .20), ('PUSH', 10.30, 1.075, .06)): label(ch, u, a, b, w, s, PAPER, a=.66)
    wear(ch, maj); streaks(ch, np.where(y < 1.1, 8.92, 99), .6); streaks(ch, np.where(y < 1.1, 10.14, 99), .6); streaks(ch, np.where(y < 1.2, 12.64, 99), .8); m = smooth(12.0, 13.9, z) * (z <= ZN) * np.clip(.15 + ch.noise(.06, 8, 79) * .6, 0, 1); ch.mix(m * .45, rgb('201c18')); ch.mix(smooth(13.4, 13.92, z) * (z <= ZN) * smooth(1.15, .6, y) * .30, rgb('2a2420'))
    ch.mix(smooth(.14, .02, e) * (z > ZN) * smooth(17.6, 16.0, z) * np.clip(.5 + ch.noise(.05, 9, 76) * .6, 0, 1) * .55, SOOT); ch.mix(np.exp(-((y - .10) / .10) ** 2) * (z > 7) * (z < 12.8) * np.clip(.3 + ch.noise(.10, 6, 77) * .5, 0, 1) * .45, rgb('1e1b18')); chips(ch, smooth(.075, .02, d) * smooth(-.006, .0, d) * (z < 6.4), 'b5b3ab', .32)


def plate(ch, side):
    """splitter plate and ramp in front of the intake; rows of small holes in the ramp draw off the boundary layer"""
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; r = []
    for L_, k in ((MED_L if side == 'L' else MED_R, 'm'), (TAN_L if side == 'L' else TAN_R, 't')): h = np.linspace(-.2, 1.2, 60); t = np.interp(y, h, [lay(6.02, q, False) for q in h]); r.append(look_up(drawn(L_, False, (k, side, False)), np.maximum(z, 4.7).astype(np.float32), t.astype(np.float32)))
    three(ch, *r); w = z - A.slant(y); hinge = np.array([(5.226 + A.slant(q), q) for q in np.linspace(-.12, .98, 12)]); edge = np.array([(4.735 + A.slant(q), q) for q in np.linspace(-.1, .9, 12)]); lines_(ch, [hinge], [edge, np.array([(5.50 + A.slant(q), q) for q in np.linspace(-.1, .98, 12)]), F((4.95, .46), (5.24, .46)), F((5.02, .10), (5.30, .10))], [hinge, edge]); gap(ch, [hinge], .009, .44)
    P = [(5.262 + .021 * i + (.0105 if j % 2 else 0) + float(A.slant(q)), q) for i in range(11) for j, q in enumerate(np.arange(-.05, .93, .021))]; ch.mix(ch.dots(P, .0046), rgb('0f1011'), .85); ch.mix(smooth(4.735, 4.725, w), rgb('a7a69e'), .7); label(ch, 'DANGER', 4.99, .74, .20, s, rgb('b0302a'), a=.9); label(ch, 'JET INTAKE', 5.00, .67, .22, s, rgb('b0302a'), a=.9); label(ch, 'NO HAND HOLD', 5.03, .93, .16, s, PAPER, a=.6)
    wear(ch, [hinge]); chips(ch, smooth(.055, .0, w - 4.71), 'b5b3ab', .35); ch.mix(smooth(5.40, 5.62, w) * .35, SOOT)


# ---------------------------------------------------------------- underside
def grime(ch, z, a=1.):
    """oil and hydraulic fluid blown aft along the belly"""
    g = np.clip(ch.noise(.085, 16, 60) * .8 + ch.noise(.030, 18, 61) * .25 - .12, 0, 1.3) * np.clip(ch.noise(.6, 2, 62) + .4, 0, 1.2); ch.mix(np.clip(g, 0, 1) * smooth(5.5, 11.5, z) * .26 * a, rgb('544a3d'))


def belly(ch):
    x, y, z = np.abs(ch.pos[..., 0]), ch.pos[..., 1], u_of(ch)[None]; ch.col[:] = UNDER; B = lambda *p: path(v_bel0, p); poly = lambda *p: path(v_bel0, closed(p)); keel = [B((9.62, .13), (13.2, .13)), B((9.62, .0), (9.62, .13))]
    maj = [B((q, .0), (q, w)) for q, w in ((7.84, .92), (9.38, .88), (10.70, .90), (12.10, .90), (12.93, 1.0), (13.34, 1.0))] + [B((6.0, .72), (7.84, .72)), *keel, B((9.40, .52), (13.34, .52))]; aux = poly((10.86, .58), (10.86, .84), (11.62, .84), (11.62, .58)); mnr = [aux, poly((12.20, .22), (12.20, .46), (12.82, .46), (12.82, .22)), poly((9.55, .20), (9.55, .46), (10.55, .46), (10.55, .20)), poly((11.0, .20), (11.0, .46), (11.9, .46), (11.9, .20)), B((8.6, .0), (8.6, .9)), poly((6.3, .78), (6.3, 1.05), (7.2, 1.05), (7.2, .78)), B((11.4, .0), (11.4, .13)), B((13.0, .3), (13.34, .3)), poly((8.0, .15), (8.0, .5), (8.5, .5), (8.5, .15))]
    detail(ch, maj, mnr, maj, (), [(q, v_bel(q, w)) for q, w in ((8.2, .7), (9.0, .4), (10.1, .7), (11.7, .7), (12.5, .66), (13.1, .7), (8.8, .15), (12.4, .08))], [aux, mnr[1], mnr[2], mnr[3], mnr[5]]); bolts(ch, [*maj[2:6], *mnr[1:4]], .04, .0034, .4); gap(ch, [aux], .008, .40)
    for q in (4.85, 6.30, 7.25): ch.mix(ch.lines([B((q, .36), (q, .30)), B((q, .64), (q, .70))], .020), rgb('17181a'), .9)          # slots for the fins of the missiles
    for q in (10.2, 11.9, 12.8): ch.mix(ch.lines([B((q, .90), (q, .84))], .020), rgb('17181a'), .9)
    for i, (sx, sy, a, b, r) in enumerate(S.SLOTS): ch.mix(smooth(r * 1.05, r * .96, np.hypot(ch.pos[..., 0].__abs__() - sx, y - sy)) * (z > a) * (z < b) * .16, rgb('5a5b56'))          # shade in the recesses
    for u, q, w, l in (('JACK POINT', 8.9, .55, .18), ('NO STEP', 10.3, .65, .15), ('CAUTION  HOT AIR', 11.24, .87, .26), ('FUEL DRAIN', 12.5, .60, .18), ('KEEP CLEAR', 13.15, .62, .2)): label(ch, u, q, w, l, -1, INK, 0); label(ch, u, q, -w, l, -1, INK, 0)
    wear(ch, maj, .9, .7); grime(ch, z); streaks(ch, 9.40, .8); streaks(ch, 11.63, .9); streaks(ch, 12.12, 1.); ch.mix(smooth(12.6, 13.9, z) * np.clip(.35 + ch.noise(.08, 6, 81) * .5, 0, 1) * .55, rgb('4a4037')); a = smooth(13.70, 13.712, z); bare(ch, a, 5)


def heat(ch):
    """hollow of the tail cone behind the nozzles, keel: bare metal, stained by the exhaust"""
    z = u_of(ch)[None]; bare(ch, np.ones(ch.cov.shape, np.float32), 9); rows = [14.30, 14.62, 14.98, 15.34, 15.72, 16.10, 16.46, 16.75]; g = np.random.default_rng(4); f = np.ones(ch.cov.shape, np.float32)
    for a, b in zip([13.9] + rows, rows + [18.45]):
        for c, d in ((-.1, .24), (.24, .50), (.50, .80), (.80, 1.9)): f += ch.poly([np.array(rect(a, b, c, d))[:4]]).astype(np.float32) / 255 * float(g.uniform(-.14, .12))          # the sheets differ a little
    ch.mul(f); L_ = [ring(q, -.1, 3.) for q in rows] + [np.array([(13.9, c), (18.45, c)]) for c in (.24, .50, .80, 1.10)]; detail(ch, L_[:8], L_[8:], NONE, k=METAL); bolts(ch, L_, .036, .0040, .6, SCREWS); ch.mix(smooth(14.0, 14.7, z) * smooth(16.8, 15.2, z) * np.clip(.35 + ch.noise(.10, 4, 81) * .6, 0, 1) * .60, rgb('3b332c')); ch.mix(np.clip(ch.noise(.05, 9, 82) - .1, 0, 1) * .5, SOOT); ch.mix(smooth(14.1, 13.92, z) * .8, SOOT); t = np.clip(1 - np.abs(z - 15.0) / .9, 0, 1) * np.clip(ch.noise(.3, 1.6, 83) * .8 + .2, 0, 1); ch.mix(t * .28, rgb('55597a'))
    # so far everything was measured from the upper edge of the hollow downwards; the chart begins at the lower edge of the keel, which has a step that would bend all lines and streaks
    k = tables(); d = np.interp(z[0], k['B'][0], k['B'][1] - k['L'][1]); row = (d[None] - v_of(ch) - ch.lo[1]) * ch.s + 3.5 * coat.SS - .5; col = np.broadcast_to(np.arange(row.shape[1], dtype=np.float32)[None], row.shape); ch.col[:] = cv2.remap(ch.col, col.astype(np.float32), row.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def pod(ch, side):
    """fairing of the gun with the lower jaw"""
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; ch.col[:] = DARK; g = smooth(2.10, 2.75, z) * .30 - .62 + .02 * ch.noise(.3, 2, 75); ch.mix(smooth(g + .02, g - .02, y) * smooth(1.30, 1.40, z), UNDER); P = lambda *p: path(v_pod, p); vert = lambda q, a=-.2, b=-.7: np.array([(q, ch.lo[1]), (q, ch.hi[1])])
    maj = [vert(.50), vert(.77), vert(1.28), vert(1.45), vert(2.40), vert(2.73)]; port = P((.84, -.40), (.83, -.59), (1.05, -.60), (1.07, -.40), (.84, -.40)); mnr = [vert(1.77), P((1.77, -.45), (2.40, -.43)), P((1.45, -.41), (1.77, -.41))]; detail(ch, maj, mnr, maj, (), [(q, v_pod(q, w)) for q, w in ((.62, -.40), (1.15, -.5), (2.55, -.35))])
    teeth(ch, s); ch.mix(ch.poly([port]), rgb('0e0f10'), .95); ch.mix(ch.lines([port], .010), rgb('8b8d88'), .5); q = [np.array([(a, .012), (a + .02, .145)]) for a in np.arange(2.44, 3.20, .062)]; ch.mix(ch.lines(q, .017), rgb('101112'), .92); label(ch, 'GUN  M61A1', 1.12, -.36, .16, s, PAPER, a=.6)
    wear(ch, maj, .9, .6); ch.mix(np.exp(-np.maximum(z - .30, 0) / .42) * np.clip(.65 + ch.noise(.05, 5, 76) * .4, 0, 1) * .85, SOOT); ch.mix(np.exp(-((z - 1.25) / .45) ** 2) * smooth(-.60, -.40, y) * np.clip(ch.noise(.04, 9, 77) * .7 + .1, 0, 1) * .5, SOOT); ch.mix(smooth(2.6, 3.4, z) * np.clip(.3 + ch.noise(.05, 7, 78) * .5, 0, 1) * .4, rgb('3b342c'))


# ---------------------------------------------------------------- wings and tail
def wing(ch, up, side):
    s = 1 if side == 'L' else -1; x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; W = lambda *q: F(*q); C = lambda *q: closed(F(*q)); c = z - np.where(x > XF, S.wing_le(x, True), S.wing_le(x, False)); le = lambda q, d: (float(S.wing_le(q)) + d, q)
    if up: flat(ch, PLAN_M, PLAN_T, 0, 'plan')
    else: ch.col[:] = UNDER
    lead = [W((8.30, 2.37), (8.78, 2.37), (8.83, 2.30), (10.75, 4.0)), W((10.30, 4.06), (10.57, 4.06), (12.72, 5.78))]; fold = W((10.20, XF), (13.5, XF)); hinge = [W((11.77, 1.29), (12.16, 2.60)), W((12.16, 2.63), (12.52, 3.90)), W((11.76, 1.283), (12.83, 1.283)), W((12.14, 2.60), (13.15, 2.60)), W((12.52, 3.91), (13.46, 3.91))]; spar = [W(le(1.45, 1.08), le(3.98, .82)), W((11.05, 1.25), (11.95, 3.98)), W((9.45, 1.25), (10.95, 3.98))]
    maj = [*lead, fold, *hinge, spar[1], W((12.62, 4.06), (13.42, 5.66))]; mnr = [spar[0], spar[2], *[W((float(S.wing_le(q)) + .45, q), (11.30 + q * .30, q)) for q in (1.85, 2.40, 2.95, 3.50)], *[W((float(S.wing_le(q, True)) + .35, q), (float(S.wing_te(q)) - .05, q)) for q in (4.50, 5.05, 5.50)], W((11.35, 4.06), (12.98, 5.70)), W((10.05, 1.25), (10.35, 2.4)), W((13.32, 5.78), (13.86, 5.70))]; el = lambda a, b, r1, r2: oval(a, b, r1, r2)
    if up: sp = C((11.65, 2.66), (12.06, 2.58), (12.47, 3.90), (12.15, 3.90)); mnr += [sp, W((11.85, 3.12), (12.17, 2.98)), el(9.72, 2.12, .10, .14), el(10.70, 2.70, .10, .14), el(11.55, 4.62, .08, .11)]; maj += [W((11.62, 1.29), (11.62, 1.9))]
    else: door = C((9.98, 1.84), (10.80, 2.84), (11.28, 2.88), (11.34, 2.5), (10.86, 1.32), (9.98, 1.32)); brake = C((11.40, 2.74), (12.04, 2.60), (11.74, 1.40), (10.92, 1.32)); mnr += [door, brake, W((10.0, 2.05), (11.2, 2.02)), el(9.35, 2.60, .08, .11), el(11.3, 3.4, .08, .11)]
    lines_(ch, maj, mnr, [*maj[:4], *spar, fold], [(a, b) for a, b in ((9.2, 1.9), (10.4, 3.2), (11.3, 2.2), (12.6, 4.6), (12.9, 5.3), (12.4, 1.8), (12.9, 3.3))], [C((8.9, 1.40), (10.0, 1.40), (10.4, 2.36), (9.6, 2.36)), C((10.2, 2.44), (11.7, 2.44), (11.86, 2.92), (10.75, 2.92)), C((12.1, 4.56), (13.2, 4.56), (13.35, 5.02), (12.5, 5.02))])
    gap(ch, [fold], .006, .34)
    if up: gap(ch, [sp], .007, .38)
    else: gap(ch, [door, brake], .0075, .42); ch.mix(ch.dots([(a, b) for a in (11.2, 11.45, 11.7) for b in (1.7, 1.95, 2.2, 2.45)], .022), rgb('77786f'), .45)
    bolts(ch, [fold + [0, d] for d in (-.05, .05, .09)], .040, .0038, .5); k = [((float(S.wing_le(XF, True)) + .20 + i * .26), XF + .012) for i in range(12)]; gap(ch, [F((a, b - .055), (a, b + .055)) for a, b in k], .008, .34)          # hinge of the fold
    if up:
        ch.mix(ch.lines([W(le(1.55, .98), le(3.95, .92)), W((11.02, 1.32), (11.02, 1.32))], .016), rgb('9c2f27'), .75); ch.mix(ch.lines([W((11.52, 1.30), (11.93, 2.55))], .012), rgb('9c2f27'), .6)          # limits of the walkway
        for a, b in ((8.62, 1.84), (9.72, 2.76), (12.72, 1.95), (12.98, 3.25), (12.3, 4.9)): label(ch, 'NO STEP', a, -s * b, .20, 1, PAPER, 0, a=.62)
        label(ch, 'WALKWAY', 9.65, -s * 1.95, .28, 1, rgb('9c2f27'), 0, 0, .8)
        if side == 'L': im, r = star(); decal(ch, im, 12.32, -4.92, 1.42, 1.42 / r, 1, 0, 90, .96)
    else:
        if side == 'R': im, r = star(); decal(ch, im, 12.32, 4.92, 1.42, 1.42 / r, -1, 0, -90, .96)
        for a, b, u in ((9.9, 3.4, 'NO STEP'), (11.5, 3.1, 'JACK PAD'), (12.6, 1.95, 'NO STEP'), (12.9, 3.3, 'NO STEP')): label(ch, u, a, s * -b, .18, -1, INK, 0)
    wear(ch, maj); chips(ch, smooth(.065, .0, c), 'b5b3ab', .40); ch.mix(smooth(.022, .012, c), rgb('9d9b93'), .5); hz = np.interp(x, [1.29, 2.60, 2.63, 3.9], [11.78, 12.17, 12.17, 12.53]); streaks(ch, np.where(x < 3.92, hz, 99), .5); foot = np.exp(-((x - 1.75) / .42) ** 2) * smooth(8.6, 9.4, z) * smooth(11.7, 11.0, z)
    if up: ch.mix(foot * np.clip(.25 + ch.noise(.09, 1.2, 44) * .6, 0, 1) * .40, rgb('6d6354')); chips(ch, foot * .40, 'a19c90', .16, 4); streaks(ch, np.where((x > 2.6) & (x < 3.9), 12.12 + (x - 2.6) * .27, 99), .4)
    else: grime(ch, z, .7 * smooth(3.2, 1.6, x)); streaks(ch, np.where(x < 2.85, 11.32, 99), .7)


def stab(ch, up):
    """tailplanes: the inner part is bare metal, the outer part painted"""
    x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]; v = v_of(ch)
    if up: flat(ch, PLAN_M, PLAN_T, 0, 'plan')
    else: ch.col[:] = UNDER
    q = lambda *p: np.array([(a, b / .9188) for a, b in p], float); lim = 1.462 + .0 * z; a = smooth(lim + .003, lim - .003, x); bare(ch, a, 7); c = z - A.stab_le(x); te = A.stab_te(x) - z; maj = [q((16.60, 1.46), (18.22, 1.46)), q((17.55, .5), (17.80, 2.42)), q((16.55, .55), (17.95, 2.05))]; mnr = [q((17.05, .5), (17.05, 1.02)), q((16.4, .80), (18.1, .80)), q((16.62, 1.12), (18.15, 1.12)), q((17.2, 1.80), (18.24, 1.80)), q((17.6, 2.12), (18.28, 2.12)), oval(17.02, .70, .11, .09)]
    lines_(ch, maj, mnr, NONE, [(17.4, 1.9 / .9188)], [q((17.08, .52), (17.52, .52), (17.60, 1.10), (17.08, 1.10)), q((16.4, .82), (17.0, .82), (17.0, 1.10), (16.7, 1.10)), q((17.62, .52), (18.08, .52), (18.12, 1.10), (17.66, 1.10))]); bolts(ch, [*maj, *mnr[:3]], .040, .0034, .42)
    if up: [label(ch, 'NO STEP', 17.95, s * 1.75, .18, 1, PAPER, 0, a=.6) for s in (1, -1)]
    wear(ch, maj, .9, .6); chips(ch, smooth(.05, .0, c) + smooth(.02, .0, np.abs(x - 1.50)) * .3, 'b5b3ab', .40); ch.mix(smooth(1.2, .5, x) * np.clip(.35 + ch.noise(.06, 6, 46) * .5, 0, 1) * .5, rgb('35302a')); ch.mix(smooth(.03, .015, te) * .4, rgb('2b2a28'))


def fin(ch, side):
    s = 1 if side == 'L' else -1; y, z = ch.pos[..., 1], ch.pos[..., 2]; flat(ch, FIN_LM if side == 'L' else None, FIN_LT if side == 'L' else FIN_RT, 1, 'fin' + side); fl, ft = A.fin_le, A.fin_te; Q = lambda *p: F(*p)
    maj = [Q((18.45, 3.162), (16.55, 3.162)), Q((17.18, 1.70), (17.18, 1.55)), Q((15.72, 1.78), (17.36, 2.95)), Q((16.62, 1.74), (17.56, 2.98)), Q((fl(2.02) + .02, 2.02), (17.40, 2.02)), Q((fl(2.62) + .02, 2.62), (17.66, 2.62)), Q((14.0, 1.80), (17.28, 1.72))]; mnr = [Q((13.62, 1.80), (13.96, 2.0), (13.96, 1.80)), Q((14.66, 1.80), (14.66, 2.24)), Q((15.2, 1.80), (15.2, 2.46)), Q((17.0, 1.74), (17.0, 2.02)), Q((16.9, 3.16), (16.9, 2.8)), Q((fl(2.32) + .02, 2.32), (17.52, 2.32)), Q((17.42, 1.98), (18.28, 1.98)), Q((17.62, 2.42), (18.30, 2.42)), Q((17.80, 1.72), (17.92, 2.77)), Q((17.86, 3.0), (18.33, 3.0))]
    lines_(ch, maj, mnr, [*maj[:6]], [(15.0, 1.95), (16.0, 2.3), (17.0, 2.45), (16.8, 1.85)], [Q((15.24, 1.82), (16.0, 1.80), (16.2, 2.0), (15.24, 2.0)), Q((16.9, 2.04), (17.38, 2.04), (17.62, 2.60), (17.3, 2.60)), Q((16.2, 2.64), (17.3, 2.64), (17.5, 2.92), (16.6, 2.92))]); gap(ch, [maj[0]], .008, .30)
    ch.mix(ch.poly([Q((13.62, 1.812), (13.955, 2.0), (13.955, 1.812))]), rgb('0d0e0f'), .95)          # inlet of the cooling air
    k = 17.02; im = block('JV'); put(ch, im, k, 2.735, .60, s); c = 16.90 if s > 0 else 16.46; put(ch, block('301', stroke=.19), c, 2.035, .37, s); a = c - s * .70; put(ch, block('AF', stroke=.20), a, 2.035 + .100, .140, s); put(ch, block('67', stroke=.20), a, 2.035 - .100, .140, s)
    for u, a, b, w in (('NO STEP', 14.9, 1.86, .15), ('FUEL VENT', 17.72, 1.84, .16), ('RUDDER  NO PUSH', 18.02, 2.55, .24), ('VHF  UHF', 17.4, 3.10, .14)): label(ch, u, a, b, w, s, PAPER, a=.6)
    d = (z - fl(y)) * .42; wear(ch, maj); chips(ch, smooth(.045, .0, d) * .9, 'b5b3ab', .36); streaks(ch, np.where((y > 1.72) & (y < 2.77), 17.29 + (y - 1.705) * .474 + .02, 99), .35); ch.mix(smooth(1.95, 1.72, y) * np.clip(.2 + ch.noise(.06, 8, 82) * .5, 0, 1) * .40, rgb('201d1a')); ch.mix(smooth(18.22, 18.34, z) * .22, SOOT)


# ---------------------------------------------------------------- small parts
def ductin(ch, side=None):
    z = ch.pos[..., 2]; w = z - A.slant(np.minimum(ch.pos[..., 1], .95)); ch.col[:] = INSIDE; ch.mix(smooth(5.62, 5.60, w), DARK); detail(ch, [ring(q, -1, 9) for q in (5.95, 6.5, 7.2, 7.9, 8.7)], (), [np.zeros((2, 2))]); weather(ch, 2, 3); ch.mix(np.clip(ch.noise(.10, 8, 60) * .5 + .15, 0, 1) * .35, rgb('5d564b')); ch.mix(smooth(7.0, 9.8, z) * .88, rgb('191a1b'))


def fan(ch):
    """front of the engine: struts, guide vanes, the round nose in the middle"""
    p = ch.pos; r, t = np.hypot(np.abs(p[..., 0]) - .645, p[..., 1] - .33), np.arctan2(p[..., 1] - .33, np.abs(p[..., 0]) - .645); ch.col[:] = rgb('17181a'); m = smooth(.13, .16, r) * smooth(.385, .375, r); ch.mix(m * (.5 + .5 * np.sin(t * 34 + r * 6)), rgb('74777a'), .75); ch.mix((np.abs(np.sin(t * 4)) < .10) * m, rgb('9a9d9f'), .7); ch.mix(smooth(.13, .12, r), rgb('8f9294'), .85)


def pylon(ch):
    ch.col[:] = UNDER; y, z = ch.pos[..., 1], ch.pos[..., 2]; detail(ch, [ring(q, -1, 3) for q in (8.35, 9.05, 9.72, 10.6, 11.35)], [F((7.4, -.27), (12.4, -.27)), F((7.4, -.42), (12.4, -.42))]); ch.mix(ch.dots([(q, w) for q in (8.6, 9.3, 10.9, 11.7) for w in (-.12, -.20)], .016), BLACK, .7); weather(ch, 1.6, 2); chips(ch, smooth(.10, .0, z - np.where(np.abs(ch.pos[..., 0]) < 2.8, np.interp(y, [-.54, -.42, -.26, -.13, 0], [7.44, 7.54, 7.80, 8.06, 8.24]), np.interp(y, [-.33, -.2, -.085, 0], [9.88, 9.93, 10.02, 10.16]))), '8d8b83', .6); grime(ch, z + 3, .8)


def panel(ch, rear):
    """instrument panels: round dials with white scales, the radar scope in the middle"""
    ch.col[:] = rgb('33373a') if not rear else rgb('303437'); g = np.random.default_rng(3 + rear); ln = lambda P, w, c, a=.9: ch.mix(ch.lines(P, w), c, a); H = float(ch.hi[1]); W = float(ch.hi[0]); arc_ = lambda c, r, a, b, n=30: np.array([(c[0] + r * np.sin(t), c[1] + r * np.cos(t)) for t in np.radians(np.linspace(a, b, n))])
    def dial(x, y, r, hands=1, face='0c0d0e', kind=0):
        ch.mix(ch.dots([(x, y)], r * 1.16), rgb('17181a')); ch.mix(ch.dots([(x, y)], r * 1.10), rgb('6d7174'), .55); ch.mix(ch.dots([(x, y)], r), rgb(face))
        if kind == 1: ch.mix(ch.poly([arc_((x, y), r * .82, -90, 90)]), rgb('5b7f98'), .95); ch.mix(ch.poly([arc_((x, y), r * .82, 90, 270)]), rgb('3d2f25'), .95); ln([F((x - r * .8, y), (x + r * .8, y))], .0022, WHITE); ln([F((x - r * .45, y - r * .05), (x - r * .15, y - r * .05), (x, y - r * .22), (x + r * .15, y - r * .05), (x + r * .45, y - r * .05))], .0030, rgb('e2b13a')); return
        k = 12; ln([F((x + r * .74 * np.sin(t), y + r * .74 * np.cos(t)), (x + r * .93 * np.sin(t), y + r * .93 * np.cos(t))) for t in np.arange(k) * 2 * np.pi / k], .0026, PAPER, .85); ln([F((x + r * .84 * np.sin(t), y + r * .84 * np.cos(t)), (x + r * .93 * np.sin(t), y + r * .93 * np.cos(t))) for t in (np.arange(48) + .5) * 2 * np.pi / 48], .0012, PAPER, .6)
        if kind == 2: ln([arc_((x, y), r * .45, 0, 360)], .0016, PAPER, .7); ln([F((x, y - r * .6), (x, y + r * .6))], .0028, rgb('e2b13a'))
        for _ in range(hands): t = g.uniform(0, 6.28); ln([F((x - r * .15 * np.sin(t), y - r * .15 * np.cos(t)), (x + r * .72 * np.sin(t), y + r * .72 * np.cos(t)))], .0034, PAPER)
        ch.mix(ch.dots([(x, y)], r * .10), rgb('9a9c9e'))
    if not rear:
        c = (0, .245); ch.mix(ch.dots([c], .070), rgb('0f1011')); ch.mix(ch.dots([c], .056), rgb('0f2a18')); ln([arc_(c, r, -60, 60) for r in (.018, .034, .050)], .0012, rgb('55c878'), .7); ln([F((c[0], c[1] - .05), (c[0] + .018, c[1] + .045))], .0022, rgb('7dea9c'), .9)          # radar scope
        dial(0, .118, .048, kind=1); dial(0, .034, .034, 1, kind=2); dial(-.112, .170, .034); dial(-.112, .086, .034, 2); dial(.112, .170, .034, 2); dial(.112, .086, .034); dial(-.112, .022, .020); dial(.112, .022, .020)
        for x in (.190, .250): [dial(x, y, .021) for y in (.200, .148, .096, .044)]          # engine instruments, one row for each
        for x, y in ((-.200, .200), (-.200, .140), (-.262, .168)): dial(x, y, .022)
        ch.mix(ch.poly([np.array(rect(-.285, -.165, .018, .100))[:4]]), rgb('141516')); ch.mix(ch.dots([(x, y) for x in np.linspace(-.272, -.178, 5) for y in (.034, .060, .086)], .0062), rgb('9a9c9e'), .85)
    else:
        c = (0, .190); ch.mix(ch.dots([c], .088), rgb('0f1011')); ch.mix(ch.dots([c], .070), rgb('0f2a18')); ln([arc_(c, r, -60, 60) for r in (.022, .042, .062)], .0014, rgb('55c878'), .7); ln([F((c[0], c[1] - .062), (c[0] - .024, c[1] + .054))], .0024, rgb('7dea9c'), .9)
        for x, y, r, k in ((-.150, .245, .034, 0), (-.150, .160, .034, 0), (.150, .245, .036, 1), (.150, .160, .034, 2), (-.235, .245, .028, 0), (-.235, .175, .028, 0), (.235, .245, .028, 0), (.235, .175, .028, 0), (-.13, .075, .026, 0), (.13, .075, .026, 0), (0, .050, .030, 0)): dial(x, y, r, 1, kind=k)
        ch.mix(ch.poly([np.array(rect(-.30, -.17, .018, .120))[:4], np.array(rect(.17, .30, .018, .120))[:4]]), rgb('141516')); ch.mix(ch.dots([(x * s, y) for s in (1, -1) for x in np.linspace(.185, .285, 5) for y in (.035, .068, .101)], .0062), rgb('9a9c9e'), .85)
    ch.mix(ch.dots(np.stack([g.uniform(-W * .95, W * .95, 60), g.choice([.008, H - .010], 60)], 1), .0042), rgb('9a9c9e'), .7); ch.mix(ch.dots([(-W * .82, H * .84), (W * .82, H * .84)], .008), rgb('c23a2a')); weather(ch, .8, .3)


COLOURS = dict(black='151617', cockpit='5b6365', console='2a2c2e', seat='35373a', cushion='4a4d38', suit='56603f', glove='5b5f47', helmet='c9c9c2', visor='15130f', mask='3a4036', metal='77746f', light_l='c01818', light_r='14a048', light_w='e6e4d4', dark='2b2d2e', rail='9fa19b', white='d2d1c8', probe='8f8c86', yellow='c99a22', harness='7a7358', boot='1b1a19',
               dgreen='3a4638', mgreen='596446', tan='8d6f55', under='b9bab1', lens='1a2430', hook='34332f', red='a01c1c', tip='232527', rubber='1c1d1e', steel='777168', olive='4d5038')


def paint(ch):
    global CH
    CH = ch; n, _, side = ch.name.partition('_')
    if n in ('front', 'spine', 'plate', 'fin', 'pod'): globals()[n](ch, side)
    elif n == 'side': side_(ch, side)
    elif n in ('belly', 'heat', 'ductin', 'fan', 'pylon'): globals()[n](ch)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('stabU', 'stabL'): stab(ch, n[-1] == 'U')
    elif n in ('panelF', 'panelR'): panel(ch, n[-1] == 'R')
    elif n == 'sw': swatches(ch)
    elif n in ('dark', 'skin'): ch.col[:] = {'dark': rgb('242527'), 'skin': DARK}[n]; ch.cov[:] = 1
    else: ch.col[:] = DARK


coat.setup(atlas={'body': ('front', 'spine', 'side'), 'rear': ('belly', 'heat', 'fin', 'plate', 'pod'), 'wing': None}, dens=dict(ductin=.30, fan=.6, sw=1.6, panelF=2., panelR=2., dark=.2, belly=.9, stabL=.8, wingL=.85, heat=.9), paint=paint, outline=S.outline, colours=COLOURS, joints=JOINTS, gaps=GAPS,
           store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'f4_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
