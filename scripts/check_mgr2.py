import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

for m in re.finditer(r'\.method [^\n]*PlayInsidePlayerHead[^\n]*\n', IL):
    # идём назад через возможные nested-классы к верхнему .class
    pos = m.start()
    top = None
    for _ in range(5):
        c = IL.rfind('.class ', 0, pos)
        header = IL[c:c + 200].replace('\n', ' | ')
        top = header
        if 'nested' not in header.split('{')[0]:
            break
        pos = c - 1
    print('КЛАСС:', top[:160])
