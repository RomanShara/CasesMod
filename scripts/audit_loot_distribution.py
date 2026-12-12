# -*- coding: utf-8 -*-
"""Аудит распределения жетонов и кейсов по группам лута.

Скрипт читает ванильный loot.xml, собранный Config/loot.xml и раздел Loot
из Config/WorldLootConfig.xml. Он показывает, сколько обычных контейнеров получают
наши записи, сколько бросков приходится на один контейнер, и какое число
жетонов и кейсов следует ожидать при текущих настройках.

Это не Монте-Карло, а точный расчёт математического ожидания: каждая запись
с force_prob="true" внутри группы count="all" прокручивается независимо.

Запуск: python scripts/audit_loot_distribution.py
"""
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOD = ROOT / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod"
VANILLA = Path(r"E:/7 Days To Die/Data/Config/loot.xml")
LOOT = MOD / "Config" / "loot.xml"
CONFIG = MOD / "Config" / "WorldLootConfig.xml"

OLD = {
    "caseTokenCommon": 0.32, "caseTokenUncommon": 0.21,
    "caseCommon": 0.17, "caseUncommon": 0.10,
    "caseTokenRare": 0.11, "caseTokenLegendary": 0.05,
    "caseRare": 0.05, "caseLegendary": 0.02,
    "caseTokenEpic": 0.18, "caseEpic": 0.08,
}
ATTR_TO_ITEM = {
    "tokenCommon": "caseTokenCommon", "caseCommon": "caseCommon",
    "tokenUncommon": "caseTokenUncommon", "caseUncommon": "caseUncommon",
    "tokenRare": "caseTokenRare", "caseRare": "caseRare",
    "tokenLegendary": "caseTokenLegendary", "caseLegendary": "caseLegendary",
    "tokenEpic": "caseTokenEpic", "caseEpic": "caseEpic",
}
WORLD = ("caseTokenCommon", "caseTokenUncommon", "caseCommon", "caseUncommon")
TITLE = {"token": "жетон", "case": "кейс"}


def configured():
    probs = dict(OLD)
    node = ET.parse(CONFIG).getroot()
    for attr, item in ATTR_TO_ITEM.items():
        raw = node.get(attr)
        if raw is None:
            continue
        try:
            percent = float(raw.replace(",", "."))
        except ValueError:
            continue
        if 0.0 <= percent <= 100.0:
            probs[item] = percent / 100.0
    return probs


def target_groups():
    root = ET.parse(LOOT).getroot()
    world, safe, bag = set(), set(), set()
    for ap in root.iter("append"):
        xp = ap.get("xpath", "")
        m = re.search(r"lootgroup\[@name='([^']+)'\]", xp)
        if not m:
            continue
        names = {it.get("name") for it in ap.findall("item")}
        if names & set(WORLD):
            world.add(m.group(1))
        elif names & {"caseTokenRare", "caseRare"}:
            safe.add(m.group(1))
        elif names & {"caseTokenEpic", "caseEpic"}:
            bag.add(m.group(1))
    return world, safe, bag


def container_stats(world, safe, bag):
    root = ET.parse(VANILLA).getroot()
    all_targets = world | safe | bag
    counts = {}
    for lc in root.iter("lootcontainer"):
        groups = [it.get("group") for it in lc.findall("item")
                  if it.get("group") in all_targets]
        if groups:
            counts[lc.get("name")] = len(groups)
    dist = {}
    for n in counts.values():
        dist[n] = dist.get(n, 0) + 1
    return counts, dist


def expected(probs, names, rolls):
    return rolls * sum(probs[n] for n in names)


def chance_any(probs, names, rolls):
    none = 1.0
    for _ in range(rolls):
        for n in names:
            none *= 1.0 - probs[n]
    return 1.0 - none


def line(label, old, new):
    print("  %-26s было %7.2f  стало %7.2f" % (label, old, new))


def main():
    for p in (VANILLA, LOOT, CONFIG):
        if not p.exists():
            print("НЕТ ФАЙЛА: %s" % p)
            return 1

    probs = configured()
    world, safe, bag = target_groups()
    counts, dist = container_stats(world, safe, bag)
    rolls = sum(counts.values()) / float(len(counts)) if counts else 0.0

    print("Группы лута:")
    print("  обычный мир (Common/Uncommon) : %d" % len(world))
    print("  сундуки POI (Rare/Legendary)  : %d" % len(safe))
    print("  мешки зомби (Epic)            : %d" % len(bag))
    print("Контейнеры с нашими записями    : %d" % len(counts))
    print("Бросков на контейнер            : %.3f" % rolls)
    print("Распределение бросков           : %s" % ", ".join(
        "%d бросок(ов) - %d контейнер(ов)" % (k, v) for k, v in sorted(dist.items())))

    print("\nШансы за один бросок (проценты из WorldLootConfig.xml):")
    for name in OLD:
        print("  %-22s было %5.1f%%  стало %5.1f%%" %
              (name, OLD[name] * 100, probs[name] * 100))

    tokens = ("caseTokenCommon", "caseTokenUncommon")
    cases = ("caseCommon", "caseUncommon")
    print("\nОбычный мировой лут, на 100 открытых контейнеров:")
    line("жетонов Common+Uncommon",
         expected(OLD, tokens, 100 * rolls), expected(probs, tokens, 100 * rolls))
    line("кейсов Common+Uncommon",
         expected(OLD, cases, 100 * rolls), expected(probs, cases, 100 * rolls))
    print("  шанс хоть чего-то за контейнер: было %.1f%%, стало %.1f%%" %
          (chance_any(OLD, WORLD, int(round(rolls))) * 100,
           chance_any(probs, WORLD, int(round(rolls))) * 100))

    # В жалобе на форуме за час набралось 47+20 жетонов и 13+8 кейсов.
    hour = (47 + 20 + 13 + 8) / (OLD["caseTokenCommon"] +
        OLD["caseTokenUncommon"] + OLD["caseCommon"] + OLD["caseUncommon"])
    print("\nЕсли игрок открывал около %.0f контейнеров в час (оценка по жалобе):" % hour)
    line("жетонов Common+Uncommon",
         expected(OLD, tokens, hour * rolls), expected(probs, tokens, hour * rolls))
    line("кейсов Common+Uncommon",
         expected(OLD, cases, hour * rolls), expected(probs, cases, hour * rolls))
    line("всего предметов",
         expected(OLD, WORLD, hour * rolls), expected(probs, WORLD, hour * rolls))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
