#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sim_scanner_pool.py: симуляция сканера модовых предметов CasesMod.

Читает items.xml / item_modifiers.xml / blocks.xml из установленной игры и из
всех модов, разрешает цепочки Extends и применяет НОВУЮ логику классификации
(ItemTags -> DisplayType -> префикс имени), чтобы предсказать состав пулов
ДО запуска игры.

Зачем: правка 1.1.6 меняет классификацию сканера. Проверить её «в игре» нельзя
без запуска, а сломать пул легко. Скрипт повторяет логику ModItemScanner /
CaseCatalog.CategoryOf и печатает, что именно попадёт в пул.

Запуск:
  python scripts/sim_scanner_pool.py            # сводка
  python scripts/sim_scanner_pool.py --list     # + список принятых по тирам
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

GAME = r"G:\7 Days to Die (2024)\7 Days To Die"
DATA = os.path.join(GAME, "Data", "Config")
MODS = os.path.join(GAME, "Mods")

# --- категории (совпадают с RewardCategory) ---
WEAPON, TOOL, ARMOR, AMMO = "weapon", "tool", "armor", "ammo"
CONSUMABLE, RESOURCE, MOD, SPECIAL = "consumable", "resource", "mod", "special"

# категории, которые сканер принимает (IncludedCategories)
INCLUDED = {WEAPON, TOOL, ARMOR, AMMO, MOD}

BLACKLIST = ["admin", "test", "parts", "quest", "challenge", "cnt", "zpack", "casemod_"]

# TierRule: префикс -> кейс (приоритетнее ItemTechType)
TIER_RULES = [
    ("nsgodsteel", 5), ("nshero", 5), ("nslonginus", 5), ("ark", 5),
    ("nswgs", 4), ("nswan", 4), ("nswhv", 4), ("nsgun", 4), ("nsrelic", 4),
    ("nscoreknife", 3), ("nstool", 3),
]
TECH_TYPE_TO_CASE = {"T0": 1, "T1": 1, "T2": 2, "T3": 3}


def read_xml(path):
    """Возвращает корень или None. Игра пишет UTF-8, но моды бывают cp1251."""
    for enc in ("utf-8-sig", "utf-8", "cp1251"):
        try:
            return ET.parse(path).getroot()
        except (ET.ParseError, UnicodeDecodeError):
            continue
        except OSError:
            return None
    return None


def prop_map(node):
    """<item>/<item_modifier> -> {property name: value}"""
    d = {}
    for p in node.findall("property"):
        n = p.get("name")
        if n:
            d[n] = p.get("value", "")
    return d


def collect(kind):
    """Собирает все <item>/<item_modifier> из игры и модов. kind: 'item'|'item_modifier'."""
    fname = "items.xml" if kind == "item" else "item_modifiers.xml"
    files = []
    p = os.path.join(DATA, fname)
    if os.path.exists(p):
        files.append(p)
    for d in sorted(os.listdir(MODS)) if os.path.isdir(MODS) else []:
        p = os.path.join(MODS, d, "Config", fname)
        if os.path.exists(p):
            files.append(p)

    out = {}
    for f in files:
        root = read_xml(f)
        if root is None:
            print(f"  [WRN] не разобран: {f}")
            continue
        for node in root.iter(kind):
            name = node.get("name")
            if name:
                out[name] = prop_map(node)
    return out


def block_names():
    """Имена, которые в игре являются блоками (ItemClassBlock): сканер их не берёт."""
    names = set()
    root = read_xml(os.path.join(DATA, "blocks.xml"))
    if root is not None:
        for node in root.iter("block"):
            n = node.get("name")
            if n:
                names.add(n)
    for d in sorted(os.listdir(MODS)) if os.path.isdir(MODS) else []:
        p = os.path.join(MODS, d, "Config", "blocks.xml")
        if os.path.exists(p):
            root = read_xml(p)
            if root is not None:
                for node in root.iter("block"):
                    n = node.get("name")
                    if n:
                        names.add(n)
    return names


def effective(name, items, cache, depth=0):
    """Разрешает Extends: свои свойства + унаследованные.

    ВАЖНО: CreativeMode игра НЕ наследует. В ItemClass::ReadProperty при обработке
    Extends создаётся HashSet<string> исключений, куда первым делом добавляется
    Block.PropCreativeMode (IL Assembly-CSharp, ветка после "Extends item {0} is
    not specified for item {1}"). Поэтому CreativeMode читается только из
    собственных свойств предмета: см. own().
    """
    if name in cache:
        return cache[name]
    if depth > 12 or name not in items:
        return {}
    own = items[name]
    parent = own.get("Extends")
    merged = {}
    if parent:
        merged.update(effective(parent, items, cache, depth + 1))
    merged.update(own)
    cache[name] = merged
    return merged


def own(name, items):
    """Собственные свойства предмета (без наследования): для CreativeMode."""
    return items.get(name, {})


def classify(name, props):
    """Повтор CaseCatalog.CategoryOf для ItemClass: tags -> DisplayType -> префикс."""
    tags = (props.get("Tags") or "").split(",")
    tags = {t.strip().lower() for t in tags if t.strip()}
    if "weapon" in tags:
        return WEAPON

    dt = (props.get("DisplayType") or "").lower()
    if dt:
        if dt.startswith("mod"):
            return MOD
        if "repairtool" in dt:
            return TOOL
        if dt.startswith("armor") or dt.startswith("clothing"):
            return ARMOR
        if dt.startswith("ammo"):
            return AMMO
        if dt.startswith("ranged") or dt.startswith("melee") or dt.startswith("drone"):
            return WEAPON
        if dt.startswith("tool") or dt in ("simpletool", "motortool", "sewingkit"):
            return TOOL
        if dt.startswith(("food", "water", "drink", "drug", "medical")):
            return CONSUMABLE

    n = name.lower()
    if n.startswith("gun") or n.startswith("meleewpn"):
        return WEAPON
    if n.startswith("meleetool"):
        return TOOL
    if n.startswith("armor"):
        return ARMOR
    if n.startswith("ammo"):
        return AMMO
    if n.startswith("mod"):
        return MOD
    if n.startswith("resource"):
        return RESOURCE
    if n.startswith(("food", "drug", "medical")):
        return CONSUMABLE
    return CONSUMABLE


def is_blacklisted(lower_name, blacklist):
    """Повтор ModItemScanner.IsBlacklisted: граница слова или префикс, НЕ подстрока."""
    import re as _re
    tokens = [t for t in _re.split(r"[_\-\. /()]+", lower_name) if t]
    for b in blacklist:
        p = b.strip().lower()
        if not p:
            continue
        if lower_name.startswith(p):
            return True
        if p in tokens:
            return True
    return False


def tier_of(name, props):
    n = name.lower()
    for prefix, case in TIER_RULES:
        if n.startswith(prefix):
            return case
    tags = {t.strip().upper() for t in (props.get("Tags") or "").split(",")}
    for t, case in TECH_TYPE_TO_CASE.items():
        if t in tags:
            return case
    return 3


def load_config():
    """Читает реальный конфиг мода: доля, потолок, чёрный список, TierRule, веса."""
    cfg_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "CasesModConfig.xml")
    root = read_xml(cfg_path)
    if root is None:
        print("  [WRN] не найден CasesModConfig.xml: берутся значения по умолчанию")
        return None
    sc = root.find("Scanner")
    out = {
        "share": int(sc.get("share", "50")),
        "max_per_case": int(sc.get("maxPerCase", "80")),
        "default_weight": int(sc.get("defaultWeight", "8")),
        "blacklist": [b.strip() for b in (sc.get("blacklist") or "").split(",") if b.strip()],
        "tier_rules": [(e.get("prefix", "").lower(), int(e.get("case", "3")))
                       for e in sc.findall("TierRule")],
        "tech": {e.get("name"): int(e.get("case")) for e in sc.findall("TechType")},
        "categories": {e.get("name"): int(e.get("weight")) for e in sc.findall("Category")},
        "counts": {e.get("category"): int(e.get("value")) for e in sc.findall("Count")},
        "cases": {},
    }
    for c in root.findall("./Cases/Case"):
        t = int(c.get("tier"))
        out["cases"][t] = sum(int(r.get("weight", "1")) for r in c.findall("Reward"))
    return out


def limit_per_case(pool, cap):
    """Повтор ModItemScanner.LimitPerCase: по кругу от каждой категории."""
    if cap <= 0 or len(pool) <= cap:
        return pool
    groups, order = {}, []
    for r in pool:
        cat = r[1]
        if cat not in groups:
            groups[cat] = []
            order.append(cat)
        groups[cat].append(r)
    for k in order:
        groups[k].sort(key=lambda x: x[0])
    res, idx, added = [], 0, True
    while len(res) < cap and added:
        added = False
        for k in order:
            if idx >= len(groups[k]):
                continue
            res.append(groups[k][idx])
            added = True
            if len(res) >= cap:
                break
        idx += 1
    return res


def report_config_composition(cfg, accepted, base_weights):
    """Итоговый состав пула так, как его увидит игра.

    Повтор ModItemScanner.NormalizeWeights 1.1.9: веса категорий сохраняют
    пропорции (масштабирование), а не затираются одним значением.
    """
    print("\n--- итоговый состав пулов (с учётом share/maxPerCase) ---")
    for t in range(1, 6):
        pool = accepted.get(t, [])
        limited = limit_per_case(pool, cfg["max_per_case"])
        curated = base_weights.get(t, 0)
        weights = [cfg["categories"].get(c, cfg.get("default_weight", 8)) for _, c in limited]
        if limited and cfg["share"] > 0:
            target = curated * cfg["share"] / (100.0 - cfg["share"])
            k = target / sum(weights) if sum(weights) > 0 else 0
            weights = [max(1, round(w * k)) for w in weights]
        elif limited:
            weights = [1] * len(limited)
        sc_total = sum(weights)
        total = curated + sc_total
        pct = round(100.0 * sc_total / total) if total else 0
        cats = Counter(c for _, c in limited)
        avg = round(sc_total / len(limited), 1) if limited else 0
        print(f"  T{t}: курируемых вес {curated:4d} | скан {len(limited):3d} суммарным весом {sc_total:4d} "
              f"(ср. {avg}) ({pct:2d}% пула) | всего {total}")
        print(f"       {dict(cats)}")
        dropped = len(pool) - len(limited)
        if dropped:
            print(f"       сверх потолка отброшено: {dropped}")


def main():
    verbose = "--list" in sys.argv

    cfg = load_config()
    if cfg:
        # правила тира и чёрный список берём из конфига, а не из зашитых значений
        TIER_RULES[:] = cfg["tier_rules"] or TIER_RULES
        BLACKLIST[:] = cfg["blacklist"] or BLACKLIST
        TECH_TYPE_TO_CASE.clear()
        TECH_TYPE_TO_CASE.update(cfg["tech"] or TECH_TYPE_TO_CASE)
        if cfg["categories"]:
            INCLUDED.clear()
            INCLUDED.update(c for c in cfg["categories"] if c != CONSUMABLE)

    items = collect("item")
    mods = collect("item_modifier")
    items.update(mods)  # моды: тоже ItemClass
    blocks = block_names()
    print(f"источников: items={len(items)}, из них item_modifier={len(mods)}, блоков={len(blocks)}")

    cache = {}
    reasons = Counter()
    accepted = defaultdict(list)

    for name in items:
        props = effective(name, items, cache)
        if name in blocks:
            reasons["блок (ItemClassBlock)"] += 1
            continue
        if (props.get("IsQuestItem") or "").lower() in ("true", "1"):
            reasons["quest-предмет"] += 1
            continue
        # CreativeMode: только собственное свойство (не наследуется через Extends)
        if (own(name, items).get("CreativeMode") or "").lower() == "none":
            reasons["CreativeMode=None (явно у предмета)"] += 1
            continue
        ln = name.lower()
        if is_blacklisted(ln, BLACKLIST):
            reasons["чёрный список"] += 1
            continue
        cat = classify(name, props)
        if cat not in INCLUDED:
            reasons["категория не включена: " + cat] += 1
            continue
        accepted[tier_of(name, props)].append((name, cat))

    print("\n--- принято по кейсам ---")
    total = 0
    for t in range(1, 6):
        lst = accepted.get(t, [])
        total += len(lst)
        bycat = Counter(c for _, c in lst)
        print(f"  T{t}: {len(lst):4d}  {dict(bycat)}")
    print(f"  всего принято: {total}")

    print("\n--- отклонено ---")
    for k, v in reasons.most_common():
        print(f"  {v:6d}  {k}")

    # ключевая проверка: модовое оружие
    modweapons = [(n, t) for t, lst in accepted.items() for n, c in lst
                  if c == WEAPON and n.startswith("ns")]
    print(f"\n--- модовое оружие (ns*) в пуле: {len(modweapons)} ---")
    for n, t in sorted(modweapons, key=lambda x: x[1])[:60]:
        print(f"  T{t}  {n}")

    ark = [(n, t) for t, lst in accepted.items() for n, c in lst if n.startswith("Ark")]
    print(f"\n--- предметы Ark в пуле: {len(ark)} ---")
    for n, t in sorted(ark, key=lambda x: x[1])[:40]:
        print(f"  T{t}  {n}")

    if cfg:
        report_config_composition(cfg, accepted, cfg["cases"])

    if verbose:
        for t in range(1, 6):
            print(f"\n=== T{t} ===")
            for n, c in sorted(accepted.get(t, [])):
                print(f"  {c:11} {n}")

    problems = []
    if not modweapons:
        problems.append("модовое оружие не попало в пул")
    if not any(accepted.get(t) for t in (4, 5)):
        problems.append("кейсы 4-5 пусты")
    if cfg:
        for t in range(1, 6):
            if not accepted.get(t):
                problems.append(f"кейс {t} не получает ни одного сканированного предмета")
    print("\n" + ("[OK] проверка пройдена" if not problems else "[FAIL] " + "; ".join(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
