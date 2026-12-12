using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace CasesMod
{
	// Мост между игрой и нативным окном: открытие, закрытие, контроль «окно закрыли сами».
	// Отдельный статический класс, потому что CaseOverlay живёт на своём GameObject,
	// а окно создаёт движок XUi.
	public static class CaseUiNative
	{
		public const string Group = "caseOpening";   // имя window_group из Config/XUi_InGame/xui.xml
		public static int Tier = 1;                  // тир, который сейчас показывает окно
		private static bool wasOpen;

		public static bool IsOpenNow()
		{
			try
			{
				var wm = WindowManager();
				return wm != null && wm.IsWindowOpen(Group);
			}
			catch { return false; }
		}

		private static GUIWindowManager WindowManager()
		{
			try
			{
				var ui = LocalPlayerUI.GetUIForPrimaryPlayer();
				return ui != null ? ui.windowManager : null;
			}
			catch { return null; }
		}

		// Открыть окно для тира. Возвращает false, если окно недоступно:
		// тогда CaseOverlay откатывается на прежний IMGUI-оверлей.
		public static bool Open(int tier)
		{
			Tier = Mathf.Clamp(tier, 1, Mathf.Max(1, CaseCatalog.Count));
			if (IsOpenNow())
			{
				wasOpen = true;
				var existing = XUiC_CaseWindow.Instance;
				if (existing != null) existing.Invalidate();
				return true;
			}
			try
			{
				var wm = WindowManager();
				if (wm == null)
				{
					Log.Out("[CasesMod][ui] нет LocalPlayerUI: нативное окно недоступно");
					return false;
				}
			wm.Open(Group, true, false);
			bool ok = wm.IsWindowOpen(Group);
			// Если класс контроллера не нашёлся, игра строит окно с базовым XUiController:
			// оно пустое и не живое. Лучше закрыть и откатиться на IMGUI.
			if (ok && XUiC_CaseWindow.Instance == null)
			{
				Log.Out("[CasesMod][ui] окно открылось, но контроллер XUiC_CaseWindow не создан: откат на IMGUI");
				wm.Close(Group);
				return false;
			}
			Log.Out("[CasesMod][ui] нативное окно " + Group + ": " + (ok ? "открыто" : "не открылось") + ", тир " + Tier);
			if (ok)
			{
				wasOpen = true;
				// Тир мог смениться, пока окно было закрыто: пересчитать сразу,
				// иначе первый кадр показывает заголовок старого кейса.
				var win = XUiC_CaseWindow.Instance;
				if (win != null) win.ResetToRoulette();
			}
			return ok;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][ui] Open: " + ex.Message);
				return false;
			}
		}

		public static void Close()
		{
			CaseAudio.StopAll();
			try
			{
				var wm = WindowManager();
				if (wm != null && wm.IsWindowOpen(Group)) wm.Close(Group);
			}
			catch (Exception ex) { Log.Out("[CasesMod][ui] Close: " + ex.Message); }
		}

		// Позиция ленты в ячейках: нужна звуку, чтобы щелчок совпал со сменой ячейки.
		public static float ReelPos()
		{
			return XUiC_CaseWindow.ReelPos();
		}

		// Вызывается из CaseOverlay.Update каждый кадр: если игрок закрыл окно сам
		// (Esc, крестик), состояние Completed надо сбросить, иначе оно переедет
		// в следующее открытие. Анимацию здесь не дублируем: её ведёт Update окна,
		// а Tick подстраховывает только те кадры, где движок её не позвал.
		public static void Tick()
		{
			if (XUiC_CaseWindow.LastAnimatedFrame != Time.frameCount) XUiC_CaseWindow.Tick();
			if (!wasOpen) return;
			if (IsOpenNow()) return;
			wasOpen = false;
			if (CaseOpeningService.State == OpenState.Completed) CaseOpeningService.Finish();
			Log.Out("[CasesMod][ui] нативное окно закрыто");
		}
	}

	// Нативное окно рулетки. Состояние берёт из CaseOpeningService, ничего не решает
	// само: списание, результат и выдача остаются в сервисе (см. инварианты аудита).
	public class XUiC_CaseWindow : XUiController
	{
		private const int Cells = 16;              // ячеек ленты в окне
		private const float CellStep = 180f;       // шаг ячейки: 172 ширина + 8 зазор
		private const float CellHalf = 86f;
		private const float CenterX = 960f;        // центр экрана = указатель
		private const int CellsLeft = 8;           // сколько ячеек слева от центральной
		private const float StripTop = 574f;       // верх контейнера ленты
		private const float AccelFrac = 0.3f;      // как в IMGUI-версии
		private const float AccelEnd = 0.39130435f;

		// Цвет верхней линии плашки результата: нейтральный стальной, без фиолетового.
		private static readonly string[] TierColor =
		{
			"190,202,220,200", "190,202,220,200", "190,202,220,200", "190,202,220,200", "190,202,220,200"
		};

		private readonly Dictionary<string, string> binds = new Dictionary<string, string>();
		public static XUiC_CaseWindow Instance;

		private XUiController stripCtrl;
		private bool cellsWired;
		private int baseIndex = int.MinValue;
		private bool wired;
		private bool building;
		private bool alphaLogged;
		private int lastTier = -1;
		private string lastStateKey = "";
		private bool lastPairOk;
		// Разделы окна: 0 рулетка, 1 контракты, 2 обмен, 3 коллекция, 4 история, 5 звук.
		private int page;
		private int exMode;
		private int exTier = 1;
		private int exAmount = 1;
		private int colTier = 1;
		private float refreshTimer;
		private static readonly string[] PageNames =
		{
			"", "pageContracts", "pageExchange", "pageCollection", "pageHistory", "pageSound"
		};
		private int contractSel;
		private readonly float[] cardFill = new float[5];
		private readonly float[] statFill = new float[5];
		private float detailFill;
		private bool claimVisible;
		private bool batchOpen;
		private float batchReveal = -1f;
		private int batchSeen = -1;
		private string batchNotice = "";
		private static int lastAnimatedFrame = -1;
		public static int LastAnimatedFrame { get { return lastAnimatedFrame; } }
		private int fitW = -1, fitH = -1;

		// ---------- жизненный цикл ----------

		// Конструктор зовёт движок (Activator.CreateInstance) до разбора детей,
		// поэтому здесь только регистрация себя: Init в этой сборке для окон
		// не вызывается, и без этой строки CaseUiNative считал бы окно мёртвым.
		public XUiC_CaseWindow()
		{
			Instance = this;
		}

		public override void Init()
		{
			base.Init();
			Instance = this;
			EnsureWired();
		}

		public static void Tick()
		{
			var inst = Instance;
			if (inst == null) return;
			try { inst.Animate(); }
			catch (Exception ex)
			{
				// Объект мог быть уничтожен при выходе в меню: не держим мёртвую ссылку.
				Instance = null;
				Log.Out("[CasesMod][ui] окно потеряно: " + ex.GetType().Name + " " + ex.Message);
			}
		}

		public override void Cleanup()
		{
			if (Instance == this) Instance = null;
			base.Cleanup();
		}
		private void EnsureWired()
		{
			if (wired) return;
			try
			{
				stripCtrl = GetChildById("strip");
				// Init мог прийти до разбора детей: тогда просто повторим позже.
				if (stripCtrl == null) return;
				wired = true;
				Hook("btnOpen", OnPrimary);
				Hook("btnClose", OnCloseClicked);
				Hook("btnAgain", OnAgain);
				Hook("btnBatch", OnBatch);
				Hook("btnFast", OnFast);
				Hook("chipTokens", OnChipTokens);
				Hook("chipCases", OnChipCases);
				for (int i = 0; i < 5; i++) HookIndexed("tierTab" + i, i, OnTierTab);
				for (int i = 0; i < 6; i++) HookIndexed("tab" + i, i, OnTab);
				for (int i = 0; i < 5; i++) HookIndexed("contractCard" + i, i, OnSelectContract);
				Hook("detailClaim", OnClaimSelected);
				Hook("btnBatchDone", OnBatchDone);
				Hook("exMode0", OnExModeTokens);
				Hook("exMode1", OnExModeCases);
				Hook("exMinus", OnExMinus);
				Hook("exPlus", OnExPlus);
				for (int i = 1; i <= 5; i++) HookIndexed("exTier" + i, i, OnExTier);
				Hook("exConfirm", OnExConfirm);
				for (int i = 1; i <= 5; i++) HookIndexed("colTier" + i, i, OnColTier);
				Hook("sndToggle", OnSoundToggle);
				Hook("sndMinus", OnSoundMinus);
				Hook("sndPlus", OnSoundPlus);
				Hook("sndReset", OnResetUi);

				WireCells();
				BuildValues();
				Log.Out("[CasesMod][ui] окно собрано: лента=" + (stripCtrl != null));
			}
			catch (Exception ex) { Log.Out("[CasesMod][ui] EnsureWired: " + ex.Message); }
		}

		// rect создаёт XUiV_Rect (наследник XUiView), и InitView привязывает
		// дочерние uiTransform к нему. Значит всю ленту двигает один контейнер.
		private void WireCells()
		{
			if (cellsWired) return;
			cellsWired = true;
			int n = 0;
			for (int i = 0; i < Cells; i++) if (ViewOf("bg" + i) != null) n++;
			Log.Out("[CasesMod][ui] ячеек с видом: " + n + "/" + Cells +
				", у контейнера вид=" + (stripCtrl != null && stripCtrl.viewComponent != null));
		}

		private XUiView ViewOf(string id)
		{
			try { var c = GetChildById(id); return c != null ? c.viewComponent : null; }
			catch { return null; }
		}

		// ---------- прямая запись в элементы ----------
		// Биндинги в этой сборке обновляются ненадёжно (значения застывают на первом
		// показе), поэтому все видимые значения пишем в виды сами.
		private readonly Dictionary<string, XUiView> views = new Dictionary<string, XUiView>();

		private static readonly string[] TextIds = MakeTextIds();

		private static string[] MakeTextIds()
		{
			var list = new List<string>
			{
				"caseTitleUpper", "tokenTitle", "subtitle", "kContents", "vContents", "kJackpot", "vJackpot",
				"kQuality", "vQuality", "escText", "tokensCount", "tokensLabel", "casesCount", "casesLabel",
				"ctaText", "ctaKey", "notice", "rEyebrow", "rName", "rK1", "rV1", "rK2", "rV2", "rK3", "rV3", "rStamp",
				"statsLine", "exAmount", "exBalance", "exRate", "exPreview", "exNotice", "colProgress",
				"exSrcName", "exSrcHave", "exSrcNeed", "exSrcCount", "exDstName", "exDstCount",
				"sndValue", "sndToggleText", "detailTitle", "detailDesc", "detailProgress",
				"detailReward", "detailClaimText", "tileActive", "tileReset", "batchTotal",
				"sideTokens", "sideCases", "sideTotalText", "chanceValue", "costOpen", "costBatch",
				"costTileValue", "bottomReset"
			};
			for (int i = 0; i < 5; i++)
			{
				list.Add("histName" + i); list.Add("histRar" + i); list.Add("histTime" + i);
			}
			for (int i = 0; i < 5; i++)
			{
				list.Add("contractCardTitle" + i); list.Add("contractCardDesc" + i);
				list.Add("contractCardProgress" + i); list.Add("contractCardReward" + i);
				list.Add("batchLine" + i);
			}
			for (int i = 0; i < 32; i++)
			{
				list.Add("colName" + i); list.Add("colCat" + i);
			}
			for (int i = 0; i < 3; i++) list.Add("kpiVal" + i);
			for (int t = 1; t <= 5; t++)
			{
				list.Add("statTierVal" + t); list.Add("statTierPity" + t);
			}
			list.Add("jackZ"); list.Add("jackH"); list.Add("jackD");
			for (int i = 0; i < 12; i++)
			{
				list.Add("statLine" + i); list.Add("histLine" + i);
			}
			return list.ToArray();
		}

		private static readonly string[] HeroIds =
		{
			"heroBg", "promo1", "promo2", "promo3", "caseArt", "costHintLabel",
			"chanceCard", "chanceTitle", "chanceValue", "chanceSub", "costTile", "costTileTitle",
			"costTileValue"
		};

		private static readonly string[] ResultIds =
		{
			"resultPlateBg", "tierLine", "rTile1", "rTile2", "rTile3",
			"rEyebrow", "rName", "rK1", "rV1", "rK2", "rV2",
			"rK3", "rV3", "rStamp", "stampBg"
		};

		private void CollectViews(XUiController c)
		{
			if (c == null) return;
			try
			{
				var v = c.viewComponent;
				if (v != null && !string.IsNullOrEmpty(v.id) && !views.ContainsKey(v.id)) views[v.id] = v;
				var kids = c.Children;
				if (kids != null) for (int i = 0; i < kids.Count; i++) CollectViews(kids[i]);
			}
			catch { }
		}

		// Один проход по видам. Лента, кейс и награда рисуются только XUi:
		// второй отрисовки (IMGUI поверх окна) больше нет.
		private void Apply()
		{
			if (views.Count == 0) CollectViews(this);
			if (views.Count == 0) return;

			for (int i = 0; i < TextIds.Length; i++) SetText(TextIds[i], B(TextIds[i]));

			SetSprite("ctaSprite", B("ctaSprite"), true);
			SetColor("ctaText", B("ctaTextColor"));
			SetColor("ctaKey", B("ctaKeyColor"));
			SetColor("tierLine", B("tierColor"));
			SetSprite("tokenSpriteHead", B("tokenSprite"), true);
			SetSprite("tokenSpriteChip", B("tokenSprite"), true);
			SetSprite("caseArt", B("caseSprite"), true);
			SetSprite("caseSpriteChip", B("caseSprite"), true);

			// Плашка результата и панель пачки живут только на вкладке рулетки:
			// иначе их дети остаются видимыми поверх контрактов и обмена.
			bool res = B("resultVisible") == "true" && page == 0;
			for (int i = 0; i < ResultIds.Length; i++) SetVisible(ResultIds[i], res);
			// Витрина и карточка шанса уступают место плашке результата.
			for (int i = 0; i < HeroIds.Length; i++) SetVisible(HeroIds[i], !res);
			for (int i = 0; i < 5; i++)
			{
				SetVisible("tierTab" + i, !res);
				SetVisible("tierTabLbl" + i, !res);
			}
			SetSprite("rIcon", B("rIcon"), res && B("rItemOn") == "true");
			SetSprite("rKindIcon", B("rKind"), res && B("rKindOn") == "true");
			for (int i = 0; i < 5; i++)
			{
				SetSprite("histIcon" + i, B("histIcon" + i), B("histIconOn" + i) == "true");
				SetSprite("histKind" + i, B("histKind" + i), B("histKindOn" + i) == "true");
			}
			SetSprite("sideTokenIcon", B("tokenSprite"), true);
			SetSprite("sideCaseIcon", B("caseSprite"), true);
			// 2.5: значок AirDrop из UI-атласа игры, когда выигран ящик с парашютом.
			SetVisible("notice", B("errorVisible") == "true" && page == 0);

			// Пока показан результат, прячем факты кейса (место над рулеткой).
			// Награда уже выдана: стоимость под «ЗАБРАТЬ» - ложная информация.
			SetVisible("costOpen", !res);
			SetVisible("caseTitleUpper", !res);
			SetVisible("subtitle", !res);
			SetVisible("infoDivider", !res);
			SetVisible("infoTile1", !res);
			SetVisible("infoTile2", !res);
			SetVisible("infoTile3", !res);
			SetVisible("kContents", !res);
			SetVisible("vContents", !res);
			SetVisible("kJackpot", !res);
			SetVisible("vJackpot", !res);
			SetVisible("kQuality", !res);
			SetVisible("vQuality", !res);

			bool again = B("againVisible") == "true";
			SetVisible("btnAgain", again);
			SetVisible("btnAgainBg", again);
			SetVisible("btnAgainText", again);
			bool batch = B("batchVisible") == "true" && page == 0;
			SetSprite("btnBatchBg", B("batchReady") == "true" ? "ui_btn_sec" : "ui_button_off", batch);
			SetVisible("btnBatchText", batch);
			SetSprite("btnFastBg", B("fastReady") == "true" ? "ui_btn_sec" : "ui_button_off", true);

			ApplyPages();
			ApplyCells();
		}

		// Разделы окна включаются целиком: так старая сцена рулетки остаётся
		// нетронутой, а новые страницы не перекрывают ленту.
		private void ApplyPages()
		{
			bool roulette = page == 0;
			SetVisible("rouletteScene", roulette);
			SetVisible("pagePanel", !roulette);
			for (int i = 1; i < PageNames.Length; i++)
				SetVisible(PageNames[i], page == i);
			for (int i = 0; i < 6; i++)
			{
				// Невыбранная вкладка прозрачная: видна общая золотая полоса шапки.
				SetSprite("tabBg" + i, page == i ? "ui_tab_on" : "", true);
				SetColor("tabLbl" + i, page == i ? "255,244,210,255" : "205,212,222,255");
				SetColor("tabIcon" + i, page == i ? "255,240,196,255" : "176,186,202,255");
			}
			for (int i = 0; i < 5; i++)
				SetSprite("tierTabBg" + i, CaseUiNative.Tier == i + 1 ? "ui_button" : "ui_tab_off",
					roulette && B("resultVisible") != "true");

			bool showBatch = batchOpen && roulette;
			SetVisible("batchPanel", showBatch);
			SetVisible("batchTotal", showBatch);
			SetVisible("btnBatchDone", showBatch);
			int revealed = batchReveal < 0f ? 5 : Mathf.FloorToInt(batchReveal / 0.35f);
			for (int i = 0; i < 5; i++)
			{
				bool showRow = showBatch && i < revealed && i < CaseUiData.BatchLines.Count;
				SetVisible("batchRow" + i, showRow);
				SetVisible("batchLine" + i, showRow);
				SetSprite("batchIcon" + i, B("batchIcon" + i), showRow && B("batchItemOn" + i) == "true");
				SetSprite("batchKind" + i, B("batchKind" + i), showRow && B("batchKindOn" + i) == "true");
				SetColor("batchAccent" + i, B("batchAccent" + i));
			}

			if (page == 1)
			{
				for (int i = 0; i < 5; i++)
				{
					SetSprite("contractCardBg" + i, i == contractSel ? "ui_card_sel" : "ui_card", true);
					SetColor("contractAccent" + i, B("contractAccent" + i));
					SetSprite("contractIcon" + i, B("contractIcon" + i), true);
					SetSprite("contractRewardCase" + i, B("contractRewardCase" + i), true);
					SetSprite("contractRewardIcon" + i, B("contractRewardIcon" + i), true);
					SetFill("contractBarFill" + i, cardFill[i]);
				}
				SetSprite("detailIcon", B("detailIcon"), true);
				SetSprite("detailRewardIcon", B("detailRewardIcon"), true);
				SetSprite("detailCaseArt", B("detailCaseArt"), true);
				SetFill("detailBarFill", detailFill);
				SetSprite("detailClaimBg", claimVisible ? "ui_button" : "ui_button_off", true);
				SetVisible("detailClaimText", true);
				SetVisible("detailClaimGift", claimVisible);
			}
			else if (page == 2)
			{
				for (int i = 0; i < 2; i++)
					SetSprite("exModeBg" + i, exMode == i ? "ui_button" : "ui_tab_off", true);
				for (int i = 1; i <= 5; i++)
					SetSprite("exTierBg" + i, exTier == i ? "ui_button" : "ui_tab_off", true);
				SetSprite("exSrcIcon", B("exSrcIcon"), true);
				SetSprite("exDstIcon", B("exDstIcon"), !string.IsNullOrEmpty(B("exDstIcon")));
				SetColor("exSrcIcon", "255,255,255,255");
				SetColor("exDstIcon", "255,255,255,255");
			}
			else if (page == 3)
			{
				for (int i = 1; i <= 5; i++)
					SetSprite("colTierBg" + i, colTier == i ? "ui_button" : "ui_tab_off", true);
				for (int i = 0; i < 32; i++)
				{
					SetSprite("colIcon" + i, B("colIcon" + i), B("colKnown" + i) == "true");
					SetSprite("colKind" + i, B("colKind" + i), B("colKindOn" + i) == "true");
				}
			}
			else if (page == 4)
			{
				for (int t = 0; t < 5; t++) SetFill("statBar" + (t + 1), statFill[t]);
				for (int i = 0; i < 12; i++)
				{
					SetColor("histAccent" + i, B("histAccent" + i));
					SetVisible("histAccent" + i, B("histAccentOn" + i) == "true");
				}
			}
			else if (page == 5)
			{
				SetSprite("sndToggleBg", CaseAudio.Enabled ? "ui_button" : "ui_tab_off", true);

				SetFill("sndFill", CaseAudio.Volume);
			}
		}

		// Только ячейки ленты: вызывается на каждом целом сдвиге, поэтому
		// не трогает заголовки и плашку результата.
		private void ApplyCells()
		{
			for (int i = 0; i < Cells; i++)
			{
				bool show = cellShown[i];
				SetSprite("icon" + i, B("c" + i + "sprite"), show && B("c" + i + "item") == "true");
				SetSprite("kicon" + i, B("c" + i + "kind"), show && B("c" + i + "kindOn") == "true");
				// Ячейка под указателем получает золотую рамку, как в макете.
				// Рамки редкости с ленты убраны: остаётся только золотая рамка указателя.
				SetSprite("frame" + i, i == pointerCell ? "ui_cell_pointer" : "", show && i == pointerCell);
				SetText("lbl" + i, B("c" + i + "name"));
			}
		}

		private string B(string key)
		{
			string v;
			return binds.TryGetValue(key, out v) ? v : "";
		}

		private void SetText(string id, string value)
		{
			XUiView v;
			if (!views.TryGetValue(id, out v) || v == null) return;
			var lbl = v as XUiV_Label;
			if (lbl == null) return;
			try { lbl.SetTextImmediately(value); } catch { }
		}

		private void SetSprite(string id, string sprite, bool visible)
		{
			XUiView v;
			if (!views.TryGetValue(id, out v) || v == null) return;
			var spr = v as XUiV_Sprite;
			if (spr == null) return;
			try
			{
				// SetSpriteImmediately сам вызывает applyAtlasAndSprite(true).
				// Простое присваивание SpriteName лишь помечает isDirty и на
				// уже показанном виде может не примениться вовсе.
				if (!string.IsNullOrEmpty(sprite) && spr.SpriteName != sprite)
					spr.SetSpriteImmediately(sprite);
				spr.IsVisible = visible && !string.IsNullOrEmpty(sprite);
			}
			catch { }
		}

		private void SetColor(string id, string rgb)
		{
			XUiView v;
			if (!views.TryGetValue(id, out v) || v == null) return;
			if (string.IsNullOrEmpty(rgb)) return;
			try
			{
				var p = rgb.Split(',');
				if (p.Length < 3) return;
				float r = int.Parse(p[0]) / 255f, g = int.Parse(p[1]) / 255f, b = int.Parse(p[2]) / 255f;
				float a = p.Length > 3 ? int.Parse(p[3]) / 255f : 1f;
				var col = new Color(r, g, b, a);
				var spr = v as XUiV_Sprite;
				if (spr != null)
				{
					spr.Color = col;
					spr.SetColorImmediately(col);
					return;
				}
				var lbl = v as XUiV_Label;
				if (lbl != null) lbl.Color = col;
			}
			catch { }
		}

		private void SetFill(string id, float fill)
		{
			XUiView v;
			if (!views.TryGetValue(id, out v) || v == null) return;
			var spr = v as XUiV_Sprite;
			if (spr == null) return;
			try
			{
				float f = Mathf.Clamp01(fill);
				spr.Fill = f;
				if (spr.Sprite != null) spr.Sprite.fillAmount = f;
				spr.IsVisible = f > 0.001f;
			}
			catch { }
		}

		private void SetVisible(string id, bool visible)
		{
			XUiView v;
			if (!views.TryGetValue(id, out v) || v == null) return;
			try { v.IsVisible = visible; } catch { }
		}

		// Один сдвиг контейнера. position помечает positionDirty, а
		// TryUpdatePosition сразу применяет localPosition в этом же кадре.
		private void MoveStrip(int x)
		{
			var v = stripCtrl != null ? stripCtrl.viewComponent : null;
			if (v == null) return;
			try
			{
				var p = v.position;
				if (p.x == x) return;
				p.x = x;
				v.position = p;
				v.TryUpdatePosition();
			}
			catch { }
		}

		private void Hook(string id, XUiEvent_OnPressEventHandler handler)
		{
			var c = GetChildById(id);
			if (c == null) { Log.Out("[CasesMod][ui] нет элемента " + id); return; }
			c.OnPress += handler;
		}

		private void HookIndexed(string id, int index, Action<int> action)
		{
			var c = GetChildById(id);
			if (c == null) { Log.Out("[CasesMod][ui] нет элемента " + id); return; }
			c.OnPress += delegate(XUiController sender, int mouseButton) { action(index); };
		}

		public override void Update(float _dt)
		{
			// base.Update вызывает viewComponent.updateData() у детей. Без него
			// смена SpriteName и position только помечает isDirty, но никогда
			// не применяется: отсюда «спрайты не меняются» и мёртвая лента.
			base.Update(_dt);
			Animate();
		}

		// Пересчитать значения сразу при открытии: тир окна мог измениться,
		// пока окно было закрыто.
		public void Invalidate()
		{
			lastStateKey = "";
			BuildValues();
		}

		// Открытие по кейсу всегда начинается с вкладки «Рулетка», даже если
		// прошлый раз окно закрыли на другой вкладке.
		public void ResetToRoulette()
		{
			page = 0;
			lastStateKey = "";
			BuildValues();
		}

		// Золотая рамка наведения: у каждой кнопки/карточки лежит выключенный
		// спрайт hv_<id>, здесь включается только тот, над которым курсор.
		private static readonly string[] HoverIds =
		{
			"tab0", "tab1", "tab2", "tab3", "tab4", "tab5", "chipTokens", "chipCases", "btnClose",
			"tierTab0", "tierTab1", "tierTab2", "tierTab3", "tierTab4",
			"btnFast", "btnOpen", "btnAgain", "btnBatch",
			"contractCard0", "contractCard1", "contractCard2", "contractCard3", "contractCard4",
			"exMode0", "exMode1", "exTier1", "exTier2", "exTier3", "exTier4", "exTier5",
			"exMinus", "exPlus", "exConfirm",
			"colTier1", "colTier2", "colTier3", "colTier4", "colTier5",
			"sndToggle", "sndMinus", "sndPlus", "sndReset"
		};

		private void ApplyHover()
		{
			for (int i = 0; i < HoverIds.Length; i++)
			{
				var v = ViewOf(HoverIds[i]);
				if (v == null) continue;
				bool over = false;
				try { over = v.IsHovered; } catch { }
				SetVisible("hv_" + HoverIds[i], over);
			}
		}

		private void Animate()
		{
			// Один проход за кадр. Иначе CaseOverlay.Update и XUi.Update гоняют
			// анимацию дважды, а HandleKeys дважды списывает жетон по Space.
			if (lastAnimatedFrame == Time.frameCount) return;
			lastAnimatedFrame = Time.frameCount;
			EnsureWired();
			var v = viewComponent;
			if (v == null) return;
			FitScreen();
			ApplyHover();

			// Окно открыто, но группа могла не показать его сама: показываем вручную
			// и один раз пишем в лог, что именно было не так.
			if (CaseUiNative.IsOpenNow())
			{
				// Если группа потеряла окно (пустой список), возвращаем его сами.
				var wg = windowGroup;
				if (wg != null && wg.windows != null && wg.windows.Count == 0)
				{
					var asWindow = v as XUiV_Window;
					if (asWindow != null)
					{
						wg.windows.Add(asWindow);
						Log.Out("[CasesMod][ui] группа была без окон: добавил windowCaseOpening вручную");
					}
				}
				if (!v.IsVisible) v.IsVisible = true;
				// У окна видимость хранится в прозрачности панели (UIPanel.alpha), а не
				// в IsVisible: у нового окна targetAlpha = 0, поэтому экран пустой.
				// ForceVisible есть у самой игры, это штатный способ показать окно.
				var asWin = v as XUiV_Window;
				if (asWin != null)
				{
					asWin.IsOpen = true;
					if (asWin.panel == null || asWin.panel.alpha < 1f) asWin.ForceVisible(1f);
					bool active = asWin.uiTransform != null && asWin.uiTransform.gameObject.activeInHierarchy;
					if (!active && asWin.uiTransform != null) asWin.uiTransform.gameObject.SetActive(true);
					if (!alphaLogged)
					{
						alphaLogged = true;
						Log.Out("[CasesMod][ui] показываю окно: IsOpen=true, ForceVisible, было активно=" + active);
					}
				}
			}

			if (!v.IsVisible) return;

			HandleKeys();
			if (CaseUiData.BatchSerial != batchSeen)
			{
				batchSeen = CaseUiData.BatchSerial;
				if (batchSeen > 0 && CaseUiData.BatchLines.Count > 0)
				{
					batchOpen = true;
					batchReveal = 0f;
					// Пачку открывают из «ОТКРЫТЬ 5» на рулетке, но если игрок успел
					// переключить раздел, результат всё равно показываем на рулетке.
					page = 0;
					BuildValues();
				}
			}
			if (batchOpen && batchReveal >= 0f)
			{
				float before = batchReveal;
				batchReveal += Time.deltaTime;
				int was = Mathf.FloorToInt(before / 0.35f);
				int now = Mathf.FloorToInt(batchReveal / 0.35f);
				if (now > was)
				{
					if (now <= CaseUiData.BatchLines.Count) CaseAudio.PlayReelStop();
					if (now >= Mathf.Max(1, CaseUiData.BatchLines.Count)) batchReveal = -1f;
					ApplyPages();
				}
			}
			// Обновляем данные и значения (включая таймер ротации контрактов)
			// на всех вкладках, иначе счётчик «Обновление: MM:SS» на рулетке
			// застывает и не тикает.
			refreshTimer += Time.deltaTime;
			if (refreshTimer >= 1f)
			{
				refreshTimer = 0f;
				CaseUiData.Request();
				BuildValues();
			}
			UpdateStrip();

			string key = StateKey();
			bool pair = HasPair();
			if (key != lastStateKey || pair != lastPairOk)
			{
				lastStateKey = key;
				lastPairOk = pair;
				BuildValues();
			}
		}

		// Раскладка сделана в 1920x1080. Реальный размер XUi-экрана зависит от
		// UI-scale, поэтому один раз подгоняем окно целиком: все внутренние
		// координаты, лента и указатель остаются в эталонной системе.
		private void FitScreen()
		{
			var v = viewComponent;
			if (v == null || v.uiTransform == null || xui == null) return;
			try
			{
				var size = xui.GetXUiScreenSize();
				if (size.x < 320 || size.y < 240) return;
				float raw = Mathf.Min(size.x / 1920f, size.y / 1080f);
				// Масштаб работает в обе стороны: на 2560x1440 и 4K окно должно
				// расти, иначе оно висит в левом верхнем углу. Снизу держим 0.35,
				// чтобы неожиданный pixelRatioFactor не сжал окно в точку.
				float s = raw >= 0.35f ? Mathf.Min(raw, 3f) : 1f;
				// updateAnchors() при смене разрешения пересобирает окно и может
				// вернуть localScale в единицу, поэтому ставим его каждый кадр.
				v.uiTransform.localScale = new Vector3(s, s, 1f);
				// Центрирование композиции: окно спроектировано в эталоне
				// 1920x1080 и масштабируется целиком. При TopLeft-якоре левый
				// верхний угол оставался у края экрана, и на UltraWide
				// композиция съезжала влево. Сдвигаем окно так, чтобы центр
				// эталонного окна (960,540) после масштаба s попал в центр
				// экрана (size.x/2, size.y/2).
				float ox = (size.x - 1920f * s) * 0.5f;
				float oy = -(size.y - 1080f * s) * 0.5f;
				v.uiTransform.localPosition = new Vector3(ox, oy, 0f);
				if (size.x != fitW || size.y != fitH)
				{
					fitW = size.x; fitH = size.y;
					Log.Out("[CasesMod][ui] экран XUi " + size.x + "x" + size.y +
						", соотношение " + raw.ToString("0.000") + ", масштаб окна " + s.ToString("0.000"));
				}
			}
			catch (Exception ex) { Log.Out("[CasesMod][ui] FitScreen: " + ex.Message); }
		}


		// baseIndex сюда не входит: он меняется каждый кадр прокрута, и полный
		// пересчёт библиотеки значений на каждом кадре и был тем «зациклом».
		// Ячейки обновляются отдельно, только когда сдвинулись на целую позицию.
		private string StateKey()
		{
			// Включаем состояние контрактов, чтобы таймер ротации и отметка
			// выполненного контракта перерисовывались без ожидания смены стейта
			// рулетки: иначе «время до ротации» застывает на старом значении.
			var csb = new System.Text.StringBuilder();
			for (int i = 0; i < CaseUiData.Contracts.Count; i++)
			{
				var d = CaseUiData.Contracts[i];
				if (d == null) continue;
				csb.Append(d.Id); csb.Append(':'); csb.Append(d.Claimed ? '1' : '0');
				csb.Append('@'); csb.Append(d.ClaimedAt ?? ""); csb.Append(';');
			}
			return CaseOpeningService.State + "/" + CaseUiNative.Tier +
				"/" + B("errorVisible") + "/" + CaseOpeningService.Reward +
				"/" + csb.ToString();
		}

		private void HandleKeys()
		{
			// Пробел относится к ленте. На других вкладках он не должен
			// запускать спин, пока игрок просто листает разделы.
			if (page != 0) return;
			try
			{
				if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter))
					OnPrimary(null, 0);
			}
			catch { }
		}

		// ---------- кнопки ----------

		private void OnPrimary(XUiController sender, int mouseButton)
		{
			batchNotice = "";
			switch (CaseOpeningService.State)
			{
				case OpenState.Idle:
					// Открытие из окна (просмотр /case или повтор): сервис сам спишет жетон
					// и кейс, а при отказе вернёт жетон. Окно остаётся открытым.
					CaseOverlay.RequestSpin(CaseUiNative.Tier, false);
					BuildValues();
					break;
				case OpenState.Completed:
					CaseOpeningService.Finish();
					CaseUiNative.Close();
					break;
				case OpenState.Rolling:
					// Результат уже зафиксирован, поэтому кнопка только сокращает анимацию.
					CaseOverlay.SkipAnimation();
					break;
			}
		}

		private void OnBatch(XUiController sender, int mouseButton)
		{
			if (CaseOpeningService.State == OpenState.Rolling) return;
			if (CaseOpeningService.State == OpenState.Completed) CaseOpeningService.Finish();
			batchNotice = "";
			CaseUiData.Notice = "";
			CaseUiActions.Request(CaseUiActions.Batch, CaseUiNative.Tier, 5, "");
			if (!string.IsNullOrEmpty(CaseUiData.Notice))
			{
				batchNotice = CaseUiData.Notice;
				CaseUiData.Notice = "";
			}
			BuildValues();
		}

		// ---------- разделы окна ----------

		private void SetPage(int p)
		{
			batchNotice = "";
			page = Mathf.Clamp(p, 0, PageNames.Length - 1);
			refreshTimer = 1f;
			lastStateKey = "";
			CaseUiData.Request();
			BuildValues();
		}

		private void OnTab(int i) { SetPage(i); }

		private void OnChipTokens(XUiController sender, int mouseButton)
		{
			exMode = 0; exTier = CaseUiNative.Tier; SetPage(2);
		}

		private void OnChipCases(XUiController sender, int mouseButton)
		{
			exMode = 1; exTier = CaseUiNative.Tier; SetPage(2);
		}

		private void OnTierTab(int index)
		{
			if (CaseOpeningService.State == OpenState.Rolling) return;
			if (CaseOpeningService.State == OpenState.Completed) CaseOpeningService.Finish();
			batchNotice = "";
			CaseUiNative.Tier = Mathf.Clamp(index + 1, 1, Mathf.Max(1, CaseCatalog.Count));
			lastStateKey = "";
			BuildValues();
		}

		private void OnFast(XUiController sender, int mouseButton)
		{
			batchNotice = "";
			if (CaseOpeningService.State == OpenState.Rolling) { CaseOverlay.SkipAnimation(); return; }
			if (CaseOpeningService.State == OpenState.Completed) { CaseOpeningService.Finish(); }
			CaseOverlay.RequestFastSpin(CaseUiNative.Tier);
			BuildValues();
		}

		private void OnSelectContract(int index)
		{
			contractSel = Mathf.Clamp(index, 0, Mathf.Max(0, CaseUiData.Contracts.Count - 1));
			BuildValues();
		}

		private void OnClaimSelected(XUiController sender, int mouseButton)
		{
			if (!claimVisible || CaseUiData.Contracts.Count <= contractSel) return;
			var d = CaseUiData.Contracts[contractSel];
			if (d == null) return;
			CaseUiActions.Request(CaseUiActions.Claim, 0, 0, d.Id);
			BuildValues();
		}

		private void OnBatchDone(XUiController sender, int mouseButton)
		{
			batchOpen = false;
			batchReveal = -1f;
			BuildValues();
		}

		private void OnExModeTokens(XUiController sender, int mouseButton)
		{
			exMode = 0; BuildValues();
		}

		private void OnExModeCases(XUiController sender, int mouseButton)
		{
			exMode = 1; BuildValues();
		}

		private void OnExMinus(XUiController sender, int mouseButton)
		{
			exAmount = Mathf.Max(1, exAmount - 1); BuildValues();
		}

		private void OnExPlus(XUiController sender, int mouseButton)
		{
			exAmount = Mathf.Min(10, exAmount + 1); BuildValues();
		}

		private void OnExTier(int tier)
		{
			exTier = tier; BuildValues();
		}

		private void OnExConfirm(XUiController sender, int mouseButton)
		{
			CaseUiActions.Request(exMode == 0 ? CaseUiActions.Exchange : CaseUiActions.Upgrade,
				exTier, exAmount, "");
			BuildValues();
		}

		private void OnColTier(int tier)
		{
			colTier = tier; BuildValues();
		}

		private void OnSoundToggle(XUiController sender, int mouseButton)
		{
			CaseAudio.Enabled = !CaseAudio.Enabled; BuildValues();
		}

		private void OnSoundMinus(XUiController sender, int mouseButton)
		{
			CaseAudio.Volume = Mathf.Max(0f, CaseAudio.Volume - 0.1f); BuildValues();
		}

		private void OnSoundPlus(XUiController sender, int mouseButton)
		{
			CaseAudio.Volume = Mathf.Min(1f, CaseAudio.Volume + 0.1f); BuildValues();
		}

		private void OnResetUi(XUiController sender, int mouseButton)
		{
			CaseAudio.Enabled = true;
			CaseAudio.Volume = 1f;
			BuildValues();
		}

		private void OnCloseClicked(XUiController sender, int mouseButton)
		{
			// Награда не теряется: выдача уже прошла или пройдёт по таймеру сервиса.
			CaseUiNative.Close();
			if (CaseOpeningService.State == OpenState.Completed) CaseOpeningService.Finish();
		}

		private void OnAgain(XUiController sender, int mouseButton)
		{
			if (CaseOpeningService.State != OpenState.Completed) return;
			if (!HasPair()) return;
			// Окно остаётся открытым: сервис спишет новую пару и запустит следующий прокрут.
			CaseOverlay.RequestSpin(CaseUiNative.Tier, false);
			BuildValues();
		}

		// ---------- лента ----------

		// Позиция ленты в ячейках по текущему времени анимации. Одна формула на
		// отрисовку и на звук: щелчок обязан совпадать с моментом смены ячейки.
		public static float ReelPos()
		{
			float k = Mathf.Clamp01(CaseOverlay.AnimT / Mathf.Max(0.1f, CaseConfig.AnimDuration));
			if (k < AccelFrac)
			{
				float a = k / AccelFrac;
				return AccelEnd * a * a * CaseOpeningService.StopIndex;
			}
			float d = (k - AccelFrac) / (1f - AccelFrac);
			float e = AccelEnd + (1f - AccelEnd) * (1f - (1f - d) * (1f - d) * (1f - d));
			return e * CaseOpeningService.StopIndex;
		}

		private void UpdateStrip()
		{
			if (stripCtrl == null) return;
			float pos;
			if (CaseOpeningService.State == OpenState.Rolling) pos = ReelPos();
			else if (CaseOpeningService.State == OpenState.Completed) pos = CaseOpeningService.StopIndex;
			else pos = 4f;

			// baseIndex: индекс первой видимой записи. frac всегда 0..1,
			// раньше считался как pos - b и давал 8..9.
			int whole = Mathf.FloorToInt(pos);
			int b = whole - CellsLeft;
			float frac = pos - whole;
			if (b != baseIndex)
			{
				baseIndex = b;
				BuildCellValues();
				ApplyCells();
			}

			// Ячейка CellsLeft стоит под указателем (x = 960). Её левый край
			// внутри контейнера: CellsLeft*CellStep, поэтому база контейнера
			// равна 960 - CellHalf - CellsLeft*CellStep (86 + 8*180).
			// Дробная часть двигает ленту влево.
			pointerCell = Mathf.Clamp(CellsLeft, 0, Cells - 1);
			int x = Mathf.RoundToInt(CenterX - CellHalf - CellsLeft * CellStep - frac * CellStep);
			MoveStrip(x);
			ClipCells(x);
		}

		// Лента во всю ширину окна [0,1920]; окно само обрезает детей по своим
		// границам, поэтому частично видимые крайние ячейки ровно подрезаются по
		// краям экрана: иконки не вылезают за подкладку, и пустых дыр в ленте нет.
		private const int RailLeft = 0;
		private const int RailRight = 1920;
		// В XML все ячейки видимы, поэтому начальное состояние именно true.
		private readonly bool[] cellShown = InitCellShown();
		// Ячейка, которая стоит под указателем: у неё золотая рамка.
		private int pointerCell = 4;

		private static bool[] InitCellShown()
		{
			var a = new bool[Cells];
			for (int i = 0; i < Cells; i++) a[i] = true;
			return a;
		}

		private void ClipCells(int x)
		{
			for (int i = 0; i < Cells; i++)
			{
				int left = x + Mathf.RoundToInt(i * CellStep);
				// Ячейка видна, когда её центр внутри ленты: иначе подпись
				// обрезанной крайней ячейки вылезала на сайдбар.
				int center = left + Mathf.RoundToInt(CellHalf);
				bool show = center >= RailLeft && center <= RailRight;
				if (show == cellShown[i]) continue;
				cellShown[i] = show;
				SetVisible("bg" + i, show);
				SetVisible("lbl" + i, show);
				SetVisible("frame" + i, show && i == pointerCell);
				if (!show)
				{
					SetVisible("icon" + i, false);
					SetVisible("kicon" + i, false);
				}
				else
				{
					SetSprite("icon" + i, B("c" + i + "sprite"), B("c" + i + "item") == "true");
					SetSprite("kicon" + i, B("c" + i + "kind"), B("c" + i + "kindOn") == "true");
					SetSprite("frame" + i, i == pointerCell ? "ui_cell_pointer" : B("c" + i + "frame"), true);
				}
			}
		}

		// ---------- значения ----------

		private void BuildCellValues()
		{
			for (int i = 0; i < Cells; i++)
			{
				string item, kind, name;
				CellData(baseIndex + i, out item, out kind, out name);
				bool hasItem = !string.IsNullOrEmpty(item);
				binds["c" + i + "sprite"] = hasItem ? item : "";
				binds["c" + i + "item"] = hasItem ? "true" : "false";
				binds["c" + i + "kind"] = "kind_" + kind;
				binds["c" + i + "kindOn"] = hasItem ? "false" : "true";
				binds["c" + i + "frame"] = CellFrame(hasItem ? item : "", kind);
				binds["c" + i + "name"] = name;
			}
		}

		// Рамка ячейки по категории приза: в макете редкость видна цветом рамки.
		private static string CellFrame(string item, string kind)
		{
			string k = kind ?? "";
			if (k == "zombie" || k == "demolisher" || k == "horde") return "ui_cell_zombie";
			if (k == "book" || k == "crate" || k == "safe" || k == "airdrop" || k == "sp" || k == "buff")
				return "ui_cell_special";
			if (!string.IsNullOrEmpty(item))
			{
				if (item.StartsWith("gun") || item.StartsWith("melee")) return "ui_cell_weapon";
				if (item.StartsWith("armor")) return "ui_cell_armor";
				if (item.StartsWith("ammo")) return "ui_cell_ammo";
				if (item.StartsWith("mod")) return "ui_cell_mod";
				if (item.StartsWith("medical") || item.StartsWith("food") || item.StartsWith("drug"))
					return "ui_cell_consumable";
				return "ui_cell_resource";
			}
			return "ui_cell_special";
		}

		// Один источник правды для ячейки: иконка, категория и подпись считаются
		// вместе, иначе имя и картинка расходятся.
		private void CellData(int absIndex, out string itemSprite, out string kind, out string name)
		{
			itemSprite = null;
			kind = "missing";
			name = "";
			try
			{
				RewardDef r = null;
				string k = null, item = null;
				if (CaseOpeningService.Strip.Count > 0 && absIndex >= 0 && absIndex < CaseOpeningService.Strip.Count)
				{
					r = CaseOpeningService.Strip[absIndex];
					k = CaseOpeningService.StripKinds[absIndex];
					item = CaseOpeningService.StripItems[absIndex];
				}
				else
				{
					var c = CaseCatalog.Get(CaseUiNative.Tier);
					if (c != null && c.Rewards.Count > 0)
						r = c.Rewards[Mathf.Abs(absIndex) % c.Rewards.Count];
				}
				if (r != null)
				{
					if (k == null) k = CaseOpeningService.KindOf(r);
					if (item == null && r.Kind == "item") item = r.Name;
				}
				if (!string.IsNullOrEmpty(k)) kind = k;

				if (r != null && (r.Kind == "item" || r.Kind == "book"))
				{
					// Вещь и книга: подпись это имя предмета, иконка из ItemIconAtlas.
					name = r.Kind == "item" ? PlayerAccess.ItemName(item)
						: PlayerAccess.Loc("caseCat_book");
					string icon = IconName(item);
					// У модовой книги своей иконки может не быть: тогда берём
					// игровую иконку схемы, чтобы ячейка не осталась с одной надписью.
					if (!HasSprite(icon) && r.Kind == "book") icon = BookFallbackIcon;
					if (HasSprite(icon)) itemSprite = icon;
				}
				else if (r != null && r.Kind == "container")
				{
					// 2.5: ящик или сейф. Подпись из категории, имя блока игроку
					// ничего не говорит. Иконка та, которую даёт сама игра.
					name = PlayerAccess.Loc(CaseOpeningService.IsSafeBlock(r) ? "caseCat_safe" : "caseCat_crate");
					itemSprite = RewardSprite(r);
				}
				else name = PlayerAccess.Loc("caseCat_" + kind);
			}
			catch { }
		}

		// Иконка приза, выданного миром. Для контейнера берём картинку, которую
		// игра даёт этому блоку, и проверяем её в атласе: без проверки в ленте
		// оказывался пустой квадрат. Если своей картинки нет, подставляем
		// семейную иконку сундука или сейфа.
		private string RewardSprite(RewardDef r)
		{
			if (r == null) return null;
			if (r.Kind == "container")
			{
				string primary = LootRewardService.IconFor(r.Name);
				if (!string.IsNullOrEmpty(primary) && HasSprite(primary)) return primary;
				string family = LootRewardService.FamilyIcon(r.Name);
				if (!string.IsNullOrEmpty(family) && HasSprite(family)) return family;
				return null;
			}
			if (r.Kind == "book")
			{
				string icon = IconName(CaseOpeningService.BookItem);
				if (!HasSprite(icon)) icon = BookFallbackIcon;
				return HasSprite(icon) ? icon : null;
			}
			return null;
		}

		// Игровая иконка схемы: запасная для книги без своей картинки.
		private const string BookFallbackIcon = "schematicMaster";

		// Имя спрайта иконки: у модовых предметов своё CustomIcon, как в инвентаре.
		private static string IconName(string item)
		{
			try
			{
				var ic = ItemClass.GetItemClass(item, false);
				if (ic != null && ic.CustomIcon != null && !string.IsNullOrEmpty(ic.CustomIcon.Value))
					return ic.CustomIcon.Value;
			}
			catch { }
			return item;
		}

		// Проверяем НАЛИЧИЕ СПРАЙТА в атласе, а не сам атлас: GetAtlasByName(atlas, name)
		// в этой версии игры отдаёт атлас, даже если спрайта в нём нет, из-за чего
		// hasItemIcon ложно становился true для kind_*-иконок (их нет в ItemIconAtlas)
		// и плашка результата уходила по пути rIcon (пусто), пряча rKindIcon.
		// Поэтому берём атлас по имени и явно проверяем GetSprite(name).
		private bool HasSprite(string name)
		{
			try
			{
				if (xui == null) return false;
				var a = xui.GetAtlasByName("ItemIconAtlas", name);
				return a != null && a.GetSprite(name) != null;
			}
			catch { return false; }
		}

		// То же для атласа самого мода: иконки кейсов (case_<id>) и категорий
		// (kind_<cat>) живут здесь, а не в ItemIconAtlas.
		private bool HasUiSprite(string name)
		{
			try
			{
				if (xui == null) return false;
				var a = xui.GetAtlasByName("CaseUiAtlas", name);
				return a != null && a.GetSprite(name) != null;
			}
			catch { return false; }
		}

		private bool HasPair()
		{
			try
			{
				var c = CaseCatalog.Get(CaseUiNative.Tier);
				if (c == null) return false;
				return PlayerAccess.CountOf(c.Token) > 0 && PlayerAccess.CountOf(c.CaseItem) > 0;
			}
			catch { return false; }
		}

		private void BuildValues()
		{
			// Защита от повторного входа: GetBindingValueInternal зовёт BuildValues,
			// когда словарь ещё пуст, а Apply внутри может снова спросить биндинг.
			if (building) return;
			building = true;
			try
			{
				binds.Clear();
				// Видимость всегда должна быть "true"/"false": пустая строка в биндинге
				// читается движком как «показать» и на экране появляются лишние элементы.
				binds["resultVisible"] = "false";
				binds["rItemOn"] = "false";
				binds["rKindOn"] = "false";
				binds["errorVisible"] = "false";
				binds["rKind"] = "kind_missing";
				int tier = CaseOpeningService.State == OpenState.Idle ? CaseUiNative.Tier : CaseOpeningService.Tier;
				tier = Mathf.Clamp(tier, 1, Mathf.Max(1, CaseCatalog.Count));
				var c = CaseCatalog.Get(tier);
				if (c == null) return;

				string tierName = PlayerAccess.Loc("caseTier" + c.Id);
				if (tier != lastTier) { lastTier = tier; Log.Out("[CasesMod][ui] тир окна: " + tier + " -> " + c.Id); }
				string color = TierColor[Mathf.Clamp(tier - 1, 0, TierColor.Length - 1)];

				binds["tokenSprite"] = "token_" + c.Id.ToLowerInvariant();
				binds["caseSprite"] = "case_" + c.Id.ToLowerInvariant();
				binds["eyebrow"] = "CASESMOD";
				binds["tokenTitle"] = tierName;
				binds["tierColor"] = color;

				int tokens = PlayerAccess.CountOf(c.Token);
				int cases = PlayerAccess.CountOf(c.CaseItem);
				binds["tokensCount"] = tokens.ToString();
				binds["tokensLabel"] = Plural(tokens, "ЖЕТОН", "ЖЕТОНА", "ЖЕТОНОВ");
				binds["casesCount"] = cases.ToString();
				binds["casesLabel"] = Plural(cases, "КЕЙС", "КЕЙСА", "КЕЙСОВ");
				binds["statsLine"] = CaseProgress.ShortLine();

				binds["caseTitleUpper"] = tierName;
				binds["subtitle"] = PlayerAccess.Loc("caseSpinSub");
				binds["kContents"] = PlayerAccess.Loc("caseContents");
				// 2.5: сундук, сейф и книга тоже призы этого кейса, поэтому
				// в счётчике содержимого они учитываются наравне с предметами.
				binds["vContents"] = (c.Rewards.Count + c.Extra.Count).ToString();
				binds["kJackpot"] = PlayerAccess.Loc("caseJackpotChance");
				// Общий шанс джекпота: зомби-джекпот плюс события из пула (орда,
				// демилишеры). Раньше показывался только zombieChance, и игрок
				// не видел, что орда и демилишеры вообще возможны.
				binds["vJackpot"] = JackpotChance(c) + "%";
				binds["kQuality"] = PlayerAccess.Loc("caseQuality");
				binds["vQuality"] = c.QualityMin + " / " + c.QualityMax;

				// Сайдбар и карточка шанса: те же числа, что и в шапке, но в макете.
				binds["sideTokens"] = tokens.ToString();
				binds["sideCases"] = cases.ToString();
				binds["sideTotalText"] = PlayerAccess.Loc("caseTotalOpens") + ": " + CaseUiData.Spins;
				binds["chanceValue"] = JackpotChance(c) + "%";
				// На плашке результата стоимость не показывается: награда уже выдана.
				binds["costOpen"] = CaseOpeningService.State == OpenState.Completed
					? "" : PlayerAccess.Loc("caseCostOpen");
				binds["costBatch"] = PlayerAccess.Loc("caseCostBatch");
				binds["costTileValue"] = PlayerAccess.Loc("caseCostOpen");
				binds["bottomReset"] = PlayerAccess.Loc("caseContractsResetLabel") + " " + NearestRotationText(CaseUiData.Contracts);
				BuildHistorySide();

				// Кнопка и подсказки: одно действие на состояние.
				bool pair = tokens > 0 && cases > 0;
				switch (CaseOpeningService.State)
				{
					case OpenState.Rolling:
						binds["ctaText"] = PlayerAccess.Loc(CaseConfig.AllowSkip ? "caseSkip" : "caseRolling");
						binds["ctaKey"] = CaseConfig.AllowSkip ? "SPACE" : "";
						binds["ctaSprite"] = "ui_button_off";
						break;
					case OpenState.Completed:
						binds["ctaText"] = PlayerAccess.Loc("caseTake");
						binds["ctaKey"] = "ENTER";
						binds["ctaSprite"] = "ui_button";
						break;
					default:
						binds["ctaText"] = PlayerAccess.Loc("caseOpen");
						binds["ctaKey"] = "SPACE";
						binds["ctaSprite"] = pair ? "ui_button" : "ui_button_off";
						if (!pair)
						{
							binds["errorVisible"] = "true";
							binds["notice"] = cases <= 0 ? PlayerAccess.Loc("caseNeedCase") : PlayerAccess.Loc("caseNoToken");
						}
						break;
				}
				binds["escText"] = "ESC  " + PlayerAccess.Loc("caseClose");
				// Кнопка действует всегда: серым она становится только когда нет пары и
				// делать нечего; во время прокрута и на результате она янтарная.
				bool amber = CaseOpeningService.State != OpenState.Idle || pair;
				binds["ctaSprite"] = amber ? "ui_button" : "ui_button_off";
				binds["ctaTextColor"] = amber ? "255,250,240,255" : "150,158,170,255";
				binds["ctaKeyColor"] = amber ? "255,224,148,255" : "118,124,136,255";
				binds["fastReady"] = (CaseOpeningService.State != OpenState.Idle || pair) ? "true" : "false";
				binds["againVisible"] = (CaseOpeningService.State == OpenState.Completed && pair) ? "true" : "false";
				binds["batchReady"] = (tokens >= 5 && cases >= 5) ? "true" : "false";
				binds["batchVisible"] = (CaseOpeningService.State != OpenState.Rolling) ? "true" : "false";
				if (!string.IsNullOrEmpty(batchNotice))
				{
					binds["errorVisible"] = "true";
					binds["notice"] = batchNotice;
				}

				BuildResultValues(c, tier);
				BuildCellValues();
				BuildContractValues();
				BuildExchangeValues();
				BuildCollectionValues();
				BuildHistoryValues();
				BuildSoundValues();
				BuildBatchValues();
			}
			catch (Exception ex) { Log.Out("[CasesMod][ui] BuildValues: " + ex.Message); }
			finally { building = false; Apply(); }
		}

		private static readonly string[] ContractAccents =
		{
			"255,180,62,255", "176,98,255,255", "88,224,118,255", "94,178,255,255", "242,74,128,255"
		};

		private static readonly string[] ContractIcons =
		{
			"cicon_target", "cicon_skull", "cicon_chest", "cicon_diamond", "cicon_star"
		};

		// Таймер ротации контрактов: сколько осталось до ближайшего обновления слота.
		private static string RotationRemaining(string claimedAt)
		{
			if (string.IsNullOrEmpty(claimedAt)) return "";
			DateTime claimed;
			if (!DateTime.TryParse(claimedAt, null, DateTimeStyles.RoundtripKind, out claimed)) return "";
			double rem = Math.Max(1, CaseConfig.ContractRotationHours) * 3600.0 - (DateTime.UtcNow - claimed).TotalSeconds;
			if (rem <= 0) return PlayerAccess.Loc("caseContractsRotating");
			return FmtRemaining(rem);
		}

		// Счётчик времени: MM:SS, а если осталось больше часа, то HH:MM:SS.
		private static string FmtRemaining(double sec)
		{
			if (sec < 0) sec = 0;
			int total = (int)sec;
			int h = total / 3600;
			int m = (total % 3600) / 60;
			int s = total % 60;
			return h > 0
				? string.Format("{0}:{1:00}:{2:00}", h, m, s)
				: string.Format("{0:00}:{1:00}", m, s);
		}

		private static string NearestRotationText(List<ContractDef> list)
		{
			double best = double.MaxValue;
			bool any = false;
			if (list != null)
			{
				for (int i = 0; i < list.Count; i++)
				{
					var d = list[i];
					if (d == null || !d.Claimed) continue;
					DateTime claimed;
					if (!DateTime.TryParse(d.ClaimedAt, null, DateTimeStyles.RoundtripKind, out claimed)) continue;
					double rem = Math.Max(1, CaseConfig.ContractRotationHours) * 3600.0 - (DateTime.UtcNow - claimed).TotalSeconds;
					if (rem < 0) rem = 0;
					if (rem < best) { best = rem; any = true; }
				}
			}
			if (!any)
			{
				// Нет забранных наград: показываем время до ближайшего часа, чтобы
				// счётчик ротации был виден всегда (и на сервере, и в синглплеере).
				DateTime now = DateTime.UtcNow;
				double window = Math.Max(1, CaseConfig.ContractRotationHours) * 3600.0;
				double since = now.Minute * 60 + now.Second + now.Millisecond / 1000.0;
				best = window - (since % window);
			}
			return FmtRemaining(best);
		}

		// Шанс любого джекпота в процентах: зомби-джекпот (отдельный бросок)
		// плюс доля орды и демилишеров в курируемом пуле. Модовые предметы
		// в знаменатель не входят: их шанс не размывает (см. RewardPool).
		private static int JackpotChance(CaseDef c)
		{
			if (c == null) return 0;
			int curated = 0, events = 0;
			for (int i = 0; i < c.Rewards.Count; i++)
			{
				var r = c.Rewards[i];
				if (r == null || r.Weight <= 0) continue;
				curated += r.Weight;
				if (RewardPool.IsJackpot(r)) events += r.Weight;
			}
			float chance = c.ZombieChance + (curated > 0 ? 100f * events / curated : 0f);
			return Mathf.Clamp(Mathf.RoundToInt(chance), 0, 100);
		}

		private void BuildContractValues()
		{
			var list = CaseUiData.Contracts;
			contractSel = Mathf.Clamp(contractSel, 0, Mathf.Max(0, list.Count - 1));
			int ready = 0;
			for (int i = 0; i < 5; i++)
			{
				binds["contractAccent" + i] = ContractAccents[i % ContractAccents.Length];
				if (i >= list.Count)
				{
					binds["contractCardTitle" + i] = ""; binds["contractCardDesc" + i] = "";
					binds["contractCardProgress" + i] = ""; binds["contractCardReward" + i] = "";
					binds["contractIcon" + i] = ContractIcons[i % ContractIcons.Length];
					binds["contractRewardIcon" + i] = "kind_missing";
					binds["contractRewardCase" + i] = "case_common";
					cardFill[i] = 0f;
					continue;
				}
				var d = list[i];
				int cur = Mathf.Clamp(CaseUiData.ContractCurrent(d), 0, d.Target);
				bool claimed = CaseUiData.Claims.Contains(d.Id);
				if (!claimed && cur >= d.Target) ready++;
				binds["contractCardTitle" + i] = CaseUiData.ContractTitle(d);
				binds["contractCardDesc" + i] = CaseUiData.ContractDesc(d);
				binds["contractCardProgress" + i] = cur + " / " + d.Target;
				binds["contractCardReward" + i] = "+" + d.Count;
				binds["contractIcon" + i] = ContractIcon(d, i);
				binds["contractRewardIcon" + i] = RewardIcon(d.Reward);
				binds["contractRewardCase" + i] = "case_" + RewardTier(d.Reward);
				cardFill[i] = d.Target <= 0 ? 0f : Mathf.Clamp01((float)cur / d.Target);
			}

			binds["tileActive"] = ready + " / " + list.Count;
			// Таймер ротации: ближайший срок обновления среди выполненных контрактов.
			binds["tileReset"] = NearestRotationText(list);
			if (list.Count == 0)
			{
				binds["detailTitle"] = ""; binds["detailDesc"] = "";
				binds["detailProgress"] = ""; binds["detailReward"] = "";
				binds["detailIcon"] = "cicon_target";
				binds["detailRewardIcon"] = "kind_missing";
				binds["detailCaseArt"] = "case_epic";
				binds["detailClaimText"] = PlayerAccess.Loc("caseClaimBig");
				detailFill = 0f; claimVisible = false;
				return;
			}
			var sel = list[contractSel];
			int now = Mathf.Clamp(CaseUiData.ContractCurrent(sel), 0, sel.Target);
			bool done = CaseUiData.Claims.Contains(sel.Id);
			binds["detailTitle"] = CaseUiData.ContractTitle(sel);
			binds["detailDesc"] = CaseUiData.ContractDesc(sel);
			binds["detailProgress"] = now + " / " + sel.Target;
			binds["detailReward"] = "+" + sel.Count + "  " + PlayerAccess.ItemName(sel.Reward);
			binds["detailIcon"] = ContractIcon(sel, contractSel);
			binds["detailRewardIcon"] = RewardIcon(sel.Reward);
			binds["detailCaseArt"] = "case_" + RewardTier(sel.Reward);
			detailFill = sel.Target <= 0 ? 0f : Mathf.Clamp01((float)now / sel.Target);
			claimVisible = !done && now >= sel.Target;
			if (claimVisible) binds["detailClaimText"] = PlayerAccess.Loc("caseClaimBig");
			else if (done)
			{
				string rem = RotationRemaining(sel.ClaimedAt);
				binds["detailClaimText"] = string.IsNullOrEmpty(rem)
					? PlayerAccess.Loc("caseClaimed")
					: PlayerAccess.Loc("caseClaimed") + "  •  " + rem;
			}
			else binds["detailClaimText"] = PlayerAccess.Loc("caseClaimNotReady") + " (" + now + "/" + sel.Target + ")";
		}

		private static string ContractIcon(ContractDef d, int index)
		{
			if (d == null) return ContractIcons[Math.Abs(index) % ContractIcons.Length];
			switch (d.Type)
			{
				case "spins": return "cicon_target";
				case "tier": return "cicon_chest";
				case "rare": return "cicon_skull";
				case "epic": return "cicon_chest";
				case "zombie": return "cicon_skull";
				case "jackpot": return "cicon_star";
				case "horde": return "cicon_diamond";
				case "demolisher": return "cicon_star";
				case "collection": return "cicon_diamond";
				default: return ContractIcons[Math.Abs(index) % ContractIcons.Length];
			}
		}

		private static string RewardIcon(string item)
		{
			if (string.IsNullOrEmpty(item)) return "kind_missing";
			for (int t = 1; t <= CaseCatalog.Count; t++)
			{
				var c = CaseCatalog.Get(t);
				if (c == null) continue;
				if (string.Equals(c.Token, item, StringComparison.OrdinalIgnoreCase)) return "token_" + c.Id.ToLowerInvariant();
				if (string.Equals(c.CaseItem, item, StringComparison.OrdinalIgnoreCase)) return "case_" + c.Id.ToLowerInvariant();
			}
			return "kind_missing";
		}

		private static string RewardTier(string item)
		{
			for (int t = 1; t <= CaseCatalog.Count; t++)
			{
				var c = CaseCatalog.Get(t);
				if (c == null) continue;
				if (string.Equals(c.Token, item, StringComparison.OrdinalIgnoreCase) ||
					string.Equals(c.CaseItem, item, StringComparison.OrdinalIgnoreCase))
					return c.Id.ToLowerInvariant();
			}
			return "epic";
		}

		private void BuildExchangeValues()
		{
			int rate = Math.Max(1, exMode == 0 ? CaseConfig.ExchangeTokensPerCase : CaseConfig.ExchangeCasesPerUpgrade);
			var c = CaseCatalog.Get(exTier);
			if (c == null) return;
			string src = exMode == 0 ? c.Token : c.CaseItem;
			var next = exTier < CaseCatalog.Count ? CaseCatalog.Get(exTier + 1) : null;
			string dst = exMode == 0 ? c.CaseItem : (next != null ? next.CaseItem : "");
			int have = PlayerAccess.CountOf(src);
			int need = rate * exAmount;

			// Карточки «отдаю -> получаю»: те же спрайты, что у кейсов и жетонов
			// в шапке, поэтому обмен читается без подписи.
			string srcIcon = exMode == 0 ? "token_" + c.Id.ToLowerInvariant()
				: "case_" + c.Id.ToLowerInvariant();
			string dstIcon = string.IsNullOrEmpty(dst) ? "" : "case_" + (exMode == 0 ? c.Id : next.Id).ToLowerInvariant();
			binds["exSrcIcon"] = HasUiSprite(srcIcon) ? srcIcon : "kind_missing";
			binds["exDstIcon"] = (string.IsNullOrEmpty(dstIcon) || !HasUiSprite(dstIcon)) ? "" : dstIcon;
			binds["exSrcName"] = PlayerAccess.ItemName(src);
			binds["exSrcHave"] = PlayerAccess.Loc("caseBalance") + ": " + have;
			binds["exSrcNeed"] = PlayerAccess.Loc("caseNeedShort") + ": " + need;
			binds["exSrcCount"] = "x" + need;
			binds["exDstName"] = string.IsNullOrEmpty(dst)
				? PlayerAccess.Loc("caseUpgradeMax") : PlayerAccess.ItemName(dst);
			binds["exDstCount"] = "x" + exAmount;
			binds["exAmount"] = "x" + exAmount;
			binds["exBalance"] = PlayerAccess.Loc("caseBalance") + ": " + have + " / " + need;
			binds["exRate"] = rate + " : 1";
			binds["exPreview"] = need + " x " + PlayerAccess.ItemName(src) + "  ->  " +
				exAmount + " x " + (string.IsNullOrEmpty(dst) ? "-" : PlayerAccess.ItemName(dst));
			binds["exNotice"] = string.IsNullOrEmpty(CaseUiData.Notice) ? "" : CaseUiData.Notice;
		}

		private void BuildCollectionValues()
		{
			var set = new List<string>();
			var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
			var c = CaseCatalog.Get(colTier);
			if (c != null)
			{
				foreach (var r in c.Rewards)
					if (r.Kind == "item" && !string.IsNullOrEmpty(r.Name) && seen.Add(r.Name)) set.Add(r.Name);
				var scan = ModItemScanner.ForCase(colTier);
				if (scan != null)
					foreach (var r in scan)
						if (r.Kind == "item" && !string.IsNullOrEmpty(r.Name) && seen.Add(r.Name)) set.Add(r.Name);
			}
			set.Sort(StringComparer.OrdinalIgnoreCase);
			int known = 0;
			foreach (var name in set) if (CaseUiData.Collection.ContainsKey(name)) known++;
			binds["colProgress"] = known + " / " + set.Count + "  " + PlayerAccess.Loc("caseCollectionProgress");
			for (int i = 0; i < 32; i++)
			{
				if (i >= set.Count)
				{
					binds["colName" + i] = ""; binds["colCat" + i] = "";
					binds["colIcon" + i] = ""; binds["colKind" + i] = "kind_missing";
					binds["colKnown" + i] = "false"; binds["colKindOn" + i] = "false";
					continue;
				}
				string name = set[i];
				bool got = CaseUiData.Collection.ContainsKey(name);
				string cat = c != null ? CaseCatalog.CategoryOf(name, "item") : "";
				// Неизвестный предмет - одинокая "???" и замок, без "не найдено".
				binds["colName" + i] = got ? PlayerAccess.ItemName(name) : "";
				binds["colCat" + i] = "";
				string icon = IconName(name);
				bool hasIcon = HasSprite(icon);
				binds["colIcon" + i] = icon;
				binds["colKnown" + i] = got && hasIcon ? "true" : "false";
				if (!got)
				{
					binds["colKind" + i] = "icon_lock";
					binds["colKindOn" + i] = "true";
				}
				else
				{
					binds["colKind" + i] = "kind_" + (string.IsNullOrEmpty(cat) ? "missing" : cat);
					binds["colKindOn" + i] = !hasIcon ? "true" : "false";
				}
			}
		}

		// Имя из истории без сырых id: предмет - локализованное имя, событие - подпись.
		private static string HistoryName(DropRecord h)
		{
			if (h == null) return "";
			string n = h.Name ?? "";
			if (string.IsNullOrEmpty(n)) return PlayerAccess.Loc("caseZombieJackpot");
			switch (n)
			{
				case "horde": return PlayerAccess.Loc("caseCat_horde");
				case "demolisher": return PlayerAccess.Loc("caseCat_demolisher");
				case "airdrop": return PlayerAccess.Loc("caseCat_airdrop");
				case "book": return PlayerAccess.Loc("caseCat_book");
				case "skillpoints": return PlayerAccess.Loc("caseCat_sp");
			}
			if (string.IsNullOrEmpty(h.Kind) || h.Kind == "zombie") return PlayerAccess.Loc("caseZombieJackpot");
			return PlayerAccess.ItemName(n);
		}

		private void BuildHistoryValues()
		{
			// Три KPI-карточки: прокруты, редкие победы и лучший тир.
			binds["kpiVal0"] = CaseUiData.Spins.ToString();
			binds["kpiVal1"] = CaseUiData.RareWins.ToString();
			binds["kpiVal2"] = CaseUiData.BestTier > 0 ? "T" + CaseUiData.BestTier : "-";

			int maxSpins = 1;
			for (int t = 1; t <= 5; t++) maxSpins = Mathf.Max(maxSpins, CaseUiData.TierSpins[t]);
			for (int t = 1; t <= 5; t++)
			{
				binds["statTierVal" + t] = CaseUiData.TierSpins[t] + " " + PlayerAccess.Loc("caseStatSpinsShort");
				binds["statTierPity" + t] = PlayerAccess.Loc("caseStatPity") + " " + CaseUiData.Pity[t];
				statFill[t - 1] = (float)CaseUiData.TierSpins[t] / maxSpins;
			}
			binds["jackZ"] = CaseUiData.ZombieJackpots.ToString();
			binds["jackH"] = CaseUiData.Hordes.ToString();
			binds["jackD"] = CaseUiData.Demolishers.ToString();

			for (int i = 0; i < 12; i++)
			{
				if (i >= CaseUiData.History.Count)
				{
					binds["histLine" + i] = i == 0 ? PlayerAccess.Loc("caseHistoryEmpty") : "";
					binds["histAccentOn" + i] = "false";
					continue;
				}
				var h = CaseUiData.History[i];
				string time = h.Time ?? "";
				if (time.Length >= 16) time = time.Substring(11);
				binds["histLine" + i] = time + "   T" + h.Tier + "   " + HistoryName(h) +
					(h.Quality > 0 ? "  Q" + h.Quality : "");
				binds["histAccent" + i] = TierColor[Mathf.Clamp(h.Tier - 1, 0, TierColor.Length - 1)];
				binds["histAccentOn" + i] = "true";
			}
		}

		// Пять последних призов в сайдбаре: имя, тир и время.
		private void BuildHistorySide()
		{
			for (int i = 0; i < 5; i++)
			{
				if (i >= CaseUiData.History.Count)
				{
					binds["histName" + i] = ""; binds["histRar" + i] = ""; binds["histTime" + i] = "";
					binds["histKind" + i] = "kind_missing"; binds["histKindOn" + i] = "false";
					binds["histIcon" + i] = ""; binds["histIconOn" + i] = "false";
					continue;
				}
				var h = CaseUiData.History[i];
				var cat = CaseCatalog.Get(h.Tier);
				binds["histName" + i] = string.IsNullOrEmpty(h.Name)
					? PlayerAccess.Loc("caseZombieJackpot") : h.Name;
				binds["histRar" + i] = "T" + h.Tier + (h.Quality > 0 ? " Q" + h.Quality : "");
				binds["histTime" + i] = h.Time;
				binds["histKind" + i] = cat != null ? "token_" + cat.Id.ToLowerInvariant() : "kind_missing";
				binds["histKindOn" + i] = "true";
				binds["histIcon" + i] = ""; binds["histIconOn" + i] = "false";
			}
		}

		private void BuildSoundValues()
		{
			binds["sndToggleText"] = PlayerAccess.Loc(CaseAudio.Enabled ? "caseSoundOn" : "caseSoundOff");
			binds["sndValue"] = Mathf.RoundToInt(CaseAudio.Volume * 100f) + "%";
		}

		// Цвет полоски приза в пачке: тир кейса/жетона или цвет события.
		private static string BatchAccent(string raw)
		{
			if (string.IsNullOrEmpty(raw)) return "255,186,62,255";
			string s = raw.ToLowerInvariant();
			for (int t = 1; t <= CaseCatalog.Count && t <= TierColor.Length; t++)
			{
				var c = CaseCatalog.Get(t);
				if (c == null) continue;
				if (s == "case_" + c.Id.ToLowerInvariant() || s == "token_" + c.Id.ToLowerInvariant())
					return TierColor[t - 1];
			}
			if (s.Contains("zombie") || s.Contains("demolisher") || s.Contains("horde")) return "255,96,96,255";
			if (s.StartsWith("kind_")) return "176,98,255,255";
			return "255,186,62,255";
		}

		private void BuildBatchValues()
		{
			for (int i = 0; i < 5; i++)
			{
				binds["batchLine" + i] = i < CaseUiData.BatchLines.Count ? CaseUiData.BatchLines[i] : "";
				string raw = i < CaseUiData.BatchIcons.Count ? (CaseUiData.BatchIcons[i] ?? "") : "";
				binds["batchAccent" + i] = BatchAccent(raw);
			}
			binds["batchTotal"] = string.Format(PlayerAccess.Loc("caseBatchTotal"),
				CaseUiData.BatchLines.Count);
			for (int i = 0; i < 5; i++)
			{
				string raw = i < CaseUiData.BatchIcons.Count ? CaseUiData.BatchIcons[i] : "";
				if (!string.IsNullOrEmpty(raw) &&
					(raw.StartsWith("kind_") || raw.StartsWith("case_") || raw.StartsWith("token_")))
				{
					binds["batchIcon" + i] = "";
					binds["batchItemOn" + i] = "false";
					binds["batchKind" + i] = HasUiSprite(raw) ? raw : "kind_missing";
					binds["batchKindOn" + i] = "true";
					continue;
				}
				string sp = IconName(raw);
				if (!string.IsNullOrEmpty(sp) && HasSprite(sp))
				{
					binds["batchIcon" + i] = sp;
					binds["batchItemOn" + i] = "true";
					binds["batchKind" + i] = "kind_missing";
					binds["batchKindOn" + i] = "false";
				}
				else
				{
					binds["batchIcon" + i] = "";
					binds["batchItemOn" + i] = "false";
					binds["batchKind" + i] = (!string.IsNullOrEmpty(sp) && HasUiSprite(sp)) ? sp : "kind_missing";
					binds["batchKindOn" + i] = "true";
				}
			}
		}

		private void BuildResultValues(CaseDef c, int tier)
		{
			bool done = CaseOpeningService.State == OpenState.Completed;
			binds["resultVisible"] = done ? "true" : "false";
			if (!done) return;

			string icon = "kind_missing", eyebrow = PlayerAccess.Loc("caseCollected"), name = "";
			// Значок AirDrop живёт в UI-атласе игры, а не в ItemIconAtlas,
			// true = иконка лежит в нашем CaseUiAtlas (kind_*, case_*, ui_*);
			// false = это реальный предмет из ItemIconAtlas. По умолчанию ставим UI-иконку
			// (kind_missing), ветки item переключают в false только когда спрайт есть.
			bool isKindIcon = true;
			string k1 = PlayerAccess.Loc("caseQuality"), v1 = "-";
			string k2 = PlayerAccess.Loc("caseCount"), v2 = "-";
			string k3 = PlayerAccess.Loc("caseResultPlaced"), v3 = "-";
			string stamp = StripCaseSuffix(PlayerAccess.Loc("caseTier" + c.Id));

			try
			{
				if (CaseOpeningService.IsZombie)
				{
					icon = "kind_zombie";
					eyebrow = PlayerAccess.Loc("caseZombieRow");
					name = PlayerAccess.Loc("caseZombieJackpot");
					k1 = PlayerAccess.Loc("caseZombieRow");
					v1 = CaseOpeningService.ZombieSpawned > 0 ? CaseOpeningService.ZombieSpawned.ToString() : "?";
					k2 = PlayerAccess.Loc("caseCount");
					v2 = "1";
					k3 = PlayerAccess.Loc("caseResultPlaced");
					v3 = PlayerAccess.Loc("casePlaceBag");
				}
				else if (CaseOpeningService.Reward != null)
				{
					var r = CaseOpeningService.Reward;
					stamp = StripCaseSuffix(PlayerAccess.Loc("caseTier" + c.Id));
					if (r.Kind == "item")
					{
						// Тот же разбор иконки, что у ячеек ленты (IconName учитывает
						// CustomIcon). Если предмета нет в ItemIconAtlas, а выигранный
						// кейс живёт в CaseUiAtlas, берём иконку кейса, затем категорию,
						// иначе иконка пропадала бы вовсе (kind_case не существует).
						string itemSprite = IconName(r.Name);
						if (HasSprite(itemSprite))
						{
							icon = itemSprite;
							isKindIcon = false;
						}
						else
						{
							string cand = "case_" + c.Id.ToLowerInvariant();
							if (!HasUiSprite(cand)) cand = "kind_" + (r.Category ?? "missing");
							if (!HasUiSprite(cand)) cand = "kind_missing";
							icon = cand;
						}
						name = PlayerAccess.ItemName(r.Name);
						v1 = CaseOpeningService.DeliveredQuality > 0 ? CaseOpeningService.DeliveredQuality + " / " + c.QualityMax : "-";
						v2 = CaseOpeningService.DeliveredCount > 0 ? CaseOpeningService.DeliveredCount.ToString() : r.Count.ToString();
						v3 = PlayerAccess.Loc(string.IsNullOrEmpty(CaseOpeningService.DeliveryWhereKey) ? "casePlaceBag" : CaseOpeningService.DeliveryWhereKey);
						k2 = PlayerAccess.Loc("caseCount");
					}
					else if (r.Kind == "demolisher")
					{
						icon = "kind_demolisher";
						eyebrow = PlayerAccess.Loc("caseDemolisherRow");
						name = PlayerAccess.Loc("caseDemolisherJackpot");
						k1 = PlayerAccess.Loc("caseDemolisherRow");
						v1 = (CaseOpeningService.DemolisherSpawned > 0 ? CaseOpeningService.DemolisherSpawned : r.Count).ToString();
						k2 = PlayerAccess.Loc("caseCount");
						v2 = r.Count.ToString();
						k3 = PlayerAccess.Loc("caseResultPlaced");
						v3 = PlayerAccess.Loc("casePlaceNear");
					}
										else if (r.Kind == "skillpoints")
					{
						icon = "kind_sp";
						name = PlayerAccess.Loc("casePoints");
						v1 = "-";
						v2 = "+" + r.Count;
						v3 = PlayerAccess.Loc("casePlaceBag");
					}
					else if (r.Kind == "buff")
					{
						icon = "kind_buff";
						name = PlayerAccess.BuffName(r.Name);
						v1 = "-"; v2 = "1"; v3 = "-";
					}
					else if (r.Kind == "horde")
					{
						icon = "kind_horde";
						name = PlayerAccess.Loc("caseHorde");
						v1 = "-"; v2 = "1"; v3 = "-";
					}
					else if (CaseOpeningService.IsWorldReward(r))
					{
						// 2.5: выигран сундук, сейф, книга или AirDrop. Иконка из игры:
						// CustomIcon блока для контейнеров, иконка предмета для книги,
						// значок kind_airdrop из атласа мода для ящика с парашютом.
						if (r.Kind == "airdrop")
						{
							icon = "kind_airdrop";
							isKindIcon = true;
						}
						else
						{
							string sprite = RewardSprite(r);
							if (!string.IsNullOrEmpty(sprite) && HasSprite(sprite))
							{
								icon = sprite;
								isKindIcon = false;
							}
							else
							{
								string cand = "kind_" + (r.Category ?? "missing");
								if (!HasUiSprite(cand)) cand = "kind_missing";
								icon = cand;
							}
						}
						name = CaseOpeningService.WorldName(r);
						v1 = "-";
						v2 = CaseOpeningService.DeliveredCount > 0
							? CaseOpeningService.DeliveredCount.ToString() : "1";
						v3 = PlayerAccess.Loc(r.Kind == "book" && !string.IsNullOrEmpty(CaseOpeningService.DeliveryWhereKey)
							? CaseOpeningService.DeliveryWhereKey
							: r.Kind == "book" ? "casePlaceBag" : "casePlaceNear");
						k2 = PlayerAccess.Loc("caseCount");
					}
				}
				else
				{
					name = PlayerAccess.Loc("caseEmptyPool");
				}
			}
			catch { }

			// 2.5: отдельной строки бонуса нет. Приз на спине ровно один,
			// поэтому он и есть содержимое плашки: подпись, иконка и три факта.
			binds["rIcon"] = icon;
			// rItemOn/rKindOn решаются явно по ветке, а не по HasSprite(icon):
			// kind_* / case_* живут ТОЛЬКО в CaseUiAtlas и никогда в ItemIconAtlas,
			// поэтому опираться на HasSprite(finalIcon) нельзя: GetAtlasByName
			// возвращает атлас даже при отсутствии спрайта внутри.
			binds["rItemOn"] = isKindIcon ? "false" : "true";
			binds["rKind"] = isKindIcon ? icon : "kind_missing";
			binds["rKindOn"] = isKindIcon ? "true" : "false";
			binds["rEyebrow"] = eyebrow;
			binds["rName"] = name;
			binds["rK1"] = k1; binds["rV1"] = v1;
			binds["rK2"] = k2; binds["rV2"] = v2;
			binds["rK3"] = k3; binds["rV3"] = v3;
			binds["rStamp"] = stamp;
		}

		// «РЕДКИЙ КЕЙС» -> «РЕДКИЙ» для печати на плашке.
		private static string StripCaseSuffix(string tierName)
		{
			if (string.IsNullOrEmpty(tierName)) return "";
			int i = tierName.IndexOf(" КЕЙС", StringComparison.OrdinalIgnoreCase);
			return i > 0 ? tierName.Substring(0, i) : tierName;
		}

		private static string Plural(int n, string one, string few, string many)
		{
			int m10 = n % 10, m100 = n % 100;
			if (m10 == 1 && m100 != 11) return one;
			if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return few;
			return many;
		}

		public override bool GetBindingValueInternal(ref string _value, string _bindingName)
		{
			string v;
			// Движок может спросить биндинг раньше первого Update: считаем значения сами.
			if (binds.Count == 0) BuildValues();
			if (_bindingName != null && binds.TryGetValue(_bindingName, out v))
			{
				_value = v;
				return true;
			}
			// base.GetBindingValue(...) вызывать нельзя: это обёртка, она зовёт
			// виртуальный Internal и возвращается сюда (рекурсия, вылет на загрузке).
			// Прямой вызов базовой реализации безопасен и сохраняет ванильные
			// биндинги вроде {is_server}.
			return base.GetBindingValueInternal(ref _value, _bindingName);
		}
	}
}
