import pathlib

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')
i = items.find('<item name="ammoBundleMaster"')
print(items[i:i+1500].replace('\n', ' | '))
