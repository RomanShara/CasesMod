import pathlib, re

t = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\buffs.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
for m in re.finditer(r'<buff name=' + q + r'([^' + q + r']+)' + q + r'[^>]*>', t):
    name = m.group(1)
    blk = t[m.start():m.start() + 2500]
    d = re.search(r'<duration value=' + q + r'([^' + q + r']+)' + q, blk)
    if d:
        try:
            v = float(d.group(1))
        except Exception:
            continue
        if v >= 60:
            print(' ', name, v)
