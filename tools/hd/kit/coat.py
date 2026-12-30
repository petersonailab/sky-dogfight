"""The paint work of aircraft built by program. Every chart (a flat piece of the skin, see geom.py) is painted on a canvas of its own,
in metres, at twice the final resolution; then all charts are packed into square textures."""
import os, pickle
from multiprocessing import get_context
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from . import geom as G, bits as B
from .geom import smooth, normals

# HD_SCALE=2 in the environment: textures of twice the size (the canvas as it is painted), for close-ups in the trailer (tools/film)
BIG = int(os.environ.get('HD_SCALE', 1)); SS = 1 if BIG > 1 or os.environ.get('HD_DRAFT') else 2
# set by the aircraft: atlas {texture: beginnings of the names of its charts, None = all others}, dens {beginning of a chart's name: relative
# resolution}, paint(chart), outline(z) of the body (see geom.loft), chart_v(z, features, t, upper), store: file for sections worked out before
# (not in the repository) and mark, which tells whether it still fits, colours {name: hex} of the plain colours in bits.SW
# size: side of the textures in pixels, dmax: most pixels per metre, joints: how strongly the panel joints show (see detail), gaps: the same for the edges of doors and flaps (see gap).
# The numbers of the aircraft lie well BELOW what was measured on photographs of the real ones: the player does not want to see a grid on the aircraft and has asked for fainter lines three
# times (the last time on 2026-12-30). Lines painted by hand (ch.lines, a soft band along a hinge) have to be multiplied by them as well. `python3 test/models.py lines` measures the result.
JOB = dict(atlas={}, dens={}, paint=None, outline=None, chart_v=None, store=None, mark='', colours={}, size=2048, dmax=260, joints=1.0, gaps=1.0)


def setup(**k): JOB.update(k)


rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
BLACK, WHITE = rgb('17181a'), rgb('dedfdb')


# ---------------------------------------------------------------- canvases
class Chart:
    def __init__(self, name, patches):
        self.name, self.patches = name, patches; self.k = JOB['dens'].get(name.split('_')[0], 1.0)
        q = np.concatenate([p.UV.reshape(-1, 2) for p in patches]); self.lo, self.hi = q.min(0), q.max(0)

    def size(self, D):
        """final size in pixels for D pixels per metre, with a border of 3 pixels"""
        return [int(np.ceil(w * D * self.k)) + 7 for w in (self.hi - self.lo)]

    def open(self, D):
        self.w, self.h = self.size(D); self.s = D * self.k * SS; W, H = self.w * SS, self.h * SS
        self.col = np.zeros((H, W, 3), np.float32); self.cov = np.zeros((H, W), np.uint8); self.pos = np.zeros((H, W, 3), np.float32); self.nor = np.zeros((H, W, 3), np.float32)
        for p in self.patches:
            if p.ghost: continue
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

    def find(self, u, axis, q, a, b):
        """chart coordinate between a and b (looked through in this order) at which the surface passes the value q (axis 0: distance from the centre, 1: height) in the column u"""
        i = int(np.clip(round((u - self.lo[0]) * self.s + 3.5 * SS - .5), 0, self.cov.shape[1] - 1)); lo, hi = [(v - self.lo[1]) * self.s + 3.5 * SS - .5 for v in (min(a, b), max(a, b))]; j = np.arange(max(0, int(lo) - 1), min(self.cov.shape[0], int(hi) + 3)); j = j[self.cov[j, i] > 0]
        if not len(j): return a
        j = j if b > a else j[::-1]; d = self.pos[j, i, axis]; d = (np.abs(d) if axis == 0 else d) - q; k = np.flatnonzero(d[:-1] * d[1:] <= 0); r = float(j[np.argmin(np.abs(d))])
        if len(k): k = k[0]; e = d[k] - d[k + 1]; r = j[k] + (j[k + 1] - j[k]) * (d[k] / e if abs(e) > 1e-9 else 0)
        return (r + .5 - 3.5 * SS) / self.s + self.lo[1]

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


# ---------------------------------------------------------------- drawings in the plan and side view, projected on to the charts
PM = 100                      # pixels per metre of these drawings


def spline(P, n=14):
    """closed smooth curve through the points"""
    P = np.asarray(P, float); out = []
    for i in range(len(P)):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out)


class View:
    """a drawing in one of the main planes: (z, x) for top and bottom (axis 0), (z, y) for the side (axis 1); origin and size in metres"""
    def __init__(self, axis, origin, size): self.ax = axis; self.o = np.array(origin, float); self.sz = (int(size[0] * PM), int(size[1] * PM))
    def mask(self, L, blur=.018, smoothed=True):
        m = np.zeros(self.sz[::-1], np.uint8)
        for q in L: q = spline(q) if smoothed else np.asarray(q, float); cv2.fillPoly(m, [np.round((q - self.o) * PM * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        return cv2.GaussianBlur(m, (0, 0), blur * PM)
    def put(self, ch, m):
        """the drawing seen on the chart"""
        return cv2.remap(m, ((ch.pos[..., 2] - self.o[0]) * PM - .5).astype(np.float32), ((ch.pos[..., self.ax] - self.o[1]) * PM - .5).astype(np.float32), cv2.INTER_LINEAR).astype(np.float32) / 255


def blend(a, b, w): return a + (np.asarray(b, np.float32) - a) * np.asarray(w, np.float32)[..., None]


# ---------------------------------------------------------------- places on the body's charts
_body = {}


def bmap(z):
    k = round(float(z), 3)
    if k not in _body: _body[k] = JOB['outline'](k)
    return _body[k]


def recall():
    try:
        with open(JOB['store'], 'rb') as f: m, d = pickle.load(f)
        if m == JOB['mark']: _body.update(d)
    except (OSError, TypeError, ValueError, EOFError): pass


def keep():
    if not JOB['store']: return
    os.makedirs(os.path.dirname(JOB['store']), exist_ok=True)
    with open(JOB['store'], 'wb') as f: pickle.dump((JOB['mark'], _body), f)


def cross(q, s, i):
    """arc length at which q (one value per point i of the outline) changes its sign first; otherwise where it is smallest"""
    k = np.flatnonzero(q[:-1] * q[1:] <= 0)
    if not len(k): return s[i[np.argmin(np.abs(q))]]
    k = k[0]; d = q[k] - q[k + 1]; return s[i[k]] + (s[i[k + 1]] - s[i[k]]) * (q[k] / d if abs(d) > 1e-12 else 0)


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
def detail(ch, major=(), minor=(), riv=(), slots=(), holes=(), panels=(), w=.0042, k=None):
    """panel lines (dark, with a faint light edge), fine lines, rivets, slots (dark areas), round holes, slightly different panels.
    k: how strongly joints and rivets show (left out: JOB['joints']). 1: every joint is a dark line; much less for a smooth skin whose joints are filled and painted over"""
    k = JOB['joints'] if k is None else k
    if len(panels):
        g = np.random.default_rng(hash_(ch.name)); f = np.ones(ch.cov.shape, np.float32)
        for q in panels: f += (ch.poly([q], .002).astype(np.float32) / 255) * float(g.uniform(-.020, .016))
        ch.mul(f)
    r = rivet_rows(list(riv) if len(riv) else list(major)); m = ch.dots(r, .0027) if len(r) else ch.zero(); ch.mix(m, BLACK, .30 * k)
    if len(minor): ch.mix(ch.lines(minor, w * .72), BLACK, .36 * k)
    if len(major):
        m = ch.lines(major, w); hl = cv2.warpAffine(m, np.float32([[1, 0, SS * .9], [0, 1, SS * .9]]), m.shape[::-1]); ch.mix(np.clip(hl.astype(np.int16) - m, 0, 255).astype(np.uint8), WHITE, .13 * k); lum = np.clip((ch.col.mean(2) - .5) / .25, 0, 1); ch.mix(m.astype(np.float32) / 255 * (.60 - .16 * lum) * k, BLACK)
        ch.mix(cv2.GaussianBlur(m, (0, 0), .010 * ch.s), BLACK, .22 * k)       # dirt that gathers along the joints
    if len(slots): ch.mix(ch.poly(slots), BLACK, .93)
    if len(holes): ch.mix(ch.dots(holes, .007 + .003 * k), BLACK, .85 * (1 + k) / 2)


def gap(ch, L, w=.0052, a=.32):
    """edge of something that opens (door, canopy, flap): a thin dark line, clearer than a closed joint; a: how dark, times JOB['gaps']"""
    ch.mix(ch.lines(L, w), BLACK, a * JOB['gaps'])


def grille(ch, Q, n=5):
    """opening behind bars; Q: four corners, the bars run from the side 0-1 to the side 3-2"""
    Q = np.asarray(Q, float)[:4]; ch.mix(ch.poly([Q]), rgb('22262a'), .95); t = (np.arange(n) + .5) / n; ch.mix(ch.lines([np.array([Q[0] + (Q[1] - Q[0]) * k, Q[3] + (Q[2] - Q[3]) * k]) for k in t], .0065), rgb('7f8890'), .85); ch.mix(ch.lines([np.concatenate([Q, Q[:1]])], .005), BLACK, .6)


def weather(ch, amount=1.0, streak=1.0):
    """fading, stains and streaks along the airflow"""
    f = 1 + amount * (.020 * ch.noise(.55, 1.6, 1) + .013 * ch.noise(.13, 2.2, 2) + .008 * ch.noise(.03, 1.5, 3)); f -= streak * .022 * np.clip(ch.noise(.085, 9, 4) - .35, 0, 1.6) * np.clip(.6 + ch.noise(.7, 1.5, 5), 0, 1.3); ch.mul(f.astype(np.float32))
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


def streaks(ch, z0, L):
    """soft dirt behind a hinge line: broad and faint, for a comb of fine dark lines looks like panel lines"""
    z = ch.pos[..., 2]; m = (z > z0) * (ch.cov > 0) * np.exp(-np.maximum(z - z0, 0) / L) * np.clip(ch.noise(.10, 8, 21) + .3, 0, 1.5); ch.mix(np.clip(m, 0, 1) * .055, BLACK)


def swatches(ch):
    H, W = ch.cov.shape
    for i, n in enumerate(B.SW): a = ch.px(np.array([(i % 8) * B.CELL, (i // 8) * B.CELL])); b = ch.px(np.array([(i % 8 + 1) * B.CELL, (i // 8 + 1) * B.CELL])); x0, y0 = np.maximum(np.floor(a).astype(int), 0); x1, y1 = np.ceil(b).astype(int); ch.col[y0:y1, x0:x1] = rgb(JOB['colours'][n])
    ch.cov[:] = 1


def simple(ch, c, amount=1.0, ring_=(), lines=()):
    ch.col[:] = c
    if len(ring_) or len(lines): detail(ch, [ring(q, ch.lo[1], ch.hi[1]) for q in ring_], lines)
    weather(ch, amount)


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


def layout(patches):
    """charts of both textures with their places; the resolution is as high as fits"""
    by = {}; size, dmax = JOB['size'] * BIG, JOB['dmax'] * BIG
    for p in patches:
        if p.mat == 'glass': continue
        if p.chart in ('dark', 'skin'): q = p.UV; p.UV = .02 + .06 * (q - q.reshape(-1, 2).min(0)) / np.maximum(np.ptp(q.reshape(-1, 2), axis=0), 1e-6)
        by.setdefault(p.chart, []).append(p)
    ch = {n: Chart(n, L) for n, L in by.items()}
    if 'sw' in ch: ch['sw'].lo = np.array([0., 0.]); ch['sw'].hi = np.array([8, (len(B.SW) + 7) // 8]) * B.CELL
    for n in ('dark', 'skin'):
        if n in ch: ch[n].lo = np.array([0., 0.]); ch[n].hi = np.array([.1, .1])
    out = {}
    for a, pre in JOB['atlas'].items():
        L = [c for n, c in ch.items() if (pre and n.startswith(pre)) or (not pre and not any(q and n.startswith(q) for q in JOB['atlas'].values()))]; lo, hi = 60., float(dmax)
        for _ in range(12):
            m = (lo + hi) / 2; r = pack([c.size(m) for c in L], size, size); lo, hi = (m, hi) if r else (lo, m)
        r = pack([c.size(lo) for c in L], size, size)
        for c, (x, y, t) in zip(L, r): c.at = (x, y, t); c.atlas = a
        out[a] = (lo, L); print(f'  texture {a}: {lo:.0f} pixels per metre, {len(L)} charts')
    return out


def uv(ch, q, D):
    """chart coordinates -> texture coordinates (0..1, v downwards)"""
    p = (np.asarray(q, float) - ch.lo) * D * ch.k + 3.5; x, y, t = ch.at; p = p[..., ::-1] if t else p; return (p + [x, y]) / (JOB['size'] * BIG)


def one_chart(job):
    c, D = job; n = set(_body); c.open(D); JOB['paint'](c); k = c.cov[..., None].astype(np.float32); a = cv2.resize(c.col * k, (c.w, c.h), interpolation=cv2.INTER_AREA); m = cv2.resize(c.cov.astype(np.float32), (c.w, c.h), interpolation=cv2.INTER_AREA)
    return a / np.maximum(m, 1e-3)[..., None], (m > .2).astype(np.uint8), {q: v for q, v in _body.items() if q not in n}


def textures(L):
    """all textures; the charts are painted side by side by several processes"""
    recall(); jobs = sorted(((c, D) for D, ch in L.values() for c in ch), key=lambda j: -float(np.prod(j[0].hi - j[0].lo)))
    with get_context('fork').Pool(min(4, os.cpu_count() or 1)) as p: R = p.map(one_chart, jobs, chunksize=1)
    for _, _, d in R: _body.update(d)
    keep(); done = {c.name: r for (c, _), r in zip(jobs, R)}; return {n: texture([(c, *done[c.name][:2]) for c in ch], JOB['size'] * BIG) for n, (D, ch) in L.items()}


def texture(charts, size):
    im = np.zeros((size, size, 3), np.float32); cov = np.zeros((size, size), np.uint8)
    for c, a, m in charts:
        if c.at[2]: a, m = a.transpose(1, 0, 2), m.T
        x, y, _ = c.at; im[y:y + m.shape[0], x:x + m.shape[1]] = a * m[..., None]; cov[y:y + m.shape[0], x:x + m.shape[1]] = m
    # colour runs on beyond the edges of the charts, so that no seams show at a distance
    _, lab = cv2.distanceTransformWithLabels(1 - cov, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); src = np.zeros(lab.max() + 1, np.int64); yy, xx = np.nonzero(cov); src[lab[yy, xx]] = yy * size + xx; im = im.reshape(-1, 3)[src[lab]].reshape(size, size, 3)
    return (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)
