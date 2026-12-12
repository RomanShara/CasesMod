using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Xml;
using UnityEngine;

namespace CasesMod
{
	// Одна запись истории. Хранится последние N наград, чтобы окно и команды
	// могли показать игроку, что он уже получал.
	public class DropRecord
	{
		public int Tier;
		public string Kind = "";
		public string Name = "";
		public int Quality;
		public string Time = "";
	}

	// Состояние одного активного контракта игрока. Вращение: после получения
	// награды контракт помечается выполненным, а через час слот переходит
	// на следующий уровень (всего 50 уровней на слот, 5 слотов = 250).
	public class ActiveContract
	{
		public int Slot;
		public int Level;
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

	// Прогресс одного игрока. Всё, что относится к мета-системам 3.0:
	// статистика, история, коллекция, pity и счётчики контрактов.
	public class PlayerProgress
	{
		public string Key = "";
		public string Name = "";
		// Состояние миграции (только для учёта ручного переноса;
		// автоматическая миграция отключена).
		public string MigrationState = "none";
		public string MigratedToKey = "";
		public string LegacySourceKey = "";
		// Источник записи: legacy (старый формат) / fallback (новый, без Platform ID) / platform.
		public string Source = "legacy";
		public int Spins;
		public int TokensSpent;
		public int CasesSpent;
		public int BestTier;
		public int BestQuality;
		public string BestName = "";
		public string BestKind = "";
		public int ZombieJackpots;
		public int Demolishers;
		public int Hordes;
		public int RareWins;
		public int EpicWins;
		public int DrySpins;
		public int MaxDry;
		public readonly Dictionary<int, int> TierSpins = new Dictionary<int, int>();
		public readonly Dictionary<int, int> PityDry = new Dictionary<int, int>();
		public readonly Dictionary<string, int> Collection = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
		public readonly List<DropRecord> History = new List<DropRecord>();
		public readonly HashSet<string> Claims = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
		public readonly Dictionary<int, ActiveContract> ActiveContracts = new Dictionary<int, ActiveContract>();
	}

	// Серверный прогресс мира. Файл лежит рядом с WorldLootConfig.xml:
	// <save>/CasesMod/Progress.xml. Клиентский интерфейс только читает его.
	public static class CaseProgress
	{
		private static readonly Dictionary<string, PlayerProgress> players =
			new Dictionary<string, PlayerProgress>(StringComparer.OrdinalIgnoreCase);
		private static bool loaded;
		private static readonly object sync = new object();
		private static string filePath = "";

		public static string FilePath { get { EnsureLoaded(); return filePath; } }

		// На выделенном сервере локального игрока нет. Пока сервер обрабатывает
		// действие из XUi, контекст явно задаёт игрока-заявителя.
		public static EntityPlayer ContextPlayer;

		public static PlayerProgress Current { get { return Get(ContextPlayer ?? PlayerAccess.Player); } }

		public static PlayerProgress Get(EntityPlayer p)
		{
			if (p == null || !CaseConfig.ProgressEnabled) return null;
			lock (sync)
			{
				EnsureLoadedLocked();
				string key = KeyOf(p);
				PlayerProgress pp;
				if (!players.TryGetValue(key, out pp))
				{
					// Автоматической миграции нет. Старые записи (по нику/e<entityId>)
					// остаются нетронутыми для ручного восстановления администратором.
					pp = new PlayerProgress { Key = key, Name = NameOf(p) };
					// Новая запись через fallback (если нет Platform ID) помечается отдельно.
					pp.Source = key.StartsWith("p:", StringComparison.OrdinalIgnoreCase) ? "platform" : "fallback";
					players[key] = pp;
				}
				CaseContracts.Ensure(pp);
				string name = NameOf(p);
				if (!string.IsNullOrEmpty(name)) pp.Name = name;
				return pp;
			}
		}

		private static string NameOf(EntityPlayer p)
		{
			try { return p != null && !string.IsNullOrEmpty(p.PlayerDisplayName) ? p.PlayerDisplayName.Trim() : ""; }
			catch { return ""; }
		}

		// Ключ: платформенный ID (Steam/EOS/...), иначе ник, иначе e<entityId>.
		// Платформенный ключ не меняется при смене ника и не склеивает тёзок.
		private static string KeyOf(EntityPlayer p)
		{
			string platform = PlatformKeyOf(p);
			if (!string.IsNullOrEmpty(platform)) return "p:" + platform;
			return LegacyKeyOf(p);
		}

		private static string PlatformKeyOf(EntityPlayer p)
		{
			try
			{
				var data = p != null ? p.PersistentPlayerData : null;
				if (data != null)
				{
					string s = IdString(data.PrimaryId);
					if (!string.IsNullOrEmpty(s)) return s;
					s = IdString(data.NativeId);
					if (!string.IsNullOrEmpty(s)) return s;
				}
			}
			catch { }
			try
			{
				// Локальный игрок в сингле и на клиенте сервера: PersistentPlayerData
				// может быть ещё не готов, но платформенный ID уже известен.
				if (p is EntityPlayerLocal)
				{
					string s = IdString(Platform.PlatformManager.InternalLocalUserIdentifier);
					if (!string.IsNullOrEmpty(s)) return s;
				}
			}
			catch { }
			return "";
		}

		private static string IdString(PlatformUserIdentifierAbs id)
		{
			if (id == null) return "";
			try
			{
				// CombinedString это уже готовый вид Steam_765... / EOS_...,
				// одинаковый на клиенте и на сервере.
				string combined = id.CombinedString;
				if (!string.IsNullOrEmpty(combined)) return combined.Trim();
				string platform = id.PlatformIdentifierString;
				string user = id.ReadablePlatformUserIdentifier;
				if (!string.IsNullOrEmpty(user))
					return (string.IsNullOrEmpty(platform) ? "" : platform.Trim() + ":") + user.Trim();
				return string.IsNullOrEmpty(platform) ? "" : platform.Trim();
			}
			catch { return ""; }
		}

		private static string LegacyKeyOf(EntityPlayer p)
		{
			string name = NameOf(p);
			if (!string.IsNullOrEmpty(name)) return name.ToLowerInvariant();
			try { return "e" + p.entityId; } catch { return "unknown"; }
		}

		public static void EnsureLoaded()
		{
			lock (sync)
			{
				if (loaded) return;
				loaded = true;
			try
			{
				string save = GameIO.GetSaveGameDir();
				if (string.IsNullOrEmpty(save)) return;
				filePath = Path.Combine(save, "CasesMod", "Progress.xml");
				if (File.Exists(filePath)) Load(filePath);
			}
			catch (Exception ex) { Log.Out("[CasesMod][progress] загрузка: " + ex.Message); }
			}
		}

		private static void EnsureLoadedLocked()
		{
			// Предполагает, что sync уже захвачен вызывающим.
			if (loaded) return;
			loaded = true;
			try
			{
				string save = GameIO.GetSaveGameDir();
				if (string.IsNullOrEmpty(save)) return;
				filePath = Path.Combine(save, "CasesMod", "Progress.xml");
				if (File.Exists(filePath)) Load(filePath);
			}
			catch (Exception ex) { Log.Out("[CasesMod][progress] загрузка: " + ex.Message); }
		}

		public static void Save()
		{
			if (!CaseConfig.ProgressEnabled || string.IsNullOrEmpty(filePath)) return;
			lock (sync)
			{
			try
			{
				var doc = new XmlDocument();
				doc.AppendChild(doc.CreateXmlDeclaration("1.0", "UTF-8", null));
				var root = doc.CreateElement("Progress");
				root.SetAttribute("version", "1");
				doc.AppendChild(root);
				foreach (var kv in players)
				{
					var pp = kv.Value;
					if (pp == null) continue;
					var pe = doc.CreateElement("Player");
					pe.SetAttribute("key", pp.Key ?? "");
					pe.SetAttribute("name", pp.Name ?? "");
					pe.SetAttribute("migrationState", pp.MigrationState ?? "none");
					pe.SetAttribute("migratedTo", pp.MigratedToKey ?? "");
					pe.SetAttribute("legacySource", pp.LegacySourceKey ?? "");
					pe.SetAttribute("source", pp.Source ?? "legacy");
					pe.SetAttribute("spins", pp.Spins.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("tokensSpent", pp.TokensSpent.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("casesSpent", pp.CasesSpent.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("bestTier", pp.BestTier.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("bestQuality", pp.BestQuality.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("bestName", pp.BestName ?? "");
					pe.SetAttribute("bestKind", pp.BestKind ?? "");
					pe.SetAttribute("zombieJackpots", pp.ZombieJackpots.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("demolishers", pp.Demolishers.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("hordes", pp.Hordes.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("rareWins", pp.RareWins.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("epicWins", pp.EpicWins.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("drySpins", pp.DrySpins.ToString(CultureInfo.InvariantCulture));
					pe.SetAttribute("maxDry", pp.MaxDry.ToString(CultureInfo.InvariantCulture));
					foreach (var t in pp.TierSpins)
					{
						var te = doc.CreateElement("Tier");
						te.SetAttribute("tier", t.Key.ToString(CultureInfo.InvariantCulture));
						te.SetAttribute("spins", t.Value.ToString(CultureInfo.InvariantCulture));
						int pity;
						pp.PityDry.TryGetValue(t.Key, out pity);
						te.SetAttribute("pity", pity.ToString(CultureInfo.InvariantCulture));
						pe.AppendChild(te);
					}
					var hist = doc.CreateElement("History");
					foreach (var h in pp.History)
					{
						var he = doc.CreateElement("Drop");
						he.SetAttribute("tier", h.Tier.ToString(CultureInfo.InvariantCulture));
						he.SetAttribute("kind", h.Kind ?? "");
						he.SetAttribute("name", h.Name ?? "");
						he.SetAttribute("quality", h.Quality.ToString(CultureInfo.InvariantCulture));
						he.SetAttribute("time", h.Time ?? "");
						hist.AppendChild(he);
					}
					pe.AppendChild(hist);
					var col = doc.CreateElement("Collection");
					foreach (var item in pp.Collection)
					{
						var ie = doc.CreateElement("Item");
						ie.SetAttribute("name", item.Key ?? "");
						ie.SetAttribute("count", item.Value.ToString(CultureInfo.InvariantCulture));
						col.AppendChild(ie);
					}
					pe.AppendChild(col);
					var claims = doc.CreateElement("Claims");
					foreach (var claim in pp.Claims)
					{
						var ce = doc.CreateElement("Contract");
						ce.SetAttribute("id", claim ?? "");
						claims.AppendChild(ce);
					}
					pe.AppendChild(claims);
					var active = doc.CreateElement("ActiveContracts");
					foreach (var akv in pp.ActiveContracts)
					{
						var ac = akv.Value;
						if (ac == null) continue;
						var ae = doc.CreateElement("Contract");
						ae.SetAttribute("slot", akv.Key.ToString(CultureInfo.InvariantCulture));
						ae.SetAttribute("level", ac.Level.ToString(CultureInfo.InvariantCulture));
						ae.SetAttribute("id", ac.Id ?? "");
						ae.SetAttribute("type", ac.Type ?? "spins");
						ae.SetAttribute("target", ac.Target.ToString(CultureInfo.InvariantCulture));
						ae.SetAttribute("reward", ac.Reward ?? "");
						ae.SetAttribute("count", ac.Count.ToString(CultureInfo.InvariantCulture));
						ae.SetAttribute("title", ac.Title ?? "");
						ae.SetAttribute("targetTier", ac.TargetTier.ToString(CultureInfo.InvariantCulture));
						ae.SetAttribute("claimed", ac.Claimed ? "true" : "false");
						ae.SetAttribute("claimedAt", ac.ClaimedAt ?? "");
						active.AppendChild(ae);
					}
					pe.AppendChild(active);
					root.AppendChild(pe);
				}
				string dir = Path.GetDirectoryName(filePath);
				if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
				string tmp = filePath + ".tmp";
				doc.Save(tmp);

				// Проверка временного XML до замены основного файла.
				try
				{
					var checkDoc = new XmlDocument();
					checkDoc.Load(tmp);
					if (checkDoc.DocumentElement == null || checkDoc.DocumentElement.Name != "Progress")
						throw new Exception("Временный XML не содержит корневой элемент Progress");
				}
				catch (Exception vex)
				{
					Log.Out("[CasesMod][progress] проверка tmp не пройдена: " + vex.Message);
					try { if (File.Exists(tmp)) File.Delete(tmp); } catch { }
					return;
				}

				// Уникальное имя backup: миллисекунды + числовой суффикс при совпадении.
				string backupPath = filePath + ".bak";
				if (File.Exists(backupPath))
				{
					backupPath = filePath + ".bak." + DateTime.Now.ToString("yyyyMMdd_HHmmss_fff", CultureInfo.InvariantCulture);
					int suffix = 1;
					while (File.Exists(backupPath))
					{
						backupPath = filePath + ".bak." + DateTime.Now.ToString("yyyyMMdd_HHmmss_fff", CultureInfo.InvariantCulture) + "_" + suffix;
						suffix++;
					}
				}

				try
				{
					if (File.Exists(filePath))
						File.Replace(tmp, filePath, backupPath);
					else
						File.Move(tmp, filePath);
					Log.Out("[CasesMod][progress] сохранено: " + filePath + (File.Exists(backupPath) ? " (backup: " + Path.GetFileName(backupPath) + ")" : ""));
				}
				catch (Exception rex)
				{
					Log.Out("[CasesMod][progress] ошибка атомарной замены: " + rex.GetType().Name + " " + rex.Message);
					// tmp остаётся на диске для восстановления; filePath не тронут.
				}
			}
			catch (Exception ex) { Log.Out("[CasesMod][progress] сохранение: " + ex.Message); }
			}
		}

		private static void Load(string path)
		{
			try
			{
				var doc = new XmlDocument();
				doc.Load(path);
				var root = doc.DocumentElement;
				if (root == null || root.Name != "Progress") return;
				players.Clear();
				foreach (XmlNode n in root.ChildNodes)
				{
					if (n.NodeType != XmlNodeType.Element || n.Name != "Player") continue;
					var pp = new PlayerProgress
					{
						Key = Attr(n, "key", ""),
						Name = Attr(n, "name", ""),
						MigrationState = Attr(n, "migrationState", "none"),
						MigratedToKey = Attr(n, "migratedTo", ""),
						LegacySourceKey = Attr(n, "legacySource", ""),
						Source = Attr(n, "source", "legacy"),
						Spins = Int(n, "spins", 0),
						TokensSpent = Int(n, "tokensSpent", 0),
						CasesSpent = Int(n, "casesSpent", 0),
						BestTier = Int(n, "bestTier", 0),
						BestQuality = Int(n, "bestQuality", 0),
						BestName = Attr(n, "bestName", ""),
						BestKind = Attr(n, "bestKind", ""),
						ZombieJackpots = Int(n, "zombieJackpots", 0),
						Demolishers = Int(n, "demolishers", 0),
						Hordes = Int(n, "hordes", 0),
						RareWins = Int(n, "rareWins", 0),
						EpicWins = Int(n, "epicWins", 0),
						DrySpins = Int(n, "drySpins", 0),
						MaxDry = Int(n, "maxDry", 0),
					};
					foreach (XmlNode c in n.ChildNodes)
					{
						if (c.NodeType != XmlNodeType.Element) continue;
						if (c.Name == "Tier")
						{
							int t = Int(c, "tier", 0);
							if (t >= 1 && t <= 5)
							{
								pp.TierSpins[t] = Int(c, "spins", 0);
								pp.PityDry[t] = Int(c, "pity", 0);
							}
						}
						else if (c.Name == "History")
						{
							foreach (XmlNode h in c.ChildNodes)
							{
								if (h.NodeType != XmlNodeType.Element || h.Name != "Drop") continue;
								pp.History.Add(new DropRecord
								{
									Tier = Int(h, "tier", 0),
									Kind = Attr(h, "kind", ""),
									Name = Attr(h, "name", ""),
									Quality = Int(h, "quality", 0),
									Time = Attr(h, "time", ""),
								});
							}
						}
						else if (c.Name == "Collection")
						{
							foreach (XmlNode i in c.ChildNodes)
							{
								if (i.NodeType != XmlNodeType.Element || i.Name != "Item") continue;
								string name = Attr(i, "name", "");
								if (!string.IsNullOrEmpty(name)) pp.Collection[name] = Int(i, "count", 0);
							}
						}
						else if (c.Name == "Claims")
						{
							foreach (XmlNode i in c.ChildNodes)
							{
								if (i.NodeType != XmlNodeType.Element || i.Name != "Contract") continue;
								string id = Attr(i, "id", "");
								if (!string.IsNullOrEmpty(id)) pp.Claims.Add(id);
							}
						}
						else if (c.Name == "ActiveContracts")
						{
							foreach (XmlNode i in c.ChildNodes)
							{
								if (i.NodeType != XmlNodeType.Element || i.Name != "Contract") continue;
								var ac = new ActiveContract
								{
									Slot = Int(i, "slot", 0),
									Level = Int(i, "level", 0),
									Id = Attr(i, "id", ""),
									Type = Attr(i, "type", "spins"),
									Target = Int(i, "target", 1),
									Reward = Attr(i, "reward", ""),
									Count = Int(i, "count", 1),
									Title = Attr(i, "title", ""),
									TargetTier = Int(i, "targetTier", 0),
									Claimed = Attr(i, "claimed", "false") == "true",
									ClaimedAt = Attr(i, "claimedAt", ""),
								};
								if (ac.Target < 1) ac.Target = 1;
								if (ac.Count < 1) ac.Count = 1;
								pp.ActiveContracts[ac.Slot] = ac;
							}
						}
					}
					if (!string.IsNullOrEmpty(pp.Key)) players[pp.Key] = pp;
				}
				// Журнал legacy-записей, ожидающих ручного восстановления.
				var legacyKeys = new List<string>();
				foreach (var kv in players)
				{
					if (kv.Value == null || kv.Value.Source != "legacy") continue;
					legacyKeys.Add(kv.Key);
				}
				if (legacyKeys.Count > 0)
				{
					Log.Out("[CasesMod][progress] обнаружено legacy-записей (ожидают ручного восстановления): " + legacyKeys.Count);
					int shown = Math.Min(legacyKeys.Count, 10);
					for (int i = 0; i < shown; i++)
						Log.Out("[CasesMod][progress]   legacy-ключ: " + legacyKeys[i]);
					if (legacyKeys.Count > shown)
						Log.Out("[CasesMod][progress]   ... и ещё " + (legacyKeys.Count - shown));
				}
				Log.Out("[CasesMod][progress] загружено игроков: " + players.Count);
			}
			catch (Exception ex) { Log.Out("[CasesMod][progress] чтение: " + ex.Message); }
		}

		public static void RecordSpinStart(CaseDef c, EntityPlayer p)
		{
			if (!CaseConfig.ProgressEnabled || c == null) return;
			var pp = Get(p);
			if (pp == null) return;
			pp.Spins++;
			pp.TokensSpent++;
			pp.CasesSpent++;
			int n;
			pp.TierSpins.TryGetValue(c.Tier, out n);
			pp.TierSpins[c.Tier] = n + 1;
			Save();
		}

		public static void RecordReward(CaseDef c, RewardDef r, bool zombie, int demolishers, bool horde, string bookItem, EntityPlayer p = null)
		{
			if (!CaseConfig.ProgressEnabled || c == null) return;
			var pp = Get(p ?? ContextPlayer ?? PlayerAccess.Player);
			if (pp == null) return;

			pp.DrySpins++;
			if (pp.DrySpins > pp.MaxDry) pp.MaxDry = pp.DrySpins;

			int pity;
			pp.PityDry.TryGetValue(c.Tier, out pity);
			bool rare = IsRare(r) || zombie || horde || demolishers > 0;
			if (rare)
			{
				pp.RareWins++;
				pp.DrySpins = 0;
				pp.PityDry[c.Tier] = 0;
				if (c.Tier >= 5) pp.EpicWins++;
			}
			else pp.PityDry[c.Tier] = pity + 1;

			if (zombie) pp.ZombieJackpots++;
			if (horde) pp.Hordes++;
			if (demolishers > 0) pp.Demolishers++;

			string name = RewardName(r, bookItem);
			if (!string.IsNullOrEmpty(name) && (r != null && (r.Kind == "item" || r.Kind == "book")))
			{
				int n;
				pp.Collection.TryGetValue(name, out n);
				pp.Collection[name] = n + 1;
			}

			if (r != null && r.Kind == "item")
			{
				int q = CaseOpeningService.DeliveredQuality;
				if (c.Tier > pp.BestTier || (c.Tier == pp.BestTier && q > pp.BestQuality))
				{
					pp.BestTier = c.Tier;
					pp.BestQuality = q;
					pp.BestName = r.Name;
					pp.BestKind = r.Category;
				}
			}

			pp.History.Insert(0, new DropRecord
			{
				Tier = c.Tier,
				Kind = r != null ? r.Kind : "zombie",
				Name = name,
				Quality = CaseOpeningService.DeliveredQuality,
				Time = DateTime.Now.ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture),
			});
			int limit = Math.Max(5, Math.Min(100, CaseConfig.HistoryLimit));
			while (pp.History.Count > limit) pp.History.RemoveAt(pp.History.Count - 1);
			Save();
		}

		public static bool IsRare(RewardDef r)
		{
			if (r == null) return false;
			if (r.Kind == "horde" || r.Kind == "demolisher" || r.Kind == "airdrop") return true;
			if (r.Kind == "item" && r.Weight <= Math.Max(1, CaseConfig.PityRareWeightMax)) return true;
			return false;
		}

		// Мягкая pity: после серии неудач редкие записи получают больший вес.
		// Считается только на стороне владельца мира.
		public static float PityMultiplier(int tier, RewardDef r)
		{
			if (!CaseConfig.PityEnabled || r == null || !IsRare(r)) return 1f;
			var pp = Current;
			if (pp == null) return 1f;
			int dry;
			pp.PityDry.TryGetValue(tier, out dry);
			if (dry < CaseConfig.PityThreshold) return 1f;
			float m = 1f + (dry - CaseConfig.PityThreshold + 1) * CaseConfig.PityStep;
			return Math.Min(CaseConfig.PityMaxMult, m);
		}

		public static string ShortLine()
		{
			var pp = Current;
			if (pp == null) return "";
			string best = pp.BestTier > 0 ? ("T" + pp.BestTier + " " + pp.BestName) : "-";
			try { return string.Format(PlayerAccess.Loc("caseStatsLine"), pp.Spins, best, pp.DrySpins); }
			catch { return pp.Spins + " / " + best + " / " + pp.DrySpins; }
		}

		public static int CollectionTotal(int tier)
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
			return set.Count;
		}

		public static int CollectionCount(int tier)
		{
			return CollectionCount(Current, tier);
		}

		public static int CollectionCount(PlayerProgress pp, int tier)
		{
			var c = CaseCatalog.Get(tier);
			if (pp == null || c == null) return 0;
			var set = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
			foreach (var r in c.Rewards)
				if (r.Kind == "item" && !string.IsNullOrEmpty(r.Name)) set.Add(r.Name);
			var scan = ModItemScanner.ForCase(tier);
			if (scan != null)
				foreach (var r in scan)
					if (r.Kind == "item" && !string.IsNullOrEmpty(r.Name)) set.Add(r.Name);
			int n = 0;
			foreach (var item in set) if (pp.Collection.ContainsKey(item)) n++;
			return n;
		}

		public static string StatsText()
		{
			var pp = Current;
			if (pp == null) return "No player in the world.";
			var sb = new StringBuilder();
			sb.AppendLine("Case Roulette: " + pp.Name);
			sb.AppendLine("Spins: " + pp.Spins + " | tokens spent: " + pp.TokensSpent + " | cases spent: " + pp.CasesSpent);
			sb.AppendLine("Best: T" + pp.BestTier + " " + pp.BestName + (pp.BestQuality > 0 ? " (Q" + pp.BestQuality + ")" : ""));
			sb.AppendLine("Rare wins: " + pp.RareWins + " | Epic wins: " + pp.EpicWins + " | dry: " + pp.DrySpins + " | max dry: " + pp.MaxDry);
			sb.AppendLine("Jackpots: zombie " + pp.ZombieJackpots + ", horde " + pp.Hordes + ", demolisher " + pp.Demolishers);
			for (int t = 1; t <= CaseCatalog.Count; t++)
			{
				int n;
				pp.TierSpins.TryGetValue(t, out n);
				int pity;
				pp.PityDry.TryGetValue(t, out pity);
				sb.AppendLine("T" + t + ": spins " + n + ", pity " + pity + ", collection " + CollectionCount(t) + "/" + CollectionTotal(t));
			}
			return sb.ToString();
		}

		public static string HistoryText(int count)
		{
			var pp = Current;
			if (pp == null) return "No player in the world.";
			var sb = new StringBuilder();
			int n = Math.Min(Math.Max(1, count), pp.History.Count);
			for (int i = 0; i < n; i++)
			{
				var h = pp.History[i];
				sb.AppendLine(h.Time + " | T" + h.Tier + " | " + h.Kind + " | " + h.Name +
					(h.Quality > 0 ? " (Q" + h.Quality + ")" : ""));
			}
			if (n == 0) sb.AppendLine("History is empty.");
			return sb.ToString();
		}

		private static string RewardName(RewardDef r, string bookItem)
		{
			if (r == null) return "zombie";
			if (r.Kind == "item") return r.Name;
			if (r.Kind == "book") return string.IsNullOrEmpty(bookItem) ? "book" : bookItem;
			if (r.Kind == "container") return r.Name;
			if (r.Kind == "airdrop") return "airdrop";
			if (r.Kind == "buff") return r.Name;
			if (r.Kind == "skillpoints") return "skillpoints";
			if (r.Kind == "horde") return "horde";
			if (r.Kind == "demolisher") return "demolisher";
			return r.Kind;
		}

		private static string Attr(XmlNode n, string name, string def)
		{
			var a = n.Attributes[name];
			return a == null || string.IsNullOrEmpty(a.Value) ? def : a.Value;
		}

		private static int Int(XmlNode n, string name, int def)
		{
			var a = n.Attributes[name];
			int v;
			return a != null && int.TryParse(a.Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out v) ? v : def;
		}
	}
}
