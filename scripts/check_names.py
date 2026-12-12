import pathlib, re

CFG = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\\')
items = (CFG / 'items.xml').read_text(encoding='utf-8', errors='replace')

print('### CustomIcon похожие на сундук/ящик/подарок ###')
for m in re.finditer(r'CustomIcon[^>]*value="([^"]*(?:[Cc]rate|[Cc]hest|[Gg]ift|[Bb]ox|[Pp]ackage|[Ss]upply|treasure)[^"]*)"', items):
    print('  ', m.group(1))

print('### casinoCoin CustomIcon/Icon ###')
i = items.find('<item name="casinoCoin"')
print('  ', items[i:i+500].replace('\n', ' | ')[:500])

print('### зомби entity_class имена ###')
ec = (CFG / 'entityclasses.xml').read_text(encoding='utf-8', errors='replace')
zs = re.findall(r'<entity_class name="(zombie\w+)"', ec)
print('  всего:', len(zs), 'пример:', zs[:12])

print('### баффы-кандидаты в награды ###')
bf = (CFG / 'buffs.xml').read_text(encoding='utf-8', errors='replace')
for pat in ['buffCaffeineBuzz', 'buffPainkiller', 'buffBeer', 'buffCoffee', 'buffMegaCrush', 'buffSteroids', 'buffFortitude', 'buff regenerative', 'buffWellness']:
    print('  ', pat, '->', pat in bf)
