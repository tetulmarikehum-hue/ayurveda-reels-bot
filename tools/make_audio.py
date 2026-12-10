#!/usr/bin/env python3
"""Synthesises every BGM loop and SFX used by audiomix.py (Python + numpy + ffmpeg only).

    python tools/make_audio.py

Deterministic (fixed seeds).  24 kHz mono.  Output: assets/audio/
"""
import os
import shutil
import subprocess
import sys
import wave

import numpy as np

SR = 24000
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "assets", "audio")
FFMPEG = "/usr/local/bin/ffmpeg" if os.path.exists("/usr/local/bin/ffmpeg") else (shutil.which("ffmpeg") or "ffmpeg")
XFADE = 4.0          # seconds, loop crossfade
BGM_PEAK = 0.55      # keeps real peak (after mp3) <= 0.6
BGM_RMS = 0.15


# ----------------------------------------------------------------- dsp helpers
def fftconv(x, h):
    n = len(x) + len(h) - 1
    N = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(h, N), N)[:n]


def fft_filter(x, hp=None, lp=None, order=4):
    """Zero-phase Butterworth-magnitude filter."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    H = np.ones_like(f)
    with np.errstate(divide="ignore", invalid="ignore"):
        if hp:
            H *= np.nan_to_num(1.0 / np.sqrt(1.0 + (hp / f) ** (2 * order)), nan=0.0, posinf=0.0)
        if lp:
            H *= 1.0 / np.sqrt(1.0 + (f / lp) ** (2 * order))
    H[0] = 0.0 if hp else H[0]
    return np.fft.irfft(np.fft.rfft(x) * H, n)


def smooth(x, sec):
    k = int(sec * SR) | 1
    w = np.hanning(k + 2)[1:-1]
    w /= w.sum()
    return fftconv(x, w)[k // 2:k // 2 + len(x)]


def reverb(x, rt60=2.0, predelay=0.02, damp=4000, seed=1):
    """Return the wet (unit-energy impulse response) signal only."""
    rng = np.random.default_rng(seed)
    n = int(rt60 * 1.1 * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-6.9 * t / rt60)
    ir = fft_filter(ir, lp=damp, order=2)
    ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
    ir /= np.sqrt(np.sum(ir ** 2))
    return fftconv(x, ir)[:len(x)]


def edges(y, a=0.002, b=0.01):
    y = y.copy()
    na, nb = max(1, int(a * SR)), max(1, int(b * SR))
    y[:na] *= np.linspace(0, 1, na)
    y[-nb:] *= np.linspace(1, 0, nb)
    return y


def norm_peak(y, p):
    m = np.max(np.abs(y))
    return y * (p / m) if m > 0 else y


def sweep_bandpass(x, fc, q):
    """Chamberlin state-variable bandpass with per-sample centre frequency (fc <= ~3.5 kHz)."""
    F = 2.0 * np.sin(np.pi * np.minimum(fc, 3500.0) / SR)
    qd = 1.0 / q
    out = np.empty_like(x)
    low = band = 0.0
    xs = x.tolist()
    Fs = F.tolist()
    for i in range(len(xs)):
        low += Fs[i] * band
        high = xs[i] - low - qd * band
        band += Fs[i] * high
        out[i] = band
    return out


def place(buf, y, t, gain=1.0):
    a = int(round(t * SR))
    if a >= len(buf) or a + len(y) <= 0:
        return
    s = max(0, -a)
    e = min(len(y), len(buf) - a)
    buf[a + s:a + e] += y[s:e] * gain


# ------------------------------------------------------------- instrument bits
BELL_PARTIALS = [(0.5, 0.45, 1.0), (1.0, 1.0, 1.0), (1.19, 0.5, 0.8), (1.56, 0.4, 0.7),
                 (2.0, 0.5, 0.6), (2.74, 0.35, 0.45), (3.0, 0.25, 0.4), (4.07, 0.2, 0.3), (5.43, 0.12, 0.2)]


def bell_tone(f, dur=2.5, tau=0.9, partials=BELL_PARTIALS, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for r, a, d in partials:
        fk = f * r
        if fk > 5500:
            continue
        y += a * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t / (tau * d))
    y *= 1 - np.exp(-t / 0.002)
    return edges(y, 0.001, 0.05)


def tanpura_pluck(f, dur=5.5, jivari=1.6, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    kmax = int(min(22, 4200 // f))
    bump = (t / 0.55) * np.exp(1 - t / 0.55)          # jivari: upper partials bloom after the pluck
    for k in range(1, kmax + 1):
        a = 1.0 / k ** 0.75
        tau = 3.4 / (1 + 0.14 * k)
        env = a * np.exp(-t / tau) * (1 + jivari * min(k, 14) / 14.0 * 3.0 * bump)
        fk = f * k * (1 + 0.00015 * k * k)
        y += env * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28))
    y *= 1 - np.exp(-t / 0.004)
    # faint buzz: amplitude-modulated upper partials already do most; add soft noise tail
    return norm_peak(edges(y, 0.001, 0.2), 1.0)


def tabla_low(sa):
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    f = 80 + 70 * np.exp(-t / 0.05)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.11) * (1 - np.exp(-t / 0.002))
    return edges(y, 0.001, 0.03)


def tabla_tin(f):
    n = int(0.2 * SR)
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.02)) \
        * np.exp(-t / 0.05) * (1 - np.exp(-t / 0.0015))
    return edges(y, 0.001, 0.03)


def shaker(rng):
    n = int(0.06 * SR)
    y = fft_filter(rng.standard_normal(n), hp=2500, lp=5500, order=2) * np.hanning(n) ** 2
    return y


# ------------------------------------------------------------------ BGM config
BHUPALI = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3]
YAMAN = [1, 9 / 8, 5 / 4, 45 / 32, 3 / 2, 5 / 3, 15 / 8]

CFG = {
    "calm": dict(seed=11, sa=146.83, scale=BHUPALI, rest_deg=(0, 2, 3), bpm=54, pluck_gap=1.9, target=66,
                 durs=[1, 1, 2, 1.5, 2], phrase=(4, 7), rest=(3.5, 6.5), center=7, lo=3, lead=0.8, pad=0.0,
                 perc=None, bell_gap=13, bell_gain=0.35, rt60=2.4, wet=0.55, drone=1.0),
    "warm": dict(seed=22, sa=164.81, scale=YAMAN, rest_deg=(0, 2, 4), bpm=72, pluck_gap=1.5, target=68,
                 durs=[1, 1, 1.5, 2, 0.5], phrase=(5, 8), rest=(2.0, 4.0), center=9, lo=4, lead=0.8, pad=0.35,
                 perc="soft", bell_gap=15, bell_gain=0.3, rt60=2.0, wet=0.5, drone=1.0),
    "bright": dict(seed=33, sa=174.61, scale=BHUPALI, rest_deg=(0, 2, 3), bpm=96, pluck_gap=1.25, target=65,
                   durs=[0.5, 0.5, 1, 0.5, 1.5, 0.75], phrase=(6, 10), rest=(1.2, 2.6), center=7, lo=3, lead=0.75,
                   pad=0.0, perc="tabla", bell_gap=18, bell_gain=0.22, rt60=1.4, wet=0.4, drone=0.8),
    "mystic": dict(seed=44, sa=138.59, scale=YAMAN, rest_deg=(0, 4), bpm=48, pluck_gap=2.1, target=70,
                   durs=[1.5, 2, 1, 3, 2], phrase=(3, 6), rest=(4.0, 7.0), center=8, lo=2, lead=0.65, pad=1.0,
                   perc=None, bell_gap=10, bell_gain=0.5, rt60=4.2, wet=0.85, drone=1.0),
}


def make_drone(cfg, n, rng):
    sa = cfg["sa"]
    cycle = [0.75, 1.0, 1.0, 0.5]          # Pa(low) - Sa - Sa - Sa(low)
    cache = {}
    buf = np.zeros(n)
    t, i = 0.0, 0
    while t < n / SR:
        r = cycle[i % 4]
        key = (r, i % 2)
        if key not in cache:
            cache[key] = tanpura_pluck(sa * r, seed=int(r * 100) + 7 * (i % 2))
        amp = (0.8 if r < 1 else 1.0) * rng.uniform(0.85, 1.0)
        place(buf, cache[key], t, amp)
        t += cfg["pluck_gap"] * rng.uniform(0.97, 1.03) * (1.25 if i % 4 == 3 else 1.0)
        i += 1
    return buf


def make_lead(cfg, n, t0, t1, rng):
    scale, sa = cfg["scale"], cfg["sa"]
    ladder = [r * o for o in (1, 2) for r in scale] + [4.0]
    ns = len(scale)
    beat = 60.0 / cfg["bpm"]
    freq = np.zeros(n)
    gate = np.zeros(n)
    idx = cfg["center"]
    first = True
    t = t0
    gapn = int(0.05 * SR)
    while t < t1 - 3:
        for j in range(int(rng.integers(*cfg["phrase"]))):
            up = np.clip(0.5 + 0.12 * (cfg["center"] - idx), 0.2, 0.8)
            step = int(rng.choice([1, 2], p=[0.75, 0.25])) * (1 if rng.random() < up else -1)
            idx = int(np.clip(idx + step, cfg["lo"], len(ladder) - 2))
            d = float(rng.choice(cfg["durs"])) * beat
            if t + d > t1:
                break
            a, b = int(t * SR), int((t + d) * SR)
            f = sa * ladder[idx]
            if first:
                freq[:] = f
                first = False
            freq[a:] = f
            gate[a:b - (gapn if d > 0.4 else 0)] = rng.uniform(0.75, 1.0)
            t += d
        # resolving long note on a rest-degree
        cands = [k for k in range(cfg["lo"], len(ladder) - 1) if (k % ns) in cfg["rest_deg"]]
        idx = min(cands, key=lambda k: abs(k - idx))
        d = float(rng.choice([3, 4])) * beat
        if t + d <= t1:
            a, b = int(t * SR), int((t + d) * SR)
            f = sa * ladder[idx]
            if first:
                freq[:] = f
                first = False
            freq[a:] = f
            gate[a:b - gapn] = 0.9
            t += d
        t += rng.uniform(*cfg["rest"])
    if first:
        return np.zeros(n)
    fs = smooth(freq, 0.07)
    amp = smooth(gate, 0.14)
    vib_env = smooth(gate, 0.6)
    tt = np.arange(n) / SR
    fi = fs * (1 + 0.004 * vib_env * np.sin(2 * np.pi * 5.3 * tt) + 0.0008 * np.sin(2 * np.pi * 0.7 * tt))
    ph = 2 * np.pi * np.cumsum(fi) / SR
    y = np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.09 * np.sin(3 * ph)
    breath = fft_filter(rng.standard_normal(n), hp=1200, lp=4500, order=2)
    breath *= 0.9 / (np.std(breath) + 1e-9)
    y = (y + 0.05 * breath * (0.4 + fs / 600.0)) * amp
    return fft_filter(y, lp=4800, order=3)


def make_pad(cfg, n, rng):
    sa = cfg["sa"]
    tt = np.arange(n) / SR
    y = np.zeros(n)
    for r in (1.0, 1.5, 2.0, 3.0):
        for det in (-0.0018, 0.0018):
            f = sa * r * (1 + det)
            lfo = 0.5 + 0.5 * np.sin(2 * np.pi * tt / rng.uniform(14, 23) + rng.uniform(0, 6.28))
            y += (np.sin(2 * np.pi * f * tt + rng.uniform(0, 6.28)) + 0.25 * np.sin(4 * np.pi * f * tt)) \
                * (0.25 + lfo) * (0.7 if r >= 3 else 1.0)
    return fft_filter(y, lp=1800, order=2)


def make_perc(cfg, n, rng, beat_n):
    buf = np.zeros(n)
    kind = cfg["perc"]
    sa = cfg["sa"]
    if kind is None:
        return buf
    low, tin = tabla_low(sa), tabla_tin(sa * 2)
    nbeats = n // beat_n + 1
    if kind == "soft":
        acc = [1.0, 0.4, 0.7, 0.4]
        for b in range(nbeats):
            place(buf, low, b * beat_n / SR, 0.5 * acc[b % 4])
            if b % 4 in (1, 3):
                place(buf, tin, (b + 0.5) * beat_n / SR, 0.06)
    else:
        sh = shaker(rng)
        # bar of 8 eighths: dha . tin . na . dhin .
        pat = [(1, 1, 0.5), (0, 0, 0), (0, 1, 0.3), (0, 0, 0), (0, 1, 0.22), (0, 0, 0), (1, 1, 0.4), (0, 0, 0)]
        for e in range(nbeats * 2):
            tm = e * beat_n / 2 / SR
            l, ti, g = pat[e % 8]
            if l:
                place(buf, low, tm, 0.5)
            if ti:
                place(buf, tin, tm, g * 0.9)
            place(buf, sh, tm, 0.16 if e % 2 == 0 else 0.1)
    return buf


def make_bgm(name):
    cfg = CFG[name]
    rng = np.random.default_rng(cfg["seed"])
    beat_n = int(round(60.0 / cfg["bpm"] * SR))
    L = int(round(cfg["target"] * SR / beat_n)) * beat_n
    X = int(XFADE * SR)
    n = L + X
    drone = make_drone(cfg, n, rng) * cfg["drone"]
    lead = make_lead(cfg, n, XFADE + 1.0, L / SR - 0.5, rng)
    pad = make_pad(cfg, n, rng) * cfg["pad"] if cfg["pad"] else np.zeros(n)
    perc = make_perc(cfg, n, rng, beat_n)
    bells = np.zeros(n)
    t = rng.uniform(4, 8)
    while t < n / SR - 3:
        f = cfg["sa"] * rng.choice([4.0, 4.0, 6.0, 8 * 0.75 * 1.0])
        place(bells, bell_tone(f, 2.5, 0.9, seed=int(t)), t, rng.uniform(0.7, 1.0))
        t += cfg["bell_gap"] * rng.uniform(0.8, 1.25)

    d, ld, pd_, pc, bl = drone * 1.0, lead * 0.9, pad * 0.45, perc * 0.35, bells * cfg["bell_gain"] * 0.6
    dry = d + ld + pd_ + pc + bl
    wet_in = 0.5 * d + ld + 1.0 * pd_ + bl + 0.3 * pc
    wet = reverb(wet_in, rt60=cfg["rt60"], seed=cfg["seed"])
    mix = dry + cfg["wet"] * wet
    mix = fft_filter(mix, hp=60, lp=6000, order=4)

    # seamless loop: crossfade tail (L..L+X) into head (0..X), equal power
    u = np.arange(X) / X
    loop = mix[:L].copy()
    loop[:X] = mix[:X] * np.sin(0.5 * np.pi * u) + mix[L:L + X] * np.cos(0.5 * np.pi * u)
    loop -= loop.mean()
    rms = np.sqrt(np.mean(loop ** 2))
    g = min(BGM_RMS / rms, BGM_PEAK / np.max(np.abs(loop)))
    return (loop * g).astype(np.float32)


# ------------------------------------------------------------------------- SFX
def sfx_whoosh():
    rng = np.random.default_rng(101)
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    fc = 350 * (3300 / 350) ** (t / 0.5)
    y = sweep_bandpass(rng.standard_normal(n), fc, 1.4)
    env = np.sin(np.pi * np.clip(t / 0.5, 0, 1) ** 0.7) ** 2
    return edges(norm_peak(y * env, 0.8), 0.005, 0.02)


def sfx_rise():
    rng = np.random.default_rng(102)
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    f = 400 * (2600 / 400) ** (t / 1.0)
    y = np.zeros(n)
    for r, a in ((1, 1.0), (1.5, 0.6), (2.0, 0.5), (3.0, 0.25)):
        y += a * np.sin(2 * np.pi * np.cumsum(f * r) / SR + r)
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * (6 + 14 * t) * t)
    nz = sweep_bandpass(rng.standard_normal(n), f * 1.2, 2.0)
    nz *= np.std(y) / (np.std(nz) + 1e-9)
    y = (y + 0.35 * nz) * trem * (t / 1.0) ** 2
    return edges(norm_peak(y, 0.8), 0.005, 0.04)


def sfx_pop():
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    f = 300 + 700 * (1 - np.exp(-t / 0.015))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.03)
    return edges(norm_peak(y, 0.8), 0.0015, 0.02)


def sfx_tick():
    rng = np.random.default_rng(103)
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    nz = fft_filter(rng.standard_normal(n), hp=1500, lp=6000, order=2) * np.exp(-t / 0.004)
    y = np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.008) + 0.5 * nz / (np.std(nz) + 1e-9) * 0.4 * np.exp(-t / 0.004)
    return edges(norm_peak(y, 0.8), 0.0005, 0.008)


def sfx_ding():
    y = bell_tone(1046.5, 1.2, 0.35, partials=[(1, 1, 1), (2.0, 0.35, 0.6), (2.76, 0.25, 0.35), (4.1, 0.12, 0.2)], seed=3)
    return edges(norm_peak(y, 0.8), 0.001, 0.06)


def sfx_bell():
    y = bell_tone(392.0, 2.5, 1.1, seed=5)
    rng = np.random.default_rng(104)
    n = int(0.01 * SR)
    y[:n] += 0.4 * rng.standard_normal(n) * np.hanning(2 * n)[n:] * np.max(np.abs(y))
    return edges(norm_peak(y, 0.8), 0.001, 0.15)


def sfx_sparkle():
    n = int(0.8 * SR)
    buf = np.zeros(n)
    ratios = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2]
    for i, r in enumerate(ratios):
        tone = bell_tone(784 * r, 0.5, 0.11, partials=[(1, 1, 1), (2.0, 0.3, 0.6), (3.0, 0.12, 0.4)], seed=i)
        place(buf, tone, i * 0.085, 0.6 + 0.08 * i)
    return edges(norm_peak(buf, 0.8), 0.001, 0.1)


def sfx_thump():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    f = 55 + 85 * np.exp(-t / 0.04)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09) * (1 - np.exp(-t / 0.002))
    y += 0.15 * np.sin(2 * np.pi * 220 * t) * np.exp(-t / 0.01)
    return edges(norm_peak(y, 0.8), 0.001, 0.05)


def sfx_swipe():
    rng = np.random.default_rng(105)
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    fc = 700 * (3400 / 700) ** (t / 0.3)
    y = sweep_bandpass(rng.standard_normal(n), fc, 2.0)
    env = np.hanning(n) ** 1.3
    return edges(norm_peak(y * env, 0.8), 0.004, 0.02)


def sfx_chime():
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    f0 = 528.0
    y = np.zeros(n)
    for r, a, beat in ((1.0, 1.0, 1.7), (2.71, 0.45, 2.3), (5.1, 0.15, 3.1)):
        for sgn in (-1, 1):
            f = f0 * r + sgn * beat / 2
            y += a * 0.5 * np.sin(2 * np.pi * f * t) * np.exp(-t / (0.75 / (0.6 + 0.4 * r)))
    y *= (1 - np.exp(-t / 0.012))
    return edges(norm_peak(y, 0.8), 0.003, 0.15)


SFX = dict(whoosh=sfx_whoosh, rise=sfx_rise, pop=sfx_pop, tick=sfx_tick, ding=sfx_ding, bell=sfx_bell,
           sparkle=sfx_sparkle, thump=sfx_thump, swipe=sfx_swipe, chime=sfx_chime)


def write_wav(path, y):
    pcm = (np.clip(y, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def encode(path_noext, y):
    """mp3 via libmp3lame 96k; fall back to ogg, then wav."""
    raw = y.astype("<f4").tobytes()
    for ext, args in (("mp3", ["-c:a", "libmp3lame", "-b:a", "96k"]), ("ogg", ["-c:a", "libvorbis", "-b:a", "96k"])):
        p = f"{path_noext}.{ext}"
        try:
            r = subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1",
                                "-i", "-"] + args + [p], input=raw, capture_output=True, timeout=300)
            if r.returncode == 0 and os.path.getsize(p) > 1000:
                return p
        except Exception:
            pass
    p = path_noext + ".wav"
    write_wav(p, y)
    return p


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in SFX.items():
        write_wav(os.path.join(OUT, f"sfx_{name}.wav"), fn())
        print("sfx", name)
    for name in CFG:
        y = make_bgm(name)
        for ext in ("mp3", "ogg", "wav"):      # drop stale formats
            try:
                os.remove(os.path.join(OUT, f"bgm_{name}.{ext}"))
            except OSError:
                pass
        p = encode(os.path.join(OUT, f"bgm_{name}"), y)
        print("bgm", name, round(len(y) / SR, 2), "s ->", os.path.basename(p), os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
