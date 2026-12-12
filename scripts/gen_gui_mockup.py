# -*- coding: utf-8 -*-
"""Визуальный контроль интерфейса CASE ROULETTE (без запуска игры).

Рендерит экраны из РЕАЛЬНЫХ ресурсов мода, по РЕАЛЬНЫМ константам из
`CaseOverlay.cs`, с реальным пулом из `CasesModConfig.xml` и реальными
русскими строками из `Localization.csv`.

Дополнительно выполняет автопроверки:
  * переполнение текста (строка шире отведённого места);
  * выход элементов за границы ОКНА (а не внутренней области: фон окна и строки
    намеренно рисуются по всей ширине окна и не должны считаться дефектом);
  * наложение текстовых блоков друг на друга;
  * пустые или полностью прозрачные изображения;
  * нарушение пропорций при вписывании картинок.

Подписи ячеек ленты подгоняются ТЕМ ЖЕ алгоритмом, что в CaseOverlay.FitCellText
(перенос по словам, затем обрезка с многоточием), поэтому проверка отражает
реальное поведение мода, а не собственную выдуманную метрику.

Это не скриншот игры: метрики текста Unity иные, поэтому картинка проверяет
компоновку, а не пиксельное совпадение. Ограничение зафиксировано в отчёте.

Запуск: python scripts/gen_gui_mockup.py
"""
import csv
import os
import re
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\AI_Work\CasesMod"
SRC = os.path.join(ROOT, "src", "CasesMod")
OVERLAY = os.path.join(SRC, "CaseOverlay.cs")
TEX = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Textures")
LOC = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Config", "Localization.csv")
CFG = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "CasesModConfig.xml")
GAME_LOC = r"G:\7 Days to Die (2024)\7 Days To Die\Data\Config\Localization.csv"
DOCS = os.path.join(ROOT, "docs")

SW, SH = 1366, 768
FONTS = {"r": r"C:\Windows\Fonts\arial.ttf", "b": r"C:\Windows\Fonts\arialbd.ttf"}

_fc = {}
overflows, out_of_bounds, overlaps, empty_assets, aspect_bad = [], [], [], [], []
_tex_cache = {}
_text_rects = []


def font(bold, size):
    k = (bold, max(8, int(size)))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS["b" if bold else "r"], k[1])
    return _fc[k]


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- константы из кода
src = read(OVERLAY)
_C = {}
for line in src.splitlines():
    if "const" in line:
        for m in re.finditer(r"(\w+)\s*=\s*([0-9.]+)f?\s*[,;]", line + ";"):
            _C[m.group(1)] = float(m.group(2))

NEED = ["WinW", "WinH", "PadX", "PadY", "TitleH", "HintH",
        "TabsH", "ResH", "GridGap", "GridCellW",
        "BtnH", "FootBtnH",
        "RouletteCellW", "RouletteCellH", "RouletteHalf", "RouletteHeadH", "RouletteMarkH",
        "RouletteStatusH",
        "BtnMarginPx", "FrameBoxBorderPx", "FrameBoxPadPx", "CardBorderPx", "CardPadPx",
        "PanelBorderPx", "PanelPadPx", "StripBorderPx", "StripPadPx", "LabelMarginPx",
        "PoolRowH", "PoolCardPadPx", "ResultCell", "RouletteCells"]
missing = [n for n in NEED if n not in _C]
if missing:
    sys.exit("в CaseOverlay.cs нет констант: " + ", ".join(missing))
K = {n: _C[n] for n in NEED}
CELLS = int(K["RouletteCells"])

# ---------------------------------------------------------------- данные
mod_ru = {}
for r in list(csv.reader(open(LOC, encoding="utf-8-sig")))[1:]:
    if r and r[0].strip():
        mod_ru[r[0].strip()] = r[16]

game_ru = {}
if os.path.exists(GAME_LOC):
    need = set()
    for case in ET.parse(CFG).getroot().find("Cases"):
        for rw in case.findall("Reward"):
            if rw.get("kind") in ("item", "buff"):
                need.add(rw.get("name"))
    for r in csv.reader(open(GAME_LOC, encoding="utf-8-sig")):
        if r and r[0] in need and len(r) > 16:
            game_ru[r[0]] = r[16]


def loc(key, fb=None):
    return mod_ru.get(key) or (fb if fb is not None else key)


def item_name(iid):
    return game_ru.get(iid) or re.sub(r"^([a-z]+)", r"\1 ", iid)


def buff_name(bid):
    """Порядок как в PlayerAccess.BuffName: <id>, затем <id>Name.
    Локализация мода имеет приоритет: она дополняет ванильную."""
    return (mod_ru.get(bid) or game_ru.get(bid)
            or mod_ru.get(bid + "Name") or game_ru.get(bid + "Name") or bid)


CASES = []
for case in ET.parse(CFG).getroot().find("Cases"):
    d = dict(case.attrib)
    d["rewards"] = [dict(r.attrib) for r in case.findall("Reward")]
    CASES.append(d)
CASES.sort(key=lambda c: int(c["tier"]))
TIERS = [c["id"] for c in CASES]

# ---------------------------------------------------------------- рендер
img = None
dr = None
win_bounds = (0, 0, 0, 0)   # прямоугольник окна: за него не должно выходить НИЧЕГО
bounds = (0, 0, 0, 0)       # внутренняя область окна (паддинги): справочно
screen_tag = ""
s = max(0.75, min(1.35, SH / 900.0))
WIN_W = min(K["WinW"] * s, SW - 20)
WIN_H = min(K["WinH"] * s, SH - 20)


def tex(rel):
    if rel not in _tex_cache:
        p = os.path.join(TEX, rel.replace("/", os.sep))
        if not os.path.exists(p):
            empty_assets.append("нет файла " + rel)
            _tex_cache[rel] = None
        else:
            im = Image.open(p).convert("RGBA")
            if im.getchannel("A").getextrema()[1] == 0:
                empty_assets.append("полностью прозрачен " + rel)
            _tex_cache[rel] = im
    return _tex_cache[rel]


def blend_rect(box, fill):
    """Полупрозрачная заливка.

    ВАЖНО: ImageDraw по RGBA-изображению НЕ смешивает цвет: он записывает
    пиксель вместе с альфой, и при переводе листа в RGB такая заливка становится
    сплошной. Именно из-за этого затемнение краёв ленты и подложка под подписи
    закрашивали ячейки чёрным. Рисуем на отдельном слое и накладываем.
    """
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    if x1 <= x0 or y1 <= y0:
        return
    img.alpha_composite(Image.new("RGBA", (x1 - x0, y1 - y0), fill), (x0, y0))


def check_bounds(x0, y0, x1, y1, tag):
    # Сравниваем с прямоугольником ОКНА, а не с внутренней областью: фон окна,
    # фоны строк и кнопки намеренно рисуются по всей ширине окна, и это не дефект.
    bx0, by0, bx1, by1 = win_bounds
    tol = 1.5
    if x0 < bx0 - tol or y0 < by0 - tol or x1 > bx1 + tol or y1 > by1 + tol:
        out_of_bounds.append("%s: %s вне окна (%.0f,%.0f)-(%.0f,%.0f) при окне (%.0f,%.0f)-(%.0f,%.0f)"
                             % (screen_tag, tag, x0, y0, x1, y1, bx0, by0, bx1, by1))


def paste_tex(t, box, fit=True, tag="", alpha=1.0):
    """Зеркало GUI.DrawTexture + GUI.color с альфой: alpha<1 множит альфа-канал,
    как в IMGUI множит GUI.color (статичная аура ленты рисуется с alpha=0.30)."""
    if t is None:
        return
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    if fit:
        k = min(w / t.width, h / t.height)
        nw, nh = max(1, int(t.width * k)), max(1, int(t.height * k))
        if abs(nw / float(nh) - t.width / float(t.height)) > 0.01:
            aspect_bad.append("%s: пропорции искажены" % (tag or "картинка"))
    else:
        nw, nh = w, h
    piece = t.resize((nw, nh), Image.LANCZOS)
    if alpha < 1.0:
        piece = piece.copy()
        piece.putalpha(piece.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(piece,
                        (x0 + (w - nw) // 2, y0 + (h - nh) // 2))
    check_bounds(x0, y0, x1, y1, tag or "картинка")


def fit_lines(txt, f, maxw):
    """Зеркало CaseOverlay.FitCellText: перенос по словам, затем обрезка с многоточием.

    Так проверка отражает реальное поведение мода: длинное русское название
    переносится, а неразрывное длинное слово укорачивается до «…».
    """
    done, line = [], ""
    for w in txt.split(" "):
        if not w:
            continue
        probe = w if not line else line + " " + w
        if dr.textlength(probe, font=f) <= maxw:
            line = probe
            continue
        if line:
            done.append(line)
            line = ""
        if dr.textlength(w, font=f) <= maxw:
            line = w
            continue
        cut = "…"
        for n in range(len(w) - 1, 0, -1):
            t = w[:n].rstrip() + "…"
            if dr.textlength(t, font=f) <= maxw:
                cut = t
                break
        done.append(cut)
    if line:
        done.append(line)
    return done or [""]


def paste9(t, box, border, tag=""):
    """9-срез: углы и кромки не растягиваются: так же, как GUIStyle.border в IMGUI.

    Обычный stretch раздувал углы панелей редкости в «кляксы» и маскировал
    реальный вид рамок, поэтому рамки рисуются девятью кусками.
    """
    if t is None:
        return
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = x1 - x0, y1 - y0
    b = int(round(border))
    tw, th = t.width, t.height
    if w < 1 or h < 1:
        return
    if b * 2 >= tw or b * 2 >= th or w < b * 2 or h < b * 2:
        img.alpha_composite(t.resize((w, h), Image.LANCZOS), (x0, y0))
        check_bounds(x0, y0, x1, y1, tag or "рамка")
        return
    xs = [(0, b), (b, tw - b), (tw - b, tw)]
    ys = [(0, b), (b, th - b), (th - b, th)]
    dxs = [(0, b), (b, w - b), (w - b, w)]
    dys = [(0, b), (b, h - b), (h - b, h)]
    for i in range(3):
        for j in range(3):
            piece = t.crop((xs[i][0], ys[j][0], xs[i][1], ys[j][1]))
            dw, dh = dxs[i][1] - dxs[i][0], dys[j][1] - dys[j][0]
            if dw <= 0 or dh <= 0 or piece.width < 1 or piece.height < 1:
                continue
            if i == 1 and j == 1:
                piece = piece.resize((dw, dh), Image.LANCZOS)                  # центр тянется
            elif i == 1:
                piece = piece.resize((dw, piece.height), Image.LANCZOS)        # тянется по X
            elif j == 1:
                piece = piece.resize((piece.width, dh), Image.LANCZOS)         # тянется по Y
            img.alpha_composite(piece, (x0 + dxs[i][0], y0 + dys[j][0]))
    check_bounds(x0, y0, x1, y1, tag or "рамка")


def label(x, y, txt, size, color, bold=False, anchor="la", maxw=None, tag="", wrapw=None, fit=False, maxh=None):
    f = font(bold, size)
    if fit and maxw:
        lines = fit_lines(txt, f, maxw)
    else:
        lines = [txt]
        if wrapw:
            lines, cur = [], ""
            for wd in txt.split():
                t = (cur + " " + wd).strip()
                if dr.textlength(t, font=f) <= wrapw or not cur:
                    cur = t
                else:
                    lines.append(cur)
                    cur = wd
            if cur:
                lines.append(cur)
    # многострочный текст в строке фиксированной высоты: перенос не должен «выдавить» строку
    if maxh and len(lines) * size * 1.32 > maxh:
        overflows.append("%s: «%s» %d строк не влезает в %.0fpx (нужно %.0fpx)"
                         % (tag or "текст", txt[:40], len(lines), maxh, len(lines) * size * 1.32))
    lh = size * 1.32
    for i, ln in enumerate(lines):
        wpx = dr.textlength(ln, font=f)
        if maxw and wpx > maxw:
            overflows.append("%s: «%s» %.0fpx > %.0fpx" % (tag or "текст", ln, wpx, maxw))
            dr.rectangle([x, y + i * lh, x + wpx, y + i * lh + size * 1.3], outline=(255, 60, 60, 230), width=2)
        dr.text((x, y + i * lh), ln, font=f, fill=color, anchor=anchor)
        if anchor[0] == "m":
            rx0, rx1 = x - wpx / 2.0, x + wpx / 2.0
        elif anchor[0] == "r":
            rx0, rx1 = x - wpx, x
        else:
            rx0, rx1 = x, x + wpx
        ry0, ry1 = y + i * lh, y + i * lh + size * 1.25
        # anchor "?m": PIL центрирует текст по вертикали вокруг заданной точки,
        # поэтому прямоугольник для проверки наложений надо сдвинуть на половину
        # строки вверх. Без этого заголовок окна «наезжал» на текст под ним.
        if len(anchor) > 1 and anchor[1] == "m":
            ry0 -= size * 0.62
            ry1 -= size * 0.62
        _text_rects.append((screen_tag, tag or "текст", ln, rx0, ry0, rx1, ry1))
        check_bounds(rx0, ry0, rx1, ry1, tag or "текст")
    return lines


def button_c(x, y, w, h, txt, accent=False, size=None, enabled=True, tag="кнопка"):
    t = tex("buttons/btn_accent_normal.png" if accent else "buttons/btn_normal.png")
    # в MakeButton стоит RectOffset(10,10,10,10): рамку рисуем 9-срезом с тем же border
    paste9(t, (x, y, x + w, y + h), 10, tag=tag)
    if not enabled:
        blend_rect([x, y, x + w, y + h], (0, 0, 0, 130))
    fs = size if size else round(13 * s)
    col = (240, 240, 244) if enabled else (150, 150, 156)
    label(x + w / 2, y + h / 2, txt, fs, col, bold=True, anchor="mm", maxw=w - 10, tag=tag)


def panel(x, y, w, h, rel=None, fit=False, tag="панель", border=0):
    if rel:
        if border:
            paste9(tex(rel), (x, y, x + w, y + h), border, tag=tag)
        else:
            paste_tex(tex(rel), (x, y, x + w, y + h), fit=fit, tag=tag)
    else:
        dr.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=(20, 21, 24, 225), outline=(70, 72, 78), width=2)
        check_bounds(x, y, x + w, y + h, tag)


TIER_COLORS = [(199, 199, 204), (77, 209, 92), (66, 143, 255), (255, 194, 51), (184, 82, 255)]
# демонстрационные запасы: у легендарного кейса жетонов нет: показываем состояние «недоступен»
TOKENS = [3, 2, 1, 0, 1]
CASES_CNT = [2, 2, 1, 1, 1]


def new_screen(title):
    """Возвращает (x, y, ширина, высота) внутренней области окна.

    Раньше функция возвращала прямоугольник (x0,y0,x1,y1), а вызывающий код
    распаковывал его как x/y/ширину/высоту: из-за этого «правый край» строки
    уезжал на 1366 px и проверка границ давала сотни ложных срабатываний.
    """
    global img, dr, win_bounds, bounds, screen_tag, _text_rects
    img = Image.new("RGBA", (SW, SH), (18, 18, 20, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    _text_rects = []
    screen_tag = title
    wx = (SW - WIN_W) / 2
    wy = (SH - WIN_H) / 2
    # границы окна выставляются ДО отрисовки: paste_tex сразу проверяет их
    win_bounds = (wx, wy, wx + WIN_W, wy + WIN_H)
    ix, iy = wx + K["PadX"] * s, wy + K["PadY"] * s
    iw, ih = WIN_W - K["PadX"] * 2 * s, WIN_H - K["PadY"] * 2 * s
    bounds = (ix, iy, ix + iw, iy + ih)
    paste_tex(tex("bg_casino.png"), (wx, wy, wx + WIN_W, wy + WIN_H), fit=False, tag="фон окна")
    return ix, iy, iw, ih


def title_bar(ix, iy, iw, tier):
    cell = 30 * s
    tw = 320 * s
    x0 = ix + (iw - (cell + 8 * s + tw)) / 2
    paste_tex(tex("tokens/token_%s.png" % tier.lower()), (x0, iy, x0 + cell, iy + cell), tag="жетон в шапке")
    label(x0 + cell + 8 * s + tw / 2, iy + cell / 2, loc("caseTitle"), round(27 * s),
          TIER_COLORS[TIERS.index(tier)], bold=True, anchor="mm", maxw=tw, tag="заголовок")
    # Кнопка закрытия в правом верхнем углу: есть на КАЖДОМ экране, поэтому даже
    # при неудачной раскладке какого-то экрана выйти из окна всегда есть чем.
    button_c(ix + iw - 40 * s, iy, 38 * s, 30 * s, "X", accent=True, size=round(15 * s), tag="кнопка закрытия")
    return iy + K["TitleH"] * s

# -*- coding: utf-8 -*-
"""Новая однооконная витрина V3: вставляется в gen_gui_mockup.py вместо
draw_menu/draw_contents/draw_roulette/draw_result (см. splice_mockup_single.py).
Зеркалит CaseOverlay.DrawWindow: шапка (заголовок + вкладки + ресурсы),
лента, кнопки, панель результата, сетка пула 2 ряда.
"""


def draw_single(case, selected=3, finished=False):
    sel = CASES[selected - 1]
    ix, iy, iw, ih = new_screen("Одно окно: тир %s" % case["id"])
    y = title_bar(ix, iy, iw, case["id"])
    tier_col = TIER_COLORS[int(case["tier"]) - 1]

    # --- вкладки: 5 шт делят ширину (зеркало DrawTierTabs) ---
    tab_w = iw / 5.0
    for i, c in enumerate(CASES):
        tx = ix + i * tab_w
        ready = TOKENS[i] > 0 and CASES_CNT[i] > 0
        is_sel = (i + 1) == selected
        bg = ("rows/row_locked.png" if not ready else
              ("panels/panel_%s.png" % c["id"].lower() if is_sel else "rows/row_normal.png"))
        panel(tx + 1, y, tab_w - 2, K["TabsH"] * s, rel=bg, fit=False,
              tag="вкладка", border=K["FrameBoxBorderPx"])
        cell = 40 * s
        cx0 = tx + (tab_w - cell) / 2
        paste_tex(tex("frames/frame_%s.png" % c["id"].lower()),
                  (cx0, y + 2, cx0 + cell, y + 2 + cell), fit=False, tag="кейс вкладки")
        inset = cell * 0.10
        paste_tex(tex("cases/case_%s.png" % c["id"].lower()),
                  (cx0 + inset, y + 2 + inset, cx0 + cell - inset, y + 2 + cell - inset),
                  tag="кейс вкладки")
        col = TIER_COLORS[i] if is_sel else (140, 140, 145)
        # Зеркало CaseOverlay.DrawTierTabs + FitTabStyle: на вкладке ТОЛЬКО полное
        # название кейса, шрифт уменьшается до 8*s, чтобы оно поместилось целиком.
        tab_txt = loc("caseTier" + c["id"])
        tab_fs = round(12 * s)
        tab_min = max(7, round(8 * s))
        while (tab_fs > tab_min and
               dr.textlength(tab_txt, font=font(is_sel, tab_fs)) > tab_w - 8 * s):
            tab_fs -= 1
        label(tx + tab_w / 2, y + 2 + cell + 1, tab_txt,
              tab_fs, col, bold=is_sel, anchor="ma", maxw=tab_w - 8 * s,
              tag="название вкладки")
    y += K["TabsH"] * s

    # --- строка ресурсов (зеркало DrawResLine): ровно одна строка ---
    tx = ix
    paste_tex(tex("tokens/token_%s.png" % sel["id"].lower()),
              (tx, y + 2 * s, tx + 22 * s, y + 24 * s), tag="жетон в строке")
    tx += 26 * s
    label(tx, y + 13 * s, "%s: %d" % (loc("caseTokens"), TOKENS[selected - 1]),
          round(13 * s), (238, 238, 244), anchor="lm", maxw=130 * s, tag="жетоны в строке")
    tx += 134 * s
    paste_tex(tex("cases/case_%s.png" % sel["id"].lower()),
              (tx, y + 2 * s, tx + 22 * s, y + 24 * s), tag="кейс в строке")
    tx += 26 * s
    label(tx, y + 13 * s,
          "%s: %d   |   %s: 1+1   |   %s: %s-%s   |   %s: %s%%"
          % (loc("caseCases"), CASES_CNT[selected - 1], loc("caseCost"),
             loc("caseQuality"), sel["qualityMin"], sel["qualityMax"],
             loc("caseZombieRow"), sel["zombieChance"]),
          round(12 * s), (200, 203, 212), anchor="lm", maxw=ix + iw - tx,
          tag="ресурсы/цена")
    y += K["ResH"] * s

    # --- лента (как была, без хвоста статуса/кнопок) ---
    label(ix, y + K["RouletteHeadH"] * s / 2, loc("caseTier" + case["id"]), round(19 * s),
          tier_col, bold=True, anchor="lm", maxw=260 * s, tag="тир на ленте")
    # Маркер «ВЫБРАН» перенесён сюда из вкладки: там он обрезал длинное название.
    label(ix + 264 * s, y + K["RouletteHeadH"] * s / 2,
          "» " + loc("caseSelected"), round(11 * s), (255, 204, 82),
          bold=True, anchor="lm", maxw=90 * s, tag="выбран")
    txx = ix + iw - 300 * s
    paste_tex(tex("tokens/token_%s.png" % case["id"].lower()),
              (txx, y + 1 * s, txx + 20 * s, y + 21 * s), tag="жетон на ленте")
    label(txx + 24 * s, y + K["RouletteHeadH"] * s / 2, "%s: 3" % loc("caseTokens"),
          round(14 * s), (238, 238, 244), anchor="lm", maxw=150 * s, tag="жетоны на ленте")
    label(txx + 190 * s, y + K["RouletteHeadH"] * s / 2, "%s: 2" % loc("caseCases"),
          round(14 * s), (238, 238, 244), anchor="lm", maxw=150 * s, tag="кейсы на ленте")
    y += K["RouletteHeadH"] * s

    strip_w = (CELLS * K["RouletteCellW"] + K["StripPadPx"] * 2) * s
    strip_h = (K["RouletteCellH"] + K["StripPadPx"] * 2) * s
    sx = ix + (iw - strip_w) / 2
    paste_tex(tex("pointer.png"), (ix + iw / 2 - 26 * s, y, ix + iw / 2 + 26 * s, y + K["RouletteMarkH"] * s),
              tag="указатель")
    y += K["RouletteMarkH"] * s
    # статичная аура только во вращении, альфа 0.30 как в моде
    if not finished:
        paste_tex(tex("strip_glow.png"), (sx - 30 * s, y - 30 * s, sx + strip_w + 30 * s, y + strip_h + 30 * s),
                  fit=False, tag="аура ленты", alpha=0.30)
    paste9(tex("strip_frame.png"), (sx, y, sx + strip_w, y + strip_h), K["StripBorderPx"], tag="рамка ленты")

    pad = K["StripPadPx"] * s
    cw, ch = K["RouletteCellW"] * s, K["RouletteCellH"] * s
    cx, cy = sx + pad, y + pad
    center = CELLS // 2
    for i in range(CELLS):
        r = case["rewards"][i % len(case["rewards"])]
        kind = r.get("category", "consumable")
        ic = {"weapon": "weapon", "tool": "tool", "armor": "armor", "ammo": "ammo", "consumable": "consumable",
              "mod": "mod", "resource": "resource", "zombie": "zombie"}.get(kind, "missing")
        if r.get("kind") == "skillpoints":
            ic = "sp"
        elif r.get("kind") == "buff":
            ic = "buff"
        paste9(tex("card_slot.png"), (cx, cy, cx + cw, cy + ch), K["CardBorderPx"], tag="карточка ленты")
        if finished and i == center:
            paste_tex(tex("win_highlight.png"), (cx + 2 * s, cy + 2 * s, cx + cw - 2 * s, cy + ch - 2 * s), tag="подсветка")
        col = (232, 51, 46) if kind == "zombie" else tier_col
        dr.rectangle([cx + 6 * s, cy + 4 * s, cx + cw - 6 * s, cy + 8 * s], fill=col + (255,))
        blend_rect([cx + 4 * s, cy + ch - 32 * s, cx + cw - 4 * s, cy + ch - 4 * s], (0, 0, 0, 140))
        if finished and i == center:
            paste_tex(tex("frames/frame_%s.png" % case["id"].lower()), (cx, cy, cx + cw, cy + ch), fit=False,
                      tag="рамка победителя")
        paste_tex(tex("icons/icon_%s.png" % ic), (cx + 12 * s, cy + 10 * s, cx + cw - 12 * s, cy + 56 * s),
                  tag="иконка ленты")
        nm = item_name(r["name"]) if r.get("kind") == "item" else (
            "+%s SP" % r.get("count", 1) if r.get("kind") == "skillpoints" else buff_name(r.get("name", "")))
        label(cx + cw / 2, cy + ch - 30 * s, nm, round(12 * s), (248, 248, 252), anchor="ma",
              maxw=cw - 8 * s, fit=True, tag="ячейка ленты")
        dist = abs(i - center)
        fade = 1.0 if dist == 0 else (0.84 if dist == 1 else (0.58 if dist == 2 else 0.34))
        if fade < 1.0:
            blend_rect([cx, cy, cx + cw, cy + ch], (0, 0, 0, int(255 * (1 - fade) * 0.88)))
        cx += cw
    y += strip_h

    # маркер: статичная золотая линия через центральную ячейку
    mark_x0 = sx + pad + center * cw
    mcx = (mark_x0 + mark_x0 + cw) / 2
    dr.rectangle([mcx - 1.5 * s, y - strip_h + pad - 5 * s, mcx + 1.5 * s, y - pad + 5 * s], fill=(255, 209, 82, 230))
    y += 2 * s

    # --- кнопки и статус (зеркало DrawControls) ---
    st_txt = loc("caseRolling") if not finished else loc("caseCollected")
    label(ix, y + 3, st_txt, round(12 * s), (185, 190, 200), maxw=iw, tag="статус")
    y += K["HintH"] * s
    fh = K["FootBtnH"] * s
    button_c(ix, y + K["BtnMarginPx"] * s, 280 * s, fh, loc("caseOpen"), accent=True, size=round(14 * s))
    button_c(ix + iw - 160 * s, y + K["BtnMarginPx"] * s, 160 * s, fh, loc("caseClose"), size=round(14 * s))
    y += fh + K["BtnMarginPx"] * 2 * s

    # --- панель результата, компактная (в моде иконка ResultCell; здесь 96s,
    # чтобы витрина 1366x768 осталась компоновкой, а не скроллом) ---
    r = case["rewards"][0]
    cell = 96 * s
    ppad = K["PanelPadPx"] * s
    panel_h = cell + ppad * 2
    panel(ix, y, iw, panel_h, rel="panels/panel_%s.png" % case["id"].lower(), tag="панель результата",
          border=K["PanelBorderPx"])
    cxx, cyy = ix + (iw - (cell + 16 * s + 420 * s)) / 2, y + ppad
    if finished:
        paste_tex(tex("win_highlight.png"), (cxx - 10 * s, cyy - 10 * s, cxx + cell + 10 * s, cyy + cell + 10 * s),
                  tag="подсветка результата")
    paste_tex(tex("frames/frame_%s.png" % case["id"].lower()), (cxx, cyy, cxx + cell, cyy + cell), fit=False,
              tag="рамка результата")
    inset = cell * 0.14
    if finished:
        paste_tex(tex("icons/icon_weapon.png"), (cxx + inset, cyy + inset, cxx + cell - inset, cyy + cell - inset),
                  tag="иконка результата")
    else:
        label(cxx + cell / 2, cyy + cell / 2, "?", round(28 * s), (150, 150, 160), anchor="mm", tag="прочерк")
    tx = cxx + cell + 16 * s
    if finished:
        label(tx, cyy + 4 * s, item_name(r["name"]), round(15 * s), (245, 245, 248), bold=True,
              maxw=420 * s, tag="название выигрыша")
        label(tx, cyy + 28 * s, "%s: %s   |   %s: Q%s" % (loc("caseTier"), loc("caseTier" + case["id"]),
              loc("caseQuality"), case["qualityMin"]), round(12 * s), (215, 215, 222), maxw=420 * s,
              tag="тир/качество")
        label(tx, cyy + 48 * s, loc("caseCollected"), round(11 * s), (185, 190, 200), maxw=420 * s,
              tag="награда выдана")
    else:
        label(tx, cyy + 20 * s, loc("caseHowToGet"), round(12 * s), (200, 203, 212), maxw=420 * s,
              wrapw=420 * s, tag="подсказка результата")
    y += panel_h + 6 * s

    # --- сетка пула: 2 ряда по горизонтали (зеркало DrawPoolGrid) ---
    label(ix, y + 3, "%s %s [курируемые + сканер]" % (loc("caseContentsHint"), "…"),
          round(12 * s), (185, 190, 200), maxw=iw, tag="заголовок сетки")
    y += K["HintH"] * s
    rows = [("zombie", None, loc("caseZombieRow"), "%s%%" % case["zombieChance"])]
    total_w = sum(int(x.get("weight", 0)) for x in case["rewards"]) or 1
    nonz = 1.0 - int(case["zombieChance"]) / 100.0
    for x in case["rewards"]:
        kind = x.get("kind", "item")
        nm = x.get("name", "")
        lbl = item_name(nm) if kind == "item" else (
            loc("casePoints") + ": +" + str(x.get("count", 1)) if kind == "skillpoints" else buff_name(nm))
        rows.append((x.get("category", "consumable"), x, lbl, "%.1f%%" % (nonz * int(x.get("weight", 0)) / total_w * 100)))
    gcw = K["GridCellW"] * s
    grh = K["PoolRowH"] * s
    per_row = max(1, int(iw // (gcw + K["GridGap"] * s)))
    for row in range(2):
        gx = ix
        for col in range(per_row):
            idx = row * per_row + col
            if idx >= len(rows):
                break
            kind, x, lbl, pct = rows[idx]
            ic = {"weapon": "weapon", "tool": "tool", "armor": "armor", "ammo": "ammo", "consumable": "consumable",
                  "mod": "mod", "resource": "resource", "zombie": "zombie"}.get(kind, "missing")
            if x is not None and x.get("kind") == "skillpoints":
                ic = "sp"
            elif x is not None and x.get("kind") == "buff":
                ic = "buff"
            paste9(tex("card_slot.png"), (gx, y, gx + gcw, y + grh), K["CardBorderPx"], tag="ячейка сетки")
            paste_tex(tex("icons/icon_%s.png" % ic), (gx + 4 * s, y + 5 * s, gx + 32 * s, y + grh - 5 * s),
                      tag="иконка сетки")
            label(gx + 36 * s, y + grh / 2, lbl, round(13 * s), (240, 240, 246), anchor="lm",
                  maxw=gcw - 100 * s, fit=True, tag="название сетки")
            label(gx + gcw - 4 * s, y + grh / 2, pct, round(13 * s), (255, 219, 133), anchor="rm",
                  maxw=60 * s, tag="шанс сетки")
            gx += gcw + K["GridGap"] * s
        y += grh + K["GridGap"] * s
    label(ix + iw / 2, y, "->", round(14 * s), (150, 150, 160), anchor="ma", tag="скролл сетки")
    return img


def check_overlaps():
    by_screen = {}
    for t in _text_rects:
        by_screen.setdefault(t[0], []).append(t)
    for name, items in by_screen.items():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                ox = min(a[5], b[5]) - max(a[3], b[3])
                oy = min(a[6], b[6]) - max(a[4], b[4])
                if ox > 2 and oy > 2:
                    area = ox * oy
                    amin = min((a[5] - a[3]) * (a[6] - a[4]), (b[5] - b[3]) * (b[6] - b[4]))
                    if amin > 0 and area / amin > 0.30:
                        overlaps.append("%s: «%s» и «%s» перекрываются на %.0f%%"
                                        % (name, a[2][:28], b[2][:28], 100 * area / amin))


# ---------------------------------------------------------------- листы
def stack(screens, name, note):
    out = Image.new("RGB", (SW, SH * len(screens)), (10, 10, 12))
    d = ImageDraw.Draw(out)
    for i, im in enumerate(screens):
        out.paste(im.convert("RGB"), (0, i * SH))
        d.rectangle([0, i * SH, SW, i * SH + 2], fill=(179, 11, 11))
        d.text((10, i * SH + 6), note[i], font=font(True, 15), fill=(255, 210, 90))
    p = os.path.join(DOCS, name)
    out.save(p)
    print("->", p, out.size)


def half(im):
    return im.convert("RGB").resize((SW // 2, SH // 2), Image.LANCZOS)


stack([draw_single(CASES[2], selected=3, finished=False), draw_single(CASES[4], selected=5, finished=True)],
      "GUI-MOCKUP-1366x768.png",
      ["1. Одно окно: тир 3 Rare, лента крутится",
       "2. Одно окно: тир 5 Epic, выигрыш"])

sheet = Image.new("RGB", (SW, SH * len(CASES)), (10, 10, 12))
d = ImageDraw.Draw(sheet)
for i, c in enumerate(CASES):
    rl = half(draw_single(c, selected=i + 1, finished=False))
    rs = half(draw_single(c, selected=i + 1, finished=True))
    y0 = i * SH
    sheet.paste(rl, (0, y0))
    sheet.paste(rs, (SW // 2, y0))
    d.rectangle([0, y0, SW, y0 + 2], fill=(179, 11, 11))
    d.text((8, y0 + 4), "%d. %s: вращение | выигрыш" % (i + 1, c["id"]),
           font=font(True, 13), fill=(255, 210, 90))
sheet.save(os.path.join(DOCS, "GUI-ALL-TIERS.png"))
print("->", os.path.join(DOCS, "GUI-ALL-TIERS.png"), sheet.size)

check_overlaps()

print("\n" + "=" * 72)
print("ВИЗУАЛЬНЫЙ КОНТРОЛЬ")
print("=" * 72)
print("переполнение текста:      %d" % len(overflows))
print("выход за границы окна:    %d" % len(out_of_bounds))
print("наложения текста:         %d" % len(overlaps))
print("пустые изображения:       %d" % len(empty_assets))
print("искажение пропорций:      %d" % len(aspect_bad))
for title, lst in (("ПЕРЕПОЛНЕНИЕ", overflows), ("ГРАНИЦЫ", out_of_bounds),
                   ("НАЛОЖЕНИЕ", overlaps), ("ПУСТО", empty_assets), ("ПРОПОРЦИИ", aspect_bad)):
    for x in lst[:12]:
        print("  %s: %s" % (title, x))
bad = len(overflows) + len(out_of_bounds) + len(overlaps) + len(empty_assets) + len(aspect_bad)
print("-" * 72)
print("ИТОГ: %s" % ("0 дефектов компоновки" if bad == 0 else "%d дефектов" % bad))
sys.exit(1 if bad else 0)
