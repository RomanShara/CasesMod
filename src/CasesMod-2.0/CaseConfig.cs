using System;
using System.Collections.Generic;
using System.Globalization;
using System.Xml;

namespace CasesMod
{
	// Загрузка и валидация CasesModConfig.xml (корень мода).
	// При любой ошибке остаются безопасные значения по умолчанию, мод не падает.
	public static class CaseConfig
	{
		public const string FileName = "CasesModConfig.xml";

		public static bool Enabled = true;
		// Нативное окно XUi (Config/XUi_InGame). false: старый IMGUI-оверлей.
		public static bool NativeUi = true;
		public static bool Debug;
		public static float AnimDuration = 4.5f;
		public static int StripCells = 31;
		public static int StopIndex = 20;
		// 3.0: быстрый показ результата и ручной пропуск анимации.
		public static bool AllowSkip = true;
		public static bool FastOpen = false;
		// Ротация контрактов: каждые N часов (1..24), а не при запуске мира.
		public static int ContractRotationHours = 1;

		// зомби-джекпот
		public static float ZombieDistMin = 8f;
		public static float ZombieDistMax = 15f;
		public static string ConsolidationItem = "ammo9mmBulletBall";
		public static int ConsolidationCount = 20;
		// Множитель числа зомби: итог = round(zombieCount * countMultiplier).
		public static float ZombieCountMultiplier = 1f;
		// Бродячая орда в EPIC-кейсе. Событие запускает штатный
		// AIDirectorWanderingHordeComponent (то же, что ванильная команда
		// «spawnwandering h»), то есть орда настоящая, а не набор одиночных зомби.
		public static bool HordeEnabled = true;

		// Magnitude Stats
		public static bool MagnitudeEnabled = true;

		// Звук рулетки: клипы из папки мода, громкость общая на все события.
		public static bool SoundEnabled = true;
		public static float SoundVolume = 0.8f;

		// 3.0: серверный прогресс, история, коллекция и мягкая pity.
		public static bool ProgressEnabled = true;
		public static int HistoryLimit = 20;
		public static bool PityEnabled = false;
		public static int PityThreshold = 10;
		public static float PityStep = 0.15f;
		public static float PityMaxMult = 4f;
		public static int PityRareWeightMax = 5;

		// 3.0: объявления в чат. На сервере их отправляет только владелец мира.
		public static bool AnnounceEnabled = true;
		public static bool AnnounceEpic = true;
		public static bool AnnounceLegendary = false;
		public static bool AnnounceDemolisher = true;
		public static bool AnnounceHorde = true;
		public static bool AnnounceZombie = false;

		// 3.0: обмен жетонов и кейсов. Коэффициенты не зашиты в код команд.
		public static int ExchangeTokensPerCase = 3;
		public static int ExchangeCasesPerUpgrade = 3;

		// 2.6: шансы жетонов и кейсов в мировом луте, доли от 0 до 1.
		// Значения по умолчанию повторяют Config/loot.xml: если патч не поднялся,
		// игрок всё равно получает сбалансированный профиль, а не старый поток.
		public static readonly Dictionary<string, float> LootChances =
			new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
		// Рабочая копия лежит в папке сохранения: она переживает обновление мода.
		// Файл в Config мода служит только начальными значениями.
		public static string WorldLootPath = "";
		private static readonly string[][] WorldLootAttrs =
		{
			new[] { "tokenCommon", "caseTokenCommon" },
			new[] { "tokenUncommon", "caseTokenUncommon" },
			new[] { "caseCommon", "caseCommon" },
			new[] { "caseUncommon", "caseUncommon" },
			new[] { "tokenRare", "caseTokenRare" },
			new[] { "caseRare", "caseRare" },
			new[] { "tokenLegendary", "caseTokenLegendary" },
			new[] { "caseLegendary", "caseLegendary" },
			new[] { "tokenEpic", "caseTokenEpic" },
			new[] { "caseEpic", "caseEpic" },
		};
		private static readonly Dictionary<string, float> DefaultLootChances =
			new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase)
		{
			{ "caseTokenCommon", 0.08f },
			{ "caseTokenUncommon", 0.0525f },
			{ "caseCommon", 0.0425f },
			{ "caseUncommon", 0.025f },
			{ "caseTokenRare", 0.11f },
			{ "caseRare", 0.05f },
			{ "caseTokenLegendary", 0.05f },
			{ "caseLegendary", 0.02f },
			{ "caseTokenEpic", 0.18f },
			{ "caseEpic", 0.08f },
		};

		// сканер модовых предметов
		public static bool ScannerEnabled = true;
		public static int ScannerDefaultWeight = 8;
		// Какая доля эффективного пула кейса отводится сканированным предметам, %.
		// Без этого сканер заваливает кейс: в сессии 1.1.5 он принимал 418 предметов,
		// из них 390 уходили в T3 и делали курируемые награды статистически незаметными.
		public static int ScannerShare = 50;
		// Жёсткий потолок числа сканированных записей на кейс (0 = без потолка).
		// Нужен потому, что вес не может быть меньше 1, и одним весом долю не удержать.
		public static int ScannerMaxPerCase = 120;
		public static string ScannerBlacklist =
			"admin,test,parts,quest,challenge,cnt,zpack,casemod_,sphere,candle,terrainmodeler,blockrepl";

		// Тир модового предмета по цене (EconomicValue), а не по тегу автора мода.
		public static bool ScoreTiering = true;
		// Верхние границы очков для тиров 1..4. Всё, что выше последней, идёт в тир 5.
		public static readonly int[] ScoreTiers = { 600, 2200, 6000, 15000 };
		// Множители за слова редкости в имени. Берётся МАКСИМУМ, а не произведение:
		// иначе "meleeToolAxeT4DiamondAxe" получает x4 и улетает в тир 5.
		public static readonly List<KeyValuePair<string, float>> RarityBoosts = new List<KeyValuePair<string, float>>
		{
			new KeyValuePair<string, float>("legend", 3f),
			new KeyValuePair<string, float>("t5", 3f),
			new KeyValuePair<string, float>("super", 2.5f),
			new KeyValuePair<string, float>("god", 2.5f),
			new KeyValuePair<string, float>("hero", 2.5f),
			new KeyValuePair<string, float>("ultra", 2.5f),
			new KeyValuePair<string, float>("t4", 2f),
			new KeyValuePair<string, float>("elite", 2f),
			new KeyValuePair<string, float>("diamond", 2f),
		};
		// Подъём верхушки категории на тир. Нужен, когда весь мод оценён в ванильных
		// рамках и тир 5 иначе остаётся пустым. Поднимаются только предметы, которые
		// уже стоят в тире 4, поэтому ни слабое, ни среднее в верхний кейс не попадает.
		public static readonly List<KeyValuePair<int, int>> PromoteTop = new List<KeyValuePair<int, int>>
		{
			new KeyValuePair<int, int>(5, 1),
		};

		public static readonly Dictionary<string, int> CategoryWeight = new Dictionary<string, int>
		{
			{ RewardCategory.Weapon, 10 }, { RewardCategory.Tool, 8 }, { RewardCategory.Armor, 8 },
			{ RewardCategory.Ammo, 6 }, { RewardCategory.Mod, 8 }, { RewardCategory.Consumable, 5 },
			{ RewardCategory.Resource, 4 },
		};
		// Сколько предметов выдавать за одно выпадение, по категории.
		public static readonly Dictionary<string, int> CategoryCount = new Dictionary<string, int>
		{
			{ RewardCategory.Ammo, 30 }, { RewardCategory.Resource, 50 },
		};
		// Правило тира по префиксу имени, проверяется до тега.
		public static readonly List<KeyValuePair<string, int>> TierRules = new List<KeyValuePair<string, int>>();
		// Тир по тегу класса брони: lightArmor 2, mediumArmor 3, heavyArmor 4.
		public static readonly List<KeyValuePair<string, int>> ClassTiers = new List<KeyValuePair<string, int>>
		{
			new KeyValuePair<string, int>("clothingT1", 1),
			new KeyValuePair<string, int>("clothingT2", 2),
			new KeyValuePair<string, int>("clothingT3", 3),
			new KeyValuePair<string, int>("lightArmor", 2),
			new KeyValuePair<string, int>("mediumArmor", 3),
			new KeyValuePair<string, int>("heavyArmor", 4),
		};
		// Тир по категории: последняя ступень перед ItemTechType. Нужна для
		// категорий, у которых нет ни T-тегов, ни тега класса: ресурсы и моды.
		public static readonly Dictionary<string, int> CategoryTier = new Dictionary<string, int>
		{
			{ RewardCategory.Resource, 1 }, { RewardCategory.Mod, 2 },
		};
		// переопределение тира по ItemTechType: T0/T1 -> кейс 1, T2 -> 2, T3 -> 3
		public static readonly Dictionary<string, int> TechTypeToCase = new Dictionary<string, int>
		{
			{ "T0", 1 }, { "T1", 1 }, { "T2", 2 }, { "T3", 3 },
		};
		public static readonly Dictionary<string, string> CategoryOverride = new Dictionary<string, string>();
		public static readonly Dictionary<string, int> CaseOverride = new Dictionary<string, int>();
		public static readonly Dictionary<string, int> WeightOverride = new Dictionary<string, int>();
		public static readonly HashSet<string> DisabledItems = new HashSet<string>();
		public static readonly HashSet<string> ForcedItems = new HashSet<string>();

		public static readonly List<string> Problems = new List<string>();
		public static string LoadedFrom = "(defaults)";

		public static void Load(string dir)
		{
			Problems.Clear();
			CaseContracts.ResetDefaults();
			if (string.IsNullOrEmpty(dir)) { Problems.Add("каталог мода не определён: взяты значения по умолчанию"); return; }
			string path = System.IO.Path.Combine(dir, FileName);
			if (!System.IO.File.Exists(path))
			{
				Problems.Add("нет файла " + FileName + ": взяты значения по умолчанию");
				return;
			}
			try
			{
				var doc = new XmlDocument();
				doc.Load(path);
				var root = doc.DocumentElement;
				if (root == null || root.Name != "CasesMod")
				{
					Problems.Add("корневой элемент должен быть <CasesMod>");
					return;
				}
				LoadedFrom = path;

				var g = Child(root, "General");
				if (g != null)
				{
					Enabled = Bool(g, "enabled", Enabled);
					NativeUi = Bool(g, "native", NativeUi);
					Debug = Bool(g, "debug", Debug);
					AnimDuration = Float(g, "animDuration", AnimDuration, 1f, 30f);
					StripCells = Int(g, "stripCells", StripCells, 9, 101);
					StopIndex = Int(g, "stopIndex", StopIndex, 1, 100);
					AllowSkip = Bool(g, "allowSkip", AllowSkip);
					FastOpen = Bool(g, "fastOpen", FastOpen);
					ContractRotationHours = Int(g, "contractRotationHours", ContractRotationHours, 1, 24);
					if (StopIndex >= StripCells) { Problems.Add("stopIndex >= stripCells: уменьшен"); StopIndex = StripCells - 1; }
				}

				var z = Child(root, "Zombie");
				if (z != null)
				{
					ZombieDistMin = Float(z, "distanceMin", ZombieDistMin, 2f, 60f);
					ZombieDistMax = Float(z, "distanceMax", ZombieDistMax, ZombieDistMin, 80f);
					ConsolidationItem = Str(z, "consolidationItem", ConsolidationItem);
					ConsolidationCount = Int(z, "consolidationCount", ConsolidationCount, 0, 9999);
					ZombieCountMultiplier = Float(z, "countMultiplier", ZombieCountMultiplier, 0.25f, 10f);
					HordeEnabled = Bool(z, "horde", HordeEnabled);
				}

				var m = Child(root, "Magnitude");
				if (m != null) MagnitudeEnabled = Bool(m, "enabled", MagnitudeEnabled);

				var snd = Child(root, "Sound");
				if (snd != null)
				{
					SoundEnabled = Bool(snd, "enabled", SoundEnabled);
					SoundVolume = Float(snd, "volume", SoundVolume, 0f, 1f);
				}

				var pr = Child(root, "Progress");
				if (pr != null)
				{
					ProgressEnabled = Bool(pr, "enabled", ProgressEnabled);
					HistoryLimit = Int(pr, "historyLimit", HistoryLimit, 5, 100);
				}

				var pity = Child(root, "Pity");
				if (pity != null)
				{
					PityEnabled = Bool(pity, "enabled", PityEnabled);
					PityThreshold = Int(pity, "threshold", PityThreshold, 1, 1000);
					PityStep = Float(pity, "step", PityStep, 0.01f, 5f);
					PityMaxMult = Float(pity, "maxMult", PityMaxMult, 1f, 100f);
					PityRareWeightMax = Int(pity, "rareWeightMax", PityRareWeightMax, 1, 1000);
				}

				var an = Child(root, "Announcements");
				if (an != null)
				{
					AnnounceEnabled = Bool(an, "enabled", AnnounceEnabled);
					AnnounceEpic = Bool(an, "epic", AnnounceEpic);
					AnnounceLegendary = Bool(an, "legendary", AnnounceLegendary);
					AnnounceDemolisher = Bool(an, "demolisher", AnnounceDemolisher);
					AnnounceHorde = Bool(an, "horde", AnnounceHorde);
					AnnounceZombie = Bool(an, "zombie", AnnounceZombie);
				}

				var ex = Child(root, "Exchange");
				if (ex != null)
				{
					ExchangeTokensPerCase = Int(ex, "tokensPerCase", ExchangeTokensPerCase, 1, 99);
					ExchangeCasesPerUpgrade = Int(ex, "casesPerUpgrade", ExchangeCasesPerUpgrade, 1, 99);
				}

				LoadWorldLoot(dir);

				var s = Child(root, "Scanner");
				if (s != null)
				{
					ScannerEnabled = Bool(s, "enabled", ScannerEnabled);
					ScannerDefaultWeight = Int(s, "defaultWeight", ScannerDefaultWeight, 1, 1000);
					ScannerShare = Int(s, "share", ScannerShare, 0, 90);
					ScannerMaxPerCase = Int(s, "maxPerCase", ScannerMaxPerCase, 0, 2000);
					ScannerBlacklist = Str(s, "blacklist", ScannerBlacklist).ToLowerInvariant();
					foreach (XmlNode n in s.ChildNodes)
					{
						if (n.NodeType != XmlNodeType.Element) continue;
						switch (n.Name)
						{
							case "Category":
								{
									string name = Attr(n, "name", "");
									if (!string.IsNullOrEmpty(name)) CategoryWeight[name.ToLowerInvariant()] = AttrInt(n, "weight", ScannerDefaultWeight);
									break;
								}
							case "Count":
								{
									string name = Attr(n, "category", "");
									int v = AttrInt(n, "value", 1);
									if (string.IsNullOrEmpty(name)) { Problems.Add("Count без category: пропущен"); break; }
									if (v < 1) { Problems.Add("Count category='" + name + "' value=" + v + " < 1: пропущен"); break; }
									CategoryCount[name.ToLowerInvariant()] = v;
									break;
								}
							case "TierRule":
								{
									string prefix = Attr(n, "prefix", "");
									int cse = AttrInt(n, "case", 0);
									if (string.IsNullOrEmpty(prefix)) { Problems.Add("TierRule без prefix: пропущен"); break; }
									if (cse < 1 || cse > 5) { Problems.Add("TierRule prefix='" + prefix + "' case=" + cse + " вне 1..5: пропущен"); break; }
									TierRules.Add(new KeyValuePair<string, int>(prefix.ToLowerInvariant(), cse));
									break;
								}
							case "ScoreTier":
								{
									int tier = AttrInt(n, "tier", 0);
									int max = AttrInt(n, "max", -1);
									if (tier < 1 || tier > 4) { Problems.Add("ScoreTier tier=" + tier + " вне 1..4: пропущен"); break; }
									if (max <= 0) { Problems.Add("ScoreTier tier=" + tier + " max=" + max + " <= 0: пропущен"); break; }
									ScoreTiers[tier - 1] = max;
									break;
								}
							case "Rarity":
								{
									string word = Attr(n, "word", "");
									float mult = Float(n, "mult", 2f, 1f, 10f);
									if (string.IsNullOrEmpty(word)) { Problems.Add("Rarity без word: пропущен"); break; }
									RarityBoosts.Add(new KeyValuePair<string, float>(word.ToLowerInvariant(), mult));
									break;
								}
							case "Promote":
								{
									int top = AttrInt(n, "top", 0);
									int add = AttrInt(n, "tiers", 0);
									if (top < 1 || top > 100) { Problems.Add("Promote top=" + top + " вне 1..100: пропущен"); break; }
									if (add < 1 || add > 4) { Problems.Add("Promote tiers=" + add + " вне 1..4: пропущен"); break; }
									PromoteTop.Add(new KeyValuePair<int, int>(top, add));
									break;
								}
							case "ClassTier":
								{
									string tag = Attr(n, "tag", "");
									int cse = AttrInt(n, "case", 0);
									if (string.IsNullOrEmpty(tag)) { Problems.Add("ClassTier без tag: пропущен"); break; }									if (cse < 1 || cse > 5) { Problems.Add("ClassTier tag='" + tag + "' case=" + cse + " вне 1..5: пропущен"); break; }
									ClassTiers.Add(new KeyValuePair<string, int>(tag, cse));
									break;
								}
							case "CategoryTier":
								{
									string name = Attr(n, "name", "");
									int cse = AttrInt(n, "case", 0);
									if (string.IsNullOrEmpty(name)) { Problems.Add("CategoryTier без name: пропущен"); break; }
									if (cse < 1 || cse > 5) { Problems.Add("CategoryTier name='" + name + "' case=" + cse + " вне 1..5: пропущен"); break; }
									CategoryTier[name.ToLowerInvariant()] = cse;
									break;
								}
							case "TechType":
								{
									string tt = Attr(n, "name", "");
									if (!string.IsNullOrEmpty(tt)) TechTypeToCase[tt.ToUpperInvariant()] = AttrInt(n, "case", 3);
									break;
								}
							case "Override":
								{
									string item = Attr(n, "item", "");
									if (string.IsNullOrEmpty(item)) { Problems.Add("Override без item: пропущен"); break; }
									string cat = Attr(n, "category", "");
									if (!string.IsNullOrEmpty(cat)) CategoryOverride[item] = cat.ToLowerInvariant();
									if (n.Attributes["case"] != null) CaseOverride[item] = AttrInt(n, "case", 3);
									if (n.Attributes["weight"] != null) WeightOverride[item] = AttrInt(n, "weight", ScannerDefaultWeight);
									if (n.Attributes["enabled"] != null && !AttrBool(n, "enabled", true)) DisabledItems.Add(item);
									if (n.Attributes["force"] != null && AttrBool(n, "force", false)) ForcedItems.Add(item);
									break;
								}
						}
					}
				}

				var cs = Child(root, "Cases");
				if (cs != null) LoadCases(cs);

				CaseContracts.Load(Child(root, "Contracts"));

				Validate();
			}
			catch (Exception ex)
			{
				Problems.Add("ошибка чтения " + FileName + ": " + ex.Message + ": взяты значения по умолчанию");
			}
		}

		private static void LoadCases(XmlNode casesNode)
		{
			foreach (XmlNode n in casesNode.ChildNodes)
			{
				if (n.NodeType != XmlNodeType.Element || n.Name != "Case") continue;
				int tier = AttrInt(n, "tier", 0);
				var c = CaseCatalog.Get(tier);
				if (c == null) { Problems.Add("<Case tier=\"" + tier + "\"> вне диапазона 1..5: пропущен"); continue; }
				c.Id = Attr(n, "id", c.Id);
				c.Token = Attr(n, "token", c.Token);
				c.CaseItem = Attr(n, "caseItem", c.CaseItem);
				c.QualityMin = AttrInt(n, "qualityMin", c.QualityMin);
				c.QualityMax = AttrInt(n, "qualityMax", c.QualityMax);
				c.ZombieChance = AttrInt(n, "zombieChance", c.ZombieChance);
				c.ZombieCount = AttrInt(n, "zombieCount", c.ZombieCount);
				c.BoostChance = AttrInt(n, "boostChance", c.BoostChance);
				string zp = Attr(n, "zombiePool", "");
				if (!string.IsNullOrEmpty(zp)) c.ZombiePool = Split(zp);

				var rewards = new List<RewardDef>();
				foreach (XmlNode rn in n.ChildNodes)
				{
					if (rn.NodeType != XmlNodeType.Element || rn.Name != "Reward") continue;
					string kind = Attr(rn, "kind", "item").ToLowerInvariant();
					var rd = new RewardDef
					{
						Kind = kind,
						Name = Attr(rn, "name", ""),
						Count = AttrInt(rn, "count", 1),
						Weight = AttrInt(rn, "weight", 1),
						Category = Attr(rn, "category", ""),
					};
					if (string.IsNullOrEmpty(rd.Category)) rd.Category = CaseCatalog.CategoryOf(rd.Name, kind);
				if (kind != "item" && kind != "skillpoints" && kind != "buff" && kind != "horde" &&
					kind != "container" && kind != "book" && kind != "airdrop" && kind != "demolisher")
				{ Problems.Add("тир " + tier + ": неизвестный kind '" + kind + "': пропущен"); continue; }
				if (kind == "item" && string.IsNullOrEmpty(rd.Name))
				{ Problems.Add("тир " + tier + ": Reward item без name: пропущен"); continue; }
				rewards.Add(rd);
			}
			if (rewards.Count > 0) { c.Rewards.Clear(); c.Rewards.AddRange(rewards); }

			// 2.5: отдельный бросок. Отсутствие секции значит «оставить значения
			// по умолчанию», presence с пустым списком честно выключает бонус.
			foreach (XmlNode en in n.ChildNodes)
			{
				if (en.NodeType != XmlNodeType.Element || en.Name != "Extra") continue;
				c.ExtraChance = Int(en, "chance", c.ExtraChance, 0, 100);
				var extra = new List<RewardDef>();
				foreach (XmlNode rn in en.ChildNodes)
				{
					if (rn.NodeType != XmlNodeType.Element || rn.Name != "Reward") continue;
					string kind = Attr(rn, "kind", "container").ToLowerInvariant();
					if (kind != "container" && kind != "book" && kind != "airdrop")
					{ Problems.Add("тир " + tier + ": Extra kind '" + kind + "': пропущен"); continue; }
					var rd = new RewardDef
					{
						Kind = kind,
						Name = Attr(rn, "name", ""),
						Weight = AttrInt(rn, "weight", 1),
						Category = RewardCategory.Loot,
					};
					extra.Add(rd);
				}
				c.Extra.Clear();
				c.Extra.AddRange(extra);
				CaseCatalog.RecalcExtra(c);
			}
		}
		}

		private static void Validate()
		{
			// Пороги очков обязаны возрастать: иначе тир 4 окажется ниже тира 2 и
			// сильное полезет в дешёвые кейсы.
			bool ascending = true;
			for (int i = 1; i < ScoreTiers.Length; i++)
				if (ScoreTiers[i] <= ScoreTiers[i - 1]) ascending = false;
			if (!ascending)
			{
				Problems.Add("ScoreTier: пороги должны возрастать: взяты значения по умолчанию 600/2200/6000/15000");
				ScoreTiers[0] = 600; ScoreTiers[1] = 2200; ScoreTiers[2] = 6000; ScoreTiers[3] = 15000;
			}
			for (int t = 1; t <= CaseCatalog.Count; t++)
			{
				var c = CaseCatalog.Get(t);
				CaseCatalog.Recalc(c);
				if (c.Rewards.Count == 0)
					Problems.Add("тир " + t + ": пустой пул наград");
				if (c.TotalWeight <= 0)
					Problems.Add("тир " + t + ": суммарный вес <= 0");
				if (c.QualityMin < 1 || c.QualityMax > 6 || c.QualityMin > c.QualityMax)
					Problems.Add("тир " + t + ": некорректный диапазон качества " + c.QualityMin + ".." + c.QualityMax);
				if (c.ZombieChance < 0 || c.ZombieChance > 100)
				{ Problems.Add("тир " + t + ": zombieChance вне 0..100: сброшен в 0"); c.ZombieChance = 0; }
				if (c.BoostChance < 0 || c.BoostChance > 100)
				{ Problems.Add("тир " + t + ": boostChance вне 0..100: сброшен в 0"); c.BoostChance = 0; }
				if (c.ZombieCount < 0) c.ZombieCount = 0;
				if (c.ZombiePool == null || c.ZombiePool.Length == 0)
				{ Problems.Add("тир " + t + ": пустой zombiePool: зомби-джекпот не сработает"); c.ZombieChance = 0; }
			}
			if (Problems.Count > 0)
				foreach (var p in Problems) Log.Out("[CasesMod][config] " + p);
			else
				Log.Out("[CasesMod][config] загружено без замечаний: " + LoadedFrom);
		}

		// Проверка, что все предметы пулов есть в игре.
		private static bool itemsChecked;
		public static readonly List<string> MissingItems = new List<string>();

		public static void ValidateItems()
		{
			if (itemsChecked) return;
			itemsChecked = true;
			try
			{
				MissingItems.Clear();
				int total = 0;
				for (int t = 1; t <= CaseCatalog.Count; t++)
				{
					var c = CaseCatalog.Get(t);
					if (c == null) continue;
					foreach (var r in c.Rewards)
					{
						if (r.Kind != "item" || string.IsNullOrEmpty(r.Name)) continue;
						total++;
						bool ok;
						try
						{
							var iv = ItemClass.GetItem(r.Name, false);
							ok = iv != null && !iv.IsEmpty();
						}
						catch { ok = false; }
						if (!ok) MissingItems.Add("тир " + t + ": " + r.Name);
					}
				}
				if (MissingItems.Count > 0)
					Log.Out("[CasesMod][config] предметов пулов не найдено: " + MissingItems.Count + " из " + total +
						": " + string.Join(", ", MissingItems.ToArray()));
				else
					Log.Out("[CasesMod][config] все предметы пулов найдены (" + total + ")");
			}
			catch (Exception ex) { Log.Out("[CasesMod][config] ValidateItems: " + ex.Message); }
		}

		// --- helpers ---
		private static XmlNode Child(XmlNode parent, string name)
		{
			foreach (XmlNode n in parent.ChildNodes)
				if (n.NodeType == XmlNodeType.Element && n.Name == name) return n;
			return null;
		}
		private static string Attr(XmlNode n, string name, string def)
		{
			var a = n.Attributes[name];
			return a == null || string.IsNullOrEmpty(a.Value) ? def : a.Value.Trim();
		}
		private static int AttrInt(XmlNode n, string name, int def)
		{
			var a = n.Attributes[name];
			int v;
			return a != null && int.TryParse(a.Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out v) ? v : def;
		}
		private static bool AttrBool(XmlNode n, string name, bool def)
		{
			var a = n.Attributes[name];
			if (a == null) return def;
			string v = a.Value.Trim().ToLowerInvariant();
			return v == "true" || v == "1" || v == "yes";
		}
		private static string Str(XmlNode n, string name, string def) { return Attr(n, name, def); }
		private static bool Bool(XmlNode n, string name, bool def) { return AttrBool(n, name, def); }

		// 2.6: единый источник шансов. Файл в папке сохранения переживает обновление
		// мода, а Gears только меняет те же числа через свой интерфейс.
		private static void LoadWorldLoot(string dir)
		{
			LootChances.Clear();
			foreach (var kv in DefaultLootChances) LootChances[kv.Key] = kv.Value;

			string defaultPath = System.IO.Path.Combine(dir, "Config", "WorldLootConfig.xml");
			string live = defaultPath;
			try
			{
				string save = GameIO.GetSaveGameDir();
				if (!string.IsNullOrEmpty(save))
					live = System.IO.Path.Combine(save, "CasesMod", "WorldLootConfig.xml");
			}
			catch (Exception ex)
			{
				Problems.Add("папка сохранения недоступна (" + ex.GetType().Name + "): взято Config/WorldLootConfig.xml");
			}
			WorldLootPath = live;

			string src = System.IO.File.Exists(live) ? live : defaultPath;
			ReadWorldLoot(src);
			if (src != defaultPath || !System.IO.File.Exists(live)) return;
			try
			{
				string folder = System.IO.Path.GetDirectoryName(live);
				if (!string.IsNullOrEmpty(folder)) System.IO.Directory.CreateDirectory(folder);
				System.IO.File.Copy(src, live, false);
			}
			catch (Exception ex)
			{
				Problems.Add("не удалось скопировать WorldLootConfig.xml в сохранение: " + ex.GetType().Name);
			}
		}

		private static bool ReadWorldLoot(string path)
		{
			if (string.IsNullOrEmpty(path) || !System.IO.File.Exists(path)) return false;
			try
			{
				var doc = new XmlDocument();
				doc.Load(path);
				var root = doc.DocumentElement;
				if (root == null || root.Name != "WorldLoot")
				{
					Problems.Add("WorldLootConfig: корневой элемент должен быть WorldLoot");
					return false;
				}
				for (int i = 0; i < WorldLootAttrs.Length; i++)
					SetLootChance(root, WorldLootAttrs[i][0], WorldLootAttrs[i][1]);
				return true;
			}
			catch (Exception ex)
			{
				Problems.Add("WorldLootConfig: " + ex.Message);
				return false;
			}
		}

		// Безопасная перезагрузка только шансов лута. Пулы кейсов и сканер
		// требуют перезапуска мира, поэтому команда честно об этом пишет.
		public static void ReloadWorldLoot()
		{
			Problems.Clear();
			string dir = "";
			try { dir = System.IO.Path.GetDirectoryName(LoadedFrom); } catch { }
			if (string.IsNullOrEmpty(dir)) { Problems.Add("путь мода неизвестен: перезагрузка шансов не выполнена"); return; }
			LoadWorldLoot(dir);
			Log.Out("[CasesMod][config] шансы лута перезагружены: " + WorldLootPath +
				", замечаний: " + Problems.Count);
		}

		// Gears меняет те же числа, что лежат в WorldLootConfig.xml. Запись идёт
		// только на стороне владельца мира, от клиента сервер значения не берёт.
		public static void SaveWorldLoot(Dictionary<string, float> values)
		{
			if (values == null || string.IsNullOrEmpty(WorldLootPath)) return;
			try
			{
				var doc = new XmlDocument();
				doc.AppendChild(doc.CreateXmlDeclaration("1.0", "UTF-8", null));
				var root = doc.CreateElement("WorldLoot");
				doc.AppendChild(root);
				for (int i = 0; i < WorldLootAttrs.Length; i++)
				{
					string item = WorldLootAttrs[i][1];
					float v;
					if (!values.TryGetValue(item, out v)) continue;
					if (v < 0f) v = 0f;
					if (v > 1f) v = 1f;
					root.SetAttribute(WorldLootAttrs[i][0],
						(v * 100f).ToString("0.####", CultureInfo.InvariantCulture));
					LootChances[item] = v;
				}
				string folder = System.IO.Path.GetDirectoryName(WorldLootPath);
				if (!string.IsNullOrEmpty(folder)) System.IO.Directory.CreateDirectory(folder);
				doc.Save(WorldLootPath);
			}
			catch (Exception ex)
			{
				Problems.Add("не удалось записать WorldLootConfig.xml: " + ex.Message);
			}
		}

		// Проценты в конфиге понятнее долей: 8 это 8%, не 800%.
		private static void SetLootChance(XmlNode n, string attr, string item)
		{
			var a = n.Attributes[attr];
			if (a == null) return;
			float v;
			if (!float.TryParse(a.Value.Replace(',', '.'), NumberStyles.Float,
				CultureInfo.InvariantCulture, out v))
			{
				Problems.Add("WorldLoot " + attr + "=" + a.Value + " не число: взято " +
					(LootChances[item] * 100f).ToString("0.##", CultureInfo.InvariantCulture) + "%");
				return;
			}
			if (v < 0f || v > 100f)
			{
				Problems.Add("WorldLoot " + attr + "=" + a.Value + " вне 0..100: взято " +
					(LootChances[item] * 100f).ToString("0.##", CultureInfo.InvariantCulture) + "%");
				return;
			}
			LootChances[item] = v / 100f;
		}
		private static int Int(XmlNode n, string name, int def, int lo, int hi)
		{
			int v = AttrInt(n, name, def);
			if (v < lo || v > hi) { Problems.Add(name + "=" + v + " вне " + lo + ".." + hi + ": взято " + def); return def; }
			return v;
		}
		private static float Float(XmlNode n, string name, float def, float lo, float hi)
		{
			var a = n.Attributes[name];
			float v;
			if (a == null || !float.TryParse(a.Value, NumberStyles.Float, CultureInfo.InvariantCulture, out v)) return def;
			if (v < lo || v > hi) { Problems.Add(name + "=" + v + " вне " + lo + ".." + hi + ": взято " + def); return def; }
			return v;
		}
		private static string[] Split(string csv)
		{
			var parts = csv.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
			for (int i = 0; i < parts.Length; i++) parts[i] = parts[i].Trim();
			return parts;
		}
	}
}
