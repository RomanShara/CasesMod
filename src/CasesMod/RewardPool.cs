using System;
using System.Collections.Generic;

namespace CasesMod
{
	// Чистая логика выбора награды: без GUI, без побочных эффектов.
	public static class RewardPool
	{
		// Выбор награды по весам пула. Возвращает null только при пустом/битом пуле.
		public static RewardDef Roll(CaseDef c, System.Random rng)
		{
			if (c == null || c.Rewards.Count == 0) return null;
			if (c.TotalWeight <= 0) CaseCatalog.Recalc(c);
			if (c.TotalWeight <= 0) return c.Rewards[0];
			int roll = rng.Next(c.TotalWeight);
			int acc = 0;
			foreach (var r in c.Rewards)
			{
				acc += r.Weight;
				if (roll < acc) return r;
			}
			return c.Rewards[c.Rewards.Count - 1];
		}

		// Абсолютная вероятность записи с учётом шанса зомби-джекпота (для GUI и отчётов).
		public static float Probability(CaseDef c, RewardDef r)
		{
			if (c == null || r == null || c.TotalWeight <= 0) return 0f;
			float rewardPart = 1f - (c.ZombieChance / 100f);
			return rewardPart * r.Weight / c.TotalWeight;
		}

		public static float ZombieProbability(CaseDef c)
		{
			return c == null ? 0f : c.ZombieChance / 100f;
		}

		// Полный пул с модовыми предметами: сканер добавляет свои записи к курируемым.
		public static List<RewardDef> EffectivePool(CaseDef c)
		{
			var list = new List<RewardDef>();
			if (c == null) return list;
			list.AddRange(c.Rewards);
			var scanned = ModItemScanner.ForCase(c.Tier);
			if (scanned != null) list.AddRange(scanned);
			return list;
		}

		public static int EffectiveTotal(CaseDef c)
		{
			int t = 0;
			foreach (var r in EffectivePool(c)) t += r.Weight;
			return t;
		}

		// Выбор из эффективного пула (курируемый + модовый).
		public static RewardDef RollEffective(CaseDef c, System.Random rng)
		{
			var pool = EffectivePool(c);
			if (pool.Count == 0) return null;
			int total = 0;
			foreach (var r in pool) total += r.Weight;
			if (total <= 0) return pool[0];
			int roll = rng.Next(total);
			int acc = 0;
			foreach (var r in pool)
			{
				acc += r.Weight;
				if (roll < acc) return r;
			}
			return pool[pool.Count - 1];
		}
	}
}
