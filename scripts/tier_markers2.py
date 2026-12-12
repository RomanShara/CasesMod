import re
from pathlib import Path
from collections import Counter

def read(p):
    return Path(p).read_text(encoding='utf-8', errors='replace')

t = read(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml')
# ItemTechType usage?
print('--- TechType attr values in vanilla items.xml ---')
vals = Counter(re.findall(r'TechType[^>]*?(\bT\d\b|None)', t))
print(vals)

all_names = re.findall(r'<item name="([^"]+)"', t)
for pat in ['T4', 'T5', 'T6']:
    print('---', pat, [n for n in all_names if pat in n])
