using System;
using UnityEngine;

namespace CasesMod
{
	// Доступ к игроку и инвентарю + локализация. Общая точка для всей логики.
	public static class PlayerAccess
	{
		public static EntityPlayerLocal Player
		{
			get
			{
				try
				{
					var gm = GameManager.Instance;
					if (gm == null || gm.World == null) return null;
					return gm.World.GetPrimaryPlayer() as EntityPlayerLocal;
				}
				catch { return null; }
			}
		}

	// Владелец мира: одиночная игра и хост. Клиент сервера это IsClient без IsServer.
	public static bool IsAuthority
	{
		get
		{
			try
			{
				var cm = ConnectionManager.Instance;
				if (cm == null) return true;
				bool client = cm.IsClient && !cm.IsServer;
				if (!authorityLogged)
				{
					authorityLogged = true;
					Log.Out("[CasesMod][net] режим сети: IsServer=" + cm.IsServer + ", IsClient=" + cm.IsClient +
						": " + (client ? "клиент сервера" : "владелец мира"));
				}
				return !client;
			}
			catch (Exception ex)
			{
				if (!authorityWarned)
				{
					authorityWarned = true;
					Log.Out("[CasesMod] проверка IsServer недоступна (" + ex.GetType().Name + "): считаем себя хостом");
				}
				return true;
			}
		}
	}

	private static bool authorityWarned = false;
	private static bool authorityLogged = false;

		public static int CountOf(string itemName)
		{
			try
			{
				var p = Player;
				if (p == null) return 0;
				var iv = ItemClass.GetItem(itemName, false);
				if (iv == null || iv.IsEmpty()) return 0;
				int n = 0;
				if (p.bag != null) n += p.bag.GetItemCount(iv);
				if (p.inventory != null) n += p.inventory.GetItemCount(iv);
				return n;
			}
			catch { return 0; }
		}

		public static bool TakeOne(string itemName)
		{
			try
			{
				var p = Player;
				if (p == null) return false;
				var iv = ItemClass.GetItem(itemName, false);
				if (iv == null || iv.IsEmpty()) return false;
				int left = 1;
				if (p.bag != null) left -= p.bag.DecItem(iv, left, false, null);
				if (left > 0 && p.inventory != null) left -= p.inventory.DecItem(iv, left, false, null);
				return left <= 0;
			}
			catch { return false; }
		}

		// Возврат одного предмета в инвентарь (рюкзак -> тулбелт -> дроп у ног). Нужен для
		// случая, когда ванильная кнопка «Использовать» уже списала жетон, а спин по
		// какой-то причине не состоялся: без этого жетон терялся бы молча.
		public static bool GiveOne(string itemName)
		{
			try
			{
				var p = Player;
				if (p == null) return false;
				var iv = ItemClass.GetItem(itemName, false);
				if (iv == null || iv.IsEmpty()) return false;
				var stack = new ItemStack(iv.Clone(), 1);
				if (p.bag != null && p.bag.AddItem(stack)) return true;
				if (p.inventory != null && p.inventory.AddItem(stack)) return true;
				return InventoryDelivery.DropAtFeet(stack);
			}
			catch { return false; }
		}

		public static void Tooltip(string msg)
		{
			try
			{
				var p = Player;
				if (p == null || string.IsNullOrEmpty(msg)) return;
				GameManager.ShowTooltip(p, msg, false, false, 3f);
			}
			catch { }
		}

		// У Localization.Get третий аргумент это имя языка, а не значение по умолчанию.
		public static string Loc(string key)
		{
			try
			{
				if (string.IsNullOrEmpty(key)) return "";
				string s = Localization.Get(key);
				return string.IsNullOrEmpty(s) ? key : s;
			}
			catch { return key; }
		}

		public static string ItemName(string itemName)
		{
			try
			{
				string n = null;
				try
				{
					var iv = ItemClass.GetItem(itemName, false);
					var ic = iv != null && !iv.IsEmpty() ? iv.ItemClass : null;
					if (ic != null) n = ic.GetLocalizedItemName();
				}
				catch (Exception ex) { Log.Out("[CasesMod] ItemName class lookup " + itemName + ": " + ex.GetType().Name); }
				if (string.IsNullOrEmpty(n))
				{
					try { n = Localization.Get(itemName); } catch { }
				}
				return string.IsNullOrEmpty(n) ? itemName : n;
			}
			catch { return itemName; }
		}

		// Название баффа: ключ по id, затем <id>Name, иначе сам id.
		public static string BuffName(string buff)
		{
			try
			{
				string n = Localization.Get(buff);
				if (!string.IsNullOrEmpty(n) && n != buff) return n;
				n = Localization.Get(buff + "Name");
				if (!string.IsNullOrEmpty(n) && n != buff + "Name") return n;
				return buff;
			}
			catch { return buff; }
		}

		public static Vector3 Position()
		{
			try
			{
				var p = Player;
				return p != null ? p.GetPosition() : Vector3.zero;
			}
			catch { return Vector3.zero; }
		}
	}
}
