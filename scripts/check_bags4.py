import pathlib, re

bl = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\blocks.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
for m in re.finditer(r'<block name=' + q + r'([^' + q + r']*[Ll]oot[Bb]ag[^' + q + r']*)' + q, bl):
    name = m.group(1)
    blk = bl[m.start():m.start() + 1500]
    ll = re.search(r'LootList' + q + r'?\s*value=' + q + r'([^' + q + r']+)' + q, blk)
    print(' ', name, '->', ll.group(1) if ll else '?')
