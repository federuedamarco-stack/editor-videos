"""Pista original de indie rock español de guitarras brillantes (composición propia, no copia ninguna canción):
guitarras rasgueadas con ligera saturación, bajo directo a corcheas, batería sencilla y una melodía de guitarra.
  python indie_pop_track.py --bpm 120 --bars 15 --out pista.wav [--seed 4]"""
import argparse, json, wave
import numpy as np
from scipy import signal

SR = 44100
ap = argparse.ArgumentParser()
ap.add_argument("--bpm", type=float, default=120)
ap.add_argument("--bars", type=int, default=15)
ap.add_argument("--out", required=True)
ap.add_argument("--seed", type=int, default=4)
ap.add_argument("--tail", type=float, default=3.0)
a = ap.parse_args()
rng = np.random.default_rng(a.seed)
beat = 60 / a.bpm; bar = 4 * beat
N = int((a.bars * bar + a.tail) * SR)
L = np.zeros(N, np.float32); R = np.zeros(N, np.float32)


def t_(n): return np.arange(n) / SR
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "high", fs=SR, output="sos"), x)


def put(x, t0, pan=0.0, g=1.0):
    i = int(t0 * SR)
    if i >= N or i < 0: return
    x = (x[: N - i] * g).astype(np.float32)
    L[i:i + len(x)] += x * (1 - max(0, pan)); R[i:i + len(x)] += x * (1 + min(0, pan))


_cache = {}
def string(m, dur=0.9):                              # cuerda pulsada (Karplus-Strong), brillante
    if m in _cache: return _cache[m]
    n = int(dur * SR); per = int(SR / mtof(m)); x = np.zeros(n)
    x[:per + 2] = rng.uniform(-1, 1, per + 2)
    den = np.zeros(per + 2); den[0] = 1; den[per] = -0.5 * 0.9965; den[per + 1] = -0.5 * 0.9965
    y = hp(signal.lfilter([1.0], den, x), 110)
    y = np.tanh(y * 2.4) * 0.5                       # un punto de saturación, estilo guitarra eléctrica
    y *= np.exp(-np.arange(n) / (0.55 * SR))
    _cache[m] = y; return y


def strum(notes, t0, down=True, vel=0.8, pan=0.0):
    seq = notes if down else notes[::-1]
    for k, m in enumerate(seq): put(string(m), t0 + k * 0.011, pan=pan, g=vel * (1.0 if down else 0.7) * 0.22)


def bass(m, dur):
    n = int((dur + 0.08) * SR); t = t_(n); f = mtof(m)
    x = lp(signal.sawtooth(2 * np.pi * f * t) * 0.8 + np.sin(2 * np.pi * f * t), 700)
    env = np.exp(-t * 5.0) * np.minimum(1, t * 500)
    rel = np.ones(n); rel[int(dur * SR):] = np.exp(-np.arange(n - int(dur * SR)) / (0.03 * SR))
    return x * env * rel * 0.5


def kick():
    n = int(0.25 * SR); t = t_(n); f = 50 + 90 * np.exp(-t * 38)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 13) * 0.9


def snare():
    n = int(0.2 * SR); t = t_(n)
    return (hp(rng.normal(0, 1, n), 1800) * np.exp(-t * 22) * 0.7 + np.sin(2 * np.pi * 200 * t) * np.exp(-t * 30) * 0.5)


def hat(o=False):
    n = int((0.14 if o else 0.04) * SR); t = t_(n)
    return hp(rng.normal(0, 1, n), 7000) * np.exp(-t * (24 if o else 100)) * 0.3


def lead(m, dur):
    n = int((dur + 0.2) * SR); t = t_(n); f = mtof(m)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.25 * np.sin(6 * np.pi * f * t)
    x = np.tanh(lp(x, 4200) * 1.6) * np.exp(-t * 2.2) * np.minimum(1, t * 300)
    return x * 0.3


# Am – F – C – G
CH = [([45, 52, 57, 60, 64], 45), ([41, 53, 57, 60, 65], 41), ([48, 52, 55, 60, 64], 48), ([43, 50, 55, 59, 67], 43)]
PAT = [(0, True, 1.0), (1, True, 0.7), (1.5, False, 0.8), (2.5, False, 0.8), (3, True, 0.9), (3.5, False, 0.7)]
MEL = {0: [(72, 1.0), (71, 0.5), (69, 1.5), (67, 1.0)], 1: [(65, 1.0), (67, 0.5), (69, 2.5)], 2: [(72, 1.0), (76, 0.5), (74, 1.5), (72, 1.0)], 3: [(71, 1.0), (74, 1.0), (71, 2.0)]}
for b in range(a.bars):
    t0 = b * bar; notes, root = CH[b % 4]; last = b == a.bars - 1
    if last:
        strum(notes, t0, True, 1.0, -0.3); strum(notes, t0 + 0.03, True, 0.8, 0.3); put(kick(), t0); put(hat(True), t0, 0.2)
        continue
    for pos, dn, v in PAT:
        tt = t0 + pos * beat + rng.normal(0, 0.004)
        strum(notes, tt, dn, v * (0.8 if b < 2 else 1.0), -0.3)
        strum([m + 12 if m < 60 else m for m in notes[1:4]], tt + 0.004, dn, v * 0.45, 0.35)
    if b >= 2:
        for h in range(8):
            put(bass(root + (12 if h in (3, 7) else 0), beat * 0.48), t0 + h * beat * 0.5)
    if b >= 1:
        for k in range(4):
            tk = t0 + k * beat
            if k in (0, 2): put(kick(), tk, g=0.85 if b >= 2 else 0.5)
            if k in (1, 3) and b >= 2: put(snare(), tk, 0.05, 0.8)
            put(hat(), tk, 0.25, 0.8); put(hat(), tk + beat / 2, 0.3, 0.5)
        if b % 4 == 3 and b >= 3:
            for k in range(4): put(snare(), t0 + 3 * beat + k * beat / 4, 0, 0.35 + 0.1 * k)
    if 4 <= b < 13:
        tm = t0
        for m, d in MEL[b % 4]:
            put(lead(m, d * beat), tm, 0.1, 0.9); tm += d * beat
out = np.stack([L, R]); ir = rng.normal(0, 1, int(0.9 * SR)) * np.exp(-np.arange(int(0.9 * SR)) / (0.22 * SR)); ir = lp(ir, 6000)
res = np.zeros_like(out)
for c in range(2): res[c] = out[c] + signal.fftconvolve(out[c], ir)[:N] * 0.004
res = np.tanh(res * 1.2)
res *= np.minimum(1, np.arange(N) / (0.15 * SR)) * np.minimum(1, (N - np.arange(N)) / (2.2 * SR))
res = res / (np.max(np.abs(res)) + 1e-9) * 0.84
with wave.open(a.out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((res.T * 32767).astype("<i2").tobytes())
json.dump({"bpm": a.bpm, "beat": beat, "bar": bar, "bars": a.bars, "duration": N / SR}, open(a.out.replace(".wav", ".json"), "w"))
print(f"ok · {a.bpm} bpm · {a.bars} compases · {N / SR:.1f} s")
