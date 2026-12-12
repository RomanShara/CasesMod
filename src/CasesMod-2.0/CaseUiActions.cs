using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace CasesMod
{
	// Действия окна. Клиент только вызывает Request и показывает ответ.
	// Вся проверка баланса и выдача живут здесь и запускаются на владельце мира.
	public static class CaseUiActions
	{
		public const byte Claim = NetPackageCaseEvent.KindUiClaimRequest;
		public const byte Exchange = NetPackageCaseEvent.KindUiExchangeRequest;
		public const byte Upgrade = NetPackageCaseEvent.KindUiUpgradeRequest;
		public const byte Batch = NetPackageCaseEvent.KindUiBatchRequest;

		private static readonly System.Random rng = new System.Random();

		public static void Request(byte action, int tier, int amount, string id)
		{
			if (PlayerAccess.IsAuthority)
			{
				CaseUiData.Notice = Execute(PlayerAccess.Player, action, tier, amount, id);
				CaseUiData.RefreshLocal();
				return;
			}
			if (NetBridge.RequestUi(action, tier, amount, id)) return;
			CaseUiData.Notice = PlayerAccess.Loc("caseNoServer");
		}

		public static string Execute(EntityPlayer p, byte action, int tier, int amount, string id)
		{
			if (p == null) return "No player in the world.";
			EntityPlayer old = CaseProgress.ContextPlayer;
			CaseProgress.ContextPlayer = p;
			try
			{
				switch (action)
				{
					case Claim: return ClaimContract(p, id);
					case Exchange: return ExchangeTokens(p, tier, amount);
					case Upgrade: return UpgradeCases(p, tier, amount);
					case Batch: return OpenBatch(p, tier, amount);
					default: return "Unknown action.";
				}
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][ui] действие " + action + ": " + ex.Message);
				return "Action failed: " + ex.Message;
			}
			finally { CaseProgress.ContextPlayer = old; }
		}

		private static string ClaimContract(EntityPlayer p, string id)
		{
			var pp = CaseProgress.Get(p);
			if (pp == null) return "No progress for this player.";
			var d = CaseContracts.Get(pp, id);
			if (d == null) return "Unknown contract.";
			if (pp.Claims.Contains(d.Id)) return PlayerAccess.Loc("caseUiClaimedAlready");
			if (!CaseContracts.Complete(pp, d))
				return PlayerAccess.Loc("caseUiClaimedNo") + " " +
					Math.Min(CaseContracts.Current(pp, d), d.Target) + "/" + d.Target;

			for (int i = 0; i < d.Count; i++)
				if (!CaseInventory.Give(p, d.Reward, 1))
				{
					for (int j = 0; j < i; j++) CaseInventory.Take(p, d.Reward, 1);
					return PlayerAccess.Loc("caseUiNeedSlots");
				}
			pp.Claims.Add(d.Id);
			// Запускаем ротацию: через 1 час слот перейдёт на следующий уровень.
			foreach (var kv in pp.ActiveContracts)
			{
				var ac = kv.Value;
				if (ac != null && string.Equals(ac.Id, d.Id, StringComparison.OrdinalIgnoreCase))
				{
					ac.Claimed = true;
					ac.ClaimedAt = DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture);
				}
			}
			CaseProgress.Save();
			return string.Format(PlayerAccess.Loc("caseUiClaimed"), CaseUiData.ContractTitle(d));
		}

		private static string ExchangeTokens(EntityPlayer p, int tier, int amount)
		{
			var c = CaseCatalog.Get(tier);
			if (c == null) return PlayerAccess.Loc("caseExchangeBadTier");
			int n = ClampAmount(amount);
			int need = Math.Max(1, CaseConfig.ExchangeTokensPerCase) * n;
			if (CaseInventory.Count(p, c.Token) < need)
				return PlayerAccess.Loc("caseExchangeNoItems");
			if (!CaseInventory.Take(p, c.Token, need))
				return PlayerAccess.Loc("caseExchangeNoItems");
			if (!CaseInventory.Give(p, c.CaseItem, n))
			{
				CaseInventory.Give(p, c.Token, need);
				return PlayerAccess.Loc("caseUiNeedSlots");
			}
			return string.Format(PlayerAccess.Loc("caseExchangeDone"), PlayerAccess.ItemName(c.CaseItem) + " x" + n);
		}

		private static string UpgradeCases(EntityPlayer p, int tier, int amount)
		{
			if (tier >= CaseCatalog.Count) return PlayerAccess.Loc("caseUpgradeMax");
			var from = CaseCatalog.Get(tier);
			var to = CaseCatalog.Get(tier + 1);
			if (from == null || to == null) return PlayerAccess.Loc("caseExchangeBadTier");
			int n = ClampAmount(amount);
			int need = Math.Max(1, CaseConfig.ExchangeCasesPerUpgrade) * n;
			if (CaseInventory.Count(p, from.CaseItem) < need)
				return PlayerAccess.Loc("caseExchangeNoItems");
			if (!CaseInventory.Take(p, from.CaseItem, need))
				return PlayerAccess.Loc("caseExchangeNoItems");
			if (!CaseInventory.Give(p, to.CaseItem, n))
			{
				CaseInventory.Give(p, from.CaseItem, need);
				return PlayerAccess.Loc("caseUiNeedSlots");
			}
			return string.Format(PlayerAccess.Loc("caseUpgradeDone"), PlayerAccess.ItemName(to.CaseItem) + " x" + n);
		}

		// Пакетное открытие без ленты. Приз, списание, события и прогресс считает
		// сервер; клиент получает только итоговую строку и новый снимок данных.
		private static string OpenBatch(EntityPlayer p, int tier, int amount)
		{
			var c = CaseCatalog.Get(tier);
			if (c == null) return PlayerAccess.Loc("caseExchangeBadTier");
			int want = ClampAmount(amount);
			int n = Math.Min(want, Math.Min(CaseInventory.Count(p, c.Token), CaseInventory.Count(p, c.CaseItem)));
			if (n <= 0) return PlayerAccess.Loc("caseBatchNoPairs");

			var lines = new List<string>();
			var icons = new List<string>();
			int done = 0;
			for (int i = 0; i < n; i++)
			{
				if (!CaseInventory.Take(p, c.Token, 1)) break;
				if (!CaseInventory.Take(p, c.CaseItem, 1))
				{
					CaseInventory.Give(p, c.Token, 1);
					break;
				}
				CaseProgress.RecordSpinStart(c, p);

				bool zombie = c.ZombieChance > 0 && rng.Next(100) < c.ZombieChance;
				RewardDef r = zombie ? null : RewardPool.RollEffective(c, rng);
				bool jackpot = zombie || (r != null && (r.Kind == "horde" || r.Kind == "demolisher"));
				if (!jackpot && c.ExtraChance > 0 && c.Extra.Count > 0 && rng.Next(100) < c.ExtraChance)
					r = RollWeighted(c.Extra);

				int spawned = 0, demo = 0;
				bool horde = false;
				string book = null;
				string line;
				if (zombie)
				{
					spawned = ZombieJackpotService.TriggerFor(c, p, p.GetPosition());
					line = PlayerAccess.Loc("caseZombieJackpot") + " (" + spawned + ")";
				}
				else if (r != null)
				{
					if (r.Kind == "horde")
					{
						horde = WanderingHordeService.TriggerFor(p);
						line = PlayerAccess.Loc("caseHorde");
					}
					else if (r.Kind == "demolisher")
					{
						demo = CaseOpeningService.SpawnDemolishers(p, r.Count);
						line = PlayerAccess.Loc("caseDemolisherJackpot") + " (" + demo + ")";
					}
					else if (r.Kind == "item")
					{
						var res = InventoryDelivery.DeliverTo(p, r, c);
						line = PlayerAccess.ItemName(r.Name) + (r.Count > 1 ? " x" + r.Count : "") +
							(res.Quality > 0 ? " Q" + res.Quality : "") +
							(res.Delivered ? "" : " [" + PlayerAccess.Loc("casePlaceFailed") + "]");
					}
					else if (r.Kind == "book")
					{
						int bt;
						if (!int.TryParse(r.Name, out bt) || bt < 1) bt = c.Tier;
						book = LootRewardService.PickBook(bt);
						if (!string.IsNullOrEmpty(book))
						{
							var br = new RewardDef { Kind = "item", Name = book, Count = 1, Category = RewardCategory.Loot };
							InventoryDelivery.DeliverTo(p, br, c);
						}
						line = PlayerAccess.Loc("caseLootBook") + ": " + PlayerAccess.ItemName(book);
					}
					else if (r.Kind == "container")
					{
						bool ok = LootRewardService.SpawnContainer(r.Name, p);
						line = PlayerAccess.Loc("caseCat_crate") + (ok ? "" : " [" + PlayerAccess.Loc("casePlaceFailed") + "]");
					}
					else if (r.Kind == "airdrop")
					{
						bool ok = LootRewardService.SpawnAirDrop(p);
						line = PlayerAccess.Loc("caseCat_airdrop") + (ok ? "" : " [" + PlayerAccess.Loc("casePlaceFailed") + "]");
					}
					else if (r.Kind == "skillpoints")
					{
						InventoryDelivery.GiveSkillPointsTo(p, r.Count);
						line = PlayerAccess.Loc("casePoints") + ": +" + r.Count;
					}
					else if (r.Kind == "buff")
					{
						InventoryDelivery.GiveBuffTo(p, r.Name);
						line = PlayerAccess.BuffName(r.Name);
					}
					else line = r.Kind;
				}
				else line = PlayerAccess.Loc("caseEmptyPool");

				CaseProgress.RecordReward(c, r, zombie, demo, horde, book, p);
				lines.Add(line);
				icons.Add(BatchIconFor(r, zombie, book));
				done++;
			}
			CaseProgress.Save();
			CaseUiData.BatchLines.Clear();
			CaseUiData.BatchLines.AddRange(lines);
			CaseUiData.BatchIcons.Clear();
			CaseUiData.BatchIcons.AddRange(icons);
			CaseUiData.BatchSerial++;
			string summary = string.Format(PlayerAccess.Loc("caseBatchDone"), done,
				string.Join("; ", lines.ToArray()));
			Log.Out("[CasesMod][batch] XUi тир " + tier + " x" + done + ": " + summary);
			return "";
		}

		private static string BatchIconFor(RewardDef r, bool zombie, string book)
		{
			if (zombie) return "kind_zombie";
			if (r == null) return "kind_missing";
			switch (r.Kind)
			{
				case "item": return string.IsNullOrEmpty(r.Name) ? "kind_missing" : r.Name;
				case "book": return !string.IsNullOrEmpty(book) ? book : "schematicMaster";
				case "container":
					return LootRewardService.IconFor(r.Name) ?? LootRewardService.FamilyIcon(r.Name) ?? "kind_missing";
				case "airdrop": return "kind_airdrop";
				case "horde": return "kind_horde";
				case "demolisher": return "kind_demolisher";
				case "skillpoints": return "kind_sp";
				case "buff": return "kind_buff";
				default: return "kind_missing";
			}
		}

		private static int ClampAmount(int amount)
		{
			return Mathf.Clamp(amount, 1, 10);
		}

		private static RewardDef RollWeighted(List<RewardDef> pool)
		{
			if (pool == null || pool.Count == 0) return null;
			int total = 0;
			foreach (var r in pool) if (r != null) total += Math.Max(1, r.Weight);
			if (total <= 0) return pool[0];
			int roll = rng.Next(total), acc = 0;
			foreach (var r in pool)
			{
				acc += Math.Max(1, r.Weight);
				if (roll < acc) return r;
			}
			return pool[pool.Count - 1];
		}
	}

	// Инвентарь конкретного игрока. PlayerAccess работает только с локальным
	// игроком и поэтому не годится для выделенного сервера.
	internal static class CaseInventory
	{
		public static int Count(EntityPlayer p, string itemName)
		{
			try
			{
				var iv = ItemClass.GetItem(itemName, false);
				if (iv == null || iv.IsEmpty()) return 0;
				int n = 0;
				if (p.bag != null) n += p.bag.GetItemCount(iv);
				if (p.inventory != null) n += p.inventory.GetItemCount(iv);
				return n;
			}
			catch { return 0; }
		}

		public static bool Take(EntityPlayer p, string itemName, int count)
		{
			try
			{
				var iv = ItemClass.GetItem(itemName, false);
				if (iv == null || iv.IsEmpty()) return false;
				int left = count;
				if (p.bag != null) left -= p.bag.DecItem(iv, left, false, null);
				if (left > 0 && p.inventory != null) left -= p.inventory.DecItem(iv, left, false, null);
				return left <= 0;
			}
			catch { return false; }
		}

		public static bool Give(EntityPlayer p, string itemName, int count)
		{
			try
			{
				var iv = ItemClass.GetItem(itemName, false);
				if (iv == null || iv.IsEmpty()) return false;
				var stack = new ItemStack(iv.Clone(), count);
				// Bag.AddItem обнуляет count только при стеке в уже существующую
				// ячейку. При размещении в пустую ячейку он копирует count и оставляет
				// переданный стак нетронутым, поэтому проверять stack.count нельзя:
				// вторая награда контракта улетала к ногам хотя место было.
				if (p.bag != null && p.bag.AddItem(stack)) return true;
				if (p.inventory != null && p.inventory.AddItem(stack)) return true;
				return InventoryDelivery.DropAtFeet(p, stack);
			}
			catch { return false; }
		}
	}
}
