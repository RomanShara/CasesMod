import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi beforefieldinit ItemActionEntryUse\n')
seg = IL[i:i+90000]
j = seg.find('ItemAction::ExecuteInstantAction')
s = max(0, seg.rfind('.method', 0, j))
# это объявление; ищем ВЫЗОВ callvirt ... ExecuteInstantAction
k = seg.find('callvirt instance bool ItemAction::ExecuteInstantAction')
print(seg[k-500:k+2500].replace('\n', ' | '))
