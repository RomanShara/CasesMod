using System;
using System.Collections.Generic;
using UnityEngine;

namespace CasesMod
{
	// 2.5: награды, которые выдаются миром, а не сразу в рюкзак.
	// Контейнер ставим блоком: игра сама создаёт TileEntityComposite с нужным
	// LootList, открывает его штатным UI и генерирует лут по своим таблицам.
	// Пустые контейнеры убираем после того, как игрок их опустошил.
	public static class LootRewardService
	{
		private static readonly List<Vector3i> Spawned = new List<Vector3i>();
		private static readonly List<string[]> BookPools = new List<string[]>();
		private static float nextCleanup;
		private static bool booksBuilt;
		private static bool warnLogged;

		private static readonly int[] BookValue =
		{
			300,   // T1: дешёвые книги и схемы
			800,   // T2
			1800,  // T3
			4000,  // T4
			int.MaxValue, // T5
		};

		public static int SpawnedCount { get { return Spawned.Count; } }

		// Вызывается из CaseOverlay.Update до early return по состоянию рулетки.
		public static void Tick()
		{
			if (Spawned.Count == 0) return;
			if (Time.unscaledTime < nextCleanup) return;
			nextCleanup = Time.unscaledTime + 1f;
			try
			{
				var world = GameManager.Instance == null ? null : GameManager.Instance.World;
				if (world == null) return;
				for (int i = Spawned.Count - 1; i >= 0; i--)
				{
					Vector3i pos = Spawned[i];
					var te = world.GetTileEntity(pos);
					var store = te == null ? null : te.GetSelfOrFeature<TEFeatureStorage>();
					if (store == null) { Spawned.RemoveAt(i); continue; }
					// Touched означает, что контейнер уже открывали. Как только в нём
					// не осталось предметов, убираем и блок, и его TileEntity.
					if (store.ItemGrid.Touched && store.IsEmpty())
					{
						world.SetBlock(pos, BlockValue.Air, true, false);
						Spawned.RemoveAt(i);
						Log.Out("[CasesMod][loot] пустой контейнер убран: " + pos);
					}
				}
			}
			catch (Exception ex)
			{
				if (!warnLogged)
				{
					warnLogged = true;
					Log.Out("[CasesMod][loot] уборка контейнеров: " + ex.Message);
				}
			}
		}

		public static void Clear()
		{
			Spawned.Clear();
		}

		// Возвращает true, если блок реально поставлен в мир.
		public static bool SpawnContainer(string blockName, EntityPlayer who = null)
		{
			if (string.IsNullOrEmpty(blockName)) return false;
			try
			{
				var p = who ?? PlayerAccess.Player;
				var world = GameManager.Instance == null ? null : GameManager.Instance.World;
				if (p == null || world == null) return false;
				BlockValue bv = Block.GetBlockValue(blockName, true);
				if (bv.type == 0 || bv.isair)
				{
					Log.Out("[CasesMod][loot] нет блока '" + blockName + "' в игре");
					return false;
				}
				Vector3i pos;
				if (!FindSpot(world, p, out pos))
				{
					Log.Out("[CasesMod][loot] нет места для контейнера рядом с игроком");
					return false;
				}
				world.SetBlock(pos, bv, true, true);
				if (world.GetTileEntity(pos) == null)
				{
					Log.Out("[CasesMod][loot] TileEntity не создался для " + blockName);
					return false;
				}
				Spawned.Add(pos);
				Log.Out("[CasesMod][loot] контейнер " + blockName + " у " + pos);
				return true;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][loot] SpawnContainer: " + ex.Message);
				return false;
			}
		}

		// Иконка контейнера для ленты и плашки результата. Сначала CustomIcon
		// самого блока из blocks.xml, иначе имя блока: игра рисует отдельную
		// картинку каждому блоку (Data/ItemIcons), и у cntLootChestHeroInsecureT1
		// она своя, с моделью первого тира. Ничего не выдумываем.
		public static string IconFor(string blockName)
		{
			if (string.IsNullOrEmpty(blockName)) return null;
			try
			{
				BlockValue bv = Block.GetBlockValue(blockName, true);
				var b = bv.Block;
				if (b != null && !string.IsNullOrEmpty(b.CustomIcon)) return b.CustomIcon;
			}
			catch { }
			return blockName;
		}

		// Запасной вариант, если у блока нет ни CustomIcon, ни своей картинки.
		// Раньше эти имена подставлялись всем подряд, из-за чего оружейный сейф
		// показывал настенный, а сундуки 4 и 5 тира выглядели деревянными.
		public static string FamilyIcon(string blockName)
		{
			if (string.IsNullOrEmpty(blockName)) return null;
			if (blockName.IndexOf("GunSafe", StringComparison.OrdinalIgnoreCase) >= 0) return "cntGunSafeWhite";
			if (blockName.IndexOf("HardenedChest", StringComparison.OrdinalIgnoreCase) >= 0)
				return blockName.IndexOf("T5", StringComparison.OrdinalIgnoreCase) >= 0
					? "cntHardenedChestSecureT5" : "cntHardenedChestSecure";
			if (blockName.IndexOf("Safe", StringComparison.OrdinalIgnoreCase) >= 0) return "cntWallSafe";
			if (blockName.IndexOf("Chest", StringComparison.OrdinalIgnoreCase) >= 0) return "cntLootChestHero";
			return null;
		}

		// Оригинальный AirDrop: entity sc_General с LootList airDrop. Парашют
		// и дым работают сами, destroy_on_close убирает ящик после опустошения.
		public static bool SpawnAirDrop(EntityPlayer who = null)
		{
			try
			{
				var p = who ?? PlayerAccess.Player;
				var world = GameManager.Instance == null ? null : GameManager.Instance.World;
				if (p == null || world == null) return false;
				Vector3 pos = p.position;
				Vector3 drop = new Vector3(pos.x + UnityEngine.Random.Range(-3f, 3f),
					pos.y + 14f, pos.z + UnityEngine.Random.Range(-3f, 3f));
				int id = "sc_General".GetHashCode();
				var e = EntityFactory.CreateEntity(id, drop, Vector3.zero);
				if (e == null)
				{
					Log.Out("[CasesMod][loot] entity sc_General не создана");
					return false;
				}
				world.SpawnEntityInWorld(e);
				Log.Out("[CasesMod][loot] AirDrop у " + drop);
				return true;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][loot] SpawnAirDrop: " + ex.Message);
				return false;
			}
		}

		// Книги ищём по тегу books или группе Books среди ВСЕX предметов игры,
		// включая модовые. Редкость считаем по EconomicValue, поля «rare» у
		// книг в V3.4 нет. Пять пулов строятся один раз за сессию.
		public static string PickBook(int tier)
		{
			try
			{
				if (!booksBuilt) BuildBookPools();
				int i = Mathf.Clamp(tier, 1, 5) - 1;
				var pool = BookPools[i];
				if (pool == null || pool.Length == 0) return null;
				return pool[UnityEngine.Random.Range(0, pool.Length)];
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][loot] PickBook: " + ex.Message);
				return null;
			}
		}

		private static void BuildBookPools()
		{
			booksBuilt = true;
			for (int i = 0; i < 5; i++) BookPools.Add(new string[0]);
			var lists = new List<string>[5];
			for (int i = 0; i < 5; i++) lists[i] = new List<string>();
			var arr = ItemClass.list;
			if (arr == null) return;
			FastTags<TagGroup.Global> tag;
			try { tag = FastTags<TagGroup.Global>.Parse("books"); }
			catch { tag = default(FastTags<TagGroup.Global>); }
			int total = 0;
			for (int i = 0; i < arr.Length; i++)
			{
				var ic = arr[i];
				if (ic == null) continue;
				bool book = false;
				try { book = ic.ItemTags.Test_AnySet(tag); } catch { }
				if (!book)
				{
					var groups = ic.Groups;
					if (groups != null)
						for (int g = 0; g < groups.Length; g++)
							if (string.Equals(groups[g], "Books", StringComparison.OrdinalIgnoreCase) ||
								string.Equals(groups[g], "BooksOnly", StringComparison.OrdinalIgnoreCase)) book = true;
				}
				if (!book) continue;
				string name = ic.Name;
				if (string.IsNullOrEmpty(name)) continue;
				// Наборы книг и награды за задания в пул не берём: это упаковки,
				// а не книга, и своей иконки у них нет (в ленте был пустой квадрат).
				if (name.IndexOf("Bundle", StringComparison.OrdinalIgnoreCase) >= 0) continue;
				if (name.StartsWith("questReward", StringComparison.OrdinalIgnoreCase)) continue;
				int value = 0;
				try { value = Mathf.RoundToInt(ic.EconomicValue); } catch { }
				int tier = 0;
				while (tier < 5 && value >= BookValue[tier]) tier++;
				lists[tier].Add(name);
				total++;
			}
			for (int i = 0; i < 5; i++) BookPools[i] = lists[i].ToArray();
			Log.Out("[CasesMod][loot] книг в пулах: T1 " + BookPools[0].Length + ", T2 " + BookPools[1].Length +
				", T3 " + BookPools[2].Length + ", T4 " + BookPools[3].Length + ", T5 " + BookPools[4].Length +
				" (всего " + total + ")");
		}

		// Место на поверхности рядом с игроком: сначала rings 2..4, потом 5..8.
		private static bool FindSpot(World world, EntityPlayer player, out Vector3i pos)
		{
			pos = Vector3i.zero;
			int px = Mathf.FloorToInt(player.position.x);
			int pz = Mathf.FloorToInt(player.position.z);
			int[] radii = { 2, 3, 4, 5, 6, 8 };
			for (int r = 0; r < radii.Length; r++)
			{
				int rad = radii[r];
				for (int dx = -rad; dx <= rad; dx++)
				{
					for (int dz = -rad; dz <= rad; dz++)
					{
						if (Mathf.Abs(dx) != rad && Mathf.Abs(dz) != rad) continue;
						int x = px + dx, z = pz + dz;
						int y = world.GetHeight(x, z) + 1;
						var cell = new Vector3i(x, y, z);
						var above = new Vector3i(x, y + 1, z);
						if (world.GetBlock(cell).isair && world.GetBlock(above).isair)
						{
							pos = cell;
							return true;
						}
					}
				}
			}
			return false;
		}
	}
}
