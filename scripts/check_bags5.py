import pathlib, re

bl = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\blocks.xml').read_text(encoding='utf-8', errors='replace')
names = sorted(set(re.findall(r'<block name="([^"]+)"', bl)))
bags = [n for n in names if re.search('bag', n, re.I)]
print('блоков-мешков:', len(bags))
for b in bags[:20]:
    print('  ', b)
