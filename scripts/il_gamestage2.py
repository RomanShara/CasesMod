# -*- coding: utf-8 -*-
import pathlib, re
IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

def owner_of(pos):
    pos2 = pos
    while True:
        c = IL.rfind('.class ', 0, pos2)
        if c < 0: return '(?)'
        h = IL[c:c + 300].split('{')[0]
        if 'nested' not in h:
            return h.replace('\n', ' ').strip()
        pos2 = c - 1

print('=== методы/поля unModifiedGameStage ===')
for m in list(re.finditer(r'unModifiedGameStage', IL))[:12]:
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('{', i)
    decl = IL[s:i + 60].replace('\n', ' ').strip()
    print('  owner=%-28s  decl=%s' % (owner_of(s)[:28], decl[:160]))

print('\n=== get_GameRandom ===')
for m in list(re.finditer(r'get_GameRandom', IL))[:8]:
    i = m.start()
    s = IL.rfind('.method', 0, i)
    decl = IL[s:i + 40].replace('\n', ' ').strip()
    print('  owner=%-28s  %s' % (owner_of(s)[:28], decl[:170]))

print('\n=== World: поля GameRandom ===')
for m in list(re.finditer(r'\.field[^\n]*GameRandom[^\n]*', IL))[:12]:
    print('   ', m.group(0).strip()[:200])
