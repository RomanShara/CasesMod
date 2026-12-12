import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('PlayInsidePlayerHead (')
s = max(0, IL.rfind('.method', 0, i))
# класс: назад до .class
c = IL.rfind('.class ', 0, s)
print('КЛАСС:', IL[c:c + 150].replace('\n', ' | '))
