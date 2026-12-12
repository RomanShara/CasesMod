import pathlib, re

loot = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\loot.xml').read_text(encoding='utf-8', errors='replace')

print('### группы с safe/treasure/gun в имени ###')
for m in re.finditer(r'<lootgroup name="([^"]*(?:[Ss]afe|[Tt]reasure|[Gg]un)[^"]*)"', loot):
    print('  ', m.group(1))

print('### пример группы целиком ###')
i = loot.find('<lootgroup name="groupGuns')
print(loot[i:i+1500].replace('\n', ' | ') if i > 0 else 'нет groupGuns')
