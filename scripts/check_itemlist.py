import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### ItemClass.list / Dictionary ###')
seen = set()
for m in re.finditer(r'ItemClass::(list|ItemClasses)[^\n]*', IL):
    key = m.group(0).strip()[:110]
    if key not in seen:
        seen.add(key)
        print('  ', key)
    if len(seen) > 6:
        break

print('### ItemClass.IsGun / IsMelee / IsTool ###')
seen2 = set()
for m in re.finditer(r'ItemClass::(IsGun|IsMelee|IsTool|IsBlock)[^\n]*\(', IL):
    key = m.group(0).strip()[:110]
    if key not in seen2:
        seen2.add(key)
        print('  ', key)
    if len(seen2) > 8:
        break
