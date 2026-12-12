import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### Magnitude в ItemValue ###')
seen = set()
for m in re.finditer(r'ItemValue::(\w*[Mm]agnitude\w*|Boost\w*|IsBoosted)[^\n]*', IL):
    key = m.group(0).strip()[:130]
    if key not in seen:
        seen.add(key)
        print('  ', key)
    if len(seen) > 20:
        break

print('### методы ItemValue про магнитуду/рандом ###')
seen2 = set()
for m in re.finditer(r'ItemValue::(Random\w*|Roll\w*|Set\w*|Generate\w*)[^\n]*\(', IL):
    key = m.group(0).strip()[:130]
    if key not in seen2:
        seen2.add(key)
        print('  ', key)
    if len(seen2) > 20:
        break
