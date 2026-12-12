# -*- coding: utf-8 -*-
"""Симуляция частот получения жетонов (COIN) и кейсов (CASE) из loot.xml.

Что считает (аудит шансов 12.10.2026):
  * мешки зомби: 1000 прокруток groupZpack* (Legendary/Epic);
  * сейфы/клады/гансейфы: 1000 прокруток контейнерных групп (тиры 1-4).
Для каждой редкости: ожидаемое число жетонов, кейсов и ПАР (жетон+кейс одного
тира: то, что нужно для одного прокрута), плюс P(хотя бы одна пара за серию).

Два независимых способа:
  1) аналитика: броски независимы, E[пара за прокрут] = p_жетон * p_кейс;
  2) Монте-Карло: 10 000 серий по 1000 прокруток, фиксированное зерно
     (воспроизводимо), сверка среднего с аналитикой: защита от опечатки
     в конфиге или в наших формулах.

Шансы ЧИТАЮТСЯ из loot.xml, а не дублируются в скрипте: любая правка конфига
автоматически отражается в симуляции.

Модель: одна прокрутка группы = один мешок зомби / один контейнер. Это верхняя
граница частоты контейнера: ванильная частота самой группы (как часто сейф
вообще прокручивает groupSmallSafeLoot): отдельная механика игры и здесь не
моделируется.

Запуск: python scripts/sim_drop_frequencies.py
"""
import os
import random
import re
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOT = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod", "Config", "loot.xml")

N_ROLLS = 1000        # «1000 мешков» и «1000 сейфов»
N_TRIALS = 10000      # серий для Монте-Карло
SEED = 20261012

RARITY = ("Common", "Uncommon", "Rare", "Legendary", "Epic")


def load_groups():
    """{имя_группы: {(предмет, редкость, kind): prob}}; kind: token|case."""
    root = ET.parse(LOOT).getroot()
    groups = {}
    for ap in root.iter("append"):
        m = re.search(r"@name='([^']+)'", ap.get("xpath", ""))
        if not m:
            continue
        entries = {}
        for it in ap.iter("item"):
            name = it.get("name", "")
            kind = "token" if name.startswith("caseToken") else "case"
            rarity = name[len("caseToken"):] if kind == "token" else name[len("case"):]
            if rarity not in RARITY:
                continue
            entries[(name, rarity, kind)] = float(it.get("prob", "0"))
        if entries:
            groups[m.group(1)] = entries
    return groups


def simulate(entries, rng):
    """Одна серия N_ROLLS прокруток -> {редкость: [токенов, кейсов, пар]}."""
    got = {r: [0, 0, 0] for r in RARITY}
    for _ in range(N_ROLLS):
        dropped = set()
        for (name, rarity, kind), p in entries.items():
            if rng.random() < p:
                if kind == "token":
                    got[rarity][0] += 1
                else:
                    got[rarity][1] += 1
                dropped.add((rarity, kind))
        for rarity in RARITY:
            if (rarity, "token") in dropped and (rarity, "case") in dropped:
                got[rarity][2] += 1
    return got


def report(title, entries):
    print("=" * 74)
    print("%s: %d прокруток, Монте-Карло: %d серий, зерно %d" %
          (title, N_ROLLS, N_TRIALS, SEED))
    print("-" * 74)
    print("%-10s %18s %18s %22s" %
          ("Редкость", "Жетонов (E / МК)", "Кейсов (E / МК)", "Пар (E / МК / P>=1 за серию)"))
    # Монте-Карло ОДИН раз на секцию (серии покрывают все редкости сразу)
    mc = [simulate(entries, random.Random(SEED + t)) for t in range(N_TRIALS)]
    worst = 0.0
    for rarity in RARITY:
        rows = [(k, p) for k, p in entries.items() if k[1] == rarity]
        if not rows:
            continue
        p_tok = next((p for (n, r, kind), p in rows if kind == "token"), 0.0)
        p_cas = next((p for (n, r, kind), p in rows if kind == "case"), 0.0)
        e_tok, e_cas = N_ROLLS * p_tok, N_ROLLS * p_cas
        e_pair = N_ROLLS * p_tok * p_cas
        p_any = 1.0 - (1.0 - p_tok * p_cas) ** N_ROLLS
        mc_tok = sum(g[rarity][0] for g in mc) / float(N_TRIALS)
        mc_cas = sum(g[rarity][1] for g in mc) / float(N_TRIALS)
        mc_pair = sum(g[rarity][2] for g in mc) / float(N_TRIALS)
        for e, m in ((e_tok, mc_tok), (e_cas, mc_cas), (e_pair, mc_pair)):
            if e > 1:  # сверка среднего МК с аналитикой (только для крупных E)
                worst = max(worst, abs(m - e) / e)
        print("%-10s %8.1f / %6.1f %8.1f / %6.1f %9.1f / %6.1f / %6.3f" %
              (rarity, e_tok, mc_tok, e_cas, mc_cas, e_pair, mc_pair, p_any))
    print("отклонение МК от аналитики: %.2f%% (норма < 1%%)" % (worst * 100))
    return worst


def main():
    groups = load_groups()
    # защита от «тихой» ошибки парсинга: должны видеть И жетоны, И кейсы
    kinds = {k[2] for entries in groups.values() for k in entries}
    if kinds != {"token", "case"}:
        print("ПРОБЛЕМА: парсер видит не оба вида предметов: %s" % sorted(kinds))
        return 1
    bags = {}
    safes = {}
    for g, entries in groups.items():
        tgt = bags if "Zpack" in g else safes
        for k, p in entries.items():
            # все 8 баг-групп идентичны; контейнерные тоже: сверяем согласованность
            if k in tgt and abs(tgt[k] - p) > 1e-9:
                print("ПРОБЛЕМА: разные шансы у %s: %s -> %s и %s" % (k, g, p, tgt[k]))
            tgt[k] = p
    w1 = report("Мешки зомби (Legendary/Epic)", bags)
    w2 = report("Сейфы/клады/гансейфы (тиры 1-3; Legendary/Epic: только мешки)", safes)
    ok = max(w1, w2) < 0.01
    print("=" * 74)
    print("ИТОГ: %s" % ("сходимость подтверждена" if ok else "МК расходится с аналитикой!"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
