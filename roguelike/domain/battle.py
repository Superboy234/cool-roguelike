"""Headless battle engine: actions and QTE results in, state and events out."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable, Optional, List, Dict
import random
from roguelike.domain.combat_rules import *
from roguelike.domain.status_effect import *
from roguelike.domain import elements as elem_sys
from roguelike.domain.skills import SKILL_DATA
from roguelike.domain.battle_events import BattleEvent

@dataclass(frozen=True)
class Action:
    kind: str
    target: int | None = None
    skill: str | None = None
    qte: dict | None = None
BEHAVIOR_ON_HIT_STATUS = {'poison': {'effect': EFF_POISON, 'chance': 0.4, 'level': 1, 'duration': 3}, 'crippler': {'effect': EFF_SPD_DOWN, 'chance': 0.3, 'level': 1, 'duration': 3}, 'weakener': {'effect': EFF_ATK_DOWN, 'chance': 0.3, 'level': 1, 'duration': 3}, 'sunderer': {'effect': EFF_DEF_DOWN, 'chance': 0.3, 'level': 1, 'duration': 3}}

class BattleEngine:

    def __init__(self, player, enemies, can_escape=True, rng=None):
        self.player = player
        self.enemies = list(enemies)
        self.can_escape = can_escape
        self.rng = rng if rng is not None else random.Random()
        self.events = []
        self.outcome = None
        self.round = 0
        self.ready = False
        self.last_skill_id = None
        self.skill_id = None
        self._qte = None
        for entity in [player, *self.enemies]:
            init_effects(entity)

    def apply_effect(self, *args, **kwargs):
        return apply_effect(*args, rng=self.rng, **kwargs)

    def emit(self, event):
        self.events.append(event)

    def drain_events(self):
        result, self.events = (self.events, [])
        return result

    def qte_result(self, **kwargs):
        return self._qte

    def close(self):
        for entity in [self.player, *self.enemies]:
            entity.active_effects.clear()

    def _finish(self):
        if not self.player.is_alive():
            self.outcome = 'lose'
        elif not any((e.is_alive() for e in self.enemies)):
            self.outcome = 'win'
        if self.outcome:
            self.close()
        return self.outcome

    def begin_turn(self):
        if self.outcome or self.ready:
            return
        self.round += 1
        self._tick_skill_cooldowns(self.player)
        for event in process_turn_effects(self.player):
            self.emit(event)
        if not self.player.is_alive():
            self.check_survival_mechanics(self.player)
        for enemy in self.enemies:
            if enemy.is_alive():
                for event in process_turn_effects(enemy):
                    self.emit(event)
        self.ready = True
        self._finish()

    def required_qte(self, action):
        if action.kind == 'attack':
            return 'single'
        if action.kind == 'skill':
            data = SKILL_DATA.get(action.skill, {})
            if data.get('power', {}).get('stat', 'none') != 'none':
                return data.get('ac_type')
        return None

    def act(self, action):
        self.begin_turn()
        if self.outcome:
            return False
        player = self.player
        target = None
        if action.target is not None:
            if not 0 <= action.target < len(self.enemies):
                return False
            target = self.enemies[action.target]
            if not target.is_alive():
                return False
        if action.kind == 'attack' and target is None:
            return False
        if action.kind == 'skill':
            data = SKILL_DATA.get(action.skill)
            if action.skill not in player.skills or not data or player.skill_cd.get(action.skill, 0) > 0:
                return False
            if data.get('target', 'single') in ('single', 'self_and_enemy') and target is None:
                return False
        qte = self.required_qte(action)
        if qte and (not isinstance(action.qte, dict) or action.qte.get('rating') not in ('perfect', 'great', 'good', 'miss')):
            return False
        self._qte = action.qte
        defending = action.kind == 'defend'
        if action.kind == 'attack':
            damage = self._player_basic_attack(player, target)
            self.emit(BattleEvent('attack_damage', {'target': target.name, 'damage': damage}))
        elif action.kind == 'skill':
            self.skill_id = action.skill
            if not self._player_use_skill(player, self.enemies, lambda: target):
                return False
        elif action.kind == 'defend':
            self.emit(BattleEvent('defend', {}))
        elif action.kind == 'potion':
            if player.potions <= 0 or player.hp >= player.max_hp:
                return False
            amount = min(player.max_hp - player.hp, max(5, int(player.max_hp * min(0.4 + 0.01 * player.relics.get('potion_belt', 0), 0.75))))
            player.hp += amount
            player.potions -= 1
            player.combat_stats['healing_done'] += amount
            self.emit(BattleEvent('potion_heal', {'amount': amount}))
        elif action.kind == 'escape' and self.can_escape:
            alive = [e for e in self.enemies if e.is_alive()]
            speed = get_eff_stat(player, 'speed', player.speed)
            average = sum((get_eff_stat(e, 'speed', e.speed) for e in alive)) / len(alive)
            if self.rng.random() < escape_chance(speed, average):
                self.outcome = 'escape'
                self.close()
                self.emit(BattleEvent('escaped', {}))
                return True
            self.emit(BattleEvent('escape_failed', {}))
        else:
            return False
        if not self._finish():
            for enemy in self.enemies:
                if enemy.is_alive() and (not self._enemy_turn(player, enemy, defending)):
                    break
            self._finish()
        self.ready = False
        return True

    def check_survival_mechanics(self, player: Player) -> bool:
        """集中處理玩家受到致命傷害時的復活/鎖血機制"""
        if player.hp > 0:
            return True
        feathers = player.relics.get('phoenix_feather', 0)
        miracle = player.has_flag('survive_lethal') if not feathers else False
        result = resolve_survival(player.hp, player.max_hp, feathers, miracle, self.rng.random() if miracle else 1.0)
        player.hp = result.hp
        if result.consumed_feather:
            player.relics['phoenix_feather'] -= 1
            player.combat_stats['healing_done'] += result.hp
            self.emit(BattleEvent('phoenix_revived', {}))
            return True
        if result.miracle:
            self.emit(BattleEvent('miracle_survived', {}))
            return True
        return False

    def _record_ac_stats(self, player: Player, res: dict) -> None:
        logs = res.get('log', [])
        if not logs:
            player.ac_stats['peformed'] += 1
            rating = res.get('rating', 'miss').lower()
            if rating in player.ac_stats:
                player.ac_stats[rating] += 1
            else:
                player.ac_stats['miss'] += 1
            return
        for entry in logs:
            player.ac_stats['peformed'] += 1
            rating = entry.get('rating', 'miss').lower()
            if rating in player.ac_stats:
                player.ac_stats[rating] += 1
            else:
                player.ac_stats['miss'] += 1

    def _calc_dodge_chance(self, base_evasion: float, luck: float) -> float:
        return dodge_chance(base_evasion, luck)

    def _calc_lucky_hit_chance(self, player: Player) -> float:
        return lucky_hit_chance(player.lucky_rate, player.luck)

    def _tick_skill_cooldowns(self, player: Player) -> None:
        player.skill_cd.update(tick_cooldowns(player.skill_cd))

    def _player_basic_attack(self, player: Player, enemy: Enemy, element: str='physical', forced_hit: bool=False) -> int:
        if element == 'physical':
            if player.has_flag('fire_imbued'):
                element = 'fire'
            elif player.has_flag('ice_imbued'):
                element = 'ice'
            elif player.weapon is not None and player.weapon.element and player.weapon.element != 'physical':
                element = player.weapon.element
        eff_spd = get_eff_stat(player, 'speed', player.speed)
        hz = max(0.4, 0.85 - eff_spd * 0.01)
        enemy_name_col = enemy.name
        res = self.qte_result(ac='single', mult_map=ATK_MULT, ac_params={'prompt': '', 'freq_hz': hz})
        self._record_ac_stats(player, res)
        total_mult_val = res.get('total_mult', 1.0)
        if 'total_mult' in res:
            self.emit(BattleEvent('attack_qte_multiplier', {'multiplier': total_mult_val}))
        mult = ATK_MULT.get(res['rating'], 0.0)
        if res['rating'] == 'perfect':
            self.emit(BattleEvent('attack_perfect', {}))
            forced_hit = True
        elif res['rating'] == 'miss':
            self.emit(BattleEvent('attack_missed', {}))
        enemy_evasion = get_eff_stat(enemy, 'evasion', enemy.evasion)
        dodge = self._calc_dodge_chance(enemy_evasion, enemy.luck)
        if self.rng.random() < dodge and (not forced_hit):
            self.emit(BattleEvent('enemy_dodged', {'actor': enemy_name_col}))
            return 0
        player_atk = int(get_eff_stat(player, 'atk', player.atk))
        enemy_def = int(get_eff_stat(enemy, 'defense', enemy.defense))
        player_crit_rate = get_eff_stat(player, 'crit_rate', player.crit_rate)
        player_crit_mult = get_eff_stat(player, 'crit_mult', player.crit_mult)
        variance = self.rng.randint(-2, 2)
        raw = player_atk + variance
        dmg = base_damage(raw, enemy_def)
        mul_elem = elem_sys.get_element_multiplier(element, enemy.element)
        if mul_elem > 1.0:
            self.emit(BattleEvent('element_advantage', {}))
            player.combat_stats['elem_advantage'] += 1
        elif mul_elem < 1.0:
            self.emit(BattleEvent('element_resisted', {}))
            player.combat_stats['elem_disadvantage'] += 1
        damage_result = resolve_damage(dmg, mult, mul_elem, player_crit_rate, player_crit_mult, self._calc_lucky_hit_chance(player), self.rng.random(), self.rng.random())
        dmg = damage_result.damage
        if damage_result.critical:
            self.emit(BattleEvent('critical', {}))
            player.combat_stats['crits'] += 1
        if damage_result.lucky:
            self.emit(BattleEvent('lucky_hit', {}))
            player.combat_stats['lucky_hits'] += 1
        enemy.hp = max(0, enemy.hp - dmg)
        player.combat_stats['dmg_dealt'] += dmg
        if dmg > 0:
            if element == 'fire' and player.has_flag('fire_imbued'):
                eff_msg = self.apply_effect(enemy, EFF_POISON, level=1, duration=2, chance=0.4)
                if eff_msg:
                    self.emit(eff_msg)
            elif element == 'ice' and player.has_flag('ice_imbued'):
                eff_msg = self.apply_effect(enemy, EFF_SPD_DOWN, level=1, duration=2, chance=0.4)
                if eff_msg:
                    self.emit(eff_msg)
            if player.has_flag('lifesteal_attacks'):
                heal_ls = max(1, int(dmg * 0.08))
                player.hp = min(player.max_hp, player.hp + heal_ls)
                player.combat_stats['healing_done'] += heal_ls
                self.emit(BattleEvent('lifesteal', {'amount': heal_ls}))
            elif player.relics.get('vampire_tooth', 0) > 0:
                if self.rng.random() < 0.2:
                    heal_vt = max(1, int(dmg * 0.1 * player.relics['vampire_tooth']))
                    player.hp = min(player.max_hp, player.hp + heal_vt)
                    player.combat_stats['healing_done'] += heal_vt
                    self.emit(BattleEvent('vampire_heal', {'amount': heal_vt}))
        return dmg

    def _apply_skill_status_effects(self, player: Player, target: Any, effects: List[Dict[str, Any]]):
        for effect in effects:
            target_type = effect.get('target')
            eff_id = effect.get('effect')
            level = effect.get('level', 1)
            duration = effect.get('duration', 3)
            chance = effect.get('chance', 1.0)
            actual_target = player if target_type == 'self' else target
            if not actual_target:
                continue
            msg = self.apply_effect(actual_target, eff_id, level, duration, chance)
            if msg:
                self.emit(msg)

    def _player_use_skill(self, player: Player, enemies: List[Enemy], choose_target_fn: Callable[[], Optional[Enemy]]) -> bool:
        sid = self.skill_id
        if not sid:
            return False
        data = SKILL_DATA.get(sid, {})
        if not data:
            self.emit(BattleEvent('skill_unknown', {}))
            return False
        cur_cd = int(player.skill_cd.get(sid, 0))
        if cur_cd > 0:
            self.emit(BattleEvent('skill_cooldown', {'skill': sid, 'remaining': cur_cd}))
            return False
        target_type = data.get('target', 'single')
        enemy = None
        if target_type in ('single', 'self_and_enemy'):
            enemy = choose_target_fn()
            if not enemy:
                return False
        skill_col = sid
        self.emit(BattleEvent('skill_cast', {'skill': skill_col}))
        if 'hp_cost_pct' in data:
            cost = max(1, int(player.max_hp * data['hp_cost_pct']))
            player.hp = max(1, player.hp - cost)
            self.emit(BattleEvent('skill_hp_cost', {'amount': cost}))
        if data.get('special') == 'suicide':
            self.emit(BattleEvent('suicide_cast', {}))
            dmg = int(player.hp * 69)
            for e in enemies:
                if e.is_alive():
                    e.hp = max(0, e.hp - dmg)
            player.hp = 0
            self.emit(BattleEvent('suicide_damage', {'damage': dmg}))
            self.check_survival_mechanics(player)
            self.last_skill_id = sid
            return True
        targets: List[Enemy] = []
        if target_type == 'single':
            if enemy:
                targets = [enemy]
        elif target_type == 'all_enemies':
            targets = [e for e in enemies if e.is_alive()]
        elif target_type in ('self', 'self_and_enemy'):
            if target_type == 'self_and_enemy' and enemy and (enemy.element == 'shadow'):
                targets = [enemy]
            elif data.get('power', {}).get('stat') != 'none' and enemy:
                targets = [enemy]
        ac_mult = 1.0
        forced_hit = False
        ac_type = data.get('ac_type')
        if ac_type and targets:
            eff_spd = get_eff_stat(player, 'speed', player.speed)
            hz = max(0.4, 0.85 - eff_spd * 0.01)
            res = self.qte_result(ac=ac_type, ac_params={'prompt': '', 'freq_hz': hz})
            self._record_ac_stats(player, res)
            if 'total_mult' in res:
                ac_mult = res['total_mult']
                self.emit(BattleEvent('skill_qte_multiplier', {'multiplier': ac_mult}))
            elif 'rating' in res:
                ac_mult = ATK_MULT.get(res['rating'], 0.0)
            if res.get('rating') == 'perfect':
                self.emit(BattleEvent('skill_perfect', {}))
                forced_hit = True
            elif res.get('rating') == 'miss':
                self.emit(BattleEvent('skill_missed', {}))
        total_dmg_dealt = 0
        hits = data.get('hits', 1)
        power_data = data.get('power', {})
        stat_type = power_data.get('stat', 'none')
        p_mult = power_data.get('mult', 1.0)
        p_base = power_data.get('base', 0)
        armor_pen = data.get('armor_pen', 0.0)
        elem = data.get('element', 'physical')
        player_atk = get_eff_stat(player, 'atk', player.atk)
        player_crit_rate = get_eff_stat(player, 'crit_rate', player.crit_rate)
        player_crit_mult = get_eff_stat(player, 'crit_mult', player.crit_mult)
        for i in range(hits):
            for t in targets:
                if not t.is_alive() or stat_type == 'none':
                    continue
                t_name_col = t.name
                t_evasion = get_eff_stat(t, 'evasion', t.evasion)
                if data.get('type') == 'physical' and (not forced_hit):
                    dodge = self._calc_dodge_chance(t_evasion, t.luck)
                    if self.rng.random() < dodge:
                        self.emit(BattleEvent('skill_dodged', {'target': t_name_col}))
                        continue
                raw_atk = player_atk if stat_type == 'atk' else 0
                variance = self.rng.randint(-2, 2)
                t_def = get_eff_stat(t, 'defense', t.defense)
                dmg = skill_base_damage(raw_atk, t_def, p_mult, p_base, variance, armor_pen, execute=data.get('special') == 'execute' and t.hp / max(1, t.max_hp) <= 0.3)
                mul_elem = elem_sys.get_element_multiplier(elem, t.element)
                if mul_elem > 1.0:
                    self.emit(BattleEvent('skill_element_advantage', {}))
                    player.combat_stats['elem_advantage'] += 1
                elif mul_elem < 1.0:
                    self.emit(BattleEvent('skill_element_resisted', {}))
                    player.combat_stats['elem_disadvantage'] += 1
                damage_result = resolve_damage(dmg, ac_mult, mul_elem, player_crit_rate, player_crit_mult, self._calc_lucky_hit_chance(player), self.rng.random(), self.rng.random())
                dmg = damage_result.damage
                if damage_result.critical:
                    self.emit(BattleEvent('skill_critical', {}))
                    player.combat_stats['crits'] += 1
                if damage_result.lucky:
                    self.emit(BattleEvent('skill_lucky_hit', {}))
                    player.combat_stats['lucky_hits'] += 1
                t.hp = max(0, t.hp - dmg)
                total_dmg_dealt += dmg
                player.combat_stats['dmg_dealt'] += int(dmg)
                hit_msg = i + 1
                self.emit(BattleEvent('skill_damage', {'hit': hit_msg, 'target': t_name_col, 'damage': int(dmg), 'element': elem}))
                if dmg > 0 and player.has_flag('lifesteal_attacks') and (data.get('type') == 'physical'):
                    heal_ls = max(1, int(dmg * 0.08))
                    player.hp = min(player.max_hp, player.hp + heal_ls)
                    player.combat_stats['healing_done'] += heal_ls
                    self.emit(BattleEvent('skill_lifesteal', {'amount': heal_ls}))
                elif dmg > 0 and player.relics.get('vampire_tooth', 0) > 0:
                    if self.rng.random() < 0.2:
                        heal_vt = max(1, int(dmg * 0.1 * player.relics['vampire_tooth']))
                        player.hp = min(player.max_hp, player.hp + heal_vt)
                        player.combat_stats['healing_done'] += heal_vt
                        self.emit(BattleEvent('skill_vampire_heal', {'amount': heal_vt}))
        lifesteal = data.get('lifesteal', 0.0)
        if lifesteal > 0 and total_dmg_dealt > 0:
            heal = max(1, int(total_dmg_dealt * lifesteal))
            before = player.hp
            player.hp = min(player.max_hp, player.hp + heal)
            actual_heal = player.hp - before
            player.combat_stats['healing_done'] += actual_heal
            self.emit(BattleEvent('skill_drain', {'amount': actual_heal}))
        status_effects = data.get('status_effects', [])
        if target_type == 'all_enemies':
            for t in targets:
                if t.is_alive():
                    self._apply_skill_status_effects(player, t, status_effects)
        else:
            self._apply_skill_status_effects(player, enemy, status_effects)
        cd_max = int(data.get('cooldown', 0))
        if cd_max > 0:
            player.skill_cd[sid] = cd_max
        self.last_skill_id = sid
        return True

    def _enemy_turn(self, player: Player, enemy: Enemy, defending: bool) -> bool:
        if not enemy.is_alive():
            return True
        enemy_name_col = enemy.name
        player_evasion = get_eff_stat(player, 'evasion', player.evasion)
        dodge = self._calc_dodge_chance(player_evasion, player.luck)
        if self.rng.random() < dodge:
            self.emit(BattleEvent('player_dodged', {'actor': enemy_name_col}))
            if player.has_flag('dodge_counter'):
                counter_atk = int(get_eff_stat(player, 'atk', player.atk))
                counter_dmg = max(1, int(counter_atk * 0.6))
                enemy.hp = max(0, enemy.hp - counter_dmg)
                self.emit(BattleEvent('dodge_counter', {'actor': enemy_name_col, 'damage': counter_dmg}))
            return True
        enemy_atk = int(get_eff_stat(enemy, 'atk', enemy.atk))
        player_def = int(get_eff_stat(player, 'defense', player.defense))
        if enemy.behavior == 'caster':
            roll = self.rng.random()
            if roll < 0.5:
                variance = self.rng.randint(0, 3)
                dmg = incoming_damage(enemy_atk, player_def, variance, elem_sys.get_element_multiplier(enemy.element, 'physical'), defending=defending, magic=True)
                player.hp = max(0, player.hp - dmg)
                player.combat_stats['dmg_taken'] += dmg
                self.emit(BattleEvent('magic_damage', {'actor': enemy_name_col, 'damage': dmg}))
                self.check_survival_mechanics(player)
                if player.thorns > 0 and enemy.is_alive() and (dmg > 0):
                    reflect = player.thorns
                    enemy.hp = max(0, enemy.hp - reflect)
                    self.emit(BattleEvent('magic_thorns', {'actor': enemy_name_col, 'damage': reflect}))
                return player.hp > 0
            elif roll < 0.8:
                heal = max(4, enemy_atk // 2)
                before = enemy.hp
                enemy.hp = min(enemy.max_hp, enemy.hp + heal)
                self.emit(BattleEvent('enemy_heal', {'actor': enemy_name_col, 'amount': enemy.hp - before}))
                return True
        if enemy.behavior == 'berserk' and enemy.hp < enemy.max_hp * 0.5:
            enemy_atk += max(1, enemy.atk // 4)
        variance = self.rng.randint(-2, 2)
        dmg = incoming_damage(enemy_atk, player_def, variance, elem_sys.get_element_multiplier(enemy.element, 'physical'), defending=defending)
        player.hp = max(0, player.hp - dmg)
        player.combat_stats['dmg_taken'] += dmg
        self.emit(BattleEvent('enemy_damage', {'actor': enemy_name_col, 'damage': dmg}))
        self.check_survival_mechanics(player)
        on_hits = getattr(enemy, 'on_hit_effects', [])
        if not on_hits and enemy.behavior in BEHAVIOR_ON_HIT_STATUS:
            on_hits = [BEHAVIOR_ON_HIT_STATUS[enemy.behavior]]
        for eff in on_hits:
            if self.rng.random() < eff.get('chance', 1.0):
                eff_msg = self.apply_effect(player, eff['effect'], eff.get('level', 1), eff.get('duration', 3), 1.0)
                if eff_msg:
                    self.emit(eff_msg)
        if player.thorns > 0 and enemy.is_alive() and (dmg > 0):
            reflect = player.thorns
            enemy.hp = max(0, enemy.hp - reflect)
            self.emit(BattleEvent('thorns', {'actor': enemy_name_col, 'damage': reflect}))
        return player.hp > 0
