"""The sounds of the trailer, all made from scratch: engines, cannon, missiles, flares, explosions, doors, breath. They sit where the
picture has them: shoot.py writes down where every aircraft and missile is, seen from the camera, and what happens when
(notes/<shot>.json); the order and the length of the shots come from cut.py. Then everything is mixed with the music.

python3 tools/film/sound.py <folder>     -> <folder>/audio/effects.wav, mix.wav"""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.interpolate import CubicSpline
from scipy.signal import oaconvolve, stft, istft
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cut
from score import SR, filt, shelf, hall, put, squeeze, limit
FPS, N = 24, int(cut.TOTAL / 24 * SR)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


# ---------- raw material ----------
def loop(pts, seed, sec=16):   # noise with a drawn spectrum: (Hz, dB) points
    r = np.random.default_rng(seed); n = int(sec * SR); F = np.fft.rfftfreq(n, 1 / SR); hz, db = zip(*pts); y = np.fft.irfft(np.fft.rfft(r.normal(size=n)) * 10 ** (np.interp(np.log10(np.maximum(F, 1)), np.log10(hz), db) / 20), n); return y / y.std()


def drift(sec, hz, seed, n=None):   # a slow random line around 0
    r = np.random.default_rng(seed); n = n or int(sec * SR); k = max(4, int(n / SR * hz) + 4); return CubicSpline(np.linspace(0, n, k), r.normal(size=k))(np.arange(n))


def tear(x, k):   # noise with a hard edge on one side: the crackle of a burner
    y = np.exp(np.clip(x * k, -6, 3)); y -= y.mean(); return y / y.std()


def material():
    M = {}; w = lambda s, d: 1 + d * np.clip(drift(16, 5, s), -2, 2)
    M['roar'] = loop([(20, -24), (50, -8), (110, 0), (260, -1), (600, -5), (1400, -11), (3500, -19), (8000, -29), (20000, -48)], 1) * w(11, 0.16)
    M['dull'] = loop([(20, -20), (50, -4), (110, 0), (240, -3), (500, -11), (1000, -22), (3000, -42), (20000, -80)], 2) * w(12, 0.2)
    M['low'] = loop([(18, -20), (32, -3), (60, 0), (110, -3), (220, -12), (600, -30), (20000, -90)], 3) * w(13, 0.3)
    M['crackle'] = tear(loop([(20, -40), (150, -10), (400, 0), (1200, -1), (3000, -6), (8000, -16), (20000, -36)], 4), 1.15) * np.clip(w(14, 0.45), 0.15, 3)
    M['hiss'] = np.tanh(loop([(30, -14), (120, -4), (400, 0), (1500, -1), (4000, -4), (9000, -10), (20000, -26)], 5) * 1.8) * w(15, 0.12)
    M['air'] = loop([(30, -30), (90, -12), (260, 0), (600, -1), (1300, -8), (4000, -20), (12000, -36), (20000, -60)], 6) * w(16, 0.22)
    n = int(16 * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for i, (f, a) in enumerate([(2310, 1), (3120, .8), (4630, .55), (6250, .35), (7480, .2)]): y += a * np.sin(2 * np.pi * np.cumsum(f * (1 + 0.004 * drift(16, 2, 20 + i))) / SR) * (1 + 0.4 * np.clip(drift(16, 14, 30 + i), -1.5, 1.5))
    M['whine'] = y / y.std() * 0.8 + loop([(20, -80), (1800, -30), (2600, 0), (3600, 0), (5200, -14), (12000, -50)], 7) * 0.5
    M['howl'] = loop([(20, -70), (300, -38), (400, -6), (430, -6), (520, -26), (630, 0), (670, 0), (820, -24), (960, -5), (1010, -5), (1250, -26), (1520, -9), (1600, -9), (2000, -34), (20000, -90)], 8)
    return M


def play(src, pos): i = pos.astype(np.int64); f = pos - i; n = len(src) - 1; return src[i % n] * (1 - f) + src[(i + 1) % n] * f


def bands(n, seed, *k):   # noise in bands, each fading at its own speed: (from Hz, to Hz, strength, seconds)
    r = np.random.default_rng(seed); t = np.arange(n) / SR; return sum(filt(r.normal(size=(n, 2)), a, b) * (g * np.exp(-t / s))[:, None] for a, b, g, s in k)


def swing(n, seed, line, width=0.7):   # noise whose pitch follows a line [(0..1, Hz)]
    r = np.random.default_rng(seed); F, T, Z = stft(r.normal(size=(2, n)), SR, nperseg=2048, noverlap=1536); c = np.interp(np.clip(T / (n / SR), 0, 1), *zip(*line)); _, y = istft(Z * np.exp(-0.5 * (np.log2(np.maximum(F, 20)[:, None] / c[None]) / width) ** 2)[None], SR, nperseg=2048, noverlap=1536); y = y.T[:n]; y = np.pad(y, ((0, n - len(y)), (0, 0))); return y / (np.abs(y).max() + 1e-9)


# ---------- single sounds (stereo) ----------
def blast(size=1.0, near=1.0, seed=0):   # an explosion; near 1: at the lens, 0: far off
    n = int(6 * SR); t = np.arange(n) / SR; r = np.random.default_rng(seed + 50); y = bands(n, seed, (55, 200, 1.5, 0.95), (200, 650, 1.3, 0.5), (650, 2000, 0.55 + 0.5 * near, 0.24), (2000, 7000, 0.75 * near, 0.09), (1200, 11000, 1.1 * near, 0.018))
    f = 26 + 78 * np.exp(-t / 0.15); s = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t / (0.6 + 0.25 * size)) * 1.0; m = bands(n, seed + 1, (30, 130, 1.5, 2.0), (130, 420, 0.4, 1.5)) * (1 + 0.45 * np.clip(drift(6, 7, seed), -1.5, 1.5))[:, None]
    for _ in range(int(70 * near * size)):   # burning pieces
        a = 0.12 + 2.4 * r.random() ** 1.6; i = int(a * SR); k = int(SR * r.uniform(0.004, 0.03)); g = filt(r.normal(size=k), r.uniform(700, 2500), r.uniform(3500, 9000)) * np.exp(-np.arange(k) / k * 5) * r.uniform(0.1, 0.5) * np.exp(-a / 1.4); p = r.uniform(0.15, 0.85); e = min(n, i + k); y[i:e, 0] += g[:e - i] * (1 - p); y[i:e, 1] += g[:e - i] * p
    y = (y + s[:, None] + m) * np.minimum(1, t / 0.0015)[:, None]; return np.tanh(y * 1.3) * np.clip((6 - t) / 1.5, 0, 1)[:, None]


def crack(seed=0):   # a rocket motor lights
    n = int(1.2 * SR); t = np.arange(n) / SR; f = 45 + 95 * np.exp(-t / 0.05); y = bands(n, seed + 7, (150, 900, 1.6, 0.09), (900, 7000, 1.5, 0.05), (300, 4500, 0.7, 0.28)) + (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.13) * 1.1)[:, None]; return np.tanh(y * 1.4) * np.minimum(1, t / 0.002)[:, None]


def rush(rise, fall, hi=3600, lo=260, seed=0):   # something big tears past the lens
    n = int((rise + fall) * SR); t = np.arange(n) / SR; k = rise / (rise + fall); y = swing(n, seed + 90, [(0, hi * 0.45), (k * 0.92, hi), (k + 0.05, hi * 0.42), (k + 0.3 * (1 - k), lo * 1.8), (1, lo)]); e = np.where(t < rise, np.clip(t / rise, 0, 1) ** 3.2, np.exp(-(t - rise) / (fall * 0.24))) * np.clip((rise + fall - t) / 0.2, 0, 1)
    f = 34 + 60 * np.exp(-np.maximum(0, t - rise + 0.03) / 0.16); b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.where(t < rise - 0.03, np.clip(1 - (rise - 0.03 - t) / 0.05, 0, 1), np.exp(-(t - rise + 0.03) / 0.3)); return y * e[:, None] * 1.5 + b[:, None] * 0.6


def clank(seed=0, low=1.0, ring=1.0):   # a latch, a door against its stop
    r = np.random.default_rng(seed + 200); n = int(0.6 * SR); t = np.arange(n) / SR; y = np.zeros((n, 2))
    for f, a, d in ((210, .9, .05), (415, 1, .06), (980, .7, .05), (1730, .55, .04), (2640, .4, .03), (3910, .3, .02)): q = np.sin(2 * np.pi * f * low * r.uniform(.96, 1.04) * t + r.uniform(0, 6)) * np.exp(-t / d / ring) * a; p = r.uniform(.35, .65); y += np.stack([q * (1 - p), q * p], 1) * 1.4
    return np.tanh((y + bands(n, seed + 201, (300, 6000, 0.9, 0.012), (90, 300, 0.8, 0.05))) * 0.9) * np.minimum(1, t / 0.0008)[:, None]


def cannon(sec, hz, deep, seed=0):   # rounds per second; the shots melt into one torn sound
    r = np.random.default_rng(seed + 300); n = int((sec + 1.4) * SR); y = np.zeros(n); k = int(0.045 * SR); t = np.arange(k) / SR
    G = [np.tanh((filt(r.normal(size=k), 250, 5500) * np.exp(-t / 0.0045) * 1.4 + np.sin(2 * np.pi * (deep * t + 60 * 0.008 * (1 - np.exp(-t / 0.008)))) * np.exp(-t / 0.014) * 1.3) * 1.5) for _ in range(6)]
    for i in range(int(sec * hz)): a = int((i + r.uniform(-.06, .06)) / hz * SR); a = max(0, a); y[a:a + k] += G[i % 6] * r.uniform(.85, 1.1) * min(1, 0.55 + i * 0.12)
    w = np.stack([y, y], 1); T = np.arange(n) / SR; tail = bands(n, seed + 301, (80, 700, 1.0, 30)) * (np.where(T < sec, np.minimum(1, T / 0.12), np.exp(-(T - sec) / 0.32)) * 0.4)[:, None]; return np.tanh(w * 0.8) + tail


def salvo(rate, seed=0, k=24, dur=1.6):   # flares: a rattle of small charges to both sides, and the magnesium burning
    r = np.random.default_rng(seed + 400); dur = dur / max(0.25, rate ** 0.6); n = int((dur + 2.6) * SR); y = np.zeros((n, 2)); m = int(0.16 * SR); t = np.arange(m) / SR
    for i in range(k):
        for s in (0, 1): a = max(0, int((i + r.uniform(-.1, .1) + 0.35 * s) / k * dur * SR)) + 40; g = (filt(r.normal(size=m), 260, 2600) * np.exp(-t / 0.016) * 1.5 + np.sin(2 * np.pi * (70 * t + 1.2 * (1 - np.exp(-t / 0.012)))) * np.exp(-t / 0.035)) * r.uniform(.7, 1.1); y[a:a + m, s] += g[:n - a]; y[a:a + m, 1 - s] += g[:n - a] * 0.35
    T = np.arange(n) / SR; e = np.minimum(1, T / 0.35) * np.where(T < dur, 1, np.exp(-(T - dur) / 0.7)); z = tear(filt(r.normal(size=n), 2600, 11000), 1.4); q = tear(filt(r.normal(size=n), 2600, 11000), 1.4); return np.tanh(y * 0.9) + np.stack([z, q], 1) * (e * 0.11)[:, None]


def breath(sec, out_, seed=0):   # through the oxygen mask
    n = int(sec * SR); t = np.arange(n) / n; r = np.random.default_rng(seed + 500); x = r.normal(size=(n, 2)) * 0.35 + r.normal(size=n)[:, None]; F = ((330, 700, 1.0), (900, 1500, 0.55), (2300, 3200, 0.16)) if out_ else ((700, 1200, 0.5), (1500, 2600, 0.8), (3300, 5200, 0.4)); y = sum(filt(x, a, b) * g for a, b, g in F); e = np.clip(t / 0.16, 0, 1) ** 1.3 * np.clip((1 - t) / 0.55, 0, 1) ** 1.2 if out_ else np.clip(t / 0.45, 0, 1) ** 1.1 * np.clip((1 - t) / 0.18, 0, 1); y *= (e * (1 + 0.10 * np.sin(2 * np.pi * (26 if out_ else 41) * t * sec)))[:, None]; k = clank(seed + 9, 1.6, 0.35)[:int(0.05 * SR)] * 0.10; y[:len(k)] += k; return y * 0.5


def tone(sec, f, a=0.01):   # an instrument that talks
    n = int(sec * SR); t = np.arange(n) / SR; y = np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * f * 3 * t) + 0.08 * np.sin(2 * np.pi * f * 5 * t); y *= np.minimum(1, t / a) * np.clip((sec - t) / a, 0, 1); return np.stack([y, y], 1) * 0.7


# ---------- the stage ----------
class Stage:
    def __init__(s): s.dry, s.wet = np.zeros((N, 2)), np.zeros((N, 2))
    def at(s, t, y, g=1.0, p=0.0, wet=0.0, until=None):   # t: seconds of the film; p: -1 left … 1 right; until: gone by then
        if until is not None: k = int((until - t) * SR); y = y[:max(0, k + int(0.25 * SR))].copy(); f = np.clip((k + 0.25 * SR - np.arange(len(y))) / (0.25 * SR), 0, 1); y *= f[:, None]
        a = (np.clip(p, -1, 1) + 1) * np.pi / 4; y = y * np.array([np.cos(a), np.sin(a)]) * 1.414 * g; put(s.dry, y, t)
        if wet: put(s.wet, y * wet, t)


B0 = [0.0]   # where the sheet of engines begins (s of the shot)
far = lambda d, k=16, q=1.25: 1 / (1 + (np.maximum(d, 0.1) / k) ** q)
JET = dict(idf=(1.0, 0.95), f14=(0.86, 1.2), f22=(0.92, 1.15), su30=(0.88, 1.1), f16=(0.95, 1.05), m2000=(1.02, 1.0), rafale=(1.05, 1.0), spit=(1.0, 0.8))   # pitch, strength


def engine(S, B, M, T0, a, b, rt, X, ab, rate, ac, g, dull=0.0, seed=0):   # one aircraft during one shot, as the camera hears it: loudness, tone, pitch and side follow from where it is
    t = np.arange(int(a * SR), int(b * SR)) / SR; p = CubicSpline(rt, X)(t); d = np.linalg.norm(p, axis=1); r = np.clip(np.interp(t, rt, rate), 0.15, 2); v = np.gradient(d) * SR / r; q, w = JET.get(ac, (1, 1)); q = q * (1 + 0.006 * (seed % 7 - 3)); pos = np.cumsum(340 / (340 + np.clip(v * 0.45, -160, 400)) * r ** 0.42 * q) + 9000 * (seed % 40 + 1)
    f = 0.5 - 0.5 * np.tanh(v / 70); k = np.interp(t, rt, ab); n = int(0.1 * SR); k = np.convolve(np.pad(k, (n, 0), mode='edge'), np.ones(n) / n, 'valid')[:len(t)]; c = np.exp(-d / 240) * (1 - dull); L = far(d) * w; back = 0.55 + 0.9 * (1 - f)
    if ac == 'spit':   # a piston engine: twelve cylinders
        s = np.cumsum(340 / (340 + np.clip(v * 0.45, -160, 400))) / SR; y = sum(np.sin(2 * np.pi * 37.5 * h * s + h * h) * g2 for h, g2 in ((1, .5), (2, .9), (3, 1), (4, .8), (6, .9), (8, .5), (12, .45), (16, .25), (20, .18))); y = np.tanh(y * 0.9) * L * 1.5; z = play(M['air'], pos) * L * 0.35
    else: y = L * ((M_(M, 'roar', pos) * c + M_(M, 'dull', pos) * (1 - c)) * back * (1 + 0.5 * k) + k * back * (M_(M, 'crackle', pos) * 0.62 * c + M_(M, 'low', pos) * 0.95) + M_(M, 'whine', pos) * 0.20 * f * c ** 1.5 + M_(M, 'howl', pos) * 0.42 * c * (0.35 + f)); z = L * play(M['roar'] if dull < .5 else M['dull'], pos + 3.7 * SR) * back * 0.34
    e = np.clip((t - a) / 0.03, 0, 1) * np.clip((b - t) / 0.03, 0, 1); s = np.clip(p[:, 0] / np.maximum(np.hypot(p[:, 0], p[:, 2]), 4), -1, 1) * 0.8; h = (s + 1) * np.pi / 4; o = np.stack([(y * np.cos(h) * 1.414 + z) * e, (y * np.sin(h) * 1.414 - z) * e], 1)
    if dull: o = filt(o, hi=5000 * (1 - dull) + 260)
    put(B, o, a - B0[0]); i = np.flatnonzero((ab[1:] > 0) & (ab[:-1] == 0))   # the burner lights
    for j in i:
        if a <= rt[j] < b and far(np.linalg.norm(X[j])) > 0.05: n = int(1.6 * SR); u = np.arange(n) / SR; x = bands(n, seed + 40, (60, 260, 1.6, 0.5), (260, 1200, 0.9, 0.22)) * np.minimum(1, u / 0.045)[:, None]; S.at(T0 + rt[j] - a, x, g * 0.34 * min(1.0, 1.9 * far(np.linalg.norm(X[j]))) * (1 - 0.6 * dull), 0, 0.1, T0 + b - a)
    m = np.argmin(d); j = [x for x in range(len(d) // 480) if 0 < x < len(d) // 480 - 1 and d[x * 480] <= d[(x - 1) * 480] and d[x * 480] < d[(x + 1) * 480]]   # it passes the lens
    for x in j:
        i = x * 480; e0 = max(0, i - 12000); e1 = min(len(d) - 1, i + 12000)
        if d[i] < 60 and max(abs(v[e0]), abs(v[e1])) > 70: R = max(0.35, float(r[i])); S.at(T0 + t[i] - a - 0.5 / R ** 0.5, rush(0.5 / R ** 0.5, 1.7 / R ** 0.5, 3400 * R ** 0.4, 240, seed), g * 0.36 * far(d[i], 30, 1.1) * (1 - 0.7 * dull), float(np.clip(p[min(len(p) - 1, i + 4000), 0] / 30, -.5, .5)), 0.16)


def M_(M, k, pos): return play(M[k], pos)


def rocket(S, M, T0, a, b, rows, g, seed, dull=0):   # a missile from the moment it leaves
    rt = np.array([x[0] for x in rows]); X = np.array([x[1:4] for x in rows], float); age = np.array([x[4] for x in rows]); on = age >= 0.2
    if on.sum() < 4 or np.linalg.norm(X, axis=1).min() > 500: return
    rt, X, age = rt[on], X[on], age[on]; t0 = max(a, rt[0]); t1 = min(b, rt[-1])
    if t1 - t0 < 0.06: return
    t = np.arange(int(t0 * SR), int(t1 * SR)) / SR; p = CubicSpline(rt, X)(t); d = np.linalg.norm(p, axis=1); ag = np.interp(t, rt, age) - 0.2; story = np.maximum(np.gradient(ag) * SR, 0.05); v = np.gradient(d) * SR / story; pos = np.cumsum(340 / (340 + np.clip(v * 0.35, -170, 420)) * story ** 0.35) + 7000 * (seed % 30)
    e = (1 + 1.6 * np.exp(-ag / 0.10)) * np.where(ag < 1.7, 1, np.exp(-(ag - 1.7) / 0.5)) * np.minimum(1, (t - t0) / 0.004) * np.clip((t1 - t) / 0.05, 0, 1); c = np.exp(-d / 500); y = far(d, 26, 1.05) * (play(M['hiss'], pos) * (0.35 + 0.65 * c) + play(M['low'], pos) * 0.6 + play(M['crackle'], pos) * 0.35 * c) * e * g * (1 - 0.5 * dull); s = np.clip(p[:, 0] / np.maximum(np.hypot(p[:, 0], p[:, 2]), 5), -1, 1) * 0.8; h = (s + 1) * np.pi / 4; o = np.stack([y * np.cos(h), y * np.sin(h)], 1) * 1.414
    if dull: o = filt(o, hi=1600)
    put(S.dry, o, T0 + t0 - a); put(S.wet, o * 0.14, T0 + t0 - a)
    if rt[0] >= a - 0.02 and age[0] < 0.4: k = far(d[0], 26, 1.05); S.at(T0 + t0 - a, crack(seed), g * 1.25 * k * (1 - 0.5 * dull), float(s[0]), 0.3)


# how loud the engines of a shot are (LUFS) and how strong everything that happens in it; dull: heard through glass, or in a dream
MIX = dict(dawn=(-29, .8), nose=(-31, 1), glass=(-31, 1), burst=(-18, 1.15), hero=(-26, .8), fin=(-22, .8), sweep=(-23, 1), skim=(-17, 1.25), bays=(-28, .85), climb=(-20, .9), charge=(-23, .8), lock=(-24, .8), rail=(-24, .85), seeker=(-20, 1), angel=(-20, 1.1), evade=(-22, .9), canyon=(-22, .9),
           merge=(-20, .9), raptor=(-23, .85), side=(-26, .8), phoenix=(-22, .9), splash=(-19, 1.2), pit=(-22, .8), fire=(-17.5, 1.5), f16=(-18, .9), m2k=(-18, .9), raf=(-18, .9), spit=(-18, .9), mirror=(-39, .6), away=(-22, .9), trio=(-19, 1.1))
DULL = dict(pit=0.72, mirror=0.93)


def perform(folder):
    S, M = Stage(), material()
    for ci, (shot, first, n, _) in enumerate(cut.CUT):
        p = f'{folder}/notes/{shot}.json'
        if not os.path.exists(p): continue
        J = json.load(open(p)); R = J['rows']; T0 = cut.AT[shot] / FPS; a, b = first / FPS, (first + n) / FPS; bed, fx = MIX.get(shot, (-22, 1)); B0[0] = a; B = np.zeros((int((b - a) * SR), 2)); dull = DULL.get(shot, 0); rate = np.array([r['rate'] for r in R]); RT = np.array([r['t'] for r in R]); at = lambda t: float(np.interp(t, RT, rate))
        for k, (name, ac) in enumerate(J['ac'].items()):
            q = [(r['t'], *r['P'][name]) for r in R if name in r['P']]
            if len(q) < 6: continue
            q = np.array(q, float); hi = min(b, q[-1, 0]); lo = max(a, q[0, 0])
            if np.linalg.norm(q[:, 1:4], axis=1).min() < 420 and hi - lo > 0.1: engine(S, B, M, T0 + lo - a, lo, hi, q[:, 0], q[:, 1:4], q[:, 4], np.interp(q[:, 0], RT, rate), ac, fx * (0.5 if len(J['ac']) > 6 else 1), dull, ci * 13 + k * 5)
            on = q[:, 5] > 0; i = 0   # cannon
            while i < len(on):
                if on[i]:
                    j = i
                    while j + 1 < len(on) and on[j + 1]: j += 1
                    t0, t1 = max(a, q[i, 0]), min(b, q[j, 0]); d = np.linalg.norm(q[(i + j) // 2, 1:4])
                    if t1 - t0 > 0.08: y = cannon(t1 - t0, 26 if ac == 'su30' else 88, 58 if ac == 'su30' else 82, ci + k); y = filt(y, hi=1500) * 1.5 if dull else y; S.at(T0 + t0 - a, y, fx * 0.55 * max(0.25, far(d, 34, 0.9)), float(np.clip(q[i, 1] / max(d, 6), -.8, .8)) * 0.7, 0.22, T0 + b - a + 0.15)
                    i = j
                i += 1
        B = filt(B, lo=70, order=1); l = lufs(B)
        if l > -90: B *= 10 ** ((bed - l) / 20); put(S.dry, B, T0); put(S.wet, B * 0.06, T0)
        ms = {}
        for r in R:
            for m, x in r['M'].items(): ms.setdefault(m, []).append((r['t'], *x))
        for i, (m, rows) in enumerate(ms.items()): rocket(S, M, T0, a, b, rows, fx * 0.42 * (0.6 if len(ms) > 5 else 1), ci * 3 + i, dull)
        last = -9
        for e in sorted(J['ev'], key=lambda e: e['t']):
            t, d = e['t'], float(np.linalg.norm(e['at'])); w = float(np.clip(e['at'][0] / max(d, 8), -.7, .7))
            if not a - 0.05 <= t <= b + 0.02: continue
            F = T0 + max(t, a) - a
            if e['k'] == 'boom' and t - last > 0.1: last = t; k = max(0.10, far(d, 130, 0.95)); y = blast(e.get('size', 1), min(1, k * 1.5) * (1 - dull * 0.7), ci); S.at(F, y, fx * (0.95 if len(J['ac']) < 7 else 0.6) * k ** 0.8, w * 0.6, 0.35, None if shot in ('seeker', 'pit', 'splash', 'fire') else T0 + b - a + 0.5)
            if e['k'] == 'flares' and d < 700: S.at(F, salvo(at(t), ci), fx * 0.50 * max(0.12, far(d, 45, 1.0)), 0, 0.2, T0 + b - a + 0.25)
            if e['k'] == 'fire' and e.get('bay') and d < 60:   # the doors of the weapon bay
                out = min([x[0][0] for x in ms.values() if x[0][0] > t - 0.01] or [t + 0.5]); k = fx * 0.5 * far(d, 22, 1); S.at(F, clank(ci, 0.8), k * 0.8, w, 0.25); L = max(0.2, out - t); u = int((L + 0.5) * SR); T = np.arange(u) / SR; z = np.arange(u) / u
                f = 95 + 120 * np.clip(T / L, 0, 1); h = sum(np.sin(2 * np.pi * np.cumsum(f) / SR * m2) / m2 for m2 in (1, 2, 3, 5, 7)) * np.minimum(1, T / 0.05) * np.clip((L * 0.8 - T) / 0.06, 0, 1) * 0.25; A = play(M['air'], T * SR + 5e4) * np.clip(T / L, 0, 1) * np.clip((L + 0.5 - T) / 0.5, 0, 1) * 0.55; S.at(F, np.stack([h + A, h + np.roll(A, 900)], 1), k, w, 0.1); S.at(F + L * 0.8, clank(ci + 1, 0.62, 1.3), k, w, 0.25); S.at(F + L - 0.03, clank(ci + 2, 0.5, 0.8), k * 1.3, w, 0.3)
    extras(S, M); return S


def extras(S, M):   # placed by hand
    A = {k: v / FPS for k, v in cut.AT.items()}; wind = lambda t0, t1, g, f=1.0, a=0.4, z=0.2: S.at(t0, (lambda n: np.stack([play(M['air'], np.arange(n) * f + 1e5), play(M['air'], np.arange(n) * f + 4e5)], 1) * (np.clip(np.arange(n) / SR / a, 0, 1) * np.clip((n - np.arange(n)) / SR / z, 0, 1))[:, None])(int((t1 - t0) * SR)), g)
    wind(0, A['nose'], 0.040, 0.8, 2.5, 0.4); wind(A['nose'], A['glass'], 0.040, 1.15); wind(A['glass'], A['burst'], 0.026, 1.0); wind(A['burst'], A['burst'] + 1.6, 0.07, 0.6, 0.6, 0.3); wind(A['fin'], A['sweep'], 0.06, 1.3, 0.05); wind(A['skim'], A['bays'], 0.03, 1.1, 0.1); wind(A['bays'], A['climb'], 0.03, 1.0); wind(A['rail'], A['seeker'], 0.05, 0.9, 0.03); wind(A['seeker'], A['angel'], 0.12, 1.7, 0.03, 0.03)
    S.at(A['nose'] + 2.2, rush(0.7, 1.1, 2100, 330, 8), 0.075, 0.25, 0.3)   # the camera flies back along the nose
    n = int(0.9 * SR); t = np.arange(n) / SR; S.at(A['burst'] + 1.42, bands(n, 77, (90, 500, 1.3, 0.35), (500, 2500, 0.5, 0.18)) * np.minimum(1, t / 0.06)[:, None], 0.30, 0, 0.2)   # out of the cloud
    n = int(1.4 * SR); t = np.arange(n) / SR; S.at(A['skim'] + 2.44 - 0.06, bands(n, 78, (45, 160, 1.5, 0.50), (160, 700, 1.1, 0.30), (700, 3200, 0.45, 0.16)) * np.minimum(1, t / 0.05)[:, None], 0.36, 0.1, 0.25)   # the Tomcat over the camera
    n = int(2.4 * SR); t = np.arange(n) / SR; f = 118 + 46 * smooth(0, 2.3, t); h = sum(np.sin(2 * np.pi * np.cumsum(f * m) / SR) / m for m in (1, 2, 3, 4, 6)) * np.minimum(1, t / 0.15) * np.clip((2.35 - t) / 0.12, 0, 1); S.at(A['sweep'] + 0.8, np.stack([h, h], 1), 0.030, 0, 0.1); S.at(A['sweep'] + 0.78, clank(31, 0.55), 0.10, 0, 0.2); S.at(A['sweep'] + 3.1, clank(32, 0.45), 0.13, 0, 0.2)   # the wings swing
    for k, s in enumerate(('hero', 'sweep', 'bays')): S.at(A[s] + 6 / FPS - 0.16, rush(0.2, 0.55, 5200, 900, k + 3) * np.array([1, 0.8]), 0.10, -0.35, 0.2)   # a name comes in
    for k, s in enumerate(('f16', 'm2k', 'raf', 'spit')): S.at(A[s] - 0.10, rush(0.12, 0.42, 4600, 500, k + 20), 0.30, (-0.5, 0.5, -0.4, 0.4)[k], 0.15)
    for k in range(5): S.at(A['lock'] + 0.02 + k * 0.085, tone(0.045, 1250), 0.045)   # searching … locked
    S.at(A['lock'] + 0.45, tone(0.55, 1720), 0.034); S.at(A['raptor'] + 0.02, tone(0.16, 1720), 0.034)
    for k in range(5): S.at(A['evade'] + k * 0.10, tone(0.05, 1900 if k % 2 else 1400), 0.055)   # missile!
    S.at(A['evade'] + 0.56, tone(0.07, 880), 0.03); S.at(A['evade'] + 0.66, tone(0.10, 1320), 0.03)
    n = int(0.95 * SR); t = np.arange(n) / SR; f = 760 * np.exp(-t * 0.62); h = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.012 * np.sin(2 * np.pi * 17 * t))) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.503) / SR) + 0.3 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR); h = np.tanh(h * (1 + 0.5 * np.sin(2 * np.pi * 23 * t))) * (0.25 + 0.75 * t / t[-1]); w = play(M['crackle'], np.arange(n) * 0.7 + 3e4) * 0.5 + play(M['roar'], np.arange(n) * 1.2) * 0.6; S.at(A['splash'], np.stack([h * 0.5 + w * (0.4 + t), h * 0.5 + np.roll(w, 700) * (0.4 + t)], 1) * np.minimum(1, t / 0.05)[:, None], 0.13, 0, 0.3)   # it falls, howling
    x = A['splash'] + 0.94; n = int(2.6 * SR); t = np.arange(n) / SR; S.at(x, swing(n, 88, [(0, 700), (0.2, 2600), (1, 1200)], 1.1) * (np.minimum(1, t / 0.18) * np.exp(-t / 0.7))[:, None], 0.5, 0, 0.3)   # the sea falls back
    S.at(A['pit'] + 2.30, filt(rush(0.28, 0.9, 1500, 160, 61), hi=1800), 0.55, 0, 0.1)   # through the smoke
    m = A['mirror']; S.at(m + 0.02, filt(rush(0.02, 2.2, 900, 90, 62), hi=700), 0.16, 0, 0.5); S.at(m + 0.62, breath(1.25, True, 1), 0.20, 0, 0.08); S.at(m + 2.02, breath(0.95, False, 2), 0.15, 0, 0.08)   # only breath and a heart
    x = A['title']; n = int(2.2 * SR); t = np.arange(n) / SR; u = np.clip((t - 0.1) / 1.2, 0, 1); g = sum(np.sin(2 * np.pi * f * t + f) * np.exp(-0.5 * ((u - c) / 0.12) ** 2) for f, c in ((2637, .15), (3322, .3), (3951, .45), (5274, .6), (6645, .78))) * np.clip((2.2 - t) / 1, 0, 1); S.at(x + 30 / FPS - 0.1, np.stack([g * (1 - 0.5 * u), g * (0.5 + 0.5 * u)], 1), 0.022, 0, 0.5)   # the gleam on the letters
    S.at(x + 76 / FPS, clank(71, 2.4, 0.5), 0.035, 0, 0.4)


def lufs(y):
    import pyloudnorm; return pyloudnorm.Meter(SR, block_size=min(0.4, len(y) / SR * 0.9)).integrated_loudness(y)


def main(folder):
    A = f'{folder}/audio'; S = perform(folder); h = hall(1.9, 3200, 0.03, 9); fx = filt(S.dry + oaconvolve(filt(S.wet, lo=70), h, axes=0)[:N] * 0.9, lo=26); fx = squeeze(fx, -13, 2.6, 0.004, 0.14)
    mus, _ = sf.read(f'{A}/music.wav'); mus = np.pad(mus, ((0, max(0, N - len(mus))), (0, 0)))[:N]; k = SR // 100; e = np.sqrt((fx[:N // k * k] ** 2).mean(1).reshape(-1, k).mean(1)); s = e.copy()
    for i in range(1, len(e)): s[i] = max(e[i], s[i - 1] * 0.965)   # the music steps back a little when something big happens
    g = 1 / (1 + np.maximum(0, s - 0.09) * 3.2); g = np.interp(np.arange(N), np.arange(len(g)) * k + k / 2, g); mix = mus * g[:, None] + fx; mix = squeeze(mix, -10, 1.8, 0.01, 0.2); G = 10 ** ((-14.0 - lufs(mix)) / 20); mix = limit(np.tanh(mix * G * 0.8) / 0.8, 0.86)
    mix *= np.clip((N - np.arange(N)) / SR / 1.2, 0, 1)[:, None]; sf.write(f'{A}/effects.wav', fx.astype(np.float32), SR, subtype='FLOAT'); sf.write(f'{A}/mix.wav', mix.astype(np.float32), SR, subtype='PCM_24')
    from scipy.signal import resample_poly
    print(f'whole {lufs(mix):.1f} LUFS, true peak {20 * np.log10(np.abs(resample_poly(mix, 4, 1, axis=0)).max()):.1f} dB'); print('shot      music  effects  mix')
    for n, _, d, _ in cut.CUT: a, b = int(cut.AT[n] / FPS * SR), int((cut.AT[n] + d) / FPS * SR); print(f'{n:8s} {lufs(mus[a:b]):6.1f} {lufs(fx[a:b]):6.1f} {lufs(mix[a:b]):6.1f}   peak of the effects {20 * np.log10(np.abs(fx[a:b]).max() + 1e-9):.1f} dB')


if __name__ == '__main__': main(sys.argv[1])
