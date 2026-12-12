import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

for m in re.finditer(r'(\[[^\]]+\])?ReflectionHelpers::GetTypeWithPrefix', IL):
    print(repr(m.group(0)))
    break

# где определён класс ReflectionHelpers (class-directive)
for m in re.finditer(r'\.class [^\n]*ReflectionHelpers[^\n]*', IL):
    print('DEF:', m.group(0)[:150])
