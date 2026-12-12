# -*- coding: utf-8 -*-
"""Проверка кандидатов в пулы: броня и item-моды."""
import pathlib, re

GAME = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die')
ITEMS = (GAME / 'Data/Config/items.xml').read_text(encoding='utf-8', errors='replace')
MODS = (GAME / 'Data/Config/item_modifiers.xml').read_text(encoding='utf-8', errors='replace')

ARMOR = ['armorPrimitiveHelmet', 'armorPrimitiveOutfit',
         'armorAthleticHelmet', 'armorPreacherOutfit',
         'armorFarmerHelmet', 'armorScavengerOutfit',
         'armorCommandoHelmet', 'armorMinerOutfit',
         'armorMarauderHelmet', 'armorCrimsonWarlordOutfit']
MODSEL = ['modGunMagazineExtender', 'modArmorStoragePocket',
          'modGunScopeSmall', 'modArmorPlatingBasic',
          'modGunReflexSight', 'modArmorPlatingReinforced', 'modMeleeWeightedHead',
          'modGunScopeMedium', 'modArmorMuffledConnectors', 'modMeleeSerratedBlade',
          'modGunScopeLarge', 'modArmorQuadStoragePocket', 'modMeleeDiamondTip']

print('=== БРОНЯ ===')
for n in ARMOR:
    m = re.search(r'<item\s+name="%s"\s*>' % re.escape(n), ITEMS)
    if not m:
        print('  %-32s НЕ НАЙДЕН' % n); continue
    end = ITEMS.find('</item>', m.end())
    blk = ITEMS[m.end():end]
    p = {k.group(1): k.group(2) for k in re.finditer(r'<property name="([^"]+)"\s+value="([^"]*)"', blk)}
    print('  %-32s slot=%-6s CM=%-8s econ=%-6s qmin=%-3s qmax=%-3s extends=%s' %
          (n, p.get('EquipSlot', '?'), p.get('CreativeMode', '(нет)'),
           p.get('EconomicValue', '?'), p.get('QualityMin', '-'), p.get('QualityMax', '-'),
           p.get('Extends', '?')))

print('\n=== ITEM-МОДЫ ===')
for n in MODSEL:
    m = re.search(r'<item_modifier\s+name="%s"\s*[^>]*>' % re.escape(n), MODS)
    if not m:
        print('  %-34s НЕ НАЙДЕН' % n); continue
    end = MODS.find('</item_modifier>', m.end())
    blk = MODS[m.end():end]
    p = {k.group(1): k.group(2) for k in re.finditer(r'<property name="([^"]+)"\s+value="([^"]*)"', blk)}
    print('  %-34s CM=%-8s econ=%-6s qmin=%-3s stage=%s' %
          (n, p.get('CreativeMode', '(нет)'), p.get('EconomicValue', '?'),
           p.get('QualityMin', '-'), p.get('TraderStageTemplate', '-')))

print('\n=== QualityMin/Max в item_modifiers.xml: у кого ===')
for m in re.finditer(r'<item_modifier\s+name="([^"]+)"[^>]*>(.*?)</item_modifier>', MODS, re.S):
    if 'QualityMin' in m.group(2):
        q = re.search(r'<property name="QualityM[in|ax]+"\s+value="([^"]*)"', m.group(2))
        print('   ', m.group(1), '->', re.findall(r'<property name="QualityM\w+"\s+value="([^"]*)"', m.group(2)))

print('\n=== ItemClassModifier extends ===')
import pathlib as _p
IL = _p.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(encoding='utf-8', errors='replace')
i = IL.find('.class public auto ansi beforefieldinit ItemClassModifier')
print('  ', IL[i:i + 200].replace('\n', ' '))
