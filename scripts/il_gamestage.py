# -*- coding: utf-8 -*-
import pathlib, re
IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

print('=== unModifiedGameStage (поле/свойство) ===')
for m in list(re.finditer(r'\.field[^\n]*unModifiedGameStage[^\n]*', IL))[:4]:
    print('   F:', m.group(0).strip()[:200])
for m in list(re.finditer(r'\.method[^\n]*get_unModifiedGameStage[^\n]*', IL))[:4]:
    print('   M:', m.group(0).strip()[:200])
for m in list(re.finditer(r'unModifiedGameStage[^\n]*', IL))[:6]:
    print('   ?:', m.group(0).strip()[:160])

print('\n=== gameStage (EntityPlayer) ===')
for m in list(re.finditer(r'\.field[^\n]*\bgameStage\b[^\n]*', IL))[:8]:
    print('   ', m.group(0).strip()[:200])

print('\n=== World::GetGameRandom ===')
for m in list(re.finditer(r'\.method[^\n]*GetGameRandom[^\n]*', IL))[:6]:
    print('   ', m.group(0).strip()[:200])

print('\n=== ItemValue::set_Quality (любая форма) ===')
for m in list(re.finditer(r'set_Quality[^\n]*', IL))[:4]:
    i = m.start()
    s = IL.rfind('.method', 0, i)
    print('   ', IL[s:s + 120].replace('\n', ' ').strip()[:150])

print('\n=== ItemValue::InitStats (любая форма) ===')
for m in list(re.finditer(r'InitStats[^\n]*', IL))[:6]:
    i = m.start()
    s = IL.rfind('.method', 0, i)
    print('   ', IL[s:s + 130].replace('\n', ' ').strip()[:160])
