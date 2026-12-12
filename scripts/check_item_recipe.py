import pathlib

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')
i = items.find('<item name="casinoCoin"')
print(items[i:i+1600].replace('\n', ' | '))
print()
rec = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\recipes.xml').read_text(encoding='utf-8', errors='replace')
j = rec.find('<recipe ')
print(rec[j:j+900].replace('\n', ' | '))
