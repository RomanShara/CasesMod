# -*- coding: utf-8 -*-
"""Глубокий разбор Magnitude Stats по IL Assembly-CSharp (V3.3).
Печатает: тело AddGSStats, HasAnyBoostedStats, get_Stats/set_Stats,
структуру ItemValue/Stat, IsBoosted, и все места вызова AddGSStats в ванили.
"""
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')
print('IL lines:', IL.count('\n'))


def method_body(sig):
    """Возвращает (owner, body) для метода по подстроке сигнатуры."""
    i = IL.find(sig)
    if i < 0:
        return None, None
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    # владелец: назад к .class, пропуская nested
    pos = s
    owner = None
    while True:
        c = IL.rfind('.class ', 0, pos)
        if c < 0:
            break
        header = IL[c:c + 220].split('{')[0]
        if 'nested' not in header:
            owner = IL[c:c + 160].replace('\n', ' ').strip()
            break
        pos = c - 1
    return owner, IL[s:e]


def show(sig, title, only_ops=True):
    print('\n' + '=' * 78)
    print(title, '::', sig)
    owner, body = method_body(sig)
    if body is None:
        print('  НЕ НАЙДЕНО')
        return None
    print('  owner:', owner)
    lines = body.splitlines()
    print('  всего строк:', len(lines))
    for ln in lines:
        t = ln.strip()
        if t.startswith('IL_'):
            if not only_ops or any(k in t for k in (
                    'ldstr', 'call', 'callvirt', 'ldc.i4', 'ldc.r4', 'ldc.r8',
                    'switch', 'newarr', 'stelem', 'ldelem', 'ldfld', 'stfld',
                    'bne', 'beq', 'blt', 'bgt', 'ble', 'bge', 'ret', 'ceq',
                    'clt', 'cgt', 'conv', 'ldnull', 'ldarg', 'starg', 'newobj',
                    'box', 'unbox', 'ldlen', 'add', 'sub', 'mul', 'div', 'rem',
                    'and', 'or', 'xor', 'shl', 'shr', 'dup', 'pop', 'nop', 'br',
                    'ldloca', 'stloc', 'ldloc')):
                print('   ', t[:170])
    return body


# 1) AddGSStats
show('instance void AddGSStats (', '1. AddGSStats')
show('void AddGSStats (', '1b. AddGSStats (любая форма)')

# 2) HasAnyBoostedStats
show('HasAnyBoostedStats', '2. HasAnyBoostedStats')

# 3) get_Stats / set_Stats
show('instance valuetype ItemValue/Stat[] get_Stats', '3. get_Stats')
show('instance void set_Stats', '3b. set_Stats')

# 4) IsBoosted
show('IsBoosted', '4. IsBoosted')

# 5) структура Stat
print('\n' + '=' * 78)
print('5. Структура ItemValue/Stat')
m = re.search(r'\.class[^\n]*nested[^\n]*ItemValue/Stat', IL)
if m:
    s = IL.rfind('.class', 0, m.end())
    e = IL.find('} // end of class', m.end())
    print(IL[s:e + 25][:3000])
else:
    # запасной путь
    i = IL.find('ItemValue/Stat')
    print(IL[max(0, i - 2000):i + 2000][:3000])

# 6) все вызовы AddGSStats
print('\n' + '=' * 78)
print('6. Где вызывается AddGSStats')
calls = [m.start() for m in re.finditer(r'AddGSStats', IL)]
print('  всего упоминаний:', len(calls))
for c in calls:
    s = IL.rfind('.method', 0, c)
    e = IL.find('// end of method', c)
    hdr = IL[s:s + 200].replace('\n', ' ').strip()
    print('   -', hdr[:170])

# 7) get_ItemName / Supported-логика: какие префиксы ваниль считает "gun/melee/armor"
print('\n' + '=' * 78)
print('7. Проверки префиксов имён предметов в ванили')
for pat in ['StartsWith', 'IsGun', 'IsMelee', 'HasQuality', 'get_Quality']:
    cnt = len(re.findall(pat, IL))
    print('   %-14s упоминаний: %d' % (pat, cnt))
