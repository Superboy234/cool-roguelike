import ast
import io
import random
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from rich.console import Console

import events
import rooms
from player import Player
from roguelike.application import encounters
from roguelike.application.session import RunState, play_run
from roguelike.domain.rooms import RoomType, generate_step_options
from roguelike.ui.exploration import explore_floor, render_status, render_routes


class ExplorationTests(unittest.TestCase):
    def setUp(self):
        self.state = RunState(Player("[角色]", 30, 20, 5, 2), 42)
        self.output = io.StringIO()
        self.console = Console(file=self.output, width=60)

    def test_imports_work_in_both_orders_without_cycle(self):
        for modules in ("events, rooms", "rooms, events"):
            subprocess.run([sys.executable, "-c", f"import {modules}"], check=True)
        root = Path(__file__).resolve().parents[1]
        for name in ("events.py", "roguelike/application/encounters.py"):
            tree = ast.parse((root / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertNotIn("rooms", [alias.name for alias in node.names])
                elif isinstance(node, ast.ImportFrom):
                    self.assertNotEqual(node.module, "rooms")

    def test_seeded_routes_and_boss_schedule(self):
        original = random.getstate()
        try:
            random.seed(42)
            first = [generate_step_options(6, step, 4) for step in range(1, 5)]
            random.seed(42)
            self.assertEqual(first, [generate_step_options(6, step, 4) for step in range(1, 5)])
            self.assertEqual(generate_step_options(5, 4, 4), [RoomType.BOSS])
            for options in first:
                self.assertEqual(len(options), len(set(options)))
                self.assertTrue(any(room in options for room in (RoomType.MONSTER, RoomType.ELITE, RoomType.TRAP)))
        finally:
            random.setstate(original)

    def test_help_history_and_retreat_do_not_reroll_routes(self):
        with patch.object(self.state.exploration, "routes", return_value=[RoomType.MONSTER]) as generate:
            with patch("builtins.input", side_effect=["?", "h", "q", "n", "q", "y"]):
                with patch.object(self.state.exploration, "enter") as handle:
                    self.assertEqual(explore_floor(self.state, self.console), "quit")
        generate.assert_called_once()
        handle.assert_not_called()

    def test_mid_floor_interrupt_retains_completed_room_kills(self):
        def completed_room(*args):
            if False:
                yield
            return "alive", 2
        with patch.object(self.state.exploration, "routes", return_value=[RoomType.MONSTER]):
            with patch.object(self.state.exploration, "enter", side_effect=completed_room):
                with patch("builtins.input", side_effect=["1", KeyboardInterrupt]):
                    play_run(self.state, lambda state: explore_floor(state, self.console))
        self.assertEqual(self.state.kills, 2)
        self.assertEqual(self.state.end_reason, "interrupted")

    def test_potion_reports_actual_healing_and_cannot_revive(self):
        player = self.state.player
        player.hp = player.max_hp - 1
        with patch("builtins.print"):
            self.assertEqual(player.use_potion(), 1)
        self.assertEqual(player.combat_stats["healing_done"], 1)
        remaining = player.potions
        player.hp = 0
        self.assertEqual(player.use_potion(), 0)
        self.assertEqual(player.potions, remaining)

    def test_altar_reward_updates_base_stats_without_property_error(self):
        from test_exploration_engine import drive_headless
        engine = self.state.exploration
        with patch.object(engine.rng, "sample", side_effect=lambda options, k: options):
            with patch.object(engine.rng, "random", return_value=.1):
                result, _ = drive_headless(engine._event_mysterious_altar(engine.player, 1))
        self.assertEqual(result, ("alive", 0))
        self.assertEqual(engine.player.base_luck, .05)

    def test_reward_formula_and_shared_service_identity(self):
        from test_exploration_engine import drive_headless
        self.assertIs(rooms._apply_battle_rewards, encounters.apply_battle_rewards)
        engine = self.state.exploration
        def no_loot(*args):
            if False:
                yield
        with patch.object(engine.rng, "randint", return_value=0):
            with patch.object(engine, "handle_post_battle_loot", side_effect=no_loot):
                drive_headless(engine.apply_battle_rewards(engine.player, 2, RoomType.MONSTER, 2))
        self.assertEqual(engine.player.gold, 18)
        self.assertEqual(engine.player.level, 2)
        self.assertEqual(engine.player.exp, 14)

    def test_shop_inventory_does_not_mutate_templates(self):
        original = [item.copy() for item in rooms.SHOP_ITEM_TEMPLATES]
        rooms._generate_shop_inventory(5)
        self.assertEqual(rooms.SHOP_ITEM_TEMPLATES, original)

    def test_dashboard_renders_literal_name_at_narrow_and_wide_sizes(self):
        for width in (40, 100):
            output = io.StringIO()
            console = Console(file=output, width=width)
            render_status(console, self.state)
            render_routes(console, [RoomType.BOSS, RoomType.EVENT])
            self.assertIn("[角色]", output.getvalue())
            self.assertIn("HP 20/30", output.getvalue())
