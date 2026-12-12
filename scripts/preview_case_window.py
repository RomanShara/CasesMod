# -*- coding: utf-8 -*-
"""Оффлайн-превью нативного окна: рисует windows.xml по координатам.

Нужен, чтобы проверять геометрию без запуска игры: шрифт приблизительный,
но позиции, размеры и слои настоящие. Запуск:
    python scripts/preview_case_window.py [idle|result|odds]
"""
import os
import sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod")
WIN = os.path.join(MOD, "Config", "XUi_InGame", "windows.xml")
OUT = os.path.join(ROOT, "docs", "redesign", "native-preview.png")
FONT = r"C:\Windows\Fonts\bahnschrift.ttf"

ATLAS = {
    "CaseUiAtlas": os.path.join(MOD, "UIAtlases", "CaseUiAtlas"),
    "ItemIconAtlas": os.path.join(MOD, "UIAtlases", "ItemIconAtlas"),
}
# Игровые иконки предметов лежат в атласе игры, а не в моде: для превью берём
# исходные PNG из Data/ItemIcons.
GAME_ICONS = r"E:\7 Days To Die\Data\ItemIcons"

STATE = sys.argv[1] if len(sys.argv) > 1 else "idle"

# Значения биндингов: повторяют то, что отдаёт XUiC_CaseWindow.
B = {
    "tokenSprite": "token_rare", "caseSprite": "case_rare",
    "eyebrow": "CASESMOD", "tokenTitle": "РЕДКИЙ КЕЙС",
    "tokensCount": "3", "tokensLabel": "ЖЕТОНА",
    "casesCount": "2" if STATE != "error" else "0", "casesLabel": "КЕЙСА",
    "caseTitleUpper": "РЕДКИЙ КЕЙС", "subtitle": "ОДИН ЖЕТОН И ОДИН КЕЙС",
    "kContents": "НАГРАДЫ", "vContents": "28", "kJackpot": "ШАНС ДЖЕКПОТА", "vJackpot": "10%",
    "kQuality": "КАЧЕСТВО", "vQuality": "4 / 5", "oddsText": "ПОСМОТРЕТЬ ШАНСЫ",
    "ctaText": "ОТКРЫТЬ" if STATE != "result" else "ЗАБРАТЬ",
    "ctaKey": "SPACE" if STATE != "result" else "ENTER",
    "ctaSprite": "ui_button" if STATE != "error" else "ui_button_off",
    "escText": "ESC  ЗАКРЫТЬ", "ctaTextColor": "21,14,5,255", "ctaKeyColor": "70,45,10,255", "notice": "", "errorVisible": "false",
    "resultVisible": "true" if STATE == "result" else "false",
    "rIcon": "gunMGT1AK47", "rItemOn": "false", "rKind": "kind_missing", "rKindOn": "false",
    "rEyebrow": "ПОЛУЧЕНО", "rName": "Автомат АК-47",
    "rK1": "КАЧЕСТВО", "rV1": "4 / 6", "rK2": "КОЛИЧЕСТВО", "rV2": "1",
    "rK3": "ПОЛОЖЕНО", "rV3": "РЮКЗАК", "rStamp": "РЕДКИЙ",
    "tierColor": "63,155,245,255",
    "oddsVisible": "true" if STATE == "odds" else "false",
    "oddsTitle": "ШАНСЫ", "oddsHint": "ТОП-10 ПОЗИЦИЙ ПО ВЕСАМ КОНФИГА",
}
CELLS = [
    ("meleeWpnBladeT3Machete", "Мачете"), ("ammo762mmBulletBall", "Патроны 7.62 мм"),
    ("resourceForgedSteel", "Кованая сталь"), ("gunMGT1AK47", "Автомат АК-47"),
    ("meleeToolPickT3Auger", "Кирка"), ("kind_zombie", "ЗОМБИ-ДЖЕКПОТ"),
    ("resourceSpring", "Пружины"), ("gunRifleT1HuntingRifle", "Охотничье ружьё"),
    ("meleeWpnKnucklesT3SteelKnuckles", "Стальные кастеты"), ("kind_sp", "ОЧКИ НАВЫКОВ"),
    ("armorScavengerOutfit", "Костюм мародёра"), ("modGunReflexSight", "Коллиматорный прицел"),
    ("meleeWpnSledgeT3SteelSledgehammer", "Железная кувалда"), ("resourceGunPowder", "Порох"),
    ("medicalBandage", "Бинт"), ("foodCanChili", "Банка чили"),
]
for i, (spr, nm) in enumerate(CELLS):
    kind = spr.startswith("kind_")
    B["c%dsprite" % i] = "" if kind else spr
    B["c%ditem" % i] = "false" if kind else "true"
    B["c%dkind" % i] = spr if kind else "kind_missing"
    B["c%dkindOn" % i] = "true" if kind else "false"
    B["c%dname" % i] = nm
for i in range(10):
    B["o%dsprite" % i] = ""
    B["o%doddsitem" % i] = "false"
    B["o%dkindOnOdds" % i] = "false"
    B["o%dname" % i] = "Позиция %d" % (i + 1)
    B["o%dpct" % i] = "%d.0%%" % (12 - i)


def val(s):
    if s is None:
        return None
    if s.startswith("{") and s.endswith("}"):
        return B.get(s[1:-1], "")
    return s


def color(s, default=(255, 255, 255, 255)):
    v = val(s)
    if not v:
        return default
    try:
        parts = [int(x) for x in v.split(",")]
        while len(parts) < 4:
            parts.append(255)
        return tuple(parts[:4])
    except Exception:
        return default


def number(s, default=0):
    v = val(s)
    try:
        return int(float(v))
    except Exception:
        return default


tree = ET.parse(WIN)
win = tree.getroot().find("append/window")
W, H = number(win.get("width"), 1920), number(win.get("height"), 1080)

img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
draw = ImageDraw.Draw(img)


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except Exception:
        return ImageFont.load_default()


def atlas_img(atlas, sprite):
    d = ATLAS.get(atlas)
    if not d or not sprite:
        return None
    p = os.path.join(d, sprite + ".png")
    if not os.path.exists(p) and atlas == "ItemIconAtlas":
        p = os.path.join(GAME_ICONS, sprite + ".png")
    if not os.path.exists(p):
        return None
    return Image.open(p).convert("RGBA")


def visible(el):
    v = val(el.get("visible"))
    return v != "false"


def walk(el, ox, oy):
    for ch in el:
        if ch.tag not in ("sprite", "label", "rect"):
            continue
        if not visible(ch):
            continue
        x = ox + number(ch.get("pos", "0,0").split(",")[0])
        y = oy - number(ch.get("pos", "0,0").split(",")[1])
        w = number(ch.get("width"), 0)
        h = number(ch.get("height"), 0)

        if ch.tag == "rect":
            walk(ch, x, y)
            continue

        if ch.tag == "sprite":
            src = atlas_img(ch.get("atlas"), val(ch.get("sprite")))
            if src is None:
                continue
            c = color(ch.get("color"))
            layer = src.resize((max(1, w), max(1, h)), Image.LANCZOS)
            if c != (255, 255, 255, 255):
                tint = Image.new("RGBA", layer.size, c)
                # цвет как множитель к альфе спрайта, как в NGUI
                r, g, b, a = layer.split()
                solid = Image.new("RGBA", layer.size, (c[0], c[1], c[2], 255))
                solid.putalpha(a.point(lambda v2: v2 * c[3] // 255))
                layer = solid
            img.alpha_composite(layer, (x, y))
            continue

        if ch.tag == "label":
            text = val(ch.get("text")) or ""
            if not text:
                continue
            size = number(ch.get("font_size"), 16)
            f = font(size)
            c = color(ch.get("color"))
            tw, th = draw.textbbox((0, 0), text, font=f)[2:]
            justify = ch.get("justify", "left")
            pivot = ch.get("pivot", "left")
            px0 = x
            if pivot == "right":
                px0 = x - w
            elif pivot == "center":
                px0 = x - w // 2
            px = px0
            if justify == "center":
                px = px0 + (w - tw) // 2
            elif justify == "right":
                px = px0 + w - tw
            py = y + (h - th) // 2
            draw.text((px, py), text, font=f, fill=c)


walk(win, 0, 0)
img.convert("RGB").save(OUT)
print("превью:", OUT, img.size)
