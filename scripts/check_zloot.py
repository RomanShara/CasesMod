import pathlib, re

ec = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\entityclasses.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
for z in ['zombieArleneRadiated', 'zombieBoeFeral', 'zombieSpider']:
    m = re.search(r'<entity_class name=' + q + z + q, ec)
    if not m:
        print(z, 'НЕТ КЛАССА?!')
        continue
    blk = ec[m.start():m.start() + 3000]
    for mm in re.finditer(r'[Ll]oot[Ll]ist\w*"?\s*value=' + q + r'([^' + q + r']+)' + q, blk):
        print(' ', z, '->', mm.group(0)[:100])
