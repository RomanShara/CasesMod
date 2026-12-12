import pathlib, re

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')

def has(n):
    return ('<item name="' + n + '"') in items

for n in ['resourceMechanicalParts', 'resourceGlue', 'resourceElectricParts',
          'meleeToolAxeT0StoneAxe', 'meleeToolFireaxeT1IronFireaxe', 'meleeToolPickaxeT2SteelPickaxe',
          'meleeToolStoneShovel', 'zombieNurse', 'zombieSpider', 'zombieDog']:
    print(('OK  ' if has(n) else 'НЕТ '), n)

print('### точные имена топоров/кирок/лопат ###')
seen = []
for m in re.finditer(r'<item name="(meleeTool\w*(?:Axe|Pickaxe|Shovel)\w*)"', items):
    if m.group(1) not in seen:
        seen.append(m.group(1))
for s in seen[:15]:
    print('  ', s)
