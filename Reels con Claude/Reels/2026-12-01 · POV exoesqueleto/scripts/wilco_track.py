"""Pista original «roots rock» cálida y de medio tiempo (ambiente de banda de americana de los 2000):
piano eléctrico, bajo suave, escobillas, guitarra limpia a dedo y una guitarra deslizante que entra después.
Es una composición propia en código; no copia ninguna canción.
  python wilco_track.py --bpm 86 --bars 22 --out pista.wav [--seed 3]"""
import argparse, json, wave
import numpy as np
from scipy import signal

SR = 44100
ap = argparse.ArgumentParser()
ap.add_argument("--bpm", type=float, default=86)
ap.add_argument("--bars", type=int, default=22)
ap.add_argument("--out", required=True)
ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--tail", type=float, default=3.5)
a = ap.parse_args()
rng = np.random.default_rng(a.seed)
beat = 60 / a.bpm; bar = 4 * beat
N = int((a.bars * bar + a.tail) * SR)
L = np.zeros(N, np.float32); R = np.zeros(N, np.float32)
swing = 0.12 * beat                                   # las corcheas flojas se retrasan un poco


def t_(n): return np.arange(n) / SR
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "high", fs=SR, output="sos"), x)


def put(x, t0, pan=0.0, g=1.0, bus=None):
    i = int(t0 * SR)
    if i >= N or i < 0: return
    x = (x[: N - i] * g).astype(np.float32)
    l, r = (1 - max(0, pan)) , (1 + min(0, pan))
    L[i:i + len(x)] += x * l; R[i:i + len(x)] += x * r


def human(t): return t + rng.normal(0, 0.006)


# ---- instrumentos
def epiano(m, dur, vel=0.8):                          # piano eléctrico tipo «Rhodes»: FM suave + campana en el ataque
    n = int((dur + 0.9) * SR); t = t_(n); f = mtof(m)
    idx = vel * 1.6 * np.exp(-t * 3.0) + 0.25
    car = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    bell = 0.16 * vel * np.sin(2 * np.pi * f * 7 * t) * np.exp(-t * 28)
    env = np.exp(-t * 1.5) * np.minimum(1, t * 220)
    rel = np.ones(n); k = int(0.35 * SR); rel[int(dur * SR):] = np.exp(-np.arange(n - int(dur * SR)) / (0.18 * SR)); rel = rel[:n]
    return (car + bell) * env * rel * 0.28 * vel


def bass(m, dur, vel=0.9):
    n = int((dur + 0.15) * SR); t = t_(n); f = mtof(m)
    x = np.sin(2 * np.pi * f * t) + 0.35 * signal.sawtooth(2 * np.pi * f * t) * np.exp(-t * 6)
    x = lp(x, 520)
    env = np.exp(-t * 3.4) * np.minimum(1, t * 400)
    rel = np.ones(n); rel[int(dur * SR):] = np.exp(-np.arange(n - int(dur * SR)) / (0.04 * SR))
    return x * env * rel * 0.55 * vel


def pluck(m, dur=1.6, vel=0.7):                      # guitarra limpia a dedo (Karplus-Strong)
    n = int(dur * SR); f = mtof(m); per = int(SR / f)
    x = np.zeros(n); x[:per + 2] = rng.uniform(-1, 1, per + 2)
    x[:per + 2] = lp(x[:per + 2], 3800, 1)
    b = [1.0]; den = np.zeros(per + 2); den[0] = 1; den[per] = -0.5 * 0.995; den[per + 1] = -0.5 * 0.995
    y = signal.lfilter(b, den, x)
    y = hp(y, 90) * np.minimum(1, np.arange(n) / 120)
    return y * 0.55 * vel * np.exp(-np.arange(n) / (1.4 * SR))


def slide(notes, vel=0.5):                           # guitarra deslizante: notas largas con glissando y vibrato
    total = sum(d for _, d in notes); n = int((total + 1.2) * SR)
    f = np.zeros(n); pos = 0; prev = None
    for m, d in notes:
        i0 = int(pos * SR); i1 = int((pos + d) * SR)
        tgt = mtof(m)
        if prev is None: f[i0:i1] = tgt
        else:
            g = int(0.16 * SR); f[i0:i0 + g] = np.linspace(prev, tgt, g); f[i0 + g:i1] = tgt
        prev = tgt; pos += d
    f[int(pos * SR):] = prev
    t = t_(n); vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.6)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    x = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.18 * np.sin(3 * ph)
    x = lp(x, 2600)
    env = np.ones(n)
    pos = 0
    for m, d in notes:
        i0 = int(pos * SR); i1 = int((pos + d) * SR)
        e = np.minimum(1, np.arange(i1 - i0) / (0.09 * SR)) * np.minimum(1, (i1 - i0 - np.arange(i1 - i0)) / (0.28 * SR))
        env[i0:i1] = e; pos += d
    env[int(pos * SR):] = 0
    return x * env * 0.34 * vel


def brush(vel=0.6):
    n = int(0.22 * SR); t = t_(n)
    return hp(lp(rng.normal(0, 1, n), 6500), 900) * np.exp(-t * 14) * 0.5 * vel * np.minimum(1, t * 120)


def kick(vel=0.8):
    n = int(0.28 * SR); t = t_(n); f = 46 + 70 * np.exp(-t * 34)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11) * 0.75 * vel


def rim(vel=0.5):
    n = int(0.09 * SR); t = t_(n)
    return (np.sin(2 * np.pi * 820 * t) * 0.5 + hp(rng.normal(0, 1, n), 2500) * 0.4) * np.exp(-t * 55) * 0.5 * vel


def shaker(vel=0.4):
    n = int(0.07 * SR); t = t_(n)
    return hp(rng.normal(0, 1, n), 5500) * np.exp(-t * 45) * 0.28 * vel


def pad(ms, dur, vel=0.35):
    n = int((dur + 1.2) * SR); t = t_(n); x = 0
    for m in ms: x = x + np.sin(2 * np.pi * mtof(m) * t) + 0.3 * np.sin(2 * np.pi * mtof(m) * 2.001 * t)
    env = np.minimum(1, t / 1.3) * np.concatenate([np.ones(int(dur * SR)), np.exp(-np.arange(n - int(dur * SR)) / (0.5 * SR))])[:n]
    return lp(x, 1800) * env * 0.045 * vel


# ---- armonía: G – C – G – D | Em – C – G – D (Sol mayor)
G, C, D, Em = ([55, 62, 67, 71, 74], [48, 60, 64, 67, 71], [50, 62, 66, 69, 72], [52, 59, 64, 67, 71])
CH = {"G": G, "C": C, "D": D, "Em": Em}
ROOT = {"G": 43, "C": 36 + 12 - 12 + 12 - 12, "D": 38, "Em": 40}
ROOT["C"] = 48 - 12
PROG = ["G", "C", "G", "D", "Em", "C", "G", "D"]
for b in range(a.bars):
    t0 = b * bar; ch = PROG[b % 8]; nxt = PROG[(b + 1) % 8]; ms = CH[ch]
    sec_intro = b < 2; sec_a = 2 <= b < 10; sec_b = 10 <= b < 18; sec_out = b >= 18
    last = (b == a.bars - 1)
    # piano eléctrico: acordes sincopados 1, «y» del 2, 4
    hits = [(0, 1.7), (1.5, 1.1), (3, 1.0)] if not last else [(0, 4.0)]
    for pos, du in hits:
        tt = human(t0 + pos * beat + (swing if pos % 1 else 0))
        for k, m in enumerate(ms[1:]):
            put(epiano(m, du * beat, 0.7 + 0.1 * (pos == 0)), tt + k * 0.012, pan=-0.2, g=0.95 if sec_intro or sec_out else 0.8)
    if not sec_intro:
        # bajo
        r = ROOT[ch]; r5 = r + 7
        bl = [(0, r, 1.4), (2, r5, 0.9), (3.5, r, 0.5)] if b % 2 == 0 else [(0, r, 1.0), (1.5, r + 12 if r < 41 else r, 0.5), (2.5, r5, 1.0), (3.5, r5 - 2, 0.5)]
        if last: bl = [(0, r, 3.5)]
        for pos, m, du in bl: put(bass(m, du * beat), human(t0 + pos * beat), g=0.85)
        # batería: bombo 1 y 3, escobilla 2 y 4, shaker a corcheas
        if not last:
            for k in range(4):
                tk = t0 + k * beat
                if k in (0, 2): put(kick(0.8 if k == 0 else 0.55), human(tk), g=0.8)
                if k in (1, 3): put(brush(0.7), human(tk), pan=0.1)
                put(shaker(0.5 if sec_b else 0.35), human(tk), pan=0.25)
                put(shaker(0.28), human(tk + beat / 2 + swing), pan=0.3)
            if b % 4 == 3: put(rim(0.6), human(t0 + 3.5 * beat + swing), pan=0.1)
        # guitarra limpia a dedo
        arp = [ms[1], ms[2], ms[3], ms[4], ms[3], ms[2]]
        for k, m in enumerate(arp):
            put(pluck(m + 12 if k > 2 else m + 12, 1.5, 0.55 + 0.1 * (k % 3 == 0)), human(t0 + k * 0.5 * beat + (swing if k % 2 else 0)), pan=0.35, g=0.7)
    if sec_b:
        put(pad([ms[1], ms[2], ms[3]], bar), t0, g=1.0)
# guitarra deslizante (melodía sencilla en pentatónica de Sol)
mel_a = [(79, 2.0), (76, 1.0), (74, 1.0), (71, 2.0), (74, 2.0), (76, 2.0), (79, 1.5), (81, 0.5), (79, 2.0)]
mel_b = [(86, 2.0), (83, 1.0), (81, 1.0), (79, 3.0), (76, 1.0), (79, 2.0), (74, 2.0), (71, 3.0), (74, 1.0)]
beats_a = [(sum(d for _, d in mel_a[:i]), m, d) for i, (m, d) in enumerate(mel_a)]
put(slide([(m, d * beat) for m, d in mel_a]), 6 * bar, pan=0.15, g=1.0)
put(slide([(m, d * beat) for m, d in mel_b], 0.55), 14 * bar, pan=0.15, g=1.0)

# ---- espacio, calidez y master
mix = np.stack([L, R]); out = np.zeros_like(mix)
ir = rng.normal(0, 1, int(1.3 * SR)) * np.exp(-np.arange(int(1.3 * SR)) / (0.38 * SR)); ir = lp(ir, 5000)
for c in range(2):
    wet = signal.fftconvolve(mix[c], ir)[:N] * 0.0045
    out[c] = mix[c] + wet
out = np.tanh(out * 1.15) / 1.0
out = np.stack([lp(out[0], 13000, 1), lp(out[1], 13000, 1)])
fade_in = np.minimum(1, np.arange(N) / (2.0 * SR)); fade_out = np.minimum(1, (N - np.arange(N)) / (3.0 * SR))
out = out * fade_in * fade_out
out = out / (np.max(np.abs(out)) + 1e-9) * 0.82
with wave.open(a.out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((out.T * 32767).astype("<i2").tobytes())
json.dump({"bpm": a.bpm, "beat": beat, "bar": bar, "bars": a.bars, "duration": N / SR,
           "secciones": {"intro": [0, 2 * bar], "estrofa": [2 * bar, 10 * bar], "estrofa2": [10 * bar, 18 * bar], "final": [18 * bar, a.bars * bar]}},
          open(a.out.replace(".wav", ".json"), "w"), indent=1)
print(f"ok · {a.bpm} bpm · {a.bars} compases · {N / SR:.1f} s")
