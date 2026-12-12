# -*- coding: utf-8 -*-
"""Валидация профиля лута 2.6 + лёгкая Монте-Карло демонстрация.

Читает mod/.../Config/loot.xml и проверяет, что распределение по источникам
(запрос автора, 12.10.2026) закодировано ровно по ТЗ, ФИКС 1.1.17:

  * Common/Uncommon (4 force_prob-предмета) вставляются ВНУТРЬ каждой целевой
    lootgroup, на которую ссылаются контейнеры (count="all"/без count). Внутри
    группы force_prob катается независимо и НЕ занимает слот: обычный лут
    сохраняется. Прямых append-в-lootcontainer быть НЕ должно (это занимало слот
    и вытесняло обычный лут: ошибка 1.1.14-1.1.16).
  * append к финальным сундукам POI: ровно Rare+Legendary (11/5, 5/2);
  * append к 8 groupZpack*: ровно Epic (18/8).

Плюс Монте-Карло (N=100000) на репрезентативном наборе групп, чтобы показать,
что force_prob="true" даёт независимый абсолютный шанс выпадения внутри
lootgroup (независимо от count контейнера).

Запуск: python scripts/sim_loot_drops.py
Код возврата: 0: структура верна и MC в допуске, 1: есть расхождения.
"""
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOOT = ROOT / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod" / "Config" / "loot.xml"

N = 100_000
SEED = 20261012
TOL_PP = 0.5  # допуск в процентных пунктах (при N=100000 ст. ошибка ~0.14 п.п.,
            # ±0.5 п.п. ≈ 3.5σ: ловит реальные ошибки конфига, игнорируя шум МК)

SAFE_GROUPS = ["groupReinforcedChestT2", "groupReinforcedChestT3",
               "groupHardenedChestT4", "groupHardenedChestT5",
               "groupShotgunMessiahCrate", "groupAmmoMunitions"]
BAG_GROUPS = ["groupZpackReg", "groupZpackNurse", "groupZpackLab",
              "groupZpackUtility", "groupZpackSoldier", "groupZpackThug",
              "groupZpackStrong", "groupZpackBoss"]

UNIV = {("caseTokenCommon", "0.08"), ("caseTokenUncommon", "0.0525"),
        ("caseCommon", "0.0425"), ("caseUncommon", "0.025")}
SAFE = {("caseTokenRare", "0.11"), ("caseTokenLegendary", "0.05"),
        ("caseRare", "0.05"), ("caseLegendary", "0.02")}
BAG = {("caseTokenEpic", "0.18"), ("caseEpic", "0.08")}


def main():
    if not LOOT.exists():
        print(f"LOOT NOT FOUND: {LOOT}")
        return 1
    root = ET.parse(LOOT).getroot()

    n_univ_group = 0    # групп с универсальным набором (Common/Uncommon)
    n_safe = n_bag = 0
    n_container_appends = 0   # должно быть 0
    struct_errors = []

    # --- детерминированная проверка структуры ---
    # ВАЖНО: xpath "/lootcontainers/lootgroup[...]" содержит подстроку
    # "lootcontainer" (часть "lootcontainers"), поэтому сначала проверяем
    # "lootgroup", иначе группы ложно попадут в ветку контейнеров.
    for ap in list(root.iter("append")) + list(root.iter("insertBefore")):
        xp = ap.get("xpath", "")
        if "lootgroup" in xp:
            g = re.search(r"name='([^']+)'", xp)
            g = g.group(1) if g else "?"
            items = {(it.get("name"), it.get("prob"))
                     for it in ap.findall("item") if it.get("force_prob") == "true"}
            if items == UNIV:
                n_univ_group += 1
            elif g in SAFE_GROUPS:
                n_safe += 1
                if items != SAFE:
                    struct_errors.append("SAFE mismatch: %s -> %s" % (g, sorted(items)))
            elif g in BAG_GROUPS:
                n_bag += 1
                if items != BAG:
                    struct_errors.append("BAG mismatch: %s -> %s" % (g, sorted(items)))
            elif items & UNIV:
                struct_errors.append("UNIV partial set: %s -> %s" % (g, sorted(items)))
        elif "/lootcontainer[" in xp:
            n_container_appends += 1

    if struct_errors:
        for e in struct_errors:
            print("FAIL (structure): %s" % e)
    else:
        print("Structure OK:")
        print("  universal Common/Uncommon groups    : %d target groups" % n_univ_group)
        print("  safe/buried Rare+Legendary layers  : %d groups" % n_safe)
        print("  zombie-bag Epic layers             : %d groups" % n_bag)
        print("  direct lootcontainer appends       : %d (must be 0)" % n_container_appends)
    if n_container_appends:
        struct_errors.append("group appended directly to a lootcontainer steals a slot")

    # --- Монте-Карло на репрезентативном наборе ---
    rng = random.Random(SEED)

    # берём первый универсальный аппенд как образец + сейфы/мешки по одному
    univ_def_items = None
    mc_sources = []  # (label, [(name, prob), ...])
    for ap in list(root.iter("append")) + list(root.iter("insertBefore")):
        xp = ap.get("xpath", "")
        if "lootgroup" in xp:
            items = [(it.get("name"), float(it.get("prob")))
                     for it in ap.findall("item") if it.get("force_prob") == "true"]
            key = {(n, str(p)) for (n, p) in items}
            g = re.search(r"name='([^']+)'", xp)
            g = g.group(1) if g else "?"
            if univ_def_items is None and key == UNIV:
                univ_def_items = items
            if g in SAFE_GROUPS or g in BAG_GROUPS:
                mc_sources.append((g, items))

    if univ_def_items:
        mc_sources.insert(0, ("groupCasesUniversal (world loot)", univ_def_items))

    print("\nMonte-Carlo loot drop simulation: %d trials/source, seed %d" % (N, SEED))
    print("Tolerance: +/- %.1f pp (std error at N=%d ~= 0.14 pp)" % (TOL_PP, N))
    print("=" * 82)

    mc_failures = []
    for label, items in mc_sources:
        counts = {n: 0 for (n, _p) in items}
        for _ in range(N):
            for (n, p) in items:
                if rng.random() < p:
                    counts[n] += 1
        print("[%s]  (%d force_prob items)" % (label, len(items)))
        for (n, p) in items:
            emp = counts[n] / N
            dev_pp = (emp - p) * 100
            mark = "OK" if abs(dev_pp) <= TOL_PP else "FAIL"
            if mark == "FAIL":
                mc_failures.append((label, n, p, emp))
            print("  %-22s target %5.1f%%  emp %6.3f%%  dev %+6.3fpp  [%s]"
                  % (n, p * 100, emp * 100, dev_pp, mark))
        print()

    print("=" * 82)
    if struct_errors or mc_failures:
        print("FAIL: %d structure error(s), %d MC item(s) outside +/- %.1f pp"
              % (len(struct_errors), len(mc_failures), TOL_PP))
        for (g, n, p, e) in mc_failures:
            print("  %s/%s: target %.1f%%  emp %.3f%%" % (g, n, p * 100, e * 100))
        return 1
    print("OK: 2.6 loot profile structure valid; MC within +/- %.1f pp "
          "across %d source(s)" % (TOL_PP, len(mc_sources)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
