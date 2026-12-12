import pathlib

t = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\buffs.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
i = t.find('<buff name=' + q + 'buffCoffee' + q)
print(t[i:i + 1200].replace(chr(10), ' | '))
