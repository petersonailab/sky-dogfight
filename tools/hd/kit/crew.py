"""Ejection seat and pilot, laid out once and moved to where they are needed (o: x, y, z in metres)."""
import numpy as np
from .geom import PATCHES, outward
from .bits import one, tube, ball, slab


def seat(o=(0, 0, 0)):
    """reclined ejection seat: back, pan, head box with the parachute, rails, handle"""
    n0 = len(PATCHES)
    slab('pan', (0, .05, 4.06), (.36, .16, .46), 'seat', rot=8, bevel=.02); slab('pancush', (0, .135, 4.04), (.33, .05, .42), 'cushion', rot=8, bevel=.02)
    slab('back', (0, .33, 4.345), (.33, .11, .62), 'seat', rot=108, bevel=.02); slab('headbox', (0, .675, 4.47), (.27, .24, .32), 'seat', rot=14, bevel=.035); slab('headpad', (0, .665, 4.305), (.19, .15, .05), 'cushion', rot=14, bevel=.02)
    for s in (1, -1): slab('seatrail', (s * .172, .33, 4.42), (.03, .06, .72), 'metal', rot=108, bevel=.008); slab('horn', (s * .150, .70, 4.42), (.04, .15, .16), 'black', rot=14, bevel=.015)
    tube('handle', [(-.05, .15, 3.82), (-.045, .20, 3.80), (.045, .20, 3.80), (.05, .15, 3.82)], .011, 'yellow', 6, up=(0, 0, 1))
    if any(o): move(n0, o)


def move(n0, o):
    for p in PATCHES[n0:]: p.P = p.P + np.asarray(o, float)


def pilot(o, arms, hands):
    """o is measured from a seat 0.27 m further aft than the one above; arms: polylines from the shoulder to the hand, hands: their middles"""
    n0 = len(PATCHES)
    # torso: stacked ellipses from the hips to the neck, leaning back with the seat
    T = [(.14, 4.42, .165, .115), (.22, 4.435, .172, .118), (.32, 4.46, .185, .122), (.42, 4.49, .205, .125), (.50, 4.51, .205, .115), (.545, 4.52, .150, .095), (.575, 4.525, .075, .070), (.61, 4.525, .062, .065)]
    a = np.radians(np.linspace(0, 360, 15)); P = np.array([np.stack([w * np.sin(a), np.full(15, y), z - d * np.cos(a)], 1) for y, z, w, d in T]); outward(one('torso', P, 'suit'))
    slab('vest', (0, .40, 4.375), (.27, .26, .06), 'harness', rot=-14, bevel=.02); slab('oxy', (.06, .36, 4.35), (.07, .09, .05), 'black', bevel=.01)
    for s in (1, -1): tube('strap', [(s * .07, .53, 4.42), (s * .085, .44, 4.355), (s * .07, .30, 4.335)], .016, 'harness', 5, flat=1.6)
    # legs to the pedals
    for s in (1, -1): tube('leg', [(s * .095, .17, 4.36), (s * .125, .215, 4.13), (s * .13, .225, 3.95), (s * .115, .10, 3.80), (s * .10, -.06, 3.68)], [.088, .080, .066, .052, .045], 'suit', 8); slab('boot', (s * .10, -.10, 3.62), (.085, .08, .24), 'boot', bevel=.02)
    # head: helmet, visor, oxygen mask with hose
    c = np.array([0, .700, 4.475]); ball('helmet', c, (.125, .137, .150), 'helmet', 16, 10, rot=0); ball('visor', c + [0, .006, -.006], (.129, .128, .155), 'visor', 12, 6, lat=(-14, 44), lon=(-72, 72)); ball('visorcover', c + [0, .012, -.002], (.131, .134, .157), 'helmet', 12, 5, lat=(40, 74), lon=(-62, 62)); ball('mask', c + [0, -.068, -.118], (.052, .058, .062), 'mask', 10, 7)
    tube('hose', [(0, .60, 4.33), (.03, .52, 4.31), (.07, .43, 4.32), (.10, .33, 4.35)], .017, 'mask', 6); ball('ear', c + [.118, -.02, .005], (.022, .045, .045), 'dark', 8, 5, mirror=True)
    move(n0, o)
    for a, h in zip(arms, hands): tube('arm', a, [.062, .058, .050, .042, .034], 'suit', 8); ball('hand', h, (.036, .036, .05), 'glove', 8, 5)
