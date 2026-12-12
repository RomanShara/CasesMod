# -*- coding: utf-8 -*-
"""Иконки предметов мода для инвентаря (атлас NGUI).

Зачем: наши PNG из Textures\\ работают только внутри окна на IMGUI. Иконку в
инвентаре игра берёт из атласа: Mods\\<Mod>\\UIAtlases\\ItemIconAtlas\\<Имя>.png,
а имя спрайта задаётся свойством CustomIcon у предмета. До этой правки у жетонов
стоял CustomIcon=casinoCoin, у кейсов treasureQuestMaster: в инвентаре были
ванильные монета и свиток вместо нашего арта (видно на скриншотах сессии).

Формат снят с рабочих модов (0-SCore, Ark_Modification_System,
Ultimate_End_Game_Perk_V3): 160x160 RGBA, содержимое заполняет кадр целиком.

Запуск: python scripts/gen_item_icons.py
"""
import os
import sys
from PIL import Image

ROOT = r"D:\AI_Work\CasesMod"
MOD = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod")
TEX = os.path.join(MOD, "Textures")
OUT = os.path.join(MOD, "UIAtlases", "ItemIconAtlas")

SIZE = 160          # размер иконки в атласе (как у ванильных модовых иконок)
FILL = 154          # сколько пикселей занимает содержимое (96 % кадра)
ALPHA_FLOOR = 8     # ниже этого альфу считаем фоном

# id тира = CaseCatalog.TierIds в нижнем регистре; имя иконки = имя предмета
TIERS = ["Common", "Uncommon", "Rare", "Legendary", "Epic"]

problems = []


def icon_from(src_path, dst_name):
    if not os.path.exists(src_path):
        problems.append("нет исходника: " + src_path)
        return None
    im = Image.open(src_path).convert("RGBA")
    # обрезаем прозрачные поля
    alpha = im.getchannel("A").point(lambda v: 255 if v >= ALPHA_FLOOR else 0)
    bbox = alpha.getbbox()
    if bbox:
        im = im.crop(bbox)
    # вписываем по длинной стороне в FILL, сохраняя пропорции
    w, h = im.size
    k = FILL / float(max(w, h))
    im = im.resize((max(1, int(round(w * k))), max(1, int(round(h * k)))), Image.LANCZOS)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(im, ((SIZE - im.width) // 2, (SIZE - im.height) // 2), im)
    dst = os.path.join(OUT, dst_name + ".png")
    canvas.save(dst)
    return dst


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []
    for t in TIERS:
        low = t.lower()
        for sub, prefix in (("tokens", "caseToken"), ("cases", "case")):
            name = prefix + t
            src = os.path.join(TEX, sub, ("token_" if sub == "tokens" else "case_") + low + ".png")
            dst = icon_from(src, name)
            if dst:
                made.append((name, dst))

    # --- самопроверка ---
    print("=" * 70)
    print("ИКОНКИ ПРЕДМЕТОВ ДЛЯ ИНВЕНТАРЯ")
    print("=" * 70)
    for name, dst in made:
        im = Image.open(dst)
        a = im.getchannel("A")
        bb = a.getbbox()
        fill = 0.0
        if bb:
            fill = max(bb[2] - bb[0], bb[3] - bb[1]) / float(SIZE) * 100.0
        flag = ""
        if im.size != (SIZE, SIZE) or im.mode != "RGBA":
            flag = "  <-- неверный формат"
            problems.append("%s: %s %s" % (name, im.size, im.mode))
        if fill < 90.0:
            flag = "  <-- мелкое содержимое"
            problems.append("%s: заполнение %.0f%%" % (name, fill))
        print("  %-22s %s %s заполнение %.0f%%%s"
              % (name + ".png", im.size, im.mode, fill, flag))

    files = sorted(f for f in os.listdir(OUT) if f.endswith(".png"))
    print("-" * 70)
    print("файлов в атласе: %d (ожидалось %d)" % (len(files), len(TIERS) * 2))
    if len(files) != len(TIERS) * 2:
        problems.append("в атласе %d файлов вместо %d" % (len(files), len(TIERS) * 2))
    for p in problems:
        print("  [FAIL] " + p)
    print("ИТОГ: %s" % ("готово без замечаний" if not problems else "проблем: %d" % len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
