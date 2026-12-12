# Case Roulette

A CS2-style case roulette mod for 7 Days to Die (V3.3 / V3.4). Five tiers of cases and tokens, a casino-style native XUi window with sound, boosted gear, zombie jackpot and wandering horde.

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

## Screenshots

| Roulette | Result |
|---|---|
| ![Roulette](docs/screenshots/01-roulette.png) | ![Result](docs/screenshots/02-result.png) |

| Contracts | Exchange |
|---|---|
| ![Contracts](docs/screenshots/03-contracts.png) | ![Exchange](docs/screenshots/04-exchange.png) |

| Collection | Statistics |
|---|---|
| ![Collection](docs/screenshots/05-collection.png) | ![History](docs/screenshots/06-history.png) |

| Settings |
|---|
| ![Settings](docs/screenshots/07-settings.png) |

## Requirements

- 7 Days to Die V3.3 or V3.4.
- .NET SDK for building (targets net48).
- Python 3 for helper scripts.

## Build

```
cd src/CasesMod-2.0
dotnet build -c Debug -p:SevenDaysToDieDir="E:\\7 Days To Die"
```

Run static checks:

```
py -3 scripts/check_mod_static.py
```

Deploy:

```
py -3 scripts/deploy_mod.py --no-build
```

## Project layout

```
src/CasesMod          C# mod source (net48)
src/CasesMod-2.0      active development version
scripts               build, deploy, static checks, generators
docs                  documentation, audits, screenshots
nexus                 Nexus store page text and images
tests                 unit tests (CaseProgress)
tools                 helper scripts
```

## Getting cases and tokens

Cases and tokens are crafted at a workbench, found in safes and buried treasure, or bought from traders. See [GETTING-CASES-AND-TOKENS.md](docs/GETTING-CASES-AND-TOKENS.md) for details.

## License

Case Roulette Proprietary License, see [LICENSE](LICENSE).

All Rights Reserved. Copyright (c) 2026 r3bels.