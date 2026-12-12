import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### UICamera в коде игры: disableController/useMouse? ###')
seen = set()
for m in re.finditer(r'UICamera::(disableController|useMouse|useTouch|isOverUI|fallThrough)[^\n]*', IL):
    key = m.group(0).strip()[:120]
    if key not in seen:
        seen.add(key)
        print('  ', key)
print('### кто читает Cursor lockState ###')
seen2 = set()
for m in re.finditer(r'get_lockState|CursorLockMode', IL):
    s = max(0, IL.rfind('.method', 0, m.start()))
    key = IL[s:s+110].replace('\n', ' | ')
    if key not in seen2:
        seen2.add(key)
        print('  ', key[:150])
    if len(seen2) > 12:
        break
