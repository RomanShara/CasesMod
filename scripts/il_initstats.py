# -*- coding: utf-8 -*-
import pathlib, re
IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

for m in re.finditer(r'instance void InitStats \(\s*\n?\s*int32', IL):
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    print('--- owner ctx ---')
    print(IL[s:s + 200].replace('\n', ' ')[:200])
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if t.startswith('IL_'):
            print('   ', t[:170])
    break

print('\n=== ItemValue::ClearStats ===')
for m in re.finditer(r'instance void ClearStats', IL):
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if t.startswith('IL_'):
            print('   ', t[:170])
    break

print('\n=== ItemValue::get_Stats ===')
for m in re.finditer(r'instance valuetype ItemValue/Stat\[\] get_Stats', IL):
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if t.startswith('IL_'):
            print('   ', t[:170])
    break
