"""The music of the trailer, written here as notes: an orchestra played by FluidSynth (MuseScore_General sound font, MIT licence)
and drums, booms, growls, risers and pulses made from scratch. 120 beats a minute: 1 beat = 12 frames, 1 bar = 2 s.

python3 tools/film/score.py <out folder>     -> music.wav (48 kHz, stereo, float) and the buses it was mixed from (bus_*.wav)
needs: apt-get install fluidsynth musescore-general-soundfont, pip install mido scipy soundfile"""
import hashlib, os, subprocess, sys
import numpy as np, mido, soundfile as sf
from scipy.signal import butter, sosfilt, oaconvolve, stft, istft, resample_poly
from scipy.ndimage import maximum_filter1d, uniform_filter1d

SR, BEAT, LEN = 48000, 0.5, 93.0          # seconds of music (the last ones only ring out)
FONT = next((p for p in ('/usr/share/sounds/sf3/MuseScore_General_Full.sf3', '/usr/share/sounds/sf3/MuseScore_General.sf3', '/usr/share/sounds/sf2/MuseScore_General.sf2') if os.path.exists(p)), None)
rng = np.random.default_rng(1488); N = int(LEN * SR)
SEMI = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def midi(n):   # 'F#4' -> 66
    a = SEMI[n[0]] + n.count('#') - n[1:].count('b'); return a + 12 * (int(n.lstrip('ABCDEFG#b')) + 1)


def chord(name):   # root note number (octave 0) and the steps of the chord
    r = SEMI[name[0]] + (1 if '#' in name else -1 if 'b' in name else 0); q = name.lstrip('ABCDEFG#b'); return r, {'': (0, 4, 7), 'm': (0, 3, 7), 'sus': (0, 5, 7), '5': (0, 7, 12)}[q]


# ---------- the orchestra: every stem is a list of (beat, length in beats, note, velocity) ----------
class Part:
    def __init__(s, bank, prog, pan=0.0, gain=1.0, wet=0.3, early=0.0, detune=0, perc=False): s.b, s.p, s.pan, s.gain, s.wet, s.early, s.detune, s.perc = bank, prog, pan, gain, wet, early, detune, perc; s.n, s.x = [], []
    def add(s, t, d, n, v): s.n.append((t, d, midi(n) if isinstance(n, str) else n, v)); return s
    def swell(s, *k): s.x += k; return s      # (beat, 0..1): how loud it is played over time

    def render(s, name, out):
        if not s.n: return np.zeros((N, 2))
        rng = np.random.default_rng(int(hashlib.md5(name.encode()).hexdigest()[:8], 16))
        f = mido.MidiFile(ticks_per_beat=960); tr = mido.MidiTrack(); f.tracks.append(tr); ch = 9 if s.perc else 0; ev = [(0, 0, mido.Message('control_change', channel=ch, control=0, value=0 if s.perc else s.b)), (0, 1, mido.Message('program_change', channel=ch, program=s.p)), (0, 1, mido.Message('pitchwheel', channel=ch, pitch=int(s.detune * 40.96)))]
        if s.x:
            k = sorted(s.x); T = np.arange(0, k[-1][0] + 0.01, 0.125)
            for t in T: ev.append((max(0, int(t * 960)), 2, mido.Message('control_change', channel=ch, control=11, value=int(np.clip(np.interp(t, [a for a, _ in k], [b for _, b in k]) * 127, 0, 127)))))
        for t, d, n, v in s.n:
            j = rng.normal(0, 0.008); a = max(0, t - s.early / BEAT + j); v = int(np.clip(v + rng.normal(0, 3.5), 1, 127)); ev += [(int(a * 960), 4, mido.Message('note_on', channel=ch, note=int(n), velocity=v)), (max(int(a * 960) + 30, int((t + d - s.early / BEAT) * 960) - 12), 3, mido.Message('note_off', channel=ch, note=int(n), velocity=0))]
        ev.sort(key=lambda e: (e[0], e[1])); now = 0; tr.append(mido.MetaMessage('set_tempo', tempo=500000))
        for t, _, m in ev: tr.append(m.copy(time=t - now)); now = t
        tr.append(mido.MetaMessage('end_of_track', time=960 * 8)); mf, wf = f'{out}/{name}.mid', f'{out}/{name}.raw.wav'; f.save(mf)
        key = hashlib.md5(open(mf, 'rb').read()).hexdigest()[:12]; keep = f'{out}/parts/{name}-{key}.npy'   # an unchanged part is not played again
        if os.path.exists(keep): os.remove(mf); return (pan(np.load(keep), s.pan) * s.gain).astype(np.float32)
        subprocess.run(['fluidsynth', '-ni', '-g', '0.5', '-r', str(SR), '-R', '0', '-C', '0', '-o', 'synth.polyphony=512', '-T', 'wav', '-O', 'float', '-F', wf, FONT, mf], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        y, _ = sf.read(wf, dtype='float32', always_2d=True); os.remove(wf); os.remove(mf); y = y[:N]; y = np.pad(y, ((0, N - len(y)), (0, 0))); os.makedirs(f'{out}/parts', exist_ok=True); [os.remove(f'{out}/parts/{f}') for f in os.listdir(f'{out}/parts') if f.startswith(name + '-')]; np.save(keep, y.astype(np.float32)); return (pan(y, s.pan) * s.gain).astype(np.float32)


def pan(y, p):   # -1 .. 1, keeps some width of a stereo sound
    m, d = (y[:, 0] + y[:, 1]) / 2, (y[:, 0] - y[:, 1]) / 2; a = (p + 1) * np.pi / 4; return np.stack([m * np.cos(a) * 1.414 + d * 0.8, m * np.sin(a) * 1.414 - d * 0.8], 1)


def filt(y, lo=None, hi=None, order=2): return sosfilt(butter(order, [lo, hi] if lo and hi else lo or hi, 'band' if lo and hi else 'high' if lo else 'low', fs=SR, output='sos'), y, axis=0)


def shelf(y, f, db, high=True):   # raises or lowers everything above (or below) a frequency
    b = filt(y, lo=f, order=1) if high else filt(y, hi=f, order=1); return y + b * (10 ** (db / 20) - 1)


def hall(sec=2.6, dark=5200, pre=0.022, seed=5):   # the echo of a large room: noise that fades, treble first
    r = np.random.default_rng(seed); n = int(sec * 1.5 * SR); t = np.arange(n) / SR; y = np.zeros((n, 2))
    for lo, hi, k in ((60, 350, 1.12), (350, 1400, 1.0), (1400, 5000, 0.72), (5000, 12000, 0.4)): y += filt(r.normal(size=(n, 2)), lo, hi) * np.exp(-6.9 * t / (sec * k))[:, None] * (1 if lo < dark else 0.4)
    y *= np.minimum(1, t / 0.03)[:, None]; y = np.vstack([np.zeros((int(pre * SR), 2)), y]); return y / np.sqrt((y ** 2).sum(0)).mean()


# ---------- instruments made from scratch ----------
def env(n, a, d, p=1.0): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d) ** p


def drum(amp=1.0, f0=120, f1=48, tau=0.4, skin=0.5, seed=0):   # one large drum: a tone that drops, and the slap of the skin
    r = np.random.default_rng(seed); n = int((tau * 6 + 0.2) * SR); t = np.arange(n) / SR; f = f1 + (f0 - f1) * np.exp(-t / 0.028); b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau); b += 0.35 * np.sin(2 * np.pi * np.cumsum(f * 1.59) / SR + 1) * np.exp(-t / (tau * 0.45))
    s = filt(r.normal(size=n), 180, 1500) * np.exp(-t / 0.05) * 1.1 + filt(r.normal(size=n), 2200, 7000) * np.exp(-t / 0.012) * 0.8; return np.tanh((b * 1.1 + s * skin) * 1.5) * amp


def drums(amp, k=5, spread=0.012, **o):   # several players, not quite together, across the stage
    m = int(3.2 * SR); y = np.zeros((m, 2))
    for i in range(k): d = drum(1, f0=o.get('f0', 120) * rng.uniform(0.93, 1.07), f1=o.get('f1', 50) * rng.uniform(0.94, 1.06), tau=o.get('tau', 0.36) * rng.uniform(0.85, 1.15), skin=o.get('skin', 0.5) * rng.uniform(0.7, 1.3), seed=int(rng.integers(1e9))); a = int(abs(rng.normal(0, spread)) * SR); d = d[:m - a]; p = (i / max(1, k - 1) * 2 - 1) * 0.7; y[a:a + len(d)] += pan(np.stack([d, d], 1), p)
    return y / k ** 0.7 * amp


def boom(amp=1.0, f0=70, f1=27, tau=1.3):   # the blow under a big cut
    n = int(5 * SR); t = np.arange(n) / SR; f = f1 + (f0 - f1) * np.exp(-t / 0.35); y = np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau) * 1.8) * np.minimum(1, t / 0.004); c = filt(rng.normal(size=(n, 2)), 40, 900) * np.exp(-t / 0.22)[:, None] * 0.9; return (np.stack([y, y], 1) + c) * amp


def saws(freq, dur, bright, amp=1.0, cents=(-9, -4, 0, 3, 8), attack=0.02, rel=0.25):   # a stack of saw waves; bright(t) = how far up it is open (Hz)
    n = int((dur + rel) * SR); t = np.arange(n) / SR; B = np.interp(t, *zip(*[(a * dur, b) for a, b in bright])); y = np.zeros((n, 2))
    for i, c in enumerate(cents):
        f = freq * 2 ** (c / 1200); w = np.zeros(n); ph = rng.uniform(0, 1); x = 2 * np.pi * (f * t + ph)
        for k in range(1, int(min(9000, B.max() * 3) / f) + 1): w += np.sin(k * x) / k / (1 + (k * f / B) ** 4) ** 0.5
        a = (i / max(1, len(cents) - 1) * 2 - 1) * 0.8; y += pan(np.stack([w, w], 1), a)
    e = np.minimum(1, t / attack) * np.clip((dur + rel - t) / rel, 0, 1); return y / len(cents) * e[:, None] * amp


def braam(notes, dur, amp=1.0, peak=1500):   # the growl of a trailer: low brass and saws pushed until they tear
    y = sum(saws(440 * 2 ** ((midi(n) - 69) / 12), dur, [(0, 260), (0.07, peak), (0.35, peak * 0.55), (1, 160)], a, rel=0.7)[:int((dur + 0.7) * SR)] for n, a in notes); t = np.arange(len(y)) / SR; y *= (1 + 0.22 * np.sin(2 * np.pi * 27 * t) * np.exp(-t / 0.5))[:, None]; y = np.tanh(y * 2.6) * np.exp(-t / dur * 1.5)[:, None]; return filt(y, 30, 7000, 1) * amp


def sweep(dur, f, amp=1.0, width=0.6, curve=2.2, seed=1):   # rushing air whose pitch and strength follow a line; f = [(0..1, Hz)]
    r = np.random.default_rng(seed); n = int(dur * SR); x = r.normal(size=(2, n)); F, T, Z = stft(x, SR, nperseg=2048, noverlap=1536); u = np.clip(T / dur, 0, 1); c = np.interp(u, *zip(*f)); g = np.exp(-0.5 * (np.log2(np.maximum(F, 20)[:, None] / c[None]) / width) ** 2); _, y = istft(Z * g[None], SR, nperseg=2048, noverlap=1536); y = y.T[:n]; y = np.pad(y, ((0, n - len(y)), (0, 0))); t = np.arange(n) / n; y *= (t ** curve)[:, None]; return y / (np.abs(y).max() + 1e-9) * amp


def put(bus, y, t):
    a = int(round(t * SR)); s = max(0, -a); a = max(0, a); m = min(len(y) - s, len(bus) - a)
    if m > 0: bus[a:a + m] += y[s:s + m]


# ---------- the piece ----------
CH = {8: 'Dm', 9: 'Bb', 10: 'F', 11: 'C', 12: 'Dm', 13: 'Bb', 14: 'F', 15: 'C', 16: 'Gm', 17: 'Bb', 18: 'F', 19: 'A',
      20: 'Dm', 21: 'Dm', 22: 'Bb', 23: 'C', 24: 'Dm', 25: 'F', 26: 'Gm', 27: 'A', 28: 'Dm', 29: 'Bb', 30: 'Gm', 31: 'A', 32: 'Dm', 33: 'Bb', 34: 'Gm', 35: 'A'}
THEME = {8: [('D4', 3), ('E4', 1)], 9: [('F4', 3), ('G4', 1)], 10: [('A4', 2), ('G4', 1), ('F4', 1)], 11: [('E4', 2), ('C4', 1), ('E4', 1)],
         12: [('D4', 2), ('A4', 2)], 13: [('Bb4', 2), ('A4', 1), ('F4', 1)], 14: [('C5', 2), ('A4', 1), ('C5', 1)], 15: [('G4', 2), ('C5', 1), ('E5', 1)],
         16: [('D5', 2), ('Bb4', 1), ('D5', 1)], 17: [('F5', 2), ('D5', 1), ('F5', 1)], 18: [('A5', 2), ('G5', 1), ('F5', 1)], 19: [('E5', 2), ('A5', 1), ('C#5', 1)],
         24: [('D5', 3), ('E5', 1)], 25: [('F5', 2), ('C5', 2)], 26: [('Bb4', 1), ('D5', 1), ('G5', 2)], 27: [('E5', 2), ('C#5', 2)],
         28: [('F5', 3), ('E5', 1)], 29: [('D5', 2), ('F5', 2)], 30: [('G5', 2), ('Bb5', 2)], 31: [('A5', 2), ('G5', 1), ('E5', 1)],
         32: [('D5', 1.5), ('A5', 2.5)], 33: [('Bb5', 2), ('F5', 2)], 34: [('G5', 1.5), ('D5', 0.5), ('Bb5', 2)]}


def write():
    P = dict(vln=Part(20, 48, -0.45, 1.15, 0.34, 0.03), vln2=Part(25, 48, -0.2, 1.0, 0.34, 0.03, 4), vla=Part(30, 48, 0.15, 1.1, 0.3, 0.03), vc=Part(40, 48, 0.4, 1.15, 0.26, 0.03), cb=Part(50, 48, 0.55, 1.2, 0.2, 0.03),
             legato=Part(20, 49, -0.35, 1.2, 0.42, 0.1), low=Part(40, 49, 0.3, 1.1, 0.36, 0.1), trem=Part(20, 44, -0.2, 0.9, 0.4, 0.04), horn=Part(0, 60, -0.3, 1.5, 0.42, 0.045), horn2=Part(0, 60, -0.05, 1.2, 0.42, 0.045, -5), tpt=Part(0, 56, 0.3, 0.75, 0.36, 0.02), tbn=Part(0, 57, 0.4, 1.1, 0.32, 0.03), tuba=Part(0, 58, 0.2, 1.0, 0.24, 0.03),
             choir=Part(0, 52, 0.0, 1.25, 0.5, 0.07), men=Part(0, 52, 0.15, 1.1, 0.5, 0.07, -6), ooh=Part(0, 53, 0.0, 0.9, 0.6, 0.05), piano=Part(8, 0, -0.1, 1.5, 0.55, 0.0), harp=Part(0, 46, 0.35, 0.9, 0.5), timp=Part(0, 47, 0.25, 1.4, 0.35), snare=Part(0, 56, -0.1, 0.55, 0.3, perc=True), cym=Part(0, 48, 0.1, 0.8, 0.45, perc=True), pad=Part(0, 89, 0.0, 0.8, 0.4))
    V = lambda n, o: n + 12 * (o + 1)
    # I: waiting. Piano and a breath of strings, the theme only hinted at
    for b, d, n, v in [(3, 4, 'D5', 46), (3, 6, 'D4', 38), (7, 1, 'E5', 40), (8, 4, 'F5', 52), (8, 5, 'Bb3', 40), (11, 1, 'G5', 44), (12, 2, 'A5', 60), (12, 5, 'F3', 44), (14, 1, 'G5', 48), (15, 1, 'F5', 46), (16, 2, 'E5', 54), (16, 5, 'C4', 44), (18, 1, 'C5', 44), (19, 1, 'E5', 48), (20, 6, 'D5', 58), (20, 6, 'D4', 48), (20, 6, 'A4', 44), (20, 6, 'D3', 50)]: P['piano'].add(b, d, n, v)
    for b, d, ns in [(0, 8, ('D2', 'A2')), (8, 4, ('Bb1', 'F2')), (12, 4, ('F2', 'C3')), (16, 4, ('C2', 'G2')), (20, 8, ('D2', 'A2'))]:
        for n in ns: P['low'].add(b, d, n, 62); P['pad'].add(b, d, midi(n) + 12, 60)
    for b, d, ns in [(4, 4, ('A4', 'F4')), (8, 4, ('Bb4', 'F4')), (12, 4, ('C5', 'A4')), (16, 4, ('C5', 'G4')), (20, 4, ('D5', 'A4')), (24, 4, ('D5', 'A5'))]:
        for n in ns: P['legato'].add(b, d, n, 58); P['ooh'].add(b, d, midi(n) - 12, 54)
    for n in ('D4', 'A4', 'D5', 'F5'): P['trem'].add(20, 8, n, 72)
    P['low'].swell((0, 0.0), (3, 0.5), (12, 0.6), (20, 0.7), (27.6, 1.0), (28, 1)); P['legato'].swell((4, 0.15), (8, 0.35), (16, 0.55), (20, 0.6), (27.5, 1.0), (28, 1)); P['ooh'].swell((4, 0.1), (12, 0.5), (27, 0.8), (28, 0.9)); P['trem'].swell((20, 0.05), (24, 0.25), (27.8, 1.0), (28, 0.6), (31, 0.2), (31.9, 0.9), (32, 0.7)); P['pad'].swell((0, 0), (4, 0.6), (28, 0.8))
    # the cloud breaks: one blow, then the pulse picks up
    for n in ('D2', 'A2', 'D3', 'F3', 'A3', 'D4'): P['tbn'].add(28, 3, n, 112); P['horn'].add(28, 3, midi(n) + (12 if n[1] == '2' else 0), 108)
    for n in ('D4', 'A4', 'D5', 'F5'): P['choir'].add(28, 3.4, n, 104); P['trem'].add(28, 4, n, 84)
    for n in ('D3', 'A3'): P['men'].add(28, 3.4, n, 104)
    for k in range(8): P['vc'].add(30 + k / 4, 0.22, 'D3', 60 + 6 * k); P['vla'].add(30 + k / 4, 0.22, 'D4', 56 + 6 * k)
    # II and III: the motor of the strings, 3 + 3 + 2
    ACC = {0, 3, 6, 8, 11, 14}
    for bar, name in CH.items():
        r, q = chord(name); t0 = bar * 4; hot = bar >= 20; lift = min(1, (bar - 8) / 12) if not hot else 1; last = bar == 35
        if last: continue
        for k in range(16):
            a = k in ACC; v = (92 if a else 62) + 18 * lift; up = r + (12 if r < 5 else 0)
            P['vla'].add(t0 + k / 4, 0.21, V(up + (q[2] if a and k % 8 else 0), 3), v); P['vc'].add(t0 + k / 4, 0.21, V(up + (0 if k % 8 != 6 else q[2]), 2), v)
            if bar >= 12: P['vln2'].add(t0 + k / 4, 0.21, V(up + ((12, 0, 0, q[2])[k % 4] if a else 0), 4), v - 14)
            if hot: P['vln'].add(t0 + k / 4, 0.21, V(up + (q[0], q[1], q[2], q[1])[(k + bar) % 4] + (12 if up < 5 else 0), 5), v - 16)
        for k in (0, 1.5, 3) if not hot else (0, 0.75, 1.5, 2, 2.75, 3.5): P['cb'].add(t0 + k, 0.45, V(r + (12 if r < 4 else 0), 1), 108); P['tuba'].add(t0 + k, 0.4, V(r + (12 if r < 4 else 0), 1), 84 + 18 * hot)
        lo = r + (12 if r < 4 else 0)
        if not hot:
            for s in q: P['tbn'].add(t0, 3.8, V(lo + s, 2), 74 + 22 * lift)
            P['low'].add(t0, 4, V(lo, 1), 80); P['low'].add(t0, 4, V(lo + 7, 2), 76)
        else:   # brass and choir punch the rhythm out
            for k, d in ((0, 0.6), (0.75, 0.6), (1.5, 0.45), (2, 0.6), (2.75, 0.6), (3.5, 0.45)):
                w = 1 if k in (0, 2) else 0.86
                for s in (0, 7, 12): P['tbn'].add(t0 + k, d, V(lo + s, 2), 112 * w)
                for s in q: P['horn2'].add(t0 + k, d, V(lo + s, 3), 104 * w)
        if bar >= 12:
            for s in q: P['choir'].add(t0, 3.9, V(r + s + (12 if r < 4 else 0), 4), 74 + 26 * lift)
            for s in (0, 7): P['men'].add(t0, 3.9, V(lo + s, 2), 78 + 24 * lift)
    P['choir'].swell((28, 1), (31, 0.55), (48, 0.5), (64, 0.8), (79, 1.0), (80, 0.95), (143, 1.0), (200, 1.0)); P['low'].swell((32, 0.75), (200, 0.9))
    for bar, line in THEME.items():
        t = bar * 4
        for n, d in line:
            m = midi(n); v = 96 + (bar - 8) if bar < 20 else 112
            hi = m - 12 if m > 76 else m; P['horn'].add(t, d * 0.97, hi, v); P['horn2'].add(t, d * 0.97, hi if bar < 20 else hi - 12, v - 8)
            if bar >= 12: P['tpt'].add(t, d * 0.95, m if m < 84 else m - 12, v - 6); P['legato'].add(t, d, m + (12 if m < 72 else 0), v)
            if bar >= 16: P['legato'].add(t, d, m, v - 6)
            t += d
    P['legato'].swell((48, 0.6), (64, 0.85), (79, 1.0), (96, 0.95), (142, 1.0), (150, 1.0))
    # the last bar before the silence: four blows, one per cut
    for k in range(4):
        for n in ('A1', 'E2', 'A2', 'C#3'): P['tbn'].add(140 + k, 0.7, n, 116)
        for n in ('A3', 'C#4', 'E4'): P['horn'].add(140 + k, 0.7, n, 114); P['choir'].add(140 + k, 0.7, midi(n) + 12, 112)
        for n in ('A4', 'E5', 'A5'): P['tpt'].add(140 + k, 0.5, n, 100)
        P['cb'].add(140 + k, 0.7, 'A1', 118)
        for j in range(4): P['vln'].add(140 + k + j / 4, 0.22, ('A4', 'C#5', 'E5', 'G5', 'A5', 'C#6', 'E6', 'G6')[k + j], 104); P['vln2'].add(140 + k + j / 4, 0.22, ('A3', 'C#4', 'E4', 'G4', 'A4', 'C#5', 'E5', 'G5')[k + j], 102)
    for n in ('A5', 'E6'): P['trem'].add(122.6, 2.35, n, 104)   # the fall
    P['trem'].swell((122.4, 0.25), (124.9, 1.0), (125, 0.3))
    # silence: canopy to canopy
    for b, d, n, v in [(145, 3, 'D5', 50), (145, 6, 'D4', 40), (147.5, 0.5, 'E5', 42), (148, 2, 'F5', 54), (148, 4, 'Bb3', 42), (150, 1, 'G5', 48), (151, 1, 'A5', 52)]: P['piano'].add(b, d, n, v)
    for n in ('A5', 'D6'): P['trem'].add(144, 8, n, 40)
    for n in ('D4', 'A4'): P['ooh'].add(144, 8, n, 60)
    P['trem'].swell((144, 0.16), (149, 0.2), (151.7, 0.9), (152, 0.8), (200, 0.8)); P['ooh'].swell((144, 0.5), (152, 0.7)); P['low'].swell((144, 0.4), (152, 0.95))
    # IV: all of it, a step higher
    G = [(152, 'Em', 2), (154, 'C', 2), (156, 'G', 2), (158, 'D', 2), (160, 'Am', 2), (162, 'B', 2)]
    for t, c, d in G:
        r, q = chord(c); lo = r + (12 if r < 4 else 0)
        for k in range(8): a = k in (0, 3, 6); P['vla'].add(t + k / 4, 0.21, V(lo + (q[2] if a and k else 0), 3), 108 if a else 84); P['vc'].add(t + k / 4, 0.21, V(lo, 2), 108 if a else 84); P['vln2'].add(t + k / 4, 0.21, V(lo + (q[0], q[1], q[2], q[1])[k % 4], 4), 96 if a else 78)
        for s in (0, 7, 12): P['tbn'].add(t, d * 0.96, V(lo + s, 2), 112)
        for s in q: P['horn2'].add(t, d * 0.96, V(lo + s, 3), 108); P['choir'].add(t, d, V(lo + s, 4), 114)
        for s in (0, 7): P['men'].add(t, d, V(lo + s, 2), 112); P['low'].add(t, d, V(lo + s, 1), 104)
        P['cb'].add(t, d * 0.9, V(lo, 1), 116); P['tuba'].add(t, d * 0.9, V(lo, 1), 104)
    t = 152
    for n, d in [('E5', 1.5), ('F#5', 0.5), ('G5', 1.5), ('A5', 0.5), ('B5', 2), ('A5', 1), ('F#5', 1), ('C6', 2), ('B5', 1), ('D#6', 1)]: m = midi(n); P['tpt'].add(t, d * 0.96, m if m < 84 else m - 12, 110); P['horn'].add(t, d * 0.97, m - 12, 116); P['legato'].add(t, d, m, 116); P['legato'].add(t, d, m - 12, 110); t += d
    # the name
    for n in ('E2', 'B2', 'E3', 'G#3', 'B3'): P['tbn'].add(164, 6, n, 116)
    for n in ('E3', 'B3', 'E4', 'G#4', 'B4'): P['horn'].add(164, 6, n, 114); P['horn2'].add(164, 6, n, 106)
    for n in ('E4', 'G#4', 'B4', 'E5', 'G#5'): P['choir'].add(164, 8, n, 114); P['trem'].add(164, 7, midi(n) + 12, 92)
    for n in ('E3', 'B3'): P['men'].add(164, 8, n, 112)
    for n in ('E5', 'B5', 'E6'): P['legato'].add(164, 7, n, 116); P['tpt'].add(164, 4, midi(n) - 12, 104)
    for n in ('E1', 'B1', 'E2'): P['low'].add(164, 14, n, 104); P['cb'].add(164, 6, midi(n) + 12, 112)
    P['legato'].swell((164, 1.0), (167, 0.75), (171, 0.0)); P['trem'].swell((164, 1.0), (170, 0.0)); P['choir'].swell((164, 1.0), (168, 0.7), (172, 0.25)); P['men'].swell((164, 1.0), (168, 0.7), (172, 0.2)); P['low'].swell((164, 1.0), (170, 0.5), (178, 0.0)); P['horn'].swell((163, 1), (164, 1), (170, 0.35)); P['horn2'].swell((163, 1), (164, 1), (170, 0.35)); P['tbn'].swell((163, 1), (164, 1), (170, 0.35))
    for b, d, n, v in [(171, 3, 'E5', 58), (171, 8, 'E4', 48), (171, 8, 'B4', 44), (173, 1, 'F#5', 50), (174, 2, 'G#5', 58), (176, 6, 'B5', 60), (176, 6, 'E4', 48), (176, 6, 'E3', 54), (176, 6, 'E5', 50)]: P['piano'].add(b, d, n, v)
    for n in ('E4', 'B4', 'G#4'): P['ooh'].add(170, 11, n, 64); P['pad'].add(170, 11, n, 64)
    P['ooh'].swell((169, 0.0), (172, 0.6), (177, 0.5), (181, 0.0)); P['pad'].swell((169, 0.0), (172, 0.8), (177, 0.6), (181, 0.0))
    # timpani, snare, cymbals
    for bar in range(8, 35):
        t = bar * 4; r = chord(CH[bar])[0]; m = r + (36 if r >= 5 else 48)
        for k, v in ((0, 112), (1.5, 88), (3, 96)) if bar < 20 else ((0, 118), (0.75, 92), (1.5, 100), (2, 110), (2.75, 92), (3.5, 104)): P['timp'].add(t + k, 0.5, m, v)
        if bar >= 14:
            for k in range(16): P['snare'].add(t + k / 4, 0.2, 38, (100 if k in (4, 12) else 84 if k in ACC else 46) + (8 if bar >= 20 else -6))
        if bar in (8, 12, 16, 20, 22, 24, 26, 28, 30, 32, 33, 34): P['cym'].add(t, 3, 49 if bar % 8 == 0 else 57, 112)
    for k in range(32): v = 40 + 78 * (k / 31) ** 1.3; P['snare'].add(140 + k / 8, 0.12, 38, v); P['timp'].add(140 + k / 8, 0.14, 'A2', v)
    for k in range(4): P['cym'].add(140 + k, 1, 49 if k % 2 else 57, 100)
    for k in range(24): P['timp'].add(26 + k / 12, 0.1, 'D3', 30 + 3.4 * k); P['timp'].add(150 + k / 12, 0.1, 'E3', 24 + 3.6 * k)
    for bar in (38, 39, 40):
        t = bar * 4; P['cym'].add(t, 4, 49, 118); P['cym'].add(t + 2, 2, 57, 100)
        for k in range(16): P['snare'].add(t + k / 4, 0.2, 38, 112 if k in (4, 12) else 94 if k in ACC else 60)
        for k, v in ((0, 118), (0.75, 96), (1.5, 104), (2, 116), (2.75, 96), (3.5, 108)): P['timp'].add(t + k, 0.5, {0: 'E3', 2: 'C3'}.get(int(k) // 2 * 2, 'E3') if bar == 38 else ('G2' if k < 2 else 'D3') if bar == 39 else ('A2' if k < 2 else 'B2'), v)
    P['cym'].add(164, 8, 49, 124); P['cym'].add(164, 8, 57, 120); P['cym'].add(28, 6, 49, 116)
    for k in range(40): P['timp'].add(164 + k / 10, 0.12, 'E3', max(20, 112 - 2.3 * k))
    return P


def beats():   # the drums and everything electric, on buses of their own; returns ({bus: dry}, to the hall)
    B = {k: np.zeros((N, 2)) for k in ('drums', 'boom', 'growl', 'air', 'pulse', 'drone')}; w = np.zeros((N, 2)); at = lambda b: b * BEAT; seen = {}
    def hit(b, a, k=5, wet=0.4, **o):   # four takes of every drum, taken in turn
        key = (k, *sorted(o.items())); L = seen.setdefault(key, [[drums(1, k, **o) for _ in range(4)], 0]); d = L[0][L[1] % 4] * a; L[1] += 1; t = at(b) + rng.normal(0, 0.003); put(B['drums'], d, t); put(w, d * wet, t)
    big = [(28, 1.0), (32, 0.8), (48, 0.85), (64, 0.9), (80, 1.25), (96, 1.05), (112, 0.95), (125, 1.0), (128, 0.8), (135, 1.25), (152, 1.2), (158, 0.8), (164, 1.4)]
    for b, a in big: d = boom(a); put(B['boom'], d, at(b)); put(w, d * 0.25, at(b)); hit(b, 1.25 * a, 8, 0.6, f0=140, f1=44, tau=0.55)
    for b, ns, d, a in [(28, 'D1 D2 A2', 2.6, 1.0), (80, 'D1 D2 F2', 2.4, 1.0), (96, 'D1 D2 A2', 1.8, 0.75), (112, 'D1 D2 G#2', 2.2, 0.9), (128, 'D1 D2 A2', 1.8, 0.8), (164, 'E1 E2 B2', 4.0, 1.0)]: g = braam([(n, 1 if i == 0 else 0.7) for i, n in enumerate(ns.split())], d, a); put(B['growl'], g, at(b)); put(w, g * 0.25, at(b))
    for bar in range(8, 35):
        t = bar * 4; hot = bar >= 20
        pat = [(0, 0.8), (1.5, 0.5), (3, 0.6)] if bar < 12 else [(0, 0.85), (0.75, 0.45), (1.5, 0.6), (3, 0.7), (3.5, 0.5)] if bar < 20 else [(0, 1.0), (0.75, 0.62), (1.5, 0.72), (2, 0.9), (2.75, 0.62), (3.5, 0.72)]
        if bar in (11, 15, 19, 23, 24, 27): pat += [(3, 0.6), (3.25, 0.55), (3.5, 0.7), (3.75, 0.8)]
        for b, a in pat: hit(t + b, a * 0.8, 4, 0.35, f0=130, f1=54 + 4 * (b % 1 > 0), tau=0.3)
        if hot:
            hit(t + 1, 0.55, 5, 0.6, f0=240, f1=150, tau=0.12, skin=1.3); hit(t + 3, 0.6, 5, 0.6, f0=240, f1=150, tau=0.12, skin=1.3)
            for k in range(16):
                if k % 4: hit(t + k / 4, 0.12 + 0.08 * (k in (3, 6, 11, 14)), 2, 0.3, f0=300, f1=190, tau=0.06, skin=1.1)
    for k in range(4): hit(140 + k, 0.95 + 0.1 * k, 7, 0.55, f0=150, f1=46, tau=0.5); d = boom(0.6 + 0.08 * k); put(B['boom'], d, at(140 + k))
    for bar in (38, 39, 40):
        t = bar * 4
        for b, a in [(0, 1.1), (0.75, 0.6), (1.5, 0.75), (2, 1.0), (2.75, 0.65), (3.5, 0.8)] + ([(3, 0.7), (3.25, 0.7), (3.75, 0.95)] if bar == 40 else []): hit(t + b, a * 0.85, 5, 0.4, f0=135, f1=50, tau=0.36)
        hit(t + 1, 0.6, 5, 0.6, f0=240, f1=150, tau=0.12, skin=1.3); hit(t + 3, 0.6, 5, 0.6, f0=240, f1=150, tau=0.12, skin=1.3)
    # a heart in the silence
    for b in (0, 2, 4, 6): put(B['drone'], np.repeat(drum(1.1, 75, 40, 0.16, 0.05, 3)[:, None], 2, 1), at(144.5 + b)); put(B['drone'], np.repeat(drum(0.75, 70, 38, 0.14, 0.04, 4)[:, None], 2, 1), at(145.05 + b))
    # air: risers towards the big moments, breaths before the cuts
    for a, b, v in [(18, 28, 1.0), (31, 32, 0.5), (46, 48, 0.5), (62, 64, 0.55), (76, 80, 0.9), (110, 112, 0.5), (122.5, 125, 0.6), (138, 144, 0.9), (149, 152, 0.9), (156, 158, 0.5), (160, 164, 1.0)]: g = sweep((b - a) * BEAT, [(0, 500), (0.7, 2200), (1, 6500)], v, seed=int(a)); put(B['air'], g, at(a)); put(w, g * 0.12, at(a))
    for a, b, v in [(24, 28, 0.45), (76, 80, 0.4), (140, 144, 0.42), (161, 164, 0.4)]:   # a tone that climbs with them
        n = int((b - a) * BEAT * SR); u = np.arange(n) / n
        for k, p in ((1, -0.4), (1.5, 0.4), (2.01, 0)): f = 146.8 * k * 2 ** (u * 2); g = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR); g = np.tanh(g * 1.5) * u ** 2.4 * v / k; g = pan(np.stack([g, g], 1), p); put(B['air'], g, at(a)); put(w, g * 0.15, at(a))
    # the electric pulse under the strings
    note = {}
    for bar in list(range(8, 35)) + [38, 39, 40]:
        for k in range(16):
            t = bar * 4 + k / 4; c = CH.get(bar) or [g for g in ((152, 'Em'), (154, 'C'), (156, 'G'), (158, 'D'), (160, 'Am'), (162, 'B')) if g[0] <= t][-1][1]; r = chord(c)[0]; m = r + 24 + (12 if r < 4 else 0); a = k in (0, 3, 6, 8, 11, 14)
            if (m, a) not in note: note[m, a] = saws(440 * 2 ** ((m - 69) / 12), 0.1, [(0, 900 if a else 380), (1, 120)], 1.0 if a else 0.6, (-6, 5), 0.003, 0.03)
            put(B['pulse'], note[m, a] * (0.75 if bar < 20 else 1.0), at(t))
    # the low breath of the first bars and of the end
    for a, b, f, v in [(0, 29, 36.7, 1.0), (144, 152, 36.7, 0.7), (170, 184, 41.2, 0.6)]:
        n = int((b - a) * BEAT * SR); t = np.arange(n) / SR; g = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.003 * t) + 0.25 * np.sin(2 * np.pi * f * 3.01 * t) + 0.13 * np.sin(2 * np.pi * f * 4.02 * t + 1) + 0.07 * np.sin(2 * np.pi * f * 6.02 * t)) * (1 + 0.25 * np.sin(2 * np.pi * 0.21 * t)) * np.minimum(1, t / 2.5) * np.minimum(1, (n / SR - t) / 1.2); put(B['drone'], np.stack([g, np.roll(g, 240)], 1) * v, at(a))
    return B, w


def squeeze(y, thr=-14, ratio=2.5, att=0.012, rel=0.16, link=None):   # a gentle compressor
    x = np.abs(link if link is not None else y).max(1); k = max(1, SR // 1000); m = x[:len(x) // k * k].reshape(-1, k).max(1); e = np.zeros(len(m)); v = 0.0; a, r = np.exp(-0.001 / att), np.exp(-0.001 / rel)
    for i, q in enumerate(m): v = q + (v - q) * (a if q > v else r); e[i] = v
    d = 20 * np.log10(np.maximum(e, 1e-6)); g = np.where(d > thr, (thr - d) * (1 - 1 / ratio), 0.0); g = 10 ** (np.interp(np.arange(len(y)), np.arange(len(g)) * k + k / 2, g) / 20); return y * g[:, None]


def duck(times, depth=0.45, hold=0.05, rel=0.35):   # makes room under a blow
    g = np.ones(N); t = np.arange(int((hold + rel * 4) * SR)) / SR; s = 1 - depth * np.minimum(1, np.exp(-(t - hold) / rel))
    for x in times: a = int(x * SR); m = min(len(s), N - a); g[a:a + m] = np.minimum(g[a:a + m], s[:m])
    return g[:, None]


def limit(y, top=0.89, look=0.004, rel=0.09):   # keeps every peak, also between the samples, under a ceiling
    p = np.abs(resample_poly(y, 4, 1, axis=0)).max(1); p = p[:len(p) // 4 * 4].reshape(-1, 4).max(1); n = int(look * SR); g = np.minimum(1, top / np.maximum(p, 1e-9)); g = -maximum_filter1d(-g, 2 * n + 1); a = np.exp(-1 / (rel * SR)); k = 48; m = g[:len(g) // k * k].reshape(-1, k).min(1); v = 1.0; ak = a ** k; o = np.empty(len(m))
    for i, q in enumerate(m): v = min(q, 1 - (1 - v) * ak); o[i] = v
    e = np.minimum(np.interp(np.arange(len(y)), np.arange(len(o)) * k + k / 2, o), 1); e = uniform_filter1d(np.minimum(e, np.pad(g, (0, len(y) - len(g)), constant_values=1)), n); return y * e[:, None]


def loud(y, a, b):   # loudness (LUFS) between two beats
    import pyloudnorm; return pyloudnorm.Meter(SR).integrated_loudness(y[int(a * BEAT * SR):int(b * BEAT * SR)])


# how loud each group is, and in which beats that is measured
AIM = dict(strings=(-18.8, 80, 140), brass=(-18.0, 96, 140), choir=(-21.5, 96, 140), keys=(-25.0, 0, 28), perc=(-22.5, 80, 140), drums=(-17.5, 80, 140), boom=(-21, 80, 82), growl=(-19.5, 80, 84), air=(-21, 24, 28), pulse=(-25, 80, 140), drone=(-27, 0, 28))


# holes in the wall of sound: (from beat, to beat, who goes on playing). A breath before the fight, the choir alone while the flares open, the fall, the moment before the fire
HOLES = [(79, 80, {'drums', 'timp'}), (96.4, 99, {'choir', 'men', 'legato', 'low', 'growl', 'boom'}), (99, 100, {'choir', 'men', 'legato', 'low', 'drums', 'timp', 'boom'}), (123, 124.96, {'trem', 'air', 'ooh', 'low'}), (134, 134.96, set()), (144, 144.5, {'drone'})]
# and how loud the whole is played over time (dB)
SHAPE = [(0, -4), (20, -3), (27.5, -0.5), (28, 1.5), (31, 0), (32, -2.5), (48, -2), (64, -1), (79, 0), (80, 1), (143, 1), (144, -7), (150, -6), (151.9, -2), (152, 1.5), (163.9, 1.5), (164, 2.5), (172, 1), (181, -1)]


def hole(name):   # gain of one part over time
    g = np.ones(N)
    for a, b, stay in HOLES:
        if name in stay: continue
        i, j = int(a * BEAT * SR), int(b * BEAT * SR); f = int(0.03 * SR); g[i - f:i] = np.minimum(g[i - f:i], np.linspace(1, 0, f)); g[i:j] = 0; h = int(0.012 * SR); g[j:j + h] = np.minimum(g[j:j + h], np.linspace(0, 1, h))
    return g[:, None]


def main(out):
    os.makedirs(out, exist_ok=True); from concurrent.futures import ThreadPoolExecutor
    P = write()
    groups = dict(strings=['vln', 'vln2', 'vla', 'vc', 'cb', 'legato', 'low', 'trem'], brass=['horn', 'horn2', 'tpt', 'tbn', 'tuba'], choir=['choir', 'men', 'ooh', 'pad'], keys=['piano', 'harp'], perc=['timp', 'snare', 'cym']); G, W = {}, {}
    for g, l in groups.items():   # one group after the other: a part takes 70 MB
        with ThreadPoolExecutor(2) as ex: parts = list(ex.map(lambda n: P[n].render(n, out) * hole(n).astype(np.float32), l))
        G[g] = sum(parts); W[g] = sum(y * P[n].wet for n, y in zip(l, parts)); del parts
    B, send = beats(); send = (send * hole('drums')).astype(np.float32)
    for g in B: B[g] = (B[g] * hole(g)).astype(np.float32)
    # tone: strings with bite, brass with chest, choir airy, nothing muddy
    G['strings'] = shelf(filt(G['strings'], lo=45), 3500, 3.0); G['brass'] = squeeze(shelf(np.tanh(filt(G['brass'], lo=50) * 1.6) / 1.4, 2500, 3.5), -16, 2.5); G['choir'] = shelf(filt(G['choir'], lo=110), 3000, 3.0); G['perc'] = shelf(G['perc'], 5000, 2.0); B['drums'] = np.tanh(B['drums'] * 0.7) / 0.7; B['boom'] = filt(B['boom'], lo=24)
    LV = {g: 10 ** ((t - loud((G | B)[g], a, b)) / 20) for g, (t, a, b) in AIM.items()}; print('gains (dB)', {g: round(20 * np.log10(v), 1) for g, v in LV.items()}); h = hall(); big = [b * BEAT for b in (28, 32, 48, 64, 80, 96, 112, 125, 135, 140, 141, 142, 143, 152, 158, 164)]
    bus = {**{g: G[g] * LV[g] * (duck(big, 0.4) if g not in ('perc', 'keys') else 1) for g in G}, **{g: B[g] * LV[g] for g in B}}
    bus['hall'] = oaconvolve(filt((sum(W[g] * LV[g] for g in G) + send * LV['drums'] * 0.8), lo=140), h, axes=0)[:N] * 0.5
    mix = sum(bus.values()); mix = squeeze(mix, -15, 2.0, 0.02, 0.2); mix = shelf(shelf(mix, 90, 0.5, False), 7000, 2.0); mix *= 10 ** ((-13.5 - loud(mix, 80, 140)) / 20) * 10 ** (np.interp(np.arange(N) / SR / BEAT, *zip(*SHAPE)) / 20)[:, None]; mix = limit(np.tanh(mix * 0.9) / 0.9, 0.8)
    fade = np.clip((91.5 - np.arange(N) / SR) / 2.5, 0, 1)[:, None]; mix *= fade
    for g, y in bus.items(): sf.write(f'{out}/bus_{g}.wav', y.astype(np.float32), SR, subtype='FLOAT')
    sf.write(f'{out}/music.wav', mix.astype(np.float32), SR, subtype='FLOAT')
    print('loudness by section (LUFS):', {n: round(loud(mix, a, b), 1) for n, a, b in (('waiting', 0, 28), ('blow', 28, 32), ('hero 1', 32, 48), ('hero 2', 48, 64), ('hero 3', 64, 80), ('fight 1', 80, 96), ('fight 2', 96, 112), ('fight 3', 112, 128), ('fight 4', 128, 144), ('silence', 144, 152), ('finale', 152, 164), ('name', 164, 172), ('end', 172, 181))}, 'whole', round(loud(mix, 0, 181), 1))


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'film')
