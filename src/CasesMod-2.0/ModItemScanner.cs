using System;
using System.Collections.Generic;

namespace CasesMod
{
	// Сканер модовых предметов: один проход после загрузки данных, результат кэшируется.
	public static class ModItemScanner
	{
		private static readonly List<RewardDef>[] byCase = new List<RewardDef>[5];
		private static readonly HashSet<string> known = new HashSet<string>();
		private static bool scanned;
		private static int retries;
		public static string Summary = "(сканер не запускался)";
		// Короткая сводка для окна: полная слишком длинная для экрана.
		public static string ShortSummary = "(сканер не запускался)";

		// Курируемые предметы не дублируются сканером.
		public static void MarkKnown(string item)
		{
			if (!string.IsNullOrEmpty(item)) known.Add(item);
		}

		public static List<RewardDef> ForCase(int tier)
		{
			if (tier < 1 || tier > 5) return null;
			if (byCase[tier - 1] == null) byCase[tier - 1] = new List<RewardDef>();
			return byCase[tier - 1];
		}

		public static bool Scanned { get { return scanned; } }

		public static void EnsureScanned()
		{
			if (scanned) return;
			if (!CaseConfig.ScannerEnabled) { scanned = true; Summary = "сканер отключён в конфиге"; ShortSummary = Summary; Log.Out("[CasesMod][scan] " + Summary); return; }
			try
			{
				var list = ItemClass.list;
				if (list == null || list.Length == 0)
				{
					// Скан откладывается, пока данные не готовы; каждая попытка видна в логе.
					retries++;
					Log.Out("[CasesMod][scan] игровые данные не готовы (ItemClass.list " +
						(list == null ? "= null" : "пуст") + "), попытка " + retries + ": повтор позже");
					return; // не помечаем scanned: попробуем позже
				}
				// Курируемые пулы могли получить dev-предмет из конфига или
				// старой версии. Чистим их до сканирования и до первого спина.
				PurgeDeveloperRewards();
				scanned = true;
				BuildKnown();
				int accepted = 0, rejected = 0;
				var reasons = new Dictionary<string, int>();
				var tierSrc = new Dictionary<string, int>();
				var include = IncludedCategories();
				// 1.4.0: два прохода. Первый собирает кандидатов и считает очки,
				// второй раздаёт тиры: для подъёма верхушки категории нужны очки
				// ВСЕХ кандидатов категории, а не только текущего предмета.
				var cand = new List<Candidate>();

				foreach (var ic in list)
				{
					if (ic == null) { rejected++; Bump(reasons, "null"); continue; }
					string n;
					try { n = ic.GetItemName(); } catch { rejected++; Bump(reasons, "имя недоступно"); continue; }
					if (string.IsNullOrEmpty(n)) { rejected++; Bump(reasons, "пустое имя"); continue; }
					string ln = n.ToLowerInvariant();
					if (known.Contains(n)) { rejected++; Bump(reasons, "уже в курируемом пуле"); continue; }
					if (CaseConfig.DisabledItems.Contains(n)) { rejected++; Bump(reasons, "отключён в конфиге"); continue; }
					if (!CaseConfig.ForcedItems.Contains(n) && IsBlacklisted(n)) { rejected++; Bump(reasons, "чёрный список"); continue; }

					// Dev/Console предметы не должны попадать в пул ни при каких
					// условиях, даже если запись принудительно добавлена в конфиг.
					if (IsDeveloperCreativeMode(ic)) { rejected++; Bump(reasons, "dev/console предмет"); continue; }

					// Блоки и пропы, не награды. Это главный источник мусора: у блока
					// тоже есть ItemClass, и он проходил все остальные фильтры.
					bool forced = CaseConfig.ForcedItems.Contains(n);
					if (!forced)
					{
						bool isBlock = false;
						try { isBlock = ic.IsBlock() || ic.IsProp(); } catch { }
						if (isBlock) { rejected++; Bump(reasons, "блок/проп"); continue; }

						bool isQuest = false;
						try { isQuest = ic.IsQuestItem; } catch { }
						if (isQuest) { rejected++; Bump(reasons, "квестовый предмет"); continue; }

						// CreativeMode не наследуется через Extends, читаем у самого предмета.
						bool creativeOnly = false;
						try { creativeOnly = ic.CreativeMode == EnumCreativeMode.None; } catch { }
						if (creativeOnly) { rejected++; Bump(reasons, "CreativeMode=None"); continue; }
					}

					string cat = CaseConfig.CategoryOverride.ContainsKey(n)
						? CaseConfig.CategoryOverride[n]
						: CaseCatalog.CategoryOf(ic, n, "item");
					if (!forced && !include.Contains(cat)) { rejected++; Bump(reasons, "категория не включена: " + cat); continue; }

					int weight = CaseConfig.WeightOverride.ContainsKey(n)
						? CaseConfig.WeightOverride[n]
						: (CaseConfig.CategoryWeight.ContainsKey(cat) ? CaseConfig.CategoryWeight[cat] : CaseConfig.ScannerDefaultWeight);

					// Упаковки выдаём по 1 штуке: одна упаковка и так даёт пачку ресурса.
					int count = IsBundle(ic)
						? 1
						: (CaseConfig.CategoryCount.ContainsKey(cat) ? CaseConfig.CategoryCount[cat] : 1);

					cand.Add(new Candidate
					{
						Ic = ic, Name = n, Category = cat, Weight = weight, Count = count,
						Score = CaseConfig.ScoreTiering ? ScoreOf(ic, n) : 0f,
					});
				}

				// Пороги подъёма верхушки считаются по каждой категории отдельно:
				// оружие сравнивается с оружием, патроны с патронами.
				var promoteTop = new Dictionary<string, KeyValuePair<float, float>>();
				if (CaseConfig.PromoteTop.Count > 0)
				{
					var byCat = new Dictionary<string, List<float>>();
					foreach (var c in cand)
					{
						if (c.Score <= 0f) continue;
						List<float> arr;
						if (!byCat.TryGetValue(c.Category, out arr)) { arr = new List<float>(); byCat[c.Category] = arr; }
						arr.Add(c.Score);
					}
					foreach (var kv in byCat)
					{
						var scores = kv.Value;
						if (scores.Count < 10) continue;   // на десяти предметах проценты ничего не значат
						scores.Sort();
						scores.Reverse();
						float top5 = Percentile(scores, 5);
						float top1 = Percentile(scores, 1);
						promoteTop[kv.Key] = new KeyValuePair<float, float>(top5, top1);
					}
				}

				foreach (var c in cand)
				{
					int caseTier;
					string tierFrom;
					int forcedTier;
					if (CaseConfig.CaseOverride.TryGetValue(c.Name, out forcedTier))
					{
						caseTier = forcedTier;
						tierFrom = "конфиг";
					}
					else caseTier = TierOf(c.Name, c.Ic, c.Category, c.Score, out tierFrom);

					// Подъём верхушки: только для предметов, которые уже стоят в тире 4,
					// поэтому ни слабое, ни среднее в верхний кейс не попадает никогда.
					KeyValuePair<float, float> prom;
					if (tierFrom == "стоимость" && caseTier >= 4 && c.Score > 0f &&
						promoteTop.TryGetValue(c.Category, out prom))
					{
						if (c.Score >= prom.Value) { caseTier = Math.Min(5, caseTier + 2); tierFrom = "стоимость+верх"; }
						else if (c.Score >= prom.Key) { caseTier = Math.Min(5, caseTier + 1); tierFrom = "стоимость+верх"; }
					}

					if (caseTier < 1 || caseTier > 5) { rejected++; Bump(reasons, "не определён тир"); continue; }
					Bump(tierSrc, tierFrom);
					ForCase(caseTier).Add(new RewardDef { Kind = "item", Name = c.Name, Count = c.Count, Weight = c.Weight, Category = c.Category });
					accepted++;
				}

				// Потолок на кейс + нормировка веса под scannerShare.
				var perCase = new int[5];
				var weightUsed = new int[5];
				int dropped = 0;
				for (int i = 0; i < 5; i++)
				{
					var raw = ForCase(i + 1);
					var limited = LimitPerCase(raw, CaseConfig.ScannerMaxPerCase);
					dropped += raw.Count - limited.Count;
					byCase[i] = limited;
					perCase[i] = limited.Count;
					weightUsed[i] = NormalizeWeights(CaseCatalog.Get(i + 1), limited, CaseConfig.ScannerShare);
				}

				var sb = new System.Text.StringBuilder();
				sb.Append("найдено ").Append(list.Length).Append(", принято ").Append(accepted).Append(", отклонено ").Append(rejected);
				sb.Append(", сверх потолка ").Append(dropped).Append("; по кейсам: ");
				for (int i = 0; i < 5; i++)
					sb.Append("T").Append(i + 1).Append("=").Append(perCase[i]).Append(i < 4 ? " " : "");
				Summary = sb.ToString();
				ShortSummary = "база " + CuratedCount() + " + скан " + accepted;
				Log.Out("[CasesMod][scan] " + Summary);
				foreach (var kv in reasons)
					if (kv.Value > 0) Log.Out("[CasesMod][scan] отклонено (" + kv.Key + "): " + kv.Value);

				// Чем определился тир: видно в логе: если «класс брони» и «категория»
				// нулевые, значит в конфиге нет <ClassTier>/<CategoryTier>.
				var tsb = new System.Text.StringBuilder();
				foreach (var key in new[] { "префикс", "класс брони", "категория", "тег T", "по умолчанию", "конфиг" })
				{
					int v;
					tierSrc.TryGetValue(key, out v);
					if (v <= 0) continue;
					if (tsb.Length > 0) tsb.Append(", ");
					tsb.Append(key).Append("=").Append(v);
				}
				Log.Out("[CasesMod][scan] тир определён: " + tsb);

				for (int i = 0; i < 5; i++)
				{
					var pool = ForCase(i + 1);
					var c = CaseCatalog.Get(i + 1);
					int curated = c != null ? c.TotalWeight : 0;
					int scTotal = weightUsed[i];
					int total = curated + scTotal;
					int pct = total > 0 ? (int)Math.Round(100.0 * scTotal / total) : 0;
					var byCat = new Dictionary<string, int>();
					foreach (var r in pool) Bump(byCat, r.Category);
					var cats = new System.Text.StringBuilder();
					foreach (var kv in byCat) { if (cats.Length > 0) cats.Append(", "); cats.Append(kv.Key).Append("=").Append(kv.Value); }
					Log.Out("[CasesMod][scan] T" + (i + 1) + ": скан " + pool.Count + " записей суммарным весом " + weightUsed[i] +
						" = " + scTotal + " из " + total + " (" + pct + "% пула); курируемых " + curated + "; " + cats);

					var sample = new System.Text.StringBuilder();
					for (int k = 0; k < pool.Count && k < 6; k++) sample.Append(k > 0 ? ", " : "").Append(pool[k].Name);
					Log.Out("[CasesMod][scan] T" + (i + 1) + " пример: " + sample);
				}
			}
			catch (Exception ex)
			{
				scanned = true;
				Summary = "ошибка сканирования: " + ex.Message;
				ShortSummary = "ошибка сканирования";
				Log.Out("[CasesMod][scan] " + Summary);
			}
		}

		private static int CuratedCount()
		{
			int n = 0;
			for (int t = 1; t <= 5; t++)
			{
				var c = CaseCatalog.Get(t);
				if (c != null) n += c.Rewards.Count;
			}
			return n;
		}

		// Потолок числа записей на кейс. Берём не «первые N», а по кругу от каждой
		// категории (внутри: по алфавиту), чтобы потолок не выкосил, например, все
		// моды или всю броню. Выбор детерминированный: одинаковый при каждом запуске.
		private static List<RewardDef> LimitPerCase(List<RewardDef> pool, int cap)
		{
			if (cap <= 0 || pool.Count <= cap) return pool;

			var groups = new Dictionary<string, List<RewardDef>>();
			var order = new List<string>();
			foreach (var r in pool)
			{
				if (!groups.ContainsKey(r.Category)) { groups[r.Category] = new List<RewardDef>(); order.Add(r.Category); }
				groups[r.Category].Add(r);
			}
			foreach (var k in order) groups[k].Sort((a, b) => string.CompareOrdinal(a.Name, b.Name));

			var result = new List<RewardDef>();
			int idx = 0;
			bool added = true;
			while (result.Count < cap && added)
			{
				added = false;
				foreach (var k in order)
				{
					if (idx >= groups[k].Count) continue;
					result.Add(groups[k][idx]);
					added = true;
					if (result.Count >= cap) break;
				}
				idx++;
			}
			return result;
		}

		// Подгоняет суммарный вес сканированных записей под долю scannerShare.
		private static int NormalizeWeights(CaseDef c, List<RewardDef> pool, int share)
		{
			int sum = 0;
			foreach (var r in pool) sum += r.Weight;
			if (pool.Count == 0) return 0;
			if (share <= 0 || sum <= 0)
			{
				foreach (var r in pool) r.Weight = 1;
				return pool.Count;
			}
			int curated = c != null ? c.TotalWeight : 0;
			if (curated <= 0) curated = 1;
			// scannedTotal / (scannedTotal + curated) <= share/100
			double target = curated * (double)share / (100 - share);
			double k = target / sum;
			int total = 0;
			foreach (var r in pool)
			{
				int w = (int)Math.Round(r.Weight * k);
				if (w < 1) w = 1;
				r.Weight = w;
				total += w;
			}
			return total;
		}

		// Тир: правила префикса, класс брони, очки, категория, тег, по умолчанию 3.
		private static int TierOf(string name, ItemClass ic, string cat, float score, out string src)
		{
			bool armor = cat == RewardCategory.Armor;
			bool gear = armor || cat == RewardCategory.Weapon || cat == RewardCategory.Tool || cat == RewardCategory.Ammo;

			// Правила префиксов имеют смысл только для снаряжения. Иначе правило
			// "Ark" (задумано под оружие ArkGun*) цепляет схемы и упаковки мода
			// Ark Modification System: ArkArmorBox с ценой 25 уезжал в тир 5.
			if (gear)
			{
				string ln = name.ToLowerInvariant();
				foreach (var rule in CaseConfig.TierRules)
					if (ln.StartsWith(rule.Key)) { src = "префикс"; return rule.Value; }
			}

			if (armor && CaseConfig.ClassTiers.Count > 0 && ic != null)
			{
				try
				{
					foreach (var ct in CaseConfig.ClassTiers)
						if (ic.ItemTags.Test_AnySet(FastTags<TagGroup.Global>.Parse(ct.Key)))
						{
							src = "класс брони";
							return ct.Value;
						}
				}
				catch { }
			}

			// Очки применяем только к снаряжению: у ресурсов и модов тир задан
			// категорией (resource -> 1, mod -> 2), и цена там ничего не значит.
			if (gear && CaseConfig.ScoreTiering && score > 0f)
			{
				int byScore = TierByScore(score);
				// Тег игры только поднимает тир, но не опускает.
				int tagTier = TagTier(ic);
				if (tagTier > byScore) { src = "тег T"; return tagTier; }
				src = "стоимость";
				return byScore;
			}

			int byCat;
			if (!string.IsNullOrEmpty(cat) && CaseConfig.CategoryTier.TryGetValue(cat, out byCat))
			{
				src = "категория";
				return byCat;
			}

			return TierFromTechType(ic, out src);
		}

		// Тир по тегу T0..T3. Возвращает 0, если тега нет (это не то же самое, что
		// «тир 3 по умолчанию»: 0 значит «тег ничего не говорит»).
		private static int TagTier(ItemClass ic)
		{
			try
			{
				string tt = ic.ItemTechType.ToString();
				int t;
				if (CaseConfig.TechTypeToCase.TryGetValue(tt, out t)) return t;
			}
			catch { }
			return 0;
		}

		// Кандидат первого прохода: всё, что нужно второму, чтобы решить тир.
		private class Candidate
		{
			public ItemClass Ic;
			public string Name;
			public string Category;
			public int Weight;
			public int Count;
			public float Score;
		}

		// Очки: EconomicValue, умноженная на множитель редкости из имени.
		private static float ScoreOf(ItemClass ic, string name)
		{
			float v = 0f;
			try
			{
				var props = ic.Properties;
				if (props != null && props.Values != null)
				{
					string s;
					if (props.Values.TryGetValue("EconomicValue", out s) && !string.IsNullOrEmpty(s))
						float.TryParse(s, System.Globalization.NumberStyles.Float,
							System.Globalization.CultureInfo.InvariantCulture, out v);
				}
			}
			catch { }
			if (v <= 0f) return 0f;

			// Берём МАКСИМУМ множителей, а не произведение: иначе
			// meleeToolAxeT4DiamondAxe получает x2 за "t4" и ещё x2 за "diamond",
			// то есть x4, и улетает в тир 5 при цене ванильного T3.
			float mult = 1f;
			string ln = name.ToLowerInvariant();
			foreach (var r in CaseConfig.RarityBoosts)
				if (r.Value > mult && ln.Contains(r.Key)) mult = r.Value;
			return v * mult;
		}

		private static int TierByScore(float score)
		{
			var t = CaseConfig.ScoreTiers;
			for (int i = 0; i < t.Length; i++)
				if (score < t[i]) return i + 1;
			return 5;
		}

		// Очки на позиции p процентов от верха уже отсортированного по убыванию списка.
		private static float Percentile(List<float> sortedDesc, int p)
		{
			int idx = (int)(sortedDesc.Count * p / 100.0) - 1;
			if (idx < 0) idx = 0;
			if (idx >= sortedDesc.Count) idx = sortedDesc.Count - 1;
			return sortedDesc[idx];
		}

		private static int TierFromTechType(ItemClass ic, out string src)
		{
			try
			{
				string tt = ic.ItemTechType.ToString();
				int t;
				if (CaseConfig.TechTypeToCase.TryGetValue(tt, out t)) { src = "тег T"; return t; }
			}
			catch { }
			src = "по умолчанию";
			return 3; // без подтверждённого тира: в средний кейс, а не во все сразу
		}

		private static HashSet<string> IncludedCategories()
		{
			// Все категории с весом, кроме consumable.
			var set = new HashSet<string>();
			foreach (var k in CaseConfig.CategoryWeight.Keys) set.Add(k);
			set.Remove(RewardCategory.Consumable);
			return set;
		}

		// Упаковка: у предмета есть действие ItemActionOpenBundle.
		private static bool IsBundle(ItemClass ic)
		{
			try
			{
				var actions = ic.Actions;
				if (actions != null)
					foreach (var a in actions)
						if (a is ItemActionOpenBundle) return true;
			}
			catch { }
			return false;
		}

		// Чёрный список по словам имени, с границами camelCase.
		private static bool IsBlacklisted(string name)
		{
			if (string.IsNullOrEmpty(name) || string.IsNullOrEmpty(CaseConfig.ScannerBlacklist)) return false;
			string lowerName = name.ToLowerInvariant();
			var tokens = TokensOf(name);
			foreach (var part in CaseConfig.ScannerBlacklist.Split(','))
			{
				string p = part.Trim().ToLowerInvariant();
				if (p.Length == 0) continue;
				// Префикс имени (покрывает и записи вида casemod_xxx).
				if (lowerName.StartsWith(p)) return true;
				foreach (var t in tokens)
					if (t == p) return true;
			}
			return false;
		}

		// Имена разбиваются по разделителям и границам camelCase.
		private static List<string> TokensOf(string name)
		{
			var tokens = new List<string>();
			foreach (var part in name.ToLowerInvariant().Split(new[] { '_', '-', '.', ' ', '/', '(', ')' },
				StringSplitOptions.RemoveEmptyEntries))
				tokens.Add(part);
			var word = new System.Text.StringBuilder();
			foreach (char ch in name)
			{
				if (char.IsUpper(ch) && word.Length > 0)
				{
					tokens.Add(word.ToString().ToLowerInvariant());
					word.Length = 0;
				}
				word.Append(ch);
			}
			if (word.Length > 0) tokens.Add(word.ToString().ToLowerInvariant());
			return tokens;
		}

		private static bool HasAdminToken(string name)
		{
			if (string.IsNullOrEmpty(name)) return false;
			if (name.StartsWith("admin", StringComparison.OrdinalIgnoreCase)) return true;
			foreach (var t in TokensOf(name))
				if (t == "admin") return true;
			return false;
		}

		// Dev и Console: служебные предметы для разработчиков и консоли.
		// Обычные Player-предметы и предметы без свойства сюда не попадают.
		private static bool IsDeveloperCreativeMode(ItemClass ic)
		{
			if (ic == null) return false;
			try
			{
				var cm = ic.CreativeMode;
				return cm == EnumCreativeMode.Dev || cm == EnumCreativeMode.Console;
			}
			catch { return false; }
		}

		// Проверка по имени для курируемых пулов и страховки выдачи.
		public static bool IsDeveloperItem(string name)
		{
			if (string.IsNullOrEmpty(name)) return false;
			ItemClass ic = null;
			try { ic = ItemClass.GetItemClass(name, false); } catch { }
			if (IsDeveloperCreativeMode(ic)) return true;
			return HasAdminToken(name);
		}

		// Убирает dev/admin предметы из курируемых пулов. Сканер их уже
		// отсекает, но запись могла остаться в конфиге или в старой сборке.
		public static int PurgeDeveloperRewards()
		{
			int removed = 0;
			for (int t = 1; t <= CaseCatalog.Count; t++)
			{
				var c = CaseCatalog.Get(t);
				if (c == null) continue;

				int before = c.Rewards.Count;
				c.Rewards.RemoveAll(IsDeveloperReward);
				if (c.Rewards.Count != before)
				{
					CaseCatalog.Recalc(c);
					removed += before - c.Rewards.Count;
				}

				before = c.Extra.Count;
				c.Extra.RemoveAll(IsDeveloperReward);
				if (c.Extra.Count != before)
				{
					CaseCatalog.RecalcExtra(c);
					removed += before - c.Extra.Count;
				}
			}
			if (removed > 0)
				Log.Out("[CasesMod][scan] удалено dev/admin наград: " + removed);
			return removed;
		}

		private static bool IsDeveloperReward(RewardDef r)
		{
			return r != null && r.Kind == "item" && IsDeveloperItem(r.Name);
		}

		private static void Bump(Dictionary<string, int> d, string key)
		{
			int v;
			d.TryGetValue(key, out v);
			d[key] = v + 1;
		}

		private static void BuildKnown()
		{
			for (int t = 1; t <= CaseCatalog.Count; t++)
			{
				var c = CaseCatalog.Get(t);
				if (c == null) continue;
				known.Add(c.Token);
				known.Add(c.CaseItem);
				foreach (var r in c.Rewards)
					if (r.Kind == "item" && !string.IsNullOrEmpty(r.Name)) known.Add(r.Name);
			}
		}
	}
}
