using System;
using System.Collections.Generic;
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

		private byte kind;
		private int tier;
		private int count;

		public NetPackageCaseEvent Setup(byte _kind, int _tier, int _count)
		{
			kind = _kind;
			tier = _tier;
			count = _count;
			return this;
		}

		public override NetPackageDirection PackageDirection { get { return NetPackageDirection.Both; } }

		public override void read(PooledBinaryReader _br)
		{
			kind = (byte)_br.Read7BitEncodedInt();
			tier = _br.Read7BitEncodedInt();
			count = _br.Read7BitEncodedInt();
		}

		public override void write(PooledBinaryWriter _bw)
		{
			base.write(_bw);
			// Пишем через Write7BitEncodedInt, а не Write(byte)/Write(int): у этих
			// перегрузок в mscorlib игры есть варианты с ReadOnlySpan, и при цели
			// сборки net48 компилятор падает с CS0518 (Span не объявлен).
			_bw.Write7BitEncodedInt(kind);
			_bw.Write7BitEncodedInt(tier);
			_bw.Write7BitEncodedInt(count);
		}

		public override void ProcessPackage(World _world, GameManager _callbacks)
		{
			try
			{
				if (_world == null) return;
				if (kind == KindJackpotRequest || kind == KindHordeRequest)
				{
					// Заявку обрабатывает только серверная сторона: на клиенте делать нечего.
					if (!PlayerAccess.IsAuthority) return;
					HandleRequest(_world);
					return;
				}
				// Ответ сервера: обновляем цифру в окне рулетки.
				CaseOpeningService.OnServerSpawnReply(kind == KindJackpotDone, count);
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

			if (!CooldownOk(pid)) { Log.Out("[CasesMod][net] игрок " + pid + ": заявка слишком часто, пропущена"); return; }

			if (kind == KindJackpotRequest)
			{
				var c = CaseCatalog.Get(tier);
				if (c == null) { Log.Out("[CasesMod][net] неизвестный тир " + tier); return; }
				int spawned = ZombieJackpotService.TriggerFor(c, p, p.GetPosition());
				Log.Out("[CasesMod][net] зомби-джекпот по заявке игрока " + pid + ": " + spawned);
				ci.SendPackage(NetPackageManager.GetPackage<NetPackageCaseEvent>().Setup(KindJackpotDone, tier, spawned));
				return;
			}

			bool horde = WanderingHordeService.TriggerFor(p);
			Log.Out("[CasesMod][net] орда по заявке игрока " + pid + ": " + (horde ? "запущена" : "отказ"));
			ci.SendPackage(NetPackageManager.GetPackage<NetPackageCaseEvent>().Setup(KindHordeDone, tier, horde ? 1 : 0));
		}

		// Простая защита от спама: одна заявка в 5 секунд на игрока.
		// Инвентарь серверу не виден, поэтому проверить «крутил ли он рулетку» нельзя;
		// событие штрафное (зомби и орда), так что злоупотребление бьёт по самому игроку.
		private static readonly Dictionary<int, float> lastRequest = new Dictionary<int, float>();
		private const float CooldownSeconds = 5f;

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
