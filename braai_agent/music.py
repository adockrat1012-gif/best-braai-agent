"""Soft, royalty-free background music made from scratch for every reel.

A gentle plucked-guitar arpeggio over a warm pad and a soft bass note, with a
quiet crackling-fire layer. The key, chords and tempo change with every post,
so no two reels sound the same, and there are no copyright problems.
"""
import wave

import numpy as np

SR = 44100

# Chord progressions as scale degrees (0 = I, 5 = vi, 3 = IV, 4 = V, 1 = ii).
PROGRESSIONS = [[0, 4, 5, 3], [0, 5, 3, 4], [5, 3, 0, 4], [0, 3, 5, 4], [0, 3, 0, 4], [3, 0, 4, 5], [1, 4, 0, 5]]
MAJOR = [0, 2, 4, 5, 7, 9, 11]
KEYS = [0, 2, 3, 5, 7, 8, 10]  # C, D, Eb, F, G, Ab, Bb
PATTERNS = [[0, 1, 2, 1, 3, 1, 2, 1], [0, 2, 1, 2, 3, 2, 1, 2], [0, 1, 2, 3, 2, 1, 2, 3], [0, 2, 3, 2, 1, 2, 3, 2]]


def _freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def _chord(key, degree, base=52):
    """Triad (plus octave) for a scale degree, as MIDI notes."""
    notes = []
    for step in (0, 2, 4, 7):
        idx = degree + step
        notes.append(base + key + MAJOR[idx % 7] + 12 * (idx // 7))
    return notes


def _pluck(freq, seconds, rng, bright=0.5):
    """Karplus-Strong plucked string: sounds like a soft nylon guitar."""
    n = int(seconds * SR)
    period = max(2, int(SR / freq))
    out = np.zeros(1 + period + n)  # out[0] is a silent sample so i-period-1 never goes negative
    burst = rng.uniform(-1, 1, period)
    out[1:1 + period] = np.convolve(burst, np.ones(3) / 3, mode="same")  # softer attack
    decay = 0.996
    i = 1 + period
    while i < len(out):
        end = min(i + period, len(out))
        out[i:end] = decay * (bright * out[i - period:end - period] + (1 - bright) * out[i - period - 1:end - period - 1])
        i = end
    sig = out[1 + period:]
    return sig * np.minimum(1, np.arange(n) / (0.004 * SR))


def _pad(freqs, seconds):
    """Warm, slow pad: a few slightly detuned sines per note with a soft swell."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for f in freqs:
        for detune in (-0.15, 0.0, 0.15):
            sig += np.sin(2 * np.pi * (f + detune) * t) + 0.25 * np.sin(2 * np.pi * 2 * (f + detune) * t)
    attack = np.minimum(1, t / (seconds * 0.35))
    release = np.minimum(1, (seconds - t) / (seconds * 0.25))
    return sig * attack * release / (len(freqs) * 3)


def _crackle(n, rng):
    """Quiet crackling fire: sparse soft pops over a low hiss."""
    sig = rng.normal(0, 0.012, n)
    sig = np.convolve(sig, np.ones(30) / 30, mode="same")  # low, warm hiss
    pops = np.zeros(n)
    count = int(n / SR * 7)
    for pos in rng.integers(0, n - 400, count):
        length = int(rng.integers(40, 300))
        pops[pos:pos + length] += rng.uniform(0.05, 0.25) * rng.uniform(-1, 1, length) * \
            np.exp(-np.arange(length) / (length / 4))
    return sig + pops


def make_track(path, seconds, seed):
    """Writes a stereo WAV of `seconds` length to `path`."""
    rng = np.random.default_rng(seed)
    key = int(rng.choice(KEYS))
    prog = PROGRESSIONS[int(rng.integers(len(PROGRESSIONS)))]
    pattern = PATTERNS[int(rng.integers(len(PATTERNS)))]
    bpm = float(rng.uniform(70, 88))
    eighth = 60 / bpm / 2
    bar = eighth * 8

    n = int((seconds + 2) * SR)
    left = np.zeros(n)
    right = np.zeros(n)

    def add(sig, start, gain, pan=0.0):
        s = int(start * SR)
        if s >= n:
            return
        sig = sig[: n - s]
        left[s:s + len(sig)] += sig * gain * (1 - pan) / 2 * 2
        right[s:s + len(sig)] += sig * gain * (1 + pan) / 2 * 2

    t = 0.0
    bar_i = 0
    while t < seconds + bar:
        notes = _chord(key, prog[bar_i % len(prog)])
        # Pad and bass for the whole bar.
        add(_pad([_freq(m) for m in notes[:3]], bar * 1.05), t, 0.16)
        bass = _freq(notes[0] - 12)
        tb = np.arange(int(bar * SR)) / SR
        add(np.sin(2 * np.pi * bass * tb) * np.exp(-tb * 1.2) * np.minimum(1, tb / 0.02), t, 0.22)
        # Plucked arpeggio, gently panned left/right.
        for k, idx in enumerate(pattern):
            note = notes[idx] + 12
            vel = 0.55 if k % 4 == 0 else 0.38
            add(_pluck(_freq(note), 2.2, rng, bright=float(rng.uniform(0.45, 0.55))),
                t + k * eighth + float(rng.uniform(0, 0.012)), vel, pan=-0.3 if k % 2 else 0.3)
        t += bar
        bar_i += 1

    crack = _crackle(n, rng)
    left += crack * 0.3
    right += np.roll(crack, 900) * 0.3

    stereo = np.stack([left, right], axis=1)[: int(seconds * SR)]
    # Soft fade in/out and gentle normalising.
    m = len(stereo)
    fade = np.ones(m)
    fi, fo = int(0.8 * SR), int(1.5 * SR)
    fade[:fi] = np.linspace(0, 1, fi)
    fade[-fo:] = np.linspace(1, 0, fo)
    stereo *= fade[:, None]
    stereo /= max(1e-9, np.abs(stereo).max())
    stereo *= 0.6
    data = (stereo * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path
