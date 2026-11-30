import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from rich.console import Console

import main
from player import Player
from roguelike.application.session import RunSettlement, RunState, play_run
from roguelike.domain.progression import Profile
from roguelike.domain.rooms import RoomType
from roguelike.infrastructure.profiles import ProfileManager


def make_state():
    return RunState(Player("測試者", 30, 30, 5, 2), seed=42)


class SessionTests(unittest.TestCase):
    def test_completed_rooms_survive_mid_floor_interrupt(self):
        state = make_state()

        def explore(run):
            run.step = 1
            run.record_room(RoomType.MONSTER, 2)
            raise KeyboardInterrupt

        play_run(state, explore)
        self.assertEqual(state.end_reason, "interrupted")
        self.assertEqual(state.result().kills, 2)
        self.assertFalse(state.result().died)
        self.assertEqual(len(state.history), 1)

    def test_crash_does_not_count_living_player_as_dead(self):
        state = make_state()
        play_run(state, Mock(side_effect=RuntimeError("broken UI")))
        self.assertEqual(state.end_reason, "error")
        self.assertFalse(state.result().died)
        self.assertIsInstance(state.error, RuntimeError)

    def test_actual_death_is_preserved_on_interrupt(self):
        state = make_state()
        state.player.hp = 0
        play_run(state, Mock(side_effect=EOFError))
        self.assertTrue(state.result().died)

    def test_floor_progression_and_final_boss_end_run(self):
        state = make_state()
        state.floor = 99
        explore = Mock(return_value="complete")
        play_run(state, explore)
        self.assertEqual(explore.call_count, 2)
        self.assertEqual(state.floor, 100)
        self.assertEqual(state.end_reason, "victory")
        play_run(state, explore)
        self.assertEqual(explore.call_count, 2)

    def test_retreat_and_death_do_not_advance_floor(self):
        for outcome in ("quit", "dead"):
            with self.subTest(outcome=outcome):
                state = make_state()
                play_run(state, Mock(return_value=outcome))
                self.assertEqual(state.floor, 1)
                self.assertEqual(state.end_reason, outcome)
                self.assertEqual(state.result().died, outcome == "dead")

    def test_finish_is_idempotent_and_does_not_mutate_input_profile(self):
        profile = Profile(soul=10)
        save = Mock()
        service = RunSettlement(profile, save)
        result = make_state().result()
        first = service.finish(result)
        self.assertIs(service.finish(result), first)
        save.assert_called_once()
        self.assertEqual(first.profile.total_runs, 1)
        self.assertEqual(first.profile.soul, 11)
        self.assertEqual(profile.total_runs, 0)

    def test_failed_save_retries_without_recalculating_rewards(self):
        save = Mock(side_effect=[OSError("disk unavailable"), None])
        service = RunSettlement(Profile(), save)
        result = make_state().result()
        with self.assertRaises(OSError):
            service.finish(result)
        self.assertFalse(service.saved)
        receipt = service.finish(result)
        self.assertEqual(receipt.profile.total_runs, 1)
        self.assertIs(save.call_args_list[0].args[0], save.call_args_list[1].args[0])

    def test_write_then_raise_retry_persists_same_totals(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = ProfileManager(directory)
            calls = 0

            def save(profile):
                nonlocal calls
                calls += 1
                manager.save(profile)
                if calls == 1:
                    raise OSError("acknowledgement failed")

            service = RunSettlement(Profile(), save)
            result = make_state().result()
            with self.assertRaises(OSError):
                service.finish(result)
            service.finish(result)
            self.assertEqual(manager.load().total_runs, 1)
            self.assertEqual(manager.load().soul, 1)

    def test_cannot_reuse_settlement_for_different_result(self):
        service = RunSettlement(Profile(), Mock())
        result = make_state().result()
        service.finish(result)
        result.kills = 4
        with self.assertRaises(ValueError):
            service.finish(result)

    def test_display_failure_after_save_never_rewards_again(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("main.Console", return_value=Console(file=io.StringIO())):
                with patch("builtins.input", side_effect=["", "測試"]):
                    with patch("main.choose_starting_player", return_value=make_state().player):
                        with patch("main.explore_floor", return_value="quit"):
                            with patch("main.show_settlement", side_effect=RuntimeError("display failure")):
                                with patch("sys.stderr", new=io.StringIO()):
                                    code = main.main(["--seed", "42", "--save-dir", directory])
            self.assertEqual(code, 1)
            self.assertEqual(ProfileManager(directory).load().total_runs, 1)

    def test_numeric_and_text_seeds_can_be_reused(self):
        self.assertEqual(main.resolve_seed("42"), 42)
        seed = main.resolve_seed("深淵")
        self.assertEqual(main.resolve_seed(str(seed)), seed)
        self.assertEqual(main.resolve_seed("深淵"), seed)

    def test_real_cli_chinese_input_retreat_and_isolated_slot(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            run = subprocess.run(
                [sys.executable, str(root / "main.py"), "--seed", "42",
                 "--slot", "test_run", "--save-dir", directory],
                input="\n測試者\n1\n?\nh\nq\ny\n", capture_output=True,
                text=True, encoding="utf-8", cwd=root, timeout=15,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("測試者", run.stdout)
            self.assertIn("進度已儲存", run.stdout)
            self.assertIn("平安撤退", run.stdout)
            data = json.loads(Path(directory, "profile_test_run.json").read_text(encoding="utf-8"))
            self.assertEqual(data["stats"]["total_runs"], 1)
            self.assertEqual(data["stats"]["total_deaths"], 0)
            self.assertFalse(Path(directory, "profile_default.json").exists())

    def test_retry_prompt_reuses_same_settlement(self):
        save = Mock(side_effect=[OSError("full disk"), None])
        service = RunSettlement(Profile(), save)
        with patch("builtins.input", return_value="r"):
            receipt = main.persist_run(service, make_state(), Console(file=io.StringIO()))
        self.assertEqual(receipt.profile.total_runs, 1)
        self.assertEqual(save.call_count, 2)

    def test_abandoned_save_does_not_claim_success(self):
        service = RunSettlement(Profile(), Mock(side_effect=OSError("full disk")))
        output = io.StringIO()
        with patch("builtins.input", side_effect=EOFError):
            receipt = main.persist_run(service, make_state(), Console(file=output))
        self.assertIsNone(receipt)
        self.assertFalse(service.saved)
        self.assertNotIn("進度已儲存", output.getvalue())
