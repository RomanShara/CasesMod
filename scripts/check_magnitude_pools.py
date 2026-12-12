# -*- coding: utf-8 -*-
"""Magnitude Stats: сверка пулов кейсов с реальными GS-статами игры и симуляция.

Зачем: «улучшенные предметы со звёздочкой не выпадают». По IL Assembly-CSharp V3.3
звезда (ItemValue/Stat::isBoosted) появляется ТОЛЬКО от усиленного ролла, а он
возможен лишь если
  (1) у ItemClass есть блок <stats> в items.xml, и
  (2) gameStage не ниже gameStage нужной записи GSStat.
Этот скрипт проверяет оба условия на реальных данных игры и численно показывает
вероятность усиления до и после правки.

Запуск: python scripts/check_magnitude_pools.py
Код возврата: 0: всё в порядке, 1: есть проблемы.
"""
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = Path(r"G:/7 Days to Die (2024)/7 Days To Die")
CONFIG = ROOT / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod" / "CasesModConfig.xml"

problems, notes = [], []


def parse_stats(paths):
    """item -> {имя_стата: [(quality, gameStage, chance, min, max), ...]}"""
    out = {}
    for p in paths:
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'<item\s+name="([^"]+)"\s*>', txt):
            name = m.group(1)
            end = txt.find("</item>", m.end())
            if end < 0:
                continue
            block = txt[m.end():end]
            sm = re.search(r"<stats>(.*?)</stats>", block, re.S)
            if not sm:
                continue
            groups = out.setdefault(name, {})
            for st in re.finditer(r'<stat\s+name="([^"]+)"\s+value="([^"]+)"', sm.group(1)):
                parts = [x.strip() for x in st.group(2).split(",")]
                if len(parts) < 5:
                    continue
                try:
                    q = int(float(parts[0]))
                    gs = int(float(parts[1]))
                    ch = float(parts[2])
                    mn = int(round(float(parts[3]) / 0.005))
                    mx = int(round(float(parts[4]) / 0.005))
                except ValueError:
                    continue
                groups.setdefault(st.group(1), []).append((q, gs, ch, mn, mx))
    return out


def find_gs_stat(lst, quality, game_stage, rnd):
    """Точная копия ItemClass::FindGSStat. Возвращает запись или None (quality = -1)."""
    n = len(lst)
    gs = game_stage
    if gs < 0:
        for e in lst:
            if e[0] == quality:
                gs = e[1]
                break
    best = -1
    for i in range(n - 1, -1, -1):
        e = lst[i]
        if e[0] != quality:
            continue
        if e[1] > gs:
            continue
        if best < 0:
            best = e[1]
        elif e[1] < best:
            return None                      # ванильный «не найдено»
        ch = e[2]
        if ch < 1.0 and ch <= rnd.random():
            continue
        return e
    return None


def add_gs_stats(groups, quality, stage, rnd):
    """Точная копия ItemClass::AddGSStats. Возвращает {стат: (base, added)}."""
    written = {}
    for name, lst in groups.items():
        a = 0
        b = 0
        e1 = find_gs_stat(lst, 0, 0, rnd)
        if e1 is not None and e1[0] >= 0:
            a = rnd.randrange(e1[3], e1[4] + 1)
        e2 = find_gs_stat(lst, quality, stage, rnd)
        if e2 is not None and e2[0] > 0:
            b = rnd.randrange(e2[3], e2[4] + 1)
        if a + b != 0:
            written[name] = (a, b)
    return written


def boosted_in_call(groups, quality, stage, rnd):
    return any(b > 0 for _a, b in add_gs_stats(groups, quality, stage, rnd).values())


def p_call(groups, quality, stage, n=20000, seed=12345):
    rnd = random.Random(seed)
    hit = sum(1 for _ in range(n) if boosted_in_call(groups, quality, stage, rnd))
    return hit / n


def stage_new(q):
    """StageFor() после правки: max(0, quality-1)*20 (минимум ванильной формулы)."""
    return max(0, q - 1) * 20


def main():
    # читаем ВСЕ конфиги игры и модов: если сторонний мод однажды добавит <stats>
    # броне или item-моду, проверка это увидит.
    files = [GAME / "Data/Config/items.xml"]
    files += sorted((GAME / "Mods").glob("*/Config/items.xml"))
    stats = parse_stats(files)
    if not stats:
        print("ИГРА НЕ НАЙДЕНА (%s): проверка Magnitude пропущена" % GAME)
        return 0
    notes.append("предметов с блоком <stats>: %d" % len(stats))

    root = ET.parse(CONFIG).getroot()
    cases = root.findall("./Cases/Case")

    # ---------- 1. какие предметы пулов вообще можно усилить ----------
    total_items = old_ok = new_ok = 0
    per_tier = {}
    for c in cases:
        tier = int(c.get("tier"))
        qmin = int(c.get("qualityMin"))
        qmax = int(c.get("qualityMax"))
        rows = []
        for r in c.findall("Reward"):
            if r.get("kind") != "item":
                continue
            name = r.get("name")
            total_items += 1
            if re.match(r"^(gun|meleewpn|armor)", name):
                old_ok += 1
            has = name in stats
            if has:
                new_ok += 1
            rows.append((name, has))
        per_tier[tier] = (qmin, qmax, rows)

    notes.append("наград-предметов в пулах: %d" % total_items)
    notes.append("старая логика (префикс gun/meleeWpn/armor) принимала: %d" % old_ok)
    notes.append("новая логика (наличие <stats>) принимает: %d" % new_ok)

    print("=" * 78)
    print("MAGNITUDE STATS: ПУЛЫ ПРОТИВ РЕАЛЬНЫХ GS-СТАТОВ ИГРЫ")
    print("=" * 78)
    for n in notes:
        print("  " + n)

    print("\nПРЕДМЕТЫ ПУЛОВ БЕЗ GS-СТАТОВ (усиление невозможно это данные игры, а не дефект):")
    for tier in sorted(per_tier):
        qmin, qmax, rows = per_tier[tier]
        bad = sorted(set(n for n, has in rows if not has))
        if not bad:
            continue
        # разложим по категориям: патроны/еда/медицина, броня, моды оружия/брони
        def cat(n):
            if n.startswith("armor"): return "броня"
            if n.startswith("mod"): return "моды оружия/брони"
            return "расходники/патроны/схемы"
        bycat = {}
        for n in bad:
            bycat.setdefault(cat(n), []).append(n)
        print("  тир %d (q%d-%d):" % (tier, qmin, qmax))
        for k in ("расходники/патроны/схемы", "броня", "моды оружия/брони"):
            if k in bycat:
                print("      %-24s %s" % (k + ":", ", ".join(bycat[k])))

    # Отдельно фиксируем: в этой сборке игры блок <stats> есть только у оружия,
    # ближнего боя и инструментов. Если броня или item-мод однажды получат статы
    # (например, сторонним модом) это надо увидеть.
    armor_in_pools = sorted({n for _t, (_a, _b, rows) in per_tier.items()
                             for n, has in rows if n.startswith("armor")})
    mods_in_pools = sorted({n for _t, (_a, _b, rows) in per_tier.items()
                            for n, has in rows if n.startswith("mod")})
    armor_with_stats = [n for n in armor_in_pools if n in stats]
    mods_with_stats = [n for n in mods_in_pools if n in stats]
    print("\n  броня в пулах: %d шт., со <stats>: %d" % (len(armor_in_pools), len(armor_with_stats)))
    print("  моды оружия/брони в пулах: %d шт., со <stats>: %d"
          % (len(mods_in_pools), len(mods_with_stats)))
    if armor_with_stats or mods_with_stats:
        problems.append("у брони или item-модов появились <stats>: пересмотреть Supported(): %s"
                        % (armor_with_stats + mods_with_stats))

    print("\nПРЕДМЕТЫ ПУЛОВ С GS-СТАТАМИ (усиление возможно):")
    for tier in sorted(per_tier):
        qmin, qmax, rows = per_tier[tier]
        good = [n for n, has in rows if has]
        if good:
            print("  тир %d (q%d-%d): %s" % (tier, qmin, qmax, ", ".join(sorted(set(good)))))

    # ---------- 2. симуляция вероятности ----------
    print("\n" + "=" * 78)
    print("ВЕРОЯТНОСТЬ ХОТЯ БЫ ОДНОГО УСИЛЕННОГО СТАТА ЗА ОДИН ВЫЗОВ AddGSStats")
    print("=" * 78)
    print("  %-6s %-5s | %-18s | %-18s | %-18s" %
          ("тир", "q", "старый gs=1", "старый gs=8", "новый StageFor"))
    print("  " + "-" * 74)

    for tier in sorted(per_tier):
        qmin, qmax, rows = per_tier[tier]
        boostable = [n for n, has in rows if has]
        if not boostable:
            problems.append("тир %d: ни одна награда-предмет не имеет GS-статов: "
                            "звёздочка не появится никогда" % tier)
            continue
        # берём первый поддерживаемый предмет как представителя
        rep = stats[boostable[0]]
        for q in range(qmin, qmax + 1):
            p_old1 = p_call(rep, q, 1)
            p_old8 = p_call(rep, q, 8)
            p_new = p_call(rep, q, stage_new(q))
            print("  %-6d %-5d | %-18s | %-18s | %-18s" %
                  (tier, q,
                   "%.1f%%" % (p_old1 * 100),
                   "%.1f%%" % (p_old8 * 100),
                   "%.1f%%" % (p_new * 100)))
            if p_new <= 0.0:
                problems.append("тир %d q%d: усиленный ролл недостижим и после правки" % (tier, q))

    # ---------- 3. вероятность с учётом шанса кейса и 8 попыток ----------
    print("\n" + "=" * 78)
    print("ИТОГОВАЯ ВЕРОЯТНОСТЬ ВЫПАДЕНИЯ УСИЛЕННОГО ПРЕДМЕТА ЗА ОТКРЫТИЕ КЕЙСА")
    print("=" * 78)
    print("  %-6s %-8s %-10s %-14s %-14s" %
          ("тир", "boostCh%", "предмет", "p(1 попытка)", "p(8 попыток)"))
    print("  " + "-" * 66)
    for c in cases:
        tier = int(c.get("tier"))
        chance = int(c.get("boostChance"))
        qmin, qmax, rows = per_tier[tier]
        boostable = [n for n, has in rows if has]
        if not boostable:
            continue
        rep_name = boostable[0]
        rep = stats[rep_name]
        p1 = min(p_call(rep, q, stage_new(q)) for q in range(qmin, qmax + 1))
        p8 = 1.0 - (1.0 - p1) ** 8
        print("  %-6d %-8d %-10s %-14s %-14s" %
              (tier, chance, rep_name[:10],
               "%.1f%%" % (p1 * 100), "%.1f%%" % (p8 * 100)))

    print("\n" + "-" * 78)
    if problems:
        for p in problems:
            print("  [FAIL] " + p)
        print("проблем: %d" % len(problems))
        return 1
    print("  [OK] у каждого тира есть усиливаемые предметы, усиленный ролл достижим")
    print("проблем: 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
