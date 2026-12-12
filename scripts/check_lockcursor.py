import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('void set_LockCursor (')
s = max(0, IL.rfind('.class', 0, i))
print('КЛАСС:', IL[s:s+160].replace('\n', ' | '))
seg = IL[s:s+8000]
j = seg.find('void set_LockCursor (')
k = seg.find('{', j)
e = seg.find('// end of method', j)
print(seg[k:e][:2500].replace('\n', ' | '))
