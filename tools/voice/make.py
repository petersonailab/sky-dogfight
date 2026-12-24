#!/usr/bin/env python3
"""The words of the cockpit voice -> tools/voice/voice.js

The game does not speak at the moment (the user wanted only the alarm, 2026-12-24). To bring the voice back copy voice.js to
src/46_voice.js and run build.py: the switch in the settings and the words come back by themselves.

They are spoken by a speech synthesizer: Kokoro-82M (Apache 2.0, https://huggingface.co/hexgrad/Kokoro-82M), always the same
speaker. The pronunciation is written in phonetic letters, so it does not depend on a dictionary. Afterwards the words go
through what a cockpit intercom does to a voice: no bass, no treble, more bite around 2.7 kHz, and soft syllables lifted until
they are as loud as the others, so that they can be understood over the engine.

Setup:   pip install kokoro-onnx soundfile scipy
         kokoro-v1.0.onnx and voices-v1.0.bin (https://github.com/thewh1teagle/kokoro-onnx/releases, model-files-v1.0) into tools/voice/src/
Use:     python3 tools/voice/make.py [--src DIR] [--wav DIR]     --wav: also as .wav files, to listen to
         python3 build.py
A new word: add it to WORDS, and to SAY in src/45_audio.js (how often it is repeated, how urgent it is). Do not trust the word
alone: the same word can come out clear or mumbled depending on the speed and the phonetic letters. These were chosen from about
120 takes by letting a speech recognizer (Whisper) write down what it hears in the finished sound of the game, engine included."""
import argparse, base64, os
import numpy as np
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'tools', 'voice', 'voice.js')
RATE, SPEAKER = 24000, 'af_nova'
WORDS = {   # pronunciation, speed, length in seconds (cuts off the breath after the last sound)
    'lock': ('lˈɑːk!', 1.1, 0.51), 'missile': ('mˈɪsˌɪl!', 1.15, 0.62), 'pull': ('pˈʊl ˈʌp!', 1.3, 0.475), 'overg': ('ˈoʊvɚ dʒˈiː!', 1.15, 0.88)}


def smooth(x, sec):
    n = max(3, int(sec * RATE)) | 1; k = np.hanning(n + 2)[1:-1]; return np.convolve(x, k / k.sum(), 'same')


def trim(a, floor=0.012):
    """from the first to the last sound"""
    e = np.sqrt(smooth(a ** 2, 0.006)); on = np.flatnonzero(e > floor * e.max()); return a[max(0, on[0] - int(0.004 * RATE)):on[-1] + int(0.012 * RATE)]


def cockpit(a):
    a = sosfilt(butter(2, 170, 'high', fs=RATE, output='sos'), a); a = a + 1.5 * sosfilt(butter(1, [1700, 4200], 'band', fs=RATE, output='sos'), a); a = sosfilt(butter(4, 6800, 'low', fs=RATE, output='sos'), a)
    e = np.sqrt(smooth(a ** 2, 0.03)) / np.sqrt(smooth(a ** 2, 0.03)).max(); a = a * np.minimum(np.minimum(e + 1e-6, 1) ** -0.35, 2.2) * np.clip((e - 0.008) / 0.02, 0, 1)   # soft syllables up, breath out
    a = a / np.sqrt(np.mean(a[e > 0.15] ** 2)) * 0.27; a = np.tanh(a * 1.15) / np.tanh(1.15) * 0.98; f = int(0.004 * RATE); a[:f] *= np.linspace(0, 1, f); f = int(0.03 * RATE); a[-f:] *= np.linspace(1, 0, f); return a


def pack(a):
    """8 bits per sample, finer for soft sounds (the reverse is in AU.buildVoice)"""
    v = np.sign(a) * np.log1p(255 * np.minimum(1, np.abs(a))) / np.log(256); return base64.b64encode((np.round(v * 127) + 128).astype(np.uint8).tobytes()).decode()


def main():
    p = argparse.ArgumentParser(); p.add_argument('--src', default=os.path.join(ROOT, 'tools', 'voice', 'src')); p.add_argument('--wav'); o = p.parse_args()
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(o.src, 'kokoro-v1.0.onnx'), os.path.join(o.src, 'voices-v1.0.bin')); out = {}
    for w, (say, speed, sec) in WORDS.items():
        a, r = k.create(say, voice=SPEAKER, speed=speed, is_phonemes=True, trim=False); assert r == RATE; a = cockpit(trim(np.asarray(a, float))[:int(sec * RATE)]); out[w] = pack(a); print(f'{w:8s} {len(a) / RATE:.2f} s')
        if o.wav:
            import soundfile as sf
            os.makedirs(o.wav, exist_ok=True); sf.write(os.path.join(o.wav, w + '.wav'), a, RATE)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write("// ===================== the words of the cockpit voice =====================\n// Written by tools/voice/make.py: speech synthesizer Kokoro-82M (Apache 2.0). 24 kHz, 8 bits per sample (see AU.buildVoice).\nconst VOICE = {\n" + ''.join(f"  {w}: '{s}',\n" for w, s in out.items()) + '};\n')
    print(os.path.relpath(OUT, ROOT), os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
