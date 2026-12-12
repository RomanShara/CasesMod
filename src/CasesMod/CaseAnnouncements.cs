using System;

namespace CasesMod
{
	// Серверные сообщения о значимых победах. Клиент не отправляет их сам:
	// объявление делает только владелец мира, иначе чат можно было бы спамить.
	public static class CaseAnnouncements
	{
		// В одиночной игре объявлять некого: строка «Открыто 5: ...» уходила в чат
		// поверх окна и выглядела как «выигрыш показали в чате». Чат включаем только
		// там, где в мире есть другие игроки (хост/сервер).
		private static bool HasOtherPlayers()
		{
			try
			{
				var gm = GameManager.Instance;
				if (gm == null || gm.World == null || gm.World.Players == null) return false;
				return gm.World.Players.Count > 1;
			}
			catch { return false; }
		}

		public static void Announce(CaseDef c, RewardDef r, bool zombie, int demolishers, bool horde, string bookItem)
		{
			if (!CaseConfig.AnnounceEnabled || !PlayerAccess.IsAuthority || c == null) return;
			if (!HasOtherPlayers()) return;
			try
			{
				string who = "A player";
				try
				{
					var p = PlayerAccess.Player;
					if (p != null && !string.IsNullOrEmpty(p.PlayerDisplayName)) who = p.PlayerDisplayName;
				}
				catch { }

				string tier = CaseCatalog.TierIds[Math.Max(0, Math.Min(4, c.Tier - 1))];
				string msg = null;
				if (zombie && CaseConfig.AnnounceZombie)
					msg = string.Format(PlayerAccess.Loc("caseAnnounceZombie"), who, tier);
				else if (horde && CaseConfig.AnnounceHorde)
					msg = string.Format(PlayerAccess.Loc("caseAnnounceHorde"), who);
				else if (demolishers > 0 && CaseConfig.AnnounceDemolisher)
					msg = string.Format(PlayerAccess.Loc("caseAnnounceDemolisher"), who);
				else if (r != null && r.Kind == "item" && c.Tier >= 5 && CaseConfig.AnnounceEpic)
					msg = string.Format(PlayerAccess.Loc("caseAnnounceEpic"), who, PlayerAccess.ItemName(r.Name));
				else if (r != null && r.Kind == "item" && c.Tier == 4 && CaseConfig.AnnounceLegendary)
					msg = string.Format(PlayerAccess.Loc("caseAnnounceLegendary"), who, PlayerAccess.ItemName(r.Name));

				Server(msg);
			}
			catch (Exception ex) { Log.Out("[CasesMod][announce] " + ex.Message); }
		}

		// Готовое сообщение от серверной стороны: заявки джекпотов,
		// орды и Демолишера приходят сюда из NetPackageCaseEvent.
		public static void Server(string msg)
		{
			if (!CaseConfig.AnnounceEnabled || !PlayerAccess.IsAuthority || string.IsNullOrEmpty(msg)) return;
			if (!HasOtherPlayers()) return;
			try
			{
				GameManager.Instance.ChatMessageServer(null, EChatType.Global, -1, msg, null,
					EMessageSender.Server, GeneratedTextManager.BbCodeSupportMode.Supported);
			}
			catch (Exception ex) { Log.Out("[CasesMod][announce] " + ex.Message); }
		}
	}
}
