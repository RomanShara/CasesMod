import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi abstract beforefieldinit ItemAction\n')
seg = IL[i:i+40000]
# методы Execute/use
for m in re.finditer(r'\.method ([^\n]*)\n\s*([^\n]*)', seg):
    sig = (m.group(1) + ' ' + m.group(2)).strip()
    if re.search('Execute|Use|Consume|OnActivated', sig):
        print('  ', sig[:150])
