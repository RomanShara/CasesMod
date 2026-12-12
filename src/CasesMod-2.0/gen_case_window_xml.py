# -*- coding: utf-8 -*-
"""Генератор Config/XUi_InGame/windows.xml для нативного окна CasesMod 3.0.

Единый стиль окна с макетом Охотник за удачей_ контракты рулетки.png:
общая шапка с логотипом, 6 вкладок, чипы ресурсов с '+', главное окно с
золотыми уголками, рулетка, контракты, обмен, коллекция, статистика и настройки.
"""
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(ROOT, "ModFiles", "Config", "XUi_InGame")
MOD_CONFIG = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Config", "XUi_InGame")

W, H = 1920, 1080
N_CELLS = 16
# 8 ячеек в поле зрения: в эталоне ячейки широкие, подписи должны читаться.
CELL_W, CELL_H, STEP = 172, 196, 180
# Подкладка шире эталонного окна: при любом UI-scale ее края уходят за экран,
# а центр остаётся на 960 (требование check_mod_static #22).
RAIL_X, RAIL_Y, RAIL_W, RAIL_H = -540, 556, 3000, 232
STRIP_X, STRIP_Y, STRIP_W = 0, RAIL_Y + 18, 1920

AMBER = "255,186,62,255"
GOLD_TEXT = "255,204,92,255"
WHITE = "238,240,244,255"
SILVER = "205,212,222,255"
DIM = "164,172,184,255"
MUTE = "138,146,158,255"
DARK_TEXT = "21,14,5,255"

out = []
a = out.append


def label(name, x, y, w, h, font, color, text=None, key=None, binding=None,
          justify="left", pivot="left", depth=6, visible=None, overflow=None, extra=""):
    attrs = ['depth="%d"' % depth]
    if name:
        attrs.append('name="%s"' % name)
    elif binding:
        attrs.append('name="%s"' % binding)
    attrs += ['pos="%d,%d"' % (x, y), 'width="%d"' % w, 'height="%d"' % h,
              'font_size="%d"' % font, 'color="%s"' % color,
              'justify="%s"' % justify, 'pivot="%s"' % pivot]
    if key:
        attrs.append('text_key="%s"' % key)
    elif binding:
        pass
    elif text is not None:
        attrs.append('text="%s"' % text)
    if visible:
        attrs.append('visible="false"')
    if overflow:
        attrs.append('overflow="%s"' % overflow)
    if extra:
        attrs.append(extra)
    a("\t\t\t<label %s />" % " ".join(attrs))


def sprite(name, x, y, w, h, atlas=None, sprite_name=None, binding=None, color=None,
           depth=5, typ=None, rotation=None, visible=None, extra=""):
    attrs = ['depth="%d"' % depth]
    if name:
        attrs.append('name="%s"' % name)
    attrs += ['pos="%d,%d"' % (x, y), 'width="%d"' % w, 'height="%d"' % h]
    if atlas:
        attrs.append('atlas="%s"' % atlas)
    if binding:
        if name is None:
            attrs.insert(1, 'name="%s"' % binding)
    elif sprite_name:
        attrs.append('sprite="%s"' % sprite_name)
    if color:
        attrs.append('color="%s"' % color)
    if typ:
        attrs.append('type="%s"' % typ)
        if typ == "sliced":
            attrs.append('fillcenter="true"')
        elif typ == "filled":
            attrs.append('filldirection="horizontal"')
    if rotation:
        attrs.append('rotation="%s"' % rotation)
    if visible:
        attrs.append('visible="false"')
    if extra:
        attrs.append(extra)
    a("\t\t\t<sprite %s />" % " ".join(attrs))


def rect_open(name, x, y, w, h, style=None, visible=None, depth=5, extra=""):
    attrs = ['depth="%d"' % depth]
    if name:
        attrs.append('name="%s"' % name)
    attrs += ['pos="%d,%d"' % (x, y), 'width="%d"' % w, 'height="%d"' % h]
    if style:
        attrs.append('style="%s"' % style)
    if extra:
        attrs.append(extra)
    a("\t\t\t<rect %s>" % " ".join(attrs))


def rect_close():
    a("\t\t\t</rect>")


def hover(name, w, h):
    """Золотая рамка наведения внутри кнопки/карточки: её включает контроллер."""
    sprite("hv_%s" % name, 0, 0, w, h, atlas="CaseUiAtlas", sprite_name="ui_hover",
           depth=95, typ="sliced", visible=True)


a('<?xml version="1.0" encoding="utf-8"?>')
a('<!-- СГЕНЕРИРОВАНО src/CasesMod-2.0/gen_case_window_xml.py: правь генератор, а не этот файл. -->')
a('<configs>')
a('\t<append xpath="/windows">')
a('\t\t<window name="windowCaseOpening" anchor="TopLeft" pos="0,0" width="%d" height="%d" cursor_area="true" depth="40" controller="CasesMod.XUiC_CaseWindow, CasesMod">' % (W, H))

# ---------- фон сцены ----------
sprite("scrim", -540, 360, 3000, 1800, atlas="CaseUiAtlas", sprite_name="ui_scrim", depth=0)

# ---------- главное окно (единая рамка для рулетки и всех разделов) ----------
# Окно начинается под верхней кромкой экрана: шапка (лого, вкладки, счётчики)
# должна быть внутри рамки, а не висеть над ней на игровом HUD.
sprite("windowFrame", 44, -8, 1832, 1028, atlas="CaseUiAtlas", sprite_name="ui_window", depth=2, typ="sliced")
# Фон на весь экран (обрезан по бокам кромкой окна).
sprite("bgHall", 0, 0, 1920, 1080, atlas="CaseUiAtlas", sprite_name="ui_bg_hall", depth=3)

# ---------- шапка, логотип, вкладки и ресурсы ----------
sprite("uiLogo", 26, -2, 240, 148, atlas="CaseUiAtlas", sprite_name="ui_logo", depth=15)

TAB_KEYS = ("caseTabRoulette", "caseTabContracts", "caseTabExchange",
            "caseTabCollection", "caseTabHistory", "caseTabSound")
TAB_ICONS = ("icon_roulette", "icon_contracts", "icon_exchange",
             "icon_collection", "icon_stats", "icon_settings")
# Одна полоса на все вкладки: как в макете, без щелей между кнопками.
sprite("tabBarBg", 356, -84, 1372, 68, atlas="CaseUiAtlas", sprite_name="ui_tabbar", depth=7, typ="sliced")
for i, key in enumerate(TAB_KEYS):
    x = 368 + i * 224
    rect_open("tab%d" % i, x, -88, 216, 60, style="press, hover", depth=8)
    sprite("tabBg%d" % i, 0, 0, 216, 60, atlas="CaseUiAtlas", sprite_name="ui_tab_off", depth=9, typ="sliced")
    sprite("tabIcon%d" % i, 16, -14, 32, 32, atlas="CaseUiAtlas", sprite_name=TAB_ICONS[i], depth=10)
    label("tabLbl%d" % i, 58, -15, 148, 30, 18, WHITE, key=key, justify="left", pivot="left", depth=10, overflow="shrinkcontent")
    hover("tab%d" % i, 216, 60)
    rect_close()

# Чипы ресурсов с кнопкой '+' (ведут на обмен)
rect_open("chipTokens", 1372, -22, 192, 48, style="press, hover", depth=12)
sprite(None, 0, 0, 192, 48, atlas="CaseUiAtlas", sprite_name="ui_chip", depth=12, typ="sliced")
sprite("tokenSpriteChip", 12, -7, 34, 34, atlas="CaseUiAtlas", binding="tokenSprite", depth=13)
label(None, 54, -31, 120, 30, 22, WHITE, binding="tokensCount", justify="center", pivot="left", depth=14)
hover("chipTokens", 192, 48)
rect_close()

rect_open("chipCases", 1578, -22, 192, 48, style="press, hover", depth=12)
sprite(None, 0, 0, 192, 48, atlas="CaseUiAtlas", sprite_name="ui_chip", depth=12, typ="sliced")
sprite("caseSpriteChip", 12, -7, 34, 34, atlas="CaseUiAtlas", binding="caseSprite", depth=13)
label(None, 54, -31, 120, 30, 22, WHITE, binding="casesCount", justify="center", pivot="left", depth=14)
hover("chipCases", 192, 48)
rect_close()

rect_open("btnClose", 1824, -20, 52, 52, style="press, hover", depth=12)
sprite(None, 0, 0, 52, 52, atlas="CaseUiAtlas", sprite_name="ui_chip", depth=12, typ="sliced")
sprite(None, 12, -12, 28, 28, atlas="CaseUiAtlas", sprite_name="icon_close", depth=13)
hover("btnClose", 52, 52)
rect_close()

# ======================================================================
# СЦЕНА РУЛЕТКИ (вкладка 0): сайдбар, hero-витрина, лента, действия, нижняя полоса
# ======================================================================
a('\t\t\t<rect name="rouletteScene" pos="0,0" width="%d" height="%d" depth="5" ignoreparentpadding="true">' % (W, H))

RAIL_Y = 484
RAIL_H = 216
STRIP_Y = RAIL_Y + 10
SIDE_X, SIDE_W = 64, 352
STRIP_L, STRIP_R = 416, 1856

# Подкладка ленты идёт под сайдбаром и hero: в игре её скрывает глубина, поэтому
# в XML она объявлена раньше панелей.
sprite("railBand", RAIL_X, -RAIL_Y, RAIL_W, RAIL_H, atlas="CaseUiAtlas", sprite_name="ui_rail", depth=20, typ="sliced")

# ---------- левый сайдбар: баланс ----------
sprite("sideBalance", SIDE_X, -160, SIDE_W, 236, atlas="CaseUiAtlas", sprite_name="ui_neon_panel", depth=36, typ="sliced")
label(None, SIDE_X + 24, -184, SIDE_W - 48, 26, 17, WHITE, key="caseBalanceTitle", depth=38)
sprite(None, SIDE_X + 306, -180, 20, 20, atlas="CaseUiAtlas", sprite_name="icon_info", depth=38)

sprite("sideTokenIcon", SIDE_X + 24, -226, 40, 40, atlas="CaseUiAtlas", binding="tokenSprite", depth=38)
label("sideTokens", SIDE_X + 76, -230, 220, 34, 26, WHITE, depth=38)

sprite("sideCaseIcon", SIDE_X + 24, -292, 40, 40, atlas="CaseUiAtlas", binding="caseSprite", depth=38)
label("sideCases", SIDE_X + 76, -296, 220, 34, 26, WHITE, depth=38)


sprite("sideTotal", SIDE_X, -872, SIDE_W, 56, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=37, typ="sliced")
sprite(None, SIDE_X + 16, -886, 34, 34, atlas="CaseUiAtlas", sprite_name="icon_trophy", depth=38)
label("sideTotalText", SIDE_X + 62, -886, SIDE_W - 78, 28, 16, SILVER, depth=38, overflow="shrinkcontent")

# ---------- hero: витрина кейса, призыв и выбор тира ----------
sprite("heroBg", 416, -160, 944, 304, atlas="CaseUiAtlas", sprite_name="ui_hero_glass", depth=6, typ="sliced")
label("promo1", 444, -184, 420, 32, 21, AMBER, key="casePromo1", depth=10)
label("promo2", 444, -216, 420, 32, 21, AMBER, key="casePromo2", depth=10)
label("promo3", 444, -248, 420, 32, 21, AMBER, key="casePromo3", depth=10)

for i, tkey in enumerate(("caseTierShort1", "caseTierShort2", "caseTierShort3", "caseTierShort4", "caseTierShort5")):
    tx = 900 + i * 88
    rect_open("tierTab%d" % i, tx, -170, 84, 38, style="press, hover", depth=12)
    sprite("tierTabBg%d" % i, 0, 0, 84, 38, atlas="CaseUiAtlas", sprite_name="ui_tab_off", depth=13, typ="sliced")
    label("tierTabLbl%d" % i, 42, -7, 80, 24, 13, WHITE, key=tkey, justify="center", pivot="center", depth=14, overflow="shrinkcontent")
    hover("tierTab%d" % i, 84, 38)
    rect_close()

# Кейс без подиума, сцены и свечения: только сам арт.
sprite("caseArt", 770, -186, 220, 220, atlas="CaseUiAtlas", binding="caseSprite", depth=12)
label("costHintLabel", 444, -298, 300, 20, 12, DIM, key="caseCostLine", depth=12, overflow="shrinkcontent")

# ---------- карточка «Легендарный шанс» ----------
sprite("chanceCard", 1376, -160, 480, 194, atlas="CaseUiAtlas", sprite_name="ui_chance", depth=8, typ="sliced")
label("chanceTitle", 1400, -182, 300, 26, 16, SILVER, key="caseJackpotChance", depth=10)
label("chanceValue", 1400, -212, 230, 74, 54, AMBER, depth=10)
label("chanceSub", 1400, -292, 236, 24, 14, SILVER, key="caseChanceSub", depth=10)
# Арт шанса убран: золотая карточка остаётся чистой, без жёлтого пятна.
# (ui_chance_art / ui_art_plate больше не генерируются.)

# ---------- стоимость под карточкой шанса ----------
sprite("costTile", 1376, -370, 480, 94, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=9, typ="sliced")
sprite(None, 1396, -392, 42, 42, atlas="CaseUiAtlas", sprite_name="icon_info", depth=10)
label("costTileTitle", 1450, -390, 380, 24, 15, SILVER, key="caseCostTileTitle", depth=10)
label("costTileValue", 1450, -420, 380, 26, 16, WHITE, depth=10, overflow="shrinkcontent")

# ---------- лента ----------
# Лента живёт между сайдбаром и правым краем, как в макете; края рисует маска окна.
rect_open("strip", STRIP_X, -STRIP_Y, STRIP_W, CELL_H, depth=21, extra='ignoreparentpadding="true"')
for i in range(N_CELLS):
    rect_open("cell%d" % i, i * STEP, 0, CELL_W, CELL_H, depth=21)
    sprite("bg%d" % i, 0, 0, CELL_W, CELL_H, atlas="CaseUiAtlas", sprite_name="ui_cell", depth=22, typ="sliced")
    sprite("frame%d" % i, 0, 0, CELL_W, CELL_H, atlas="CaseUiAtlas", sprite_name="ui_cell_weapon", depth=23, typ="sliced", visible="false")
    sprite("icon%d" % i, 24, -16, 104, 104, atlas="ItemIconAtlas", binding="c%dsprite" % i, depth=24, visible="c%ditem" % i)
    sprite("kicon%d" % i, 24, -16, 104, 104, atlas="CaseUiAtlas", binding="c%dkind" % i, depth=24, visible="c%dkindOn" % i)
    label("lbl%d" % i, 86, -128, CELL_W - 16, 62, 16, SILVER, binding="c%dname" % i, justify="center", pivot="center", depth=25, overflow="shrinkcontent")
    rect_close()
rect_close()

sprite(None, 0, -RAIL_Y, 180, RAIL_H, atlas="CaseUiAtlas", sprite_name="ui_fade_l", depth=32)
sprite(None, 1720, -RAIL_Y, 200, RAIL_H, atlas="CaseUiAtlas", sprite_name="ui_fade_r", depth=32)
sprite(None, 946, -RAIL_Y + 2, 28, 16, atlas="CaseUiAtlas", sprite_name="ui_tip_down", depth=31)
sprite(None, 946, -RAIL_Y - RAIL_H + 14, 28, 16, atlas="CaseUiAtlas", sprite_name="ui_tip_up", depth=31)

# ---------- панель действий ----------
rect_open("btnFast", 416, -728, 260, 84, style="press, hover", depth=40)
sprite("btnFastBg", 0, 0, 260, 84, atlas="CaseUiAtlas", sprite_name="ui_btn_sec", depth=40, typ="sliced")
label(None, 130, -18, 236, 28, 17, WHITE, key="caseFastOpen", justify="center", pivot="center", depth=41, overflow="shrinkcontent")
label(None, 130, -50, 236, 18, 13, AMBER, text="[F]", justify="center", pivot="center", depth=41)
hover("btnFast", 260, 84)
rect_close()

rect_open("btnOpen", 686, -728, 320, 84, style="press, hover", depth=40)
sprite(None, 0, 0, 320, 84, atlas="CaseUiAtlas", binding="ctaSprite", depth=40, typ="sliced")
label(None, 160, -16, 300, 30, 23, WHITE, binding="ctaText", justify="center", pivot="center", depth=41)
label("costOpen", 160, -48, 300, 18, 13, GOLD_TEXT, justify="center", pivot="center", depth=41, overflow="shrinkcontent")
hover("btnOpen", 320, 84)
rect_close()

rect_open("btnAgain", 1016, -728, 280, 84, style="press, hover", depth=40)
sprite("btnAgainBg", 0, 0, 280, 84, atlas="CaseUiAtlas", sprite_name="ui_btn_sec", depth=40, typ="sliced")
label("btnAgainText", 140, -22, 260, 34, 20, WHITE, key="caseAgain", justify="center", pivot="center", depth=41, overflow="shrinkcontent")
hover("btnAgain", 280, 84)
rect_close()

rect_open("btnBatch", 1306, -728, 550, 84, style="press, hover", depth=40)
sprite("btnBatchBg", 0, 0, 560, 84, atlas="CaseUiAtlas", sprite_name="ui_btn_sec", depth=40, typ="sliced")
label("btnBatchText", 280, -14, 520, 30, 20, WHITE, key="caseBatch5", justify="center", pivot="center", depth=41, overflow="shrinkcontent")
label("costBatch", 280, -46, 520, 18, 13, GOLD_TEXT, justify="center", pivot="center", depth=41, overflow="shrinkcontent")
sprite("batchBadge", 498, -8, 50, 50, atlas="CaseUiAtlas", sprite_name="ui_badge", depth=42)
label(None, 523, -21, 50, 26, 16, WHITE, text="x5", justify="center", pivot="center", depth=43)
hover("btnBatch", 560, 84)
rect_close()

label(None, 960, -830, 1000, 24, 15, "255,154,134,255", binding="notice", justify="center", pivot="center", visible="errorVisible", depth=40)

# ---------- нижняя полоса ----------
sprite("bottomBand", 64, -962, 1792, 66, atlas="CaseUiAtlas", sprite_name="ui_band_purple", depth=8, typ="sliced")
sprite(None, 84, -976, 32, 32, atlas="CaseUiAtlas", sprite_name="icon_clock", depth=10)
label("bottomReset", 128, -978, 600, 26, 15, SILVER, depth=10, overflow="shrinkcontent")
label(None, 1160, -978, 500, 26, 15, "255,232,196,255", key="caseTagline", justify="right", pivot="left", depth=10, overflow="shrinkcontent")
# Водяной знак короны убран: он создавал жёлтое пятно поверх полосы.

# ---------- плашка результата (поверх hero, не трогает ленту) ----------
rect_open("resultPlate", 416, -160, 1440, 304, depth=50)
sprite("resultPlateBg", 0, 0, 1440, 304, atlas="CaseUiAtlas", sprite_name="ui_detail", depth=51, typ="sliced", visible="resultVisible")
sprite("tierLine", 0, 0, 1440, 4, atlas="CaseUiAtlas", sprite_name="ui_line", color="63,155,245,255", depth=52, visible="resultVisible")
sprite("rIcon", 52, -58, 202, 202, atlas="ItemIconAtlas", binding="rIcon", depth=53, visible="rItemOn")
sprite("rKindIcon", 52, -58, 202, 202, atlas="CaseUiAtlas", binding="rKind", depth=54, visible="rKindOn")
label(None, 300, -30, 540, 24, 15, AMBER, binding="rEyebrow", depth=54, visible="resultVisible")
label(None, 300, -62, 780, 60, 34, WHITE, binding="rName", depth=54, overflow="shrinkcontent", visible="resultVisible")
rect_open("stamp", 1258, -22, 146, 34, depth=55, visible="resultVisible")
sprite("stampBg", 0, 0, 146, 34, atlas="CaseUiAtlas", sprite_name="ui_panel", depth=56, typ="sliced", visible="resultVisible")
label(None, 73, -6, 140, 22, 14, AMBER, binding="rStamp", justify="center", pivot="center", depth=57, visible="resultVisible")
rect_close()

sprite("rTile1", 300, -140, 260, 130, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=52, typ="sliced", visible="resultVisible")
label(None, 318, -160, 220, 22, 13, MUTE, binding="rK1", depth=54, visible="resultVisible")
label(None, 318, -196, 220, 34, 22, WHITE, binding="rV1", depth=54, visible="resultVisible")

sprite("rTile2", 578, -140, 260, 130, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=52, typ="sliced", visible="resultVisible")
label(None, 596, -160, 220, 22, 13, MUTE, binding="rK2", depth=54, visible="resultVisible")
label(None, 596, -196, 220, 34, 22, WHITE, binding="rV2", depth=54, visible="resultVisible")

sprite("rTile3", 856, -140, 540, 130, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=52, typ="sliced", visible="resultVisible")
label(None, 874, -160, 500, 22, 13, MUTE, binding="rK3", depth=54, visible="resultVisible")
label(None, 874, -196, 500, 34, 20, WHITE, binding="rV3", depth=54, overflow="shrinkcontent", visible="resultVisible")
rect_close()

# Результат открытия пачкой (5 призов по очереди в XUi)
a('\t\t\t<rect name="batchPanel" pos="160,-184" width="1600" height="712" depth="60" visible="false" ignoreparentpadding="true">')
sprite(None, -160, 184, 1920, 1080, atlas="CaseUiAtlas", sprite_name="ui_scrim", depth=60)
sprite(None, 0, 0, 1600, 712, atlas="CaseUiAtlas", sprite_name="ui_detail", depth=61, typ="sliced")
sprite(None, 0, 0, 1600, 76, atlas="CaseUiAtlas", sprite_name="ui_tabbar", depth=62, typ="sliced")
label(None, 44, -24, 1000, 38, 26, AMBER, key="caseBatchTitle", depth=64)
for i in range(5):
    y = -92 - i * 100
    rect_open("batchRow%d" % i, 44, y, 1512, 86, depth=63)
    sprite(None, 0, 0, 1512, 86, atlas="CaseUiAtlas", sprite_name="ui_card", depth=64, typ="sliced")
    sprite("batchAccent%d" % i, 2, -8, 6, 70, atlas="CaseUiAtlas", sprite_name="ui_line", color="255,186,62,255", depth=65)
    sprite("batchIcon%d" % i, 18, -13, 60, 60, atlas="ItemIconAtlas", sprite_name="kind_missing", depth=66, visible="false")
    sprite("batchKind%d" % i, 18, -13, 60, 60, atlas="CaseUiAtlas", sprite_name="kind_missing", depth=66, visible="false")
    label("batchLine%d" % i, 96, -24, 1380, 38, 20, WHITE, depth=66, overflow="shrinkcontent")
    rect_close()
label("batchTotal", 44, -622, 900, 34, 21, AMBER, depth=64)
rect_open("btnBatchDone", 1196, -610, 360, 68, style="press, hover", depth=65)
sprite(None, 0, 0, 360, 68, atlas="CaseUiAtlas", sprite_name="ui_button", depth=66, typ="sliced")
label(None, 180, -20, 340, 28, 20, WHITE, key="caseBatchClose", justify="center", pivot="center", depth=67)
rect_close()
a('\t\t\t</rect>')  # batchPanel
a('\t\t\t</rect>')  # rouletteScene

# ======================================================================
# ОБЩАЯ ПАНЕЛЬ РАЗДЕЛОВ (внутри windowFrame: 44,-150, 1832x886)
# ======================================================================
a('\t\t\t<rect name="pagePanel" pos="44,-150" width="1832" height="886" depth="6" visible="false" ignoreparentpadding="true">')

# ---------- 1. КОНТРАКТЫ (макет Охотник за удачей_ контракты рулетки.png) ----------
a('\t\t\t\t<rect name="pageContracts" pos="0,0" width="1832" height="886" depth="7" visible="false" ignoreparentpadding="true">')
label(None, 28, -22, 680, 34, 24, WHITE, key="caseAvailableContracts", depth=10)
for i in range(5):
    y = -70 - i * 134
    rect_open("contractCard%d" % i, 24, y, 716, 120, style="press, hover", depth=11)
    sprite("contractCardBg%d" % i, 0, 0, 716, 120, atlas="CaseUiAtlas", sprite_name="ui_card", depth=12, typ="sliced")
    # Цветная полоска редкости убрана: карточка остаётся чистой, без "колхозных" полос.
    sprite("contractIconBg%d" % i, 14, -18, 84, 84, atlas="CaseUiAtlas", sprite_name="ui_icon_tile", depth=13, typ="sliced")
    sprite("contractIcon%d" % i, 20, -24, 72, 72, atlas="CaseUiAtlas", sprite_name="cicon_target", depth=14)
    label("contractCardTitle%d" % i, 108, -16, 390, 28, 19, WHITE, depth=14, overflow="shrinkcontent")
    label("contractCardDesc%d" % i, 108, -46, 390, 22, 14, SILVER, depth=14, overflow="shrinkcontent")
    sprite(None, 108, -80, 290, 14, atlas="CaseUiAtlas", sprite_name="ui_bar_bg", depth=13, typ="sliced")
    sprite("contractBarFill%d" % i, 110, -82, 286, 10, atlas="CaseUiAtlas", sprite_name="ui_bar_fill", depth=14, typ="filled")
    label("contractCardProgress%d" % i, 412, -75, 96, 24, 16, WHITE, justify="left", pivot="left", depth=14)
    sprite("contractRewardCase%d" % i, 526, -32, 56, 56, atlas="CaseUiAtlas", sprite_name="case_rare", depth=14)
    label("contractCardReward%d" % i, 588, -44, 58, 32, 20, WHITE, justify="right", pivot="left", depth=14)
    sprite("contractRewardIcon%d" % i, 654, -42, 36, 36, atlas="CaseUiAtlas", sprite_name="token_rare", depth=14)
    hover("contractCard%d" % i, 716, 120)
    rect_close()

sprite("detailPanelBg", 760, -70, 1048, 656, atlas="CaseUiAtlas", sprite_name="ui_detail", depth=8, typ="sliced")
sprite("detailIcon", 796, -100, 88, 88, atlas="CaseUiAtlas", sprite_name="cicon_target", depth=12)
label("detailTitle", 902, -102, 860, 42, 30, WHITE, depth=12, overflow="shrinkcontent")
label("detailDesc", 902, -150, 860, 28, 17, SILVER, depth=12, overflow="shrinkcontent")

label(None, 796, -222, 300, 26, 18, WHITE, key="caseProgressLabel", depth=12)
sprite(None, 796, -260, 430, 28, atlas="CaseUiAtlas", sprite_name="ui_bar_bg", depth=11, typ="sliced")
sprite("detailBarFill", 799, -263, 424, 22, atlas="CaseUiAtlas", sprite_name="ui_bar_fill", depth=12, typ="filled")
label("detailProgress", 1242, -258, 140, 32, 22, WHITE, justify="left", pivot="left", depth=12)

label(None, 796, -328, 300, 26, 18, WHITE, key="caseRewardLabel", depth=12)
sprite("detailRewardIcon", 796, -372, 62, 62, atlas="CaseUiAtlas", sprite_name="token_rare", depth=12)
label("detailReward", 874, -384, 500, 38, 24, WHITE, depth=12, overflow="shrinkcontent")

# Низ правой панели не должен пустовать: короткая памятка по контрактам.
sprite(None, 786, -456, 996, 120, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=9, typ="sliced")
sprite(None, 804, -474, 36, 36, atlas="CaseUiAtlas", sprite_name="icon_info", depth=10)
label(None, 852, -474, 900, 24, 15, GOLD_TEXT, key="caseContractsHow", depth=10)
label(None, 852, -502, 900, 24, 13, SILVER, key="caseContractsHowLine", depth=10, overflow="shrinkcontent")
label(None, 852, -532, 900, 24, 13, DIM, key="caseContractsHowHint", depth=10, overflow="shrinkcontent")
sprite("detailCaseArt", 1410, -236, 336, 336, atlas="CaseUiAtlas", sprite_name="case_rare", depth=11)

rect_open("detailClaim", 890, -592, 460, 84, style="press, hover", depth=12)
sprite("detailClaimBg", 0, 0, 460, 84, atlas="CaseUiAtlas", sprite_name="ui_button", depth=13, typ="sliced")
sprite("detailClaimGift", 52, -22, 40, 40, atlas="CaseUiAtlas", sprite_name="icon_gift", depth=14)
label("detailClaimText", 104, -24, 326, 36, 22, WHITE, key="caseClaimBig", justify="center", pivot="left", depth=14, overflow="shrinkcontent")
rect_close()

sprite(None, 24, -778, 440, 84, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=8, typ="sliced")
sprite(None, 42, -796, 48, 48, atlas="CaseUiAtlas", sprite_name="icon_clipboard", depth=10)
label(None, 104, -792, 340, 24, 16, WHITE, key="caseActiveContracts", depth=10)
label("tileActive", 104, -822, 340, 28, 21, AMBER, depth=10)

sprite(None, 484, -778, 460, 84, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=8, typ="sliced")
sprite(None, 502, -796, 48, 48, atlas="CaseUiAtlas", sprite_name="icon_clock", depth=10)
label(None, 564, -792, 360, 24, 16, WHITE, key="caseContractsResetLabel", depth=10)
label("tileReset", 564, -822, 360, 28, 21, AMBER, depth=10)

sprite(None, 964, -778, 844, 84, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=8, typ="sliced")
sprite(None, 982, -796, 48, 48, atlas="CaseUiAtlas", sprite_name="icon_info", depth=10)
label(None, 1046, -792, 620, 56, 16, WHITE, key="caseContractsHint", depth=10)
# Водяной знак короны убран: жёлтое пятно на карточке контрактов.
a('\t\t\t\t</rect>')

# ---------- 2. ОБМЕН (карточки «отдаю -> получаю») ----------
a('\t\t\t\t<rect name="pageExchange" pos="0,0" width="1832" height="886" depth="7" visible="false" ignoreparentpadding="true">')
label(None, 40, -24, 800, 36, 26, AMBER, key="caseExchangeTitle", depth=10)
for i, key in enumerate(("caseExchangeTokens", "caseExchangeCases")):
    x = 40 + i * 320
    rect_open("exMode%d" % i, x, -78, 306, 56, style="press, hover", depth=10)
    sprite("exModeBg%d" % i, 0, 0, 306, 56, atlas="CaseUiAtlas", sprite_name="ui_button" if i == 0 else "ui_tab_off", depth=11, typ="sliced")
    label(None, 153, -16, 286, 24, 17, WHITE, key=key, justify="center", pivot="center", depth=12, overflow="shrinkcontent")
    hover("exMode%d" % i, 306, 56)
    rect_close()
for tier in range(1, 6):
    x = 700 + (tier - 1) * 158
    rect_open("exTier%d" % tier, x, -78, 146, 56, style="press, hover", depth=10)
    sprite("exTierBg%d" % tier, 0, 0, 146, 56, atlas="CaseUiAtlas", sprite_name="ui_button" if tier == 1 else "ui_tab_off", depth=11, typ="sliced")
    label(None, 73, -16, 130, 24, 18, WHITE, text="T%d" % tier, justify="center", pivot="center", depth=12)
    hover("exTier%d" % tier, 146, 56)
    rect_close()

# Карточка «отдаю»
sprite(None, 40, -156, 800, 412, atlas="CaseUiAtlas", sprite_name="ui_detail", depth=8, typ="sliced")
label(None, 72, -180, 320, 24, 15, AMBER, key="caseExchangeGive", depth=10)
sprite("exSrcTile", 72, -222, 220, 220, atlas="CaseUiAtlas", sprite_name="ui_icon_tile", depth=9, typ="sliced")
sprite("exSrcIcon", 86, -236, 192, 192, atlas="CaseUiAtlas", binding="exSrcIcon", depth=11)
label("exSrcName", 316, -226, 480, 40, 26, WHITE, depth=11, overflow="shrinkcontent")
label("exSrcHave", 316, -276, 480, 26, 17, SILVER, depth=11, overflow="shrinkcontent")
label("exSrcNeed", 316, -314, 480, 26, 17, DIM, depth=11, overflow="shrinkcontent")
label("exSrcCount", 316, -366, 480, 56, 42, AMBER, depth=11, overflow="shrinkcontent")

# Курс обмена
label("exRate", 812, -430, 200, 28, 18, SILVER, justify="center", pivot="center", depth=11)

# Карточка «получаю»
sprite(None, 992, -156, 800, 412, atlas="CaseUiAtlas", sprite_name="ui_detail", depth=8, typ="sliced")
label(None, 1024, -180, 320, 24, 15, AMBER, key="caseExchangeGet", depth=10)
sprite("exDstTile", 1024, -222, 220, 220, atlas="CaseUiAtlas", sprite_name="ui_icon_tile", depth=9, typ="sliced")
sprite("exDstIcon", 1038, -236, 192, 192, atlas="CaseUiAtlas", binding="exDstIcon", depth=11)
label("exDstName", 1268, -226, 490, 40, 26, WHITE, depth=11, overflow="shrinkcontent")
label("exDstCount", 1268, -286, 490, 56, 42, WHITE, depth=11, overflow="shrinkcontent")
label("exBalance", 1268, -356, 490, 28, 17, DIM, depth=11, overflow="shrinkcontent")

# Количество и подтверждение
sprite(None, 40, -590, 1712, 108, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=9, typ="sliced")
label(None, 68, -614, 220, 28, 18, SILVER, key="caseAmount", depth=10)
rect_open("exMinus", 240, -606, 62, 54, style="press, hover", depth=10)
sprite(None, 0, 0, 62, 54, atlas="CaseUiAtlas", sprite_name="ui_btn_sec", depth=11, typ="sliced")
label(None, 31, -13, 56, 28, 24, WHITE, text="-", justify="center", pivot="center", depth=12)
hover("exMinus", 62, 54)
rect_close()
rect_open("exPlus", 318, -606, 62, 54, style="press, hover", depth=10)
sprite(None, 0, 0, 62, 54, atlas="CaseUiAtlas", sprite_name="ui_btn_sec", depth=11, typ="sliced")
label(None, 31, -13, 56, 28, 24, WHITE, text="+", justify="center", pivot="center", depth=12)
hover("exPlus", 62, 54)
rect_close()
label("exAmount", 404, -612, 160, 40, 28, WHITE, depth=10, overflow="shrinkcontent")

rect_open("exConfirm", 620, -606, 420, 76, style="press, hover", depth=10)
sprite(None, 0, 0, 420, 76, atlas="CaseUiAtlas", sprite_name="ui_button", depth=11, typ="sliced")
label(None, 210, -24, 380, 30, 22, WHITE, key="caseConfirm", justify="center", pivot="center", depth=12)
hover("exConfirm", 420, 76)
rect_close()

label("exPreview", 40, -722, 1200, 36, 24, AMBER, depth=10, overflow="shrinkcontent")
label("exNotice", 40, -766, 1600, 30, 18, "255,154,134,255", depth=10, overflow="shrinkcontent")
label(None, 40, -812, 1680, 26, 16, DIM, key="caseExchangeHint", depth=10, overflow="shrinkcontent")
a('\t\t\t\t</rect>')

# ---------- 3. КОЛЛЕКЦИЯ ----------
a('\t\t\t\t<rect name="pageCollection" pos="0,0" width="1832" height="886" depth="7" visible="false" ignoreparentpadding="true">')
label(None, 36, -24, 700, 36, 24, AMBER, key="caseCollectionTitle", depth=10)
for tier in range(1, 6):
    x = 36 + (tier - 1) * 176
    rect_open("colTier%d" % tier, x, -74, 160, 52, style="press, hover", depth=10)
    sprite("colTierBg%d" % tier, 0, 0, 160, 52, atlas="CaseUiAtlas", sprite_name="ui_button", depth=11, typ="sliced")
    label(None, 80, -15, 140, 22, 17, WHITE, text="T%d" % tier, justify="center", pivot="center", depth=12)
    hover("colTier%d" % tier, 160, 52)
    rect_close()
label("colProgress", 1796, -84, 700, 32, 20, WHITE, justify="right", pivot="right", depth=10)
# 8 x 4 = 32 ячейки: в тир влезает до 29 предметов без прокрутки.
for i in range(32):
    c, r = i % 8, i // 8
    x, y = 36 + c * 226, -150 - r * 164
    sprite("colBg%d" % i, x, y, 214, 148, atlas="CaseUiAtlas", sprite_name="ui_card", depth=8, typ="sliced")
    sprite("colIcon%d" % i, x + 65, y - 12, 84, 84, atlas="ItemIconAtlas", sprite_name="kind_missing", depth=10, visible=True)
    sprite("colKind%d" % i, x + 65, y - 12, 84, 84, atlas="CaseUiAtlas", sprite_name="kind_missing", depth=11)
    label("colName%d" % i, x + 10, y - 102, 194, 40, 14, WHITE, justify="center", pivot="left", depth=10, overflow="shrinkcontent")
label(None, 36, -826, 1600, 26, 15, DIM, key="caseCollectionHint", depth=10)
a('\t\t\t\t</rect>')

# ---------- 4. СТАТИСТИКА И ИСТОРИЯ ----------
a('\t\t\t\t<rect name="pageHistory" pos="0,0" width="1832" height="886" depth="7" visible="false" ignoreparentpadding="true">')
sprite(None, 24, -24, 876, 838, atlas="CaseUiAtlas", sprite_name="ui_detail", depth=8, typ="sliced")
sprite(None, 924, -24, 884, 838, atlas="CaseUiAtlas", sprite_name="ui_detail", depth=8, typ="sliced")
label(None, 52, -46, 820, 34, 24, AMBER, key="caseStatsTitle", depth=10)
label(None, 952, -46, 820, 34, 24, AMBER, key="caseHistoryTitle", depth=10)
# Слева — три KPI-карточки, тиры с полосками и джекпоты; справа — история.
for i, (x, key, icon) in enumerate(((40, "caseStatSpins", "icon_roulette"),
                                    (320, "caseKpiRare", "cicon_skull"),
                                    (600, "caseKpiBest", "icon_trophy"))):
    sprite("kpiTile%d" % i, x, -92, 272, 112, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=9, typ="sliced")
    sprite(None, x + 18, -106, 38, 38, atlas="CaseUiAtlas", sprite_name=icon, depth=10)
    label(None, x + 64, -112, 200, 22, 13, MUTE, key=key, depth=10, overflow="shrinkcontent")
    label("kpiVal%d" % i, x + 18, -148, 240, 46, 32, WHITE, depth=10, overflow="shrinkcontent")

for t in range(1, 6):
    y = -228 - (t - 1) * 64
    sprite(None, 40, y, 844, 56, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=9, typ="sliced")
    label(None, 56, y - 16, 60, 24, 16, WHITE, text="T%d" % t, depth=10)
    label("statTierVal%d" % t, 118, y - 16, 250, 24, 15, SILVER, depth=10, overflow="shrinkcontent")
    sprite(None, 380, y - 22, 372, 12, atlas="CaseUiAtlas", sprite_name="ui_bar_bg", depth=9, typ="sliced")
    sprite("statBar%d" % t, 381, y - 21, 370, 10, atlas="CaseUiAtlas", sprite_name="ui_bar_fill", depth=10, typ="filled")
    label("statTierPity%d" % t, 764, y - 16, 110, 24, 13, DIM, justify="left", pivot="left", depth=10, overflow="shrinkcontent")

label(None, 40, -566, 700, 24, 16, MUTE, key="caseJackpotsLabel", depth=10)
for i, (key, cap) in enumerate((("jackZ", "caseJackZombie"), ("jackH", "caseJackHorde"),
                               ("jackD", "caseJackDemolisher"))):
    x = 40 + i * 284
    sprite(None, x, -596, 272, 84, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=9, typ="sliced")
    label(None, x + 16, -610, 240, 20, 13, MUTE, key=cap, depth=10)
    label(key, x + 16, -636, 240, 34, 26, AMBER, depth=10)

label(None, 40, -712, 844, 26, 14, DIM, key="caseStatsHint", depth=10, overflow="shrinkcontent")

for i in range(12):
    y = -100 - i * 60
    sprite(None, 948, y, 836, 50, atlas="CaseUiAtlas", sprite_name="ui_tile", depth=9, typ="sliced")
    sprite("histAccent%d" % i, 950, y + 4, 5, 42, atlas="CaseUiAtlas", sprite_name="ui_line", depth=10, color="255,186,62,255")
    label("histLine%d" % i, 966, y - 11, 800, 28, 16, WHITE, depth=10, overflow="shrinkcontent")
a('\t\t\t\t</rect>')

# ---------- 5. НАСТРОЙКИ / ЗВУК ----------
a('\t\t\t\t<rect name="pageSound" pos="0,0" width="1832" height="886" depth="7" visible="false" ignoreparentpadding="true">')
sprite(None, 24, -24, 1784, 838, atlas="CaseUiAtlas", sprite_name="ui_detail", depth=8, typ="sliced")
label(None, 60, -50, 800, 36, 26, AMBER, key="caseSettingsTitle", depth=10)

# --- ЗВУК ---
label(None, 60, -108, 600, 24, 16, GOLD_TEXT, key="caseSoundTitle", depth=10)
sprite(None, 60, -132, 1660, 1, atlas="CaseUiAtlas", sprite_name="ui_line", color="255,255,255,40", depth=10)
rect_open("sndToggle", 60, -152, 340, 66, style="press, hover", depth=10)
sprite("sndToggleBg", 0, 0, 340, 66, atlas="CaseUiAtlas", sprite_name="ui_button", depth=11, typ="sliced")
sprite(None, 14, -16, 34, 34, atlas="CaseUiAtlas", sprite_name="icon_volume", depth=12)
label("sndToggleText", 170, -20, 320, 28, 20, WHITE, key="caseSoundOn", justify="center", pivot="center", depth=12)
hover("sndToggle", 340, 66)
rect_close()
label(None, 60, -252, 180, 28, 17, SILVER, key="caseSoundVolume", depth=10)
rect_open("sndMinus", 240, -242, 58, 48, style="press, hover", depth=10)
sprite(None, 0, 0, 58, 48, atlas="CaseUiAtlas", sprite_name="ui_btn_sec", depth=11, typ="sliced")
label(None, 29, -11, 52, 28, 22, WHITE, text="-", justify="center", pivot="center", depth=12)
hover("sndMinus", 58, 48)
rect_close()
rect_open("sndPlus", 306, -242, 58, 48, style="press, hover", depth=10)
sprite(None, 0, 0, 58, 48, atlas="CaseUiAtlas", sprite_name="ui_btn_sec", depth=11, typ="sliced")
label(None, 29, -11, 52, 28, 22, WHITE, text="+", justify="center", pivot="center", depth=12)
hover("sndPlus", 58, 48)
rect_close()
label("sndValue", 384, -248, 120, 36, 22, WHITE, depth=10)
sprite(None, 520, -248, 900, 16, atlas="CaseUiAtlas", sprite_name="ui_bar_bg", depth=9, typ="sliced")
sprite("sndFill", 521, -247, 898, 14, atlas="CaseUiAtlas", sprite_name="ui_bar_fill", depth=10, typ="filled")
label(None, 60, -296, 1200, 22, 13, MUTE, key="caseSoundHint", depth=10, overflow="shrinkcontent")

# --- ИНТЕРФЕЙС ---
label(None, 60, -340, 600, 24, 16, GOLD_TEXT, key="caseInterfaceTitle", depth=10)
sprite(None, 60, -364, 1660, 1, atlas="CaseUiAtlas", sprite_name="ui_line", color="255,255,255,40", depth=10)

# --- УПРАВЛЕНИЕ ---
label(None, 60, -468, 600, 24, 16, GOLD_TEXT, key="caseControlsTitle", depth=10)
sprite(None, 60, -492, 1660, 1, atlas="CaseUiAtlas", sprite_name="ui_line", color="255,255,255,40", depth=10)
for i, key in enumerate(("caseKeyOpen", "caseKeyFast", "caseKeyClose")):
    y = -516 - i * 54
    sprite(None, 60, y, 54, 34, atlas="CaseUiAtlas", sprite_name="ui_key", depth=10)
    label(None, 132, y + 2, 900, 26, 16, SILVER, key=key, depth=10)

# --- СБРОС ---
label(None, 60, -692, 600, 24, 16, GOLD_TEXT, key="caseResetTitle", depth=10)
sprite(None, 60, -716, 1660, 1, atlas="CaseUiAtlas", sprite_name="ui_line", color="255,255,255,40", depth=10)
rect_open("sndReset", 60, -740, 420, 62, style="press, hover", depth=10)
sprite(None, 0, 0, 420, 62, atlas="CaseUiAtlas", sprite_name="ui_btn_sec", depth=11, typ="sliced")
sprite(None, 16, -14, 32, 32, atlas="CaseUiAtlas", sprite_name="icon_reset", depth=12)
label(None, 210, -18, 380, 28, 18, WHITE, key="caseResetUi", justify="center", pivot="center", depth=12)
hover("sndReset", 420, 62)
rect_close()
label(None, 500, -756, 800, 24, 13, MUTE, key="caseResetHint", depth=10, overflow="shrinkcontent")
a('\t\t\t\t</rect>')
a('\t\t\t</rect>')  # pagePanel

a('\t\t</window>')
a('\t</append>')
a('</configs>')

for dst_dir in (CONFIG, MOD_CONFIG):
    os.makedirs(dst_dir, exist_ok=True)
    path = os.path.join(dst_dir, "windows.xml")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    print("написано:", path)
print("строк:", len(out) + 1)
