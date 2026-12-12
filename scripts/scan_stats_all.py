# -*- coding: utf-8 -*-
"""Скан ВСЕХ конфигов игры и модов на блоки <stats> (Magnitude Stats).
Печатает: сколько предметов, их имена по категориям, есть ли броня и item-моды.
"""
import pathlib, re, collections

GAME = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die')
paths = []
paths += list((GAME / 'Data/Config').glob('*.xml'))
for d in (GAME / 'Mods').iterdir():
    if d.is_dir():
        paths += list((d / 'Config').glob('*.xml'))

found = {}          # item -> count of <stat>
where = {}          # item -> файл
for p in paths:
    try:
        txt = p.read_text(encoding='utf-8', errors='replace')
    except Exception:
        continue
    if '<stats>' not in txt:
        continue
    for m in re.finditer(r'<item\s+name="([^"]+)"\s*>', txt):
        name = m.group(1)
        end = txt.find('</item>', m.end())
        if end < 0:
            continue
        block = txt[m.end():end]
        sm = re.search(r'<stats>(.*?)</stats>', block, re.S)
        if not sm:
            continue
        n = len(re.findall(r'<stat\s+name=', sm.group(1)))
        found[name] = found.get(name, 0) + n
        where.setdefault(name, []).append(p.name)

print('файлов со <stats>:')
for p in paths:
    try:
        if '<stats>' in p.read_text(encoding='utf-8', errors='replace'):
            print('   ', p)
    except Exception:
        pass

print('\nвсего предметов со <stats>:', len(found))

def bucket(n):
    if n.startswith('armor'): return 'ARMOR'
    if n.startswith('mod'): return 'MOD'
    if n.startswith('gun'): return 'gun'
    if n.startswith('meleeWpn'): return 'meleeWpn'
    if n.startswith('meleeTool'): return 'meleeTool'
    if n.startswith('ns'): return 'ns* (NG)'
    return 'прочее'

b = collections.defaultdict(list)
for n in found:
    b[bucket(n)].append(n)

for k in sorted(b):
    print('\n--- %s (%d) ---' % (k, len(b[k])))
    print('   ', ', '.join(sorted(b[k])))

print('\n=== ПРОВЕРКА: броня ===')
for pat in ['armor', 'Armor']:
    hits = sorted(n for n in found if pat in n)
    print('  имена с "%s": %s' % (pat, hits or 'НЕТ'))

print('\n=== ПРОВЕРКА: item-моды (modGun*/modArmor*) ===')
print('  в found:', sorted(n for n in found if n.startswith('mod')) or 'НЕТ')
