import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

# ищем: ldstr "ItemAction" ... GetTypeWithPrefix ... CreateInstance ... castclass ItemAction
for m in re.finditer(r'castclass ItemAction[^s]', IL):
    s = max(0, m.start()-2500)
    seg = IL[s:m.start()]
    if 'ItemAction' in seg and ('GetTypeWithPrefix' in seg or 'GetType(' in seg):
        # метод-владелец
        ms = seg.rfind('.method')
        print('МЕТОД:', seg[ms:ms+150].replace('\n', ' | '))
        tail = seg[-1200:]
        print(tail.replace('\n', ' | '))
        print('======')
        break
