using System;
using System.Collections.Generic;
using GearsAPI.Attributes;
using GearsAPI.Settings;
using GearsAPI.Settings.Global;
using GearsAPI.Settings.World;

namespace CasesMod
{
	// Необязательный адаптер. Если Gears не установлен, Gears не сканирует
	// наш assembly и этот класс просто не создаётся: мод работает на файле
	// Config/WorldLootConfig.xml. С Gears хост меняет те же числа в меню мира,
	// а сервер не принимает значения от подключившихся клиентов.
	public class CaseGearsIntegration : IGearsModApi
	{
		public void InitMod(IGearsMod modInstance)
		{
			if (modInstance == null) return;
			modInstance.WorldSettings.BindSettingsClass(typeof(WorldBindings));
			// Значения в ModSettings.xml нужны Gears, чтобы показать строки.
			// Настоящий профиль всегда берётся из WorldLootConfig.xml.
			FromFile(WorldBindings.CommonCoin, "caseTokenCommon");
			FromFile(WorldBindings.UncommonCoin, "caseTokenUncommon");
			FromFile(WorldBindings.CommonCase, "caseCommon");
			FromFile(WorldBindings.UncommonCase, "caseUncommon");
			FromFile(WorldBindings.RareCoin, "caseTokenRare");
			FromFile(WorldBindings.RareCase, "caseRare");
			FromFile(WorldBindings.LegendaryCoin, "caseTokenLegendary");
			FromFile(WorldBindings.LegendaryCase, "caseLegendary");
			FromFile(WorldBindings.EpicCoin, "caseTokenEpic");
			FromFile(WorldBindings.EpicCase, "caseEpic");
		}

		public void OnGlobalSettingsLoaded(IModGlobalSettings modSettings)
		{
			// World-only: личных настроек выпадения быть не должно.
		}

		public void OnWorldSettingsLoaded(IModWorldSettings worldSettings)
		{
			if (worldSettings == null) return;
			worldSettings.SyncSettingsToClass(typeof(WorldBindings));
			if (!PlayerAccess.IsAuthority) return;

			var values = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
			Put(values, "caseTokenCommon", WorldBindings.CommonCoin);
			Put(values, "caseTokenUncommon", WorldBindings.UncommonCoin);
			Put(values, "caseCommon", WorldBindings.CommonCase);
			Put(values, "caseUncommon", WorldBindings.UncommonCase);
			Put(values, "caseTokenRare", WorldBindings.RareCoin);
			Put(values, "caseRare", WorldBindings.RareCase);
			Put(values, "caseTokenLegendary", WorldBindings.LegendaryCoin);
			Put(values, "caseLegendary", WorldBindings.LegendaryCase);
			Put(values, "caseTokenEpic", WorldBindings.EpicCoin);
			Put(values, "caseEpic", WorldBindings.EpicCase);
			CaseConfig.SaveWorldLoot(values);
			Log.Out("[CasesMod][gears] шансы лута из World settings записаны в " +
				CaseConfig.WorldLootPath);
		}

		private static void Put(Dictionary<string, float> values, string item,
			ISliderWorldSetting<float> setting)
		{
			if (setting == null) return;
			float v = setting.SettingValue;
			if (v < 0f || v > 1f) v = 0f;
			values[item] = v;
		}

		private static void FromFile(ISliderWorldSetting<float> setting, string item)
		{
			if (setting == null) return;
			float v;
			if (!CaseConfig.LootChances.TryGetValue(item, out v)) return;
			setting.DefaultValue = v;
			setting.SettingValue = v;
		}

		// Имена путей совпадают с именами слайдеров в ModSettings.xml.
		private static class WorldBindings
		{
			[Setting("WorldLoot.CommonCoin")]
			public static ISliderWorldSetting<float> CommonCoin = null;

			[Setting("WorldLoot.CommonCase")]
			public static ISliderWorldSetting<float> CommonCase = null;

			[Setting("WorldLoot.UncommonCoin")]
			public static ISliderWorldSetting<float> UncommonCoin = null;

			[Setting("WorldLoot.UncommonCase")]
			public static ISliderWorldSetting<float> UncommonCase = null;

			[Setting("WorldLoot.RareCoin")]
			public static ISliderWorldSetting<float> RareCoin = null;

			[Setting("WorldLoot.RareCase")]
			public static ISliderWorldSetting<float> RareCase = null;

			[Setting("WorldLoot.LegendaryCoin")]
			public static ISliderWorldSetting<float> LegendaryCoin = null;

			[Setting("WorldLoot.LegendaryCase")]
			public static ISliderWorldSetting<float> LegendaryCase = null;

			[Setting("WorldLoot.EpicCoin")]
			public static ISliderWorldSetting<float> EpicCoin = null;

			[Setting("WorldLoot.EpicCase")]
			public static ISliderWorldSetting<float> EpicCase = null;
		}
	}
}
