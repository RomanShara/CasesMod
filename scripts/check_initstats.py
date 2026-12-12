import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### вызывающие InitStats ###')
seen = set()
for m in __import__('re').finditer(r'InitStats\(', IL):
    s = max(0, IL.rfind('.method', 0, m.start()))
    key = IL[s:s + 120].replace('\n', ' | ')
    if key not in seen and 'ItemValue::InitStats' not in key:
        seen.add(key)
        print('  ', key[:150])
