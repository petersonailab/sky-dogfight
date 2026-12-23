"""F-14A: all parts of the airframe as patches (kit/geom.py)."""
import numpy as np
import shape as S
from shape import K, smooth, lerp, _t, _n, ZI, ZD, ZG, ZW, ZX, ZP, ZN, ZEND
from kit import geom as G
from kit.geom import PATCHES, Patch, add, both, box, fan, at, cross_x, foil, tail_edge

# ---------------------------------------------------------------- rows (z); neighbouring patches use the same ones, so that no gaps appear
R_NOSE = [0, .006, .018, .038, .07, .115, .175, .25, .35, .5, .68, .88, 1.1, 1.33, 1.57, 1.8, 2.02, 2.29, 2.5, 2.7, S.ZWS]
R_COCK = [S.ZWS, 2.842, 2.86, 2.878, 2.892, 2.896, 2.905, 2.92, 2.94, 2.97, 3.0, 3.05, 3.10, 3.17, 3.25, 3.4, 3.58, 3.76, 3.92, 4.07, 4.25, 4.5, 4.75, 5.0, 5.25, 5.43, 5.55, 5.75, ZI]
R_HUMP = [ZI + 1e-4, 6.075, 6.11, 6.18, 6.3, 6.5, 6.75, ZG, 7.15, 7.22, 7.28, 7.33, 7.37, 7.40, 7.42, 7.432, 7.438, 7.5, S.ZCR]
R_TOP = [S.ZCR, 7.85, 8.1, 8.35, 8.6, 8.8, ZD, 9.3, 9.6, 9.9, 10.2, 10.42, ZW]
R_SLOT = [ZW, 10.64, 10.73, 10.87, 11.0, 11.2, 11.45, 11.7, 11.95, 12.25, 12.5, ZX]
R_PLATE = [ZX + .002, 12.95, 13.2, 13.45, 13.7, ZP]
R_BACK = [ZP + .002, 14.1, 14.3, 14.55, 14.8, 15.05, 15.3, 15.6, 15.9, 16.2, 16.5, 16.82, 17.1, 17.35, 17.55, ZN]
R_TAIL = [ZN, 17.93, 18.2, 18.5, 18.75, 18.9, 19.0, 19.035, ZEND]


# ---------------------------------------------------------------- chart coordinates across the body (see kit/geom.py loft); along it: z
def _v0(): return S.outline(ZI)[2]['E'] - S.outline(ZI + 1e-4)[2]['H']
V0 = _v0()
def c_front(z, f, t): return f['E'] - t if z <= ZI + 1e-9 else V0 + f['H'] - t              # nose and cockpit, upwards from the widest point; the hump beside the canopy goes on from there
def c_side(z, f, t): return f['W'] - t                                                       # fuselage under the roof
def c_top(z, f, t): return S._hf(z) + t - f['H']                                             # upper side: about the distance from the centre line
def c_under(z, f, t): return t - f['C']                                                      # from the crease between glove and nacelle: outwards negative, down the nacelle positive
def c_inner(z, f, t): return f['B'] - t                                                      # tunnel, from its centre line up to the lowest point of the nacelle
def c_tail(z, f, t): return t


def loft(zs, groups, chart): return G.loft(zs, groups, S.outline, chart)


def wall_x(z, y):
    """outer face of the intake's outer wall"""
    t = np.radians(_n['t'](z)); return _n['x'](z) + _n['a'](z) * np.cos(t) - (y - _n['y'](z) - _n['a'](z) * np.sin(t)) * np.tan(t)


def body():
    F, U = loft(R_NOSE + R_COCK[1:], [('G', 'H', 11), ('H', 'E', 5), ('E', 'B', 16)], c_front)
    A, UA = loft(R_HUMP, [('G', 'H', 11)], c_front); B, UB = loft(R_HUMP, [('H', 'P', 7), ('P', 'E', 12)], c_top)
    F[-1, :12] = A[0]; U[-1, :12, 1] = UA[0, :, 1]; both('front', F, U, 'front'); both('hump', A, UA, 'front'); both('roof', B, UB, 'top')
    T, UT = loft(R_TOP + R_SLOT[1:] + R_PLATE, [('T', 'H', 11), ('H', 'P', 7), ('P', 'E', 12)], c_top); T[0, 11:] = B[-1]; both('top', T, UT, 'top')
    C, UC = loft(R_BACK, [('T', 'H', 2), ('H', 'P', 11), ('P', 'E', 11)], c_top); C[0, :, 2] = ZP; both('back', C, UC, 'back')
    # below: the fuselage under the roof, the lower side of the glove, the body's side and the shelf
    z0 = R_HUMP + [z for z in R_TOP[1:] if z <= ZD]; z0[-1] = ZD - 1e-4; D, UD = loft(z0, [('C', 'Q', 5), ('Q', 'R', 2), ('R', 'W', 5), ('W', 'B', 16)], c_side); D[0, 12:] = F[-1, 16:]; D[-1, :, 2] = ZD; both('side', D[:, 7:], UD[:, 7:], 'front'); both('ceil', D[:, :8], D[:, :8, [2, 0]], 'ceil', split=False)
    z1 = R_HUMP + R_TOP[1:] + R_SLOT[1:]; E, UE = loft(z1, [('E2', 'C', 9)], c_under); m = np.array(z1) < ZD - 1e-6; E[m, -1, 0] = np.minimum(E[m, -1, 0], wall_x(E[m, -1, 2], E[m, -1, 1]) - .012)
    k = [i for i, z in enumerate(z1) if z <= ZW]; top = np.concatenate([B[:, -1], T[1:, -1]]); E[k, 0] = top[k]
    P, s, f = S.outline(R_PLATE[0]); i = np.flatnonzero((s > f['E']) & (P[:, 1] < float(_t['sl2'](ZX))))[0]; E[-1, :, :2] = at(P, s, G.spread(P, s, s[i], f['C'], 9)); both('glove', E, UE, 'under', split=False)
    H, UH = loft(R_PLATE, [('E2', 'C', 11)], c_under); H[:, 0] = T[-len(R_PLATE):, -1]; H[0, :, 2] = ZX; both('flank', H, UH, 'under', split=False)
    I, UI = loft(R_BACK, [('E2', 'C', 11)], c_under); I[:, 0] = C[:, -1]; I[0, :, 2] = ZP; both('shelf', I, UI, 'under', split=False)
    # nacelle from the crease round to the tunnel
    zn = [z for z in R_TOP if z >= ZD] + R_SLOT[1:] + R_PLATE + R_BACK; N, UN = loft(zn, [('C', 'N', 14)], c_under); both('nac', N, UN, 'nac'); O, UO = loft(zn, [('N', 'R', 11), ('R', 'B', 5)], c_inner); O[:, 0] = N[:, -1]; both('inner', O, UO, 'inner', split=False)
    # front edge of the roof, slot of the wing, rear edge of the plate over the wing
    e = B[0]; W = np.stack([e, e * [1, 1, 1] - [0, float(_t['sl'](ZI)), 0]]); W[1, 0, 1] -= .01; both('lip', W, np.stack([W[..., 2] - np.array([[0], [.03]]), np.repeat(UB[:1, :, 1], 2, 0)], -1), 'top', flip=True)
    i0 = len(R_TOP) - 1; a = T[i0:i0 + len(R_SLOT), -1]; b = E[-len(R_SLOT):, 0]; W = np.stack([a, b]); both('slot', W, W[..., [2, 1]] * .3, 'dark', split=False, flip=True)
    P, s, f = S.outline(ZP); e = G.near(P, s, C[0, -1, :2], f['E']); m = np.flatnonzero(C[0, :, 0] < 2.18); u = np.concatenate([[cross_x(P, s, v, 0, f['E']) for v in C[0, m, 0]], np.linspace(cross_x(P, s, 2.18, 0, f['E']), e, 12)[1:]]); low = np.concatenate([C[0, m], C[0, np.round(np.linspace(m[-1] + 1, C.shape[1] - 1, 11)).astype(int)]])
    W = np.stack([np.c_[at(P, s, u), np.full(len(u), ZP)], low]); both('step', W, W[..., :2] * .3, 'step', split=False)
    # end of the nacelle round the nozzle
    q = np.concatenate([C[-1, 3:], I[-1, 1:], N[-1, 1:], O[-1, 1:16]]); cx, cy = float(_n['x'](ZN)), float(_n['y'](ZN)); an = np.arctan2(q[:, 1] - cy, q[:, 0] - cx); R = np.stack([cx + .57 * np.cos(an), cy + .57 * np.sin(an), np.full(len(an), ZN)], 1); W = np.stack([q, R]); both('end', W, W[..., :2] * .3, 'dark', split=False)
    # beaver tail
    J, UJ = loft([ZN + 2e-4] + R_TAIL[1:], [('T', 'E', 9), ('E', 'B', 9)], c_tail); both('tail', J, UJ, 'tail', split=False); fan('tail_end', J[-1].mean(0) * [0, 1, 1], J[-1], 'dark', flip=True)


# ---------------------------------------------------------------- air intakes
def ring(z, an, ins=0.0, top=None):
    """points of the nacelle's outline at z in the directions an (radians, in its own tilted frame: 0 outboard, 90 degrees up); ins: distance inside
    of it; top: greatest height in the tilted frame (the ramps)"""
    x, y, a, b, t, n = [float(_n[k](z)) for k in 'xyabtn']; a, b = a - ins, b - ins; c, s = np.cos(an), np.sin(an); r = (np.abs(c / a) ** n + np.abs(s / b) ** n) ** (-1 / n); u, v = r * c, r * s
    if top is not None: v = np.minimum(v, top)
    t = np.radians(t); return np.array(np.broadcast_arrays(x + u * np.cos(t) - v * np.sin(t), y + u * np.sin(t) + v * np.cos(t), z))


LIP_O = ([-.75, -.61, -.40, -.27, -.20, .42, .485, .56], [8.60, 8.60, 8.635, 8.64, 8.60, 6.60, 6.24, 6.12])       # front edge of the outer wall over the height ...
LIP_I = ([-.80, -.70, -.60, -.38, -.32, .30, .40, .56], [8.50, 8.49, 8.43, 8.43, 8.40, 6.33, 6.11, 6.09])           # ... and of the inner one
RAMP = K({6: .50, 6.3: .492, 7.5: .355, 8.55: .115, 8.8: .10, 9.4: .17, 10.4: .40, 11.0: .60})                       # height of the movable ramps in the tilted frame


def side_of(an):
    """0 on the inner wall of the intake, 1 on the outer wall, in between along the bottom and the top"""
    a, b = float(_n['a'](7.6)), float(_n['b'](7.6)); c, s = np.cos(an), np.sin(an); return .5 + .5 * np.clip(c / np.maximum(np.abs(s) * a / b, np.abs(c)), -1, 1)


def intake():
    # directions of the columns: where the body's outline at ZD passes, then up the outer wall and up the inner wall
    P, s, f = S.outline(ZD); x, y, a, b, t, n = [float(_n[k](ZD)) for k in 'xyabtn']; t = np.radians(t)
    q = np.concatenate([at(P, s, G.spread(P, s, f['C'], f['N'], 14)), at(P, s, G.spread(P, s, f['N'], f['R'], 11))[1:]]); d = q - [x, y]; an = np.arctan2(-d[:, 0] * np.sin(t) + d[:, 1] * np.cos(t), d[:, 0] * np.cos(t) + d[:, 1] * np.sin(t)); an = np.unwrap(an)
    up = np.radians(np.array([54.5, 51, 44, 34, 24])); up = up[up > an[0] + .03]; dn = np.radians(-360 + np.array([176, 166, 154, 144, 135, 128.5, 125.5])); dn = dn[dn < an[-1] - .03]; AN = np.concatenate([up, an, dn]); m0 = len(up); nk = 14; w = side_of(AN); yk = ring(7.6, AN)[1]
    # the corners of the front edge sit exactly on columns
    def edge(tab, on): k = np.flatnonzero(on); Y = [k_ if i in (0, len(tab[0]) - 1) else float(yk[k[np.argmin(np.abs(yk[k] - k_))]]) for i, k_ in enumerate(tab[0])]; return np.interp(yk, Y, tab[1])
    zl = edge(LIP_I, w < .02) * (1 - w) + edge(LIP_O, w > .98) * w; T = .016; Q = []; hi = np.where(yk > .2, RAMP(zl), 9.)
    for g in (0, .003, .010, .022, .04): Q.append([ring(z + g, k, T * (1 - np.sqrt(1 - (1 - min(g / .04, 1)) ** 2)), m) for z, k, m in zip(zl, AN, hi)])
    for g in (.12, .3, .55, .8, 1.): Q.append([ring(lerp(z + .04, ZD, g), k, 0., m) for z, k, m in zip(zl, AN, hi)])
    Q = np.array(Q); Q[-1, m0:m0 + len(q), :2] = q; per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array([ring(ZD, k) for k in AN]), axis=0), axis=1))]); per -= per[m0]; j = m0 + nk
    v = per.copy(); v[m0:m0 + len(q)] = np.concatenate([G.spread(P, s, f['C'], f['N'], 14), G.spread(P, s, f['N'], f['R'], 11)[1:]]) - f['C']; w = f['B'] - f['C'] - v; e = m0 + len(q) - 1; w[e:] = w[e] - (per[e:] - per[e])
    # both walls go on up into the roof
    def up_to_roof(c): z = np.minimum(c[:, 2], ZP); y = lerp(_t['rf'](z), _t['rp'](z), np.clip((c[:, 0] - .45) / 1.35, 0, 1)) - .02; return np.stack([c[:, 0] - (y - c[:, 1]) * .1459, y, c[:, 2]], 1)
    a, b = up_to_roof(Q[:, 0]), up_to_roof(Q[:, -1]); v = np.concatenate([v[:1] - .1, v]); w = np.concatenate([w[:1], w, w[-1:] + .1]); Q = np.concatenate([a[:, None], Q, b[:, None]], 1); v = np.append(v, 0); j += 1
    both('box_o', Q[:, :j + 1], np.stack([Q[:, :j + 1, 2], np.repeat(v[None, :j + 1], len(Q), 0)], -1), 'nac'); both('box_i', Q[:, j:], np.stack([Q[:, j:, 2], np.repeat(w[None, j:], len(Q), 0)], -1), 'inner', split=False)
    # inside: walls with the ramps above, to the round face of the engine
    tp = np.radians(np.linspace(-240, -300, 9)); A2 = np.concatenate([AN, tp, AN[:1] - 2 * np.pi]); u = side_of(tp); zl = np.concatenate([zl, zl[-1] * (1 - u) + zl[0] * u, zl[:1]]); I = 2 * T + .004; R = []
    for g in (0, .010, .03): R.append([ring(z + g, k, T + (I - T) * np.sqrt(1 - (1 - min(g / .03, 1)) ** 2), float(RAMP(z)) - g * .1) for z, k in zip(zl, A2)])
    for g in (.08, .25, .5, .75, 1.): R.append([ring(lerp(z + .03, 8.72, g), k, I, float(RAMP(lerp(z + .03, 8.72, g)))) for z, k in zip(zl, A2)])
    R = [np.array(r) for r in R]
    e = R[0][len(AN) - 1:]; g = np.linspace(0, 1, len(e))[:, None]; h = b[0] * (1 - g) + a[0] * g; W = np.stack([h, e]); both('brow', W, np.stack([W[..., 2], np.repeat(np.linspace(0, .8, len(e))[None], 2, 0)], -1) - [0, .9], 'ductin', split=False, flip=True)
    cf = np.array([1.39, -.34]); rf = .465; zf = 12.0
    for g in (.2, .45, .7, 1.):
        z = lerp(8.72, zf, g); w_ = smooth(.15, 1, g); E = np.array([ring(min(z, 10.6), k, I, float(RAMP(min(z, 11)))) for k in A2]); E[:, 2] = z; d = E[:, :2] - cf; h = np.arctan2(d[:, 1], d[:, 0]); C = np.c_[cf[0] + rf * np.cos(h), cf[1] + rf * np.sin(h), np.full(len(h), z)]; R.append(E * (1 - w_) + C * w_)
    R = np.array(R); l = np.concatenate([np.zeros((1, len(A2))), np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2), 0)]); p = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array([ring(7.6, k) for k in A2]), axis=0), axis=1))]); both('duct', R, np.stack([R[..., 2], np.repeat(p[None], len(R), 0)], -1), 'ductin', split=False, flip=True)
    h = np.linspace(0, 2 * np.pi, 33); F = np.array([np.stack([cf[0] + r * np.cos(h), cf[1] + r * np.sin(h), np.full(33, z)], 1) for r, z in ((rf + .01, zf), (.30, zf - .01), (.16, zf - .02), (.10, zf - .10), (0, zf - .18))]); both('fan', F, F[..., :2] - cf, 'fan', split=False)
    # wedge that closes the gap between the fuselage and the intake
    W = []
    for g in np.append(1 - (1 - np.linspace(0, 1, 14)) ** 1.7, 1.002):
        yy = lerp(.42, -.5535, g); z = min(7.9 + (ZD - 7.9) * g ** .8, ZD); P, s, f = S.outline(min(z, ZD - 1e-4)); i = np.flatnonzero((s >= f['R']) & (P[:, 1] <= min(yy, at(P, s, f['R'])[1] - .001))); x0 = P[i[0], 0] - .012 if len(i) and g <= 1 else 0; k = np.radians(np.linspace(-240, -130, 60)); r = np.array([ring(z, v)[:2] for v in k]); x1 = float(np.interp(yy, r[::-1, 1], r[::-1, 0])) if yy > r[-1, 1] else r[-1, 0]; W.append([(lerp(x0, x1 + .012, h), yy, z) for h in (0, .33, .67, 1)])
    W = np.array(W); both('wedge', W, np.stack([W[..., 2], W[..., 0]], -1), 'wedge', split=False, flip=True)


# ---------------------------------------------------------------- wing (swept in the game: objects WingR, WingL)
XT = [9.03, 9.17, 9.29, 9.38, 9.48, 9.6, 9.7, 9.765]; ZT = [12.668, 12.74, 12.86, 12.99, 13.17, 13.45, 13.78, 14.03]        # leading edge of the wingtip


def wing_front(x):
    """leading edge; inside the glove an arc round the pivot, so that the root never shows"""
    z = S.wing_le(x); z = np.where(x > XT[0], np.interp(x, XT, ZT), z); d = np.abs(x - S.PIVOT[0]); return np.where((x < 2.97) & (d < .74), np.maximum(z, S.PIVOT[1] - np.sqrt(np.maximum(.74 ** 2 - d ** 2, 0))), z)


def wing_rear(x): return np.where(x < 2.57, np.interp(x, [2.21, 2.57], [13.42, 13.72]), S.wing_te(x))


XW = np.array([2.23, 2.40, 2.57, 2.78, 2.97, 3.15, 3.30, 3.6, 4.0, 4.5, 5.05, 5.7, 6.4, 7.1, 7.8, 8.4, 8.82, 9.03, 9.17, 9.29, 9.38, 9.48, 9.6, 9.7, 9.765])
FW = np.array([0, .0012, .005, .012, .024, .042, .07, .105, .15, .21, .28, .36, .44, .53, .62, .71, .80, .89, .95, 1.])


def wing_skin(x, z):
    u, l = S.wing_y(x, z); le, te = S.wing_le(x), S.wing_te(x); m = (u + l) / 2; h = (u - l) / 2; x = np.asarray(x, float)
    k = np.where(x > 9.03, np.sqrt(np.clip(1 - ((x - 9.03) / .748) ** 2, 0, 1)), 1.); f = np.clip((z - wing_front(x)) / np.maximum(te - wing_front(x), .02), 0, 1); h = np.where(x > 9.03, np.minimum(h, foil(np.maximum(f, 1e-9)) * .046) * k, h); return m + h, m - h


def wing():
    z = np.array([wing_front(XW) + g * (wing_rear(XW) - wing_front(XW)) for g in FW]); X = np.repeat(XW[None], len(FW), 0); u, l = wing_skin(X, z)
    for up in (True, False): P = np.stack([X, u if up else l, z], -1); both('wing_' + 'lu'[up], P, np.stack([X, z - S.wing_le(X)], -1), 'wing' + 'LU'[up], 'Wing', flip=not up, soft=('row0',))
    P = np.stack([X, u, z], -1); Q = np.stack([X, l, z], -1); W = np.stack([P[-1], Q[-1]]); both('wing_te', W, np.stack([W[..., 0], W[..., 2] - S.wing_le(W[..., 0])], -1), 'wingL', 'Wing'); W = np.stack([P[:, -1], Q[:, -1]]); both('wing_tip', W, W[..., [2, 1]] * .3, 'dark', 'Wing', split=False, flip=True); W = np.stack([P[:, 0], Q[:, 0]]); both('wing_root', W, W[..., [2, 1]] * .3, 'dark', 'Wing', split=False)


# ---------------------------------------------------------------- tailplanes
def stab_y(x): return -.20 - (x - 2.3) * np.tan(np.radians(3.65))
XS = np.array([2.30, 2.37, 2.46, 2.6, 2.9, 3.3, 3.8, 4.3, 4.65, 4.87, 4.98, 5.05, 5.092])
def stab_le(x): return np.interp(x, [2.29, 2.37, 2.46, 2.54, 2.9, 5.05, 5.095], [14.56, 14.73, 14.87, 15.0, 15.5, 18.02, 18.30])
def stab_te(x): return np.interp(x, [2.10, 2.40, 4.65, 4.87, 5.0, 5.06, 5.095], [17.68, 18.57, 19.03, 18.80, 18.60, 18.50, 18.31])


def stab():
    g = np.array([0, .002, .008, .02, .045, .085, .14, .21, .29, .38, .47, .56, .66, .76, .86, .94, 1.]); le, te = stab_le(XS), stab_te(XS); z = le + g[:, None] * (te - le); t = np.interp(XS, [2.3, 5.05, 5.092], [.150, .046, .012]); h = t * .5 * foil(g)[:, None] + .004 * tail_edge(g)[:, None]; X = np.repeat(XS[None], len(g), 0); y = stab_y(XS)
    U, L = np.stack([X, y + h, z], -1), np.stack([X, y - h, z], -1); both('stab_u', U, U[..., [2, 0]], 'stabU', 'Stab', soft=('row0',)); both('stab_l', L, L[..., [2, 0]], 'stabL', 'Stab', flip=True, soft=('row0',), split=False)
    for k, fl in ((0, False), (-1, True)): W = np.stack([U[:, k], L[:, k]]); both('stab_e', W, W[..., [2, 1]] * .3, 'skin', 'Stab', split=False, flip=fl)


# ---------------------------------------------------------------- fins, rudders, pods on the fin tips, ventral fins
def fin_le(y): return np.interp(y, [.44, .475, .55, .65, 2.80], [14.75, 15.0, 15.2, 15.35, 17.83])
def fin_te(y): return 18.295 + (y - .245) * .2746
def fin_hinge(y): return 17.11 + (y - .315) * .6464
def fin_x(y): return 1.40 + (y - .30) * .092
FIN_T = K({.2: .19, .6: .175, 1.5: .125, 2.6: .070, 2.85: .055})
YR0, YR1, YF = .30, 2.44, 2.79


def fin():
    def skin(y, z, s):
        le, te = np.minimum(fin_le(y), 15.35 + (y - .65) * 1.1535), fin_te(y); f = (z - fin_le(y)) / (te - fin_le(y)); q = np.clip((z - fin_le(y)) / .5, 0, 1); h = FIN_T(y) * .5 * foil(f) * np.where(y < .65, lerp(.35 + .65 * smooth(0, 1.6, z - fin_le(y)), 1, np.clip((y - .44) / .21, 0, 1)), 1) + .004 * tail_edge(f)
        return np.stack([fin_x(y) + s * h, np.broadcast_to(y, np.shape(z)), z], -1)
    g = np.array([0, .002, .008, .02, .045, .09, .15, .23, .33, .44, .56, .68, .8, .91, 1.]); h = np.array([0, .10, .28, .5, .72, .9, 1.]); y = np.array([.16, YR0 - .008, .44, .475, .55, .65, .9, 1.2, 1.5, 1.8, 2.1, 2.3, YR1 + .008, 2.62, YF])
    for s, c in ((1, 'finO'), (-1, 'finI')):
        sp = s > 0; z = np.array([fin_le(y) + q * (fin_hinge(y) - fin_le(y)) for q in g]); P = skin(y, z, s); both('fin' + c, P, P[..., [2, 1]], c, soft=('row0',), flip=sp, split=sp)
        yy = y[12:]; z = np.array([fin_hinge(yy) + q * (fin_te(yy) - fin_hinge(yy)) for q in h]); P = skin(yy, z, s); both('fintop' + c, P, P[..., [2, 1]], c, flip=sp, split=sp)
        yy = np.array([YR0, .6, .9, 1.2, 1.5, 1.8, 2.1, 2.3, YR1]); e = .009; hz = fin_hinge(yy) + e; z = np.array([hz + q * (fin_te(yy) - hz) for q in h]); P = skin(yy, z, s); both('rud' + c, P, P[..., [2, 1]], c, 'Rudder', flip=sp, split=sp)
    yy = y[:13]; z = fin_hinge(yy); W = np.stack([skin(yy, z, -1), skin(yy, z, 1)]); both('fin_spar', W, W[..., :2] * .3, 'dark', split=False)
    yb = np.full(len(h), YR1 + .008); z = fin_hinge(yb) + h * (fin_te(yb) - fin_hinge(yb)); W = np.stack([skin(yb, z, -1), skin(yb, z, 1)]); both('fin_under', W, W[..., [2, 0]] * .3, 'dark', split=False)
    yy = np.array([YR0, .6, .9, 1.2, 1.5, 1.8, 2.1, 2.3, YR1]); z = fin_hinge(yy) + .009; a, b = skin(yy, z, 1), skin(yy, z, -1); m = (a + b) / 2; r = (a - b)[:, 0] / 2
    N = np.array([m + np.stack([r * np.sin(t), 0 * r, -.9 * r * np.cos(t)], 1) for t in np.radians([90, 60, 30, 0, -30, -60, -90])]); both('rud_n', N, N[..., [2, 1]] * .3, 'dark', 'Rudder', split=False)
    for k, fl in ((YR0, False), (YR1, True)): yk = np.full(len(h), k); hz = fin_hinge(k) + .009; z = hz + h * (fin_te(k) - hz); W = np.stack([skin(yk, z, -1), skin(yk, z, 1)]); both('rud_e', W, W[..., [2, 0]] * .3, 'dark', 'Rudder', split=False, flip=fl)
    # pod on the tip: position lights, antennas at its rear end
    zs = np.array([17.80, 17.815, 17.85, 17.92, 18.02, 18.2, 18.5, 18.8, 18.96, 19.04, 19.085, 19.10]); w = np.array([.004, .020, .037, .052, .061, .066, .066, .063, .054, .040, .022, .004]); hh = np.array([.006, .030, .055, .078, .094, .104, .108, .108, .098, .072, .040, .006]); cy = np.interp(zs, [17.80, 18.0, 18.96, 19.10], [2.775, 2.745, 2.712, 2.722]); a = np.radians(np.linspace(90, -270, 21)); c, sn = np.cos(a), np.sin(a); r = (np.abs(c) ** 2.3 + np.abs(sn) ** 2.3) ** (-1 / 2.3)
    P = np.array([np.stack([fin_x(y0) + b * c * r, y0 + d * sn * r, np.full(21, z)], 1) for z, b, d, y0 in zip(zs, w, hh, cy)]); per = np.concatenate([[0], np.cumsum(np.hypot(np.diff(.066 * c * r), np.diff(.108 * sn * r)))]); both('pod', P, np.stack([P[..., 2], np.repeat(per[None], len(zs), 0)], -1), 'pod')
    # ventral fins under the nacelles
    q = np.array([0, .5, 1.]); zz = np.array([13.63, 13.75, 13.9, 14.05, 14.5, 15.1, 15.7, 16.3, 16.9, 17.3]); yb = np.interp(zz, [13.63, 13.75, 13.9, 14.05, 17.3], [-1.17, -1.33, -1.5, -1.605, -1.03]); yt = np.interp(zz, [13.63, 14.27, 15.05, 15.86, 16.58, 17.3], [-1.10, -1.11, -1.09, -1.05, -1.0, -.95]); f = (zz - 13.63) / 3.67; t = .5 * np.interp(f, [0, .04, .14, .4, .75, 1], [.006, .03, .05, .056, .04, .008]); x0 = 1.505
    for s, c in ((1, 'venO'), (-1, 'venI')): P = np.array([np.stack([x0 + (yt - lerp(yt, yb, k)) * .16 + s * t * (1 - .35 * k), lerp(yt, yb, k), zz], 1) for k in q]); both('ven' + c, P, P[..., [2, 1]], c, split=s > 0, flip=s > 0)
    P = np.array([np.stack([x0 + (yt - yb) * .16 + s * t * .65, yb, zz], 1) for s in (-1, 1)]); both('ven_b', P, P[..., [2, 0]] * .3, 'skin', split=False)


# ---------------------------------------------------------------- nozzles
def nozzle():
    n = 18; c0 = np.array([float(_n['x'](ZN)), float(_n['y'](ZN))]); c1 = np.array([1.49, -.355]); cen = lambda z: c0 + (c1 - c0) * np.clip((z - ZN) / (18.44 - ZN), 0, 1); an, lv = [], []
    for k in range(n):
        for u, l in ((0, 0), (.10, 1), (.90, 1)): an.append((k + u) * 360 / n); lv.append(l)
    an.append(360); lv.append(0); an = np.radians(np.array(an)); lv = np.array(lv)
    zs = np.array([ZN - .02, 17.77, 17.80, 17.802, 17.83, 17.86, 17.96, 18.10, 18.24, 18.36, 18.425, 18.44]); R = np.array([.624, .624, .622, .604, .606, .606, .594, .568, .530, .490, .465, .457]); dep = np.array([0, 0, 0, 0, .004, .014, .015, .015, .014, .013, .012, .011]); P = []
    for z, r, d in zip(zs, R, dep): c = cen(z); q = r - d + d * lv; P.append(np.stack([c[0] + q * np.cos(an), c[1] + q * np.sin(an), np.full(len(an), z)], 1))
    P = np.array(P); per = an * .6; both('noz', P, np.stack([np.concatenate([[0], np.cumsum(np.hypot(np.diff(zs), np.diff(R)))])[:, None].repeat(len(an), 1), np.repeat(per[None], len(zs), 0)], -1), 'noz', split=False, flip=True)
    zi = np.array([18.44, 18.437, 18.42, 18.30, 18.12, 17.95, 17.8, 17.55, 17.1, 16.6, 16.35]); Ri = np.array([.457, .446, .444, .468, .502, .530, .545, .555, .555, .55, .545]); I = []
    for k, (z, r) in enumerate(zip(zi, Ri)): c = cen(z); e = (lv - 1) * (.010 if k == 0 else .007 if k < 6 else 0); I.append(np.stack([c[0] + (r + e) * np.cos(an), c[1] + (r + e) * np.sin(an), np.full(len(an), z)], 1))
    I = np.array(I); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zi), np.diff(Ri)))]); both('noz_in', I, np.stack([np.repeat(s[:, None], len(an), 1), np.repeat(per[None], len(zi), 0)], -1), 'nozin', split=False, flip=True)
    a = an[::3]; c = cen(ZN); F = np.array([np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(len(a), z)], 1) for r, z in ((.545, 16.35), (.40, 16.39), (.26, 16.45), (.10, 16.66), (0, 16.74))]); both('holder', F, F[..., :2] - c, 'holder', split=False, flip=True)


def build():
    PATCHES.clear(); body(); intake(); wing(); stab(); fin(); nozzle(); return PATCHES
