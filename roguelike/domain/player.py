"""Role data and deterministic mutations; no terminal dependencies."""
from __future__ import annotations
from roguelike.domain.exploration_types import UpgradeChoice
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import random
from .equipment import Equipment, MAX_UPGRADE_LEVEL, SET_BONUSES, upgrade_cost
from .talents import TALENT_DATA
from .skills import SKILL_DATA

@dataclass
class Player:
    name: str
    base_max_hp: int
    hp: int
    base_atk: int
    base_defense: int
    level: int = 1
    exp: int = 0
    gold: int = 0
    potions: int = 3
    base_crit_rate: float = 0.1
    base_crit_mult: float = 1.8
    base_speed: int = 10
    base_evasion: float = 0.05
    base_luck: float = 0.0
    base_lucky_rate: float = 0.05
    base_thorns: int = 0
    base_exp_boost: float = 1.0
    base_coin_boost: float = 1.0
    base_itemdrop_rate: float = 1.0
    skills: List[str] = field(default_factory=list)
    skill_cd: Dict[str, int] = field(default_factory=dict)
    talents: Dict[str, int] = field(default_factory=dict)
    talent_choices: int = 4
    weapon: Equipment | None = None
    armor: Equipment | None = None
    trinket: Equipment | None = None
    inventory: List[Equipment] = field(default_factory=list)
    relics: Dict[str, int] = field(default_factory=dict)
    ac_stats: Dict[str, int] = field(default_factory=lambda: {'peformed': 0, 'perfect': 0, 'great': 0, 'good': 0, 'miss': 0})
    combat_stats: Dict[str, int] = field(default_factory=lambda: {'dmg_taken': 0, 'healing_done': 0, 'dmg_dealt': 0, 'crits': 0, 'lucky_hits': 0, 'elem_advantage': 0, 'elem_disadvantage': 0})
    salvage_materials: int = 0
    growth_rates: Dict[str, float] = field(default_factory=lambda: {'hp': 1.0, 'atk': 1.0, 'def': 1.0})

    def is_alive(self) -> bool:
        return self.hp > 0

    def active_sets(self) -> Dict[str, int]:
        """統計 weapon/armor/trinket 已湊齊（達到最低套裝門檻）的 set_id 件數。"""
        counts: Dict[str, int] = {}
        for slot in ('weapon', 'armor', 'trinket'):
            eq = getattr(self, slot)
            if eq and eq.set_id:
                counts[eq.set_id] = counts.get(eq.set_id, 0) + 1
        active: Dict[str, int] = {}
        for set_id, count in counts.items():
            set_data = SET_BONUSES.get(set_id)
            if not set_data:
                continue
            thresholds = set_data.get('bonuses', {})
            if thresholds and any(count >= req for req in thresholds):
                active[set_id] = count
        return active

    def active_set_bonuses(self) -> List[dict]:
        """回傳所有已啟用的套裝加成描述與效果清單。"""
        bonuses: List[dict] = []
        for set_id, count in self.active_sets().items():
            set_data = SET_BONUSES[set_id]
            for req in sorted(set_data.get('bonuses', {})):
                if count >= req:
                    entry = set_data['bonuses'][req]
                    bonuses.append({
                        'set_id': set_id,
                        'name': set_data['name'],
                        'count': count,
                        'required': req,
                        'desc': entry['desc'],
                        'effects': list(entry.get('effects', [])),
                    })
        return bonuses

    def get_stat(self, stat_name: str) -> float:
        """
        核心屬性計算函數。
        嚴格實踐公式：((base_val + add_val) * mult_val) ** exp_val + eq_boost
        """
        base_val = getattr(self, f'base_{stat_name}', 0)
        add_val = 0.0
        mult_val = 1.0
        exp_val = 1.0
        for t_id, stacks in self.talents.items():
            talent = TALENT_DATA.get(t_id)
            if not talent:
                continue
            for eff in talent.get('effects', []):
                if eff.get('stat') == stat_name:
                    etype = eff.get('type')
                    val = eff.get('value', 0.0)
                    if etype == 'stat_add':
                        add_val += val * stacks
                    elif etype == 'stat_mult':
                        mult_val *= val ** stacks
                    elif etype == 'stat_exp':
                        exp_val *= val ** stacks
        for bonus in self.active_set_bonuses():
            for eff in bonus.get('effects', []):
                if eff.get('stat') == stat_name:
                    etype = eff.get('type')
                    val = eff.get('value', 0.0)
                    if etype == 'stat_add':
                        add_val += val
                    elif etype == 'stat_mult':
                        mult_val *= val
                    elif etype == 'stat_exp':
                        exp_val *= val
        eq_boost = 0.0
        for slot in ['weapon', 'armor', 'trinket']:
            eq = getattr(self, slot)
            if eq:
                eq_boost += getattr(eq, stat_name, 0.0)
        base_calc = (base_val + add_val) * mult_val
        if base_calc < 0 and exp_val != int(exp_val):
            base_calc = 0
        result = base_calc ** exp_val + eq_boost
        return result

    def has_flag(self, flag_name: str) -> bool:
        for t_id, stacks in self.talents.items():
            if stacks <= 0:
                continue
            talent = TALENT_DATA.get(t_id)
            if not talent:
                continue
            for eff in talent.get('effects', []):
                if eff.get('type') == 'add_flag' and eff.get('flag') == flag_name:
                    return True
        for bonus in self.active_set_bonuses():
            for eff in bonus.get('effects', []):
                if eff.get('type') == 'add_flag' and eff.get('flag') == flag_name:
                    return True
        return False

    @property
    def max_hp(self) -> int:
        return int(self.get_stat('max_hp'))

    @property
    def atk(self) -> int:
        return int(self.get_stat('atk'))

    @property
    def defense(self) -> int:
        return int(self.get_stat('defense'))

    @property
    def speed(self) -> int:
        return int(self.get_stat('speed'))

    @property
    def crit_rate(self) -> float:
        return self.get_stat('crit_rate')

    @property
    def crit_mult(self) -> float:
        return self.get_stat('crit_mult')

    @property
    def evasion(self) -> float:
        return self.get_stat('evasion')

    @property
    def luck(self) -> float:
        return self.get_stat('luck')

    @property
    def lucky_rate(self) -> float:
        return self.get_stat('lucky_rate')

    @property
    def thorns(self) -> int:
        return int(self.get_stat('thorns'))

    @property
    def exp_boost(self) -> float:
        return self.get_stat('exp_boost')

    @property
    def coin_boost(self) -> float:
        return self.get_stat('coin_boost')

    @property
    def itemdrop_rate(self) -> float:
        return self.get_stat('itemdrop_rate')

    def equipment_score(self, eq: Equipment | None) -> float:
        if eq is None:
            return 0.0
        return eq.power_score()

    def equip(self, eq: Equipment) -> None:
        slot_attr = eq.slot
        current: Optional[Equipment] = getattr(self, slot_attr)
        if current is not None:
            self.inventory.append(current)
        setattr(self, slot_attr, eq)
        if eq in self.inventory:
            self.inventory.remove(eq)
        if self.hp > self.max_hp:
            self.hp = self.max_hp

    def consider_new_equipment(self, eq: Equipment) -> None:
        """處理自動比較與替換的邏輯"""
        old: Optional[Equipment] = getattr(self, eq.slot)
        new_score = self.equipment_score(eq)
        old_score = self.equipment_score(old)
        if old is None:
            Player.equip(self, eq)
        elif new_score > old_score:
            Player.equip(self, eq)
        else:
            self.inventory.append(eq)

    def _find_inventory_index(self, eq: Equipment) -> int:
        for idx, item in enumerate(self.inventory):
            if item is eq:
                return idx
        raise ValueError('裝備不在物品欄中')

    def _owns_equipment(self, eq: Equipment) -> bool:
        if eq is self.weapon or eq is self.armor or eq is self.trinket:
            return True
        return any(item is eq for item in self.inventory)

    def salvage_equipment(self, eq: Equipment) -> int:
        """分解背包內的裝備，移除並增加鍛造素材，回傳獲得素材數。"""
        idx = self._find_inventory_index(eq)
        removed = self.inventory.pop(idx)
        materials = removed.get_salvage_materials()
        self.salvage_materials += materials
        return materials

    def sell_equipment(self, eq: Equipment) -> int:
        """變賣背包內的裝備，移除並增加金幣，回傳獲得金幣數。"""
        idx = self._find_inventory_index(eq)
        removed = self.inventory.pop(idx)
        value = removed.get_value()
        self.gold += value
        return value

    def upgrade_equipment(self, eq: Equipment) -> tuple[bool, int]:
        """強化已裝備或背包內的裝備；回傳 (是否成功, 消耗素材)。"""
        if not self._owns_equipment(eq):
            raise ValueError('裝備不屬於此角色')
        if eq.upgrade_level >= MAX_UPGRADE_LEVEL:
            return (False, 0)
        cost = upgrade_cost(eq)
        if self.salvage_materials < cost:
            return (False, 0)
        if not eq.upgrade():
            return (False, 0)
        self.salvage_materials -= cost
        return (True, cost)

    def _check_requirements(self, talent_id: str, reqs: dict) -> bool:
        stacks = self.talents.get(talent_id, 0)
        if stacks > 0:
            if not reqs.get('repeat', False):
                return False
            if 'max_stacks' in reqs and stacks >= reqs['max_stacks']:
                return False
        all_of = reqs.get('all_of', [])
        if all_of and (not all((t in self.talents for t in all_of))):
            return False
        any_of = reqs.get('any_of', [])
        if any_of and (not any((t in self.talents for t in any_of))):
            return False
        none_of = reqs.get('none_of', [])
        if none_of and any((t in self.talents for t in none_of)):
            return False
        return True

    def heal_percent(self, percent: float) -> int:
        if self.hp <= 0:
            return 0
        amount = max(1, int(self.max_hp * percent))
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        actual_heal = self.hp - before
        self.combat_stats['healing_done'] += actual_heal
        return actual_heal

    def use_potion(self) -> int:
        if not self.is_alive():
            return 0
        if self.potions <= 0:
            return 0
        if self.hp == self.max_hp:
            return 0
        base_ratio = 0.4
        belt_stacks = self.relics.get('potion_belt', 0)
        ratio = min(base_ratio + 0.01 * belt_stacks, 0.75)
        heal = min(self.max_hp - self.hp, max(5, int(self.max_hp * ratio)))
        self.hp += heal
        self.potions -= 1
        self.combat_stats['healing_done'] += heal
        return heal

    def add_skill(self, skill_id: str) -> None:
        if skill_id not in self.skills:
            self.skills.append(skill_id)
            self.skill_cd[skill_id] = 0

    def add_relic(self, relic_id: str, stacks: int=1) -> None:
        if stacks <= 0:
            return
        self.relics[relic_id] = self.relics.get(relic_id, 0) + stacks
        if relic_id == 'lucky_charm':
            self.base_luck += 0.03 * stacks
        elif relic_id == 'iron_heart':
            self.base_max_hp += 10 * stacks
            self.hp += 10 * stacks
            self.base_defense += 1 * stacks
        elif relic_id == 'assassin_mark':
            self.base_crit_rate += 0.02 * stacks
            self.base_crit_mult += 0.1 * stacks
        elif relic_id == 'swift_boots':
            self.base_speed += 2 * stacks
        elif relic_id == 'thorn_armor':
            self.base_thorns += 2 * stacks
        elif relic_id == 'crit_lens':
            self.base_crit_rate += 0.03 * stacks
        elif relic_id == 'lucky_clover':
            self.base_lucky_rate += 0.03 * stacks
        elif relic_id == 'start_gold':
            self.gold += 50 * stacks
        elif relic_id == 'ancient_tome':
            self.talent_choices = min(6, self.talent_choices + stacks)

    def gain_exp_steps(self, amount, rng=None) -> None:
        rng = rng if rng is not None else random
        'Apply growth and yield UpgradeChoice at each level.'
        final_exp = int(amount * self.exp_boost)
        self.exp += max(0, final_exp)
        while True:
            needed = 12 + (self.level - 1) * 6
            if self.exp < needed:
                break
            self.exp -= needed
            self.level += 1
            rates = self.growth_rates if isinstance(self.growth_rates, dict) else {}
            hp_rate = max(0.0, float(rates.get('hp', 1.0)))
            atk_rate = max(0.0, float(rates.get('atk', 1.0)))
            def_rate = max(0.0, float(rates.get('def', 1.0)))
            self.base_max_hp += max(1, round(5 * hp_rate))
            self.base_atk += max(1, round(1 * atk_rate))
            self.base_defense += max(1, round(1 * def_rate))
            self.hp = self.max_hp
            pool = []
            for tid, tdata in TALENT_DATA.items():
                if self._check_requirements(tid, tdata.get('requirements', {})):
                    pool.append({'id': tid, 'name': tdata['name'], 'desc': tdata['desc'], 'weight': tdata.get('weight', 50), 'type': 'talent'})
            for sid, sdata in SKILL_DATA.items():
                if sid not in self.skills:
                    pool.append({'id': f'skill_{sid}', 'weight': 5, 'type': 'skill', 'skill_id': sid})
            if not pool:
                continue
            k = min(max(1, self.talent_choices), len(pool))
            choices = []
            pool_copy = list(pool)
            for _ in range(k):
                total_weight = sum((x['weight'] for x in pool_copy))
                if total_weight <= 0:
                    break
                r = (rng if rng is not None else random).uniform(0, total_weight)
                acc = 0
                for i, item in enumerate(pool_copy):
                    acc += item['weight']
                    if r <= acc:
                        choices.append(item)
                        pool_copy.pop(i)
                        break
            if not choices:
                continue
            idx = (yield UpgradeChoice(self.level, choices))
            if not isinstance(idx, int) or not 0 <= idx < len(choices):
                raise ValueError('Invalid upgrade selection')
            chosen_opt = choices[idx]
            if chosen_opt['type'] == 'talent':
                tid = chosen_opt['id']
                self.talents[tid] = self.talents.get(tid, 0) + 1
            elif chosen_opt['type'] == 'skill':
                Player.add_skill(self, chosen_opt['skill_id'])

    def gain_exp(self, amount, choose=None, rng=None):
        operation = self.gain_exp_steps(amount, rng)
        answer = None
        try:
            while True:
                try:
                    request = operation.send(answer)
                except StopIteration:
                    return
                answer = choose(self, request.options) if choose is not None else 0
        finally:
            operation.close()

    def to_dict(self) -> dict:
        data = {
            'name': self.name,
            'base_max_hp': int(self.base_max_hp),
            'hp': int(self.hp),
            'base_atk': int(self.base_atk),
            'base_defense': int(self.base_defense),
            'level': int(self.level),
            'exp': int(self.exp),
            'gold': int(self.gold),
            'potions': int(self.potions),
            'base_crit_rate': float(self.base_crit_rate),
            'base_crit_mult': float(self.base_crit_mult),
            'base_speed': int(self.base_speed),
            'base_evasion': float(self.base_evasion),
            'base_luck': float(self.base_luck),
            'base_lucky_rate': float(self.base_lucky_rate),
            'base_thorns': int(self.base_thorns),
            'base_exp_boost': float(self.base_exp_boost),
            'base_coin_boost': float(self.base_coin_boost),
            'base_itemdrop_rate': float(self.base_itemdrop_rate),
            'skills': list(self.skills),
            'skill_cd': {str(k): int(v) for k, v in self.skill_cd.items()},
            'talents': {str(k): int(v) for k, v in self.talents.items()},
            'talent_choices': int(self.talent_choices),
            'weapon': self.weapon.to_dict() if self.weapon is not None else None,
            'armor': self.armor.to_dict() if self.armor is not None else None,
            'trinket': self.trinket.to_dict() if self.trinket is not None else None,
            'inventory': [eq.to_dict() for eq in self.inventory],
            'relics': {str(k): int(v) for k, v in self.relics.items()},
            'ac_stats': {str(k): int(v) for k, v in self.ac_stats.items()},
            'combat_stats': {str(k): int(v) for k, v in self.combat_stats.items()},
            'salvage_materials': int(self.salvage_materials),
            'growth_rates': {str(k): float(v) for k, v in self.growth_rates.items()},
        }
        return data

    @classmethod
    def from_dict(cls, data: dict) -> Player:
        if not isinstance(data, dict):
            raise ValueError('無效的角色資料')
        default_ac = {'peformed': 0, 'perfect': 0, 'great': 0, 'good': 0, 'miss': 0}
        raw_ac = data.get('ac_stats', {})
        if not isinstance(raw_ac, dict):
            raise ValueError('無效的 QTE 統計資料')
        ac_stats = {k: int(raw_ac.get(k, v)) for k, v in default_ac.items()}
        default_combat = {
            'dmg_taken': 0, 'healing_done': 0, 'dmg_dealt': 0, 'crits': 0,
            'lucky_hits': 0, 'elem_advantage': 0, 'elem_disadvantage': 0,
        }
        raw_combat = data.get('combat_stats', {})
        if not isinstance(raw_combat, dict):
            raise ValueError('無效的戰鬥統計資料')
        combat_stats = {k: int(raw_combat.get(k, v)) for k, v in default_combat.items()}
        raw_inventory = data.get('inventory', [])
        if not isinstance(raw_inventory, list):
            raise ValueError('無效的物品欄資料')
        raw_skills = data.get('skills', [])
        if not isinstance(raw_skills, list) or not all(isinstance(s, str) for s in raw_skills):
            raise ValueError('無效的技能列表資料')
        raw_skill_cd = data.get('skill_cd', {})
        raw_talents = data.get('talents', {})
        raw_relics = data.get('relics', {})
        if not all(isinstance(m, dict) for m in (raw_skill_cd, raw_talents, raw_relics)):
            raise ValueError('無效的角色映射資料')
        salvage_materials = int(data.get('salvage_materials', 0))
        if salvage_materials < 0:
            raise ValueError('無效的鍛造素材資料')
        default_growth = {'hp': 1.0, 'atk': 1.0, 'def': 1.0}
        raw_growth = data.get('growth_rates')
        if raw_growth is None:
            growth_rates = dict(default_growth)
        elif isinstance(raw_growth, dict):
            growth_rates = dict(default_growth)
            growth_rates.update({str(k): float(v) for k, v in raw_growth.items()})
        else:
            raise ValueError('無效的成長率資料')
        return cls(
            name=str(data['name']),
            base_max_hp=int(data['base_max_hp']),
            hp=int(data['hp']),
            base_atk=int(data['base_atk']),
            base_defense=int(data['base_defense']),
            level=int(data.get('level', 1)),
            exp=int(data.get('exp', 0)),
            gold=int(data.get('gold', 0)),
            potions=int(data.get('potions', 3)),
            base_crit_rate=float(data.get('base_crit_rate', 0.1)),
            base_crit_mult=float(data.get('base_crit_mult', 1.8)),
            base_speed=int(data.get('base_speed', 10)),
            base_evasion=float(data.get('base_evasion', 0.05)),
            base_luck=float(data.get('base_luck', 0.0)),
            base_lucky_rate=float(data.get('base_lucky_rate', 0.05)),
            base_thorns=int(data.get('base_thorns', 0)),
            base_exp_boost=float(data.get('base_exp_boost', 1.0)),
            base_coin_boost=float(data.get('base_coin_boost', 1.0)),
            base_itemdrop_rate=float(data.get('base_itemdrop_rate', 1.0)),
            skills=list(raw_skills),
            skill_cd={str(k): int(v) for k, v in raw_skill_cd.items()},
            talents={str(k): int(v) for k, v in raw_talents.items()},
            talent_choices=int(data.get('talent_choices', 4)),
            weapon=Equipment.from_dict(data['weapon']) if data.get('weapon') is not None else None,
            armor=Equipment.from_dict(data['armor']) if data.get('armor') is not None else None,
            trinket=Equipment.from_dict(data['trinket']) if data.get('trinket') is not None else None,
            inventory=[Equipment.from_dict(item) for item in raw_inventory],
            relics={str(k): int(v) for k, v in raw_relics.items()},
            ac_stats=ac_stats,
            combat_stats=combat_stats,
            salvage_materials=salvage_materials,
            growth_rates=growth_rates,
        )
