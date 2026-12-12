# -*- coding: utf-8 -*-
"""Статические проверки CasesMod (п.18.1 ТЗ).

Проверяет конфиги, локализацию и перекрёстные ссылки без запуска игры.
Запуск: python scripts/check_mod_static.py
Код возврата: 0: все проверки пройдены, 1: есть ошибки.
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Консоль Windows по умолчанию пишет в cp1251, а сообщения проверок содержали символ
# вне этой кодировки (стрелка в сообщении блока 16). Без этого скрипт падал на
# середине списка и не показывал итог: сами проверки проходили, но результат нельзя
# было прочитать (найдено аудитом 12.10.2026). Кодировку НЕ меняем: на cp1251-консоли
# русский текст читается,: только разрешаем замену непечатаемых символов.
try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
MOD = ROOT / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod"
GAME = Path(r"E:/7 Days To Die/Data/Config")

# Версия выпуска. Держится одной константой, чтобы бамп версии менялся в одном месте
# (csproj и ModInfo сверяются между собой отдельной проверкой).
EXPECTED_VERSION = "3.0"

errors, warns, oks = [], [], []


def ok(msg):
    oks.append(msg)


def err(msg):
    errors.append(msg)


def warn(msg):
    warns.append(msg)


def load(p):
    return ET.parse(p).getroot()


def strip_comments(s):
    """Убирает // и /* */ комментарии из C#.

    Нужно потому, что часть проверок ищет ЗАПРЕЩЁННЫЙ код, а в комментариях он
    упоминается по имени («прежний код писал id >= 0 ? ...»). Без этой очистки
    проверка ругается на собственное объяснение.
    """
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"//[^\n]*", "", s)
    return s


def main():
    # --- 1. конфиг: ровно 5 кейсов ---
    cfg = load(MOD / "CasesModConfig.xml")
    cases = [c for c in cfg.findall("./Cases/Case")]
    if len(cases) == 5:
        ok("кейсов в конфиге: 5")
    else:
        err("кейсов в конфиге: %d (должно быть 5)" % len(cases))

    tiers = sorted(int(c.get("tier")) for c in cases)
    if tiers == [1, 2, 3, 4, 5]:
        ok("тиры 1..5 без пропусков и дублей")
    else:
        err("тиры в конфиге: %s" % tiers)

    # --- 2. качество по тирам ---
    expect = {1: (1, 2), 2: (3, 3), 3: (4, 4), 4: (5, 5), 5: (6, 6)}
    for c in cases:
        t = int(c.get("tier"))
        qmin, qmax = int(c.get("qualityMin")), int(c.get("qualityMax"))
        if (qmin, qmax) == expect[t]:
            ok("тир %d: качество %d-%d" % (t, qmin, qmax))
        else:
            err("тир %d: качество %d-%d, ожидалось %d-%d" % (t, qmin, qmax, expect[t][0], expect[t][1]))

    # --- 3. жетон/кейс и совпадение с items.xml ---
    items = load(MOD / "Config" / "items.xml")
    mod_items = {e.get("name") for e in items.iter("item")}
    for c in cases:
        t = int(c.get("tier"))
        for attr, kind in (("token", "жетон"), ("caseItem", "кейс")):
            name = c.get(attr)
            if name in mod_items:
                ok("тир %d: %s %s объявлен" % (t, kind, name))
            else:
                err("тир %d: %s %s отсутствует в items.xml" % (t, kind, name))
        # Consume=false у жетона
        tok = c.get("token")
        for it in items.iter("item"):
            if it.get("name") != tok:
                continue
            props = {p.get("name"): p.get("value") for p in it.iter("property")}
            if props.get("Consume") == "false":
                ok("%s: Consume=false (списание контролирует мод)" % tok)
            else:
                err("%s: Consume != false: возможно двойное списание" % tok)

    # --- 4. Epic-жетон: только ванильные мешки зомби (никаких пак-модов) ---
    loot_txt = (MOD / "Config" / "loot.xml").read_text(encoding="utf-8")
    epic_lines = [i for i, l in enumerate(loot_txt.splitlines(), 1) if "caseTokenEpic" in l]
    if not epic_lines:
        err("caseTokenEpic missing everywhere in loot.xml")
    else:
        # только ванильные groupZpack* (Reg/Nurse/Lab/Utility/Soldier/Thug/Strong/Boss):
        # пронумерованных groupZpackBoss01..04 пак-модов здесь быть не должно
        groups, cur = [], None
        for i, l in enumerate(loot_txt.splitlines(), 1):
            m = re.search(r"lootgroup\[@name='([^']+)'\]", l)
            if m:
                cur = m.group(1)
            if "caseTokenEpic" in l:
                groups.append(cur)
        bad = [g for g in groups if not (g or "").startswith("groupZpack")]
        if bad:
            err("caseTokenEpic found outside vanilla zombie bags: %s" % bad)
        else:
            ok("caseTokenEpic only in vanilla zombie bags: %s" % sorted(set(groups)))
        modded = [g for g in set(groups) if re.search(r"Boss0\d$", g or "")]
        if modded:
            err("loot.xml still tied to pack-mod groups: %s" % modded)
        else:
            ok("no pack-mod loot groups (groupZpackBoss01..04) in loot.xml")
    for c in cases:
        if c.get("tier") == "5":
            continue
        if "caseTokenEpic" in (c.get("token") or ""):
            err("Epic-жетон назначен не 5-му тиру")

    # --- 5. нет рецепта Epic-жетона ---
    rec = (MOD / "Config" / "recipes.xml").read_text(encoding="utf-8")
    if "caseTokenEpic" in rec:
        err("рецепт caseTokenEpic всё ещё существует (ТЗ: только красные мешки)")
    else:
        ok("рецепта caseTokenEpic нет")
    for c in cases:
        if int(c.get("tier")) == 5:
            continue
        tok = c.get("token")
        if tok not in rec:
            warn("нет рецепта для %s (жетоны 1-4 должны быть крафтящимися)" % tok)
    if "caseTokenLegendary" in rec:
        ok("рецепты жетонов 1-4 на месте")

    # --- 6. локализация: 20 колонок, english=7, russian=17 ---
    loc_path = MOD / "Config" / "Localization.csv"
    lines = loc_path.read_text(encoding="utf-8-sig").splitlines()
    keys = set()
    bad_rows = []
    for i, line in enumerate(lines[1:], start=2):
        cells = line.split(",")
        if len(cells) != 20:
            bad_rows.append((i, len(cells)))
            continue
        keys.add(cells[0])
        if not cells[6].strip() and not cells[16].strip():
            bad_rows.append((i, "нет EN и RU"))
    if bad_rows:
        err("Localization.csv: проблемные строки %s" % bad_rows[:5])
    else:
        ok("Localization.csv: 20 колонок, EN=7, RU=17, строк %d" % (len(lines) - 1))

    # --- 7. все ключи из кода есть в локализации ---
    used = set()
    src = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "src" / "CasesMod-2.0").glob("*.cs"))
    # только литеральные вызовы Loc("ключ"): конкатенации разбираем отдельно
    for m in re.finditer(r'Loc\(\s*"([^"]+)"\s*\)', src):
        used.add(m.group(1))
    for m in re.finditer(r'Loc\(string\.IsNullOrEmpty\(err\) \? "([^"]+)" : err\)', src):
        used.add(m.group(1))
    for m in re.finditer(r'errorKey = "([^"]+)"', src):
        used.add(m.group(1))
    for m in re.finditer(r'return "(casePlace\w+)"', src):
        used.add(m.group(1))
    for t in ("Common", "Uncommon", "Rare", "Legendary", "Epic"):
        used.add("caseTier" + t)
        used.add("caseDesc" + t)
    for cat in ("weapon", "tool", "armor", "ammo", "consumable", "resource", "mod", "special", "sp", "buff", "zombie"):
        used.add("caseCat_" + cat)
    used = {k for k in used if not k.endswith("_")}
    missing = sorted(k for k in used if k not in keys)
    if missing:
        err("ключи без локализации: %s" % missing)
    else:
        ok("все ключи интерфейса (%d) есть в локализации" % len(used))

    # --- 8. предметы наград существуют (ваниль + мод) ---
    # Моды оружия/брони это НЕ items.xml: они объявлены как <item_modifier> в
    # Data/Config/item_modifiers.xml (класс ItemClassModifier : ItemClass, поэтому
    # ItemClass.GetItem находит их так же). Без этого файла все моды пулов
    # выглядели бы как «предмет не найден».
    vanilla_items = GAME / "items.xml"
    all_items = set(mod_items)
    if vanilla_items.exists():
        all_items |= {e.get("name") for e in load(vanilla_items).iter("item")}
        ok("ванильный items.xml прочитан (%d записей)" % len(all_items))
    else:
        warn("не найден ванильный items.xml: проверка предметов частичная")

    mod_files = [GAME / "item_modifiers.xml"]
    mod_files += sorted(p for p in (GAME.parent / "Mods").glob("*/Config/item_modifiers.xml"))
    all_mods = set()
    for p in mod_files:
        if not p.exists():
            continue
        try:
            all_mods |= {e.get("name") for e in load(p).iter("item_modifier")}
        except ET.ParseError as e:
            err("item_modifiers.xml не разбирается (%s): %s" % (p.name, e))
    if all_mods:
        ok("item_modifiers.xml прочитан (%d модов оружия/брони)" % len(all_mods))
    else:
        warn("не найден item_modifiers.xml: моды пулов не проверены")

    reward_items = {r.get("name") for c in cases for r in c.findall("Reward") if r.get("kind") == "item"}
    unknown = sorted(n for n in reward_items if n not in all_items and n not in all_mods)
    if unknown:
        err("предметы наград не найдены в игре: %s" % unknown)
    else:
        mods_in_pools = sorted(n for n in reward_items if n in all_mods)
        ok("все предметы наград существуют: %d шт. (из них модов оружия/брони: %d)"
           % (len(reward_items), len(mods_in_pools)))

    # --- 8b. в пулах есть броня и моды оружия/брони ---
    # Замечание игрока: «Нет в кейсах брони и модов, которые вставляются в оружие
    # и броню». Проверяем, что обе категории реально присутствуют в каждом тире.
    for c in cases:
        t = int(c.get("tier"))
        names = [r.get("name") or "" for r in c.findall("Reward") if r.get("kind") == "item"]
        armor = [n for n in names if n.startswith("armor")]
        mods = [n for n in names if n in all_mods] if all_mods else [n for n in names if n.startswith("mod")]
        if armor and mods:
            ok("тир %d: броня %d шт., моды оружия/брони %d шт." % (t, len(armor), len(mods)))
        else:
            err("тир %d: нет %s в пуле" % (t, ", ".join(
                x for x, v in (("брони", armor), ("модов оружия/брони", mods)) if not v)))

    # --- 9. зомби существуют ---
    ent_files = [GAME / "entityclasses.xml"]
    ent_files += sorted((GAME.parent / "Mods").glob("*/Config/entityclasses.xml"))
    ent_txt = ""
    for p in ent_files:
        if p.exists():
            ent_txt += p.read_text(encoding="utf-8", errors="replace")
    if ent_txt:
        zombies = {z for c in cases for z in (c.get("zombiePool") or "").split(",") if z}
        missing_z = sorted(z for z in zombies if ('name="%s"' % z) not in ent_txt)
        if missing_z:
            err("зомби не найдены в entityclasses.xml: %s" % missing_z)
        else:
            # Отдельно считаем, у скольких имён хеш отрицательный: id класса сущности -
            # это name.GetHashCode() (EntityClass.FromString), и код не должен
            # отбрасывать такие id по знаку. Алгоритм: .NET Framework String.GetHashCode.
            neg = []
            for z in sorted(zombies):
                h1 = 5381
                h2 = h1
                for i in range(0, len(z), 2):
                    h1 = (((h1 << 5) + h1) ^ ord(z[i])) & 0xFFFFFFFF
                    if i == len(z) - 1:
                        break
                    h2 = (((h2 << 5) + h2) ^ ord(z[i + 1])) & 0xFFFFFFFF
                h = (h1 + h2 * 1566083941) & 0xFFFFFFFF
                if h >= 0x80000000:
                    neg.append(z)
            ok("все зомби пулов существуют: %d (с отрицательным хешем имени: %d)"
               % (len(zombies), len(neg)))
    else:
        warn("не найден entityclasses.xml: зомби не проверены")

    # --- 10. нет шеститировой логики ---
    remnants = []
    code_files = list((ROOT / "src" / "CasesMod-2.0").glob("*.cs")) + list(MOD.rglob("*.xml"))
    for p in code_files:
        txt = p.read_text(encoding="utf-8", errors="replace")
        for pat in ("caseToken6", "caseTier6", "tier6", "TierNames = {", "шеститир"):
            if pat in txt:
                remnants.append((p.name, pat))
    # в документации ищем только технические маркеры: слово «шеститировой» там
    # встречается в описании самих проверок и не является признаком схемы
    for p in (ROOT / "docs").glob("*.md"):
        txt = p.read_text(encoding="utf-8", errors="replace")
        for pat in ("caseToken6", "caseTier6", "tier6"):
            if pat in txt:
                remnants.append((p.name, pat))
    if remnants:
        err("признаки шеститировой схемы: %s" % remnants)
    else:
        ok("шеститировой логики не найдено")

    # --- 11. вызовы игрового API (регрессия по логу сессии 2026-10-12) ---
    # Разбор Player.log дал 54 887 строк
    #   «Requested 'caseTitle' for non-existing language 'caseTitle'»
    # и 9 строк от зомби-джекпота. Обе причины: неверные вызовы игрового API,
    # поэтому они проверяются статически, а не только глазами по логу.
    src_files = sorted((ROOT / "src" / "CasesMod-2.0").glob("*.cs"))
    src_txt = {p.name: p.read_text(encoding="utf-8", errors="replace") for p in src_files}

    # 11a. Localization.Get(string, [bool], [string _languageName]): третий параметр
    #      это ИМЯ ЯЗЫКА. Передача ключа третьим аргументом возвращала сам ключ.
    bad_get = []
    for name, txt in src_txt.items():
        for m in re.finditer(r"Localization\.Get\(([^()]*)\)", txt):
            if m.group(1).count(",") > 0:
                bad_get.append("%s: Localization.Get(%s)" % (name, m.group(1).strip()[:48]))
    if bad_get:
        err("Localization.Get вызван с лишними аргументами (3-й: имя языка): %s" % bad_get)
    else:
        ok("Localization.Get вызывается с одним аргументом (третий параметр: язык)")

    # 11b. EntityClass.FromString(string) возвращает _s.GetHashCode() это не поиск
    #      класса. Поиск по имени: EntityClass.GetId + GetEntityClassName.
    if "EntityClass.FromString(" in strip_comments(src_txt.get("ZombieJackpotService.cs", "")):
        err("ZombieJackpotService использует EntityClass.FromString (это GetHashCode, а не поиск класса)")
    elif "EntityClass.GetId(" in src_txt.get("ZombieJackpotService.cs", ""):
        ok("поиск класса зомби идёт через EntityClass.GetId")
    else:
        err("в ZombieJackpotService не найден поиск класса зомби")

    # 11c. Проверка предметов пулов не должна выполняться в Validate() (в InitMod
    #      ItemClass.list ещё пуст -> ложные «предмет не найден»). Нужен отдельный
    #      ValidateItems(), вызываемый после готовности данных.
    cfg_src = src_txt.get("CaseConfig.cs", "")
    v_block = re.search(r"private static void Validate\(\)\s*\{(.*?)\n\t\t\}", cfg_src, re.S)
    if v_block and "ItemClass.GetItem(" in v_block.group(1):
        err("CaseConfig.Validate проверяет предметы до готовности данных игры")
    elif "public static void ValidateItems()" in cfg_src:
        ok("проверка предметов пулов вынесена в ValidateItems()")
    else:
        err("в CaseConfig нет ValidateItems()")

    if "CaseConfig.ValidateItems()" in src_txt.get("ModApi.cs", "") and \
       "ModEvents.GameStartDone" in src_txt.get("ModApi.cs", ""):
        ok("ValidateItems и сканер запускаются на ModEvents.GameStartDone")
    else:
        err("нет подписки на ModEvents.GameStartDone для отложенных проверок")

    if "PurgeDeveloperRewards()" in src_txt.get("ModApi.cs", ""):
        ok("dev/admin награды вычищаются до первого спина")
    else:
        err("курируемые пулы не чистятся от dev/admin наград")

    # 11d. Качество экземпляра ставится по возможности предмета (ItemClass.HasQuality),
    #      а не по поддержке Magnitude Stats: иначе инструменты уходили с q0.
    inv_src = src_txt.get("InventoryDelivery.cs", "")
    if "HasQuality" in inv_src:
        ok("качество ставится по ItemClass.HasQuality")
    else:
        err("InventoryDelivery не использует ItemClass.HasQuality для качества")

    # 11e. Экран выигрыша показывает фактическое качество, а не диапазон кейса.
    ov_src = src_txt.get("CaseOverlay.cs", "")
    if "CaseOpeningService.DeliveredQuality" in ov_src:
        ok("экран выигрыша показывает фактическое качество экземпляра")
    else:
        err("экран выигрыша не использует DeliveredQuality")

    # --- 12. иконки предметов в атласе (инвентарь) ---
    # Иконку в инвентаре игра берёт не из Textures\ (те работают только в окне на
    # IMGUI), а из атласа Mods\<Mod>\UIAtlases\ItemIconAtlas\<CustomIcon>.png.
    # До правки у жетонов стоял CustomIcon=casinoCoin, у кейсов treasureQuestMaster -
    # в инвентаре были ванильные монета и свиток вместо нашего арта.
    atlas = MOD / "UIAtlases" / "ItemIconAtlas"
    items_xml = (MOD / "Config" / "items.xml").read_text(encoding="utf-8", errors="replace")
    want_icons = {m.group(1) for m in re.finditer(r'<property name="CustomIcon" value="([^"]+)"', items_xml)}
    vanilla_icons = {"casinoCoin", "treasureQuestMaster", "casinoCoinSilver"}
    own = want_icons - vanilla_icons
    present = {p.stem for p in atlas.glob("*.png")} if atlas.is_dir() else set()

    missing_icons = sorted(i for i in own if i not in present)
    if not own:
        err("в items.xml нет своих CustomIcon: в инвентаре будут ванильные иконки")
    elif missing_icons:
        err("нет PNG для CustomIcon: %s (ожидались в %s)" % (missing_icons, atlas))
    else:
        ok("иконки предметов: %d своих спрайтов в UIAtlases/ItemIconAtlas" % len(own))

    stale = sorted(i for i in want_icons if i in vanilla_icons)
    if stale:
        err("предметы всё ещё используют ванильные иконки: %s" % stale)

    extra = sorted(present - own)
    if extra:
        warn("в атласе есть неиспользуемые иконки: %s" % extra)

    # формат: 160x160 RGBA: как у рабочих модовых атласов. Размер и тип читаем
    # из IHDR, чтобы не тянуть Pillow в статическую проверку.
    bad_fmt = []
    for i in sorted(own & present):
        d = (atlas / (i + ".png")).read_bytes()
        if d[:8] != b"\x89PNG\r\n\x1a\n" or d[12:16] != b"IHDR":
            bad_fmt.append("%s: не PNG" % i)
            continue
        w = int.from_bytes(d[16:20], "big")
        h = int.from_bytes(d[20:24], "big")
        ctype = d[25]
        if (w, h) != (160, 160) or ctype != 6:
            bad_fmt.append("%s: %dx%d, тип цвета %d" % (i, w, h, ctype))
    if bad_fmt:
        err("иконки не в формате 160x160 RGBA: %s" % bad_fmt)
    elif own & present:
        ok("иконки предметов: 160x160 RGBA")

    # --- 13. Magnitude Stats: путь усиления (регрессия сессии 1.1.3) ---
    # Разбор IL Assembly-CSharp V3.3 показал, что «звёздочка» (Stat.isBoosted)
    # появляется только от усиленного ролла (added > 0), а усиленный ролл
    # существует только если у ItemClass есть блок <stats> И gameStage не ниже
    # gameStage записи. Прежний код отсекал предметы по префиксу имени и передавал
    # «сырой» геймстейдж игрока: усиленные предметы не выпадали.
    mag_src = src_txt.get("MagnitudeStatsService.cs", "")
    if not mag_src:
        err("нет файла MagnitudeStatsService.cs")
    else:
        # 13a. запрет префиксной логики
        bad_prefix = [p for p in ('StartsWith("gun")', 'StartsWith("meleeWpn")',
                                  'StartsWith("meleewpn")', 'StartsWith("armor")')
                      if p in mag_src]
        if bad_prefix:
            err("Supported() снова определяет поддержку по префиксу имени: %s "
                "(так отбрасывались все meleeTool*, у которых GS-статы есть)" % bad_prefix)
        else:
            ok("Supported() не использует префиксы имён предметов")

        # 13b. поддержка = наличие реальных GS-статов у ItemClass
        if re.search(r"ic\.Stats", mag_src) and "st.Count > 0" in mag_src:
            ok("Supported() проверяет реальные GS-статы (ItemClass.Stats)")
        else:
            err("Supported() не проверяет ItemClass.Stats: поддержка определяется неверно")

        # 13c. промах шанса обязан попадать в лог
        if "промах шанса" in mag_src:
            ok("промах шанса Magnitude пишется в лог")
        else:
            err("промах шанса Magnitude не логируется: причину не видно в Player.log")

        # 13d. причина «нет GS-статов» логируется отдельно
        if "нет блока <stats>" in mag_src or "нет GS-статов" in mag_src:
            ok("отсутствие GS-статов логируется отдельной причиной")
        else:
            err("отсутствие GS-статов не логируется")

        # 13e. геймстейдж: ванильная формула (quality-1)*20 как минимум
        if "StageFor" in mag_src and re.search(r"iv\.Quality\s*-\s*1\)\s*\*\s*20", mag_src):
            ok("геймстейдж Magnitude считается по ванильной формуле (quality-1)*20")
        else:
            err("нет StageFor с формулой (quality-1)*20: усиление снова зависит "
                "от геймстейджа игрока и пропадает для Q6")

        # 13f. усиление обязано требовать качество >= 1 (для q0 усиленный ролл не определён)
        if re.search(r"if\s*\(q\s*<\s*1\)", mag_src):
            ok("Magnitude требует качество >= 1")
        else:
            warn("в Magnitude нет явной проверки качества >= 1")

        # 13g. выдача по-прежнему передаёт шанс кейса
        if re.search(r"MagnitudeStatsService\.TryBoost\(iv,\s*c\s*!=\s*null\s*\?\s*c\.BoostChance\s*:\s*0", inv_src):
            ok("InventoryDelivery передаёт в TryBoost шанс кейса")
        else:
            err("InventoryDelivery больше не передаёт BoostChance в TryBoost")

        # 13h. интерфейс использует Supported по имени: значит новые поддерживаемые
        #      предметы (в т.ч. meleeTool*) получат значок «может быть усилен»
        if "MagnitudeStatsService.Supported(r.Name)" in ov_src:
            ok("список содержимого кейса берёт значок Magnitude из Supported()")
        else:
            warn("CaseOverlay не использует Supported() для значка Magnitude")

    # --- 14. Сканер модовых предметов: классификация и распределение (1.1.6) ---
    # Повод: пользователь сообщил, что модового оружия в пулах нет. Причина -
    # сканер классифицировал предмет по ПРЕФИКСУ ИМЕНИ, поэтому nsWGS*/nsWAN*/
    # nsGodSteel*/ArkGun* попадали в consumable и отсеивались.
    cat_src = src_txt.get("CaseCatalog.cs", "")
    scan_src = src_txt.get("ModItemScanner.cs", "")
    conf_src = src_txt.get("CaseConfig.cs", "")

    # 14a. классификация по реальным данным предмета, а не по имени
    if "CategoryOf(ItemClass ic" in cat_src:
        ok("есть классификация по ItemClass (CategoryOf(ItemClass, имя, kind))")
    else:
        err("нет CategoryOf(ItemClass,...): модовое оружие снова уйдёт в consumable")

    if 'Test_AnySet(FastTags<TagGroup.Global>.Parse("weapon"))' in cat_src:
        ok("классификация читает тег weapon из ItemClass.ItemTags")
    else:
        err("классификация не проверяет тег weapon у предмета")

    if "ic.DisplayType" in cat_src:
        ok("классификация читает ItemClass.DisplayType")
    else:
        err("классификация не читает DisplayType")

    # 14b. порядок правил DisplayType: repairtool обязан проверяться раньше melee/ranged,
    #      иначе гайковёрт/дрель станут «оружием»
    i_rep = cat_src.find('d.Contains("repairtool")')
    i_melee = cat_src.find('d.StartsWith("ranged") || d.StartsWith("melee")')
    if i_rep != -1 and i_melee != -1 and i_rep < i_melee:
        ok("в DisplayType repairtool проверяется раньше melee/ranged")
    else:
        err("порядок правил DisplayType нарушен: repairtool должен идти раньше melee/ranged")

    # 14c. сканер отсекает блоки, пропы, квестовые и креативные предметы
    if "ic.IsBlock()" in scan_src and "IsProp()" in scan_src:
        ok("сканер отсекает блоки и пропы (IsBlock/IsProp)")
    else:
        err("сканер не отсекает блоки: в пул попадут modularFireWoodStackA и подобное")

    if "ic.IsQuestItem" in scan_src:
        ok("сканер отсекает квестовые предметы")
    else:
        warn("сканер не проверяет IsQuestItem")

    if "EnumCreativeMode.None" in scan_src:
        ok("сканер отсекает предметы с CreativeMode=None")
    else:
        warn("сканер не отсекает CreativeMode=None (DLC/креативные предметы)")

    if "EnumCreativeMode.Dev" in scan_src and "EnumCreativeMode.Console" in scan_src:
        ok("сканер отсекает служебные CreativeMode=Dev/Console")
    else:
        err("сканер пропускает Dev/Console предметы: в пул попадёт Dev: Super Wrench")

    wrench_ok = False
    game_items = GAME / "items.xml"
    if game_items.is_file():
        try:
            for it in load(game_items).findall("item"):
                if it.get("name") != "meleeToolSalvageWrenchAdmin":
                    continue
                for pr in it.findall("property"):
                    if (pr.get("name", "").lower() == "creativemode" and
                            pr.get("value", "").lower() == "dev"):
                        wrench_ok = True
        except Exception as ex:
            warn("не удалось проверить meleeToolSalvageWrenchAdmin: %s" % ex)
    if wrench_ok:
        ok("ванильный Dev: Super Wrench помечен CreativeMode=Dev и будет отсечён")
    else:
        warn("в items.xml не найден meleeToolSalvageWrenchAdmin с CreativeMode=Dev")

    # 14d. CreativeMode НЕ наследуется через Extends это условие корректности 14c.
    #      Если кто-то заменит проверку на унаследованное значение, броня исчезнет
    #      из пула: у armorPrimitiveMaster стоит CreativeMode=None.
    if "CreativeMode не наследуется" in scan_src:
        ok("в сканере зафиксировано, что CreativeMode не наследуется через Extends")
    else:
        warn("нет комментария-предупреждения про наследование CreativeMode")

    # 14e. доля сканера в пуле ограничена
    if "CaseConfig.ScannerShare" in scan_src and "CaseConfig.ScannerMaxPerCase" in scan_src:
        ok("доля и потолок сканера применяются (ScannerShare, ScannerMaxPerCase)")
    else:
        err("сканер не ограничивает свою долю в пуле: курируемые награды утонут")

    if "NormalizeWeights" in scan_src and "LimitPerCase" in scan_src:
        ok("есть нормировка веса и потолок записей на кейс")
    else:
        err("нет нормировки веса/потолка записей")

    # 14f. тир: правила по префиксу имеют приоритет над ItemTechType
    if "CaseConfig.TierRules" in scan_src:
        ok("сканер применяет правила тира по префиксу (TierRules)")
    else:
        err("сканер не применяет TierRules: кейсы 4 и 5 останутся пустыми")

    if "TierRules.Add" in conf_src and "TierRules" in conf_src:
        ok("конфиг разбирает элементы <TierRule>")
    else:
        err("конфиг не разбирает <TierRule>")

    tier_rules = cfg.findall("./Scanner/TierRule")
    if len(tier_rules) >= 5:
        ok("в конфиге правил тира: %d" % len(tier_rules))
    else:
        err("в конфиге только %d правил тира: модовые семейства не распределятся" % len(tier_rules))

    bad_rule = [r.get("prefix") for r in tier_rules
                if not r.get("prefix") or not (r.get("case") or "").isdigit()
                or not 1 <= int(r.get("case")) <= 5]
    if bad_rule:
        err("некорректные TierRule: %s" % bad_rule)
    else:
        ok("все TierRule имеют prefix и case 1..5")

    # 14g. ресурсы: категория включена в сканер и присутствует в каждом кейсе
    if 'set.Remove(RewardCategory.Consumable)' in scan_src and \
       'set.Remove(RewardCategory.Resource)' not in scan_src:
        ok("сканер включает ресурсы и исключает только consumable")
    else:
        err("сканер по-прежнему исключает ресурсы")

    if cfg.findall('./Scanner/Category[@name="resource"]'):
        ok("в конфиге сканера есть категория resource")
    else:
        err("в конфиге сканера нет категории resource")

    res_missing = []
    for c in cases:
        t = int(c.get("tier"))
        n = len([r for r in c.findall("Reward") if r.get("category") == "resource"])
        if n == 0:
            res_missing.append(t)
    if not res_missing:
        ok("ресурсы есть в каждом из 5 кейсов")
    else:
        err("нет ресурсов в кейсах: %s" % res_missing)

    # 14h. количество за одно выпадение берётся из конфига по категории
    if "CaseConfig.CategoryCount" in scan_src:
        ok("количество предметов берётся из CategoryCount по категории")
    else:
        err("сканер не использует CategoryCount")

    if cfg.findall('./Scanner/Count[@category="ammo"]'):
        ok("в конфиге задано количество для ammo и resource")
    else:
        warn("в конфиге нет <Count category=...>")

    # 14i. C#-значения по умолчанию обязаны совпадать с XML: они подхватываются,
    #      если CasesModConfig.xml отсутствует или не разобран.
    def cs_defaults(tier):
        m = re.search(r"DefaultTier%d\s*=\s*\{(.*?)\n\t\t\};" % tier, cat_src, re.S)
        if not m:
            return None
        rows = re.findall(r'new object\[\]\{"([^"]*)","([^"]*)",(\d+),(\d+)\}', m.group(1))
        return [(k, n, int(c), int(w)) for k, n, c, w in rows]

    mismatched = []
    for c in cases:
        t = int(c.get("tier"))
        xml_rows = [(r.get("kind", "item"), r.get("name", ""), int(r.get("count", "1")), int(r.get("weight", "1")))
                    for r in c.findall("Reward")]
        cs_rows = cs_defaults(t)
        if cs_rows is None:
            mismatched.append("тир %d: в CaseCatalog.cs нет DefaultTier%d" % (t, t))
        elif cs_rows != xml_rows:
            only_cs = [r for r in cs_rows if r not in xml_rows]
            only_xml = [r for r in xml_rows if r not in cs_rows]
            mismatched.append("тир %d: только в C# %s; только в XML %s" % (t, only_cs[:3], only_xml[:3]))
    if not mismatched:
        ok("C#-значения по умолчанию совпадают с XML во всех 5 тирах")
    else:
        for m in mismatched:
            err("расхождение C#/XML: " + m)

    # 14j. суммарный вес пулов (для отчёта о вероятностях)
    totals = []
    for c in cases:
        totals.append(sum(int(r.get("weight", "1")) for r in c.findall("Reward")))
    ok("суммарный вес курируемых пулов: %s" % " / ".join(str(x) for x in totals))

    # 14j2. потолок сканера. Вес награды: целое число и не бывает меньше 1
    #       (NormalizeWeights: `if (w < 1) w = 1;`), поэтому как только сканированных
    #       записей становится больше 2 x целевого веса, округление даёт 0, зажим
    #       возвращает 1, и доля share перестаёт соблюдаться (для кейса 3: 300 записей
    #       -> 57 %, 553 без потолка -> 71 %). Проверяем, что maxPerCase в безопасной
    #       зоне для самого маленького курируемого пула.
    try:
        sc = cfg.find("./Scanner")
        share = int(sc.get("share", "50")) if sc is not None else 50
        cap = int(sc.get("maxPerCase", "0")) if sc is not None else 0
    except (ValueError, AttributeError):
        sc, share, cap = None, 50, -1
    if sc is None or cap < 0:
        err("секция <Scanner>: не разобрать share/maxPerCase")
    elif share <= 0 or not totals:
        ok("потолок сканера: share=%d, maxPerCase=%d (нормировка выключена)" % (share, cap))
    else:
        limit = int(min(totals) * share / (100.0 - share) * 2)
        if cap == 0:
            warn("потолок сканера отключён (maxPerCase=0): доля share=%d%% не гарантируется" % share)
        elif cap > limit:
            err("maxPerCase=%d выше безопасного предела %d: доля share=%d%% перестанет "
                "соблюдаться (вес не бывает меньше 1)" % (cap, limit, share))
        else:
            ok("потолок сканера maxPerCase=%d в безопасной зоне (предел %d при share=%d%%)"
               % (cap, limit, share))

    # 14k. зомби-джекпот: id класса сущности это ХЕШ имени (EntityClass.FromString =
    #      name.GetHashCode()), и он бывает отрицательным. Проверка `id >= 0` объявляла
    #      «неизвестным классом» каждого зомби с отрицательным хешем. В логе сессии 1.1.5
    #      это zombieBoeFeral (id=-272178566) и zombieMarlene (id=-1031681462),
    #      причём -272178566 = "zombieBoeFeral".GetHashCode().
    zom_src = src_txt.get("ZombieJackpotService.cs", "")
    zom_code = strip_comments(zom_src)
    if re.search(r"id\s*>=\s*0\s*\?", zom_code):
        err("ZombieJackpotService: осталась проверка `id >= 0`: отрицательные хеши имён "
            "снова будут объявлены неизвестными классами")
    else:
        ok("зомби-джекпот: id не отбрасывается по знаку (хеш имени бывает отрицательным)")

    if "GetEntityClassName" in zom_src and "EntityClass.GetId" in zom_src:
        ok("зомби-джекпот: имя класса сверяется через GetId + GetEntityClassName")
    else:
        err("зомби-джекпот: нет сверки имени класса через GetId + GetEntityClassName")

    if "validIds" in zom_src:
        ok("зомби-джекпот: пул проверяется один раз до спавна (validIds)")
    else:
        warn("зомби-джекпот: пул не фильтруется заранее: попытки тратятся на неизвестные имена")

    # 14l. лог выдачи: «q-» для предметов без качества, «q0»: только настоящий дефект
    inv_src = src_txt.get("InventoryDelivery.cs", "")
    if '"q-" ' in inv_src or '"q-" +' in inv_src or 'q-"' in inv_src:
        ok("лог выдачи помечает предметы без качества как «q-», а не «q0»")
    else:
        err("лог выдачи не различает «нет качества по определению» и «качество не проставлено»")

    if "IsDeveloperItem" in inv_src and "dev/admin предмет заблокирован" in inv_src:
        ok("выдача блокирует dev/admin предметы даже при ошибке пула")
    else:
        err("выдача не блокирует dev/admin предметы")

    # --- 15. 1.1.7: зомби вдвое, бродячая орда, добыча кейсов и жетонов ---
    # Поводы от игрока: «зомби из кейсов нужно удвоить, не вызывают угрозу»,
    # «в EPIC-кейсе добавить пункт: можно наролить бродячую орду»,
    # «нужно понимание где и как брать кейсы и жетоны».

    # 15a. число зомби растёт по тирам: джекпот должен быть угрозой
    zc_xml = [int(c.get("zombieCount", "0")) for c in cases]
    if zc_xml == [4, 7, 11, 15, 20]:
        ok("число зомби по тирам: %s" % zc_xml)
    else:
        err("число зомби по тирам: %s (ожидалось [4, 7, 11, 15, 20])" % zc_xml)

    # 15b. C#-значения по умолчанию для zombieCount совпадают с XML.
    #      Сверяем с 2.0-сборкой: в релиз уходит она, а в 1.4.0 значения
    #      остались прежними намеренно.
    cat2 = ROOT / "src" / "CasesMod-2.0" / "CaseCatalog.cs"
    cat2_src = cat2.read_text(encoding="utf-8", errors="replace") if cat2.exists() else ""
    mz = re.search(r"ZombieCount\s*=\s*new\[\]\s*\{([^}]*)\}\[i\]", cat2_src)
    zc_cs = [int(x) for x in re.findall(r"\d+", mz.group(1))] if mz else []
    if zc_cs == zc_xml:
        ok("ZombieCount в C# по умолчанию совпадает с XML")
    else:
        err("ZombieCount C# %s != XML %s" % (zc_cs, zc_xml))

    # 15c. множитель числа зомби: разбор в конфиге и применение при спавне
    if "ZombieCountMultiplier" in conf_src and "countMultiplier" in conf_src:
        ok("конфиг разбирает <Zombie countMultiplier=...>")
    else:
        err("конфиг не разбирает countMultiplier: баланс зомби не настроить одним числом")
    if "CaseConfig.ZombieCountMultiplier" in zom_src:
        ok("множитель числа зомби применяется при спавне")
    else:
        err("ZombieCountMultiplier не применяется в ZombieJackpotService")
    znode = cfg.find("./Zombie")
    if znode is not None and znode.get("countMultiplier"):
        ok("в CasesModConfig.xml задан countMultiplier=%s" % znode.get("countMultiplier"))
    else:
        warn("в CasesModConfig.xml нет атрибута countMultiplier")

    # 15d. признак успеха спавна: отдельный bool, а не знак id.
    #      В 1.1.6 здесь стояло `int num4 = -1; ... num4 = id; if (num4 < 0)`,
    #      а id = name.GetHashCode() и бывает отрицательным, поэтому каждый
    #      успешный спавн зомби с отрицательным хешем печатал «не заспавнен».
    #      Лог сессии 1.1.7: 33 ложных сообщения при «заспавнено == запрошено».
    zom_nc = strip_comments(zom_src)
    if re.search(r"int\s+typeId\s*=\s*-1", zom_nc) or re.search(r"int\s+num4\s*=\s*-1", zom_nc):
        err("признак успеха спавна снова кодируется знаком id: отрицательный хеш "
            "имени даст ложное «зомби #N не заспавнен»")
    elif "bool ok = false;" in zom_nc:
        ok("признак успеха спавна: отдельный bool (id класса бывает отрицательным)")
    else:
        warn("не найден явный bool-признак успеха спавна")

    if "на высоте игрока" in zom_src and "fellBack" in zom_src:
        ok("запасной спавн на высоте игрока считается отдельно, а не как ошибка")
    else:
        warn("нет отдельного счётчика запасного спавна")

    # 15e. бродячая орда: штатный механизм игры, а не пачка зомби
    if 'kind != "horde"' in conf_src:
        ok("конфиг принимает kind=\"horde\"")
    else:
        err("конфиг не принимает kind=\"horde\": награда будет отброшена как неизвестный kind")
    horde_src = src_txt.get("WanderingHordeService.cs", "")
    if not horde_src:
        err("нет файла WanderingHordeService.cs")
    else:
        if "AIDirectorWanderingHordeComponent" in horde_src and "StartSpawning" in horde_src:
            ok("орда запускается штатным AIDirectorWanderingHordeComponent.StartSpawning")
        else:
            err("WanderingHordeService не вызывает штатный механизм орды")
        if "SpawnType.Horde" in horde_src:
            ok("используется SpawnType.Horde (не Bandits)")
        else:
            err("не указан SpawnType.Horde")
        if "world.aiDirector" in horde_src:
            ok("компонент орды берётся из World.aiDirector")
        else:
            err("нет обращения к World.aiDirector")
        if "HordeEnabled" in horde_src and "HordeEnabled" in conf_src:
            ok("орда включается/выключается через <Zombie horde=...>")
        else:
            warn("нет флага включения орды")

    # 15e-2. 2.0 спавнит орду сразу. StartSpawning внутри только планирует её:
    #        FindTargets отдаёт 7..12 игровых часов, в логе «wait 12 hours»,
    #        и игрок не видит зомби. Значит в релизной сборке должен быть
    #        прямой путь через AIWanderingHordeSpawner.
    horde2 = ROOT / "src" / "CasesMod-2.0" / "WanderingHordeService.cs"
    h2 = horde2.read_text(encoding="utf-8", errors="replace") if horde2.exists() else ""
    if not h2:
        err("нет src/CasesMod-2.0/WanderingHordeService.cs")
    else:
        if "FindTargets" in h2 and "AIWanderingHordeSpawner" in h2 and "spawners.Add" in h2:
            ok("2.0: орда спавнится сразу, без 7..12 игровых часов ожидания")
        else:
            err("2.0: орда только планируется через StartSpawning и не приходит")
        if "wait == 0u" in h2:
            ok("2.0: спиннер создаётся только когда FindTargets вернул 0")
        else:
            err("2.0: нет проверки кода возврата FindTargets: спавн по нулевым координатам")
    if znode is not None and znode.get("horde") is not None:
        ok("в CasesModConfig.xml задан атрибут horde=%s" % znode.get("horde"))
    else:
        warn("в CasesModConfig.xml нет атрибута horde")

    # 15f. награда horde есть в EPIC-кейсе: и в XML, и в C#-умолчаниях
    epic = [c for c in cases if c.get("tier") == "5"]
    xml_horde = [r for r in (epic[0].findall("Reward") if epic else []) if r.get("kind") == "horde"]
    if xml_horde:
        ok("в EPIC-кейсе есть награда kind=\"horde\" (вес %s)" % xml_horde[0].get("weight"))
    else:
        err("в EPIC-кейсе нет награды kind=\"horde\"")
    cs5 = cs_defaults(5) or []
    if any(k == "horde" for k, _n, _c, _w in cs5):
        ok("в DefaultTier5 есть строка horde")
    else:
        err("в DefaultTier5 нет строки horde: без конфига орда не выпадет")

    # 15g. орда реально запускается из сервиса открытия
    open_svc = src_txt.get("CaseOpeningService.cs", "")
    if 'Reward.Kind == "horde"' in open_svc and "WanderingHordeService.Trigger" in open_svc:
        ok("CaseOpeningService запускает орду как награду")
    else:
        err("CaseOpeningService не обрабатывает награду horde: выпадет «пустая» карточка")

    # 15h. добыча: кейсы крафтятся, эпический: нет
    rec_path = MOD / "Config" / "recipes.xml"
    rec = rec_path.read_text(encoding="utf-8", errors="replace") if rec_path.is_file() else ""
    case_recipes = re.findall(r'<recipe name="(case(?!Token)[A-Za-z]+)"', rec)
    if len(case_recipes) >= 4:
        ok("кейсы крафтятся: %d рецепта (%s)" % (len(case_recipes), ", ".join(case_recipes)))
    else:
        err("кейсы не крафтятся: жетоны есть, а кейсы только из лута")
    if '<recipe name="caseEpic"' in rec:
        err("эпический кейс снова крафтится: он должен падать только из мешков зомби")
    else:
        ok("эпический кейс не крафтится (только боссы)")

    tr_path = MOD / "Config" / "traders.xml"
    if tr_path.is_file():
        tr = tr_path.read_text(encoding="utf-8", errors="replace")
        if "traderGeneral" in tr:
            ok("кейсы и жетоны добавлены в запас торговца (traderGeneral)")
        else:
            err("traders.xml не врезается в traderGeneral: покупки не будет")
        if "caseEpic" in tr:
            ok("эпический кейс изредка продаётся торговцем")
        else:
            warn("эпического кейса нет у торговца")
    else:
        err("нет Config/traders.xml: кейсы и жетоны нельзя купить")

    # 15i. иконка орды
    if (MOD / "Textures" / "icons" / "icon_horde.png").is_file():
        ok("есть icon_horde.png для награды-орды")
    else:
        err("нет icon_horde.png: награда орды нарисуется как «?»")

    # --- 16. 1.1.9: external audit (combat/delivery/patches/weights/loot/hygiene) ---
    overlay_src = src_txt.get("CaseOverlay.cs", "")
    patch_src = src_txt.get("PatchesAndCommand.cs", "")
    api_src = src_txt.get("ModApi.cs", "")
    svc_src = src_txt.get("CaseOpeningService.cs", "")

    # 16a. Esc closes the window, cursor is freed, combat blocked only during spin
    if "KeyCode.Escape" in overlay_src and "CloseSafe()" in overlay_src:
        ok("window closes on Esc (audit #1)")
    else:
        err("no Esc handling for the window")
    if "Cursor.visible = true" in overlay_src and "CursorLockMode.None" in overlay_src:
        ok("cursor is freed while the window is open (toolbar use)")
    else:
        err("cursor is not freed while the window is open")
    if "BlocksCombat()" in overlay_src and "State == OpenState.Rolling" in overlay_src:
        ok("BlocksCombat() exists: combat muted only during the spin")
    else:
        err("no BlocksCombat(): combat muted even after the result")
    for cls in ("Patch_NoFireWhileOpen", "Patch_NoRangedWhileOpen", "Patch_NoMeleeWhileOpen"):
        m = re.search("class " + cls + "(.*?)" + chr(10) + chr(9) + "}", patch_src, re.S)
        if m and "BlocksCombat" in m.group(1):
            ok("%s honours BlocksCombat()" % cls)
        else:
            err("%s still keys off IsOpen(): weapon muted after the result" % cls)

    # 16b. delivery stays at animation end, but defers (not lost) without a player
    if "PlayerAccess.Player == null" in svc_src and "отложена" in svc_src:
        ok("ApplyPending defers without a player (retry instead of loss)")
    else:
        err("ApplyPending loses the reward when Player==null")
    if "RollWeighted" in svc_src and "? pool[rng.Next(pool.Count)]" not in strip_comments(svc_src):
        ok("roulette filler cells are weight-proportional (no visual odds lie)")
    else:
        err("roulette strip is uniform, not weight-proportional")

    # 16c. patches applied one by one, vp_WeaponShooter optional
    if "PatchOne(harmony" in api_src and "PatchAll(typeof(ModApi).Assembly)" not in api_src:
        ok("Harmony patches applied one by one in try/catch")
    else:
        err("single PatchAll: one bad patch skips the rest")
    if 'NoFireWhileOpen(vp_WeaponShooter)", false' in api_src:
        ok("vp_WeaponShooter patch is optional (legacy UFPS class)")
    else:
        err("vp_WeaponShooter patch is required: a game update breaks everything")

    # 16d. scanner weights scale proportionally instead of being flattened
    scan_nc = strip_comments(scan_src)
    if "r.Weight * k" in scan_nc and "foreach (var r in pool) r.Weight = w;" not in scan_nc:
        ok("NormalizeWeights keeps CategoryWeight/Override proportions")
    else:
        err("NormalizeWeights flattens all weights (CategoryWeight is dead)")
    if "lowerName.StartsWith(p)" in scan_src and "lowerName.Contains(p)" not in scan_nc:
        ok("blacklist matches on word boundary/prefix, not substring")
    else:
        err("substring blacklist cuts legitimate items too")
    # 16d2. bundle envelopes (OpenBundle) stay in the pool but are granted
    # exactly ONCE: one *Bundle unpacks into thousands of resource, so a stack
    # from CategoryCount (resource=50) gave hundreds of thousands of resource
    # (bug 12.10.2026: resourcePotassiumNitratePowderBundle x50 -> 300k nitrate).
    if ("is ItemActionOpenBundle" in scan_src and "IsBundle(ic)" in scan_nc
            and "int count = IsBundle(ic)" in scan_nc
            and "? 1" in scan_nc):
        ok("scanner grants bundle envelopes (OpenBundle) as exactly 1 item")
    else:
        err("scanner grants bundles by category count: *Bundle unpacks into huge stacks")
    if '"конверт (Bundle)"' not in scan_nc:
        ok("scanner does NOT reject bundles (resources stay in the case pool)")
    else:
        err("scanner rejects bundles: resource envelopes are missing from cases")

    # 16e. delivery: stack remainder, stock drop, air check for zombies
    if "int before = left.count" in inv_src and "left.count > 0" in inv_src:
        ok("delivery carries the stack remainder to belt/drop (no dupe on partial add)")
    else:
        err("delivery ignores partial stack adds")
    if "ItemDropServer(stack, drop, Vector3.zero, -1, 60f, false)" in inv_src:
        ok("ground drop uses stock ItemDropServer (signature verified via IL)")
    else:
        err("ground drop is manual EntityItem only")
    # 1.3.2: проверка воздуха переехала в FindFreeSpot (перебор по вертикали),
    # поэтому ищем вызов с любым именем аргумента, а не литерал «HasRoom(world, pos)».
    if "HasRoom(world," in zom_src and "feet.isair && head.isair" in zom_src and "FindFreeSpot" in zom_src:
        ok("zombie spawn checks air at feet and head")
    else:
        err("zombies spawn by terrain height only: may land inside walls")

    # 16f. loot: распределение по ИСТОЧНИКАМ (дизайн 1.1.21, запрос автора 12.10.2026;
    #   Common+Uncommon: в КАЖДОМ мировом лутконтейнере (любой лут: мусор/машины/ящики);
    #   Rare+Legendary : ФИНАЛЬНЫЕ наградные сундуки POI (T2-T5, НЕ T1!) плюс
    #                     тематические оружейные ящики groupShotgunMessiahCrate и
    #                     groupAmmoMunitions;
    #   Epic           : ТОЛЬКО мешки зомби (8 ванильных groupZpack*).
    loot_path = MOD / "Config" / "loot.xml"
    loot = loot_path.read_text(encoding="utf-8", errors="replace") if loot_path.is_file() else ""
    # финальные наградные сундуки квестов POI: reinforcedChestT2/T3 + hardenedChestT4/T5
    # (T1 СОЗНАТЕЛЬНО исключён). Плюс тематические оружейные ящики.
    SAFE_GROUPS = ["groupReinforcedChestT2", "groupReinforcedChestT3",
                   "groupHardenedChestT4", "groupHardenedChestT5",
                   "groupShotgunMessiahCrate", "groupAmmoMunitions"]
    MUST_NOT_HAVE = ["groupReinforcedChestT1", "groupSmallSafeLoot",
                     "groupGunSafeSecure", "groupBuriedTreasure"]
    BAG_GROUPS = ["groupZpackReg", "groupZpackNurse", "groupZpackLab",
                  "groupZpackUtility", "groupZpackSoldier", "groupZpackThug",
                  "groupZpackStrong", "groupZpackBoss"]

    # 1) все 8 мешков пропатчены
    missing_bags = [g for g in BAG_GROUPS if "name='%s'" % g not in loot]
    if not missing_bags:
        ok("all 8 vanilla zombie-bag groups patched (Reg..Boss)")
    else:
        err("vanilla zombie-bag groups missing in loot.xml: %s" % missing_bags)

    # 1b) Rare/Legendary НЕ должны больше выдаваться сейфами/кладом и Т1-сундуком -
    #     они переехали в финальные наградные сундуки POI (T2-T5).
    for g in MUST_NOT_HAVE:
        if "name='%s'" % g in loot:
            err("%s must NOT be patched any more (Rare/Legendary moved to POI final chests T2-T5)" % g)
    if not [g for g in MUST_NOT_HAVE if "name='%s'" % g in loot]:
        ok("safes/buried + POI T1 chest no longer carry Rare/Legendary (moved to final chests)")

    # 2) финальные наградные сундуки POI (T2-T5) + оружейные ящики:
    #    Rare token 0.11 + case 0.05, Legendary token 0.05 + case 0.02;
    #    Epic там быть НЕ должно (Epic: только мешки зомби).
    safe_ok = True
    for g in SAFE_GROUPS:
        m = re.search("name='%s'[^>]*>(.*?)</append>" % g, loot, re.S)
        body = m.group(1) if m else ""
        for nm, pr in [("caseTokenRare", "0.11"), ("caseRare", "0.05"),
                       ("caseTokenLegendary", "0.05"), ("caseLegendary", "0.02")]:
            if 'name="%s" prob="%s" force_prob="true"' % (nm, pr) not in body:
                safe_ok = False
                err("%s missing %s@%s" % (g, nm, pr))
        if 'name="caseTokenEpic"' in body or 'name="caseEpic"' in body:
            safe_ok = False
            err("%s must not contain Epic (Epic is bags-only)" % g)
    if safe_ok:
        ok("POI final chests T2-T5 + weapon boxes: Rare 11/5% + Legendary 5/2%, no Epic (2.6)")

    # 3) мешки: Epic token 0.18 + case 0.08; Rare/Legendary там НЕТ
    #    (Legendary в 1.1.14 переехал в сейфы/клад, из мешков убран).
    bag_ok = True
    for g in BAG_GROUPS:
        m = re.search("name='%s'[^>]*>(.*?)</append>" % g, loot, re.S)
        body = m.group(1) if m else ""
        for nm, pr in [("caseTokenEpic", "0.18"), ("caseEpic", "0.08")]:
            if 'name="%s" prob="%s" force_prob="true"' % (nm, pr) not in body:
                bag_ok = False
                err("%s missing %s@%s" % (g, nm, pr))
        for nm in ["caseTokenLegendary", "caseLegendary", "caseTokenRare", "caseRare"]:
            if 'name="%s"' % nm in body:
                bag_ok = False
                err("%s must not contain %s (Rare/Legendary safes-only)" % (g, nm))
    if bag_ok:
        ok("zombie bags: Epic 18/8%, no Rare/Legendary (2.6)")

    # 16f2. универсальный слой (1.1.17): Common+Uncommon в ЛЮБОМ обычном мировом
    # луте. Жетоны/кейсы вставляются ВНУТРЬ целевых lootgroup (на которые
    # ссылаются контейнеры), а НЕ прямым ребёнком lootcontainer: иначе запись-
    # группа занимает слот (у контейнеров count="1") и вытесняет обычный лут
    # (ошибка 1.1.14-1.1.16). Внутри группы count="all"/без count force_prob
    # катается независимо. Прямых append-в-контейнеры быть НЕ должно.
    lroot = ET.fromstring(loot) if loot else None
    UNIV = {("caseTokenCommon", "0.08"), ("caseTokenUncommon", "0.0525"),
            ("caseCommon", "0.0425"), ("caseUncommon", "0.025")}
    UNIV_GROUP_ITEMS = UNIV  # в 1.1.17 группа не объявляется: предметы вставляются
    n_univ_groups = 0          # сколько целевых групп получили 4 предмета
    univ_group_bad = []        # группы с неверным набором
    n_container_refs = 0       # должно быть 0 (нельзя вешать группу в контейнер)
    if lroot is not None:
        for ap in list(lroot.iter("append")) + list(lroot.iter("insertBefore")):
            xp = ap.get("xpath", "")
            # ВАЖНО: xpath "/lootcontainers/lootgroup[...]" содержит подстроку
            # "lootcontainer" (часть "lootcontainers"): сначала проверяем
            # "lootgroup", иначе группы ложно попадут в ветку контейнеров.
            if "lootgroup" in xp:
                items = {(it.get("name"), it.get("prob"))
                         for it in ap.findall("item")
                         if it.get("force_prob") == "true"}
                if items == UNIV:
                    n_univ_groups += 1
                elif items & UNIV:
                    # частичное совпадение: значит это универсальный аппенд,
                    # но набор неверен
                    univ_group_bad.append(xp)
                # сейфы/мешки проверяются в 16f
            elif "/lootcontainer[" in xp:
                n_container_refs += 1
    if n_univ_groups > 0 and not univ_group_bad:
        ok("universal Common+Uncommon (4 force_prob items) injected into %d world-loot groups (1.1.18)"
           % n_univ_groups)
    elif univ_group_bad:
        err("universal group append has wrong item set: %s" % univ_group_bad[:5])
    else:
        err("no universal group appends found (expected 4 Common/Uncommon items in target groups)")
    if n_container_refs:
        err("group must NOT be appended directly to a lootcontainer (%d found): it steals a slot and hides normal loot"
            % n_container_refs)

    # 16f3. покрытие: универсальный слой должен стоять во ВСЕХ группах, на которые
    # ссылаются мировые лутконтейнеры ванили (count="all"/без count), кроме
    # тест/отладочных. Сверяемся с ванильным loot.xml.
    DENY = {"weaponTestLoot", "toolTestLoot", "testItemsLoot",
            "testCashRegister", "prefabEditorBox"}
    vanilla_loot = GAME / "loot.xml"
    if vanilla_loot.is_file() and lroot is not None:
        vroot = ET.parse(vanilla_loot).getroot()
        gdef = {lg.get("name"): lg for lg in vroot.iter("lootgroup")}
        # ветки сейфов/кладов/сумок/мешков исключаем: у них свой тир (16f)
        NON_WORLD_PREFIXES = (
            "groupSmallSafe", "groupGunSafe", "groupBuried", "groupSmallWeapon",
            "groupLargeWeapon", "groupIntroBuried", "groupShamwaySafe",
            "groupZpack",
            # финальные наградные сундуки POI + тематические оружейные ящики
            "groupReinforcedChest", "groupHardenedChest",
            "groupShotgunMessiahCrate", "groupAmmoMunitions",
        )
        expected = set()
        for lc in vroot.iter("lootcontainer"):
            nm = lc.get("name")
            if not nm or nm in DENY:
                continue
            for it in lc.findall("item"):
                g = it.get("group")
                if not g or g.startswith(NON_WORLD_PREFIXES):
                    continue
                lg = gdef.get(g)
                if lg is None:
                    continue
                c = lg.get("count")
                if c is None or c == "all":
                    expected.add(g)
        targeted = set()
        for ap in lroot.iter("append"):
            xp = ap.get("xpath", "")
            if "lootgroup" in xp:
                m = re.search(r"name='([^']+)'", xp)
                if m:
                    targeted.add(m.group(1))
        # сравнение только по обычному мировому луту (сейфы/мешки: в 16f)
        targeted_world = targeted - set(SAFE_GROUPS) - set(BAG_GROUPS)
        missing = expected - targeted_world
        if not missing:
            ok("universal layer covers all %d referenced world-loot groups (no missing)"
               % len(expected))
        else:
            err("universal layer MISSING groups: %s" % sorted(missing)[:10])
    else:
        ok("vanilla loot.xml not available: skipped coverage cross-check")

    # 16h. команда /case: только просмотр: открывает меню, крутить не умеет
    cmd_at = patch_src.find("class CaseCommand")
    if cmd_at >= 0 and "CaseOverlay.OpenMenu()" in patch_src:
        seg = patch_src[cmd_at:]
        if "RequestSpin" not in seg and '"case"' in seg:
            ok("команда /case view-only: открывает меню, спина в ней нет")
        else:
            err("команда /case умеет крутить это обход живого флоу жетона")
    else:
        err("нет view-only команды /case: состав и шансы негде смотреть")

    # 16g. hygiene: csproj without a hardcoded path, versions in sync
    csproj = (ROOT / "src" / "CasesMod-2.0" / "CasesMod.csproj").read_text(encoding="utf-8", errors="replace")
    if "SevenDaysToDieDir" in csproj and csproj.count("$(SevenDaysToDieDir)") >= 8 \
            and "<HintPath>G:" not in csproj:
        ok("csproj: game path via $(SevenDaysToDieDir)")
    else:
        err("csproj: hardcoded G:\\ path: nobody else can build")
    mver = re.search(r"<Version>([^<]*)</Version>", csproj)
    mi = (MOD / "ModInfo.xml").read_text(encoding="utf-8", errors="replace")
    mver2 = re.search(r'<Version value="([^"]*)"', mi)
    if mver and mver2 and mver.group(1) == mver2.group(1):
        ok("csproj version (%s) == ModInfo (%s)" % (mver.group(1), mver2.group(1)))
    else:
        err("csproj/ModInfo versions differ: %s vs %s" %
            (mver.group(1) if mver else "?", mver2.group(1) if mver2 else "?"))

    # 15j. локализация новых ключей
    loc_path = MOD / "Config" / "Localization.csv"
    loc = loc_path.read_text(encoding="utf-8-sig", errors="replace") if loc_path.is_file() else ""
    need_loc = ["caseHordeRow", "caseHorde", "caseHordeHint", "caseHordeFailed",
                "caseCat_horde", "caseHowToGet"]
    miss_loc = [k for k in need_loc if not re.search(r"(?m)^%s," % re.escape(k), loc)]
    if miss_loc:
        err("нет ключей локализации: %s" % miss_loc)
    else:
        ok("локализация: %d новых ключей орды и подсказки по добыче" % len(need_loc))

    # --- 16. 1.1.10: ванильная кнопка Use списывает жетон до нашего перехвата ---
    # Повод от игрока: «токен пропал, кейс остался, рулетка не крутилась».
    # По IL ItemActionEntryUse.OnActivated (~IL_0255) кнопка Use для любого не-Eat
    # действия (включая OpenBundle) уменьшает стак на 1 ДО ExecuteInstantAction -
    # Consume=false это не отменяет. При ровно одном жетоне TryBegin видел ноль и
    # молча отказывал: жетон исчезал без лога и рулетки.

    open_src = src_txt.get("CaseOpeningService.cs", "")
    ovl_src = src_txt.get("CaseOverlay.cs", "")
    patch_src = src_txt.get("PatchesAndCommand.cs", "")

    # 16a. TryBegin принимает tokenAlreadyConsumed и списывает жетон только при false
    m_tok = re.search(r"TryBegin\(int tier, out string errorKey(,\s*bool tokenAlreadyConsumed\s*=\s*false)?\)", open_src)
    if not m_tok:
        err("TryBegin не принимает tokenAlreadyConsumed: двойное списание/тихий отказ жетона вернулись")
    elif m_tok.group(1) is None:
        err("TryBegin: tokenAlreadyConsumed есть, но без значения по умолчанию: ручные вызовы сломаются")
    else:
        tok_pos = open_src.find("if (!tokenAlreadyConsumed)")
        take_pos = open_src.find("TakeOne(c.Token)", tok_pos if tok_pos >= 0 else 0)
        if tok_pos >= 0 and 0 <= take_pos - tok_pos < 400:
            ok("TryBegin: списание жетона только на ручных путях (if (!tokenAlreadyConsumed))")
        else:
            err("TryBegin: tokenAlreadyConsumed не защищает TakeOne(c.Token)")

    # 16b. Use-патч передаёт tokenPreConsumed=true (жетон уже списан ваниллой)
    if re.search(r"Patch_TokenUseInstant.*?RequestSpin\(tier,\s*true\)", patch_src, re.S):
        ok("Use-патч: RequestSpin(tier, true): двойного списания жетона нет")
    else:
        err("Use-патч не передаёт tokenPreConsumed=true")

    # 16c. held-патч НЕ передаёт true (ванилла там жетон не списывает)
    if re.search(r"Patch_TokenUseHeld.*?RequestSpin\(tier,\s*false\)", patch_src, re.S):
        ok("held-патч: RequestSpin(tier, false): списание делает TryBegin")
    else:
        err("held-патч должен передавать tokenPreConsumed=false")

    # 16d. перегрузка RequestSpin(tier) без аргумента сохранена для меню
    if r"public static void RequestSpin(int tier)\r?\n\s*\{\r?\n\s*RequestSpin(tier, false);" in ovl_src.replace("\r\n", "\n") or \
       re.search(r"public static void RequestSpin\(int tier\)\s*\{\s*RequestSpin\(tier, false\);", ovl_src):
        ok("RequestSpin(tier): меню идёт через tokenPreConsumed=false")
    else:
        err("нет перегрузки RequestSpin(int tier) для меню")

    # 16e. отказ спина на Use-пути возвращает жетон и ПИШЕТСЯ В ЛОГ (больше не тихий)
    if "LogTokenRefund" in ovl_src and "жетон возвращён" in ovl_src:
        ok("отказ спина логируется и возвращает жетон (LogTokenRefund + GiveOne)")
    else:
        err("тихий отказ спина не убран: нет LogTokenRefund/возврата жетона")

    # 16f. PlayerAccess.GiveOne существует и падает в дроп у ног, а не теряет предмет
    if re.search(r"public static bool GiveOne\(string itemName\)", src_txt.get("PlayerAccess.cs", "")) and \
       "DropAtFeet" in src_txt.get("PlayerAccess.cs", ""):
        ok("PlayerAccess.GiveOne: рюкзак -> тулбелт -> дроп у ног")
    else:
        err("нет GiveOne: возвращать жетон некому")

    # 16g. ModInfo несёт версию выпуска (csproj == ModInfo сверяется выше по тексту)
    if mver2 and mver2.group(1) == EXPECTED_VERSION:
        ok("ModInfo: версия %s" % EXPECTED_VERSION)
    else:
        err("ModInfo версия не %s: %s" % (EXPECTED_VERSION, mver2.group(1) if mver2 else "?"))

    # 16h. 1.2.3: на клиенте выделенного сервера мод не крутит и не спавнит.
    # Баг 1.2.1: джекпот создавал локальных зомби, сервер о них не знал: модели
    # висели в воздухе без ИИ, физики и гравитации (отчёт с форума 12.11.2026).
    pa_src = src_txt.get("PlayerAccess.cs", "")
    if "IsAuthority" in pa_src and "IsServer" in pa_src:
        ok("PlayerAccess.IsAuthority: проверка ConnectionManager.Instance.IsServer")
    else:
        err("нет PlayerAccess.IsAuthority: клиент снова сможет спавнить локальных зомби")

    # 1.3.3: признак клиента сервера: «IsClient и не IsServer», а не голый !IsServer.
    # IsServer считается по ProtocolManager.CurrentMode (None=0, Client=1, Server=2,
    # OfflineServer=3). Голое !IsServer при любом сбое определения режима запретило бы
    # спины в одиночной игре, а это дороже лишнего локального спавна.
    if "cm.IsClient && !cm.IsServer" in pa_src:
        ok("IsAuthority: клиент определяется как IsClient && !IsServer (SP не блокируется)")
    else:
        err("IsAuthority снова опирается на один IsServer: одиночная игра под угрозой")

    guard = open_src.find("if (!PlayerAccess.IsAuthority)")
    take = open_src.find("TakeOne(c.Token)")
    if guard >= 0 and take > guard:
        ok("TryBegin: отказ на клиенте выделенного сервера стоит до списания жетона")
    else:
        err("TryBegin не проверяет IsAuthority до списания жетона")

    if "if (!PlayerAccess.IsAuthority)" in patch_src:
        ok("Use-патч: отказ на клиенте до ванильного списания жетона")
    else:
        err("Use-патч не проверяет IsAuthority")

    if "if (!PlayerAccess.IsAuthority)" in src_txt.get("ZombieJackpotService.cs", "") and \
       "if (!PlayerAccess.IsAuthority)" in src_txt.get("WanderingHordeService.cs", ""):
        ok("спавн зомби и запуск орды защищены проверкой IsAuthority")
    else:
        err("спавн зомби/орды без проверки IsAuthority")

    # 16i. 1.3.0: спавн на клиенте выделенного сервера идёт заявкой через свой пакет.
    # Проверяется и сам пакет, и то, что регистрация стоит в InitMod до подключения,
    # и что сериализация не вернулась к Write(byte)/Write(int): с целью net48 такие
    # перегрузки не собираются (CS0518, ReadOnlySpan из mscorlib игры).
    pkg_src = src_txt.get("NetPackageCaseEvent.cs", "")
    bridge_src = src_txt.get("NetBridge.cs", "")
    modapi_src = src_txt.get("ModApi.cs", "")
    if pkg_src and "class NetPackageCaseEvent : NetPackage" in pkg_src:
        ok("сетевой пакет NetPackageCaseEvent объявлен")
    else:
        err("нет NetPackageCaseEvent: заявку с клиента отправить нечем")
    if "Write7BitEncodedInt" in pkg_src and "_bw.Write(kind)" not in pkg_src:
        ok("пакет: сериализация через Write7BitEncodedInt (без CS0518)")
    else:
        err("пакет: Write(byte)/Write(int) не собирается на net48: нужен Write7BitEncodedInt")
    if "if (!PlayerAccess.IsAuthority) return;" in pkg_src:
        ok("пакет: заявку обрабатывает только владелец мира")
    else:
        err("пакет: нет проверки IsAuthority в ProcessPackage")
    if "NetBridge.Register()" in modapi_src:
        ok("ModApi: регистрация пакета в InitMod (до подключения)")
    else:
        err("пакет не регистрируется в InitMod: сервер не смапит id")
    if "NetBridge.RequestJackpot" in open_src and "NetBridge.RequestHorde" in open_src:
        ok("TryBegin/ApplyPending: клиент заказывает событие у сервера")
    else:
        err("нет заявок RequestJackpot/RequestHorde: клиент снова спавнит локально")
    if "PackageReady" in bridge_src and "GetPackage<NetPackageCaseEvent>" in bridge_src:
        ok("NetBridge.PackageReady: проверка версии мода на сервере до списания")
    else:
        err("нет проверки PackageReady: на сервере без мода жетон сгорит")

    # 16j. 1.3.1: админская выдача для тестов + путь мода для конфига на дедике.
    # На выделенном сервере Assembly.Location пуст (сборка грузится из байтов),
    # поэтому CasesModConfig.xml не находился и сервер работал на значениях по
    # умолчанию: в логе дедика 12.11.2026 было «файл: (defaults), замечаний: 1».
    if "class CaseGiveCommand" in patch_src and '"casegive"' in patch_src:
        ok("админская команда casegive объявлена")
    else:
        err("нет команды casegive: на дедике нечем выдать жетоны для тестов")
    if "ItemDropServer" in patch_src and "ParseParamIdOrName" in patch_src:
        ok("casegive: выдача дропом (ItemDropServer) и выбор игрока по имени/id")
    else:
        err("casegive без ItemDropServer/ParseParamIdOrName: игрок или предмет не найдутся")
    if "ModPath" in modapi_src and "ModPath" in src_txt.get("CaseOverlay.cs", ""):
        ok("путь мода берётся из Mod.Path (конфиг читается и на выделенном сервере)")
    else:
        err("ModDir не использует Mod.Path: на дедике конфиг снова не загрузится")
    if modapi_src.count('Log.Out("[CasesMod][scan] " + ModItemScanner.Summary)') == 0:
        ok("сводка сканера печатается один раз (дубль строки убран)")
    else:
        err("сводка сканера дублируется: EnsureScanned уже пишет её сам")

    # 16k. 1.3.2: джекпот не теряет зомби из-за рельефа.
    # Лог дедика 12.11.2026: «запрошено 6, заспавнено 4», оба отказа: «точка
    # внутри блока» на 27 и 44 блоках. Шесть попыток на полном радиусе выгорали
    # целиком, потому что поиск не смотрел выше расчётной высоты и не сокращал
    # дистанцию к игроку, который сам стоит в воздухе.
    zs_src = src_txt.get("ZombieJackpotService.cs", "")
    if "FindFreeSpot" in zs_src and "AttemptsPerZombie" in zs_src:
        ok("джекпот: вертикальный поиск свободной клетки + 10 попыток на зомби")
    else:
        err("джекпот: точка внутри блока снова отбрасывается без вертикального поиска")
    if "if (a >= 7) dist = 4f" in zs_src and "dist * 0.5f" in zs_src:
        ok("джекпот: радиус сокращается до дистанции вплотную к игроку")
    else:
        err("джекпот: радиус не сокращается, дальние точки снова выгорят")
    if "if (!onTerrain) fellBack++;" in zs_src:
        ok("джекпот: «на высоте игрока» считается по факту спавна, а не по попытке")
    else:
        err("счётчик fellBack увеличивается на неудачных попытках")

    # 16l. 1.4.0: тир модового предмета по стоимости, а не по тегу автора мода.
    # Разбор 12.11.2026 на 722 предметах из 46 модов: у 611 тега T0..T3 нет вовсе,
    # у остальных он занижен (aposLegendArtemis помечен T3, meleeToolAxeT4DiamondAxe
    # помечен T2). Пока тег стоял выше очков, всё модовое оседало в тире 3, а тиры
    # 4-5 оставались пустыми (в логе дедика T5=0 при 236 курируемых записях).
    if "ic.Groups" in cat_src:
        ok("категория: группы креативного меню (ItemClass.Groups) учитываются")
    else:
        err("CategoryOf не смотрит ItemClass.Groups: модовые схемы снова уйдут в consumable")
    if "EconomicValue" in scan_src and "ScoreOf" in scan_src:
        ok("тир: очки по EconomicValue (ScoreOf)")
    else:
        err("нет оценки стоимости предмета: тир снова будет решать тег автора мода")
    if "TagTier" in scan_src and "if (tagTier > byScore)" in scan_src:
        ok("тир: тег игры работает нижней границей, а не верхней")
    else:
        err("тег игры не ограничивает тир снизу: сильное может уехать в дешёвый кейс")
    if "if (gear)" in scan_src and "ln.StartsWith(rule.Key)" in scan_src:
        ok("правила префиксов применяются только к снаряжению")
    else:
        err("правила префиксов цепляют ресурсы и схемы (правило Ark ловило упаковки)")
    if "char.IsUpper(ch)" in scan_src:
        ok("чёрный список видит границы camelCase (...Parts больше не награда)")
    else:
        err("чёрный список не делит camelCase: заготовки *Parts попадут в награды")
    if "caseTier >= 4" in scan_src:
        ok("подъём верхушки работает только из тира 4, слабое вверх не уходит")
    else:
        err("подъём верхушки не ограничен тиром 4: среднее может попасть в верхний кейс")
    st_nodes = cfg.findall("./Scanner/ScoreTier")
    rr_nodes = cfg.findall("./Scanner/Rarity")
    pr_nodes = cfg.findall("./Scanner/Promote")
    if len(st_nodes) == 4 and len(rr_nodes) >= 5 and len(pr_nodes) >= 1:
        ok("конфиг: %d порога ScoreTier, %d слов Rarity, %d правила Promote"
           % (len(st_nodes), len(rr_nodes), len(pr_nodes)))
    else:
        err("конфиг: мало ключей тиринга (ScoreTier %d, Rarity %d, Promote %d)"
            % (len(st_nodes), len(rr_nodes), len(pr_nodes)))

    # --- 17. 1.1.11: ручной путь не должен терять жетон ---
    # До 1.1.11 TryBegin на ручном пути (меню / «крутить ещё») списывал жетон ПЕРВЫМ,
    # и если после этого кейса не оказывалось, ветка просто выходила: жетон терялся
    # молча (в консоль: одна строка). Ровно тот же класс дефекта, что чинили в 1.1.10
    # на пути кнопки Use.

    # 17a. ветка «кейс исчез после проверки» возвращает жетон
    branch = re.search(r"if \(PlayerAccess\.CountOf\(c\.CaseItem\) <= 0\)\s*\{([^}]*)\}", open_src)
    if branch and "RefundToken" in branch.group(1):
        ok("TryBegin: жетон возвращается, если кейс исчез после списания")
    else:
        err("жетон теряется: ветка «кейс исчез после проверки» не возвращает жетон")
    if len(re.findall(r"RefundToken\(c, tookToken\);", open_src)) >= 2:
        ok("TryBegin: возврат стоит в обеих ветках отказа (CountOf и TakeOne)")
    else:
        err("возврат жетона есть только в одной из двух веток отказа кейса")

    # 17b. возврат только своего жетона: на Use-пути возвращает LogTokenRefund,
    #      иначе был бы двойной возврат (игрок получил бы два жетона)
    if re.search(r"static void RefundToken\(CaseDef c, bool tookToken\)\s*\{\s*"
                 r"if \(!tookToken \|\| c == null\) return;", open_src, re.S):
        ok("RefundToken: возвращает только списанный нами жетон (tookToken)")
    else:
        err("RefundToken не защищён проверкой tookToken: возможен двойной возврат жетона")

    # 17c. catch тоже возвращает жетон: но ТОЛЬКО пока вращение не началось
    #      (иначе исключение из Prepare() дало бы бесплатный спин)
    if re.search(r"if \(State != OpenState\.Rolling\) RefundToken\(CaseCatalog\.Get\(tier\), tookToken\);", open_src):
        ok("TryBegin: catch возвращает жетон только до начала вращения")
    else:
        err("catch TryBegin не возвращает жетон / возвращает его и после State=Rolling")

    # --- 18. BBCode витрины Nexus: баланс тегов и списки вне центровки ---
    # Повод (12.10.2026): описание на странице Nexus «поплыло»: весь текст оказался
    # внутри одного <div align="center">, потому что [center] в начале текста не был
    # закрыт: Nexus закрывает свой контейнер только в самом конце, значит центрировалось
    # ВСЁ, а маркеры списков улетали к левому краю страницы. Проверяются оба файла витрины.
    for bb_name in ("description-nexus.txt", "changelog-nexus.txt"):
        bb_path = ROOT / "nexus" / bb_name
        if not bb_path.is_file():
            err("нет файла витрины nexus/%s" % bb_name)
            continue
        bb = bb_path.read_text(encoding="utf-8", errors="replace")
        bb_bad = []
        for tag in ("center", "size", "b", "i", "color", "list", "code", "img", "url", "quote", "spoiler"):
            o = len(re.findall(r"\[%s(?=[=\]])" % tag, bb))
            c = bb.count("[/%s]" % tag)
            if o != c:
                bb_bad.append("%s: открыт %d / закрыт %d" % (tag, o, c))
        # список внутри центровки: маркеры уезжают к краю страницы
        for m in re.finditer(r"\[center\](?:(?!\[/center\]).)*?\[/center\]", bb, re.S):
            if "[list" in m.group(0):
                bb_bad.append("список внутри [center]")
        # незакрытый [center] перед следующим: Nexus закроет контейнер только в конце
        if re.search(r"\[center\](?:(?!\[/center\]).)*?\[center\]", bb, re.S):
            bb_bad.append("незакрытый [center] перед следующим")
        # Правило автора (05.11.2026): description-nexus.txt хранит ТОЛЬКО последнюю
        # версию и краткое описание, а не историю каждого обновления. Вся история
        # живёт отдельно в changelog-nexus.txt (вкладка Changelog на Nexus).
        # Следим, чтобы старые блоки 1.1.x не вернулись в описание.
        if bb_name == "description-nexus.txt":
            # Заголовок блока версии в описании: "What is new in 2.5" / "Что нового в 2.5".
            ver_blocks = re.findall(
                r"(?:What is new in|Что нового в)\s+(\d+\.\d+(?:\.\d+)?)",
                bb, re.I)
            stale = sorted({v for v in ver_blocks if v != EXPECTED_VERSION})
            if len(ver_blocks) != 2 or stale:
                bb_bad.append("только последняя версия %s (блоков: %d, устаревшие: %s)"
                              % (EXPECTED_VERSION, len(ver_blocks), ", ".join(stale) or "нет"))
        # В списке изменений запись новой версии должна быть на обоих языках.
        if bb_name == "changelog-nexus.txt":
            seen = bb.count("[b]" + EXPECTED_VERSION + ":")
            if seen < 2:
                bb_bad.append("нет записи %s на обоих языках (найдено: %d)" % (EXPECTED_VERSION, seen))
        if bb_bad:
            err("BBCode nexus/%s: %s" % (bb_name, "; ".join(sorted(set(bb_bad)))))
        else:
            ok("BBCode nexus/%s: теги сбалансированы, списки вне центровки" % bb_name +
               ("; только версия %s" % EXPECTED_VERSION if bb_name == "description-nexus.txt" else ""))

    # Лимит форумного закрепа: 5000 символов, текст должен укладываться с запасом.
    forum_pin = ROOT / "nexus" / "forum-pin-3.0-apocalypse.txt"
    if not forum_pin.is_file():
        err("нет forum-pin-3.0-apocalypse.txt")
    else:
        pin_len = len(forum_pin.read_text(encoding="utf-8", errors="replace"))
        if pin_len > 5000:
            err("форум-закреп: %d символов, лимит 5000" % pin_len)
        else:
            ok("форум-закреп: %d символов, лимит 5000" % pin_len)

    # --- 18b. пункт 18 AGENT.md: без длинных тире, параграфов и декора в исходниках ---
    # Правило про естественность текста: длинное тире вместо обычной пунктуации,
    # знак параграфа, стрелки и эмодзи в комментариях выдают машинную генерацию.
    # Проверка держит исходники и витрину чистыми, чтобы это не вернулось правкой.
    # Эмодзи в документах разрешены автором, запрещены только символы из списка
    # bad_chars и шаблонные обороты ниже.
    bad_chars = {"\u2014": "длинное тире", "\u2013": "среднее тире", "\u00a7": "знак параграфа",
                 "\u2192": "стрелка", "\u274c": "эмодзи", "\u2705": "эмодзи"}
    ai_phrases = ("in conclusion", "it is worth noting", "it's worth noting", "seamless",
                  "elevate your", "unleash", "game changer", "в заключение", "стоит отметить")
    doc_files = [ROOT / "nexus" / "description-nexus.txt", ROOT / "nexus" / "changelog-nexus.txt",
                 ROOT / "nexus" / "forum-pin-2.7-apocalypse.txt"]
    hits = []
    for src_dir in ("CasesMod", "CasesMod-2.0"):
        for cs_path in sorted((ROOT / "src" / src_dir).glob("*.cs")):
            text = cs_path.read_text(encoding="utf-8", errors="replace")
            for ch, name in bad_chars.items():
                if ch in text:
                    hits.append("%s: %s" % (cs_path.name, name))
    for doc in doc_files:
        if not doc.exists():
            continue
        text = doc.read_text(encoding="utf-8", errors="replace")
        for ch, name in bad_chars.items():
            if ch in text:
                hits.append("%s: %s" % (doc.name, name))
        low = text.lower()
        for phrase in ai_phrases:
            if phrase in low:
                hits.append("%s: оборот «%s»" % (doc.name, phrase))
    if hits:
        err("пункт 18 AGENT.md: " + ", ".join(sorted(set(hits))[:8]))
    else:
        ok("пункт 18 AGENT.md: в исходниках и документах нет длинных тире и шаблонных оборотов")

    # --- 18c. брендинг Gears и копия описания в корне проекта ---
    # Gears необязателен. В витрине нельзя называть мод официальным, писать
    # "powered by Gears" / "built on Gears" и писать Gears заглавными буквами.
    # Значок Supports Gears ведёт на страницу мода Gears на Nexus.
    gears_bad = []
    desc_path = ROOT / "nexus" / "description-nexus.txt"
    root_desc = ROOT / "description-nexus.txt"
    if not desc_path.is_file():
        gears_bad.append("нет nexus/description-nexus.txt")
    else:
        desc = desc_path.read_text(encoding="utf-8", errors="replace")
        for token in ("Supports Gears", "Gears is optional",
                      "Gears only provides the settings page",
                      "https://s7092910.github.io/Gears/images/Supports-Gears-badge.png",
                      "https://www.nexusmods.com/7daystodie/mods/4017"):
            if token not in desc:
                gears_bad.append("в описании нет «%s»" % token)
        low_desc = desc.lower()
        for phrase in ("powered by gears", "built on gears", "requires gears",
                       "gears is required", "dependency on gears", "official gears mod"):
            if phrase in low_desc:
                gears_bad.append("в описании запрещённое сочетание «%s»" % phrase)
        if re.search(r"\bGEARS\b", desc):
            gears_bad.append("GEARS написано заглавными в тексте")
    if not root_desc.is_file():
        gears_bad.append("нет корневой копии description-nexus.txt")
    elif desc_path.is_file():
        if root_desc.read_text(encoding="utf-8", errors="replace") != desc:
            gears_bad.append("корневая копия описания отличается от nexus/description-nexus.txt")
    # Версию Gears в текстах не печатаем: пользователь начинает искать именно её.
    no_gears_version = (
        ROOT / "nexus" / "description-nexus.txt",
        ROOT / "nexus" / "changelog-nexus.txt",
        ROOT / "nexus" / "forum-pin-2.7-apocalypse.txt",
        ROOT / "description-nexus.txt",
        ROOT / "changelog-nexus.txt",
        ROOT / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod" / "ModInfo.xml",
        ROOT / "src" / "CasesMod-2.0" / "ModFiles" / "ModInfo.xml",
        ROOT / "src" / "CasesMod-2.0" / "CasesMod.csproj",
        ROOT / "PROGRESS.md",
        ROOT / "docs" / "CHANGELOG.md",
        ROOT / ".workbuddy-ai" / "memory" / "MEMORY.md",
        ROOT / ".workbuddy-ai" / "memory" / "2026-11-22.md",
    )
    version_needle = "Gears " + "8"
    for hint_path in no_gears_version:
        if not hint_path.is_file():
            continue
        if version_needle in hint_path.read_text(encoding="utf-8", errors="replace"):
            gears_bad.append("в %s остался номер версии после Gears"
                             % hint_path.relative_to(ROOT).as_posix())
    if gears_bad:
        err("брендинг Gears: " + "; ".join(gears_bad))
    else:
        ok("брендинг Gears: необязательная интеграция, World settings, значок и копия описания на месте")

    # --- 20. картинки витрины без версии ---
    # Мод обновляется, а постеры на Nexus остаются теми же: версия игры и мода
    # в кадре не печатается, иначе каждую обнову пришлось бы перерисовывать.
    art_scripts = ["nexus_art.py", "nexus_posters.py", "nexus_howto.py", "nexus_header.py"]
    ver_rx = re.compile(r"V\s?3\.|3\.4\.0|\(b9\)|V\s?3\b")
    ver_hits = []
    for name in art_scripts:
        p = ROOT / "scripts" / name
        if not p.exists():
            err("нет генератора картинок scripts/%s" % name)
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if ver_rx.search(text):
            ver_hits.append(name)
    if ver_hits:
        err("в подписях картинок осталась версия: " + ", ".join(ver_hits))
    else:
        ok("картинки витрины без версии: подписи не привязаны к релизу")

    shots = [("poster-cases-1920x1080.png", (1920, 1080)),
             ("poster-tokens-1920x1080.png", (1920, 1080)),
             ("poster-howto-1920x1080.png", (1920, 1080)),
             ("header-1400x400.png", (1400, 400)),
             ("header-anim-1400x400.gif", (1400, 400))]
    missing = [n for n, _ in shots if not (ROOT / "nexus" / n).exists()]
    if missing:
        err("нет картинок в nexus/: " + ", ".join(missing))
    else:
        try:
            from PIL import Image
            wrong = []
            for name, size in shots:
                with Image.open(ROOT / "nexus" / name) as im:
                    if im.size != size:
                        wrong.append("%s %dx%d" % (name, im.size[0], im.size[1]))
            if wrong:
                err("размер картинок: " + ", ".join(wrong))
            else:
                ok("картинки витрины: 3 постера 1920x1080, шапка 1400x400, gif 1400x400")
        except ImportError:
            warn("PIL не установлен: размеры картинок не проверены")

    # --- 21. звук рулетки ---
    # Клипы лежат в папке мода и читаются самим модом: проверяем, что они на месте,
    # в нужном формате и без клиппинга, иначе в игре будет тишина или треск.
    snd_mod = MOD / "Sounds"
    snd_src = ROOT / "src" / "CasesMod-2.0" / "ModFiles" / "Sounds"
    snd_names = ["spin_start", "tick", "spin_stop", "win", "zombie_jackpot", "horde_jackpot"]
    snd_missing = [n for n in snd_names
                   if not (snd_mod / (n + ".wav")).exists() or not (snd_src / (n + ".wav")).exists()]
    if snd_missing:
        err("нет звуковых файлов: " + ", ".join(snd_missing))
    else:
        bad = []
        for n in snd_names:
            a = snd_mod / (n + ".wav")
            b = snd_src / (n + ".wav")
            if a.read_bytes() != b.read_bytes():
                bad.append(n + " (копии расходятся)")
                continue
            try:
                import wave
                import struct
                import math
                with wave.open(str(a), "rb") as w:
                    if (w.getsampwidth() != 2 or w.getnchannels() not in (1, 2)
                            or w.getframerate() not in (44100, 48000)):
                        bad.append(n + " (не 16 бит 44.1/48 кГц моно или стерео)")
                        continue
                    cnt = w.getnframes()
                    rate = w.getframerate()
                    chn = w.getnchannels()
                    raw = w.readframes(cnt)
                smp = struct.unpack("<%dh" % (cnt * chn), raw)
                peak = max(abs(v) for v in smp)
                if peak >= 32767:
                    bad.append(n + " (клиппинг)")
                if peak < 1000:
                    bad.append(n + " (слишком тихо)")
                if cnt / float(rate) < 0.02:
                    bad.append(n + " (короче 20 мс)")
                # Щелчок звучит на каждой ячейке ленты: длинный клип накладывался
                # бы сам на себя и превращал прокрут в треск.
                if n == "tick" and cnt / float(rate) > 0.15:
                    bad.append(n + " (длиннее 150 мс, будет накладываться)")
                dc = sum(smp) / float(cnt)
                if abs(dc) > 300:
                    bad.append(n + " (постоянная составляющая)")
            except Exception as ex:
                bad.append(n + " (" + type(ex).__name__ + ")")
        if bad:
            err("звуки: " + ", ".join(bad))
        else:
            ok("звуки: 6 клипов 16 бит 44.1/48 кГц, без клиппинга и постоянной составляющей")

    audio_cs = ROOT / "src" / "CasesMod-2.0" / "CaseAudio.cs"
    if not audio_cs.exists():
        err("нет контроллера звука CaseAudio.cs")
    else:
        a = audio_cs.read_text(encoding="utf-8", errors="replace")
        miss = [n for n in ("spin_start", "tick", "spin_stop", "win", "zombie_jackpot", "horde_jackpot")
                if '"' + n + '"' not in a]
        if miss:
            err("CaseAudio не знает клипов: " + ", ".join(miss))
        elif "StopAll" not in a or "Dispose" not in a:
            err("CaseAudio: нет StopAll/Dispose, звук нечем гасить")
        else:
            ok("CaseAudio: 6 клипов, есть остановка и очистка")

    ov = (ROOT / "src" / "CasesMod-2.0" / "CaseOverlay.cs").read_text(encoding="utf-8", errors="replace")
    svc = (ROOT / "src" / "CasesMod-2.0" / "CaseOpeningService.cs").read_text(encoding="utf-8", errors="replace")
    hook_bad = []
    if "CaseAudio.Play(CaseAudio.Start" not in ov:
        hook_bad.append("нет звука старта")
    if "CaseAudio.FollowReel" not in ov:
        hook_bad.append("нет тиков прокрута")
    if "CaseAudio.PlayReelStop" not in ov:
        hook_bad.append("нет звука остановки")
    if "CaseAudio.StopAll" not in ov:
        hook_bad.append("нет гашения в окне")
    if "CaseAudio.PlayOutcome" not in svc:
        hook_bad.append("нет звука исхода")
    if "levelupplayer" in ov:
        hook_bad.append("остался levelupplayer")
    if hook_bad:
        err("звук в коде: " + ", ".join(hook_bad))
    else:
        ok("звук в коде: старт, тики, стоп, исход, гашение; levelupplayer убран")

    cfg = (MOD / "CasesModConfig.xml").read_text(encoding="utf-8", errors="replace")
    if "<Sound" not in cfg or 'volume=' not in cfg:
        err("в CasesModConfig.xml нет секции <Sound> с громкостью")
    else:
        ok("конфиг: секция <Sound> с enabled и volume")

    # --- 22. подкладка ленты доходит до обеих сторон экрана ---
    # Полоска шириной ровно с окно обрывалась у правого края экрана при любом
    # UI-scale. Края подкладки должны уходить за экран, а центр оставаться на
    # указателе 960; сама лента при этом живет в эталонных 0..1920.
    win_xml = (MOD / "Config" / "XUi_InGame" / "windows.xml").read_text(
        encoding="utf-8", errors="replace")
    rail = re.search(r'name="railBand"[^>]*pos="(-?\d+),[^\"]+"[^>]*width="(\d+)"', win_xml)
    strip = re.search(r'name="strip"[^>]*pos="(-?\d+),[^\"]+"[^>]*width="(\d+)"', win_xml)
    rail_bad = []
    if not rail or not strip:
        rail_bad.append("нет railBand или strip")
    else:
        rx, rw = int(rail.group(1)), int(rail.group(2))
        sx, sw = int(strip.group(1)), int(strip.group(2))
        if rx > -200 or rw < 2400 or rx + rw // 2 != 960:
            rail_bad.append("подкладка %d..%d, надо до экранных краев с центром 960" % (rx, rx + rw))
        if sx != 0 or sw != 1920:
            rail_bad.append("лента %d..%d вместо 0..1920" % (sx, sx + sw))
    if rail_bad:
        err("полоса ленты: " + "; ".join(rail_bad))
    else:
        ok("полоса ленты: подкладка за краями экрана, лента 0..1920")

    # --- 23. призы миром 2.5 ---
    # Сундук POI, сейф, книга и AirDrop выпадают ВМЕСТО обычной награды: на ленте
    # один приз, и он же уходит игроку. Раньше это был отдельный бросок поверх
    # выигрыша, и за выигранное оружие дополнительно прилетал ящик.
    cfg25 = (MOD / "CasesModConfig.xml").read_text(encoding="utf-8", errors="replace")
    src25 = ROOT / "src" / "CasesMod-2.0"
    bonus_bad = []
    extras = re.findall(r'<Extra chance="(\d+)"', cfg25)
    if len(extras) != 5:
        bonus_bad.append("секций Extra: %d вместо 5" % len(extras))
    if cfg25.count('kind="container"') < 5:
        bonus_bad.append("нет контейнеров в Extra")
    if cfg25.count('kind="book"') < 5:
        bonus_bad.append("нет книг в Extra")
    if 'kind="airdrop"' not in cfg25:
        bonus_bad.append("нет AirDrop в EPIC")
    # Блоки сверяются с blocks.xml: у каждого должен быть свой LootList, иначе
    # ящик встанет пустым, и имя должно существовать, иначе блок не поставится.
    used = re.findall(r'kind="container" name="([^"]+)"', cfg25)
    if len(used) != 10:
        bonus_bad.append("контейнеров в Extra: %d вместо 10" % len(used))
    for bad in ("cntDeskSafeInsecure", "cntLootChestHeroInsecureT3"):
        if bad in cfg25:
            bonus_bad.append("контейнер без лута или несуществующий блок: " + bad)
    blocks_xml = GAME / "blocks.xml"
    if not blocks_xml.exists():
        warn("blocks.xml игры не найден: имена контейнеров не сверены")
    else:
        bsrc = blocks_xml.read_text(encoding="utf-8", errors="replace")
        for name in sorted(set(used)):
            i = bsrc.find('<block name="%s">' % name)
            if i < 0:
                bonus_bad.append("блока " + name + " нет в blocks.xml")
                continue
            body = bsrc[i:bsrc.find("</block>", i)]
            if 'name="LootList"' not in body:
                bonus_bad.append("у блока " + name + " нет LootList")
            if "TEFeatureStorage" not in body and 'value="cnt' not in body:
                bonus_bad.append("у блока " + name + " нет TEFeatureStorage")
    svc25 = src25 / "LootRewardService.cs"
    if not svc25.exists():
        bonus_bad.append("нет LootRewardService.cs")
    else:
        code = svc25.read_text(encoding="utf-8", errors="replace")
        for token in ("SpawnContainer", "SpawnAirDrop", "PickBook", "Tick", "TEFeatureStorage",
                      "ItemClass.list", "IconFor", "FamilyIcon", "CustomIcon"):
            if token not in code:
                bonus_bad.append("в LootRewardService нет " + token)
    open25 = (src25 / "CaseOpeningService.cs").read_text(encoding="utf-8", errors="replace")
    if "Reward = ex" not in open25:
        bonus_bad.append("приз миром не заменяет обычную награду")
    for gone in ("ExtraReward", "ApplyExtra"):
        if gone in open25:
            bonus_bad.append("остался старый доп. приз: " + gone)
    for token in ("IsWorldReward", "IsSafeBlock", "StripItemOf", "WorldName",
                  "ApplyWorldReward", "NetBridge.RequestExtra", "BookItem"):
        if token not in open25:
            bonus_bad.append("в CaseOpeningService нет " + token)
    net25 = (src25 / "NetPackageCaseEvent.cs").read_text(encoding="utf-8", errors="replace")
    if "KindExtraRequest" not in net25:
        bonus_bad.append("нет сетевого запроса приза миром")
    loc25 = (MOD / "Config" / "Localization.csv").read_text(encoding="utf-8", errors="replace")
    for key in ("caseLootChest", "caseLootBook", "caseLootAirDrop", "caseLootSafe",
                "casePlaceNear", "caseCat_crate", "caseCat_safe", "caseCat_book", "caseCat_airdrop"):
        if key + "," not in loc25:
            bonus_bad.append("нет локализации " + key)
    # Иконки контейнеров и книг берутся из игровых атласов, нарисованных
    # категорий быть не должно. Исключение одно: значок AirDrop, который автор
    # дал готовой картинкой, поэтому он лежит в атласе мода.
    for icon in ("kind_crate", "kind_safe", "kind_book"):
        for tree in (MOD / "UIAtlases" / "CaseUiAtlas",
                     src25 / "ModFiles" / "UIAtlases" / "CaseUiAtlas"):
            if (tree / (icon + ".png")).exists():
                bonus_bad.append("лишняя нарисованная иконка " + icon)
    for tree in (MOD / "UIAtlases" / "CaseUiAtlas",
                 src25 / "ModFiles" / "UIAtlases" / "CaseUiAtlas"):
        p_air = tree / "kind_airdrop.png"
        if not p_air.exists():
            bonus_bad.append("нет значка AirDrop в атласе мода")
        else:
            try:
                from PIL import Image
                with Image.open(p_air) as im:
                    if im.size != (256, 256) or im.mode != "RGBA":
                        bonus_bad.append("значок AirDrop %dx%d %s вместо 256x256 RGBA"
                                         % (im.size[0], im.size[1], im.mode))
            except ImportError:
                pass
    gen25 = (src25 / "gen_case_window_xml.py").read_text(encoding="utf-8", errors="replace")
    ui25 = (src25 / "CaseUiNative.cs").read_text(encoding="utf-8", errors="replace")
    if "ui_game_symbol_airdrop" in gen25 or "gicon" in gen25:
        bonus_bad.append("осталась ячейка под символ AirDrop из UI-атласа игры")
    if "RewardSprite" not in ui25 or '"kind_airdrop"' not in ui25:
        bonus_bad.append("нет подбора иконок призов")
    # Книга без своей иконки не должна оставаться с одной надписью book.
    if "BookFallbackIcon" not in ui25 or "schematicMaster" not in ui25:
        bonus_bad.append("у книги нет запасной игровой иконки")
    if "StripItemOf(Reward, true)" not in open25 or "StripItemOf(rr, false)" not in open25:
        bonus_bad.append("книга-заполнитель осталась без конкретного предмета")
    if "cntLootChestHero" not in open25 and "cntLootChestHero" not in svc25.read_text(encoding="utf-8", errors="replace"):
        bonus_bad.append("нет настоящего имени иконки сундука")
    if 'IndexOf("Safe"' not in svc25.read_text(encoding="utf-8", errors="replace"):
        bonus_bad.append("не различить сундук и сейф")
    if "bool jackpot =" not in open25:
        bonus_bad.append("приз миром может выпасть вместе с джекпотом или ордой")
    win25 = (MOD / "Config" / "XUi_InGame" / "windows.xml").read_text(
        encoding="utf-8", errors="replace")
    if 'name="rGame"' in win25:
        bonus_bad.append("остался отдельный вид под значок AirDrop")
    if 'name="bonusLine"' in win25:
        bonus_bad.append("осталась строка бонуса, приз теперь один")
    if bonus_bad:
        err("призы миром 2.5: " + "; ".join(bonus_bad))
    else:
        ok("призы миром 2.5: сундук, сейф, книга и AirDrop вместо награды, иконки из игры, значок AirDrop свой")

    # --- 24. источник шансов лута 2.6 ---
    # WorldLootConfig.xml основной файл. Gears только пульт управления тем же
    # файлом, вынесен в необязательный адаптер и работает только от хоста.
    loot_bad = []
    attrs26 = ("tokenCommon", "caseCommon", "tokenUncommon", "caseUncommon",
               "tokenRare", "caseRare", "tokenLegendary", "caseLegendary",
               "tokenEpic", "caseEpic")
    profile = MOD / "Config" / "WorldLootConfig.xml"
    if not profile.exists():
        loot_bad.append("нет Config/WorldLootConfig.xml")
    else:
        try:
            root26 = ET.fromstring(profile.read_text(encoding="utf-8", errors="replace"))
            if root26.tag != "WorldLoot":
                loot_bad.append("WorldLootConfig: корневой элемент не WorldLoot")
            for a in attrs26:
                raw = root26.get(a)
                if raw is None:
                    loot_bad.append("в WorldLootConfig нет " + a)
                    continue
                try:
                    v = float(raw.replace(",", "."))
                except ValueError:
                    loot_bad.append("WorldLootConfig " + a + " не число")
                    continue
                if v < 0 or v > 100:
                    loot_bad.append("WorldLootConfig " + a + " вне 0..100")
        except Exception as ex:
            loot_bad.append("WorldLootConfig не разбирается: " + str(ex))

    # Gears читается из корня мода: так требует формат ModSettings.xml.
    ms = MOD / "ModSettings.xml"
    if not ms.exists():
        loot_bad.append("нет ModSettings.xml в корне мода")
    else:
        try:
            rootms = ET.fromstring(ms.read_text(encoding="utf-8", errors="replace"))
            if rootms.tag != "ModSettings" or rootms.get("version") != "2":
                loot_bad.append("ModSettings.xml должен быть version=2")
            if rootms.find("Global") is not None:
                loot_bad.append("в ModSettings.xml есть Global: нужны только World")
            world = rootms.find("World")
            if world is None:
                loot_bad.append("в ModSettings.xml нет секции World")
            else:
                sliders = {sl.get("name"): sl for sl in world.iter("Slider")}
                for a in ("CommonCoin", "CommonCase", "UncommonCoin", "UncommonCase",
                          "RareCoin", "RareCase", "LegendaryCoin", "LegendaryCase",
                          "EpicCoin", "EpicCase"):
                    sl = sliders.get(a)
                    if sl is None:
                        loot_bad.append("в Gears нет слайдера " + a)
                        continue
                    if sl.get("type") != "float" or not sl.get("defaultValue"):
                        loot_bad.append("слайдер " + a + " не float или без defaultValue")
                    inc = sl.find("Incremental")
                    if (inc is None or inc.get("minValue") != "0%" or
                            inc.get("maxValue") != "100%"):
                        loot_bad.append("у слайдера " + a + " не диапазон 0..100%")
        except Exception as ex:
            loot_bad.append("ModSettings.xml не разбирается: " + str(ex))

    # Gears необязателен: DLL лежит в моде, но интеграция не ломает мод без Gears.
    if not (MOD / "GearsAPI.dll").exists():
        loot_bad.append("нет GearsAPI.dll в моде (Gears должен быть необязательным)")
    csproj = (src25 / "CasesMod.csproj").read_text(encoding="utf-8", errors="replace")
    if "GearsAPI" not in csproj or "<Private>true</Private>" not in csproj:
        loot_bad.append("GearsAPI не подключён как необязательная ссылка")
    gears = src25 / "CaseGearsIntegration.cs"
    if not gears.exists():
        loot_bad.append("нет CaseGearsIntegration.cs")
    else:
        g26 = gears.read_text(encoding="utf-8", errors="replace")
        for token in ("IGearsModApi", "OnWorldSettingsLoaded", "PlayerAccess.IsAuthority",
                      "CaseConfig.SaveWorldLoot", "FromFile", "DefaultValue",
                      'Setting("WorldLoot.'):
            if token not in g26:
                loot_bad.append("в Gears-адаптере нет " + token)
        if "OnGlobalSettingsLoaded(IModGlobalSettings" in g26 and "World-only" not in g26:
            loot_bad.append("адаптер может принять Global settings")
    loc26 = (MOD / "Config" / "Localization.csv").read_text(encoding="utf-8", errors="replace")
    for key in ("caseGearsWorldLootCaption", "caseGearsWorldLootDesc"):
        if key + "," not in loc26:
            loot_bad.append("нет локализации " + key)
    cfg26 = (src25 / "CaseConfig.cs").read_text(encoding="utf-8", errors="replace")
    for token in ("LoadWorldLoot", "SaveWorldLoot", "WorldLootConfig.xml", "GameIO.GetSaveGameDir"):
        if token not in cfg26:
            loot_bad.append("в CaseConfig.cs нет " + token)
    maincfg = (MOD / "CasesModConfig.xml").read_text(encoding="utf-8", errors="replace")
    if "<Loot" in maincfg:
        loot_bad.append("секция Loot осталась в CasesModConfig.xml: два источника настроек")
    patch26 = (src25 / "LootChancePatch.cs").read_text(encoding="utf-8", errors="replace")
    for token in ('HarmonyPatch(typeof(LootContainer), "getProbability")',
                  "CaseConfig.LootChances.TryGetValue", "__result = chance",
                  "if (!PlayerAccess.IsAuthority) return;"):
        if token not in patch26:
            loot_bad.append("в LootChancePatch.cs нет " + token)
    api26 = (src25 / "ModApi.cs").read_text(encoding="utf-8", errors="replace")
    if "Patch_LootChance" not in api26:
        loot_bad.append("патч LootChance не зарегистрирован в ModApi")
    gen26 = (ROOT / "scripts" / "gen_loot_xml.py").read_text(encoding="utf-8", errors="replace")
    if "WorldLootConfig.xml" not in gen26 or 'root.tag != "WorldLoot"' not in gen26:
        loot_bad.append("генератор не читает WorldLootConfig.xml")
    if not (ROOT / "scripts" / "audit_loot_distribution.py").exists():
        loot_bad.append("нет аудита распределения лута")
    if loot_bad:
        err("шансы лута 2.6: " + "; ".join(loot_bad))
    else:
        ok("шансы лута 2.6: WorldLootConfig.xml, Gears World-only, клиент не меняет шансы")

    # --- 25. совместимость с заменой главного меню DSD ClientPack ---
    # Gears ставит свой контроллер mainMenu и ищет кнопку btnMods. DSD удаляет
    # ванильный grid целиком, поэтому кнопка исчезает и Gears падает в Init.
    # Наш мод грузится после DSD и возвращает скрытую кнопку в его grid.
    menu_bad = []
    menu_patch = MOD / "Config" / "XUi_Menu" / "windows.xml"
    if not menu_patch.exists():
        menu_bad.append("нет Config/XUi_Menu/windows.xml")
    else:
        try:
            menu_root = ET.fromstring(menu_patch.read_text(encoding="utf-8", errors="replace"))
            found = False
            for node in menu_root.iter("append"):
                xp = node.get("xpath", "")
                btn = node.find("mainmenubutton[@name='btnMods']")
                if ("dsdRow1" in xp and btn is not None and
                        btn.get("visible") == "false" and btn.get("force_hide") == "true"):
                    found = True
            if not found:
                menu_bad.append("нет скрытого btnMods в grid dsdRow1")
        except Exception as ex:
            menu_bad.append("XUi_Menu/windows.xml не разбирается: " + str(ex))
        src_menu = ROOT / "src" / "CasesMod-2.0" / "ModFiles" / "Config" / "XUi_Menu" / "windows.xml"
        if not src_menu.exists():
            menu_bad.append("нет копии XUi_Menu/windows.xml в исходниках")
        elif src_menu.read_bytes() != menu_patch.read_bytes():
            menu_bad.append("копия XUi_Menu/windows.xml в исходниках отличается")
    if menu_bad:
        err("совместимость Gears и DSD ClientPack: " + "; ".join(menu_bad))
    else:
        ok("совместимость Gears и DSD ClientPack: скрытый btnMods возвращён в меню DSD")

    # --- 26. 3.0 core: прогресс, контракты, объявления, быстрое открытие ---
    core_bad = []
    for name in ("CaseProgress.cs", "CaseContracts.cs", "CaseAnnouncements.cs"):
        if not (src25 / name).exists():
            core_bad.append("нет " + name)
    progress_src = (src25 / "CaseProgress.cs").read_text(encoding="utf-8", errors="replace") \
        if (src25 / "CaseProgress.cs").exists() else ""
    for token in ("Progress.xml", "RecordSpinStart", "RecordReward", "PityMultiplier",
                  "Collection", "Claims", "Save()"):
        if token not in progress_src:
            core_bad.append("в CaseProgress.cs нет " + token)
    contracts_src = (src25 / "CaseContracts.cs").read_text(encoding="utf-8", errors="replace") \
        if (src25 / "CaseContracts.cs").exists() else ""
    for token in ("ContractDef", "spins", "rare", "epic", "horde", "demolisher", "Complete"):
        if token not in contracts_src:
            core_bad.append("в CaseContracts.cs нет " + token)
    ann_src = (src25 / "CaseAnnouncements.cs").read_text(encoding="utf-8", errors="replace") \
        if (src25 / "CaseAnnouncements.cs").exists() else ""
    for token in ("ChatMessageServer", "caseAnnounceEpic", "caseAnnounceHorde", "caseAnnounceDemolisher"):
        if token not in ann_src:
            core_bad.append("в CaseAnnouncements.cs нет " + token)
    open3 = src_txt.get("CaseOpeningService.cs", "")
    for token in ("CaseProgress.RecordSpinStart", "CaseProgress.RecordReward", "CaseAnnouncements.Announce"):
        if token not in open3:
            core_bad.append("CaseOpeningService не вызывает " + token)
    reward3 = src_txt.get("RewardPool.cs", "")
    if "CaseProgress.PityMultiplier" not in reward3:
        core_bad.append("RewardPool не применяет pity")
    overlay3 = src_txt.get("CaseOverlay.cs", "")
    for token in ("SkipAnimation", "RequestBatch", "caseBatchDone"):
        if token not in overlay3:
            core_bad.append("CaseOverlay не содержит " + token)
    ui3 = src_txt.get("CaseUiNative.cs", "")
    for token in ("btnBatch", "statsLine", "caseSkip", "OnBatch", "batchVisible",
                  "ApplyPages", "OnTab", "OnClaim", "OnExConfirm", "OnColTier",
                  "OnSoundToggle", "RequestFastSpin"):
        if token not in ui3:
            core_bad.append("CaseUiNative не содержит " + token)
    cmd3 = src_txt.get("PatchesAndCommand.cs", "")
    for cmd in ("case", "casegive", "casestats", "casescan", "casereload"):
        if '"' + cmd + '"' not in cmd3:
            core_bad.append("нет админской команды " + cmd)
    # Игрок не должен искать действия в чате: эти команды перенесены в XUi.
    for cmd in ("casehistory", "casecollection", "casebatch", "caseexchange",
                "caseupgrade", "casesound", "casecontracts", "caseclaim"):
        if '"' + cmd + '"' in cmd3:
            core_bad.append("пользовательская команда осталась: " + cmd)
    actions3 = src_txt.get("CaseUiActions.cs", "")
    for token in ("ClaimContract", "ExchangeTokens", "UpgradeCases", "OpenBatch",
                  "CaseInventory", "CaseProgress.ContextPlayer", "p.bag.AddItem(stack)"):
        if token not in actions3:
            core_bad.append("CaseUiActions не содержит " + token)
    if "stack.count <= 0" in actions3:
        core_bad.append("CaseInventory.Give проверяет stack.count после AddItem (баг дропа)")
    data3 = src_txt.get("CaseUiData.cs", "")
    for token in ("Snapshot", "ContractCurrent", "public static void Apply"):
        if token not in data3:
            core_bad.append("CaseUiData не содержит " + token)
    net3 = src_txt.get("NetPackageCaseEvent.cs", "")
    for token in ("KindUiClaimRequest", "KindUiExchangeRequest", "KindUiUpgradeRequest",
                  "KindUiBatchRequest", "KindUiDataRequest", "KindUiData", "HandleUiRequest"):
        if token not in net3:
            core_bad.append("сетевой пакет не содержит " + token)
    loc3 = (MOD / "Config" / "Localization.csv").read_text(encoding="utf-8", errors="replace")
    for key in ("caseSkip", "caseBatch5", "caseStatsLine", "caseBatchDone",
                "caseAnnounceEpic", "caseAnnounceDemolisher", "caseAnnounceHorde",
                "caseTabContracts", "caseTabExchange", "caseTabCollection",
                "caseTabHistory", "caseTabSound", "caseFastOpen", "caseClaim", "caseCostLine",
                "caseUiClaimed", "caseSoundOn", "caseSoundOff"):
        if key + "," not in loc3:
            core_bad.append("нет локализации " + key)
    maincfg3 = (MOD / "CasesModConfig.xml").read_text(encoding="utf-8", errors="replace")
    for token in ("<Progress", "<Pity", "<Announcements", "<Exchange", "<Contracts"):
        if token not in maincfg3:
            core_bad.append("нет секции " + token)
    gen3 = (src25 / "gen_case_window_xml.py").read_text(encoding="utf-8", errors="replace")
    for token in ("btnBatch", "btnFast", "rouletteScene", "pagePanel", "pageContracts",
                  "pageExchange", "pageCollection", "pageHistory", "pageSound", "TAB_KEYS",
                  "contractCard%d", "detailClaim", "batchPanel", "TAB_ICONS", "ui_logo"):
        if token not in gen3:
            core_bad.append("генератор окна не содержит " + token)
    win3 = (MOD / "Config" / "XUi_InGame" / "windows.xml").read_text(encoding="utf-8", errors="replace")
    for token in ('name="rouletteScene"', 'name="pagePanel"', 'name="tab5"',
                  'name="exConfirm"', 'name="sndFill"', 'name="colTier5"'):
        if token not in win3:
            core_bad.append("windows.xml не содержит " + token)
    for token in ('name="contractCard4"', 'name="detailClaim"', 'name="batchPanel"',
                  'name="btnBatchDone"', 'name="batchRow4"', 'name="uiLogo"'):
        if token not in win3:
            core_bad.append("windows.xml нет " + token)
    atlas3 = MOD / "UIAtlases" / "CaseUiAtlas"
    for sprite_name in ("ui_logo", "ui_card_sel", "ui_detail", "ui_tile",
                        "icon_contracts", "icon_roulette", "icon_settings"):
        if not (atlas3 / (sprite_name + ".png")).is_file():
            core_bad.append("в атласе нет " + sprite_name)
    if core_bad:
        err("ядро 3.0 XUi: " + "; ".join(core_bad))
    else:
        ok("ядро 3.0 XUi: вкладки, контракты, обмен, коллекция, история и звук через интерфейс")

    # --- вывод ---
    print("=" * 70)
    print("СТАТИЧЕСКИЕ ПРОВЕРКИ CasesMod")
    print("=" * 70)
    for m in oks:
        print("  [OK]   " + m)
    for m in warns:
        print("  [WARN] " + m)
    for m in errors:
        print("  [FAIL] " + m)
    print("-" * 70)
    print("пройдено: %d, предупреждений: %d, ошибок: %d" % (len(oks), len(warns), len(errors)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
