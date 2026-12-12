import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('вхождений GetTypeWithPrefix:', IL.count('GetTypeWithPrefix'))
print('вхождений ReflectionHelpers:', IL.count('ReflectionHelpers'))
idx = IL.find('GetTypeWithPrefix')
print(repr(IL[idx-200:idx+200]))
