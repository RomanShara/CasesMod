import pathlib, re

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')

print('### treasureMap / book: как задано Use/Read ###')
for name in ['treasureMap', 'skillBookMaster', 'questPaper']:
    i = items.find('<item name="' + name + '"')
    if i < 0:
        print(name, 'НЕТ')
        continue
    seg = items[i:i+2500]
    for m in re.finditer(r'<property name="(?:UseAction|Action|UseVerb|UseAltVerb|ActivateVerb)[^>]*>', seg):
        print(' ', name, '::', m.group(0)[:120])

print('### ItemAction классы с Use/Read ###')
IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')
seen = set()
for m in re.finditer(r'\.class [^\n]*ItemAction\w+[^\n]*\n', IL):
    key = m.group(0).strip()[:110]
    if key not in seen:
        seen.add(key)
        print('  ', key)
