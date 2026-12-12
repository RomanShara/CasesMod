using System;
using UnityEngine;

namespace CasesMod
{
	// Регистрация пакета и отправка заявок на сервер.
	public static class NetBridge
	{
		public static void Register()
		{
			try
			{
				var t = typeof(NetPackageCaseEvent);
				var known = NetPackageManager.knownPackageTypes;
				if (known == null) { Log.Out("[CasesMod][net] knownPackageTypes недоступен"); return; }
				if (!known.ContainsKey(t.Name)) known[t.Name] = t;
				Log.Out("[CasesMod][net] пакет " + t.Name + " зарегистрирован");
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][net] регистрация пакета: " + ex.GetType().Name + " " + ex.Message);
			}
		}

		// Клиент, подключённый к серверу: заявку есть кому отправить.
		public static bool CanRequest
		{
			get
			{
				try
				{
					if (PlayerAccess.IsAuthority) return false;
					var cm = ConnectionManager.Instance;
					return cm != null && cm.IsConnected;
				}
				catch { return false; }
			}
		}

		public static bool RequestJackpot(int tier)
		{
			return Send(NetPackageCaseEvent.KindJackpotRequest, tier);
		}

		// 2.6: index записи в CaseDef.Rewards. Число зомби сервер берёт из своего конфига,
		// чтобы клиент не мог заказать себе любое количество.
		public static bool RequestDemolisher(int tier, int index)
		{
			return Send(NetPackageCaseEvent.KindDemolisherRequest, tier, index);
		}

		public static bool RequestHorde(int tier)
		{
			return Send(NetPackageCaseEvent.KindHordeRequest, tier);
		}

		// 2.5: index записи в CaseDef.Extra. Имя блока не шлём, сервер берёт его
		// из своего конфига, чтобы клиент не мог подсунуть свой block name.
		public static bool RequestExtra(int tier, int index)
		{
			return Send(NetPackageCaseEvent.KindExtraRequest, tier, index);
		}

		// 3.0 XUi: общий путь для действий окна. payload это id контракта
		// для награды; остальные действия его не используют.
		public static bool RequestUi(byte action, int tier, int amount, string id)
		{
			return Send(action, tier, amount, id ?? "");
		}

		public static bool RequestData()
		{
			return Send(NetPackageCaseEvent.KindUiDataRequest, 0, 0);
		}

		// Знает ли сервер наш пакет. Карта id приходит от сервера при подключении:
		// если на нём стоит мод другой версии или мода нет, типа в карте не будет
		// и GetPackage бросит KeyNotFoundException. Проверяем ДО списания жетона.
		public static bool PackageReady
		{
			get
			{
				try
				{
					NetPackageManager.GetPackage<NetPackageCaseEvent>();
					return true;
				}
				catch { return false; }
			}
		}

		private static bool Send(byte kind, int tier, int count = 0, string payload = "")
		{
			try
			{
				if (!CanRequest) { Log.Out("[CasesMod][net] заявка не отправлена: нет соединения с сервером"); return false; }
				var pkg = NetPackageManager.GetPackage<NetPackageCaseEvent>().Setup(kind, tier, count, payload);
				ConnectionManager.Instance.SendToServer(pkg, true);
				Log.Out("[CasesMod][net] заявка отправлена: kind=" + kind + " тир=" + tier + " запись=" + count);
				return true;
			}
			catch (Exception ex)
			{
				// Пакета нет в карте: на сервере стоит мод другой версии или его нет вовсе.
				Log.Out("[CasesMod][net] сервер не знает пакет мода (" + ex.GetType().Name + " " + ex.Message + ")");
				return false;
			}
		}
	}
}
