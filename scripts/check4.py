import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('.class public auto ansi abstract sealed beforefieldinit ReflectionHelpers')
seg = IL[i:i+30000]
j = seg.find('GetTypeWithPrefix')
print('первый GetTypeWithPrefix на смещении:', j)
# идём назад к .method
s = seg.rfind('.method', 0, j)
e = seg.find('// end of method', j)
print(seg[s:e][:6000])
