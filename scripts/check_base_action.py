import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

# базовый ItemAction.ExecuteAction
i = IL.find('.class public auto ansi abstract beforefieldinit ItemActionAttack')
# ищем класс ItemAction (базовый, не Attack): точное имя
for m in re.finditer(r'\.class ([^\n]*\bItemAction\b[^\n]*)\n', IL):
    print('  ', m.group(0).strip()[:100])
