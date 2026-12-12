import pathlib

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

for cls, meth in [('vp_WeaponShooter', 'OnAttempt_Fire ('), ('ItemActionDynamicMelee', 'ExecuteAction (')]:
    i = IL.find('.class public auto ansi beforefieldinit ' + cls + '\n')
    seg = IL[i:i + 60000]
    j = seg.find(meth)
    s = seg.rfind('.method', 0, j)
    e = seg.find('{', j)
    print(cls, '::', seg[s:e].replace('\n', ' | ')[:500])
    print('======')
