# -*- coding: utf-8 -*-
"""Генератор mod/.../Config/loot.xml для CasesMod (профиль 2.6).

Читает ВАНИЛЬНЫЙ loot.xml из установки игры и генерирует XML-патч мода,
реализующий распределение лута по источникам:

  * Common (COIN 8% / CASE 4.25%) + Uncommon (COIN 5.25% / CASE 2.5%)
      -> ЛЮБОЙ обычный мировой лут (мусор/мусорки/машины/ящики/полки и т.д.).
  * Rare (COIN 11% / CASE 5%) + Legendary (COIN 5% / CASE 2%)
      -> финальные наградные сундуки POI T2-T5 и оружейные ящики.
  * Epic (COIN 18% / CASE 8%)
      -> ТОЛЬКО 8 ванильных групп groupZpack* (мешки зомби).

Это запасной профиль на случай, если Harmony-патч не поднялся. Рабочие
шансы берутся из CasesModConfig.xml, раздел Loot, и подменяются в рантайме.

=== ПОЧЕМУ ТАК (три ошибки предшественников, все доказаны по ванильному loot.xml) ===

1) force_prob ВНЕ <lootgroup> не работает: прямые дети <lootcontainer> с force_prob
   игра не прокручивает. (Ваниль: 183/183 force_prob внутри lootgroup; прямой
   force_prob-ребёнок контейнера: 1 случай на 592 контейнера.)

2) LOAD-ORDER: <lootgroup> обязан быть ОПРЕДЕЛЁН В ДОКУМЕНТЕ РАНЬШЕ ссылки на него.
   Добавление группы через <append xpath="/lootcontainers"> (в КОНЕЦ) ломало загрузку
   ВСЕГО loot.xml -> все контейнеры unknown -> красные ошибки. (Регрессия 1.1.15,
   фикс 1.1.16 через <insertBefore xpath="/lootcontainers/lootcontainer[1]">.)

3) ГЛАВНАЯ ОШИБКА (1.1.14-1.1.16): запись-группа, повешенная ПРЯМЫМ ребёнком
   <lootcontainer>, ЗАНИМАЕТ СЛОТ контейнера. У 829 контейнеров count="1" (один слот):
   наша группа с count="all" (4 предмета, высокие prob) вытесняла обычный лут ->
   «в луте одни коины и кейсы, обычного лута нету». Ваниль так НЕ делает: контейнер
   почти всегда ссылается ОДНОЙ записью <item group="X"/> на группу, а вся раскладка
   живёт ВНУТРИ группы. (Пример cashRegister count="1" с двумя item: выдаётся ОДНА
   из записей, не обе.)

=== ИТОГОВЫЙ ПАТТЕРН (1.1.17) ===

Жетоны/кейсы добавляются НЕ в контейнер, а ВНУТРЬ целевых lootgroup, на которые
контейнеры ссылаются. Внутри группы count="all" (или без count) запись с
force_prob="true" прокручивается НЕЗАВИСИМО, рядом с обычным лутом и НЕ отбирая слот
(эталон ваниля: groupArmorParts, groupZpack*, groupSmallSafeLoot, groupBathtub01).
Поэтому обычный лут остаётся как был, а жетоны/кейсы лишь ДОБАВЛЯЮТСЯ.

Целевые группы берём из ванильного loot.xml: все group, на которые ссылается хотя бы
один не-денлистный lootcontainer, у которых count == "all" или отсутствует
(≈249 групп). Пропускаем группы с ЧИСЛОВЫМ count (ваниль там никогда не ставит
force_prob: 0 случаев; это отладочные twitch_*) и денлист.

Сейфы/мешки не тронуты (те же 3 + 8 групп). Торговец и крафт: отдельные механики.

Шансы берутся из Config/WorldLootConfig.xml, одного источника для файла
и для необязательного интерфейса Gears. Если файла нет, используются значения
ниже по умолчанию.

Запуск: python scripts/gen_loot_xml.py
  --vanilla  путь к ванильному Data/Config/loot.xml (по умолчанию из установки)
  --profile  путь к WorldLootConfig.xml
  --out      куда писать mod/.../Config/loot.xml
"""
import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# --- проекты / пути -------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_VANILLA = Path(
    r"E:/7 Days To Die/Data/Config/loot.xml"
)
DEFAULT_OUT = (
    ROOT / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod" / "Config" / "loot.xml"
)
DEFAULT_PROFILE = (
    ROOT / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod" / "Config" / "WorldLootConfig.xml"
)

# имя универсальной группы (Common/Uncommon), вставляемой в целевые группы
UNIVERSAL_GROUP_NAME = "groupCasesUniversal"

# --- запасной профиль 2.6 ------------------------------------------------
# (item_name, prob): все с force_prob="true" (абсолютный независимый шанс).
# Сгенерированный файл loot.xml содержит именно эти числа. Если пользователь
# поменял percentage в CasesModConfig.xml, патч LootChance подменяет их
# во время игры, не трогая сам XML.
UNIVERSAL_ITEMS = [  # Common + Uncommon: в ЛЮБОЙ обычный мировой лут
    ("caseTokenCommon", 0.08),
    ("caseTokenUncommon", 0.0525),
    ("caseCommon", 0.0425),
    ("caseUncommon", 0.025),
]
SAFE_GROUP_ITEMS = [  # Rare + Legendary: финальные наградные сундуки POI (T2-T5)
    ("caseTokenRare", 0.11),      #  + тематические оружейные ящики
    ("caseTokenLegendary", 0.05),
    ("caseRare", 0.05),
    ("caseLegendary", 0.02),
]
BAG_GROUP_ITEMS = [  # Epic: только мешки зомби
    ("caseTokenEpic", 0.18),
    ("caseEpic", 0.08),
]

# ФИНАЛЬНЫЕ наградные сундуки POI (Validation-сундуки квестов). ВАЖНО: T1
# (groupReinforcedChestT1) СОЗНАТЕЛЬНО исключён: по требованию автора Rare и
# Legendary не должны падать с первого тира. Группы определены в ванильном
# loot.xml; ссылаются на них контейнеры reinforcedChestT2/T3, hardenedChestT4/T5
# через блоки cntLootChestHeroInsecureT2 / cntLootChestHero / cntHardenedChestSecure
# / cntHardenedChestSecureT5.
POI_FINAL_GROUPS = [
    "groupReinforcedChestT2", "groupReinforcedChestT3",
    "groupHardenedChestT4", "groupHardenedChestT5",
]
# Тематический оружейный наградной ящик POI: контейнер shotgunMessiahCrate
# (блок cntLootCrateShotgunMessiah, магазин «Shotgun Messiah»/gun store),
# а также армейский ящик с боеприпасами groupAmmoMunitions.
WEAPONARY_GROUPS = ["groupShotgunMessiahCrate", "groupAmmoMunitions"]
SAFE_GROUPS = POI_FINAL_GROUPS + WEAPONARY_GROUPS
BAG_GROUPS = [
    "groupZpackReg", "groupZpackNurse", "groupZpackLab", "groupZpackUtility",
    "groupZpackSoldier", "groupZpackThug", "groupZpackStrong", "groupZpackBoss",
]

# контейнеры, которые не должны получать мировой лут (тест/редактор)
DENYLIST = {
    "weaponTestLoot", "toolTestLoot", "testItemsLoot",
    "testCashRegister", "prefabEditorBox",
}

# контейнеры-НЕ-обычный лут: сейфы, клады, сумки/мешки. Их группы (и все
# вложенные подгруппы) исключаются из универсального слоя Common/Uncommon -
# Rare/Legendary и Epic идут туда отдельными блоками ниже.
NON_WORLD_CONTAINERS = [
    "smallSafes", "gunSafe", "shamwaySafe",
    "buriedTreasure", "buriedSuppliesT2",
    "weaponsBagSmall", "weaponsBagLarge",
    "zPackReg", "zPackNurse", "zPackLab", "zPackUtility",
    "zPackSoldier", "zPackThug", "zPackStrong", "zPackBoss", "zPackPlague",
]


def iter_items_xml(items, indent="\t\t"):
    lines = []
    for name, prob in items:
        lines.append(
            f'{indent}<item name="{name}" prob="{prob}" force_prob="true"/>'
        )
    return "\n".join(lines)


# префиксы групп, относящихся к сейфам/кладам/сумкам/мешкам. Их НЕ трогаем
# универсальным слоем (Common/Uncommon): туда идут только Rare/Legendary (сейфы,
# клады) и Epic (мешки) отдельными блоками.
NON_WORLD_PREFIXES = (
    "groupSmallSafe", "groupGunSafe", "groupBuried", "groupSmallWeapon",
    "groupLargeWeapon", "groupIntroBuried", "groupShamwaySafe",
    "groupZpack",
    # финальные наградные сундуки POI и тематические оружейные ящики -
    # у них свой тир (Rare/Legendary), обычный слой им не нужен
    "groupReinforcedChest", "groupHardenedChest",
    "groupShotgunMessiahCrate", "groupAmmoMunitions",
)


ATTR_TO_ITEM = {
    "tokenCommon": "caseTokenCommon", "caseCommon": "caseCommon",
    "tokenUncommon": "caseTokenUncommon", "caseUncommon": "caseUncommon",
    "tokenRare": "caseTokenRare", "caseRare": "caseRare",
    "tokenLegendary": "caseTokenLegendary", "caseLegendary": "caseLegendary",
    "tokenEpic": "caseTokenEpic", "caseEpic": "caseEpic",
}
PROFILE_ORDER = ("caseTokenCommon", "caseTokenUncommon", "caseCommon", "caseUncommon",
                 "caseTokenRare", "caseRare", "caseTokenLegendary", "caseLegendary",
                 "caseTokenEpic", "caseEpic")
FALLBACK = dict((n, p) for n, p in
                UNIVERSAL_ITEMS + SAFE_GROUP_ITEMS + BAG_GROUP_ITEMS)


def load_profile(path):
    """Читает проценты из WorldLootConfig.xml, возвращает доли 0..1."""
    probs = dict(FALLBACK)
    if not path or not path.exists():
        return probs
    try:
        root = ET.parse(str(path)).getroot()
    except Exception:
        return probs
    if root.tag != "WorldLoot":
        return probs
    for attr, item in ATTR_TO_ITEM.items():
        raw = root.get(attr)
        if raw is None:
            continue
        try:
            v = float(raw.replace(",", "."))
        except ValueError:
            continue
        if 0.0 <= v <= 100.0:
            probs[item] = v / 100.0
    return probs


def collect_target_groups(vroot):
    """Группы-цели для универсального слоя (обычный мировой лут).

    Берём все lootgroup, на которые ссылается хотя бы один не-денлистный
    lootcontainer, и у которых count == "all" или отсутствует (там force_prob
    катается независимо, не занимая слот). Группы с числовым count пропускаем:
    ваниль там force_prob не использует (0 случаев), а наша запись заняла бы слот.

    Дополнительно исключаем ветки сейфов/кладов/мешков (NON_WORLD_CONTAINERS и
    все их вложенные подгруппы): они получают свой тир отдельными блоками.
    """
    gdef = {lg.get("name"): lg for lg in vroot.iter("lootgroup")}

    # группы, на которые ссылаются обычные мировые контейнеры
    refs = set()
    for lc in vroot.iter("lootcontainer"):
        if lc.get("name") in DENYLIST or lc.get("name") in NON_WORLD_CONTAINERS:
            continue
        for it in lc.findall("item"):
            g = it.get("group")
            if g:
                refs.add(g)

    targets, skipped = [], []
    for g in sorted(refs):
        if g.startswith(NON_WORLD_PREFIXES):
            skipped.append((g, "safe/bag group"))
            continue
        lg = gdef.get(g)
        if lg is None:
            skipped.append((g, "no definition"))
            continue
        c = lg.get("count")
        if c is None or c == "all":
            targets.append(g)
        else:
            skipped.append((g, "count=%s" % c))
    return targets, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", default=str(DEFAULT_VANILLA))
    ap.add_argument("--profile", default=str(DEFAULT_PROFILE))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    vanilla = Path(args.vanilla)
    if not vanilla.exists():
        print(f"VANILLA NOT FOUND: {vanilla}")
        return 1

    vroot = ET.parse(vanilla).getroot()
    targets, skipped = collect_target_groups(vroot)
    chances = load_profile(Path(args.profile))
    universal = [(n, chances[n]) for n in PROFILE_ORDER[:4]]
    safe_items = [(n, chances[n]) for n in PROFILE_ORDER[4:8]]
    bag_items = [(n, chances[n]) for n in PROFILE_ORDER[8:]]

    # генерируем патч (без комментариев: релизный файл должен быть чистым)
    L = []
    L.append('<configs>')

    # 1) УНИВЕРСАЛЬНЫЙ СЛОЙ: 4 force_prob Common/Uncommon ВНУТРЬ каждой целевой
    #    группы (count="all"/без count). Не отбирает слот у обычного лута.
    for g in targets:
        L.append(f'\t<append xpath="/lootcontainers/lootgroup[@name=\'{g}\']">')
        L.append(iter_items_xml(universal))
        L.append('\t</append>')

    # 2) ФИНАЛЬНЫЕ наградные сундуки POI (T2-T5) + тематические оружейные ящики
    #    (groupShotgunMessiahCrate: магазин Shotgun Messiah, groupAmmoMunitions -
    #    армейский ящик с боеприпасами): Rare + Legendary
    for g in SAFE_GROUPS:
        L.append(f'\t<append xpath="/lootcontainers/lootgroup[@name=\'{g}\']">')
        L.append(iter_items_xml(safe_items))
        L.append('\t</append>')

    # 3) мешки зомби: Epic
    for g in BAG_GROUPS:
        L.append(f'\t<append xpath="/lootcontainers/lootgroup[@name=\'{g}\']">')
        L.append(iter_items_xml(bag_items))
        L.append('\t</append>')

    L.append('</configs>')
    L.append('')  # trailing newline

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L), encoding="utf-8")

    total = len(targets) + len(SAFE_GROUPS) + len(BAG_GROUPS)
    print(f"Wrote {out}")
    print(f"  universal targets (world-loot groups): {len(targets)}")
    print(f"  POI final chests + weapon boxes        : {len(SAFE_GROUPS)}")
    print(f"  zombie-bag groups (Epic)             : {len(BAG_GROUPS)}")
    print(f"  total append blocks: {total}")
    if skipped:
        print(f"  skipped groups ({len(skipped)}):")
        for g, why in skipped:
            print(f"     - {g} ({why})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
