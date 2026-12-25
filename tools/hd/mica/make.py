"""The MICA IR under the wings of the Rafale (outside only): 3.1 m long, 16 cm thick, four small rectangular fins in front of four long low wings,
control fins at the end (span 56 cm). Writes tools/hd/src/mica.glb; tools/hd/build_msl.py --append mica then puts it into models/missiles.bin.

    python3 tools/hd/mica/make.py [the options of tools/hd/idf/make.py: --clay, --keep, --view prefix name:az,el,distance ...]"""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
from kit import forge, coat as C
from kit.coat import rgb, BLACK, WHITE
from kit.geom import Patch, add, outward, smooth

L, R, TAU = 3.10, .080, 2 * np.pi
# the body from the glass of the seeker to the end (z, radius); JOINT: where one half of the unrolled skin ends and the next begins
BODY = [(0, 0), (.004, .017), (.014, .030), (.030, .0395), (.050, .0445), (.056, .0465), (.12, .0565), (.20, .0665), (.29, .0750), (.38, .0793), (.45, R), (1.02, R), (1.53, R), (2.10, R), (2.62, R), (3.02, R), (3.07, .0765), (L, .0715)]
JOINT = 1.53; GLASS = .050
FINS = [('fore', .665, .690, .835, .845, .058, .006, 0), ('wing', 1.00, 1.27, 2.34, 2.36, .112, .009, 0), ('tail', 2.665, 2.815, 2.965, 2.945, .200, .014, .012)]      # front and back edge at the foot and at the tip, height, thickness, gap to the body


def body(n=32):
    a = np.linspace(0, TAU, n + 1); s = np.array([(np.sin(q), np.cos(q)) for q in a])
    for k, name in enumerate('AB'):
        P = [(z, r) for z, r in BODY if (z <= JOINT if k == 0 else z >= JOINT)]; W = np.array([np.c_[s * r, np.full(n + 1, z)] for z, r in P])
        U = np.array([np.c_[np.full(n + 1, z), a * R] for z, _ in P]); add(Patch('body' + name, W, U, 'body' + name, flip=False))
    # the end: a dark ring and the nozzle inside it
    P = [(L, .0715), (L, .056), (L - .05, .046), (L - .10, .030), (L - .10, 0)]; W = np.array([np.c_[s * r, np.full(n + 1, z)] for z, r in P]); U = np.array([s * (.002 + .018 * i) for i in range(len(P))][::-1]); add(Patch('end', W, U, 'end', flip=False))


def fin(name, z0, z1, z2, z3, h, t, gap, ang):
    """a flat plate with sharp edges: z0..z3 = foot in front, tip in front, tip behind, foot behind"""
    d = np.array([np.sin(ang), np.cos(ang), 0]); n = np.array([np.cos(ang), -np.sin(ang), 0]); f0, f1 = R - .004 + gap, R + h; g = [0, .10, .86, 1]
    for side in (1, -1):
        W, U = [], []
        for f, a, b, w in ((f0, z0, z3, 1), (f1, z1, z2, .55)):
            z = [a + (b - a) * q for q in g]; W.append([d * f + n * side * w * t / 2 * k + np.array([0, 0, q]) for q, k in zip(z, (0, 1, 1, 0))]); U.append([(q, f - R) for q in z])
        add(Patch(f'{name}{side}', np.array(W), np.array(U), name, flip=side < 0))
    a = np.array(W[1]); m = a - 2 * n * ((a - d * f1) @ n)[:, None]; add(Patch(name + 'tip', np.stack([a, m]), np.stack([U[1], np.array(U[1]) + (0, .004)]), name, flip=True))
    if gap: a = np.array(W[0]); m = a - 2 * n * ((a - d * f0) @ n)[:, None]; add(Patch(name + 'foot', np.stack([m, a]), np.stack([U[0], np.array(U[0]) + (0, .004)]), name, flip=True))


def build():
    body()
    for k in range(4):
        for name, *q in FINS: fin(name, *q, (k + .5) * TAU / 4)
        # the shaft of the tail fin
        a = (k + .5) * TAU / 4; d = np.array([np.sin(a), np.cos(a), 0]); c = np.linspace(0, TAU, 9); e = np.stack([np.cos(c) * .016, np.sin(c) * .016], 1); n = np.array([np.cos(a), -np.sin(a), 0])
        W = np.array([[d * f + n * x + np.array([0, 0, 2.845 + z]) for x, z in e] for f in (R - .006, R + .014)]); outward(add(Patch('shaft', W, np.stack([np.stack([2.845 + e[:, 1], np.full(9, q)], 1) for q in (0, .018)]), 'tail')))


GREY, HEAD, STEEL = rgb('a9adac'), rgb('8b8e8d'), rgb('77787a')


def stamp(ch, im, z, ang, h, a=1.0):
    """an RGBA picture on the skin of the body, h metres high, around the angle ang (90 = right side, 270 = left side); the chart is the skin seen from inside"""
    import cv2
    k = im[1] if isinstance(im, tuple) else im.shape[1] / im.shape[0]; im = im[0] if isinstance(im, tuple) else im; H = max(2, int(round(h * ch.s))); W = max(2, int(round(h * k * ch.s))); q = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); q = q[:, ::-1] if ang < 180 else q[::-1]
    x, y = ch.px((z, np.radians(ang) * R)); x, y = int(round(x - W / 2)), int(round(y - H / 2)); m = ch.col[y:y + H, x:x + W]; w = q[:m.shape[0], :m.shape[1], 3:] * a; m += (q[:m.shape[0], :m.shape[1], :3] / np.maximum(q[:m.shape[0], :m.shape[1], 3:], 1e-4) - m) * w


def paint(ch):
    H, W = ch.cov.shape; u, v = np.meshgrid((np.arange(W) + .5 - 3.5 * C.SS) / ch.s + ch.lo[0], (np.arange(H) + .5 - 3.5 * C.SS) / ch.s + ch.lo[1]); k = ch.name; ring = lambda z: [(z, -.1), (z, .7)]; around = lambda m, o=.5: [(i + o) * TAU * R / m for i in range(m)]
    band = lambda a, b: ((u >= a) & (u < b)).astype(np.float32)
    if k.startswith('body'):
        ch.col[:] = GREY; ch.mix(band(GLASS, .625), HEAD); ch.mix(band(2.62, L + .1), STEEL, .55); ch.mix(band(.045, .064), rgb('c9c6bd')); ch.mix(band(-.1, GLASS - .003), rgb('14191d'))
        ch.mix(band(.945, .972), rgb('c9a21c'), .95); ch.mix(band(1.475, 1.500), rgb('6d4a2c'), .95)          # live warhead, live motor
        ch.mul((1 + .05 * ch.noise(.05, 6, 1) + .05 * ch.noise(.35, 1.4, 2) + .03 * ch.noise(.008, 9, 3)).astype(np.float32)); ch.mix(np.clip(ch.noise(.03, 12, 4) - .35, 0, 1).astype(np.float32) * .35, rgb('4d4c49'))
        J = [.20, .625, .905, 1.40, 2.62, 3.02]; ch.mix(ch.lines([ring(z) for z in J], .0055), BLACK, .72); ch.mix(ch.lines([ring(z + .006) for z in J], .003), WHITE, .30)
        ch.mix(ch.dots([(z + s, y) for z in (.625, .905, 1.40, 2.62) for s in (-.018, .018) for y in around(12)], .0042), BLACK, .62)
        ch.mix(ch.lines([[(1.02, y), (2.36, y)] for y in around(4)], .012), BLACK, .28)          # foot of the wings
        for a in (0, 180): y = np.radians(a) * R; ch.mix(ch.lines([C.rect(z, z + .10, y - .022, y + .022) for z in (1.10, 2.02, 2.46)], .004), BLACK, .55); ch.mix(ch.poly([C.rect(z + .02, z + .08, y - .010, y + .010) for z in (1.10, 2.02)]), rgb('55534f'), .8)
        for a in (90, 270):
            if k == 'bodyA': stamp(ch, C.text('MICA', rgb('24262a'), h=90), 1.18, a, .046, .9); stamp(ch, C.text('AUTODIRECTEUR IR', rgb('24262a'), h=60), .50, a, .013, .85); stamp(ch, C.text('NE PAS TOUCHER', rgb('b3261e'), h=60), .295, a, .013, .85)
            else: stamp(ch, C.text('PROPULSEUR', rgb('24262a'), h=60), 1.72, a, .016, .85); stamp(ch, C.text('LOT 07  SER 1152', rgb('24262a'), h=60), 2.02, a, .013, .8); stamp(ch, C.text('GOUVERNES', rgb('b3261e'), h=60), 2.56, a, .012, .85)
        ch.mix(smooth(2.95, L, u).astype(np.float32) * np.clip(.6 + .5 * ch.noise(.03, 5, 6), 0, 1).astype(np.float32), rgb('33302d'), .7)
    elif k in ('fore', 'wing', 'tail'):
        ch.col[:] = {'fore': GREY, 'wing': rgb('a2a6a5'), 'tail': rgb('8a8c8c')}[k]; ch.mul((1 + .05 * ch.noise(.04, 6, 1) + .05 * ch.noise(.2, 2, 2)).astype(np.float32)); h = {q[0]: q[5] for q in FINS}[k]
        ch.mix(ch.lines([[(-1, h - .004), (9, h - .004)]], .004), WHITE, .35); ch.mix(np.clip(1 - v / .010, 0, 1).astype(np.float32), BLACK, .45)
        if k == 'wing': ch.mix(ch.dots([(z, .012) for z in np.arange(1.06, 2.34, .075)], .0032), BLACK, .6); ch.mix(ch.lines([[(1.80, 0), (1.80, .2)]], .003), BLACK, .5)
        if k == 'tail': ch.mix(ch.dots([(2.845 + x, .040 + y) for x in (-.02, .02) for y in (0, .03)], .004), BLACK, .6); ch.mix(np.clip(ch.noise(.03, 5, 5) - .2, 0, 1).astype(np.float32), rgb('4a4744'), .5)
    elif k == 'end': r = np.hypot(u, v); ch.col[:] = rgb('2a2725'); ch.mix((r > .055).astype(np.float32), rgb('6a645d')); ch.mix((r < .020).astype(np.float32), rgb('0c0b0a'))


if __name__ == '__main__':
    C.setup(atlas={'mica': None}, dens={'end': .7, 'fore': .9, 'wing': .9, 'tail': .9}, paint=paint, size=512, dmax=420); forge.main(sys.argv[1:], 'mica', build, look=(0, 0, L / 2))
