"""Su-30SM: the airframe as patches: the Su-27's (../su27/airframe.py, which is run first) with taller fins and with canards at the ends of the strakes."""
from kit import like
exec(like('su27', 'airframe'))
from shape import ZCH

R_COCK = [S.ZWS, 3.413, 3.42, S.ZG0, 3.434, 3.442, 3.455, 3.475, 3.505, 3.55, 3.61, 3.70, 3.82, 3.95, 4.1, 4.26, 4.42, 4.58, 4.75, 4.95, 5.2, 5.4, 5.6, 5.8, 6.0, 6.2, 6.38, 6.55, S.ZGR, 6.76, 6.80, 6.825, 6.840, 6.8465, 6.849, 6.8497, S.ZG1, 6.90, 7.0, 7.12, 7.25, 7.38, ZCH]
R_MID = [ZCH, 7.58, 7.66, 7.74, 7.82, 7.89, 7.95, 8.03, 8.15, 8.3, 8.4, 8.5, 8.7, 8.85, 9.0, 9.2, 9.4, 9.55, 9.7, 9.85, 9.97, 10.05, 10.11, 10.2, 10.3, 10.40, 10.475]

R_AFT = [15.79, 15.93, 16.12, 16.4, 16.7, 17.0, 17.3, 17.6, 17.9, S.ZB, S.ZB + .015, 18.33, 18.47, 18.61, ZN]
BRAKE = (9.55, R_ROOT[10])                  # the air brake sits further back than on the single-seater
BOOM_C = (2.185, .070)


def wall():
    """the wall in which the strake ends beside the canard: flat there, rounded towards the wing"""
    zs = [z for z in R_MID if z <= 10.41]; v = np.linspace(1, -1, 7); P = []
    for z in zs: x, u, l = S.edge(z); h = (u - l) / 2; b = h * lerp(.25, .75, float(smooth(9.3, 10.1, z)) + 1 - float(smooth(7.8, 8.5, z))); P.append(np.stack([x + b * (1 - v ** 2), (u + l) / 2 + h * v, np.full(7, z)], 1))
    P = np.array(P); both('wall', P, P[..., [2, 1]] * .3, 'skin', split=False)


# ---------------------------------------------------------------- canards: all-moving, raised towards the tips; their front corner at the root is cut off
CX, CT, CY, CD, CZ = 1.905, 3.250, .500, .185, 9.15          # root, tip, height of the root, rise per metre, axis
CAN_G = np.array([0, .002, .008, .022, .05, .10, .17, .26, .36, .47, .58, .69, .80, .89, .96, 1.])
def can_le(x): return np.interp(x, [CX, 2.035, 3.205, CT], [8.445, 8.085, 9.655, 9.765])
def can_te(x): return np.interp(x, [CX, 3.14, 3.22, CT], [9.455, 10.135, 10.165, 10.135])
def can_h(x, z): f = np.clip((z - can_le(x)) / np.maximum(can_te(x) - can_le(x), 1e-6), 0, 1); return np.interp(x, [CX, 2.035, 3.0, CT], [.068, .070, .026, .010]) * .5 * foil(f) + .0025 * tail_edge(f)


def canard():
    x = np.array([CX, 1.945, 1.99, 2.035, 2.20, 2.40, 2.62, 2.85, 3.04, 3.14, 3.205, 3.23, CT]); X, Z = rows(x, can_le(x), can_te(x), CAN_G); H = can_h(X, Z); Y = CY + (X - CX) * CD; U, L = np.stack([X, Y + H, Z], -1), np.stack([X, Y - H, Z], -1)
    both('can_u', U, U[..., [2, 0]], 'canU', 'Canard', soft=('row0',)); both('can_l', L, L[..., [2, 0]], 'canL', 'Canard', flip=True, soft=('row0',), split=False)
    for a, b, fl in ((U[:, 0], L[:, 0], False), (U[:, -1], L[:, -1], True), (U[-1], L[-1], False)): edge('can_e', a, b, 'Canard', fl, 'skin')
    # its shaft, half hidden in the wall
    a = np.linspace(0, 2 * np.pi, 13); P = np.array([np.stack([np.full(13, q), CY + (q - CX) * CD + r * np.sin(a), CZ + r * 1.5 * np.cos(a)], 1) for q, r in ((1.80, .038), (1.95, .034), (2.05, .014))]); both('can_s', P, P[..., [0, 1]] * .3, 'dark', 'Canard', split=False)


# ---------------------------------------------------------------- fins, rudders with a slanted lower edge that reach back beyond the fin's foot, a pipe in the leading edge
FIN_T = K({.3: .155, .9: .150, 1.33: .140, 2.43: .108, 3.43: .076, 4.40: .050})
def fin_le(y): return 14.42 + (np.asarray(y, float) - .71) * .824
def fin_te(y): return 18.21 + (np.asarray(y, float) - .90) * .035
def fin_hinge(y): return 17.125 + (np.asarray(y, float) - .91) * .238
def fin_top(z): return 4.40 - (np.asarray(z, float) - 17.46) * .315          # the tip slopes down to the rear
YB, YT, SL, ZF = K({0: .91, 1: 1.08}), K({0: 3.24, 1: 3.29}), .008, 18.10          # lower and upper edge of the rudder along its chord, slot, rear edge of the fin's foot


def fin():
    g = np.array([0, .002, .008, .022, .05, .10, .18, .28, .40, .54, .68, .82, .93, 1.]); h = np.array([0, .10, .28, .5, .72, .9, 1.]); y = np.array([.42, YB(0) - SL, 1.25, 1.65, 2.05, 2.5, 2.9, YT(0) + SL]); w = (np.array([YB(0), 1.25, 1.65, 2.05, 2.5, 2.9, YT(0)]) - YB(0)) / (YT(0) - YB(0)); v = np.array([0, .25, .5, .75, .90, .965, .990, 1.]); lo, hi = YB(h), YT(h)
    along = lambda q, a: fin_hinge(q) + a * (fin_te(q) - fin_hinge(q))
    def above(q, z0, z1, base):          # rows of the part above the rudder: up to the sloping tip
        Y = np.zeros((len(q), len(v))); Z = np.zeros_like(Y)
        for i, a in enumerate(q):
            for j, b in enumerate(v):
                t = base[i] + b * 1.
                for _ in range(30): z = z0(t) + a * (z1(t) - z0(t)); t = base[i] + b * (fin_top(z) - base[i])
                Y[i, j], Z[i, j] = t, z
        return Y, Z
    YR = lo[:, None] + w[None] * (hi - lo)[:, None]; ZR = fin_hinge(YR) + .010 + h[:, None] * (fin_te(YR) - fin_hinge(YR) - .010); YL = np.stack([np.full(7, .42), lo - SL], 1); foot = lambda q, a: fin_hinge(q) + a * (ZF - fin_hinge(q)); ZL = foot(YL, h[:, None])
    for s, c in ((1, 'finO'), (-1, 'finI')):
        z = fin_le(y) + g[:, None] * (fin_hinge(y) - fin_le(y)); P = fin_skin(y, z, s); both('fin' + c, P, P[..., [2, 1]], c, soft=('row0',), flip=s > 0, split=s > 0); Y, Z = above(g, fin_le, fin_hinge, np.full(len(g), y[-1])); P = fin_skin(Y, Z, s); both('fint' + c, P, P[..., [2, 1]], c, soft=('row0',), flip=s > 0, split=s > 0)
        Y, Z = above(h, fin_hinge, fin_te, hi + SL); P = fin_skin(Y, Z, s); both('finr' + c, P, P[..., [2, 1]], c, flip=s > 0, split=s > 0); P = fin_skin(YL, ZL, s); both('finb' + c, P, P[..., [2, 1]], c, flip=s > 0, split=s > 0); P = fin_skin(YR, ZR, s); both('rud' + c, P, P[..., [2, 1]], c, 'Rud', flip=s > 0, split=s > 0)
    yy = y[1:]; z = fin_hinge(yy); a, b = fin_skin(yy, z, -1), fin_skin(yy, z, 1); W = np.stack([a, (a + b) / 2 - [0, 0, .035], b]); both('fin_spar', W, W[..., :2] * .3, 'dark', split=False)
    for q, z, fl in ((lo - SL, foot(lo - SL, h), True), (hi + SL, along(hi + SL, h), False)): edge('fin_slot', fin_skin(q, z, -1), fin_skin(q, z, 1), flip=fl)
    edge('fin_foot', fin_skin(YL[-1], ZL[-1], -1), fin_skin(YL[-1], ZL[-1], 1))
    for k, fl in ((0, False), (-1, True)): edge('rud_e', fin_skin(YR[:, k], ZR[:, k], -1), fin_skin(YR[:, k], ZR[:, k], 1), 'Rud', fl)
    a, b = fin_skin(YR[0], ZR[0], 1), fin_skin(YR[0], ZR[0], -1); m, r = (a + b) / 2, (a - b) / 2; k = np.linalg.norm(r, axis=1)[:, None]; N = np.array([m + r * np.sin(t) - [0, 0, 1.] * k * .55 * np.cos(t) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); both('rud_n', N, N[..., [2, 1]] * .3, 'dark', 'Rud', split=False)


ZSC = 14.470                                      # front of the pipe


def scoop():
    """a short pipe in the leading edge of the fin, close to its foot, open in front"""
    Z = ZSC + np.array([0, .004, .015, .06, .15, .25, .33, .372, .385]); R = np.array([.041, .046, .049, .050, .050, .049, .047, .040, .015]); y = .965 - (Z - ZSC) * .12; ring = lambda a: np.stack([XF + R[:, None] * np.cos(a), y[:, None] + R[:, None] * np.sin(a), np.repeat(Z[:, None], len(a), 1)], -1)
    for a, b, c in ((-90, 90, 'pale'), (90, 270, 'skin')): P = ring(np.radians(np.linspace(a, b, 8))); both('scoop', P, P[..., [2, 1]] * .3, c, split=False, flip=True)          # the outer side belongs to the light strip of the fin
    a = np.radians(np.linspace(-90, 270, 15)); P = np.array([np.stack([XF + r * np.cos(a), .965 + r * np.sin(a), np.full(15, z)], 1) for z, r in ((ZSC, .041), (ZSC + .003, .036), (ZSC + .09, .034))]); both('scoopi', P, P[..., [2, 1]] * .3, 'dark', split=False); fan('scoop_e', np.array([XF, .965, ZSC + .09]), P[-1], 'dark', flip=True)


def build():
    PATCHES.clear(); q = body(); wall(); intake(); wing(); stab(); canard(); fin(); scoop(); ventral(); return PATCHES
