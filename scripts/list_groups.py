import pathlib, re

p = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\XUi_Menu\xui.xml')
t = p.read_text(encoding='utf-8', errors='replace')
q = chr(34)
for m in re.finditer(r'<window_group name=' + q + r'([^' + q + r']+)' + q, t):
    print(m.group(1))
