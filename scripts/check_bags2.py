import pathlib, re

loot = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\loot.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
print('### группы с radiat/feral/boss/zombie ###')
for m in re.finditer(r'<lootgroup name=' + q + r'([^' + q + r']+)' + q, loot):
    n = m.group(1)
    if re.search('radiat|feral|boss|zombie|Zom', n, re.I):
        print('  ', n)
