import pathlib

p = pathlib.Path(r'D:\AI_Work\CasesMod\src\CasesMod\CaseData.cs')
t = p.read_text(encoding='utf-8')
t = t.replace('B("buffCoffee", 8)', 'B("twitch_buffLearner", 8)')
t = t.replace('B("buffMegaCrush", 7)', 'B("twitch_buffLooter", 7)')
t = t.replace('B("buffMegaCrush", 6), B("buffBeer", 5)', 'B("twitch_buffXPGain", 6), B("twitch_buffHarvester", 5)')
p.write_text(t, encoding='utf-8')
print('buff swap ok:', 'twitch_buffXPGain' in t, 'buffBeer' not in t.replace('BuffBeer', ''))
