#!/usr/bin/env python3
"""
make_sfx - synthesise the paper/desk sound effects used by story_plan.py (no licences, no downloads).
  python tools/printcut/make_sfx.py            -> public/assets/sfx/*.wav  (44.1 kHz, 16-bit mono)

Sounds: slide, toss, flick, drag, shuffle (strip arrival), slap (settles on the mat), sweep (desk clears),
tick (arrow), pop (question mark).  They are SIMULATIONS: judge them by ear and tune the numbers in this file.
"""
import wave
from pathlib import Path
import numpy as np

SR = 44100
OUT = Path(__file__).resolve().parents[2] / "public" / "assets" / "sfx"
rng = np.random.default_rng(7)


def t_axis(d): return np.linspace(0, d, int(SR * d), endpoint=False)


def lowpass(x, k):                                   # moving-average low-pass (k samples)
    return np.convolve(x, np.ones(k) / k, mode="same")


def highpass(x, k): return x - lowpass(x, k)


def bandpass(x, lo_k, hi_k): return lowpass(highpass(x, hi_k), lo_k)


def env(d, attack, decay_tau, hold=0.0):
    t = t_axis(d); e = np.minimum(1, t / max(attack, 1e-4))
    return e * np.exp(-np.maximum(0, t - attack - hold) / decay_tau)


def norm(x, peak=0.85): return x / (np.max(np.abs(x)) + 1e-9) * peak


def fade(x, ms=6):
    n = int(SR * ms / 1000); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); return x


def slide(d=0.30):                                    # paper dragged across the mat: soft band noise swell
    n = rng.standard_normal(int(SR * d)); x = bandpass(n, 6, 60)
    t = t_axis(d); e = np.sin(np.pi * t / d) ** 1.6
    return norm(x * e)


def toss(d=0.24):                                     # quick airy throw: brighter, sharper swell
    n = rng.standard_normal(int(SR * d)); x = bandpass(n, 3, 40)
    t = t_axis(d); e = (t / d) ** 0.7 * np.exp(-3.2 * t / d)
    return norm(x * e)


def flick(d=0.14):
    n = rng.standard_normal(int(SR * d)); x = highpass(n, 14)
    return norm(x * env(d, 0.004, 0.03))


def drag(d=0.36):                                     # rougher, slower paper drag
    n = rng.standard_normal(int(SR * d)); x = bandpass(n, 10, 120)
    t = t_axis(d); e = np.sin(np.pi * t / d) ** 1.2 * (0.75 + 0.25 * np.sin(2 * np.pi * 38 * t))
    return norm(x * e)


def shuffle(d=0.42):
    out = np.zeros(int(SR * d))
    for k, (off, dur) in enumerate(((0.0, 0.16), (0.12, 0.15), (0.25, 0.16))):
        s = slide(dur) * (0.9 - 0.15 * k); i = int(SR * off); out[i:i + len(s)] += s[:len(out) - i]
    return norm(out)


def slap(d=0.16):                                     # paper landing on the mat: noise tick + short low thump
    n = rng.standard_normal(int(SR * d)); tick = bandpass(n, 4, 50) * env(d, 0.001, 0.014)
    t = t_axis(d); thump = np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.030) * 0.9
    return norm(tick * 0.8 + thump)


def sweep(d=0.55):                                    # desk clear: wide whoosh, filter opens then closes
    n = rng.standard_normal(int(SR * d)); a = bandpass(n, 5, 80); b = bandpass(n, 2, 25)
    t = t_axis(d); mix = np.clip(t / d * 1.4, 0, 1)
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.4
    return norm((a * (1 - mix) + b * mix) * e)


def tick(d=0.07):
    t = t_axis(d); return norm(np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.012))


def pop(d=0.12):
    t = t_axis(d); f = 520 + 380 * np.exp(-t / 0.03)
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035))


def write(name, x):
    x = fade(x); OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return len(x) / SR, float(np.max(np.abs(x)))


if __name__ == "__main__":
    for name, fn in dict(slide=slide, toss=toss, flick=flick, drag=drag, shuffle=shuffle, slap=slap, sweep=sweep, tick=tick, pop=pop).items():
        dur, pk = write(name, fn())
        print(f"{name:8s} {dur:.2f}s peak {pk:.2f}")
