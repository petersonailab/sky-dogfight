"""Exhaust nozzles of the jets, built by program. All round ones are made of the same parts, seen from behind: a ring that joins the aircraft, the
outer petals with their seals underneath, then inside the divergent flaps (seals on top of them), the throat, the convergent flaps, the
corrugated liner of the afterburner, the flame holder (rings and arms) and the last turbine stage with its cone.

Frame while building: metres, z aft, 0 = where the outer petals are hinged, the axis of the engine at x = y = 0. Built wide open
(afterburner); `close` moves the petals as the shaders of the game do (GLSL_NOZ in src/15_draw.js, keep the two alike)."""
import numpy as np
from kit import geom as G, bits as B
from kit.geom import Patch, PATCHES, add, lerp, smooth

# one entry per type of aircraft. n: petals; band: length of the ring in front of the petals; r0: its radius at the front; rh, l: radius of the hinge and length
# of the petals; ro, rc: radius of the exit outside, wide open and closed; rt, tc: throat, open and closed; zt: where it is (part of the petal length);
# rl: liner; deep: from the hinge to the flame holder; gap: part of the pitch that stays free between two petals at the hinge; bow: how far the petals bulge out
# at: the hinge in the frame of the game (x: right engine), lean: how much the axis drifts per metre (x, y); look: what the petals look like
# (see paint.py); ribs: profile across a petal [(place -1..1, height in mm)]; tip: how much narrower the petals are at the exit than they could be, so that
# more of the seals shows; tilt: how far the exit is tipped (aft per metre upwards); clips: blocks at the corners of the petals
# cover: a riveted plate on every petal (from, to: parts of its length, part of its width); latch: number of latches round the front of the ring
# fold: the petals are made of two rows with a crease between them (where: part of the length, radius there); turn: the nozzle swivels round a point of its axis
# (z of that point, radius of the ball it turns in, radius in front of the convergent flaps, where the ball begins that covers the gap to the liner: degrees)
# waist: how the petals narrow between hinge (1) and exit (0): (part of the length, width); comb: a ribbed dark block between the ends of the petals (from this part of the length on);
# slots: the ring in front is one of fine lamellae in two rows with a polished hoop behind them
# groove: between the ring in front and the petals runs a dark gap with a thin hoop behind it
# shroud: the ring in front is a long smooth casing with the double ring of the hinges at its end; flat where it meets the one of the other engine (this far from the axis)
# skirt: the front row is one of broad plates which reach forward of the hinge by this length and lie on top of the long petals, some shorter than others
RIB = {'spine': [(-1, -9), (-1, 0), (-.80, 1.5), (-.16, 2), (-.09, 9), (.09, 9), (.16, 2), (.80, 1.5), (1, 0), (1, -9)],
       'flat': [(-1, -8), (-1, 0), (-.86, 2), (0, 3), (.86, 2), (1, 0), (1, -8)],
       'thin': [(-1, -6), (-1, 0), (-.5, 1.5), (.5, 1.5), (1, 0), (1, -6)],
       'fold': [(-1, -8), (-1, 0), (-.93, 2), (-.10, 2.8), (-.06, 5), (.06, 5), (.10, 2.8), (.93, 2), (1, 0), (1, -8)],
       'strips': [(-1, -8), (-1, 0), (-.95, 1.5), (-.38, 2.5), (-.34, 4.5), (.34, 4.5), (.38, 2.5), (.95, 1.5), (1, 0), (1, -8)],
       'pads': [(-1, -8), (-1, 0), (-.94, 2.5), (-.84, 1), (0, 2), (.84, 1), (.94, 2.5), (1, 0), (1, -8)],
       'arch': [(-1, -15), (-1, -7), (-.90, -2.5), (-.66, 1.5), (0, 4), (.66, 1.5), (.90, -2.5), (1, -7), (1, -15)],
       'plain': [(-1, -8), (-1, 0), (-.5, 0), (0, 0), (.5, 0), (1, 0), (1, -8)]}
T = {
    'f15': dict(n=12, band=.47, r0=.602, rh=.594, l=.83, ro=.520, rc=.352, rt=.415, tc=.300, zt=.36, rl=.475, deep=1.10, gap=.09, bow=.016, look='f110', rib='spine', at=(.70, -.105, 6.81), lean=(0, 0)),
    'f16': dict(n=12, band=.17, r0=.585, rh=.575, l=.74, ro=.512, rc=.352, rt=.415, tc=.300, zt=.40, rl=.500, deep=1.05, gap=.03, bow=.018, look='f110n', rib='arch', at=(0, .096, 6.01), lean=(0, -.0135), waist=[(-.03, 1), (.10, .97), (.30, .74), (.48, .53), (.58, .38), (.65, .18), (.71, 0), (1, 0)], comb=.80, slots=True),
    'f14': dict(n=18, band=.13, r0=.618, rh=.604, l=.66, ro=.492, rc=.350, rt=.420, tc=.305, zt=.30, rl=.515, deep=1.15, gap=.10, bow=.026, look='tf30', rib='flat', at=(1.488, -.570, 8.07), lean=(0, .006)),
    'su27': dict(n=16, band=.30, r0=.572, rh=.547, l=.90, ro=.462, rc=.384, rt=.392, tc=.292, zt=.37, rl=.450, deep=1.10, gap=.045, bow=0, look='al41', rib='fold', at=(1.175, -.235, 8.08), lean=(0, 0), fold=(.37, .503), turn=(-.18, .572, .512, -13.5)),
    'su30': dict(n=16, band=.30, r0=.572, rh=.547, l=.90, ro=.462, rc=.384, rt=.392, tc=.292, zt=.37, rl=.450, deep=1.10, gap=.035, bow=0, look='al31', rib='strips', at=(1.175, -.235, 8.08), lean=(0, 0), fold=(.20, .528), turn=(-.18, .572, .512, -13.5), skirt=.150),
    'typhoon': dict(n=12, band=.59, r0=.525, rh=.462, l=.57, ro=.365, rc=.292, rt=.312, tc=.236, zt=.36, rl=.384, deep=.95, gap=.045, bow=.007, look='ej200', rib='flat', at=(.4875, -.108, 6.31), lean=(0, 0), shroud=.4875 - .004),
    'rafale': dict(n=10, band=.11, r0=.434, rh=.429, l=.46, ro=.394, rc=.292, rt=.322, tc=.240, zt=.34, rl=.372, deep=.85, gap=.035, bow=.008, look='m88', rib='plain', at=(.505, -.170, 5.80), lean=(-.025, 0), cover=(.10, .915, .74), latch=8),
    'm2000': dict(n=16, band=.14, r0=.592, rh=.590, l=.49, ro=.512, rc=.405, rt=.430, tc=.335, zt=.36, rl=.492, deep=1.10, gap=.024, bow=.011, look='m53', rib='flat', at=(0, .002, 6.39), lean=(0, .016), groove=True),
    'idf': dict(n=14, band=.09, r0=.408, rh=.404, l=.56, ro=.366, rc=.262, rt=.290, tc=.218, zt=.36, rl=.325, deep=.72, gap=.08, bow=.012, look='f125', rib='flat', at=(.4226, -.0362, 6.26), lean=(-.037, -.064)),
    'f4': dict(n=16, band=.10, r0=.472, rh=.466, l=.56, ro=.432, rc=.318, rt=.345, tc=.258, zt=.34, rl=.402, deep=1.05, gap=.05, bow=.010, look='j79', rib='pads', at=(.66, -.196, 4.535), lean=(0, -.0787), tilt=.0787, tip=.74, clips=True),
    'mig21': dict(n=18, band=.10, r0=.392, rh=.386, l=.52, ro=.362, rc=.285, rt=.318, tc=.250, zt=.34, rl=.345, deep=.85, gap=.10, bow=.004, look='r25', rib='thin', at=(0, .117, 4.98), lean=(0, 0)),
}
TAU = 2 * np.pi
EDGE = .017          # from the outside of the petals to the inside of the flaps at the exit


def fit(t):
    """numbers the game needs to move the petals: hinge, tip, hinge of the convergent flaps, throat (z); way of the tip and of the throat when closing (outwards, aft)"""
    zc, zt = -.10 * t['l'] / .8, t['zt'] * t['l']; a = lambda l, r0, r1: l - np.sqrt(max(l * l - (r1 - r0) ** 2, 0)); L = np.hypot(t['l'], t['rh'] - t['ro']); C = np.hypot(zt - zc, t['rl'] - t['rt'])
    return dict(z=[0., t['l'], zc, zt], tip=[t['rc'] - t['ro'], np.sqrt(L * L - (t['rh'] - t['rc']) ** 2) - t['l']], throat=[t['tc'] - t['rt'], np.sqrt(C * C - (t['rl'] - t['tc']) ** 2) - (zt - zc)])


MOVE = {'Petal': 1, 'Seal': 2, 'Flap': 3, 'Fseal': 4, 'Conv': 5, 'Ring': 6, 'Collar': 6}      # objects that move, with their number in the shaders (6: only swivels)


def turned(t, obj, P, v):
    """the nozzle turned up and to the side by the angles v (degrees)"""
    if 'turn' not in t or not MOVE.get(obj, 0) or not any(v): return P
    (a, b), o = np.radians(v), np.array([0, 0, t['turn'][0]]); q = P - o; x, y, z = q[..., 0], q[..., 1], q[..., 2]; y, z = y * np.cos(a) + z * np.sin(a), z * np.cos(a) - y * np.sin(a); x, z = x * np.cos(b) + z * np.sin(b), z * np.cos(b) - x * np.sin(b); return np.stack([x, y, z], -1) + o


def close(t, obj, P, k):
    """place of points of the object obj when the nozzle is closed by k (0..1)"""
    c = MOVE.get(obj, 0)
    if not c or c > 5 or not k: return P
    f = fit(t); w = TAU / t['n']; a = np.arctan2(P[..., 0], P[..., 1]); a = (np.floor(a / w) + .5) * w if c in (1, 3) else np.floor(a / w + .5) * w if c in (2, 4) else a; zh, ze, zc, zt = f['z']; B, Q = np.array(f['tip']), np.array(f['throat']); z = P[..., 2]
    if c < 3: d = np.clip((z - zh) / (ze - zh), 0, 1.05)[..., None] * B
    else: d = np.where((z < zt)[..., None], np.clip((z - zc) / (zt - zc), 0, 1)[..., None] * Q, Q + (B - Q) * np.clip((z - zt) / (ze - zt), 0, 1.05)[..., None])
    return P + np.stack([np.sin(a) * d[..., 0], np.cos(a) * d[..., 0], d[..., 1]], -1) * k


def ring(name, chart, zr, m, obj='Body', flip=False):
    """surface of revolution through the points (z, r), m columns, outside in front if the points run aft; chart: along the profile, around at the largest radius.
    Four quarters share one piece of the texture, every other one mirrored, so that it goes on without a joint"""
    q = np.array(zr, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); k = m // 4; b = np.linspace(0, TAU / 4, k + 1)
    for i in range(4): a = b + i * TAU / 4; add(Patch(f'{name}{i}', np.stack([q[:, 1:] * np.sin(a), q[:, 1:] * np.cos(a), np.repeat(q[:, :1], k + 1, 1)], -1), np.stack([np.repeat(s[:, None], k + 1, 1), np.repeat((b if i % 2 == 0 else b[::-1])[None] * q[:, 1].max(), len(q), 0)], -1), chart, obj, flip=flip))


def plate(name, chart, obj, a, z, r, w, prof, bend, flip=False):
    """one petal: centre line (z, r) with half widths w per row, profile across [(-1..1, height)], bent to the radius `bend` across; chart: along, across (metres)"""
    z, r, w = (np.asarray(x, float) for x in (z, r, w)); u, h = np.array([p[0] for p in prof], float), np.array([p[1] for p in prof], float) / 1000; t = w[:, None] * u; q = r[:, None] + h - (bend - np.sqrt(np.maximum(bend ** 2 - t ** 2, 0)))
    P = np.stack([q * np.sin(a) + t * np.cos(a), q * np.cos(a) - t * np.sin(a), np.repeat(z[:, None], len(u), 1)], -1); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(z), np.diff(r)))]); return add(Patch(name, P, np.stack([np.repeat(s[:, None], len(u), 1), t + np.sign(u) * np.maximum(-h, 0) * .5], -1), chart, obj, flip=flip))


def folded(t):
    """petals in two rows: short ones from the ring to a crease, long ones behind it whose rounded front ends lie on top of the others; the seals below them"""
    n, l, rh, ro = t['n'], t['l'], t['rh'], t['ro']; f, rf = t['fold']; pit = TAU / n; wh, we = rh * pit / 2 * (1 - t['gap']), t['rc'] * pit / 2 * .985; W = lambda s: lerp(wh, we, np.clip(s, 0, 1))
    def R(s): s = np.asarray(s, float); return np.where(s < f, rh + (rf - rh) * np.clip(s / f, 0, 1) ** 1.5, lerp(rf, ro, (s - f) / (1 - f)) + .006 * 4 * np.clip((s - f) / (1 - f), 0, 1) * (1 - np.clip((s - f) / (1 - f), 0, 1)))
    if t.get('skirt'): return skirted(t, R, W)
    a = np.array([-.03, .02, .14, .26, f + .02]); b = np.array([f - .060, f - .058, f - .045, f - .020, f + .02, .60, .82, .962, .990, 1.0]); c = np.array([.40, .42, .70, .90, .985, 1, 1, .985, .95, .89]); h = np.array([-.004, .0055, .0065, .007, .0065, .003, .001, 0, 0, 0])
    z = np.concatenate([b * l, [l + .0015, l - .001]]); q = np.concatenate([R(b) + h, [ro - .006, ro - EDGE - .001]]); w = W(b) * c; w = np.concatenate([w, [w[-1], w[-1] * .97]]); prof = RIB[t['rib']]; k = len(prof)
    for i in range(n):
        plate(f'front{i}', f'fro_{i % 4}', 'Petal', (i + .5) * pit, a * l, R(a), W(a), RIB['flat'], rh)
        p = plate(f'petal{i}', f'pet_{i % 4}', 'Petal', (i + .5) * pit, z, q, w, prof, rh); p.P[-2:, 0] = p.P[-2:, 1]; p.P[-2:, k - 1] = p.P[-2:, k - 2]
    s = np.array([-.02, .14, .27, f, .55, .76, .92, .985]); r = R(s) - .0085; w = R(s) * pit / 2 - W(s) + .013 + .012 * smooth(.6, .95, s)
    for i in range(n): plate(f'seal{i}', f'sea_{i % 2}', 'Seal', i * pit, np.append(s * l, l - .0012), np.append(r, ro - EDGE - .0045), np.append(w, w[-1]), [(-1, 0), (-.35, 0), (-.2, 3), (.2, 3), (.35, 0), (1, 0)], rh)


def skirted(t, R, W):
    """the same with broad plates in front (AL-31FP): their rear edges lie on the long petals"""
    n, l, rh, ro = t['n'], t['l'], t['rh'], t['ro']; f, rf = t['fold']; pit = TAU / n; k0 = t['skirt']; r0 = t['turn'][1]; prof = RIB[t['rib']]; k = len(prof)
    for i in range(n):
        e = f * l + (.030 if i % 4 != 2 else -.020); z = np.array([-k0, -k0 + .004, -k0 + .012, -.07, 0, .5 * e, e - .006, e]); r = np.interp(z, [-k0, 0, f * l, f * l + .04], [r0 + .013, rh + .016, rf + .011, rf + .004]); r[0] -= .017; r[-1] -= .009
        plate(f'front{i}', f'fro_{i % 4}', 'Petal', (i + .5) * pit, z, r, r * pit / 2 * (1 - .012 - .012 * (i % 2)), [(-1, -9), (-1, 0), (-.92, 1.5), (0, 2), (.92, 1.5), (1, 0), (1, -9)], r0)
    b = np.array([f - .110, f, .36, .55, .75, .90, .985, 1.0]); c = np.array([1, 1, 1, 1, 1, .99, .96, .90]); z = np.concatenate([b * l, [l + .0015, l - .001]]); q = np.concatenate([R(b), [ro - .006, ro - EDGE - .001]]); w = W(b) * c; w = np.concatenate([w, [w[-1], w[-1] * .97]])
    for i in range(n): p = plate(f'petal{i}', f'pet_{i % 4}', 'Petal', (i + .5) * pit, z, q, w, prof, rh); p.P[-2:, 0] = p.P[-2:, 1]; p.P[-2:, k - 1] = p.P[-2:, k - 2]
    s = np.array([f - .10, .30, .5, .75, .92, .985]); r = R(s) - .0085; w = R(s) * pit / 2 - W(s) + .013 + .012 * smooth(.6, .95, s)
    for i in range(n): plate(f'seal{i}', f'sea_{i % 2}', 'Seal', i * pit, np.append(s * l, l - .0012), np.append(r, ro - EDGE - .0045), np.append(w, w[-1]), [(-1, 0), (-.35, 0), (-.2, 3), (.2, 3), (.35, 0), (1, 0)], rh)


def petals(t):
    """outer petals, the seals under the gaps between them and the rim that joins them to the flaps inside"""
    if t.get('fold'): return folded(t)
    n, l, rh, ro = t['n'], t['l'], t['rh'], t['ro']; pit = TAU / n; s = np.array([-.03, .03, .18, .36, .54, .72, .88, .955, .988, 1.0] if not t.get('waist') else [-.03, .03, .12, .30, .46, .58, .65, .71, .85, .965, .99, 1.0]); c = np.ones(len(s)); c[-3:] = (.985, .94, .87) if not t.get('waist') else (1, .985, .96)
    r = lerp(rh, ro, s) + t['bow'] * 4 * np.clip(s, 0, 1) * (1 - np.clip(s, 0, 1)); wh = rh * pit / 2 * (1 - t['gap']); we = min(t['rc'] * pit / 2 * .985, wh) * t.get('tip', 1); W = lambda s: lerp(we, wh, np.interp(s, *np.array(t['waist']).T)) if t.get('waist') else lerp(wh, we, np.clip(s, 0, 1)); w = W(s) * (c if not t.get('clips') else 1); prof = RIB[t['rib']]; z = s * l
    # the rim: a rounded edge, then forward to the flaps inside
    zz = np.concatenate([z, [l + .0015, l - .001]]); rr = np.concatenate([r, [ro - .006, ro - EDGE - .001]]); ww = np.concatenate([w, [w[-1], w[-1] * .97]])
    for i in range(n):
        q = plate(f'petal{i}', f'pet_{i % 4}', 'Petal', (i + .5) * pit, zz, rr, ww, prof, rh); k = len(prof); q.P[-2:, 0] = q.P[-2:, 1]; q.P[-2:, k - 1] = q.P[-2:, k - 2]
    if t.get('clips'):
        for i in range(n):          # a dark block over each corner of the exit, half on the petal and half on the seal
            for sg in (1, -1): a = (i + .5) * pit + sg * we / ro; plate(f'clip{i}{sg}', 'cli', 'Petal', a, [l - .052, l - .050, l + .004, l + .006], [ro + .001, ro + .0075, ro + .0065, ro - .012], [.017, .0175, .0175, .016], [(-1, -7), (-1, 0), (1, 0), (1, -7)], rh)
    if t.get('cover'):
        a0, a1, f = t['cover']; q = np.array([a0 - .006, a0, lerp(a0, a1, .33), lerp(a0, a1, .67), a1, a1 + .008]); h = np.array([-.001, .0036, .0036, .0036, .0036, -.001]); e = lerp(rh, ro, q) + t['bow'] * 4 * q * (1 - q) + h
        for i in range(n): plate(f'cover{i}', f'cov_{i % 4}', 'Petal', (i + .5) * pit, q * l, e, np.interp(q, np.clip(s, 0, 1), w) * f, [(-1, -4.5), (-1, 0), (-.5, 0), (0, 0), (.5, 0), (1, 0), (1, -4.5)], rh)
    s = np.array([-.02, .2, .45, .7, .9, .965, .985]); r = lerp(rh, ro, s) + t['bow'] * 4 * np.clip(s, 0, 1) * (1 - np.clip(s, 0, 1)) - .0085; w = lerp(rh, ro, s) * pit / 2 - W(s) + .013 + .012 * smooth(.6, .95, s)
    if t.get('comb'):          # fins of the dark block: just below the edges of the petals, so that these can close over it
        a = np.array([t['comb'], t['comb'] + .004, .5 + t['comb'] / 2, .975, .985]); q = lerp(rh, ro, a) + t['bow'] * 4 * a * (1 - a) - .0085; h = (ro * pit / 2 - we) * .93; m = 9; prof = [(-1, -6)] + [(x + d, y) for x in np.linspace(-.88, .88, m) for d, y in ((-.075, -1.5), (-.045, 2.5), (.045, 2.5), (.075, -1.5))] + [(1, -6)]
        for i in range(n): plate(f'comb{i}', 'com', 'Seal', i * pit, a * l, q + [-.006, 0, 0, 0, -.006], [h] * 5, prof, rh)
    for i in range(n): plate(f'seal{i}', f'sea_{i % 2}', 'Seal', i * pit, np.append(s * l, l - .0012), np.append(r, ro - EDGE - .0045), np.append(w, w[-1]), [(-1, 0), (-.35, 0), (-.2, 3), (.2, 3), (.35, 0), (1, 0)], rh)


def flaps(t):
    """inside: divergent flaps, their seals (towards the fire), the convergent flaps"""
    n, l = t['n'], t['l']; f = fit(t); zc, zt = f['z'][2:]; pit = TAU / n; re = t['ro'] - EDGE; s = np.array([-.03, .12, .4, .7, .95, 1.0]); z = lerp(zt, l - .0015, s); r = lerp(t['rt'], re, s) + .010 * 4 * np.clip(s, 0, 1) * (1 - np.clip(s, 0, 1))
    w = lerp(t['tc'], t['rc'] - EDGE, np.clip(s, 0, 1)) * pit / 2 * .985
    for i in range(n): plate(f'flap{i}', f'flp_{i % 3}', 'Flap', (i + .5) * pit, z, r, w, [(-1, 7), (-1, 0), (-.5, 0), (0, 0), (.5, 0), (1, 0), (1, 7)], re, True)
    v = r * pit / 2 - w + .014
    for i in range(n): plate(f'fseal{i}', f'fse_{i % 2}', 'Fseal', i * pit, z, r - .0065, v, [(-1, 6), (-.9, 0), (-.22, 0), (-.12, -4), (.12, -4), (.22, 0), (.9, 0), (1, 6)], re, True)
    # one ring with folds: flaps and seals in turn
    b = np.array([-.12, .12, .16, .84, .88]) * pit; h = np.array([-.005, -.005, 0, 0, -.005]); s = np.array([0, .25, .55, .85, 1.0]); rl = t['turn'][2] if t.get('turn') else t['rl']; z = lerp(zc, zt + .004, s); r = lerp(rl, t['rt'], s) - .012 * 4 * s * (1 - s); q = r[:, None] + h * (s[:, None] > 0); g = s * np.hypot(zt - zc, rl - t['rt'])
    for i in range(n): a = b + i * pit; add(Patch(f'conv{i}', np.stack([q * np.sin(a), q * np.cos(a), np.repeat(z[:, None], 5, 1)], -1), np.stack([np.repeat(g[:, None], 5, 1), np.repeat(b[None] * rl, 5, 0)], -1), f'con_{i % 3}', 'Conv', flip=True))


def burner(t):
    """afterburner: liner, flame holder, turbine"""
    n, rl, d = t['n'], t['rl'], t['deep']; zc = fit(t)['z'][2]; zh = -d; zb = zh - .34 * rl / .5; k = rl / .5
    if t.get('turn'):          # the liner ends inside a ball which turns with the nozzle
        o, _, rj, e = t['turn']; R = np.hypot(rj, zc - o); w = np.radians(np.linspace(np.degrees(np.arctan2(zc - o, rj)), e, 6)); m = 3 * n; ring('collar', 'liner', [(o + R * np.sin(x), R * np.cos(x)) for x in w], m, 'Collar'); ring('wall', 'void', [(o - .135, R + .05), (o - .130, rl + .004)], m, 'Hot'); ring('lip', 'edge', [(o - .13, rl + .010), (o + .010, rl + .010), (o + .018, rl + .006), (o + .014, rl)], m, 'Hot'); ring('liner', 'liner', [(o + .014, rl), (o - .28, rl), (lerp(o, zh, .7), rl + .006), (zh, rl), (zb, rl * .97)], m, 'Hot')
    else: ring('liner', 'liner', [(zc + .006, rl - .001), (zc - .012, rl + .008), (zc - .03, rl + .008), (zc - .05, rl), (lerp(zc, zh, .5), rl + .006), (zh, rl), (zb, rl * .97)], 4 * (n if n > 11 else 12), 'Hot')
    ring('turbine', 'turb', [(zb, rl * .985), (zb - .01, rl * .62), (zb, .30 * rl), (zb + .03 * k, .29 * rl), (zb + .16 * k, .23 * rl), (zb + .27 * k, .13 * rl), (zb + .31 * k, .04 * rl), (zb + .315 * k, .002)], 36, 'Hot')
    for p in PATCHES[-4:]: p.UV = p.P[..., :2] * 1.0
    for j, (r, h) in enumerate(((.74 * rl, .019 * k), (.45 * rl, .016 * k))):       # gutters, open towards the fire
        ring(f'gutter{j}', 'holder', [(zh + .030 * k, r - h), (zh + .010 * k, r - h * 1.05), (zh - .045 * k, r), (zh + .010 * k, r + h * 1.05), (zh + .030 * k, r + h), (zh + .008 * k, r), (zh + .030 * k, r - h)], 36, 'Hot')
    m = {'al31': 11, 'tf30': 12, 'm53': 16, 'r25': 12, 'j79': 12}.get(t['look'], 16)
    for i in range(m):
        a = (i + .5) * TAU / m; e, s = np.array([np.sin(a), np.cos(a), 0]), np.array([np.cos(a), -np.sin(a), 0]); R = []
        for r in ((.27 * rl if i % 2 == 0 else .45 * rl), .985 * rl): R.append([e * r + s * (u * .0125 * k) + np.array([0, 0, zh + z * k]) for u, z in ((-1, .026), (-1, .008), (0, -.04), (1, .008), (1, .026), (0, .010), (-1, .026))])
        P = np.array(R); add(Patch(f'arm{i}', P, np.stack([np.repeat(np.array([[0.], [.7 * rl]]), 7, 1), np.repeat(np.array([[0, .02, .06, .10, .12, .14, .16]]), 2, 0) + .2], -1), 'holder', 'Hot'))


def casing(t):
    """profile (z, r) of the long casing in front of the petals of the EJ200"""
    r0, rh, b = t['r0'], t['rh'], t['band']; z = np.linspace(-b + .040, -.112, 7); k = (z - z[0]) / (z[-1] - z[0])
    return [(-b - .05, r0 - .012), (-b, r0 - .010), (-b + .004, r0), (-b + .030, r0 + .001), (-b + .034, r0 - .003)] + list(zip(z, lerp(r0 - .003, rh + .025, k ** 1.35))) + [(-.108, rh + .030), (-.098, rh + .030), (-.095, rh + .019), (-.085, rh + .019), (-.082, rh + .027), (-.060, rh + .025), (-.057, rh + .015), (-.046, rh + .015), (-.043, rh + .023), (-.006, rh + .016), (.006, rh + .012), (.011, rh + .006), (.011, rh - .014)]


def band(t):
    """ring in front of the petals; it starts inside the end of the fuselage"""
    if t.get('turn'):          # part of a ball, a raised edge, a ribbed ring, a groove; a thin bright lip on the aircraft closes the gap
        o, R, *_ = t['turn']; rh = t['rh']; m = 3 * t['n']; w = np.radians(np.linspace(-31, 3, 8)); q = [(o + R * np.sin(x), R * np.cos(x)) for x in w]; ring('ball', 'ball', q, m, 'Ring'); ring('back', 'void', [(z, x - .008) for z, x in q[::-2]], m, 'Ring')
        if t.get('skirt'): ring('band', 'void', [(o + .026, R - .006), (o + .100, R - .012), (0, rh - .002), (t['fold'][0] * t['l'], t['fold'][1] - .012), (t['fold'][0] * t['l'] + .002, t['fold'][1] - .040)], m, 'Ring')
        else: ring('band', 'band', [(o + .030, R - .004), (o + .034, R + .010), (o + .040, R + .013), (o + .058, R + .013), (o + .064, R + .009), (o + .066, R - .004), (o + .104, R - .006), (o + .106, R - .020), (o + .122, R - .021), (o + .124, rh + .014), (.004, rh + .012), (.010, rh + .008), (.010, rh - .014)], m, 'Ring')
        return ring('lip', 'lip', [(-t['band'] - .012, R - .010), (-t['band'] + .006, R - .008), (-t['band'] + .010, R - .003), (-t['band'] + .008, R + .008), (-t['band'] - .010, R + .012)][::-1], m)
    r0, rh, b = t['r0'], t['rh'], t['band']; m = 4 * (t['n'] if t['n'] > 11 else 12)
    if t.get('shroud'):
        ring('band', 'band', casing(t), 48)
        for p in PATCHES[-4:]: p.P[..., 0] = np.maximum(p.P[..., 0], -t['shroud'])
        return
    if t.get('slots'): q = [(-b - .05, r0 - .010), (-b, r0 - .008), (-b + .004, r0), (-.098, lerp(r0, rh, .4) + .002), (-.095, lerp(r0, rh, .4) - .005), (-.089, lerp(r0, rh, .5) - .005), (-.086, lerp(r0, rh, .5) + .002), (-.030, rh + .003), (-.027, rh - .007), (-.017, rh - .007), (-.014, rh + .009), (.004, rh + .010), (.010, rh + .005), (.010, rh - .014)]
    elif t.get('groove'): q = [(-b - .05, r0 - .010), (-b, r0 - .008), (-b + .005, r0), (-.040, lerp(r0, rh, .8) + .006), (-.035, rh + .002), (-.033, rh - .012), (-.019, rh - .012), (-.016, rh + .008), (.003, rh + .011), (.010, rh + .006), (.010, rh - .014)]
    elif b > .3:
        q = [(-b - .05, r0 - .010), (-b, r0 - .008), (-b + .004, r0), (-b * .62, lerp(r0, rh, .30) + .004), (-b * .60, lerp(r0, rh, .32) + .009), (-b * .53, lerp(r0, rh, .40) + .009), (-b * .515, lerp(r0, rh, .42) + .002), (-.135, lerp(r0, rh, .85) + .004), (-.130, rh - .006), (-.112, rh - .006), (-.106, rh + .011), (-.06, rh + .013), (.014, rh + .011), (.021, rh + .006), (.021, rh - .014)]
    else: q = [(-b - .05, r0 - .008), (-b, r0 - .006), (-b + .004, r0), (-b * .5, lerp(r0, rh, .5) + .006), (.008, rh + .008), (.014, rh + .004), (.014, rh - .014)]
    ring('band', 'band', q, m)
    for i in range(t.get('latch', 0)): plate(f'latch{i}', 'lat', 'Body', (i + .62) * TAU / t['latch'], [-b - .020, -b - .018, -b + .016, -b + .018], [r0 - .010, r0 + .009, r0 + .009, r0 - .004], [.030, .031, .031, .030], [(-1, -9), (-1, 0), (1, 0), (1, -9)], r0)


def build(name, k=0.0, v=(0, 0)):
    PATCHES.clear(); t = T[name]; band(t); petals(t); flaps(t); burner(t)
    for p in PATCHES: p.P = turned(t, p.obj, close(t, p.obj, p.P, k), v)
    return PATCHES
