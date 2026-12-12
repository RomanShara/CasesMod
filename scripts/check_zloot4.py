import pathlib, re

ec = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\entityclasses.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
m = re.search(r'<entity_class name=' + q + 'zombieArleneRadiated' + q, ec)
blk = ec[m.start():m.start() + 4000]
for mm in re.finditer(r'[Ll]oot\w*', blk):
    s = max(0, blk.rfind(chr(10), 0, mm.start() - 100))
    print('  ', blk[s:mm.start() + 80].replace(chr(10), ' | ')[-160])
