# -*- coding: utf-8 -*-
"""Ассеты нативного XUi-окна CasesMod (UIAtlases/CaseUiAtlas).

Рисует служебные спрайты в стиле макета A: тёмная сталь, янтарное действие,
тонкие светлые канты. Кейсы и жетоны берутся из art/by-tier и ужимаются.
Запуск: python scripts/gen_ui_atlas.py
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod")
OUT = os.path.join(MOD, "UIAtlases", "CaseUiAtlas")
ART = os.path.join(ROOT, "art", "by-tier")
os.makedirs(OUT, exist_ok=True)


def rgba(c):
    return tuple(c)


def panel(w, h, fill, border, top=None, bottom=None):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], fill=fill)
    if border:
        d.rectangle([0, 0, w - 1, h - 1], outline=border)
    if top:
        d.line([(1, 1), (w - 2, 1)], fill=top)
    if bottom:
        d.line([(1, h - 2), (w - 2, h - 2)], fill=bottom)
    return im


def gradient(w, h, stops):
    """Вертикальный градиент по списку (доля, цвет)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        t = y / max(1, h - 1)
        # найти отрезок
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                k = 0 if t1 == t0 else (t - t0) / (t1 - t0)
                c = tuple(int(round(c0[j] + (c1[j] - c0[j]) * k)) for j in range(4))
                break
        else:
            c = stops[-1][1]
        for x in range(w):
            px[x, y] = c
    return im


def save(im, name):
    im.save(os.path.join(OUT, name + ".png"))


# --- панели ---
save(panel(64, 64, (18, 22, 27, 236), (255, 255, 255, 34), (255, 255, 255, 52), (0, 0, 0, 140)), "ui_panel")
save(panel(96, 96, (14, 18, 22, 250), (255, 255, 255, 58), None, (0, 0, 0, 150)), "ui_plate")
save(panel(48, 48, (24, 29, 35, 238), (255, 255, 255, 26), (255, 255, 255, 40), None), "ui_chip")
save(panel(48, 48, (23, 28, 34, 255), (255, 255, 255, 16), (255, 255, 255, 22), (0, 0, 0, 120)), "ui_cell")
save(panel(64, 64, (8, 10, 13, 250), (255, 255, 255, 30), (255, 255, 255, 30), (0, 0, 0, 200)), "ui_rail")
save(panel(32, 32, (255, 176, 58, 255), (255, 225, 168, 255), (255, 235, 190, 255), (120, 60, 10, 255)), "ui_key")

# --- кнопки ---
def button(w, h, stops, border, top, bottom):
    im = gradient(w, h, stops)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=border)
    d.line([(1, 1), (w - 2, 1)], fill=top)
    d.line([(1, h - 2), (w - 2, h - 2)], fill=bottom)
    return im


save(button(96, 64, [(0.0, (255, 200, 100, 255)), (0.45, (255, 176, 58, 255)), (1.0, (222, 128, 22, 255))],
            (255, 212, 137, 255), (255, 226, 168, 255), (166, 92, 12, 255)), "ui_button")
save(panel(96, 64, (120, 82, 34, 255), (255, 200, 120, 90), (255, 210, 140, 120), (60, 38, 12, 255)), "ui_button_off")

# --- линии и указатель ---
save(Image.new("RGBA", (4, 4), (255, 255, 255, 255)), "ui_line")

tip = Image.new("RGBA", (28, 16), (0, 0, 0, 0))
d = ImageDraw.Draw(tip)
d.polygon([(0, 0), (27, 0), (14, 15)], fill=(255, 176, 58, 255))
save(tip, "ui_tip_down")
save(tip.transpose(Image.FLIP_TOP_BOTTOM), "ui_tip_up")

# --- затенение сцены: радиальный градиент ---
W, H = 512, 288
sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
px = sc.load()
for y in range(H):
    for x in range(W):
        dx = (x - W / 2) / (W / 2)
        dy = (y - H / 2) / (H / 2)
        r = (dx * dx + dy * dy) ** 0.5
        a = int(max(0, min(1, (r - 0.25) / 0.75)) ** 0.9 * 90) + 150
        px[x, y] = (5, 7, 9, min(250, a))
save(sc, "ui_scrim")

# --- кейсы и жетоны в атлас ---
for tier in ("common", "uncommon", "rare", "legendary", "epic"):
    src = Image.open(os.path.join(ART, "case_%s.png" % tier)).convert("RGBA")
    src.thumbnail((512, 512), Image.LANCZOS)
    canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    canvas.paste(src, ((512 - src.width) // 2, (512 - src.height) // 2), src)
    save(canvas, "case_%s" % tier)

    tok = Image.open(os.path.join(ART, "token_%s.png" % tier)).convert("RGBA")
    tok.thumbnail((256, 256), Image.LANCZOS)
    tc = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    tc.paste(tok, ((256 - tok.width) // 2, (256 - tok.height) // 2), tok)
    save(tc, "token_%s" % tier)


# --- затемнение краёв ленты: прячет вылезающие за полосу ячейки ---
def fade(w, h, left_to_right):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for x in range(w):
        t = x / max(1, w - 1)
        if not left_to_right:
            t = 1.0 - t
        a = int(round(255 * (1.0 - t) ** 1.2))
        for y in range(h):
            px[x, y] = (8, 10, 13, a)
    return im


save(fade(150, 236, True), "ui_fade_l")
save(fade(150, 236, False), "ui_fade_r")

# --- оформление 3.0: логотип, иконки вкладок и карточки контрактов ---
def load_font(size, bold=True):
    names = ("impact.ttf", "arialbd.ttf", "arial.ttf") if bold else ("arial.ttf",)
    for name in names:
        path = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


logo = Image.new("RGBA", (480, 150), (0, 0, 0, 0))
d = ImageDraw.Draw(logo)
# Корона: три зубца с шарами, как на референсе.
crown = [(54, 66), (54, 24), (86, 48), (112, 8), (142, 48), (174, 18), (174, 66)]
d.polygon(crown, fill=(255, 186, 62, 255), outline=(255, 232, 170, 255))
for cx, cy in ((54, 24), (112, 8), (174, 18)):
    d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(255, 232, 170, 255))
d.rectangle((50, 64, 178, 78), fill=(216, 138, 28, 255))
f = load_font(58)
d.text((16, 82), "CASE", font=f, fill=(12, 10, 8, 255), stroke_width=2, stroke_fill=(255, 196, 96, 255))
d.text((16, 118), "ROULETTE", font=load_font(42), fill=(255, 186, 62, 255), stroke_width=1, stroke_fill=(12, 10, 8, 255))
save(logo, "ui_logo")


def icon_sprite(name, draw_fn):
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im))
    save(im, name)


def icon_roulette(dr):
    dr.ellipse((8, 8, 56, 56), outline=(255, 200, 118, 255), width=4)
    for a in range(0, 360, 60):
        import math
        r = math.radians(a)
        dr.line((32, 32, 32 + 22 * math.cos(r), 32 + 22 * math.sin(r)), fill=(255, 200, 118, 255), width=3)
    dr.ellipse((25, 25, 39, 39), fill=(255, 186, 62, 255))


def icon_contracts(dr):
    dr.polygon([(20, 12), (44, 12), (50, 30), (36, 52), (22, 30)], fill=(255, 196, 96, 255))
    dr.line((20, 12, 14, 8), fill=(255, 232, 170, 255), width=4)
    dr.line((44, 12, 50, 8), fill=(255, 232, 170, 255), width=4)


def icon_exchange(dr):
    dr.line((8, 24, 46, 24), fill=(255, 200, 118, 255), width=5)
    dr.polygon([(46, 24), (36, 16), (36, 32)], fill=(255, 200, 118, 255))
    dr.line((56, 42, 18, 42), fill=(255, 200, 118, 255), width=5)
    dr.polygon([(18, 42), (28, 34), (28, 50)], fill=(255, 200, 118, 255))


def icon_collection(dr):
    dr.polygon([(32, 8), (54, 20), (54, 44), (32, 56), (10, 44), (10, 20)],
               outline=(255, 200, 118, 255), width=4)
    dr.line((10, 20, 32, 32, 54, 20), fill=(255, 200, 118, 255), width=3)
    dr.line((32, 32, 32, 56), fill=(255, 200, 118, 255), width=3)


def icon_stats(dr):
    for x, h in ((12, 20), (26, 34), (40, 26), (54, 46)):
        dr.rectangle((x, 56 - h, x + 8, 56), fill=(255, 200, 118, 255))


def icon_settings(dr):
    import math
    pts = []
    for i in range(8):
        a = i * math.pi / 4
        pts.append((32 + 24 * math.cos(a), 32 + 24 * math.sin(a)))
    dr.polygon(pts, outline=(255, 200, 118, 255))
    dr.ellipse((22, 22, 42, 42), outline=(255, 200, 118, 255), width=4)


for name, fn in (("icon_roulette", icon_roulette), ("icon_contracts", icon_contracts),
                 ("icon_exchange", icon_exchange), ("icon_collection", icon_collection),
                 ("icon_stats", icon_stats), ("icon_settings", icon_settings)):
    icon_sprite(name, fn)

# Карточки и панели макета 3.0.
save(panel(96, 96, (18, 22, 28, 238), (255, 255, 255, 28), (255, 255, 255, 44), None), "ui_card")
save(panel(96, 96, (44, 30, 12, 248), (255, 190, 86, 220), (255, 222, 158, 220), (120, 64, 12, 200)), "ui_card_sel")
save(panel(96, 96, (12, 15, 20, 246), (255, 255, 255, 36), (255, 200, 118, 80), (0, 0, 0, 180)), "ui_detail")
save(panel(96, 96, (16, 20, 26, 244), (255, 255, 255, 24), (255, 255, 255, 32), None), "ui_tile")
save(panel(96, 16, (8, 10, 13, 255), (255, 255, 255, 24), None, None), "ui_bar_bg")
save(panel(96, 16, (255, 182, 58, 255), (255, 226, 160, 255), (255, 238, 190, 255), None), "ui_bar_fill")

print("готово:", OUT)
for f in sorted(os.listdir(OUT)):
    print("  ", f)
