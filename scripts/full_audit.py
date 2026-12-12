import pathlib, re, xml.etree.ElementTree as ET

GAME = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die')
MOD = GAME / 'Mods' / 'Zzzzzzzzzzzzzzzz_CasesMod'
VAN = (GAME / '7DaysToDie_Data' / '..' / 'Data' / 'Config').resolve()
rep = []
ok = True

def check(name, cond, extra=''):
    global ok
    rep.append(('OK  ' if cond else 'FAIL') + ' ' + name + (' ' + extra if extra else ''))
    if not cond:
        ok = False

src = ''
for _f in sorted((pathlib.Path(r'D:\AI_Work\CasesMod\src\CasesMod')).glob('*.cs')):
    try:
        src += _f.read_text(encoding='utf-8') + chr(10)
    except Exception:
        pass

vitems = (VAN / 'items.xml').read_text(encoding='utf-8', errors='replace')

for f in ['items.xml', 'recipes.xml', 'loot.xml']:
    try:
        ET.parse(str(MOD / 'Config' / f))
        check('XML ' + f, True)
    except Exception as e:
        check('XML ' + f, False, str(e)[:100])

vanilla_loot = (VAN / 'loot.xml').read_text(encoding='utf-8', errors='replace')
for g in ['groupSmallSafeLoot', 'groupBuriedTreasure', 'groupGunSafeSecure',
          'groupZpackBoss01', 'groupZpackBoss02', 'groupZpackBoss03', 'groupZpackBoss04']:
    check('lootgroup ' + g, ('<lootgroup name="' + g + '"') in vanilla_loot)

mitems = (MOD / 'Config' / 'items.xml').read_text(encoding='utf-8', errors='replace')
mnames = re.findall(r'<item name="([^"]+)"', mitems)
check('предметов мода: 10', len(mnames) == 10, str(len(mnames)))

STOPWORDS = set(['gun', 'melee', 'ammo', 'mod', 'drug', 'medical', 'food', 'resource',
                 'tool', 'buff', 'meleetool', 'meleewpn', 'zombieChance', 'zombieCount', 'zombiePool'])
strs = sorted(set(re.findall(r'"((?:gun|melee|ammo|mod|drug|medical|food|resource|tool|backpack|casino|buff)[A-Za-z0-9]*)"', src)))
itemlike = sorted(s for s in strs if s not in STOPWORDS and not s.startswith('buff'))
missing_items = [n for n in itemlike if ('<item name="' + n + '"') not in vitems]
check('предметы C# в ванилле: %d' % len(itemlike), not missing_items, 'нет: ' + str(missing_items))

mrec = (MOD / 'Config' / 'recipes.xml').read_text(encoding='utf-8', errors='replace')
ingrs = sorted(set(re.findall(r'<ingredient name="([^"]+)"', mrec)))
own = set(mnames)
missing_ing = [n for n in ingrs if n not in own and ('<item name="' + n + '"') not in vitems]
check('ингредиенты ок: %d' % len(ingrs), not missing_ing, 'нет: ' + str(missing_ing))

vbuff = (VAN / 'buffs.xml').read_text(encoding='utf-8', errors='replace')
bstrs = sorted(set(re.findall(r'"((?:buff|twitch_)[A-Za-z0-9]*)"', src)) - STOPWORDS)
missing_b = [b for b in bstrs if ('<buff name="' + b + '"') not in vbuff]
check('баффы C# в ванилле: %d' % len(bstrs), not missing_b, 'нет: ' + str(missing_b))

vec = (VAN / 'entityclasses.xml').read_text(encoding='utf-8', errors='replace')
zs = set()
for m in re.finditer(r'"(zombie[A-Z][A-Za-z]*)"', src):
    if m.group(1) not in ('zombieChance', 'zombieCount', 'zombiePool'):
        zs.add(m.group(1))
missing_z = [z for z in sorted(zs) if ('<entity_class name="' + z + '"') not in vec]
check('зомби C# в ванилле: %d' % len(zs), not missing_z, 'нет: ' + str(missing_z))

loc = (MOD / 'Config' / 'Localization.csv').read_text(encoding='utf-8', errors='replace')
loc_keys = set(re.findall(r'^([A-Za-z0-9_]+),', loc, re.M))
need = set(mnames)
need.update(['caseTokenCommonDesc', 'caseCommonDesc', 'caseTokenUncommonDesc', 'caseUncommonDesc',
             'caseTokenRareDesc', 'caseRareDesc', 'caseTokenLegendaryDesc', 'caseLegendaryDesc',
             'caseTokenEpicDesc', 'caseEpicDesc'])
used_loc = sorted(set(re.findall(r'Loc\("([^"]+)"\)', src)))
need.update(u for u in used_loc)
missing_l = sorted(k for k in need if k not in loc_keys)
check('ключи локализации: %d need / %d used' % (len(need), len(used_loc)), not missing_l, 'нет: ' + str(missing_l))

for ic in ['casinoCoin', 'treasureQuestMaster']:
    check('иконка ' + ic, ('<item name="' + ic + '"') in vitems)

m_tiers = re.search(r'TierIds\s*=\s*\{([^}]*)\}', src)
tier_ids = re.findall(r'"([^"]+)"', m_tiers.group(1)) if m_tiers else []
check('TierIds ровно 5', len(tier_ids) == 5, str(tier_ids))
want = ['caseToken' + t for t in tier_ids] + ['case' + t for t in tier_ids]
missing_cs = [n for n in want if n not in mnames]
check('10 имён (TierIds) в XML', not missing_cs, 'нет: ' + str(missing_cs))

out = chr(10).join(rep) + chr(10) + ('ИТОГ: ВСЁ ЧИСТО' if ok else 'ИТОГ: ЕСТЬ FAIL')
pathlib.Path(r'D:\AI_Work\CasesMod\docs\audit-full.txt').write_text(out, encoding='utf-8')
print(out)
