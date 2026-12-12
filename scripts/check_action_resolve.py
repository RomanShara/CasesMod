import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')

# где создаётся ItemAction из строки Class
print('### ItemAction + Class + CreateInstance ###')
for m in re.finditer(r'ItemAction', IL):
    s = max(0, m.start()-100)
    ctx = IL[s:m.start()+150]
    if 'CreateInstance' in ctx or ('GetType' in ctx and 'Class' in ctx):
        print(ctx.replace('\n', ' | ')[-280:])
        print('---')
        break

print('### InitActionData? ###')
for m in re.finditer(r'\.method [^\n]*InitAction[^\n]*\n', IL):
    print('  ', m.group(0).strip()[:120])
