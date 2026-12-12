import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### ShowTooltip перегрузки ###')
seen = set()
for m in re.finditer(r'ShowTooltip\([^)]*\)', IL):
    key = m.group(0)[:160]
    if key not in seen:
        seen.add(key)
        print('  ', key)

print('### GetLocalizedItemName ###')
seen2 = set()
for m in re.finditer(r'GetLocalizedItemName[^\n]{0,40}', IL):
    key = m.group(0).strip()[:120]
    if key not in seen2:
        seen2.add(key)
        print('  ', key)
    if len(seen2) > 5:
        break

print('### Localization.Get ###')
seen3 = set()
for m in re.finditer(r'Localization::Get\([^)]*\)', IL):
    key = m.group(0).strip()[:120]
    if key not in seen3:
        seen3.add(key)
        print('  ', key)
    if len(seen3) > 4:
        break
