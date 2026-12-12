# -*- coding: utf-8 -*-
"""Развёртывание CASE ROULETTE: сборка -> mod\\CasesMod -> Mods\\CasesMod.

Зачем отдельный скрипт: обычный `cp -r` НЕ удаляет устаревшие файлы, из-за чего
в целевой папке один раз уже остались мёртвые frame.png/glow.png. Здесь каталог
синхронизируется зеркально (лишние файлы удаляются), а результат проверяется:
совпадение состава и md5.

Запуск: python scripts/deploy_mod.py [--no-build]
"""
import hashlib
import os
import shutil
import subprocess
import sys

ROOT = r"D:\AI_Work\CasesMod"
SRC_DIR = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod")          # эталон в репозитории
BUILT = os.path.join(ROOT, "src", "CasesMod-2.0", "bin", "Debug", "net48", "CasesMod.dll")
GAME_MOD = r"E:\7 Days To Die\Mods\Zzzzzzzzzzzzzzzz_CasesMod"
CSPROJ = os.path.join(ROOT, "src", "CasesMod-2.0", "CasesMod.csproj")

problems = []


def decode_console(raw):
    """dotnet пишет в поток кодировкой КОНСОЛИ (на русской Windows: cp1251),
    а не UTF-8. Раньше вывод читался через text=True, то есть локальной кодировкой
    Python: в UTF-8-режиме строка «Ошибок: 0» превращалась в мусор, проверка её не
    находила и УСПЕШНАЯ сборка объявлялась проваленной (найдено 12.10.2026 при
    выпуске 1.1.11: «ПРОБЛЕМА: сборка не прошла (код 0)»).
    """
    # UTF-8 пробуем ПЕРВЫМ и строго: на байтах cp1251 он с кириллицей падает,
    # а cp1251 «расшифровывает» что угодно и даёт модзибейк. dotnet в разных
    # запусках отдаёт то UTF-8, то cp1251: проверены оба случая.
    for enc in ("utf-8", "cp1251", "cp866"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def tree(base):
    out = {}
    for dp, _dn, fn in os.walk(base):
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, base).replace("\\", "/")] = p
    return out


# ---------------------------------------------------------------- 1. сборка
if "--no-build" not in sys.argv:
    print("сборка:", os.path.basename(CSPROJ))
    r = subprocess.run(["dotnet", "build", CSPROJ, "-c", "Debug", "-v", "q", "--nologo"],
                       capture_output=True, cwd=ROOT)
    out = decode_console((r.stdout or b"") + (r.stderr or b""))
    tail = [ln for ln in out.splitlines() if ln.strip()][-4:]
    for ln in tail:
        print("   ", ln.strip())
    # Код возврата: главный признак. Отсутствие сводки: повод посмотреть глазами,
    # но НЕ провал: формулировки dotnet меняются от версии к версии.
    if r.returncode != 0:
        problems.append("сборка не прошла (код %d)" % r.returncode)
    elif "Ошибок: 0" not in out:
        print("   ВНИМАНИЕ: в выводе сборки нет сводки «Ошибок: 0»: проверь вывод выше")

if not os.path.exists(BUILT):
    problems.append("нет собранной DLL: " + BUILT)
    print("\n".join(problems))
    sys.exit(1)

# ---------------------------------------------------------------- 2. DLL в mod\
dst_dll = os.path.join(SRC_DIR, "CasesMod.dll")
old = md5(dst_dll) if os.path.exists(dst_dll) else "-"
shutil.copy2(BUILT, dst_dll)
new = md5(dst_dll)
print("DLL: %s (%d Б)" % (new, os.path.getsize(dst_dll)))
print("     было %s -> стало %s%s" % (old, new, "" if old != new else "  (без изменений)"))

# ---------------------------------------------------------------- 3. зеркало в игру
if not os.path.isdir(GAME_MOD):
    os.makedirs(GAME_MOD, exist_ok=True)
    print("created game folder: " + GAME_MOD)
if os.path.isdir(GAME_MOD):
    src = tree(SRC_DIR)
    dst = tree(GAME_MOD)
    removed, copied = [], []
    for rel in sorted(dst):
        if rel not in src:
            os.remove(dst[rel])
            removed.append(rel)
    for rel, p in sorted(src.items()):
        target = os.path.join(GAME_MOD, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        need = (not os.path.exists(target)) or md5(target) != md5(p)
        if need:
            shutil.copy2(p, target)
            copied.append(rel)
    print("game Mods: скопировано %d, удалено устаревших %d" % (len(copied), len(removed)))
    if removed:
        print("   удалено:", ", ".join(removed))

    # ------------------------------------------------------------ 4. проверка
    s2, d2 = tree(SRC_DIR), tree(GAME_MOD)
    if set(s2) != set(d2):
        problems.append("состав папок расходится: только в mod\\ %s; только в игре %s"
                        % (sorted(set(s2) - set(d2)), sorted(set(d2) - set(s2))))
    diff = [r for r in sorted(set(s2) & set(d2)) if md5(s2[r]) != md5(d2[r])]
    if diff:
        problems.append("файлы различаются по содержимому: " + ", ".join(diff))
    print("файлов в mod-папке: %d | в Mods-папке: %d" % (len(s2), len(d2)))

    tex = [r for r in s2 if r.startswith("Textures/")]
    dll = [r for r in s2 if r.endswith(".dll")]
    cfg = [r for r in s2 if r.startswith("Config/")]
    icn = [r for r in s2 if r.startswith("UIAtlases/ItemIconAtlas/")]
    print("   DLL: %s | конфигов: %d | текстур: %d | иконок в атласе: %d"
          % (", ".join(dll), len(cfg), len(tex), len(icn)))
    if len(icn) != 10:
        problems.append("в атласе иконок %d файлов вместо 10 (5 жетонов + 5 кейсов)" % len(icn))
    # GearsAPI.dll лежит рядом намеренно: CaseGearsIntegration грузит её как
    # компоновочную зависимость, Private=true в csproj. Лишние DLL по-прежнему ошибка.
    if "CasesMod.dll" not in dll or set(dll) - {"CasesMod.dll", "GearsAPI.dll"}:
        problems.append("в корне мода должна быть ровно одна DLL")
    if not os.path.exists(os.path.join(GAME_MOD, "ModInfo.xml")):
        problems.append("нет ModInfo.xml в папке игры")

print("\n" + "=" * 72)
if problems:
    for p in problems:
        print("ПРОБЛЕМА:", p)
    print("ИТОГ: развёртывание неполное: %d проблем" % len(problems))
    sys.exit(1)
print("ИТОГ: мод развёрнут, состав и содержимое папок совпадают")
