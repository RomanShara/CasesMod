import pathlib, re

t = pathlib.Path(r'D:\AI_Work\CasesMod\docs\ngui\UISprite.decompiled.cs').read_text(encoding='utf-8', errors='replace')
i = t.find('UpdateUVs')
print(t[i:i + 2500] if i >= 0 else 'НЕТ UpdateUVs')
