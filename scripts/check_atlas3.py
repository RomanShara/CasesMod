import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### uiAtlasChanged использование ###')
for m in re.finditer(r'uiAtlasChanged', IL):
    s = max(0, IL.rfind('.method', 0, m.start()))
    print('  ', IL[s:s+100].replace('\n', ' | '))
    if 'XUiV_Sprite' in IL[s:s+300] and 'Update' in IL[s:s+300]:
        e = IL.find('// end of method', m.start())
        seg = IL[s:e]
        for ln in seg.splitlines():
            t = ln.strip()
            if t.startswith('IL_') and any(k in t for k in ['call', 'ldstr', 'Atlas']):
                print('    ', t[:150])
        break
