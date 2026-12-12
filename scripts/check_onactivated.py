import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit ItemActionEntryUse\n')
seg = IL[i:i+60000]
# поля класса
print('### поля ###')
for m in re.finditer(r'\.field ([^\n]*)\n', seg[:3000]):
    print('  ', m.group(0).strip()[:130])
# тело OnActivated
j = seg.find('instance void OnActivated ()')
s = seg.rfind('.method', 0, j)
e = seg.find('// end of method', j)
body = seg[s:e]
print('### OnActivated, инструкций:', sum(1 for l in body.splitlines() if l.strip().startswith('IL_')))
for ln in body.splitlines():
    t = ln.strip()
    if t.startswith('IL_') and any(k in t for k in ['ldfld', 'ItemStack', 'itemInfo', 'ItemValue', 'callvirt', 'call ']):
        print('   ', t[:150])
