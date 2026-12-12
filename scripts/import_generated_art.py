# -*- coding: utf-8 -*-
"""Импорт сгенерированного арта в ресурсы мода.

Берёт исходники из `art/source/`, определяет тир, обрезает по содержимому,
чистит полупрозрачные ореолы и экспортирует в `mod/Zzzzzzzzzzzzzzzz_CasesMod/Textures/`.

Определение тира жетонов: по цвету: у каждого уровня своя палитра
(серый / зелёный / синий / золотой / фиолетовый), поэтому имя файла
от генератора не требуется. Для кейсов используется имя файла.

Запуск: python scripts/import_generated_art.py
"""
import glob
import os
import shutil
import sys

from PIL import Image

ROOT = r"D:\AI_Work\CasesMod"
SRC = os.path.join(ROOT, "art", "source")
TEX = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Textures")

TOKEN_SIZE = 256
CASE_SIZE = 256
MARGIN = 0.04          # доля поля вокруг объекта
ALPHA_FLOOR = 10       # альфа ниже порога -> 0 (убирает ореол и мягкую тень)

# имя файла кейса -> тир
CASE_FILES = {
    "simple_wor": "common",
    "reinforced": "uncommon",
    "armored_e": "rare",
    "premium_in": "legendary",
    "exotic_fu": "epic",
}

problems = []


def classify_token(im):
    """Тир жетона по среднему тону непрозрачных пикселей."""
    px = im.convert("RGBA").resize((128, 128)).load()
    sat_sum = 0.0
    hue_cos = 0.0
    hue_sin = 0.0
    n = 0
    for y in range(128):
        for x in range(128):
            r, g, b, a = px[x, y]
            if a < 140:
                continue
            import colorsys
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            if v < 0.12:
                continue
            sat_sum += s
            hue_cos += s * __import__("math").cos(2 * __import__("math").pi * h)
            hue_sin += s * __import__("math").sin(2 * __import__("math").pi * h)
            n += 1
    if n == 0:
        return None, 0.0, 0.0
    import math
    mean_sat = sat_sum / n
    hue = (math.atan2(hue_sin, hue_cos) / (2 * math.pi)) % 1.0
    deg = hue * 360.0
    if mean_sat < 0.17:
        return "common", deg, mean_sat
    if 70 <= deg < 175:
        return "uncommon", deg, mean_sat
    if 175 <= deg < 262:
        return "rare", deg, mean_sat
    if 20 <= deg < 70:
        return "legendary", deg, mean_sat
    return "epic", deg, mean_sat


def prepare(path, size, name):
    """Обрезка по содержимому, чистка ореола, масштаб, квадратный холст."""
    im = Image.open(path).convert("RGBA")
    a = im.getchannel("A").point(lambda v: 0 if v < ALPHA_FLOOR else v)
    im.putalpha(a)
    bbox = a.getbbox()
    if bbox is None:
        problems.append("%s: изображение полностью прозрачно" % name)
        return None
    im = im.crop(bbox)
    side = max(im.width, im.height)
    pad = int(side * MARGIN)
    canvas = Image.new("RGBA", (side + pad * 2, side + pad * 2), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((canvas.width - im.width) // 2, (canvas.height - im.height) // 2))
    out = canvas.resize((size, size), Image.LANCZOS)
    if out.getchannel("A").getextrema()[1] == 0:
        problems.append("%s: после обработки нет непрозрачных пикселей" % name)
        return None
    return out


def main():
    files = sorted(glob.glob(os.path.join(SRC, "*.png")))
    if not files:
        print("нет исходников в", SRC)
        return 1

    cases = {}
    tokens = {}
    for f in files:
        base = os.path.basename(f)
        low = base.lower()
        if low.startswith("game_item_icon_of_a_round"):
            tier, deg, sat = classify_token(Image.open(f))
            print("жетон %-46s -> %-9s (тон %6.1f°, насыщ. %.2f)" % (base[:46], tier, deg, sat))
            if tier is None:
                problems.append("%s: не удалось определить тир" % base)
                continue
            if tier in tokens:
                problems.append("тир %s определён дважды: %s и %s" % (tier, tokens[tier][0], base))
            tokens[tier] = (base, f)
        else:
            tier = next((v for k, v in CASE_FILES.items() if k in low), None)
            if tier is None:
                problems.append("%s: неизвестное имя, тир не определён" % base)
                continue
            print("кейс  %-46s -> %-9s" % (base[:46], tier))
            if tier in cases:
                problems.append("тир %s определён дважды: %s и %s" % (tier, cases[tier][0], base))
            cases[tier] = (base, f)

    expected = {"common", "uncommon", "rare", "legendary", "epic"}
    for label, got in (("кейсов", cases), ("жетонов", tokens)):
        missing = expected - set(got)
        if missing:
            problems.append("не найдены %s: %s" % (label, ", ".join(sorted(missing))))

    if problems:
        print("\nПРОБЛЕМЫ:")
        for p in problems:
            print("  !", p)
        return 1

    # исходники с понятными именами (копии: оригиналы генератора не трогаем)
    renamed = os.path.join(ROOT, "art", "by-tier")
    os.makedirs(renamed, exist_ok=True)
    for tier, (base, path) in sorted(cases.items()):
        shutil.copy2(path, os.path.join(renamed, "case_%s.png" % tier))
    for tier, (base, path) in sorted(tokens.items()):
        shutil.copy2(path, os.path.join(renamed, "token_%s.png" % tier))

    print("\nэкспорт в", TEX)
    report = []
    for tier in ["common", "uncommon", "rare", "legendary", "epic"]:
        for kind, table, size, sub in (("case", cases, CASE_SIZE, "cases"), ("token", tokens, TOKEN_SIZE, "tokens")):
            out = prepare(table[tier][1], size, "%s_%s" % (kind, tier))
            if out is None:
                continue
            dst = os.path.join(TEX, sub, "%s_%s.png" % (kind, tier))
            out.save(dst, optimize=True)
            bbox = out.getchannel("A").getbbox()
            fill = (bbox[2] - bbox[0]) / float(out.width)
            report.append((sub + "/" + os.path.basename(dst), out.size, os.path.getsize(dst), fill))
            print("  %-28s %s %7d Б  заполнение %.0f%%" % (sub + "/" + os.path.basename(dst), "%dx%d" % out.size, os.path.getsize(dst), fill * 100))

    low = [r for r in report if r[3] < 0.80]
    print("\nитого файлов: %d" % len(report))
    if low:
        print("ВНИМАНИЕ: объект занимает меньше 80% кадра:")
        for r in low:
            print("  !", r[0], "%.0f%%" % (r[3] * 100))
    print("проблем: %d" % len(problems))
    return 0


if __name__ == "__main__":
    sys.exit(main())
