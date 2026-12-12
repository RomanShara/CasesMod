import pathlib, re

mitems = pathlib.Path(r'D:\AI_Work\CasesMod\mod\Zzzzzzzzzzzzzzzz_CasesMod\Config\items.xml').read_text(encoding='utf-8', errors='replace')
q = chr(34)
mnames = re.findall(r'<item name=' + q + r'([^' + q + r']+)' + q, mitems)
print(len(mnames))
for n in mnames:
    print(' ', n)
