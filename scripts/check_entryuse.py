import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

pat = '.class public auto ansi beforefieldinit ItemActionEntryUse\n'
i = IL.find(pat)
print(repr(IL[i:i+220]))
# следующий .class = конец
nxt = IL.find('\n.class ', i+10)
seg = IL[i:nxt]
methods = re.findall(r'\.method (\S[^\n]*)\n\s*([^\n]*)', seg)
print('методов:', len(methods))
for h, s in methods:
    print('  ', (h + ' ' + s).strip()[:130])
