"""Code-generated 10 s ambient-tech score: pad, pulse, scan sweep, impacts. No samples, no copyright."""
import wave
from pathlib import Path

import numpy as np

SR = 44100


def make(path: Path, T=10.0, seed=7):
    if Path(path).exists():
        return path
    n = int(SR * T)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    out = np.zeros(n)

    def env(a, d, start, length):
        e = np.zeros(n)
        i0 = int(start * SR)
        i1 = min(n, i0 + int(length * SR))
        x = np.arange(max(i1 - i0, 0)) / SR
        e[i0:i1] = np.minimum(1, x / max(a, 1e-3)) * np.exp(-x / d)
        return e

    s = T / 10.0  # timings are designed for 10 s and scale with T
    for f in (110, 164.81, 220, 246.94, 329.63):  # A minor add9 pad
        out += 0.05 * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) * np.clip(t / 1.5, 0, 1)
    for k in range(int(1.5 * s / 0.5), int(T / 0.5)):  # 120 bpm pulse
        st = k * 0.5
        out += 0.35 * np.sin(2 * np.pi * 55 * t * (1 + 0.5 * np.exp(-(t - st).clip(0) * 30))) * env(0.002, 0.12, st, 0.4)
        out += 0.06 * rng.standard_normal(n) * env(0.001, 0.03, st + 0.25, 0.1)
    i0, i1 = int(1.5 * s * SR), int(3.9 * s * SR)  # scan sweep
    x = np.linspace(0, 1, i1 - i0)
    out[i0:i1] += np.sin(2 * np.pi * np.cumsum(2000 - 1500 * x) / SR) * np.sin(np.pi * x) * 0.08
    for st in (3.9 * s, 6.0 * s, 8.85 * s):  # impacts: reveal end, explode, collapse
        out += 0.6 * np.sin(2 * np.pi * 45 * t) * env(0.005, 0.5, st, 1.5)
        out += 0.12 * rng.standard_normal(n) * env(0.002, 0.15, st, 0.6)
    notes = (440, 523.25, 659.25, 880)
    for k in range(int(16 * s)):  # sparkle arpeggio over the orbit
        out += 0.05 * np.sin(2 * np.pi * notes[k % 4] * t) * env(0.003, 0.18, 4.0 * s + k * 0.25, 0.5)
    out *= np.clip((T - t) / 0.6, 0, 1)
    out = np.tanh(out * 1.2)
    out /= np.abs(out).max() * 1.12
    st = np.stack([out, np.roll(out, 300)], 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path
