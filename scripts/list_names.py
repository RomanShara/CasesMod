import pathlib, re

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')

def show(title, pat, limit=25):
    print('='*10, title)
    seen = []
    for m in re.finditer(r'<item name="(' + pat + ')"', items):
        if m.group(1) not in seen:
            seen.append(m.group(1))
    for s in seen[:limit]:
        print('  ', s)

show('пистолеты/револьверы', r'gunHandgun\w*')
show('дробовики', r'gunShotgun\w*')
show('винтовки', r'gunRifle\w*')
show('пулемёты', r'gunMachinegun\w*|gunM60\w*|gunMG\w*')
show('патроны 9/762/44', r'ammo\w*(?:9mm|762|44|Magnum)\w*')
show('медицина', r'(?:drug|medical)\w*')
show('алмаз/волокно/электроника', r'resource\w*(?:Diamond|Military|Electronic|Fiber)\w*')
show('моды на оружие', r'modGun\w*')
show('топоры/кирки', r'tool\w*(?:Axe|Pickaxe)\w*')
