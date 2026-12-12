# -*- coding: utf-8 -*-
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

print('=== упоминания FindGSStat ===')
for m in list(re.finditer(r'FindGSStat', IL))[:10]:
    i = m.start()
    print('   ...', IL[max(0, i - 90):i + 90].replace('\n', ' | '))

print('\n=== тело FindGSStat ===')
i = IL.find('FindGSStat')
while i > 0:
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    if e > 0 and 'IL_' in IL[s:e]:
        for ln in IL[s:e].splitlines():
            t = ln.strip()
            if t.startswith('IL_') or t.startswith('.method') or t.startswith('.param'):
                print('   ', t[:190])
        break
    i = IL.find('FindGSStat', i + 1)

print('\n=== все вызовы AddGSStats (call sites) ===')
for m in list(re.finditer(r'callvirt?[^\n]*AddGSStats[^\n]*', IL))[:20]:
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    hdr = IL[s:s + 260].replace('\n', ' ').strip()
    # номер строки
    ln = IL.count('\n', 0, i) + 1
    print('  line %-9d %s' % (ln, hdr[:150]))

print('\n=== GSStat поля (.field ... quality/min/max) ===')
for m in list(re.finditer(r'\.field[^\n]*(int16|int32|uint8)[^\n]*(quality|min|max|weight|chance)[^\n]*', IL))[:30]:
    print('   ', m.group(0).strip()[:170])

print('\n=== ItemClass::GSStats поле ===')
for m in list(re.finditer(r'\.field[^\n]*GSStats?[^\n]*', IL))[:10]:
    print('   ', m.group(0).strip()[:200])
