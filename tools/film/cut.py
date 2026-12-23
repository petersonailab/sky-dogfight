"""The cutting room: puts the shots in order (24 frames a second, 120 beats a minute: 12 frames = 1 beat, 48 = 1 bar), grades them,
adds the titles, the film grain and the black bars, and marries the picture to the sound.

python3 tools/film/cut.py <folder> stills <frame,frame…>     finished frames as pictures -> <folder>/still_*.jpg
python3 tools/film/cut.py <folder> reel [shot …]             all shots (or some) graded and titled -> <folder>/reel/*.mkv
python3 tools/film/cut.py <folder> poster <out.jpg> [shot frame]   a frame with the name of the game below it; <folder>/cover.jpg becomes the cover of the file
python3 tools/film/cut.py <folder> print <out.mp4>           the reel and <folder>/audio/mix.wav -> one file (H.264 + AAC)
--draft: takes the small pictures of `shoot.py draft` where the real ones are still missing"""
import json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, PH, FPS = 1920, 1080, 804, 24; TOP = (H - PH) // 2

# shot, first frame used, how many; o: ex exposure, punch zoom on the cut, flash white on the cut
CUT = [
    ('dawn', 0, 120, dict(ex=0.92)), ('nose', 0, 96, {}), ('glass', 0, 72, {}), ('burst', 0, 96, {}),
    ('hero', 0, 108, {}), ('fin', 0, 84, {}), ('sweep', 0, 108, dict(punch=.03)), ('skim', 0, 84, {}), ('bays', 0, 120, dict(punch=.03)), ('climb', 0, 72, {}),
    ('charge', 0, 72, dict(punch=.05)), ('lock', 0, 60, {}), ('rail', 0, 24, {}), ('seeker', 0, 36, {}), ('angel', 0, 60, dict(punch=.04, flash=.7)), ('evade', 0, 60, {}), ('canyon', 0, 48, {}), ('merge', 6, 24, {}),
    ('raptor', 0, 60, dict(punch=.03)), ('side', 0, 36, {}), ('phoenix', 0, 36, {}), ('splash', 0, 60, {}), ('pit', 0, 72, {}), ('fire', 0, 72, {}),
    ('f16', 6, 12, dict(punch=.06, flash=.35)), ('m2k', 6, 12, dict(punch=.06, flash=.35)), ('raf', 6, 12, dict(punch=.06, flash=.35)), ('spit', 6, 12, dict(punch=.06, flash=.35)),
    ('mirror', 0, 96, dict(ex=1.0)), ('away', 0, 72, {}), ('trio', 0, 72, {}), ('title', 0, 204, dict(flash=1.0, ex=0.62))]
AT = {}; TOTAL = 0
for _n, _a, _d, _o in CUT: AT[_n] = TOTAL; TOTAL += _d

# ---------- type ----------
NOTO = '/usr/share/fonts/opentype/noto/'; FACE = dict(serif=(NOTO + 'NotoSerifCJK-Black.ttc', 3), serif2=(NOTO + 'NotoSerifCJK-SemiBold.ttc', 3), sans=(NOTO + 'NotoSansCJK-Medium.ttc', 3), sansb=(NOTO + 'NotoSansCJK-Black.ttc', 3), latin='InterDisplay-SemiBold.otf', latin2='InterDisplay-Medium.otf')
SS = 4; _fonts = {}
PAPER, AMBER = (0.955, 0.965, 0.975), (1.0, 0.70, 0.30)


def font(face, px):
    k = (face, round(px * SS))
    if k not in _fonts:
        f = FACE[face]
        if isinstance(f, str): f = (subprocess.run(['fc-list', f':file', 'file'], capture_output=True, text=True).stdout and next(l.split(':')[0] for l in subprocess.run(['fc-list'], capture_output=True, text=True).stdout.splitlines() if '/' + f + ':' in l), 0)
        _fonts[k] = ImageFont.truetype(f[0], k[1], index=f[1])
    return _fonts[k]


def width(text, face, px, track): f = font(face, px); return sum(f.getlength(c) for c in text) / SS + track * px * max(0, len(text) - 1)


def word(text, face, px, track=0.0, x=0.0, y=0.0, align='c'):   # one line of letters as a mask of the whole frame; x, y: middle (or left end) of the line, track: space between letters in ems
    f = font(face, px); w = width(text, face, px, track); x0 = x - w / 2 if align == 'c' else x if align == 'l' else x - w; pad = int(px * 0.6); X, Y = int(np.floor(x0)) - pad, int(np.floor(y - px * 0.75)); bw, bh = int(w) + 2 * pad + 2, int(px * 1.5)
    im = Image.new('L', (bw * SS, bh * SS)); d = ImageDraw.Draw(im); p = (x0 - X) * SS; base = (y - Y + px * 0.36) * SS
    for c in text: d.text((p, base), c, fill=255, font=f, anchor='ls'); p += f.getlength(c) + track * px * SS
    a = cv2.resize(np.asarray(im, np.float32) / 255, (bw, bh), interpolation=cv2.INTER_AREA); m = np.zeros((H, W), np.float32); y0, y1, x1, x2 = max(0, Y), min(H, Y + bh), max(0, X), min(W, X + bw)
    if y1 > y0 and x2 > x1: m[y0:y1, x1:x2] = a[y0 - Y:y1 - Y, x1 - X:x2 - X]
    return m


def bar(x, y, w, h):   # a filled box with soft (sub-pixel) ends
    m = np.zeros((H, W), np.float32); X = np.clip(np.minimum(np.arange(W) + 1, x + w) - np.maximum(np.arange(W), x), 0, 1); Y = np.clip(np.minimum(np.arange(H) + 1, y + h) - np.maximum(np.arange(H), y), 0, 1); return (Y[:, None] * X[None]).astype(np.float32)


def soft(m, s):
    k = max(1, int(s / 3)); q = cv2.resize(m, (W // k, H // k), interpolation=cv2.INTER_AREA) if k > 1 else m; q = cv2.GaussianBlur(q, (0, 0), s / k); return cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR) if k > 1 else q


ease = lambda t: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, t))); out = lambda t: 1 - (1 - min(1.0, max(0.0, t))) ** 3


def lay(im, m, col=PAPER, a=1.0, glow=0.0, shade=0.0, spread=14):   # letters over the picture, with a dark breath behind them and a glow around them
    if a <= 0: return im
    if shade: s = np.clip(soft(m, spread) * 2.2, 0, 1) * shade * a; im = im * (1 - s[..., None])
    if glow: g = soft(m, 9) * 0.6 + soft(m, 34) * 0.9; im = im + (g * glow * a)[..., None] * np.array(col, np.float32)
    c = col if isinstance(col, np.ndarray) else np.array(col, np.float32); k = (m * a)[..., None]; return im * (1 - k) + c * k


def span(f, a, b, i=8, o=10): return ease((f - a) / i) * ease((b - f) / o)   # visible from frame a to b, with soft ends


# ---------- the titles: f = frame of the film ----------
def line(im, f, a, b, text, x, y, px=58, i=16, o=14, ink=False):   # a quiet sentence whose letters drift apart; ink: dark letters on a bright picture
    k = span(f, a, b, i, o); u = (f - a) / (b - a)
    if ink and k > 0: m = word(text, 'serif', px, 0.34 + 0.10 * u, x, y); return lay(im * (1 + 0.10 * k * soft(m, 40)[..., None]), m, (0.07, 0.10, 0.15), k * 0.94)
    return lay(im, word(text, 'serif2', px, 0.34 + 0.10 * u, x, y), a=k, glow=0.25, shade=0.55, spread=26) if k > 0 else im


def card(im, f, a, b, name, latin, note, x=132, y=846):   # name of an aircraft, lower left
    if not a <= f < b: return im
    k = span(f, a, b, 6, 10); u = f - a; g = np.clip(1 - np.hypot((np.arange(W)[None] - 60) / 980, (np.arange(H)[:, None] - 960) / 460), 0, 1).astype(np.float32) ** 1.3; im = im * (1 - 0.72 * k * g[..., None])
    h = 128 * out(u / 9); im = lay(im, bar(x, y + 62 - h, 4, h), AMBER, k); s = 26 * (1 - out((u - 2) / 14)); q = ease((u - 2) / 10) * k
    im = lay(im, word(name, 'serif', 82, 0.10 + 0.02 * u / 60, x + 30 - s, y - 22, 'l'), a=q, glow=0.10, shade=0.35); q = ease((u - 8) / 10) * k
    im = lay(im, word(latin, 'latin', 23, 0.30, x + 34 - s * 0.6, y + 40, 'l'), AMBER, q, shade=0.3, spread=8); im = lay(im, word(note, 'sans', 22, 0.22, x + 34 + width(latin, 'latin', 23, 0.30) + 34 - s * 0.6, y + 40, 'l'), a=q * 0.85, shade=0.3, spread=8); return im


def shout(im, f, a, text, n=26, y=540, px=118):   # one big word on a blow
    u = f - a
    if not 0 <= u < n: return im
    k = min(1, (u + 1) / 2) * ease((n - u) / 9); z = 1 + 0.55 * np.exp(-u / 1.6); m = word(text, 'serif', px * z, 0.62 + 0.10 * u / n, W / 2, y); w = width(text, 'serif', px, 0.62 + 0.10 * u / n) / 2 + 60; l = 150 * out(u / 8)
    im = lay(im, m, a=k, glow=0.30 + 0.9 * np.exp(-u / 3), shade=0.6, spread=30)
    return lay(im, np.maximum(bar(W / 2 - w - l, y - 1, l, 2), bar(W / 2 + w, y - 1, l, 2)), AMBER, k * 0.9)


def note(im, f, a, b, text):   # under the picture, in the black: what the player is looking at
    k = span(f, a, b, 6, 6)
    if k <= 0: return im
    y = TOP + PH + 66; im = lay(im, bar(96, y - 8, 5, 18), AMBER, k); im = lay(im, word('實機畫面', 'sans', 24, 0.24, 116, y, 'l'), a=k * 0.92); return lay(im, word(text, 'sans', 24, 0.24, W - 96, y, 'r'), a=k * 0.92)


_metal = None


def metal():   # letters like polished metal: sky above, dark horizon, light below
    global _metal
    if _metal is None:
        y = np.linspace(0, 1, 7); C = np.array([[1, 1, 1], [.86, .90, .95], [.62, .70, .80], [.36, .43, .53], [.80, .84, .88], [1, .985, .95], [.88, .84, .78]], np.float32); t = np.clip((np.arange(H) - 352) / 176, 0, 1); _metal = np.stack([np.interp(t, y, C[:, i]) for i in range(3)], 1).astype(np.float32)[:, None].repeat(W, 1)
    return _metal


def end(im, f):   # the name of the game and where to find it
    a = AT['title']; u = f - a
    if u < 0: return im
    k = min(1, (u + 1) / 3) * ease((TOTAL - 8 - f) / 26); z = 1 + 0.16 * np.exp(-u / 5) + 0.0002 * u; y = 440; m = word('蒼穹纏鬥', 'serif', 176 * z, 0.17 + 0.0002 * u, W / 2 + 4, y); im = lay(im, m, (0, 0, 0), 0.0, shade=0.75, spread=46)
    im = im * (1 - np.clip(soft(m, 5) * 1.6, 0, 1)[..., None] * 0.55 * k); im = lay(im, m, metal(), k, glow=0.16 + 0.8 * np.exp(-u / 6)); s = (u - 30) / 26   # a gleam runs over the letters
    if 0 < s < 1: X = np.arange(W)[None] - (400 + 1150 * s) + (np.arange(H)[:, None] - y) * 0.5; g = np.exp(-(X / 60) ** 2).astype(np.float32) * m * k; im = im + (g * 0.9)[..., None] + (soft(g, 16) * 0.8)[..., None]
    q = ease((u - 10) / 14) * k; l = 250 * out((u - 10) / 22); w = width('SKY DOGFIGHT', 'latin', 33, 0.62) / 2 + 44; im = lay(im, word('SKY DOGFIGHT', 'latin', 33, 0.62, W / 2 + 8, 574), AMBER, q, glow=0.15, shade=0.5, spread=10); im = lay(im, np.maximum(bar(W / 2 - w - l, 573, l, 2), bar(W / 2 + w, 573, l, 2)), AMBER, q * 0.8)
    q = ease((u - 58) / 16) * k; im = lay(im, word('打開電腦瀏覽器，立刻起飛', 'serif2', 42, 0.20, W / 2, 688), a=q, shade=0.6, spread=18)
    q = ease((u - 76) / 16) * k; t = 'petersonailab.github.io/sky-dogfight'; w = width(t, 'latin2', 33, 0.05) / 2 + 40; box = bar(W / 2 - w, 744, 2 * w, 62); rim = box - bar(W / 2 - w + 2, 746, 2 * w - 4, 58); im = lay(im, box, (0.02, 0.03, 0.05), q * 0.55); im = lay(im, rim, AMBER, q * 0.9); im = lay(im, word(t, 'latin2', 33, 0.05, W / 2, 775), a=q)
    q = ease((u - 92) / 16) * k; im = lay(im, word('15 款戰機　多人連線　免費免安裝', 'sans', 25, 0.24, W / 2, 858), a=q * 0.92, shade=0.6, spread=12)
    q = ease((u - 104) / 16) * k; im = lay(im, word('全片畫面皆由遊戲引擎繪製　配樂與音效自製', 'sans', 17, 0.14, W / 2, 990), a=q * 0.62)
    im = lay(im, word('3D models (CC BY 4.0, Sketchfab):  Su-30, Rafale — andertan   F-16 — Carlos.Maciel   Mirage 2000, AIM-120 — Jeyhun1985   Spitfire — KojfDiscord   AIM-9, AIM-54 — Civorsky   R-73 — Rhine_Lab_Muelsyse', 'latin2', 14, 0.02, W / 2, 1024), a=q * 0.5); return im


def titles(im, f):
    A = AT; im = line(im, f, 14, 60, '每一片天空', 1290, 500); im = line(im, f, 66, 116, '都有人守護', 1290, 500); im = line(im, f, A['burst'] + 57, A['burst'] + 95, '這一次，輪到你', W / 2, 480, 72, 8, 8, True)
    im = card(im, f, A['hero'] + 6, A['hero'] + 84, '經國號', 'F-CK-1 CHING-KUO', '臺灣自製戰機'); im = card(im, f, A['sweep'] + 6, A['sweep'] + 84, '雄貓', 'F-14A TOMCAT', '可變後掠翼'); im = card(im, f, A['bays'] + 6, A['bays'] + 84, '猛禽', 'F-22A RAPTOR', '內置彈艙')
    im = shout(im, f, A['charge'], '迎戰', 30); im = shout(im, f, A['splash'] + 24, '擊落', 26)
    for n, t in (('lock', '雷達鎖定與飛彈發射'), ('evade', '三九機動甩開飛彈'), ('raptor', '猛禽彈艙開啟'), ('pit', '3D 座艙與抬頭顯示器')): d = next(c[2] for c in CUT if c[0] == n); im = note(im, f, A[n] + 2, A[n] + d - 1, t)
    a = A['f16']
    if a <= f < a + 48: k = span(f, a, a + 48, 3, 5); u = (f - a) / 48; im = lay(im, word('15 款戰機　任你駕駛', 'serif', 66, 0.30 + 0.06 * u, W / 2, 846), a=k, glow=0.35, shade=0.75, spread=30)
    return end(im, f)


# ---------- the look ----------
_vig = None; _grain = None


def grade(x, o, f0):   # x: display values 0..1 of the picture; darker and denser than the game, cool shadows, warm lights
    global _vig
    h, w = x.shape[:2]; L = np.power(np.clip(x, 0, 1), 2.2) * o.get('ex', 1.0) * 0.94
    glow = cv2.resize(np.maximum(L - 0.72, 0), (w // 8, h // 8), interpolation=cv2.INTER_AREA); glow = cv2.resize(cv2.GaussianBlur(glow, (0, 0), 5), (w, h)); L = L + glow * np.array([0.34, 0.15, 0.06], np.float32)   # bright edges bleed a little red, as on film
    y = L @ np.array([0.2126, 0.7152, 0.0722], np.float32); d = np.power(np.clip(y, 0, 2), 1 / 2.2); s = d / (1 + 0.0 * d)
    s = np.interp(s, [0, .04, .12, .25, .40, .55, .70, .85, 1.0, 1.25], [0, .020, .084, .220, .400, .590, .762, .892, .968, 1.0]).astype(np.float32); k = (np.power(s, 2.2) / np.maximum(y, 1e-5))[..., None]; L = L * k; y = y * k[..., 0]
    sat = 1.06 - 0.22 * np.clip((s - 0.72) / 0.28, 0, 1); L = y[..., None] + (L - y[..., None]) * sat[..., None]; sh = np.clip(1 - s / 0.5, 0, 1)[..., None] ** 1.5; hi = np.clip((s - 0.45) / 0.55, 0, 1)[..., None]
    L = L * (1 + sh * np.array([-0.10, 0.015, 0.09], np.float32) + hi * np.array([0.028, 0.004, -0.045], np.float32)) + sh * np.array([0.0, 0.0006, 0.0014], np.float32); x = np.power(np.clip(L, 0, 1), 1 / 2.2)
    if _vig is None or _vig.shape[:2] != (h, w): X, Y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h)); _vig = (1 - 0.20 * np.clip(X * X * 0.8 + Y * Y * 0.45, 0, 1.3) ** 1.4).astype(np.float32)[..., None]
    return x * _vig


def grain(im, f):   # fine silver grain, strongest in the middle tones; also hides the steps between 8-bit shades
    global _grain
    if _grain is None: r = np.random.default_rng(3); g = r.normal(size=(6, H + 64, W + 64)).astype(np.float32); _grain = [cv2.GaussianBlur(q, (0, 0), 0.7) * 1.9 + cv2.GaussianBlur(q[::-1], (0, 0), 1.6) * 1.6 for q in g]
    r = np.random.default_rng(f); g = _grain[f % 6]; a, b = r.integers(0, 64, 2); g = g[a:a + H, b:b + W]; g = g[:, ::-1] if r.random() < .5 else g; y = im[TOP:TOP + PH] @ np.array([0.3, 0.55, 0.15], np.float32); im[TOP:TOP + PH] += (g[TOP:TOP + PH] * (0.0030 + 0.0052 * np.sqrt(np.clip(y * (1.12 - y), 0, 1))))[..., None]; return im


def form(x, k=1.5):   # more shape in the large soft areas (clouds, sky): what differs from its wide surroundings stands out more, but no glow appears along hard edges
    y = x @ np.array([0.2126, 0.7152, 0.0722], np.float32); h, w = y.shape; q = cv2.resize(y, (w // 6, h // 6), interpolation=cv2.INTER_AREA); box = lambda a: cv2.blur(a, (27, 27)); m = box(q); v = box(q * q) - m * m; a = v / (v + 0.012); b = box(m * (1 - a)); a = box(a)
    d = y - cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR) * y - cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR); return np.clip(x + np.clip(d * k, -0.12, 0.12)[..., None], 0, 4)


def crisp(x, k=0.48):   # brings back the fine lines that the lens and the moving shutter took away
    y = x @ np.array([0.2126, 0.7152, 0.0722], np.float32); d = (y - cv2.GaussianBlur(y, (0, 0), 1.15)) * k + (y - cv2.GaussianBlur(y, (0, 0), 3.0)) * k * 0.22; return np.clip(x + np.clip(d, -0.09, 0.09)[..., None], 0, 4)


def finish(x, i, f, o):   # x: picture of the shot (any size), i: frame within the cut, f: frame of the film
    if x.shape[:2] != (PH, W): x = cv2.resize(x, (W, PH), interpolation=cv2.INTER_CUBIC)
    z = 1 + o.get('punch', 0) * np.exp(-i / 5.0)
    if z > 1.001: x = cv2.warpAffine(x, np.array([[z, 0, W / 2 * (1 - z)], [0, z, PH / 2 * (1 - z)]], np.float32), (W, PH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    x = grade(crisp(form(x)), o, f); im = np.zeros((H, W, 3), np.float32); im[TOP:TOP + PH] = x
    if o.get('flash'): w = o['flash'] * np.exp(-i / 3.2); im[TOP:TOP + PH] = im[TOP:TOP + PH] * (1 - w) + w * np.array([1.0, 0.97, 0.92], np.float32)
    k = ease((f + 1) / 20) * (ease((TOTAL - 4 - f) / 26))
    im[TOP:TOP + PH] *= k; im = titles(im, f); return grain(im, f)


# ---------- machinery ----------
def source(folder, shot, first, n, draft):   # the frames of a shot as display values
    p = f'{folder}/film/{shot}.mkv'; note = f'{folder}/film/{shot}.json'; first -= json.load(open(note))['first'] if os.path.exists(p) and os.path.exists(note) else 0
    if not os.path.exists(p):
        if not draft: raise SystemExit(f'{shot}: not filmed yet')
        p = f'{folder}/draft/{shot}.mkv'
    w, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip().split(',')[:2]); q = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', p, '-vf', f'select=gte(n\\,{first})', '-fps_mode', 'passthrough', '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-'], stdout=subprocess.PIPE); x = None
    for _ in range(n):
        d = q.stdout.read(w * h * 6)
        if len(d) == w * h * 6: x = np.frombuffer(d, '<u2').reshape(h, w, 3).astype(np.float32) / 65535
        yield x
    q.stdout.close(); q.terminate()


def still(a):
    folder, f, draft = a; cv2.setNumThreads(1)
    for shot, first, n, o in CUT:
        if AT[shot] <= f < AT[shot] + n: i = f - AT[shot]; x = [*source(folder, shot, first + i, 1, draft)][0]; im = finish(x, i, f, o); p = f'{folder}/still_{f:04d}_{shot}.jpg'; cv2.imwrite(p, (np.clip(im[..., ::-1], 0, 1) * 255 + 0.5).astype(np.uint8), [1, 95]); return p


def poster(folder, p, shot='away', i=40):   # a still with the name of the game below it: the cover of the file
    first, o = next((c[1], c[3]) for c in CUT if c[0] == shot); x = next(iter(source(folder, shot, first + i, 1, False))); im = finish(x, i, AT[shot] + i, {**o, 'flash': 0})[TOP:TOP + PH]; c = np.zeros((H, W, 3), np.float32); c[:PH] = im * np.clip((PH - np.arange(PH)) / 150, 0, 1)[:, None, None] ** 0.8
    y = 872; m = word('蒼穹纏鬥', 'serif', 168, 0.17, W / 2 + 4, y); c = lay(c, m, (0, 0, 0), 0.0, shade=0.6, spread=40); c = lay(c, m, np.roll(metal(), y - 440, 0), 1, glow=0.16); w = width('SKY DOGFIGHT', 'latin', 33, 0.62) / 2 + 44; c = lay(c, word('SKY DOGFIGHT', 'latin', 33, 0.62, W / 2 + 8, 1006), AMBER, 1, glow=0.15); c = lay(c, np.maximum(bar(W / 2 - w - 250, 1005, 250, 2), bar(W / 2 + w, 1005, 250, 2)), AMBER, 0.8)
    cv2.imwrite(p, (np.clip(c[..., ::-1], 0, 1) * 255 + 0.5).astype(np.uint8), [1, 92]); return p


def reel(a):
    folder, k, draft = a; cv2.setNumThreads(1); shot, first, n, o = CUT[k]; p = f'{folder}/reel/{k:02d}_{shot}.mkv'; e = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '4', '-pix_fmt', 'yuv444p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', p], stdin=subprocess.PIPE)
    for i, x in enumerate(source(folder, shot, first, n, draft)): e.stdin.write((np.clip(finish(x, i, AT[shot] + i, o), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    e.stdin.close(); e.wait(); return shot


def main():
    a = [x for x in sys.argv[1:] if x != '--draft']; draft = '--draft' in sys.argv; folder, mode, rest = a[0], a[1], a[2:]
    if mode == 'stills':
        with ProcessPoolExecutor(3) as ex: print(*ex.map(still, [(folder, int(f), draft) for f in rest[0].split(',')]), sep='\n')
    if mode == 'poster': print(poster(folder, *rest[:2], *map(int, rest[2:])))
    if mode == 'reel':
        os.makedirs(f'{folder}/reel', exist_ok=True); todo = [k for k, c in enumerate(CUT) if not rest or c[0] in rest]; todo.sort(key=lambda k: -CUT[k][2])
        with ProcessPoolExecutor(int(os.environ.get('JOBS', 4))) as ex:
            for s in ex.map(reel, [(folder, k, draft) for k in todo]): print(s, flush=True)
    if mode == 'print':
        l = f'{folder}/reel/list.txt'; open(l, 'w').write(''.join(f"file '{os.path.abspath(folder)}/reel/{k:02d}_{c[0]}.mkv'\n" for k, c in enumerate(CUT))); rate = os.environ.get('RATE', '14M')
        v = ['-c:v', 'libx264', '-preset', os.environ.get('PRESET', 'slow'), '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-crf', os.environ.get('CRF', '17'), '-maxrate', rate, '-bufsize', '28M', '-tune', 'film', '-g', '48', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']; s = ['-vf', os.environ['SCALE']] if os.environ.get('SCALE') else []
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-r', str(FPS), '-i', l, '-i', f'{folder}/audio/mix.wav', '-map', '0:v', '-map', '1:a', *s, *v, '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-t', str(TOTAL / FPS), '-movflags', '+faststart', '-metadata', 'title=蒼穹纏鬥 Sky Dogfight', rest[0]], check=True); c = f'{folder}/cover.jpg'
        if os.path.exists(c): t = rest[0] + '.mp4'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', rest[0], '-i', c, '-map', '0', '-map', '1', '-c', 'copy', '-disposition:v:1', 'attached_pic', '-movflags', '+faststart', t], check=True); os.replace(t, rest[0])   # the picture a file manager shows
        print(rest[0], os.path.getsize(rest[0]) // 1024, 'KB')


if __name__ == '__main__': main()
