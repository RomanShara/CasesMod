# -*- coding: utf-8 -*-
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

print('=== .field ... ItemClass::Stats (словарь GSStat) ===')
for m in list(re.finditer(r'\.field[^\n]*\n[^\n]*ItemClass::Stats[^\n]*', IL))[:6]:
    print('   ', m.group(0).replace('\n', ' | ')[:300])
for m in list(re.finditer(r'\.field[^\n]*GSStat[^\n]*', IL))[:6]:
    print('   ', m.group(0).strip()[:300])

print('\n=== объявление ItemClass::Stats (с контекстом) ===')
for m in list(re.finditer(r'ItemClass::Stats', IL))[:8]:
    i = m.start()
    print('   ...', IL[max(0, i - 220):i + 40].replace('\n', ' | ')[-260:])

print('\n=== ItemValue::InitStats ===')
for m in re.finditer(r'instance void InitStats \(int32\)', IL):
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if t.startswith('IL_') or t.startswith('.method'):
            print('   ', t[:180])
    break

print('\n=== ItemValue::set_Quality ===')
for m in re.finditer(r'instance void set_Quality \(uint16\)', IL):
    i = m.start()
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if t.startswith('IL_') or t.startswith('.method'):
            print('   ', t[:180])
    break

print('\n=== ItemClass::get_HasQuality / HasQuality ===')
for m in list(re.finditer(r'HasQuality', IL))[:6]:
    i = m.start()
    s = IL.rfind('.method', 0, i)
    hdr = IL[s:s + 150].replace('\n', ' ').strip()
    print('   ', hdr[:150])

print('\n=== PassiveEffects enum: доступность (public?) ===')
for m in list(re.finditer(r'\.class[^\n]*PassiveEffects[^\n]*', IL))[:5]:
    print('   ', m.group(0)[:180])
