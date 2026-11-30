import io
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

from player import Player
from enemies import Enemy
from roguelike.domain.battle import Action, BattleEngine
from roguelike.domain.skills import SKILL_DATA


class HeadlessBattleTests(unittest.TestCase):
    def make_engine(self):
        player = Player("測試", 100, 60, 30, 5)
        enemies = [Enemy("守衛", 150, 150, 10, 2, evasion=0)]
        return BattleEngine(player, enemies, rng=random.Random(42))

    def test_engine_import_does_not_load_terminal_or_legacy_models(self):
        subprocess.run([sys.executable, "-c",
            "import sys; import roguelike.domain.battle; "
            "assert not {'rich', 'combat', 'player', 'utils', 'ac_types'} & sys.modules.keys()"], check=True)

    def test_full_battle_without_any_terminal_access(self):
        engine = self.make_engine()
        engine.player.skills = ["double_slash"]
        engine.player.skill_cd = {"double_slash": 0}
        qte = {"rating": "perfect", "total_mult": 1.4}
        with patch("builtins.input", side_effect=AssertionError("input")), patch("builtins.print", side_effect=AssertionError("print")):
            self.assertTrue(engine.act(Action("defend")))
            self.assertTrue(engine.act(Action("potion")))
            self.assertTrue(engine.act(Action("skill", 0, "double_slash", qte)))
            for _ in range(20):
                if engine.outcome:
                    break
                engine.act(Action("attack", 0, qte=qte))
        self.assertEqual(engine.outcome, "win")
        self.assertTrue(engine.events)
        self.assertEqual(engine.player.potions, 2)
        before = engine.player.combat_stats.copy()
        self.assertFalse(engine.act(Action("attack", 0, qte=qte)))
        self.assertEqual(before, engine.player.combat_stats)

    def test_all_catalog_skills_run_without_io(self):
        for skill in SKILL_DATA:
            with self.subTest(skill=skill):
                engine = self.make_engine()
                engine.player.skills = [skill]
                engine.player.relics["phoenix_feather"] = 1
                with patch("builtins.input", side_effect=AssertionError), patch("builtins.print", side_effect=AssertionError):
                    self.assertTrue(engine.act(Action("skill", 0, skill, {"rating":"perfect", "total_mult":1.4})))

    def test_invalid_action_does_not_consume_turn_and_cooldown_is_enforced(self):
        engine = self.make_engine()
        engine.begin_turn()
        hp = engine.player.hp
        self.assertFalse(engine.act(Action("attack", 99)))
        self.assertFalse(engine.act(Action("skill", 0, "unknown")))
        self.assertEqual(engine.round, 1)
        self.assertEqual(engine.player.hp, hp)
        engine.player.skills = ["double_slash"]
        engine.player.skill_cd["double_slash"] = 5
        self.assertFalse(engine.act(Action("skill", 0, "double_slash", {"rating":"perfect"})))
        self.assertEqual(engine.player.skill_cd["double_slash"], 5)

    def test_seed_replays_identical_action_sequence(self):
        engines = [self.make_engine(), self.make_engine()]
        for engine in engines:
            for _ in range(30):
                if engine.outcome:
                    break
                engine.act(Action("attack", 0, qte={"rating":"great"}))
        self.assertEqual(engines[0].player.hp, engines[1].player.hp)
        self.assertEqual(engines[0].events, engines[1].events)

    def test_relic_revival_and_lifesteal_are_headless(self):
        engine = self.make_engine()
        engine.player.hp = 1
        engine.player.relics["phoenix_feather"] = 1
        engine.enemies[0].atk = 500
        with patch("builtins.print", side_effect=AssertionError):
            engine.act(Action("defend"))
        self.assertIsNone(engine.outcome)
        self.assertEqual(engine.player.relics["phoenix_feather"], 0)
        self.assertEqual(engine.player.hp, 50)
        engine.enemies[0].atk = 0
        engine.player.relics["vampire_tooth"] = 2
        with patch.object(engine.rng, "random", return_value=0), patch("builtins.print", side_effect=AssertionError):
            engine.act(Action("attack", 0, qte={"rating":"perfect"}))
        self.assertTrue(any(event.kind == "vampire_heal" for event in engine.events))

    def test_lethal_self_damage_does_not_allow_dead_player_enemy_phase(self):
        skill = next(key for key, data in SKILL_DATA.items() if data.get("special") == "suicide")
        engine = self.make_engine()
        engine.player.skills = [skill]
        with patch("builtins.print", side_effect=AssertionError):
            engine.act(Action("skill", 0, skill, {"rating":"perfect"}))
        self.assertEqual(engine.outcome, "lose")
        self.assertEqual(engine.player.hp, 0)
