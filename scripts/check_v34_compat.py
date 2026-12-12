# -*- coding: utf-8 -*-
"""Проверка совместимости CasesMod / OveBar с 7 Days To Die V 3.4.0 (b9).

Проверяется три уровня, на которых обновление игры обычно ломает моды:
  1. XPath-цели XML-патчей (loot/items/recipes/traders/XUi) против ванили V3.4.
  2. Все ссылки из CLI-метаданных DLL на Assembly-CSharp (типы, методы, поля).
  3. Цели Harmony-патчей, заданные строками в исходниках CasesMod.
Плюс сводка по Player.log: версия игры, ERR/EXC, ошибки с тегами модов.

Запуск: python scripts\\check_v34_compat.py
Зависимость: dnfile (установлен в D:\\AI_Work\\_pylibs, без записи на C:).
"""
import collections
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, r"D:\AI_Work\_pylibs")
import dnfile  # noqa: E402

GAME = pathlib.Path(r"E:\7 Days To Die")
ASM = GAME / "7DaysToDie_Data" / "Managed" / "Assembly-CSharp.dll"
VAN = GAME / "Data" / "Config"
MOD = pathlib.Path(r"D:\AI_Work\CasesMod\mod\Zzzzzzzzzzzzzzzz_CasesMod")
SRC = pathlib.Path(r"D:\AI_Work\CasesMod\src\CasesMod")
OVEBAR = GAME / "Mods" / "zzzzzzzzzzzz_OveBar"
LOG = pathlib.Path.home() / "AppData" / "LocalLow" / "The Fun Pimps" / "7 Days To Die" / "Player.log"

problems = []


def S(x):
    return str(x) if x is not None else ""


def cuint(b, i):
    """Сжатое беззнаковое целое ECMA-335."""
    if i >= len(b):
        return 0, i
    x = b[i]
    if x < 0x80:
        return x, i + 1
    if x < 0xC0 and i + 1 < len(b):
        return ((x & 0x3F) << 8) | b[i + 1], i + 2
    if i + 3 < len(b):
        return ((x & 0x1F) << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3], i + 4
    return 0, i + 1


def param_count(sig):
    """Число параметров MemberRef/MethodDef: None для поля."""
    b = bytes(sig or b"")
    if not b or b[0] == 0x06:
        return None
    i = 1
    if b[0] & 0x10:                       # GENERIC: сначала число generic-аргументов
        _, i = cuint(b, i)
    n, _ = cuint(b, i)
    return n


# ---------------------------------------------------------------- игровая сборка
print("Игровая сборка:", ASM)
g = dnfile.dnPE(str(ASM))
td = g.net.mdtables.TypeDef.rows
by_index = {i: r for i, r in enumerate(td, 1)}
nested = {}
for r in g.net.mdtables.NestedClass.rows:
    nested[r.NestedClass.row_index] = r.EnclosingClass.row_index
_memo = {}


def type_full(i):
    if i in _memo:
        return _memo[i]
    if i not in by_index:
        return "<?%d>" % i
    r = by_index[i]
    if i in nested and nested[i] in by_index:
        name = type_full(nested[i]) + "/" + S(r.TypeName)
    else:
        ns = S(r.TypeNamespace)
        name = (ns + "." if ns else "") + S(r.TypeName)
    _memo[i] = name
    return name


types = {}
bases = {}
for i, r in enumerate(td, 1):
    fn = type_full(i)
    methods, fields = set(), set()
    for mi in r.MethodList:
        try:
            row = mi.row
            if row:
                methods.add((S(row.Name), param_count(row.Signature.value)))
        except Exception:
            pass
    for fi in r.FieldList:
        try:
            row = fi.row
            if row:
                fields.add(S(row.Name))
        except Exception:
            pass
    types[fn] = (methods, fields)
    try:
        ex = r.Extends
        if ex is not None and ex.table is not None and ex.table.name == "TypeDef":
            if ex.row_index in by_index:
                bases[fn] = type_full(ex.row_index)
    except Exception:
        pass
print("  типов: %d, методов: %d, вложенных: %d" %
      (len(types), sum(len(v[0]) for v in types.values()), len(nested)))


def chain(fn):
    seen, cur = set(), fn
    while cur and cur not in seen and len(seen) < 12:
        seen.add(cur)
        yield cur
        cur = bases.get(cur)


def find_member(fn, name, pc):
    for cur in chain(fn):
        t = types.get(cur)
        if not t:
            continue
        if pc is None:
            if name in t[1]:
                return "OK"
        else:
            if (name, pc) in t[0]:
                return "OK"
            if any(n == name for n, _ in t[0]):
                return "MISMATCH"
    return "MISSING"


def has_method(fn, name):
    return any(any(n == name for n, _ in types[c][0]) for c in chain(fn) if c in types)


# ---------------------------------------------------------------- DLL модов
def tr_scope(tr):
    s = tr.ResolutionScope
    if s is None or s.table is None:
        return None
    if s.table.name == "AssemblyRef":
        return S(s.row.Name) if s.row else None
    if s.table.name == "TypeRef":
        return tr_scope(s.row)
    return None


def tr_full(tr):
    s = tr.ResolutionScope
    if s is not None and s.table is not None and s.table.name == "TypeRef":
        return tr_full(s.row) + "/" + S(tr.TypeName)
    ns = S(tr.TypeNamespace)
    return (ns + "." if ns else "") + S(tr.TypeName)


def typespec_ref(q, row, trs):
    """Достаёт TypeRef из TypeSpec (GENERICINST CLASS/VALUETYPE <token>)."""
    sig = bytes(row.Signature.value or b"")
    if not sig:
        return None
    i = 0
    if sig[0] == 0x15:                     # GENERICINST
        i = 2                              # пропустить 0x11/0x12
    elif sig[0] in (0x1D, 0x0F, 0x10):     # SZARRAY / PTR / BYREF
        i = 1
        if sig[:2] == b"\x15\x12":
            i = 2
    else:
        return None
    tok, _ = cuint(sig, i)
    tag, idx = tok & 3, tok >> 2
    if tag == 1 and 1 <= idx <= len(trs):
        return trs[idx - 1]
    return None


def check_dll(path, label):
    q = dnfile.dnPE(str(path))
    trs = q.net.mdtables.TypeRef.rows
    game_types = {tr_full(tr) for tr in trs if tr_scope(tr) == "Assembly-CSharp"}
    missing_types = sorted(t for t in game_types if t not in types)
    checked, missing, mismatch, skipped = 0, [], [], 0
    for mr in q.net.mdtables.MemberRef.rows:
        c = mr.Class
        tr = None
        if c.table is not None and c.table.name == "TypeRef":
            tr = c.row
        elif c.table is not None and c.table.name == "TypeSpec":
            tr = typespec_ref(q, c.row, trs)
            if tr is None:
                skipped += 1
                continue
        if tr is None or tr_scope(tr) != "Assembly-CSharp":
            continue
        fn = tr_full(tr)
        name = S(mr.Name)
        pc = param_count(mr.Signature.value)
        checked += 1
        res = find_member(fn, name, pc)
        if res == "MISSING":
            missing.append("%s::%s(%s)" % (fn, name, "поле" if pc is None else pc))
        elif res == "MISMATCH":
            mismatch.append("%s::%s(%s)" % (fn, name, "поле" if pc is None else pc))
    print("\n%s: %s" % (label, path.name))
    print("  типов игры в ссылках: %d, проверено членов: %d, пропущено TypeSpec: %d" %
          (len(game_types), checked, skipped))
    print("  отсутствующие типы: %d %s" % (len(missing_types), missing_types[:8]))
    print("  отсутствующие члены: %d %s" % (len(missing), missing[:12]))
    print("  изменившиеся сигнатуры: %d %s" % (len(mismatch), mismatch[:12]))
    if missing_types or missing or mismatch:
        problems.append("%s: несовместимость с Assembly-CSharp" % label)
    return checked


check_dll(MOD / "CasesMod.dll", "CasesMod")
check_dll(OVEBAR / "OveBar.dll", "OveBar")

# ---------------------------------------------------------------- Harmony-патчи
pat = re.compile(r'\[HarmonyPatch\(typeof\((\w+)\)\s*,\s*"(\w+)"\)\]')
targets = []
for f in SRC.glob("*.cs"):
    targets += [(f.name, c, m) for c, m in pat.findall(f.read_text(encoding="utf-8", errors="replace"))]
print("\nHarmony-патчи в исходниках: %d" % len(targets))
for f, cls, meth in targets:
    found = [fn for fn in types if fn == cls or fn.split(".")[-1].split("/")[-1] == cls]
    ok = any(has_method(fn, meth) for fn in found)
    print("  %-34s %s.%s -> %s" % (f, cls, meth, "OK" if ok else "НЕ НАЙДЕН"))
    if not ok:
        problems.append("Harmony-цель %s.%s не найдена" % (cls, meth))

# ---------------------------------------------------------------- XML-патчи
cfg = MOD / "Config"
loot = ET.parse(VAN / "loot.xml").getroot()
groups = {e.get("name") for e in loot.iter("lootgroup")}
conts = {e.get("name") for e in loot.iter("lootcontainer")}
xpaths = [e.get("xpath") for f in cfg.glob("*.xml")
          for e in ET.parse(f).getroot().iter() if e.get("xpath")]
loot_refs = [(k, n) for xp in xpaths for k, n in
             re.findall(r"(lootgroup|lootcontainer)\[@name='([^']+)'\]", xp or "")]
loot_missing = sorted({(k, n) for k, n in loot_refs
                       if n not in (groups if k == "lootgroup" else conts)})
print("\nXML-патчи CasesMod: %d xpath, целей лута %d (%d уникальных), битых целей: %d %s" %
      (len(xpaths), len(loot_refs), len(set(loot_refs)), len(loot_missing), loot_missing[:10]))

items = ET.parse(VAN / "items.xml").getroot()
vanilla_items = {e.get("name") for e in items.iter("item")}
mod_items = {e.get("name") for e in ET.parse(cfg / "items.xml").getroot().iter("item")}
ing = {e.get("name") for e in ET.parse(cfg / "recipes.xml").getroot().iter("ingredient")}
ing_missing = sorted(x for x in ing if x not in vanilla_items and x not in mod_items)
print("  ингредиенты крафта: %d, отсутствуют в V3.4: %d %s" %
      (len(ing), len(ing_missing), ing_missing))
tr = ET.parse(VAN / "traders.xml").getroot()
tg = {e.get("name") for e in tr.iter("trader_item_group")}
tr_missing = sorted({n for xp in xpaths for n in
                     re.findall(r"trader_item_group\[@name='([^']+)'\]", xp or "") if n not in tg})
print("  группы торговцев: битых целей: %d %s" % (len(tr_missing), tr_missing))
if loot_missing or ing_missing or tr_missing:
    problems.append("CasesMod: битые XPath-цели XML-патчей")

# XUi-патч OveBar
wr = ET.parse(VAN / "XUi_InGame" / "windows.xml").getroot()
wins = [w for w in wr.iter("window") if w.get("name") == "windowSkillList"]
grids = [g for w in wins for g in w.iter("grid") if g.get("name") == "categories"]
hdrs = [h for w in wins for h in w.iter("rect") if h.get("name") == "categoryHeader"]
rect1 = [h for h in hdrs if len([c for c in list(h) if c.tag == "rect"]) >= 1]
print("XUi-патч OveBar: windowSkillList=%d, grid categories=%d, categoryHeader=%d, rect[1]=%d" %
      (len(wins), len(grids), len(hdrs), len(rect1)))
if not (wins and grids and hdrs and rect1):
    problems.append("OveBar: XPath-цели XUi-патча изменились в V3.4")

# ---------------------------------------------------------------- лог
print("\nЛог игры: %s" % LOG)
if LOG.exists():
    lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()
    ver = next((l.strip() for l in lines if " INF Version:" in l), "не найдена")
    errs = [l for l in lines if " ERR " in l]
    excs = [l for l in lines if " EXC " in l or "NullReferenceException" in l]
    mod_err = [l for l in errs + excs if any(t in l for t in ("[CasesMod]", "[OveBar]", "[Harmony]", "[MODS]"))]
    print("  %s" % ver)
    print("  ERR: %d, EXC/NullReference: %d, из них по модам: %d" %
          (len(errs), len(excs), len(mod_err)))
    for l in errs[:3]:
        print("    " + l[:160])
    if mod_err:
        problems.append("В логе есть ошибки с тегами модов")
else:
    print("  лог не найден")

print("\nИТОГ: %s" % ("СОВМЕСТИМО: обновление модов не требуется" if not problems
                      else "ЕСТЬ ПРОБЛЕМЫ: " + "; ".join(problems)))
sys.exit(0 if not problems else 1)
