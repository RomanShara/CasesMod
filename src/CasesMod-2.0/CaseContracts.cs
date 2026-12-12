using System;
using System.Collections.Generic;
using System.Globalization;
using System.Xml;

namespace CasesMod
{
	public class ContractDef
	{
		public string Id = "";
		public string Type = "spins";
		public int Target = 1;
		public string Reward = "";
		public int Count = 1;
		public string Title = "";
		public int TargetTier;
		public bool Claimed;
		public string ClaimedAt = "";
	}

	// Контракты 3.0 с ротацией: 5 слотов x 50 уровней = 250 контрактов.
	// Сложность и награда растут вместе с редкостью кейса слота.
	// После получения награды слот помечается выполненным и через 1 час
	// переходит на следующий уровень.
	public static class CaseContracts
	{
		public static bool Enabled = true;
		public static readonly List<ContractDef> Defs = new List<ContractDef>();

		public static void ResetDefaults()
		{
			Enabled = true;
			Defs.Clear();
		}

		public static void Load(XmlNode node)
		{
			if (node == null) { ResetDefaults(); return; }
			Enabled = !(node.Attributes["enabled"] != null &&
				node.Attributes["enabled"].Value.Trim().ToLowerInvariant() == "false");
			// Сами контракты теперь генерируются по слотам/уровням, поэтому
			// XML-список <Contract> больше не обязателен. Если он есть, он
			// игнорируется: ротация управляется кодом.
			if (Defs.Count == 0) ResetDefaults();
		}

		// --- генерация контрактов по слоту и уровню ---

		private static string TierToken(int slot)
		{
			var c = CaseCatalog.Get(slot + 1);
			if (c != null && !string.IsNullOrEmpty(c.Token)) return c.Token;
			switch (slot)
			{
				case 0: return "caseTokenCommon";
				case 1: return "caseTokenUncommon";
				case 2: return "caseTokenRare";
				case 3: return "caseTokenLegendary";
				default: return "caseTokenEpic";
			}
		}

		// Набор типов по слоту. Повторы работают как вес: чем чаще тип в
		// списке, тем вероятнее он выпадет. Так контракты не идут одной
		// линейкой и у разных игроков получаются разными.
		private static readonly string[][] SlotPools =
		{
			new[] { "spins", "spins", "spins", "tier", "tier", "rare", "collection", "zombie" },
			new[] { "spins", "spins", "tier", "tier", "tier", "rare", "rare", "collection", "zombie", "horde" },
			new[] { "spins", "tier", "tier", "rare", "rare", "collection", "epic", "zombie", "horde", "demolisher", "jackpot" },
			new[] { "spins", "tier", "tier", "rare", "collection", "epic", "epic", "zombie", "horde", "horde", "demolisher", "jackpot" },
			new[] { "spins", "tier", "tier", "rare", "collection", "epic", "epic", "epic", "zombie", "horde", "demolisher", "demolisher", "jackpot", "jackpot" },
		};

		// Стабильный хеш: контракт одного слота и уровня не меняется между
		// перезапусками, но у разных игроков наборы разные.
		private static uint Seed(string key, int slot, int level)
		{
			uint h = 2166136261u;
			if (key != null)
				for (int i = 0; i < key.Length; i++) { h ^= (byte)key[i]; h *= 16777619u; }
			h = (h ^ (uint)slot) * 16777619u;
			h = (h ^ (uint)level) * 16777619u;
			return h;
		}

		private static string PickType(PlayerProgress pp, int slot, int level, ICollection<string> avoid)
		{
			var pool = SlotPools[slot];
			int idx = (int)(Seed(pp != null ? pp.Key : "", slot, level) % (uint)pool.Length);
			for (int pass = 0; pass < pool.Length; pass++)
			{
				string cand = pool[(idx + pass) % pool.Length];
				if (avoid == null || !avoid.Contains(cand)) return cand;
			}
			return pool[idx];
		}

		private static int Delta(string type, int slot, int level)
		{
			switch (type)
			{
				case "rare": return 2 + slot + level;
				case "epic": return 1 + level / 8;
				case "zombie": return 1 + level / 10;
				case "horde": return 1 + level / 8;
				case "demolisher": return 1 + level / 10;
				case "jackpot": return 1 + level / 12;
				case "collection": return 3 + slot + level / 2;
				case "tier": return 4 + slot * 2 + level + level / 3;
				default: return 5 + slot * 3 + level * (2 + slot / 2);
			}
		}

		private static int TargetFor(PlayerProgress pp, string type, int delta, int tier)
		{
			switch (type)
			{
				case "rare": return (pp != null ? pp.RareWins : 0) + delta;
				case "epic": return (pp != null ? pp.EpicWins : 0) + delta;
				case "zombie": return (pp != null ? pp.ZombieJackpots : 0) + delta;
				case "horde": return (pp != null ? pp.Hordes : 0) + delta;
				case "demolisher": return (pp != null ? pp.Demolishers : 0) + delta;
				case "jackpot": return (pp != null ? pp.ZombieJackpots + pp.Hordes + pp.Demolishers : 0) + delta;
				case "tier":
				{
					int n = 0;
					if (pp != null) pp.TierSpins.TryGetValue(tier, out n);
					return n + delta;
				}
				case "collection":
				{
					int have = CaseProgress.CollectionCount(pp, tier);
					int total = CaseProgress.CollectionTotal(tier);
					if (total <= 0 || have >= total) return -1;
					return Math.Min(total, have + delta);
				}
				default: return (pp != null ? pp.Spins : 0) + delta;
			}
		}

		public static ActiveContract Generate(PlayerProgress pp, int slot, int level, ICollection<string> avoid = null)
		{
			if (level < 0) level = 0;
			if (level > 49) level = 49;
			if (slot < 0) slot = 0;
			if (slot > 4) slot = 4;

			string type = PickType(pp, slot, level, avoid);
			int tier = slot + 1;
			int delta = Delta(type, slot, level);
			if (delta < 1) delta = 1;

			int target = TargetFor(pp, type, delta, tier);
			if (target < 1)
			{
				// Коллекция уже собрана целиком: берём обычное открытие кейсов.
				type = "spins";
				target = TargetFor(pp, type, Delta(type, slot, level), tier);
			}
			if (target < 1) target = 1;

			int count = 1 + level / 25;
			string reward = TierToken(slot);
			string title = "Contract " + (slot + 1) + "-" + (level + 1);

			return new ActiveContract
			{
				Slot = slot,
				Level = level,
				Id = "c_s" + slot + "_l" + level,
				Type = type,
				Target = target,
				Reward = reward,
				Count = count,
				Title = title,
				TargetTier = (type == "tier" || type == "collection") ? tier : 0,
				Claimed = false,
				ClaimedAt = "",
			};
		}

		public static void Ensure(PlayerProgress pp)
		{
			if (pp == null) return;
			var used = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
			foreach (var kv in pp.ActiveContracts)
				if (kv.Value != null) used.Add(kv.Value.Type ?? "");
			for (int slot = 0; slot < 5; slot++)
			{
				if (!pp.ActiveContracts.ContainsKey(slot))
				{
					var ac = Generate(pp, slot, 0, used);
					pp.ActiveContracts[slot] = ac;
					used.Add(ac.Type ?? "");
				}
			}
		}

		public static void RotateIfNeeded(PlayerProgress pp)
		{
			if (pp == null) return;
			Ensure(pp);
			bool changed = false;
			for (int slot = 0; slot < 5; slot++)
			{
				var ac = pp.ActiveContracts[slot];
				if (ac == null || !ac.Claimed || string.IsNullOrEmpty(ac.ClaimedAt)) continue;
				DateTime claimed;
				if (!DateTime.TryParse(ac.ClaimedAt, null, DateTimeStyles.RoundtripKind, out claimed)) continue;
				if ((DateTime.UtcNow - claimed).TotalHours < Math.Max(1, CaseConfig.ContractRotationHours)) continue;
				int next = ac.Level + 1;
				if (next > 49) next = 49;
				var used = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
				foreach (var other in pp.ActiveContracts)
					if (other.Value != null && other.Key != slot) used.Add(other.Value.Type ?? "");
				pp.ActiveContracts[slot] = Generate(pp, slot, next, used);
				changed = true;
			}
			if (changed) CaseProgress.Save();
		}

		public static List<ContractDef> GetDefs(PlayerProgress pp)
		{
			var list = new List<ContractDef>();
			if (!Enabled) return list;
			if (pp == null)
			{
				// Без игрока возвращаем пустой набор: клиент покажет заглушки.
				return list;
			}
			RotateIfNeeded(pp);
			Ensure(pp);
			for (int slot = 0; slot < 5; slot++)
			{
				var ac = pp.ActiveContracts[slot];
				if (ac == null) continue;
				list.Add(new ContractDef
				{
					Id = ac.Id,
					Type = ac.Type,
					Target = ac.Target,
					Reward = ac.Reward,
					Count = ac.Count,
					Title = ac.Title,
					TargetTier = ac.TargetTier,
					Claimed = ac.Claimed,
					ClaimedAt = ac.ClaimedAt ?? "",
				});
			}
			return list;
		}

		public static ContractDef Get(PlayerProgress pp, string id)
		{
			if (pp == null || string.IsNullOrEmpty(id)) return null;
			RotateIfNeeded(pp);
			Ensure(pp);
			foreach (var kv in pp.ActiveContracts)
			{
				var ac = kv.Value;
				if (ac != null && string.Equals(ac.Id, id, StringComparison.OrdinalIgnoreCase))
				{
					return new ContractDef
					{
						Id = ac.Id, Type = ac.Type, Target = ac.Target,
						Reward = ac.Reward, Count = ac.Count, Title = ac.Title,
						TargetTier = ac.TargetTier,
						Claimed = ac.Claimed, ClaimedAt = ac.ClaimedAt ?? "",
					};
				}
			}
			return null;
		}

		// Обратная совместимость: старый Get(id) ищет в глобальном Defs.
		public static ContractDef Get(string id)
		{
			if (string.IsNullOrEmpty(id)) return null;
			foreach (var d in Defs)
				if (string.Equals(d.Id, id, StringComparison.OrdinalIgnoreCase)) return d;
			return null;
		}

		public static int Current(PlayerProgress pp, ContractDef d)
		{
			if (pp == null || d == null) return 0;
						switch (d.Type)
			{
				case "spins": return pp.Spins;
				case "rare": return pp.RareWins;
				case "epic": return pp.EpicWins;
				case "horde": return pp.Hordes;
				case "demolisher": return pp.Demolishers;
				case "zombie": return pp.ZombieJackpots;
				case "jackpot": return pp.ZombieJackpots + pp.Hordes + pp.Demolishers;
				case "tier":
				{
					int n = 0;
					pp.TierSpins.TryGetValue(d.TargetTier, out n);
					return n;
				}
				case "collection": return CaseProgress.CollectionCount(pp, d.TargetTier);
				default: return 0;
			}
		}

		public static bool Complete(PlayerProgress pp, ContractDef d)
		{
			return d != null && Current(pp, d) >= d.Target;
		}

		public static string ListText(PlayerProgress pp)
		{
			if (!Enabled) return "Contracts are disabled in the config.";
			if (pp == null) return "No player in the world.";
			RotateIfNeeded(pp);
			var defs = GetDefs(pp);
			var sb = new System.Text.StringBuilder();
			sb.AppendLine("Case Roulette contracts:");
			foreach (var d in defs)
			{
				int cur = Math.Min(Current(pp, d), d.Target);
				bool claimed = pp.Claims.Contains(d.Id);
				sb.AppendLine((claimed ? "[claimed] " : (Complete(pp, d) ? "[ready]   " : "[ ]       ")) +
					d.Id + "  " + d.Title + "  " + cur + "/" + d.Target +
					" -> " + d.Reward + " x" + d.Count);
			}
			sb.AppendLine("Claim a ready contract with: caseclaim <id>");
			return sb.ToString();
		}

		private static string Attr(XmlNode n, string name, string def)
		{
			var a = n.Attributes[name];
			return a == null || string.IsNullOrEmpty(a.Value) ? def : a.Value.Trim();
		}

		private static int Int(XmlNode n, string name, int def)
		{
			var a = n.Attributes[name];
			int v;
			return a != null && int.TryParse(a.Value, out v) ? v : def;
		}
	}
}
