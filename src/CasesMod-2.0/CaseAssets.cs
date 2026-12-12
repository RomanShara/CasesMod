using System;
using System.Collections.Generic;
using UnityEngine;

namespace CasesMod
{
	// Загрузка и кэш текстур интерфейса.
	public static class CaseAssets
	{
		// --- одиночные элементы ---
		public static Texture2D Background;     // bg_casino.png
		public static Texture2D Pointer;        // pointer.png
		public static Texture2D CardSlot;       // card_slot.png  (подложка карточки)
		public static Texture2D MagStar;        // magstar.png    (знак Magnitude Stats)
		public static Texture2D StripFrame;     // strip_frame.png
		public static Texture2D StripGlow;      // strip_glow.png (свечение при вращении)
		public static Texture2D WinHighlight;   // win_highlight.png
		public static Texture2D MissingIcon;    // icons/icon_missing.png

		// --- наборы по тиру (индекс 0..4 = тир 1..5) ---
		private static readonly Texture2D[] caseImg = new Texture2D[5];
		private static readonly Texture2D[] tokenImg = new Texture2D[5];
		private static readonly Texture2D[] frameImg = new Texture2D[5];
		private static readonly Texture2D[] panelImg = new Texture2D[5];

		// --- фоны строк кейса: normal / selected / locked ---
		private static readonly Dictionary<string, Texture2D> rows = new Dictionary<string, Texture2D>();

		// --- состояния кнопок: "normal"/"hover"/"active" и "accent_*" ---
		private static readonly Dictionary<string, Texture2D> buttons = new Dictionary<string, Texture2D>();

		private static readonly Dictionary<string, Texture2D> kindIcons = new Dictionary<string, Texture2D>();
		private static readonly Dictionary<string, IconRef> itemIcons = new Dictionary<string, IconRef>();
		private static bool loaded;

		private struct IconRef
		{
			public Texture tex;
			public Rect uv;
			public bool ok;
		}

		private static string ModDir()
		{
			try { return System.IO.Path.GetDirectoryName(typeof(CaseAssets).Assembly.Location); }
			catch { return null; }
		}

		public static void EnsureLoaded()
		{
			if (loaded) return;
			loaded = true;
			string dir = ModDir();
			if (dir == null) { Log.Out("[CasesMod][assets] каталог мода не определён"); return; }
			string t = System.IO.Path.Combine(dir, "Textures");

			Background = LoadPng(System.IO.Path.Combine(t, "bg_casino.png"));
			Pointer = LoadPng(System.IO.Path.Combine(t, "pointer.png"));
			CardSlot = LoadPng(System.IO.Path.Combine(t, "card_slot.png"));
			MagStar = LoadPng(System.IO.Path.Combine(t, "magstar.png"));
			StripFrame = LoadPng(System.IO.Path.Combine(t, "strip_frame.png"));
			StripGlow = LoadPng(System.IO.Path.Combine(t, "strip_glow.png"));
			WinHighlight = LoadPng(System.IO.Path.Combine(t, "win_highlight.png"));

			// имена файлов совпадают с CaseCatalog.TierIds в нижнем регистре
			for (int i = 0; i < CaseCatalog.Count && i < 5; i++)
			{
				string r = CaseCatalog.TierIds[i].ToLowerInvariant();
				caseImg[i] = LoadPng(System.IO.Path.Combine(t, "cases", "case_" + r + ".png"));
				tokenImg[i] = LoadPng(System.IO.Path.Combine(t, "tokens", "token_" + r + ".png"));
				frameImg[i] = LoadPng(System.IO.Path.Combine(t, "frames", "frame_" + r + ".png"));
				panelImg[i] = LoadPng(System.IO.Path.Combine(t, "panels", "panel_" + r + ".png"));
			}

			foreach (var st in new[] { "normal", "selected", "locked" })
			{
				var tex = LoadPng(System.IO.Path.Combine(t, "rows", "row_" + st + ".png"));
				if (tex != null) rows[st] = tex;
			}

			foreach (var st in new[] { "normal", "hover", "active" })
			{
				var tex = LoadPng(System.IO.Path.Combine(t, "buttons", "btn_" + st + ".png"));
				if (tex != null) buttons[st] = tex;
				var acc = LoadPng(System.IO.Path.Combine(t, "buttons", "btn_accent_" + st + ".png"));
				if (acc != null) buttons["accent_" + st] = acc;
			}

			string icons = System.IO.Path.Combine(t, "icons");
			foreach (var k in new[] { "weapon", "tool", "armor", "ammo", "consumable", "mod", "resource", "sp", "buff", "zombie", "horde", "demolisher", "missing" })
			{
				var tex = LoadPng(System.IO.Path.Combine(icons, "icon_" + k + ".png"));
				if (tex != null) kindIcons[k] = tex;
			}
			Texture2D miss;
			if (kindIcons.TryGetValue("missing", out miss)) MissingIcon = miss;

			Log.Out("[CasesMod][assets] bg=" + (Background != null) + " cardSlot=" + (CardSlot != null) +
				" magstar=" + (MagStar != null) + " strip=" + (StripFrame != null) + " win=" + (WinHighlight != null) +
				" cases=" + CountNonNil(caseImg) + "/5 tokens=" + CountNonNil(tokenImg) + "/5 frames=" + CountNonNil(frameImg) +
				"/5 panels=" + CountNonNil(panelImg) + "/5 rows=" + rows.Count + "/3 buttons=" + buttons.Count + "/6 kindIcons=" + kindIcons.Count);
		}

		private static int CountNonNil(Texture2D[] a)
		{
			int n = 0;
			foreach (var x in a) if (x != null) n++;
			return n;
		}

		private static Texture2D LoadPng(string path)
		{
			try
			{
				if (string.IsNullOrEmpty(path) || !System.IO.File.Exists(path)) return null;
				var tex = new Texture2D(2, 2, TextureFormat.ARGB32, false);
				if (!tex.LoadImage(System.IO.File.ReadAllBytes(path))) { UnityEngine.Object.Destroy(tex); return null; }
				tex.filterMode = FilterMode.Bilinear;
				// Clamp обязателен: рамки и кнопки рисуются через border/срезы,
				// при Wrap текстура «заворачивается» и портит углы.
				tex.wrapMode = TextureWrapMode.Clamp;
				return tex;
			}
			catch (Exception ex) { Log.Out("[CasesMod][assets] не загружен " + path + ": " + ex.Message); return null; }
		}

		// --- доступ к наборам ---
		private static Texture2D At(Texture2D[] arr, int tier)
		{
			int i = tier - 1;
			return (i < 0 || i >= arr.Length) ? null : arr[i];
		}

		public static Texture2D CaseImage(int tier) { return At(caseImg, tier); }
		public static Texture2D TokenImage(int tier) { return At(tokenImg, tier); }
		public static Texture2D RarityFrame(int tier) { return At(frameImg, tier); }
		public static Texture2D RarityPanel(int tier) { return At(panelImg, tier); }

		// state: "normal" | "selected" | "locked"
		public static Texture2D Row(string state)
		{
			Texture2D t;
			return (state != null && rows.TryGetValue(state, out t)) ? t : null;
		}

		// state: "normal" | "hover" | "active"; accent=true: красная кнопка действия
		public static Texture2D Button(string state, bool accent)
		{
			Texture2D t;
			if (accent && buttons.TryGetValue("accent_" + state, out t)) return t;
			if (buttons.TryGetValue(state, out t)) return t;
			return null;
		}

		public static Texture2D KindIcon(string kind)
		{
			if (string.IsNullOrEmpty(kind)) return MissingIcon;
			Texture2D t;
			if (kindIcons.TryGetValue(kind, out t)) return t;
			return MissingIcon;
		}

		// Реальная иконка предмета из игрового атласа. Никаких подстановок
		// «похожего» предмета: нет точной иконки: вернём false и нарисуем заглушку.
		public static bool TryGetItemIcon(string itemName, out Texture tex, out Rect uv)
		{
			tex = null;
			uv = default(Rect);
			if (string.IsNullOrEmpty(itemName)) return false;
			try
			{
				IconRef r;
				if (itemIcons.TryGetValue(itemName, out r)) { tex = r.tex; uv = r.uv; return r.ok; }

				r = new IconRef();
				string sprite = itemName;
				try
				{
					var ic = ItemClass.GetItemClass(itemName, false);
					if (ic != null && ic.CustomIcon != null && !string.IsNullOrEmpty(ic.CustomIcon.Value))
						sprite = ic.CustomIcon.Value;
				}
				catch (Exception ex) { Log.Out("[CasesMod][assets] класс иконки " + itemName + ": " + ex.GetType().Name); }

				var atl = ResolveAtlas(sprite) ?? (sprite != itemName ? ResolveAtlas(itemName) : null);
				if (atl != null)
				{
					UISpriteData sd = null;
					try { sd = atl.GetSprite(sprite); } catch { }
					if (sd == null && sprite != itemName) { try { sd = atl.GetSprite(itemName); } catch { } }
					Texture atex = null;
					try { atex = atl.texture; } catch { }
					if (sd != null && atex != null && atex.width > 0 && atex.height > 0)
					{
						float w = atex.width, h = atex.height;
						float x0 = (sd.x + sd.paddingLeft) / w;
						float y1 = 1f - (sd.y + sd.paddingTop) / h;
						float ww = (sd.width - sd.paddingLeft - sd.paddingRight) / w;
						float hh = (sd.height - sd.paddingBottom - sd.paddingTop) / h;
						if (ww > 0f && hh > 0f)
						{
							r.tex = atex;
							r.uv = new Rect(x0, y1 - hh, ww, hh);
							r.ok = true;
						}
					}
				}
				if (!r.ok) Log.Out("[CasesMod][assets] иконка не найдена: " + itemName + " (sprite " + sprite + ")");
				itemIcons[itemName] = r;
				tex = r.tex; uv = r.uv;
				return r.ok;
			}
			catch { return false; }
		}

		private static INGUIAtlas ResolveAtlas(string spriteName)
		{
			try
			{
				var ui = LocalPlayerUI.GetUIForPrimaryPlayer();
				var xui = ui != null ? ui.xui : null;
				if (xui == null) return null;
				return xui.GetAtlasByName("ItemIconAtlas", spriteName);
			}
			catch { return null; }
		}

		// Освобождаем только собственные текстуры мода.
		public static void DisposeOwn()
		{
			try
			{
				foreach (var kv in kindIcons) if (kv.Value != null) UnityEngine.Object.Destroy(kv.Value);
				kindIcons.Clear();
				foreach (var kv in buttons) if (kv.Value != null) UnityEngine.Object.Destroy(kv.Value);
				buttons.Clear();
				foreach (var kv in rows) if (kv.Value != null) UnityEngine.Object.Destroy(kv.Value);
				rows.Clear();
				for (int i = 0; i < 5; i++)
				{
					Destroy(caseImg[i]); Destroy(tokenImg[i]); Destroy(frameImg[i]); Destroy(panelImg[i]);
					caseImg[i] = tokenImg[i] = frameImg[i] = panelImg[i] = null;
				}
				Destroy(Background); Destroy(Pointer);
				Destroy(CardSlot); Destroy(MagStar); Destroy(StripFrame); Destroy(StripGlow); Destroy(WinHighlight);
				Background = Pointer = null;
				CardSlot = MagStar = StripFrame = StripGlow = WinHighlight = null;
				MissingIcon = null;
				itemIcons.Clear();
				loaded = false;
				Log.Out("[CasesMod][assets] ресурсы мода освобождены");
			}
			catch (Exception ex) { Log.Out("[CasesMod][assets] DisposeOwn: " + ex.Message); }
		}

		private static void Destroy(Texture2D t)
		{
			if (t != null) UnityEngine.Object.Destroy(t);
		}
	}
}
