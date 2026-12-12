import pathlib, re

ec = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\entityclasses.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
print('LootListAlive вхождений:', len(re.findall('LootListAlive', ec)))
for m in re.finditer(r'LootListAlive"?\s*value=' + q + r'([^' + q + r']+)' + q, ec):
    print('  ', m.group(1))
    break
# где лут мешков: ищем lootBag в items/blocks
items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')
for m in re.finditer(r'<item name=' + q + r'([^' + q + r']*[Ll]oot[Bb]ag[^' + q + r']*)' + q, items):
    print('мешок:', m.group(1))
