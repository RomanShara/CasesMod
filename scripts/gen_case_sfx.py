# -*- coding: utf-8 -*-
"""Процедурный синтез звуков рулетки Cases Roulette 2.0.

Свой DSP на чистом Python, без внешних библиотек: осцилляторы с интегрированием
фазы, биквады и их развёртки, огибающие, металлические резонансы, FM-колокола,
формантный рёв, реверберация Шрёдера.

Каждый звук рендерится в трёх вариантах, варианты сравниваются по метрикам
(пик, RMS, DC, клиппинг, края, спектральный центроид, полосы), лучший уходит в
мод, все варианты: в коллекцию предпрослушивания art/sfx/preview.

Запуск: python scripts/gen_case_sfx.py
"""

import json
import math
import os
import random
import struct
import wave

TAU = 2.0 * math.pi
SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_MOD = os.path.join(ROOT, "src", "CasesMod-2.0", "ModFiles", "Sounds")
OUT_PREV = os.path.join(ROOT, "art", "sfx", "preview")


def sec(x):
    return max(1, int(round(x * SR)))


# --------------------------------------------------------------- генераторы

def osc_sine(freq, dur, amp=1.0, phase=0.0):
    n = sec(dur)
    out = [0.0] * n
    ph = phase
    for i in range(n):
        f = freq(i / SR) if callable(freq) else freq
        out[i] = math.sin(ph) * amp
        ph += TAU * f / SR
    return out


def osc_saw(freq, dur, harm=8, amp=1.0):
    """Пилообразный через аддитивный ряд: без алиасинга на слух."""
    n = sec(dur)
    out = [0.0] * n
    phs = [0.0] * harm
    k2 = 2.0 / math.pi
    for i in range(n):
        f = freq(i / SR) if callable(freq) else freq
        s = 0.0
        for k in range(1, harm + 1):
            s += math.sin(phs[k - 1]) / k
            phs[k - 1] += TAU * f * k / SR
        out[i] = s * k2 * amp
    return out


def osc_square(freq, dur, harm=9, amp=1.0):
    n = sec(dur)
    out = [0.0] * n
    phs = [0.0] * harm
    k2 = 4.0 / math.pi
    for i in range(n):
        f = freq(i / SR) if callable(freq) else freq
        s = 0.0
        for k in range(1, harm + 1, 2):
            s += math.sin(phs[k - 1]) / k
            phs[k - 1] += TAU * f * k / SR
        out[i] = s * k2 * amp
    return out


def noise(dur, rng, amp=1.0):
    return [rng.uniform(-1.0, 1.0) * amp for _ in range(sec(dur))]


# ------------------------------------------------------------------ фильтры

def bq(kind, f0, q):
    f0 = min(f0, SR * 0.45)
    w0 = TAU * f0 / SR
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / (2.0 * q)
    if kind == "lp":
        b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2
    elif kind == "hp":
        b0, b1, b2 = (1 + cw) / 2, -(1 + cw), (1 + cw) / 2
    else:
        b0, b1, b2 = alpha, 0.0, -alpha
    a0, a1, a2 = 1 + alpha, -2 * cw, 1 - alpha
    return b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0


def biquad(x, kind, f0, q=0.707):
    b0, b1, b2, a1, a2 = bq(kind, f0, q)
    y = [0.0] * len(x)
    x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1 = x1, v
        y2, y1 = y1, o
        y[i] = o
    return y


def biquad_sweep(x, kind, f_from, f_to, q=0.707, block=64):
    """Развёртка среза: коэффициенты пересчитываются блоками, а не на каждый сэмпл."""
    n = len(x)
    y = [0.0] * n
    x1 = x2 = y1 = y2 = 0.0
    for s in range(0, n, block):
        e = min(n, s + block)
        k = s / max(1, n - 1)
        f0 = f_from * (f_to / f_from) ** k
        b0, b1, b2, a1, a2 = bq(kind, f0, q)
        for i in range(s, e):
            v = x[i]
            o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            x2, x1 = x1, v
            y2, y1 = y1, o
            y[i] = o
    return y


# ------------------------------------------------------------------ огибающие

def env_exp(n, attack=0.002, tau=0.1):
    out = [0.0] * n
    a = max(1, int(attack * SR))
    for i in range(n):
        out[i] = (i / a) if i < a else math.exp(-((i - a) / SR) / tau)
    return out


def env_ar(n, attack=0.005, release=0.2):
    out = [0.0] * n
    a = max(1, int(attack * SR))
    for i in range(n):
        if i < a:
            out[i] = i / a
        else:
            t = (i - a) / SR
            out[i] = math.exp(-t / release)
    return out


def env_ramp(n, points):
    """Кусочная линейная огибающая: points = [(t_sec, value), ...]."""
    out = [0.0] * n
    for i in range(n):
        t = i / SR
        val = points[-1][1]
        for k in range(len(points) - 1):
            t0, v0 = points[k]
            t1, v1 = points[k + 1]
            if t <= t0:
                val = v0
                break
            if t <= t1:
                val = v0 + (v1 - v0) * (t - t0) / max(1e-6, t1 - t0)
                break
        out[i] = val
    return out


# ------------------------------------------------------------------- микширование

def mul(a, b):
    return [x * y for x, y in zip(a, b)]


def gain(a, g):
    return [x * g for x in a]


def place(dst, src, at=0.0, g=1.0):
    i0 = int(at * SR)
    n = len(dst)
    for i, v in enumerate(src):
        j = i0 + i
        if j >= n:
            break
        if j >= 0:
            dst[j] += v * g


def sum_all(layers, dur):
    out = [0.0] * sec(dur)
    for sig, at, g in layers:
        place(out, sig, at, g)
    return out


# ------------------------------------------------------------------- обработка

def tanh_drive(x, drive):
    k = math.tanh(drive)
    return [math.tanh(drive * v) / k for v in x]


def dc_block(x):
    y = [0.0] * len(x)
    x1 = y1 = 0.0
    for i, v in enumerate(x):
        y1 = v - x1 + 0.9985 * y1
        x1 = v
        y[i] = y1
    return y


def fade(x, fin=0.002, fout=0.008):
    n = len(x)
    a = max(1, int(fin * SR))
    b = max(1, int(fout * SR))
    for i in range(min(a, n)):
        x[i] *= 0.5 - 0.5 * math.cos(math.pi * i / a)
    for i in range(min(b, n)):
        x[n - 1 - i] *= 0.5 - 0.5 * math.cos(math.pi * i / b)
    return x


def trim_tail(x, floor_db=-58.0):
    """Отрезает хвост, который уже не слышно: длина файла = слышимая длина."""
    thr = 10.0 ** (floor_db / 20.0)
    n = len(x)
    last = 0
    for i in range(n - 1, -1, -1):
        if abs(x[i]) > thr:
            last = i
            break
    return x[:min(n, last + 1)]


def normalize(x, peak_dbfs):
    peak = max(abs(v) for v in x) or 1.0
    target = 10.0 ** (peak_dbfs / 20.0)
    k = target / peak
    return [v * k for v in x]


def comb(x, delay_ms, fb, damp=0.3):
    d = max(1, int(delay_ms * SR / 1000.0))
    y = [0.0] * len(x)
    buf = [0.0] * d
    idx = 0
    lp = 0.0
    for i, v in enumerate(x):
        o = buf[idx]
        lp = o * (1 - damp) + lp * damp
        buf[idx] = v + lp * fb
        idx = (idx + 1) % d
        y[i] = o
    return y


def allpass(x, delay_ms, g=0.5):
    d = max(1, int(delay_ms * SR / 1000.0))
    y = [0.0] * len(x)
    buf = [0.0] * d
    idx = 0
    for i, v in enumerate(x):
        bo = buf[idx]
        w = v + bo * g
        y[i] = bo - w * g
        buf[idx] = w
        idx = (idx + 1) % d
        y[i] = y[i]
    return y


def reverb(x, wet=0.25, room=0.75, damp=0.35, predelay=0.012, tail=1.0):
    n = len(x)
    total = n + sec(tail)
    src = x + [0.0] * sec(tail)
    acc = [0.0] * total
    for dm, fb in ((29.7, 0.79), (37.1, 0.76), (41.1, 0.73), (43.7, 0.70)):
        c = comb(src, dm * room * 2.0, fb * room, damp)
        for i, v in enumerate(c):
            acc[i] += v * 0.25
    acc = allpass(acc, 5.0, 0.7)
    acc = allpass(acc, 1.7, 0.7)
    p = sec(predelay)
    out = [0.0] * total
    for i in range(total):
        v = x[i] if i < n else 0.0
        j = i - p
        if j >= 0:
            v += acc[j] * wet
        out[i] = v
    return out


# ------------------------------------------------------------- инструменты

def metal(dur, partials, taus, gains, rng, jitter=0.012, attack=0.0008):
    n = sec(dur)
    out = [0.0] * n
    for f, tau, g in zip(partials, taus, gains):
        f = f * (1.0 + rng.uniform(-jitter, jitter))
        e = env_exp(n, attack, tau)
        ph = 0.0
        w = TAU * f / SR
        for i in range(n):
            out[i] += math.sin(ph) * e[i] * g
            ph += w
    return out


def click(rng, dur=0.014, hp=2600.0, q=1.1, tau=0.006, amp=1.0):
    n = sec(dur)
    body = biquad(noise(dur, rng), "hp", hp, q)
    shaped = mul(body, env_exp(n, 0.0004, tau))
    return [v * amp for v in shaped]


def bell(freq, dur, index=2.5, ratio=2.01, tau=0.5, attack=0.003):
    n = sec(dur)
    out = [0.0] * n
    pc = pm = 0.0
    a = max(1, int(attack * SR))
    for i in range(n):
        t = i / SR
        idx = index * math.exp(-t / 0.18)
        s = math.sin(pc + idx * math.sin(pm))
        e = (i / a) if i < a else math.exp(-(t - attack) / tau)
        out[i] = s * e
        pc += TAU * freq / SR
        pm += TAU * freq * ratio / SR
    return out


def thump(dur, f_from, f_to, tau, rng, drive=1.0):
    n = sec(dur)
    out = [0.0] * n
    ph = 0.0
    for i in range(n):
        k = i / max(1, n - 1)
        f = f_from * (f_to / f_from) ** (k ** 0.6)
        out[i] = math.sin(ph)
        ph += TAU * f / SR
    out = mul(out, env_exp(n, 0.0015, tau))
    if drive > 1.0:
        out = tanh_drive(out, drive)
    return out


# ------------------------------------------------------------------- звуки

def s_tick(rng):
    dur = 0.082 + rng.uniform(-0.008, 0.01)
    n = sec(dur)
    trans = mul(biquad(noise(0.006, rng), "hp", 1700 + rng.uniform(-200, 250), 0.9),
                env_exp(sec(0.006), 0.0003, 0.0026))
    body = mul(biquad(noise(0.032, rng), "bp", 1150 + rng.uniform(-100, 130), 0.85),
               env_exp(sec(0.032), 0.0006, 0.013))
    body2 = mul(biquad(noise(0.026, rng), "bp", 2400, 1.4),
                env_exp(sec(0.026), 0.0005, 0.008))
    ring = metal(0.06, [1780, 2620], [0.022, 0.015], [0.18, 0.10], rng)
    low = mul(thump(0.05, 168, 122, 0.017, rng), env_exp(n, 0.001, 0.017))
    out = sum_all([(trans, 0, 0.30), (body, 0.0004, 0.70), (body2, 0.0004, 0.18),
                   (ring, 0, 0.35), (low, 0, 0.24)], dur)
    return biquad(out, "lp", 5200, 0.7)


def s_start(rng):
    dur = 0.60 + rng.uniform(-0.04, 0.06)
    hit = metal(0.42, [294, 441, 662, 991, 1324], [0.17, 0.13, 0.10, 0.07, 0.05],
                [0.30, 0.24, 0.18, 0.11, 0.06], rng, attack=0.0026)
    thud = thump(0.30, 195, 62, 0.085, rng, 1.6)
    trans = mul(biquad(noise(0.012, rng), "bp", 1100, 0.8), env_exp(sec(0.012), 0.0004, 0.004))
    scrape = mul(biquad(noise(0.09, rng), "bp", 820 + rng.uniform(-70, 110), 2.2),
                 env_ar(sec(0.09), 0.004, 0.030))
    r1 = click(rng, 0.02, 1700, 1.1, 0.008, 0.5)
    r2 = click(rng, 0.018, 1500, 1.1, 0.007, 0.4)
    layers = [(hit, 0, 0.50), (thud, 0, 0.62), (trans, 0, 0.22), (scrape, 0.004, 0.14),
              (r1, 0.075, 0.26), (r2, 0.115, 0.20)]
    out = sum_all(layers, dur)
    out = biquad(out, "lp", 6000, 0.7)
    return reverb(out, wet=0.16 + rng.uniform(-0.02, 0.03), room=0.6, damp=0.45, tail=0.28)


def s_stop(rng):
    dur = 0.80 + rng.uniform(-0.05, 0.08)
    imp = metal(0.65, [262, 393, 622, 934, 1347, 1861],
                [0.40, 0.32, 0.24, 0.17, 0.12, 0.08],
                [0.32, 0.26, 0.20, 0.15, 0.11, 0.07], rng, attack=0.003)
    trans = mul(biquad(noise(0.01, rng), "hp", 1500, 0.9), env_exp(sec(0.01), 0.0003, 0.0035))
    thud = thump(0.42, 150, 54, 0.16, rng, 1.8)
    s1 = click(rng, 0.02, 2200, 1.1, 0.007, 0.35)
    s2 = click(rng, 0.018, 2000, 1.1, 0.006, 0.26)
    layers = [(imp, 0, 0.72), (trans, 0, 0.40), (thud, 0, 0.32),
              (s1, 0.16 + rng.uniform(-0.02, 0.02), 0.20),
              (s2, 0.235 + rng.uniform(-0.02, 0.02), 0.14)]
    out = sum_all(layers, dur)
    out = biquad(out, "lp", 6200, 0.7)
    return reverb(out, wet=0.20 + rng.uniform(-0.02, 0.03), room=0.65, damp=0.42, tail=0.35)


def s_win(rng):
    dur = 1.75 + rng.uniform(-0.08, 0.12)
    notes = [523.25, 659.25, 783.99, 1174.66, 987.77]
    layers = []
    for i, f in enumerate(notes):
        b = bell(f * (1 + rng.uniform(-0.002, 0.002)), dur - i * 0.045,
                 index=2.2 + rng.uniform(-0.2, 0.3), ratio=2.01, tau=0.55, attack=0.004)
        layers.append((b, 0.045 * i, 0.40 - 0.03 * i))
    body = mul(osc_sine(130.81, dur), env_exp(sec(dur), 0.01, 0.55))
    layers.append((body, 0, 0.26))
    spark = mul(biquad(noise(0.45, rng), "hp", 6800, 0.8), env_exp(sec(0.45), 0.002, 0.14))
    layers.append((spark, 0.01, 0.03))
    for k in range(6):
        f = rng.uniform(2400, 4800)
        p = metal(0.14, [f, f * 1.52], [0.09, 0.06], [0.10, 0.06], rng, 0.004)
        layers.append((p, rng.uniform(0.03, 0.7), 0.24))
    out = sum_all(layers, dur)
    return reverb(out, wet=0.28 + rng.uniform(-0.03, 0.04), room=0.7, damp=0.4,
                  predelay=0.015, tail=0.5)


def s_zombie(rng):
    dur = 2.4 + rng.uniform(-0.15, 0.25)
    n = sec(dur)

    def siren_f(t):
        k = min(1.0, t / (dur * 0.82))
        return 118.0 * (1.0 + 2.35 * k) * (1.0 + 0.028 * math.sin(TAU * 5.2 * t))

    saw1 = osc_saw(siren_f, dur, harm=7)
    saw2 = osc_saw(lambda t: siren_f(t) * 1.013, dur, harm=7)
    sire = [a + b for a, b in zip(saw1, saw2)]
    sire = biquad_sweep(sire, "lp", 520.0, 3300.0, q=2.6)
    sire = tanh_drive(sire, 2.2)
    sire = mul(sire, env_ramp(n, [(0, 0.0), (0.25, 0.55), (dur * 0.75, 1.0), (dur, 0.0)]))

    grind = noise(dur, rng)
    grind = biquad(grind, "bp", 480, 1.4)
    grind = biquad(grind, "lp", 2400, 0.7)
    gate = [0.5 + 0.5 * math.sin(TAU * 33.0 * i / SR) for i in range(n)]
    grind = mul(mul(grind, gate), env_ramp(n, [(0, 0.0), (0.3, 0.5), (dur * 0.8, 0.7), (dur, 0.0)]))

    swell = biquad(noise(0.7, rng), "bp", 900, 1.2)
    swell = mul(swell, env_ramp(sec(0.7), [(0, 0.0), (0.62, 1.0), (0.7, 0.0)]))

    clang = metal(0.8, [428, 641, 967, 1433], [0.35, 0.28, 0.2, 0.14],
                  [0.22, 0.18, 0.13, 0.09], rng)
    clang = tanh_drive(clang, 1.8)

    sub = mul(osc_sine(56.0, dur), env_exp(n, 0.02, 0.85))

    layers = [(sire, 0, 0.42), (grind, 0, 0.20), (swell, 0, 0.16),
              (clang, 0.34, 0.30), (clang, 1.28, 0.20), (sub, 0, 0.26)]
    out = sum_all(layers, dur)
    return reverb(out, wet=0.32 + rng.uniform(-0.03, 0.05), room=0.78, damp=0.45,
                  predelay=0.02, tail=0.7)


def s_horde(rng):
    dur = 3.0 + rng.uniform(-0.15, 0.2)
    n = sec(dur)
    layers = []

    sub = osc_sine(lambda t: 46.0 + 6.0 * math.sin(TAU * 0.35 * t), dur)
    sub = tanh_drive(mul(sub, env_ramp(n, [(0, 0.0), (0.3, 1.0), (dur * 0.7, 0.8), (dur, 0.0)])), 1.4)
    layers.append((sub, 0, 0.10))

    mid_sub = osc_sine(92.0, dur)
    mid_sub = tanh_drive(mul(mid_sub, env_ramp(n, [(0, 0.0), (0.3, 1.0), (dur * 0.7, 0.8), (dur, 0.0)])), 1.2)
    layers.append((mid_sub, 0, 0.12))

    for v in range(4):
        f0 = rng.uniform(58, 92)
        rate = rng.uniform(2.8, 8.0)
        ph = rng.uniform(0, TAU)

        def growl_f(t, f0=f0, rate=rate, ph=ph):
            j = 1.0 + 0.06 * math.sin(TAU * rate * t + ph) + 0.02 * math.sin(TAU * 13.7 * t)
            return f0 * j

        g = osc_saw(growl_f, dur, harm=6)
        g = biquad(g, "bp", rng.uniform(320, 460), 1.6)
        g = biquad(g, "bp", rng.uniform(780, 1050), 2.2)
        g = tanh_drive(g, 2.4)
        mod = [0.5 + 0.5 * math.sin(TAU * rate * i / SR + ph) for i in range(n)]
        g = mul(g, mod)
        g = mul(g, env_ramp(n, [(0, 0.0), (0.25 + 0.1 * v, 1.0), (dur * 0.75, 0.85), (dur, 0.0)]))
        layers.append((g, 0, 0.21))

    crowd = noise(dur, rng)
    crowd = biquad(crowd, "bp", 700, 0.9)
    crowd = biquad(crowd, "lp", 2600, 0.7)
    cm = [0.55 + 0.45 * math.sin(TAU * (0.7 + 0.4 * math.sin(TAU * 0.13 * i / SR)) * i / SR) for i in range(n)]
    crowd = mul(mul(crowd, cm), env_ramp(n, [(0, 0.0), (0.4, 1.0), (dur * 0.8, 0.9), (dur, 0.0)]))
    layers.append((crowd, 0, 0.30))

    for at in (0.55, 1.35, 2.15):
        f = rng.uniform(300, 520)
        sh = osc_saw(lambda t, f=f: f * (1.0 + 0.10 * math.sin(TAU * 11.0 * t)), 0.42, harm=6)
        sh = biquad(sh, "bp", 1300, 1.8)
        sh = mul(sh, env_ramp(sec(0.42), [(0, 0.0), (0.08, 1.0), (0.42, 0.0)]))
        layers.append((sh, at + rng.uniform(-0.05, 0.05), 0.11))

    boom = thump(0.6, 78, 40, 0.32, rng, 1.5)
    layers.append((boom, 0, 0.22))

    out = sum_all(layers, dur)
    return reverb(out, wet=0.28 + rng.uniform(-0.03, 0.04), room=0.8, damp=0.5,
                  predelay=0.025, tail=0.7)


SOUNDS = [
    ("tick", s_tick, {"peak": -8.0, "dur": (0.05, 0.115), "centroid": (1600.0, 3000.0)}),
    ("spin_start", s_start, {"peak": -1.8, "dur": (0.45, 0.95), "centroid": (800.0, 2200.0)}),
    ("spin_stop", s_stop, {"peak": -1.6, "dur": (0.55, 1.15), "centroid": (700.0, 1900.0)}),
    ("win", s_win, {"peak": -1.5, "dur": (1.4, 2.3), "centroid": (1100.0, 2700.0)}),
    ("zombie_jackpot", s_zombie, {"peak": -1.5, "dur": (1.8, 3.2), "centroid": (350.0, 2400.0)}),
    ("horde_jackpot", s_horde, {"peak": -1.5, "dur": (2.4, 4.0), "centroid": (350.0, 1200.0)}),
]


# ------------------------------------------------------------------ анализ

def _fft(a):
    n = len(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    ln = 2
    while ln <= n:
        ang = -TAU / ln
        wl = [complex(math.cos(ang * k), math.sin(ang * k)) for k in range(ln // 2)]
        for i in range(0, n, ln):
            for k in range(ln // 2):
                u = a[i + k]
                v = a[i + k + ln // 2] * wl[k]
                a[i + k] = u + v
                a[i + k + ln // 2] = u - v
        ln <<= 1
    return a


def spectrum(x, size=8192):
    n = len(x)
    if n <= size:
        seg = x + [0.0] * (size - n)
    else:
        # окно вокруг самого громкого места
        idx = max(range(n), key=lambda i: abs(x[i]))
        s = max(0, min(n - size, idx - size // 2))
        seg = x[s:s + size]
    w = [0.5 - 0.5 * math.cos(TAU * i / (size - 1)) for i in range(size)]
    buf = [complex(seg[i] * w[i], 0.0) for i in range(size)]
    sp = _fft(buf)
    mag = [abs(sp[i]) for i in range(size // 2)]
    freqs = [i * SR / size for i in range(size // 2)]
    return freqs, mag


def analyze(x, sr=SR):
    n = len(x)
    peak = max(abs(v) for v in x)
    rms = math.sqrt(sum(v * v for v in x) / n)
    dc = sum(x) / n
    clipped = sum(1 for v in x if abs(v) >= 0.999)
    freqs, mag = spectrum(x)
    tot = sum(mag) or 1.0
    centroid = sum(f * m for f, m in zip(freqs, mag)) / tot
    bands = {"sub": 0.0, "low": 0.0, "mid": 0.0, "hi": 0.0, "air": 0.0}
    for f, m in zip(freqs, mag):
        if f < 80:
            bands["sub"] += m
        elif f < 300:
            bands["low"] += m
        elif f < 2000:
            bands["mid"] += m
        elif f < 8000:
            bands["hi"] += m
        else:
            bands["air"] += m
    for k in bands:
        bands[k] = bands[k] / tot
    return {
        "dur": n / sr,
        "peak_db": 20 * math.log10(peak) if peak > 0 else -120.0,
        "rms_db": 20 * math.log10(rms) if rms > 0 else -120.0,
        "dc": dc,
        "clipped": clipped,
        "edge_in": abs(x[0]),
        "edge_out": abs(x[-1]),
        "centroid": centroid,
        "bands": bands,
    }


def penalty(m, tgt):
    p = 0.0
    p += abs(m["peak_db"] - tgt["peak"]) * 1.5
    lo, hi = tgt["dur"]
    if m["dur"] < lo:
        p += (lo - m["dur"]) * 60
    elif m["dur"] > hi:
        p += (m["dur"] - hi) * 60
    lo, hi = tgt["centroid"]
    if m["centroid"] < lo:
        p += (lo - m["centroid"]) / 60.0
    elif m["centroid"] > hi:
        p += (m["centroid"] - hi) / 60.0
    p += m["clipped"] * 50
    p += max(0.0, abs(m["dc"]) - 0.0005) * 2000
    p += max(0.0, m["edge_in"] - 0.02) * 300 + max(0.0, m["edge_out"] - 0.02) * 300
    if m["rms_db"] < -32:
        p += (-32 - m["rms_db"]) * 0.5
    if m["bands"]["sub"] > 0.42:
        p += (m["bands"]["sub"] - 0.42) * 60
    return p


# ------------------------------------------------------------------- запись

def write_wav(path, x, sr=SR):
    frames = bytearray()
    rng = random.Random(11)
    for v in x:
        s = -1.0 if v < -1.0 else (1.0 if v > 1.0 else v)
        q = s * 32767.0 + (rng.random() - rng.random())
        i = int(round(q))
        if i > 32767:
            i = 32767
        elif i < -32768:
            i = -32768
        frames += struct.pack("<h", i)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(bytes(frames))


def waveform_png(path, x, w=760, h=120, color=(210, 170, 100)):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), (12, 12, 16))
    d = ImageDraw.Draw(img)
    d.line([(0, h // 2), (w, h // 2)], fill=(40, 40, 48))
    step = max(1, len(x) // w)
    for px in range(w):
        i0 = px * step
        seg = x[i0:i0 + step]
        if not seg:
            break
        lo = min(seg)
        hi = max(seg)
        y0 = int(h / 2 - hi * (h / 2 - 4))
        y1 = int(h / 2 - lo * (h / 2 - 4))
        d.line([(px, y0), (px, y1)], fill=color)
    img.save(path)


TITLES = {
    "tick": "Roulette tick",
    "spin_start": "Spin start",
    "spin_stop": "Spin stop",
    "win": "Regular win",
    "zombie_jackpot": "Zombie jackpot",
    "horde_jackpot": "Horde jackpot",
}


def write_preview_index(report):
    rows = []
    for name, fn, tgt in SOUNDS:
        info = report[name]
        best = info["chosen"]
        cards = []
        for v in info["variants"]:
            m = v["metrics"]
            b = v["bands"]
            mark = "chosen" if v["v"] == best else ""
            cards.append(
                '<div class="card %s">'
                '<div class="head">v%d <span class="tag">%s</span></div>'
                '<img src="%s-v%d.png" alt="">'
                '<audio controls preload="none" src="%s-v%d.wav"></audio>'
                '<table><tr><td>length</td><td>%.2f s</td></tr>'
                '<tr><td>peak</td><td>%.1f dBFS</td></tr>'
                '<tr><td>rms</td><td>%.1f dBFS</td></tr>'
                '<tr><td>centroid</td><td>%.0f Hz</td></tr>'
                '<tr><td>sub/low/mid/hi/air</td><td>%d / %d / %d / %d / %d %%</td></tr>'
                '<tr><td>clipping</td><td>%d</td></tr>'
                '<tr><td>dc offset</td><td>%.5f</td></tr></table></div>'
                % (mark, v["v"], mark or "variant", name, v["v"], name, v["v"],
                   m["dur"], m["peak_db"], m["rms_db"], m["centroid"],
                   b["sub"] * 100, b["low"] * 100, b["mid"] * 100, b["hi"] * 100, b["air"] * 100,
                   m["clipped"], m["dc"]))
        rows.append('<section><h2>%s <small>%s.wav</small></h2><div class="row">%s</div></section>'
                    % (TITLES.get(name, name), name, "".join(cards)))
    html = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>Cases Roulette 2.0: звуки</title>
<style>
body{background:#0d0d11;color:#d8d2c6;font:15px/1.5 Segoe UI,Arial,sans-serif;margin:0;padding:28px}
h1{font-size:22px;color:#e8a33d;margin:0 0 4px}
h2{font-size:17px;color:#e8a33d;margin:28px 0 10px;font-weight:600}
h2 small{color:#7d7a74;font-weight:400;margin-left:8px}
p.lead{color:#8f8b84;margin:0 0 18px}
.row{display:flex;gap:14px;flex-wrap:wrap}
.card{background:#15151b;border:1px solid #26262f;border-radius:10px;padding:12px;width:300px}
.card.chosen{border-color:#b45ae2;box-shadow:0 0 0 1px #b45ae244}
.head{font-weight:600;color:#cfc9bd;margin-bottom:8px}
.tag{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:#8f8b84}
.card.chosen .tag{color:#c98bf0}
img{width:100%;border-radius:6px;display:block;margin-bottom:8px}
audio{width:100%;height:32px}
table{width:100%;border-collapse:collapse;margin-top:8px;font-size:12px;color:#9b968e}
td{padding:1px 0}td:last-child{text-align:right;color:#cfc9bd}
</style></head><body>
<h1>Cases Roulette 2.0: звуковой комплект</h1>
<p class="lead">По три варианта на событие. Фиолетовой рамкой отмечен вариант, который ушёл в мод.</p>
__ROWS__
</body></html>"""
    html = html.replace("__ROWS__", "".join(rows))
    with open(os.path.join(OUT_PREV, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main():
    os.makedirs(OUT_MOD, exist_ok=True)
    os.makedirs(OUT_PREV, exist_ok=True)
    report = {}
    for name, fn, tgt in SOUNDS:
        variants = []
        for v in range(3):
            rng = random.Random(1000 + v * 37 + len(name))
            x = fn(rng)
            x = dc_block(x)
            x = trim_tail(x)
            x = fade(x, 0.002, 0.010)
            x = normalize(x, tgt["peak"])
            m = analyze(x)
            m["penalty"] = penalty(m, tgt)
            variants.append((x, m, v + 1))
            b = m["bands"]
            print("  %-16s v%d  %5.2fs  peak %6.2f  rms %6.2f  cent %5.0f  "
                  "sub %2.0f low %2.0f mid %2.0f hi %2.0f air %2.0f  pen %6.2f"
                  % (name, v + 1, m["dur"], m["peak_db"], m["rms_db"], m["centroid"],
                     b["sub"] * 100, b["low"] * 100, b["mid"] * 100, b["hi"] * 100,
                     b["air"] * 100, m["penalty"]))
        best = min(variants, key=lambda t: t[1]["penalty"])
        write_wav(os.path.join(OUT_MOD, name + ".wav"), best[0])
        for x, m, v in variants:
            write_wav(os.path.join(OUT_PREV, "%s-v%d.wav" % (name, v)), x)
            waveform_png(os.path.join(OUT_PREV, "%s-v%d.png" % (name, v)), x)
        report[name] = {
            "chosen": best[2],
            "variants": [
                {"v": v, "metrics": {k: (round(val, 5) if isinstance(val, float) else val)
                                     for k, val in m.items() if k != "bands"},
                 "bands": {k: round(val, 3) for k, val in m["bands"].items()},
                 "penalty": round(m["penalty"], 2)}
                for x, m, v in variants
            ],
        }
        print("  -> выбран вариант %d" % best[2])
    with open(os.path.join(ROOT, "art", "sfx", "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    write_preview_index(report)
    print("готово:", OUT_MOD)


if __name__ == "__main__":
    main()
