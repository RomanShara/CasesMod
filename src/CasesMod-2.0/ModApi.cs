using System;
using HarmonyLib;
using UnityEngine;

namespace CasesMod
{
	public class ModApi : IModApi
	{
		// Каталог мода: нужен до создания компонента, Awake читает конфиг.
		public static string ModPath = "";

		public void InitMod(Mod _modInstance)
		{
			try
			{
				try { ModPath = _modInstance != null ? _modInstance.Path : ""; } catch { ModPath = ""; }

				var host = new GameObject("CasesMod_Host");
				UnityEngine.Object.DontDestroyOnLoad(host);
				host.AddComponent<CaseOverlay>(); // Awake загружает CasesModConfig.xml

				// Звук поднимаем после конфига: громкость и выключатель берутся из него.
				CaseAudio.Init(ModPath);

				if (!CaseConfig.Enabled)
				{
					Log.Out("[CasesMod] мод отключён в конфиге (enabled=false)");
					return;
				}

				// Патчи применяются ПО ОДНОМУ: падение одного (например,
				// устаревшего vp_WeaponShooter после обновления игры) не должно
				// пропускать остальные и подписку на GameStartDone ниже.
				var harmony = new Harmony("casesmod");
				PatchOne(harmony, typeof(Patch_TokenUseInstant), "TokenUseInstant", true);
				PatchOne(harmony, typeof(Patch_TokenUseHeld), "TokenUseHeld", true);
				PatchOne(harmony, typeof(Patch_TokenUseEntry), "TokenUseEntry", true);
				// 2.6: шансы жетонов и кейсов из CasesModConfig.xml. Без патча
				// работает запасной профиль из loot.xml, но ползунки молчат.
				PatchOne(harmony, typeof(Patch_LootChance), "LootChance", true);
				// Блок боя необязателен: без него при открытом окне можно стрелять,
				// мод при этом работает. vp_WeaponShooter: устаревший UFPS-класс,
				// первый кандидат на исчезновение при обновлении игры.
				PatchOne(harmony, typeof(Patch_NoFireWhileOpen), "NoFireWhileOpen(vp_WeaponShooter)", false);
				PatchOne(harmony, typeof(Patch_NoRangedWhileOpen), "NoRangedWhileOpen", false);
				PatchOne(harmony, typeof(Patch_NoMeleeWhileOpen), "NoMeleeWhileOpen", false);
				Log.Out("[CasesMod] Harmony: патчи применены");

				// Пакет регистрируем до подключения к серверу.
				NetBridge.Register();

				// Скан и проверка пулов требуют готовых данных, поэтому на GameStartDone.
				try
				{
					ModEvents.GameStartDone.RegisterHandler(OnGameStartDone);
					Log.Out("[CasesMod] отложенные проверки подписаны на GameStartDone");
				}
				catch (Exception ex)
				{
					// Фолбэк: если событие недоступно, скан выполнится при первом открытии меню.
					Log.Out("[CasesMod] GameStartDone недоступно (" + ex.GetType().Name + "): скан выполнится при открытии меню");
				}

				Log.Out("[CasesMod] InitMod завершён; тиров: " + CaseCatalog.Count + ", конфиг: " + CaseConfig.LoadedFrom);
			}
			catch (Exception ex)
			{
				Log.Error("[CasesMod] InitMod FAILED: " + ex);
			}
		}

		// Один патч-класс в своём try/catch. Обязательный пишет Error,
		// необязательный: предупреждение и пропуск (мод работает без блока боя).
		private static void PatchOne(Harmony harmony, System.Type patchClass, string name, bool required)
		{
			try
			{
				harmony.PatchAll(patchClass);
				Log.Out("[CasesMod] Harmony: патч " + name + " OK");
			}
			catch (Exception ex)
			{
				if (required)
					Log.Error("[CasesMod] Harmony: патч " + name + " FAILED: " + ex.GetType().Name + " " + ex.Message);
				else
					Log.Out("[CasesMod][warn] необязательный патч " + name + " пропущен: " + ex.GetType().Name + " " + ex.Message);
			}
		}

		// Выполняется один раз, когда предметы и локализация уже загружены.
		private static void OnGameStartDone(ref ModEvents.SGameStartDoneData data)
		{
			try
			{
				CaseConfig.ValidateItems();
				CaseProgress.EnsureLoaded();
				// Чистим курируемые пулы даже если сканер отключён в конфиге.
				ModItemScanner.PurgeDeveloperRewards();
				// EnsureScanned сам печатает сводку в конце. Отдельный Log.Out здесь
				// давал вторую такую же строку через секунду (лог дедика 12.11.2026).
				ModItemScanner.EnsureScanned();
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod] OnGameStartDone: " + ex.Message);
			}
		}
	}
}
