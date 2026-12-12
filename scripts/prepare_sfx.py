"""Установка готовых звуков в мод.

Источник: папка docs/sound (файлы из стороннего набора). Скрипт не меняет
исходники: он готовит копии для игры и раскладывает их в оба дерева.

Что делается по пути:
  * tick обрезается до одного щелчка (в исходнике их четыре подряд, при
    воспроизведении на каждую ячейку ленты они накладывались бы друг на друга);
  * срезается тишина в начале, иначе звук опаздывает на 30 мс относительно
    момента выдачи награды;
  * на границах ставится короткий фейд, чтобы не было щелчка на стыке;
  * формат и частота дискретизации сохраняются как в источнике.

    python scripts/prepare_sfx.py
"""


import math
import os
import struct
import sys
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs", "sound")
TREES = [
    os.path.join(ROOT, "src", "CasesMod-2.0", "ModFiles", "Sounds"),
    os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Sounds"),
]

# name: параметры обработки.
#   window:  окно выборки из источника (для tick: в файле четыре щелчка подряд);
#   thr_db:  порог тишины, ниже которого начало и конец отрезаются;
#   tail:    сколько оставить после затухания;
#   fade_out: длительность фейда на выходе.
DEFAULTS = {"window": None, "thr_db": -60.0, "tail": 0.020, "fade_out": 0.004}

SPECS = [
    ("spin_start", {}),
    # В исходном tick.wav четыре щелчка с шагом 0.12 с: на ленте они шли бы
    # внахлёст. Берём второй (самый звонкий) с запасом 5 мс перед атакой.
    ("tick", {"window": (0.123, 0.164), "thr_db": -45.0, "tail": 0.010, "fade_out": 0.008}),
    ("spin_stop", {}),
    ("win", {}),
    ("zombie_jackpot", {}),
    ("horde_jackpot", {}),
]

PRE = 0.001                # оставляем перед атакой, секунд
FADE_IN = 0.0003


def read_wav(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        rate = w.getframerate()
        width = w.getsampwidth()
        n = w.getnframes()
        raw = w.readframes(n)
    if width != 2:
        raise ValueError("ожидались 16 бит, получено %d" % (width * 8))
    smp = struct.unpack("<%dh" % (len(raw) // 2), raw)
    frames = [[smp[i * ch + c] / 32768.0 for c in range(ch)] for i in range(n)]
    return frames, ch, rate


def write_wav(path, frames, ch, rate):
    flat = []
    for fr in frames:
        for v in fr:
            q = int(round(v * 32767.0))
            flat.append(32767 if q > 32767 else (-32768 if q < -32768 else q))
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack("<%dh" % len(flat), *flat))


def loud(fr):
    return max(abs(v) for v in fr)


def prepare(name, opts):
    window = opts["window"]
    thr = 10 ** (opts["thr_db"] / 20.0)
    fade_out = opts["fade_out"]
    src = os.path.join(SRC, name + ".wav")
    frames, ch, rate = read_wav(src)
    n0 = len(frames)

    if window is not None:
        a = int(round(window[0] * rate))
        b = int(round(window[1] * rate))
        frames = frames[a:b]

    i0 = 0
    while i0 < len(frames) and loud(frames[i0]) < thr:
        i0 += 1
    if i0 >= len(frames):
        raise ValueError("файл пустой после порога тишины")
    i1 = len(frames) - 1
    while i1 > 0 and loud(frames[i1]) < thr:
        i1 -= 1

    start = max(0, i0 - int(PRE * rate))
    end = min(len(frames), i1 + 1 + int(opts["tail"] * rate))
    frames = frames[start:end]

    total = len(frames)
    fin = max(1, int(FADE_IN * rate))
    fout = min(max(1, int(fade_out * rate)), total // 2)
    for i in range(fin):
        g = 0.5 - 0.5 * math.cos(math.pi * i / fin)
        frames[i] = [v * g for v in frames[i]]
    for i in range(fout):
        g = 0.5 + 0.5 * math.cos(math.pi * i / fout)
        frames[total - 1 - i] = [v * g for v in frames[total - 1 - i]]

    peak = max(loud(fr) for fr in frames)
    rms = math.sqrt(sum(sum(v * v for v in fr) for fr in frames) / (total * ch))
    dc = sum(sum(fr) for fr in frames) / (total * ch)
    clipped = sum(1 for fr in frames for v in fr if abs(v) >= 0.9999)

    for tree in TREES:
        if not os.path.isdir(tree):
            os.makedirs(tree)
        write_wav(os.path.join(tree, name + ".wav"), frames, ch, rate)

    return {
        "name": name,
        "dur": total / float(rate),
        "rate": rate,
        "ch": ch,
        "cut_head": (i0 - start) / float(rate) if i0 else 0.0,
        "cut_tail": (n0 - end) / float(rate) if window is None else 0.0,
        "peak": 20 * math.log10(peak) if peak > 0 else -120.0,
        "rms": 20 * math.log10(rms) if rms > 0 else -120.0,
        "dc": dc,
        "clipped": clipped,
    }


def main():
    print("%-16s %6s %6s %6s %8s %8s %6s %8s" % (
        "файл", "сек", "кГц", "кан", "срез нач", "срез кон", "пик", "клип"))
    bad = []
    for name, opts in SPECS:
        try:
            r = prepare(name, dict(DEFAULTS, **opts))
        except Exception as ex:
            print("%-16s ошибка: %s %s" % (name, type(ex).__name__, ex))
            bad.append(name)
            continue
        print("%-16s %6.3f %6.1f %6d %8.3f %8.3f %6.1f %8d  DC %+.5f" % (
            r["name"], r["dur"], r["rate"] / 1000.0, r["ch"],
            r["cut_head"], r["cut_tail"], r["peak"], r["clipped"], r["dc"]))
        if r["clipped"]:
            bad.append(name + " (клиппинг)")
        if abs(r["dc"]) > 0.001:
            bad.append(name + " (постоянная составляющая)")
    if bad:
        print("проблемы: " + ", ".join(bad))
        return 1
    print("готово: файлы разложены в оба дерева")
    return 0


if __name__ == "__main__":
    sys.exit(main())
