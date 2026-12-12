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
		public static string BookItem;          // 2.5: конкретная книга, выбранная на спине
		public static bool IsZombie;
		public static int StopIndex;

		public static readonly List<RewardDef> Strip = new List<RewardDef>();
		public static readonly List<string> StripKinds = new List<string>();
		public static readonly List<string> StripItems = new List<string>();

		public static string[] ResultLines = new string[0];
		public static string[] BoostLines = new string[0];
		public static string DeliveryWhereKey = "";
		public static int ZombieSpawned = -1;
		public static int DemolisherSpawned = -1;   // сколько подрывников реально встало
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

				CaseProgress.RecordSpinStart(c, PlayerAccess.Player);
				Case = c;
				Tier = tier;
				State = OpenState.Rolling;
				applied = false;
				BookItem = null;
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
			// 2.5: сундук POI, сейф, книга или AirDrop ЗАМЕНЯЮТ обычную награду.
			// Раньше это был отдельный бросок поверх выигрыша, и за выигранное
			// оружие дополнительно прилетал ящик. Теперь на ленте ровно один приз.
			// Шансы самих кейсов не тронуты: внутри ветки без бонуса раздача
			// та же, что и была.
			bool jackpot = IsZombie || (Reward != null && (Reward.Kind == "horde" || Reward.Kind == "demolisher"));
			if (!jackpot && c.ExtraChance > 0 && c.Extra.Count > 0 && rng.Next(100) < c.ExtraChance)
			{
				var ex = RollWeighted(c.Extra);
				if (ex != null) Reward = ex;
			}
			// Книгу выбираем здесь же: иконка, подпись и выдача должны говорить
			// об одном и том же предмете, иначе на плашке была бы одна книга,
			// а в рюкзак падала другая.
			BookItem = null;
			if (Reward != null && Reward.Kind == "book")
			{
				int bt;
				if (!int.TryParse(Reward.Name, out bt) || bt < 1) bt = Tier;
				BookItem = LootRewardService.PickBook(bt);
			}
			StopIndex = Mathf.Clamp(CaseConfig.StopIndex, 1, Mathf.Max(1, CaseConfig.StripCells - 2));

			Strip.Clear(); StripKinds.Clear(); StripItems.Clear();
			var pool = RewardPool.EffectivePool(c);
			bool showBonus = !jackpot && c.Extra.Count > 0;
			for (int i = 0; i < CaseConfig.StripCells; i++)
			{
				if (i == StopIndex)
				{
					if (IsZombie) { Strip.Add(null); StripKinds.Add("zombie"); StripItems.Add(null); }
					else
					{
						Strip.Add(Reward);
						StripKinds.Add(KindOf(Reward));
						StripItems.Add(StripItemOf(Reward, true));
					}
				}
				else
				{
					// Заполнители из бонусного пула только там, где бонус возможен.
					RewardDef rr;
					if (showBonus && i % 5 == 2) rr = RollWeighted(c.Extra);
					else rr = pool.Count > 0 ? RollWeighted(pool) : null;
					Strip.Add(rr);
					StripKinds.Add(KindOf(rr));
					StripItems.Add(StripItemOf(rr, false));
				}
			}
			Log.Out("[CasesMod][open] тир " + Tier +
				(IsZombie ? " -> ZOMBIE JACKPOT" : " -> " + (Reward != null ? Describe(Reward) : "нет награды")));
		}

		// Приз выдан миром (сундук, сейф, AirDrop) или книгой, а не предметом в рюкзак.
		public static bool IsWorldReward(RewardDef r)
		{
			return r != null && (r.Kind == "container" || r.Kind == "airdrop" || r.Kind == "book");
		}

		public static bool IsSafeBlock(RewardDef r)
		{
			return r != null && r.Kind == "container" && r.Name != null &&
				r.Name.IndexOf("Safe", StringComparison.OrdinalIgnoreCase) >= 0;
		}

		// Что положить в StripItems: имя предмета для вещи или книги, для
		// контейнера null. Иконку контейнера подбирает окно: только там есть
		// доступ к атласу игры и можно проверить, что спрайт существует.
		// Для книги имя берётся конкретное: у выигранной это BookItem, у ячеек
		// заполнителей своя книга того же тира. Раньше заполнитель получал null,
		// и в ленте вместо иконки была одна надпись book.
		public static string StripItemOf(RewardDef r, bool prize)
		{
			if (r == null) return null;
			if (r.Kind == "item") return r.Name;
			if (r.Kind == "book")
			{
				if (prize && !string.IsNullOrEmpty(BookItem)) return BookItem;
				int t;
				if (!int.TryParse(r.Name, out t) || t < 1) t = Tier;
				string book = LootRewardService.PickBook(t);
				return string.IsNullOrEmpty(book) ? null : book;
			}
			return null;
		}

		// Подпись приза на плашке результата.
		public static string WorldName(RewardDef r)
		{
			if (r == null) return "";
			if (r.Kind == "airdrop") return PlayerAccess.Loc("caseLootAirDrop");
			if (r.Kind == "container")
			{
				bool safe = r.Name != null && r.Name.IndexOf("Safe", StringComparison.OrdinalIgnoreCase) >= 0;
				return PlayerAccess.Loc(safe ? "caseLootSafe" : "caseLootChest");
			}
			if (r.Kind == "book")
				return string.IsNullOrEmpty(BookItem) ? PlayerAccess.Loc("caseLootBook") : PlayerAccess.ItemName(BookItem);
			return "";
		}

		// Человекочитаемое описание награды для лога. У kind="horde" и
		// kind="skillpoints" имени нет, поэтому печатать «horde: x1» бессмысленно.
		public static string Describe(RewardDef r)
		{
			if (r != null && r.Kind == "demolisher") return "demolisher x" + r.Count;
			if (r == null) return "нет награды";
			if (r.Kind == "horde") return "horde (бродячая орда)";
			if (r.Kind == "container") return "container:" + r.Name;
			if (r.Kind == "book") return "book:T" + r.Name;
			if (r.Kind == "airdrop") return "airdrop " + r.Name;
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
			if (r.Kind == "book") return "book";
			if (r.Kind == "airdrop") return "airdrop";
			if (r.Kind == "container") return IsSafeBlock(r) ? "safe" : "crate";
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

		// 2.5: приз, который выдаётся миром. Контейнеры и AirDrop ставит владелец
		// мира, книги выдаются локально: инвентарь у игрока свой даже на сервере.
		// Возвращает true, если приз действительно выдан (или заявка ушла серверу).
		private static bool ApplyWorldReward(RewardDef r, List<string> lines)
		{
			if (r == null || Case == null) return false;
			bool ok = false;
			try
			{
				if (r.Kind == "container" || r.Kind == "airdrop")
				{
					bool airdrop = r.Kind == "airdrop";
					string text = WorldName(r);
					if (PlayerAccess.IsAuthority)
						ok = airdrop ? LootRewardService.SpawnAirDrop() : LootRewardService.SpawnContainer(r.Name);
					else
						ok = NetBridge.RequestExtra(Tier, Case.Extra.IndexOf(r));
					if (!ok) text += " (" + PlayerAccess.Loc("casePlaceFailed") + ")";
					else text += ": " + PlayerAccess.Loc("casePlaceNear");
					lines.Add(text);
				}
				else if (r.Kind == "book")
				{
					if (!string.IsNullOrEmpty(BookItem))
					{
						var item = new RewardDef
						{
							Kind = "item", Name = BookItem, Count = 1,
							Category = RewardCategory.Loot,
						};
						var res = InventoryDelivery.Deliver(item, null);
						ok = res.Delivered;
						DeliveredCount = res.Count;
						DeliveryWhereKey = InventoryDelivery.PlaceKey(res.Place);
						string text = PlayerAccess.Loc("caseLootBook") + ": " + PlayerAccess.ItemName(BookItem);
						lines.Add(text);
						lines.Add(PlayerAccess.Loc(ok
							? InventoryDelivery.PlaceKey(res.Place) : "casePlaceFailed"));
					}
					else
					{
						lines.Add(PlayerAccess.Loc("caseLootBook") + ": -");
					}
				}
				Log.Out("[CasesMod][open] приз миром: " + Describe(r) + " -> " + (ok ? "выдан" : "не выдан"));
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][open] ApplyWorldReward: " + ex.Message);
			}
			return ok;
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
					if (IsWorldReward(Reward))
					{
						// 2.5: на ленте выпал сундук, сейф, книга или AirDrop.
						// Предмета в рюкзак нет: приз ровно один, как и на ленте.
						DeliveredOk = ApplyWorldReward(Reward, lines);
					}
					else if (Reward.Kind == "demolisher")
					{
						// Джекпот «Демолишер»: событие мира, как зомби-джекпот. Спавнит владелец мира,
						// клиент дедика шлёт заявку. 10 подрывников вокруг игрока.
						bool local = PlayerAccess.IsAuthority;
						bool sent = false;
						int spawned = 0;
						if (local) spawned = SpawnDemolishers(PlayerAccess.Player, Reward.Count);
						else sent = NetBridge.RequestDemolisher(Tier, Case != null ? Case.Rewards.IndexOf(Reward) : -1);
						DemolisherSpawned = spawned;
						var dlines = new List<string>();
						string dhead = PlayerAccess.Loc("caseDemolisherJackpot");
						if (local) dhead += " (" + spawned + ")";
						dlines.Add(dhead);
						if (!local) dlines.Add(PlayerAccess.Loc(sent ? "caseServerRequest" : "caseServerFailed"));
						ResultLines = dlines.ToArray();
						PlayerAccess.Tooltip(PlayerAccess.Loc("caseDemolisherJackpot"));
						DeliveredOk = local ? spawned > 0 : sent;
						Log.Out("[CasesMod][demolisher] джекпот: " + (local ? ("спавн " + spawned) : (sent ? "заявка отправлена" : "заявка не ушла")));
					}
					else if (Reward.Kind == "item")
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
				// Свой звук на каждый исход: выигрыш, зомби-джекпот, орда.
				CaseAudio.PlayOutcome(IsZombie, Reward);
				CaseProgress.RecordReward(Case, Reward, IsZombie, DemolisherSpawned, HordeTriggered, BookItem);
				CaseAnnouncements.Announce(Case, Reward, IsZombie, DemolisherSpawned, HordeTriggered, BookItem);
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
		// Спавн подрывников: переиспользуем кольцевой поиск зомби-джекпота,
		// подставив свой пул и количество во временный кейс.
		public static int SpawnDemolishers(EntityPlayer p, int count)
		{
			try
			{
				if (p == null) return 0;
				int n = Mathf.Clamp(count <= 0 ? 10 : count, 1, 40);
				var tmp = new CaseDef
				{
					Tier = Tier,
					ZombiePool = new[] { "zombieDemolition" },
					ZombieCount = n,
				};
				int spawned = ZombieJackpotService.TriggerFor(tmp, p, p.GetPosition());
				Log.Out("[CasesMod][demolisher] спавн: " + spawned + " из " + n);
				return spawned;
			}
			catch (Exception ex) { Log.Out("[CasesMod][demolisher] спавн: " + ex.Message); return 0; }
		}

		// Ответ сервера на заявку клиента: показываем фактическое число.
		public static void OnServerDemolisherReply(int count)
		{
			try
			{
				DemolisherSpawned = count;
				string head = PlayerAccess.Loc("caseDemolisherJackpot") + " (" + count + ")";
				if (ResultLines != null && ResultLines.Length > 0)
				{
					var lines = new List<string>(ResultLines);
					lines[0] = head;
					lines.Remove(PlayerAccess.Loc("caseServerRequest"));
					ResultLines = lines.ToArray();
				}
				PlayerAccess.Tooltip(head);
				Log.Out("[CasesMod][net] сервер подтвердил джекпот демолишеров: " + count);
			}
			catch (Exception ex) { Log.Out("[CasesMod][demolisher] ответ сервера: " + ex.Message); }
		}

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
			CaseAudio.StopAll();
			State = OpenState.Idle;
			Strip.Clear(); StripKinds.Clear(); StripItems.Clear();
			ResultLines = new string[0];
			BoostLines = new string[0];
			BookItem = null;
			Reward = null;
			IsZombie = false;
			applied = false;
		}
	}
}
