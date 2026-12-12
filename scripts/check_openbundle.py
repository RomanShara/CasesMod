import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit ItemActionOpenBundle')
seg = IL[i:i+12000]
for m in re.finditer(r'\.method ([^\n]*)\n\s*([^\n]*)', seg):
    print('  ', (m.group(1) + ' ' + m.group(2)).strip()[:140])
    if 'EndInvoke' in m.group(0):
        break
