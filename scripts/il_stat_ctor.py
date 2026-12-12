# -*- coding: utf-8 -*-
"""Разбор ItemValue/Stat::.ctor и структуры Stat (isBoosted/value/_added)."""
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

def show(pat, title, before=0, after=4000):
    print('\n' + '=' * 78)
    print(title, '::', pat)
    for m in list(re.finditer(pat, IL))[:4]:
        i = m.start()
        s = IL.rfind('.method', 0, i)
        e = IL.find('// end of method', i)
        if s < 0 or e < 0:
            print(IL[max(0, i - before):i + after])
            continue
        print('--- method at', i, '---')
        for ln in IL[s:e].splitlines():
            t = ln.strip()
            if t.startswith('IL_') or t.startswith('.method') or t.startswith('//'):
                print('   ', t[:190])

show(r'ItemValue/Stat::\.ctor', 'Stat::.ctor')
show(r'instance void ItemValue::ClearStats', 'ClearStats')
show(r'ItemValue::get_Stats\b', 'get_Stats (все варианты)')
show(r'ItemValue::set_Stats\b', 'set_Stats (все варианты)')
show(r'ItemValue::InitStats\b', 'InitStats (ItemValue)')
show(r'ItemValue::AddStat\b', 'AddStat')
show(r'ItemValue::RemoveStat\b', 'RemoveStat')
show(r'ItemValue/Stat::ToString', 'Stat::ToString')

# структура Stat целиком: найдём объявление nested struct
print('\n' + '=' * 78)
print('ПОИСК объявления struct Stat / fields')
for pat in [r'isBoosted', r'_added', r"'value'", r'valuetype PassiveEffects']:
    ms = list(re.finditer(pat, IL))
    print('  %-24s -> %d вхождений' % (pat, len(ms)))
    for m in ms[:2]:
        i = m.start()
        print('     ...', IL[max(0, i - 160):i + 90].replace('\n', ' | ')[-240:])

# найдём .field isBoosted
print('\n--- .field объявления ---')
for m in re.finditer(r'\.field[^\n]*isBoosted[^\n]*', IL):
    print('   ', m.group(0)[:170])
for m in list(re.finditer(r'\.field[^\n]*_added[^\n]*', IL))[:5]:
    print('   ', m.group(0)[:170])
