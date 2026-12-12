import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit ItemActionOpenBundle')
print('extends:', IL[i:i+200].replace('\n', ' | '))
seg = IL[i:i+15000]
# все вызовы ExecuteAction внутри класса
for m in re.finditer(r'ItemAction::ExecuteAction|ExecuteInstantAction', seg):
    s = max(0, m.start()-400)
    print(seg[s:m.start()+80].replace('\n', ' | ')[-300:])
    print('---')
    break

print('### ItemActionEntryUse: OnActivated/Execute ###')
j = IL.find('.class public auto ansi beforefieldinit ItemActionEntryUse')
seg2 = IL[j:j+15000]
for m in re.finditer(r'\.method ([^\n]*)\n\s*([^\n]*)', seg2):
    print('  ', (m.group(1) + ' ' + m.group(2)).strip()[:130])
