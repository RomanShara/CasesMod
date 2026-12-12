import pathlib, re

t = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\buffs.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
for name in ['buffBeer', 'buffCoffee', 'buffMegaCrush']:
    m = re.search(r'<buff name=' + q + name + q + r'[^>]*>', t)
    print(name, '->', m.group(0)[:220] if m else 'NO SUCH BUFF')
