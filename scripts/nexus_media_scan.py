import pathlib, re

base = pathlib.Path(r'D:\AI_Work\CasesMod\mod\Zzzzzzzzzzzzzzzz_CasesMod\Config')
q = chr(34)
t = (base / 'loot.xml').read_text(encoding='utf-8', errors='replace')
print('LOOT GROUPS:', re.findall(r'lootgroup name=' + q + r'([^' + q + r']+)' + q, t))
print('LOOT APPENDS:', re.findall(r'xpath="([^"]+)"', t))
t2 = (base / 'recipes.xml').read_text(encoding='utf-8', errors='replace')
print('RECIPES:', re.findall(r'recipe name=' + q + r'([^' + q + r']+)' + q, t2))
t3 = (base / 'items.xml').read_text(encoding='utf-8', errors='replace')
print('ITEMS:', re.findall(r'<item name=' + q + r'([^' + q + r']+)' + q, t3))
