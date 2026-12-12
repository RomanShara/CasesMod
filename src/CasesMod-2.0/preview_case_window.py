# -*- coding: utf-8 -*-
"""Оффлайн-превью нативного окна: рисует windows.xml по координатам.

Нужен, чтобы проверять геометрию без запуска игры: шрифт приблизительный,
но позиции, размеры, 9-срез и слои настоящие. Запуск:
    python preview_case_window.py [idle|result|contracts|exchange|collection|history|sound]
"""
import os
import sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(ROOT, "ModFiles")
WIN = os.path.join(MOD, "Config", "XUi_InGame", "windows.xml")
ATLAS_DIR = os.path.join(MOD, "UIAtlases", "CaseUiAtlas")
SETTINGS = os.path.join(ATLAS_DIR, "settings.xml")
FONT = r"C:\Windows\Fonts\bahnschrift.ttf"

ATLAS = {
    "CaseUiAtlas": ATLAS_DIR,
    "ItemIconAtlas": ATLAS_DIR,
}
# Игровые иконки предметов лежат в атласе игры, а не в моде: для превью берём
# исходные PNG из Data/ItemIcons.
GAME_ICONS = r"E:\7 Days To Die\Data\ItemIcons"

STATE = sys.argv[1] if len(sys.argv) > 1 else "idle"

PAGE_BY_STATE = {
    "contracts": "pageContracts",
    "exchange": "pageExchange",
    "collection": "pageCollection",
    "history": "pageHistory",
    "sound": "pageSound",
}
PAGE = PAGE_BY_STATE.get(STATE, "")

# Значения биндингов: повторяют то, что отдаёт XUiC_CaseWindow.
B = {
    "tokenSprite": "token_rare", "caseSprite": "case_rare",
    "eyebrow": "CASESMOD", "tokenTitle": "РЕДКИЙ КЕЙС",
    "tokensCount": "3", "tokensLabel": "ЖЕТОНА",
    "casesCount": "2", "casesLabel": "КЕЙСА",
    "caseTitleUpper": "РЕДКИЙ КЕЙС", "subtitle": "ОДИН ЖЕТОН И ОДИН КЕЙС",
    "kContents": "НАГРАДЫ", "vContents": "28", "kJackpot": "ШАНС ДЖЕКПОТА", "vJackpot": "10%",
    "kQuality": "КАЧЕСТВО", "vQuality": "4 / 5",
    "ctaText": "ОТКРЫТЬ" if STATE != "result" else "ЗАБРАТЬ",
    "ctaKey": "SPACE" if STATE != "result" else "ENTER",
    "ctaSprite": "ui_button",
    "escText": "ESC  ЗАКРЫТЬ", "ctaTextColor": "255,250,240,255", "ctaKeyColor": "255,224,148,255",
    "notice": "", "errorVisible": "false",
    "resultVisible": "true" if STATE == "result" else "false",
    "rIcon": "kind_missing", "rItemOn": "false", "rKind": "kind_demolisher", "rKindOn": "true",
    "rEyebrow": "ДЖЕКПОТ", "rName": "10 ДЕМОЛИШЕРОВ ИДУТ",
    "rK1": "СОБЫТИЕ", "rV1": "10", "rK2": "КОЛИЧЕСТВО", "rV2": "10",
    "rK3": "ПОЛОЖЕНО", "rV3": "РЯДОМ", "rStamp": "ЭПИЧЕСКИЙ",
    "tierColor": "190,202,220,200",
    "statsLine": "19 прокруток | лучшее: T5 meleeToolPickT3Auger | засуха: 5",
    "exSrcIcon": "token_legendary", "exSrcName": "Легендарный жетон", "exSrcHave": "Есть: 1",
    "exSrcNeed": "Нужно: 3", "exSrcCount": "x3",
    "exDstIcon": "case_legendary", "exDstName": "Легендарный кейс", "exDstCount": "x1",
    "exAmount": "x1", "exBalance": "Баланс: Легендарный жетон 1 / нужно 3",
    "exRate": "3 : 1", "exPreview": "3 x Легендарный жетон  ->  1 x Легендарный кейс", "exNotice": "",
    "detailTitle": "Коллекция: Легенда", "detailDesc": "Собрать 4 уникальных предмета тира «Легенда».",
    "detailProgress": "2 / 4", "detailReward": "+1 Легендарный жетон",
    "detailClaimText": "Получить награду", "tileActive": "0 / 5", "tileReset": "00:47:12",
    "batchTotal": "Получено призов: 5",
    "colProgress": "8 / 29 собрано",
    "sideTokens": "247", "sideCases": "12", "sideTotalText": "Всего открытий: 128",
    "chanceValue": "21%", "costOpen": "1 жетон + 1 кейс",
    "costBatch": "5 жетонов + 5 кейсов", "costTileValue": "1 жетон + 1 кейс",
    "bottomReset": "Обновление контрактов 00:47:12",
}
if STATE == "result":
    B["costOpen"] = ""
for i, (nm, rar, tm) in enumerate((
    ("Эпический предмет", "Epic", "2 мин"),
    ("Жетоны x10", "Legendary", "5 мин"),
    ("Шлем", "Rare", "8 мин"),
    ("Кейс Epic", "Epic", "12 мин"),
    ("Пистолет", "Uncommon", "15 мин"),
)):
    B["histName%d" % i] = nm
    B["histRar%d" % i] = rar
    B["histTime%d" % i] = tm
def cell_frame(spr):
    if spr.startswith("kind_zombie") or spr.startswith("kind_demolisher"):
        return "ui_cell_zombie"
    if spr.startswith("kind_"):
        return "ui_cell_special"
    for pref, cat in (("gun", "weapon"), ("melee", "weapon"), ("armor", "armor"),
                      ("ammo", "ammo"), ("mod", "mod"), ("medical", "consumable"),
                      ("food", "consumable"), ("drug", "consumable")):
        if spr.startswith(pref):
            return "ui_cell_" + cat
    return "ui_cell_resource"


# Рамки ленты задаются вместе с ячейками ниже (cell_frame).
for i, (title, desc, prog, rew) in enumerate((
    ("Открытие кейсов", "Открыть 12 кейсов и забрать награду!", "7 / 12", "+1"),
    ("Редкие награды", "Получить 3 редких приза из любых кейсов.", "1 / 3", "+1"),
    ("Коллекция: Легенда", "Собрать 4 уникальных предмета тира «Легенда».", "2 / 4", "+1"),
    ("Зомби-джекпоты", "Вызвать 2 зомби-джекпота.", "1 / 2", "+1"),
    ("Любые джекпоты", "Поймать 3 джекпота любого типа.", "0 / 3", "+1"),
)):
    B["contractCardTitle%d" % i] = title
    B["contractCardDesc%d" % i] = desc
    B["contractCardProgress%d" % i] = prog
    B["contractCardReward%d" % i] = rew
for i, line in enumerate((
    "Коробка взрывных болтов (75)",
    "10 ДЕМОЛИШЕРОВ ИДУТ (10)",
    "Одежда убийцы Q6",
    "Слиток железа x200",
    "Патроны 7,62 мм x250",
)):
    B["batchLine%d" % i] = line
for i in range(32):
    B["colName%d" % i] = "Предмет %d" % (i + 1)
    B["colCat%d" % i] = ""
for i in range(6, 32):
    B["colName%d" % i] = ""
    B["colKind%d" % i] = "icon_lock"
for i in range(12):
    B["statLine%d" % i] = "Строка статистики %d" % (i + 1)
    B["histLine%d" % i] = "2026-12-07 19:03 | T5 | Приз %d" % (i + 1)
for i, act in enumerate((STATE in ("idle", "result", "batch"), STATE == "contracts",
                         STATE == "exchange", False, False, False)):
    B["tabBg%d" % i] = "ui_tab_on" if act else "ui_tab_off"
B["sndValue"] = "80%"
B["sndToggleText"] = "ЗВУК ВКЛ"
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
    # Имена элементов ленты в XML: icon0/kicon0/lbl0.
    B["icon%d" % i] = B["c%dsprite" % i]
    B["kicon%d" % i] = B["c%dkind" % i]
    B["lbl%d" % i] = nm
    # В игре рамка видна только под указателем; остальные скрыты.
    B["frame%d" % i] = "ui_cell_pointer" if i == 4 else ""

# Спрайты, которые в игре пишет контроллер (sprite без атрибута sprite).
B["sideTokenIcon"] = B["tokenSprite"]
B["sideCaseIcon"] = B["caseSprite"]
B["caseArt"] = B["caseSprite"]
B["caseSpriteChip"] = B["caseSprite"]
B["tokenSpriteChip"] = B["tokenSprite"]
B["tokenSpriteHead"] = B["tokenSprite"]
for i in range(32):
    B["colIcon%d" % i] = "gunMGT1AK47"
    B["colKind%d" % i] = "kind_missing"
B["kpiVal0"] = "128"
B["kpiVal1"] = "37"
B["kpiVal2"] = "T5"
for t in range(1, 6):
    B["statTierVal%d" % t] = "%d прокрутов" % (t * 9)
    B["statTierPity%d" % t] = "гарант через %d" % (3 - t % 3)
B["jackZ"] = "2"
B["jackH"] = "1"
B["jackD"] = "0"
for i in range(12):
    B["contractBarFill%d" % i] = ""


# Подписи-ключи из windows.xml (text_key): для превью cukup русский текст.
TEXT = {
    "caseTabRoulette": "Рулетка", "caseTabContracts": "Контракты", "caseTabExchange": "Обмен",
    "caseTabCollection": "Коллекция", "caseTabHistory": "Статистика", "caseTabSound": "Настройки",
    "caseTierShort1": "Обычный", "caseTierShort2": "Необычный", "caseTierShort3": "Редкий",
    "caseTierShort4": "Легенда", "caseTierShort5": "Эпик",
    "caseCostLine": "СТОИМОСТЬ: 1 ЖЕТОН + 1 КЕЙС ТОГО ЖЕ ТИРА",
    "caseFastOpen": "БЫСТРОЕ ОТКРЫТИЕ", "caseBatch5": "ОТКРЫТЬ 5", "caseAgain": "ОТКРЫТЬ ЕЩЁ",
    "caseRouletteHint": "Открывайте кейсы: собирайте коллекцию и выполняйте контракты!",
    "caseAvailableContracts": "Доступные контракты",
    "caseProgressLabel": "Прогресс:", "caseRewardLabel": "Награда:", "caseClaimBig": "Получить награду",
    "caseActiveContracts": "Активные контракты:", "caseContractsResetLabel": "Обновление:",
    "caseContractsHint": "Выполняйте контракты и получайте ценные награды!",
    "caseExchangeTitle": "Обмен", "caseExchangeTokens": "Жетоны > кейс",
    "caseExchangeCases": "Кейсы > следующий тир", "caseExchangeGive": "ОТДАЮ",
    "caseExchangeGet": "ПОЛУЧАЮ", "caseAmount": "Количество", "caseConfirm": "Обменять",
    "caseExchangeHint": "Сервер проверяет баланс и списывает предметы до обмена.",
    "caseCollectionTitle": "Коллекция", "caseCollectionHint": "Неизвестные предметы скрыты до первого выпадения.",
    "caseStatsTitle": "Статистика", "caseHistoryTitle": "Последние выпадения",
    "caseSoundTitle": "Звук", "caseSoundVolume": "Громкость",
    "caseSoundHint": "Громкость звуков кейсов, только на этом клиенте.",
    "caseSettingsTitle": "Настройки", "caseInterfaceTitle": "Интерфейс",
    "caseControlsTitle": "Управление", "caseResetTitle": "Сброс",
    "caseSkipAnim": "Пропускать анимацию", "caseSkipHint": "Открытие сразу, без прокрутки.",
    "caseResetUi": "СБРОСИТЬ НАСТРОЙКИ", "caseResetHint": "Звук и анимация вернутся к значениям по умолчанию.",
    "caseKeyOpen": "SPACE — открыть / пропустить", "caseKeyFast": "F — быстрое открытие",
    "caseKeyClose": "ESC — закрыть",
    "caseKpiRare": "РЕДКИХ ПОБЕД", "caseKpiBest": "ЛУЧШИЙ ТИР",
    "caseJackpotsLabel": "ДЖЕКПОТЫ", "caseJackZombie": "ЗОМБИ",
    "caseJackHorde": "ОРДА", "caseJackDemolisher": "ДЕМОЛИШЕР",
    "caseResultPlaced": "ПОЛОЖЕНО",
    "caseStatsHint": "Показатели растут с каждым открытием.",
    "caseStatSpins": "Прокруты", "caseStatPity": "гарант через",
    "caseContractsHow": "КАК РАБОТАЮТ КОНТРАКТЫ",
    "caseContractsHowLine": "Прогресс идёт сам после каждого открытия и убийства. Забирайте награду, когда полоска заполнена.",
    "caseContractsHowHint": "После получения награды слот получает новый контракт через 1 час; 50 уровней на слот (всего 250).",
    "caseBatchTitle": "ОТКРЫТО ЗА РАЗ", "caseBatchClose": "ГОТОВО",
    "caseBalanceTitle": "Ваш баланс", "caseLastPrizes": "Последние призы",
    "caseLegendaryChance": "Легендарный шанс!", "caseChanceSub": "Удача на твоей стороне!",
    "casePromo1": "ОТКРЫВАЙ", "casePromo2": "КЕЙСЫ И ПОЛУЧАЙ",
    "casePromo3": "ЛЕГЕНДАРНЫЕ НАГРАДЫ!",
    "caseCostTileTitle": "Стоимость открытия", "caseJackpotChance": "ШАНС ДЖЕКПОТА",
    "caseTagline": "Case Roulette — больше шансов, больше адреналина!",
}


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


def load_borders():
    res = {}
    try:
        root = ET.parse(SETTINGS).getroot()
        for el in root.findall("sprite"):
            name = el.get("name")
            if not name:
                continue
            res[name] = tuple(number(el.get(k), 0) for k in
                              ("borderleft", "borderright", "bordertop", "borderbottom"))
    except Exception:
        pass
    return res


BORDERS = load_borders()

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


def tint(layer, c):
    if c == (255, 255, 255, 255):
        return layer
    r, g, b, a = layer.split()
    solid = Image.new("RGBA", layer.size, (c[0], c[1], c[2], 255))
    solid.putalpha(a.point(lambda v2: v2 * c[3] // 255))
    return solid


def sliced(tex, w, h, border):
    """9-срез как в NGUI: углы в исходном размере, края тянутся."""
    tw, th = tex.size
    l, r, t, b = border
    l = max(1, min(l, tw // 2 - 1))
    r = max(1, min(r, tw // 2 - 1))
    t = max(1, min(t, th // 2 - 1))
    b = max(1, min(b, th // 2 - 1))
    out = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
    xs = [(0, l, 0, l), (l, tw - r, l, w - r), (tw - r, tw, w - r, w)]
    ys = [(0, t, 0, t), (t, th - b, t, h - b), (th - b, th, h - b, h)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if dx1 <= dx0 or dy1 <= dy0:
                continue
            piece = tex.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS)
            out.alpha_composite(piece, (dx0, dy0))
    return out


def visible(el):
    v = val(el.get("visible"))
    return v != "false"


# Спрайты/подписи, которые контроллер включает в рантайме: в XML у них
# visible="false", в превью смотрим на значение биндинга.
DYNAMIC = ("icon", "frame", "batchIcon", "batchKind", "rIcon", "rKindIcon",
           "histIcon", "histKind", "colIcon", "colKind", "detailClaimGift", "sideTokenIcon", "sideCaseIcon")
ONKEY = {"rIcon": "rItemOn", "rKindIcon": "rKindOn"}


HERO = ("heroBg", "promo1", "promo2", "promo3", "caseGlow", "caseArt", "costHintLabel",
        "chanceCard", "chanceTitle", "chanceValue", "chanceSub", "costTile", "costTileTitle",
        "costTileValue", "tierTab0", "tierTab1", "tierTab2", "tierTab3", "tierTab4",
        "tierTabBg0", "tierTabBg1", "tierTabBg2", "tierTabBg3", "tierTabBg4",
        "tierTabLbl0", "tierTabLbl1", "tierTabLbl2", "tierTabLbl3", "tierTabLbl4")


def forced_visible(el, name, force=False):
    if STATE == "result" and name in HERO:
        return False
    if force and el.get("visible") == "false":
        return True
    if el.get("visible") == "false" and any(name.startswith(p) for p in DYNAMIC):
        on = B.get(ONKEY.get(name, name + "On"), B.get(name, "true"))
        return B.get(name, "") != "" and on != "false"
    if name == "pagePanel":
        return PAGE != ""
    if name == "rouletteScene":
        return PAGE == ""
    if name == "batchPanel":
        return STATE == "batch"
    if PAGE and name == PAGE:
        return True
    if name.startswith("page") and name != "pagePanel":
        return name == PAGE
    return visible(el)


def walk(el, ox, oy, clip=None, force=False):
    for ch in el:
        if ch.tag not in ("sprite", "label", "rect"):
            continue
        name = ch.get("name", "")
        if not forced_visible(ch, name, force):
            continue
        x = ox + number(ch.get("pos", "0,0").split(",")[0])
        y = oy - number(ch.get("pos", "0,0").split(",")[1])
        w = number(ch.get("width"), 0)
        h = number(ch.get("height"), 0)

        if ch.tag == "rect":
            # Лента живёт между сайдбаром и правым краем: в игре ячейки вне
            # этого окна скрывает контроллер, в превью режем так же.
            sub = (0, 1920) if name == "strip" else clip
            # В игре контроллер скрывает ячейку, чей центр вне ленты.
            if name.startswith("cell") and sub and (x + w // 2 < sub[0] or x + w // 2 > sub[1]):
                continue
            sub_force = force
            if name == "resultPlate":
                sub_force = STATE == "result"
            elif name == "batchPanel":
                sub_force = STATE == "batch"
            walk(ch, x, y, sub, sub_force)
            continue
        if clip and (x + w <= clip[0] or x >= clip[1]):
            continue

        if ch.tag == "sprite":
            spr = val(ch.get("sprite"))
            # Активная вкладка в игре получает ui_tab_on из контроллера.
            if name.startswith("tabBg") and B.get(name):
                spr = B[name]
            # Рамки ленты и золотую рамку под указателем тоже ставит контроллер.
            if name.startswith("frame") and B.get(name):
                spr = B[name]
            if not spr and name:
                spr = B.get(name, "")
            src = atlas_img(ch.get("atlas"), spr)
            if src is None:
                continue
            c = color(ch.get("color"))
            if ch.get("type") == "sliced" and spr in BORDERS:
                layer = sliced(src, w, h, BORDERS[spr])
            else:
                layer = src.resize((max(1, w), max(1, h)), Image.LANCZOS)
            layer = tint(layer, c)
            if clip and (x < clip[0] or x + w > clip[1]):
                l0 = max(0, clip[0] - x)
                l1 = min(w, clip[1] - x)
                if l1 <= l0:
                    continue
                layer = layer.crop((l0, 0, l1, layer.size[1]))
                x = x + l0
            img.alpha_composite(layer, (x, y))
            continue

        if ch.tag == "label":
            if clip and (x + w // 2 < clip[0] or x + w // 2 > clip[1]):
                continue
            text = val(ch.get("text")) or (B.get(name, "") if name else "")
            if not text:
                text = TEXT.get(ch.get("text_key", ""), "")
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
suffix = "" if STATE == "idle" else "-" + STATE
OUT = os.path.join(ROOT, "native-preview%s.png" % suffix)
img.convert("RGB").save(OUT)
print("превью:", OUT, img.size)
