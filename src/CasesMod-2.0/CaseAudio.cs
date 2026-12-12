using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace CasesMod
{
	// Звук рулетки. Клипы лежат рядом с модом в Sounds/*.wav (PCM 16 бит):
	// игровые файлы не трогаем, звуковые группы игры и Harmony не нужны.
	//
	// Все методы молча выходят, если звук выключен в конфиге или клип не найден:
	// отсутствие wav не должно ломать открытие кейса.
	public static class CaseAudio
	{
		public const string Start = "spin_start";
		public const string Tick = "tick";
		public const string Stop = "spin_stop";
		public const string Win = "win";
		public const string Zombie = "zombie_jackpot";
		public const string Horde = "horde_jackpot";

		// Пауза между щелчками: лента в начале разгона проходит до 11 ячеек в
		// секунду, но при просадке кадров два щелчка в один кадр сливаются в треск.
		private const float TickGap = 0.032f;
		// Громкость щелчка относительно общего уровня: он звучит десятки раз за спин.
		private const float TickScale = 0.62f;

		private static readonly string[] Names = { Start, Tick, Stop, Win, Zombie, Horde };
		private static readonly Dictionary<string, AudioClip> Clips =
			new Dictionary<string, AudioClip>(StringComparer.OrdinalIgnoreCase);

		private static GameObject host;
		private static AudioSource source;
		private static bool ready;
		private static bool broken;
		private static float lastTick = -100f;
		private static int lastCell = -1;
		private static bool stopPlayed;

		public static bool Enabled = true;
		public static float Volume = 0.8f;

		public static bool Ready { get { return ready; } }
		public static int LoadedCount { get { return Clips.Count; } }

		// dir: корень мода (ModApi.ModPath). Вызывается один раз на InitMod.
		public static void Init(string dir)
		{
			if (broken) return;
			try
			{
				Enabled = CaseConfig.SoundEnabled;
				Volume = CaseConfig.SoundVolume;
				if (!Enabled)
				{
					Log.Out("[CasesMod][sound] выключен в конфиге");
					return;
				}
				if (GameManager.IsDedicatedServer)
				{
					Log.Out("[CasesMod][sound] выделенный сервер: звук не нужен");
					broken = true;
					return;
				}
				if (string.IsNullOrEmpty(dir))
				{
					Log.Out("[CasesMod][sound] каталог мода неизвестен: звук выключен");
					broken = true;
					return;
				}
				string sounds = Path.Combine(dir, "Sounds");
				if (!Directory.Exists(sounds))
				{
					Log.Out("[CasesMod][sound] нет папки " + sounds + ": звук выключен");
					broken = true;
					return;
				}

				host = new GameObject("CasesMod_Audio");
				UnityEngine.Object.DontDestroyOnLoad(host);
				source = host.AddComponent<AudioSource>();
				source.playOnAwake = false;
				source.loop = false;
				source.spatialBlend = 0f;
				source.volume = 1f;
				source.bypassEffects = true;
				source.bypassListenerEffects = true;
				source.bypassReverbZones = true;

				for (int i = 0; i < Names.Length; i++) Load(sounds, Names[i]);
				ready = Clips.Count > 0;
				Log.Out("[CasesMod][sound] загружено клипов: " + Clips.Count + " из " + Names.Length +
					", громкость " + Volume.ToString("0.00"));
				if (!ready) broken = true;
			}
			catch (Exception ex)
			{
				broken = true;
				Log.Out("[CasesMod][sound] Init: " + ex.GetType().Name + " " + ex.Message);
			}
		}

		private static void Load(string dir, string name)
		{
			try
			{
				string path = Path.Combine(dir, name + ".wav");
				if (!File.Exists(path))
				{
					Log.Out("[CasesMod][sound] нет файла " + name + ".wav");
					return;
				}
				AudioClip clip;
				if (!TryReadWav(path, name, out clip) || clip == null)
				{
					Log.Out("[CasesMod][sound] не разобрал " + name + ".wav");
					return;
				}
				Clips[name] = clip;
			}
			catch (Exception ex)
			{
				Log.Out("[CasesMod][sound] " + name + ": " + ex.GetType().Name + " " + ex.Message);
			}
		}

		// Разбор WAV своими руками: в игре нет публичного загрузчика файлов,
		// а AudioClip.Create принимает готовый массив сэмплов.
		private static bool TryReadWav(string path, string name, out AudioClip clip)
		{
			clip = null;
			byte[] bytes = File.ReadAllBytes(path);
			if (bytes.Length < 44) return false;
			if (bytes[0] != 'R' || bytes[1] != 'I' || bytes[2] != 'F' || bytes[3] != 'F') return false;
			if (bytes[8] != 'W' || bytes[9] != 'A' || bytes[10] != 'V' || bytes[11] != 'E') return false;

			int channels = 1, rate = 44100, bits = 16, format = 1;
			int dataOffset = -1, dataLength = 0;

			int p = 12;
			while (p + 8 <= bytes.Length)
			{
				string id = "" + (char)bytes[p] + (char)bytes[p + 1] + (char)bytes[p + 2] + (char)bytes[p + 3];
				int size = BitConverter.ToInt32(bytes, p + 4);
				int body = p + 8;
				if (size < 0 || body + size > bytes.Length) size = bytes.Length - body;
				if (id == "fmt " && size >= 16)
				{
					format = BitConverter.ToInt16(bytes, body);
					channels = BitConverter.ToInt16(bytes, body + 2);
					rate = BitConverter.ToInt32(bytes, body + 4);
					bits = BitConverter.ToInt16(bytes, body + 14);
				}
				else if (id == "data")
				{
					dataOffset = body;
					dataLength = size;
				}
				p = body + size + (size & 1);
			}

			if (dataOffset < 0 || channels < 1 || channels > 2 || rate < 8000 || bits != 16 || format != 1)
				return false;

			int frames = dataLength / (2 * channels);
			if (frames < 16) return false;

			float[] data = new float[frames * channels];
			for (int i = 0; i < data.Length; i++)
			{
				short s = BitConverter.ToInt16(bytes, dataOffset + i * 2);
				data[i] = s / 32768f;
			}
			clip = AudioClip.Create(name, frames, channels, rate, false);
			clip.SetData(data, 0);
			return true;
		}

		// ------------------------------------------------------------ события

		public static void Play(string name, float scale = 1f)
		{
			if (!ready || source == null) return;
			AudioClip clip;
			if (!Clips.TryGetValue(name, out clip) || clip == null) return;
			float v = Mathf.Clamp01(Volume * scale);
			if (v <= 0.001f) return;
			try { source.PlayOneShot(clip, v); }
			catch (Exception ex) { Log.Out("[CasesMod][sound] Play " + name + ": " + ex.Message); }
		}

		// Новый спин: сбрасываем счётчики, чтобы тики и финальный щелчок
		// не наследовались от предыдущего прокрута.
		public static void BeginSpin()
		{
			lastCell = -1;
			lastTick = -100f;
			stopPlayed = false;
		}

		// Финальный щелчок ровно один раз за спин: если выдача отложена
		// (игрока нет), кадр повторится и без флага щёлкало бы каждый кадр.
		public static void PlayReelStop()
		{
			if (stopPlayed) return;
			stopPlayed = true;
			Play(Stop, 0.9f);
		}

		// Тик на пересечении ячейки. Зовётся каждый кадр, пока идёт прокрут.
		public static void FollowReel(float reelPos)
		{
			if (!ready) return;
			int cell = Mathf.FloorToInt(reelPos);
			if (cell == lastCell) return;
			lastCell = cell;
			float now = Time.unscaledTime;
			if (now - lastTick < TickGap) return;
			lastTick = now;
			Play(Tick, TickScale);
		}

		// Исход спина: свой звук на каждый результат. Если клипа нет,
		// остаётся прежний ванильный сигнал, чтобы выигрыш не был беззвучным.
		public static void PlayOutcome(bool zombie, RewardDef reward)
		{
			if (zombie) { Play(Zombie, 1f); return; }
			if (reward != null && reward.Kind == "horde") { Play(Horde, 1f); return; }
			if (Clips.ContainsKey(Win)) { Play(Win, 1f); return; }
			FallbackWinSound();
		}

		private static void FallbackWinSound()
		{
			try
			{
				var p = PlayerAccess.Player;
				if (p == null) return;
				Audio.Manager.PlayInsidePlayerHead("levelupplayer", p.entityId);
			}
			catch (Exception ex) { Log.Out("[CasesMod][sound] фолбэк: " + ex.Message); }
		}

		// Обрывает всё, что играет: закрытие окна, отказ, выгрузка мира.
		public static void StopAll()
		{
			lastCell = -1;
			if (source == null) return;
			try { source.Stop(); }
			catch { }
		}

		public static void Dispose()
		{
			StopAll();
			try
			{
				if (host != null) UnityEngine.Object.Destroy(host);
			}
			catch { }
			host = null;
			source = null;
			Clips.Clear();
			ready = false;
			broken = true;
		}
	}
}
