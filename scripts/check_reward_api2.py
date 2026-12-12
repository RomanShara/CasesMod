import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

print('### World.SpawnEntityInWorld? ###')
for m in re.finditer(r'\.method [^\n]*SpawnEntityInWorld[^\n]*\n', IL):
    print('  ', m.group(0).strip()[:130])

print('### EntityClass: FromString / list ###')
seen = set()
for m in re.finditer(r'\.method [^\n]*EntityClass::(FromString|GetForId|list)[^\n]*\n', IL):
    key = m.group(0).strip()[:100]
    if key not in seen:
        seen.add(key)
        print('  ', key[:130])

print('### EntityAlive.AddBuff ###')
for m in re.finditer(r'\.method [^\n]*EntityAlive::AddBuff[^\n]*\n', IL):
    print('  ', m.group(0).strip()[:150])

print('### IConsoleCommand members ###')
i = IL.find('.class interface IConsoleCommand')
seg = IL[i:i+4000]
for m in re.finditer(r'\.method [^\n]*\n\s*(instance|static)[^\n]*', seg):
    print('  ', (m.group(0)).replace(chr(10), ' ').strip()[:130])
