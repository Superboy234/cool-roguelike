from __future__ import annotations
from roguelike.domain.battle_events import BattleEvent
import random
from typing import Dict, Any, List, Tuple
EFF_POISON = 0
EFF_SPD_DOWN = 1
EFF_DEF_DOWN = 2
EFF_ATK_DOWN = 3
EFF_EVA_DOWN = 4
EFF_CRT_RATE_UP = 5
EFF_CRT_MULT_UP = 6
EFF_REGEN = 7
EFF_DISPEL = 8
EFFECTS_DB = {EFF_POISON: {'name': '劇毒', 'icon': '☠', 'color': 'green', 'type': 'debuff', 'modify_type': 'flat', 'stat': 'hp', 'amount': -2, 'based': 'none', 'level_effect': 2.0, 'scale_with_duration': True, 'stack': True, 'decay': 1, 'max_level': -1, 'desc': '每回合受到毒素傷害 (傷害隨等級與持續時間成長)'}, EFF_SPD_DOWN: {'name': '遲緩', 'icon': '⏳', 'color': 'yellow', 'type': 'debuff', 'modify_type': 'flat', 'stat': 'speed', 'amount': -1, 'based': 'none', 'level_effect': 1.0, 'scale_with_duration': False, 'stack': True, 'decay': 1, 'max_level': 5, 'desc': '降低速度'}, EFF_DEF_DOWN: {'name': '破甲', 'icon': '🛡️⬇', 'color': 'red', 'type': 'debuff', 'modify_type': 'flat', 'stat': 'defense', 'amount': -1, 'based': 'none', 'level_effect': 1.5, 'scale_with_duration': False, 'stack': True, 'decay': 1, 'max_level': 5, 'desc': '降低防禦力 (隨等級提高效果)'}, EFF_ATK_DOWN: {'name': '虛弱', 'icon': '🗡️⬇', 'color': 'red', 'type': 'debuff', 'modify_type': 'flat', 'stat': 'atk', 'amount': -1, 'based': 'none', 'level_effect': 1.2, 'scale_with_duration': False, 'stack': True, 'decay': 1, 'max_level': 5, 'desc': '降低攻擊力'}, EFF_EVA_DOWN: {'name': '破綻', 'icon': '🎯', 'color': 'red', 'type': 'debuff', 'modify_type': 'flat', 'stat': 'evasion', 'amount': -0.05, 'based': 'none', 'level_effect': 1.0, 'scale_with_duration': False, 'stack': True, 'decay': 1, 'max_level': 5, 'desc': '降低閃避率'}, EFF_CRT_RATE_UP: {'name': '專注', 'icon': '✨', 'color': 'cyan', 'type': 'buff', 'modify_type': 'flat', 'stat': 'crit_rate', 'amount': 0.05, 'based': 'none', 'level_effect': 1.0, 'scale_with_duration': False, 'stack': True, 'decay': 1, 'max_level': 5, 'desc': '提升暴擊率'}, EFF_CRT_MULT_UP: {'name': '狂熱', 'icon': '🔥', 'color': 'magenta', 'type': 'buff', 'modify_type': 'flat', 'stat': 'crit_mult', 'amount': 0.2, 'based': 'none', 'level_effect': 1.0, 'scale_with_duration': False, 'stack': True, 'decay': 1, 'max_level': 5, 'desc': '提升暴擊傷害'}, EFF_REGEN: {'name': '再生', 'icon': '💖', 'color': 'green', 'type': 'buff', 'modify_type': 'percent', 'stat': 'hp', 'amount': 0.1, 'based': 'max_hp', 'level_effect': 1.0, 'scale_with_duration': False, 'stack': True, 'decay': 1, 'max_level': 5, 'desc': '每回合回復最大生命值比例'}, EFF_DISPEL: {'name': '淨化', 'icon': '✨', 'color': 'white', 'type': 'special', 'modify_type': 'dispel', 'stat': 'none', 'amount': 99, 'based': 'none', 'level_effect': 1.0, 'scale_with_duration': False, 'stack': False, 'decay': 1, 'max_level': 1, 'desc': '清除不高於自身等級的負面狀態'}}

def init_effects(entity: Any) -> None:
    """初始化實體的狀態異常容器"""
    if not hasattr(entity, 'active_effects'):
        entity.active_effects = {}

def get_effect_magnitude(target: Any, effect_id: int, eff_data: dict) -> float:
    """計算狀態效果的實際數值 (根據公式)"""
    db_data = EFFECTS_DB[effect_id]
    amount = db_data.get('amount', 0)
    based = db_data.get('based', 'none')
    level_effect = db_data.get('level_effect', 1.0)
    level = eff_data.get('level', 1)
    duration = eff_data.get('duration', 1)
    base_mult = 1.0
    if based != 'none' and hasattr(target, based):
        base_mult = float(getattr(target, based))
    magnitude = amount * base_mult * level_effect ** max(0, level - 1)
    if db_data.get('scale_with_duration', False):
        magnitude *= duration
    return magnitude

def apply_effect(target: Any, effect_id: int, level: int=1, duration: int=3, chance: float=1.0, *, rng=None) -> BattleEvent | None:
    """
    對目標施加狀態，回傳包含狀態 ID 與數值的事件。
    """
    init_effects(target)
    if (rng if rng is not None else random).random() > chance:
        return None
    data = EFFECTS_DB.get(effect_id)
    if not data:
        return None
    display_name = effect_id
    target_name = getattr(target, 'name', 'target')
    if data['modify_type'] == 'dispel':
        eff_data = {'level': level, 'duration': duration}
        dispel_power = get_effect_magnitude(target, effect_id, eff_data)
        to_remove = []
        for eid, edata in target.active_effects.items():
            if EFFECTS_DB[eid]['type'] == 'debuff':
                if edata['level'] <= dispel_power:
                    to_remove.append(eid)
        if to_remove:
            for eid in to_remove:
                del target.active_effects[eid]
            return BattleEvent('effects_dispelled', {'target': target_name})
        return BattleEvent('dispel_empty', {'target': target_name})
    if effect_id in target.active_effects:
        if data['stack']:
            current_level = target.active_effects[effect_id]['level']
            new_level = current_level + level
            if data['max_level'] != -1:
                new_level = min(new_level, data['max_level'])
            target.active_effects[effect_id]['level'] = new_level
            target.active_effects[effect_id]['duration'] = max(target.active_effects[effect_id]['duration'], duration)
        else:
            target.active_effects[effect_id]['level'] = max(target.active_effects[effect_id]['level'], level)
            target.active_effects[effect_id]['duration'] = max(target.active_effects[effect_id]['duration'], duration)
    else:
        target.active_effects[effect_id] = {'level': level, 'duration': duration}
    effect_type = data['type']
    cur_data = target.active_effects[effect_id]
    return BattleEvent('effect_applied', {'target': target_name, 'effect_type': effect_type, 'effect': display_name, 'level': cur_data['level'], 'duration': cur_data['duration']})

def process_turn_effects(target: Any) -> list[BattleEvent]:
    """回合開始/結束時呼叫，處理 stat='hp' 類型的效果與消退 (整合原 DoT/HoT)"""
    init_effects(target)
    messages = []
    effects_to_remove = []
    target_name = getattr(target, 'name', 'target')
    for effect_id, eff_data in target.active_effects.items():
        data = EFFECTS_DB.get(effect_id)
        if not data or eff_data['duration'] <= 0:
            effects_to_remove.append(effect_id)
            continue
        display_name = effect_id
        if data['stat'] == 'hp' and data['modify_type'] in ('flat', 'percent'):
            mag = get_effect_magnitude(target, effect_id, eff_data)
            mag = int(mag)
            if mag < 0:
                dmg = abs(mag)
                target.hp = max(0, target.hp - dmg)
                messages.append(BattleEvent('effect_damage', {'target': target_name, 'effect': display_name, 'damage': dmg}))
            elif mag > 0:
                heal = mag
                before = target.hp
                target.hp = min(target.max_hp, target.hp + heal)
                messages.append(BattleEvent('effect_heal', {'effect': display_name, 'target': target_name, 'amount': target.hp - before}))
        target.active_effects[effect_id]['duration'] -= data['decay']
        if target.active_effects[effect_id]['duration'] <= 0:
            effects_to_remove.append(effect_id)
            messages.append(BattleEvent('effect_expired', {'target': target_name, 'effect': display_name}))
    for eff in effects_to_remove:
        if eff in target.active_effects:
            del target.active_effects[eff]
    return messages

def get_eff_stat(target: Any, stat_name: str, base_val: float) -> float:
    """獲取計算所有 Buff/Debuff 後的有效屬性值 (Effective Stat)"""
    init_effects(target)
    final_val = base_val
    multiplier = 1.0
    for effect_id, eff_data in target.active_effects.items():
        data = EFFECTS_DB.get(effect_id)
        if not data or data['stat'] != stat_name:
            continue
        mag = get_effect_magnitude(target, effect_id, eff_data)
        if data['modify_type'] == 'flat':
            final_val += mag
        elif data['modify_type'] == 'percent':
            multiplier += mag
    multiplier = max(0.1, multiplier)
    result = final_val * multiplier
    if stat_name in ('evasion', 'crit_rate'):
        return max(0.0, result)
    elif stat_name in ('atk', 'speed'):
        return max(1.0, result)
    elif stat_name == 'defense':
        return max(0.0, result)
    return result
