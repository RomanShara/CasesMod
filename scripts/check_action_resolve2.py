import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('castclass ItemAction')
s = max(0, IL.rfind('.method', 0, i))
e = IL.find('// end of method', i)
seg = IL[s:e]
print('МЕТОД:', seg[:200].replace('\n', ' | '))
# покажем кусок с резолвом типа перед CreateInstance
j = seg.find('CreateInstance')
print(seg[max(0, j-2500):j].replace('\n', ' | ')[-2400:])
