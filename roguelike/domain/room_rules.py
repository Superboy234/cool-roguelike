"""Room dispatch, shops, campfires, traps, and treasure operations."""
from __future__ import annotations
from roguelike.domain.player import Player
from roguelike.domain.equipment import (
    MAX_UPGRADE_LEVEL,
    choose_tier_for_drop,
    upgrade_cost,
)
from roguelike.domain.skills import SKILL_DATA
from roguelike.domain.rooms import RoomType
from roguelike.domain.exploration_types import Notice, Choice, Pause
from roguelike.domain.event_rules import EVENTS

SHOP_ITEM_TEMPLATES = [{'id': 'potion', 'name': '治療藥水', 'desc': '恢復生命值的必備品。', 'base_cost': 12, 'stackable': True}, {'id': 'potion_pack', 'name': '小型補給包', 'desc': '一次補充 2 瓶治療藥水。', 'base_cost': 22, 'stackable': True}, {'id': 'maxhp_up', 'name': '生命果實', 'desc': '最大 HP +5，並回復等量生命。', 'base_cost': 30, 'stackable': True}, {'id': 'skill_scroll', 'name': '隨機技能卷軸', 'desc': '學習一個尚未掌握的技能。', 'base_cost': 50, 'stackable': True}, {'id': 'random_gear', 'name': '神祕盲盒', 'desc': '獲得一件隨機裝備，自動評估。', 'base_cost': 60, 'stackable': True}, {'id': 'charm_evasion', 'name': '風之護符', 'desc': '閃避率 +1%。', 'base_cost': 45, 'stackable': True}, {'id': 'charm_luck', 'name': '幸運金幣', 'desc': '幸運值 +0.02。', 'base_cost': 65, 'stackable': True}, {'id': 'boots_speed', 'name': '輕便靴子', 'desc': '速度 +1。', 'base_cost': 45, 'stackable': True}, {'id': 'whetstone', 'name': '粗糙打磨石', 'desc': '永久提升基礎攻擊力 +2。', 'base_cost': 75, 'stackable': True}]

class RoomRules:

    def _generate_shop_inventory(self, floor: int):
        yield from ()
        pool = [item.copy() for item in SHOP_ITEM_TEMPLATES]
        self.rng.shuffle(pool)
        items = pool[:5]
        inflation = 1.0 + floor * 0.08
        for item in items:
            fluctuation = self.rng.uniform(0.9, 1.1)
            item['cost'] = int(item['base_cost'] * inflation * fluctuation)
        return sorted(items, key=lambda x: x['cost'])

    def _do_shop_sell(self, player: Player):
        yield from ()
        if not player.inventory:
            yield Notice('shop_sell_empty', {})
            return
        while player.inventory:
            yield Notice('shop_sell_header', {'gold': player.gold, 'count': len(player.inventory)})
            for i, eq in enumerate(player.inventory, start=1):
                slot_key = eq.slot.value if hasattr(eq.slot, 'value') else str(eq.slot)
                yield Notice('shop_sell_item', {
                    'index': i,
                    'slot': slot_key,
                    'name': eq.name,
                    'level': eq.level,
                    'value': eq.get_value(),
                })
            yield Notice('shop_sell_back', {})
            cmd = (yield Choice(Notice('shop_sell_choice', {}))).strip()
            if not cmd:
                continue
            if not (cmd.isascii() and cmd.isdigit()):
                yield Notice('shop_sell_invalid', {})
                continue
            choice = int(cmd)
            if choice == 0:
                return
            if choice < 1 or choice > len(player.inventory):
                yield Notice('shop_sell_out_of_range', {'max_index': len(player.inventory)})
                continue
            eq = player.inventory[choice - 1]
            eq_name = eq.name
            earned = Player.sell_equipment(player, eq)
            yield Notice('shop_sell_done', {
                'name': eq_name,
                'gold_gained': earned,
                'gold': player.gold,
            })

    def _do_shop(self, player: Player, floor: int):
        yield from ()
        if player.gold <= 0 and not player.inventory:
            yield Notice('room_rules_1', {})
            return
        items = (yield from self._generate_shop_inventory(floor))
        yield Notice('room_rules_2', {})
        while True:
            yield Notice('room_rules_3', {'v0': player.hp, 'v1': player.max_hp, 'v2': player.potions, 'v3': player.gold})
            affordable_any = any((player.gold >= item['cost'] for item in items))
            if not affordable_any and len(items) > 0:
                yield Notice('room_rules_4', {})
            for i, item in enumerate(items, start=1):
                can_buy = player.gold >= item['cost']
                yield Notice('shop_item', {'index': i, 'name': item['name'], 'cost': item['cost'], 'affordable': can_buy})
                yield Notice('room_rules_6', {'v0': item['desc']})
            yield Notice('shop_sell_option', {'count': len(player.inventory)})
            yield Notice('room_rules_7', {})
            cmd = (yield Choice(Notice('shop_choice', {}))).strip()
            if not cmd:
                continue
            if cmd.lower() == 's':
                yield from self._do_shop_sell(player)
                continue
            if not (cmd.isascii() and cmd.isdigit()):
                yield Notice('room_rules_9', {})
                continue
            choice = int(cmd)
            if choice == 0:
                yield Notice('room_rules_10', {})
                return
            if choice < 0 or choice > len(items):
                yield Notice('room_rules_11', {})
                continue
            item = items[choice - 1]
            cost = item['cost']
            if player.gold < cost:
                yield Notice('room_rules_12', {})
                continue
            qty = 1
            if item.get('stackable', False):
                max_qty = player.gold // cost
                if max_qty > 1:
                    ans = (yield Choice(Notice('shop_quantity', {'v0': max_qty}))).strip()
                    if ans:
                        if not (ans.isascii() and ans.isdigit()):
                            yield Notice('room_rules_14', {})
                            continue
                        qty = int(ans)
                        if qty < 1 or qty > max_qty:
                            yield Notice('room_rules_15', {})
                            continue
            total_cost = cost * qty
            player.gold -= total_cost
            iid = item['id']
            if iid == 'potion':
                player.potions += qty
                yield Notice('room_rules_16', {'v0': qty, 'v1': player.gold})
            elif iid == 'potion_pack':
                player.potions += 2 * qty
                yield Notice('room_rules_17', {'v0': qty, 'v1': 2 * qty, 'v2': player.gold})
            elif iid == 'maxhp_up':
                player.base_max_hp += 5 * qty
                player.hp += 5 * qty
                yield Notice('room_rules_18', {'v0': 5 * qty, 'v1': player.hp, 'v2': player.max_hp})
            elif iid == 'skill_scroll':
                for _ in range(qty):
                    all_ids = list(SKILL_DATA.keys())
                    self.rng.shuffle(all_ids)
                    for sid in all_ids:
                        if sid not in player.skills:
                            Player.add_skill(player, sid)
                            break
                    else:
                        refund = cost // 2
                        player.gold += refund
                        yield Notice('room_rules_19', {'v0': refund})
            elif iid == 'random_gear':
                for _ in range(qty):
                    yield from self.grant_random_equipment(player, floor)
            elif iid == 'charm_evasion':
                player.base_evasion += 0.01 * qty
                yield Notice('room_rules_20', {'v0': 1 * qty})
            elif iid == 'charm_luck':
                player.base_luck += 0.02 * qty
                yield Notice('room_rules_21', {})
            elif iid == 'boots_speed':
                player.base_speed += 1 * qty
                yield Notice('room_rules_22', {'v0': 1 * qty})
            elif iid == 'whetstone':
                player.base_atk += 2 * qty
                yield Notice('room_rules_23', {'v0': 2 * qty, 'v1': player.atk})

    def _do_treasure(self, player: Player, floor: int, rare: bool=False):
        yield from ()
        if rare:
            yield Notice('room_rules_24', {})
        else:
            yield Notice('room_rules_25', {})
        r = self.rng.random()
        if rare:
            if r < 0.25:
                gold = int(self.rng.randint(20 + floor * 3, 40 + floor * 4) * player.coin_boost)
                player.gold += gold
                yield Notice('room_rules_26', {'v0': gold})
            elif r < 0.5:
                player.potions += 2
                yield Notice('room_rules_27', {'v0': player.potions})
            elif r < 0.85:
                tier = choose_tier_for_drop(player.luck * 1.5 * player.itemdrop_rate, rng=self.rng)
                yield from self.grant_random_equipment(player, floor, forced_tier=tier)
            else:
                all_ids = list(SKILL_DATA.keys())
                self.rng.shuffle(all_ids)
                for sid in all_ids:
                    if sid not in player.skills:
                        Player.add_skill(player, sid)
                        yield Notice('room_rules_28', {})
                        break
                else:
                    gold = int((25 + floor * 3) * player.coin_boost)
                    player.gold += gold
                    yield Notice('room_rules_29', {'v0': gold})
            return
        if r < 0.35:
            gold = int(self.rng.randint(10 + floor * 2, 18 + floor * 3) * player.coin_boost)
            player.gold += gold
            yield Notice('room_rules_30', {'v0': gold})
        elif r < 0.6:
            player.potions += 1
            yield Notice('room_rules_31', {'v0': player.potions})
        elif r < 0.9:
            yield from self.grant_random_equipment(player, floor)
        else:
            all_ids = list(SKILL_DATA.keys())
            self.rng.shuffle(all_ids)
            for sid in all_ids:
                if sid not in player.skills:
                    Player.add_skill(player, sid)
                    yield Notice('room_rules_32', {})
                    break
            else:
                gold = int((20 + floor * 2) * player.coin_boost)
                player.gold += gold
                yield Notice('room_rules_33', {'v0': gold})

    def _do_campfire_forge(self, player: Player):
        yield from ()
        equipped = [
            (slot_key, eq)
            for slot_key, eq in (
                ('weapon', player.weapon),
                ('armor', player.armor),
                ('trinket', player.trinket),
            )
            if eq is not None
        ]
        if not equipped:
            yield Notice('campfire_forge_empty', {})
            return False
        if all(eq.upgrade_level >= MAX_UPGRADE_LEVEL for _, eq in equipped):
            yield Notice('campfire_forge_all_max', {'max_level': MAX_UPGRADE_LEVEL})
            return False

        min_cost = min(
            upgrade_cost(eq) for _, eq in equipped if eq.upgrade_level < MAX_UPGRADE_LEVEL
        )
        yield Notice('campfire_forge_header', {'materials': player.salvage_materials})
        for idx, (slot_key, eq) in enumerate(equipped, start=1):
            is_max = eq.upgrade_level >= MAX_UPGRADE_LEVEL
            cost = 0 if is_max else upgrade_cost(eq)
            affordable = (not is_max) and (player.salvage_materials >= cost)
            yield Notice('campfire_forge_item', {
                'index': idx,
                'slot': slot_key,
                'name': eq.name,
                'upgrade_level': eq.upgrade_level,
                'max_level': MAX_UPGRADE_LEVEL,
                'cost': cost,
                'is_max': is_max,
                'affordable': affordable,
            })
        if player.salvage_materials < min_cost:
            yield Notice('campfire_forge_insufficient', {
                'materials': player.salvage_materials,
                'needed': min_cost,
            })
            return False

        yield Notice('campfire_forge_back', {})
        while True:
            cmd = (yield Choice(Notice('campfire_forge_choice', {}))).strip()
            if not cmd:
                continue
            if not (cmd.isascii() and cmd.isdigit()):
                yield Notice('campfire_forge_invalid', {})
                continue
            choice = int(cmd)
            if choice == 0:
                yield Notice('campfire_forge_cancel', {})
                return False
            if choice < 1 or choice > len(equipped):
                yield Notice('campfire_forge_out_of_range', {'max_index': len(equipped)})
                continue
            _, target = equipped[choice - 1]
            if target.upgrade_level >= MAX_UPGRADE_LEVEL:
                yield Notice('campfire_forge_item_max', {
                    'name': target.name,
                    'max_level': MAX_UPGRADE_LEVEL,
                })
                continue
            cost = upgrade_cost(target)
            if player.salvage_materials < cost:
                yield Notice('campfire_forge_insufficient', {
                    'materials': player.salvage_materials,
                    'needed': cost,
                })
                continue
            ok, spent = Player.upgrade_equipment(player, target)
            if not ok:
                yield Notice('campfire_forge_insufficient', {
                    'materials': player.salvage_materials,
                    'needed': cost,
                })
                continue
            yield Notice('campfire_forge_done', {
                'name': target.name,
                'upgrade_level': target.upgrade_level,
                'cost': spent,
                'materials': player.salvage_materials,
            })
            return True

    def _do_campfire(self, player: Player):
        yield from ()
        yield Notice('room_rules_34', {})
        while True:
            yield Notice('room_rules_35', {'v0': player.hp, 'v1': player.max_hp})
            yield Notice('room_rules_36', {})
            yield Notice('room_rules_37', {})
            yield Notice('campfire_forge_option', {'materials': player.salvage_materials})
            cmd = (yield Choice(Notice('camp_choice', {}))).strip()
            if cmd == '1':
                healed = Player.heal_percent(player, 0.5)
                yield Notice('room_rules_39', {'v0': healed})
                break
            elif cmd == '2':
                healed = Player.heal_percent(player, 0.25)
                player.base_atk += 1
                yield Notice('room_rules_40', {'v0': healed, 'v1': player.atk})
                break
            elif cmd == '3':
                forged = (yield from self._do_campfire_forge(player))
                if forged:
                    break
            else:
                yield Notice('room_rules_41', {})

    def _do_trap(self, player: Player, floor: int):
        yield from ()
        yield Notice('room_rules_42', {})
        base_dead_chance = 0.06 + floor * 0.003
        avoid_chance = min(0.4, player.luck * 0.1 + player.evasion * 0.5)
        if (yield from self.deadly_check(player, base_dead_chance, 'agility', floor)):
            player.hp = 0
            yield Notice('room_rules_43', {})
            return (yield from self.survive(player))
        if self.rng.random() < avoid_chance:
            yield Notice('room_rules_44', {})
            if self.rng.random() < 0.3 + player.luck * 0.1:
                yield Notice('room_rules_45', {})
                yield from self.grant_random_item(player, floor)
            return True
        dmg_ratio = self.rng.uniform(0.15, 0.35)
        raw_dmg = int(player.max_hp * dmg_ratio)
        dmg = max(1, raw_dmg - int(player.defense * 0.2))
        player.hp = max(0, player.hp - dmg)
        player.combat_stats['dmg_taken'] += dmg
        yield Notice('room_rules_46', {'v0': dmg, 'v1': player.hp})
        if player.hp <= 0:
            return (yield from self.survive(player))
        return True

    def _choose_event(self, floor: int):
        yield from ()
        candidates = [e for e in EVENTS if e.min_floor <= floor <= e.max_floor and e.weight > 0]
        if not candidates:
            candidates = EVENTS
        total = sum((e.weight for e in candidates))
        r = self.rng.random() * total
        acc = 0.0
        for e in candidates:
            acc += e.weight
            if r <= acc:
                return e
        return candidates[-1]

    def _do_event(self, player: Player, floor: int):
        yield from ()
        event_def = (yield from self._choose_event(floor))
        if event_def.func is None:
            return ('alive', 0)
        return (yield from getattr(self, event_def.func)(player, floor))

    def handle_room(self, room: RoomType, player: Player, floor: int):
        yield from ()
        if room == RoomType.MONSTER:
            yield Notice('room_rules_47', {})
            yield Pause()
            enemies = (yield from self.generate_encounter(floor, 'normal'))
            result = (yield from self.fight(player, enemies, can_escape=True))
            kills = sum((1 for e in enemies if not e.is_alive()))
            if result == 'lose':
                return ('dead', kills)
            if result == 'win':
                yield from self.apply_battle_rewards(player, floor, RoomType.MONSTER, kills)
            return ('alive', kills)
        elif room == RoomType.ELITE:
            yield Notice('room_rules_48', {})
            yield Pause()
            enemies = (yield from self.generate_encounter(floor, 'elite'))
            result = (yield from self.fight(player, enemies, can_escape=False))
            kills = sum((1 for e in enemies if not e.is_alive()))
            if result == 'lose':
                return ('dead', kills)
            yield from self.apply_battle_rewards(player, floor, RoomType.ELITE, kills)
            if self.rng.random() < 0.3:
                yield Notice('room_rules_49', {})
                yield from self._do_treasure(player, floor)
            return ('alive', kills)
        elif room == RoomType.BOSS:
            yield Notice('room_rules_50', {})
            yield Pause()
            enemies = (yield from self.generate_encounter(floor, 'boss'))
            result = (yield from self.fight(player, enemies, can_escape=False))
            kills = sum((1 for e in enemies if not e.is_alive()))
            if result == 'lose':
                return ('dead', kills)
            yield from self.apply_battle_rewards(player, floor, RoomType.BOSS, kills)
            yield from self._do_treasure(player, floor, rare=True)
            return ('alive', kills)
        elif room == RoomType.CAMPFIRE:
            yield from self._do_campfire(player)
            return ('alive', 0)
        elif room == RoomType.TREASURE:
            yield from self._do_treasure(player, floor)
            return ('alive', 0)
        elif room == RoomType.RARE_TREASURE:
            yield Notice('room_rules_51', {})
            yield from self._do_treasure(player, floor, rare=True)
            return ('alive', 0)
        elif room == RoomType.SHOP:
            yield from self._do_shop(player, floor)
            return ('alive', 0)
        elif room == RoomType.TRAP:
            alive = (yield from self._do_trap(player, floor))
            return ('alive', 0) if alive else ('dead', 0)
        elif room == RoomType.EVENT:
            status, kills = (yield from self._do_event(player, floor))
            return (status, kills)
        return ('alive', 0)
