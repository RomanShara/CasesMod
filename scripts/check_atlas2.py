import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit XUiV_Sprite\n')
nxt = IL.find('\n.class ', i + 10)
seg = IL[i:nxt]
j = seg.find('void set_UIAtlas (')
s = seg.rfind('.method', 0, j)
e = seg.find('// end of method', j)
print(seg[s:e][:3000].replace('\n', ' | '))
