import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### AddBuff ###')
for m in re.finditer(r'AddBuff', IL):
    s = max(0, IL.rfind('\n', 0, m.start()-160))
    line = IL[s:m.start()+130].replace('\n', ' | ')
    if 'call' in line or '.method' in line:
        print('  ', line[-230:])
        if line.count('AddBuff') > 2:
            break

print('### casinoCoin ###')
items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')
i = items.find('<item name="casinoCoin"')
print(items[i:i+900].replace('\n', ' | '))
