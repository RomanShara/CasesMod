import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

for pat in ['SpawnEntityInWorld', 'EntityClass::FromString', 'IConsoleCommand']:
    idxs = [m.start() for m in re.finditer(re.escape(pat), IL)][:6]
    print('='*10, pat, len(idxs))
    for i in idxs[:3]:
        s = max(0, IL.rfind('\n', 0, i-300))
        print('   ', IL[s:i+120].replace('\n', ' | ')[-220:])
