# Case Roulette

A CS2-style case roulette mod for 7 Days to Die (V3.3 / V3.4). Five tiers of cases and tokens, a native XUi window with sound, boosted gear, zombie jackpot and wandering horde.

Spin with a token via Use. Single player, host or dedicated server (same mod version on the server and on every client).

## What it does

- Five case tiers: Common, Uncommon, Rare, Legendary, Epic. Each tier has its own case and token.
- Native XUi window with tabs: Roulette, Contracts, Exchange, Collection, Statistics, Settings.
- Sound effects for spins, wins and jackpots.
- Boosted gear drops with magnitude stats.
- Zombie jackpot and wandering horde events from Epic cases.
- Contracts with progress tracking and rewards.
- Exchange system: tokens to cases, cases to next tier.
- Collection tracker for discovered rewards.
- Statistics: spins, tokens spent, cases spent, best drop, rare wins, dry streak, jackpots.
- UltraWide (21:9, 32:9) support: the roulette window is centered on any aspect ratio.
- Server-authoritative progress: progress is stored by Steam ID / Platform ID, not by character name.

## Requirements

- 7 Days to Die V3.3 or V3.4.
- .NET SDK for building (targets net48).
- The game must provide the referenced assemblies (Assembly-CSharp, NGUI, LogLibrary, UnityEngine modules, 0Harmony, and GearsAPI.dll in `src/CasesMod/ModFiles`).

## Build

```bash
cd src/CasesMod
dotnet build -c Debug -p:SevenDaysToDieDir="E:\\7 Days To Die"
```

The built DLL is `src/CasesMod/bin/Debug/net48/CasesMod.dll`. Copy it to `mod/Zzzzzzzzzzzzzzzz_CasesMod/CasesMod.dll`, then copy the folder `mod/Zzzzzzzzzzzzzzzz_CasesMod` into `E:\7 Days To Die\Mods\`.

## Project layout

```
src/CasesMod    C# mod source (net48) and build project
mod/...         Game resources for the ready mod (XML, XUi, localization, textures, sounds)
```

## Getting cases and tokens

Cases and tokens are crafted at a workbench, found in safes and buried treasure, or bought from traders.

## Screenshots

| Roulette result | Contracts |
|---|---|
| ![Roulette result](screenshots/01-roulette-result.jpg) | ![Contracts](screenshots/02-contracts.jpg) |

| Exchange | Collection |
|---|---|
| ![Exchange](screenshots/03-exchange.jpg) | ![Collection](screenshots/04-collection.jpg) |

| Statistics | Settings |
|---|---|
| ![Statistics](screenshots/05-statistics.jpg) | ![Settings](screenshots/06-settings.jpg) |

![Roulette open](screenshots/07-roulette-open.jpg)

## License

Case Roulette Proprietary License, see [LICENSE](LICENSE).

All Rights Reserved. Copyright (c) 2026 r3bels.