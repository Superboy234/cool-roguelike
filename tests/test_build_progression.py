"""Integrated tests for Plan 2 build progression, jobs isolation, campfire forge, shop selling, and UI."""
from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import asdict
import io
import json
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

from rich.console import Console

from player import Player as InteractivePlayer
from roguelike.application.session import RunSnapshot, RunState
from roguelike.domain.battle import Action, BattleEngine
from roguelike.domain.enemies import Enemy
from roguelike.domain.equipment import (
    BASIC_ARMORS,
    BASIC_WEAPONS,
    Equipment,
    MAX_UPGRADE_LEVEL,
    Slot,
    Stats,
    Tier,
    upgrade_cost,
)
from roguelike.domain.exploration import ExplorationEngine
from roguelike.domain.exploration_types import Choice, Notice, UpgradeChoice
from roguelike.domain.jobs import create_player_from_job
from roguelike.domain.player import Player as DomainPlayer
from roguelike.domain.progression import AchievementKey, JobType, Profile, RunResult
from roguelike.domain.rooms import RoomType
from roguelike.domain.shop import SHOP_CATALOG
from roguelike.ui.exploration_driver import format_notice
from roguelike.ui import meta_shop as meta_shop_ui
import utils


def _drive_scripted(operation, choices: list[str]):
    """Drive an exploration generator with scripted Choice answers."""
    queue = list(choices)
    notices: list[Notice] = []
    answer = None
    try:
        while True:
            try:
                request = operation.send(answer)
            except StopIteration as done:
                return done.value, notices
            answer = None
            if isinstance(request, Notice):
                notices.append(request)
            elif isinstance(request, Choice):
                notices.append(request.prompt)
                if not queue:
                    raise AssertionError(f"Scripted choices exhausted at {request.prompt}")
                answer = queue.pop(0)
            elif isinstance(request, UpgradeChoice):
                answer = 0
    finally:
        operation.close()


class BuildProgressionIntegrationTests(unittest.TestCase):
    def test_build_chain_jobs_salvage_forge_sets_element_and_checkpoint_roundtrip(self):
        profile = Profile()
        profile.unlocked_jobs = [JobType.WARRIOR, JobType.MAGE, JobType.ASSASSIN]

        # 1. Headless job creation: growth_rates, mage ancient_tome, and independent equipment clones.
        warrior = create_player_from_job(profile, "warrior", "戰士測試")
        mage = create_player_from_job(profile, "mage", "法師測試")
        mage_clone = create_player_from_job(profile, "mage", "法師二號")
        assassin = create_player_from_job(profile, "assassin", "刺客測試")

        self.assertEqual(warrior.growth_rates, {"hp": 1.2, "atk": 1.0, "def": 1.2})
        self.assertEqual(mage.growth_rates, {"hp": 0.7, "atk": 1.3, "def": 0.7})
        self.assertEqual(mage.relics.get("ancient_tome"), 1)
        self.assertEqual(mage.talent_choices, 5)
        self.assertIsNotNone(mage.weapon)
        self.assertIsNot(mage.weapon, mage_clone.weapon)
        for proto in BASIC_WEAPONS:
            self.assertIsNot(mage.weapon, proto)

        # Verify growth_rates affect level-up stat gains and ancient_tome expands upgrade choices.
        w_hp_before, w_atk_before = warrior.base_max_hp, warrior.base_atk
        m_hp_before, m_atk_before = mage.base_max_hp, mage.base_atk
        mage_option_counts: list[int] = []

        def record_mage_choices(_actor, options):
            mage_option_counts.append(len(options))
            return 0

        warrior.gain_exp(12, rng=random.Random(10))
        mage.gain_exp(12, choose=record_mage_choices, rng=random.Random(10))
        self.assertEqual(warrior.base_max_hp - w_hp_before, 6)  # round(5 * 1.2)
        self.assertEqual(warrior.base_atk - w_atk_before, 1)
        self.assertEqual(mage.base_max_hp - m_hp_before, 4)  # round(5 * 0.7)
        self.assertEqual(mage.base_atk - m_atk_before, 1)  # round(1 * 1.3)
        self.assertEqual(mage_option_counts, [5])

        # 2. Loot + salvage materials (and reject salvaging non-inventory items).
        loot_1 = Equipment(Slot.WEAPON, "生鏽長矛", "可分解素材", Stats(atk=3), tier=Tier.RARE, level=5)
        loot_2 = Equipment(Slot.ARMOR, "破舊板甲", "可分解素材", Stats(max_hp=15, defense=2), tier=Tier.EPIC, level=5)
        mage.inventory.extend([loot_1, loot_2])
        with self.assertRaises(ValueError):
            mage.salvage_equipment(mage.weapon)
        gained_1 = mage.salvage_equipment(loot_1)
        gained_2 = mage.salvage_equipment(loot_2)
        self.assertEqual(mage.salvage_materials, gained_1 + gained_2)
        self.assertEqual(mage.inventory, [])

        # 3. Campfire forging: insufficient materials -> no consumption; cancel -> no consumption; forge -> upgrade +1.
        engine = ExplorationEngine(mage, random.Random(21))
        saved_materials = mage.salvage_materials
        mage.salvage_materials = 0
        mage.hp = max(1, mage.max_hp - 10)
        res_low, low_notices = _drive_scripted(engine.enter(RoomType.CAMPFIRE, 2), ["3", "1"])
        self.assertEqual(res_low, ("alive", 0))
        self.assertIn("campfire_forge_insufficient", [n.kind for n in low_notices])
        self.assertEqual(mage.weapon.upgrade_level, 0)

        mage.salvage_materials = saved_materials + 100
        atk_before_forge = mage.weapon.atk
        expected_cost = upgrade_cost(mage.weapon)
        res_forge, forge_notices = _drive_scripted(engine.enter(RoomType.CAMPFIRE, 2), ["3", "0", "3", "1"])
        self.assertEqual(res_forge, ("alive", 0))
        self.assertIn("campfire_forge_cancel", [n.kind for n in forge_notices])
        self.assertIn("campfire_forge_done", [n.kind for n in forge_notices])
        self.assertEqual(mage.weapon.upgrade_level, 1)
        self.assertGreater(mage.weapon.atk, atk_before_forge)
        self.assertIn("+1", mage.weapon.name)
        self.assertEqual(mage.salvage_materials, saved_materials + 100 - expected_cost)
        self.assertEqual(mage_clone.weapon.upgrade_level, 0)  # No shared prototype pollution.

        # Upgrade weapon to MAX_UPGRADE_LEVEL, ensure cap blocks further upgrades at domain & campfire layers.
        while mage.weapon.upgrade_level < MAX_UPGRADE_LEVEL:
            ok, _spent = mage.upgrade_equipment(mage.weapon)
            self.assertTrue(ok)
        self.assertEqual(mage.upgrade_equipment(mage.weapon), (False, 0))
        # Also max trinket so all equipped items are maxed and verify campfire_forge_all_max.
        if mage.trinket is not None:
            mage.salvage_materials += 200
            while mage.trinket.upgrade_level < MAX_UPGRADE_LEVEL:
                ok, _spent = mage.upgrade_equipment(mage.trinket)
                self.assertTrue(ok)
        res_cap, cap_notices = _drive_scripted(engine.enter(RoomType.CAMPFIRE, 2), ["3", "1"])
        self.assertEqual(res_cap, ("alive", 0))
        self.assertIn("campfire_forge_all_max", [n.kind for n in cap_notices])

        # 4. Set bonuses (stats + flags) and elemental weapon basic-attack advantage.
        scholar_robe = next(eq.clone() for eq in BASIC_ARMORS if eq.base_name == "學者法袍")
        atk_without_set = mage.atk
        crit_without_set = mage.crit_rate
        mage.equip(scholar_robe)
        self.assertEqual(mage.active_sets(), {"arcane_scholar": 2})
        self.assertEqual(mage.active_set_bonuses()[0]["name"], "奧術學者")
        self.assertGreater(mage.atk, atk_without_set)
        self.assertGreater(mage.crit_rate, crit_without_set + 0.05)

        # Assassin starts with 刺客匕首 + 陰影指環 -> shadow_stalker 2-piece flag dodge_counter.
        self.assertEqual(assassin.active_sets(), {"shadow_stalker": 2})
        self.assertTrue(assassin.has_flag("dodge_counter"))

        # Mage weapon (法師杖) has element='fire' -> advantage against 'ice' enemy without imbue talents.
        self.assertFalse(mage.has_flag("fire_imbued"))
        self.assertEqual(mage.weapon.element, "fire")
        ice_enemy = Enemy("冰霜史萊姆", 200, 200, 5, 0, element="ice")
        battle = BattleEngine(mage, [ice_enemy], rng=random.Random(99))
        battle.begin_turn()
        battle.act(Action("attack", 0, qte={"rating": "perfect"}))
        battle_kinds = [e.kind for e in battle.drain_events()]
        self.assertIn("element_advantage", battle_kinds)
        self.assertEqual(mage.combat_stats["elem_advantage"], 1)

        # 5. Checkpoint snapshot JSON roundtrip & backward compatibility with legacy v1 snapshot.
        state = RunState(mage, seed=31415, floor=3, step=2)
        state.pending_options = [RoomType.CAMPFIRE, RoomType.SHOP]
        raw_snapshot = json.loads(json.dumps(state.to_snapshot("build_slot").to_dict()))
        restored = RunState.from_snapshot(RunSnapshot.from_dict(raw_snapshot))
        self.assertEqual(restored.player.salvage_materials, mage.salvage_materials)
        self.assertEqual(restored.player.weapon.upgrade_level, MAX_UPGRADE_LEVEL)
        self.assertEqual(restored.player.growth_rates, mage.growth_rates)
        self.assertEqual(restored.player.active_sets(), {"arcane_scholar": 2})

        legacy_snapshot_dict = json.loads(json.dumps(raw_snapshot))
        legacy_snapshot_dict["player"].pop("salvage_materials", None)
        legacy_snapshot_dict["player"].pop("growth_rates", None)
        legacy_restored = RunState.from_snapshot(RunSnapshot.from_dict(legacy_snapshot_dict))
        self.assertEqual(legacy_restored.player.salvage_materials, 0)
        self.assertEqual(legacy_restored.player.growth_rates, {"hp": 1.0, "atk": 1.0, "def": 1.0})

    def test_shop_sell_and_campfire_headless_replay_and_semantic_notices(self):
        # 1. Zero gold + empty inventory is turned away immediately without consuming RNG.
        empty_rng = random.Random(101)
        rng_state_before = empty_rng.getstate()
        broke_player = DomainPlayer("空手", 100, 100, 10, 5)
        broke_player.gold = 0
        empty_engine = ExplorationEngine(broke_player, empty_rng)
        _, empty_notices = _drive_scripted(empty_engine.enter(RoomType.SHOP, 1), [])
        self.assertEqual([n.kind for n in empty_notices], ["room_rules_1"])
        self.assertEqual(empty_rng.getstate(), rng_state_before)

        # 2. Zero gold + backpack equipment allows entering shop, selling, and returning to buy/leave.
        all_notices: list[Notice] = []

        def run_deterministic_scenario():
            player = DomainPlayer("重播旅者", 120, 90, 14, 5)
            player.gold = 0
            player.salvage_materials = 4
            player.equip(BASIC_WEAPONS[0].clone())
            expensive_armor = Equipment(Slot.ARMOR, "精鋼護甲", "強化費較高", Stats(max_hp=20, defense=3), tier=Tier.EPIC, level=3)
            player.equip(expensive_armor)
            sell_a = Equipment(Slot.WEAPON, "戰利短劍", "可售出", Stats(atk=6), tier=Tier.RARE, level=3)
            sell_b = Equipment(Slot.TRINKET, "銀製徽章", "可售出", Stats(luck=0.05, speed=2), tier=Tier.GOOD, level=2)
            player.inventory.extend([sell_a, sell_b])
            engine = ExplorationEngine(player, random.Random(2026))
            trace = []

            routes = [r.name for r in engine.routes(2, 1)]
            trace.append(("routes", routes))

            # Shop: enter with 0G -> S -> invalid -> out of range -> sell #1 -> 0 back -> S -> sell #1 -> S (empty) -> buy #1 (default qty 1) -> 0 leave.
            _, shop_notices = _drive_scripted(
                engine.enter(RoomType.SHOP, 2),
                ["s", "abc", "9", "1", "0", "s", "1", "s", "1", "", "0"],
            )
            trace.extend(asdict(n) for n in shop_notices)

            # Campfire: enter -> 3 (forge) -> invalid -> out of range -> 2 (insufficient for epic armor) -> 1 (upgrade normal weapon) -> done.
            _, forge_notices = _drive_scripted(
                engine.enter(RoomType.CAMPFIRE, 2),
                ["3", "xyz", "9", "2", "1"],
            )
            trace.extend(asdict(n) for n in forge_notices)

            # Second campfire with one maxed item + one unmaxed item -> try maxed item -> cancel -> rest (1).
            player.weapon.upgrade_level = MAX_UPGRADE_LEVEL
            player.salvage_materials = 20
            _, mixed_notices = _drive_scripted(
                engine.enter(RoomType.CAMPFIRE, 2),
                ["3", "1", "0", "1"],
            )
            trace.extend(asdict(n) for n in mixed_notices)

            # Third campfire with all equipped items maxed -> all_max notice -> rest (1).
            player.armor.upgrade_level = MAX_UPGRADE_LEVEL
            _, all_max_notices = _drive_scripted(
                engine.enter(RoomType.CAMPFIRE, 2),
                ["3", "1"],
            )
            trace.extend(asdict(n) for n in all_max_notices)

            return (
                trace,
                player.gold,
                player.salvage_materials,
                player.weapon.upgrade_level,
                player.hp,
                len(player.inventory),
                shop_notices + forge_notices + mixed_notices + all_max_notices,
            )

        original_global_rng = random.getstate()
        with patch("builtins.input", side_effect=AssertionError), \
             patch("builtins.print", side_effect=AssertionError), \
             patch("random.random", side_effect=AssertionError), \
             patch("random.choice", side_effect=AssertionError):
            run_a = run_deterministic_scenario()
            run_b = run_deterministic_scenario()

        self.assertEqual(run_a[:6], run_b[:6])
        self.assertEqual(original_global_rng, random.getstate())
        self.assertGreater(run_a[1], 0)
        self.assertEqual(run_a[5], 0)
        all_notices.extend(run_a[6])

        # Also exercise empty-equipment campfire notice.
        naked = DomainPlayer("無裝者", 80, 80, 10, 2)
        naked_engine = ExplorationEngine(naked, random.Random(7))
        _, naked_notices = _drive_scripted(naked_engine.enter(RoomType.CAMPFIRE, 1), ["3", "1"])
        all_notices.extend(naked_notices)

        # 3. Validate every emitted notice is JSON-serializable, renderable via format_notice(), and uses semantic keys.
        semantic_kinds_seen = set()
        for notice in all_notices:
            payload = asdict(notice)
            self.assertEqual(json.loads(json.dumps(payload)), payload)
            rendered = format_notice(notice)
            self.assertIsInstance(rendered, str)
            self.assertTrue(rendered.strip())
            if notice.kind.startswith(("campfire_forge_", "shop_sell_")):
                semantic_kinds_seen.add(notice.kind)
                self.assertFalse(any(k.startswith("v") and k[1:].isdigit() for k in notice.data))
            if notice.kind.startswith("room_rules_"):
                num = int(notice.kind.split("_")[-1])
                self.assertLessEqual(num, 51)

        expected_semantic_kinds = {
            "shop_sell_option",
            "shop_sell_header",
            "shop_sell_item",
            "shop_sell_back",
            "shop_sell_choice",
            "shop_sell_invalid",
            "shop_sell_out_of_range",
            "shop_sell_done",
            "shop_sell_empty",
            "campfire_forge_option",
            "campfire_forge_empty",
            "campfire_forge_all_max",
            "campfire_forge_header",
            "campfire_forge_item",
            "campfire_forge_back",
            "campfire_forge_choice",
            "campfire_forge_invalid",
            "campfire_forge_out_of_range",
            "campfire_forge_item_max",
            "campfire_forge_insufficient",
            "campfire_forge_cancel",
            "campfire_forge_done",
        }
        self.assertTrue(expected_semantic_kinds.issubset(semantic_kinds_seen))

    def test_jobs_domain_isolation_and_meta_job_achievement_closure(self):
        # 1. Subprocess import isolation for roguelike.domain.jobs and roguelike.domain.room_rules.
        for module_name in ("roguelike.domain.jobs", "roguelike.domain.room_rules"):
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    f"import sys; import {module_name}; "
                    "forbidden = {'rich', 'utils', 'player', 'jobs', 'rooms', 'events', 'combat'}; "
                    "leaked = forbidden & set(sys.modules); "
                    "assert not leaked, f'leaked modules: {leaked}'",
                ],
                check=True,
            )

        # 2. Meta shop job purchases trigger corresponding achievements (domain + UI announcement).
        profile = Profile(soul=200)
        catalog_by_id = {item.id: item for item in SHOP_CATALOG}
        for item_id, job_type, ach_key in (
            ("job_paladin", JobType.PALADIN, AchievementKey.UNLOCK_PALADIN),
            ("job_necromancer", JobType.NECROMANCER, AchievementKey.UNLOCK_NECRO),
        ):
            item = catalog_by_id[item_id]
            self.assertTrue(item.can_buy(profile, item))
            profile.soul -= item.cost_calc(profile, item)
            item.apply_effect(profile)
            self.assertIn(job_type, profile.unlocked_jobs)
            self.assertTrue(profile.achievements[ach_key].unlocked)

        # Buy job_assassin via MetaShop UI and confirm achievement unlock banner renders.
        ui_profile = Profile(soul=100)
        available = [item for item in SHOP_CATALOG if item.can_buy(ui_profile, item)]
        assassin_idx = next(i for i, item in enumerate(available, start=1) if item.id == "job_assassin")
        buf = io.StringIO()
        test_console = Console(file=buf, force_terminal=False, color_system=None)
        with patch.object(meta_shop_ui, "console", test_console), \
             patch("builtins.input", side_effect=[str(assassin_idx), "0"]), \
             patch("time.sleep"):
            meta_shop_ui.open_meta_shop(ui_profile)
        self.assertIn(JobType.ASSASSIN, ui_profile.unlocked_jobs)
        self.assertTrue(ui_profile.achievements[AchievementKey.UNLOCK_ASSASSIN].unlocked)
        self.assertIn(f"解鎖成就：{AchievementKey.UNLOCK_ASSASSIN.title}", buf.getvalue())

        # 3. Legacy v3 profile with unlocked jobs but missing achievement records backfills on settlement.
        legacy_v3 = {
            "version": 3,
            "soul": 15,
            "stats": {
                "total_runs": 4,
                "total_deaths": 2,
                "total_victories": 2,
                "total_kills": 20,
                "max_floor": 12,
                "peformed_ac": 7,
                "perfect_ac": 3,
                "great_ac": 2,
                "good_ac": 1,
                "miss_ac": 1,
            },
            "upgrades": {"max_hp": 5, "atk": 1, "defense": 1, "potions": 0, "talent_choices": 4},
            "unlocked_jobs": ["warrior", "ranger", "mage", "assassin", "paladin", "necromancer"],
            "relics": {},
            "achievements": {},
        }
        restored = Profile.from_dict(legacy_v3)
        self.assertEqual(restored.stats.peformed_ac, 7)
        self.assertEqual(restored.achievements, {})

        run_result = RunResult(
            peformed_ac=1, perfect_ac=1, great_ac=0, good_ac=0, miss_ac=0,
            floor_reached=3, kills=2, gold=30, died=False, victory=False,
        )
        unlocked_first = restored.process_run_result(run_result)
        expected_job_achs = {
            AchievementKey.UNLOCK_RANGER,
            AchievementKey.UNLOCK_MAGE,
            AchievementKey.UNLOCK_ASSASSIN,
            AchievementKey.UNLOCK_PALADIN,
            AchievementKey.UNLOCK_NECRO,
        }
        self.assertTrue(expected_job_achs.issubset(set(unlocked_first)))
        for key in expected_job_achs:
            self.assertTrue(restored.achievements[key].unlocked)

        # Subsequent settlement must not re-grant already unlocked job achievements.
        unlocked_second = restored.process_run_result(run_result)
        self.assertFalse(expected_job_achs & set(unlocked_second))

    def test_interactive_inventory_salvage_swap_and_character_menu_display(self):
        crusader_sword = next(eq.clone() for eq in BASIC_WEAPONS if eq.base_name == "聖騎士巨劍")
        crusader_armor = next(eq.clone() for eq in BASIC_ARMORS if eq.base_name == "聖騎胸甲")
        salvage_target = Equipment(Slot.TRINKET, "破損護符", "分解目標", Stats(luck=0.02), tier=Tier.RARE, level=4)
        swap_armor = Equipment(Slot.ARMOR, "輕量戰袍", "換裝目標", Stats(max_hp=8, defense=2, speed=2), tier=Tier.GOOD, level=3)

        for cls in (DomainPlayer, InteractivePlayer):
            with self.subTest(player_cls=cls.__name__):
                player = cls("介面測試者", 100, 100, 12, 4)
                player.salvage_materials = 4
                buf = io.StringIO()
                rich_console = Console(file=buf, force_terminal=False, color_system=None)
                with redirect_stdout(buf):
                    player.equip(crusader_sword.clone())
                    player.equip(crusader_armor.clone())
                item_to_salvage = salvage_target.clone()
                item_to_swap = swap_armor.clone()
                expected_value = item_to_salvage.get_value()
                expected_materials = item_to_salvage.get_salvage_materials()
                player.inventory.extend([item_to_salvage, item_to_swap])

                # M menu -> I inventory -> inspect #1 -> D salvage -> inspect #1 (swap_armor) -> E equip -> 0 -> Enter.
                with patch.object(utils, "_console", rich_console), \
                     patch("builtins.input", side_effect=["i", "1", "d", "1", "e", "0", ""]), \
                     redirect_stdout(buf):
                    utils.show_character_menu(player)

                rendered = buf.getvalue()
                self.assertIn("鍛造素材: 4", rendered)
                self.assertIn("聖殿騎士 (2/2 件)", rendered)
                self.assertIn("防禦 +3、最大生命 +25、反傷 +3", rendered)
                self.assertIn(f"估值 {expected_value}G", rendered)
                self.assertIn(f"獲得 {expected_materials} 鍛造素材", rendered)
                self.assertEqual(player.salvage_materials, 4 + expected_materials)
                self.assertNotIn(item_to_salvage, player.inventory)
                self.assertIs(player.armor, item_to_swap)
                self.assertEqual(player.active_sets(), {})


if __name__ == "__main__":
    unittest.main()
