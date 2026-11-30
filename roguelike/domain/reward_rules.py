"""Encounter, equipment, loot, and battle reward operations."""
from __future__ import annotations
from roguelike.domain.player import Player
from roguelike.domain.enemies import create_enemy
from roguelike.domain.equipment import BASIC_WEAPONS, BASIC_ARMORS, BASIC_TRINKETS, choose_tier_for_drop, create_equipment
from roguelike.domain.rooms import RoomType
from roguelike.domain.exploration_types import Notice

class RewardRules:

    def deadly_check(self, player: Player, base_prob: float, mode: str, floor: int):
        yield from ()
        base_prob = max(0.0, base_prob)
        if base_prob <= 0.0:
            return False
        if mode == 'luck':
            L = max(0.0, min(player.luck, 1.0))
            if L >= 0.3:
                return False
            factor = (0.3 - L) / 0.3
            p = base_prob * factor
        elif mode == 'agility':
            score = player.speed + player.evasion * 50.0
            target = 12.0 + floor * 1.2
            if score >= target:
                return False
            factor = (target - score) / target
            factor = max(0.25, min(1.0, factor))
            p = base_prob * factor
        else:
            p = base_prob
        p = max(0.0, min(p, base_prob))
        return self.rng.random() < p

    def generate_encounter(self, floor: int, kind: str):
        yield from ()
        if kind == 'normal':
            n = 1 if self.rng.random() < 0.6 else 2
            if floor >= 6 and self.rng.random() < 0.15:
                n = 3
            enemies = [create_enemy(floor, 'normal', rng=self.rng) for _ in range(n)]
        elif kind == 'elite':
            if self.rng.random() < 0.7:
                enemies = [create_enemy(floor, 'elite', rng=self.rng)]
            else:
                enemies = [create_enemy(floor, 'elite', rng=self.rng), create_enemy(floor, 'normal', rng=self.rng)]
        else:
            enemies = [create_enemy(floor, 'boss', rng=self.rng)]
            if self.rng.random() < 0.6:
                guard_kind = 'elite' if self.rng.random() < 0.5 else 'normal'
                guard_floor = max(1, floor - 2)
                enemies.append(create_enemy(guard_floor, guard_kind, rng=self.rng))
        return enemies

    def grant_random_equipment(self, player: Player, floor: int, forced_tier: str | None=None):
        yield from ()
        pool_name, pool = self.rng.choice([('武器', BASIC_WEAPONS), ('護甲', BASIC_ARMORS), ('飾品', BASIC_TRINKETS)])
        proto = self.rng.choice(pool)
        tier = forced_tier if forced_tier else choose_tier_for_drop(player.itemdrop_rate * player.luck * 1.5, rng=self.rng)
        base_level = max(1, (floor + player.level) // 2)
        level = max(1, base_level + self.rng.randint(-1, 1))
        eq = create_equipment(proto, tier=tier, level=level, rng=self.rng)
        yield Notice('equipment_found', {'slot': eq.slot, 'tier': tier, 'name': eq.name})
        Player.consider_new_equipment(player, eq)

    def grant_random_item(self, player: Player, floor: int):
        yield from ()
        r = self.rng.random()
        if r < 0.35:
            player.potions += 1
            yield Notice('reward_rules_2', {'v0': player.potions})
        elif r < 0.55:
            player.base_max_hp += 3
            player.hp += 3
            yield Notice('reward_rules_3', {'v0': player.max_hp, 'v1': player.hp})
        elif r < 0.7:
            player.base_speed += 1
            yield Notice('reward_rules_4', {'v0': player.speed})
        elif r < 0.85:
            player.base_luck += 0.01
            yield Notice('reward_rules_5', {'v0': player.luck})
        else:
            player.base_crit_rate += 0.01
            player.base_lucky_rate += 0.01
            yield Notice('reward_rules_6', {})

    def handle_post_battle_loot(self, player: Player, floor: int, room: RoomType, kills: int):
        yield from ()
        if kills <= 0:
            return
        if room == RoomType.MONSTER:
            gear_chance = 0.18 + floor * 0.01
            item_chance = 0.35 + floor * 0.01
            rolls = max(1, kills)
        elif room == RoomType.ELITE:
            gear_chance = 0.35 + floor * 0.02
            item_chance = 0.6 + floor * 0.01
            rolls = max(1, kills + 1)
        elif room == RoomType.BOSS:
            gear_chance = 0.7
            item_chance = 0.8
            rolls = max(2, kills + 1)
        else:
            gear_chance = 0.2 + floor * 0.01
            item_chance = 0.4 + floor * 0.01
            rolls = max(1, kills)
        gear_chance = min(0.95, max(0.05, gear_chance * player.itemdrop_rate))
        item_chance = min(0.95, max(0.05, item_chance * player.itemdrop_rate))
        for _ in range(rolls):
            if self.rng.random() < item_chance:
                yield from self.grant_random_item(player, floor)
        for _ in range(rolls):
            if self.rng.random() < gear_chance:
                yield from self.grant_random_equipment(player, floor)

    def apply_battle_rewards(self, player: Player, floor: int, room: RoomType, kills: int):
        yield from ()
        if kills <= 0:
            return
        if room == RoomType.MONSTER:
            base_exp = 7 + floor * 3
            base_gold = 5 + floor * 2
            exp = max(1, base_exp + self.rng.randint(-3, 3)) * kills
            gold = max(0, base_gold + self.rng.randint(-2, 3)) * kills
            msg = Notice('reward_rules_7', {'v0': exp, 'v1': gold})
        elif room == RoomType.ELITE:
            base_exp = 15 + floor * 4
            base_gold = 12 + floor * 3
            exp = max(1, base_exp + self.rng.randint(-4, 4)) * kills
            gold = max(0, base_gold + self.rng.randint(-3, 5)) * kills
            msg = Notice('reward_rules_8', {'v0': exp, 'v1': gold})
        elif room == RoomType.BOSS:
            base_exp = 40 + floor * 6
            base_gold = 30 + floor * 4
            exp = max(1, base_exp + self.rng.randint(-10, 10)) * kills
            gold = max(0, base_gold + self.rng.randint(-8, 10)) * kills
            msg = Notice('reward_rules_9', {'v0': exp, 'v1': gold})
        else:
            base_exp = 6 + floor * 2
            base_gold = 4 + floor * 2
            exp = max(1, base_exp + self.rng.randint(-2, 3)) * kills
            gold = max(0, base_gold + self.rng.randint(-2, 3)) * kills
            msg = Notice('reward_rules_10', {'v0': exp, 'v1': gold})
        yield msg
        soul_stacks = player.relics.get('soul_collector', 0)
        if soul_stacks > 0:
            rate = 0.1 + 0.05 * (soul_stacks - 1)
            bonus_exp = int(exp * rate)
            bonus_gold = int(gold * rate)
            exp += bonus_exp
            gold += bonus_gold
            yield Notice('reward_rules_12', {'v0': bonus_exp, 'v1': bonus_gold})
        exp_stacks = player.relics.get('exp_book', 0)
        if exp_stacks > 0:
            bonus_exp = int(exp * (0.15 * exp_stacks))
            exp += bonus_exp
            yield Notice('reward_rules_13', {'v0': bonus_exp})
        gold_stacks = player.relics.get('golden_touch', 0)
        if gold_stacks > 0:
            bonus_gold = int(gold * (0.2 * gold_stacks))
            gold += bonus_gold
            yield Notice('reward_rules_14', {'v0': bonus_gold})
        yield from self.gain_exp(player, exp)
        player.gold += int(gold * player.coin_boost)
        yield from self.handle_post_battle_loot(player, floor, room, kills)
