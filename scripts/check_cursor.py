import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### кто пишет Cursor.visible / lockState ###')
seen = set()
for m in re.finditer(r'set_visible|set_lockState', IL):
    s = max(0, IL.rfind('.method', 0, m.start()))
    key = IL[s:s+120].replace('\n', ' | ')
    if key not in seen:
        seen.add(key)
        print('  ', key[:150])
