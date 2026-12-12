import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit ItemActionOpenBundle\n')
nxt = IL.find('\n.class ', i + 10)
seg = IL[i:nxt]
print('размер блока:', len(seg))
for m in re.finditer(r'\.method (\S[^\n]*)\n\s*([^\n]*)', seg):
    print('  ', (m.group(1) + ' ' + m.group(2)).strip()[:130])
