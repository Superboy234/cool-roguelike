import json
import unittest
from unittest.mock import patch

from roguelike.domain.progression import AchievementKey, JobType, Profile, RunResult
from roguelike.domain.shop import SHOP_CATALOG, make_relic_item


class ProgressionTests(unittest.TestCase):
    def test_result_preserves_rewards_statistics_and_unlocks(self):
        profile = Profile()
        result = RunResult(4, 1, 1, 1, 1, 10, 9, 150, True, dmg_dealt=42)
        with patch("roguelike.domain.progression.time.time", return_value=123.0):
            unlocked = profile.process_run_result(result)
        self.assertEqual(profile.soul, 18)
        self.assertEqual(profile.stats.total_runs, 1)
        self.assertEqual(profile.stats.total_deaths, 1)
        self.assertEqual(profile.stats.total_kills, 9)
        self.assertEqual(profile.stats.peformed_ac, 4)
        self.assertEqual(profile.stats.dmg_dealt, 42)
        self.assertEqual(profile.unlocked_jobs, [JobType.WARRIOR, JobType.RANGER, JobType.MAGE])
        self.assertIn(AchievementKey.UNLOCK_MAGE, unlocked)
        self.assertEqual(profile.achievements[AchievementKey.FIRST_RUN].unlocked_at, 123.0)
        self.assertEqual(Profile.from_dict(json.loads(json.dumps(profile.to_dict()))).to_dict(), profile.to_dict())

    def test_surviving_run_counts_as_victory_without_death_bonus(self):
        profile = Profile()
        profile.process_run_result(RunResult(0, 0, 0, 0, 0, 1, 0, 0, False))
        self.assertEqual(profile.soul, 1)
        self.assertEqual(profile.stats.total_victories, 1)
        self.assertEqual(profile.stats.total_deaths, 0)

    def test_legacy_relic_level_migrates_to_amount(self):
        profile = Profile.from_dict({"relics": {"iron_heart": {"level": 3}}})
        self.assertEqual(profile.relics["iron_heart"].amount, 3)
        self.assertEqual(profile.relics["iron_heart"].level, 1)
        self.assertEqual(Profile.from_dict(profile.to_dict()).to_dict(), profile.to_dict())

    def test_amount_takes_precedence_over_legacy_level(self):
        profile = Profile.from_dict({"relics": {"iron_heart": {"level": 3, "amount": 5}}})
        self.assertEqual(profile.relics["iron_heart"].amount, 5)

    def test_achievement_unlock_is_not_repeated(self):
        profile = Profile()
        self.assertTrue(profile.unlock_achievement(AchievementKey.FIRST_RUN))
        timestamp = profile.achievements[AchievementKey.FIRST_RUN].unlocked_at
        self.assertFalse(profile.unlock_achievement(AchievementKey.FIRST_RUN))
        self.assertEqual(profile.achievements[AchievementKey.FIRST_RUN].unlocked_at, timestamp)

    def test_relic_cost_and_purchase_limit(self):
        profile = Profile()
        item = make_relic_item("iron_heart", "鐵心", "測試", 18, 6, max_amount=2)
        self.assertEqual(item.cost_calc(profile, item), 18)
        item.apply_effect(profile)
        self.assertEqual(item.cost_calc(profile, item), 24)
        self.assertTrue(item.can_buy(profile, item))
        item.apply_effect(profile)
        self.assertFalse(item.can_buy(profile, item))

    def test_catalog_upgrade_and_job_effects(self):
        profile = Profile()
        items = {item.id: item for item in SHOP_CATALOG}
        self.assertEqual(len(items), len(SHOP_CATALOG))
        items["hp"].apply_effect(profile)
        self.assertEqual(profile.perm_max_hp, 5)
        items["job_assassin"].apply_effect(profile)
        self.assertIn(JobType.ASSASSIN, profile.unlocked_jobs)
        self.assertFalse(items["job_assassin"].can_buy(profile, items["job_assassin"]))
