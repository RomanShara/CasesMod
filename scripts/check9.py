import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### EntityItem создание (ctor / SetItemStack) ###')
seen = set()
for m in re.finditer(r'EntityItem::(\.ctor|SetItemStack|NewItemStack)[^\n]*', IL):
    key = m.group(0).strip()[:140]
    if key not in seen:
        seen.add(key)
        print('  ', key)
    if len(seen) > 8:
        break

print('### пример спавна EntityItem в мире ###')
i = IL.find('newobj instance void EntityItem::.ctor')
print(repr(IL[max(0, i-1500):i+800][-900:]))
