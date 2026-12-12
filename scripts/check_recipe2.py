import pathlib

rec = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\recipes.xml').read_text(encoding='utf-8', errors='replace')
i = rec.find('<recipe name="resourceForgedIron"')
print(rec[i:i+700].replace('\n', ' | '))
