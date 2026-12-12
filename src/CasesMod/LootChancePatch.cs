using System;
using HarmonyLib;

namespace CasesMod
{
	// Шансы из CasesModConfig.xml должны работать без правки loot.xml: игра
	// читает его до старта мода, поэтому подменяем результат расчёта вероятности
	// для наших десяти предметов. Остальной лут не трогаем.
	[HarmonyPatch(typeof(LootContainer), "getProbability")]
	public static class Patch_LootChance
	{
		[HarmonyPostfix]
		private static void Apply(EntityPlayer _player, LootContainer.LootEntry _item,
			float _lootstage, bool _ignoreLootProb, ref float __result)
		{
			// Клиент выделенного сервера не меняет шансы: лут считает сервер,
			// а его локальный файл не должен влиять даже на клиентские расчёты.
			if (!PlayerAccess.IsAuthority) return;
			string name = NameOf(_item);
			if (string.IsNullOrEmpty(name)) return;
			float chance;
			if (CaseConfig.LootChances.TryGetValue(name, out chance)) __result = chance;
		}

		private static string NameOf(LootContainer.LootEntry entry)
		{
			if (entry == null || entry.item == null) return null;
			try
			{
				var ic = entry.item.itemValue.ItemClass;
				return ic == null ? null : ic.Name;
			}
			catch (Exception) { return null; }
		}
	}
}
