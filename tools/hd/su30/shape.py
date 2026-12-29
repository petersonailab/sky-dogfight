"""Su-30SM: the shape of the airframe. Nose, wings, engine bays, tail booms and sting are the Su-27's, whose file is run first; given here is what differs: the
long canopy over two seats with the high back behind it, and strakes that end in a wall beside the canards.

Measured on a photograph of the aircraft "38" of the Russian Naval Aviation (its camera worked out from known points of the airframe, see tools/hd/su27) and on
drawings in side, plan and front view; the photograph decided about places along the fuselage, the drawings about heights."""
import os
from kit import like
exec(like('su27', 'shape'))
_F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'su27', 'shape.py')

ZG1, ZGR, ZCE = 6.85, 6.70, 9.15                 # rear end of the glass, where its lower edge leaves the side, where the fairing behind the canopy has become one with the back
ZCH = 7.50                                       # rear edge of the canopy's frame: here the paint charts of the front end

TOP = {**{z: y for z, y in TOP.items() if z < 3.3 or z > 12.1}, 3.41: 1.254, 3.6: 1.360, 3.94: 1.537, 4.26: 1.692, 4.45: 1.778, 4.75: 1.899, 5.1: 2.021, 5.4: 2.108, 5.65: 2.167, 5.9: 2.210, 6.2: 2.241, 6.5: 2.256, 6.85: 2.258, 7.2: 2.243, 7.5: 2.208,
       7.9: 2.134, 8.3: 2.044, 8.6: 1.970, 9.1: 1.842, 9.5: 1.740, 10.1: 1.590, 10.7: 1.447, 11.05: 1.370, 11.5: 1.285, 12.0: 1.202}
HALF_W = {**{z: w for z, w in HALF_W.items() if z < 4.8 or z > 11}, 5.2: .715, 5.7: .765, 6.3: .815, 6.85: .850, 7.5: .872, 8.0: .872, 8.5: .862, 9.0: .848, 9.6: .828, 10.1: .808, 10.62: .785}
WIDE_Y = {**{z: y for z, y in WIDE_Y.items() if z < 6.5}, 7.0: .446, 7.5: .452, 7.95: .465, 8.4: .475, 9.0: .490, 9.6: .515, 9.9: .555, 10.2: .600, 10.4: .618, 10.62: .618}
DECK_T = {**{z: y for z, y in DECK_T.items() if z < 4.2}, 4.66: 1.430, 5.2: 1.535, 5.7: 1.632, 6.3: 1.722, 6.85: 1.780, 7.2: 1.798, 7.5: 1.806, 8.0: 1.814, 9.15: 1.826}
N_UP = {0: 2., 2.67: 2., 3.41: 2.2, 4.6: 2.5, 5.7: 2.6, 6.85: 2.6, 7.5: 2.45, 8.3: 2.3, 9.0: 2.3, 9.6: 2.5, 10.2: 2.8, 10.7: 2.9, 11.3: 2.8, 12.5: 2.3, 14.1: 2.}
CAN_W = {**{z: w for z, w in CAN_W.items() if z < 5.3}, 5.7: .467, 6.2: .460, 6.6: .447, 6.85: .432, 7.2: .396, 7.5: .356, 8.0: .315, 9.15: .260}
CAN_Y = {3.41: 1.16, 3.6: 1.10, 4.0: 1.12, 4.6: 1.21, 5.1: 1.29, 5.7: 1.42, 6.2: 1.53, 6.85: 1.65, 7.2: 1.69, 7.5: 1.71, 9.15: 1.72}
CAN_N = {3.41: 2., 3.7: 2.1, 4.4: 2.15, 5.7: 2.2, 6.85: 2.2, 7.5: 2.4, 9.15: 2.3}
EDGE_X = {**{z: x for z, x in EDGE_X.items() if z < 3.9}, 4.0: .745, 4.6: .815, 5.27: .912, 6.0: 1.040, 6.5: 1.118, 6.9: 1.208, 7.2: 1.325, 7.45: 1.490, 7.65: 1.650, 7.82: 1.780, 7.95: 1.862, 8.05: 1.868, 8.4: 1.860, 8.8: 1.850, 9.3: 1.832, 9.6: 1.828, 9.85: 1.846, 10.05: 1.880, 10.2: 1.930, 10.3: 1.977, 10.40: 2.043}
EDGE_H = {7.50: 0., 7.65: .008, 7.82: .024, 7.95: .040, 8.4: .085, 9.0: .110, 9.6: .105, 9.9: .072, 10.15: .034, 10.30: .012, 10.40: 0.}          # half the height of the wall in which the strake ends
_t.update({k: K(v) for k, v in dict(top=TOP, w=HALF_W, yw=WIDE_Y, vt=DECK_T, nu=N_UP, cw=CAN_W, cy=CAN_Y, cn=CAN_N, ex=EDGE_X, eh=EDGE_H).items()})
_edge = edge
# the tail booms end behind the fins: a slot, then a wedge that slopes down to the tailplane and draws together to a point beside its axis
ZB = 18.20
FAIR = dict(FAIR, x=K({9.55: 1.58, 10.0: 1.63, 10.62: 1.70, 11.5: 1.745, 12.2: 1.775, 13: 1.845, 14: 1.935, 15: 2.000, 15.71: 2.022, 16.3: 2.045, ZB: 2.050, 18.47: 2.105, ZN: 2.190}), a=K({9.55: .10, 10.0: .145, 10.62: .205, 11.5: .260, 12.2: .285, 13: .295, 14: .265, 15: .205, 15.71: .178, 16.3: .200, ZB: .191, 18.47: .140, ZN: .042}),
            y=K({9.55: .50, 10.62: .45, 13: .40, 15: .34, 16: .32, ZB: .286, 18.48: .175, ZN: .075}), t=K({14.0: .55, 14.7: .640, 15.2: .690, 15.72: .690, 16.2: .665, 17: .615, 18: .545, ZB: .530, 18.48: .325, ZN: .110}))
BOOM_E = lambda z: lerp(.25, .02, float(smooth(ZB, 18.45, z)))
_deck = deck


def deck(z, X, Y):
    if z <= ZB: return _deck(z, X, Y)
    h, un, bot = float(_t['dy'](z)), float(_t['un'](z)), float(_t['bot'](z)); g = (z - ZB) / (ZN - ZB); r = .05 * (1 - g); return d_poly(X, Y, softened([(-.3, h), (1.2, h), (1.70, lerp(h, .16, g)), (lerp(2.10, 2.17, g), lerp(h - .02, .085, g)), (lerp(2.10, 2.17, g), un), (1.2, un), (.55, bot), (-.3, bot)], [0, 0, 0, r, r, 0, 0, 0]))


_core, _canopy = core, canopy_d


def core(z, X, Y):
    """the body between the strakes; behind the canopy its shoulders and the fairing on them change into one round back"""
    d = _core(z, X, Y)
    if not ZCH < z < ZCE: return d
    y, b = float(_t['yw'](z)), float(_t['bot'](z)); return lerp(smin(d, _canopy(z, X, Y), .035), d_super(X, Y, 0, y, float(_t['w'](z)), float(_t['top'](z)) - y, y - b, float(_t['nu'](z)), float(_t['nd'](z))), float(smooth(ZCH, ZCE, z)))


def canopy_d(z, X, Y): return _canopy(z, X, Y) if z <= ZCH else np.full(np.broadcast(X, Y).shape, 9.)
def canopy_k(z): return .020 + .015 * float(smooth(7., ZCH, z))


def edge(z):
    """the outer edge (see su27/shape.py): beside the canard it is a wall"""
    if not ZCH < z < 10.40: return _edge(z)
    y, h = float(_t['yw'](z)), float(_t['eh'](z)); return float(_t['ex'](z)), y + h, y - h


SILL = {**{z: x for z, x in SILL.items() if z < 5.3}, 5.7: .486, 6.2: .478, 6.6: .464, 6.85: .448, 7.2: .414, 7.5: .376, 9.15: .30}
GLASS_Y = {3.61: 1.236, 3.8: 1.247, 4.2: 1.280, 4.66: 1.348, 5.2: 1.448, 5.7: 1.556, 6.2: 1.676, 6.6: 1.776, 6.85: 1.840}          # the frame below the glass is 8 to 10 centimetres high
GLASS_R = {6.70: .447, 6.76: .434, 6.80: .414, 6.825: .386, 6.840: .345, 6.8465: .290, 6.849: .215, 6.8497: .12, 6.85: 0.}
BRAKE_X = {7.5: .388, 8.0: .400, 8.6: .450, 9.2: .535, 9.55: .572, 10.5: .592, 11.3: .575, 12.0: .525, 12.6: .462, 13.2: .395, 14: .300, 15: .235, 18.75: .200}
_x.update({k: K(v) for k, v in dict(s=SILL, gy=GLASS_Y, gr=GLASS_R, h=HOLLOW_X, a=BRAKE_X).items()})
