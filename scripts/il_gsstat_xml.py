# -*- coding: utf-8 -*-
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')

def dump(sig, title):
    print('=' * 78)
    print(title, '::', sig)
    i = IL.find(sig)
    if i < 0:
        print('  НЕ НАЙДЕНО'); return
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if t.startswith('IL_') or t.startswith('.method') or t.startswith('.param'):
            print('   ', t[:190])

dump('instance void GSStatsParseXml (', 'GSStatsParseXml')

print('\n=== кто вызывает GSStatsParseXml ===')
for m in list(re.finditer(r'GSStatsParseXml', IL))[:10]:
    i = m.start()
    ln = IL.count('\n', 0, i) + 1
    s = IL.rfind('.method', 0, i)
    hdr = IL[s:s + 220].replace('\n', ' ').strip()
    print('  line %-9d %s' % (ln, hdr[:150]))

# ищем строку-имя XML-тега рядом с вызовом GSStatsParseXml
print('\n=== ldstr вокруг GSStatsParseXml ===')
for m in list(re.finditer(r'GSStatsParseXml', IL))[:6]:
    i = m.start()
    s = max(0, IL.rfind('\n', 0, i - 1600))
    seg = IL[s:i + 60]
    for mm in re.finditer(r'ldstr\s+"([^"]+)"', seg):
        print('   ', mm.group(1)[:80])
