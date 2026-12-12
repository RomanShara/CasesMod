# -*- coding: utf-8 -*-
"""Упаковка релиза для Nexus: nexus\\CasesMod-<версия>\\ + nexus\\CasesMod-<версия>.zip.

До 1.1.11 zip собирался руками, и «контрольная распаковка» делалась вручную: отсюда
оставшийся на диске каталог nexus\\tmp44ubk1va (аудит 12.10.2026). Здесь всё
воспроизводимо и проверяется до записи zip:

  1. версия берётся из src\\CasesMod\\CasesMod.csproj и сверяется с ModInfo.xml;
  2. каталог релиза синхронизируется зеркально (устаревшие файлы удаляются);
  3. состав и md5 каждого файла сверяются с эталоном mod\\ и с развёрнутой папкой игры;
  4. zip собирается из каталога релиза, затем распаковывается в память и сверяется
     побайтово (тот самый «контрольный распаков», только автоматический).

Запуск: python scripts/pack_nexus_release.py
Код возврата: 0: архив готов и проверен, 1: есть проблемы.

Хранение истории релизов (решение автора, 12.10.2026): в nexus держим только zip-архивы
версий, а распакованная папка нужна только для текущего релиза: она и есть цель проверки.
Старые папки удалять можно смело: любой выпуск восстанавливается из своего zip.
"""
import hashlib
import os
import re
import shutil
import sys
import zipfile

ROOT = r"D:\AI_Work\CasesMod"
MOD_DIR = os.path.join(ROOT, "mod", "Zzzzzzzzzzzzzzzz_CasesMod")   # эталон (то же, что задеплоено)
NEXUS = os.path.join(ROOT, "nexus")
CSPROJ = os.path.join(ROOT, "src", "CasesMod-2.0", "CasesMod.csproj")
GAME_MOD = r"E:\7 Days To Die\Mods\Zzzzzzzzzzzzzzzz_CasesMod"
ROOT_IN_ZIP = "Zzzzzzzzzzzzzzzz_CasesMod"

problems = []


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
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


def console(raw):
    """Вывод dotnet/консоли: UTF-8 пробуем первым строго, затем cp1251/cp866."""
    for enc in ("utf-8", "cp1251", "cp866"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


# ------------------------------------------------------------------ 1. версия
csproj = open(CSPROJ, encoding="utf-8").read()
m = re.search(r"<Version>([^<]*)</Version>", csproj)
version = m.group(1) if m else None
modinfo = open(os.path.join(MOD_DIR, "ModInfo.xml"), encoding="utf-8").read()
m2 = re.search(r'<Version value="([^"]*)"', modinfo)
if not version or not m2 or version != m2.group(1):
    print("ПРОБЛЕМА: версия csproj (%s) и ModInfo (%s) не совпадают" %
          (version, m2.group(1) if m2 else "?"))
    sys.exit(1)
print("версия: %s" % version)

release_dir = os.path.join(NEXUS, "CasesMod-%s" % version)
zip_path = os.path.join(NEXUS, "CasesMod-%s.zip" % version)
payload_dir = os.path.join(release_dir, ROOT_IN_ZIP)

# -------------------------------------------------- 2. зеркало каталога релиза
os.makedirs(payload_dir, exist_ok=True)
os.makedirs(NEXUS, exist_ok=True)
src, dst = tree(MOD_DIR), tree(payload_dir)
removed, copied, kept = [], [], 0
for rel in sorted(dst):
    if rel not in src:
        os.remove(dst[rel])
        removed.append(rel)
for rel, p in sorted(src.items()):
    target = os.path.join(payload_dir, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.exists(target) and md5(target) == md5(p):
        kept += 1
        continue
    shutil.copy2(p, target)
    copied.append(rel)
print("каталог релиза: %s" % release_dir)
print("   скопировано %d, актуальных %d, удалено устаревших %d" % (len(copied), kept, len(removed)))
if removed:
    print("   удалено:", ", ".join(removed))

# ------------------------------------------------- 3. сверка со эталоном и игрой
s, r = tree(MOD_DIR), tree(payload_dir)
if set(s) != set(r):
    problems.append("каталог релиза расходится с mod\\: только в mod %s; только в релизе %s"
                    % (sorted(set(s) - set(r)), sorted(set(r) - set(s))))
diff = [k for k in sorted(set(s) & set(r)) if md5(s[k]) != md5(r[k])]
if diff:
    problems.append("файлы релиза отличаются от mod\\: " + ", ".join(diff))

game_checked = os.path.isdir(GAME_MOD)
if game_checked:
    g = tree(GAME_MOD)
    if set(g) != set(s):
        problems.append("развёрнутая папка игры расходится с mod\\: релиз собран не из того, "
                        "что задеплоено (сначала deploy_mod.py)")
    gdiff = [k for k in sorted(set(g) & set(s)) if md5(g[k]) != md5(s[k])]
    if gdiff:
        problems.append("в игре другие файлы, чем в релизе (сначала deploy_mod.py): "
                        + ", ".join(gdiff))
else:
    print("ВНИМАНИЕ: папки игры нет (%s): сверка с развёрнутой копией пропущена" % GAME_MOD)

# ------------------------------------------------------------------- 4. zip
if os.path.exists(zip_path):
    os.remove(zip_path)
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for rel in sorted(r):
        z.write(r[rel], ROOT_IN_ZIP + "/" + rel)

zipped = 0
with zipfile.ZipFile(zip_path) as z:
    names = [i.filename for i in z.infolist() if not i.is_dir()]
    if len(names) != len(r):
        problems.append("в zip %d файлов, в каталоге %d" % (len(names), len(r)))
    for name in names:
        rel = name[len(ROOT_IN_ZIP) + 1:]
        if rel not in r:
            problems.append("в zip лишний файл: " + name)
            continue
        if hashlib.md5(z.read(name)).hexdigest() != md5(r[rel]):
            problems.append("в zip содержимое отличается: " + name)
            continue
        zipped += 1
    names_set = {n[len(ROOT_IN_ZIP) + 1:] for n in names}
    missed = sorted(set(r) - names_set)
    if missed:
        problems.append("в zip нет файлов: " + ", ".join(missed))

print("zip: %s" % zip_path)
print("   файлов %d, распаковано и сверено %d, размер %d Б, md5 %s"
      % (len(r), zipped, os.path.getsize(zip_path), md5(zip_path)))

print("\n" + "=" * 72)
if problems:
    for p in problems:
        print("ПРОБЛЕМА:", p)
    print("ИТОГ: архив не готов: %d проблем" % len(problems))
    sys.exit(1)
print("ИТОГ: архив готов и совпадает с mod-папкой" +
      (" и развёрнутой копией" if game_checked else " (сверка с папкой игры пропущена: её нет)"))
