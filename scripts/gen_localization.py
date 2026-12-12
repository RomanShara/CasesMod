# -*- coding: utf-8 -*-
"""Генератор Localization.csv для CasesMod (воспроизводимо, п.17 ТЗ).

ВАЖНО: формат ванильного Localization.csv: 20 колонок:
  1 Key | 2 File | 3 Type | 4 UsedInMainMenu | 5 NoTranslate | 6 KeepLoaded |
  7 english | 8 Context | 9 german | 10 spanish | 11 french | 12 italian |
  13 japanese | 14 koreana | 15 polish | 16 brazilian | 17 russian |
  18 turkish | 19 schinese | 20 tchinese

В прежней версии файла english стоял в колонке 9, а russian: в 19: игра читала
пустые значения, поэтому локализация мода фактически не работала. Здесь колонки
жёстко формируются по индексам, а не «на глаз».

Запуск: python scripts/gen_localization.py
"""
from pathlib import Path

COLS = 20
I_EN, I_RU, I_FILE, I_TYPE = 6, 16, 1, 2  # индексы с нуля

# key -> (file, type, english, russian)
ROWS = [
    # --- предметы: жетоны и кейсы ---
    ("caseTokenCommon", "items", "Item", "Common Token", "Обычный жетон"),
    ("caseTokenCommonDesc", "items", "Item",
     "Select the token and Use to spin the Common case roulette. Needs a Common Case. Craft at a workbench (50 forged iron + 10 duct tape).",
     "Выбери жетон и нажми «Использовать»: крутить рулетку обычного кейса. Нужен обычный кейс. Крафт на верстаке: 50 кованого железа + 10 изоленты."),
    ("caseCommon", "items", "Item", "Common Case", "Обычный кейс"),
    ("caseCommonDesc", "items", "Item",
     "Pairs with a Common Token for the case roulette. Craft at a workbench (25 wood + 10 iron); also found in safes and buried treasure; sold by traders.",
     "Пара к обычному жетону для рулетки кейсов. Крафт на верстаке: 25 дерева + 10 железа. Также лежит в сейфах и кладах; продаётся у торговцев."),
    ("caseTokenUncommon", "items", "Item", "Uncommon Token", "Необычный жетон"),
    ("caseTokenUncommonDesc", "items", "Item",
     "Select the token and Use to spin the Uncommon case roulette. Needs an Uncommon Case. Craft from 3 Common Tokens + 25 forged steel.",
     "Выбери жетон и нажми «Использовать»: крутить рулетку необычного кейса. Нужен необычный кейс. Крафт: 3 обычных жетона + 25 кованой стали."),
    ("caseUncommon", "items", "Item", "Uncommon Case", "Необычный кейс"),
    ("caseUncommonDesc", "items", "Item",
     "Pairs with an Uncommon Token for the case roulette. Craft at a workbench (40 forged iron + 15 mechanical parts); also found in safes and buried treasure.",
     "Пара к необычному жетону для рулетки кейсов. Крафт на верстаке: 40 кованого железа + 15 механических частей. Также лежит в сейфах и кладах."),
    ("caseTokenRare", "items", "Item", "Rare Token", "Редкий жетон"),
    ("caseTokenRareDesc", "items", "Item",
     "Select the token and Use to spin the Rare case roulette. Needs a Rare Case. Craft from 3 Uncommon Tokens + 15 electric and 20 mechanical parts.",
     "Выбери жетон и нажми «Использовать»: крутить рулетку редкого кейса. Нужен редкий кейс. Крафт: 3 необычных жетона + 15 электрических и 20 механических частей."),
    ("caseRare", "items", "Item", "Rare Case", "Редкий кейс"),
    ("caseRareDesc", "items", "Item",
     "Pairs with a Rare Token for the case roulette. Craft at a workbench (60 forged steel + 20 electric parts); also found in safes and buried treasure.",
     "Пара к редкому жетону для рулетки кейсов. Крафт на верстаке: 60 кованой стали + 20 электрических частей. Также лежит в сейфах и кладах."),
    ("caseTokenLegendary", "items", "Item", "Legendary Token", "Легендарный жетон"),
    ("caseTokenLegendaryDesc", "items", "Item",
     "Select the token and Use to spin the Legendary case roulette. Needs a Legendary Case. Craft from 3 Rare Tokens + 8 raw diamonds; also drops from zombie loot bags (25%).",
     "Выбери жетон и нажми «Использовать»: крутить рулетку легендарного кейса. Нужен легендарный кейс. Крафт: 3 редких жетона + 8 необработанных алмазов; также падает из мешков зомби (25%)."),
    ("caseLegendary", "items", "Item", "Legendary Case", "Легендарный кейс"),
    ("caseLegendaryDesc", "items", "Item",
     "Pairs with a Legendary Token for the case roulette. Craft at a workbench (80 forged steel + 10 raw diamonds); not found in world loot: only drops from zombie loot bags (10%).",
     "Пара к легендарному жетону для рулетки кейсов. Крафт на верстаке: 80 кованой стали + 10 необработанных алмазов. В мировом луте не встречается: падает из мешков зомби (10%)."),
    ("caseTokenEpic", "items", "Item", "Epic Token", "Эпический жетон"),
    ("caseTokenEpicDesc", "items", "Item",
     "Select the token and Use to spin the Epic case roulette. Needs an Epic Case. Cannot be crafted: 10% from zombie loot bags and rarely sold by traders.",
     "Выбери жетон и нажми «Использовать»: крутить рулетку эпического кейса. Нужен эпический кейс. Не крафтится: 10% из мешков зомби и изредка продаётся у торговцев."),
    ("caseEpic", "items", "Item", "Epic Case", "Эпический кейс"),
    ("caseEpicDesc", "items", "Item",
     "Pairs with an Epic Token for the case roulette. Cannot be crafted: 5% from zombie loot bags and rarely sold by traders.",
     "Пара к эпическому жетону для рулетки кейсов. Не крафтится: 5% из мешков зомби и изредка продаётся у торговцев."),

    # --- сообщения и интерфейс ---
    ("caseHowToGet", "mod", "Message",
     "Pick a case to open. Cases and tokens: craft; loot safes; or buy from traders.",
     "Выберите кейс. Кейсы и жетоны: крафт; сейфы и клады; или покупка у торговца."),
    ("caseTitle", "mod", "Message", "CASE ROULETTE", "CASE ROULETTE"),
    ("caseMenuHint", "mod", "Message", "Pick a case to open", "Выберите кейс для открытия"),
    ("caseOpen", "mod", "Message", "OPEN", "ОТКРЫТЬ"),
    ("caseContents", "mod", "Message", "REWARDS", "НАГРАДЫ"),
    ("caseClose", "mod", "Message", "CLOSE", "ЗАКРЫТЬ"),
    ("caseCloseSafe", "mod", "Message", "CLOSE (reward is safe)", "ЗАКРЫТЬ (награда не потеряется)"),
    ("caseTake", "mod", "Message", "TAKE", "ЗАБРАТЬ"),
    ("caseAgain", "mod", "Message", "OPEN AGAIN", "ОТКРЫТЬ ЕЩЁ"),
    ("caseBack", "mod", "Message", "BACK TO CASES", "НАЗАД К КЕЙСАМ"),
    ("caseRolling", "mod", "Message", "ROLLING...", "КРУТИТСЯ..."),
    ("caseTokens", "mod", "Message", "Tokens", "Жетоны"),
    ("caseCases", "mod", "Message", "Cases", "Кейсы"),
    ("caseCost", "mod", "Message", "Cost", "Цена"),
    ("caseQuality", "mod", "Message", "Quality", "Качество"),
    ("caseRarity", "mod", "Message", "Rarity", "Редкость"),
    ("caseTier", "mod", "Message", "Tier", "Тир"),
    ("caseCount", "mod", "Message", "Count", "Количество"),
    ("caseChance", "mod", "Message", "Chance", "Шанс"),
    ("caseContentsTitle", "mod", "Message", "possible rewards", "возможные награды"),
    # --- нативное окно XUi (14.11.2026) ---
    ("caseSpinSub", "mod", "Message", "one token and one case", "один жетон и один кейс"),
    ("caseJackpotChance", "mod", "Message", "jackpot chance", "шанс джекпота"),
    ("caseOdds", "mod", "Message", "odds", "шансы"),
    ("caseOddsHint", "mod", "Message", "top 10 items by config weights", "топ-10 позиций по весам конфига"),
    ("caseReceived", "mod", "Message", "received", "получено"),
    # --- джекпот «Демолишер» (2.6) ---
    ("caseCat_demolisher", "mod", "Message", "demolisher", "демолишер"),
    ("caseDemolisherRow", "mod", "Message", "DEMOLISHER JACKPOT", "ДЖЕКПОТ ДЕМОЛИШЕРА"),
    ("caseDemolisherJackpot", "mod", "Message", "10 DEMOLISHERS INCOMING", "10 ДЕМОЛИШЕРОВ ИДУТ"),
    # --- призы миром 2.5 и настройки лута 2.6 (были только в CSV, вернул) ---
    ("caseLootChest", "mod", "Message", "chest", "сундук"),
    ("caseLootSafe", "mod", "Message", "safe", "сейф"),
    ("caseLootAirDrop", "mod", "Message", "airdrop", "эйрдроп"),
    ("caseLootBook", "mod", "Message", "book", "книга"),
    ("casePlaceNear", "mod", "Message", "near you", "рядом с вами"),
    ("caseCat_crate", "mod", "Message", "chest", "сундук"),
    ("caseCat_safe", "mod", "Message", "safe", "сейф"),
    ("caseCat_book", "mod", "Message", "book", "книга"),
    ("caseCat_airdrop", "mod", "Message", "airdrop", "эйрдроп"),
    ("caseGearsWorldLootCaption", "mod", "Message", "World reward chances", "Шансы призов миром"),
    ("caseGearsWorldLootDesc", "mod", "Message", "Chance of chests, safes, books and AirDrop in case loot", "Вероятность сундуков, сейфов, книг и эйрдропа в луте кейсов"),
    ("casePlaced", "mod", "Message", "placed in", "положено"),
    ("caseContentsHint", "mod", "Message", "Pool:", "Пул:"),
    ("caseCollected", "mod", "Message", "Reward already collected", "Награда уже выдана"),
    ("casePoints", "mod", "Message", "Skill points", "Очки навыков"),
    ("caseBoosted", "mod", "Message", "MAGNITUDE STATS", "MAGNITUDE STATS"),
    ("caseNoBoost", "mod", "Message", "no boost", "без усиления"),
    ("caseTierCommon", "mod", "Message", "COMMON CASE", "ОБЫЧНЫЙ КЕЙС"),
    ("caseTierUncommon", "mod", "Message", "UNCOMMON CASE", "НЕОБЫЧНЫЙ КЕЙС"),
    ("caseTierRare", "mod", "Message", "RARE CASE", "РЕДКИЙ КЕЙС"),
    ("caseTierLegendary", "mod", "Message", "LEGENDARY CASE", "ЛЕГЕНДАРНЫЙ КЕЙС"),
    ("caseTierEpic", "mod", "Message", "EPIC CASE", "ЭПИЧЕСКИЙ КЕЙС"),
    ("caseDescCommon", "mod", "Message",
     "Basic survival kit: pipe weapons; ammo; food and medicine.",
     "Базовый набор выживания: самопалы; патроны; еда и медикаменты."),
    ("caseDescUncommon", "mod", "Message",
     "Iron-tier weapons; tools and simple mods.",
     "Оружие и инструменты железного уровня; простые моды."),
    ("caseDescRare", "mod", "Message",
     "Steel-tier gear; skill points and useful buffs.",
     "Снаряжение стального уровня; очки навыков и полезные баффы."),
    ("caseDescLegendary", "mod", "Message",
     "High-end firearms; batons and rare mods.",
     "Топовое огнестрельное оружие; дубинки и редкие моды."),
    ("caseDescEpic", "mod", "Message",
     "Endgame weapons: M60; sniper; auto shotgun and auger. Rare chance: a real wandering horde.",
     "Оружие конца игры: M60; снайперка; авто-дробовик и бур. Редкий шанс: настоящая бродячая орда."),
    ("caseCat_weapon", "mod", "Message", "weapon", "оружие"),
    ("caseCat_tool", "mod", "Message", "tool", "инструмент"),
    ("caseCat_armor", "mod", "Message", "armor", "броня"),
    ("caseCat_ammo", "mod", "Message", "ammo", "патроны"),
    ("caseCat_consumable", "mod", "Message", "consumable", "расходник"),
    ("caseCat_resource", "mod", "Message", "resource", "ресурс"),
    ("caseCat_mod", "mod", "Message", "mod", "мод"),
    ("caseCat_special", "mod", "Message", "special", "специальная"),
    ("caseCat_sp", "mod", "Message", "special", "специальная"),
    ("caseCat_buff", "mod", "Message", "special", "специальная"),
    ("caseCat_zombie", "mod", "Message", "special", "специальная"),
    ("caseCat_horde", "mod", "Message", "special", "специальная"),
    ("caseSpinWin", "mod", "Message", "YOU WON", "ВЫИГРЫШ"),
    ("caseZombieRow", "mod", "Message", "ZOMBIE JACKPOT", "ЗОМБИ-ДЖЕКПОТ"),
    ("caseZombieJackpot", "mod", "Message", "ZOMBIE JACKPOT! They are coming!", "ЗОМБИ-ДЖЕКПОТ! Они идут!"),
    ("caseZombieSpawned", "mod", "Message", "Zombies spawned", "Зомби появилось"),
    ("caseZombieHint", "mod", "Message",
     "Consolation ammo was added to your inventory.",
     "Утешительные патроны добавлены в инвентарь."),
    ("caseHordeRow", "mod", "Message", "WANDERING HORDE", "БРОДЯЧАЯ ОРДА"),
    ("caseHorde", "mod", "Message", "WANDERING HORDE! Brace yourself!", "БРОДЯЧАЯ ОРДА! Держись!"),
    ("caseHordeHint", "mod", "Message",
     "A wandering horde is heading straight for you.",
     "К вам идёт бродячая орда."),
    ("caseHordeFailed", "mod", "Message",
     "The horde could not be started (no AI director).",
     "Не удалось запустить орду (нет AI director)."),
    ("caseNeedCase", "mod", "Message",
     "You need a matching case to spin this token!",
     "Нужен кейс того же тира для прокрута!"),
    ("caseNoToken", "mod", "Message", "You have no token of this tier.", "Нет жетона этого тира."),
    ("caseBusy", "mod", "Message", "A spin is already running.", "Прокрут уже выполняется."),
    ("caseNoServer", "mod", "Message",
     "No connection to the server. Event not started.",
     "Нет соединения с сервером. Событие не запущено."),
    ("caseServerRequest", "mod", "Message",
     "The server is starting the event now.",
     "Сервер выполняет событие."),
    ("caseServerFailed", "mod", "Message",
     "The server runs another version of this mod. Event not started.",
     "На сервере другая версия мода. Событие не запущено."),
    ("caseBadTier", "mod", "Message", "Unknown case tier.", "Неизвестный тир кейса."),
    ("caseError", "mod", "Message", "Case opening failed.", "Не удалось открыть кейс."),
    ("caseEmptyPool", "mod", "Message",
     "This case has no rewards configured.",
     "Для этого кейса не настроены награды."),
    ("casePlaceBag", "mod", "Message", "Reward placed in your backpack.", "Награда в рюкзаке."),
    ("casePlaceBelt", "mod", "Message", "Reward placed on your belt.", "Награда на поясе."),
    ("casePlaceDropped", "mod", "Message",
     "Backpack full: reward dropped nearby.",
     "Рюкзак полон: награда выпала рядом."),
    ("casePlaceFailed", "mod", "Message", "Could not deliver the reward!", "Не удалось выдать награду!"),

    # --- подписи окна ---
    ("caseSelected", "CasesMod", "CasesMod", "SELECTED", "ВЫБРАН"),
    ("caseNeedTokenShort", "CasesMod", "CasesMod", "no token", "нет жетона"),
    ("caseNeedCaseShort", "CasesMod", "CasesMod", "no case", "нет кейса"),

    # --- баффы twitch_buff* ---
    ("twitch_buffHarvester", "buffs", "Buff", "Harvesting +50%", "Сбор ресурсов +50%"),
    ("twitch_buffLearner", "buffs", "Buff", "XP gain +50%", "Опыт +50%"),
    ("twitch_buffLooter", "buffs", "Buff", "Loot stage +50%", "Уровень добычи +50%"),
    ("twitch_buffXPGain", "buffs", "Buff", "Double XP (10 min)", "Двойной опыт (10 мин)"),
    ("TwitchBuff_XPGain", "buffs", "Buff", "Double XP (10 min)", "Двойной опыт (10 мин)"),
]


def main():
    out = [[""] * COLS for _ in range(len(ROWS) + 1)]
    out[0][0] = "Key"
    out[0][1] = "File"
    out[0][2] = "Type"
    out[0][3] = "UsedInMainMenu"
    out[0][4] = "NoTranslate"
    out[0][5] = "KeepLoaded"
    out[0][6] = "english"
    out[0][7] = "Context / Alternate Text"
    out[0][8] = "german"
    out[0][9] = "spanish"
    out[0][10] = "french"
    out[0][11] = "italian"
    out[0][12] = "japanese"
    out[0][13] = "koreana"
    out[0][14] = "polish"
    out[0][15] = "brazilian"
    out[0][16] = "russian"
    out[0][17] = "turkish"
    out[0][18] = "schinese"
    out[0][19] = "tchinese"

    seen = set()
    for i, (key, f, t, en, ru) in enumerate(ROWS, start=1):
        assert key not in seen, "дубликат ключа: " + key
        seen.add(key)
        out[i][0] = key
        out[i][I_FILE] = f
        out[i][I_TYPE] = t
        out[i][I_EN] = en
        out[i][I_RU] = ru

    lines = []
    for row in out:
        assert len(row) == COLS
        lines.append(",".join(c.replace(",", ";") for c in row))
    text = "\r\n".join(lines) + "\r\n"

    dst = Path(__file__).resolve().parent.parent / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod" / "Config" / "Localization.csv"
    # newline="": иначе Python превратит \r\n в \r\r\n и появятся пустые строки
    with open(dst, "w", encoding="utf-8-sig", newline="") as f:
        f.write(text)

    # проверка: english в 7-й колонке, russian в 17-й
    bad = 0
    for i, line in enumerate(lines[1:], start=1):
        cells = line.split(",")
        exp_en = ROWS[i - 1][3].replace(",", ";")
        exp_ru = ROWS[i - 1][4].replace(",", ";")
        if len(cells) != COLS or cells[I_EN] != exp_en or cells[I_RU] != exp_ru:
            bad += 1
    print("OK ->", dst)
    print("строк:", len(ROWS), "| колонок:", COLS, "| ошибок выравнивания:", bad)
    assert bad == 0


if __name__ == "__main__":
    main()
