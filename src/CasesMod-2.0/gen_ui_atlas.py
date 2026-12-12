# -*- coding: utf-8 -*-
"""Ассеты нативного XUi-окна CasesMod (UIAtlases/CaseUiAtlas).

Рисует служебные спрайты, иконки и логотип в едином стиле 3.0
(референс: Охотник за удачей_ контракты рулетки.png).
Кейсы и жетоны берутся из art/by-tier и ужимаются.
"""
import math
import os
import random
import shutil
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MOD = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod")
OUT = os.path.join(MOD, "UIAtlases", "CaseUiAtlas")
SRC_OUT = os.path.join(ROOT, "src", "CasesMod-2.0", "ModFiles", "UIAtlases", "CaseUiAtlas")
ART = os.path.join(ROOT, "art", "by-tier")
os.makedirs(OUT, exist_ok=True)
os.makedirs(SRC_OUT, exist_ok=True)


def save(im, name):
    p = os.path.join(OUT, name + ".png")
    im.save(p)
    shutil.copy2(p, os.path.join(SRC_OUT, name + ".png"))


def save_bg_hall():
    """Фоновый арт зала: генерится вне игры, здесь только ужимается и темнится."""
    src = os.path.join(ROOT, "art", "bg_hall.png")
    if not os.path.isfile(src):
        print("нет art/bg_hall.png: фон окна останется без арта")
        return
    # Ровно размер окна: без лишнего ресемплинга и без сдвига композиции.
    W, H = 1832, 1028
    im = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    # Тёмный низ и края: текст и панели должны читаться поверх арта.
    veil = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vp = veil.load()
    for y in range(H):
        t = y / float(H - 1)
        a = int(60 + 120 * max(0.0, (t - 0.35) / 0.65))
        for x in range(W):
            vp[x, y] = (4, 4, 10, a)
    im = Image.alpha_composite(im.convert("RGBA"), veil)
    edge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ed = ImageDraw.Draw(edge)
    for i in range(120):
        k = int(3 * (120 - i))
        ed.rectangle([i, 0, W - 1 - i, H - 1], outline=(0, 0, 0, min(180, k)), width=1)
    im = Image.alpha_composite(im, edge)
    save(im.convert("RGB"), "ui_bg_hall")


def lerp_color(c0, c1, t):
    return tuple(int(round(c0[i] + (c1[i] - c0[i]) * t)) for i in range(4))


def vgrad(w, h, stops):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = stops[-1][1]
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                k = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                c = lerp_color(c0, c1, k)
                break
        for x in range(w):
            px[x, y] = c
    return im


def panel(w, h, stops, border, top=None, bottom=None, corner_gold=False, radius=4, border_width=2):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grad = vgrad(w, h, stops)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    im.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(im)
    if border:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, outline=border, width=border_width)
    if top:
        d.line([(radius + 1, 2), (w - radius - 2, 2)], fill=top)
    if bottom:
        d.line([(radius + 1, h - 3), (w - radius - 2, h - 3)], fill=bottom)
    if corner_gold:
        g = (224, 168, 72, 230)
        g2 = (255, 224, 152, 200)
        ln = 16
        # 4 уголка внутри рамки 9-среза
        for sx, sy, dx, dy in (
            (1, 1, 1, 1),
            (w - 2, 1, -1, 1),
            (1, h - 2, 1, -1),
            (w - 2, h - 2, -1, -1),
        ):
            d.line([(sx, sy), (sx + dx * ln, sy)], fill=g, width=2)
            d.line([(sx, sy), (sx, sy + dy * ln)], fill=g, width=2)
            d.point((sx + dx, sy + dy), fill=g2)
    return im


def load_font(size, bold=True):
    names = ("arialbd.ttf", "segoeuib.ttf", "impact.ttf", "arial.ttf") if bold else ("arial.ttf", "segoeui.ttf")
    for name in names:
        path = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


# --- основные панели и рамки 3.0 ---
save(
    panel(128, 128, [(0.0, (20, 25, 35, 248)), (0.45, (13, 17, 25, 250)), (1.0, (8, 11, 16, 252))],
          (56, 64, 78, 230), top=(255, 255, 255, 42), bottom=(0, 0, 0, 210), corner_gold=False, radius=16, border_width=2),
    "ui_window",
)
save(
    panel(96, 96, [(0.0, (24, 30, 41, 246), ), (1.0, (14, 18, 25, 250))],
          (56, 64, 78, 200), top=(255, 255, 255, 46), bottom=(0, 0, 0, 170), radius=12),
    "ui_plate",
)
save(
    panel(96, 96, [(0.0, (23, 28, 39, 246)), (0.5, (16, 20, 29, 248)), (1.0, (10, 13, 19, 250))],
          (56, 64, 78, 215), top=(255, 255, 255, 34), bottom=(0, 0, 0, 190), corner_gold=False, radius=14, border_width=2),
    "ui_detail",
)
save(
    panel(64, 64, [(0.0, (26, 32, 43, 240)), (1.0, (17, 21, 29, 246))],
          (54, 62, 76, 200), top=(255, 255, 255, 40), bottom=(0, 0, 0, 150), radius=12),
    "ui_panel",
)
save(
    panel(96, 64, [(0.0, (24, 29, 39, 242)), (1.0, (14, 18, 25, 248))],
          (54, 62, 76, 195), top=(255, 255, 255, 36), bottom=(0, 0, 0, 150), radius=12),
    "ui_tile",
)
# Подложка под иконку категории (контракты) и под арт обмена: тёмный
# скруглённый квадрат со светлой рамкой. Цвет акцента даёт полоска слева,
# а не тинт: NGUI умножает цвет, и тёмная подложка от тинта только чернеет.
save(
    panel(96, 96, [(0.0, (26, 32, 43, 235)), (1.0, (12, 16, 22, 242))],
          (255, 255, 255, 55), top=(255, 255, 255, 45), bottom=(0, 0, 0, 70), radius=12),
    "ui_icon_tile",
)
save(
    panel(96, 48, [(0.0, (32, 37, 47, 238)), (1.0, (20, 24, 32, 246))],
          (70, 80, 98, 200), top=(255, 255, 255, 40), bottom=(0, 0, 0, 120), radius=22),
    "ui_chip",
)
save(
    panel(64, 64, [(0.0, (24, 30, 40, 252)), (1.0, (17, 21, 29, 255))],
          (50, 58, 72, 190), top=(255, 255, 255, 26), bottom=(0, 0, 0, 140), radius=10),
    "ui_cell",
)
save(
    panel(64, 64, [(0.0, (9, 11, 16, 252)), (0.5, (7, 9, 13, 252)), (1.0, (10, 12, 17, 252))],
          (46, 52, 64, 190), top=(255, 255, 255, 26), bottom=(0, 0, 0, 120), radius=12),
    "ui_rail",
)
save(
    panel(32, 32, [(0.0, (255, 194, 78, 255)), (1.0, (214, 134, 22, 255))],
          (255, 226, 168, 255), top=(255, 240, 200, 255), bottom=(120, 60, 10, 255), radius=4),
    "ui_key",
)

# --- карточки контрактов / наград ---
save(
    panel(128, 96, [(0.0, (28, 34, 46, 240)), (1.0, (16, 20, 29, 246))],
          (54, 62, 76, 195), top=(255, 255, 255, 38), bottom=(0, 0, 0, 155), radius=12),
    "ui_card",
)
save(
    panel(128, 96, [(0.0, (38, 46, 60, 246)), (0.55, (28, 34, 45, 248)), (1.0, (20, 24, 32, 250))],
          (112, 150, 200, 235), top=(200, 220, 245, 220), bottom=(30, 40, 55, 220), radius=12, border_width=2),
    "ui_card_sel",
)

# --- вкладки шапки ---
save(
    panel(128, 72, [(0.0, (44, 52, 66, 248)), (0.55, (32, 38, 49, 248)), (1.0, (22, 26, 34, 250))],
          (120, 150, 190, 240), top=(210, 226, 246, 200), bottom=(0, 0, 0, 120), radius=10),
    "ui_tab_on",
)
save(
    panel(128, 72, [(0.0, (18, 22, 30, 120)), (1.0, (11, 14, 20, 140))],
          (0, 0, 0, 0), top=(0, 0, 0, 0), bottom=(0, 0, 0, 0), radius=10),
    "ui_tab_off",
)
# Полоса вкладок шапки: одна подложка на все шесть, чтобы не было щелей.
save(
    panel(512, 96, [(0.0, (28, 33, 42, 240)), (0.55, (20, 24, 31, 244)), (1.0, (14, 17, 22, 248))],
          (46, 52, 64, 180), top=(255, 255, 255, 30), bottom=(0, 0, 0, 150), radius=12),
    "ui_tabbar",
)

# --- неоновая панель (сайдбар, нижняя полоса) ---
save(
    panel(96, 96, [(0.0, (24, 28, 36, 206)), (0.6, (16, 19, 26, 214)), (1.0, (11, 13, 18, 222))],
          (56, 64, 78, 215), top=(255, 255, 255, 34), bottom=(0, 0, 0, 190),
          corner_gold=False, radius=14, border_width=2),
    "ui_neon_panel",
)
# --- золотая карточка шанса и красный бейдж ---
save(
    panel(128, 96, [(0.0, (34, 30, 22, 250)), (0.5, (24, 21, 16, 252)), (1.0, (16, 14, 11, 254))],
          (196, 150, 70, 235), top=(255, 214, 140, 160), bottom=(0, 0, 0, 200), radius=14),
    "ui_chance",
)
save(
    panel(64, 64, [(0.0, (255, 104, 92, 255)), (1.0, (186, 34, 34, 255))],
          (255, 196, 186, 255), top=(255, 210, 200, 245), bottom=(118, 14, 14, 235), radius=10),
    "ui_badge",
)


# --- рамки ячеек по категории награды ---
def cell_frame(rgb, w=96, h=96, radius=12):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=radius, outline=(rgb[0], rgb[1], rgb[2], 110), width=5)
    d.rounded_rectangle([2, 2, w - 3, h - 3], radius=radius, outline=(rgb[0], rgb[1], rgb[2], 255), width=2)
    d.rounded_rectangle([6, 6, w - 7, h - 7], radius=radius - 3, outline=(0, 0, 0, 110), width=2)
    return im


save(
    panel(96, 96, [(0.0, (40, 46, 58, 150)), (0.55, (30, 35, 45, 90)), (1.0, (22, 26, 34, 110))],
          (210, 224, 245, 255), top=(235, 242, 252, 220), bottom=(120, 136, 160, 220),
          radius=12, border_width=3),
    "ui_cell_pointer",
)

for cat, rgb in (
    ("weapon", (168, 92, 255)),
    ("armor", (94, 164, 255)),
    ("ammo", (255, 186, 62)),
    ("resource", (108, 214, 140)),
    ("mod", (238, 120, 255)),
    ("consumable", (86, 212, 214)),
    ("special", (255, 214, 120)),
    ("zombie", (255, 96, 96)),
):
    save(cell_frame(rgb), "ui_cell_" + cat)

# --- кнопки ---
save(
    panel(128, 64, [(0.0, (244, 192, 82, 255)), (0.45, (218, 146, 30, 255)), (1.0, (172, 100, 14, 255))],
          (255, 222, 142, 255), top=(255, 240, 192, 240), bottom=(116, 62, 8, 240), radius=8),
    "ui_button",
)
save(
    panel(128, 64, [(0.0, (32, 38, 49, 240)), (1.0, (20, 24, 32, 246))],
          (54, 62, 76, 185), top=(255, 255, 255, 40), bottom=(0, 0, 0, 160), radius=10),
    "ui_button_off",
)
save(
    panel(128, 64, [(0.0, (34, 40, 51, 242)), (1.0, (22, 26, 34, 246))],
          (64, 74, 90, 215), top=(255, 255, 255, 40), bottom=(0, 0, 0, 170), radius=10),
    "ui_btn_sec",
)

# --- прогресс-бары ---
save(
    panel(64, 24, [(0.0, (9, 11, 16, 255)), (1.0, (14, 17, 24, 255))],
          (52, 60, 76, 180), top=(0, 0, 0, 180), bottom=(255, 255, 255, 24), radius=4),
    "ui_bar_bg",
)
save(
    vgrad(128, 24, [(0.0, (255, 224, 108, 255)), (0.45, (255, 184, 42, 255)), (1.0, (218, 130, 16, 255))]),
    "ui_bar_fill",
)

# --- линии, указатели и свечение ---
save(Image.new("RGBA", (4, 4), (255, 255, 255, 255)), "ui_line")

tip = Image.new("RGBA", (56, 32), (0, 0, 0, 0))
td = ImageDraw.Draw(tip)
td.polygon([(2, 0), (54, 0), (28, 30)], fill=(255, 188, 64, 255))
tip = tip.resize((28, 16), Image.LANCZOS)
save(tip, "ui_tip_down")
save(tip.transpose(Image.FLIP_TOP_BOTTOM), "ui_tip_up")


# --- затемнение сцены ---
W, H = 512, 288
sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
px = sc.load()
for y in range(H):
    for x in range(W):
        dx = (x - W / 2) / (W / 2)
        dy = (y - H / 2) / (H / 2)
        r = math.sqrt(dx * dx + dy * dy)
        a = int(max(0.0, min(1.0, (r - 0.2) / 0.8)) ** 0.9 * 65) + 175
        px[x, y] = (6, 8, 12, min(246, a))
save(sc, "ui_scrim")

# --- затемнение краёв ленты ---
def fade(w, h, left_to_right):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fpx = im.load()
    for x in range(w):
        t = x / max(1, w - 1)
        if not left_to_right:
            t = 1.0 - t
        a = int(round(250 * (1.0 - t) ** 1.35))
        for y in range(h):
            fpx[x, y] = (9, 11, 16, a)
    return im


save(fade(180, 232, True), "ui_fade_l")
save(fade(180, 232, False), "ui_fade_r")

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

# --- логотип CASE ROULETTE (суперсэмплинг 2x, корона + вспышка + чёткий текст) ---
logo = Image.new("RGBA", (680, 420), (0, 0, 0, 0))
ld = ImageDraw.Draw(logo)
# Солнечные лучи за логотипом
cx, cy = 260, 150
for a_deg in range(-150, 40, 28):
    rad = math.radians(a_deg)
    r1, r2 = 60, 185
    p1 = (cx + r1 * math.cos(rad - 0.09), cy + r1 * math.sin(rad - 0.09))
    p2 = (cx + r2 * math.cos(rad), cy + r2 * math.sin(rad))
    p3 = (cx + r1 * math.cos(rad + 0.09), cy + r1 * math.sin(rad + 0.09))
    ld.polygon([p1, p2, p3], fill=(255, 190, 56, 185))

# Корона с наклоном
crown_pts = [(190, 140), (168, 66), (242, 104), (280, 32), (324, 102), (392, 56), (378, 134)]
ld.polygon(crown_pts, fill=(255, 192, 54, 255), outline=(90, 42, 6, 255))
ld.line(crown_pts + [crown_pts[0]], fill=(255, 232, 160, 255), width=5)
for bx, by in ((168, 66), (280, 32), (392, 56)):
    ld.ellipse((bx - 12, by - 12, bx + 12, by + 12), fill=(255, 224, 132, 255), outline=(100, 52, 8, 255), width=3)
ld.polygon([(186, 138), (382, 132), (384, 156), (188, 162)], fill=(220, 134, 20, 255), outline=(88, 42, 6, 255))

f_case = load_font(120, bold=True)
f_roul = load_font(98, bold=True)
# Текст без наложения: CASE сверху, ROULETTE ровно ниже
ld.text((132, 154), "CASE", font=f_case, fill=(255, 240, 190, 255), stroke_width=10, stroke_fill=(22, 14, 6, 255))
ld.text((52, 272), "ROULETTE", font=f_roul, fill=(255, 184, 44, 255), stroke_width=10, stroke_fill=(22, 14, 6, 255))
logo = logo.resize((340, 210), Image.LANCZOS)
save(logo, "ui_logo")


# --- иконки (рисуем в 2x = 128x128, жмём LANCZOS до 64x64) ---
def icon_2x(name, draw_fn, out_sz=64):
    im = Image.new("RGBA", (out_sz * 2, out_sz * 2), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im))
    save(im.resize((out_sz, out_sz), Image.LANCZOS), name)


def icon_roulette(dr):
    c = (228, 232, 240, 255)
    dr.ellipse((18, 18, 110, 110), outline=c, width=9)
    dr.ellipse((34, 34, 94, 94), outline=(180, 190, 208, 255), width=4)
    for a in range(0, 360, 60):
        r = math.radians(a)
        dr.line((64, 64, 64 + 42 * math.cos(r), 64 + 42 * math.sin(r)), fill=c, width=5)
    dr.ellipse((52, 52, 76, 76), fill=c)


def icon_contracts(dr):
    c = (255, 224, 140, 255)
    # Кубок
    dr.polygon([(34, 22), (94, 22), (86, 66), (72, 80), (56, 80), (42, 66)], fill=c)
    dr.arc((18, 26, 54, 64), 90, 270, fill=c, width=7)
    dr.arc((74, 26, 110, 64), 270, 90, fill=c, width=7)
    dr.rectangle((57, 78, 71, 96), fill=c)
    dr.rounded_rectangle((40, 96, 88, 108), radius=4, fill=c)


def icon_exchange(dr):
    c = (228, 232, 240, 255)
    dr.line((20, 44, 92, 44), fill=c, width=10)
    dr.polygon([(108, 44), (80, 24), (80, 64)], fill=c)
    dr.line((108, 84, 36, 84), fill=c, width=10)
    dr.polygon([(20, 84), (48, 64), (48, 104)], fill=c)


def icon_collection(dr):
    c = (228, 232, 240, 255)
    pts = [(64, 16), (108, 40), (108, 88), (64, 112), (20, 88), (20, 40)]
    dr.polygon(pts, outline=c, width=7)
    dr.line((20, 40, 64, 64, 108, 40), fill=c, width=6)
    dr.line((64, 64, 64, 112), fill=c, width=6)


def icon_stats(dr):
    c = (228, 232, 240, 255)
    for x, h in ((22, 42), (48, 68), (74, 52), (100, 90)):
        dr.rounded_rectangle((x, 108 - h, x + 16, 108), radius=3, fill=c)


def icon_settings(dr):
    # Рисуем шестерню с прозрачным центром через маску
    pass


def save_settings_icon():
    im = Image.new("RGBA", (128, 128), (228, 232, 240, 255))
    mask = Image.new("L", (128, 128), 0)
    md = ImageDraw.Draw(mask)
    for i in range(8):
        a = i * math.pi / 4
        x = 64 + 42 * math.cos(a)
        y = 64 + 42 * math.sin(a)
        md.ellipse((x - 10, y - 10, x + 10, y + 10), fill=255)
    md.ellipse((28, 28, 100, 100), fill=255)
    md.ellipse((46, 46, 82, 82), fill=0)
    im.putalpha(mask)
    save(im.resize((64, 64), Image.LANCZOS), "icon_settings")


for nm, fn in (
    ("icon_contracts", icon_contracts),
    ("icon_exchange", icon_exchange),
    ("icon_collection", icon_collection),
    ("icon_stats", icon_stats),
):
    icon_2x(nm, fn)
save_settings_icon()


def icon_plus(dr):
    g = (255, 206, 76, 255)
    dr.rounded_rectangle((56, 22, 72, 106), radius=4, fill=g)
    dr.rounded_rectangle((22, 56, 106, 72), radius=4, fill=g)


def icon_close(dr):
    c = (235, 238, 244, 255)
    dr.line((28, 28, 100, 100), fill=c, width=14)
    dr.line((100, 28, 28, 100), fill=c, width=14)


def icon_gift(dr):
    c = (255, 246, 226, 255)
    dr.rounded_rectangle((26, 52, 102, 106), radius=6, fill=c)
    dr.rounded_rectangle((20, 38, 108, 56), radius=4, fill=c)
    dr.rectangle((58, 38, 70, 106), fill=(214, 134, 22, 255))
    dr.rectangle((26, 44, 102, 50), fill=(214, 134, 22, 255))
    dr.ellipse((34, 18, 64, 42), outline=c, width=7)
    dr.ellipse((64, 18, 94, 42), outline=c, width=7)


def icon_clipboard(dr):
    g = (255, 196, 68, 255)
    dr.rounded_rectangle((26, 24, 102, 112), radius=8, outline=g, width=7)
    dr.rounded_rectangle((46, 14, 82, 32), radius=4, fill=g)
    for y in (48, 68, 88):
        dr.line((42, y, 86, y), fill=g, width=6)


def icon_clock(dr):
    g = (255, 196, 68, 255)
    dr.ellipse((18, 18, 110, 110), outline=g, width=8)
    dr.line((64, 34, 64, 66, 86, 80), fill=g, width=8)


def icon_info(dr):
    c = (224, 228, 236, 255)
    dr.ellipse((18, 18, 110, 110), fill=c)
    dr.ellipse((57, 34, 71, 48), fill=(20, 24, 34, 255))
    dr.rounded_rectangle((57, 56, 71, 94), radius=4, fill=(20, 24, 34, 255))


for nm, fn in (
    ("icon_plus", icon_plus),
    ("icon_close", icon_close),
    ("icon_clipboard", icon_clipboard),
    ("icon_clock", icon_clock),
    ("icon_info", icon_info),
):
    icon_2x(nm, fn)


# --- 5 тематических иконок контрактов (96x96): арт из art/icons ---
ICONS = os.path.join(ROOT, "art", "icons")

def load_art_icon(name, out_sz):
    src = os.path.join(ICONS, name + ".png")
    if not os.path.isfile(src):
        print("нет", src)
        return
    im = Image.open(src).convert("RGBA")
    im.thumbnail((out_sz - 8, out_sz - 8), Image.LANCZOS)
    canvas = Image.new("RGBA", (out_sz, out_sz), (0, 0, 0, 0))
    canvas.paste(im, ((out_sz - im.width) // 2, (out_sz - im.height) // 2), im)
    save(canvas, name)

for nm in ("cicon_target", "cicon_skull", "cicon_chest", "cicon_diamond", "cicon_star"):
    load_art_icon(nm, 96)
load_art_icon("icon_roulette", 64)
load_art_icon("icon_gift", 64)

# Водяной знак короны удалён: не использовался в XUi и давал жёлтое пятно.

# ---------- художественная часть: фиолетовая полоса, стекло hero, уголки ----------

# Золотая корона для карточки шанса: в макете она стоит рядом с процентом.
crown = Image.new("RGBA", (180, 150), (0, 0, 0, 0))
cr = ImageDraw.Draw(crown)
cr.polygon([(18, 116), (8, 44), (52, 76), (90, 16), (128, 76), (172, 44), (162, 116)],
           fill=(212, 158, 56, 255))
cr.polygon([(28, 110), (22, 56), (56, 84), (90, 34), (124, 84), (158, 56), (152, 110)],
           fill=(248, 206, 118, 255))
cr.rectangle((18, 116, 162, 134), fill=(168, 118, 34, 255))
cr.rectangle((18, 116, 162, 121), fill=(255, 226, 158, 255))
cr.ellipse((78, 88, 102, 112), fill=(150, 92, 220, 255))
for cx, cy in ((30, 122), (90, 122), (150, 122)):
    cr.ellipse((cx - 5, cy - 4, cx + 5, cy + 6), fill=(255, 234, 176, 255))
# ui_crown_gold больше не сохраняется: спрайт не используется в XUi.

# Фиолетовая полоса низа, как в макете
save(
    panel(96, 60,
          [(0.0, (34, 38, 48, 240)), (0.5, (22, 26, 34, 244)), (1.0, (14, 16, 22, 248))],
          (92, 100, 122, 210), top=(200, 208, 222, 130), bottom=(0, 0, 0, 180),
          radius=6, border_width=2),
    "ui_band_purple",
)

# Стекло центральной витрины: арт фона должен просвечивать
save(
    panel(96, 96,
          [(0.0, (16, 18, 24, 120)), (0.55, (12, 14, 19, 96)), (1.0, (10, 12, 16, 130))],
          (56, 64, 78, 160), top=(255, 255, 255, 40), bottom=(0, 0, 0, 120),
          radius=14, border_width=2),
    "ui_hero_glass",
)

# Декоративные золотые уголки удалены: они создавали лишние «углы» и не использовались в XUi.

# ======================================================================
# 3.1 АРТ ИЗ ГЕНЕРАТОРА: эмблема, зомби-король, подиум, состояния, иконки
# ======================================================================
def key_black(path, size, cutoff=7, knee=72, pad=4):
    """Вырезает арт с чёрного фона: альфа по яркости, цвет сохраняется.

    knee — порог полной непрозрачности: тёмная броня и волосы должны остаться
    видимыми, поэтому всё выше knee непрозрачно, а не только яркое золото.
    """
    im = Image.open(path).convert("RGB")
    lum = im.convert("L")
    mask = lum.point(lambda v: 0 if v <= cutoff else min(255, int(((v - cutoff) / float(knee - cutoff)) ** 0.75 * 255)))
    im = im.convert("RGBA")
    im.putalpha(mask)
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    im.thumbnail((size[0] - pad * 2, size[1] - pad * 2), Image.LANCZOS)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2), im)
    return out


def grain(im, amount=9):
    """Лёгкое зерно: плоский градиент начинает читаться как металл."""
    px = im.load()
    w, h = im.size
    rnd = random.Random(1337)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            d = rnd.randint(-amount, amount)
            px[x, y] = (max(0, min(255, r + d)), max(0, min(255, g + d)),
                        max(0, min(255, b + d)), a)
    return im


def metal_text(im, xy, text, font, top, bottom, stroke=(18, 11, 4, 255), width=7):
    """Текст с металлическим вертикальным градиентом и тёмной обводкой."""
    d = ImageDraw.Draw(im)
    d.text(xy, text, font=font, fill=stroke, stroke_width=width, stroke_fill=stroke)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).text(xy, text, font=font, fill=255)
    grad = Image.new("RGBA", im.size, (0, 0, 0, 0))
    gp = grad.load()
    bbox = mask.getbbox()
    if not bbox:
        return im
    y0, y1 = bbox[1], bbox[3]
    for y in range(y0, y1 + 1):
        t = (y - y0) / float(max(1, y1 - y0))
        c = lerp_color(top, bottom, t)
        for x in range(bbox[0], bbox[2] + 1):
            gp[x, y] = c
    im.paste(grad, (0, 0), mask)
    return im


# Эмблема-корона из арта больше не пишется в атлас: спрайт не используется.



# Логотип: арт-корона + металлический текст (вместо плоского вектора).
lg = Image.new("RGBA", (560, 360), (0, 0, 0, 0))
ld = ImageDraw.Draw(lg)
crown = key_black(os.path.join(ROOT, "art", "logo_crown.jpg"), (250, 186), cutoff=42, knee=150)
lg.paste(crown, (155, 0), crown)
metal_text(lg, (46, 176), "CASE", load_font(96, bold=True),
           (255, 246, 214, 255), (196, 126, 26, 255), width=8)
metal_text(lg, (18, 272), "ROULETTE", load_font(84, bold=True),
           (255, 226, 150, 255), (168, 100, 16, 255), width=8)
lg = lg.resize((280, 180), Image.LANCZOS)
save(lg, "ui_logo")




# Рамка наведения: золотой контур со свечением, 9-срез для любых кнопок.
hv = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
hd = ImageDraw.Draw(hv)
for i, a in ((5, 40), (4, 70), (3, 110)):
    hd.rounded_rectangle([i, i, 95 - i, 95 - i], radius=10, outline=(200, 208, 222, a), width=2)
hd.rounded_rectangle([6, 6, 89, 89], radius=8, outline=(230, 236, 244, 210), width=2)
save(hv, "ui_hover")

# Чекбоксы настроек.
for on in (0, 1):
    cb = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cb)
    cd.rounded_rectangle([2, 2, 61, 61], radius=10,
                         fill=(226, 158, 40, 255) if on else (18, 22, 30, 240),
                         outline=(255, 226, 160, 255) if on else (96, 106, 124, 220), width=3)
    if on:
        cd.line([(16, 33), (27, 45), (48, 19)], fill=(38, 22, 6, 255), width=8)
    save(cb, "ui_check_on" if on else "ui_check_off")

# Красная лента -10% удалена: не использовалась в XUi (бейдж x5 заменяет её).


# Иконки: кубок, замок, динамик, перемотка, клавиша, сброс.
def icon_trophy(dr):
    dr.rounded_rectangle((38, 18, 90, 66), radius=10, fill=(246, 194, 78, 255))
    dr.rectangle((54, 66, 74, 88), fill=(214, 150, 40, 255))
    dr.rounded_rectangle((34, 88, 94, 106), radius=6, fill=(246, 194, 78, 255))
    dr.arc((18, 24, 56, 66), 90, 270, fill=(246, 194, 78, 255), width=7)
    dr.arc((74, 24, 112, 66), 270, 90, fill=(246, 194, 78, 255), width=7)
    dr.rectangle((48, 30, 58, 52), fill=(255, 238, 186, 255))


def icon_lock(dr):
    dr.arc((40, 18, 88, 66), 180, 360, fill=(196, 206, 222, 255), width=9)
    dr.rounded_rectangle((30, 54, 98, 110), radius=10, fill=(188, 198, 214, 255))
    dr.ellipse((58, 72, 70, 84), fill=(40, 46, 58, 255))
    dr.rectangle((61, 80, 67, 96), fill=(40, 46, 58, 255))


def icon_volume(dr):
    dr.polygon([(26, 46), (46, 46), (70, 26), (70, 102), (46, 82), (26, 82)],
               fill=(246, 200, 96, 255))
    dr.arc((62, 34, 104, 94), -70, 70, fill=(246, 200, 96, 255), width=7)


def icon_skip(dr):
    dr.polygon([(22, 28), (56, 64), (22, 100)], fill=(246, 200, 96, 255))
    dr.polygon([(58, 28), (92, 64), (58, 100)], fill=(246, 200, 96, 255))
    dr.rectangle((96, 28, 108, 100), fill=(246, 200, 96, 255))


def icon_key(dr):
    dr.ellipse((20, 34, 76, 90), outline=(246, 200, 96, 255), width=9)
    dr.line((70, 52, 108, 22), fill=(246, 200, 96, 255), width=9)
    dr.line((94, 30, 108, 44), fill=(246, 200, 96, 255), width=7)
    dr.line((84, 40, 96, 52), fill=(246, 200, 96, 255), width=7)


def icon_reset(dr):
    dr.arc((20, 20, 104, 104), 40, 320, fill=(246, 200, 96, 255), width=9)
    dr.polygon([(96, 16), (114, 52), (78, 46)], fill=(246, 200, 96, 255))


for nm, fn in (("icon_trophy", icon_trophy), ("icon_lock", icon_lock),
               ("icon_volume", icon_volume), ("icon_skip", icon_skip),
               ("icon_key", icon_key), ("icon_reset", icon_reset)):
    icon_2x(nm, fn)

# Зерно на золоте: карточка, кнопка и активная вкладка перестают быть «пластиком».
save(grain(panel(128, 96, [(0.0, (34, 30, 22, 250)), (0.5, (24, 21, 16, 252)), (1.0, (16, 14, 11, 254))],
                 (196, 150, 70, 235), top=(255, 214, 140, 160), bottom=(0, 0, 0, 200), radius=14), 7), "ui_chance")
save(grain(panel(128, 64, [(0.0, (226, 166, 60, 255)), (0.45, (206, 146, 42, 255)), (1.0, (176, 118, 28, 255))],
                 (240, 190, 110, 235), top=(255, 224, 170, 200), bottom=(120, 74, 16, 220), radius=10), 4), "ui_button")
save(grain(panel(128, 72, [(0.0, (44, 52, 66, 248)), (0.55, (32, 38, 49, 248)), (1.0, (22, 26, 34, 250))],
                 (120, 150, 190, 240), top=(210, 226, 246, 200), bottom=(0, 0, 0, 120), radius=10), 4), "ui_tab_on")


save_bg_hall()
print("готово:", OUT)
for f in sorted(os.listdir(OUT)):
    print("  ", f)
