import pathlib, re

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
seen = []
for m in re.finditer(r'<item name=' + q + r'(melee\w*)' + q, items):
    if m.group(1) not in seen:
        seen.append(m.group(1))
for s in seen[:30]:
    print('  ', s)
