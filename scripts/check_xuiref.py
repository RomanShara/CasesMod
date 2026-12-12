import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit LocalPlayerUI\n')
nxt = IL.find('\n.class ', i + 10)
seg = IL[i:nxt]
print('### LocalPlayerUI: xui / windowManager ###')
for m in re.finditer(r'\.(field|property) ([^\n]*([Xx]ui|windowManager)[^\n]*)\n', seg):
    print('  ', (m.group(1) + ' ' + m.group(2)).strip()[:130])
