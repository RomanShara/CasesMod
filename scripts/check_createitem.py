import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### кто читает Create_item ###')
for m in re.finditer(r'ldstr "Create_item"', IL):
    s = max(0, IL.rfind('.method', 0, m.start()))
    print('  ', IL[s:s+130].replace('\n', ' | '))
