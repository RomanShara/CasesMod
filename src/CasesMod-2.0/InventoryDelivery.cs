using System;
using UnityEngine;

namespace CasesMod
{
	public enum DeliveryPlace { Failed, Bag, Belt, Dropped }

	// Единая точка выдачи награды. Возвращает фактическое место и признак усиления
	// отдельно от факта выдачи (в прежнем коде GiveItem возвращал boosted это баг).
	public static class InventoryDelivery
	{
		private static readonly System.Random rng = new System.Random();

		public struct Result
		{
			public bool Delivered;
			public DeliveryPlace Place;
			public bool Boosted;
			public string[] BoostLines;
			public int Quality;
			public string ItemName;
			public int Count;
		}

		public static Result Deliver(RewardDef r, CaseDef c)
		{
			return DeliverTo(PlayerAccess.Player, r, c);
		}

		// Серверный путь: адресат явно передан, мода не зависит от локального игрока.
		public static Result DeliverTo(EntityPlayer p, RewardDef r, CaseDef c)
		{
			var res = new Result { Place = DeliveryPlace.Failed, BoostLines = new string[0], Count = r != null ? r.Count : 0 };
			try
			{
				if (r == null || string.IsNullOrEmpty(r.Name)) { Log.Out("[CasesMod][give] пустая награда"); return res; }
				res.ItemName = r.Name;
				if (ModItemScanner.IsDeveloperItem(r.Name))
				{
					Log.Out("[CasesMod][give] dev/admin предмет заблокирован: " + r.Name);
					return res;
				}

				var iv = ItemClass.GetItem(r.Name, false);
				if (iv == null || iv.IsEmpty()) { Log.Out("[CasesMod][give] предмет не найден: " + r.Name); return res; }

				// Качество ставим, если предмет его поддерживает (ItemClass.HasQuality).
				bool hasQuality = false;
				try { var ic0 = iv.ItemClass; hasQuality = ic0 != null && ic0.HasQuality; }
				catch { }
				if (c != null && hasQuality)
				{
					res.Quality = c.RollQuality(rng);
					iv.Quality = (ushort)Mathf.Clamp(res.Quality, 1, 6);
				}
				else res.Quality = 0;

				res.Boosted = MagnitudeStatsService.TryBoost(iv, c != null ? c.BoostChance : 0, out res.BoostLines);

			var left = new ItemStack(iv, r.Count);
			if (p == null) { Log.Out("[CasesMod][give] нет игрока"); return res; }

				// AddItem расходует переданный стак: при частичном добавлении
				// left.count уменьшается. Поэтому пояс и дроп получают ОСТАТОК,
				// а не исходное количество (иначе был бы дубль, аудит п.6).
				int before = left.count;
				bool bagOk = false, beltOk = false;
				try { bagOk = p.bag != null && p.bag.AddItem(left); }
				catch (Exception ex) { Log.Out("[CasesMod][give] bag: " + ex.GetType().Name); }
				if (left.count > 0 && left.count < before)
					Log.Out("[CasesMod][give] " + r.Name + ": в рюкзак влезло частично (" +
						(before - left.count) + " из " + before + "), остаток " + left.count);
				if (!bagOk && left.count > 0)
				{
					try { beltOk = p.inventory != null && p.inventory.AddItem(left); }
					catch (Exception ex) { Log.Out("[CasesMod][give] belt: " + ex.GetType().Name); }
				}

				if (bagOk) res.Place = DeliveryPlace.Bag;
				else if (beltOk) res.Place = DeliveryPlace.Belt;
				else if (left.count > 0) res.Place = DropAtFeet(p, left) ? DeliveryPlace.Dropped : DeliveryPlace.Failed;
				else res.Place = DeliveryPlace.Bag; // всё разместилось частично, но разместилось

				res.Delivered = res.Place != DeliveryPlace.Failed;
				// «q-» значит, что у предмета качества нет по определению.
				Log.Out("[CasesMod][give] " + r.Name + " x" + r.Count + " " +
					(hasQuality ? "q" + res.Quality : "q-") +
					(res.Boosted ? " MAGNITUDE" : "") + " -> " + res.Place);
				return res;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][give] ошибка: " + ex.Message);
				return res;
			}
		}

		// Дроп рядом с игроком при переполнении инвентаря.
		public static bool DropAtFeet(ItemStack stack)
		{
			return DropAtFeet(PlayerAccess.Player, stack);
		}

		public static bool DropAtFeet(EntityPlayer p, ItemStack stack)
		{
			try
			{
				var gm = GameManager.Instance;
				var world = gm != null ? gm.World : null;
				if (p == null || world == null || stack == null) return false;
				Vector3 fwd = new Vector3(0f, 0f, 1f);
				try
				{
					var alive = p as EntityAlive;
					if (alive != null) { fwd = alive.GetLookVector(); fwd.y = 0f; if (fwd.sqrMagnitude > 0.001f) fwd.Normalize(); }
				}
				catch { }
				var pos = p.GetPosition();
				var drop = new Vector3(pos.x + fwd.x * 2.0f, pos.y + 1.2f, pos.z + fwd.z * 2.0f);
				try
				{
					gm.ItemDropServer(stack, drop, Vector3.zero, -1, 60f, false);
					Log.Out("[CasesMod][give] дроп у ног: " + stack.itemValue.type + " x" + stack.count);
					return true;
				}
				catch (Exception ex)
				{
					Log.Out("[CasesMod][give] ItemDropServer недоступен (" + ex.GetType().Name + "): ручной дроп");
				}
				var e = new EntityItem();
				e.SetItemStack(stack);
				e.SetPosition(drop);
				world.SpawnEntityInWorld(e);
				Log.Out("[CasesMod][give] дроп у ног: " + stack.itemValue.type + " x" + stack.count);
				return true;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][give] дроп не удался: " + ex.GetType().Name + " " + ex.Message);
				return false;
			}
		}

		public static void GiveSkillPoints(int n)
		{
			GiveSkillPointsTo(PlayerAccess.Player, n);
		}

		public static void GiveSkillPointsTo(EntityPlayer p, int n)
		{
			try
			{
				if (p == null || p.Progression == null) return;
				p.Progression.SkillPoints += n;
				Log.Out("[CasesMod][give] skillpoints x" + n + " -> Progression");
			}
			catch (Exception ex) { Log.Out("[CasesMod][give] SkillPoints: " + ex.Message); }
		}

		public static bool GiveBuff(string buff)
		{
			return GiveBuffTo(PlayerAccess.Player, buff);
		}

		public static bool GiveBuffTo(EntityPlayer p, string buff)
		{
			try
			{
				if (p == null || p.Buffs == null) { Log.Out("[CasesMod][give] нет Buffs для " + buff); return false; }
				p.Buffs.AddBuff(buff);
				Log.Out("[CasesMod][give] buff:" + buff + " -> Buffs");
				return true;
			}
			catch (Exception ex) { Log.Out("[CasesMod][give] Buff " + buff + ": " + ex.Message); return false; }
		}

		public static string PlaceKey(DeliveryPlace place)
		{
			switch (place)
			{
				case DeliveryPlace.Bag: return "casePlaceBag";
				case DeliveryPlace.Belt: return "casePlaceBelt";
				case DeliveryPlace.Dropped: return "casePlaceDropped";
				default: return "casePlaceFailed";
			}
		}
	}
}
