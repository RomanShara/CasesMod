import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit ItemActionOpenBundle\n')
nxt = IL.find('\n.class ', i + 10)
seg = IL[i:nxt]
for name in ['ExecuteAction (', 'ExecuteInstantAction (']:
    j = seg.find(name)
    s = seg.rfind('.method', 0, j)
    e = seg.find('{', j)
    print(seg[s:e].replace('\n', ' | ')[:600])
    print('======')
