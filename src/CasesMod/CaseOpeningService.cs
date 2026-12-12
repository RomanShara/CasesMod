using System;
using System.Collections.Generic;
using UnityEngine;

namespace CasesMod
{
	public enum OpenState { Idle, Rolling, Completed }

	// Владелец операции открытия. GUI только отображает состояние и не управляет
	// критическими операциями: результат фиксируется один раз, выдача: однократная.
	public static class CaseOpeningService
	{
		public static OpenState State = OpenState.Idle;
		public static int Tier;
		public static CaseDef Case;
		public static RewardDef Reward;         // null при зомби-джекпоте
		public static bool IsZombie;
		public static int StopIndex;

		public static readonly List<RewardDef> Strip = new List<RewardDef>();
		public static readonly List<string> StripKinds = new List<string>();
		public static readonly List<string> StripItems = new List<string>();

		public static string[] ResultLines = new string[0];
		public static string[] BoostLines = new string[0];
		public static string DeliveryWhereKey = "";
		public static int ZombieSpawned = -1;
		public static bool HordeTriggered;    // награда kind="horde" (EPIC): запущена ли орда
		public static int DeliveredCount;
		public static int DeliveredQuality;   // фактическое качество выданного экземпляра (0: нет качества)
		public static bool DeliveredOk;

		private static bool applied;
		private static bool hostOnlyLogged;   // отказ «нет соединения» пишем один раз
		private static bool serverOldLogged;  // отказ «сервер не знает пакет»: тоже один раз
		private static readonly System.Random rng = new System.Random();

		public static bool IsBusy { get { return State == OpenState.Rolling; } }

		// Открытие: проверки, списание жетона и кейса, подготовка результата.
		public static bool TryBegin(int tier, out string errorKey, bool tokenAlreadyConsumed = false)
		{
			errorKey = "";
			// События (зомби-джекпот, орда) выполняет только владелец мира: одиночная игра,
			// хост или сервер по заявке клиента. Если заявку отправить некому или сервер
			// не знает пакет мода, отказываем ДО списания: жетон и кейс остаются у игрока.
			if (!PlayerAccess.IsAuthority)
			{
				if (!NetBridge.CanRequest)
				{
					if (!hostOnlyLogged)
					{
						hostOnlyLogged = true;
						Log.Out("[CasesMod][open] открытие отклонено: нет соединения с сервером");
					}
					errorKey = "caseNoServer";
					return false;
				}
				if (!NetBridge.PackageReady)
				{
					if (!serverOldLogged)
					{
						serverOldLogged = true;
						Log.Out("[CasesMod][open] открытие отклонено: сервер не знает пакет мода (другая версия или мод не установлен)");
					}
					errorKey = "caseServerFailed";
					return false;
				}
			}
			// Жетон списан нами в этом вызове: при отказе его надо вернуть.
			bool tookToken = false;
			try
			{
				var c = CaseCatalog.Get(tier);
				if (c == null) { errorKey = "caseBadTier"; return false; }
				if (State == OpenState.Rolling) { errorKey = "caseBusy"; return false; }

				if (!tokenAlreadyConsumed)
				{
					if (PlayerAccess.CountOf(c.Token) <= 0) { errorKey = "caseNoToken"; return false; }
					// Списываем сами ровно один раз: только на «ручных» путях (меню /case,
					// «крутить ещё»). На пути кнопки Use жетон уже списан ваниллой.
					if (!PlayerAccess.TakeOne(c.Token)) { errorKey = "caseNoToken"; return false; }
					tookToken = true;
				}
				if (PlayerAccess.CountOf(c.CaseItem) <= 0)
				{
					Log.Out("[CasesMod][open] кейс исчез после проверки: открытие отменено");
					RefundToken(c, tookToken);
					errorKey = "caseNeedCase";
					return false;
				}
				if (!PlayerAccess.TakeOne(c.CaseItem))
				{
					Log.Out("[CasesMod][open] кейс исчез после проверки: открытие отменено");
					RefundToken(c, tookToken);
					errorKey = "caseNeedCase";
					return false;
				}

				Case = c;
				Tier = tier;
				State = OpenState.Rolling;
				applied = false;
				ZombieSpawned = -1;
				HordeTriggered = false;
				DeliveredOk = false;
				DeliveredCount = 0;
				DeliveredQuality = 0;
				DeliveryWhereKey = "";
				ResultLines = new string[0];
				BoostLines = new string[0];
				Prepare();
				return true;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][open] TryBegin: " + ex.Message);
				// Возвращаем жетон только если вращение ещё НЕ началось (State остался не
				// Rolling). Если исключение пришло из Prepare() после State = Rolling,
				// возврат дал бы бесплатный спин: там списание остаётся в силе.
				if (State != OpenState.Rolling) RefundToken(CaseCatalog.Get(tier), tookToken);
				errorKey = "caseError";
				return false;
			}
		}

		// Возврат жетона, списанного НАМИ (tookToken). На Use-пути (tookToken == false)
		// жетон возвращает CaseOverlay.LogTokenRefund: здесь его трогать нельзя.
		private static void RefundToken(CaseDef c, bool tookToken)
		{
			if (!tookToken || c == null) return;
			try
			{
				if (PlayerAccess.GiveOne(c.Token))
					Log.Out("[CasesMod][open] открытие отменено после списания: жетон " + c.Token + " возвращён игроку");
				else
					Log.Out("[CasesMod][open] открытие отменено после списания: вернуть жетон " + c.Token + " не удалось");
			}
			catch (Exception ex) { Log.Out("[CasesMod][open] RefundToken: " + ex.Message); }
		}

		// Результат определяется ДО анимации и больше не меняется.
		private static void Prepare()
		{
			var c = Case;
			IsZombie = c.ZombieChance > 0 && rng.Next(100) < c.ZombieChance;
			Reward = IsZombie ? null : RewardPool.RollEffective(c, rng);
			StopIndex = Mathf.Clamp(CaseConfig.StopIndex, 1, Mathf.Max(1, CaseConfig.StripCells - 2));

			Strip.Clear(); StripKinds.Clear(); StripItems.Clear();
			var pool = RewardPool.EffectivePool(c);
			for (int i = 0; i < CaseConfig.StripCells; i++)
			{
				if (i == StopIndex)
				{
					if (IsZombie) { Strip.Add(null); StripKinds.Add("zombie"); StripItems.Add(null); }
					else { Strip.Add(Reward); StripKinds.Add(KindOf(Reward)); StripItems.Add(Reward != null && Reward.Kind == "item" ? Reward.Name : null); }
				}
				else
				{
					// Ячейки-заполнители: взвешенно по весам пула, как и сам
					// ролл (RollEffective): равномерный выбор врал о шансах.
					var rr = pool.Count > 0 ? RollWeighted(pool) : null;
					Strip.Add(rr);
					StripKinds.Add(KindOf(rr));
					StripItems.Add(rr != null && rr.Kind == "item" ? rr.Name : null);
				}
			}
			Log.Out("[CasesMod][open] тир " + Tier + (IsZombie ? " -> ZOMBIE JACKPOT" : " -> " + (Reward != null ? Describe(Reward) : "нет награды")));
		}

		// Человекочитаемое описание награды для лога. У kind="horde" и
		// kind="skillpoints" имени нет, поэтому печатать «horde: x1» бессмысленно.
		public static string Describe(RewardDef r)
		{
			if (r == null) return "нет награды";
			if (r.Kind == "horde") return "horde (бродячая орда)";
			if (r.Kind == "skillpoints") return "skillpoints x" + r.Count;
			if (r.Kind == "buff") return "buff:" + r.Name;
			return r.Kind + ":" + r.Name + " x" + r.Count;
		}

		public static string KindOf(RewardDef r)
		{
			if (r == null) return "zombie";
			if (r.Kind == "skillpoints") return "sp";
			if (r.Kind == "buff") return "buff";
			if (r.Kind == "horde") return "horde";
			return r.Category;
		}

		// Взвешенный выбор одной записи из пула (для ячеек-заполнителей ленты).
		private static RewardDef RollWeighted(List<RewardDef> pool)
		{
			int total = 0;
			foreach (var r in pool) total += r != null ? r.Weight : 0;
			if (total <= 0) return pool[rng.Next(pool.Count)];
			int roll = rng.Next(total), acc = 0;
			foreach (var r in pool)
			{
				acc += r != null ? r.Weight : 0;
				if (roll < acc) return r;
			}
			return pool[pool.Count - 1];
		}

		// Идемпотентно: сколько бы раз ни вызвали (закрытие окна, конец анимации,
		// выгрузка мода): выдача произойдёт ровно один раз.
		public static void ApplyPending()
		{
			if (applied) return;
			if (State != OpenState.Rolling) return;
			// Мира/игрока нет (выход в меню, выгрузка мира mid-spin): НЕ помечаем
			// applied и НЕ переводим в Completed: Update/OnDestroy повторят выдачу,
			// когда игрок снова будет доступен. Иначе награда сгорала бы.
			if (PlayerAccess.Player == null)
			{
				Log.Out("[CasesMod][open] ApplyPending отложена: нет игрока: повтор позже");
				return;
			}
			applied = true;
			try
			{
				if (IsZombie)
				{
					// Спавн заказывает владелец мира. Клиент выделенного сервера отправляет
					// заявку: локальный спавн дал бы зомби без ИИ и физики (баг 1.2.1).
					bool local = PlayerAccess.IsAuthority;
					bool sent = false;
					if (local) ZombieSpawned = ZombieJackpotService.Trigger(Case);
					else sent = NetBridge.RequestJackpot(Tier);

					var cons = ZombieJackpotService.Consolidation();
					var lines = new List<string>();
					string head = PlayerAccess.Loc("caseZombieJackpot");
					if (local) head += " (" + ZombieSpawned + ")";
					lines.Add(head);
					if (!local) lines.Add(PlayerAccess.Loc(sent ? "caseServerRequest" : "caseServerFailed"));
					if (cons.Delivered)
						lines.Add(PlayerAccess.ItemName(cons.ItemName) + " x" + cons.Count + ": " + PlayerAccess.Loc(InventoryDelivery.PlaceKey(cons.Place)));
					ResultLines = lines.ToArray();
					PlayerAccess.Tooltip(PlayerAccess.Loc("caseZombieJackpot"));
				}
				else if (Reward != null)
				{
					var lines = new List<string>();
					if (Reward.Kind == "item")
					{
						var res = InventoryDelivery.Deliver(Reward, Case);
						DeliveredOk = res.Delivered;
						DeliveredCount = res.Count;
						DeliveredQuality = res.Quality;
						DeliveryWhereKey = InventoryDelivery.PlaceKey(res.Place);
						BoostLines = res.BoostLines ?? new string[0];
						string line = PlayerAccess.ItemName(Reward.Name) + (Reward.Count > 1 ? " x" + Reward.Count : "");
						if (res.Quality > 0) line += "  (Q" + res.Quality + ")";
						if (res.Boosted) line += "  [" + PlayerAccess.Loc("caseBoosted") + "]";
						lines.Add(line);
						if (res.Delivered) lines.Add(PlayerAccess.Loc(DeliveryWhereKey));
						else lines.Add(PlayerAccess.Loc("casePlaceFailed"));
					}
					else if (Reward.Kind == "skillpoints")
					{
						InventoryDelivery.GiveSkillPoints(Reward.Count);
						DeliveredOk = true;
						lines.Add(PlayerAccess.Loc("casePoints") + ": +" + Reward.Count);
					}
					else if (Reward.Kind == "buff")
					{
						DeliveredOk = InventoryDelivery.GiveBuff(Reward.Name);
						lines.Add(PlayerAccess.BuffName(Reward.Name));
					}
					else if (Reward.Kind == "horde")
					{
						// EPIC-кейс: штатная бродячая орда игры. Предмета нет,
						// поэтому DeliveredOk здесь = «событие действительно запущено»
						// (на клиенте сервера: «заявка отправлена»).
						if (PlayerAccess.IsAuthority)
						{
							HordeTriggered = WanderingHordeService.Trigger();
							DeliveredOk = HordeTriggered;
							lines.Add(PlayerAccess.Loc(HordeTriggered ? "caseHordeHint" : "caseHordeFailed"));
						}
						else
						{
							HordeTriggered = NetBridge.RequestHorde(Tier);
							DeliveredOk = HordeTriggered;
							lines.Add(PlayerAccess.Loc(HordeTriggered ? "caseServerRequest" : "caseServerFailed"));
						}
					}
					ResultLines = lines.ToArray();
					PlayerAccess.Tooltip(PlayerAccess.Loc("caseSpinWin") + " " + string.Join(", ", lines.ToArray()));
				}
				else
				{
					ResultLines = new[] { PlayerAccess.Loc("caseEmptyPool") };
					Log.Out("[CasesMod][open] пустой пул наград: выдача невозможна");
				}
				CaseOverlay.PlayWinSound();
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][open] ApplyPending: " + ex.Message);
			}
			finally
			{
				State = OpenState.Completed;
			}
		}

		// Ответ сервера на заявку: показываем реальное число зомби или подтверждение орды.
		// Приходит отдельным пакетом уже после ApplyPending, поэтому окно обновляем на месте.
		public static void OnServerSpawnReply(bool jackpot, int count)
		{
			try
			{
				// Ответ от предыдущего спина не должен переписывать текущий.
				if (jackpot && !IsZombie) return;
				if (!jackpot && Reward != null && Reward.Kind != "horde") return;

				if (jackpot)
				{
					ZombieSpawned = count;
					string head = PlayerAccess.Loc("caseZombieJackpot") + " (" + count + ")";
					if (ResultLines != null && ResultLines.Length > 0)
					{
						var lines = new List<string>(ResultLines);
						lines[0] = head;
						lines.Remove(PlayerAccess.Loc("caseServerRequest"));
						ResultLines = lines.ToArray();
					}
					PlayerAccess.Tooltip(head);
					Log.Out("[CasesMod][net] сервер подтвердил зомби-джекпот: " + count);
					return;
				}

				HordeTriggered = count > 0;
				DeliveredOk = count > 0;
				PlayerAccess.Tooltip(PlayerAccess.Loc(count > 0 ? "caseHordeHint" : "caseHordeFailed"));
				Log.Out("[CasesMod][net] сервер ответил по орде: " + (count > 0 ? "запущена" : "отказ"));
			}
			catch (Exception ex) { Log.Out("[CasesMod][open] ответ сервера: " + ex.Message); }
		}

		public static void Finish()
		{
			State = OpenState.Idle;
			Strip.Clear(); StripKinds.Clear(); StripItems.Clear();
			ResultLines = new string[0];
			BoostLines = new string[0];
			Reward = null;
			IsZombie = false;
			applied = false;
		}
	}
}
