import pathlib, re

A = r'D:\AI_Work\CasesMod\docs\apiref\\'
t = pathlib.Path(A + 'Progression.decompiled.cs').read_text(encoding='utf-8', errors='replace')
print('### Progression: SkillPoints/Exp/Level API ###')
for m in re.finditer(r'public [^\n]* (SkillPoints|AddSkillPoints|GrantExp|AddLevelExp|ExpToNextLevel)[^\n]*', t):
    print('  ', m.group(0).strip()[:130])

e = pathlib.Path(A + 'EntityFactory.decompiled.cs').read_text(encoding='utf-8', errors='replace')
print('### EntityFactory: create/spawn ###')
for m in re.finditer(r'public static [^\n]* (CreateEntity|CreateAndSpawnEntity)[^\n]*', e):
    print('  ', m.group(0).strip()[:150])

w = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il')
