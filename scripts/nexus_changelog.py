import pathlib

p = pathlib.Path(r'D:\AI_Work\CasesMod\docs\CHANGELOG.md')
t = p.read_text(encoding='utf-8')
entry = (
    '## NEXUS-PACK (12.10.2026): posters, banners, description\n'
    '- nexus/: header-1400x400.png + header-anim-1400x400.gif (2.7MB), '
    '3 posters 1920x1080 (tokens/cases/howto), description-nexus.txt (EN+RU).\n'
    '- Facts verified vs mod: tiers, case crafting Common..Legendary + Epic boss-only, '
    'tokens loot/craft, token Use + /case, jackpot, magnitude, mod scanner.\n\n'
)
p.write_text(entry + t, encoding='utf-8')
print('ok')
