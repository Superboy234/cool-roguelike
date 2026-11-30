from contextlib import redirect_stdout
import io
import time
import unittest
from unittest.mock import patch

import combat
from roguelike.domain.battle import BattleEngine
from enemies import Enemy
from player import Player
from roguelike.domain.status_effect import EFF_POISON
from roguelike.infrastructure.qte_input import use_input


class ImmediateEnter:
    """Exercise the real QTE/scoring code, supplying only its input boundary."""
    def clear(self):
        pass

    def read_enter(self):
        return time.perf_counter()


class BattleFlowTests(unittest.TestCase):
    def player(self, hp=100):
        return Player("測試", 100, hp, 20, 5, base_crit_rate=0, base_evasion=0,
                      base_lucky_rate=0)

    def enemy(self, hp=100, atk=10):
        return Enemy("守衛", hp, hp, atk, 0, evasion=0)

    def run_battle(self, player, enemies, commands, **kwargs):
        output = io.StringIO()
        with redirect_stdout(output), use_input(ImmediateEnter()):
            with patch("builtins.input", side_effect=commands), patch("time.sleep"):
                with patch("combat.random.random", return_value=.99), patch("combat.random.randint", return_value=0):
                    result = combat.battle(player, enemies, **kwargs)
        return result, output.getvalue()

    def test_full_defend_potion_skill_attack_victory_flow(self):
        player = self.player(hp=60)
        player.skills = ["double_slash"]
        player.skill_cd = {"double_slash": 0}
        enemy = self.enemy()
        result, output = self.run_battle(player, [enemy], ["d", "h", "s", "1", "a", "a"], can_escape=False)
        self.assertEqual(result, "win")
        self.assertEqual(enemy.hp, 0)
        self.assertEqual(player.potions, 2)
        self.assertGreater(player.combat_stats["dmg_taken"], 0)
        self.assertGreater(player.combat_stats["healing_done"], 0)
        self.assertEqual(player.ac_stats["peformed"], 4)
        self.assertEqual(player.ac_stats["perfect"], 4)
        self.assertIn("你擊敗了敵人", output)

    def test_analysis_and_cancel_do_not_tick_poison_or_cooldowns(self):
        player = self.player()
        player.skills = ["double_slash"]
        player.skill_cd = {"double_slash": 3}
        player.active_effects = {EFF_POISON: {"level": 1, "duration": 3}}
        with patch("combat._analyze"):
            result, _ = self.run_battle(player, [self.enemy(hp=1)], ["i", "i", "s", "q", "a"])
        self.assertEqual(result, "win")
        self.assertEqual(player.hp, 94)
        self.assertEqual(player.skill_cd["double_slash"], 2)

    def test_death_and_phoenix_revival(self):
        player = self.player(hp=1)
        result, _ = self.run_battle(player, [self.enemy(atk=200)], ["d"])
        self.assertEqual(result, "lose")
        player = self.player(hp=1)
        player.relics["phoenix_feather"] = 1
        result, _ = self.run_battle(player, [self.enemy(hp=1, atk=200)], ["d", "a"])
        self.assertEqual(result, "win")
        self.assertEqual(player.relics["phoenix_feather"], 0)
        self.assertEqual(player.hp, 50)

    def test_escape_and_interrupt_clean_up_transient_effects(self):
        player = self.player()
        player.active_effects = {EFF_POISON: {"level": 1, "duration": 3}}
        with redirect_stdout(io.StringIO()), patch("builtins.input", return_value="r"):
            with patch("combat.random.random", return_value=0):
                self.assertEqual(combat.battle(player, [self.enemy()]), "escape")
        self.assertEqual(player.active_effects, {})
        with redirect_stdout(io.StringIO()), patch("builtins.input", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                combat.battle(player, [self.enemy()])
        self.assertEqual(player.active_effects, {})

    def test_dodge_counter_and_thorns_can_kill_enemy(self):
        player = self.player()
        enemy = self.enemy(hp=1)
        with redirect_stdout(io.StringIO()), patch("combat.random.random", return_value=0):
            with patch.object(player, "has_flag", side_effect=lambda name: name == "dodge_counter"):
                player.base_evasion = .4
                self.assertTrue(BattleEngine(player, [enemy], rng=combat.random)._enemy_turn(player, enemy, defending=False))
        self.assertEqual(enemy.hp, 0)
        player.base_evasion = 0
        player.base_thorns = 2
        enemy = self.enemy(hp=1)
        with redirect_stdout(io.StringIO()), patch("combat.random.random", return_value=.99):
            BattleEngine(player, [enemy], rng=combat.random)._enemy_turn(player, enemy, defending=True)
        self.assertEqual(enemy.hp, 0)
