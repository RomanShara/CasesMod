# -*- coding: utf-8 -*-
"""Разбор игрового лога 7 Days to Die по моду CasesMod.

Ищет Player.log (LocalLow или рядом с игрой), считает сообщения мода и
проверяет ожидаемые условия. Ничего не пишет и игру не запускает.

Запуск:
    python scripts/check_game_log.py                 # последний Player.log
    python scripts/check_game_log.py <путь к логу>
Код возврата: 0: проблем мода нет, 1: есть замечания.
"""
import os
import re
import sys
from pathlib import Path

CANDIDATES = [
    Path(os.environ.get("APPDATA", "")) / ".." / "LocalLow" / "The Fun Pimps" / "7 Days To Die" / "Player.log",
    Path(r"C:/Users/r3bels/AppData/LocalLow/The Fun Pimps/7 Days To Die/Player.log"),
    Path(r"G:/7 Days to Die (2024)/7 Days To Die/7DaysToDie_Data/output_log.txt"),
]

problems, notes = [], []


def find_log(argv):
    if len(argv) > 1:
        return Path(argv[1])
    best = None
    for p in CANDIDATES:
        p = p.resolve()
        if p.exists():
            if best is None or p.stat().st_mtime > best.stat().st_mtime:
                best = p
    return best


def main(argv):
    log = find_log(argv)
    if log is None or not log.exists():
        print("лог не найден. Укажите путь: python scripts/check_game_log.py <Player.log>")
        return 1

    txt = log.read_text(encoding="utf-8", errors="replace")
    lines = txt.splitlines()
    print("=" * 70)
    print("РАЗБОР ИГРОВОГО ЛОГА: " + str(log))
    print("размер: %.1f МБ, строк: %d" % (log.stat().st_size / 1048576.0, len(lines)))
    print("=" * 70)

    # --- уровни ---
    n_wrn = sum(1 for l in lines if " WRN " in l)
    n_err = sum(1 for l in lines if " ERR " in l or " EXC " in l)
    print("всего WRN: %d, ERR/EXC: %d" % (n_wrn, n_err))

    # --- локализация: обращение к несуществующему языку ---
    lang = [l for l in lines if "non-existing language" in l]
    if lang:
        problems.append("локализация: %d строк «for non-existing language»: "
                        "Localization.Get вызван с именем языка вместо ключа" % len(lang))
    else:
        notes.append("локализация: обращений к несуществующему языку нет")

    # --- сырые ключи в интерфейсе (по логу их видно как запрос ключа как языка) ---
    keys = sorted({m.group(1) for l in lang for m in [re.search(r"Requested '([^']+)'", l)] if m})
    if keys:
        notes.append("ключи, которые запрашивались как язык: " + ", ".join(keys[:12]) +
                     (" …" if len(keys) > 12 else ""))

    # --- сообщения мода по категориям ---
    cats = {}
    for l in lines:
        m = re.search(r"\[CasesMod\](?:\[([a-z]+)\])?", l)
        if m:
            cats[m.group(1) or "общее"] = cats.get(m.group(1) or "общее", 0) + 1
    if cats:
        print("сообщения мода: " + ", ".join("%s=%d" % kv for kv in sorted(cats.items())))
    else:
        problems.append("в логе нет сообщений [CasesMod]: мод не загружался")

    mod_lines = [l for l in lines if "[CasesMod]" in l]

    # --- загрузка мода ---
    ver = [l for l in lines if "Loaded Mod: CasesMod" in l]
    log_ver = None
    if ver:
        log_ver = re.search(r"CasesMod \(([^)]+)\)", ver[-1]).group(1)
        notes.append("мод загружен: " + log_ver)
    else:
        problems.append("нет строки «Loaded Mod: CasesMod»")

    # Версия развёрнутого мода: если лог снят на другой версии, найденные дефекты
    # могут быть уже исправлены. Сообщаем это явно, чтобы «6 замечаний» не пугали.
    try:
        modinfo = Path(__file__).resolve().parent.parent / "mod" / "Zzzzzzzzzzzzzzzz_CasesMod" / "ModInfo.xml"
        m = re.search(r'<Version value="([^"]+)"', modinfo.read_text(encoding="utf-8"))
        cur_ver = m.group(1) if m else None
    except Exception:
        cur_ver = None
    if log_ver and cur_ver and log_ver != cur_ver:
        notes.append("ВНИМАНИЕ: лог снят на версии %s, развёрнута %s: часть замечаний "
                     "может быть уже исправлена, нужен свежий запуск" % (log_ver, cur_ver))

    # --- конфиг: ложные «предмет не найден» ---
    cfg_missing = [l for l in mod_lines if "[config]" in l and "не найден" in l]
    if cfg_missing:
        problems.append("конфиг: %d ложных «предмет не найден» (проверка идёт до готовности "
                        "данных игры: нужен ModEvents.GameStartDone)" % len(cfg_missing))
    else:
        notes.append("конфиг: ложных «предмет не найден» нет")

    for l in mod_lines:
        if "[config]" in l and ("предметов пулов найдено" in l or "все предметы пулов найдены" in l
                                or "предметов пулов не найдено" in l):
            notes.append("конфиг: " + l.split("[config] ", 1)[-1])
            break

    # --- ресурсы интерфейса ---
    assets = [l for l in mod_lines if "[assets]" in l and "bg=" in l]
    if assets:
        a = assets[-1]
        bad = [f for f in re.findall(r"(\w+)=(\w+)", a.split("bg=", 1)[-1])
               if f[1] not in ("True",) and not f[0].startswith(("cases", "tokens", "frames",
                                                                "panels", "rows", "buttons", "kindIcons"))]
        counts = re.findall(r"(\w+)=(\d+)/(\d+)", a)
        bad_counts = [c for c in counts if c[1] != c[2]]
        if bad or bad_counts:
            problems.append("ресурсы: не всё загружено: " + a.split("[assets] ", 1)[-1])
        else:
            notes.append("ресурсы загружены: " + a.split("[assets] ", 1)[-1])
    else:
        problems.append("нет строки загрузки ресурсов интерфейса: окно не открывалось?")

    # --- сканер модовых предметов ---
    scan = [l for l in mod_lines if "[scan]" in l]
    if any("найдено" in l and "принято" in l for l in scan):
        line = [l for l in scan if "принято" in l][-1]
        notes.append("сканер: " + line.split("[scan] ", 1)[-1])
        # Кейсы 4 и 5 заполняются ТОЛЬКО правилами тира по префиксу: движок знает
        # лишь T0..T3 (ItemClass.ItemTechTypes), и всё модовое без тега T* падало
        # в кейс 3. Нули в T4/T5 означают, что правила тира не сработали.
        m = re.search(r"T1=(\d+)\s+T2=(\d+)\s+T3=(\d+)\s+T4=(\d+)\s+T5=(\d+)", line)
        if m:
            t = [int(x) for x in m.groups()]
            # Курируемые награды тира из CasesModConfig.xml. Если оверхол-модов
            # в сборке нет, сканер физически не найдёт предметов T4/T5 это не
            # ошибка: кейс заполнен курируемым пулом (строки «T4: ... курируемых N»).
            curated = {}
            for tl in scan:
                cm = re.search(r"\[scan\] T(\d):.*?курируемых (\d+)", tl)
                if cm:
                    curated[int(cm.group(1))] = int(cm.group(2))
            if t[3] == 0 or t[4] == 0:
                empty_tiers = [k for k in (4, 5) if t[k - 1] == 0]
                covered = all(curated.get(k, 0) > 0 for k in empty_tiers)
                if covered:
                    notes.append("сканер: T4/T5 без модовых предметов (в сборке нет оверхол-модов); "
                                 "пул закрыт курируемыми наградами: " +
                                 ", ".join("T%d=%d" % (k, curated.get(k, 0)) for k in empty_tiers))
                else:
                    problems.append("сканер: кейсы 4/5 пусты (T4=%d T5=%d): правила тира "
                                    "по префиксу не сработали" % (t[3], t[4]))
            else:
                notes.append("сканер: кейсы 4 и 5 заполнены (T4=%d T5=%d)" % (t[3], t[4]))
    else:
        problems.append("сканер модовых предметов не выполнился ни разу "
                        "(в логе только: %s)" % (scan[-1].split("[scan] ", 1)[-1] if scan else "нет строк"))

    # --- геометрия интерфейса ---
    gui = [l for l in mod_lines if "[gui]" in l]
    if gui:
        g = gui[-1].split("[gui] ", 1)[-1]
        if "ПЕРЕПОЛНЕНИЕ" in g:
            problems.append("геометрия интерфейса: переполнение: " + g)
        else:
            notes.append("геометрия: " + g)
    else:
        problems.append("нет строки проверки геометрии интерфейса")

    # --- открытия и выдачи ---
    opens = [l for l in mod_lines if "[open] тир" in l]
    gives = [l for l in mod_lines if "[give]" in l]
    zom = [l for l in mod_lines if "[zombie]" in l]
    print("открытий: %d, выдач: %d, сообщений зомби-джекпота: %d" % (len(opens), len(gives), len(zom)))

    if opens:
        items = [l.split("-> ", 1)[-1] for l in opens if "-> " in l]
        notes.append("результаты: " + "; ".join(items[:6]) + (" …" if len(items) > 6 else ""))

    # В логе мода «q0» печатается ТОЛЬКО если у предмета есть качество
    # (ItemClass.HasQuality), но оно не проставлено. Предметы без качества
    # (патроны, ресурсы, еда, схемы, моды) помечаются «q-». Поэтому любое «q0»
    # в логе: дефект, а не норма. До 1.1.6 печаталось «q0» в обоих случаях, и
    # проверка ловила ложное срабатывание на modGunMagazineExtenderSchematic.
    q0 = [l for l in gives if re.search(r"q0 ", l)]
    if q0:
        problems.append("выдача без качества (q0) для предметов с качеством: %d шт., напр. %s"
                        % (len(q0), q0[0].split("[give] ", 1)[-1]))
    elif gives:
        notes.append("качество у выданных предметов проставлено (или помечено q- для предметов без качества)")

    # --- зомби-джекпот ---
    if zom:
        unknown = [l for l in zom if "неизвестный класс" in l]
        nospawn = [l for l in zom if "не заспавнен" in l or "не удалось найти точку" in l]
        summary = [l for l in zom if "джекпот: запрошено" in l]

        pairs = []
        for l in summary:
            m = re.search(r"запрошено (\d+), заспавнено (\d+)", l)
            if m:
                pairs.append((int(m.group(1)), int(m.group(2))))
        short = [p for p in pairs if p[0] != p[1]]

        # Сигнатура дефекта 1.1.6: спавн ВСЕГДА полный, но при этом есть строки
        # «не заспавнен». Так бывает только если признак успеха кодировался знаком
        # id, а id = EntityClass.FromString(name) = name.GetHashCode() и бывает
        # отрицательным. В сессии 1.1.6: 23 вызова, во всех «заспавнено ==
        # запрошено», при этом 33 ложных «не заспавнен».
        sentinel = bool(nospawn) and bool(pairs) and not short

        if unknown:
            problems.append("зомби: %d сообщений «неизвестный класс»: в пуле кейса есть имена, "
                            "которых нет в EntityClass.list" % len(unknown))
        if nospawn:
            if sentinel and log_ver and cur_ver and log_ver != cur_ver:
                notes.append("зомби: %d строк «не заспавнен»: дефект версии %s (признак успеха "
                             "кодировался знаком id, а хеш имени бывает отрицательным); "
                             "в %s исправлено, нужен свежий запуск"
                             % (len(nospawn), log_ver, cur_ver))
            elif sentinel:
                problems.append("зомби: спавн всегда полный, но есть %d строк «не заспавнен»: "
                                "признак успеха кодируется знаком id, а он бывает отрицательным"
                                % len(nospawn))
            else:
                problems.append("зомби: %d сообщений о неудачном спавне" % len(nospawn))
        if short:
            problems.append("зомби: заспавнено меньше, чем запрошено: %s" % short[:3])
        if pairs:
            notes.append("зомби: вызовов %d, запрошено %d, максимум за вызов %d%s"
                         % (len(pairs), sum(p[0] for p in pairs), max(p[0] for p in pairs),
                            " (удвоение 1.1.7: 2/4/4/6/6)" if max(p[0] for p in pairs) >= 6 else ""))
        fell = [l for l in zom if "на высоте игрока:" in l]
        if fell:
            notes.append("зомби: запасной спавн на высоте игрока: " +
                         fell[-1].split("(", 1)[-1].rstrip(")"))
        if not unknown and not nospawn and not short:
            notes.append("зомби-джекпот: спавн без замечаний")
            for l in zom[-2:]:
                notes.append("зомби: " + l.split("[zombie] ", 1)[-1])

    # --- бродячая орда (награда EPIC-кейса, 1.1.7) ---
    horde = [l for l in mod_lines if "[horde]" in l]
    if horde:
        started = [l for l in horde if "орда запущена" in l]
        broken = [l for l in horde if "ошибка" in l or "нет " in l]
        if started:
            notes.append("бродячая орда: запускалась %d раз (награда EPIC-кейса)" % len(started))
        elif broken:
            problems.append("бродячая орда не запустилась: " + broken[-1].split("[horde] ", 1)[-1])
        else:
            notes.append("бродячая орда: " + horde[-1].split("[horde] ", 1)[-1])
    else:
        notes.append("бродячая орда: в этой сессии не выпадала (это норма: шанс около 3%)")

    # --- прочие варнинги мода ---
    other = [l for l in mod_lines if " WRN " in l]
    if other:
        problems.append("мод писал предупреждения: %d шт., напр. %s"
                        % (len(other), other[0].split("CasesMod] ", 1)[-1][:90]))

    print("-" * 70)
    for m in notes:
        print("  [OK]   " + m)
    for m in problems:
        print("  [FAIL] " + m)
    print("-" * 70)
    print("замечаний: %d" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
