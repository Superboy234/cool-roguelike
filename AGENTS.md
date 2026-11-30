# Repository Guidelines

## Project Structure & Module Organization
This is a Python terminal roguelike with Traditional Chinese interface text. Read `docs/PROJECT_GUIDE.md` for the architecture analysis and staged refactoring plan. Legacy gameplay files remain at the repository root:
- `main.py` configures the CLI; `rooms.py` dispatches rooms; `events.py` defines events.
- `combat.py` adapts battle rules to terminal interaction; `combat_sys.py` is a demo.
- Character, equipment, skill, and effect modules define gameplay rules.
- `ac_types.py`, `qte_test.py`, and `shm_timing.py` implement timing challenges. `qte_test.py` is runtime code, not an automated test suite.
- `utils.py` and `terminal_utils.py` provide display helpers. `meta.py` is a compatibility facade.

`roguelike/domain/` owns combat arithmetic, elements, status effects, progression, shops, and routes; `application/` owns lifecycle, settlement, and encounters; `infrastructure/` owns persistence and QTE input; `ui/` owns terminal screens. Domain code must not import higher layers or legacy gameplay. Events must not import `rooms`. Tests live in `tests/`; personal profiles live in `saves/`.

## Build, Test, and Development Commands
Run commands from the repository root using Python 3.10 or newer:
- `python -m venv .venv` — create a local environment; activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell.
- `python -m pip install -r requirements.txt` — install UI dependencies.
- `python main.py --slot demo --seed 42` — start with an isolated profile and reusable seed.
- `python qte_test.py` — open the interactive QTE demonstration.
- `python combat_sys.py` — run the standalone combat demonstration.
- `python -m unittest discover -s tests -v` — run regression tests.
- `python -m compileall -q -l .` and `python -m compileall -q roguelike tests` — check syntax.

No build pipeline is configured. QTE uses Windows `msvcrt` or POSIX cbreak/select through `qte_input.py`. Use a real terminal; redirected stdin fails explicitly. `python tests/manual_combat.py battle` runs a real-input battle without saving profiles.

## Coding Style & Naming Conventions
Use four-space indentation, `snake_case` functions and variables, `PascalCase` classes, and `UPPER_SNAKE_CASE` constants. Follow existing type hints and dataclasses. Preserve UTF-8 Traditional Chinese text and Rich markup. Keep balance changes in the relevant data tables. No formatter or linter is configured; avoid unrelated formatting changes.

## Testing Guidelines
Use standard-library `unittest` and `tests/test_<module>.py`; no coverage threshold is configured. Control randomness and isolate persistence in temporary directories. Cover legacy JSON compatibility and failure paths when changing storage. Manually exercise affected encounters and QTE ratings. Back up personal saves before gameplay checks. Keep balance changes separate from structural refactors.

Settlement must prepare rewards once and retry the same snapshot. Rendering must never trigger settlement. Propagate persistence errors; never replace an unreadable profile with empty progress.

Pass rolls into pure combat calculations. QTE timestamps use `perf_counter`; restore terminal mode and cursor on all exits. Menu inspection/cancellation must not advance turns.

Skills, relics, and turn progression belong in `domain/battle.py`. Terminal adapters submit `Action` objects and render drained `BattleEvent` values. Inject a random source for headless tests; the engine must never read input, print, or execute QTE.

## Commit & Pull Request Guidelines

No commit history exists yet. Use imperative subjects, such as `Fix poison damage calculation`. PRs should describe behavior changes, link relevant issues, and list validation. Include terminal screenshots for display changes. Exclude personal saves, backups, virtual environments, and bytecode caches.

## Player and Event Boundaries
Use domain.player.Player for headless clients. Root player.Player delegates interaction to ui/player.py. Inject growth choices and RNG in tests. BattleEvent carries kind/data only; ui/battle_events.py formats it. Status operations return structured events too. Keep payloads JSON-serializable.

## Exploration Boundaries
Use domain.exploration.ExplorationEngine with one injected Random per run. Rooms, events, rewards, factories, upgrades, battles, and QTEs share it. Rules yield requests; ui/exploration_driver.py answers and renders them. Keep input, print, Rich, and message templates out of rules. Root rooms/events and application/encounters are compatibility adapters. Close operations on interruption. Keep new tests focused on integrated scenarios.
