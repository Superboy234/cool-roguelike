"""Eight event rule sets yielding choices and notices."""
from __future__ import annotations
from typing import List
from dataclasses import dataclass
from roguelike.domain.player import Player
from roguelike.domain.equipment import choose_tier_for_drop
from roguelike.domain.skills import SKILL_DATA
from roguelike.domain.rooms import RoomType
from roguelike.domain.exploration_types import Notice, Choice, Pause

@dataclass
class EventDef:
    """
    事件定義：

    id:   事件內部 ID（儲存／除錯用）
    name: 事件顯示名稱（目前可以先不特別用到）
    min_floor / max_floor:
        出現樓層範圍（含端點）
    weight:
        權重（相對機率），暫時都先 1.0 也沒關係
    func:
        ExplorationEngine method name; each method yields requests and returns (status, kills)
    """
    id: str
    name: str
    min_floor: int = 1
    max_floor: int = 999
    weight: float = 1.0
    func: str | None = None

class EventRules:

    def _event_mysterious_altar(self, player: Player, floor: int):
        yield from ()
        '\n    事件：詭異石像\n    三個選項（只顯示描述，不顯示名稱）：\n      - 祈禱\n      - 供奉金幣\n      - 破壞石像\n    '
        yield Notice('event_rules_1', {})
        options = [('pray', '你考慮跪下來，對著石像默默祈禱。'), ('offer', '你想放點東西在石像前，也許能獲得庇佑。'), ('break', '你握緊武器，心想這種不祥的東西還是砸了比較好。')]
        shown = self.rng.sample(options, k=3)
        for i, (_, desc) in enumerate(shown, start=1):
            yield Notice('event_rules_2', {'v0': i, 'v1': desc})
        sel = (yield Choice(Notice('event_rules_3', {}), {'1', '2', '3'}, '1'))
        opt_id = shown[int(sel) - 1][0]
        if opt_id == 'pray':
            yield Pause()
            if (yield from self.deadly_check(player, 0.06, 'luck', floor)):
                player.hp = 0
                yield Notice('event_rules_4', {})
                return ('dead', 0)
            r = self.rng.random()
            if r < 0.5:
                healed = Player.heal_percent(player, 1.0)
                player.base_luck += 0.05
                yield Notice('event_rules_5', {'v0': healed, 'v1': player.luck})
            else:
                dmg = max(1, int(player.max_hp * 0.3))
                player.hp = max(1, player.hp - dmg)
                yield Notice('event_rules_6', {'v0': dmg, 'v1': player.hp})
            return ('alive', 0)
        if opt_id == 'offer':
            cost = 15 + floor * 2
            if player.gold <= 0:
                yield Notice('event_rules_7', {})
                return ('alive', 0)
            real_cost = min(cost, player.gold)
            player.gold -= real_cost
            yield Notice('event_rules_8', {'v0': real_cost})
            r = self.rng.random()
            if r < 0.4:
                player.base_max_hp += 5
                player.hp += 5
                yield Notice('event_rules_9', {'v0': player.max_hp, 'v1': player.hp})
            else:
                player.base_speed += 1
                player.base_evasion += 0.01
                yield Notice('event_rules_10', {'v0': player.speed})
            return ('alive', 0)
        yield Notice('event_rules_11', {})
        yield Pause()
        if self.rng.random() < 0.6:
            yield Notice('event_rules_12', {})
            enemies = (yield from self.generate_encounter(max(1, floor + 1), 'elite'))
            result = (yield from self.fight(player, enemies, can_escape=False))
            kills = sum((1 for e in enemies if not e.is_alive()))
            if result == 'lose':
                return ('dead', kills)
            yield from self.apply_battle_rewards(player, floor + 1, RoomType.ELITE, kills)
            return ('alive', kills)
        else:
            yield Notice('event_rules_13', {})
            tier = choose_tier_for_drop(player.luck * 2.0, rng=self.rng)
            yield from self.grant_random_equipment(player, floor + 1, forced_tier=tier)
            return ('alive', 0)

    def _event_wandering_traveler(self, player: Player, floor: int):
        yield from ()
        yield Notice('event_rules_14', {})
        options = [('donate', '你考慮給他一點金幣，當作路邊施捨。'), ('ask', '你打算坐下來，聽聽他有沒有什麼祕密。'), ('ignore', '你打算裝作沒看到，直接繞過去。')]
        shown = self.rng.sample(options, k=3)
        for i, (_, desc) in enumerate(shown, start=1):
            yield Notice('event_rules_15', {'v0': i, 'v1': desc})
        sel = (yield Choice(Notice('event_rules_16', {}), {'1', '2', '3'}, '1'))
        opt_id = shown[int(sel) - 1][0]
        if opt_id == 'ignore':
            yield Notice('event_rules_17', {})
            return ('alive', 0)
        if opt_id == 'donate':
            base_cost = 10 + floor * 2
            if player.gold < base_cost:
                yield Notice('event_rules_18', {})
                return ('alive', 0)
            give = min(player.gold, base_cost + self.rng.randint(0, base_cost))
            player.gold -= give
            yield Notice('event_rules_19', {'v0': give})
            r = self.rng.random()
            if r < 0.4:
                player.base_max_hp += 6
                player.hp += 6
                yield Notice('event_rules_20', {'v0': player.max_hp, 'v1': player.hp})
            elif r < 0.75:
                player.base_speed += 1
                yield Notice('event_rules_21', {'v0': player.speed})
            else:
                player.base_luck += 0.03
                yield Notice('event_rules_22', {'v0': player.luck})
            return ('alive', 0)
        yield Notice('event_rules_23', {})
        yield Pause()
        r = self.rng.random()
        if r < 0.7:
            all_ids = list(SKILL_DATA.keys())
            self.rng.shuffle(all_ids)
            for sid in all_ids:
                if sid not in player.skills:
                    Player.add_skill(player, sid)
                    yield Notice('event_rules_24', {})
                    break
            else:
                yield Notice('event_rules_25', {})
            return ('alive', 0)
        else:
            yield Notice('event_rules_26', {})
            enemies = (yield from self.generate_encounter(max(1, floor + 1), 'normal'))
            result = (yield from self.fight(player, enemies, can_escape=False))
            kills = sum((1 for e in enemies if not e.is_alive()))
            if result == 'lose':
                return ('dead', kills)
            yield from self.apply_battle_rewards(player, floor + 1, RoomType.MONSTER, kills)
            return ('alive', kills)

    def _event_cursed_pages(self, player: Player, floor: int):
        yield from ()
        yield Notice('event_rules_27', {})
        options = [('read', '你打算仔細看看這些詭異的文字。'), ('burn', '你覺得最安全的方式就是把它們燒掉。'), ('keep', '你決定先收進背包，日後再研究。')]
        shown = self.rng.sample(options, k=3)
        for i, (_, desc) in enumerate(shown, start=1):
            yield Notice('event_rules_28', {'v0': i, 'v1': desc})
        sel = (yield Choice(Notice('event_rules_29', {}), {'1', '2', '3'}, '1'))
        opt_id = shown[int(sel) - 1][0]
        if opt_id == 'keep':
            player.potions += 1
            player.base_luck -= 0.01
            yield Notice('event_rules_30', {'v0': player.luck})
            return ('alive', 0)
        if opt_id == 'burn':
            yield Notice('event_rules_31', {})
            r = self.rng.random()
            if r < 0.6:
                player.base_luck += 0.02
                yield Notice('event_rules_32', {'v0': player.luck})
            else:
                yield Notice('event_rules_33', {})
                enemies = (yield from self.generate_encounter(max(1, floor + 1), 'elite'))
                result = (yield from self.fight(player, enemies, can_escape=False))
                kills = sum((1 for e in enemies if not e.is_alive()))
                if result == 'lose':
                    return ('dead', kills)
                yield from self.apply_battle_rewards(player, floor + 1, RoomType.ELITE, kills)
                return ('alive', kills)
            return ('alive', 0)
        yield Notice('event_rules_34', {})
        yield Pause()
        if (yield from self.deadly_check(player, 0.04, 'luck', floor)):
            player.hp = 0
            yield Notice('event_rules_35', {})
            return ('dead', 0)
        r = self.rng.random()
        if r < 0.3:
            dmg = max(1, int(player.max_hp * 0.3))
            player.hp = max(1, player.hp - dmg)
            yield Notice('event_rules_36', {'v0': dmg, 'v1': player.hp})
            return ('alive', 0)
        elif r < 0.7:
            gain = 10 + floor * 3
            yield from self.gain_exp(player, gain)
            yield Notice('event_rules_37', {'v0': gain})
            return ('alive', 0)
        else:
            all_ids = list(SKILL_DATA.keys())
            self.rng.shuffle(all_ids)
            for sid in all_ids:
                if sid not in player.skills:
                    Player.add_skill(player, sid)
                    yield Notice('event_rules_38', {})
                    break
            else:
                gain = 15 + floor * 3
                yield from self.gain_exp(player, gain)
                yield Notice('event_rules_39', {'v0': gain})
            return ('alive', 0)

    def _event_forgotten_fountain(self, player: Player, floor: int):
        yield from ()
        '\n    新事件：遺忘之泉\n      - 大口喝下：高回復 / 少量 Debuff\n      - 用水洗傷口：穩定回復\n      - 舀一些帶走：小回復 + 小 Buff\n    '
        yield Notice('event_rules_40', {})
        options = [('drink', '你有點口渴，打算大口喝幾口泉水。'), ('wash', '你決定用泉水清洗傷口。'), ('bottle', '你拿出容器，想舀一些泉水帶走。')]
        shown = self.rng.sample(options, k=3)
        for i, (_, desc) in enumerate(shown, start=1):
            yield Notice('event_rules_41', {'v0': i, 'v1': desc})
        sel = (yield Choice(Notice('event_rules_42', {}), {'1', '2', '3'}, '1'))
        opt_id = shown[int(sel) - 1][0]
        if opt_id == 'drink':
            healed = Player.heal_percent(player, 0.7)
            player.base_luck += 0.01
            yield Notice('event_rules_43', {'v0': healed, 'v1': player.luck})
            if self.rng.random() < 0.2:
                player.base_speed -= 1
                player.base_speed = max(1, player.base_speed)
                yield Notice('event_rules_44', {})
            return ('alive', 0)
        if opt_id == 'wash':
            healed = Player.heal_percent(player, 0.4)
            player.base_evasion += 0.005
            yield Notice('event_rules_45', {'v0': healed})
            return ('alive', 0)
        healed = Player.heal_percent(player, 0.25)
        player.potions += 1
        yield Notice('event_rules_46', {'v0': healed, 'v1': player.potions})
        return ('alive', 0)

    def _event_abandoned_armory(self, player: Player, floor: int):
        yield from ()
        '\n    新事件：廢棄軍械庫\n      - 仔細整理搜尋：比較安全，獲得較穩定裝備或資源\n      - 隨便翻翻：可能踩到小陷阱，小傷 + 裝備\n      - 不碰：安全但沒東西\n    '
        yield Notice('event_rules_47', {})
        options = [('careful', '你打算小心翼翼地整理一下，再慢慢尋找有用的東西。'), ('quick', '你打算抓幾個看起來還不錯的裝備就走。'), ('leave', '這種地方總覺得會有陷阱，還是不要亂碰。')]
        shown = self.rng.sample(options, k=3)
        for i, (_, desc) in enumerate(shown, start=1):
            yield Notice('event_rules_48', {'v0': i, 'v1': desc})
        sel = (yield Choice(Notice('event_rules_49', {}), {'1', '2', '3'}, '1'))
        opt_id = shown[int(sel) - 1][0]
        if opt_id == 'leave':
            yield Notice('event_rules_50', {})
            return ('alive', 0)
        if opt_id == 'careful':
            yield Notice('event_rules_51', {})
            yield Pause()
            tier = choose_tier_for_drop(player.luck * 1.2, rng=self.rng)
            yield from self.grant_random_equipment(player, floor, forced_tier=tier)
            if self.rng.random() < 0.4:
                yield from self.grant_random_item(player, floor)
            return ('alive', 0)
        yield Notice('event_rules_52', {})
        dmg = max(1, int(player.max_hp * 0.1))
        player.hp = max(1, player.hp - dmg)
        yield Notice('event_rules_53', {'v0': dmg, 'v1': player.hp})
        yield from self.grant_random_equipment(player, floor)
        return ('alive', 0)

    def _event_gambling_imp(self, player: Player, floor: int):
        yield from ()
        '\n    新事件：賭徒小惡魔\n      - 大額賭博：高風險高報酬\n      - 小賭怡情：中等風險\n      - 不賭：安全\n    '
        yield Notice('event_rules_54', {})
        options = [('big', '你有點心動，想跟牠來一場大賭局。'), ('small', '你打算只玩玩小注，體驗一下就好。'), ('nope', '你對賭博沒什麼興趣，準備直接離開。')]
        shown = self.rng.sample(options, k=3)
        for i, (_, desc) in enumerate(shown, start=1):
            yield Notice('event_rules_55', {'v0': i, 'v1': desc})
        sel = (yield Choice(Notice('event_rules_56', {}), {'1', '2', '3'}, '1'))
        opt_id = shown[int(sel) - 1][0]
        if opt_id == 'nope':
            yield Notice('event_rules_57', {})
            return ('alive', 0)
        if opt_id == 'small':
            bet = min(player.gold, 10 + floor * 2)
            if bet <= 0:
                yield Notice('event_rules_58', {})
                return ('alive', 0)
            player.gold -= bet
            yield Notice('event_rules_59', {'v0': bet})
            r = self.rng.random()
            if r < 0.4:
                win = bet * 2
                player.gold += win
                yield Notice('event_rules_60', {'v0': win, 'v1': win - bet})
            elif r < 0.8:
                yield Notice('event_rules_61', {})
            else:
                player.base_luck += 0.02
                yield Notice('event_rules_62', {})
            return ('alive', 0)
        bet = min(player.gold, 30 + floor * 4)
        if bet <= 0:
            yield Notice('event_rules_63', {})
            return ('alive', 0)
        player.gold -= bet
        yield Notice('event_rules_64', {'v0': bet})
        r = self.rng.random()
        if r < 0.35:
            win = bet * 3
            player.gold += win
            player.base_luck -= 0.02
            yield Notice('event_rules_65', {'v0': win, 'v1': win - bet})
        elif r < 0.8:
            yield Notice('event_rules_66', {})
        else:
            yield Notice('event_rules_67', {})
            enemies = (yield from self.generate_encounter(max(1, floor + 1), 'elite'))
            result = (yield from self.fight(player, enemies, can_escape=True))
            kills = sum((1 for e in enemies if not e.is_alive()))
            if result == 'lose':
                return ('dead', kills)
            yield from self.apply_battle_rewards(player, floor + 1, RoomType.ELITE, kills)
            return ('alive', kills)
        return ('alive', 0)

    def _event_collapsed_tunnel(self, player: Player, floor: int):
        yield from ()
        '\n    新事件：坍塌通道\n      - 清理碎石：耗體力，有機率受傷，但可能找到裝備或金幣\n      - 勉強鑽過：可能擦傷，也可能練出身手\n      - 繞路離開：什麼也不發生\n    '
        yield Notice('event_rules_68', {})
        options = [('clear', '你捲起袖子，打算把碎石慢慢清開。'), ('sneak', '你試著側身從縫隙中鑽過去。'), ('back', '看起來太危險了，還是原路折返。')]
        shown = self.rng.sample(options, k=3)
        for i, (_, desc) in enumerate(shown, start=1):
            yield Notice('event_rules_69', {'v0': i, 'v1': desc})
        sel = (yield Choice(Notice('event_rules_70', {}), {'1', '2', '3'}, '1'))
        opt_id = shown[int(sel) - 1][0]
        if opt_id == 'back':
            yield Notice('event_rules_71', {})
            return ('alive', 0)
        if opt_id == 'clear':
            yield Notice('event_rules_72', {})
            yield Pause()
            raw = int(player.max_hp * 0.18) + self.rng.randint(0, 6)
            dmg = max(0, raw - player.defense)
            if dmg > 0:
                player.hp = max(1, player.hp - dmg)
                yield Notice('event_rules_73', {'v0': dmg, 'v1': player.hp})
            else:
                yield Notice('event_rules_74', {})
            if self.rng.random() < 0.55:
                yield Notice('event_rules_75', {})
                yield from self.grant_random_equipment(player, floor + 1)
            else:
                gain = 8 + floor * 3
                player.gold += gain
                yield Notice('event_rules_76', {'v0': gain, 'v1': player.gold})
            return ('alive', 0)
        yield Notice('event_rules_77', {})
        yield Pause()
        if self.rng.random() < 0.25:
            dmg = max(1, int(player.max_hp * 0.2))
            player.hp = max(1, player.hp - dmg)
            yield Notice('event_rules_78', {'v0': dmg, 'v1': player.hp})
        else:
            player.base_speed += 1
            yield Notice('event_rules_79', {'v0': player.speed})
        return ('alive', 0)

    def _event_glowing_mushrooms(self, player: Player, floor: int):
        yield from ()
        '\n    新事件：發光蘑菇洞\n      - 摘一個吃：高風險高報酬，可能大補也可能中毒\n      - 小心採集：獲得藥水或小幅增益\n      - 全部踩爛：有機率觸發戰鬥，或驅散詭異氣息\n    '
        yield Notice('event_rules_80', {})
        options = [('eat', '你挑了一朵看起來最飽滿的，打算嚐一口。'), ('collect', '你決定戴上手套，小心採集幾朵。'), ('stomp', '這東西看起來不妙，乾脆全部踩爛。')]
        shown = self.rng.sample(options, k=3)
        for i, (_, desc) in enumerate(shown, start=1):
            yield Notice('event_rules_81', {'v0': i, 'v1': desc})
        sel = (yield Choice(Notice('event_rules_82', {}), {'1', '2', '3'}, '1'))
        opt_id = shown[int(sel) - 1][0]
        if opt_id == 'eat':
            yield Notice('event_rules_83', {})
            yield Pause()
            r = self.rng.random()
            if r < 0.45:
                healed = Player.heal_percent(player, 0.6)
                player.base_luck += 0.02
                yield Notice('event_rules_84', {'v0': healed, 'v1': player.luck})
            elif r < 0.9:
                dmg = max(1, int(player.max_hp * 0.35))
                player.hp = max(1, player.hp - dmg)
                player.base_speed = max(1, player.base_speed - 1)
                yield Notice('event_rules_85', {'v0': dmg, 'v1': player.hp, 'v2': player.speed})
            else:
                all_ids = list(SKILL_DATA.keys())
                self.rng.shuffle(all_ids)
                for sid in all_ids:
                    if sid not in player.skills:
                        Player.add_skill(player, sid)
                        yield Notice('event_rules_86', {})
                        break
                else:
                    yield from self.gain_exp(player, 15 + floor * 3)
                    yield Notice('event_rules_87', {})
            return ('alive', 0)
        if opt_id == 'collect':
            yield Notice('event_rules_88', {})
            r = self.rng.random()
            if r < 0.5:
                player.potions += 1
                yield Notice('event_rules_89', {'v0': player.potions})
            else:
                yield from self.grant_random_item(player, floor + 1)
                yield Notice('event_rules_90', {})
            player.base_luck += 0.01
            yield Notice('event_rules_91', {'v0': player.luck})
            return ('alive', 0)
        yield Notice('event_rules_92', {})
        r = self.rng.random()
        if r < 0.5:
            player.base_luck += 0.02
            yield Notice('event_rules_93', {'v0': player.luck})
            return ('alive', 0)
        yield Notice('event_rules_94', {})
        enemies = (yield from self.generate_encounter(max(1, floor + 1), 'normal'))
        result = (yield from self.fight(player, enemies, can_escape=True))
        kills = sum((1 for e in enemies if not e.is_alive()))
        if result == 'lose':
            return ('dead', kills)
        yield from self.apply_battle_rewards(player, floor + 1, RoomType.MONSTER, kills)
        return ('alive', kills)
EVENTS: List[EventDef] = [EventDef(id='mysterious_altar', name='詭異石像', func='_event_mysterious_altar'), EventDef(id='wandering_traveler', name='流浪旅人', func='_event_wandering_traveler'), EventDef(id='cursed_pages', name='詛咒書頁', func='_event_cursed_pages'), EventDef(id='forgotten_fountain', name='遺忘之泉', func='_event_forgotten_fountain'), EventDef(id='abandoned_armory', name='廢棄軍械庫', func='_event_abandoned_armory'), EventDef(id='gambling_imp', name='賭徒小惡魔', func='_event_gambling_imp'), EventDef(id='collapsed_tunnel', name='坍塌通道', func='_event_collapsed_tunnel'), EventDef(id='glowing_mushrooms', name='發光蘑菇洞', func='_event_glowing_mushrooms')]
