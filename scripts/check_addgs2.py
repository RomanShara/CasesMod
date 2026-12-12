import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('instance void AddGSStats (')
# идём назад: пропускаем nested-классы, ищем top-level .class (без 'nested')
pos = i
owner = None
while True:
    c = IL.rfind('.class ', 0, pos)
    header = IL[c:c + 200].replace('\n', ' | ')
    if 'nested' not in header.split('{')[0]:
        owner = header
        break
    pos = c - 1
print('ВЛАДЕЛЕЦ:', owner[:200])
s = max(0, IL.rfind('.method', 0, i))
e = IL.find('// end of method', i)
body = IL[s:e]
for ln in body.splitlines():
    t = ln.strip()
    if t.startswith('IL_') and ('ldstr' in t or 'call' in t or 'ldc.i4' in t or 'switch' in t):
        print('   ', t[:150])
