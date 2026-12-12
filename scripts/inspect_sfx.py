"""Проверка готовых wav перед установкой в мод.

Читает файл как есть (PCM 8/16/24/32, float32, моно или стерео), сводит в моно
и печатает то, что важно для игры: формат, длительность, пик, RMS, DC,
клиппинг, спектральный центроид и раскладку по полосам.

    python scripts/inspect_sfx.py docs/sound/*.wav
"""

import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_case_sfx  # noqa: E402


def read_wav(path):
    raw = open(path, "rb").read()
    if len(raw) < 44 or raw[0:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise ValueError("не RIFF/WAVE")
    fmt = None
    data = None
    p = 12
    while p + 8 <= len(raw):
        cid = raw[p:p + 4]
        size = struct.unpack("<I", raw[p + 4:p + 8])[0]
        body = p + 8
        if body + size > len(raw):
            size = len(raw) - body
        if cid == b"fmt " and size >= 16:
            fmt = struct.unpack("<HHIIHH", raw[body:body + 16])
        elif cid == b"data":
            data = raw[body:body + size]
        p = body + size + (size & 1)
    if fmt is None or data is None:
        raise ValueError("нет fmt или data")
    tag, ch, rate, _bps, _align, bits = fmt

    if tag == 3 and bits == 32:
        vals = struct.unpack("<%df" % (len(data) // 4), data[:len(data) // 4 * 4])
        scale = 1.0
    elif tag == 1 and bits == 16:
        vals = struct.unpack("<%dh" % (len(data) // 2), data[:len(data) // 2 * 2])
        scale = 32768.0
    elif tag == 1 and bits == 24:
        vals = []
        for i in range(0, len(data) - 2, 3):
            v = data[i] | (data[i + 1] << 8) | (data[i + 2] << 16)
            if v & 0x800000:
                v -= 0x1000000
            vals.append(v)
        scale = 8388608.0
    elif tag == 1 and bits == 32:
        vals = struct.unpack("<%di" % (len(data) // 4), data[:len(data) // 4 * 4])
        scale = 2147483648.0
    elif tag == 1 and bits == 8:
        vals = [(b - 128) for b in data]
        scale = 128.0
    else:
        raise ValueError("формат %d / %d бит не поддержан" % (tag, bits))

    mono = []
    if ch == 1:
        mono = [v / scale for v in vals]
    else:
        for i in range(0, len(vals) - ch + 1, ch):
            mono.append(sum(vals[i:i + ch]) / (scale * ch))
    return {"tag": tag, "ch": ch, "rate": rate, "bits": bits, "x": mono}


def report(path):
    info = read_wav(path)
    x = info["x"]
    sr = info["rate"]
    n = len(x)
    peak = max(abs(v) for v in x)
    rms = math.sqrt(sum(v * v for v in x) / n)
    dc = sum(x) / n
    clipped = sum(1 for v in x if abs(v) >= 0.999)
    # spectrum строит ось частот по глобальному SR, подставляем частоту файла
    gen_case_sfx.SR = sr
    freqs, mag = gen_case_sfx.spectrum(x)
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
        bands[k] /= tot
    return {
        "name": os.path.basename(path),
        "tag": info["tag"],
        "ch": info["ch"],
        "rate": sr,
        "bits": info["bits"],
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


def main(argv):
    if not argv:
        print("укажите файлы: python scripts/inspect_sfx.py docs/sound/*.wav")
        return 1
    print("%-22s %5s %3s %6s %6s %6s %7s %7s %8s %6s" % (
        "файл", "Гц", "кан", "бит", "сек", "пик", "RMS", "центр", "клип", "DC"))
    for path in argv:
        try:
            r = report(path)
        except Exception as ex:
            print("%-22s ошибка: %s" % (os.path.basename(path), ex))
            continue
        b = r["bands"]
        print("%-22s %5d %3d %6d %6.3f %6.1f %7.1f %7.0f %8d %6.4f  суб %.0f%% низ %.0f%% сер %.0f%% верх %.0f%%" % (
            r["name"][:22], r["rate"], r["ch"], r["bits"], r["dur"],
            r["peak_db"], r["rms_db"], r["centroid"], r["clipped"], r["dc"],
            b["sub"] * 100, b["low"] * 100, b["mid"] * 100, b["hi"] * 100))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
