import pathlib, re

t = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\buffs.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
print('### баффы с duration >= 120 ###')
for m in re.finditer(r'<buff name=' + q + r'([^' + q + r']+)' + q + r'[^>]*duration=' + q + r'([^' + q + r']+)' + q, t):
    try:
        d = float(m.group(2))
    except Exception:
        continue
    if d >= 120:
        print(' ', m.group(1), d)
