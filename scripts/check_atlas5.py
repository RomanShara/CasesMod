import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### XUi.GetAtlasByName сигнатура ###')
i = IL.find('GetAtlasByName (')
s = max(0, IL.rfind('.method', 0, i))
print(IL[s:i + 400].replace('\n', ' | ')[:700])

print('### INGUIAtlas члены ###')
j = IL.find('.class public auto ansi abstract beforefieldinit INGUIAtlas')
if j < 0:
    j = IL.find('INGUIAtlas')
seg = IL[max(0, j - 200):j + 3000]
for m in re.finditer(r'\.(method|property|field) ([^\n]*)\n', seg):
    print('  ', (m.group(1) + ' ' + m.group(2)).strip()[:130])
    if m.start() > 2500:
        break

print('### XUiC_ItemStack: имя иконки ###')
k = IL.find('.class public auto ansi beforefieldinit XUiC_ItemStack\n')
seg2 = IL[k:k + 60000]
for m in re.finditer(r'\.method ([^\n]*Icon[^\n]*)\n', seg2):
    print('  ', m.group(0).strip()[:130])
