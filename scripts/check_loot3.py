import pathlib

loot = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\loot.xml').read_text(encoding='utf-8', errors='replace')

i = loot.find('<lootgroup name="groupSmallSafeLoot"')
print(loot[i:i+1800].replace('\n', ' | '))
