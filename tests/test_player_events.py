from contextlib import redirect_stdout
from dataclasses import asdict
import io
import json
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

from roguelike.domain.player import Player
from roguelike.domain.equipment import BASIC_WEAPONS
from roguelike.domain.battle import Action, BattleEngine
from roguelike.domain.skills import SKILL_DATA
from roguelike.domain.status_effect import EFF_POISON, EFF_REGEN, EFF_DISPEL, apply_effect, process_turn_effects
from roguelike.ui.battle_events import format_event
from enemies import Enemy


class PlayerEventTests(unittest.TestCase):
    def player(self):
        return Player("[literal]", 100, 60, 30, 5)

    def test_model_import_is_independent_of_ui_and_legacy_modules(self):
        subprocess.run([sys.executable, "-c", "import sys; from roguelike.domain.player import Player; "
                        "assert not {'rich', 'utils', 'player', 'equipment', 'talents'} & sys.modules.keys()"], check=True)

    def test_model_mutations_and_multi_level_growth_never_access_terminal(self):
        player = self.player()
        selections = []
        def choose(actor, choices):
            selections.append(actor.level)
            return 0
        with patch("builtins.input", side_effect=AssertionError), patch("builtins.print", side_effect=AssertionError):
            player.equip(BASIC_WEAPONS[0])
            player.add_skill("double_slash")
            player.add_relic("iron_heart")
            self.assertGreater(player.use_potion(), 0)
            player.gain_exp(35, choose=choose, rng=random.Random(42))
        self.assertEqual(selections, [2, 3])
        self.assertEqual(player.level, 3)
        self.assertEqual(player.exp, 5)
        self.assertEqual(player.hp, player.max_hp)
        self.assertIn("double_slash", player.skills)

    def test_headless_default_and_injected_selection_are_reproducible(self):
        players = [self.player(), self.player()]
        for player in players:
            player.gain_exp(35, rng=random.Random(1))
        self.assertEqual(players[0].talents, players[1].talents)
        self.assertEqual(players[0].skills, players[1].skills)

    def test_all_skill_events_are_serializable_and_renderable(self):
        for skill in SKILL_DATA:
            with self.subTest(skill=skill):
                player = self.player()
                player.skills = [skill]
                player.relics["phoenix_feather"] = 1
                engine = BattleEngine(player, [Enemy("same", 500, 500, 12, 2)], rng=random.Random(42))
                with patch("builtins.print", side_effect=AssertionError):
                    engine.act(Action("skill", 0, skill, {"rating":"perfect", "total_mult":1.4}))
                for event in engine.drain_events():
                    self.assertFalse(hasattr(event, "text"))
                    self.assertFalse(hasattr(event, "style"))
                    self.assertEqual(json.loads(json.dumps(asdict(event))), asdict(event))
                    text, style = format_event(event)
                    self.assertIsInstance(text, str)

    def test_status_events_carry_ids_and_numbers_and_render_in_ui(self):
        player = self.player()
        event = apply_effect(player, EFF_POISON, duration=2)
        self.assertEqual(event.kind, "effect_applied")
        self.assertEqual(event.data["effect"], EFF_POISON)
        self.assertEqual(event.data["duration"], 2)
        self.assertIn("劇毒", format_event(event)[0])
        events = process_turn_effects(player)
        self.assertEqual(events[0].kind, "effect_damage")
        self.assertEqual(events[0].data["damage"], 4)
        for event in events:
            format_event(event)
        for effect in (EFF_REGEN, EFF_DISPEL):
            format_event(apply_effect(player, effect))
        for event in process_turn_effects(player):
            format_event(event)

    def test_equipment_replacement_and_inventory_remain_compatible(self):
        player = self.player()
        first, second = BASIC_WEAPONS[:2]
        player.equip(first)
        player.equip(second)
        self.assertIs(player.weapon, second)
        self.assertIn(first, player.inventory)

    def test_model_and_engine_have_no_rendering_calls(self):
        import ast
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / "roguelike/domain"
        for name in ("player.py", "battle.py"):
            tree = ast.parse((root / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, {"print", "input", "format_event", "get_colored_text"})

    def test_complete_battle_uses_pure_player_and_structured_events(self):
        player = self.player()
        player.skills = ["double_slash"]
        enemy = Enemy("守衛", 100, 100, 10, 2)
        engine = BattleEngine(player, [enemy], rng=random.Random(42))
        with patch("builtins.input", side_effect=AssertionError), patch("builtins.print", side_effect=AssertionError):
            engine.act(Action("defend"))
            engine.act(Action("potion"))
            engine.act(Action("skill", 0, "double_slash", {"rating":"perfect", "total_mult":1.4}))
            for _ in range(20):
                if engine.outcome:
                    break
                engine.act(Action("attack", 0, qte={"rating":"perfect"}))
        self.assertEqual(engine.outcome, "win")
        facts = engine.drain_events()
        self.assertTrue(any(event.kind == "skill_damage" and event.data["damage"] > 0 for event in facts))
        for event in facts:
            json.dumps(asdict(event))
            format_event(event)
