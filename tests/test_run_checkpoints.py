"""Integrated verification for run checkpoints, resume determinism, mid-room kills, and inventory UI."""
from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import asdict
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rich.console import Console

from player import Player as InteractivePlayer
from roguelike.application.session import RunSettlement, RunState, play_run
from roguelike.domain.battle import Action
from roguelike.domain.enemies import Enemy
from roguelike.domain.equipment import BASIC_ARMORS, BASIC_WEAPONS, Equipment, Slot, Stats, Tier
from roguelike.domain.exploration_types import (
    BattleRequest, Choice, FloorChoice, Notice, RoomResolved, RouteChoice, UpgradeChoice,
)
from roguelike.domain.player import Player as DomainPlayer
from roguelike.domain.progression import Profile
from roguelike.domain.rooms import RoomType
from roguelike.infrastructure.profiles import ProfileManager
from roguelike.infrastructure.run_checkpoints import (
    RunCheckpointLoadError, RunCheckpointManager, RunCheckpointSaveError,
)
import utils


def _make_strong_player() -> DomainPlayer:
    player = DomainPlayer("續玩測試者", 10000, 9000, 500, 100)
    player.gold = 300
    player.equip(BASIC_WEAPONS[0])
    player.equip(BASIC_ARMORS[0])
    player.inventory.append(BASIC_WEAPONS[1])
    player.add_skill("double_slash")
    player.add_relic("soul_collector", 2)
    return player


def _drive_floor_headless(state: RunState, *, suspend_at_route=None, suspend_at_floor_end=None, quit_at_floor_end=None):
    resume_floor_end = state.checkpoint_phase == "floor_end"
    start_step = max(1, state.step) if state.step else 1
    initial_options = list(state.pending_options) if (not resume_floor_end and state.pending_options) else None
    state.pending_options = []
    state.checkpoint_phase = "route"
    operation = state.exploration.floor(
        state.floor, 4, 100,
        start_step=start_step,
        initial_options=initial_options,
        resume_floor_end=resume_floor_end,
    )
    answer = None
    trace = []
    try:
        while True:
            try:
                request = operation.send(answer)
            except StopIteration as done:
                return done.value, trace
            answer = None
            if isinstance(request, Notice):
                trace.append(asdict(request))
            elif isinstance(request, Choice):
                answer = "0" if request.prompt.kind == "shop_choice" else "1"
                if request.valid is not None and answer not in request.valid:
                    answer = request.default or sorted(request.valid)[0]
            elif isinstance(request, UpgradeChoice):
                answer = 0
            elif isinstance(request, BattleRequest):
                battle = request.engine
                for _ in range(1000):
                    battle.begin_turn()
                    if battle.outcome:
                        break
                    target = next(i for i, enemy in enumerate(battle.enemies) if enemy.is_alive())
                    battle.act(Action("attack", target, qte={"rating": "perfect"}))
                answer = battle.outcome
                trace.extend(asdict(event) for event in battle.drain_events())
            elif isinstance(request, RouteChoice):
                state.step = request.step
                state.checkpoint_phase = "route"
                state.pending_options = list(request.options)
                if suspend_at_route == (request.floor, request.step):
                    answer = "suspend"
                else:
                    trace.append({"route": [r.name for r in request.options], "floor": request.floor, "step": request.step})
                    state.pending_options = []
                    answer = 0
            elif isinstance(request, RoomResolved):
                state.step = request.step
                state.record_room(request.room, request.kills)
                trace.append({"resolved": request.room.name, "kills": request.kills})
            elif isinstance(request, FloorChoice):
                state.checkpoint_phase = "floor_end"
                state.pending_options = []
                if suspend_at_floor_end == request.floor:
                    answer = "suspend"
                elif quit_at_floor_end == request.floor:
                    answer = "quit"
                else:
                    answer = "complete"
    finally:
        operation.close()


class RunCheckpointIntegrationTests(unittest.TestCase):
    def test_checkpoint_resume_matches_continuous_run_for_route_and_floor_end(self):
        original_global_rng = random.getstate()
        with tempfile.TemporaryDirectory() as directory:
            checkpoints = RunCheckpointManager(directory, "det")
            with patch("builtins.input", side_effect=AssertionError), \
                 patch("builtins.print", side_effect=AssertionError), \
                 patch("random.random", side_effect=AssertionError), \
                 patch("random.choice", side_effect=AssertionError):
                # Continuous baseline across floors 1 and 2, ending on floor 2 FloorChoice.
                baseline = RunState(_make_strong_player(), seed=777)
                baseline_trace = []

                def run_baseline(run):
                    outcome, events = _drive_floor_headless(run, quit_at_floor_end=2)
                    baseline_trace.extend(events)
                    return outcome

                play_run(baseline, run_baseline)
                self.assertEqual(baseline.end_reason, "quit")

                # Resumed run: suspend at (floor 1, step 3 RouteChoice), then again at floor 1 FloorChoice.
                state = RunState(_make_strong_player(), seed=777)
                leg1_trace = []

                def leg1(run):
                    outcome, events = _drive_floor_headless(run, suspend_at_route=(1, 3))
                    leg1_trace.extend(events)
                    return outcome

                play_run(state, leg1)
                self.assertEqual(state.end_reason, "suspended")
                self.assertEqual((state.floor, state.step, state.checkpoint_phase), (1, 3, "route"))
                checkpoints.save(state.to_snapshot("det"))

                loaded1 = RunState.from_snapshot(checkpoints.load())
                leg2_trace = []

                def leg2(run):
                    outcome, events = _drive_floor_headless(run, suspend_at_floor_end=1)
                    leg2_trace.extend(events)
                    return outcome

                play_run(loaded1, leg2)
                self.assertEqual(loaded1.end_reason, "suspended")
                self.assertEqual((loaded1.floor, loaded1.step, loaded1.checkpoint_phase), (1, 4, "floor_end"))
                checkpoints.save(loaded1.to_snapshot("det"))
                self.assertTrue(checkpoints.backup_path.exists())

                loaded2 = RunState.from_snapshot(checkpoints.load())
                leg3_trace = []

                def leg3(run):
                    outcome, events = _drive_floor_headless(run, quit_at_floor_end=2)
                    leg3_trace.extend(events)
                    return outcome

                play_run(loaded2, leg3)
                self.assertEqual(loaded2.end_reason, "quit")
                resumed_trace = leg1_trace + leg2_trace + leg3_trace

            self.assertEqual(resumed_trace, baseline_trace)
            self.assertEqual(loaded2.player.to_dict(), baseline.player.to_dict())
            self.assertEqual(loaded2.history, baseline.history)
            self.assertEqual(loaded2.result(), baseline.result())
            self.assertEqual(original_global_rng, random.getstate())

            # Verify retreat vs victory accounting and v3 legacy profile compatibility (no total_retreats key).
            legacy_v3_json = {
                "version": 3,
                "soul": 10,
                "stats": {
                    "total_runs": 2, "total_deaths": 1, "total_victories": 1, "total_kills": 5, "max_floor": 4,
                    "peformed_ac": 3, "perfect_ac": 2, "great_ac": 1, "good_ac": 0, "miss_ac": 0,
                },
                "upgrades": {"max_hp": 0, "atk": 0, "defense": 0, "potions": 0, "talent_choices": 4},
                "unlocked_jobs": ["warrior"],
                "relics": {},
                "achievements": {},
            }
            profile = Profile.from_dict(legacy_v3_json)
            self.assertEqual(profile.stats.total_retreats, 0)
            profile.process_run_result(loaded2.result())
            self.assertEqual(profile.stats.total_retreats, 1)
            self.assertEqual(profile.stats.total_victories, 1)
            loaded2.end_reason = "victory"
            profile.process_run_result(loaded2.result())
            self.assertEqual(profile.stats.total_victories, 2)

    def test_corrupt_checkpoint_storage_safety_and_cli_suspend_resume_settlement(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            save_root = Path(directory) / "saves"
            manager = RunCheckpointManager(save_root, "ckpt_cli")
            self.assertIsNone(manager.load())
            self.assertFalse(save_root.exists())
            with self.assertRaises(ValueError):
                RunCheckpointManager(save_root, "../escape")

            # CLI run 1: start -> suspend at floor 1 route choice -> no profile settlement yet.
            run1 = subprocess.run(
                [sys.executable, str(root / "main.py"), "--seed", "42", "--slot", "ckpt_cli", "--save-dir", str(save_root)],
                input="\n測試者\n1\ns\ny\n", capture_output=True, text=True, encoding="utf-8", cwd=root, timeout=20,
            )
            self.assertEqual(run1.returncode, 0, run1.stderr)
            self.assertIn("遠征已暫存", run1.stdout)
            self.assertTrue(manager.file_path.exists())
            self.assertFalse((save_root / "profile_ckpt_cli.json").exists())

            # Failed atomic replace preserves existing checkpoint cleanly.
            existing = manager.load()
            with patch.object(Path, "replace", side_effect=OSError("disk full")), \
                 self.assertLogs("roguelike.infrastructure.run_checkpoints", level="ERROR"), \
                 self.assertRaises(RunCheckpointSaveError):
                manager.save(existing)
            self.assertEqual(manager.load().seed, 42)

            # CLI run 2: resume from checkpoint -> open M->I inventory menu safely -> retreat & settle.
            run2 = subprocess.run(
                [sys.executable, str(root / "main.py"), "--slot", "ckpt_cli", "--save-dir", str(save_root)],
                input="\nm\ni\n\n\nq\ny\n", capture_output=True, text=True, encoding="utf-8", cwd=root, timeout=20,
            )
            self.assertEqual(run2.returncode, 0, run2.stderr)
            self.assertIn("偵測到未完成的遠征檢查點", run2.stdout)
            self.assertIn("已從檢查點恢復遠征", run2.stdout)
            self.assertIn("物品欄與裝備管理", run2.stdout)
            self.assertIn("進度已儲存", run2.stdout)
            self.assertFalse(manager.file_path.exists())
            self.assertFalse(manager.backup_path.exists())

            profile_data = json.loads((save_root / "profile_ckpt_cli.json").read_text(encoding="utf-8"))
            self.assertEqual(profile_data["stats"]["total_runs"], 1)
            self.assertEqual(profile_data["stats"]["total_retreats"], 1)
            self.assertEqual(profile_data["stats"]["total_victories"], 0)

            # Corrupt checkpoint must fail loudly without overwriting file or touching profile.
            manager.file_path.write_text("{corrupt", encoding="utf-8")
            with self.assertLogs("roguelike.infrastructure.run_checkpoints", level="ERROR"), \
                 self.assertRaises(RunCheckpointLoadError):
                manager.load()
            run3 = subprocess.run(
                [sys.executable, str(root / "main.py"), "--slot", "ckpt_cli", "--save-dir", str(save_root)],
                input="", capture_output=True, text=True, encoding="utf-8", cwd=root, timeout=20,
            )
            self.assertEqual(run3.returncode, 1)
            self.assertEqual(manager.file_path.read_text(encoding="utf-8"), "{corrupt")
            self.assertEqual(ProfileManager(save_root, "ckpt_cli").load().total_runs, 1)

    def test_unreported_kills_survive_mid_room_interruption_without_double_counting(self):
        player = DomainPlayer("中斷測試", 1000, 1000, 100, 20)
        state = RunState(player, seed=99)
        enemies = [Enemy("弱怪", 10, 10, 5, 0), Enemy("硬怪", 9999, 9999, 5, 0)]

        # Scenario A: kill 1 of 2 enemies, then KeyboardInterrupt before battle finishes.
        def fixed_encounter(floor, kind):
            yield from ()
            return enemies

        with patch.object(state.exploration, "generate_encounter", side_effect=fixed_encounter):
            def explore_interrupted(run):
                op = run.exploration.enter(RoomType.MONSTER, 1)
                try:
                    req = next(op)
                    while not isinstance(req, BattleRequest):
                        req = op.send(None)
                    battle = req.engine
                    battle.begin_turn()
                    battle.act(Action("attack", 0, qte={"rating": "perfect"}))
                    self.assertFalse(enemies[0].is_alive())
                    self.assertTrue(enemies[1].is_alive())
                    raise KeyboardInterrupt
                finally:
                    op.close()

            play_run(state, explore_interrupted)

        self.assertEqual(state.end_reason, "interrupted")
        self.assertEqual(state.exploration.completed_rooms, 0)
        self.assertEqual(len(state.history), 0)
        self.assertEqual(state.exploration.unreported_kills, 1)
        self.assertEqual(state.total_kills, 1)
        self.assertEqual(state.result().kills, 1)

        # Scenario B: normal completed room reports kills exactly once without double counting.
        clean_state = RunState(DomainPlayer("正常測試", 1000, 1000, 500, 20), seed=99)
        pair = [Enemy("怪A", 10, 10, 5, 0), Enemy("怪B", 10, 10, 5, 0)]

        def pair_encounter(floor, kind):
            yield from ()
            return pair

        with patch.object(clean_state.exploration, "generate_encounter", side_effect=pair_encounter):
            op = clean_state.exploration.enter(RoomType.MONSTER, 1)
            ans = None
            while True:
                try:
                    req = op.send(ans)
                except StopIteration as done:
                    status, kills = done.value
                    break
                ans = None
                if isinstance(req, BattleRequest):
                    b = req.engine
                    while not b.outcome:
                        b.begin_turn()
                        if b.outcome:
                            break
                        target = next(i for i, e in enumerate(b.enemies) if e.is_alive())
                        b.act(Action("attack", target, qte={"rating": "perfect"}))
                    ans = b.outcome
                elif isinstance(req, UpgradeChoice):
                    ans = 0
            clean_state.record_room(RoomType.MONSTER, kills)

        self.assertEqual((status, kills), ("alive", 2))
        self.assertEqual(clean_state.exploration.unreported_kills, 0)
        self.assertEqual(clean_state.total_kills, 2)
        self.assertEqual(clean_state.result().kills, 2)

    def test_inventory_menu_compares_swaps_and_renders_all_relic_names(self):
        heavy_armor = Equipment(Slot.ARMOR, "重甲", "增加大量生命", Stats(max_hp=50, defense=5), tier=Tier.RARE, level=3)
        light_armor = Equipment(Slot.ARMOR, "輕甲", "輕便護甲", Stats(max_hp=5, defense=2, speed=3), tier=Tier.GOOD, level=3)
        for cls in (DomainPlayer, InteractivePlayer):
            with self.subTest(player_cls=cls.__name__):
                player = cls("換裝者", 100, 100, 10, 2)
                out = io.StringIO()
                rich_console = Console(file=out, force_terminal=False, color_system=None)
                with redirect_stdout(out):
                    player.equip(heavy_armor)
                player.hp = player.max_hp  # 150
                player.inventory.append(light_armor)
                player.add_relic("phoenix_feather", 1)
                player.add_relic("soul_collector", 3)

                with patch.object(utils, "_console", rich_console), \
                     patch("builtins.input", side_effect=["i", "1", "e", "0", ""]), \
                     redirect_stdout(out):
                    utils.show_character_menu(player)

                rendered = out.getvalue()
                self.assertIn("鳳凰羽毛 x1", rendered)
                self.assertIn("靈魂收集器 x3", rendered)
                self.assertNotIn("phoenix_feather", rendered)
                self.assertIn("[稀有] 重甲", rendered)
                self.assertNotIn("Tier.RARE", rendered)
                self.assertIn("與目前裝備差異", rendered)
                self.assertIs(player.armor, light_armor)
                self.assertIn(heavy_armor, player.inventory)
                self.assertEqual(player.hp, player.max_hp)
