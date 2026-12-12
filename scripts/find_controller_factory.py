import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('--- Activator рядом с XUiController ---')
for m in re.finditer('XUiController', IL):
    seg = IL[max(0, m.start()-1500):m.start()+500]
    if 'Activator::CreateInstance' in seg:
        print(seg[-700:].replace(chr(10), ' | '))
        break

print('--- ldstr controller + создание ---')
for m in re.finditer('ldstr +\"controller\"', IL):
    seg = IL[m.start():m.start()+3000]
    if 'Activator' in seg or 'GetType' in seg:
        print(seg[:700].replace(chr(10), ' | '))
        break
print('done')
