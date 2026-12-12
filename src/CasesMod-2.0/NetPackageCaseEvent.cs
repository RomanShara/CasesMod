using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace CasesMod
{
	// Пакет мода: заявка клиента на мировое событие и ответ сервера.
	public class NetPackageCaseEvent : NetPackage
	{
		public const byte KindJackpotRequest = 0;
		public const byte KindJackpotDone = 1;
		public const byte KindHordeRequest = 2;
		public const byte KindHordeDone = 3;
		public const byte KindExtraRequest = 4;
		public const byte KindDemolisherRequest = 5;
		public const byte KindDemolisherDone = 6;
		// 3.0 XUi: запросы игрока из окна и ответы сервера. Числа совпадают с
		// константами CaseUiActions, чтобы не держать две карты действий.
		public const byte KindUiClaimRequest = 20;
		public const byte KindUiExchangeRequest = 21;
		public const byte KindUiUpgradeRequest = 22;
		public const byte KindUiBatchRequest = 23;
		public const byte KindUiDataRequest = 24;
		public const byte KindUiDone = 25;
		public const byte KindUiData = 26;

		private byte kind;
		private int tier;
		private int count;
		private string payload = "";

		public NetPackageCaseEvent Setup(byte _kind, int _tier, int _count)
		{
			return Setup(_kind, _tier, _count, "");
		}

		public NetPackageCaseEvent Setup(byte _kind, int _tier, int _count, string _payload)
		{
			kind = _kind;
			tier = _tier;
			count = _count;
			payload = _payload ?? "";
			return this;
		}

		public override NetPackageDirection PackageDirection { get { return NetPackageDirection.Both; } }

		public override void read(PooledBinaryReader _br)
		{
			kind = (byte)_br.Read7BitEncodedInt();
			tier = _br.Read7BitEncodedInt();
			count = _br.Read7BitEncodedInt();
			// Write(string) в этой сборке игры уходит в ReadOnlySpan-перегрузку,
			// которой нет в net48. Возимpayload байтами в UTF-8.
			int len = _br.Read7BitEncodedInt();
			if (len <= 0) { payload = ""; return; }
			// Любой вызов Read/Write грузит все перегрузки, включая Span-варианты
			// из игры, которых нет в net48. Пишем байты через 7bit-int: он один
			// в этой сборке доступен и для байтовых значений.
			var data = new byte[len];
			for (int i = 0; i < len; i++) data[i] = (byte)_br.Read7BitEncodedInt();
			payload = Encoding.UTF8.GetString(data);
		}

		public override void write(PooledBinaryWriter _bw)
		{
			base.write(_bw);
			// Write7BitEncodedInt единственный доступный путь: у обычных Write
			// в сборке игры есть Span-перегрузки, и net48 их не знает.
			_bw.Write7BitEncodedInt(kind);
			_bw.Write7BitEncodedInt(tier);
			_bw.Write7BitEncodedInt(count);
			byte[] data = Encoding.UTF8.GetBytes(payload ?? "");
			_bw.Write7BitEncodedInt(data.Length);
			for (int i = 0; i < data.Length; i++) _bw.Write7BitEncodedInt(data[i]);
		}

		public override void ProcessPackage(World _world, GameManager _callbacks)
		{
			try
			{
				// Ответы окна приходят без stamped-мира не всегда: данные нужны
				// даже пока игрок в меню, поэтому обрабатываем их до проверки мира.
				if (kind == KindUiDone)
				{
					CaseUiData.Notice = payload;
					CaseUiData.Request();
					return;
				}
				if (kind == KindUiData)
				{
					CaseUiData.Apply(payload);
					return;
				}
				if (_world == null) return;
				if (kind == KindUiClaimRequest || kind == KindUiExchangeRequest ||
					kind == KindUiUpgradeRequest || kind == KindUiBatchRequest ||
					kind == KindUiDataRequest)
				{
					// Всё, что меняет инвентарь или прогресс, делает владелец мира.
					if (!PlayerAccess.IsAuthority) return;
					HandleUiRequest(_world);
					return;
				}
				if (kind == KindJackpotRequest || kind == KindHordeRequest || kind == KindExtraRequest || kind == KindDemolisherRequest)
				{
					// Заявку обрабатывает только серверная сторона: на клиенте делать нечего.
					if (!PlayerAccess.IsAuthority) return;
					HandleRequest(_world);
					return;
				}
				// Ответ сервера: обновляем цифру в окне рулетки.
				if (kind == KindDemolisherDone) CaseOpeningService.OnServerDemolisherReply(count);
				else CaseOpeningService.OnServerSpawnReply(kind == KindJackpotDone, count);
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][net] ProcessPackage: " + ex.GetType().Name + " " + ex.Message);
			}
		}

		private void HandleRequest(World _world)
		{
			var ci = Sender;
			if (ci == null) { Log.Out("[CasesMod][net] заявка без отправителя: пропущена"); return; }
			int pid = ci.entityId;
			if (pid <= 0) { Log.Out("[CasesMod][net] у отправителя нет сущности: заявка пропущена"); return; }

			var p = _world.GetEntity(pid) as EntityPlayer;
			if (p == null) { Log.Out("[CasesMod][net] игрок " + pid + " не найден в мире: заявка пропущена"); return; }

			if (kind == KindExtraRequest)
			{
				// Дополнительная награда 2.5. Книги выдаются локально (инвентарь
				// игрока), а вот контейнер и AirDrop должен ставить сервер.
				var extraCase = CaseCatalog.Get(tier);
				if (extraCase == null || count < 0 || count >= extraCase.Extra.Count) return;
				var ex = extraCase.Extra[count];
				bool ok = false;
				if (ex.Kind == "container") ok = LootRewardService.SpawnContainer(ex.Name, p);
				else if (ex.Kind == "airdrop") ok = LootRewardService.SpawnAirDrop(p);
				Log.Out("[CasesMod][net] дополнительная награда игроку " + pid + ": " + ex.Kind + " " +
					(ex.Kind == "container" ? ex.Name : "") + ", результат " + ok);
				return;
			}

			if (!CooldownOk(pid)) { Log.Out("[CasesMod][net] игрок " + pid + ": заявка слишком часто, пропущена"); return; }

			if (kind == KindJackpotRequest)
			{
				var c = CaseCatalog.Get(tier);
				if (c == null) { Log.Out("[CasesMod][net] неизвестный тир " + tier); return; }
				int spawned = ZombieJackpotService.TriggerFor(c, p, p.GetPosition());
				Log.Out("[CasesMod][net] зомби-джекпот по заявке игрока " + pid + ": " + spawned);
				if (spawned > 0 && CaseConfig.AnnounceZombie)
					CaseAnnouncements.Server(string.Format(PlayerAccess.Loc("caseAnnounceZombie"),
						NameOf(p), CaseCatalog.TierIds[Math.Max(0, Math.Min(4, tier - 1))]));
				ci.SendPackage(NetPackageManager.GetPackage<NetPackageCaseEvent>().Setup(KindJackpotDone, tier, spawned));
				return;
			}

			if (kind == KindDemolisherRequest)
			{
				// count: номер записи награды. Проверяем, что в тире по этому номеру
				// действительно стоит демолишер, и берём количество из конфига сервера.
				var dc = CaseCatalog.Get(tier);
				if (dc == null || count < 0 || count >= dc.Rewards.Count)
				{
					Log.Out("[CasesMod][net] заявка демолишеров: нет записи " + count + " в тире " + tier + ", пропущена");
					return;
				}
				var dr = dc.Rewards[count];
				if (dr == null || dr.Kind != "demolisher")
				{
					Log.Out("[CasesMod][net] заявка демолишеров: запись " + count + " тира " + tier +
						" не демолишер (" + (dr == null ? "null" : dr.Kind) + "), пропущена");
					return;
				}
				int n = CaseOpeningService.SpawnDemolishers(p, dr.Count);
				Log.Out("[CasesMod][net] джекпот демолишеров по заявке игрока " + pid + ": " + n);
				if (n > 0 && CaseConfig.AnnounceDemolisher)
					CaseAnnouncements.Server(string.Format(PlayerAccess.Loc("caseAnnounceDemolisher"), NameOf(p)));
				ci.SendPackage(NetPackageManager.GetPackage<NetPackageCaseEvent>().Setup(KindDemolisherDone, tier, n));
				return;
			}

			bool horde = WanderingHordeService.TriggerFor(p);
			Log.Out("[CasesMod][net] орда по заявке игрока " + pid + ": " + (horde ? "запущена" : "отказ"));
			if (horde && CaseConfig.AnnounceHorde)
				CaseAnnouncements.Server(string.Format(PlayerAccess.Loc("caseAnnounceHorde"), NameOf(p)));
			ci.SendPackage(NetPackageManager.GetPackage<NetPackageCaseEvent>().Setup(KindHordeDone, tier, horde ? 1 : 0));
		}

		// Действия из XUi. Игрок шлёт только намерение: тир, количество и id
		// контракта. Коэффициенты, баланс и выдачу считает серверная сторона.
		private void HandleUiRequest(World _world)
		{
			var ci = Sender;
			if (ci == null || ci.entityId <= 0) return;
			var p = _world.GetEntity(ci.entityId) as EntityPlayer;
			if (p == null) return;

			if (kind == KindUiDataRequest)
			{
				ci.SendPackage(NetPackageManager.GetPackage<NetPackageCaseEvent>()
					.Setup(KindUiData, 0, 0, CaseUiData.Snapshot(p)));
				return;
			}

			string msg = CaseUiActions.Execute(p, kind, tier, count, payload);
			ci.SendPackage(NetPackageManager.GetPackage<NetPackageCaseEvent>()
				.Setup(KindUiDone, tier, 0, msg ?? ""));
			if (kind == KindUiBatchRequest)
				ci.SendPackage(NetPackageManager.GetPackage<NetPackageCaseEvent>()
					.Setup(KindUiData, 0, 0, CaseUiData.Snapshot(p)));
		}

		// Простая защита от спама: одна заявка в 5 секунд на игрока.
		// Инвентарь серверу не виден, поэтому проверить «крутил ли он рулетку» нельзя;
		// событие штрафное (зомби и орда), так что злоупотребление бьёт по самому игроку.
		private static readonly Dictionary<int, float> lastRequest = new Dictionary<int, float>();
		private const float CooldownSeconds = 5f;

		private static string NameOf(EntityPlayer p)
		{
			try { return p != null && !string.IsNullOrEmpty(p.PlayerDisplayName) ? p.PlayerDisplayName : "A player"; }
			catch { return "A player"; }
		}

		private static bool CooldownOk(int entityId)
		{
			float now = Time.realtimeSinceStartup;
			float last;
			if (lastRequest.TryGetValue(entityId, out last) && now - last < CooldownSeconds) return false;
			lastRequest[entityId] = now;
			return true;
		}
	}
}
