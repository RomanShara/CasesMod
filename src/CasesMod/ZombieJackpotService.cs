using System;
using System.Collections.Generic;
using UnityEngine;

namespace CasesMod
{
	// Зомби-джекпот: отдельное событие, не связанное с анимацией рулетки.
	// Вызывается только из ApplyPending (не из OnGUI), ровно один раз на открытие.
	public static class ZombieJackpotService
	{
		private static readonly System.Random rng = new System.Random();

		// Локальный путь: одиночная игра и хост. Игрок: тот, что в этом процессе.
		public static int Trigger(CaseDef c)
		{
			var p = PlayerAccess.Player;
			if (p == null) { Log.Out("[CasesMod][zombie] нет игрока"); return 0; }
			return TriggerFor(c, p, p.GetPosition());
		}

		// Спавн по заявке с сервера: игрок приходит из пакета, позиция: его собственная.
		// Здесь нет PlayerAccess.Player: на выделенном сервере локального игрока не бывает.
		public static int TriggerFor(CaseDef c, EntityPlayer p, Vector3 basePos)
		{
			if (c == null) return 0;
			int spawned = 0;
			try
			{
				var world = GameManager.Instance != null ? GameManager.Instance.World : null;
				if (p == null || world == null) { Log.Out("[CasesMod][zombie] нет мира/игрока"); return 0; }
				if (c.ZombiePool == null || c.ZombiePool.Length == 0) { Log.Out("[CasesMod][zombie] пустой пул: событие пропущено"); return 0; }
				// Спавнить может только владелец мира.
				if (!PlayerAccess.IsAuthority)
				{
					Log.Out("[CasesMod][zombie] спавн отменён: это клиент выделенного сервера (IsServer=false)");
					return 0;
				}

				// Пул проверяем один раз. id класса это хеш имени и бывает отрицательным,
				// поэтому наличие класса проверяем через GetEntityClassName.
				var validIds = new List<int>();
				var badNames = new HashSet<string>();   // об имени сообщаем один раз, а не 5 раз подряд
				foreach (var zName in c.ZombiePool)
				{
					if (string.IsNullOrEmpty(zName)) continue;
					try
					{
						int id = EntityClass.GetId(zName);
						string realName = EntityClass.GetEntityClassName(id);
						if (!string.IsNullOrEmpty(realName) && realName == zName)
						{
							validIds.Add(id);
						}
						else if (badNames.Add(zName))
						{
							Log.Out("[CasesMod][zombie] неизвестный класс " + zName + " (id=" + id +
								", GetEntityClassName=" + (realName ?? "null") + "): исключён из пула");
						}
					}
					catch (Exception ex)
					{
						if (badNames.Add(zName))
							Log.Out("[CasesMod][zombie] класс " + zName + ": " + ex.GetType().Name + " " + ex.Message);
					}
				}
				if (validIds.Count == 0)
				{
					Log.Out("[CasesMod][zombie] в пуле нет ни одного известного класса: событие пропущено");
					return 0;
				}
				if (badNames.Count > 0)
					Log.Out("[CasesMod][zombie] пул: известно " + validIds.Count + " из " + c.ZombiePool.Length +
						", отброшено " + badNames.Count);

				// Число зомби: zombieCount кейса умножить на множитель из конфига.
				int want = Mathf.Clamp(Mathf.RoundToInt(c.ZombieCount * CaseConfig.ZombieCountMultiplier), 0, 40);
				// 10 попыток на зомби: радиус сокращается, последние идут вплотную к игроку.
				const int AttemptsPerZombie = 10;
				int attemptsLeft = want * AttemptsPerZombie + AttemptsPerZombie;
				int fellBack = 0;              // сколько встало на высоте игрока (не ошибка)
				string lastReason = "нет попыток";
				for (int i = 0; i < want && attemptsLeft > 0; i++)
				{
					// Признак успеха это отдельный bool: id класса бывает отрицательным.
					bool ok = false;
					for (int a = 0; a < AttemptsPerZombie && attemptsLeft > 0; a++)
					{
						attemptsLeft--;
						int id = validIds[rng.Next(validIds.Count)];
						try
						{
							float ang = (float)(rng.NextDouble() * Math.PI * 2.0);
							float span = Mathf.Max(0f, CaseConfig.ZombieDistMax - CaseConfig.ZombieDistMin);
							float dist = CaseConfig.ZombieDistMin + (float)rng.NextDouble() * span;
							// Ступени радиуса: штатное кольцо -> вдвое ближе -> вплотную.
							if (a >= 7) dist = 4f + (float)rng.NextDouble() * 4f;
							else if (a >= 4) dist = Mathf.Max(2f, dist * 0.5f);
							int bx = Mathf.FloorToInt(basePos.x + Mathf.Cos(ang) * dist);
							int bz = Mathf.FloorToInt(basePos.z + Mathf.Sin(ang) * dist);
							int ground = world.GetTerrainHeight(bx, bz);
							bool onTerrain = ground > 0 && Mathf.Abs(ground + 1.2f - basePos.y) <= 12f;
							float y0 = onTerrain ? ground + 1.2f : basePos.y + 0.2f;
							// Свободную пару клеток ищем и по вертикали: рельеф бывает
							// ниже пола постройки, а GetTerrainHeight не знает про крыши
							// и вырытый грунт.
							Vector3 pos;
							if (!FindFreeSpot(world, bx, bz, y0, out pos))
							{
								lastReason = "нет свободного места (" + bx + "," + bz + ")";
								continue;
							}
							var e = EntityFactory.CreateEntity(id, pos);
							if (e == null) { lastReason = "CreateEntity вернул null"; continue; }
							world.SpawnEntityInWorld(e);
							spawned++;
							if (!onTerrain) fellBack++;
							ok = true;
							break;
						}
						catch (Exception ex)
						{
							lastReason = ex.GetType().Name + ": " + ex.Message;
							Log.Out("[CasesMod][zombie] спавн id=" + id + ": " + lastReason);
						}
					}
					if (!ok) Log.Out("[CasesMod][zombie] зомби #" + (i + 1) + " не заспавнен: " + lastReason);
				}
				Log.Out("[CasesMod][zombie] джекпот: запрошено " + want + ", заспавнено " + spawned +
					(fellBack > 0 ? " (на высоте игрока: " + fellBack + ")" : ""));
			}
			catch (Exception ex) { Log.Out("[CasesMod][zombie] ошибка: " + ex.Message); }
			return spawned;
		}

		// Свободная пара клеток по вертикали: до 3 блоков вверх от расчётной высоты.
	private static bool FindFreeSpot(World world, int bx, int bz, float y0, out Vector3 pos)
	{
		for (int up = 0; up <= 3; up++)
		{
			var cand = new Vector3(bx + 0.5f, y0 + up, bz + 0.5f);
			if (HasRoom(world, cand)) { pos = cand; return true; }
		}
		pos = Vector3.zero;
		return false;
	}

	// Воздух в клетках ног и головы.
		private static bool airCheckWarned = false;

		private static bool HasRoom(World world, Vector3 pos)
		{
			try
			{
				var feet = world.GetBlock(new Vector3i(
					Mathf.FloorToInt(pos.x), Mathf.FloorToInt(pos.y), Mathf.FloorToInt(pos.z)));
				var head = world.GetBlock(new Vector3i(
					Mathf.FloorToInt(pos.x), Mathf.FloorToInt(pos.y) + 1, Mathf.FloorToInt(pos.z)));
				return feet.isair && head.isair;
			}
			catch (Exception ex)
			{
				if (!airCheckWarned)
				{
					airCheckWarned = true;
					Log.Out("[CasesMod][zombie] проверка воздуха недоступна (" +
						ex.GetType().Name + "): спавн без неё");
				}
				return true;
			}
		}

		// Утешительные патроны (были обещаны в дизайне, в коде отсутствовали).
		public static InventoryDelivery.Result Consolidation()
		{
			try
			{
				if (CaseConfig.ConsolidationCount <= 0 || string.IsNullOrEmpty(CaseConfig.ConsolidationItem))
					return default(InventoryDelivery.Result);
				var r = new RewardDef { Kind = "item", Name = CaseConfig.ConsolidationItem, Count = CaseConfig.ConsolidationCount, Category = RewardCategory.Ammo };
				return InventoryDelivery.Deliver(r, null);
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][zombie] утешительные патроны: " + ex.Message);
				return default(InventoryDelivery.Result);
			}
		}
	}
}
