import pathlib, re

ec = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\entityclasses.xml').read_text(encoding='utf-8', errors='replace')
vals = sorted(set(re.findall(r'[Ll]oot[Ll]ist\w*"?\s*value="([^"]+)"', ec)))
print('лутлисты сущностей:', len(vals))
for v in vals[:30]:
    print('  ', v)
