# -*- coding: utf-8 -*-
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

# 1) найти объявление nested класса ItemValue/Stat
print('=== объявления ItemValue/Stat ===')
for m in re.finditer(r'\n\s*ItemValue/Stat\s*\n', IL):
    i = m.start()
    ctx = IL[max(0, i - 300):i + 2600]
    if '.class' in ctx and ('extends' in ctx or 'nested' in ctx):
        print(ctx)
        print('-----')
        break

# 2) найти .ctor с сигнатурой (PassiveEffects, int32, int32)
print('\n=== .ctor(PassiveEffects, int32, int32) ===')
for m in list(re.finditer(r'\.ctor\s*\(\s*valuetype PassiveEffects[^)]*\)', IL))[:8]:
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    if e < 0:
        e = i + 1200
    # владелец
    owner = '(?)'
    pos = s
    while True:
        c = IL.rfind('.class ', 0, pos)
        if c < 0: break
        h = IL[c:c + 300].split('{')[0]
        if 'nested' not in h:
            owner = h.replace('\n', ' ').strip(); break
        pos = c - 1
    print('\n--- at', i, 'owner:', owner[:110], '---')
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if t.startswith('IL_') or t.startswith('.method') or t.startswith('.param'):
            print('   ', t[:190])
