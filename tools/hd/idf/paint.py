"""F-CK-1: the paint work. Every chart (a flat piece of the skin, see airframe.py) is painted on a canvas of its own, in metres,
at twice the final resolution; then all charts are packed into two textures.

Colours, camouflage and markings follow photographs of aircraft 1488 (light nose and underside, blue-grey upper surfaces)."""
import os, pickle, hashlib
from multiprocessing import get_context
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import shape as S
import airframe as A
import details as D
from shape import smooth

SS = 2
ATLAS = {'body': ('front', 'rear', 'duct_', 'spine'), 'wing': None}
DENS = {'ductin': .40, 'fan': .8, 'noz': 1.15, 'nozin': .55, 'holder': .45, 'panel': 2.2, 'sw': 1.6, 'metal': .5, 'pivot': 1.0, 'shelf': 1.0, 'pylon2': .8, 'rail': 1.0}
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
LIGHT, LIGHT2, MID, DARK, RADOME = rgb('c6c5bd'), rgb('abafae'), rgb('78858f'), rgb('5f6c78'), rgb('484d54')
BLACK, WHITE, RED, YELLOW, NAVY, STRIPC = rgb('17181a'), rgb('dedfdb'), rgb('8e2530'), rgb('c89a2c'), rgb('27375f'), rgb('b9b89a')
RNG = np.random.default_rng(1488)


# ---------------------------------------------------------------- canvases
class Chart:
    def __init__(self, name, patches):
        self.name, self.patches = name, patches; self.k = DENS.get(name.split('_')[0], 1.0)
        q = np.concatenate([p.UV.reshape(-1, 2) for p in patches]); self.lo, self.hi = q.min(0), q.max(0)

    def size(self, D):
        """final size in pixels for D pixels per metre, with a border of 3 pixels"""
        return [int(np.ceil(w * D * self.k)) + 7 for w in (self.hi - self.lo)]

    def open(self, D):
        self.w, self.h = self.size(D); self.s = D * self.k * SS; W, H = self.w * SS, self.h * SS
        self.col = np.zeros((H, W, 3), np.float32); self.cov = np.zeros((H, W), np.uint8); self.pos = np.zeros((H, W, 3), np.float32); self.nor = np.zeros((H, W, 3), np.float32)
        for p in self.patches:
            m, n = p.P.shape[:2]; X = self.px(p.UV); N = normals(p)
            for i in range(m - 1):
                for j in range(n - 1):
                    if p.skip is not None and p.skip[i, j]: continue
                    q = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1); a, b, c, d = [X[k] for k in q]; vp = [np.r_[p.P[k], N[k]] for k in q]
                    self.tri(a, b, c, vp[0], vp[1], vp[2]); self.tri(a, c, d, vp[0], vp[2], vp[3])
        return self

    def tri(self, a, b, c, pa, pb, pc):
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, self.col.shape[1]), min(y1, self.col.shape[0])
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-6 or x1 <= x0 or y1 <= y0: return
        x = np.arange(x0, x1) + .5; y = (np.arange(y0, y1) + .5)[:, None]
        u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d; m = (u > -.02) & (v > -.02) & (u + v < 1.02)
        if not m.any(): return
        iy, ix = np.nonzero(m); u, v = u[m][:, None], v[m][:, None]; q = pa * (1 - u - v) + pb * u + pc * v; self.pos[iy + y0, ix + x0] = q[:, :3]; self.nor[iy + y0, ix + x0] = q[:, 3:]; self.cov[iy + y0, ix + x0] = 1

    def px(self, uv): return (np.asarray(uv, float) - self.lo) * self.s + 3.5 * SS

    # -- masks
    def zero(self): return np.zeros(self.cov.shape, np.uint8)
    def lines(self, L, w, m=None):
        """polylines (chart coordinates) of width w metres as an antialiased mask"""
        m = self.zero() if m is None else m; t = max(1, int(round(w * self.s)))
        for q in L:
            if len(q) > 1: cv2.polylines(m, [np.round(self.px(q) * 16).astype(np.int32)], False, 255, t, cv2.LINE_AA, 4)
        return m
    def dots(self, L, r, m=None):
        m = self.zero() if m is None else m
        for q in L: x, y = self.px(q); cv2.circle(m, (int(round(x * 16)), int(round(y * 16))), max(8, int(round(r * self.s * 16))), 255, -1, cv2.LINE_AA, 4)
        return m
    def poly(self, L, blur=0, m=None):
        m = self.zero() if m is None else m
        for q in L: cv2.fillPoly(m, [np.round(self.px(q) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        return cv2.GaussianBlur(m, (0, 0), blur * self.s) if blur else m
    # -- colour
    def mix(self, m, c, a=1.0):
        m = np.asarray(m, np.float32) * (a / 255 if np.asarray(m).dtype == np.uint8 else a); self.col += (np.asarray(c, np.float32) - self.col) * m[..., None]
    def mul(self, f): self.col *= (f if np.ndim(f) == 3 else np.asarray(f, np.float32)[..., None])
    def noise(self, scale, aspect=1.0, seed=0):
        """smooth random field, about -1..1; features of `scale` metres, stretched along the airflow by `aspect`"""
        H, W = self.cov.shape; g = np.random.default_rng(abs(hash_(self.name)) + seed); w, h = max(4, int(W / (scale * aspect * self.s)) + 3), max(4, int(H / (scale * self.s)) + 3); f = cv2.resize(g.standard_normal((h, w)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); return np.clip(f * .8, -2, 2)


def hash_(s):
    h = 7
    for c in s: h = (h * 31 + ord(c)) % 1000003
    return h


def normals(p):
    P = p.P; a = np.gradient(P, axis=0); b = np.gradient(P, axis=1); n = np.cross(a, b); n /= np.maximum(np.linalg.norm(n, axis=-1), 1e-12)[..., None]; return -n if p.flip else n


# ---------------------------------------------------------------- camouflage and markings drawn in the plan and side view, then projected
PM = 100                      # pixels per metre of these drawings


def spline(P, n=14):
    """closed smooth curve through the points"""
    P = np.asarray(P, float); out = []
    for i in range(len(P)):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out)


class View:
    """a drawing in one of the main planes: (z, x) for top and bottom, (z, y) for the side"""
    def __init__(self, axis): self.ax = axis; self.o = np.array([-1., -5. if axis == 0 else -1.2]); self.sz = (int(15.2 * PM), int((10 if axis == 0 else 5) * PM))
    def mask(self, L, blur=.018, smoothed=True):
        m = np.zeros(self.sz[::-1], np.uint8)
        for q in L: q = spline(q) if smoothed else np.asarray(q, float); cv2.fillPoly(m, [np.round((q - self.o) * PM * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        return cv2.GaussianBlur(m, (0, 0), blur * PM)
    def put(self, ch, m):
        """the drawing seen on the chart"""
        return cv2.remap(m, ((ch.pos[..., 2] - self.o[0]) * PM - .5).astype(np.float32), ((ch.pos[..., self.ax] - self.o[1]) * PM - .5).astype(np.float32), cv2.INTER_LINEAR).astype(np.float32) / 255


TOP, SIDE = View(0), View(1)
# upper surfaces: darker and lighter areas on the blue-grey
TOP_DARK = [[(6.2, .1), (6.9, .9), (7.9, 1.15), (8.6, 2.0), (9.4, 2.3), (9.8, 1.5), (9.2, .7), (8.2, .25), (7.2, -.35), (6.5, -.4)],
            [(7.95, -2.5), (8.3, -3.4), (8.9, -3.9), (9.7, -3.7), (9.75, -2.9), (9.1, -2.3), (8.6, -1.7), (8.0, -1.8)],
            [(10.0, -1.0), (10.5, -.15), (11.3, .25), (12.3, .1), (12.7, -.5), (12.1, -.95), (11.0, -1.25)],
            [(11.6, 1.2), (12.2, 1.6), (12.9, 1.75), (13.4, 1.3), (13.0, .9), (12.2, .75)], [(12.2, -1.9), (12.6, -2.4), (13.3, -2.6), (13.5, -2.0), (12.9, -1.6)]]
TOP_LIGHT = [[(8.1, 3.4), (8.5, 3.55), (9.1, 3.4), (9.7, 3.7), (9.9, 4.6), (8.2, 4.7), (7.7, 4.0)], [(7.3, -1.9), (7.7, -2.15), (8.05, -2.75), (8.15, -3.6), (8.0, -4.4), (7.0, -4.2), (6.6, -2.2)], [(12.5, 2.55), (12.9, 2.45), (13.5, 2.6), (13.6, 3.3), (12.3, 3.3)]]
# underside (positive x = right wing)
BOT_MID = [[(7.35, 2.35), (7.78, 2.49), (8.08, 2.45), (8.34, 2.6), (8.45, 2.87), (8.59, 3.03), (8.88, 3.13), (9.22, 3.17), (9.51, 3.12), (9.62, 2.82), (9.62, 2.36), (9.80, 1.95), (9.72, 1.45), (9.86, 1.12), (10.4, 1.3), (10.5, 2.6), (10.2, 4.8), (7.2, 4.8), (7.0, 3.0)],
           [(9.72, 1.14), (9.99, .85), (10.38, .62), (10.8, .57), (11.05, .75), (11.2, 1.08), (11.0, 1.5), (10.0, 1.6)], [(12.45, 2.55), (12.72, 2.18), (12.99, 2.04), (13.25, 2.09), (13.5, 2.3), (13.5, 3.3), (12.4, 3.3)]]
BOT_LIGHT = [[(7.55, -2.2), (8.11, -2.61), (8.36, -2.84), (8.42, -3.1), (8.55, -3.33), (8.82, -3.52), (9.2, -3.61), (9.6, -3.65), (10.0, -3.8), (9.9, -4.8), (7.0, -4.8), (6.6, -1.6), (7.0, -1.5)], [(12.77, -3.1), (12.64, -2.57), (12.8, -2.29), (13.07, -2.27), (13.4, -2.43), (13.6, -3.2)],
             [(7.4, 1.5), (7.9, 1.75), (8.6, 1.7), (9.2, 1.9), (9.3, 2.6), (8.9, 2.9), (8.5, 2.5), (8.0, 2.2), (7.4, 2.1)], [(4.6, -.5), (5.6, -.2), (6.6, -.5), (8.4, -.35), (9.4, -.7), (8.6, -1.2), (6.6, -1.3), (5.0, -.9)]]
# side of the forward fuselage: limit of the blue-grey; second light tone
SIDE_UP = [[(3.10, .36), (3.14, .31), (3.24, .206), (3.34, .126), (3.43, .108), (3.53, .112), (3.67, .136), (3.8, .172), (3.92, .186), (4.2, .175), (4.6, .162), (5.2, .148), (6.0, .14), (7.0, .14), (7.0, 1.2), (3.1, 1.2)]]
SIDE_L2 = [[(2.02, .02), (2.21, -.044), (2.48, -.045), (2.73, -.09), (2.92, -.2), (2.80, -.30), (2.62, -.40), (2.50, -.52), (2.4, -.75), (3.9, -.75), (5.2, -.75), (6.3, -.7), (6.2, -.2), (5.9, -.05), (5.4, .02), (5.13, .07), (4.87, -.012), (4.57, -.024), (4.25, .009), (4.04, .089), (3.9, .15), (3.7, .09), (3.45, .06), (3.25, .10), (3.08, .20), (2.9, .24), (2.72, .17), (2.4, .10), (2.1, .08)]]
# fin of 1488
FIN_DARK = [[(10.12, .70), (10.47, .865), (10.8, 1.121), (11.22, 1.522), (11.55, 1.85), (11.75, 2.01), (11.95, 2.09), (12.19, 2.118), (12.41, 2.086), (12.56, 1.99), (12.4, 1.853), (12.24, 1.721), (12.20, 1.566), (12.23, 1.43), (12.30, 1.46), (12.38, 1.497), (12.47, 1.46), (12.51, 1.301), (12.45, 1.113), (12.36, .99), (12.24, .94), (12.15, .90), (12.10, .82), (12.08, .68)], [(12.22, .60), (12.22, .785), (12.28, .87), (12.35, .905), (12.41, .88), (12.40, .75), (12.39, .60)]]


def camo(ch, kind):
    """base coat; kind: 'body', 'up', 'low', 'fin', 'light'"""
    n = 1 + .0 * ch.pos[..., 0]
    low = np.empty(ch.col.shape, np.float32); low[:] = LIGHT2; t = TOP if True else None
    lo = lambda: blend(blend(np.broadcast_to(LIGHT2, ch.col.shape).copy(), LIGHT, TOP.put(ch, TOP.mask(BOT_LIGHT, .03))), MID, TOP.put(ch, TOP.mask(BOT_MID, .02)))
    up = lambda: blend(blend(np.broadcast_to(MID, ch.col.shape).copy(), DARK, TOP.put(ch, TOP.mask(TOP_DARK, .03))), LIGHT2, TOP.put(ch, TOP.mask(TOP_LIGHT, .03)) * .9)
    if kind == 'up': ch.col[:] = up()
    elif kind == 'low': ch.col[:] = lo()
    elif kind == 'light': ch.col[:] = LIGHT2
    elif kind == 'fin': ch.col[:] = blend(np.broadcast_to(rgb('a9adaa'), ch.col.shape).copy(), DARK, SIDE.put(ch, SIDE.mask(FIN_DARK, .012)))
    elif kind == 'body':
        y, z, ny = ch.pos[..., 1], ch.pos[..., 2], ch.nor[..., 1]
        # sides and nose
        side = blend(np.broadcast_to(LIGHT, ch.col.shape).copy(), LIGHT2, SIDE.put(ch, SIDE.mask(SIDE_L2, .03))); side = blend(side, MID, SIDE.put(ch, SIDE.mask(SIDE_UP, .012)))
        edge = np.interp(z, [0, 3.87, 7, 10.25, 10.6, 13.4], [9, .175, .14, .125, .02, .02]); wu = smooth(-.012, .012, y - edge) * (z > 3.6); wl = smooth(.25, .75, -ny) * smooth(3.6, 4.6, z)
        c = blend(side, lo(), np.maximum(wl, smooth(5.6, 6.6, z) * (1 - wu)).astype(np.float32)); ch.col[:] = blend(c, blend(side, up(), smooth(5.2, 6.4, z).astype(np.float32)), wu.astype(np.float32))


def blend(a, b, w): return a + (np.asarray(b, np.float32) - a) * np.asarray(w, np.float32)[..., None]


# ---------------------------------------------------------------- places on the body's charts
_body = {}
_store = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'idf_sections.pkl')          # sections worked out before (not in the repository)
_mark = hashlib.md5(open(S.__file__, 'rb').read()).hexdigest()


def bmap(z):
    k = round(float(z), 3)
    if k not in _body: _body[k] = S.outline(k)
    return _body[k]


def recall():
    try:
        with open(_store, 'rb') as f: m, d = pickle.load(f)
        if m == _mark: _body.update(d)
    except (OSError, ValueError, EOFError): pass


def keep():
    os.makedirs(os.path.dirname(_store), exist_ok=True)
    with open(_store, 'wb') as f: pickle.dump((_mark, _body), f)


def v_up(z, x):
    """chart coordinate across the body of the point at distance x from the centre line on the upper side"""
    P, s, f = bmap(z); e = f.get('E', f['V']); return float(S.chart_v(z, f, S.cross_x(P, s, x, 0, e), True))


def cross(q, s, i):
    """arc length at which q (one value per point i of the outline) changes its sign first; otherwise where it is smallest"""
    k = np.flatnonzero(q[:-1] * q[1:] <= 0)
    if not len(k): return s[i[np.argmin(np.abs(q))]]
    k = k[0]; d = q[k] - q[k + 1]; return s[i[k]] + (s[i[k + 1]] - s[i[k]]) * (q[k] / d if abs(d) > 1e-12 else 0)


def v_low(z, x):
    P, s, f = bmap(z); i = np.flatnonzero(s >= f['C'])[::-1]; return float(S.chart_v(z, f, cross(P[i, 0] - x, s, i), False))


def v_side(z, y):
    """a point at height y on the side of the fuselage"""
    P, s, f = bmap(z); up = z <= S.ZSTR and y > S._t['ey'](z); a, b = (f['S'], f['E']) if up else (f['C'], f['G']); i = np.flatnonzero((s >= a) & (s <= b)); return float(S.chart_v(z, f, cross(P[i, 1] - y, s, i), up))


def v_shoulder(z, y):
    """a point at height y above the strake or on the flank of the shelf"""
    P, s, f = bmap(z); i = np.flatnonzero((s >= f['S']) & (s <= f.get('E', f['V']))); return float(S.chart_v(z, f, cross(P[i, 1] - y, s, i), True))


def path(fn, pts, step=.03):
    """polyline through (z, value) points, mapped to the chart point by point"""
    out = []
    for (z0, a), (z1, b) in zip(pts[:-1], pts[1:]):
        if abs(z1 - z0) >= step: g = np.arange(np.ceil(min(z0, z1) / step + .2), np.floor(max(z0, z1) / step - .2) + 1) * step; t = np.sort(np.concatenate([[0, 1], (g - z0) / (z1 - z0)]))      # sections at round numbers, used again and again
        else: t = np.linspace(0, 1, max(1, int(abs(b - a) / step)) + 1)
        for q in t[(0 if not out else 1):]: z = z0 + (z1 - z0) * q; out.append((z, fn(z, a + (b - a) * q)))
    return np.array(out)


def ring(z, a, b): return np.array([(z, a), (z, b)])
def rect(z0, z1, a, b): return [(z0, a), (z1, a), (z1, b), (z0, b), (z0, a)]


def rivet_rows(L, step=.042, off=.016):
    out = []
    for q in L:
        q = np.asarray(q, float); d = np.diff(q, axis=0); l = np.hypot(d[:, 0], d[:, 1]); s = np.concatenate([[0], np.cumsum(l)])
        if s[-1] < .08: continue
        t = np.arange(step * .5, s[-1], step); x = np.interp(t, s, q[:, 0]); y = np.interp(t, s, q[:, 1]); k = np.clip(np.searchsorted(s, t) - 1, 0, len(d) - 1); n = np.stack([-d[k, 1], d[k, 0]], 1) / np.maximum(l[k], 1e-9)[:, None]
        for sg in (1, -1): out.append(np.stack([x, y], 1) + n * off * sg)
    return np.concatenate(out) if out else np.zeros((0, 2))


# ---------------------------------------------------------------- finishing: lines, rivets, wear
def detail(ch, major=(), minor=(), riv=(), slots=(), holes=(), panels=(), w=.0042):
    """panel lines (dark, with a faint light edge), fine lines, rivets, slots (dark areas), round holes, slightly different panels"""
    if len(panels):
        g = np.random.default_rng(hash_(ch.name)); f = np.ones(ch.cov.shape, np.float32)
        for q in panels: f += (ch.poly([q], .002).astype(np.float32) / 255) * float(g.uniform(-.045, .035))
        ch.mul(f)
    r = rivet_rows(list(riv) if len(riv) else list(major)); m = ch.dots(r, .0027) if len(r) else ch.zero(); ch.mix(m, BLACK, .30)
    if len(minor): ch.mix(ch.lines(minor, w * .72), BLACK, .36)
    if len(major):
        m = ch.lines(major, w); hl = cv2.warpAffine(m, np.float32([[1, 0, SS * .9], [0, 1, SS * .9]]), m.shape[::-1]); ch.mix(np.clip(hl.astype(np.int16) - m, 0, 255).astype(np.uint8), WHITE, .13); lum = np.clip((ch.col.mean(2) - .5) / .25, 0, 1); ch.mix(m.astype(np.float32) / 255 * (.60 - .16 * lum), BLACK)
        ch.mix(cv2.GaussianBlur(m, (0, 0), .010 * ch.s), BLACK, .22)       # dirt that gathers along the joints
    if len(slots): ch.mix(ch.poly(slots), BLACK, .93)
    if len(holes): ch.mix(ch.dots(holes, .010), BLACK, .85)


def grille(ch, Q, n=5):
    """opening behind bars; Q: four corners, the bars run from the side 0-1 to the side 3-2"""
    Q = np.asarray(Q, float)[:4]; ch.mix(ch.poly([Q]), rgb('22262a'), .95); t = (np.arange(n) + .5) / n; ch.mix(ch.lines([np.array([Q[0] + (Q[1] - Q[0]) * k, Q[3] + (Q[2] - Q[3]) * k]) for k in t], .0065), rgb('7f8890'), .85); ch.mix(ch.lines([np.concatenate([Q, Q[:1]])], .005), BLACK, .6)


def weather(ch, amount=1.0, streak=1.0):
    """fading, stains and streaks along the airflow"""
    f = 1 + amount * (.020 * ch.noise(.55, 1.6, 1) + .013 * ch.noise(.13, 2.2, 2) + .008 * ch.noise(.03, 1.5, 3)); f -= streak * .030 * np.clip(ch.noise(.045, 14, 4) - .35, 0, 1.6) * np.clip(.6 + ch.noise(.7, 1.5, 5), 0, 1.3); ch.mul(f.astype(np.float32))
    t = np.clip(ch.noise(.35, 2.5, 6) - .5, 0, 1.4) * .035 * amount; ch.col *= 1 - t[..., None] * np.array([.55, .8, 1.15], np.float32)      # yellowish grime


# ---------------------------------------------------------------- markings
def decal(ch, im, z, y, w, h, side=1, axis=1, rot=0, a=1.0, facing=.3):
    """an RGBA picture (float) put on the surface around (z, y); side: 1 = seen from the left (nose to the left), -1 = from the right; axis 0: on the wing, y stands for x"""
    p = ch.pos; dz, dy = (p[..., 2] - z) * side, p[..., axis] - y; c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot)); u = dz * c + dy * s; v = -dz * s + dy * c
    H, W = im.shape[:2]; m = cv2.remap(im.astype(np.float32), ((u / w + .5) * W - .5).astype(np.float32), ((.5 - v / h) * H - .5).astype(np.float32), cv2.INTER_AREA if False else cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    k = m[..., 3] * a * (ch.cov > 0) * (np.abs(ch.nor[..., 0 if axis == 1 else 1]) > facing); ch.col += (m[..., :3] / np.maximum(m[..., 3:], 1e-4) - ch.col) * k[..., None]


def picture(w, h, draw, scale=4):
    """draw with PIL at a higher resolution, premultiplied result"""
    im = Image.new('RGBA', (w * scale, h * scale), (0, 0, 0, 0)); draw(ImageDraw.Draw(im), scale); a = np.asarray(im, np.float32) / 255; a[..., :3] *= a[..., 3:]; return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)


T8 = lambda c, a=1.0: tuple(int(round(float(v) * 255)) for v in c) + (int(a * 255),)


def roundel(disc, sun, n=256):
    def dr(d, k):
        R = n * k / 2; c = R; d.ellipse([0, 0, 2 * R, 2 * R], fill=T8(disc))
        for i in range(12): t = np.pi * i / 6; d.polygon([(c + R * r * np.sin(t + q), c - R * r * np.cos(t + q)) for r, q in ((.82, 0), (.47, .262), (.47, -.262))], fill=T8(sun))
        d.ellipse([c - R * .47, c - R * .47, c + R * .47, c + R * .47], fill=T8(disc)); d.ellipse([c - R * .415, c - R * .415, c + R * .415, c + R * .415], fill=T8(sun))
    return picture(n, n, dr)


GLYPH = {'1': [[(.5, 0), (.5, 1)]], '4': [[(.70, 0), (.70, 1), (.02, .30), (.98, .30)]], '8': [[(.22, .53), (.08, .64), (.08, .88), (.24, 1), (.76, 1), (.92, .88), (.92, .64), (.78, .53), (.22, .53), (.04, .40), (.04, .13), (.22, 0), (.78, 0), (.96, .13), (.96, .40), (.78, .53)]], '9': [[(.92, .50), (.24, .46), (.06, .58), (.06, .88), (.24, 1), (.76, 1), (.94, .88), (.94, .14), (.76, 0), (.24, 0), (.08, .12)]], '-': [[(.38, .5), (.62, .5)]],
         '0': [[(.24, 0), (.06, .12), (.06, .88), (.24, 1), (.76, 1), (.94, .88), (.94, .12), (.76, 0), (.24, 0)]], '6': [[(.92, .88), (.76, 1), (.24, 1), (.06, .86), (.06, .12), (.24, 0), (.76, 0), (.94, .12), (.94, .42), (.76, .54), (.06, .50)]]}


def number(txt, col, thick=.17, gap=.34, aspect=.62, h=160):
    """stencil-like serial number"""
    w = [(.30 if c == '1' else .42 if c == '-' else aspect) for c in txt]; g = gap * aspect; W = int((sum(w) + g * (len(txt) - 1) + thick * 1.1) * h); H = int(h * (1 + thick * 1.1))
    def dr(d, k):
        x = thick * .55 * h
        for c, q in zip(txt, w):
            for line in GLYPH[c]:
                P = [((x + a * q * h) * k, (thick * .55 + (1 - b)) * h * k) for a, b in line]; d.line(P, fill=T8(col), width=int(thick * h * k), joint='curve')
                if c not in '1-': r = thick * h * k / 2; [d.ellipse([a - r, b - r, a + r, b + r], fill=T8(col)) for a, b in (P[0], P[-1])]
                if c == '-': r = thick * h * k * .5; a, b = P[0]; d.ellipse([a - r, b - r, a + r, b + r], fill=T8(col))
            x += (q + g) * h
    return picture(W, H, dr, 3), W / H


def font(name, size):
    for p in {'kai': ['/usr/share/fonts/truetype/arphic/ukai.ttc', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'], 'sans': ['/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']}[name]:
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return ImageFont.load_default(size)


def text(t, col, f='sans', h=64, outline=0):
    F = font(f, h * 3); b = F.getbbox(t, stroke_width=outline * 3); W, H = (b[2] - b[0]) // 3 + 4, (b[3] - b[1]) // 3 + 4
    def dr(d, k): d.text((6 - b[0], 6 - b[1]), t, font=F, fill=(0, 0, 0, 0) if outline else T8(col), stroke_width=outline * 3 if outline else 0, stroke_fill=T8(col) if outline else None)
    im = picture(W, H, dr, 3); return im, W / H


# ---------------------------------------------------------------- the single charts
Zt = lambda p: (p - 36) / 27.17                       # the user's drawing: pixels to metres (plan and side view)
Xt = lambda p: (270 - p) / 27.17
Zb = lambda p: (386.5 - p) / 27.17                    # view from below
Xb = lambda p: abs(460 - p) / 27.17


def body(ch, side):
    s = 1 if side == 'L' else -1; front = ch.name.startswith('front'); camo(ch, 'body'); z0, z1 = (0, S.ZCR) if front else (S.ZCR, S.ZEND); x = ch.pos[..., 0]; y = ch.pos[..., 1]; z = ch.pos[..., 2]
    maj, mnr, slot, hole, pan = [], [], [], [], []
    def clip(L): return [q for q in L if q[:, 0].min() >= z0 - .02 and q[:, 0].max() <= z1 + .02]
    V = lambda z: (float(S.chart_v(z, bmap(z)[2], bmap(z)[2]['S'] if z < S.ZCR else 0., True)), float(S.chart_v(z, bmap(z)[2], bmap(z)[2]['B'], False)))
    Vu = lambda z: (V(z)[0], float(S.chart_v(z, bmap(z)[2], bmap(z)[2].get('E', bmap(z)[2]['V']), True)))
    Vl = lambda z: (float(S.chart_v(z, bmap(z)[2], bmap(z)[2]['E2'] if z < 3.87 else bmap(z)[2]['C'], False)), V(z)[1])
    if front:
        maj += [ring(zz, *V(zz)) for zz in (1.34, 2.08, 2.66)] + [ring(3.24, v_side(3.24, .10), V(3.24)[1])]; maj += [ring(zz, *Vl(zz)) for zz in (4.2, 4.86)]; mnr += [ring(4.36, *Vu(4.36))]
        maj += [path(v_side, [(2.08, .035), (2.66, .115), (3.24, .172), (3.84, .218)]), path(v_side, [(2.08, -.36), (5.40, -.36)])]; mnr += [path(v_side, [(4.2, -.14), (4.86, -.14)]), path(v_side, [(4.86, -.05), (5.42, -.05)]), path(v_side, [(1.38, -.40), (2.08, -.40)])]
        mnr += [path(v_shoulder, [(4.0, .30), (4.42, .33), (5.0, .46), (5.42, .52)])]
        gear = path(v_low, [(2.05, .205), (3.46, .205)]); maj += [gear, ring(2.05, gear[0, 1], V(2.05)[1]), ring(3.46, gear[-1, 1], V(3.46)[1]), path(v_low, [(2.05, .004), (3.46, .004)])]; pan += [np.array([(2.05, gear[0, 1]), (3.46, gear[-1, 1]), (3.46, V(3.46)[1]), (2.05, V(2.05)[1])])]
        for a, b, c, d in ((2.2, 2.58, -.30, -.14), (2.76, 3.16, -.33, -.13), (3.32, 3.72, -.32, -.20), (3.9, 4.14, -.33, -.05), (4.28, 4.78, -.33, -.18), (4.95, 5.35, -.32, -.09), (1.42, 1.62, -.16, -.04)): q = np.array([(p, v_side(p, r)) for p, r in rect(a, b, c, d)]); mnr.append(q); pan.append(q)
        slot += [np.array([(p, v_low(p, r)) for p, r in rect(4.40, 4.58, .27, .325)])]; hole += [(1.44, v_side(1.44, -.271)), (4.02, v_side(4.02, -.02)), (3.05, v_side(3.05, -.20)), (4.6, v_side(4.6, -.08))]
        for a, b in ((1.36, 2.06), (2.10, 2.64), (2.68, 3.22), (3.26, 4.18), (4.22, 4.84), (4.88, 5.42)): zz = (a + b) / 2; pan.append(np.array([(a, v_side(a, -.05)), (b, v_side(b, -.05)), (b, v_side(b, -.36)), (a, v_side(a, -.36))]))
    else:
        up = lambda a, b, c, d: np.concatenate([path(v_up, [(a, c), (b, c)]), path(v_up, [(b, c), (b, d)]), path(v_up, [(b, d), (a, d)]), path(v_up, [(a, d), (a, c)])])
        lw = lambda a, b, c, d: np.concatenate([path(v_low, [(a, c), (b, c)]), path(v_low, [(b, c), (b, d)]), path(v_low, [(b, d), (a, d)]), path(v_low, [(a, d), (a, c)])])
        maj += [ring(q, *Vu(q)) for q in (5.60, 6.29, 6.94, 7.42, 9.16, 9.72, 10.78, 11.26, 11.58, 12.24)] + [ring(q, *Vl(q)) for q in (5.50, 6.24, 7.23, 8.94, 9.75, 10.25, 10.86, 11.42, 12.24)]; mnr += [ring(q, *Vl(q)) for q in (6.62, 8.04)] + [ring(12.80, *Vu(12.80)), ring(12.80, *Vl(12.80))]
        rowA = [(7.46, 7.73), (7.81, 7.97), (8.06, 8.28), (8.34, 8.58), (8.67, 8.94), (8.985, 9.10)]; rowB = [(7.46, 7.73), (7.81, 7.97), (8.06, 8.28), (8.32, 8.59), (8.69, 8.93), (8.98, 9.12), (9.20, 9.31), (9.37, 9.68)]
        P = [up(a, b, .48, 1.06) for a, b in rowA] + [up(a, b, .115, .40) for a, b in rowB] + [up(9.20, 9.68, .76, 1.05), up(9.20, 9.68, .47, .70), up(9.78, 10.10, .47, .74), up(10.16, 10.42, .47, .74), up(10.49, 10.74, .47, .74), up(9.78, 10.20, .14, .41), up(10.31, 10.74, .14, .41), up(9.78, 10.42, .80, 1.04), up(10.49, 10.74, .80, 1.04)]
        P += [*([up(6.36, 6.86, .53, .82)] if side == 'R' else [up(6.42, 6.80, .50, .78)]), up(5.72, 6.22, .42, .74), up(6.02, 6.24, .84, 1.12), up(6.40, 6.86, .94, 1.20), up(10.86, 11.18, .20, .72), up(11.34, 11.52, .3, .66), up(11.66, 12.16, .22, .70)]
        P += [lw(6.30, 6.58, .14, .40), lw(6.68, 7.16, .14, .40), lw(7.30, 7.66, .14, .36), lw(7.74, 8.0, .14, .36), lw(8.10, 8.40, .14, .40), lw(8.48, 8.88, .14, .40), lw(9.02, 9.30, .16, .52), lw(9.38, 9.70, .16, .52), lw(9.82, 10.20, .34, .72), lw(10.58, 10.82, .16, .5), lw(10.94, 11.36, .30, .66), lw(11.5, 12.16, .30, .62)]
        mnr += P; pan += P; maj += [path(v_up, [(5.62, .30), (6.24, .235)])]
        # main undercarriage doors on the underside and flank of the ducts
        a = path(v_low, [(7.23, .50), (8.94, .47)]); b = path(v_side, [(7.23, -.12), (8.94, -.10)]); maj += [a, b]; pan += [np.concatenate([a, b[::-1]])]; mnr += [path(v_side, [(7.05, -.03), (9.7, -.02)]), path(v_side, [(9.8, -.20), (12.2, -.10)])]
        q = path(v_shoulder, [(10.45, .092), (10.97, .078)]); ch.mix(ch.lines([q], .085), rgb('8b9298'), 1); ch.mix(ch.lines([q], .060), STRIPC, .95)              # formation light on the shelf
        slot += [lw(9.32, 9.345, .22, .40), lw(9.31, 9.335, .70, .86), lw(7.50, 7.62, .16, .20)] + ([up(6.70, 6.775, .54, .81)] if side == 'R' else [])
        four = lambda fn, a, b, c, d: np.array([(a, fn(a, c)), (b, fn(b, c)), (b, fn(b, d)), (a, fn(a, d))]); bars = [(four(v_low, 10.28, 10.48, .16, .28), 6), (four(v_side, 10.28, 10.40, -.26, -.18), 4), (four(v_side, 10.62, 10.73, -.13, -.05), 4)] + ([(four(v_up, 6.50, 6.72, .56, .72), 6)] if side == 'L' else [])
        hole += [(q, v_low(q, r)) for q, r in ((8.62, .22), (8.62, .62), (8.98, .92), (9.6, .56), (10.02, .80), (10.7, .60), (11.6, .45), (12.0, .52), (8.2, .9), (7.7, .62))] + [(q, v_up(q, r)) for q, r in ((6.6, .0), (6.1, .62), (9.02, .9), (11.1, .85), (12.5, .55))]
        g = up(11.62, 11.72, .27, .36); ch.mix(ch.poly([g]), STRIPC, .9)
    maj, mnr, pan = clip(maj), clip(mnr), clip(pan)
    if front: gunpaint(ch, side)
    detail(ch, maj, mnr, (), slot, hole, pan)
    if not front: [grille(ch, *q) for q in bars]
    if front:
        m = smooth(1.346, 1.340, z); ch.mix(m, RADOME); ch.mix(smooth(1.24, 1.336, z) * m, BLACK, .16); ch.mix(np.exp(-((z - 1.343) / .004) ** 2) * (ch.cov > 0), BLACK, .55)
        for a in (.16, .5, .85): ch.mix(ch.lines([path(v_side, [(q, float(np.interp(q, sorted(S.BELLY), [S.BELLY[k] for k in sorted(S.BELLY)]) * (1 - a) + np.interp(q, sorted(S.NOSE_TOP), [S.NOSE_TOP[k] for k in sorted(S.NOSE_TOP)]) * a)) for q in np.linspace(.14, 1.33, 24)], 1)], .007), rgb('8d9297'), .30)     # lightning strips on the radome
        ch.mix(np.exp(-(z / .10) ** 2), rgb('9a9a94'), .7); marks_front(ch, side, s)
    else:
        q = 11.72; ch.mix(ch.lines([ring(q, Vu(q)[0], v_shoulder(q, .16))], .016), RED, .75)
        soot = smooth(11.9, 12.98, z) * (.30 + .22 * ch.noise(.05, 9, 11)); ch.mix(np.clip(soot, 0, .6) * .5, rgb('4a443e'))
        st = smooth(9.05, 9.3, z) * (1 - smooth(9.5, 10.6, z)) * smooth(.45, .9, -ch.nor[..., 1]) * np.clip(.4 + ch.noise(.06, 4, 12), 0, 1); ch.mix(st * .28, rgb('7e6a5b'))              # the brownish stain under the engine bays
        ch.mix(smooth(.6, 1, -ch.nor[..., 1]) * smooth(9.5, 11, z) * np.clip(.25 + ch.noise(.05, 10, 13) * .5, 0, 1) * .22, rgb('5c5146'))
    weather(ch); cavity(ch)


def cavity(ch):
    """dirt in the missile trough and where parts meet"""
    y, z, x = ch.pos[..., 1], ch.pos[..., 2], np.abs(ch.pos[..., 0]); m = (x < .125) & (y > S._t['bot'](np.clip(z, 0, 13)) + .012) & (y < -.2) & (z > 4.24) & (z < 11.5); ch.mix(cv2.GaussianBlur((m * 255).astype(np.uint8), (0, 0), .006 * ch.s), rgb('6d6c68'), .55)


def gunpaint(ch, side):
    if side != 'L': return
    q = np.array([(z, v_shoulder(z, y)) for z, y in spline([(4.46, .262), (4.55, .235), (4.68, .232), (4.79, .262), (4.79, .300), (4.70, .318), (4.58, .305), (4.48, .285)], 6)]); ch.mix(ch.poly([q], .012), rgb('4b5158'), .8); ch.mix(ch.poly([q * [1, 1]], .003), BLACK, .55)
    q = np.array([(z, v_shoulder(z, y)) for z, y in spline([(4.60, .268), (4.74, .252), (4.80, .272), (4.76, .296), (4.62, .286)], 6)]); ch.mix(ch.poly([q], .004), BLACK, .95)
    for k in range(6): z = 4.86 + k * .070; L = np.array([(z, v_shoulder(z, .345)), (z + .042, v_shoulder(z + .042, .250))]); ch.mix(ch.lines([L + [.018, 0]], .012), WHITE, .25); ch.mix(ch.lines([L], .026), BLACK, .92)


def marks_front(ch, side, s):
    P = lambda L: np.array([(z, v_side(z, y)) for z, y in L]); R = lambda a, b, c, d: P(rect(a, b, c, d))
    ch.mix(ch.poly([R(1.69, 1.90, -.135, -.043)]), MID, .95)
    for a, b in ((2.70, 2.925), (2.94, 3.155)): ch.mix(ch.poly([R(a - .012, b + .012, -.092, -.014)]), rgb('a7aaa6'), .9); ch.mix(ch.poly([R(a, b, -.079, -.027)]), rgb('858a86'), .95); ch.mix(ch.poly([R(a + .006, b - .006, -.073, -.033)]), rgb('a9ab98'), .8)
    ch.mix(ch.poly([R(3.33, 3.75, .020, .089)]), rgb('1f2122'), .96)
    im, r = text('EMERGENCY CANOPY JETTISON', YELLOW, h=40); decal(ch, im, 3.54, .070, .37, .37 / r, s); im, r = text('1 OPEN DOOR  2 PULL HANDLE', YELLOW, h=40); decal(ch, im, 3.54, .040, .37, .37 / r, s)
    q = spline([(3.50, -.032), (3.545, -.030), (3.592, -.032), (3.598, -.095), (3.592, -.160), (3.545, -.163), (3.50, -.160), (3.492, -.095)], 6); ch.mix(ch.poly([P(q)]), rgb('5b4a1c'), .8); ch.mix(ch.poly([P((q - [3.545, -.096]) * .90 + [3.545, -.096])]), YELLOW, .97)
    ch.mix(ch.poly([P([(3.63, -.092), (3.70, -.055), (3.70, -.078), (3.85, -.078), (3.85, -.108), (3.70, -.108), (3.70, -.130)])]), YELLOW, .95); im, r = text('RESCUE', BLACK, h=40); decal(ch, im, 3.78, -.093, .105, .105 / r, s)
    q = np.array([(z, v_shoulder(z, y)) for z, y in [(4.455, .268), (4.515, .306), (4.575, .268), (4.515, .230)]])
    if side == 'L': q = q - [.10, 0]; ch.mix(ch.poly([q]), RED, .85)
    im = roundel(rgb('87908f'), rgb('b9bcb8')); decal(ch, im, 5.155, -.175, .245, .245, s)
    # 經國, the name of the aircraft, in thin outline
    im, r = text('經國', rgb('3f454b'), 'kai', 96, 2); 
    if side == 'R': a = im.shape[1] // 2; im = np.concatenate([im[:, a:], im[:, :a]], 1)
    decal(ch, im, 1.725, -.280, .33, .33 / r, s, a=.75)
    badge = picture(200, 200, emblem); decal(ch, badge, 2.365, -.168, .245, .245, s, a=.75)
    for t, z, y, w in (('NO STEP', 4.55, .10, 0), ('STATIC PORT', 1.60, -.02, .10), ('GROUND HERE', 3.05, -.235, .13), ('AOA', 1.97, -.115, .05), ('JACKING POINT', 4.32, -.40, .12)):
        if w: im, r = text(t, rgb('3c4147'), h=40); decal(ch, im, z, y, w, w / r, s, a=.7)


def emblem(d, k):
    n = 200 * k; c = n / 2; g = T8(rgb('6f7a84')); l = T8(rgb('c9cac6')); d.ellipse([4 * k, 4 * k, n - 4 * k, n - 4 * k], fill=g); d.ellipse([14 * k, 14 * k, n - 14 * k, n - 14 * k], fill=T8(rgb('9aa3a8')))
    P = [(30, 92), (62, 66), (104, 60), (150, 40), (168, 52), (140, 78), (176, 84), (150, 104), (112, 104), (150, 132), (118, 136), (88, 116), (60, 146), (54, 118), (34, 112)]; d.polygon([(x * k, y * k) for x, y in P], fill=l); d.line([(x * k, y * k) for x, y in [(40, 150), (100, 168), (160, 146)]], fill=g, width=8 * k)


def duct(ch, side):
    s = 1 if side == 'L' else -1; camo(ch, 'low'); z = ch.pos[..., 2]; per = ch.hi[1]
    maj = [ring(6.24, ch.lo[1], per), ring(6.55, ch.lo[1], per)]; mnr = [ring(6.86, ch.lo[1], per)] + [np.array([(6.24, v), (7.05, v)]) for v in np.linspace(0, per, 9)[1:-1:2]]; detail(ch, maj, mnr, (), (), [(6.4, v) for v in np.linspace(.1, per - .1, 9)], [])
    ch.mix(smooth(.045, .0, z - lipz(ch)), rgb('8f9596'), .55); weather(ch)


def lipz(ch):
    """z of the lip at the angle of each texel"""
    return A.lip_z(np.degrees(np.arctan2(ch.pos[..., 1] + .292, np.abs(ch.pos[..., 0]) - .812)))


def chevron(ch, side):
    """red warning mark in front of the air intake (continues from the front to the rear chart)"""
    s = 1 if side == 'L' else -1; P = [(5.94, .058), (5.50, -.112), (5.74, -.358)]
    if ch.name.startswith('front'): return
    L = path(v_side, P, .02); m = ch.lines([L], .050); ch.mix(m, RED, .92); d = np.diff(L, axis=0); l = np.concatenate([[0], np.cumsum(np.hypot(d[:, 0], d[:, 1]))]); t = np.arange(.05, l[-1] - .03, .052); q = np.stack([np.interp(t, l, L[:, 0]), np.interp(t, l, L[:, 1])], 1); ch.mix(ch.dots(q, .009), WHITE, .75)


def wing(ch, up, side):
    s = 1 if side == 'L' else -1; camo(ch, 'up' if up else 'low'); x0, x1 = S.WX0, 4.31
    F = lambda a, b, n=2: np.array([(a[1] + (b[1] - a[1]) * t, a[0] + (b[0] - a[0]) * t) for t in np.linspace(0, 1, n)])       # (x, z) -> chart (z, x)
    maj = [F((1.41, 7.38), (4.31, 8.64)), F((1.41, 7.49), (4.31, 8.72)), F((1.41, 9.24), (4.0, 9.24)), F((3.74, 9.36), (4.31, 9.36)), F((1.43, 6.86), (1.43, 10.22)), F((4.24, 8.48), (4.24, 9.6))]
    le = lambda x: S.wing_le(x); mnr = [F((1.41, 8.15), (4.24, 8.98)), F((1.41, 8.72), (3.74, 9.12)), F((1.75, 7.55), (1.75, 9.24)), F((2.4, 7.82), (2.4, 9.24)), F((3.05, 8.10), (3.05, 9.24)), F((3.74, 8.42), (3.74, 9.24)), F((2.2, 6.86 + (2.2 - 1.41) * .583), (2.2, 7.70)), F((3.1, le(3.1)), (3.1, 8.10)), F((2.6, 9.38), (2.6, 9.94))]
    pan = [np.array([(z, x) for x, z in q]) for q in ([(1.45, 7.52), (1.75, 7.64), (1.75, 9.22), (1.45, 9.22)], [(1.75, 7.64), (2.4, 7.92), (2.4, 8.42), (1.75, 8.24)], [(2.4, 8.44), (3.05, 8.62), (3.05, 9.0), (2.4, 8.88)], [(3.05, 8.18), (3.74, 8.48), (3.74, 8.82), (3.05, 8.62)], [(1.75, 8.8), (2.4, 8.9), (2.4, 9.22), (1.75, 9.22)], [(1.45, 9.38), (2.6, 9.38), (2.6, 9.94), (1.45, 10.2)])]
    circ = lambda x, z, r: np.array([(z + r * np.sin(t), x + r * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 25)]); mnr += [circ(1.95, 8.57, .13), circ(2.72, 8.72, .10), circ(1.6, 7.95, .05), circ(1.52, 8.6, .045), circ(1.52, 8.95, .045)]
    slot = [] if up else [np.array(rect(8.24, 8.40, 1.62, 1.72)), np.array(rect(8.20, 8.29, 3.0, 3.10))]; hole = [(8.72, 1.71), (8.89, 1.71), (8.43, 2.72), (8.98, 2.29), (7.97, 1.62), (9.1, 3.3), (8.9, 3.9)] if not up else [(8.1, 2.0), (8.9, 3.6), (9.05, 2.05)]
    detail(ch, maj, mnr, maj + mnr[:6], [q for q in slot], hole, pan); u, v = ch.pos[..., 2], np.abs(ch.pos[..., 0])
    hz = ch.lines([F((XF0_, 9.362), (3.742, 9.362))], .012); ch.mix(hz, BLACK, .5); a = [F((XF0_, 9.36), (XF0_, 10.23)), F((3.742, 9.36), (3.742, 9.73))]; ch.mix(ch.lines(a, .010), BLACK, .5)
    if up: decal(ch, roundel(NAVY, WHITE), 8.90, -s * 3.30, .46, .46, 1, 0)
    else: decal(ch, roundel(rgb('232a3a'), WHITE), 8.80, -s * 2.86, .31, .31, 1, 0)
    le_ = smooth(.055, .0, u - S.wing_le(v)); ch.mix(le_ * np.clip(.6 + ch.noise(.03, 1, 41) * .7, 0, 1), rgb('a3a7a8'), .45)
    if up:
        dash = [F((1.48, 7.60), (3.9, 8.61), 60)]; m = ch.lines([dash[0][i:i + 2] for i in range(0, 60, 2)], .007); ch.mix(m, rgb('3f464e'), .5)
        for q in (2.0, 3.2): im, r = text('NO STEP', rgb('3f464e'), h=40); decal(ch, im, 7.56 + (q - 1.41) * .424, -s * q, .16, .16 / r, 1, 0, rot=0, a=.7)
    else:
        for q in (2.10, 3.05): ch.mix(ch.lines([F((q, 7.9), (q, 9.1))], .05), rgb('8f9598'), .35)
    weather(ch); streaks(ch, 9.36, .5)


XF0_ = 1.452


def streaks(ch, z0, L):
    """dark streaks behind a hinge line"""
    z = ch.pos[..., 2]; m = (z > z0) * (ch.cov > 0) * np.exp(-np.maximum(z - z0, 0) / L) * np.clip(ch.noise(.028, 30, 21) - .1, 0, 1.5); ch.mix(np.clip(m, 0, 1) * .16, BLACK)


def stab(ch, up, side):
    camo(ch, 'up' if up else 'low'); F = lambda *q: np.array([(z, x) for x, z in q]); maj = [F((1.13, 11.47), (3.0, 12.78)), F((1.13, 13.18), (2.86, 13.10)), F((1.17, 11.4), (1.17, 13.3))]
    mnr = [F((1.17, 12.1), (2.9, 12.96)), F((1.17, 12.66), (2.8, 13.05)), F((1.6, 11.85), (1.6, 13.16)), F((2.1, 12.18), (2.1, 13.14)), F((2.6, 12.52), (2.6, 13.12))]; pan = [np.array([(z, x) for x, z in q]) for q in ([(1.17, 12.1), (1.6, 12.3), (1.6, 12.74), (1.17, 12.66)], [(2.1, 12.55), (2.6, 12.8), (2.6, 13.0), (2.1, 12.88)])]
    detail(ch, maj, mnr, maj + mnr[:2], (), [(12.2, 1.3), (12.9, 1.4)], pan); x, z = np.abs(ch.pos[..., 0]), ch.pos[..., 2]
    ch.mix(ch.poly([F((1.14, 11.86), (1.42, 12.0), (1.36, 12.34), (1.14, 12.28))]), rgb('6b747d') if up else rgb('8b9194'), .45); weather(ch)
    ch.mix(smooth(.045, .0, z - (11.32 + (x - 1.113) * .7219)) * .4, rgb('a3a7a8'))


def fin(ch, side):
    s = 1 if side == 'L' else -1; camo(ch, 'fin'); F = lambda *q: np.array(q, float)
    maj = [F((10.49, .74), (12.33, 2.64), (12.42, 2.79)), F((12.0, .69), (A.fin_hinge(2.58) - .055, 2.58)), F((12.41, 2.795), (13.59, 2.80)), F((13.0, 2.862), (13.62, 2.868)), F((10.2, .80), (12.9, .775)), F((13.06, 2.588), (13.50, 2.588))]
    mnr = [F((10.9, 1.16), (12.23, 1.16)), F((11.34, 1.62), (12.49, 1.62)), F((11.80, 2.10), (12.76, 2.10)), F((12.14, 2.45), (12.96, 2.45)), F((11.2, .78), (12.0, 1.62), (12.62, 2.45)), F((12.62, 1.30), (13.05, 1.30)), F((12.86, 1.75), (13.18, 1.75)), F((13.0, 2.15), (13.33, 2.15))]
    detail(ch, maj, mnr, maj[:3] + mnr[:4], (), [(11.03, 1.409), (11.79, 1.653), (12.6, 2.3)], [])
    y, z = ch.pos[..., 1], ch.pos[..., 2]; L = F((A.fin_hinge(.74) + .004, .74), (A.fin_hinge(2.58) + .004, 2.58)); ch.mix(ch.lines([L], .010), BLACK, .55)
    for a, b in ((12.99, 2.341), (12.71, 1.847), (12.43, 1.36), (12.14, .875)): ch.mix(ch.lines([F((a - .022, b - .042), (a + .026, b + .046))], .032), BLACK, .9)
    ch.mix(ch.lines([F((12.07, 1.63), (12.28, 1.965))], .078), rgb('7c858c'), .8); ch.mix(ch.lines([F((12.075, 1.64), (12.275, 1.955))], .054), rgb('aeb09a'), .95)           # formation light
    im, r = number('1488', WHITE); h = .245; decal(ch, im, 11.605, 1.295, h * r, h, s); im, r = number('88-8119', WHITE, .16); h = .158; decal(ch, im, 11.615, 1.010, h * r, h, s)
    shield = picture(180, 280, shield_); decal(ch, shield, 12.615, 2.318, .37, .44, s, a=.9)
    capm = smooth(2.80, 2.806, y) * smooth(12.99, 13.0, z) * smooth(2.868, 2.862, y); ch.mix(capm, rgb('9a9f9e'), .6); ch.mix(smooth(3.085, 3.10, y), BLACK, .5); weather(ch); streaks(ch, np.where(y < 2.59, A.fin_hinge(y), 99), .4)
    ch.mix(smooth(.05, .0, z - A.fin_le(y)) * (y < 2.8) * .45, rgb('b9bbb7'))


def shield_(d, k):
    g, l = T8(rgb('7d8890')), T8(rgb('d5d7d3')); P = [(30, 10), (150, 10), (172, 60), (160, 110), (170, 160), (160, 235), (120, 268), (90, 274), (60, 268), (20, 235), (10, 160), (20, 110), (8, 60)]
    d.polygon([(x * k, y * k) for x, y in P], fill=l); d.polygon([((x - 90) * .86 * k + 90 * k, (y - 140) * .90 * k + 140 * k) for x, y in P], fill=g); d.line([(x * k, y * k) for x, y in [(26, 120), (90, 236), (154, 120)]], fill=l, width=17 * k, joint='curve'); d.line([(x * k, y * k) for x, y in [(90, 60), (122, 122), (90, 176), (58, 122), (90, 60)]], fill=l, width=10 * k, joint='curve')


def spine(ch, side):
    camo(ch, 'up'); ch.col[:] = blend(ch.col, MID, np.full(ch.cov.shape, .6, np.float32)); maj = [ring(z, 0, ch.lo[1]) for z in (9.02, 10.34, 12.5)]; mnr = [ring(z, 0, ch.lo[1]) for z in (9.7, 11.0, 11.7)] + [np.array([(8.9, -.15), (12.95, -.15)])]; detail(ch, maj, mnr, (), (), [(9.4, -.08), (10.8, -.1), (12.8, -.1)], []); z, y, x = ch.pos[..., 2], ch.pos[..., 1], np.abs(ch.pos[..., 0]); ch.mix(smooth(13.05, 13.2, z), LIGHT2, .7)
    P, top = None, np.interp(z, [8.45, 9.2, 10, 11, 12, 13], [.50, .50, .49, .47, .43, .38]); ch.mix(smooth(.05, -.02, y - top) * .5, BLACK); weather(ch)


def nozzle(ch):
    """burnt metal: petals with bluish and brown bands"""
    z, u = ch.pos[..., 2], (ch.pos[..., 2] - 12.94) / .66; a = ch.noise(.018, 14, 51); b = ch.noise(.10, 1.2, 52); base = blend(np.broadcast_to(rgb('4c4a48'), ch.col.shape).copy(), rgb('6d655c'), smooth(.1, .8, u + b * .12)); base = blend(base, rgb('54586a'), smooth(.45, .62, u + b * .1) * (1 - smooth(.7, .85, u + b * .1)) * .5); ch.col[:] = base; ch.mul((1 + .13 * a + .05 * b).astype(np.float32))
    n = 14; per = np.radians(np.arange(n + 1) * 360 / n) * .4; L = []
    for p in per: ch.mix(ch.poly([np.array(rect(13.0, 13.62, p, p + .10 / n * 2 * np.pi * .4))]), BLACK, .72); L += [np.array([(13.03, p + .13 / n * 2.513), (13.6, p + .13 / n * 2.513)]), np.array([(13.03, p + .87 / n * 2.513), (13.6, p + .87 / n * 2.513)]), np.array([(13.05, p + .5 / n * 2.513), (13.5, p + .5 / n * 2.513)])]
    ch.mix(ch.lines(L, .004), BLACK, .45); ch.mix(ch.lines([ring(q, 0, 2.6) for q in (13.03, 13.20, 13.42)], .005), BLACK, .55); ch.mix(smooth(13.565, 13.59, z), rgb('a29a8e'), .55); ch.mix(smooth(13.03, 12.99, z), BLACK, .55); ch.mix(ch.dots(rivet_rows([ring(q, 0, 2.52) for q in (13.05, 13.18, 13.44)], .03, .008), .003), BLACK, .4)


def nozin(ch):
    v = (np.arange(ch.cov.shape[0]) + .5) / ch.s; u = (np.arange(ch.cov.shape[1]) / ch.s)[None].repeat(ch.cov.shape[0], 0); a = ch.noise(.02, 20, 61); c = blend(np.broadcast_to(rgb('7d7469'), ch.col.shape).copy(), rgb('2a2725'), smooth(.12, .62, u)); c = blend(c, rgb('0c0c0d'), smooth(.55, 1.15, u)); ch.col[:] = c; ch.mul((1 + .16 * a).astype(np.float32)); per = np.arange(15) * 2 * np.pi * .4 / 14
    ch.mix(ch.lines([np.array([(-.1, p), (.62, p)]) for p in per] + [np.array([(-.1, p + .02), (.62, p + .02)]) for p in per], .005), BLACK, .55); ch.mix(ch.lines([ring(q, 0, 2.6) for q in (.17, .36)], .006), BLACK, .4)


def ductin(ch):
    u = (np.arange(ch.cov.shape[1]) / ch.s)[None].repeat(ch.cov.shape[0], 0); c = blend(np.broadcast_to(rgb('b4b7b6'), ch.col.shape).copy(), rgb('8a8e8e'), smooth(.0, .3, u)); c = blend(c, rgb('3a3c3e'), smooth(.15, .85, u)); ch.col[:] = blend(c, rgb('121314'), smooth(.75, 1.6, u)); ch.mix(ch.lines([ring(q, 0, 2) for q in (.25, .75)], .006), BLACK, .5); weather(ch, 1.4)


def fan(ch):
    p = ch.pos; x, y = np.abs(p[..., 0]) - .70, p[..., 1] + .17; r, t = np.hypot(x, y), np.arctan2(y, x); b = .5 + .5 * np.cos(t * 26 + r * 14); ch.col[:] = blend(np.broadcast_to(rgb('1a1b1d'), ch.col.shape).copy(), rgb('6a6c6e'), (b ** 2 * smooth(.09, .12, r)).astype(np.float32)); ch.mix(smooth(.10, .09, r), rgb('3e4042'), .9); ch.mix(smooth(.24, .262, r), BLACK, .7)


def holder(ch):
    p = ch.pos; r = np.hypot(np.abs(p[..., 0]) - .4148, p[..., 1] - .051); ch.col[:] = rgb('141211'); ch.mix((np.abs(np.sin(r * 52)) > .86) * smooth(.03, .06, r), rgb('4a3c30'), .8)


def panel(ch):
    """instrument panel: screens, dials, knobs"""
    ch.col[:] = rgb('26282b'); R = lambda x0, x1, y0, y1: np.array(rect(x0, x1, y0, y1)); G = rgb('49c06a')
    # chart u: across (-.335 left .. .335 right), v: height
    for x in (-.155, .155):
        ch.mix(ch.poly([R(x - .078, x + .078, .245, .405)]), rgb('111214')); ch.mix(ch.poly([R(x - .060, x + .060, .263, .387)]), rgb('0a1a10')); q = [(x + .05 * np.cos(t), .30 + .05 * np.sin(t)) for t in np.linspace(.4, 2.74, 16)]; ch.mix(ch.lines([np.array(q), np.array([(x, .30), (x, .38)]), np.array([(x - .04, .33), (x + .03, .37)]), np.array([(x - .05, .275), (x + .05, .275)])], .0035), G, .9)
        for k in np.linspace(-.05, .05, 5): ch.mix(ch.dots([(x + k, .254), (x + k, .396), (x - .069, .325 + k), (x + .069, .325 + k)], .005), rgb('8a8d90'), .8)
    ch.mix(ch.poly([R(-.055, .055, .415, .505)]), rgb('0d0e10')); ch.mix(ch.lines([np.array([(-.045, .46), (.045, .46)]), np.array([(-.045, .48), (.02, .48)]), np.array([(-.045, .44), (.03, .44)])], .004), G, .8)
    for x, y, r in ((0, .335, .045), (0, .225, .040), (-.10, .17, .032), (.10, .17, .032), (-.19, .17, .03), (.19, .17, .03), (-.27, .30, .03), (.27, .30, .03), (.27, .38, .025), (-.27, .38, .025), (-.03, .12, .026), (.05, .12, .026)):
        ch.mix(ch.dots([(x, y)], r), rgb('080809')); ch.mix(ch.lines([np.array([(x + r * .86 * np.cos(t), y + r * .86 * np.sin(t)) for t in np.linspace(-.6, 3.8, 20)])], .0025), WHITE, .7); ch.mix(ch.lines([np.array([(x, y), (x + r * .6, y + r * .45)])], .003), WHITE, .9)
    g = np.random.default_rng(5); ch.mix(ch.dots(np.stack([g.uniform(-.31, .31, 60), g.uniform(.03, .13, 60)], 1), .005), rgb('9a9c9e'), .7); ch.mix(ch.dots([(-.22, .44), (-.20, .44)], .007), RED); ch.mix(ch.dots([(.22, .44), (.20, .44)], .007), YELLOW)


SWC = dict(black='141517', cockpit='4a4f54', console='26282b', seat='2b2c2d', cushion='4b4d38', suit='5a5f42', glove='4d5040', helmet='c3c6c6', visor='15130f', mask='34373a', metal='8b8d8e', light_l='b01818', light_r='14a048', light_w='e6e4d4', dark='34383d', rail='4b5056', white='cfcfc9', pitot='b9bab4', yellow='c29a22', harness='6a6b52', boot='1b1a19', hud='303a34', skin='a9aeae')


def swatches(ch):
    H, W = ch.cov.shape
    for i, n in enumerate(D.SW): a = ch.px(np.array([(i % 8) * D.CELL, (i // 8) * D.CELL])); b = ch.px(np.array([(i % 8 + 1) * D.CELL, (i // 8 + 1) * D.CELL])); x0, y0 = np.maximum(np.floor(a).astype(int), 0); x1, y1 = np.ceil(b).astype(int); ch.col[y0:y1, x0:x1] = rgb(SWC[n])
    ch.cov[:] = 1


def simple(ch, c, amount=1.0, ring_=(), lines=()):
    ch.col[:] = c
    if len(ring_) or len(lines): detail(ch, [ring(q, ch.lo[1], ch.hi[1]) for q in ring_], lines)
    weather(ch, amount)


def paint(ch):
    n, _, side = ch.name.partition('_')
    if n in ('front', 'rear'):
        body(ch, side); chevron(ch, side)
    elif n == 'duct': duct(ch, side)
    elif n in ('wingU', 'wingL'): wing(ch, n[-1] == 'U', side)
    elif n in ('stabU', 'stabL'): stab(ch, n[-1] == 'U', side)
    elif n == 'fin': fin(ch, side)
    elif n == 'spine': spine(ch, side)
    elif n == 'noz': nozzle(ch)
    elif n == 'nozin': nozin(ch)
    elif n == 'ductin': ductin(ch)
    elif n == 'fan': fan(ch)
    elif n == 'holder': holder(ch)
    elif n == 'panel': panel(ch)
    elif n == 'sw': swatches(ch)
    elif n == 'rail': simple(ch, rgb('4c525a'), 1.2, (7.22, 7.9, 8.7, 9.5))
    elif n == 'pylon': simple(ch, LIGHT2, 1.0, (7.9, 8.6, 9.2))
    elif n == 'pylon2': simple(ch, rgb('8d9498'), 1.0, (7.3, 8.0, 8.8))
    elif n == 'metal': simple(ch, rgb('6a6e72'))
    elif n in ('dark', 'skin'): ch.col[:] = rgb('26282a') if n == 'dark' else MID; ch.cov[:] = 1
    elif n == 'shelf': ch.col[:] = blend(np.broadcast_to(LIGHT2, ch.col.shape).copy(), MID, smooth(-.01, .01, ch.pos[..., 1] - .045)); weather(ch)
    elif n == 'pivot': ch.col[:] = MID if side == 'U' else LIGHT2; weather(ch)
    else: ch.col[:] = LIGHT2


# ---------------------------------------------------------------- packing
def pack(sizes, W, H):
    """places for rectangles (w, h) in W x H: free rectangles, best short side; None if they do not fit"""
    free = [(0, 0, W, H)]; out = [None] * len(sizes)
    for i in sorted(range(len(sizes)), key=lambda i: (-max(sizes[i]), -min(sizes[i]))):
        w, h = sizes[i]; best = None
        for f in free:
            for r, (a, b) in enumerate(((w, h), (h, w))):
                if a <= f[2] and b <= f[3]:
                    q = (min(f[2] - a, f[3] - b), max(f[2] - a, f[3] - b), f[1], f[0], r)
                    if best is None or q < best[0]: best = (q, f[0], f[1], a, b, r)
        if best is None: return None
        _, x, y, a, b, r = best; out[i] = (x, y, r); nf = []
        for f in free:
            if x >= f[0] + f[2] or x + a <= f[0] or y >= f[1] + f[3] or y + b <= f[1]: nf.append(f); continue
            if x > f[0]: nf.append((f[0], f[1], x - f[0], f[3]))
            if x + a < f[0] + f[2]: nf.append((x + a, f[1], f[0] + f[2] - x - a, f[3]))
            if y > f[1]: nf.append((f[0], f[1], f[2], y - f[1]))
            if y + b < f[1] + f[3]: nf.append((f[0], y + b, f[2], f[1] + f[3] - y - b))
        free = [f for k, f in enumerate(nf) if not any(j != k and g[0] <= f[0] and g[1] <= f[1] and g[0] + g[2] >= f[0] + f[2] and g[1] + g[3] >= f[1] + f[3] and (g != f or j < k) for j, g in enumerate(nf))]
    return out


def layout(patches, size=2048, dmax=260):
    """charts of both textures with their places; the resolution is as high as fits"""
    by = {}
    for p in patches:
        if p.mat == 'glass': continue
        if p.chart in ('dark', 'skin'): q = p.UV; p.UV = .02 + .06 * (q - q.reshape(-1, 2).min(0)) / np.maximum(np.ptp(q.reshape(-1, 2), axis=0), 1e-6)
        by.setdefault(p.chart, []).append(p)
    ch = {n: Chart(n, L) for n, L in by.items()}
    if 'sw' in ch: ch['sw'].lo = np.array([0., 0.]); ch['sw'].hi = np.array([8, (len(D.SW) + 7) // 8]) * D.CELL
    for n in ('dark', 'skin'):
        if n in ch: ch[n].lo = np.array([0., 0.]); ch[n].hi = np.array([.1, .1])
    out = {}
    for a, pre in ATLAS.items():
        L = [c for n, c in ch.items() if (pre and n.startswith(pre)) or (not pre and not any(q and n.startswith(q) for q in ATLAS.values()))]; lo, hi = 60., float(dmax)
        for _ in range(12):
            m = (lo + hi) / 2; r = pack([c.size(m) for c in L], size, size); lo, hi = (m, hi) if r else (lo, m)
        r = pack([c.size(lo) for c in L], size, size)
        for c, (x, y, t) in zip(L, r): c.at = (x, y, t); c.atlas = a
        out[a] = (lo, L); print(f'  texture {a}: {lo:.0f} pixels per metre, {len(L)} charts')
    return out


def uv(ch, q, D, size=2048):
    """chart coordinates -> texture coordinates (0..1, v downwards)"""
    p = (np.asarray(q, float) - ch.lo) * D * ch.k + 3.5; x, y, t = ch.at; p = p[..., ::-1] if t else p; return (p + [x, y]) / size


def one_chart(job):
    c, D = job; n = set(_body); c.open(D); paint(c); k = c.cov[..., None].astype(np.float32); a = cv2.resize(c.col * k, (c.w, c.h), interpolation=cv2.INTER_AREA); m = cv2.resize(c.cov.astype(np.float32), (c.w, c.h), interpolation=cv2.INTER_AREA)
    return a / np.maximum(m, 1e-3)[..., None], (m > .2).astype(np.uint8), {q: v for q, v in _body.items() if q not in n}


def textures(L, size=2048):
    """all textures; the charts are painted side by side by several processes"""
    recall(); jobs = sorted(((c, D) for D, ch in L.values() for c in ch), key=lambda j: -float(np.prod(j[0].hi - j[0].lo)))
    with get_context('fork').Pool(min(4, os.cpu_count() or 1)) as p: R = p.map(one_chart, jobs, chunksize=1)
    for _, _, d in R: _body.update(d)
    keep(); done = {c.name: r for (c, _), r in zip(jobs, R)}; return {n: texture([(c, *done[c.name][:2]) for c in ch], size) for n, (D, ch) in L.items()}


def texture(charts, size=2048):
    im = np.zeros((size, size, 3), np.float32); cov = np.zeros((size, size), np.uint8)
    for c, a, m in charts:
        if c.at[2]: a, m = a.transpose(1, 0, 2), m.T
        x, y, _ = c.at; im[y:y + m.shape[0], x:x + m.shape[1]] = a * m[..., None]; cov[y:y + m.shape[0], x:x + m.shape[1]] = m
    # colour runs on beyond the edges of the charts, so that no seams show at a distance
    _, lab = cv2.distanceTransformWithLabels(1 - cov, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); src = np.zeros(lab.max() + 1, np.int64); yy, xx = np.nonzero(cov); src[lab[yy, xx]] = yy * size + xx; im = im.reshape(-1, 3)[src[lab]].reshape(size, size, 3)
    return (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)
