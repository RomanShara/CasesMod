using System;
using System.Collections.Generic;
using System.Globalization;
using HarmonyLib;
using UnityEngine;
using UnityEngine.Scripting;

namespace CasesMod
{
	// Точки входа: Use на жетоне и блокировка боя при открытом окне.
	[HarmonyPatch(typeof(ItemActionOpenBundle), "ExecuteInstantAction")]
	public static class Patch_TokenUseInstant
	{
		public static bool Prefix(EntityAlive ent, ItemStack stack, bool isHeldItem, XUiC_ItemStack stackController, ref bool __result)
		{
			try
			{
				if (!CaseConfig.Enabled) return true; // мод выключен: ванилла сама
				int tier = CaseCatalog.TierOfToken(stack);
				if (tier <= 0) return true; // обычные бандлы идут в оригинал
				// Через кнопку Use жетон уже списан ваниллой (см. шапку класса) -
				// наш TryBegin жетон повторно не списывает.
				CaseOverlay.RequestSpin(tier, true);
				__result = true;
				return false;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][hook] instant: " + ex.Message);
				return true;
			}
		}
	}

	// Использование из рук; _bReleased, иначе двойное списание жетона.
	[HarmonyPatch(typeof(ItemActionOpenBundle), "ExecuteAction")]
	public static class Patch_TokenUseHeld
	{
		public static bool Prefix(ItemActionData _actionData, bool _bReleased)
		{
			try
			{
				if (!_bReleased) return true;
				if (!CaseConfig.Enabled) return true;
				var inv = _actionData != null ? _actionData.invData.itemStack : null;
				int tier = CaseCatalog.TierOfToken(inv);
				if (tier <= 0) return true;
				CaseOverlay.RequestSpin(tier, false);
				return false;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][hook] held: " + ex.Message);
				return true;
			}
		}
	}

	// Ранняя проверка ДО любых списаний: без кейса жетон не расходуется.
	[HarmonyPatch(typeof(ItemActionEntryUse), "OnActivated")]
	public static class Patch_TokenUseEntry
	{
		public static bool Prefix(ItemActionEntryUse __instance)
		{
			try
			{
				var ctrl = __instance.ItemController as XUiC_ItemStack;
				var stack = ctrl != null ? ctrl.ItemStack : null;
				int tier = CaseCatalog.TierOfToken(stack);
				if (tier <= 0) return true;
				var c = CaseCatalog.Get(tier);
				if (c == null) return true;
				if (CaseOpeningService.IsBusy) { PlayerAccess.Tooltip(PlayerAccess.Loc("caseBusy")); return false; }
				// События выполняет владелец мира: одиночная игра, хост или сервер по заявке
				// клиента. Отказ стоит ДО ванильного списания жетона, поэтому возвращать нечего.
				if (!PlayerAccess.IsAuthority)
				{
					if (!NetBridge.CanRequest)
					{
						PlayerAccess.Tooltip(PlayerAccess.Loc("caseNoServer"));
						return false;
					}
					if (!NetBridge.PackageReady)
					{
						PlayerAccess.Tooltip(PlayerAccess.Loc("caseServerFailed"));
						return false;
					}
				}
				if (PlayerAccess.CountOf(c.CaseItem) <= 0)
				{
					PlayerAccess.Tooltip(PlayerAccess.Loc("caseNeedCase"));
					// Окно всё равно открываем: игрок может смотреть состав,
					// обменивать жетоны и кейсы даже без кейса для прокрута.
					CaseOverlay.OpenMenu(tier);
					return false;
				}
				return true;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][hook] entry: " + ex.Message);
				return true;
			}
		}
	}

	// Блокировка стрельбы и атаки, пока идёт анимация.
	[HarmonyPatch(typeof(vp_WeaponShooter), "OnAttempt_Fire")]
	public static class Patch_NoFireWhileOpen
	{
		public static bool Prefix(ref bool __result)
		{
			if (CaseOverlay.BlocksCombat()) { __result = false; return false; }
			return true;
		}
	}

	[HarmonyPatch(typeof(ItemActionRanged), "ExecuteAction")]
	public static class Patch_NoRangedWhileOpen
	{
		public static bool Prefix(ItemActionData _actionData, bool _bReleased)
		{
			return !CaseOverlay.BlocksCombat();
		}
	}

	[HarmonyPatch(typeof(ItemActionDynamicMelee), "ExecuteAction")]
	public static class Patch_NoMeleeWhileOpen
	{
		public static bool Prefix(ItemActionData _actionData, bool _bReleased)
		{
			return !CaseOverlay.BlocksCombat();
		}
	}

	// Просмотр кейсов, состава и шансов. Крутить НЕ умеет by design: спин только
	// через Use жетона (иначе команда становилась бы обходом живого флоу).
	// Ничего не списывает и не выдаёт: вызывать безопасно в любой момент.
	[Preserve]
	public class CaseCommand : ConsoleCmdAbstract
	{
		public override string[] getCommands() { return new[] { "case" }; }
		public override string getDescription() { return "CASE ROULETTE: open the case browser (view only)"; }
		public override string getHelp()
		{
			return "case - open the case browser: tiers, contents and odds (view only).\n" +
				"Spinning needs a token + case of the same tier: right-click a token and Use it.\n" +
				"Where to get them: craft at a workbench (tiers 1-4); safes, buried treasure\n" +
				"and gun safes (tiers 1-3 only); zombie loot bags keep Legendary/Epic\n" +
				"(token/case: Legendary 25%/10%, Epic 10%/5%); traders.\n" +
				"Single player, host or dedicated server. On a server the mod must be installed\n" +
				"on the server and on every client, same version.\n" +
				"On a dedicated server only admins can run this command (unknown commands\n" +
				"default to permission level 0). To let everyone open the browser, add\n" +
				"<permission cmd=\"case\" permission_level=\"1000\" /> to serveradmin.xml.";
		}

		public override void Execute(List<string> _params, CommandSenderInfo _senderInfo)
		{
			try
			{
				if (!CaseConfig.Enabled)
				{
					Log.Out("[CasesMod] мод отключён в конфиге (enabled=false)");
					return;
				}
				CaseOverlay.OpenMenu();
			}
			catch (Exception ex) { Log.Out("[CasesMod][cmd] " + ex.Message); }
		}
	}

	// Админская выдача жетонов и кейсов для тестов. Только админ.
	[Preserve]
	public class CaseGiveCommand : ConsoleCmdAbstract
	{
		public override string[] getCommands() { return new[] { "casegive" }; }
		public override string getDescription() { return "CASE ROULETTE: drop test tokens and cases (admin only)"; }
		public override string getHelp()
		{
			return "casegive <tier|all> <count>                          - to yourself, from the game console\n" +
				"casegive <player name or entity id> <tier|all> <count> - to that player\n" +
				"Tier is 1-" + CaseCatalog.Count + " or all. Drops that many tokens AND cases of the tier\n" +
				"at the player's feet. Admin only (unknown commands default to permission level 0).\n" +
				"To test every tier at once: casegive all 10";
		}

		public override void Execute(List<string> _params, CommandSenderInfo _senderInfo)
		{
			try
			{
				if (!CaseConfig.Enabled) { Say("CasesMod is disabled in the config (enabled=false)"); return; }
				if (_params == null || _params.Count < 2 || _params.Count > 3) { Say(getHelp()); return; }

				ClientInfo ci;
				string tierArg, countArg;
				if (_params.Count == 3)
				{
					ci = ConsoleHelper.ParseParamIdOrName(_params[0], true, false);
					if (ci == null) { Say("Player not found: " + _params[0]); return; }
					tierArg = _params[1];
					countArg = _params[2];
				}
				else
				{
					// Без имени выдаём отправителю. С консоли сервера отправителя нет.
					ci = _senderInfo.RemoteClientInfo;
					if (ci == null) { Say("Name the player: casegive <player> <tier|all> <count>"); return; }
					tierArg = _params[0];
					countArg = _params[1];
				}

				int count;
				if (!int.TryParse(countArg, out count) || count < 1 || count > 999)
				{
					Say("Count must be 1..999");
					return;
				}

				var tiers = new List<int>();
				if (string.Equals(tierArg, "all", StringComparison.OrdinalIgnoreCase))
				{
					for (int t = 1; t <= CaseCatalog.Count; t++) tiers.Add(t);
				}
				else
				{
					int t;
					if (!int.TryParse(tierArg, out t) || t < 1 || t > CaseCatalog.Count)
					{
						Say("Tier must be 1.." + CaseCatalog.Count + " or all");
						return;
					}
					tiers.Add(t);
				}

				var gm = GameManager.Instance;
				var world = gm != null ? gm.World : null;
				if (world == null) { Say("World is not loaded"); return; }

				EntityPlayer p;
				if (world.Players == null || !world.Players.dict.TryGetValue(ci.entityId, out p) || p == null)
				{
					Say("Player entity not found: the player has to be spawned in the world");
					return;
				}

				int stacks = 0;
				foreach (int t in tiers)
				{
					var c = CaseCatalog.Get(t);
					if (c == null) continue;
					if (DropFor(gm, p, c.Token, count)) stacks++;
					if (DropFor(gm, p, c.CaseItem, count)) stacks++;
				}

				Say("CasesMod: " + stacks + " stacks dropped for " + ci.playerName + " (tier " + tierArg + " x" + count + ")");
				Log.Out("[CasesMod][cmd] casegive " + ci.playerName + " (" + ci.entityId + ") тир " + tierArg + " x" + count + ": стаков " + stacks);
			}
			catch (Exception ex) { Log.Out("[CasesMod][cmd] casegive: " + ex.GetType().Name + " " + ex.Message); }
		}

		// Один стак предмета у ног игрока. Возвращает false, если предмета нет
		// (например, тир отключён в конфиге): тогда просто пропускаем.
		private static bool DropFor(GameManager gm, EntityPlayer p, string itemName, int count)
		{
			try
			{
				if (string.IsNullOrEmpty(itemName)) return false;
				var iv = ItemClass.GetItem(itemName, false);
				if (iv == null || iv.IsEmpty()) { Say("Item not found: " + itemName); return false; }
				gm.ItemDropServer(new ItemStack(iv.Clone(), count), p.GetPosition(), Vector3.zero, -1, 120f, false);
				return true;
			}
			catch (Exception ex)
			{
				Say("Give failed " + itemName + ": " + ex.GetType().Name);
				return false;
			}
		}

		private static void Say(string s)
		{
			try { SdtdConsole.Instance.Output(s); } catch { }
		}
	}

	// Общий вывод команд 3.0. Консоль сервера и клиентский чат
	// используют один и тот же путь, поэтому ошибки не роняют команду.
	internal static class CaseCmd
	{
		public static void Say(string s)
		{
			if (string.IsNullOrEmpty(s)) return;
			try { SdtdConsole.Instance.Output(s); } catch { }
		}
	}

	[Preserve]
	public class CaseReloadCommand : ConsoleCmdAbstract
	{
		public override string[] getCommands() { return new[] { "casereload" }; }
		public override string getDescription() { return "CASE ROULETTE: reload loot rates"; }
		public override string getHelp()
		{
			return "casereload - reload Config/WorldLootConfig.xml and the save copy.\n" +
				"Case pools and the item scanner still need a world restart.";
		}
		public override void Execute(List<string> _params, CommandSenderInfo _senderInfo)
		{
			try
			{
				CaseConfig.ReloadWorldLoot();
				CaseCmd.Say("Loot rates reloaded. Case pools and scanner need a world restart.");
			}
			catch (Exception ex) { CaseCmd.Say("casereload: " + ex.Message); }
		}
	}

	[Preserve]
	public class CaseStatsCommand : ConsoleCmdAbstract
	{
		public override string[] getCommands() { return new[] { "casestats" }; }
		public override string getDescription() { return "CASE ROULETTE: progress, pity and collection"; }
		public override string getHelp() { return "casestats - show your Case Roulette progress."; }
		public override void Execute(List<string> _params, CommandSenderInfo _senderInfo)
		{
			try { CaseCmd.Say(CaseProgress.StatsText()); }
			catch (Exception ex) { CaseCmd.Say("casestats: " + ex.Message); }
		}
	}

	[Preserve]
	public class CaseScanCommand : ConsoleCmdAbstract
	{
		public override string[] getCommands() { return new[] { "casescan" }; }
		public override string getDescription() { return "CASE ROULETTE: scanner summary"; }
		public override string getHelp() { return "casescan - print the scanner summary and tier counts."; }
		public override void Execute(List<string> _params, CommandSenderInfo _senderInfo)
		{
			try
			{
				CaseCmd.Say("CasesMod scanner: " + ModItemScanner.Summary);
				CaseCmd.Say(ModItemScanner.ShortSummary);
			}
			catch (Exception ex) { CaseCmd.Say("casescan: " + ex.Message); }
		}
	}

}
