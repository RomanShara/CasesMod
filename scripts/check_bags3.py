import pathlib, re

loot = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\loot.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
print('### группы с Bag/lootbag/drop ###')
for m in re.finditer(r'<lootgroup name=' + q + r'([^' + q + r']+)' + q, loot):
    n = m.group(1)
    if re.search('bag|drop', n, re.I):
        print('  ', n)
