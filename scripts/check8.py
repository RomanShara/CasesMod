import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### ConsoleCmdAbstract (IConsoleCommand шаблон) ###')
i = IL.find('.class public auto ansi abstract beforefieldinit ConsoleCmdAbstract')
seg = IL[i:i+6000]
for m in re.finditer(r'\.method ([^\n]*)\n\s*([^\n]*)', seg):
    print('  ', (m.group(1) + ' ' + m.group(2)).strip()[:130])

print('### DropContent / EntityItem spawn ###')
for pat in ['DropContent', 'EntityItem::', 'DroppedItem']:
    idxs = [m.start() for m in re.finditer(re.escape(pat), IL)][:4]
    print('---', pat, len(idxs))
    for x in idxs[:2]:
        s = max(0, IL.rfind('\n', 0, x-200))
        print('   ', IL[s:x+100].replace('\n', ' | ')[-200:])
