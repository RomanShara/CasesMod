import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### set_UIAtlas тело: как строка -> объект ###')
i = IL.find('instance void XUiV_Sprite::set_UIAtlas(')
s = max(0, IL.rfind('.method', 0, i))
e = IL.find('// end of method', i)
seg = IL[s:e]
for ln in seg.splitlines():
    t = ln.strip()
    if t.startswith('IL_') and any(k in t for k in ['call', 'ldstr', 'ldfld', 'br']):
        print('   ', t[:150])
