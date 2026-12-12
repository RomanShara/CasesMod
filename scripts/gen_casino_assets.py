# -*- coding: utf-8 -*-
"""Генератор графических ресурсов CASE ROULETTE (казино-стиль, 7DTD).

Создаёт воспроизводимо: фон окна, 5 рамок редкости, состояния кнопок,
карточку предмета, индикатор Magnitude Stats, рамку ленты рулетки,
подсветку победителя, указатель и 11 иконок категорий с заглушкой.

Кейсы и жетоны: арт, сгенерированный моделью: исходники в `art/source/`,
импорт в ресурсы мода: `scripts/import_generated_art.py`. Процедурные
версии кейсов и жетонов сохранены в коде как аварийный вариант и по
умолчанию не пишутся, иначе перезапишут готовый арт.

Все файлы пишутся только в D:\\AI_Work\\CasesMod\\mod\\CasesMod\\Textures\\.
Запуск: python scripts/gen_casino_assets.py
"""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = r"D:\AI_Work\CasesMod\mod\Zzzzzzzzzzzzzzzz_CasesMod\Textures"

# Процедурные кейсы и жетоны: False: используется готовый арт (см. import_generated_art.py).
GENERATE_PROCEDURAL_CASE_TOKEN = False
ICONS = os.path.join(BASE, "icons")
os.makedirs(ICONS, exist_ok=True)

FONT_BOLD = None
FONT_REG = None
for cand in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\consolab.ttf"):
    if os.path.exists(cand):
        try:
            FONT_BOLD = ImageFont.truetype(cand, 100)
            break
        except Exception:
            pass
for cand in (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\consola.ttf"):
    if os.path.exists(cand):
        try:
            FONT_REG = ImageFont.truetype(cand, 20)
            break
        except Exception:
            pass
if FONT_BOLD is None:
    FONT_BOLD = ImageFont.load_default()
if FONT_REG is None:
    FONT_REG = ImageFont.load_default()


def font(path_candidates, size):
    for c in path_candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


BOLD = (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\consolab.ttf")
REG = (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\consola.ttf")

# редкость: (имя, основной, светлый, тёмный)
RARITY = [
    ("common",    (150, 152, 158), (215, 218, 224), (58, 60, 64)),
    ("uncommon",  (46, 190, 84),   (150, 245, 170), (14, 74, 34)),
    ("rare",      (46, 122, 240),  (150, 195, 255), (12, 44, 110)),
    ("legendary", (232, 176, 40),  (255, 226, 140), (108, 74, 8)),
    ("epic",      (168, 66, 240),  (222, 160, 255), (66, 14, 108)),
]
SYMBOL = {"common": "?", "uncommon": "\u25b2", "rare": "\u25c6", "legendary": "\u2605", "epic": "\u2620"}

written = []


def save(img, *parts):
    path = os.path.join(BASE, *parts)
    img.save(path)
    written.append((os.path.relpath(path, BASE), img.size, img.mode))


def radial(size, color, power=2.0, scale=1.0):
    """Радиальный градиент с альфой от центра к краю."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = im.load()
    c = size / 2.0
    rmax = c * scale
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c + 0.5, y - c + 0.5) / rmax
            if d >= 1.0:
                continue
            a = int(255 * ((1.0 - d) ** power))
            px[x, y] = (color[0], color[1], color[2], a)
    return im


# ---------------------------------------------------------------- фон окна
def _low_mask(w, h, fn, factor=8.0):
    """Гладкая маска 0..255: считается в низком разрешении и растягивается
    билинейно. Попиксельный расчёт на 880x710 был бы медленным, а рисование
    вложенных прямоугольников давало видимые ступени (именно они и были видны
    на прежнем фоне как резкая внутренняя рамка).
    """
    nw = 110
    nh = max(8, int(round(nw * h / float(w))))
    m = Image.new("L", (nw, nh), 0)
    px = m.load()
    for y in range(nh):
        for x in range(nw):
            px[x, y] = max(0, min(255, int(fn((x + 0.5) / nw, (y + 0.5) / nh))))
    return m.resize((w, h), Image.BILINEAR)


def gen_background(w=880, h=710):
    """Фон окна.

    Размер совпадает с пропорциями окна (880x710). Раньше было 900x620 при окне
    880x710, то есть текстура растягивалась по вертикали на 15%: рамка «плыла»,
    а заклёпки превращались в вертикальные полосы.

    Слои: градиент графита -> тёплый отсвет сверху -> шлифовка металла -> зерно ->
    гладкая виньетка -> мягкая тень под заголовок -> трёхслойная рамка
    (сталь / золото / красный кант) -> угловые скобки -> нижняя акцентная линия.
    """
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)

    # 1. базовый вертикальный градиент: тёплый графит сверху, тёмный низ
    for y in range(h):
        t = y / float(h - 1)
        d.line([(0, y), (w, y)], fill=(int(68 - 36 * t), int(63 - 34 * t), int(74 - 38 * t), 255))

    # 2. тёплый отсвет над лентой: «свет над столом»
    warm_mask = _low_mask(w, h, lambda u, v: 255 * max(0.0, 1.0 - math.hypot((u - 0.5) / 0.74, (v - 0.10) / 0.98)) ** 2.1)
    warm_mask = warm_mask.point(lambda v: int(v * 0.36))
    warm = Image.new("RGBA", (w, h), (208, 150, 58, 255))
    im = Image.alpha_composite(im, Image.composite(warm, Image.new("RGBA", (w, h), (0, 0, 0, 0)), warm_mask))

    # 3. шлифовка металла: светлые и тёмные диагонали
    brush = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(brush)
    for i in range(-h, w, 5):
        bd.line([(i, 0), (i + h, h)], fill=(255, 255, 255, 9))
    for i in range(-h, w, 19):
        bd.line([(i, 0), (i + h, h)], fill=(0, 0, 0, 28))
    im = Image.alpha_composite(im, brush)

    # 4. зерно. Считается в половинном разрешении и растягивается NEAREST: зерно
    #    остаётся зерном, а PNG сжимается вчетверо (полный шум не сжимается вовсе).
    nw, nh = max(8, w // 2), max(8, h // 2)
    noise = Image.effect_noise((nw, nh), 22).convert("L").resize((w, h), Image.NEAREST)
    grain = Image.merge("RGBA", (noise, noise, noise, Image.new("L", (w, h), 16)))
    im = Image.alpha_composite(im, grain)

    # 5. гладкая виньетка (без ступеней)
    vig_mask = _low_mask(w, h, lambda u, v: 158 * (max(abs(u - 0.5), abs(v - 0.5)) * 1.24 + math.hypot(u - 0.5, v - 0.5) * 0.76) ** 1.9)
    dark = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    im = Image.alpha_composite(im, Image.composite(dark, Image.new("RGBA", (w, h), (0, 0, 0, 0)), vig_mask))

    # 6. мягкая тень под заголовок окна: название читается, а не тонет в фоне
    band = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bnd = ImageDraw.Draw(band)
    for y in range(0, 104):
        bnd.line([(18, y), (w - 19, y)], fill=(0, 0, 0, int(132 * (1.0 - y / 104.0) ** 2.0)))
    im = Image.alpha_composite(im, band)

    d = ImageDraw.Draw(im)

    # 7. рамка: стальная фаска / золотая нить / красный кант
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=18, outline=(112, 116, 126, 255), width=3)
    d.rounded_rectangle([4, 4, w - 5, h - 5], radius=16, outline=(16, 16, 20, 255), width=2)
    d.rounded_rectangle([8, 8, w - 9, h - 9], radius=14, outline=(204, 164, 76, 235), width=2)
    d.rounded_rectangle([13, 13, w - 14, h - 14], radius=12, outline=(154, 22, 24, 210), width=2)
    d.rounded_rectangle([17, 17, w - 18, h - 18], radius=10, outline=(60, 20, 20, 170), width=1)

    # 8. угловые скобки
    for (cx, cy, sx, sy) in ((24, 24, 1, 1), (w - 25, 24, -1, 1), (24, h - 25, 1, -1), (w - 25, h - 25, -1, -1)):
        for k in range(3):
            off = k * 7
            d.line([(cx + sx * off, cy), (cx + sx * (off + 30), cy)], fill=(236, 202, 116, 230 - k * 62), width=3 - k)
            d.line([(cx, cy + sy * off), (cx, cy + sy * (off + 30))], fill=(236, 202, 116, 230 - k * 62), width=3 - k)

    # 9. нижняя акцентная линия
    d.rectangle([34, h - 27, w - 35, h - 24], fill=(154, 22, 24, 210))
    d.rectangle([34, h - 23, w - 35, h - 22], fill=(236, 194, 100, 170))
    save(im, "bg_casino.png")


# ---------------------------------------------------------------- жетоны
def gen_token(rarity, name, size=256):
    r, rl, rd = rarity
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2.0
    # зубчатый металлический кант
    teeth = 22
    outer, inner = c - 4, c - 16
    pts = []
    for i in range(teeth * 2):
        a = math.pi * 2 * i / (teeth * 2)
        rad = outer if i % 2 == 0 else inner
        pts.append((c + math.cos(a) * rad, c + math.sin(a) * rad))
    d.polygon(pts, fill=(72, 74, 80, 255), outline=(24, 24, 28, 255))
    d.line(pts + [pts[0]], fill=(140, 143, 150, 255), width=2)
    # тело монеты
    d.ellipse([c - inner, c - inner, c + inner, c + inner], fill=(30, 31, 35, 255), outline=(150, 153, 160, 255), width=3)
    # цветное ядро
    core = radial(size, r, power=1.7, scale=(inner * 1.9) / size)
    core = core.resize((size, size))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([c - inner + 8, c - inner + 8, c + inner - 8, c + inner - 8], fill=170)
    im = Image.alpha_composite(im, Image.composite(core, Image.new("RGBA", (size, size), (0, 0, 0, 0)), mask))
    d = ImageDraw.Draw(im)
    # светящееся кольцо редкости
    d.ellipse([c - inner + 8, c - inner + 8, c + inner - 8, c + inner - 8], outline=rl + (255,), width=3)
    d.ellipse([c - inner + 16, c - inner + 16, c + inner - 16, c + inner - 16], outline=rd + (200,), width=2)
    # цифра 7
    f7 = font(BOLD, int(size * 0.46))
    d.text((c + 4, c - 6), "7", font=f7, fill=(0, 0, 0, 190), anchor="mm")
    d.text((c, c - 10), "7", font=f7, fill=rl + (255,), anchor="mm")
    # символ редкости (языконейтральный: название кейса GUI рисует
    # локализованным текстом, поэтому буквенных подписей в текстуре нет)
    fs = font(BOLD, int(size * 0.16))
    d.text((c, c + int(size * 0.26)), SYMBOL[name], font=fs, fill=rl + (255,), anchor="mm")
    # верхний блик
    d.arc([c - inner + 10, c - inner + 10, c + inner - 10, c + inner - 10], 200, 340, fill=(255, 255, 255, 110), width=3)
    save(im, "tokens", "token_" + name + ".png")


# ---------------------------------------------------------------- кейсы
def gen_case(idx, name, rarity, size=192):
    r, rl, rd = rarity
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = size
    body_top, body_bot = int(size * 0.30), int(size * 0.90)
    lid_top = int(size * 0.20)
    x0, x1 = int(size * 0.14), int(size * 0.86)
    # ящик
    d.rounded_rectangle([x0, lid_top, x1, body_bot], radius=6, fill=(46, 46, 50, 255), outline=(20, 20, 24, 255), width=3)
    # крышка
    d.rounded_rectangle([x0 - 4, lid_top, x1 + 4, body_top], radius=6, fill=(62, 62, 68, 255), outline=(20, 20, 24, 255), width=3)
    # рёбра жёсткости
    for i in range(1, 3):
        yy = body_top + (body_bot - body_top) * i // 3
        d.line([(x0 + 4, yy), (x1 - 4, yy)], fill=(28, 28, 32, 255), width=3)
    # цветная полоса редкости
    d.rectangle([x0 + 2, body_top - 8, x1 - 2, body_top - 2], fill=r + (255,))
    d.rectangle([x0 + 2, body_top - 8, x1 - 2, body_top - 6], fill=rl + (255,))
    # угловые накладки
    for cx in (x0 + 2, x1 - 18):
        for cy in (body_top + 2, body_bot - 18):
            d.rectangle([cx, cy, cx + 16, cy + 16], fill=(88, 90, 96, 255), outline=(26, 26, 30, 255))
    # замок/затворы
    d.rounded_rectangle([w // 2 - 12, body_top - 12, w // 2 + 12, body_top + 12], radius=4,
                        fill=rl + (255,), outline=rd + (255,), width=2)
    d.ellipse([w // 2 - 4, body_top - 4, w // 2 + 4, body_top + 4], fill=(24, 24, 28, 255))
    # индивидуальность по тиру
    if idx == 0:      # Common: простой ящик, деревянные вставки
        d.rectangle([x0 + 8, body_top + 10, x1 - 8, body_bot - 10], outline=(96, 72, 44, 200), width=2)
    elif idx == 1:    # Uncommon: усиливающие накладки
        for cx in range(x0 + 10, x1 - 14, 26):
            d.rectangle([cx, body_top + 12, cx + 12, body_bot - 12], fill=(74, 76, 82, 255), outline=(28, 28, 32, 255))
    elif idx == 2:    # Rare: вентиляция и экран
        for i in range(4):
            d.line([(x0 + 14, body_top + 16 + i * 8), (x0 + 52, body_top + 16 + i * 8)], fill=(26, 26, 30, 255), width=3)
        d.rectangle([x1 - 56, body_top + 14, x1 - 12, body_top + 44], fill=(12, 20, 34, 255), outline=rl + (255,), width=2)
        for i in range(3):
            d.line([(x1 - 50, body_top + 22 + i * 8), (x1 - 18, body_top + 22 + i * 8)], fill=rl + (200,), width=2)
    elif idx == 3:    # Legendary: золотая отделка и герб
        d.rounded_rectangle([x0 + 6, body_top + 8, x1 - 6, body_bot - 8], radius=4, outline=rl + (255,), width=3)
        f = font(BOLD, 30)
        d.text((w // 2, (body_top + body_bot) // 2 + 6), SYMBOL["legendary"], font=f, fill=rl + (255,), anchor="mm")
    else:             # Epic: энергетическое ядро и шипы
        for sx in (x0 + 2, x1 - 10):
            d.polygon([(sx, body_top + 10), (sx + 8, body_top - 6), (sx + 16, body_top + 10)], fill=(84, 86, 92, 255),
                      outline=(24, 24, 28, 255))
        d.ellipse([w // 2 - 22, (body_top + body_bot) // 2 - 22, w // 2 + 22, (body_top + body_bot) // 2 + 22],
                  fill=(20, 8, 32, 255), outline=rl + (255,), width=3)
        glow = radial(96, r, power=1.4)
        _layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        _layer.paste(glow, (w // 2 - 48, (body_top + body_bot) // 2 - 48), glow)
        im = Image.alpha_composite(im, _layer)
        d = ImageDraw.Draw(im)
        f = font(BOLD, 28)
        d.text((w // 2, (body_top + body_bot) // 2), "7", font=f, fill=rl + (255,), anchor="mm")
    # нижняя подсветка редкости
    gl = radial(size, r, power=2.2, scale=1.5)
    im = Image.alpha_composite(im, Image.composite(gl, Image.new("RGBA", (size, size), (0, 0, 0, 0)),
                                                   Image.new("L", (size, size), 60)))
    save(im, "cases", "case_" + name + ".png")


# ---------------------------------------------------------------- рамки редкости
def gen_frame(name, rarity, size=176):
    """Рамка редкости: картинка кейса в меню, выигранная ячейка и победитель.

    Квадратная: она накладывается и на квадратные ячейки меню (76x76), и на
    ячейку ленты (100x112): при квадратной текстуре растяжение по вертикали
    составляет всего 12% и углы не «плывут».
    """
    r, rl, rd = rarity
    w = h = size
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / float(h - 1)
        v = int(48 - 26 * t)
        d.line([(0, y), (w, y)], fill=(v, v + 1, v + 5, 218))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=12, fill=255)
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    body.paste(im, (0, 0), mask)
    im = body

    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    for i in range(34):
        gd.line([(6, 2 + i), (w - 7, 2 + i)], fill=r + (int(60 * (1 - i / 34.0) ** 1.6),))
    im = Image.alpha_composite(im, gl)

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=12, outline=r + (255,), width=3)
    d.rounded_rectangle([5, 5, w - 6, h - 6], radius=10, outline=rd + (205,), width=2)
    d.rounded_rectangle([9, 9, w - 10, h - 10], radius=8, outline=rl + (72,), width=1)
    for (cx, cy, sx, sy) in ((7, 7, 1, 1), (w - 8, 7, -1, 1), (7, h - 8, 1, -1), (w - 8, h - 8, -1, -1)):
        d.line([(cx, cy), (cx + sx * 30, cy)], fill=rl + (255,), width=3)
        d.line([(cx, cy), (cx, cy + sy * 30)], fill=rl + (255,), width=3)
    save(im, "frames", "frame_" + name + ".png")


# ---------------------------------------------------------------- кнопки
def gen_button(state, accent, w=240, h=56):
    """state: normal | hover | active. Состояния различаются яркостью,
    инсетом и наличием блика: чтобы игрок видел отклик кнопки.

    Добавлены скругление корпуса (маска), верхний глянцевый блик, золотая нить
    у акцентной кнопки и внешняя тень снизу: кнопка перестала быть плоским
    прямоугольником с обводкой.
    """
    base = (156, 24, 24) if accent else (78, 80, 88)
    light = (238, 104, 104) if accent else (156, 159, 168)
    dark = (68, 6, 6) if accent else (24, 24, 28)
    trim = (240, 202, 116, 210) if accent else (150, 156, 172, 130)

    if state == "hover":
        boost, grad_top, inset, gloss = 1.32, 1.45, 0, 120
    elif state == "active":
        boost, grad_top, inset, gloss = 0.76, 0.95, 2, 0
    else:  # normal
        boost, grad_top, inset, gloss = 1.0, 1.25, 0, 78

    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / float(h)
        k = (grad_top - 0.5 * t) * boost
        d.line([(0, y), (w, y)], fill=tuple(min(255, int(c * k)) for c in base) + (255,))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=10, fill=255)
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    body.paste(im, (0, 0), mask)
    im = body

    # глянцевый блик в верхней половине
    if gloss:
        gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        for i in range(h // 2):
            gd.line([(4, 2 + i), (w - 5, 2 + i)], fill=(255, 255, 255, int(gloss * (1 - i / (h / 2.0)) ** 2)))
        im = Image.alpha_composite(im, Image.composite(gl, Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask))

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=10, outline=light + (255,), width=2)
    d.rounded_rectangle([3 + inset, 3 + inset, w - 4 - inset, h - 4 - inset], radius=8, outline=dark + (255,), width=1)
    d.line([(12, 6 + inset), (w - 13, 6 + inset)], fill=trim, width=1)
    if state == "active":
        # «нажатие»: внутренняя тень сверху
        d.line([(7, 4), (w - 8, 4)], fill=(0, 0, 0, 140), width=2)
    save(im, "buttons", "btn_%s%s.png" % ("accent_" if accent else "", state))


# ---------------------------------------------------------------- прочее
def gen_card_slot(w=190, h=130):
    """Подложка ячейки ленты и строки пула.

    Раньше это был плоский тёмный прямоугольник с тонкой рамкой: именно он давал
    ощущение «очень грубо». Теперь: вертикальный градиент, стеклянный блик сверху,
    фаска по контуру и золотые угловые засечки.
    """
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / float(h - 1)
        v = int(36 - 22 * t)
        d.line([(0, y), (w, y)], fill=(v, v + 1, v + 5, 234))
    # скругление корпуса
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=9, fill=255)
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    body.paste(im, (0, 0), mask)
    im = body
    d = ImageDraw.Draw(im)
    # стеклянный блик сверху
    glass = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass)
    for i in range(34):
        gd.line([(5, 3 + i), (w - 6, 3 + i)], fill=(190, 206, 238, int(28 * (1 - i / 34.0) ** 2)))
    im = Image.alpha_composite(im, glass)
    d = ImageDraw.Draw(im)
    # фаска: светлая кромка сверху, тень снизу
    d.line([(10, 2), (w - 11, 2)], fill=(255, 255, 255, 52), width=1)
    d.line([(10, h - 3), (w - 11, h - 3)], fill=(0, 0, 0, 155), width=2)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=9, outline=(110, 114, 124, 255), width=2)
    d.rounded_rectangle([3, 3, w - 4, h - 4], radius=7, outline=(26, 27, 32, 215), width=1)
    # золотые угловые засечки
    for (cx, cy, sx, sy) in ((5, 5, 1, 1), (w - 6, 5, -1, 1), (5, h - 6, 1, -1), (w - 6, h - 6, -1, -1)):
        d.line([(cx, cy), (cx + sx * 13, cy)], fill=(200, 160, 74, 175), width=1)
        d.line([(cx, cy), (cx, cy + sy * 13)], fill=(200, 160, 74, 175), width=1)
    save(im, "card_slot.png")


def gen_magstar(size=64):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow = radial(size, (255, 150, 20), power=1.6)
    im = Image.alpha_composite(im, glow)
    d = ImageDraw.Draw(im)
    c = size / 2.0
    pts = []
    for i in range(10):
        a = -math.pi / 2 + math.pi * 2 * i / 10
        rad = c - 6 if i % 2 == 0 else (c - 6) * 0.45
        pts.append((c + math.cos(a) * rad, c + math.sin(a) * rad))
    d.polygon(pts, fill=(255, 168, 24, 255), outline=(120, 62, 0, 255))
    save(im, "magstar.png")


def gen_strip_frame(w=800, h=180):
    """Рамка ленты рулетки.

    Раньше: плоский прямоугольник с серой обводкой и парой насечек. Теперь:
    корпус с фаской, золотая нить, красный кант, внутренняя тень (ячейки
    «сидят» в углублении) и насечки маркера по центру.
    """
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=12, fill=(13, 14, 17, 238), outline=(96, 99, 108, 255), width=3)
    d.line([(14, 3), (w - 15, 3)], fill=(255, 255, 255, 62), width=2)
    d.line([(14, h - 4), (w - 15, h - 4)], fill=(0, 0, 0, 195), width=2)
    d.rounded_rectangle([5, 5, w - 6, h - 6], radius=9, outline=(198, 158, 72, 190), width=1)
    d.rounded_rectangle([9, 9, w - 10, h - 10], radius=7, outline=(150, 20, 22, 170), width=1)
    # внутренняя тень: лента «утоплена» в рамку
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for i in range(24):
        a = int(115 * (1 - i / 24.0) ** 1.8)
        sd.line([(12, 11 + i), (w - 13, 11 + i)], fill=(0, 0, 0, a))
        sd.line([(12, h - 12 - i), (w - 13, h - 12 - i)], fill=(0, 0, 0, a))
    im = Image.alpha_composite(im, sh)
    d = ImageDraw.Draw(im)
    # насечки маркера по центру: по ним видно, куда встанет выигрыш
    for x in (w // 2 - 1,):
        d.line([(x, 4), (x, 22)], fill=(232, 190, 96, 235), width=2)
        d.line([(x, h - 23), (x, h - 5)], fill=(232, 190, 96, 235), width=2)
    save(im, "strip_frame.png")


def gen_win_highlight(size=170):
    """Золотая вспышка под выигранной ячейкой.

    Прежнее тонкое кольцо на тёмной карточке почти не читалось. Теперь это
    тёплая заливка центра + два кольца + лучи: победившая ячейка видна сразу.
    """
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2.0
    for r in range(int(c), 0, -1):
        t = r / c
        d.ellipse([c - r, c - r, c + r, c + r], fill=(255, 206, 120, int(100 * (1 - t) ** 1.7)))
    for r in range(int(c) - 3, 0, -1):
        t = r / c
        d.ellipse([c - r, c - r, c + r, c + r], outline=(255, 236, 170, int(195 * (1 - t) ** 2)), width=2)
    for i in range(8):
        a = math.pi * 2 * i / 8 + math.pi / 8
        d.line([(c + math.cos(a) * c * 0.34, c + math.sin(a) * c * 0.34),
                (c + math.cos(a) * c * 0.96, c + math.sin(a) * c * 0.96)],
               fill=(255, 226, 150, 72), width=3)
    im = im.filter(ImageFilter.GaussianBlur(1.0))
    save(im, "win_highlight.png")


def gen_missing_icon(size=64):
    im = Image.new("RGBA", (size, size), (14, 14, 17, 255))
    d = ImageDraw.Draw(im)
    # пунктирная рамка «нет изображения»
    step = 8
    for x in range(3, size - 3, step * 2):
        d.line([(x, 3), (min(x + step, size - 4), 3)], fill=(120, 122, 128, 255), width=2)
        d.line([(x, size - 4), (min(x + step, size - 4), size - 4)], fill=(120, 122, 128, 255), width=2)
    for y in range(3, size - 3, step * 2):
        d.line([(3, y), (3, min(y + step, size - 4))], fill=(120, 122, 128, 255), width=2)
        d.line([(size - 4, y), (size - 4, min(y + step, size - 4))], fill=(120, 122, 128, 255), width=2)
    d.text((size // 2, size // 2), "?", font=font(BOLD, 34), fill=(150, 152, 158, 255), anchor="mm")
    save(im, "icons", "icon_missing.png")


def gen_pointer(w=52, h=26):
    """Указатель ленты.

    Теперь он стоит НАД лентой остриём вниз (раньше висел под лентой и показывал
    в пустоту), поэтому получил свечение, золотую кромку и объёмные грани.
    """
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(halo).polygon([(6, 1), (w - 7, 1), (w // 2, h - 1)], fill=(255, 92, 60, 95))
    im = Image.alpha_composite(im, halo.filter(ImageFilter.GaussianBlur(3.2)))
    d = ImageDraw.Draw(im)
    d.polygon([(7, 2), (w - 8, 2), (w // 2, h - 2)], fill=(198, 24, 26, 255), outline=(24, 24, 28, 255))
    d.line([(7, 2), (w - 8, 2)], fill=(246, 214, 130, 255), width=3)
    d.line([(9, 5), (w // 2, h - 5)], fill=(255, 156, 126, 130), width=1)
    d.line([(w - 10, 5), (w // 2, h - 5)], fill=(118, 12, 12, 165), width=1)
    save(im, "pointer.png")


def gen_kind_icons():
    """Иконки категорий: пиктограммы, а не буквы.

    Раньше это были буквы (W/T/AR/…): их приходилось «читать», а для баффов и очков
    навыков они и вовсе смотрелись как заглушки. Теперь это языконейтральные
    пиктограммы: в интерфейсе нет ни буквенных подписей, ни пустых квадратов.
    В игре для предметов сначала берётся настоящая иконка из атласа NGUI,
    пиктограмма категории: фолбэк (и постоянная иконка для баффов/SP/зомби).
    """
    COL = {"weapon": (216, 76, 72), "tool": (214, 152, 86), "armor": (150, 205, 208),
           "ammo": (226, 180, 72), "consumable": (96, 206, 130), "mod": (130, 178, 232),
           "resource": (188, 182, 128), "sp": (234, 226, 118), "buff": (186, 130, 234),
           "zombie": (200, 72, 72)}
    BG = (14, 14, 17, 255)
    S = 64

    def new():
        im = Image.new("RGBA", (S, S), BG)
        d = ImageDraw.Draw(im)
        return im, d

    def badge(d, col):
        d.rounded_rectangle([2, 2, S - 3, S - 3], radius=9, outline=col + (255,), width=3)

    def star(d, cx, cy, r_out, r_in, col, points=5):
        import math
        pts = []
        for i in range(points * 2):
            a = -math.pi / 2 + i * math.pi / points
            r = r_out if i % 2 == 0 else r_in
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=col + (255,))

    def gear(d, cx, cy, r_out, r_in, hub, col, teeth=8):
        import math
        pts = []
        for i in range(teeth * 2):
            a = i * math.pi / teeth
            r = r_out if i % 2 == 0 else r_in
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=col + (255,))
        d.ellipse([cx - hub, cy - hub, cx + hub, cy + hub], fill=BG)

    # --- предметные категории ---
    im, d = new(); c = COL["weapon"]; badge(d, c)
    d.rectangle([12, 29, 45, 35], fill=c + (255,))          # ствольная коробка
    d.rectangle([45, 30, 55, 34], fill=c + (255,))          # ствол
    d.polygon([(16, 35), (23, 35), (21, 45), (16, 45)], fill=c + (255,))   # рукоять
    d.polygon([(26, 35), (34, 35), (32, 46), (26, 46)], fill=c + (255,))   # магазин
    d.polygon([(6, 25), (12, 25), (12, 35), (6, 35)], fill=c + (255,))     # приклад
    save(im, "icons", "icon_weapon.png")

    im, d = new(); c = COL["tool"]; badge(d, c)
    d.ellipse([15, 8, 43, 36], outline=c + (255,), width=6)               # зев ключа
    d.polygon([(27, 32), (35, 32), (39, 55), (23, 55)], fill=c + (255,))  # ручка
    save(im, "icons", "icon_tool.png")

    im, d = new(); c = COL["armor"]; badge(d, c)
    d.polygon([(32, 8), (54, 16), (52, 40), (32, 56), (12, 40), (10, 16)], fill=c + (255,))
    d.polygon([(32, 15), (47, 20), (46, 37), (32, 48), (18, 37), (17, 20)], fill=BG)
    d.polygon([(32, 20), (42, 23), (41, 35), (32, 43), (23, 35), (22, 23)], fill=c + (255,))
    save(im, "icons", "icon_armor.png")

    im, d = new(); c = COL["ammo"]; badge(d, c)
    d.polygon([(23, 28), (41, 28), (32, 9)], fill=c + (255,))             # носик
    d.rounded_rectangle([23, 26, 41, 54], radius=3, fill=c + (255,))      # гильза
    d.rectangle([23, 44, 41, 47], fill=BG)                                # закраина
    save(im, "icons", "icon_ammo.png")

    im, d = new(); c = COL["consumable"]; badge(d, c)
    d.rectangle([26, 10, 38, 54], fill=c + (255,))                        # крест
    d.rectangle([12, 24, 52, 36], fill=c + (255,))
    save(im, "icons", "icon_consumable.png")

    im, d = new(); c = COL["mod"]; badge(d, c)
    gear(d, 32, 32, 27, 20, 8, c, teeth=8)
    save(im, "icons", "icon_mod.png")

    im, d = new(); c = COL["resource"]; badge(d, c)
    d.polygon([(8, 44), (56, 44), (51, 54), (13, 54)], fill=c + (255,))   # слитки штабелем
    d.polygon([(13, 33), (51, 33), (46, 43), (18, 43)], fill=c + (255,))
    d.polygon([(18, 22), (46, 22), (41, 32), (23, 32)], fill=c + (255,))
    save(im, "icons", "icon_resource.png")

    # --- особые категории ---
    im, d = new(); c = COL["sp"]; badge(d, c)
    star(d, 32, 32, 24, 10, c)
    save(im, "icons", "icon_sp.png")

    im, d = new(); c = COL["buff"]; badge(d, c)
    d.polygon([(32, 9), (50, 29), (41, 29), (41, 54), (23, 54), (23, 29), (14, 29)], fill=c + (255,))
    save(im, "icons", "icon_buff.png")

    im, d = new(); c = COL["zombie"]; badge(d, c)
    d.ellipse([14, 10, 50, 44], fill=c + (255,))                          # череп
    d.rectangle([22, 40, 42, 54], fill=c + (255,))                        # челюсть
    d.ellipse([21, 22, 29, 31], fill=BG)                                  # глазницы
    d.ellipse([35, 22, 43, 31], fill=BG)
    d.polygon([(30, 34), (34, 34), (32, 40)], fill=BG)                    # нос
    save(im, "icons", "icon_zombie.png")


# ---------------------------------------------------------------- панели редкости
def gen_rarity_panel(name, rarity, size=160):
    """Панель 9-slice в цвете редкости: фон выбранной строки, области содержимого
    кейса и экрана выигрыша.

    Раньше это была почти чёрная заливка с одной цветной обводкой. Теперь:
    градиентный корпус, цветное свечение сверху, трёхслойная рамка (цвет редкости
    / тёмная фаска / светлый кант) и угловые скобки.
    """
    r, rl, rd = rarity
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(size):
        t = y / float(size - 1)
        v = int(34 - 20 * t)
        d.line([(0, y), (size, y)], fill=(v, v + 1, v + 5, 242))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=14, fill=255)
    body = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    body.paste(im, (0, 0), mask)
    im = body

    # цветное свечение сверху: панель «подсвечена» своей редкостью
    gl = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    for i in range(44):
        gd.line([(4, 2 + i), (size - 5, 2 + i)], fill=r + (int(50 * (1 - i / 44.0) ** 1.6),))
    im = Image.alpha_composite(im, gl)

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=14, outline=r + (255,), width=3)
    d.rounded_rectangle([5, 5, size - 6, size - 6], radius=10, outline=rd + (205,), width=2)
    d.rounded_rectangle([9, 9, size - 10, size - 10], radius=8, outline=rl + (72,), width=1)
    d.line([(18, 8), (size - 19, 8)], fill=(255, 255, 255, 62), width=1)
    for (cx, cy, sx, sy) in ((9, 9, 1, 1), (size - 10, 9, -1, 1), (9, size - 10, 1, -1), (size - 10, size - 10, -1, -1)):
        d.line([(cx, cy), (cx + sx * 24, cy)], fill=rl + (255,), width=3)
        d.line([(cx, cy), (cx, cy + sy * 24)], fill=rl + (255,), width=3)
    save(im, "panels", "panel_" + name + ".png")


# ---------------------------------------------------------------- строки кейсов
def gen_row(state, w=256, h=110):
    """Фон строки кейса: normal / selected / locked (недоступен).

    Раньше: плоская заливка с одной обводкой. Теперь градиент, верхний блик в
    цвете состояния и внутренняя фаска: строки меню перестают сливаться в полосу.
    """
    if state == "selected":
        top, bot = (46, 41, 26), (26, 23, 17)
        border, inner, bar, glow = (232, 196, 96, 255), (122, 98, 46, 205), (255, 202, 82, 255), (255, 208, 112, 46)
    elif state == "locked":
        top, bot = (27, 27, 30), (16, 16, 18)
        border, inner, bar, glow = (58, 59, 64, 255), (30, 30, 34, 170), (108, 54, 54, 225), (120, 120, 130, 16)
    else:
        top, bot = (34, 35, 40), (20, 21, 25)
        border, inner, bar, glow = (88, 91, 100, 255), (44, 45, 51, 185), None, (176, 186, 210, 22)

    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / float(h - 1)
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=col + (246,))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=11, fill=255)
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    body.paste(im, (0, 0), mask)
    im = body

    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    for i in range(32):
        gd.line([(6, 2 + i), (w - 7, 2 + i)], fill=glow[:3] + (int(glow[3] * (1 - i / 32.0) ** 1.6),))
    im = Image.alpha_composite(im, gl)

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=11, outline=border, width=2)
    d.rounded_rectangle([4, 4, w - 5, h - 5], radius=9, outline=inner, width=1)
    if bar is not None:
        d.rounded_rectangle([3, 7, 10, h - 8], radius=3, fill=bar)
    d.line([(16, 8), (w - 17, 8)], fill=(255, 255, 255, 34), width=1)
    save(im, "rows", "row_" + state + ".png")


# ---------------------------------------------------------------- подсветка ленты
def gen_strip_glow(w=512, h=256):
    """Гало вокруг ленты рулетки.

    Рисуется ДО ленты и чуть больше неё, поэтому профиль альфы подобран так,
    чтобы у самой кромки рамки гало было ярким, а к внешнему краю и к центру
    угасало: центр всё равно закрыт лентой, но прозрачный центр: страховка
    от «заливки» ячеек, если пропорции окна изменятся.
    """
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    R = 54
    for i in range(R):
        a = int(118 * math.sin(math.pi * i / R) ** 1.4)
        d.rounded_rectangle([i, i, w - 1 - i, h - 1 - i], radius=max(4, 34 - i // 2),
                            outline=(255, 186, 92, a), width=2)
    im = im.filter(ImageFilter.GaussianBlur(7.0))
    save(im, "strip_glow.png")


def main():
    for d in ("cases", "tokens", "frames", "buttons", "panels", "rows"):
        os.makedirs(os.path.join(BASE, d), exist_ok=True)
    gen_background()
    gen_pointer()
    gen_kind_icons()
    gen_missing_icon()
    gen_card_slot()
    gen_magstar()
    gen_strip_frame()
    gen_strip_glow()
    gen_win_highlight()
    for st in ("normal", "selected", "locked"):
        gen_row(st)
    for name, r, rl, rd in RARITY:
        gen_rarity_panel(name, (r, rl, rd))
    for i, (name, r, rl, rd) in enumerate(RARITY):
        if GENERATE_PROCEDURAL_CASE_TOKEN:
            gen_token((r, rl, rd), name)
            gen_case(i, name, (r, rl, rd))
        gen_frame(name, (r, rl, rd))
    for state in ("normal", "hover", "active"):
        gen_button(state, False)
        gen_button(state, True)

    # --- проверка результата ---
    print("=" * 72)
    print("Сгенерированные ресурсы (", len(written), "):")
    total = 0
    bad = []
    for rel, size, mode in written:
        p = os.path.join(BASE, rel)
        sz = os.path.getsize(p)
        total += sz
        ok = mode == "RGBA" and sz > 0
        # проверка альфа-канала
        im = Image.open(p)
        has_alpha = im.mode == "RGBA" and im.getchannel("A").getextrema() != (255, 255)
        if not ok:
            bad.append(rel)
        print("  %-34s %-10s %-5s %7d Б  alpha=%s" % (rel, "%dx%d" % size, mode, sz, has_alpha))
    print("-" * 72)
    # контроль: состояния кнопок обязаны различаться побайтово
    import hashlib
    for pref in ("btn_", "btn_accent_"):
        hs = {}
        for st in ("normal", "hover", "active"):
            p = os.path.join(BASE, "buttons", "%s%s.png" % (pref, st))
            hs[st] = hashlib.md5(open(p, "rb").read()).hexdigest()[:10] if os.path.exists(p) else "MISSING"
        uniq = len(set(hs.values()))
        print("%-14s normal=%s hover=%s active=%s -> уникальных: %d/3" % (pref, hs["normal"], hs["hover"], hs["active"], uniq))
        if uniq < 3:
            bad.append(pref + "* (состояния не различаются)")
    print("-" * 72)
    print("итого: %.1f КБ, проблем: %d" % (total / 1024.0, len(bad)))
    if bad:
        print("ПРОБЛЕМЫ:", bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
