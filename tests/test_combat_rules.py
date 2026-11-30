import unittest
from types import SimpleNamespace

from roguelike.domain.combat_rules import (
    base_damage, dodge_chance, lucky_hit_chance, skill_base_damage,
    resolve_damage, incoming_damage, escape_chance, tick_cooldowns,
    resolve_survival,
)
from roguelike.domain.elements import get_element_multiplier
from roguelike.domain.status_effect import (
    EFF_POISON, EFF_REGEN, EFF_DISPEL, apply_effect, process_turn_effects,
)


class CombatRulesTests(unittest.TestCase):
    def test_dodge_luck_caps_and_minimum_damage(self):
        self.assertEqual(dodge_chance(1, 99), .45)
        self.assertEqual(dodge_chance(-1, -1), 0)
        self.assertAlmostEqual(dodge_chance(.1, 3), .112)
        self.assertEqual(lucky_hit_chance(1, 99), .35)
        self.assertEqual(base_damage(1, 100), 1)

    def test_damage_rounding_crit_luck_and_qte_miss(self):
        result = resolve_damage(11, 1.4, 1.3, .5, 1.8, .3, .1, .1)
        self.assertEqual(result.damage, int(int(int(11 * 1.4 * 1.3) * 1.8) * 1.3))
        self.assertTrue(result.critical and result.lucky)
        missed = resolve_damage(100, 0, 1.3, 1, 2, 1, 0, 0)
        self.assertEqual(missed.damage, 0)
        self.assertFalse(missed.critical or missed.lucky)

    def test_skill_armor_penetration_and_execute(self):
        self.assertEqual(skill_base_damage(20, 10, 2, 3, -1, .5), 37)
        self.assertEqual(skill_base_damage(20, 10, 2, 3, -1, .5, execute=True), 100)

    def test_defense_magic_and_element_resistance(self):
        self.assertEqual(incoming_damage(20, 10, 0), 10)
        self.assertEqual(incoming_damage(20, 10, 0, defending=True), 5)
        self.assertEqual(incoming_damage(20, 10, 0, defending=True, magic=True), 11)
        self.assertEqual(get_element_multiplier("fire", "ice"), 1.3)
        self.assertEqual(get_element_multiplier("fire", "fire"), .9)

    def test_cooldowns_return_new_map_and_escape_bounds(self):
        original = {"strike": 2, "heal": 0}
        self.assertEqual(tick_cooldowns(original), {"strike": 1, "heal": 0})
        self.assertEqual(original["strike"], 2)
        self.assertEqual(escape_chance(10, 10), .4)

    def test_poison_expiration_regeneration_and_dispel(self):
        target = SimpleNamespace(name="測試", hp=20, max_hp=30)
        apply_effect(target, EFF_POISON, duration=2)
        process_turn_effects(target)
        self.assertEqual(target.hp, 16)
        process_turn_effects(target)
        self.assertEqual(target.hp, 14)
        self.assertNotIn(EFF_POISON, target.active_effects)
        apply_effect(target, EFF_REGEN, duration=2)
        apply_effect(target, EFF_POISON, duration=2)
        apply_effect(target, EFF_DISPEL)
        self.assertNotIn(EFF_POISON, target.active_effects)
        self.assertIn(EFF_REGEN, target.active_effects)
        process_turn_effects(target)
        self.assertEqual(target.hp, 17)

    def test_survival_priority_and_miracle_boundary(self):
        result = resolve_survival(0, 1, 1, True, 0)
        self.assertEqual(result.hp, 1)
        self.assertTrue(result.consumed_feather)
        self.assertFalse(result.miracle)
        self.assertEqual(resolve_survival(0, 100, 0, True, .5).hp, 0)
        self.assertEqual(resolve_survival(0, 100, 0, True, .499).hp, 1)
        self.assertFalse(resolve_survival(5, 100, 1, True, 0).consumed_feather)
