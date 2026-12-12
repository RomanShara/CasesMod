# -*- coding: utf-8 -*-
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

print('=== ldstr "gameStage" / "chance" / "min"/"max" рядом ===')
for m in list(re.finditer(r'ldstr\s+"(gameStage|chance|magnitude|Magnitude|Stats|stat)"', IL))[:40]:
    i = m.start()
    ln = IL.count('\n', 0, i) + 1
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    hdr = IL[s:s + 260].replace('\n', ' ').strip()
    print('  line %-9d %-28s  %s' % (ln, m.group(0), hdr[:130]))

print('\n=== методы с GSStat в сигнатуре ===')
for m in list(re.finditer(r'[^\n]*GSStat[^\n]*\([^\n]*', IL))[:40]:
    t = m.group(0).strip()
    if t.startswith('instance') or t.startswith('static') or t.startswith('void') or '.method' in t:
        print('   ', t[:180])

print('\n=== парсинг статов: ParseStats / ReadStats / LoadStats ===')
for pat in ['ParseStats', 'ReadStats', 'LoadStats', 'ParseGS', 'AddGSStat', 'set_Stats', 'Stats =']:
    c = len(re.findall(pat, IL))
    print('   %-14s -> %d' % (pat, c))
