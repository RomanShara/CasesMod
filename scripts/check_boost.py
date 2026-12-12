import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### ItemValue.SetStat сигнатура ###')
i = IL.find('ItemValue::SetStat(')
s = max(0, IL.rfind('.method', 0, i))
e = IL.find('{', i)
print(IL[s:e].replace('\n', ' | ')[:500])

print('### кто вызывает SetStat / ставит isBoosted ###')
for m in re.finditer(r'SetStat\(', IL):
    s2 = max(0, IL.rfind('.method', 0, m.start()))
    meth = IL[s2:s2 + 130].replace('\n', ' | ')
    if 'ItemValue::SetStat' not in meth and 'SetStat (' not in meth:
        print('  ', meth[:130])
