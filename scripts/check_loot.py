import pathlib, re

CFG = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\\')
loot = (CFG / 'loot.xml').read_text(encoding='utf-8', errors='replace')
print('### структура loot.xml: первые lootgroup ###')
for m in re.finditer(r'<lootgroup name="([^"]+)"[^>]*>', loot):
    print('  ', m.group(1))
    if m.start() > 3000:
        break
i = loot.find('<lootgroup name="')
print(loot[i:i+1200].replace('\n', ' | '))
print()
print('### lootcontainer пример (сейф/сокровище) ###')
for name in ['cntSafe', 'cntTreasureChest', 'cntGunSafe']:
    j = loot.find('name="' + name + '"')
    print(name, '->', 'НАЙДЕН' if j > 0 else 'нет')
    if j > 0:
        print('   ', loot[j-100:j+400].replace('\n', ' | ')[:500])
