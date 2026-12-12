import pathlib

items = pathlib.Path(r'G:\7 Days to Die (2024)\7 Days To Die\Data\Config\items.xml').read_text(encoding='utf-8', errors='replace')

cands = ['resourceForgedIron', 'resourceForgedSteel', 'resourceDiamond', 'resourceDuctTape',
         'resourceMilitaryFiber', 'resourceElectronicParts', 'resourceCasinoCoin',
         'gunHandgunT0Pistol', 'gunShotgunT0PipeShotgun', 'gunShotgunT1PumpShotgun',
         'gunRifleT0HuntingRifle', 'gunRifleT2AK47', 'gunMachinegunT3M60',
         'gunRifleT3SniperRifle', 'gunShotgunT3AutoShotgun', 'gunHandgunT2Magnum44',
         'ammo9mmBullet', 'ammo762mmBullet', 'ammoShotgunShell', 'ammo44MagnumBullet',
         'ammoArrowStone', 'drugBandage', 'drugFirstAidKit', 'foodCanChili',
         'toolStoneAxe', 'toolFireaxeIron', 'toolPickaxeSteel',
         'modGunBarrelExtender', 'modGunMagExtender', 'modArmorPocket',
         'backpackSmall', 'casinoCoin']
for c in cands:
    print(('OK  ' if ('<item name="' + c + '"') in items else 'НЕТ '), c)
