"""Colours of the exhaust nozzles: bare metal with the colours heat leaves on it, soot, rivets, the liner of the afterburner.
Charts run along the engine (u, metres aft) and around it (v)."""
import numpy as np, cv2
from kit import coat as C, geom as G
from kit.coat import rgb, BLACK, WHITE
from kit.geom import smooth
import shape as S

# outer petals, their seals, ring in front, inside flaps, liner, flame holder; heat: how strong the colours of the heat are, soot: at the tip
LOOK = {
    'f110': dict(pet='8b867f', sea='4b4845', band='a19a90', flap='9a9184', liner='b3a585', hold='6a5647', heat=.55, soot=.45),
    'f110n': dict(pet='8f9195', sea='3a3a3e', band='3b3c40', flap='5b5249', fse='cfc2a9', liner='b3a585', hold='6a5647', heat=.16, soot=.18),          # new engine (F-16V): polished petals, cream-coloured deposits inside
    'tf30': dict(pet='b0a898', sea='6a6259', band='b5afa3', flap='7d756b', liner='8f8676', hold='5f5046', heat=.50, soot=.30),
    'al31': dict(pet='706a71', sea='201e20', band='776a63', flap='625a5c', liner='857a6b', hold='66503f', heat=.30, soot=.30),
    'al41': dict(pet='5c5a5f', sea='29282b', band='8a7f75', flap='8a8279', liner='857a6b', hold='66503f', heat=.52, soot=.30),
    'ej200': dict(pet='9a9288', sea='231f1d', band='a59b8d', flap='776f65', liner='9d9179', hold='5e5047', heat=.22, soot=.26),
    'm88': dict(pet='5a504c', sea='2b2826', band='564b47', flap='453e3a', liner='8c826f', hold='5a4c43', heat=.10, soot=.12),
    'm53': dict(pet='8d8983', sea='6d6862', band='a3967f', flap='5d5550', fse='a1947f', liner='9a8d78', hold='5f5046', heat=.22, soot=.22),
    'f125': dict(pet='87837d', sea='484542', band='9b968e', flap='7d766c', liner='958a76', hold='5f5046', heat=.50, soot=.40),
    'j79': dict(pet='938a7d', sea='625a50', band='a0968a', flap='70675a', liner='a59b63', hold='5a4c40', heat=.38, soot=.30),
    'r25': dict(pet='7b7771', sea='45423f', band='8f8a82', flap='6d6761', liner='7f766a', hold='5a4c43', heat=.45, soot=.35),
}
TEMPER = np.array([[1, 1, 1], [1.12, 1.0, .74], [1.02, .80, .54], [.80, .62, .70], [.62, .70, 1.0], [.78, .92, 1.06], [.92, .92, .92]], np.float32)      # colours of steel, cold to hot


def temper(t): t = np.clip(t, 0, 1) * (len(TEMPER) - 1); i = np.minimum(t.astype(int), len(TEMPER) - 2); f = (t - i)[..., None].astype(np.float32); return TEMPER[i] * (1 - f) + TEMPER[i + 1] * f


def grid(ch):
    H, W = ch.cov.shape; return np.meshgrid((np.arange(W) + .5 - 3.5 * C.SS) / ch.s + ch.lo[0], (np.arange(H) + .5 - 3.5 * C.SS) / ch.s + ch.lo[1])


def metal(ch, c, heat, t, streak=.10):
    """bare metal: t = how hot each place gets (0..1)"""
    ch.col[:] = rgb(c); n = ch.noise(.10, 1.6, 31) * .10 + ch.noise(.025, 5, 32) * .05; ch.mul(1 + (temper(np.clip(t + n, 0, 1)) - 1) * heat); ch.mul((1 + streak * (.8 * ch.noise(.006, 40, 33) + .6 * ch.noise(.018, 25, 34) + .5 * ch.noise(.12, 1.5, 35))).astype(np.float32))


def fold(ch, t, L, u, v, front):
    """petals in two rows (AL-41): burnt blue-black and brown, full of fine streaks, every one a little different; the long ones have rounded front ends"""
    i = int(ch.name[-1]); g = np.random.default_rng(20 + i + 10 * front); h, w = ch.hi[0] - .003, ch.hi[1] - .006; s = np.clip(u / h, 0, 1.05); n, (f, _) = t['n'], t['fold']; q = np.clip(s * f if front else f - .06 + s * (1.06 - f), 0, 1); W = np.interp(q, [0, 1], [t['rh'] * S.TAU / n / 2 * (1 - t['gap']), t['rc'] * S.TAU / n / 2 * .985]); d = W - np.abs(v)
    metal(ch, L['pet'], L['heat'], float(g.uniform(.40, .62)) + (.20 * s if front else .10 * np.cos(s * 5) + .12) + .10 * np.cos(v / W * 2.6), .05); ch.mul((float(g.uniform(.74, 1.16)) * (1 + .05 * ch.noise(.005, 50, 60 + i) + .08 * ch.noise(.020, 14, 64 + i) + .10 * ch.noise(.08, 2, 66 + i))).astype(np.float32))
    ch.mix(np.clip(ch.noise(.020, 18, 70 + i) * .8 - .30, 0, 1).astype(np.float32) * .55, rgb('24232a')); ch.mix(np.clip(ch.noise(.012, 30, 75 + i) * .8 - .50, 0, 1).astype(np.float32) * .30, rgb('b8aa9c')); ch.mix((smooth(.030, .004, d) * np.clip(.55 + .6 * ch.noise(.04, 6, 80 + i), 0, 1)).astype(np.float32), rgb('17161b'), .80); edge(ch, np.abs(d - .004), .0035, .34, rgb('bdb1a4'))
    if front: ch.mix(smooth(.45, 1.0, s) * .45, rgb('1f1e23')); ch.mix(smooth(.10, .0, s) * .5, rgb('1f1e23')); ch.mix(ch.dots([(.040, y) for y in np.arange(-.075, .08, .025)], .0032), rgb('a89c90'), .7)
    else:
        edge(ch, np.abs(np.abs(v) - .08 * W), .0035, .45, BLACK); edge(ch, np.abs(v), .004, .28, rgb('c9bdb0')); e = .058 * t['l']; ch.mix(np.clip(1 - np.abs(np.hypot(np.maximum(e - u, 0) / e, np.maximum(np.abs(v) - .4 * W, 0) / (.6 * W)) - 1) / .22, 0, 1).astype(np.float32) * (u < e), BLACK, .6)
        ch.mix(ch.dots([(.024 + e * .4, y) for y in np.arange(-.045, .05, .018)] + [(a, j * .80 * float(np.interp(a / h, [0, 1], [W.max(), W.min()]))) for a in np.arange(e + .03, h - .04, .052) for j in (-1, 1)], .0030), rgb('b1a598'), .60); ch.mix(smooth(.72, 1.0, s + .06 * ch.noise(.03, 1.5, 41)) * L['soot'] * 1.6, rgb('1b1a1d')); edge(ch, np.maximum(h - .008 - u, 0), .009, .55, rgb('17161a'))


def plates(ch, t, L, u, v):
    """broad plates in front of the petals (AL-31FP): bronze-brown, rubbed, every one of another tone, one of them bright; a row of rivets along both ends"""
    i = int(ch.name[-1]); g = np.random.default_rng(31 + i); h, w = ch.hi[0] - .010, ch.hi[1] - .006; W = np.interp(np.clip(u / h, 0, 1), [0, 1], [w, w * .905]); d = np.minimum(W - np.abs(v), np.minimum(u - .014, h - u)); k = (1.0, .86, 1.12, .78)[i]
    metal(ch, L['band'], L['heat'] * .55, .14 + .08 * i + .26 * u / h + .10 * ch.noise(.16, 2.5, 70 + i), .025); ch.mul((k * (1 + .09 * ch.noise(.12, 2, 74 + i) + .03 * ch.noise(.03, 3, 78 + i))).astype(np.float32))
    if i == 2: ch.mix((smooth(.0, .02, d) * np.clip(.85 + .5 * ch.noise(.06, 1.5, 82), 0, 1)).astype(np.float32), rgb('b59a72'), .80); ch.mix(np.clip(ch.noise(.045, 2.5, 83) * .9 - .35, 0, 1).astype(np.float32), rgb('e4d3b8'), .55)
    ch.mix(np.clip(ch.noise(.05, 3, 86 + i) * .8 - .30, 0, 1).astype(np.float32) * .40, rgb('2a2525')); ch.mix(smooth(.09, .0, h - u) * np.clip(.25 + .4 * ch.noise(.03, 3, 89 + i), 0, 1).astype(np.float32), rgb('241f1f')); ch.mix(ch.dots([(a, y) for a in (.030, .050, h - .022) for y in np.arange(-w + .014, w - .008, .0195)], .0030), rgb('b5a594'), .55); edge(ch, np.maximum(d, 0), .012, .40, rgb('241f1f')); edge(ch, np.abs(d - .004), .0035, .30, rgb('d8c6b2'))


def strips(ch, t, L, u, v):
    """long petals of the AL-31FP: grey-brown sheets in three strips, blue, violet and golden where they were hottest, a small bright hinge at each end, black at the exit"""
    i = int(ch.name[-1]); g = np.random.default_rng(50 + i); h, w = ch.hi[0] - .003, ch.hi[1] - .006; s = np.clip(u / h, 0, 1.05); f = t['fold'][0]; q = np.clip(f - .11 + s * (1.11 - f), 0, 1); n = t['n']; W = np.interp(q, [0, 1], [t['rh'] * S.TAU / n / 2 * (1 - t['gap']), t['rc'] * S.TAU / n / 2 * .985]); d = W - np.abs(v); lane = np.digitize(v / W, [-.36, .36]); tone = np.array(g.uniform(-1, 1, 3))[lane]
    metal(ch, L['pet'], L['heat'], .20 + .36 * s + .06 * tone + .26 * ch.noise(.13, 2.2, 90 + i), .02); ch.mul((float(g.uniform(.80, 1.14)) * (1 + .06 * tone + .035 * ch.noise(.035, 3, 98 + i) + .08 * ch.noise(.10, 1.6, 102 + i))).astype(np.float32))
    a, b = float(g.uniform(.35, .75)) * h, float(g.uniform(-.5, .5)) * w; m = np.clip(1.25 - np.hypot((u - a) / .13, (v - b) / .045) + .35 * ch.noise(.03, 3, 106 + i), 0, 1).astype(np.float32); ch.mix(m, rgb(('4d6fae', '7a5f86', '3f86a0', '9c7a52')[i]), (.50, .30, .34, .34)[i])
    ch.mix(np.clip(ch.noise(.05, 4, 110 + i) * .8 - .30, 0, 1).astype(np.float32) * .35, rgb('2c282b')); edge(ch, np.abs(np.abs(v) - .36 * W), .0036, .52, rgb('1b191b')); edge(ch, np.abs(np.abs(v) - .325 * W), .0025, .24, rgb('cfc6c6'))
    for a in (.175, h - .165): ch.mix(ch.poly([C.rect(a - .013, a + .013, -.0060, .0060)]), rgb('b9afa3'), .85); ch.mix(ch.lines([[(a, -.0060), (a, .0060)]], .0022), BLACK, .6)
    ch.mix((smooth(.026, .004, d) * np.clip(.45 + .5 * ch.noise(.04, 6, 118 + i), 0, 1)).astype(np.float32), rgb('1b181a'), .65); edge(ch, np.abs(d - .004), .0030, .30, rgb('c4b7aa')); ch.mix(smooth(.105, .070, u) * .75, rgb('151315')); ch.mix(smooth(.70, 1.0, s + .06 * ch.noise(.03, 1.5, 41)) * L['soot'] * 1.3, rgb('231f1f')); edge(ch, np.maximum(h - .012 - u, 0), .008, .92, rgb('0f0e10'))


def new(ch, t, L, u, v, k, l):
    """F110 of a new aircraft: petals of polished steel, dark troughs with ribbed blocks between their ends, a dark ring of fine lamellae and a bright hoop in front, inside dark flaps with cream-coloured seals"""
    pit = S.TAU / t['n']; i = int(ch.name[-1]) if ch.name[-1].isdigit() else 0
    if k == 'pet':
        s = np.clip(u / l, 0, 1.05); w = S.lerp(t['rc'] * pit / 2 * .985, t['rh'] * pit / 2 * (1 - t['gap']), np.interp(s, *np.array(t['waist']).T)); d = w - np.abs(v); metal(ch, L['pet'], L['heat'], .10 + .30 * s + .16 * ch.noise(.16, 2.2, 60 + i), .025); ch.mul((1 + .10 * ch.noise(.14, 2.4, 64 + i) + .035 * ch.noise(.030, 5, 68 + i)).astype(np.float32))
        ch.mix((np.clip(ch.noise(.09, 2.2, 72 + i) * .8 - .1, 0, 1) * .5).astype(np.float32), rgb('7d6a55'), .55); ch.mix(smooth(.040, .004, d).astype(np.float32), rgb('2a2a2e'), .62); edge(ch, np.abs(d - .004), .0030, .30, rgb('c9ccd0'))
        ch.mix(ch.dots([(.018, j * .0205) for j in range(-7, 8)], .0030), rgb('26262a'), .6); ch.mix(smooth(.012, .0, u).astype(np.float32), rgb('26262a'), .5); ch.mix(smooth(.80, 1.0, s + .06 * ch.noise(.03, 1.5, 41)) * L['soot'], rgb('26221f'))
        ch.mix(ch.poly([C.rect(l - .009, l + .01, y - .0035, y + .0035) for y in np.arange(-.080, .081, .0200)]), rgb('1b1b1d'), .45); edge(ch, np.abs(l - .012 - u), .0030, .30, rgb('c9ccd0'))
    elif k == 'com': c = ch.hi[1] / 9.6; ch.col[:] = rgb('1a1a1d'); h = ch.hi[1] * .985; ch.mix(ch.lines([[(-1, y), (2, y)] for y in np.linspace(-.88 * h, .88 * h, 9)], .0042), rgb('5b5c61'), .75); ch.mix(np.clip(ch.noise(.03, 1, 3) * .7, 0, 1).astype(np.float32) * .5, rgb('0f0f11'))
    elif k == 'sea': metal(ch, L['sea'], .2, .3 + .2 * u / l, .05); edge(ch, np.abs(v), .012, .22, rgb('8b8d92')); ch.mul((1 - .45 * smooth(.55, .95, u / l)).astype(np.float32))
    elif k == 'band':
        W, b = ch.hi[1], t['band']; metal(ch, L['band'], .1, .2 + 0 * u, .04); c = W / round(W / .0118); z = u - .05 - b; m = ((z > -b + .006) & (z < -.100)) | ((z > -.084) & (z < -.032)); ch.mix((m * np.clip(1.5 * np.cos(v / c * S.TAU) - .1, 0, 1)).astype(np.float32), rgb('0f0f12'), .92); ch.mix((m * np.clip(-1.6 * np.cos(v / c * S.TAU) - .5, 0, 1)).astype(np.float32), rgb('8a8d92'), .55)
        ch.mix(((z > -.099) & (z < -.085)).astype(np.float32), rgb('141417'), .8); ch.mix(((z > -.029) & (z < -.015)).astype(np.float32), rgb('121214'), .9); hoop = smooth(-.018, -.013, z); ch.mix(hoop.astype(np.float32), rgb('b4b6b9'), .95); ch.mul((1 + .06 * ch.noise(.10, 1, 13)).astype(np.float32)); ch.mix(ch.dots([(.05 + b - .004, y) for y in np.arange(c, W, .031)], .0026), rgb('3a3a3e'), .8)
    else:
        h = ch.hi[0]; s = np.clip(u / h, 0, 1); f = k == 'flp'; ch.col[:] = rgb(L['flap'] if f else L['fse']); ch.mul((1 + .10 * ch.noise(.05, 1.4, 1 + i) + .10 * ch.noise(.010, .25, 4 + i)).astype(np.float32)); ch.mix(np.clip(ch.noise(.030, 1.3, 7 + i) * .9 - (.05 if f else .30), 0, 1).astype(np.float32), rgb('2b2520'), .75); ch.mix(np.clip(ch.noise(.024, .8, 10 + i) * .9 - (.55 if f else .25), 0, 1).astype(np.float32), rgb('d8ceb8'), .55)
        ch.mix(ch.lines([[(q, -1), (q, 1)] for q in np.arange(.02, h, .022)], .0030), rgb('211c19'), .42 if f else .26); ch.mix(smooth(.62, .0, s).astype(np.float32) * .45, rgb('231e1b')); ch.mix(smooth(h - .055, h - .030, u + .010 * ch.noise(.02, .4, 14)).astype(np.float32), rgb('17171a'), .88)
        if f: edge(ch, np.abs(np.abs(v) - ch.hi[1] * .93), .008, .55, BLACK)
        else: edge(ch, np.abs(np.abs(v) - .0065), .004, .5, BLACK)


def smooth_steel(ch, t, L, u, v, k, l):
    """M53: broad smooth petals of polished steel with a bronze tint, no two alike, dark seams, few rivets; in front of them a brass-coloured ring of short fins and a black gap with the links in it"""
    pit = S.TAU / t['n']; i = int(ch.name[-1]) if ch.name[-1].isdigit() else 0
    if k == 'pet':
        s = np.clip(u / l, 0, 1.05); w = np.interp(s, [0, 1], [t['rh'] * pit / 2 * (1 - t['gap']), t['rc'] * pit / 2 * .985]); d = w - np.abs(v); metal(ch, L['pet'], L['heat'], .10 + .34 * s ** 1.5 + .16 * ch.noise(.18, 2.4, 60 + i), .018)
        ch.mul(((1.0, .88, 1.09, .95)[i] * (1 + .10 * ch.noise(.20, 3., 64 + i) + .05 * ch.noise(.05, 5, 68 + i))).astype(np.float32)); ch.mix((np.clip(ch.noise(.10, 3., 72 + i) * .8 - .1, 0, 1) * .5).astype(np.float32), rgb('8a6f50'), .50); ch.mix((np.clip(ch.noise(.07, 4., 76 + i) * .8 - .30, 0, 1)).astype(np.float32), rgb('d5d2cc'), .30)
        ch.mix(ch.dots([(a * l, sg * b * float(np.interp(a, [0, 1], [w.max(), w.min()]))) for a, b in ((.10, .70), (.10, .25), (.34, .72), (.62, .72), (.90, .60)) for sg in (1, -1)], .0040), rgb('242322'), .62); ch.mix(ch.dots([(a * l + .003, sg * b * float(np.interp(a, [0, 1], [w.max(), w.min()])) - .002) for a, b in ((.10, .70), (.34, .72), (.62, .72)) for sg in (1, -1)], .0018), rgb('d8d4cd'), .7)
        ch.mix(smooth(.016, .002, d).astype(np.float32), rgb('201f1f'), .60); edge(ch, np.abs(d - .0135), .0035, .16, rgb('dcd8d0')); ch.mix(smooth(.020, .0, u).astype(np.float32), rgb('201f1f'), .55); ch.mix(smooth(.78, 1.0, s + .06 * ch.noise(.05, 1.5, 41)) * L['soot'], rgb('1f1b18')); edge(ch, np.maximum(l - .004 - u, 0), .006, .40, rgb('2b2723'))
    elif k == 'sea': metal(ch, L['sea'], .25, .25 + .3 * u / l + .1 * ch.noise(.1, 3, 5 + i), .02); ch.mul((1 + .10 * ch.noise(.08, 3, 7 + i)).astype(np.float32)); edge(ch, np.abs(np.abs(v) - .012), .003, .30, BLACK); ch.mix(smooth(.86, 1.0, u / l) * .30, rgb('1f1b18'))
    elif k == 'band':
        W, b = ch.hi[1], t['band']; z = u - .05 - b; metal(ch, L['band'], .15, .2 + .15 * ch.noise(.2, 1, 9), .02); c = W / round(W / .0300); q = np.abs((v / c) % 1 - .5) * c; m = smooth(-b + .018, -b + .026, z) * smooth(-.044, -.052, z); ch.mix((np.clip(1 - q / .0052, 0, 1) * m).astype(np.float32), rgb('1f1b17'), .85); ch.mix((np.clip(1 - np.abs(q - .0068) / .003, 0, 1) * m).astype(np.float32), rgb('d8ccb4'), .35)
        ch.mix((smooth(-b + .012, -b + .002, z)).astype(np.float32), rgb('26221e'), .45); g = smooth(-.041, -.036, z) * smooth(-.006, -.011, z); ch.mix(g.astype(np.float32), rgb('0f0e0e'), .96); n = W / round(W / .057); ch.mix(ch.dots([(.05 + b - .013, y) for y in np.arange(n / 2, W, n)], .0058), rgb('b9ab93'), .9); ch.mix(smooth(-.004, .0, z).astype(np.float32), rgb('b1a48e'), .55); ch.mul((1 + .07 * ch.noise(.14, 1, 13)).astype(np.float32))
    else:
        h = ch.hi[0]; s = np.clip(u / h, 0, 1); f = k == 'flp'; ch.col[:] = rgb(L['flap'] if f else L['fse']); ch.mul((1 + .10 * ch.noise(.06, 2., 1 + i) + .07 * ch.noise(.018, 1.2, 4 + i)).astype(np.float32)); ch.mix(np.clip(ch.noise(.040, 2.2, 7 + i) * .9 - (.05 if f else .25), 0, 1).astype(np.float32), rgb('241f1b'), .70); ch.mix(np.clip(ch.noise(.030, 1.4, 10 + i) * .9 - .45, 0, 1).astype(np.float32) * smooth(.3, .8, s).astype(np.float32), rgb('cdc3b0'), .45)
        ch.mix(ch.lines([[(q, -1), (q, 1)] for q in (.30 * h, .62 * h)], .0034), rgb('1b1815'), .5); ch.mix(smooth(.55, .0, s).astype(np.float32) * .45, rgb('1f1a17')); ch.mix(smooth(h - .030, h - .012, u).astype(np.float32), rgb('1a1817'), .75); edge(ch, np.abs(np.abs(v) - (ch.hi[1] * .93 if f else .0065)), .007 if f else .004, .55, BLACK)


def casing(ch, t, L, u, v, k, l):
    """EJ200: broad plain petals of silvery steel with a tint of bronze and black gaps between them; the long casing in front of them is smooth, with a riveted seam at its front and two dark grooves with the bolts of the hinges at its end"""
    i = int(ch.name[-1]) if ch.name[-1].isdigit() else 0; pit = S.TAU / t['n']
    if k == 'pet':
        s = np.clip(u / l, 0, 1.05); w = np.interp(s, [0, 1], [t['rh'] * pit / 2 * (1 - t['gap']), t['rc'] * pit / 2 * .985]); d = w - np.abs(v); metal(ch, L['pet'], L['heat'], .10 + .36 * s ** 1.6 + .14 * ch.noise(.18, 2.6, 60 + i), .022)
        ch.mul(((1.0, .90, 1.07, .95)[i] * (1 + .09 * ch.noise(.20, 3., 64 + i) + .04 * ch.noise(.05, 7, 68 + i))).astype(np.float32)); ch.mix((np.clip(ch.noise(.09, 4., 72 + i) * .8 - .15, 0, 1) * .5).astype(np.float32), rgb('6d5742'), .50); ch.mix((np.clip(ch.noise(.06, 5., 76 + i) * .8 - .35, 0, 1)).astype(np.float32), rgb('d8d0c2'), .30)
        ch.mix(ch.dots([(.026, j * .34 * w.max()) for j in (-2, -1, 0, 1, 2)] + [(a * l, sg * .72 * float(np.interp(a, [0, 1], [w.max(), w.min()]))) for a in (.30, .62, .90) for sg in (1, -1)], .0036), rgb('2a2724'), .55)
        ch.mix(smooth(.014, .002, d).astype(np.float32), rgb('1d1b1a'), .62); edge(ch, np.abs(d - .0125), .0035, .20, rgb('e2dccf')); ch.mix(smooth(.018, .0, u).astype(np.float32), rgb('1d1b1a'), .60); ch.mix(smooth(.76, 1.0, s + .06 * ch.noise(.05, 1.5, 41)) * L['soot'], rgb('1f1b18')); edge(ch, np.maximum(l - .004 - u, 0), .006, .40, rgb('2b2723'))
    elif k == 'sea': ch.col[:] = rgb(L['sea']); ch.mul((1 + .12 * ch.noise(.08, 3, 7 + i)).astype(np.float32)); edge(ch, np.abs(v), .006, .16, rgb('8a7f72'))
    else:
        q = np.array(S.casing(t)); z = np.interp(u, np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))], q[:, 0]); W, b = ch.hi[1], t['band']; at = lambda a: float(np.interp(a, q[:, 0], np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))])); row = lambda a, p: [(at(a), y) for y in np.arange(p / 2, W, W / round(W / p))]
        metal(ch, L['band'], .16, .16 + .14 * ch.noise(.25, 1, 9) + .22 * smooth(-.16, 0, z), .0); ch.mul((1 + .05 * ch.noise(.22, .8, 10) + .030 * ch.noise(.012, .06, 11) + .020 * ch.noise(.005, .05, 12)).astype(np.float32)); m = np.clip(ch.noise(.045, 7, 13) * .8 - .20, 0, 1) * smooth(-b + .02, -b + .20, z); ch.mix((m * .5).astype(np.float32), rgb('5a4a3b'), .55)
        y = [W * .5]; ch.mix(ch.lines([[(at(-b + .034), a), (at(-.112), a)] for a in y], .0030), BLACK, .28); ch.mix(ch.dots([(at(c), a + e) for a in y for c in np.arange(-b + .06, -.12, .040) for e in (-.010, .010)], .0026), BLACK, .28)
        seam = smooth(-b + .040, -b + .032, z); ch.mix(seam.astype(np.float32), rgb('8d7a5c'), .45); ch.mix(ch.dots(row(-b + .018, .024) + row(-b + .056, .024), .0032), rgb('2c2824'), .55); ch.mix(ch.dots(row(-.124, .024), .0030), rgb('2c2824'), .50); edge(ch, np.abs(z + b - .035), .0032, .75, BLACK)
        for a, c in ((-.096, -.084), (-.058, -.045)): ch.mix((smooth(a - .002, a + .001, z) * smooth(c + .002, c - .001, z)).astype(np.float32), rgb('12100f'), .94)
        ch.mix(ch.dots(row(-.0515, .0302), .0056), rgb('a99a84'), .92); ch.mix(((z > -.084) & (z < -.058)).astype(np.float32), rgb('6f6455'), .35); ch.mix(smooth(-.040, .0, z).astype(np.float32), rgb('3a332c'), .38); ch.mix((smooth(.10, .0, z + b) * np.clip(.2 + .5 * ch.noise(.06, .6, 15), 0, 1)).astype(np.float32), rgb('4a3f34'), .35)


def edge(ch, d, w, a, c=WHITE): ch.mix(np.clip(1 - d / w, 0, 1).astype(np.float32), c, a)


def paint(ch):
    t, L = JOB['t'], LOOK[JOB['t']['look']]; k = ch.name.split('_')[0]; u, v = grid(ch); n, pit = t['n'], S.TAU / t['n']; l = np.hypot(t['l'], t['rh'] - t['ro'])
    if k in ('pet', 'com', 'fse', 'flp', 'band', 'sea') and t['look'] == 'f110n': new(ch, t, L, u, v, k, l)
    elif k in ('pet', 'fse', 'flp', 'band', 'sea') and t['look'] == 'm53': smooth_steel(ch, t, L, u, v, k, l)
    elif k in ('pet', 'band', 'sea') and t['look'] == 'ej200': casing(ch, t, L, u, v, k, l)
    elif k in ('pet', 'fro') and t.get('skirt'): (plates if k == 'fro' else strips)(ch, t, L, u, v)
    elif k in ('pet', 'fro') and t.get('fold'): fold(ch, t, L, u, v, k == 'fro')
    elif k == 'pet':
        s = np.clip(u / l, 0, 1.1); w = np.interp(s, [0, 1], [t['rh'] * pit / 2 * (1 - t['gap']), t['rc'] * pit / 2 * .985]); d = w - np.abs(v); rib = t['rib']
        metal(ch, L['pet'], L['heat'], .18 + .62 * s ** 1.4 + .10 * np.cos(v / w * 3) * s); ch.mix(smooth(.0, .30, 1 - s) * .20, BLACK)
        if rib == 'spine': e = np.abs(np.abs(v) - .125 * w); edge(ch, e, .006, .34, BLACK); edge(ch, np.abs(np.abs(v) - .09 * w), .003, .30); ch.mix(ch.dots([(q, sg * .20 * float(np.interp(q / l, [0, 1], [w.max(), w.min()]))) for q in np.arange(.06, l - .04, .05) for sg in (1, -1)], .0034), BLACK, .42)
        if rib in ('flat', 'thin'): ch.mix(ch.dots([(q, sg * .66 * float(np.interp(q / l, [0, 1], [w.max(), w.min()]))) for q in np.arange(.05, l - .03, .045) for sg in (1, -1)], .0030), BLACK, .40); ch.mix(ch.lines([[(.62 * l, -w.max()), (.62 * l, w.max())]], .0032), BLACK, .38)
        if rib == 'pads':          # a row of riveted oval pads down the middle, stiffened edges
            g = np.random.default_rng(int(ch.name[-1]) + 3); wu = lambda q: float(np.interp(q / l, [0, 1], [w.max(), w.min()]))
            for q in np.arange(.115, l - .09, .064):
                a, b = .021, wu(q) * .46; e = np.hypot((u - q) / a, v / b); ch.mul((1 + np.clip(1 - e, 0, 1) ** .5 * float(g.uniform(.02, .22)) * (e < 1)).astype(np.float32)); ch.mix(np.clip(1 - np.abs(e - 1) / .12, 0, 1).astype(np.float32), BLACK, .55); ch.mix(ch.dots([(q + dx, dy * b * .62) for dx in (-.007, .007) for dy in (-1, 0, 1)], .0028), BLACK, .5)
            edge(ch, np.abs(np.abs(v) - .86 * w), .004, .36, BLACK); ch.mix(np.clip(ch.noise(.05, 6, 47) - .15, 0, 1).astype(np.float32) * .5, rgb('3a332d'))
        if rib == 'plain': ch.mix(np.clip(smooth(.45, 1.0, s) * smooth(.040, .008, d) * (.55 + .8 * ch.noise(.05, 4, 48)), 0, 1).astype(np.float32), rgb('b3a698'), .55); ch.mix(np.clip(ch.noise(.07, 5, 49) - .2, 0, 1).astype(np.float32) * .5, rgb('2c2624')); edge(ch, np.abs(u - .006), .006, .55, rgb('b5aca4'))
        else: ch.mix(ch.dots([(q, j * .024) for q in (.030, .052) for j in range(-12, 13)], .0036), BLACK, .5); ch.mix(ch.lines([[(.072, -1), (.072, 1)]], .004), BLACK, .55)
        edge(ch, np.abs(d - .003), .0045, .42); edge(ch, np.maximum(d - .008, 0), .02, .16, BLACK); ch.mix(smooth(.80, 1.0, s + .05 * ch.noise(.03, 1.5, 41)) * L['soot'], rgb('1c1916')); edge(ch, np.maximum(l - .004 - u, 0), .007, .45, rgb('2b2723'))
    elif k == 'sea':
        metal(ch, L['sea'], L['heat'], .35 + .5 * u / l, .16); edge(ch, np.abs(np.abs(v) - .008), .004, .5, BLACK); edge(ch, np.abs(v), .005, .20); ch.mul((1 - .35 * smooth(.0, .6, 1 - u / l)).astype(np.float32))
    elif k == 'cov':          # stiffening plate: three rows of bright rivets, a double row in front, dirt; some have been rubbed bare
        w, h = ch.hi[1] - .003, ch.hi[0]; metal(ch, L['pet'], L['heat'], .3 + .3 * u / h, .08); ch.mul((1 + .10 * ch.noise(.16, 1.6, 50)).astype(np.float32)); wu = lambda q: w * float(np.interp(q / h, [0, 1], [1, t['rc'] / t['rh']])); m = np.clip(ch.noise(.06, 5, 51) * .8 - .1, 0, 1) * smooth(.3, 1.0, u / h); ch.mix(m.astype(np.float32) * .6, rgb('2c2624')); ch.mix((smooth(.72, 1.0, u / h) * np.clip(.45 + ch.noise(.05, 3, 52) * .6, 0, 1)).astype(np.float32), rgb('8d827b'), .5)
        if ch.name[-1] == '0': e = np.hypot((u - .55 * h) / (.30 * h), v / (.62 * w)) + .22 * ch.noise(.05, 2.2, 53); ch.mix(smooth(1.05, .35, e).astype(np.float32), rgb('c9bca6'), .85)
        ch.mix(ch.dots([(q, j * .84 * wu(q)) for q in np.arange(.018, h - .022, .0235) for j in (-1, 0, 1)] + [(.018 + .011 * (i % 2), y) for i, y in enumerate(np.arange(-.84 * w, .85 * w, .0165))], .0031), rgb('d3cdc4'), .8); edge(ch, np.minimum(np.abs(u - .003), np.maximum(w - np.abs(v), 0)), .003, .5, BLACK)
    elif k == 'lat': metal(ch, 'a59f98', .1, .3, .1); ch.mix(ch.dots([(.022, -.018), (.022, .018)], .004), BLACK, .7)
    elif k == 'cli': metal(ch, '3b3834', .3, .3 + .2 * ch.noise(.03, 1, 7), .1); ch.mix(ch.dots([(.018, .006), (.018, -.006), (.040, .006), (.040, -.006)], .0026), rgb('8d877d'), .8)
    elif k in ('flp', 'fse', 'con'):
        h = ch.hi[0]; s = np.clip(u / h, 0, 1); ch.col[:] = rgb(L['flap']); y = .10 if t.get('skirt') else .4 if t.get('fold') else 1; f = 1 + .06 * ch.noise(.10, 1.4, 1) + .09 * y * ch.noise(.008, 60, 2) + .04 * ch.noise(.02, 1, 3); ch.mul(f.astype(np.float32)); so = np.clip(.18 + .40 * y * ch.noise(.016, 60, 4) + .30 * y * ch.noise(.010, 90, 6) + .12 * ch.noise(.10, 2, 5) + .25 * (1 - s), 0, 1); ch.mix(so * (.60 if k == 'flp' else .80), rgb('2a2520'))
        ch.mul(1 + (temper(.25 + .5 * s) - 1) * .25)
        if k == 'flp': w = ch.hi[1]; edge(ch, np.abs(np.abs(v) - w * .93), .010, .55, BLACK); ch.mix(ch.lines([[(q, -1), (q, 1)] for q in np.arange(.06, h - .02, .075)], .0026), BLACK, .34); ch.mix(ch.dots([(q, j * w / 3) for q in np.arange(.025, h - .015, .075) for j in (-2, -1, 0, 1, 2)], .0030), BLACK, .45)
        if k == 'fse': edge(ch, np.abs(np.abs(v) - .0065), .004, .5, BLACK); edge(ch, np.abs(v), .006, .25)
        if k == 'fse' and L is LOOK['m88']: ch.mix((smooth(.45, .95, s) * smooth(.012, .006, np.abs(v)) * np.clip(.7 + .5 * ch.noise(.03, 6, 54), 0, 1)).astype(np.float32), rgb('b7a893'), .8)
        if k == 'con': edge(ch, np.abs(np.abs(v - .5 * pit * t['rl']) - .36 * pit * t['rl']), .007, .6, BLACK); ch.mix(smooth(.55, 1.0, 1 - s) * .35, rgb('1f1a16'))
    elif k == 'liner':
        ch.col[:] = rgb(L['liner']); f = 1 + .10 * ch.noise(.12, 1.2, 1) + .06 * ch.noise(.015, 14, 2) + .05 * ch.noise(.025, 1, 3); w = np.cos(u * S.TAU / .046); ch.mul((f * (1 + .22 * w)).astype(np.float32)); ch.mix(np.clip(-w - .55, 0, 1) * .9, BLACK, .5)
        q = [(a, b + (.012 if i % 2 else 0)) for i, a in enumerate(np.arange(.040, ch.hi[0] - .02, .046)) for b in np.arange(.012, ch.hi[1], .024)]; ch.mix(ch.dots(q, .0032), BLACK, .75); ch.mix(np.clip(ch.noise(.03, 16, 5) - .2, 0, 1) * .5, rgb('352c24')); ch.mul(1 + (temper(.15 + .35 * (1 - u / ch.hi[0])) - 1) * .35)
    elif k == 'holder': metal(ch, L['hold'], .5, .5 + .2 * ch.noise(.05, 1, 7), .15)
    elif k == 'turb':
        r = np.hypot(u, v); a = np.arctan2(v, u); R = t['rl']; ch.col[:] = rgb('6e6257'); b = np.sin(a * 84 + r / R * 2.2); m = ((r > .31 * R) & (r < .95 * R)).astype(np.float32); ch.mul(1 + (m * (.55 * b - .15)).astype(np.float32)); ch.mix(m * np.clip(-b - .2, 0, 1), BLACK, .8)
        edge(ch, np.abs(r - .955 * R), .010, .6, BLACK); edge(ch, np.abs(r - .30 * R), .008, .6, BLACK); c = (r < .295 * R).astype(np.float32); ch.mix(c, rgb('8a7c6c'), .8); [edge(ch, np.abs(r - q * R), .003, .5, BLACK) for q in (.12, .20, .265)]; ch.mul((1 + .06 * ch.noise(.03, 1, 3)).astype(np.float32))
    elif k == 'ball' and t.get('skirt'): metal(ch, L['band'], .30, .30 + .14 * ch.noise(.16, 1, 8), .05); ch.mul((.80 + .10 * ch.noise(.10, .5, 9) + .08 * ch.noise(.0035, .08, 9)).astype(np.float32)); c = ch.hi[1] / 6; ch.mix(ch.lines([[(0, y), (2, y)] for y in np.arange(c / 2, ch.hi[1], c)], .0045), BLACK, .55); ch.mix(np.clip(ch.noise(.02, 12, 11) * .8 - .3, 0, 1).astype(np.float32) * .5, rgb('26211f')); ch.mix(smooth(.05, .0, ch.hi[0] - u) * .6, rgb('1d1c20'))
    elif k == 'ball': metal(ch, '6b6360', .6, .45 + .2 * ch.noise(.10, 1, 8), .06); ch.mul((1 + .14 * ch.noise(.0035, .08, 9) + .10 * ch.noise(.02, .2, 10)).astype(np.float32)); ch.mix(smooth(.10, .0, ch.hi[0] - u) * .55, rgb('1d1c20')); ch.mix(np.clip(ch.noise(.02, 8, 11) - .3, 0, 1).astype(np.float32) * .6, rgb('26242a'))
    elif k == 'void': ch.col[:] = rgb('1b1a1b')
    elif k == 'edge': metal(ch, L['liner'], .4, .4 + 0 * u, .1); ch.mul(.55)
    elif k == 'lip': metal(ch, 'b9ab98', .35, .25 + .15 * ch.noise(.08, 1, 12), .06); edge(ch, np.abs(u - .5 * ch.hi[0]), .004, .35)
    elif k == 'band' and t.get('turn'): ring_(ch, t, L, u, v)
    elif k == 'band': band(ch, t, L, u, v)
    else: ch.col[:] = rgb('808080')


def ring_(ch, t, L, u, v):
    """ring of a nozzle that swivels: a bright raised edge, ribs all round, a dark groove, a riveted hoop which holds the petals"""
    W, h = ch.hi[1], ch.hi[0]; metal(ch, L['band'], L['heat'], .22 + .30 * u / h + .16 * ch.noise(.10, 1.2, 13), .12); m = (u > .062) & (u < .112); c = W / round(W / .0345); ch.mul(np.where(m, 1 + .30 * np.cos(v / c * S.TAU), 1).astype(np.float32)); ch.mix((m * np.clip(-np.cos(v / c * S.TAU) - .55, 0, 1)).astype(np.float32), rgb('201e20'), 1.3); ch.mix(smooth(.060, .035, u) * .45, rgb('c9b89f'))
    ch.mix(np.clip(1 - np.abs(u - .134) / .018, 0, 1).astype(np.float32), rgb('18171a'), .92); ch.mix(np.clip(1 - np.abs(u - .062) / .006, 0, 1).astype(np.float32), rgb('201e20'), .7); ch.mix(ch.dots([(a, y) for a in (.172, .222) for y in np.arange(c / 2, W, c)], .0042), rgb('c0b4a6'), .75); ch.mix((u > .160) * .38, rgb('2a272a')); ch.mix(np.clip(ch.noise(.03, 5, 14) - .25, 0, 1).astype(np.float32) * .7, rgb('26242a'))


def band(ch, t, L, u, v):
    b = t['band'] + .05; s = np.clip((u - .05) / t['band'], 0, 1); W = ch.hi[1]; look = t['look']
    metal(ch, L['band'], L['heat'], .12 + .55 * s + .20 * np.sin(u * 23), .12)
    if t['band'] > .3:
        # broad dark stains that run aft, a riveted joint, slots in front of the petals
        ch.mix(np.clip(ch.noise(.022, 9, 11) - .15, 0, 1.2) * (.9 if look == 'al31' else .45) * smooth(.02, .10, u - .05) * (1 - smooth(.55, .66, s)), rgb('2b211a'), .75)
        q = [(a, c) for a in (.05 + t['band'] * .06, .05 + t['band'] * .36, .05 + t['band'] * .50, .05 + t['band'] * .68) for c in np.arange(.012, W, .024)]; ch.mix(ch.dots(q, .0036), BLACK, .55); ch.mix(ch.lines([[(a, -1), (a, 3)] for a in (.05 + t['band'] * .10, .05 + t['band'] * .40, .05 + t['band'] * .47, .05 + t['band'] * .76)], .0042), BLACK, .60)
        ch.mix(ch.lines([[(.05 + t['band'] * .10, c), (.05 + t['band'] * .38, c)] for c in np.arange(W / 10, W, W / 5)], .004), BLACK, .5)
        z = u - b; e = (z > -.118) & (z < -.100); m = t['n'] * 3 / 4; ch.mix(ch.poly([C.rect(b - .098, b - .050, (i + .5) * W / m - .008, (i + .5) * W / m + .008) for i in range(int(m))]), BLACK, .92); ch.mix(e.astype(np.float32), BLACK, .75)
    elif look == 'm88': ch.mix(ch.lines([[(b * .52, -1), (b * .52, 3)]], .003), BLACK, .35); ch.mix(ch.dots([(b * .72, c) for c in np.arange(W * .25, W, W * .5)], .0085), rgb('cfc8be'), .8); ch.mix(np.clip(ch.noise(.09, 1.4, 55) - .1, 0, 1).astype(np.float32) * .6, rgb('2c2523')); ch.mix((np.abs(u - .05) < .012).astype(np.float32), BLACK, .7)
    else: ch.mix(ch.dots([(b * .62, c) for c in np.arange(.010, W, .020)], .0032), BLACK, .55); ch.mix(ch.lines([[(b * .84, -1), (b * .84, 3)]], .004), BLACK, .55)
    ch.mix((u > b + .012).astype(np.float32), BLACK, .5); edge(ch, np.abs(u - b - .008), .004, .35)


JOB = {}


def setup(name):
    JOB['t'] = S.T[name]; C.setup(atlas={'noz': None}, dens={'liner': .62, 'turb': .55, 'holder': .35, 'con': .8, 'flp': .9}, paint=paint, size=1024, dmax=700)
