import xml.etree.ElementTree as ET

t = ET.parse(r'G:\7 Days to Die (2024)\7 Days To Die\Mods\NewGenesis7DAYS\Config\items.xml')
for name in ['nsGodSteelBlade', 'nsWGSBlade', 'nsToolNatagama', 'nsCoreKnife']:
    for item in t.getroot().iter('item'):
        if item.get('name') == name:
            print('=' * 20, name)
            for p in item.iter('property'):
                print('  ', p.get('name'), '=', (p.get('value') or '')[:80])
            break
