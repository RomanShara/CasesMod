using System;
using System.Collections.Generic;

namespace CasesMod
{
	// Категория награды: используется и в GUI, и в сканере модовых предметов.
	public static class RewardCategory
	{
		public const string Weapon = "weapon";
		public const string Tool = "tool";
		public const string Armor = "armor";
		public const string Ammo = "ammo";
		public const string Consumable = "consumable";
		public const string Resource = "resource";
		public const string Mod = "mod";
		public const string Special = "special"; // skillpoints / buff
		public const string Loot = "loot";
		public const string Demolisher = "demolisher";       // 2.6: джекпот с подрывниками
	}

	// Одна запись пула наград. Kind: item | skillpoints | buff | horde | container | book | airdrop.
	public class RewardDef
	{
		public string Kind = "item";
		public string Name = "";
		public int Count = 1;
		public int Weight = 1;
		public string Category = RewardCategory.Consumable;
		public bool IsSpecial
		{
			get
			{
				return Kind == "skillpoints" || Kind == "buff" || Kind == "horde" ||
					Kind == "container" || Kind == "book" || Kind == "airdrop" || Kind == "demolisher";
			}
		}
	}

	// Один кейс: метаданные + собственный пул наград.
	public class CaseDef
	{
		public int Tier;                 // 1..5
		public string Id = "";           // Common / Uncommon / Rare / Legendary / Epic
		public string Token = "";        // caseToken*
		public string CaseItem = "";     // case*
		public int QualityMin = 1;       // качество выдаваемого предмета
		public int QualityMax = 1;
		public int ZombieChance = 0;     // % зомби-джекпота
		public int ZombieCount = 1;
		public string[] ZombiePool = new string[0];
		public int BoostChance = 0;      // % Magnitude Stats
		public readonly List<RewardDef> Rewards = new List<RewardDef>();
		public int TotalWeight;          // пересчитывается при валидации
		// 2.5: отдельный бросок поверх основного пула. Старые веса не трогаем,
		// поэтому шансы существующих наград остаются ровно теми же.
		public int ExtraChance;
		public readonly List<RewardDef> Extra = new List<RewardDef>();
		public int ExtraTotalWeight;

		public int RollQuality(System.Random rng)
		{
			int lo = Math.Max(1, Math.Min(QualityMin, QualityMax));
			int hi = Math.Max(lo, Math.Max(QualityMin, QualityMax));
			int q = hi <= lo ? lo : lo + rng.Next(hi - lo + 1);
			if (q < 1) q = 1;
			if (q > 6) q = 6;
			return q;
		}
	}

	// Каталог: ровно пять кейсов. Значения по умолчанию = утверждённый дизайн v1,
	// поверх них ложится CasesModConfig.xml (изменение без перекомпиляции DLL).
	public static class CaseCatalog
	{
		public static readonly string[] TierIds = { "Common", "Uncommon", "Rare", "Legendary", "Epic" };

		private static CaseDef[] cases;

		public static int Count { get { return 5; } }

		public static CaseDef[] All { get { EnsureDefaults(); return cases; } }

		public static CaseDef Get(int tier)
		{
			EnsureDefaults();
			if (tier < 1 || tier > 5) return null;
			return cases[tier - 1];
		}

		public static int TierOfToken(ItemStack stack)
		{
			try
			{
				if (stack == null || stack.IsEmpty()) return 0;
				int t = stack.itemValue.type;
				for (int i = 0; i < cases.Length; i++)
				{
					var iv = ItemClass.GetItem(cases[i].Token, false);
					if (iv != null && !iv.IsEmpty() && iv.type == t) return i + 1;
				}
				return 0;
			}
			catch { return 0; }
		}

		public static UnityEngine.Color TierColor(int tier)
		{
			switch (tier)
			{
				case 1: return new UnityEngine.Color(0.78f, 0.78f, 0.80f);
				case 2: return new UnityEngine.Color(0.30f, 0.82f, 0.36f);
				case 3: return new UnityEngine.Color(0.26f, 0.56f, 1.00f);
				case 4: return new UnityEngine.Color(1.00f, 0.76f, 0.20f);
				default: return new UnityEngine.Color(0.72f, 0.32f, 1.00f);
			}
		}

		// --- значения по умолчанию (дизайн v1, проверенный аудитом) ---
		private static void EnsureDefaults()
		{
			if (cases != null) return;
			cases = new CaseDef[5];
			for (int i = 0; i < 5; i++)
			{
				int tier = i + 1;
				cases[i] = new CaseDef
				{
					Tier = tier,
					Id = TierIds[i],
					Token = "caseToken" + TierIds[i],
					CaseItem = "case" + TierIds[i],
					// Качество по ТЗ: T1 -> T1-T2, T2 -> T3, T3 -> T4, T4 -> T5, T5 -> T6
					QualityMin = tier == 1 ? 1 : tier + 1,
					QualityMax = tier == 1 ? 2 : tier + 1,
					ZombieChance = new[] { 15, 12, 10, 10, 8 }[i],
					// 2.0: джекпот должен быть угрозой, а не помехой. Было 2/4/4/6/6,
					// на эпическом кейсе шесть зомби снимались одним магазином.
					// Множитель сверху: Zombie countMultiplier.
					ZombieCount = new[] { 4, 7, 11, 15, 20 }[i],
					BoostChance = new[] { 5, 15, 25, 40, 60 }[i],
					ZombiePool = ZombiePools[i],
					ExtraChance = new[] { 12, 14, 16, 18, 20 }[i],
				};
			}
			FillDefaultRewards(cases[0], DefaultTier1);
			FillDefaultRewards(cases[1], DefaultTier2);
			FillDefaultRewards(cases[2], DefaultTier3);
			FillDefaultRewards(cases[3], DefaultTier4);
			FillDefaultRewards(cases[4], DefaultTier5);
			for (int i = 0; i < 5; i++) FillDefaultExtra(cases[i], DefaultExtra[i]);
			foreach (var c in cases) { Recalc(c); RecalcExtra(c); }
		}

		// 2.5: один POI-сундук, один сейф и книга своего тира на каждый кейс.
		// В EPIC вместо книги четвёртого тира добавляется оригинальный AirDrop.
		// Имена блоков сверены с blocks.xml V3.4: у каждого есть TEFeatureStorage
		// и свой LootList, иначе ящик встал бы пустым.
		// cntLootChestHeroInsecureT3 не существует, третий тир это cntLootChestHeroInsecure.
		private static readonly string[][] DefaultExtra =
		{
			new[] { "container:cntLootChestHeroInsecureT1:50", "container:cntWallSafeInsecure:30", "book:1:20" },
			new[] { "container:cntLootChestHeroInsecureT2:45", "container:cntWallSafeInsecure:30", "book:2:25" },
			new[] { "container:cntLootChestHeroInsecure:45", "container:cntGunSafeInsecure:30", "book:3:25" },
			new[] { "container:cntHardenedChestInsecure:45", "container:cntGunSafeInsecure:30", "book:4:25" },
			new[] { "container:cntHardenedChestInsecureT5:45", "container:cntGunSafeInsecure:25", "airdrop:sc_General:20", "book:5:10" },
		};

		private static void FillDefaultExtra(CaseDef c, string[] rows)
		{
			c.Extra.Clear();
			foreach (string row in rows)
			{
				string[] p = row.Split(':');
				if (p.Length != 3) continue;
				int w;
				if (!int.TryParse(p[2], out w)) continue;
				c.Extra.Add(new RewardDef
				{
					Kind = p[0], Name = p[1], Weight = w,
					Category = RewardCategory.Loot,
				});
			}
		}

		private static readonly string[][] ZombiePools =
		{
			new[] { "zombieArlene" },
			new[] { "zombieArlene", "zombieBoe" },
			new[] { "zombieBoe", "zombieNurse", "zombieSpider" },
			new[] { "zombieArleneFeral", "zombieBoeFeral", "zombieMarlene" },
			new[] { "zombieArleneFeral", "zombieBoeFeral", "zombieSpider" },
		};

		private static void FillDefaultRewards(CaseDef c, object[][] rows)
		{
			c.Rewards.Clear();
			foreach (var row in rows)
				c.Rewards.Add(new RewardDef
				{
					Kind = (string)row[0],
					Name = (string)row[1],
					Count = (int)row[2],
					Weight = (int)row[3],
					Category = CategoryOf((string)row[1], (string)row[0]),
				});
		}

		public static string CategoryOf(string itemName, string kind)
		{
			if (kind == "skillpoints" || kind == "buff" || kind == "horde") return RewardCategory.Special;
			if (kind == "container" || kind == "book" || kind == "airdrop") return RewardCategory.Loot;
		if (kind == "demolisher") return RewardCategory.Demolisher;
			if (string.IsNullOrEmpty(itemName)) return RewardCategory.Consumable;
			string n = itemName.ToLowerInvariant();
			if (n.StartsWith("gun")) return RewardCategory.Weapon;
			if (n.StartsWith("meleewpn")) return RewardCategory.Weapon;
			if (n.StartsWith("meleetool")) return RewardCategory.Tool;
			if (n.StartsWith("armor")) return RewardCategory.Armor;
			if (n.StartsWith("ammo")) return RewardCategory.Ammo;
			if (n.StartsWith("mod")) return RewardCategory.Mod;
			if (n.StartsWith("resource")) return RewardCategory.Resource;
			if (n.StartsWith("food") || n.StartsWith("drug") || n.StartsWith("medical")) return RewardCategory.Consumable;
			return RewardCategory.Consumable;
		}

		// Категория по данным игры: тег weapon, DisplayType, группы креативного меню, имя.
		public static string CategoryOf(ItemClass ic, string itemName, string kind)
		{
			if (kind == "skillpoints" || kind == "buff" || kind == "horde") return RewardCategory.Special;
			if (kind == "container" || kind == "book" || kind == "airdrop") return RewardCategory.Loot;
		if (kind == "demolisher") return RewardCategory.Demolisher;
			if (ic != null)
			{
				try
				{
					if (ic.ItemTags.Test_AnySet(FastTags<TagGroup.Global>.Parse("weapon")))
						return RewardCategory.Weapon;
				}
				catch { }
				try
				{
					string dt = ic.DisplayType;
					if (!string.IsNullOrEmpty(dt))
					{
						string d = dt.ToLowerInvariant();
						if (d.StartsWith("mod")) return RewardCategory.Mod;
						if (d.Contains("repairtool")) return RewardCategory.Tool;
						if (d.StartsWith("armor") || d.StartsWith("clothing")) return RewardCategory.Armor;
						if (d.StartsWith("ammo")) return RewardCategory.Ammo;
						if (d.StartsWith("ranged") || d.StartsWith("melee") || d.StartsWith("drone")) return RewardCategory.Weapon;
						if (d.StartsWith("tool") || d == "simpletool" || d == "motortool" || d == "sewingkit") return RewardCategory.Tool;
						if (d.StartsWith("food") || d.StartsWith("water") || d.StartsWith("drink") ||
							d.StartsWith("drug") || d.StartsWith("medical")) return RewardCategory.Consumable;
					}
				}
				catch { }
				// Группы креативного меню: у модов это часто единственный признак категории.
				try
				{
					var groups = ic.Groups;
					if (groups != null)
					{
						bool ammo = false, tool = false, mod = false, armor = false, res = false, food = false;
						foreach (var g in groups)
						{
							if (string.IsNullOrEmpty(g)) continue;
							string gl = g.Trim().ToLowerInvariant();
							if (gl == "ranged weapons" || gl == "melee weapons") return RewardCategory.Weapon;
							if (gl == "ammo") ammo = true;
							else if (gl == "tools" || gl == "traps") tool = true;
							else if (gl == "mods") mod = true;
							else if (gl == "armor" || gl == "clothing") armor = true;
							else if (gl == "resources") res = true;
							else if (gl == "food" || gl == "cooking" || gl == "medical" || gl == "drinks") food = true;
						}
						if (tool) return RewardCategory.Tool;
						if (mod) return RewardCategory.Mod;
						if (armor) return RewardCategory.Armor;
						if (ammo) return RewardCategory.Ammo;
						if (res) return RewardCategory.Resource;
						if (food) return RewardCategory.Consumable;
					}
				}
				catch { }
			}
			return CategoryOf(itemName, kind);
		}

		public static void Recalc(CaseDef c)
		{
			int total = 0;
			foreach (var r in c.Rewards)
			{
				if (r.Weight < 0) r.Weight = 0;
				if (r.Count < 1) r.Count = 1;
				if (string.IsNullOrEmpty(r.Category)) r.Category = CategoryOf(r.Name, r.Kind);
				total += r.Weight;
			}
			c.TotalWeight = total;
			RecalcExtra(c);
		}

		public static void RecalcExtra(CaseDef c)
		{
			int total = 0;
			foreach (var r in c.Extra)
			{
				if (r.Weight < 0) r.Weight = 0;
				if (r.Count < 1) r.Count = 1;
				if (string.IsNullOrEmpty(r.Category)) r.Category = CategoryOf(r.Name, r.Kind);
				total += r.Weight;
			}
			c.ExtraTotalWeight = total;
		}

		// Базовые пулы по тирам: оружие, броня, моды, ресурсы.
		private static readonly object[][] DefaultTier1 = {
			new object[]{"item","ammo9mmBulletBall",40,26}, new object[]{"item","ammoShotgunShell",12,20},
			new object[]{"item","ammo9mmBulletHP",30,8},
			new object[]{"item","foodCanChili",3,14}, new object[]{"item","medicalBandage",3,14},
			new object[]{"item","resourceWood",150,12}, new object[]{"item","resourceScrapIron",80,12},
			new object[]{"item","resourceCloth",40,10}, new object[]{"item","resourceForgedIron",20,8},
			new object[]{"item","resourceCropAloeLeaf",10,6},
			new object[]{"item","gunHandgunT0PipePistol",1,8}, new object[]{"item","gunShotgunT0PipeShotgun",1,8},
			new object[]{"item","gunRifleT0PipeRifle",1,7}, new object[]{"item","gunMGT0PipeMachineGun",1,7},
			new object[]{"item","gunBowT0PrimitiveBow",1,7},
			new object[]{"item","meleeWpnClubT0WoodenClub",1,8}, new object[]{"item","meleeWpnBladeT0BoneKnife",1,8},
			new object[]{"item","meleeWpnSpearT0StoneSpear",1,6}, new object[]{"item","meleeWpnSledgeT0StoneSledgehammer",1,6},
			new object[]{"item","meleeWpnKnucklesT0LeatherKnuckles",1,6},
			new object[]{"item","meleeToolRepairT0StoneAxe",1,5}, new object[]{"item","meleeToolShovelT0StoneShovel",1,5},
			new object[]{"item","meleeToolRepairT1ClawHammer",1,6},
			new object[]{"item","armorPrimitiveHelmet",1,6}, new object[]{"item","armorPrimitiveOutfit",1,6},
			new object[]{"item","armorPrimitiveGloves",1,5}, new object[]{"item","armorPrimitiveBoots",1,5},
			new object[]{"item","modGunMagazineExtender",1,5}, new object[]{"item","modArmorStoragePocket",1,5},
			new object[]{"item","modMeleeWoodSplitter",1,5},
		};
		private static readonly object[][] DefaultTier2 = {
			new object[]{"item","gunHandgunT1Pistol",1,16}, new object[]{"item","gunShotgunT1DoubleBarrel",1,14},
			new object[]{"item","gunBowT1IronCrossbow",1,7},
			new object[]{"item","meleeWpnBladeT1HuntingKnife",1,10}, new object[]{"item","meleeWpnClubT1BaseballBat",1,10},
			new object[]{"item","meleeWpnSledgeT1IronSledgehammer",1,7}, new object[]{"item","meleeWpnKnucklesT1IronKnuckles",1,7},
			new object[]{"item","meleeWpnSpearT1IronSpear",1,7},
			new object[]{"item","meleeToolAxeT1IronFireaxe",1,8}, new object[]{"item","meleeToolShovelT1IronShovel",1,6},
			new object[]{"item","meleeToolPickT1IronPickaxe",1,6}, new object[]{"item","meleeToolSalvageT1Wrench",1,5},
			new object[]{"item","ammo9mmBulletBall",80,12}, new object[]{"item","ammoShotgunShell",24,8},
			new object[]{"item","ammoShotgunSlug",24,7}, new object[]{"item","ammo762mmBulletBall",60,7},
			new object[]{"item","resourceForgedIron",60,12}, new object[]{"item","resourceScrapPolymers",30,10},
			new object[]{"item","resourceDuctTape",15,8}, new object[]{"item","resourceMechanicalParts",15,8},
			new object[]{"item","resourceGunPowder",100,8},
			new object[]{"item","drugPainkillers",2,6}, new object[]{"item","medicalFirstAidKit",2,4},
			new object[]{"item","modGunMagazineExtenderSchematic",1,5}, new object[]{"item","modGunReflexSightSchematic",1,3},
			new object[]{"item","armorAthleticHelmet",1,6}, new object[]{"item","armorPreacherOutfit",1,6},
			new object[]{"item","armorEnforcerHelmet",1,5}, new object[]{"item","armorEnforcerOutfit",1,5},
			new object[]{"item","modGunScopeSmall",1,5}, new object[]{"item","modArmorPlatingBasic",1,5},
			new object[]{"item","modMeleeSerratedBlade",1,5},
		};
		private static readonly object[][] DefaultTier3 = {
			new object[]{"item","gunRifleT1HuntingRifle",1,14}, new object[]{"item","gunMGT1AK47",1,12},
			new object[]{"item","meleeWpnBladeT3Machete",1,10}, new object[]{"item","meleeWpnKnucklesT3SteelKnuckles",1,7},
			new object[]{"item","meleeWpnSledgeT1IronSledgehammer",1,6},
			new object[]{"item","meleeToolAxeT2SteelAxe",1,8}, new object[]{"item","meleeToolPickT2SteelPickaxe",1,8},
			new object[]{"item","meleeToolSalvageT2Ratchet",1,6}, new object[]{"item","meleeToolShovelT2SteelShovel",1,6},
			new object[]{"item","meleeWpnSpearT1IronSpear",1,6},
			new object[]{"item","ammo762mmBulletBall",80,12}, new object[]{"item","ammo762mmBulletHP",80,8},
			new object[]{"item","resourceForgedSteel",40,12}, new object[]{"item","resourceScrapPolymers",40,9},
			new object[]{"item","resourceMechanicalParts",25,9}, new object[]{"item","resourceElectricParts",25,9},
			new object[]{"item","resourceSpring",15,8}, new object[]{"item","resourceGunPowder",150,8},
			new object[]{"skillpoints","",1,10}, new object[]{"skillpoints","",2,5},
			new object[]{"buff","twitch_buffLearner",1,8},
			new object[]{"item","modGunSoundSuppressorSilencerSchematic",1,4}, new object[]{"item","meleeToolAxeT1IronFireaxe",1,3},
			new object[]{"item","armorFarmerHelmet",1,6}, new object[]{"item","armorScavengerOutfit",1,6},
			new object[]{"item","armorRangerHelmet",1,5}, new object[]{"item","armorRogueOutfit",1,5},
			new object[]{"item","modGunReflexSight",1,5}, new object[]{"item","modArmorPlatingReinforced",1,5},
			new object[]{"item","modMeleeFortifyingGrip",1,5},
		};
		private static readonly object[][] DefaultTier4 = {
			new object[]{"item","gunHandgunT2Magnum44",1,13}, new object[]{"item","gunShotgunT2PumpShotgun",1,12},
			new object[]{"item","gunRifleT2LeverActionRifle",1,11}, new object[]{"item","gunHandgunT3SMG5",1,9},
			new object[]{"item","gunBowT3CompoundCrossbow",1,8},
			new object[]{"item","meleeWpnBatonT2StunBaton",1,9}, new object[]{"item","meleeWpnClubT3SteelClub",1,8},
			new object[]{"item","meleeWpnKnucklesT3SteelKnuckles",1,7},
			new object[]{"item","meleeToolSalvageT2Ratchet",1,6}, new object[]{"item","meleeToolSalvageT3ImpactDriver",1,6},
			new object[]{"item","ammo762mmBulletBall",150,10}, new object[]{"item","ammo44MagnumBulletHP",80,7},
			new object[]{"item","resourceForgedSteel",80,12}, new object[]{"item","resourceScrapPolymers",60,10},
			new object[]{"item","resourceOilShale",60,8}, new object[]{"item","resourceElectricParts",40,8},
			new object[]{"item","resourceLegendaryParts",2,5},
			new object[]{"skillpoints","",2,10}, new object[]{"skillpoints","",4,4},
			new object[]{"buff","twitch_buffLooter",1,7},
			new object[]{"item","modGunMagazineExtenderSchematic",1,5}, new object[]{"item","modGunScopeMediumSchematic",1,3},
			new object[]{"item","gunMGT1AK47",1,4},
			new object[]{"item","armorCommandoHelmet",1,6}, new object[]{"item","armorBikerOutfit",1,6},
			new object[]{"item","armorRaiderHelmet",1,5}, new object[]{"item","armorLumberjackOutfit",1,5},
			new object[]{"item","modGunScopeMedium",1,5}, new object[]{"item","modArmorMuffledConnectors",1,5},
			new object[]{"item","modMeleeFiremansAxeMod",1,5},
		};
		private static readonly object[][] DefaultTier5 = {
			new object[]{"item","gunMGT3M60",1,12}, new object[]{"item","gunRifleT3SniperRifle",1,11},
			new object[]{"item","gunShotgunT3AutoShotgun",1,10}, new object[]{"item","gunHandgunT3DesertVulture",1,9},
			new object[]{"item","gunExplosivesT3RocketLauncher",1,8}, new object[]{"item","gunBowT3CompoundBow",1,7},
			new object[]{"item","meleeWpnSledgeT3SteelSledgehammer",1,8}, new object[]{"item","meleeWpnSpearT3SteelSpear",1,7},
			new object[]{"item","meleeWpnKnucklesT3SteelKnuckles",1,6},
			new object[]{"item","meleeToolAxeT3Chainsaw",1,6}, new object[]{"item","meleeToolPickT3Auger",1,5},
			new object[]{"item","meleeToolSalvageT3ImpactDriver",1,5},
			new object[]{"item","ammo762mmBulletBall",250,9}, new object[]{"item","ammoRocketHE",5,6},
			new object[]{"item","resourceForgedSteel",150,12}, new object[]{"item","resourceForgedIron",200,10},
			new object[]{"item","resourceScrapPolymers",120,8}, new object[]{"item","resourceGunPowder",300,8},
			new object[]{"item","resourceLegendaryParts",5,6},
			new object[]{"skillpoints","",3,10}, new object[]{"skillpoints","",5,5},
			new object[]{"buff","twitch_buffXPGain",1,6}, new object[]{"buff","twitch_buffHarvester",1,5},
			// Бродячая орда: штатное событие игры (AIDirectorWanderingHordeComponent),
			// вес 15 при сумме ~236 (плюс ~225 от сканера) даёт около 3 % на прокрут.
			new object[]{"horde","",1,24},
			// Джекпот «Демолишер»: 10 подрывников вокруг игрока. Редкий, но весомый.
			new object[]{"demolisher","",10,10},
			new object[]{"item","modGunMagazineExtenderSchematic",1,3}, new object[]{"item","modGunScopeLargeSchematic",1,2},
			new object[]{"item","armorNomadHelmet",1,6}, new object[]{"item","armorMinerOutfit",1,6},
			new object[]{"item","armorAssassinHelmet",1,5}, new object[]{"item","armorAssassinOutfit",1,5},
			new object[]{"item","modGunScopeLarge",1,5}, new object[]{"item","modArmorQuadStoragePocket",1,5},
			new object[]{"item","modMeleeTemperedBlade",1,5},
		};
	}
}
