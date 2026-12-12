import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### AddBuff перегрузки ###')
seen = set()
for m in re.finditer(r'instance [^\n]* EntityAlive::AddBuff\([^)]*\)', IL):
    key = m.group(0).strip()[:140]
    if key not in seen:
        seen.add(key)
        print('  ', key)

print('### иконки: coin/case/chip/chest в items.xml ###')
items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')
for m in re.finditer(r'<item name="([^"]*(?:[Cc]oin|[Cc]ase|[Cc]hip|[Cc]hest|[Cc]rate|[Gg]ift|[Bb]ox)[^"]*)"', items):
    print('  ', m.group(1))
