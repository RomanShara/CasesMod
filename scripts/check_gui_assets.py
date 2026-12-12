# -*- coding: utf-8 -*-
"""Проверка графической части CASE ROULETTE без запуска игры.

Что проверяется:
  1. Геометрия GUI: константы читаются ИЗ ИСХОДНИКА CaseOverlay.cs (не дублируются),
     поэтому проверка не может «разойтись» с кодом. Считаются те же формулы, что в OnGUI,
     для 1366x768 и набора других разрешений.
  2. Ресурсы: каждый файл в Textures\\ требуется кодом, и каждый путь из кода существует.
     Лишних (мёртвых) файлов быть не должно.
  3. Пять кейсов и пять жетонов: сопоставление тир -> файл для cases/tokens/frames.
  4. Иконки категорий: все 11 реально достижимы из кода (sp/buff: через Kind=="skillpoints"/"buff").
  5. Локализация: все ключи GUI есть в Localization.csv, колонки EN=7 / RU=17 не пустые.

Запуск: python scripts/check_gui_assets.py
"""
import csv
import os
import re
import sys

ROOT = r"D:\AI_Work\CasesMod"
SRC = os.path.join(ROOT, "src", "CasesMod")
OVERLAY = os.path.join(SRC, "CaseOverlay.cs")
ASSETS = os.path.join(SRC, "CaseAssets.cs")
CATALOG = os.path.join(SRC, "CaseCatalog.cs")
TEX = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Textures")
LOC = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Config", "Localization.csv")

errors = []
warns = []


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def const(src, name):
    # константы могут быть объявлены по несколько в одной строке:
    #   public const float WinW = 880f, WinH = 660f;
    for line in src.splitlines():
        if "const" not in line:
            continue
        for m in re.finditer(r"(\w+)\s*=\s*([0-9.]+)f?\s*[,;]", line + ";"):
            if m.group(1) == name:
                return float(m.group(2))
    errors.append("в CaseOverlay.cs не найдена константа " + name)
    return 0.0


over = read(ASSETS and OVERLAY)
assets_src = read(ASSETS)
cat = read(CATALOG)

# ---------------------------------------------------------------- 1. геометрия
# Одно окно V3: шапка (заголовок + вкладки + ресурсы) фиксирована, всё остальное
# (лента, кнопки, результат, сетка): в вертикальном скролле.
NAMES = ["WinW", "WinH", "PadX", "PadY", "TitleH", "HintH",
         "TabsH", "ResH", "GridGap", "GridCellW",
         "BtnH", "FootBtnH",
         "RouletteCellW", "RouletteCellH", "RouletteHalf", "RouletteHeadH", "RouletteMarkH",
         "RouletteStatusH",
         "BtnMarginPx", "FrameBoxBorderPx", "FrameBoxPadPx", "CardBorderPx", "CardPadPx",
         "PanelBorderPx", "PanelPadPx", "StripBorderPx", "StripPadPx", "LabelMarginPx",
         "PoolRowH", "PoolCardPadPx", "ResultCell", "RouletteCells",
         "SpinAccelFrac", "SpinAccelEnd"]
C = {n: const(over, n) for n in NAMES}
CELLS = int(C["RouletteCells"])
print("Константы из CaseOverlay.cs:")
print("  окно %gx%g, отступы %g/%g, шапка: заголовок %g + вкладки %g + ресурсы %g"
      % (C["WinW"], C["WinH"], C["PadX"], C["PadY"], C["TitleH"], C["TabsH"], C["ResH"]))
print("  кнопки %g, нижние %g, margin %g" % (C["BtnH"], C["FootBtnH"], C["BtnMarginPx"]))
print("  лента: %d ячеек %gx%g, рамка %g, паддинг %g" % (CELLS, C["RouletteCellW"], C["RouletteCellH"], C["StripBorderPx"], C["StripPadPx"]))
print("  сетка: ячейка %g, зазор %g, строка %g" % (C["GridCellW"], C["GridGap"], C["PoolRowH"]))

RESOLUTIONS = [(1366, 768), (1280, 720), (1600, 900), (1920, 1080), (2560, 1440), (3840, 2160), (1024, 768), (800, 600)]


def geometry(sw, sh):
    s = max(0.75, min(1.35, sh / 900.0))
    w = min(C["WinW"] * s, sw - 20.0)
    h = min(C["WinH"] * s, sh - 20.0)
    iw = w - C["PadX"] * 2 * s
    ih = h - C["PadY"] * 2 * s

    # Непрокручиваемая шапка: зеркало DrawWindow: заголовок + вкладки + ресурсы.
    fixed = (C["TitleH"] + C["TabsH"] + C["ResH"] + C["LabelMarginPx"] * 2) * s
    scroll = max(80.0 * s, ih - fixed)

    strip_w = (CELLS * C["RouletteCellW"] + C["StripPadPx"] * 2) * s
    tab_w = iw / 5.0
    return s, w, h, iw, ih, fixed, strip_w, tab_w, scroll


print("\n%-12s %-6s %-11s %-11s %-9s %-11s %-9s %-9s %s"
      % ("разрешение", "scale", "окно", "внутр.", "шапка", "лента", "вкладка", "скролл", "итог"))
for sw, sh in RESOLUTIONS:
    s, w, h, iw, ih, fixed, sw_, tab_w, scroll = geometry(sw, sh)
    checks = [
        ("окно в экран", w <= sw - 20 + 0.5 and h <= sh - 20 + 0.5),
        ("окно не крошечное", w > 400 and h > 300),
        ("шапка", fixed <= ih),
        ("лента по ширине", sw_ <= iw),
        ("вкладка не тесная", tab_w >= 90.0 * s),
        ("скролл", scroll >= 80.0 * s),
    ]
    bad = [n for n, ok in checks if not ok]
    print("%-12s %-6.3f %-11s %-11s %-9.0f %-11.0f %-9.0f %-9.0f %s"
          % ("%dx%d" % (sw, sh), s, "%.0fx%.0f" % (w, h), "%.0fx%.0f" % (iw, ih), fixed,
             sw_, tab_w, scroll, "OK" if not bad else "ПЕРЕПОЛНЕНИЕ: " + ", ".join(bad)))
    if bad:
        errors.append("геометрия %dx%d: %s" % (sw, sh, ", ".join(bad)))

# ---------------------------------------------------------------- 2. сопоставление тир -> файлы
m = re.search(r"TierIds\s*=\s*\{([^}]*)\}", cat)
if not m:
    errors.append("в CaseCatalog.cs не найден TierIds")
    tiers = []
else:
    tiers = [x.strip().strip('"') for x in m.group(1).split(",") if x.strip()]
print("\nТиры из CaseCatalog.cs:", tiers)
if len(tiers) != 5:
    errors.append("ожидалось ровно 5 тиров, найдено %d" % len(tiers))

# ---------------------------------------------------------------- 3. обязательные ресурсы
single = ["bg_casino.png", "pointer.png", "card_slot.png", "magstar.png", "strip_frame.png",
          "strip_glow.png", "win_highlight.png"]
states = ["normal", "hover", "active"]
rows_states = ["normal", "locked"]
kinds = ["weapon", "tool", "armor", "ammo", "consumable", "mod", "resource", "sp", "buff", "zombie", "horde", "demolisher", "missing"]

required = set(single)
for r in tiers:
    rl = r.lower()
    required.add("cases/case_%s.png" % rl)
    required.add("tokens/token_%s.png" % rl)
    required.add("frames/frame_%s.png" % rl)
    required.add("panels/panel_%s.png" % rl)
for st in states:
    required.add("buttons/btn_%s.png" % st)
    required.add("buttons/btn_accent_%s.png" % st)
for st in rows_states:
    required.add("rows/row_%s.png" % st)
for k in kinds:
    required.add("icons/icon_%s.png" % k)

present = set()
for dirpath, _dirs, files in os.walk(TEX):
    for fn in files:
        rel = os.path.relpath(os.path.join(dirpath, fn), TEX).replace("\\", "/")
        present.add(rel)

missing = sorted(required - present)
extra = sorted(present - required)
print("\nРесурсов требуется: %d, найдено: %d" % (len(required), len(present)))
if missing:
    errors.append("отсутствуют файлы: " + ", ".join(missing))
if extra:
    errors.append("лишние (не требуются кодом) файлы: " + ", ".join(extra))
if not missing and not extra:
    print("Состав Textures совпадает с требуемым: 0 отсутствующих, 0 лишних")

# ---------------------------------------------------------------- 4. все ресурсы реально используются
used = set()
# пути, собираемые кодом: "cases", "case_" + r + ".png" и т.п.
if '"cases", "case_"' not in assets_src.replace("\n", " ").replace("  ", " "):
    warns.append("в CaseAssets.cs не найдено построение пути cases/case_*.png")
for token in ['"bg_casino.png"', '"pointer.png"', '"card_slot.png"', '"magstar.png"',
              '"strip_frame.png"', '"strip_glow.png"', '"win_highlight.png"']:
    if token not in assets_src:
        errors.append("CaseAssets.cs не загружает " + token)
    else:
        used.add(token.strip('"'))

# поля-получатели должны читаться в CaseOverlay.cs
for field in ["Background", "Pointer", "CardSlot", "MagStar", "StripFrame", "StripGlow", "WinHighlight",
              "CaseImage", "TokenImage", "RarityFrame", "RarityPanel", "Row", "Button", "KindIcon"]:
    if ("CaseAssets." + field) not in over:
        errors.append("CaseAssets.%s загружается, но не используется в CaseOverlay.cs" % field)
# MissingIcon: внутренний запасной вариант KindIcon, наружу не выходит
if "return MissingIcon;" not in assets_src:
    errors.append("CaseAssets.KindIcon has no MissingIcon fallback")
# every IconKind must be loaded in CaseAssets (1.1.9: icon_horde.png was on disk
# but missing from the load list, so the strip showed "?" for the horde)
for need_icon in ['"weapon"', '"tool"', '"armor"', '"ammo"', '"consumable"', '"mod"',
                  '"resource"', '"sp"', '"buff"', '"zombie"', '"horde"', '"missing"']:
    if need_icon not in assets_src:
        errors.append("CaseAssets.cs does not load icon %s" % need_icon.strip('"'))

# константы отступов должны реально применяться в стилях (иначе проверка геометрии врёт)
consistency = [
    ("MakePanel(CaseAssets.CardSlot, CardBorderPx, PoolCardPadPx)", "карточка строки пула использует CardBorderPx/PoolCardPadPx"),
    ("MakePanel(CaseAssets.StripFrame, StripBorderPx, StripPadPx)", "лента использует StripBorderPx/StripPadPx"),
    ('MakePanel(CaseAssets.Row("normal"), FrameBoxBorderPx, FrameBoxPadPx)', "обычная строка меню использует Row(normal)"),
    ('MakePanel(CaseAssets.Row("locked"), FrameBoxBorderPx, FrameBoxPadPx)', "недоступная строка меню использует Row(locked)"),
    ("MakePanel(CaseAssets.RarityPanel(tier), FrameBoxBorderPx, FrameBoxPadPx)", "выбранная строка использует панель редкости"),
    ("MakePanel(CaseAssets.RarityPanel(tier), PanelBorderPx, PanelPadPx)", "панель редкости использует PanelBorderPx/PanelPadPx"),
    ("RectOffset(BtnMarginPx, BtnMarginPx, BtnMarginPx, BtnMarginPx)", "кнопки используют BtnMarginPx"),
    ("Height(PoolRowH * s)", "ячейка сетки не использует PoolRowH"),
    ("ResultCell * s", "панель результата не использует ResultCell"),
]
for needle, why in consistency:
    if needle not in over:
        errors.append("рассогласование: " + why + " (не найдено `" + needle + "`)")

# --- обязательные элементы интерфейса по ТЗ ---
must_have = [
    ("PlayerAccess.Loc(\"caseSelected\")", "нет визуального выделения выбранного кейса"),
    ("selectedTier = tier", "клик по кейсу не выбирает его"),
    ("caseNeedTokenShort", "нет индикации «нет жетона»"),
    ("caseNeedCaseShort", "нет индикации «нет кейса»"),
    ("RowStyle(", "состояния строки кейса не применяются"),
    ("PanelStyle(", "панель редкости не применяется"),
    ("CaseAssets.StripGlow", "статичная аура ленты рулетки не используется"),
    ("CaseAssets.RarityFrame(CaseOpeningService.Tier)", "победившая ячейка не получает рамку редкости"),
    ("SpinAccelFrac", "нет разгона ленты"),
    ("SpinAccelEnd", "нет согласованного торможения ленты"),
    ("FitCellText(", "нет подгонки подписи ячейки ленты под ширину"),
    ("TextClipping.Clip", "подпись ячейки ленты не обрезается по границам: длинные русские названия вылезут за карточку"),
    ("stTab", "нет однострочного стиля вкладок тиров: название перенесётся и шапка «поедет»"),
]
for needle, why in must_have:
    if needle not in over:
        errors.append("ТЗ не выполнено: " + why)

# --- регрессия 1.2.1: полное название кейса должно помещаться на вкладке ---
# Раньше к названию выбранного тира добавляли " » ВЫБРАН", и «ЭПИЧЕСКИЙ КЕЙС»
# обрезался с обеих сторон (clipping=Clip + выравнивание по центру).
tab_start = over.find("private void DrawTierTabs")
tab_end = over.find("// ---------- строка ресурсов", tab_start)
tabs = over[tab_start:tab_end] if tab_start >= 0 and tab_end > tab_start else ""
if not tabs:
    errors.append("не найден метод DrawTierTabs")
else:
    if "caseSelected" in tabs:
        errors.append("на вкладку снова добавляется «ВЫБРАН»: длинное название обрежется")
    if "string tabName = TierName(tier);" not in tabs or "GUILayout.Label(tabName," not in tabs:
        errors.append("на вкладке печатается не только полное название кейса")
    if "FitTabStyle(tabName, tabW, s)" not in tabs:
        errors.append("название вкладки не подгоняется под её ширину (FitTabStyle)")
if "private GUIStyle FitTabStyle(" not in over:
    errors.append("нет метода FitTabStyle: длинные локализации снова обрежутся")
if "tabStyleCache.Clear()" not in over:
    errors.append("кэш стилей вкладок не сбрасывается при смене масштаба")
strip_start = over.find("private void DrawStrip")
strip_end = over.find("private void DrawControls", strip_start)
if (strip_start < 0 or strip_end < 0 or
        'PlayerAccess.Loc("caseSelected")' not in over[strip_start:strip_end]):
    errors.append("маркер «ВЫБРАН» потерян при переносе в строку состояния над лентой")

# --- всё ниже шапки обязано прокручиваться: пул любой длины не выдавливает кнопки ---
if "BeginScrollView" not in over:
    errors.append("содержимое окна не прокручивается: длинный пул обрежет кнопки")
if "innerH - fixedH" not in over:
    errors.append("высота области прокрутки не выводится из высоты окна за вычетом шапки")

# --- шапка обязана включать вкладки и ресурсы (иначе расчёт fixedH врёт) ---
if "TitleH + TabsH + ResH" not in over:
    errors.append("резерв шапки не учитывает заголовок, вкладки и строку ресурсов: "
                  "низ скролла уедет за границу окна")
if "ModItemScanner.ShortSummary" not in over:
    errors.append("подсказка экрана содержимого печатает не короткую сводку сканера")
if "ModItemScanner.Summary" in over:
    errors.append("в интерфейсе используется полная сводка сканера (Summary): она переносится "
                  "на 2-3 строки и выдавливает кнопки за границу окна")
if "wordWrap = false, clipping = TextClipping.Clip" not in over:
    errors.append("нет стиля однострочной подсказки (wordWrap=false + clipping): "
                  "длинная подсказка снова выдавит кнопки")
if "GUILayout.Height(HintH * s)" not in over:
    errors.append("высота строки подсказки не фиксирована: раскладка «поедет»")

# --- выход из окна обязан быть доступен с любого экрана ---
if "CloseSafe()" not in over:
    errors.append("нет CloseSafe(): выход из окна не сбрасывает завершённую операцию")
if 'GUILayout.Button("X", stBtnClose' not in over:
    errors.append("в заголовке окна нет кнопки закрытия: с экрана без нижних кнопок не выйти")

# --- награда выдаётся автоматически, кнопки «Забрать» быть не должно ---
if 'Loc("caseTake")' in over:
    errors.append("вернулась кнопка «Забрать награду»: награда выдаётся автоматически (ApplyPending)")
if 'Loc("caseCollected")' not in over:
    errors.append("на экране выигрыша нет строки о том, что награда уже выдана")

# --- ячейки ленты: половина обязана соответствовать числу ячеек ---
if int(C["RouletteHalf"]) != CELLS // 2:
    errors.append("RouletteHalf=%d не совпадает с RouletteCells/2=%d" % (int(C["RouletteHalf"]), CELLS // 2))
if CELLS % 2 == 0:
    errors.append("RouletteCells=%d чётное: нет центральной ячейки под маркером" % CELLS)
if "RouletteHalf" not in over.replace("public const int RouletteHalf = 3;", ""):
    errors.append("RouletteHalf объявлен, но не используется в отрисовке ленты")
if "DrawRectOutline(" in over:
    errors.append("вернулся неоновый контур ленты (DrawRectOutline): композиция спокойная, без него")
if "Mathf.Sin(animT" in over:
    errors.append("пульсация в рулетке (Sin(animT)): спокойная композиция без мигания")
if "markR" not in over:
    errors.append("маркер ленты не привязан к прямоугольнику центральной ячейки")
if "stripW > innerW" not in over:
    errors.append("нет страховки на узкое окно: рамка ленты уедет за правый край")
if "CaseAssets.TokenImage(CaseOpeningService.Tier)" in over:
    errors.append("вернулся водяной знак жетона за лентой: спокойная композиция без него")

# --- инвариант: остановка ленты совпадает с фактическим выигрышем ---
open_src = read(os.path.join(SRC, "CaseOpeningService.cs"))
if "if (i == StopIndex)" not in open_src or "Strip.Add(Reward)" not in open_src:
    errors.append("в ленте не гарантировано, что карточка под указателем = реальная награда")
if "Strip.Add(Reward)" in open_src and "Strip.Add(rr)" in open_src:
    pass
else:
    errors.append("не найдено заполнение ленты случайными карточками")
if "pos = e * CaseOpeningService.StopIndex" not in over and "pos = SpinAccelEnd * a * a * CaseOpeningService.StopIndex" not in over:
    errors.append("анимация не сходится к StopIndex: указатель может остановиться не на награде")
if "int center = Mathf.Clamp(Mathf.RoundToInt(pos), 0, Mathf.Max(0, cells - 1));" not in over:
    errors.append("индекс центра ленты не выводится из позиции анимации")
# анимация не должна подменять результат
if "RewardPool.Roll" in over:
    errors.append("GUI выполняет ролл награды: результат должен определяться только сервисом")

# ---------------------------------------------------------------- 5. достижимость иконок категорий
for catname in ["Weapon", "Tool", "Armor", "Ammo", "Consumable", "Resource", "Mod"]:
    if ("RewardCategory." + catname) not in cat:
        errors.append("RewardCategory.%s не найден" % catname)
for need in ['== "skillpoints"', '== "buff"']:
    if need not in over:
        errors.append("IconKind не различает %s -> иконки icon_sp/icon_buff недостижимы" % need)
if 'return "sp"' not in over or 'return "buff"' not in over:
    errors.append("IconKind не возвращает sp/buff")
if '"zombie"' not in over:
    errors.append("иконка zombie не используется")
# 1.1.7: бродячая орда: новая награда EPIC-кейса. Иконка icon_horde.png
# существует только если GUI действительно умеет её показать (лента, экран
# выигрыша, экран содержимого), поэтому проверяем все три места.
if 'return "horde"' not in over:
    errors.append("IconKind не возвращает horde -> icon_horde.png недостижима")
if 'Loc("caseHordeRow")' not in over:
    errors.append("лента/список не подписывает награду horde (нет Loc(\"caseHordeRow\"))")
if 'Loc("caseHorde")' not in over:
    errors.append("экран выигрыша не показывает заголовок бродячей орды")
if 'kind == "horde"' not in over:
    errors.append("в ленте нет отдельной ветки отрисовки для horde")
# в пулах должны реально встречаться skillpoints и buff, иначе sp/buff недостижимы
for kind in ['"skillpoints"', '"buff"']:
    if kind not in cat:
        warns.append("в пулах CaseCatalog нет наград вида %s" % kind)

# ---------------------------------------------------------------- 6. локализация
keys = set(re.findall(r'Loc\("([^"]+)"\)', over))
for t in tiers:
    keys.add("caseTier" + t)
    keys.add("caseDesc" + t)
for k in ["weapon", "tool", "armor", "ammo", "consumable", "resource", "mod", "special", "zombie", "horde"]:
    keys.add("caseCat_" + k)
try:
    rows = list(csv.reader(open(LOC, encoding="utf-8-sig")))
except Exception as ex:
    errors.append("Localization.csv не читается: %s" % ex)
    rows = []
if rows:
    hdr = rows[0]
    if len(hdr) != 20:
        errors.append("Localization.csv: колонок %d, ожидалось 20" % len(hdr))
    if hdr[6].strip().lower() != "english":
        errors.append("Localization.csv: колонка 7 = %r, ожидалось english" % hdr[6])
    if hdr[16].strip().lower() != "russian":
        errors.append("Localization.csv: колонка 17 = %r, ожидалось russian" % hdr[16])
    have = {}
    for r in rows[1:]:
        if r and r[0].strip():
            have[r[0].strip()] = r
    miss = sorted(k for k in keys if k not in have)
    if miss:
        errors.append("нет ключей локализации: " + ", ".join(miss))
    empty = []
    for k, r in have.items():
        if len(r) < 20 or not r[6].strip() or not r[16].strip():
            empty.append(k)
    if empty:
        errors.append("пустые EN/RU у ключей: " + ", ".join(sorted(empty)))
    print("\nЛокализация: строк %d, ключей GUI %d, отсутствуют: %s, пустые: %s"
          % (len(rows) - 1, len(keys), miss or "нет", empty or "нет"))

# ---------------------------------------------------------------- 7. в интерфейсе нет сырых идентификаторов
# Требование ТЗ: на экранах не должно быть внутренних id вместо названий.
# Для наград вида buff мод берёт имя из Localization по id баффа, поэтому ключ
# обязан существовать; для предметов имя берётся из локализации игры.
GAME_LOC = r"E:\7 Days To Die\Data\Config\Localization.csv"
CFG = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "CasesModConfig.xml")
try:
    import xml.etree.ElementTree as ET
    game_keys = set()
    if os.path.exists(GAME_LOC):
        for gr in csv.reader(open(GAME_LOC, encoding="utf-8-sig")):
            if gr and gr[0].strip():
                game_keys.add(gr[0].strip())
    mod_keys = set(have.keys())
    no_key, no_item = [], []
    for case in ET.parse(CFG).getroot().find("Cases"):
        for rw in case.findall("Reward"):
            kind, nm = rw.get("kind"), rw.get("name", "")
            if kind == "buff" and nm not in mod_keys:
                no_key.append(nm)
            elif kind == "item" and game_keys and nm not in game_keys:
                no_item.append(nm)
    print("\nСырые идентификаторы: баффы без ключа: %s | предметы без имени: %s"
          % (sorted(set(no_key)) or "нет", sorted(set(no_item)) or "нет"))
    if no_key:
        errors.append("баффы без локализации: в интерфейсе будет сырой id: " + ", ".join(sorted(set(no_key))))
    if no_item:
        errors.append("предметы без имени в локализации игры: " + ", ".join(sorted(set(no_item))))
    if not game_keys:
        warns.append("локализация игры недоступна: имена предметов не проверены")
except Exception as ex:
    warns.append("проверка сырых идентификаторов пропущена: %s" % ex)

# ---------------------------------------------------------------- 8. целостность PNG
try:
    from PIL import Image
    bad = []
    for rel in sorted(present):
        p = os.path.join(TEX, rel.replace("/", os.sep))
        try:
            im = Image.open(p)
            if im.size[0] < 8 or im.size[1] < 8:
                bad.append("%s (%dx%d)" % (rel, im.size[0], im.size[1]))
        except Exception as ex:
            bad.append("%s (%s)" % (rel, ex))
    if bad:
        errors.append("битые PNG: " + ", ".join(bad))
    else:
        print("PNG: все %d файлов читаются, размеры корректны" % len(present))
except ImportError:
    warns.append("PIL недоступен, проверка целостности PNG пропущена")

# ---------------------------------------------------------------- итог
print("\n" + "=" * 72)
if warns:
    for w in warns:
        print("ПРЕДУПРЕЖДЕНИЕ:", w)
if errors:
    for e in errors:
        print("ОШИБКА:", e)
    print("ИТОГ: %d ошибок, %d предупреждений" % (len(errors), len(warns)))
    sys.exit(1)
print("ИТОГ: 0 ошибок, %d предупреждений: графика, геометрия и локализация согласованы" % len(warns))
