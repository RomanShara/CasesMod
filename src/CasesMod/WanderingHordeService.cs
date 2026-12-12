using System;
using System.Collections.Generic;
using UnityEngine;

namespace CasesMod
{
	// Бродячая орда для EPIC-кейса. Штатный путь (как у команды spawnwandering)
	// через StartSpawning не годится: внутри он вызывает FindTargets, получает
	// 7..12 игровых часов и только ПЛАНИРУЕТ орду на это время. В логе это строка
	// «Spawn Horde, find targets, wait 12 hours», а игрок всё это время не видит
	// ни одного зомби. Поэтому спиннер собираем сами, ровно так, как это делает
	// StartSpawning в ветке, где ждать не нужно.
	public static class WanderingHordeService
	{
		// Сколько раз пробуем найти место старта. FindTargets возвращает 12, когда
		// в одиночной игре срабатывает штатный «пропуск» (шанс 30%), и 1, когда
		// не нашёл площадку. Оба случая лечатся повтором.
		private const int FindAttempts = 4;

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

				// Как и StartSpawning: прежний спиннер того же типа убираем, иначе
				// две орды подряд накладываются друг на друга.
				try { comp.CleanupType(AIWanderingHordeSpawner.SpawnType.Horde); } catch { }

				uint wait = 1u;
				for (int attempt = 0; attempt < FindAttempts; attempt++)
				{
					Vector3 startPos, pitStop, endPos;
					var targets = new List<AIDirectorPlayerState>();
					try { wait = comp.FindTargets(out startPos, out pitStop, out endPos, targets); }
					catch (Exception ex)
					{
						Log.Out("[CasesMod][horde] FindTargets: " + ex.GetType().Name + " " + ex.Message);
						break;
					}
					// 0 значит «место найдено, ждать не нужно»: только в этом случае
					// координаты заполнены и по ним можно спавнить.
					if (wait == 0u)
					{
						comp.spawners.Add(new AIWanderingHordeSpawner(comp.Director,
							AIWanderingHordeSpawner.SpawnType.Horde, null, targets,
							world.worldTime + 12000, startPos, pitStop, endPos));
						float dist = 0f;
						try { if (requester != null) dist = Vector3.Distance(requester.position, startPos); }
						catch { }
						Log.Out("[CasesMod][horde] бродячая орда пошла: спиннер создан, старт " +
							startPos.x.ToString("0") + "," + startPos.y.ToString("0") + "," + startPos.z.ToString("0") +
							(requester != null ? ", до игрока " + dist.ToString("0") + " м" : ""));
						return true;
					}
				}

				// Не вышло собрать сразу (нет площадки, кончились попытки): отдаём
				// штатному планировщику, чтобы событие не потерялось совсем.
				comp.StartSpawning(AIWanderingHordeSpawner.SpawnType.Horde);
				Log.Out("[CasesMod][horde] место старта не найдено за " + FindAttempts +
					" попыток (код " + wait + "): орда запланирована штатным StartSpawning");
				return false;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][horde] ошибка: " + ex.GetType().Name + " " + ex.Message);
				return false;
			}
		}
	}
}
