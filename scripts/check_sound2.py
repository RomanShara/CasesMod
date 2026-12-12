import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

for pat in ['PlayXUiSound (', 'PlayInsidePlayerHead (']:
    i = IL.find(pat)
    s = max(0, IL.rfind('.method', 0, i))
    e = IL.find('{', i)
    print(IL[s:e].replace('\n', ' | ')[:600])
    print('======')
