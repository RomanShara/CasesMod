using System;
using System.Collections.Generic;

namespace CasesMod
{
	// Усиленные экземпляры (оранжевая звезда): статы роллятся через ItemClass.AddGSStats.
	// Усиление возможно только у предметов с блоком <stats> в items.xml.
	public static class MagnitudeStatsService
	{
		private static readonly System.Random rng = new System.Random();

		// Несколько попыток: за один вызов chance бросается по каждой группе статов.
		private const int MaxTries = 8;

		// Усиление возможно, если у ItemClass реально есть GS-статы (блок <stats>).
		// Поле ItemClass.Stats: public: Dictionary<PassiveEffects, List<ItemClass.GSStat>>.
		public static bool Supported(ItemClass ic)
		{
			if (ic == null) return false;
			try
			{
				var st = ic.Stats;
				return st != null && st.Count > 0;
			}
			catch { return false; }
		}

		// Совместимость: проверка по имени предмета (используется интерфейсом, чтобы
		// нарисовать значок «может быть усилен» в списке содержимого кейса).
		public static bool Supported(string itemName)
		{
			if (string.IsNullOrEmpty(itemName)) return false;
			try { return Supported(ItemClass.GetItemClass(itemName, false)); }
			catch { return false; }
		}

		// Геймстейдж ролла: максимум из ванильной формулы (quality-1)*20 и геймстейджа игрока.
		public static int StageFor(ItemValue iv)
		{
			int stage = 0;
			try { if (iv != null) stage = Math.Max(0, (int)iv.Quality - 1) * 20; }
			catch { }
			try
			{
				var p = PlayerAccess.Player;
				if (p != null) stage = Math.Max(stage, p.unModifiedGameStage);
			}
			catch { }
			return stage;
		}

		// true, если в предмете реально появились усиленные статы.
		public static bool TryBoost(ItemValue iv, int chancePct, out string[] statLines)
		{
			statLines = new string[0];
			try
			{
				if (iv == null || iv.IsEmpty())
				{
					Log.Out("[CasesMod][magnitude] пропуск: пустое значение предмета");
					return false;
				}

				var ic = iv.ItemClass;
				string name = ic != null ? ic.GetItemName() : "?";
				int q = 0;
				try { q = iv.Quality; } catch { }

				if (!CaseConfig.MagnitudeEnabled)
				{
					Log.Out("[CasesMod][magnitude] " + name + ": выключено в конфиге (Magnitude enabled=false)");
					return false;
				}
				if (chancePct <= 0)
				{
					Log.Out("[CasesMod][magnitude] " + name + ": шанс кейса 0%: усиление не выполняется");
					return false;
				}
				if (ic == null)
				{
					Log.Out("[CasesMod][magnitude] " + name + ": нет ItemClass");
					return false;
				}
				if (!Supported(ic))
				{
					Log.Out("[CasesMod][magnitude] " + name + ": у предмета нет GS-статов (нет блока <stats> в items.xml): усиление невозможно");
					return false;
				}
				if (q < 1)
				{
					Log.Out("[CasesMod][magnitude] " + name + ": качество 0: усиленный ролл для него не определён");
					return false;
				}

				int roll = rng.Next(100);
				if (roll >= chancePct)
				{
					Log.Out("[CasesMod][magnitude] " + name + " q" + q + ": промах шанса (ролл " + roll + " >= " + chancePct + "%)");
					return false;
				}

				var world = GameManager.Instance != null ? GameManager.Instance.World : null;
				var rand = world != null ? world.GetGameRandom() : null;
				if (rand == null)
				{
					Log.Out("[CasesMod][magnitude] " + name + ": нет GameRandom: усиление пропущено");
					return false;
				}

				int stage = StageFor(iv);
				int tries = 0;
				for (tries = 0; tries < MaxTries && !iv.HasAnyBoostedStats(); tries++)
				{
					try { ic.AddGSStats(iv, stage, rand); }
					catch (Exception ex)
					{
						Log.Out("[CasesMod][magnitude] " + name + ": AddGSStats: " + ex.Message);
						break;
					}
				}

				if (!iv.HasAnyBoostedStats())
				{
					Log.Out("[CasesMod][magnitude] " + name + " q" + q + " gs" + stage
						+ ": шанс пройден (ролл " + roll + " < " + chancePct + "%), но усиленных статов"
						+ " не появилось за " + tries + " попыток");
					return false;
				}

				var lines = new List<string>();
				try
				{
					var stats = iv.Stats;
					if (stats != null)
						for (int i = 0; i < stats.Length; i++)
							if (stats[i].isBoosted)
								lines.Add(stats[i].type + " +" + stats[i].value);
				}
				catch (Exception ex) { Log.Out("[CasesMod][magnitude] чтение Stats: " + ex.Message); }

				statLines = lines.ToArray();
				Log.Out("[CasesMod][magnitude] " + name + " q" + q + " gs" + stage
					+ ": УСИЛЕН (" + (statLines.Length > 0
						? string.Join(", ", statLines)
						: "статы есть, детали недоступны") + ")");
				return true;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][magnitude] TryBoost: " + ex.Message);
				return false;
			}
		}
	}
}
