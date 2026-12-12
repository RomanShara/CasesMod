import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

for pat in ['Magnitude', 'Starred', 'Boosted', 'magnitude']:
    idxs = [m.start() for m in re.finditer(pat, IL)][:8]
    print('=' * 10, pat, len(idxs))
    for i in idxs[:4]:
        s = max(0, IL.rfind('\n', 0, i - 200))
        print('   ', IL[s:i + 110].replace('\n', ' | ')[-230:])
