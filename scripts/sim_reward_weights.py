# -*- coding: utf-8 -*-
"""Симуляция таблиц наград CasesMod (п.6, п.14 ТЗ).

Источник данных: сам конфиг мода mod/Zzzzzzzzzzzzzzzz_CasesMod/CasesModConfig.xml (единый источник,
а не дубль таблицы в скрипте). Считает теоретические вероятности, прогоняет симуляцию
и сверяет одно с другим.

Влияние сканера модовых предметов (ModItemScanner) здесь НЕ учитывается: его состав
зависит от установленных модов и весов категорий из того же конфига. Отдельно
приводится расчёт «что будет, если сканер добавит N предметов с весом W».

Запуск: python scripts/sim_reward_weights.py
Вывод:  docs/REWARD-PROBABILITIES.md
"""
import random
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod" / "CasesModConfig.xml"
SPINS = 200_000


def load_cases():
    root = ET.parse(CFG).getroot()
    general = root.find("General")
    cases = []
    for c in root.findall("./Cases/Case"):
        rewards = []
        for r in c.findall("Reward"):
            rewards.append((r.get("kind"), r.get("name") or "", int(r.get("count", 1)), int(r.get("weight", 1))))
        cases.append({
            "tier": int(c.get("tier")),
            "id": c.get("id"),
            "quality": (int(c.get("qualityMin")), int(c.get("qualityMax"))),
            "zombie": int(c.get("zombieChance", 0)),
            "zombie_count": int(c.get("zombieCount", 0)),
            "boost": int(c.get("boostChance", 0)),
            "rewards": rewards,
        })
    scanner = root.find("Scanner")
    default_weight = int(scanner.get("defaultWeight", 8)) if scanner is not None else 8
    cat_weights = {e.get("name"): int(e.get("weight")) for e in (scanner.findall("Category") if scanner is not None else [])}
    return cases, float(general.get("animDuration", 4.5)), default_weight, cat_weights


def label(kind, name, count):
    if kind == "skillpoints":
        return f"+{count} SP"
    if kind == "buff":
        return f"buff:{name}"
    return name + (f" x{count}" if count > 1 else "")


def main():
    cases, anim, def_w, cat_w = load_cases()
    rng = random.Random(20261011)
    out = ["# CasesMod: фактические вероятности наград", "",
           f"Источник: `mod/Zzzzzzzzzzzzzzzz_CasesMod/CasesModConfig.xml` (не дубль таблицы). Симуляций на кейс: {SPINS:,}.",
           f"Длительность анимации: {anim} с. Вес модовых предметов по умолчанию: {def_w}, по категориям: "
           + ", ".join(f"{k}={v}" for k, v in cat_w.items()) + ".", ""]
    problems = []

    for c in cases:
        pool = c["rewards"]
        total_w = sum(w for *_, w in pool)
        z = c["zombie"] / 100.0
        out.append(f"## Тир {c['tier']}: {c['id']}")
        out.append("")
        out.append(f"Качество предметов: **{c['quality'][0]}-{c['quality'][1]}**, суммарный вес пула: **{total_w}**, "
                   f"зомби-джекпот: **{z:.0%}** ({c['zombie_count']} зомби), шанс Magnitude Stats: **{c['boost']}%**")
        out.append("")
        out.append("| Исход | Вес | P(внутри пула) | P(абсолютная) | Симуляция |")
        out.append("|---|---:|---:|---:|---:|")

        sim = {}
        for _ in range(SPINS):
            if c["zombie"] > 0 and rng.randrange(100) < c["zombie"]:
                sim["ZOMBIE JACKPOT"] = sim.get("ZOMBIE JACKPOT", 0) + 1
                continue
            roll = rng.randrange(total_w)
            acc, picked = 0, pool[0]
            for r in pool:
                acc += r[3]
                if roll < acc:
                    picked = r
                    break
            sim[label(*picked[:3])] = sim.get(label(*picked[:3]), 0) + 1

        abs_sum = z
        for kind, name, count, w in pool:
            p_rel = w / total_w
            p_abs = (1 - z) * p_rel
            abs_sum += p_abs
            got = sim.get(label(kind, name, count), 0) / SPINS
            out.append(f"| `{label(kind, name, count)}` | {w} | {p_rel:.2%} | {p_abs:.2%} | {got:.2%} |")
            if abs(got - p_abs) > 0.005:
                problems.append(f"тир {c['tier']} {label(kind, name, count)}: теория {p_abs:.3%} vs симуляция {got:.3%}")
        got_z = sim.get("ZOMBIE JACKPOT", 0) / SPINS
        out.append(f"| **ZOMBIE JACKPOT** |: | {z:.2%} | {z:.2%} | {got_z:.2%} |")
        out.append("")
        if abs(abs_sum - 1.0) > 1e-9:
            problems.append(f"тир {c['tier']}: сумма вероятностей = {abs_sum:.6f}")

    out += ["## Влияние сканера модовых предметов", "",
            "Сканер добавляет найденные предметы в пул с весом по категории. Ниже: как меняется",
            "доля курируемых наград, если сторонние моды добавят N предметов категории «weapon» (вес 10):", "",
            "| Кейс | Вес курируемого пула | +5 предметов | +20 предметов | +50 предметов |", "|---|---:|---:|---:|---:|"]
    for c in cases:
        tw = sum(w for *_, w in c["rewards"])
        row = [f"| T{c['tier']} {c['id']} | {tw} "]
        for n in (5, 20, 50):
            share = tw / (tw + n * cat_w.get("weapon", def_w))
            row.append(f"| {share:.1%} ")
        out.append("".join(row) + "|")
    out += ["", "Доля зомби-джекпота от размера пула не зависит: он разыгрывается отдельным",
            "броском до выбора награды.", "", "## Выводы", ""]
    if problems:
        out += [f"- ПРОБЛЕМА: {p}" for p in problems]
    else:
        out.append("- ОК: Сумма вероятностей по каждому кейсу = 1.000000; симуляция совпадает с теорией "
                   "в пределах ±0.5 п.п. (200 000 спинов на кейс).")
    out.append("")

    dst = ROOT / "docs" / "REWARD-PROBABILITIES.md"
    with open(dst, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(out))
    print("OK ->", dst)
    print("кейсов:", len(cases), "| проблем:", len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
