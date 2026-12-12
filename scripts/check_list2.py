import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.field public static')
seg = IL[i:i + 20000]
j = seg.find('ItemClass::list')
k = seg.rfind('.field', 0, j)
print('list field:', seg[k:j + 80].replace('\n', ' | ')[:220])

print('### melee-члены ItemClass ###')
seen = set()
for m in re.finditer(r'ItemClass::(IsMelee\w*|Melee\w*|IsTool\w*)[^\n(]*\(', IL):
    key = m.group(0).strip()[:110]
    if key not in seen:
        seen.add(key)
        print('  ', key)
    if len(seen) > 8:
        break
