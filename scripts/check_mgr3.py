import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

idx = IL.find('void PlayInsidePlayerHead')
a = max(0, idx - 600)
b = idx + 300
with open(r'D:\AI_Work\CasesMod\docs\mgr.txt', 'w', encoding='utf-8') as f:
    f.write(IL[a:b])
print('written', idx)
