import re
from pathlib import Path

def names_from(path):
    t = Path(path).read_text(encoding='utf-8', errors='replace')
    return re.findall(r'<item name="([^"]+)"', t)

all_names = names_from(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml')
print('vanilla items:', len(all_names))

mods = Path(r'G:\7 Days to Die (2024)\7 Days To Die\Mods')
for m in sorted(p for p in mods.iterdir() if p.is_dir()):
    for f in ['Config/items.xml', 'items.xml']:
        p = m / f
        if p.exists():
            all_names += names_from(str(p))

print('total names:', len(all_names))

# T-markers
for pat in ['T0', 'T1', 'T2', 'T3', 'T4', 'T5', 'T6', 'Tier1', 'Tier2', 'Tier3', 'Tier4', 'Tier5', 'Tier6']:
    c = sum(1 for n in all_names if pat in n)
    print(pat, c)
