"""Страница прослушивания установленных звуков.

Собирает art/sfx/installed: копии wav из папки мода, их волновые формы и
index.html с плеерами. Нужна, чтобы проверить набор до запуска игры.

    python scripts/sfx_page.py
"""

import math
import os
import shutil
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_case_sfx as g  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "CasesMod-2.0", "ModFiles", "Sounds")
OUT = os.path.join(ROOT, "art", "sfx", "installed")

NAMES = ["spin_start", "tick", "spin_stop", "win", "zombie_jackpot", "horde_jackpot"]
TITLES = {
    "spin_start": "Старт прокрута",
    "tick": "Щелчок ленты",
    "spin_stop": "Остановка ленты",
    "win": "Обычный выигрыш",
    "zombie_jackpot": "Зомби-джекпот",
    "horde_jackpot": "Орда-джекпот",
}
SCALE = {
    "spin_start": 0.9,
    "tick": 0.62,
    "spin_stop": 0.9,
    "win": 1.0,
    "zombie_jackpot": 1.0,
    "horde_jackpot": 1.0,
}


def load(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        rate = w.getframerate()
        n = w.getnframes()
        raw = w.readframes(n)
    smp = struct.unpack("<%dh" % (len(raw) // 2), raw)
    return [smp[i] / 32768.0 for i in range(0, len(smp), ch)], ch, rate


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    rows = []
    for name in NAMES:
        src = os.path.join(SRC, name + ".wav")
        dst = os.path.join(OUT, name + ".wav")
        shutil.copyfile(src, dst)
        mono, ch, rate = load(src)
        peak = max(abs(v) for v in mono)
        rms = math.sqrt(sum(v * v for v in mono) / len(mono))
        g.waveform_png(os.path.join(OUT, name + ".png"), mono, w=820, h=110)
        rows.append(
            "<div class='card'>"
            "<div class='head'><span class='nm'>%s</span><span class='tag'>%s</span></div>"
            "<div class='meta'>%.3f с &middot; %d Гц &middot; %s &middot; пик %.1f дБ &middot; "
            "в игре %.1f дБ (громкость 0.8 &times; %.2f)</div>"
            "<audio controls preload='none' src='%s.wav'></audio>"
            "<img src='%s.png' alt=''>"
            "</div>" % (
                TITLES[name], name, len(mono) / float(rate), rate,
                "стерео" if ch == 2 else "моно",
                20 * math.log10(peak) if peak > 0 else -120.0,
                20 * math.log10(peak * 0.8 * SCALE[name]) if peak > 0 else -120.0,
                SCALE[name], name, name))

    html = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<title>Cases Roulette 2.0 - установленные звуки</title>
<style>
body{background:#14141a;color:#e6e6ea;font:14px/1.5 "Segoe UI",Arial,sans-serif;margin:0;padding:28px 32px}
h1{font-size:19px;font-weight:600;margin:0 0 4px}
p.sub{color:#8d8d99;margin:0 0 22px}
.card{background:#1c1c24;border:1px solid #2a2a34;border-radius:8px;padding:14px 16px;margin-bottom:14px}
.head{display:flex;align-items:baseline;gap:10px}
.nm{font-size:15px;font-weight:600}
.tag{color:#b45ae2;font-family:Consolas,monospace;font-size:12px}
.meta{color:#8d8d99;font-size:12px;margin:3px 0 10px}
audio{width:100%;height:34px;margin-bottom:8px;filter:invert(.92) hue-rotate(180deg)}
img{width:100%;display:block;border-radius:4px}
</style></head><body>
<h1>Установленные звуки</h1>
<p class="sub">Файлы из папки мода Sounds, 16 бит PCM. Уровни указаны с учётом громкости из CasesModConfig.xml.</p>
__ROWS__
</body></html>"""
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(html.replace("__ROWS__", "\n".join(rows)))
    print("собрано: %s (%d файлов)" % (OUT, len(NAMES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
