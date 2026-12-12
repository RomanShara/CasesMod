import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### красные/радиационные мешки: lootгруппы ###')
loot = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\loot.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
for m in re.finditer(r'<lootgroup name=' + q + r'([^' + q + r']*(?:[Rr]adiat|[Rr]ed[Bb]ag|[Bb]ag)[^' + q + r']*)' + q, loot):
    print('  ', m.group(1))

print('### PlaySound API ###')
seen = set()
for m in re.finditer(r'(PlaySoundAtPosition[A-Za-z]*|PlaySound[A-Za-z]*)\(', IL):
    key = m.group(0)
    if key not in seen:
        seen.add(key)
        print('  ', key)
    if len(seen) > 10:
        break
