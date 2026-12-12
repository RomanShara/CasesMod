import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('instance void AddGSStats (')
s = max(0, IL.rfind('.method', 0, i))
# класс-владелец: назад к .class
c = IL.rfind('.class ', 0, s)
print('КЛАСС:', IL[c:c + 120].replace('\n', ' | '))
e = IL.find('// end of method', i)
body = IL[s:e]
print('инструкций:', sum(1 for l in body.splitlines() if l.strip().startswith('IL_')))
# покажем вызовы SetStat и ключевые константы
import re
for m in re.finditer(r'(SetStat|RandomRange|get_ItemClass|IsGun|IsMelee)[^\n]*', body):
    print('  ', m.group(0).strip()[:140])
