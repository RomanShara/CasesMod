import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### кто держит ItemIconAtlas (поле/свойство) ###')
seen = set()
for m in re.finditer(r'ItemIconAtlas', IL):
    s = max(0, IL.rfind('\n', 0, m.start() - 160))
    line = IL[s:m.start() + 90].replace('\n', ' | ')
    if 'ldstr' in line or '.field' in line or 'get_' in line or 'stfld' in line or 'call ' in line:
        key = line[-190:]
        if key not in seen:
            seen.add(key)
            print('  ', key)
    if len(seen) > 14:
        break

print('### ItemClass.GetLocalizedItemName тело ###')
i = IL.find('GetLocalizedItemName ()')
s = max(0, IL.rfind('.method', 0, i))
e = IL.find('// end of method', i)
print(IL[s:e][:2600].replace('\n', ' | '))
