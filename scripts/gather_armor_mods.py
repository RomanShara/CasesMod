# -*- coding: utf-8 -*-
"""Сбор данных для добавления брони и item-модов в пулы кейсов.
Печатает: наборы брони (4 слота), TraderStageTemplate, EconomicValue, качество;
item-моды по TraderStageTemplate.
"""
import pathlib, re, collections

GAME = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die')
ITEMS = (GAME / 'Data/Config/items.xml').read_text(encoding='utf-8', errors='replace')
MODS = (GAME / 'Data/Config/item_modifiers.xml').read_text(encoding='utf-8', errors='replace')

def props(block):
    return {m.group(1): m.group(2) for m in
            re.finditer(r'<property name="([^"]+)"\s+value="([^"]*)"', block)}

# ---------- броня ----------
print('=== БРОНЯ: наборы по слотам ===')
armor = {}
for m in re.finditer(r'<item\s+name="(armor[^"]+)"\s*>', ITEMS):
    name = m.group(1)
    end = ITEMS.find('</item>', m.end())
    blk = ITEMS[m.end():end]
    p = props(blk)
    tags = p.get('Tags', '')
    if 'armor' not in tags and 'armor' not in p.get('EquipSlot', '').lower():
        continue
    armor[name] = {
        'slot': p.get('EquipSlot', '?'),
        'group': p.get('ArmorGroup', '?'),
        'stage': p.get('TraderStageTemplate', '?'),
        'econ': p.get('EconomicValue', '?'),
        'qmin': p.get('QualityMin', '?'),
        'qmax': p.get('QualityMax', '?'),
        'extends': p.get('Extends', '?'),
        'tags': tags,
    }
print('всего брони:', len(armor))
groups = collections.defaultdict(list)
for n, d in armor.items():
    groups[(d['group'], d['stage'], d['econ'])].append((n, d['slot']))
for k in sorted(groups, key=lambda x: (str(x[1]), str(x[0]))):
    print('  group=%-26s stage=%-14s econ=%-7s -> %s' %
          (k[0], k[1], k[2], ', '.join(sorted(s for _n, s in groups[k]))))
    print('        %s' % ', '.join(sorted(n for n, _s in groups[k])))

# ---------- item-моды ----------
print('\n=== ITEM-МОДЫ по TraderStageTemplate ===')
mods = {}
for m in re.finditer(r'<item_modifier\s+name="([^"]+)"[^>]*>', MODS):
    name = m.group(1)
    end = MODS.find('</item_modifier>', m.end())
    blk = MODS[m.end():end]
    p = props(blk)
    if name.endswith('Master'):
        continue
    mods[name] = {
        'stage': p.get('TraderStageTemplate', '(нет)'),
        'econ': p.get('EconomicValue', '?'),
        'install': m.group(0),
        'unlocked': p.get('UnlockedBy', '?'),
        'qmin': p.get('QualityMin', '?'),
    }
print('всего модов (без *Master):', len(mods))
bystage = collections.defaultdict(list)
for n, d in mods.items():
    bystage[d['stage']].append((n, d['econ']))
for s in sorted(bystage):
    print('\n  --- stage=%s (%d) ---' % (s, len(bystage[s])))
    for n, e in sorted(bystage[s]):
        print('      %-42s econ=%s' % (n, e))

print('\n=== есть ли QualityMin у модов/брони ===')
print('  в item_modifiers.xml QualityMin:', MODS.count('name="QualityMin"'))
print('  в items.xml QualityMin:', ITEMS.count('name="QualityMin"'))
