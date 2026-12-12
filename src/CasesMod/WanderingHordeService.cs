using System;

namespace CasesMod
{
	// Бродячая орда для EPIC-кейса: штатный AIDirectorWanderingHordeComponent,
	// тот же путь, что у ванильной команды spawnwandering.
	public static class WanderingHordeService
	{
		// Локальный путь: одиночная игра и хост.
		public static bool Trigger()
		{
			return TriggerInternal(null);
		}

		// Спавн по заявке с сервера: игрок нужен только для записи в лог,
		// сама орда запускается AIDirector и от конкретного игрока не зависит.
		public static bool TriggerFor(EntityPlayer p)
		{
			return TriggerInternal(p);
		}

		private static bool TriggerInternal(EntityPlayer requester)
		{
			try
			{
				if (!CaseConfig.HordeEnabled)
				{
					Log.Out("[CasesMod][horde] событие отключено конфигом (Zombie horde=\"false\")");
					return false;
				}
				var world = GameManager.Instance != null ? GameManager.Instance.World : null;
				if (world == null) { Log.Out("[CasesMod][horde] нет мира"); return false; }
				// Страховка: AIDirector есть только на серверной стороне. На клиенте
				// выделенного сервера орда не запустится, а попытка бессмысленна.
				if (!PlayerAccess.IsAuthority)
				{
					Log.Out("[CasesMod][horde] запуск отменён: это клиент выделенного сервера (IsServer=false)");
					return false;
				}
				if (world.aiDirector == null) { Log.Out("[CasesMod][horde] нет aiDirector"); return false; }

				var comp = world.aiDirector.GetComponent<AIDirectorWanderingHordeComponent>();
				if (comp == null) { Log.Out("[CasesMod][horde] нет компонента бродячей орды"); return false; }

				comp.StartSpawning(AIWanderingHordeSpawner.SpawnType.Horde);
				Log.Out("[CasesMod][horde] бродячая орда запущена: StartSpawning(Horde)" +
					(requester != null ? " (заявка игрока " + requester.entityId + ")" : ""));
				return true;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][horde] ошибка: " + ex.GetType().Name + " " + ex.Message);
				return false;
			}
		}
	}
}
