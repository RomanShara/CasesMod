import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### unModifiedGameStage ###')
for m in re.finditer(r'unModifiedGameStage', IL):
    s = max(0, IL.rfind('\n', 0, m.start() - 200))
    print('  ', IL[s:m.start() + 80].replace('\n', ' | ')[-200:])
    break

print('### GetGameRandom ###')
for m in re.finditer(r'GetGameRandom', IL):
    s = max(0, IL.rfind('\n', 0, m.start() - 200))
    print('  ', IL[s:m.start() + 80].replace('\n', ' | ')[-200:])
    break
