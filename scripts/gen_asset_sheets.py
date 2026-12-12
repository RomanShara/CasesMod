# -*- coding: utf-8 -*-
"""Листы ресурсов: контактные листы по всем PNG, которые реально уходят в мод.

Зачем: раньше листы собирались разовыми командами и устаревали после смены арта.
Теперь листы строятся из `mod\\CasesMod\\Textures`: что лежит в моде, то и на листе.

Запуск: python scripts/gen_asset_sheets.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\AI_Work\CasesMod"
TEX = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Textures")
DOCS = os.path.join(ROOT, "docs")
FONT = r"C:\Windows\Fonts\arial.ttf"
FONTB = r"C:\Windows\Fonts\arialbd.ttf"
TIERS = ["common", "uncommon", "rare", "legendary", "epic"]


def f(bold, size):
    return ImageFont.truetype(FONTB if bold else FONT, size)


def sheet(groups, out, title, cell=170, cols=5, label_h=22, pad=12, header=46):
    rows = sum((len(g[1]) + cols - 1) // cols for g in groups)
    W = pad + cols * (cell + pad)
    H = header + pad + rows * (cell + label_h + pad)
    im = Image.new("RGB", (W, H), (24, 25, 28))
    d = ImageDraw.Draw(im)
    d.text((pad, 14), title, font=f(True, 22), fill=(255, 210, 90))
    y = header
    for gname, files in groups:
        d.text((pad, y), gname, font=f(True, 15), fill=(150, 200, 255))
        y += 20
        x = pad
        n = 0
        for rel in files:
            p = os.path.join(TEX, rel.replace("/", os.sep))
            if not os.path.exists(p):
                d.rectangle([x, y, x + cell, y + cell], outline=(200, 60, 60), width=2)
                d.text((x + 4, y + cell // 2), "НЕТ ФАЙЛА", font=f(False, 13), fill=(255, 90, 90))
            else:
                src = Image.open(p).convert("RGBA")
                k = min(cell / float(src.width), cell / float(src.height))
                w, h = max(1, int(src.width * k)), max(1, int(src.height * k))
                small = src.resize((w, h), Image.LANCZOS)
                tile = Image.new("RGBA", (cell, cell), (40, 41, 45, 255))
                tile.alpha_composite(small, ((cell - w) // 2, (cell - h) // 2))
                im.paste(tile.convert("RGB"), (x, y))
                d.text((x + 3, y + cell + 3), "%s  %dx%d" % (rel.split("/")[-1], src.width, src.height),
                       font=f(False, 11), fill=(205, 205, 212))
            x += cell + pad
            n += 1
            if n % cols == 0:
                x = pad
                y += cell + label_h + pad
        if n % cols:
            y += cell + label_h + pad
        y += 6
    im.save(os.path.join(DOCS, out))
    print("->", os.path.join(DOCS, out), im.size, "| плиток:", sum(len(g[1]) for g in groups))


def rels(sub):
    base = os.path.join(TEX, sub)
    if not os.path.isdir(base):
        return []
    return sorted(sub + "/" + x for x in os.listdir(base) if x.endswith(".png"))


cases = [("Кейсы, жетоны, рамки, панели редкости (арт ИИ)", [])]
group = []
for t in TIERS:
    group += ["cases/case_%s.png" % t, "tokens/token_%s.png" % t,
              "frames/frame_%s.png" % t, "panels/panel_%s.png" % t]
cases[0] = (cases[0][0], group)
sheet(cases, "ASSETS-SHEET-cases.png", "CASE ROULETTE: кейсы, жетоны, рамки, панели", cols=4, cell=190)

ui = [("Фон и служебные текстуры", ["bg_casino.png", "card_slot.png", "strip_frame.png",
                                   "strip_glow.png", "win_highlight.png", "pointer.png", "magstar.png"]),
      ("Состояния строки меню", rels("rows")),
      ("Кнопки", rels("buttons")),
      ("Иконки категорий", rels("icons"))]
sheet(ui, "ASSETS-SHEET-ui.png", "CASE ROULETTE: служебные текстуры интерфейса", cols=5, cell=140)
