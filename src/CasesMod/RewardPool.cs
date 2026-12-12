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

		// Джекпот-события: их шанс считается отдельно от предметов (см. RollEffective).
		public static bool IsJackpot(RewardDef r)
		{
			return r != null && (r.Kind == "horde" || r.Kind == "demolisher");
		}

		// Выбор из эффективного пула (курируемый + модовый).
		// Джекпот (орда/демилишеры) бросается ДО предметов и по весу только
		// курируемого пула: иначе модовые предметы (до 120 записей по весу 8)
		// размывают его до долей процента, и событие практически исчезает.
		public static RewardDef RollEffective(CaseDef c, System.Random rng)
		{
			if (c == null) return null;
			int curated = 0, jackpotWeight = 0;
			for (int i = 0; i < c.Rewards.Count; i++)
			{
				var r = c.Rewards[i];
				if (r == null || r.Weight <= 0) continue;
				curated += r.Weight;
				if (IsJackpot(r)) jackpotWeight += r.Weight;
			}
			if (jackpotWeight > 0 && curated > 0 && rng.Next(curated) < jackpotWeight)
			{
				int rj = rng.Next(jackpotWeight), accj = 0;
				for (int i = 0; i < c.Rewards.Count; i++)
				{
					var r = c.Rewards[i];
					if (!IsJackpot(r) || r.Weight <= 0) continue;
					accj += r.Weight;
					if (rj < accj) return r;
				}
			}

			var pool = new List<RewardDef>();
			for (int i = 0; i < c.Rewards.Count; i++)
				if (c.Rewards[i] != null && !IsJackpot(c.Rewards[i])) pool.Add(c.Rewards[i]);
			var scanned = ModItemScanner.ForCase(c.Tier);
			if (scanned != null)
				for (int i = 0; i < scanned.Count; i++)
					if (scanned[i] != null && !IsJackpot(scanned[i])) pool.Add(scanned[i]);
			if (pool.Count == 0) return c.Rewards.Count > 0 ? c.Rewards[0] : null;

			int total = 0;
			foreach (var r in pool) total += WeightOf(c, r);
			if (total <= 0) return pool[0];
			int roll = rng.Next(total);
			int acc = 0;
			foreach (var r in pool)
			{
				acc += WeightOf(c, r);
				if (roll < acc) return r;
			}
			return pool[pool.Count - 1];
		}

		// Вес с учётом мягкой pity. Обычные предметы не меняются,
		// редкие получают множитель после серии неудач.
		private static int WeightOf(CaseDef c, RewardDef r)
		{
			if (r == null || r.Weight <= 0) return 0;
			float mult = CaseProgress.PityMultiplier(c.Tier, r);
			if (mult <= 1f) return r.Weight;
			return Math.Max(1, (int)Math.Round(r.Weight * mult));
		}
	}
}
