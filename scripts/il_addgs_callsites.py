# -*- coding: utf-8 -*-
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

# --- настоящее тело FindGSStat ---
print('=== тело ItemClass::FindGSStat ===')
for m in re.finditer(r'instance valuetype ItemClass/GSStat FindGSStat \(', IL):
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if t.startswith('IL_') or t.startswith('.method') or t.startswith('.param'):
            print('   ', t[:190])
    break

# --- вызовы AddGSStats в ванили: окружение ±25 инструкций ---
print('\n=== контекст ванильных вызовов AddGSStats ===')
for m in re.finditer(r'call[^\n]*AddGSStats[^\n]*', IL):
    i = m.start()
    ln = IL.count('\n', 0, i) + 1
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    hdr = IL[s:s + 300].replace('\n', ' ').strip()
    print('\n---- line %d ----' % ln)
    print('  method:', hdr[:220])
    body = IL[s:e].splitlines()
    # найти индекс строки с вызовом
    idx = None
    for k, l in enumerate(body):
        if 'AddGSStats' in l:
            idx = k
            break
    if idx is None:
        continue
    for l in body[max(0, idx - 30):idx + 6]:
        t = l.strip()
        if t.startswith('IL_'):
            print('   ', t[:180])

# --- GSStat структура: найти .field внутри nested GSStat ---
print('\n=== .field рядом с GSStat ===')
for m in list(re.finditer(r'GSStat::(\w+)', IL))[:40]:
    print('   ', m.group(0))
