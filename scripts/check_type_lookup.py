import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

i = IL.find('GetTypeWithPrefix')
# найдём определение метода (а не вызов): '.method ... GetTypeWithPrefix'
for m in re.finditer(r'\.method [^\n]*GetTypeWithPrefix[^\n]*\n', IL):
    s = m.start()
    e = IL.find('// end of method', s)
    seg = IL[s:e]
    print('МЕТОД:', m.group(0).strip()[:120])
    for ln in seg.splitlines():
        t = ln.strip()
        if t.startswith('IL_') and any(k in t for k in ['GetAssemblies', 'GetTypes', 'Assembly', 'call']):
            print('   ', t[:150])
    print()
