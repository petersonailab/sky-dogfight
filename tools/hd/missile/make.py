"""The two missiles of the Typhoon (outside only), built with the tools of the MICA (tools/hd/mica/make.py). Writes tools/hd/src/<name>.glb; then
tools/hd/build_msl.py --append meteor irist puts them into models/missiles.bin.

    python3 tools/hd/missile/make.py meteor|irist [the options of tools/hd/idf/make.py: --clay, --keep, --view prefix name:az,el,distance ...]

irist:  2.94 m long, 12.7 cm thick: small glass nose on a narrower head, four long low wings, control fins at the end (span 45 cm)
meteor: 3.65 m long, 17.8 cm thick: pointed radome, no wings, two box-shaped air ducts along the lower half of the body, control fins at the end"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import kit
exec(kit.like('mica', 'make'))
from kit.geom import lerp

NAME = sys.argv[1] if len(sys.argv) > 1 else 'irist'
if NAME == 'irist':
    L, R = 2.94, .0635
    BODY = [(0, 0), (.004, .014), (.012, .025), (.026, .0345), (.042, .0385), (.046, .0410), (.10, .0425), (.17, .0445), (.19, .0465), (.27, .0560), (.34, .0620), (.38, R), (.90, R), (1.47, R), (2.05, R), (2.55, R), (2.87, R), (2.91, .0610), (L, .0560)]
    JOINT, GLASS, ENDR = 1.47, .044, (.0560, .044)
    FINS = [('wing', 1.08, 1.42, 2.07, 2.10, .078, .008, 0), ('tail', 2.50, 2.655, 2.815, 2.775, .160, .012, .008)]; SHAFT = 2.665
else:
    L, R = 3.65, .089
    BODY = [(0, 0), (.006, .0045), (.03, .0130), (.08, .0262), (.16, .0430), (.26, .0595), (.37, .0735), (.48, .0835), (.57, .0882), (.60, R), (1.10, R), (1.80, R), (2.40, R), (3.00, R), (3.56, R), (3.60, .0865), (L, .0800)]
    JOINT, GLASS, ENDR = 1.80, -1, (.0800, .066)
    FINS = [('tail', 3.205, 3.335, 3.530, 3.500, .160, .014, .010)]; SHAFT = 3.360
DUCT = dict(a=(180 - 52, 180 + 52), w=.098, h=.074, z=(1.545, 1.60, 1.70, 2.20, 2.70, 3.04, 3.16), k=(.84, .93, 1., 1., 1., .90, .55))      # air ducts of the Meteor: angle from the top, width, height; places along the body and share of the height there


def body(n=28):
    a = np.linspace(0, TAU, n + 1); s = np.array([(np.sin(q), np.cos(q)) for q in a])
    for k, name in enumerate('AB'):
        P = [(z, r) for z, r in BODY if (z <= JOINT if k == 0 else z >= JOINT)]; W = np.array([np.c_[s * r, np.full(n + 1, z)] for z, r in P]); U = np.array([np.c_[np.full(n + 1, z), a * R] for z, _ in P]); add(Patch('body' + name, W, U, 'body' + name, flip=False))
    r0, r1 = ENDR; P = [(L, r0), (L, r1), (L - .05, r1 * .82), (L - .10, r1 * .54), (L - .10, 0)]; W = np.array([np.c_[s * r, np.full(n + 1, z)] for z, r in P]); U = np.array([s * (.002 + .018 * i) for i in range(len(P))][::-1]); add(Patch('end', W, U, 'end', flip=False))


def duct(i, ang):
    a = np.radians(ang); d, t = np.array([np.sin(a), np.cos(a), 0]), np.array([np.cos(a), -np.sin(a), 0]); w, h = DUCT['w'] / 2, DUCT['h']; c = .016
    sec = [(-w - .012, -.022), (-w, .006), (-w, h - c), (-w + .3 * c, h - .3 * c), (-w + c, h), (0, h + .003), (w - c, h), (w - .3 * c, h - .3 * c), (w, h - c), (w, .006), (w + .012, -.022)]; q = np.array(sec); u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    lean = lambda y: .055 * np.clip(y, 0, h) / h          # the outer lip stands a little further aft
    W = np.array([[d * (R + (y if y < .007 else y * k)) + t * x + np.array([0, 0, z + (lean(y) if j == 0 else 0)]) for x, y in q] for j, (z, k) in enumerate(zip(DUCT['z'], DUCT['k']))]); outward(add(Patch(f'duct{i}', W, np.array([[(z, v) for v in u] for z in DUCT['z']]), 'duct')))
    k = DUCT['k'][0]; e = np.array([(x, min(max(y, .006), h) * k) for x, y in q[1:-1]]); m = np.array([0, h * k * .5]); z0 = DUCT['z'][0]           # the black hole behind the lip, with the thin edge round it
    at = lambda p, z: d * (R + p[1]) + t * p[0] + np.array([0, 0, z + lean(p[1] / k)]); rows = [(1., 0.), (.90, .002), (.84, .050), (0., .055)]
    ring_ = np.concatenate([e, e[:1]]); W = np.array([[at(m + (p - m) * f, z0 + dz) for p in ring_] for f, dz in rows]); U = np.array([[(.02 * j, .004 * n) for n in range(len(ring_))] for j in range(len(rows))]); p = add(Patch(f'hole{i}', W, U, 'hole')); nz = np.cross(W[1, 0] - W[0, 0], W[0, 1] - W[0, 0])[2]; p.flip = bool(nz > 0)
    b = W_end = np.array([d * (R + (y if y < .007 else y * DUCT['k'][-1])) + t * x + np.array([0, 0, DUCT['z'][-1]]) for x, y in q]); c_ = np.repeat((d * (R - .01) + np.array([0, 0, DUCT['z'][-1] + .10]))[None], len(b), 0); outward(add(Patch(f'close{i}', np.stack([b, lerp(b, c_, .6), c_]), np.array([[(3.16 + .05 * j, v) for v in u] for j in range(3)]), 'duct')))


def build():
    body()
    for k in range(4):
        a = (k + .5) * TAU / 4
        for name, *q in FINS: fin(name, *q, a)
        d = np.array([np.sin(a), np.cos(a), 0]); c = np.linspace(0, TAU, 9); e = np.stack([np.cos(c) * .014, np.sin(c) * .014], 1); n = np.array([np.cos(a), -np.sin(a), 0])      # the shaft the control fin turns on
        W = np.array([[d * f + n * x + np.array([0, 0, SHAFT + z]) for x, z in e] for f in (R - .006, R + .012)]); outward(add(Patch('shaft', W, np.stack([np.stack([SHAFT + e[:, 1], np.full(9, q)], 1) for q in (0, .018)]), 'tail')))
    if NAME == 'meteor':
        for i, g in enumerate(DUCT['a']): duct(i, g)


SKIN, HEAD, STEEL = rgb('aeb3b3'), rgb('8d9292'), rgb('7b7c7d')
TXT = {'irist': (('IRIS-T', .895, .034), ('LENKFLUGKOERPER', .565, .012), ('NICHT BERUEHREN', .44, .010), ('RAKETENMOTOR', 1.72, .012), ('SER 30-1187', 2.25, .011)),
       'meteor': (('METEOR', 1.185, .046), ('BVRAAM', 1.185, .018), ('NO STEP', .78, .013), ('ROCKET MOTOR', 2.12, .015), ('SER 0469', 2.52, .012))}


def paint(ch):
    H, W = ch.cov.shape; u, v = np.meshgrid((np.arange(W) + .5 - 3.5 * C.SS) / ch.s + ch.lo[0], (np.arange(H) + .5 - 3.5 * C.SS) / ch.s + ch.lo[1]); k = ch.name; ring = lambda z: [(z, -.1), (z, .7)]; around = lambda m, o=.5: [(i + o) * TAU * R / m for i in range(m)]
    band = lambda a, b: ((u >= a) & (u < b)).astype(np.float32); ir = NAME == 'irist'; soil = lambda q: ch.mul((1 + q * ch.noise(.05, 6, 1) + q * ch.noise(.35, 1.4, 2) + .6 * q * ch.noise(.008, 9, 3)).astype(np.float32))
    if k.startswith('body'):
        ch.col[:] = SKIN
        if ir: ch.mix(band(GLASS, .36), HEAD); ch.mix(band(GLASS - .004, GLASS + .014), rgb('b9b6ad')); ch.mix(band(-.1, GLASS - .003), rgb('191f22')); ch.mix(band(2.47, L + .1), STEEL, .5); J = [.18, .36, .70, 1.03, 2.47, 2.86]; Y, B = .735, 1.30
        else: ch.mix(band(-.1, .575), rgb('c3c3b9')); ch.mix(band(3.13, L + .1), STEEL, .5); J = [.575, .95, 1.36, 2.02, 3.13, 3.55]; Y, B = .98, 1.40
        ch.mix(band(Y, Y + .026), rgb('c9a21c'), .95); ch.mix(band(B, B + .024), rgb('6d4a2c'), .95); soil(.035); ch.mix(np.clip(ch.noise(.03, 12, 4) - .45, 0, 1).astype(np.float32) * .28, rgb('4d4c49'))
        ch.mix(ch.lines([ring(z) for z in J], .0045), BLACK, .55); ch.mix(ch.dots([(z + s, y) for z in J[1:-1] for s in (-.016, .016) for y in around(10)], .0036), BLACK, .5)
        if ir: ch.mix(ch.lines([[(1.10, y), (2.09, y)] for y in around(4)], .010), BLACK, .3)
        for t, z, h in TXT[NAME]:
            for a in (90, 270):
                if (z < JOINT) == (k == 'bodyA'): stamp(ch, C.text(t, rgb('b3261e') if t.startswith('N') else rgb('24262a'), h=90), z, a - (26 if t == 'BVRAAM' else 0) * (1 if a == 90 else -1), h, .88)
        ch.mix(smooth(L - .12, L, u).astype(np.float32) * np.clip(.6 + .5 * ch.noise(.03, 5, 6), 0, 1).astype(np.float32), rgb('33302d'), .7)
    elif k in ('wing', 'tail'):
        ch.col[:] = SKIN if k == 'wing' else rgb('969a9b'); soil(.04); h = {q[0]: q[5] for q in FINS}[k]; ch.mix(ch.lines([[(-1, h - .003), (9, h - .003)]], .004), WHITE, .30); ch.mix(np.clip(1 - v / .010, 0, 1).astype(np.float32), BLACK, .4)
        if k == 'tail': ch.mix(ch.dots([(SHAFT + x, .036 + y) for x in (-.018, .018) for y in (0, .026)], .0036), BLACK, .5)
    elif k == 'duct':
        ch.col[:] = rgb('a3a7a7'); soil(.04); ch.mix(smooth(1.66, 1.56, u).astype(np.float32), rgb('77736c'), .7); ch.mix(ch.lines([ring(z) for z in (1.72, 2.36, 3.02)], .0045), BLACK, .45); ch.mix(ch.dots([(z, y) for z in np.arange(1.78, 3.0, .085) for y in (.040, .215)], .0034), BLACK, .45)
    elif k == 'hole': ch.col[:] = rgb('0e0f10'); ch.mix((u < .012).astype(np.float32), rgb('77736c'))
    elif k == 'end': r = np.hypot(u, v); ch.col[:] = rgb('2a2725'); ch.mix((r > .055).astype(np.float32), rgb('6a645d')); ch.mix((r < .020).astype(np.float32), rgb('0c0b0a'))


if __name__ == '__main__':
    C.setup(atlas={NAME: None}, dens={'end': .7, 'wing': .8, 'tail': .8, 'duct': .8, 'hole': .5}, paint=paint, size=512, dmax=420); forge.main(sys.argv[2:], NAME, build, look=(0, 0, L / 2))
