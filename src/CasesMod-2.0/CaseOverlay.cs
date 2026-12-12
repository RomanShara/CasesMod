using System;
using System.Collections.Generic;
using UnityEngine;

namespace CasesMod
{
	// IMGUI-интерфейс: главное окно (5 кейсов), содержимое кейса, рулетка, экран выигрыша.
	// Логика открытия живёт в CaseOpeningService: интерфейс только отображает состояние.
	public class CaseOverlay : MonoBehaviour
	{
		public static CaseOverlay Instance;

	// Одно окно V3: вкладки тиров -> строка ресурсов -> лента -> кнопки -> результат -> сетка пула.
	// Состояние берётся из CaseOpeningService (Idle/Rolling/Completed), отдельных
	// экранов больше нет: всё видно сразу, длинное содержимое прокручивается.

		// --- геометрия (базовые единицы при 900 px по высоте, далее умножается на Scale) ---
		public const float WinW = 880f, WinH = 710f;      // размер окна
		public const float PadX = 24f, PadY = 18f;        // внутренние отступы окна
		public const float TitleH = 34f;                  // заголовок ОКНА (с кнопкой закрытия)
		public const float HintH = 22f;                   // строка подсказки: ровно одна, обрезается
		public const float TabsH = 70f;                   // ряд вкладок тиров (картинка + название)
		public const float ResH = 26f;                    // строка ресурсов: жетоны/кейсы, цена, качество
		public const float GridGap = 6f;                  // зазор между ячейками сетки содержимого
		public const float GridCellW = 250f;              // ширина ячейки сетки (иконка + название + %)
		public const float BtnH = 34f;                    // высота кнопок
		public const float FootBtnH = 38f;                // высота нижних кнопок
		// Ячейка ленты.
		public const float RouletteCellW = 108f;          // ячейка ленты
		public const float RouletteCellH = 120f;
		public const int RouletteCells = 7;               // видимых ячеек ленты (центр ± 3)
		public const int RouletteHalf = 3;                // = RouletteCells / 2, продублировано числом

		// --- отступы стилей (используются и в коде, и в проверке геометрии) ---
		public const int BtnMarginPx = 2;                 // margin кнопки
		public const int FrameBoxBorderPx = 8;            // рамка строки меню
		public const int FrameBoxPadPx = 6;               // внутренний отступ строки меню
		public const int CardBorderPx = 10;               // рамка карточки
		public const int CardPadPx = 8;
		public const int PanelBorderPx = 20;              // панель редкости (9 срезов)
		public const int PanelPadPx = 14;
		public const int StripBorderPx = 14;              // рамка ленты рулетки
		public const int StripPadPx = 12;
		public const float LabelMarginPx = 4f;            // вертикальные поля метки (оценка)
		public const float HintGap = 6f;                  // отступ после подсказки
		public const float PoolRowH = 38f;                // строка пула наград (было 32: текст не читался)
		public const int PoolCardPadPx = 4;               // padding карточки строки пула
		public const float ResultCell = 150f;             // ячейка выигранного предмета
		// Полоса рулетки по вертикали: строка «тир | жетоны | кейсы», рамка ленты,
		// указатель с зазором и строка статуса. Учитывается в GeometryReport, чтобы
		// кнопка «Закрыть» на экране вращения не уезжала за нижнюю границу окна.
		public const float RouletteHeadH = 22f;
		public const float RouletteMarkH = 26f;
		public const float RouletteStatusH = 24f;

		// Разгон/торможение ленты. До T1 доля времени: разгон, дальше торможение;
		// E1 подобран так, чтобы скорость на стыке не имела разрыва:
		// 2*E1/T1 == 3*(1-E1)/(1-T1)  =>  E1 = 3*T1/(2+T1)
		public const float SpinAccelFrac = 0.3f;
		public const float SpinAccelEnd = 0.39130435f;    // = 3*0.3/(2+0.3)

		private bool open;
		private int selectedTier = 1;
		private float animT;
		private float innerH;                       // высота внутренней области окна (для прокрутки)
		private Vector2 contentScroll;              // прокрутка всего содержимого окна
		private Vector2 poolScroll;                 // прокрутка сетки наград (горизонтальная)
		private Rect windowRect = new Rect(100f, 100f, WinW, WinH);

		private GUIStyle stTitle, stSub, stText, stSmall, stSmallLeft, stBtn, stBtnAccent, stBtnClose, stCellName, stBig, stRowCard, stStrip, stWarn, stSelected, stInvisible, stHead, stHint, stPct, stPoolName, stTab;
		private bool stylesBuilt;

		// Кэш подписей ячеек ленты: подгонка текста считается один раз на строку, а не
		// каждый кадр: CalcSize внутри OnGUI на девяти ячейках был бы лишней работой.
		private readonly Dictionary<string, string> cellTextCache = new Dictionary<string, string>();

		// Кэш стилей подписей вкладок: подгонка размера шрифта под ширину вкладки
		// считается один раз на название, а не каждый кадр (CalcSize в OnGUI дорог).
		private readonly Dictionary<string, GUIStyle> tabStyleCache = new Dictionary<string, GUIStyle>();

		// Кэш панелей и строк по тиру: GUIStyle создаётся один раз, а не каждый кадр.
		private readonly GUIStyle[] panelStyles = new GUIStyle[5];
		private readonly GUIStyle[] rowSelected = new GUIStyle[5];
		private GUIStyle rowNormal, rowLocked;

		public void Awake()
		{
			Instance = this;
			CaseConfig.Load(ModDir());
			Log.Out("[CasesMod][config] файл: " + CaseConfig.LoadedFrom + ", замечаний: " + CaseConfig.Problems.Count);
			Log.Out("[CasesMod][gui] " + GeometryReport(Screen.width, Screen.height).Replace("\n", " | "));
		}

		// Каталог мода: Mod.Path надёжнее Assembly.Location, на дедике он пуст.
		private static string ModDir()
		{
			try
			{
				string p = ModApi.ModPath;
				if (!string.IsNullOrEmpty(p) && System.IO.Directory.Exists(p)) return p;
			}
			catch { }
			try { return System.IO.Path.GetDirectoryName(typeof(CaseOverlay).Assembly.Location); }
			catch { return null; }
		}

		// --- внешние точки входа ---
		public static void OpenMenu()
		{
			OpenMenu(0);
		}

		// Открыть браузер кейсов для конкретного тира (0: оставить текущий).
		public static void OpenMenu(int tier)
		{
			if (!CaseConfig.Enabled) return;
			ModItemScanner.EnsureScanned();
			int selected = tier;
			if (Instance != null && tier >= 1 && tier <= CaseCatalog.Count) Instance.selectedTier = tier;
			if (Instance != null) selected = Instance.selectedTier;
			if (selected < 1) selected = 1;
			// Нативное окно - основной путь; старый IMGUI-оверлей остаётся фолбэком.
			if (CaseConfig.NativeUi && CaseUiNative.Open(selected)) return;
			if (Instance == null) return;
			Instance.open = true;
			Instance.Center();
		}

		public static void RequestSpin(int tier)
		{
			RequestSpin(tier, false);
		}

		// tokenPreConsumed: жетон уже списан ванильной кнопкой Use.
		public static void RequestSpin(int tier, bool tokenPreConsumed)
		{
			if (Instance == null) return;
			if (!CaseConfig.Enabled) return;
			ModItemScanner.EnsureScanned();   // страховка: скан уже выполнен на GameStartDone
			if (CaseOpeningService.IsBusy) { PlayerAccess.Tooltip(PlayerAccess.Loc("caseBusy")); LogTokenRefund(tier, tokenPreConsumed, "caseBusy"); return; }
			string err;
			if (!CaseOpeningService.TryBegin(tier, out err, tokenPreConsumed))
			{
				string key = string.IsNullOrEmpty(err) ? "caseError" : err;
				LogTokenRefund(tier, tokenPreConsumed, key);
				PlayerAccess.Tooltip(PlayerAccess.Loc(key));
				CaseAudio.StopAll();
				return;
			}
			Instance.selectedTier = tier;
			Instance.animT = 0f;
			if (CaseConfig.FastOpen) Instance.animT = CaseConfig.AnimDuration;
			CaseAudio.BeginSpin();
			CaseAudio.Play(CaseAudio.Start, 0.9f);
			if (CaseConfig.NativeUi && CaseUiNative.Open(tier)) return;
			Instance.open = true;
			Instance.Center();
		}

		// Быстрое открытие из кнопки окна: спин проходит обычный путь сервиса,
		// только анимацию сразу доводим до конца. Награда не выбирается заново.
		public static void RequestFastSpin(int tier)
		{
			if (Instance == null || !CaseConfig.Enabled) return;
			RequestSpin(tier, false);
			if (Instance == null || CaseOpeningService.State != OpenState.Rolling) return;
			Instance.animT = CaseConfig.AnimDuration;
			CaseOpeningService.ApplyPending();
		}

		// Пакетное открытие без ленты: каждая пара списывается и выдаётся
		// отдельно, джекпоты и орда обрабатываются штатным ApplyPending.
		// Пока только владелец мира: клиенту дедика нужен отдельный сетевой пакет.
		public static void RequestBatch(int tier, int count)
		{
			if (Instance == null || !CaseConfig.Enabled) return;
			if (!PlayerAccess.IsAuthority)
			{
				PlayerAccess.Tooltip(PlayerAccess.Loc("caseBatchHostOnly"));
				return;
			}
			if (PlayerAccess.Player == null) return;
			if (CaseOpeningService.IsBusy)
			{
				PlayerAccess.Tooltip(PlayerAccess.Loc("caseBusy"));
				return;
			}
			var c = CaseCatalog.Get(tier);
			if (c == null) return;
			int n = Math.Min(Math.Max(1, count),
				Math.Min(PlayerAccess.CountOf(c.Token), PlayerAccess.CountOf(c.CaseItem)));
			if (n <= 0)
			{
				PlayerAccess.Tooltip(PlayerAccess.Loc("caseBatchNoPairs"));
				return;
			}
			var lines = new List<string>();
			int done = 0;
			for (int i = 0; i < n; i++)
			{
				string err;
				if (!CaseOpeningService.TryBegin(tier, out err, false))
				{
					lines.Add(string.IsNullOrEmpty(err) ? "error" : err);
					break;
				}
				CaseOpeningService.ApplyPending();
				if (CaseOpeningService.State == OpenState.Rolling)
				{
					lines.Add(PlayerAccess.Loc("casePlaceFailed"));
					CaseOpeningService.Finish();
					break;
				}
				string text = CaseOpeningService.IsZombie
					? PlayerAccess.Loc("caseZombieJackpot")
					: (CaseOpeningService.Reward != null ? CaseOpeningService.Describe(CaseOpeningService.Reward) : "-");
				lines.Add(text);
				CaseOpeningService.Finish();
				done++;
			}
			string summary = string.Format(PlayerAccess.Loc("caseBatchDone"), done, string.Join("; ", lines.ToArray()));
			// Итог пачки показывается в окне (XUiC_CaseWindow + CaseUiData.BatchLines),
			// в чат/тултип он больше не уходит.
			Log.Out("[CasesMod][batch] тир " + tier + " x" + done + ": " + string.Join("; ", lines.ToArray()));
		}

		private static void LogTokenRefund(int tier, bool tokenPreConsumed, string reason)
		{
			try
			{
				var c = CaseCatalog.Get(tier);
				if (c == null) return;
				if (tokenPreConsumed && PlayerAccess.GiveOne(c.Token))
					Log.Out("[CasesMod][open] спин тира " + tier + " отклонён (" + reason + "): жетон возвращён (ванилла списала его кнопкой Use)");
				else if (tokenPreConsumed)
					Log.Out("[CasesMod][open] спин тира " + tier + " отклонён (" + reason + "): вернуть жетон не удалось");
				else
					Log.Out("[CasesMod][open] спин тира " + tier + " отклонён (" + reason + ")");
			}
			catch { }
		}

		public static bool IsOpen() { return Instance != null && Instance.open; }

		// Для нативного окна: фаза анимации и выбранный тир нужны снаружи.
		public static float AnimT { get { return Instance != null ? Instance.animT : 0f; } }
		public static int SelectedTier { get { return Instance != null ? Instance.selectedTier : 1; } }

		// Пропуск только визуальной части: награда уже зафиксирована,
		// серверные события выполнятся в обычном ApplyPending.
		public static void SkipAnimation()
		{
			if (Instance == null || !CaseConfig.AllowSkip) return;
			if (CaseOpeningService.State != OpenState.Rolling) return;
			Instance.animT = CaseConfig.AnimDuration;
		}

		// Окно глушит бой только пока идёт анимация рулетки.
		// Видна ли лента прямо сейчас: нативное окно или старый IMGUI-оверлей.
		private static bool ReelVisible()
		{
			if (CaseConfig.NativeUi) return CaseUiNative.IsOpenNow();
			return Instance != null && Instance.open;
		}

		public static bool BlocksCombat()
		{
			return Instance != null && Instance.open
				&& CaseOpeningService.State == OpenState.Rolling;
		}

		public static void CloseAll()
		{
			if (Instance == null) return;
			// Закрытие окна НЕ отменяет операцию: результат применится по таймеру
			// (Update) или при выгрузке мода (OnDestroy).
			Instance.open = false;
			CaseAudio.StopAll();
			// Возвращаем захват курсора игре: пока окно открыто, курсор наш.
			try { Cursor.visible = false; } catch { }
		}

		public void Update()
		{
			// Мира нет (главное меню, выгрузка): звук не должен тянуться за пределы мира.
			if (GameManager.Instance == null || GameManager.Instance.World == null)
			{
				CaseAudio.StopAll();
				return;
			}
			// Окно могли закрыть штатным Esc: сбрасываем Completed, чтобы состояние
			// не переехало в следующий спин.
			CaseUiNative.Tick();
			// 2.5: уборка пустых наградных контейнеров идёт всегда, даже когда
			// рулетка уже остановилась и ранний return ниже её не достигнет.
			LootRewardService.Tick();
			// Esc закрывает окно на любом экране, награда не теряется.
			if (open && Input.GetKeyDown(KeyCode.Escape))
				CloseSafe();
			// Таймер анимации идёт независимо от того, открыто ли окно:
			// награда не может потеряться из-за закрытия GUI.
			if (CaseOpeningService.State != OpenState.Rolling) return;
			animT += Time.deltaTime;
			// Щелчок на каждой новой ячейке под указателем, замедляется вместе с лентой.
			// Окно закрыли посреди прокрута: лента не видна, щелчки прекращаются.
			if (ReelVisible()) CaseAudio.FollowReel(CaseUiNative.ReelPos());
			if (animT >= CaseConfig.AnimDuration)
			{
				CaseAudio.PlayReelStop();
				CaseOpeningService.ApplyPending();
			}
		}

		public void OnDestroy()
		{
			CaseProgress.Save();
			CaseAudio.Dispose();
			LootRewardService.Clear();
			try { CaseOpeningService.ApplyPending(); }
			catch (Exception ex) { Log.Out("[CasesMod][ui] OnDestroy apply: " + ex.Message); }
			CaseAssets.DisposeOwn();
			Instance = null;
		}

		// --- вспомогательное ---
		private static float Scale() { return Mathf.Clamp((float)Screen.height / 900f, 0.75f, 1.35f); }

		private void Center()
		{
			windowRect.x = (Screen.width - windowRect.width) / 2f;
			windowRect.y = (Screen.height - windowRect.height) / 2f;
		}

		// Отчёт по геометрии окна без запуска игры.
		public static string GeometryReport(int sw, int sh)
		{
			float s = Mathf.Clamp((float)sh / 900f, 0.75f, 1.35f);
			float w = Mathf.Min(WinW * s, sw - 20f);
			float h = Mathf.Min(WinH * s, sh - 20f);
			float iw = w - PadX * 2f * s, ih = h - PadY * 2f * s;

			float fixedH = (TitleH + TabsH + ResH + LabelMarginPx * 2f) * s;
			float scrollH = Mathf.Max(80f * s, ih - fixedH);
			float stripW = (RouletteCells * RouletteCellW + StripPadPx * 2f) * s;
			float tabW = iw / 5f;

			bool okFixed = fixedH <= ih;
			bool okStrip = stripW <= iw;
			bool okScroll = scrollH >= 80f * s;
			return string.Format(
				"GUI {0}x{1}: scale={2:0.000} window={3:0}x{4:0} inner={5:0}x{6:0} | шапка {7:0}<={8:0} {9} | лента {10:0}<={11:0} {12} | вкладка {13:0} {14} | скролл {15:0} {16}",
				sw, sh, s, w, h, iw, ih,
				fixedH, ih, okFixed ? "OK" : "ПЕРЕПОЛНЕНИЕ",
				stripW, iw, okStrip ? "OK" : "ПЕРЕПОЛНЕНИЕ",
				tabW, tabW >= 90f * s ? "OK" : "ТЕСНО",
				scrollH, okScroll ? "OK" : "ПЕРЕПОЛНЕНИЕ");
		}

		private void BuildStyles()
		{
			if (stylesBuilt) return;
			stylesBuilt = true;
			CaseAssets.EnsureLoaded();
			float s = Scale();
			stTitle = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(27f * s), alignment = TextAnchor.MiddleCenter, fontStyle = FontStyle.Bold };
			stTitle.normal.textColor = new Color(0.98f, 0.96f, 0.90f);
			stSub = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(15f * s), alignment = TextAnchor.MiddleCenter };
			stSub.normal.textColor = new Color(0.88f, 0.90f, 0.94f);
			// Шапка экрана: крупнее прежней stSub и выровнена влево: название кейса
			// было самым мелким текстом в окне, хотя это главный ориентир.
			stHead = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(19f * s), alignment = TextAnchor.MiddleLeft, fontStyle = FontStyle.Bold };
			stHead.normal.textColor = Color.white;
			// Читаемость на тёмном фоне: текст с лёгкой светлой обводкой (имитируется
			// тенью) и полной непрозрачностью: раньше часть подписей терялась на фоне.
			stText = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(14f * s), alignment = TextAnchor.MiddleLeft, wordWrap = true };
			stText.normal.textColor = new Color(0.94f, 0.95f, 0.97f);
			stSmall = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(12f * s), alignment = TextAnchor.MiddleCenter, wordWrap = true };
			stSmall.normal.textColor = new Color(0.82f, 0.85f, 0.90f);
			stSmallLeft = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(12f * s), alignment = TextAnchor.MiddleLeft, wordWrap = true };
			stSmallLeft.normal.textColor = new Color(0.82f, 0.85f, 0.90f);
			// Проценты: моноширинный вид и выравнивание вправо: колонка цифр
			// перестаёт «плясать» и её можно сравнивать глазами.
			stPct = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(14f * s), alignment = TextAnchor.MiddleRight };
			stPct.normal.textColor = new Color(1f, 0.86f, 0.52f);
			// Название награды в строке пула: одна строка, обрезка по границам.
			stPoolName = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(14f * s), alignment = TextAnchor.MiddleLeft, wordWrap = false, clipping = TextClipping.Clip };
			stPoolName.normal.textColor = new Color(0.94f, 0.95f, 0.97f);
			// Название вкладки: одна строка с обрезкой.
			stTab = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(12f * s), alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip };
			stTab.normal.textColor = new Color(0.94f, 0.95f, 0.97f);
			stTab.margin = new RectOffset(0, 0, 0, 0);
			// Строка-подсказка: ровно одна строка.
			stHint = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(12f * s), alignment = TextAnchor.MiddleLeft, wordWrap = false, clipping = TextClipping.Clip };
			stHint.normal.textColor = new Color(0.72f, 0.76f, 0.82f);
			stHint.margin = new RectOffset(0, 0, 0, 0);
			// Подпись ячейки ленты: перенос по словам плюс жёсткое обрезание по границам
			// ячейки. Даже если реальные метрики шрифта Unity окажутся шире расчётных,
			// текст не вылезет за карточку: страховка на уровне движка, не только FitCellText.
			stCellName = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(12f * s), alignment = TextAnchor.UpperCenter, wordWrap = true, clipping = TextClipping.Clip };
			stCellName.normal.textColor = new Color(0.96f, 0.97f, 1f);
			stCellName.margin = new RectOffset(0, 0, 0, 0);
			cellTextCache.Clear();   // масштаб мог измениться: подгонка текста пересчитывается
			tabStyleCache.Clear();   // стили вкладок пересчитываются под новый масштаб
			stBig = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(21f * s), alignment = TextAnchor.MiddleCenter, fontStyle = FontStyle.Bold };
			stBig.normal.textColor = Color.white;
			stBtn = MakeButton(false, Mathf.RoundToInt(14f * s));
			stBtnAccent = MakeButton(true, Mathf.RoundToInt(15f * s));
			stBtnClose = MakeButton(true, Mathf.RoundToInt(15f * s));
			stRowCard = MakePanel(CaseAssets.CardSlot, CardBorderPx, PoolCardPadPx);
			stStrip = MakePanel(CaseAssets.StripFrame, StripBorderPx, StripPadPx);
			stWarn = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(12f * s), alignment = TextAnchor.MiddleLeft };
			stWarn.normal.textColor = new Color(1f, 0.52f, 0.48f);
			// margin сброшен: у метки нет собственных полей
			stWarn.margin = new RectOffset(0, 0, 0, 0);
			stSelected = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(11f * s), alignment = TextAnchor.MiddleLeft, fontStyle = FontStyle.Bold };
			stSelected.normal.textColor = new Color(1f, 0.80f, 0.32f);
			// «прозрачная» кнопка: ловит клик по картинке кейса, ничего не рисуя
			stInvisible = new GUIStyle();
			rowNormal = MakePanel(CaseAssets.Row("normal"), FrameBoxBorderPx, FrameBoxPadPx);
			rowLocked = MakePanel(CaseAssets.Row("locked"), FrameBoxBorderPx, FrameBoxPadPx);
		}

		// Панель в цвете редкости (содержимое кейса, экран выигрыша).
		private GUIStyle PanelStyle(int tier)
		{
			int i = Mathf.Clamp(tier - 1, 0, 4);
			if (panelStyles[i] == null)
				panelStyles[i] = MakePanel(CaseAssets.RarityPanel(tier), PanelBorderPx, PanelPadPx);
			return panelStyles[i];
		}

		// Фон строки кейса: недоступен -> locked, выбран -> панель редкости, иначе обычный.
		private GUIStyle RowStyle(int tier, bool selected, bool locked)
		{
			if (locked) return rowLocked;
			if (!selected) return rowNormal;
			int i = Mathf.Clamp(tier - 1, 0, 4);
			if (rowSelected[i] == null)
				rowSelected[i] = MakePanel(CaseAssets.RarityPanel(tier), FrameBoxBorderPx, FrameBoxPadPx);
			return rowSelected[i];
		}

		// Кнопка на собственной текстуре. Если PNG не загрузился: откат на штатный скин,
		// чтобы интерфейс остался работоспособным.
		private static GUIStyle MakeButton(bool accent, int fontSize)
		{
			var n = CaseAssets.Button("normal", accent);
			var hov = CaseAssets.Button("hover", accent);
			var act = CaseAssets.Button("active", accent);
			var st = n != null ? new GUIStyle() : new GUIStyle(GUI.skin.button);
			st.fontSize = fontSize;
			st.alignment = TextAnchor.MiddleCenter;
			st.fontStyle = FontStyle.Bold;
			st.border = new RectOffset(10, 10, 10, 10);
			st.padding = new RectOffset(10, 10, 5, 5);
			st.margin = new RectOffset(BtnMarginPx, BtnMarginPx, BtnMarginPx, BtnMarginPx);
			if (n != null) st.normal.background = n;
			st.hover.background = hov ?? n;
			st.active.background = act ?? n;
			st.normal.textColor = new Color(0.93f, 0.93f, 0.95f);
			st.hover.textColor = Color.white;
			st.active.textColor = new Color(1f, 0.96f, 0.86f);
			return st;
		}

		private static GUIStyle MakePanel(Texture2D bg, int border, int pad)
		{
			var st = new GUIStyle(GUI.skin.box);
			if (bg != null)
			{
				st.normal.background = bg;
				st.border = new RectOffset(border, border, border, border);
				st.padding = new RectOffset(pad, pad, pad, pad);
			}
			st.margin = new RectOffset(0, 0, 0, 0);
			return st;
		}

		private string TierName(int tier)
		{
			var c = CaseCatalog.Get(tier);
			return c == null ? ("T" + tier) : PlayerAccess.Loc("caseTier" + c.Id);
		}

		public void OnGUI()
		{
			// Нативное окно рисует всё само. IMGUI остаётся только фолбэком,
			// если XUi не открылся: две отрисовки давали две наложенные ленты.
			if (CaseConfig.NativeUi && CaseUiNative.IsOpenNow()) return;
			if (!open) return;
			// Окно могут открыть из тулбелта при захваченном курсоре: без этого
			// по окну нельзя кликнуть. Пока окно открыто, курсор наш.
			try
			{
				Cursor.visible = true;
				if (Cursor.lockState != CursorLockMode.None)
					Cursor.lockState = CursorLockMode.None;
			}
			catch { }
			BuildStyles();
			float s = Scale();
			windowRect.width = Mathf.Min(WinW * s, Screen.width - 20f);
			windowRect.height = Mathf.Min(WinH * s, Screen.height - 20f);
			windowRect.x = (Screen.width - windowRect.width) / 2f;
			windowRect.y = (Screen.height - windowRect.height) / 2f;
			innerH = windowRect.height - PadY * 2f * s;
			windowRect = GUI.ModalWindow(987650, windowRect, DrawWindow, "");
		}

		private void DrawWindow(int id)
		{
			float w = windowRect.width, h = windowRect.height, s = Scale();
			// казино-фон вместо растянутой рамки
			if (CaseAssets.Background != null) GUI.DrawTexture(new Rect(0f, 0f, w, h), CaseAssets.Background, ScaleMode.StretchToFill, true);
			GUILayout.BeginArea(new Rect(PadX * s, PadY * s, w - PadX * 2f * s, h - PadY * 2f * s));

			int cur = CaseOpeningService.State == OpenState.Idle ? selectedTier : CaseOpeningService.Tier;
			DrawTitleBar(cur, s);
			DrawTierTabs(s);
			DrawResLine(s);

			// Всё ниже шапки прокручивается вертикально: окно одинаковое на любом
			// разрешении, длинный пул и панель результата не выдавливают кнопки.
			// Шапка (заголовок + вкладки + ресурсы) всегда на виду.
			float fixedH = (TitleH + TabsH + ResH + LabelMarginPx * 2f) * s;
			float scrollH = Mathf.Max(80f * s, innerH - fixedH);
			contentScroll = GUILayout.BeginScrollView(contentScroll, false, true, GUILayout.Height(scrollH));
			DrawStrip(s);
			DrawControls(s);
			DrawResultPanel(s);
			DrawPoolGrid(s);
			GUILayout.EndScrollView();
			GUILayout.EndArea();
		}

		// Заголовок окна: жетон и название кейса цветом редкости.
		private void DrawTitleBar(int tier, float s)
		{
			GUILayout.BeginHorizontal(GUILayout.Height(TitleH * s));
			GUILayout.Space(40f * s);   // симметрия с кнопкой закрытия справа
			GUILayout.FlexibleSpace();
			DrawTex(CaseAssets.TokenImage(tier), 30f * s, 30f * s);
			GUILayout.Space(8f * s);
			GUI.color = CaseCatalog.TierColor(tier);
			GUILayout.Label(PlayerAccess.Loc("caseTitle"), stTitle, GUILayout.Width(320f * s));
			GUI.color = Color.white;
			GUILayout.FlexibleSpace();
			if (GUILayout.Button("X", stBtnClose, GUILayout.Width(38f * s), GUILayout.Height(30f * s))) CloseSafe();
			GUILayout.Space(2f * s);
			GUILayout.EndHorizontal();
		}

		// Закрытие окна, безопасное для награды.
		private void CloseSafe()
		{
			if (CaseOpeningService.State == OpenState.Completed) CaseOpeningService.Finish();
			CloseAll();
		}

		// ---------- вкладки тиров ----------
		private void DrawTierTabs(float s)
		{
			float tabW = (windowRect.width - PadX * 2f * s) / 5f;
			GUILayout.BeginHorizontal(GUILayout.Height(TabsH * s));
			for (int tier = 1; tier <= CaseCatalog.Count; tier++)
			{
				var c = CaseCatalog.Get(tier);
				if (c == null) continue;
				bool ready = PlayerAccess.CountOf(c.Token) > 0 && PlayerAccess.CountOf(c.CaseItem) > 0;
				bool sel = selectedTier == tier;
				GUILayout.BeginVertical(RowStyle(tier, sel, !ready), GUILayout.Width(tabW));
				float cell = 40f * s;
				Rect cellR = GUILayoutUtility.GetRect(cell, cell, GUILayout.Width(cell), GUILayout.Height(cell));
				if (GUI.Button(cellR, GUIContent.none, stInvisible)) selectedTier = tier;
				DrawCaseCellIn(cellR, tier, ready);
				GUI.color = sel ? CaseCatalog.TierColor(tier) : new Color(0.55f, 0.55f, 0.58f);
				string tabName = TierName(tier);
				GUILayout.Label(tabName, FitTabStyle(tabName, tabW, s));
				GUI.color = Color.white;
				GUILayout.EndVertical();
			}
			GUILayout.EndHorizontal();
		}

		// Полное название кейса должно помещаться во вкладку: уменьшаем шрифт от 12*s
		// до 8*s, пока CalcSize не уложится в доступную ширину. Кэш по названию+ширине
		// (OnGUI вызывается каждый кадр). Обрезка в stTab остаётся страховкой.
		private GUIStyle FitTabStyle(string text, float tabW, float s)
		{
			string key = text + "|" + Mathf.RoundToInt(tabW) + "|" + Mathf.RoundToInt(s * 100f);
			GUIStyle cached;
			if (tabStyleCache.TryGetValue(key, out cached)) return cached;

			int size = Mathf.RoundToInt(12f * s);
			int minSize = Mathf.Max(7, Mathf.RoundToInt(8f * s));
			var style = new GUIStyle(stTab) { fontSize = size };
			var content = new GUIContent(text);
			float avail = tabW - 8f * s;
			while (size > minSize && style.CalcSize(content).x > avail)
			{
				size--;
				style.fontSize = size;
			}
			tabStyleCache[key] = style;
			return style;
		}

		// ---------- строка ресурсов (шапка, ровно одна строка) ----------
		// Жетон и кейс выбранного тира, цена прокрута, качество выдачи, шанс зомби.
		// Обрезка по границам (stHint), высота фиксирована ResH.
		private void DrawResLine(float s)
		{
			var c = CaseCatalog.Get(selectedTier);
			if (c == null) return;
			GUILayout.BeginHorizontal(GUILayout.Height(ResH * s));
			DrawTex(CaseAssets.TokenImage(c.Tier), 22f * s, 22f * s);
			GUILayout.Space(4f * s);
			GUILayout.Label(PlayerAccess.Loc("caseTokens") + ": " + PlayerAccess.CountOf(c.Token), stText, GUILayout.Width(130f * s));
			DrawTex(CaseAssets.CaseImage(c.Tier), 22f * s, 22f * s);
			GUILayout.Space(4f * s);
			GUILayout.Label(PlayerAccess.Loc("caseCases") + ": " + PlayerAccess.CountOf(c.CaseItem)
				+ "   |   " + PlayerAccess.Loc("caseCost") + ": 1+1"
				+ "   |   " + PlayerAccess.Loc("caseQuality") + ": " + c.QualityMin + "-" + c.QualityMax
				+ "   |   " + PlayerAccess.Loc("caseZombieRow") + ": " + c.ZombieChance + "%",
				stHint);
			GUILayout.EndHorizontal();
		}

		// ---------- сетка содержимого ----------
		private void DrawPoolGrid(float s)
		{
			var c = CaseCatalog.Get(selectedTier);
			if (c == null) return;

			var scanned = ModItemScanner.ForCase(c.Tier);
			int scanN = scanned != null ? scanned.Count : 0;
			GUILayout.Label(PlayerAccess.Loc("caseContentsHint") + " " + ModItemScanner.ShortSummary
				+ " [" + c.Rewards.Count + "+" + scanN + "]",
				stHint, GUILayout.Height(HintH * s));

			int total = RewardPool.EffectiveTotal(c);
			var pool = RewardPool.EffectivePool(c);
			int n = pool.Count + 1;   // +1 зомби-строка
			int cols = (n + 1) / 2;
			float cellW = GridCellW * s;
			float gridH = (PoolRowH * 2f + GridGap) * s;
			poolScroll = GUILayout.BeginScrollView(poolScroll, true, false, GUILayout.Height(gridH));
			GUILayout.BeginHorizontal();
			for (int col = 0; col < cols; col++)
			{
				GUILayout.BeginVertical(GUILayout.Width(cellW));
				DrawGridCell(col * 2, pool, c, total, cellW, s);
				GUILayout.Space(GridGap * s);
				DrawGridCell(col * 2 + 1, pool, c, total, cellW, s);
				GUILayout.EndVertical();
				GUILayout.Space(GridGap * s);
			}
			GUILayout.EndHorizontal();
			GUILayout.EndScrollView();
		}

		// Одна ячейка сетки: индекс 0: зомби-джекпот, дальше записи пула.
		private void DrawGridCell(int idx, System.Collections.Generic.List<RewardDef> pool, CaseDef c, int total, float cellW, float s)
		{
			RewardDef r = idx == 0 ? null : (idx - 1 < pool.Count ? pool[idx - 1] : null);
			if (idx > 0 && r == null) { GUILayout.Space(PoolRowH * s); return; }   // пустая клетка
			string kind, label, itemName = null;
			float p;
			if (r == null)
			{
				kind = "zombie";
				label = PlayerAccess.Loc("caseZombieRow");
				p = RewardPool.ZombieProbability(c);
			}
			else
			{
				kind = IconKind(r);
				itemName = r.Kind == "item" ? r.Name : null;
				label = r.Kind == "item" ? PlayerAccess.ItemName(r.Name)
					: (r.Kind == "buff" ? PlayerAccess.BuffName(r.Name)
					: (r.Kind == "horde" ? PlayerAccess.Loc("caseHordeRow") : PlayerAccess.Loc("casePoints") + ": +" + r.Count));
				p = total > 0 ? (1f - RewardPool.ZombieProbability(c)) * r.Weight / total : 0f;
			}
			bool boosted = r != null && r.Kind == "item" && MagnitudeStatsService.Supported(r.Name);
			GUILayout.BeginVertical(stRowCard);
			GUILayout.BeginHorizontal(GUILayout.Height(PoolRowH * s));
			DrawIcon(kind, itemName, 28f * s);
			GUILayout.Space(4f * s);
			GUILayout.Label(label, stPoolName, GUILayout.Width(cellW - (boosted ? 190f : 126f) * s));
			if (boosted)
			{
				GUI.color = new Color(1f, 0.74f, 0.30f);
				GUILayout.Label("(Q" + c.QualityMin + "-" + c.QualityMax + ")", stPoolName, GUILayout.Width(64f * s));
				GUI.color = Color.white;
			}
			GUILayout.FlexibleSpace();
			GUILayout.Label((p * 100f).ToString("0.0") + "%", stPct, GUILayout.Width(60f * s));
			GUILayout.EndHorizontal();
			GUILayout.EndVertical();
		}

		// Категория для иконки: очки навыков и баффы имеют собственную иконку,
		// а не общую «special»: иначе icon_sp/icon_buff никогда не отрисуются.
		private static string IconKind(RewardDef r)
		{
			if (r == null) return null;
			if (r.Kind == "skillpoints") return "sp";
			if (r.Kind == "buff") return "buff";
			if (r.Kind == "horde") return "horde";
			return r.Category;
		}

		// ---------- лента ----------
		private void DrawStrip(float s)
		{
			bool rolling = CaseOpeningService.State == OpenState.Rolling;
			bool done = CaseOpeningService.State == OpenState.Completed;
			int shownTier = (rolling || done) ? CaseOpeningService.Tier : selectedTier;
			var c = CaseCatalog.Get(shownTier);
			if (c == null) return;

			// Источник ячеек: во время и после спина: лента сервиса (победитель
			// строго на StopIndex), в покое: превью из начала пула.
			var cellDefs = new System.Collections.Generic.List<RewardDef>();
			var cellKinds = new System.Collections.Generic.List<string>();
			var cellItems = new System.Collections.Generic.List<string>();
			int stop;
			if ((rolling || done) && CaseOpeningService.Strip.Count > 0)
			{
				stop = CaseOpeningService.StopIndex;
				for (int i = 0; i < CaseOpeningService.Strip.Count; i++)
				{
					cellDefs.Add(CaseOpeningService.Strip[i]);
					cellKinds.Add(CaseOpeningService.StripKinds[i]);
					cellItems.Add(CaseOpeningService.StripItems[i]);
				}
			}
			else
			{
				var pool = RewardPool.EffectivePool(c);
				int n = Mathf.Min(RouletteCells, pool.Count);
				for (int i = 0; i < n; i++)
				{
					var d = pool[i];
					cellDefs.Add(d);
					cellKinds.Add(IconKind(d));
					cellItems.Add(d != null && d.Kind == "item" ? d.Name : null);
				}
				stop = n / 2;
			}
			int cells = cellDefs.Count;
			if (cells == 0) return;

			// --- строка состояния над лентой
			GUILayout.BeginHorizontal(GUILayout.Height(RouletteHeadH * s));
			GUI.color = CaseCatalog.TierColor(c.Tier);
			GUILayout.Label(TierName(c.Tier), stHead, GUILayout.Width(260f * s));
			GUI.color = Color.white;
			// «ВЫБРАН» живёт здесь, а не на вкладке: в строке состояния есть место,
			// а длинное название кейса во вкладке больше не обрезается.
			GUILayout.Label("» " + PlayerAccess.Loc("caseSelected"), stSelected, GUILayout.Width(90f * s));
			GUILayout.FlexibleSpace();
			DrawTex(CaseAssets.TokenImage(c.Tier), 20f * s, 20f * s);
			GUILayout.Space(4f * s);
			GUILayout.Label(PlayerAccess.Loc("caseTokens") + ": " + PlayerAccess.CountOf(c.Token), stText, GUILayout.Width(150f * s));
			GUILayout.Space(6f * s);
			GUILayout.Label(PlayerAccess.Loc("caseCases") + ": " + PlayerAccess.CountOf(c.CaseItem), stText, GUILayout.Width(150f * s));
			GUILayout.EndHorizontal();

			float pos;
			if (rolling)
			{
				// Разгон в первые SpinAccelFrac времени, затем торможение.
				// E1 = 3*T1/(2+T1) подобран так, чтобы скорость на стыке не рвалась.
				float k = Mathf.Clamp01(animT / Mathf.Max(0.1f, CaseConfig.AnimDuration));
				if (k < SpinAccelFrac)
				{
					float a = k / SpinAccelFrac;
					pos = SpinAccelEnd * a * a * CaseOpeningService.StopIndex;
				}
				else
				{
					float d = (k - SpinAccelFrac) / (1f - SpinAccelFrac);
					float e = SpinAccelEnd + (1f - SpinAccelEnd) * (1f - (1f - d) * (1f - d) * (1f - d));
					pos = e * CaseOpeningService.StopIndex;
				}
			}
			else pos = stop;

			int center = Mathf.Clamp(Mathf.RoundToInt(pos), 0, Mathf.Max(0, cells - 1));
			float cellW = RouletteCellW * s, cellH = RouletteCellH * s;
			float stripW = (RouletteCells * RouletteCellW + StripPadPx * 2f) * s;
			// Страховка на нестандартные пропорции экрана.
			float innerW = windowRect.width - PadX * 2f * s;
			if (stripW > innerW && stripW > 0f)
			{
				float k = innerW / stripW;
				cellW *= k;
				cellH *= k;
				stripW = innerW;
			}
			float stripOuterH = cellH + StripPadPx * 2f * s;

			// --- указатель над лентой
			GUILayout.BeginHorizontal(GUILayout.Height(RouletteMarkH * s));
			GUILayout.FlexibleSpace();
			Rect pr = GUILayoutUtility.GetRect(52f * s, RouletteMarkH * s, GUILayout.Width(52f * s), GUILayout.Height(RouletteMarkH * s));
			GUILayout.FlexibleSpace();
			GUILayout.EndHorizontal();

		// Якорь под аурой: занимает 1 пиксель раскладки, x и ширина совпадают с
		// рамкой ленты (обе центрируются одинаковым FlexibleSpace).
		GUILayout.BeginHorizontal();
		GUILayout.FlexibleSpace();
		Rect anchor = GUILayoutUtility.GetRect(stripW, 1f, GUILayout.Width(stripW), GUILayout.Height(1f));
		GUILayout.FlexibleSpace();
		GUILayout.EndHorizontal();

		// Статичная аура за лентой: только пока крутится. Рисуется ДО рамки и
		// чуть больше неё (края видны, середину закрывает рамка), фиксированная
		// альфа 0.30. Никакой пульсации: движение есть только у самой ленты.
		if (rolling && CaseAssets.StripGlow != null)
		{
			Color old = GUI.color;
			GUI.color = new Color(1f, 1f, 1f, 0.30f);
			GUI.DrawTexture(new Rect(anchor.x - 30f * s, anchor.y - 30f * s, stripW + 60f * s, stripOuterH + 60f * s),
				CaseAssets.StripGlow, ScaleMode.StretchToFill, true);
			GUI.color = old;
		}

			// --- лента
			Rect markR = new Rect();
			GUILayout.BeginHorizontal();
			GUILayout.FlexibleSpace();
			GUILayout.BeginVertical(stStrip);
			GUILayout.BeginHorizontal();
			for (int i = center - RouletteHalf; i <= center + RouletteHalf; i++)
			{
				bool valid = i >= 0 && i < cells;
				string kind = valid ? cellKinds[i] : null;
				string item = valid ? cellItems[i] : null;
				var def = valid ? cellDefs[i] : null;
				if (def != null) kind = IconKind(def);

				Color col = CaseCatalog.TierColor(c.Tier);
				if (kind == "zombie") col = new Color(0.92f, 0.20f, 0.18f);
				if (kind == "horde") col = new Color(0.95f, 0.42f, 0.10f);
				bool winner = valid && i == center && done;

				// Края ленты гаснут статично: 7 крупных ячеек читаются, а «уходящая за
				// границы» лента видна по затемнению к краям. Раньше все ячейки
				// были одной яркости и лента выглядела плоским списком.
				int dist = Mathf.Abs(i - center);
				float fade = dist == 0 ? 1f : (dist == 1 ? 0.84f : (dist == 2 ? 0.58f : 0.34f));

				Rect cellR = GUILayoutUtility.GetRect(cellW, cellH, GUILayout.Width(cellW), GUILayout.Height(cellH));
				if (i == center) markR = cellR;

				Color old = GUI.color;
				GUI.color = new Color(1f, 1f, 1f, fade);
				if (CaseAssets.CardSlot != null) GUI.DrawTexture(cellR, CaseAssets.CardSlot, ScaleMode.StretchToFill, true);

				if (winner && CaseAssets.WinHighlight != null)
					GUI.DrawTexture(new Rect(cellR.x + 2f * s, cellR.y + 2f * s, cellR.width - 4f * s, cellR.height - 4f * s),
						CaseAssets.WinHighlight, ScaleMode.ScaleToFit, true);

				// полоса редкости сверху карточки
				GUI.color = new Color(col.r, col.g, col.b, fade);
				GUI.DrawTexture(new Rect(cellR.x + 6f * s, cellR.y + 4f * s, cellR.width - 12f * s, 4f * s),
					Texture2D.whiteTexture, ScaleMode.StretchToFill, true);
				// тёмная подложка под подпись: текст читается на любой иконке
				GUI.color = new Color(0f, 0f, 0f, 0.5f * fade);
				GUI.DrawTexture(new Rect(cellR.x + 4f * s, cellR.yMax - 32f * s, cellR.width - 8f * s, 28f * s),
					Texture2D.whiteTexture, ScaleMode.StretchToFill, true);
				GUI.color = old;

				if (winner)
				{
					var fr = CaseAssets.RarityFrame(CaseOpeningService.Tier);
					if (fr != null) GUI.DrawTexture(cellR, fr, ScaleMode.StretchToFill, true);
				}

				DrawIconIn(new Rect(cellR.x + 12f * s, cellR.y + 10f * s, cellR.width - 24f * s, 46f * s), kind, item);
				string name = !valid ? "" : (kind == "zombie" ? PlayerAccess.Loc("caseZombieRow") :
					(def == null ? "" : (def.Kind == "item" ? PlayerAccess.ItemName(def.Name) :
					(def.Kind == "buff" ? PlayerAccess.BuffName(def.Name) :
					(def.Kind == "horde" ? PlayerAccess.Loc("caseHordeRow") : "+" + def.Count + " SP")))));
				if (def != null && def.Kind == "item" && def.Count > 1) name += " x" + def.Count;
				float nameW = cellR.width - 8f * s;
				Color oldContent = GUI.contentColor;
				GUI.contentColor = new Color(1f, 1f, 1f, fade);
				GUI.Label(new Rect(cellR.x + 4f * s, cellR.yMax - 30f * s, nameW, 26f * s),
					FitCellText(name, nameW, stCellName), stCellName);
				GUI.contentColor = oldContent;
			}
			GUILayout.EndHorizontal();
			GUILayout.EndVertical();
			GUILayout.FlexibleSpace();
			GUILayout.EndHorizontal();

		// --- маркер поверх ленты: статичная тонкая золотая линия по фактическому
		// прямоугольнику центральной ячейки (он запомнен в цикле), поэтому не зависит
		// от того, как GUILayout разложил группы. Никакого неонового контура.
		if (markR.width > 0f)
		{
			Color old = GUI.color;
			float cx = markR.x + markR.width * 0.5f;
			GUI.color = new Color(1f, 0.82f, 0.32f, 0.9f);
			GUI.DrawTexture(new Rect(cx - 1.5f * s, markR.y - 5f * s, 3f * s, markR.height + 10f * s),
				Texture2D.whiteTexture, ScaleMode.StretchToFill, true);
			GUI.color = old;
		}

			// --- указатель поверх всего (остриём вниз, ровно над маркером)
			if (CaseAssets.Pointer != null)
				GUI.DrawTexture(new Rect(pr.x + pr.width * 0.5f - 26f * s, pr.y, 52f * s, RouletteMarkH * s),
					CaseAssets.Pointer, ScaleMode.ScaleToFit, true);
			else
				GUI.Label(new Rect(pr.x, pr.y, pr.width, pr.height), "V", stSub);
		}

		// ---------- кнопки и статус ----------
		private void DrawControls(float s)
		{
			var c = CaseCatalog.Get(selectedTier);
			bool rolling = CaseOpeningService.State == OpenState.Rolling;
			bool done = CaseOpeningService.State == OpenState.Completed;
			// Статус: ровно одна строка: при вращении идёт процесс, после спина
			// награда уже выдана, в покое: откуда берутся жетоны и кейсы.
			string status = rolling ? PlayerAccess.Loc("caseRolling")
				: (done ? PlayerAccess.Loc("caseCollected") : PlayerAccess.Loc("caseHowToGet"));
			GUILayout.Label(status, stHint, GUILayout.Height(HintH * s));

			GUILayout.BeginHorizontal(GUILayout.Height(FootBtnH * s + BtnMarginPx * 2f * s));
			bool ready = c != null && PlayerAccess.CountOf(c.Token) > 0 && PlayerAccess.CountOf(c.CaseItem) > 0;
			// Причина недоступности прямо в кнопке: отдельной метки нет, высота
			// панели не прыгает. TryBegin идемпотентно начинает и после выигрыша,
			// поэтому кнопка одна на все состояния (кроме самого вращения).
			string why = "";
			if (c != null && !ready)
				why = " (" + PlayerAccess.Loc(PlayerAccess.CountOf(c.Token) <= 0 ? "caseNeedTokenShort" : "caseNeedCaseShort") + ")";
			GUI.enabled = ready && !CaseOpeningService.IsBusy;
			if (GUILayout.Button(PlayerAccess.Loc("caseOpen") + why, stBtnAccent, GUILayout.Height(FootBtnH * s), GUILayout.Width(280f * s)))
				RequestSpin(selectedTier);
			GUI.enabled = true;
			GUILayout.FlexibleSpace();
			if (GUILayout.Button(PlayerAccess.Loc("caseClose"), stBtn, GUILayout.Height(FootBtnH * s), GUILayout.Width(160f * s)))
				CloseSafe();
			GUILayout.EndHorizontal();
		}

		// ---------- панель результата ----------
		private void DrawResultPanel(float s)
		{
			bool done = CaseOpeningService.State == OpenState.Completed;
			var c = CaseCatalog.Get(done ? CaseOpeningService.Tier : selectedTier);
			if (c == null) return;

			bool zombie = done && CaseOpeningService.IsZombie;
			var r = done ? CaseOpeningService.Reward : null;
			bool horde = !zombie && r != null && r.Kind == "horde";
			string kind = !done ? "missing" : (zombie ? "zombie" : CaseOpeningService.KindOf(r));
			string itemName = (!zombie && r != null && r.Kind == "item") ? r.Name : null;

			GUILayout.BeginVertical(PanelStyle(c.Tier));
			GUILayout.BeginHorizontal();
			GUILayout.FlexibleSpace();
			DrawWonItem(done ? CaseOpeningService.Tier : c.Tier, kind, itemName, ResultCell * s);
			GUILayout.Space(16f * s);

			GUILayout.BeginVertical(GUILayout.Width(420f * s));
			if (!done)
			{
				GUILayout.Label(PlayerAccess.Loc("caseHowToGet"), stText);
			}
			else if (zombie)
			{
				GUI.color = new Color(0.9f, 0.2f, 0.2f);
				GUILayout.Label(PlayerAccess.Loc("caseZombieJackpot"), stBig);
				GUI.color = Color.white;
				GUILayout.Label(PlayerAccess.Loc("caseZombieSpawned") + ": " + Mathf.Max(0, CaseOpeningService.ZombieSpawned), stText);
				GUILayout.Label(PlayerAccess.Loc("caseZombieHint"), stSmallLeft);
			}
			else if (r != null)
			{
				if (!horde)
				{
					GUI.color = CaseCatalog.TierColor(c.Tier);
					GUILayout.Label(PlayerAccess.Loc("caseSpinWin"), stBig);
					GUI.color = Color.white;
				}
				else
				{
					GUI.color = new Color(0.95f, 0.45f, 0.10f);
					GUILayout.Label(PlayerAccess.Loc("caseHorde"), stBig);
					GUI.color = Color.white;
				}
				string name = r.Kind == "item" ? PlayerAccess.ItemName(r.Name)
					: (r.Kind == "buff" ? PlayerAccess.BuffName(r.Name)
					: (r.Kind == "horde" ? PlayerAccess.Loc("caseHordeRow") : PlayerAccess.Loc("casePoints") + ": +" + r.Count));
				GUILayout.Label(name, stText);
				GUILayout.Label(PlayerAccess.Loc("caseTier") + ": " + TierName(c.Tier) + "   |   " + PlayerAccess.Loc("caseRarity") + ": " + c.Id, stText);
				if (r.Kind == "item")
				{
					// Показываем ФАКТИЧЕСКОЕ качество выданного экземпляра, а не диапазон кейса.
					int q = CaseOpeningService.DeliveredQuality;
					string line = q > 0
						? PlayerAccess.Loc("caseQuality") + ": Q" + q + "   |   " + PlayerAccess.Loc("caseCount") + ": " + r.Count
						: PlayerAccess.Loc("caseCount") + ": " + r.Count;
					GUILayout.Label(line, stText);
				}
				if (CaseOpeningService.BoostLines != null && CaseOpeningService.BoostLines.Length > 0)
				{
					GUILayout.BeginHorizontal();
					DrawTex(CaseAssets.MagStar, 16f * s, 16f * s);
					GUI.color = new Color(1f, 0.6f, 0.1f);
					GUILayout.Label(PlayerAccess.Loc("caseBoosted"), stText, GUILayout.Width(200f * s));
					GUI.color = Color.white;
					GUILayout.EndHorizontal();
					foreach (var bl in CaseOpeningService.BoostLines) GUILayout.Label("   " + bl, stSmallLeft);
				}
				else if (r.Kind == "item")
					GUILayout.Label(PlayerAccess.Loc("caseBoosted") + ": " + PlayerAccess.Loc("caseNoBoost"), stSmallLeft);
				foreach (var line in CaseOpeningService.ResultLines) GUILayout.Label(line, stText);
			}
			GUILayout.EndVertical();
			GUILayout.FlexibleSpace();
			GUILayout.EndHorizontal();
			GUILayout.EndVertical();
		}

		// ---------- примитивы отрисовки ----------

		// Подгонка подписи под ширину ячейки.
		private string FitCellText(string text, float maxW, GUIStyle st)
		{
			if (string.IsNullOrEmpty(text)) return "";
			string cached;
			if (cellTextCache.TryGetValue(text, out cached)) return cached;

			string done = "", line = "";
			string[] words = text.Split(' ');
			for (int i = 0; i < words.Length; i++)
			{
				string w = words[i];
				if (w.Length == 0) continue;
				string probe = line.Length == 0 ? w : line + " " + w;
				if (st.CalcSize(new GUIContent(probe)).x <= maxW) { line = probe; continue; }
				if (line.Length > 0) { done = done.Length == 0 ? line : done + "\n" + line; line = ""; }
				if (st.CalcSize(new GUIContent(w)).x <= maxW) { line = w; continue; }
				string cut = "…";
				for (int n = w.Length - 1; n > 0; n--)
				{
					string t = w.Substring(0, n).TrimEnd() + "…";
					if (st.CalcSize(new GUIContent(t)).x <= maxW) { cut = t; break; }
				}
				done = done.Length == 0 ? cut : done + "\n" + cut;
			}
			if (line.Length > 0) done = done.Length == 0 ? line : done + "\n" + line;
			if (cellTextCache.Count > 512) cellTextCache.Clear();
			cellTextCache[text] = done;
			return done;
		}

		// Текстура фиксированного размера внутри GUILayout-потока.
		private static Rect DrawTex(Texture t, float w, float h)
		{
			return DrawTex(t, w, h, Color.white);
		}

	// С тонированием: недоступные элементы приглушаются, а не исчезают.
	private static Rect DrawTex(Texture t, float w, float h, Color tint)
		{
			Rect r = GUILayoutUtility.GetRect(w, h, GUILayout.Width(w), GUILayout.Height(h));
			if (t != null)
			{
				Color old = GUI.color;
				GUI.color = tint;
				GUI.DrawTexture(r, t, ScaleMode.ScaleToFit, true);
				GUI.color = old;
			}
			return r;
		}

		// Ячейка кейса: рамка редкости + картинка кейса внутри.
		private void DrawCaseCellIn(Rect r, int tier, bool ready)
		{
			Color old = GUI.color;
			GUI.color = ready ? Color.white : new Color(0.55f, 0.55f, 0.58f, 0.85f);
			var fr = CaseAssets.RarityFrame(tier);
			if (fr != null) GUI.DrawTexture(r, fr, ScaleMode.StretchToFill, true);
			var ci = CaseAssets.CaseImage(tier);
			float inset = r.width * 0.10f;
			if (ci != null)
				GUI.DrawTexture(new Rect(r.x + inset, r.y + inset, r.width - inset * 2f, r.height - inset * 2f), ci, ScaleMode.ScaleToFit, true);
			GUI.color = old;
		}

		// Выигранный предмет: подсветка + рамка редкости + иконка.
		private void DrawWonItem(int tier, string kind, string itemName, float size)
		{
			GUILayout.BeginVertical(GUILayout.Width(size));
			Rect r = GUILayoutUtility.GetRect(size, size, GUILayout.Width(size), GUILayout.Height(size));
			if (CaseAssets.WinHighlight != null) GUI.DrawTexture(r, CaseAssets.WinHighlight, ScaleMode.ScaleToFit, true);
			var fr = CaseAssets.RarityFrame(tier);
			if (fr != null) GUI.DrawTexture(r, fr, ScaleMode.StretchToFill, true);
			float inset = size * 0.14f;
			DrawIconIn(new Rect(r.x + inset, r.y + inset, r.width - inset * 2f, r.height - inset * 2f), kind, itemName);
			GUILayout.EndVertical();
		}

		// Иконка в заданном прямоугольнике: реальная иконка предмета -> иконка категории -> «?».
		private void DrawIconIn(Rect r, string kind, string itemName)
		{
			Texture tex; Rect uv;
			if (!string.IsNullOrEmpty(itemName) && CaseAssets.TryGetItemIcon(itemName, out tex, out uv))
			{
				GUI.DrawTextureWithTexCoords(r, tex, uv, true);
				return;
			}
			var kt = CaseAssets.KindIcon(kind);
			if (kt != null) GUI.DrawTexture(r, kt, ScaleMode.ScaleToFit, true);
			else GUI.Box(r, "?");
		}

		// Иконка в GUILayout-потоке.
		private void DrawIcon(string kind, string itemName, float size)
		{
			Rect ir = GUILayoutUtility.GetRect(size, size, GUILayout.Width(size), GUILayout.Height(size));
			DrawIconIn(ir, kind, itemName);
		}
	}
}
