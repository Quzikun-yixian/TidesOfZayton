#!/usr/bin/env python3
"""Synthesize a 30 s harbour ambience bed for the scenic film (no voice-over)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
DURATION = 30.0
N = int(SR * DURATION)
T = np.arange(N, dtype=np.float64) / SR
RNG = np.random.default_rng(20261215)


def butter_sos(kind: str, freq, order: int = 2):
    return signal.butter(order, freq, btype=kind, fs=SR, output="sos")


def filtered_noise(n: int, kind: str, freq, order: int = 2) -> np.ndarray:
    x = RNG.standard_normal(n)
    return signal.sosfilt(butter_sos(kind, freq, order), x)


def norm_rms(x: np.ndarray, db: float) -> np.ndarray:
    x = x - np.mean(x)
    r = np.sqrt(np.mean(x * x))
    if r < 1e-12:
        return x
    return x * (10 ** (db / 20.0) / r)


def equal_power_pan(sig: np.ndarray, pan: float) -> tuple[np.ndarray, np.ndarray]:
    pan = max(-1.0, min(1.0, pan))
    a = (pan + 1.0) * np.pi / 4.0
    return sig * np.cos(a), sig * np.sin(a)


def add_at(dst: np.ndarray, sig: np.ndarray, start_s: float, pan: float = 0.0, gain: float = 1.0):
    i0 = int(start_s * SR)
    if i0 >= N:
        return
    i1 = min(N, i0 + len(sig))
    seg = sig[: i1 - i0] * gain
    l, r = equal_power_pan(seg, pan)
    dst[i0:i1, 0] += l
    dst[i0:i1, 1] += r


# ---------------------------------------------------------------------------
# reverb (small synthetic stereo IR)
# ---------------------------------------------------------------------------
def make_ir(seconds: float = 2.6, tau: float = 0.75, seed: int = 5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    tt = np.arange(n) / SR
    env = np.exp(-tt / tau)
    ir = rng.standard_normal((n, 2)) * env[:, None]
    sos = butter_sos("low", 3800, 2)
    for ch in range(2):
        ir[:, ch] = signal.sosfilt(sos, ir[:, ch])
    ir[: int(0.008 * SR)] *= np.linspace(0, 1, int(0.008 * SR))[:, None] ** 2
    ir /= np.sqrt(np.sum(ir * ir, axis=0, keepdims=True)) + 1e-12
    return ir


IR = make_ir()


def with_reverb(dry: np.ndarray, wet: float = 0.28) -> np.ndarray:
    out = dry.copy()
    for ch in range(2):
        wet_sig = signal.fftconvolve(dry[:, ch], IR[:, ch])[:N]
        out[:, ch] += wet_sig * wet
    return out


# ---------------------------------------------------------------------------
# ocean and wind beds
# ---------------------------------------------------------------------------
def ocean_bed() -> np.ndarray:
    low = filtered_noise(N, "low", 260, 2)
    low2 = filtered_noise(N, "low", 260, 2)
    deep = filtered_noise(N, "low", 90, 2)
    env = (0.58 + 0.28 * np.sin(2 * np.pi * 0.062 * T + 0.3)
           + 0.20 * np.sin(2 * np.pi * 0.097 * T + 1.7)
           + 0.10 * np.sin(2 * np.pi * 0.163 * T + 2.6))
    env = np.clip(env, 0.16, 1.35)
    layer = np.stack([low, low2], axis=1) * env[:, None]
    layer[:, 0] += deep * 0.32 * env
    layer[:, 1] += deep * 0.32 * env
    return norm_rms(layer, -18.0)


def wave_wash() -> np.ndarray:
    sos = butter_sos("bandpass", [240, 1700], 2)
    left = signal.sosfilt(sos, RNG.standard_normal(N))
    right = signal.sosfilt(sos, RNG.standard_normal(N))
    env = (0.36 + 0.28 * np.sin(2 * np.pi * 0.083 * T + 1.1)
           + 0.16 * np.sin(2 * np.pi * 0.139 * T + 2.4))
    env = np.clip(env, 0.08, 1.0) ** 1.6
    layer = np.stack([left, right], axis=1) * env[:, None]
    return norm_rms(layer, -24.0)


def foam_hiss() -> np.ndarray:
    sos = butter_sos("high", 1600, 2)
    sos2 = butter_sos("low", 5200, 2)
    left = signal.sosfilt(sos2, signal.sosfilt(sos, RNG.standard_normal(N)))
    right = signal.sosfilt(sos2, signal.sosfilt(sos, RNG.standard_normal(N)))
    env = np.clip(0.18 + 0.16 * np.sin(2 * np.pi * 0.083 * T + 0.2) + 0.08 * np.sin(2 * np.pi * 0.211 * T), 0.02, 0.5)
    layer = np.stack([left, right], axis=1) * env[:, None]
    return norm_rms(layer, -32.0)


def wind_bed() -> np.ndarray:
    sos = butter_sos("bandpass", [150, 520], 2)
    left = signal.sosfilt(sos, RNG.standard_normal(N))
    right = signal.sosfilt(sos, RNG.standard_normal(N))
    gust = (0.30 + 0.24 * np.sin(2 * np.pi * 0.031 * T + 0.8)
            + 0.16 * np.sin(2 * np.pi * 0.057 * T + 2.0))
    # two broad gusts to let the harbour "breathe"
    for tc, w, a in [(7.9, 1.8, 0.45), (17.4, 2.2, 0.38), (25.4, 1.6, 0.30)]:
        gust += a * np.exp(-0.5 * ((T - tc) / w) ** 2)
    gust = np.clip(gust, 0.06, 1.2)
    layer = np.stack([left, right], axis=1) * gust[:, None]
    return norm_rms(layer, -27.0)


# ---------------------------------------------------------------------------
# gulls, bells, creaks
# ---------------------------------------------------------------------------
def gull_syllable(duration: float, f_start: float, f_end: float, amp: float = 1.0) -> np.ndarray:
    n = int(duration * SR)
    tt = np.arange(n) / SR
    x = tt / max(duration, 1e-6)
    # a descending, slightly rough "kee-ow" contour with vibrato
    vib = 1.0 + 0.018 * np.sin(2 * np.pi * 8.5 * tt + RNG.uniform(0, 6))
    freq = (f_start + (f_end - f_start) * x**1.35) * vib
    phase = 2 * np.pi * np.cumsum(freq) / SR
    y = (np.sin(phase) + 0.30 * np.sin(2 * phase + 0.4)
         + 0.16 * np.sin(3 * phase + 1.1) + 0.05 * np.sin(4 * phase + 0.2))
    # respiratory "gull" roughness
    y *= 1.0 + 0.075 * np.sin(2 * np.pi * 62 * tt + RNG.uniform(0, 6))
    env = np.minimum(1.0, x * 34.0) * np.exp(-2.3 * x) * (1 - np.exp(-(duration - tt) * 40))
    nz = filtered_noise(n, "bandpass", [1500, 4200], 2) * 0.16
    y = y + nz
    y = signal.sosfilt(butter_sos("bandpass", [850, 3900], 2), y)
    return y * env * amp


def gull_group(start_s: float, calls: int, f_base: float, pan: float, gain: float = 1.0, dst: np.ndarray | None = None):
    if dst is None:
        dst = np.zeros((N, 2))
    t_cur = start_s
    for k in range(calls):
        dur = RNG.uniform(0.20, 0.36)
        f0 = f_base * RNG.uniform(0.90, 1.12)
        f1 = f0 * RNG.uniform(0.52, 0.72)
        call = gull_syllable(dur, f0, f1, amp=RNG.uniform(0.55, 1.0))
        add_at(dst, call, t_cur, pan=RNG.uniform(pan - 0.28, pan + 0.28), gain=gain)
        t_cur += dur + RNG.uniform(0.10, 0.28)
    return dst


def bell_strike(f0: float, duration: float = 7.5, gain: float = 1.0) -> np.ndarray:
    n = int(duration * SR)
    tt = np.arange(n) / SR
    partials = [(1.00, 1.00, 5.8), (2.01, 0.42, 4.6), (2.97, 0.22, 3.5), (4.21, 0.12, 2.7),
                (5.43, 0.065, 2.1), (6.79, 0.035, 1.7)]
    y = np.zeros(n)
    for mul, amp, decay in partials:
        ph = RNG.uniform(0, 2 * np.pi)
        y += amp * np.exp(-tt / decay) * np.sin(2 * np.pi * f0 * mul * tt + ph)
    y *= np.minimum(1.0, tt / 0.004) * (1 - np.exp(-(duration - tt) * 18))
    return y * gain


def wood_creak(duration: float = 0.9) -> np.ndarray:
    n = int(duration * SR)
    tt = np.arange(n) / SR
    sos = butter_sos("bandpass", [170, 620], 2)
    y = signal.sosfilt(sos, RNG.standard_normal(n))
    # wavering resonance, like stressed timbers
    y *= (0.4 + 0.6 * np.exp(-0.5 * ((tt - duration * 0.45) / (duration * 0.28)) ** 2))
    env = np.minimum(1.0, tt / 0.16) * np.exp(-tt / (duration * 0.42))
    y = y * env
    return y


# ---------------------------------------------------------------------------
# gentle harmonic bed
# ---------------------------------------------------------------------------
def soft_pad() -> np.ndarray:
    # open Dsus2 drone with slow breathing; deliberately very quiet
    notes = [(73.416, 0.80), (110.0, 0.48), (146.832, 0.30), (164.814, 0.24), (220.0, 0.12)]
    layer = np.zeros((N, 2))
    for f, a in notes:
        for ch, det in ((0, -0.0015), (1, 0.0015)):
            ph = RNG.uniform(0, 2 * np.pi)
            f_true = f * (1 + det)
            sig = (np.sin(2 * np.pi * f_true * T + ph)
                   + 0.28 * np.sin(2 * np.pi * f_true * 2 * T + ph * 0.7)
                   + 0.08 * np.sin(2 * np.pi * f_true * 3 * T + ph * 0.3))
            layer[:, ch] += a * sig
    breathe = (0.30 + 0.18 * np.sin(2 * np.pi * 0.055 * T + 0.4)
               + 0.10 * np.sin(2 * np.pi * 0.021 * T + 1.1))
    env = np.minimum(1.0, T / 4.0) * np.minimum(1.0, (DURATION - T) / 5.0)
    layer *= (breathe * env)[:, None]
    sos = butter_sos("low", 800, 2)
    layer[:, 0] = signal.sosfilt(sos, layer[:, 0])
    layer[:, 1] = signal.sosfilt(sos, layer[:, 1])
    return norm_rms(layer, -29.0)


# ---------------------------------------------------------------------------
# assemble
# ---------------------------------------------------------------------------
def build():
    ambience = np.zeros((N, 2))
    ambience += ocean_bed()
    ambience += wave_wash()
    ambience += foam_hiss()
    ambience += wind_bed()
    ambience += soft_pad()

    gull_bus = np.zeros((N, 2))
    gull_group(2.9, 3, 1350, -0.30, gain=0.52, dst=gull_bus)
    gull_group(6.6, 2, 1480, 0.45, gain=0.30, dst=gull_bus)
    gull_group(11.9, 3, 1220, -0.45, gain=0.42, dst=gull_bus)
    gull_group(15.9, 2, 1600, 0.55, gain=0.25, dst=gull_bus)
    gull_group(21.4, 3, 1280, 0.10, gain=0.34, dst=gull_bus)
    gull_group(26.3, 2, 1420, -0.35, gain=0.26, dst=gull_bus)
    ambience += with_reverb(gull_bus, wet=0.35)

    bell_bus = np.zeros((N, 2))
    for ts, f0, g, pan in [(0.85, 146.832, 0.38, -0.10), (10.15, 174.614, 0.24, 0.25),
                           (19.55, 130.813, 0.28, -0.25), (28.35, 155.563, 0.22, 0.15)]:
        add_at(bell_bus, bell_strike(f0, gain=g), ts, pan=pan)
    ambience += with_reverb(bell_bus, wet=0.42)

    creak_bus = np.zeros((N, 2))
    for ts, pan, g in [(4.15, 0.35, 0.16), (14.55, -0.45, 0.13), (23.95, 0.25, 0.11)]:
        add_at(creak_bus, wood_creak(RNG.uniform(0.8, 1.2)), ts, pan=pan, gain=g)
    ambience += creak_bus

    # gentle fade in/out
    fi = np.clip(T / 1.0, 0, 1) ** 0.7
    fo = np.clip((DURATION - T) / 2.6, 0, 1) ** 0.8
    ambience *= (fi * fo)[:, None]

    # Soft limit / normalize; final loudness is set during muxing.
    peak = np.max(np.abs(ambience))
    ambience = ambience / max(peak, 1e-9) * 0.72
    rms = np.sqrt(np.mean(ambience ** 2))
    print(f"[audio] peak={20*np.log10(np.max(np.abs(ambience))):.1f} dBFS rms={20*np.log10(rms):.1f} dBFS")
    return ambience


def main():
    out = Path(__file__).resolve().parents[1] / "work" / "video_audio.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    audio = build()
    # short 5 ms fade at both ends to prevent clicks
    nfade = int(0.005 * SR)
    audio[:nfade] *= np.linspace(0, 1, nfade)[:, None]
    audio[-nfade:] *= np.linspace(1, 0, nfade)[:, None]
    wavfile.write(str(out), SR, (np.clip(audio, -1, 1) * 32767).astype(np.int16))
    print("[audio] wrote", out)


if __name__ == "__main__":
    main()
