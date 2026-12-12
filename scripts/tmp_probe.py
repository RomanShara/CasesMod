import xml.etree.ElementTree as ET
import glob

for f in glob.glob(r'G:\7 Days to Die (2024)\7 Days To Die\Mods\*\Config\items.xml'):
    try:
        t = ET.parse(f)
    except Exception:
        continue
    found = [i.get('name') for i in t.getroot().iter('item')
             if (i.get('name') or '').startswith(('nsGodSteel', 'nsWGSBlade', 'nsGunTownHunter'))][:4]
    if found:
        print(f.split('Mods')[1][:40], found)
