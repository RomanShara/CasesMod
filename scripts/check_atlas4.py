import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit XUiV_Sprite\n')
nxt = IL.find('\n.class ', i + 10)
seg = IL[i:nxt]
j = seg.find('bool applyAtlasAndSprite (')
s = seg.rfind('.method', 0, j)
e = seg.find('// end of method', j)
body = seg[s:e]
for ln in body.splitlines():
    t = ln.strip()
    if t.startswith('IL_'):
        print('   ', t[:160])
