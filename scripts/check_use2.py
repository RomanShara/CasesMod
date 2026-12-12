import pathlib, re

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')

print('### предметы с OpenBundle/OpenLootBundle/LearnRecipe ###')
for m in re.finditer(r'<item name="([^"]+)"[^>]*>.*?(OpenBundle|OpenLootBundle|LearnRecipe|GainSkill)', items):
    pass
# проще: ищем property Class со значениями экшенов
for pat in ['OpenBundle', 'OpenLootBundle']:
    print('---', pat)
    for m in re.finditer(r'<item name="([^"]+)"', items):
        s = m.start()
        e = items.find('</item>', s)
        blk = items[s:e if e > 0 else s+500]
        if pat in blk:
            print('   ', m.group(1))

print('### ItemActionEntryUse: когда показывает Use ###')
IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')
i = IL.find('.class public auto ansi beforefieldinit ItemActionEntryUse')
seg = IL[i:i+8000]
for m in re.finditer(r'\.method ([^\n]*)\n\s*([^\n]*)', seg):
    print('  ', (m.group(1) + ' ' + m.group(2)).strip()[:120])
