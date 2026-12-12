import pathlib

loot = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\loot.xml').read_text(encoding='utf-8', errors='replace')
i = loot.find('<lootgroup name="groupZpackBoss01"')
print(loot[i:i + 900].replace(chr(10), ' | '))
