<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/hero-dark.webp">
  <img src="docs/media/hero-light.webp" width="100%" alt="Cool Roguelike (Abyss Expedition): combat timing bars stacked into a pit with the gold target zone down the middle and the prompt &quot;Catch the moment!&quot; beside the top bar. Rooms of floors 2 to 5 are listed on the left, deeper floors as coloured marks. Tagline: 100-floor dungeon, timing combat, permanent progression.">
</picture>

<sub>Rooms shown come from an automated demo run (seed 42); the pit is an illustration.</sub>

[繁體中文](README.md) | **English**

# Abyss Expedition · Cool Roguelike

[![GitHub Release](https://img.shields.io/github/v/release/Superboy234/cool-roguelike)](https://github.com/Superboy234/cool-roguelike/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Rich TUI](https://img.shields.io/badge/UI-Rich%20TUI-1F6FEB)
![Platform Windows](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078D6)

A terminal-based **Python Roguelike** (`深淵遠征 · Cool Roguelike`) with a Traditional Chinese TUI built on **Rich**. Explore procedurally branched dungeon routes, time real-time **QTE (Action Command)** strikes in turn-based RPG combat, build across 6 distinct classes with equipment forging and 2-piece set bonuses, and climb toward Floor 100 with permanent meta-progression. Powered by a zero-terminal-dependency **headless combat and exploration engine**, with standalone portable **Windows x64** builds available.

> **Note on in-game language**: The interactive terminal UI, narrative events, and item text are written in Traditional Chinese (`繁體中文`). The domain engine architecture, tests, and CLI flags are straightforward to read and reuse from Python.

<a href="docs/media/promo.mp4"><img src="docs/media/promo-preview.webp" width="100%" alt="Animated preview: a dot sweeps across a timing bar, Enter is pressed in the gold zone, and the bar unfolds into a hundred-floor pit. The camera passes four skill challenges (charge, mash, balance, path), then falls to floor 100."></a>

<sub>Click for the full film with sound. Combat, skills and the 100-floor route are edited from two automated demo runs (seed 42) and skill demos; timing bars and some HP bars are redrawn from the game's code, and the pit is an illustration.</sub>

## Table of Contents

- [Features](#features)
- [Quick Start](#quick-start)
- [Controls & Gameplay](#controls--gameplay)
- [Classes & Equipment Sets](#classes--equipment-sets)
- [Architecture & Headless Engine](#architecture--headless-engine)
- [Development, Testing & Windows Packaging](#development-testing--windows-packaging)
- [FAQ](#faq)
- [Further Documentation](#further-documentation)
- [License](#license)

## Features

- **100-Floor Procedural Dungeon**: Each floor spans 4 branching rooms plus a floor-end rest decision, with boss encounters every 5 floors up to Floor 100. Room types include normal monsters, elites, campfires, treasure chests, rare treasure chests, shops, traps, bosses, and 8 multi-choice random events (Mysterious Altar, Wandering Traveler, Cursed Pages, Forgotten Fountain, Abandoned Armory, Gambling Imp, Collapsed Tunnel, and Glowing Mushrooms).
- **Turn-Based Combat + Real-Time Terminal QTE**: Real-time `Enter`-timed Action Commands cover single, double, chain, parry, charge, mash, shrinking focus, balance, intercept, path, cover, and multi-stage composite skill QTEs. Combat also features 6 elements with weakness multipliers (`physical`, `fire`, `ice`, `poison`, `holy`, `shadow`), skill cooldowns, status effects, and relics.
- **6 Distinct Classes**: Warrior, Ranger, Mage, Assassin, Paladin, and Necromancer each feature tailored base stats, level-up growth multipliers (`growth_rates`), starting equipment/skills, and class passive relics.
- **Equipment Affixes, Forging & Set Bonuses**: 8 rarity tiers (`Garbage` to `Mythic`) with random affixes; in-run inventory comparison, manual equipment swapping, salvaging gear into forging materials, campfire forging up to `+5`, selling inventory gear at shops (entering with 0 gold is allowed when carrying gear), and 4 two-piece equipment sets.
- **Meta-Progression & Achievements**: Spend soul shards in the permanent Meta Shop for baseline stat upgrades, extra level-up talent choices, 13 stackable/capped permanent relics, and class unlocks, paired with 11 achievements and automatic job-achievement syncing for legacy v3 profiles.
- **Save Slots, Deterministic Seeds & Mid-Run Checkpoints**: Isolated save slots (`--slot`), reusable numeric or text RNG seeds (`--seed`), route history logs, safe mid-run checkpoint suspend/resume (`saves/run_<slot>.json`), plus backup-before-write, atomic file replacement, and retryable settlement saving.
- **Headless Clean Architecture**: `roguelike/domain/` has zero terminal or Rich imports. Both `BattleEngine` and the generator-driven `ExplorationEngine` exchange structured actions, requests, and events, enabling automated tests or alternate frontends.

## Quick Start

### Option 1: Portable Windows x64 Executable (Recommended)

1. Download the latest Windows x64 ZIP (`cool-roguelike-windows-x64.zip`) or standalone `CoolRoguelike.exe` (with `SHA256SUMS.txt`) from [GitHub Releases](https://github.com/Superboy234/cool-roguelike/releases).
2. Extract the archive to a writable directory and double-click `CoolRoguelike.exe`. Python and all runtime dependencies are bundled—no separate Python installation is required.
3. Windows 10/11 x64 with Windows Terminal or PowerShell is recommended. Saves are stored in a `saves/` folder next to the `.exe`; keep this folder when updating. See [docs/WINDOWS_README.txt](docs/WINDOWS_README.txt) (Traditional Chinese) for portable-build notes.

### Option 2: Run from Source (Python 3.10+)

Requires **Python 3.10+** and `rich>=13,<15`. On Windows, run in PowerShell or Windows Terminal—QTE input requires an interactive terminal (TTY).

```powershell
git clone https://github.com/Superboy234/cool-roguelike.git
cd cool-roguelike
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --slot demo --seed 42
```

On macOS/Linux, run the same commands with `.venv/bin/python`. Note that the POSIX real-time QTE input backend (`cbreak`/`select`) has not yet been hardware-verified on macOS/Linux.

### CLI Options

Supported by both `main.py` and `CoolRoguelike.exe`:

| Flag | Default | Description |
| --- | --- | --- |
| `--slot <name>` | `default` | Isolated save slot name (alphanumeric, `_`, `-`) |
| `--seed <value>` | Random | Run seed; ASCII digits reuse the numeric seed directly, text hashes via CRC32 |
| `--save-dir <dir>` | `saves` (`<exe_dir>/saves` for portable EXE) | Directory for profile and checkpoint JSON files |
| `--debug` | Off | Print full traceback if an exploration error occurs |
| `--help` | — | Display CLI usage help |

```powershell
python main.py --help
python main.py --slot another --save-dir saves --debug
.\CoolRoguelike.exe --slot demo --seed 42
```

## Controls & Gameplay

### Exploration, Inventory, Campfire & Shop

| Context | Key | Action |
| --- | --- | --- |
| Route selection | Number / `Enter` | Choose the next room |
| Route selection | `M` | Open character status, forging materials, and set bonuses (inside `M`: `I` compare inventory, `E` swap gear, `D` salvage gear into forging materials) |
| Route selection | `P` / `H` / `?` | Drink potion / view route history / show help |
| Route / floor rest | `S` | Suspend run to checkpoint (`saves/run_<slot>.json`) and exit safely |
| Route / floor rest | `Q` | Retreat and settle run rewards immediately |
| Campfire | `1` / `2` / `3` | Rest or pick `3` to forge and upgrade equipped weapon/armor/trinket (up to `+5`) |
| Shop | Number / `S` / `0` | Buy items, press `S` to sell inventory equipment (accessible even with 0 gold if carrying gear), `0` to leave |

### Combat & QTE

| Key | Action | Details |
| --- | --- | --- |
| `A` | Attack | Triggers QTE timing and applies active enchantment or weapon element multipliers |
| `S` | Skill | Cast learned skills with skill-specific QTE sequences and cooldowns |
| `D` | Defend | Reduce incoming enemy damage |
| `H` | Heal | Consume a potion to restore HP |
| `I` | Inspect | Inspect enemy stats and elemental affinities without consuming a turn or ticking poison/cooldowns |
| `R` | Escape | Attempt to flee (disabled for bosses and certain encounters) |
| `Enter` | QTE Input | Press `Enter` in the target zone during real-time Action Commands |

### Persistence & Checkpoints

- Permanent profiles live in `saves/profile_<slot>.json`; active mid-run checkpoints live separately in `saves/run_<slot>.json` (saved via `S` before route selection or at floor rest, and cleared automatically once settlement succeeds). Neither is tracked in Git.
- Saves create a backup before atomic replacement. If disk persistence fails with `OSError`, press `R` to retry saving the exact same prepared settlement snapshot without double-granting rewards.

## Classes & Equipment Sets

### Six Playable Classes

| Class | ID | Unlock Condition | Playstyle | Growth Multipliers (HP / ATK / DEF) |
| --- | --- | --- | --- | --- |
| Warrior (`戰士`) | `warrior` | Default | High HP & defense frontliner with Longsword, Iron Armor, and Iron Heart | 1.2 / 1.0 / 1.2 |
| Ranger (`遊俠`) | `ranger` | Reach Floor 5 | High speed & crit skirmisher with Hunter Bow and Lucky Charm | 0.8 / 1.2 / 0.8 |
| Mage (`法師`) | `mage` | Reach Floor 10 | Glass-cannon skill burst with Ancient Tome (extra upgrade talent choices) | 0.7 / 1.3 / 0.7 |
| Assassin (`刺客`) | `assassin` | Meta Shop | Peak speed & critical burst with Assassin Dagger and Shadow Ring | 0.8 / 1.4 / 0.6 |
| Paladin (`聖騎`) | `paladin` | Meta Shop | Tanky sustain & thorns specialist with 2× Iron Heart and 3 starting skills | 1.3 / 0.9 / 1.3 |
| Necromancer (`死靈法師`) | `necromancer` | Meta Shop | Highest ATK growth, trading life energy via Soul Blast & Soul Collector | 0.6 / 1.5 / 0.6 |

### Four 2-Piece Set Bonuses

| Set Name | ID | 2-Piece Resonance Effect |
| --- | --- | --- |
| Crusader (`聖殿騎士`) | `crusader` | DEF `+3`, Max HP `+25`, Thorns `+3` |
| Shadow Stalker (`暗影行者`) | `shadow_stalker` | Crit Rate `+8%`, Crit Multiplier `+0.2`, Evasion `+5%`, unlocks Dodge Counter (`殘影反擊`) |
| Arcane Scholar (`奧術學者`) | `arcane_scholar` | ATK multiplier `×1.15`, Crit Rate `+6%`, Luck `+0.05` |
| Thorn Guard (`荊棘衛士`) | `thorn_guard` | Thorns `+6`, DEF `+2`, Max HP `+15` |

## Architecture & Headless Engine

The codebase enforces strict layering where `roguelike/domain/` never imports terminal modules, Rich, or legacy root wrappers:

| Directory / File | Responsibility |
| --- | --- |
| `roguelike/domain/` | Pure domain rules & models: player, 6 classes, equipment/sets, elements, skills, talents, status effects, headless `BattleEngine`, `ExplorationEngine`, rooms, 8 events, rewards, and meta progression |
| `roguelike/application/` | Run lifecycle (`RunState`, `RunSnapshot`, `play_run`) and idempotent retryable `RunSettlement` |
| `roguelike/infrastructure/` | JSON profile storage (`profiles.py`), independent checkpoints (`run_checkpoints.py`), Windows `msvcrt` / POSIX `cbreak` QTE input, and scoped QTE RNG |
| `roguelike/ui/` | Rich terminal views, interactive exploration driver, job/inventory displays, Meta Shop, and message formatting |
| `main.py` / `windows_entry.py` | CLI composition root and portable Windows entry point (resolves default `saves/` next to the `.exe`) |
| `scripts/` | PyInstaller packaging (`build_windows.ps1`) and isolated no-Python-PATH smoke tests (`smoke_windows.py`) |
| `tests/` | 90 automated unit/integration/isolation tests plus interactive manual verification (`tests/manual_combat.py`) |

`ExplorationEngine` is implemented as a generator protocol yielding `Notice`, `RouteChoice`, `Choice`, `Pause`, `UpgradeChoice`, `BattleRequest`, `RoomResolved`, `FloorChoice`, and `BattleEvent`, while `BattleEngine` processes structured `Action` objects and emits `BattleEvent` records. Both share a single explicit `random.Random(seed)` instance. See [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md) for full contracts.

## Development, Testing & Windows Packaging

Run the full automated test suite (90 tests), bytecode compilation checks, and interactive manual verification:

```powershell
python -X utf8 -m unittest discover -s tests -q
python -m compileall -q -l .
python -m compileall -q roguelike tests scripts
python -X utf8 tests/manual_combat.py full
```

Build the standalone portable Windows x64 executable (installs `pyinstaller==6.22.3` from `requirements-build.txt`):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1
```

Build artifacts (`CoolRoguelike.exe`, `cool-roguelike-windows-x64.zip`, and `SHA256SUMS.txt`) are generated in `artifacts/windows/` (gitignored). Because this is a console TUI application, `--console` must remain enabled.

## FAQ

<details>
<summary>Why does Windows SmartScreen warn about an "Unknown Publisher" for <code>CoolRoguelike.exe</code>?</summary>

The portable executable is an unsigned personal open-source build. You can verify its integrity against the `SHA256SUMS.txt` file attached to each GitHub Release, or run directly from source with your own Python installation.
</details>

<details>
<summary>Why do QTE prompts fail when stdin is redirected or run inside a non-interactive console?</summary>

Real-time QTE timing requires an interactive TTY to poll raw keystrokes accurately. When stdin is non-interactive, the QTE backend fails fast with an explicit error instead of hanging. Launch the game in Windows Terminal, PowerShell, or Command Prompt.
</details>

<details>
<summary>Does reusing the same <code>--seed</code> always replay an identical run?</summary>

Routes, events, shop stock, enemies, affixes, drops, and QTE physics parameters all share one seeded `random.Random` instance. A run replays identically when given the same seed, choices, and QTE ratings; different real-time keypress timings change combat outcomes.
</details>

<details>
<summary>What is the difference between pressing <code>S</code> (checkpoint) and <code>Q</code> (retreat)?</summary>

Pressing `S` at route selection or floor rest snapshots the current `RunState`, player, and RNG state to `saves/run_<slot>.json` without settling the run, letting you resume next launch. Pressing `Q` ends the run immediately, awards soul shards and profile stats, and clears any active checkpoint.
</details>

<details>
<summary>Does it run on macOS or Linux?</summary>

The game uses Python 3.10+ and Rich with a POSIX `cbreak`/`select` QTE input backend, so it can be launched via `.venv/bin/python main.py`. However, end-to-end gameplay verification has so far been performed on Windows 10/11 only; POSIX terminals have not been tested on real hardware yet.
</details>

<details>
<summary>How do I keep my progress when upgrading the portable Windows build?</summary>

Extract the new release to a writable folder rather than running inside the ZIP archive, and keep or copy the `saves/` folder beside `CoolRoguelike.exe`. Existing profiles remain compatible across updates.
</details>

## Further Documentation

- [Windows Portable Guide (Traditional Chinese) — docs/WINDOWS_README.txt](docs/WINDOWS_README.txt)
- [Architecture & Engine Contracts (Traditional Chinese) — docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md)
- [Contribution Guidelines — AGENTS.md](AGENTS.md)
- [Agent Handoff Prompt — docs/AGENT_HANDOFF.md](docs/AGENT_HANDOFF.md)

## License

This project is licensed under the [MIT License](LICENSE).
