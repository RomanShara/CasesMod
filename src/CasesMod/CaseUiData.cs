using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEngine;

namespace CasesMod
{
	// Снимок прогресса для XUi. На сервере он собирается из файла мира,
	// на клиенте приходит тем же пакетом, что и команды окна. Игрок не считает
	// статистику и не решает, выполнен контракт или нет.
	public static class CaseUiData
	{
		private const char FS = '\u001f';
		private const char LS = '\u001e';
		private const char US = '\u001d';

		public static string Name = "";
		public static string BestName = "";
		public static string Notice = "";
		public static int Spins, TokensSpent, CasesSpent;
		public static int BestTier, BestQuality;
		public static int RareWins, EpicWins, DrySpins, MaxDry;
		public static int ZombieJackpots, Demolishers, Hordes;
		public static readonly int[] TierSpins = new int[6];
		public static readonly int[] Pity = new int[6];
		public static readonly Dictionary<string, int> Collection =
			new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
		public static readonly HashSet<string> Claims = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
		public static readonly List<DropRecord> History = new List<DropRecord>();
		public static readonly List<ContractDef> Contracts = new List<ContractDef>();
		// Результат открытия пачкой: сервер шлёт строки и иконки, клиент
		// раскрывает их по очереди, чтобы пять призов не исчезали бесследно.
		public static readonly List<string> BatchLines = new List<string>();
		public static readonly List<string> BatchIcons = new List<string>();
		public static int BatchSerial;
		public static bool Ready;

		private static float lastRequest;

		public static string ContractTitle(ContractDef d)
		{
			if (d == null) return "";
			string key = "caseContract_" + d.Type;
			string s = PlayerAccess.Loc(key);
			if (string.IsNullOrEmpty(s) || s == key) return d.Title;
			try { return string.Format(s, d.Target, TierName(d.TargetTier)); } catch { return s; }
		}

		public static string ContractDesc(ContractDef d)
		{
			if (d == null) return "";
			string key = "caseContractDesc_" + d.Type;
			string s = PlayerAccess.Loc(key);
			if (string.IsNullOrEmpty(s) || s == key)
				return d.Type + " " + d.Target + (d.TargetTier > 0 ? " (" + TierName(d.TargetTier) + ")" : "");
			try { return string.Format(s, d.Target, TierName(d.TargetTier)); } catch { return s; }
		}

		public static string TierName(int tier)
		{
			if (tier < 1 || tier > CaseCatalog.Count) return "";
			string key = "caseTierShort" + tier;
			string s = PlayerAccess.Loc(key);
			if (string.IsNullOrEmpty(s) || s == key) return CaseCatalog.TierIds[tier - 1];
			return s;
		}

		public static int ContractCurrent(ContractDef d)
		{
			if (d == null) return 0;
			switch (d.Type)
			{
				case "spins": return Spins;
				case "rare": return RareWins;
				case "epic": return EpicWins;
				case "horde": return Hordes;
				case "demolisher": return Demolishers;
				case "zombie": return ZombieJackpots;
				case "jackpot": return ZombieJackpots + Hordes + Demolishers;
				case "tier": return d.TargetTier >= 1 && d.TargetTier < TierSpins.Length ? TierSpins[d.TargetTier] : 0;
				case "collection": return CollectionCountFor(d.TargetTier);
				default: return 0;
			}
		}

		// Сколько уникальных предметов тира уже собрано в локальном снимке.
		// Считается по тем же пулам, что и CaseProgress.CollectionCount на сервере.
		private static int CollectionCountFor(int tier)
		{
			var c = CaseCatalog.Get(tier);
			if (c == null) return 0;
			var set = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
			foreach (var r in c.Rewards)
				if (r.Kind == "item" && !string.IsNullOrEmpty(r.Name)) set.Add(r.Name);
			var scan = ModItemScanner.ForCase(tier);
			if (scan != null)
				foreach (var r in scan)
					if (r.Kind == "item" && !string.IsNullOrEmpty(r.Name)) set.Add(r.Name);
			int n = 0;
			foreach (var item in set) if (Collection.ContainsKey(item)) n++;
			return n;
		}

		public static string ContractReward(ContractDef d)
		{
			if (d == null) return "";
			return PlayerAccess.ItemName(d.Reward) + " x" + d.Count;
		}

		public static void Request()
		{
			if (PlayerAccess.IsAuthority) RefreshLocal();
			else if (Time.realtimeSinceStartup - lastRequest > 1f)
			{
				lastRequest = Time.realtimeSinceStartup;
				NetBridge.RequestData();
			}
		}

		public static void RefreshLocal()
		{
			var pp = CaseProgress.Current;
			if (pp == null) return;
			Name = pp.Name ?? "";
			Spins = pp.Spins; TokensSpent = pp.TokensSpent; CasesSpent = pp.CasesSpent;
			BestTier = pp.BestTier; BestQuality = pp.BestQuality;
			BestName = pp.BestName ?? "";
			RareWins = pp.RareWins; EpicWins = pp.EpicWins;
			DrySpins = pp.DrySpins; MaxDry = pp.MaxDry;
			ZombieJackpots = pp.ZombieJackpots; Demolishers = pp.Demolishers; Hordes = pp.Hordes;
			for (int t = 1; t <= 5; t++)
			{
				int n, pity;
				pp.TierSpins.TryGetValue(t, out n);
				pp.PityDry.TryGetValue(t, out pity);
				TierSpins[t] = n; Pity[t] = pity;
			}
			Collection.Clear();
			foreach (var kv in pp.Collection) Collection[kv.Key] = kv.Value;
			Claims.Clear();
			foreach (var c in pp.Claims) Claims.Add(c);
			History.Clear();
			foreach (var h in pp.History) History.Add(h);
			Contracts.Clear();
			foreach (var d in CaseContracts.GetDefs(pp))
				Contracts.Add(new ContractDef
				{
					Id = d.Id, Type = d.Type, Target = d.Target,
					Reward = d.Reward, Count = d.Count, Title = d.Title,
					TargetTier = d.TargetTier,
					Claimed = d.Claimed, ClaimedAt = d.ClaimedAt ?? "",
				});
			Ready = true;
		}

		public static string Snapshot(EntityPlayer p)
		{
			var pp = CaseProgress.Get(p);
			if (pp == null) return "";
			var sb = new StringBuilder();
			Field(sb, pp.Name);
			Num(sb, pp.Spins); Num(sb, pp.TokensSpent); Num(sb, pp.CasesSpent);
			Num(sb, pp.BestTier); Num(sb, pp.BestQuality);
			Field(sb, pp.BestName);
			Num(sb, pp.RareWins); Num(sb, pp.EpicWins); Num(sb, pp.DrySpins); Num(sb, pp.MaxDry);
			Num(sb, pp.ZombieJackpots); Num(sb, pp.Demolishers); Num(sb, pp.Hordes);

			var spins = new StringBuilder();
			var pity = new StringBuilder();
			for (int t = 1; t <= 5; t++)
			{
				int n, d;
				pp.TierSpins.TryGetValue(t, out n);
				pp.PityDry.TryGetValue(t, out d);
				if (t > 1) { spins.Append(','); pity.Append(','); }
				spins.Append(n); pity.Append(d);
			}
			Field(sb, spins.ToString()); Field(sb, pity.ToString());

			var col = new StringBuilder();
			bool first = true;
			foreach (var kv in pp.Collection)
			{
				if (!first) col.Append(LS);
				first = false;
				col.Append(kv.Key); col.Append(US); col.Append(kv.Value);
			}
			Field(sb, col.ToString());

			var hist = new StringBuilder();
			for (int i = 0; i < pp.History.Count; i++)
			{
				var h = pp.History[i];
				if (i > 0) hist.Append(LS);
				hist.Append(h.Tier); hist.Append(US); hist.Append(h.Name ?? "");
				hist.Append(US); hist.Append(h.Quality); hist.Append(US);
				hist.Append(h.Kind ?? ""); hist.Append(US); hist.Append(h.Time ?? "");
			}
			Field(sb, hist.ToString());

			var claims = new StringBuilder();
			first = true;
			foreach (var c in pp.Claims)
			{
				if (!first) claims.Append(LS);
				first = false; claims.Append(c);
			}
			Field(sb, claims.ToString());

			var defs = new StringBuilder();
			var activeDefs = CaseContracts.GetDefs(pp);
			for (int i = 0; i < activeDefs.Count; i++)
			{
				var d = activeDefs[i];
				if (i > 0) defs.Append(LS);
				defs.Append(d.Id); defs.Append(US); defs.Append(d.Type); defs.Append(US);
				defs.Append(d.Target); defs.Append(US); defs.Append(d.Reward); defs.Append(US);
				defs.Append(d.Count); defs.Append(US); defs.Append(d.Title ?? ""); defs.Append(US);
				defs.Append(d.Claimed ? "1" : "0"); defs.Append(US); defs.Append(d.ClaimedAt ?? "");
				defs.Append(US); defs.Append(d.TargetTier);
			}
			Field(sb, defs.ToString());
			Num(sb, BatchSerial);
			var blines = new StringBuilder();
			var bicons = new StringBuilder();
			for (int i = 0; i < BatchLines.Count; i++)
			{
				if (i > 0) { blines.Append(LS); bicons.Append(LS); }
				blines.Append(BatchLines[i] ?? "");
				bicons.Append(i < BatchIcons.Count ? (BatchIcons[i] ?? "") : "");
			}
			Field(sb, blines.ToString());
			Field(sb, bicons.ToString(), true);
			return sb.ToString();
		}

		public static void Apply(string payload)
		{
			if (string.IsNullOrEmpty(payload)) return;
			string[] f = payload.Split(FS);
			if (f.Length < 23) return;
			try
			{
				Name = f[0];
				Spins = I(f[1]); TokensSpent = I(f[2]); CasesSpent = I(f[3]);
				BestTier = I(f[4]); BestQuality = I(f[5]); BestName = f[6];
				RareWins = I(f[7]); EpicWins = I(f[8]); DrySpins = I(f[9]); MaxDry = I(f[10]);
				ZombieJackpots = I(f[11]); Demolishers = I(f[12]); Hordes = I(f[13]);
				ReadInts(f[14], TierSpins); ReadInts(f[15], Pity);

				Collection.Clear();
				foreach (var rec in Split(f[16]))
				{
					var v = rec.Split(US);
					if (v.Length == 2 && v[0].Length > 0) Collection[v[0]] = I(v[1]);
				}

				History.Clear();
				foreach (var rec in Split(f[17]))
				{
					var v = rec.Split(US);
					if (v.Length < 2) continue;
					History.Add(new DropRecord
					{
						Tier = I(v[0]), Name = v[1],
						Quality = v.Length > 2 ? I(v[2]) : 0,
						Kind = v.Length > 3 ? v[3] : "",
						Time = v.Length > 4 ? v[4] : "",
					});
				}

				Claims.Clear();
				foreach (var id in Split(f[18])) if (id.Length > 0) Claims.Add(id);

				Contracts.Clear();
				foreach (var rec in Split(f[19]))
				{
					var v = rec.Split(US);
					if (v.Length < 6) continue;
					Contracts.Add(new ContractDef
					{
						Id = v[0], Type = v[1], Target = I(v[2]),
						Reward = v[3], Count = I(v[4]), Title = v[5],
						Claimed = v.Length > 6 && v[6] == "1",
						ClaimedAt = v.Length > 7 ? v[7] : "",
						TargetTier = v.Length > 8 ? I(v[8]) : 0,
					});
				}
				BatchSerial = I(f[20]);
				BatchLines.Clear(); BatchIcons.Clear();
				string[] bl = Split(f[21]), bi = Split(f[22]);
				for (int i = 0; i < bl.Length; i++)
				{
					BatchLines.Add(bl[i]);
					BatchIcons.Add(i < bi.Length ? bi[i] : "");
				}
				Ready = true;
			}
			catch (Exception ex) { Log.Out("[CasesMod][ui] снимок прогресса: " + ex.Message); }
		}

		private static string[] Split(string s)
		{
			return string.IsNullOrEmpty(s) ? new string[0] : s.Split(LS);
		}

		private static void ReadInts(string s, int[] target)
		{
			if (string.IsNullOrEmpty(s)) return;
			string[] p = s.Split(',');
			for (int i = 0; i < target.Length && i < p.Length; i++) target[i] = I(p[i]);
		}

		private static void Field(StringBuilder sb, string value, bool last = false)
		{
			sb.Append(value == null ? "" : value);
			if (!last) sb.Append(FS);
		}

		private static void Num(StringBuilder sb, int value)
		{
			sb.Append(value.ToString(CultureInfo.InvariantCulture));
			sb.Append(FS);
		}

		private static int I(string s)
		{
			int v;
			return int.TryParse(s, NumberStyles.Integer, CultureInfo.InvariantCulture, out v) ? v : 0;
		}
	}
}
