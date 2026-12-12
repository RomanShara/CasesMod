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
		public static bool Debug;
		public static float AnimDuration = 4.5f;
		public static int StripCells = 31;
		public static int StopIndex = 20;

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
					Debug = Bool(g, "debug", Debug);
					AnimDuration = Float(g, "animDuration", AnimDuration, 1f, 30f);
					StripCells = Int(g, "stripCells", StripCells, 9, 101);
					StopIndex = Int(g, "stopIndex", StopIndex, 1, 100);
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
					if (kind != "item" && kind != "skillpoints" && kind != "buff" && kind != "horde")
					{ Problems.Add("тир " + tier + ": неизвестный kind '" + kind + "': пропущен"); continue; }
					if (kind == "item" && string.IsNullOrEmpty(rd.Name))
					{ Problems.Add("тир " + tier + ": Reward item без name: пропущен"); continue; }
					rewards.Add(rd);
				}
				if (rewards.Count > 0) { c.Rewards.Clear(); c.Rewards.AddRange(rewards); }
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
