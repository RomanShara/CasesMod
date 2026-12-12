# -*- coding: utf-8 -*-
"""Генератор Config/XUi_InGame/windows.xml для нативного окна CasesMod.

Держит геометрию окна 1920x1080 и ленту из N_CELLS ячеек в одном месте:
правишь числа здесь, а не в 60 строках XML.
Запуск: python scripts/gen_case_window_xml.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod")
CONFIG = os.path.join(MOD, "Config", "XUi_InGame")

W, H = 1920, 1080
N_CELLS = 16
CELL_W, CELL_H, STEP = 152, 196, 160
RAIL_X, RAIL_Y, RAIL_W, RAIL_H = 120, 600, 1680, 236
STRIP_X, STRIP_Y = RAIL_X, RAIL_Y + 20

AMBER = "255,176,58,255"
WHITE = "233,230,224,255"
DIM = "162,169,178,255"
MUTE = "138,146,156,255"
DARK_TEXT = "21,14,5,255"

out = []
a = out.append


def label(name, x, y, w, h, font, color, text=None, key=None, binding=None,
          justify="left", pivot="left", depth=6, visible=None, overflow=None, extra=""):
    # Крупнее, чем в макете 1920: на 1366 всё ужимается в 0.71, 11 px превращались в 8.
    font = {10: 13, 11: 14, 12: 15, 13: 16, 14: 17, 15: 18, 16: 19, 18: 21,
            20: 23, 22: 25, 28: 32, 34: 38, 72: 78}.get(font, font)
    attrs = ['depth="%d"' % depth]
    if name:
        attrs.append('name="%s"' % name)
    elif binding:
        attrs.append('name="%s"' % binding)
    elif binding:
        attrs.append('name="%s"' % binding)
    attrs += ['pos="%d,%d"' % (x, y), 'width="%d"' % w, 'height="%d"' % h,
              'font_size="%d"' % font, 'color="%s"' % color,
              'justify="%s"' % justify, 'pivot="%s"' % pivot]
    if key:
        attrs.append('text_key="%s"' % key)
    elif binding:
        pass  # значение пишет контроллер напрямую, биндинг движок перезаписывал старым
    elif text is not None:
        attrs.append('text="%s"' % text)
    # visible ставит контроллер (в этой сборке биндинги видимости не обновляются)
    if overflow:
        attrs.append('overflow="%s"' % overflow)
    if extra:
        attrs.append(extra)
    a("\t\t\t<label %s />" % " ".join(attrs))


def sprite(name, x, y, w, h, atlas=None, sprite_name=None, binding=None, color=None,
           depth=5, typ=None, rotation=None, visible=None):
    attrs = ['depth="%d"' % depth]
    if name:
        attrs.append('name="%s"' % name)
    attrs += ['pos="%d,%d"' % (x, y), 'width="%d"' % w, 'height="%d"' % h]
    if atlas:
        attrs.append('atlas="%s"' % atlas)
    if binding:
        pass  # спрайт ставит контроллер
    elif sprite_name:
        attrs.append('sprite="%s"' % sprite_name)
    if color:
        attrs.append('color="%s"' % color)
    if typ:
        attrs.append('type="%s"' % typ)
        if typ == "sliced":
            # без этого 9-срез рисуется только рамкой: фон панели/кнопки пустой
            attrs.append('fillcenter="true"')
    if rotation:
        attrs.append('rotation="%s"' % rotation)
    # visible ставит контроллер (в этой сборке биндинги видимости не обновляются)
    a("\t\t\t<sprite %s />" % " ".join(attrs))


def rect_open(name, x, y, w, h, style=None, visible=None, depth=5):
    attrs = ['depth="%d"' % depth]
    if name:
        attrs.append('name="%s"' % name)
    attrs += ['pos="%d,%d"' % (x, y), 'width="%d"' % w, 'height="%d"' % h]
    if style:
        attrs.append('style="%s"' % style)
    # visible ставит контроллер (в этой сборке биндинги видимости не обновляются)
    a("\t\t\t<rect %s>" % " ".join(attrs))


def rect_close():
    a("\t\t\t</rect>")


a('<?xml version="1.0" encoding="utf-8"?>')
a('<!-- СГЕНЕРИРОВАНО scripts/gen_case_window_xml.py: правь генератор, а не этот файл. -->')
a('<configs>')
a('\t<append xpath="/windows">')
a('\t\t<window name="windowCaseOpening" anchor="TopLeft" pos="0,0" width="%d" height="%d" cursor_area="true" depth="40" controller="CasesMod.XUiC_CaseWindow, CasesMod">' % (W, H))

# ---------- фон сцены ----------
sprite("scrim", 0, 0, W, H, atlas="CaseUiAtlas", sprite_name="ui_scrim", depth=0)

# ---------- шапка ----------
sprite("tokenSpriteHead", 64, -52, 48, 48, atlas="CaseUiAtlas", binding="tokenSprite", depth=10)
label(None, 128, -52, 420, 16, 11, MUTE, binding="eyebrow", depth=10)
label(None, 128, -70, 420, 22, 15, DIM, binding="tokenTitle", depth=10)

# ---------- ресурсы ----------
rect_open("chipTokens", 1478, -52, 150, 46)
sprite(None, 0, 0, 150, 46, atlas="CaseUiAtlas", sprite_name="ui_chip", depth=1, typ="sliced")
sprite("tokenSpriteChip", 12, -12, 22, 22, atlas="CaseUiAtlas", binding="tokenSprite", depth=2)
label(None, 42, -8, 40, 20, 18, WHITE, binding="tokensCount")
label(None, 42, -28, 96, 12, 10, MUTE, binding="tokensLabel")
rect_close()

rect_open("chipCases", 1640, -52, 150, 46)
sprite(None, 0, 0, 150, 46, atlas="CaseUiAtlas", sprite_name="ui_chip", depth=1, typ="sliced")
sprite("caseSpriteChip", 12, -12, 22, 22, atlas="CaseUiAtlas", binding="caseSprite", depth=2)
label(None, 42, -8, 40, 20, 18, WHITE, binding="casesCount")
label(None, 42, -28, 96, 12, 10, MUTE, binding="casesLabel")
rect_close()

rect_open("btnClose", 1802, -52, 44, 44, style="press, hover")
sprite(None, 0, 0, 44, 44, atlas="CaseUiAtlas", sprite_name="ui_panel", depth=1, typ="sliced")
label(None, 22, -11, 44, 22, 20, DIM, text="X", justify="center", pivot="center", depth=3)
rect_close()

# ---------- кейс ----------
sprite("caseArt", 150, -150, 540, 520, atlas="CaseUiAtlas", binding="caseSprite", depth=5)

# ---------- факты ----------
label(None, 1800, -200, 800, 92, 72, WHITE, binding="caseTitleUpper", justify="right", pivot="right", overflow="shrinkcontent")
label(None, 1800, -292, 800, 20, 15, DIM, binding="subtitle", justify="right", pivot="right")
sprite(None, 1240, -330, 560, 1, atlas="CaseUiAtlas", sprite_name="ui_line", color="255,255,255,40", depth=4)
label(None, 1400, -352, 190, 14, 11, MUTE, binding="kContents", justify="right", pivot="right")
label(None, 1400, -370, 190, 30, 28, WHITE, binding="vContents", justify="right", pivot="right")
label(None, 1600, -352, 190, 14, 11, MUTE, binding="kJackpot", justify="right", pivot="right")
label(None, 1600, -370, 190, 30, 28, "255,207,107,255", binding="vJackpot", justify="right", pivot="right")
label(None, 1800, -352, 200, 14, 11, MUTE, binding="kQuality", justify="right", pivot="right")
label(None, 1800, -370, 200, 30, 28, WHITE, binding="vQuality", justify="right", pivot="right")

rect_open("btnOdds", 1560, -430, 240, 24, style="press, hover")
label(None, 240, -2, 240, 20, 13, "255,207,138,255", binding="oddsText", justify="right", pivot="right", depth=6)
rect_close()

# ---------- лента ----------
sprite("railBand", RAIL_X, -RAIL_Y, RAIL_W, RAIL_H, atlas="CaseUiAtlas", sprite_name="ui_rail", depth=20, typ="sliced")
rect_open("strip", STRIP_X, -STRIP_Y, RAIL_W, CELL_H, depth=20)
for i in range(N_CELLS):
    rect_open("cell%d" % i, i * STEP, 0, CELL_W, CELL_H, depth=20)
    sprite("bg%d" % i, 0, 0, CELL_W, CELL_H, atlas="CaseUiAtlas", sprite_name="ui_cell", depth=21, typ="sliced")
    sprite("icon%d" % i, 24, -16, 104, 104, atlas="ItemIconAtlas", binding="c%dsprite" % i,
           depth=22, visible="c%ditem" % i)
    sprite("kicon%d" % i, 24, -16, 104, 104, atlas="CaseUiAtlas", binding="c%dkind" % i,
           depth=22, visible="c%dkindOn" % i)
    label("lbl%d" % i, 76, -126, CELL_W, 44, 13, "223,227,232,255", binding="c%dname" % i,
          justify="center", pivot="center", depth=23, overflow="shrinkcontent")
    rect_close()
rect_close()

sprite(None, 958, -RAIL_Y, 4, RAIL_H, atlas="CaseUiAtlas", sprite_name="ui_line", color="255,176,58,220", depth=30)
sprite(None, RAIL_X, -RAIL_Y, 150, RAIL_H, atlas="CaseUiAtlas", sprite_name="ui_fade_l", depth=32)
sprite(None, RAIL_X + RAIL_W - 150, -RAIL_Y, 150, RAIL_H, atlas="CaseUiAtlas", sprite_name="ui_fade_r", depth=32)
sprite(None, 946, -RAIL_Y + 2, 28, 16, atlas="CaseUiAtlas", sprite_name="ui_tip_down", depth=31)
sprite(None, 946, -RAIL_Y - RAIL_H + 14, 28, 16, atlas="CaseUiAtlas", sprite_name="ui_tip_up", depth=31)

# ---------- действие ----------
rect_open("btnOpen", 764, -876, 392, 84, style="press, hover")
sprite(None, 0, 0, 392, 84, atlas="CaseUiAtlas", binding="ctaSprite", depth=40, typ="sliced")
label(None, 196, -20, 392, 34, 22, "21,14,5,255", binding="ctaText", justify="center", pivot="center", depth=41)
label(None, 196, -54, 392, 16, 11, "70,45,10,255", binding="ctaKey", justify="center", pivot="center", depth=41)
rect_close()

rect_open("btnAgain", 1172, -876, 300, 84, style="press, hover")
sprite("btnAgainBg", 0, 0, 300, 84, atlas="CaseUiAtlas", sprite_name="ui_panel", depth=40, typ="sliced")
label("btnAgainText", 150, -22, 300, 34, 20, "223,227,232,255", text="ВСКРЫТЬ ЕЩЁ", justify="center", pivot="center", depth=41)
rect_close()

label(None, 1800, -900, 240, 18, 12, MUTE, binding="escText", justify="right", pivot="right", depth=40)
label(None, 960, -974, 720, 20, 13, "255,154,134,255", binding="notice", justify="center", pivot="center", visible="errorVisible", depth=40)

# ---------- плашка результата ----------
# visible на каждом ребёнке: у rect нет вида, флаг видимости на нём не работает.
rect_open("resultPlate", 470, -418, 980, 268, depth=0)
sprite(None, 0, 0, 980, 268, atlas="CaseUiAtlas", sprite_name="ui_plate", depth=1, typ="sliced", visible="resultVisible")
sprite("tierLine", 0, 0, 980, 3, atlas="CaseUiAtlas", sprite_name="ui_line", color="63,155,245,255", depth=2)
sprite("rIcon", 44, -28, 212, 212, atlas="ItemIconAtlas", binding="rIcon", depth=3, visible="rItemOn")
sprite("rKindIcon", 44, -28, 212, 212, atlas="CaseUiAtlas", binding="rKind", depth=3, visible="rKindOn")
label(None, 300, -40, 420, 16, 11, WHITE, binding="rEyebrow", depth=4, visible="resultVisible")
label(None, 300, -62, 640, 48, 34, WHITE, binding="rName", depth=4, overflow="shrinkcontent", visible="resultVisible")
label(None, 300, -180, 150, 14, 10, MUTE, binding="rK1", depth=4, visible="resultVisible")
label(None, 300, -196, 150, 26, 18, WHITE, binding="rV1", depth=4, visible="resultVisible")
label(None, 470, -180, 150, 14, 10, MUTE, binding="rK2", depth=4, visible="resultVisible")
label(None, 470, -196, 150, 26, 18, WHITE, binding="rV2", depth=4, visible="resultVisible")
label(None, 640, -180, 150, 14, 10, MUTE, binding="rK3", depth=4, visible="resultVisible")
label(None, 640, -196, 150, 26, 18, WHITE, binding="rV3", depth=4, visible="resultVisible")
rect_open("stamp", 840, -26, 110, 26, depth=5, visible="resultVisible")
sprite(None, 0, 0, 110, 26, atlas="CaseUiAtlas", sprite_name="ui_panel", depth=1, typ="sliced", visible="resultVisible")
label(None, 55, -5, 110, 16, 10, "242,181,60,255", binding="rStamp", justify="center", pivot="center", depth=3)
rect_close()
rect_close()

# ---------- панель шансов ----------
rect_open("oddsPanel", 1300, 0, 620, H, depth=20)
sprite("oddsBg", 0, 0, 620, H, atlas="CaseUiAtlas", sprite_name="ui_panel", depth=60, typ="sliced")
label(None, 40, -48, 420, 22, 15, DIM, binding="oddsTitle", depth=61, visible="oddsVisible")
label(None, 40, -72, 460, 14, 10, MUTE, binding="oddsHint", depth=61, visible="oddsVisible")
for i in range(10):
    y = -112 - i * 46
    sprite(None, 40, y, 36, 36, atlas="ItemIconAtlas", binding="o%dsprite" % i, depth=62, visible="o%doddsitem" % i)
    sprite(None, 40, y, 36, 36, atlas="CaseUiAtlas", binding="o%dkind" % i, depth=62, visible="o%dkindOnOdds" % i)
    label(None, 88, y - 10, 320, 20, 14, WHITE, binding="o%dname" % i, depth=62, overflow="shrinkcontent", visible="oddsVisible")
    label(None, 580, y - 10, 110, 20, 14, AMBER, binding="o%dpct" % i, justify="right", pivot="right", depth=62, visible="oddsVisible")
rect_open("oddsClose", 540, -34, 40, 40, style="press, hover", visible="oddsVisible")
sprite(None, 0, 0, 40, 40, atlas="CaseUiAtlas", sprite_name="ui_panel", depth=62, typ="sliced", visible="oddsVisible")
label(None, 20, -10, 40, 20, 18, DIM, text="X", justify="center", pivot="center", depth=63, visible="oddsVisible")
rect_close()
rect_close()

a('\t\t</window>')
a('\t</append>')
a('</configs>')

os.makedirs(CONFIG, exist_ok=True)
path = os.path.join(CONFIG, "windows.xml")
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out) + "\n")
print("написано:", path)
print("строк:", len(out) + 1)
