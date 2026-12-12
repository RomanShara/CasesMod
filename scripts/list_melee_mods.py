import pathlib, re

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')

def show(title, pat, limit=20):
    print('='*10, title)
    seen = []
    for m in re.finditer(r'<item name="(' + pat + ')"', items):
        if m.group(1) not in seen:
            seen.append(m.group(1))
    for s in seen[:limit]:
        print('  ', s)

show('ближка', r'meleeTool\w*')
show('моды-схематики', r'mod\w*Schematic')
