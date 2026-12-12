import pathlib, re

snd = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\sounds.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
print('### звуки-кандидаты ###')
for pat in ['quest_complete', 'QuestComplete', 'levelup', 'LevelUp', 'casino', 'win', 'ui_quest', 'challenge_complete', 'achievement']:
    hits = sorted(set(re.findall(r'<SoundDataNode name=' + q + r'([^' + q + r']*' + pat + r'[^' + q + r']*)' + q, snd, re.I)))
    for h in hits[:6]:
        print('  ', h)

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')
print('### Manager.Play / play sound 2D ###')
seen = set()
for m in re.finditer(r'(Manager::Play[A-Za-z]*|PlaySound2D|PlayUI[A-Za-z]*)\(', IL):
    key = m.group(0)
    if key not in seen:
        seen.add(key)
        print('  ', key)
    if len(seen) > 10:
        break
