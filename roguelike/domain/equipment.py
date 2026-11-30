from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
import random
import math
from typing import Dict, List, Optional, Tuple

class Slot(str, Enum):
    WEAPON = 'weapon'
    ARMOR = 'armor'
    TRINKET = 'trinket'

    def __str__(self) -> str:
        return self.value

class Tier(str, Enum):
    GARBAGE = '垃圾'
    NORMAL = '普通'
    GOOD = '優良'
    EXCELLENT = '優秀'
    RARE = '稀有'
    EPIC = '史詩'
    LEGENDARY = '傳說'
    MYTHIC = '神話'

    def __str__(self) -> str:
        return self.value
TIER_DATA: Dict[str, dict] = {Tier.GARBAGE: {'color': 'dim', 'mul': 0.65, 'weight': 50.0, 'affix_count': 0}, Tier.NORMAL: {'color': 'white', 'mul': 1.0, 'weight': 35.0, 'affix_count': 0}, Tier.GOOD: {'color': 'green', 'mul': 1.3, 'weight': 15.0, 'affix_count': 1}, Tier.EXCELLENT: {'color': 'blue', 'mul': 1.7, 'weight': 8.0, 'affix_count': 1}, Tier.RARE: {'color': 'cyan', 'mul': 2.3, 'weight': 3.0, 'affix_count': 2}, Tier.EPIC: {'color': 'magenta', 'mul': 3.2, 'weight': 1.0, 'affix_count': 2}, Tier.LEGENDARY: {'color': 'yellow', 'mul': 4.5, 'weight': 0.2, 'affix_count': 3}, Tier.MYTHIC: {'color': 'red', 'mul': 6.5, 'weight': 0.02, 'affix_count': 4}}
TIER_ORDER = list(TIER_DATA.keys())
MAX_UPGRADE_LEVEL = 5

SET_BONUSES: Dict[str, dict] = {
    'crusader': {
        'name': '聖殿騎士',
        'bonuses': {
            2: {
                'desc': '防禦 +3、最大生命 +25、反傷 +3',
                'effects': [
                    {'type': 'stat_add', 'stat': 'defense', 'value': 3},
                    {'type': 'stat_add', 'stat': 'max_hp', 'value': 25},
                    {'type': 'stat_add', 'stat': 'thorns', 'value': 3},
                ],
            },
        },
    },
    'shadow_stalker': {
        'name': '暗影行者',
        'bonuses': {
            2: {
                'desc': '暴擊率 +8%、暴擊倍率 +0.2、閃避率 +5%、解鎖「殘影反擊」',
                'effects': [
                    {'type': 'stat_add', 'stat': 'crit_rate', 'value': 0.08},
                    {'type': 'stat_add', 'stat': 'crit_mult', 'value': 0.2},
                    {'type': 'stat_add', 'stat': 'evasion', 'value': 0.05},
                    {'type': 'add_flag', 'flag': 'dodge_counter'},
                ],
            },
        },
    },
    'arcane_scholar': {
        'name': '奧術學者',
        'bonuses': {
            2: {
                'desc': '攻擊力倍率 x1.15、暴擊率 +6%、幸運 +0.05',
                'effects': [
                    {'type': 'stat_mult', 'stat': 'atk', 'value': 1.15},
                    {'type': 'stat_add', 'stat': 'crit_rate', 'value': 0.06},
                    {'type': 'stat_add', 'stat': 'luck', 'value': 0.05},
                ],
            },
        },
    },
    'thorn_guard': {
        'name': '荊棘衛士',
        'bonuses': {
            2: {
                'desc': '反傷 +6、防禦 +2、最大生命 +15',
                'effects': [
                    {'type': 'stat_add', 'stat': 'thorns', 'value': 6},
                    {'type': 'stat_add', 'stat': 'defense', 'value': 2},
                    {'type': 'stat_add', 'stat': 'max_hp', 'value': 15},
                ],
            },
        },
    },
}

@dataclass
class Stats:
    atk: float = 0.0
    defense: float = 0.0
    max_hp: float = 0.0
    speed: float = 0.0
    evasion: float = 0.0
    crit_rate: float = 0.0
    crit_mult: float = 0.0
    thorns: float = 0.0
    luck: float = 0.0

    def __add__(self, other: Stats) -> Stats:
        return Stats(atk=self.atk + other.atk, defense=self.defense + other.defense, max_hp=self.max_hp + other.max_hp, speed=self.speed + other.speed, evasion=self.evasion + other.evasion, crit_rate=self.crit_rate + other.crit_rate, crit_mult=self.crit_mult + other.crit_mult, thorns=self.thorns + other.thorns, luck=self.luck + other.luck)

    def scale(self, multiplier: float, random_fluctuate: bool=False, *, rng=None) -> Stats:
        rng = rng if rng is not None else random
        '依據倍率縮放屬性，並可選擇加入 0.9 ~ 1.15 的隨機浮動'

        def apply_scale(val: float, is_percent: bool=False) -> float:
            if val == 0:
                return 0.0
            fluctuation = rng.uniform(0.9, 1.15) if random_fluctuate else 1.0
            scaled = val * multiplier * fluctuation
            if is_percent:
                limit = 0.75
                k = 1.5
                return limit * (1.0 - math.exp(-k * scaled))
            return scaled
        return Stats(atk=apply_scale(self.atk), defense=apply_scale(self.defense), max_hp=apply_scale(self.max_hp), speed=apply_scale(self.speed), evasion=apply_scale(self.evasion, is_percent=True), crit_rate=apply_scale(self.crit_rate, is_percent=True), crit_mult=apply_scale(self.crit_mult), thorns=apply_scale(self.thorns), luck=apply_scale(self.luck))

    def to_dict(self) -> dict:
        return {
            'atk': float(self.atk),
            'defense': float(self.defense),
            'max_hp': float(self.max_hp),
            'speed': float(self.speed),
            'evasion': float(self.evasion),
            'crit_rate': float(self.crit_rate),
            'crit_mult': float(self.crit_mult),
            'thorns': float(self.thorns),
            'luck': float(self.luck),
        }

    @classmethod
    def from_dict(cls, data: dict) -> Stats:
        if not isinstance(data, dict):
            raise ValueError('無效的裝備屬性資料')
        return cls(
            atk=float(data.get('atk', 0.0)),
            defense=float(data.get('defense', 0.0)),
            max_hp=float(data.get('max_hp', 0.0)),
            speed=float(data.get('speed', 0.0)),
            evasion=float(data.get('evasion', 0.0)),
            crit_rate=float(data.get('crit_rate', 0.0)),
            crit_mult=float(data.get('crit_mult', 0.0)),
            thorns=float(data.get('thorns', 0.0)),
            luck=float(data.get('luck', 0.0)),
        )
AFFIX_POOL = [{'prefix': '鋒利的', 'stat': 'atk', 'min_val': 2, 'max_val': 8, 'slots': [Slot.WEAPON, Slot.TRINKET]}, {'prefix': '沉重的', 'stat': 'atk', 'min_val': 4, 'max_val': 12, 'slots': [Slot.WEAPON]}, {'prefix': '堅固的', 'stat': 'defense', 'min_val': 1, 'max_val': 4, 'slots': [Slot.ARMOR, Slot.TRINKET]}, {'prefix': '庇護的', 'stat': 'max_hp', 'min_val': 10, 'max_val': 30, 'slots': [Slot.ARMOR, Slot.TRINKET]}, {'prefix': '輕盈的', 'stat': 'speed', 'min_val': 1, 'max_val': 3, 'slots': [Slot.ARMOR, Slot.TRINKET]}, {'prefix': '殘酷的', 'stat': 'crit_rate', 'min_val': 0.02, 'max_val': 0.08, 'slots': [Slot.WEAPON, Slot.TRINKET]}, {'prefix': '幸運的', 'stat': 'luck', 'min_val': 0.05, 'max_val': 0.15, 'slots': [Slot.TRINKET, Slot.ARMOR]}, {'prefix': '帶刺的', 'stat': 'thorns', 'min_val': 2, 'max_val': 6, 'slots': [Slot.ARMOR]}]

@dataclass
class Equipment:
    slot: Slot
    base_name: str
    base_desc: str
    base_stats: Stats = field(default_factory=Stats)
    bonus_stats: Stats = field(default_factory=Stats)
    tier: str = Tier.NORMAL
    level: int = 1
    upgrade_level: int = 0
    element: str = 'physical'
    set_id: str = ''
    skill_id: str = ''
    on_hit_effect: str = ''
    affixes: List[str] = field(default_factory=list)
    _cached_name: str = ''

    @property
    def atk(self) -> int:
        return int(math.ceil(self.base_stats.atk + self.bonus_stats.atk))

    @property
    def defense(self) -> int:
        return int(math.ceil(self.base_stats.defense + self.bonus_stats.defense))

    @property
    def max_hp(self) -> int:
        return int(math.ceil(self.base_stats.max_hp + self.bonus_stats.max_hp))

    @property
    def speed(self) -> int:
        return int(math.ceil(self.base_stats.speed + self.bonus_stats.speed))

    @property
    def thorns(self) -> int:
        return int(math.ceil(self.base_stats.thorns + self.bonus_stats.thorns))

    @property
    def crit_rate(self) -> float:
        return self.base_stats.crit_rate + self.bonus_stats.crit_rate

    @property
    def crit_mult(self) -> float:
        return self.base_stats.crit_mult + self.bonus_stats.crit_mult

    @property
    def evasion(self) -> float:
        return self.base_stats.evasion + self.bonus_stats.evasion

    @property
    def luck(self) -> float:
        return self.base_stats.luck + self.bonus_stats.luck

    @property
    def name(self) -> str:
        """動態生成名稱：[強化] 前綴 [品質] 基礎名"""
        if self._cached_name:
            return self._cached_name
        parts = []
        if self.upgrade_level > 0:
            parts.append(f'+{self.upgrade_level}')
        if self.affixes:
            parts.append(self.affixes[0])
        parts.append(f'[{self.tier}]')
        parts.append(self.base_name)
        self._cached_name = ' '.join(parts)
        return self._cached_name

    @property
    def desc(self) -> str:
        """動態生成描述，包含基礎描述、屬性總結與特殊效果"""
        lines = [self.base_desc]
        stats_info = []
        if self.atk > 0:
            stats_info.append(f'ATK +{self.atk}')
        if self.defense > 0:
            stats_info.append(f'DEF +{self.defense}')
        if self.max_hp > 0:
            stats_info.append(f'HP +{self.max_hp}')
        if self.speed > 0:
            stats_info.append(f'SPD +{self.speed}')
        if self.crit_rate > 0:
            stats_info.append(f'暴擊 +{int(self.crit_rate * 100)}%')
        if self.luck > 0:
            stats_info.append(f'幸運 +{self.luck:.2f}')
        if stats_info:
            lines.append(' | '.join(stats_info))
        if self.set_id:
            set_info = SET_BONUSES.get(self.set_id)
            set_label = set_info['name'] if set_info else self.set_id
            lines.append(f'◆ 套裝：{set_label}')
        if self.skill_id:
            lines.append(f'★ 附帶技能：{self.skill_id}')
        if self.element != 'physical':
            lines.append(f'※ 屬性：{self.element}')
        return '\n'.join(lines)

    def power_score(self) -> float:
        """計算裝備戰力評分，用於自動換裝與價值評估"""
        tier_mul = TIER_DATA.get(self.tier, {}).get('mul', 1.0)
        score = self.atk * 2.5 + self.defense * 2.0 + self.max_hp * 0.5 + self.speed * 4.0 + self.thorns * 1.5 + self.crit_rate * 80.0 + self.luck * 50.0
        if self.skill_id:
            score += 20 * tier_mul
        if self.set_id:
            score += 10 * tier_mul
        return score * tier_mul

    def get_value(self) -> int:
        """動態計算商業價值(金幣)"""
        base_value = self.power_score() * 0.8
        tier_index = TIER_ORDER.index(self.tier) if self.tier in TIER_ORDER else 1
        return int(max(1, base_value * 1.2 ** tier_index))

    def get_salvage_materials(self) -> int:
        """分解獲得強化素材數量"""
        tier_index = TIER_ORDER.index(self.tier) if self.tier in TIER_ORDER else 1
        return max(1, tier_index * 2 + max(0, int(self.level)) // 5 + max(0, int(self.upgrade_level)))

    def clone(self) -> Equipment:
        """建立獨立副本，避免共用模板實例被強化污染。"""
        return Equipment(
            slot=self.slot,
            base_name=self.base_name,
            base_desc=self.base_desc,
            base_stats=Stats(**self.base_stats.to_dict()),
            bonus_stats=Stats(**self.bonus_stats.to_dict()),
            tier=self.tier,
            level=int(self.level),
            upgrade_level=int(self.upgrade_level),
            element=self.element,
            set_id=self.set_id,
            skill_id=self.skill_id,
            on_hit_effect=self.on_hit_effect,
            affixes=list(self.affixes),
        )

    def upgrade(self) -> bool:
        """裝備強化功能：達上限回傳 False，否則穩定強化 +1 並清快取名稱。"""
        if self.upgrade_level >= MAX_UPGRADE_LEVEL:
            return False

        def _boost_flat(val: float, min_step: float, rate: float = 0.12) -> float:
            if val <= 0:
                return val
            return val + max(min_step, val * rate)

        def _boost_pct(val: float, min_step: float = 0.01, rate: float = 0.1, cap: float = 0.75) -> float:
            if val <= 0:
                return val
            return min(cap, max(val, val + max(min_step, val * rate)))

        s = self.base_stats
        new_stats = Stats(
            atk=_boost_flat(s.atk, 1.0),
            defense=_boost_flat(s.defense, 1.0),
            max_hp=_boost_flat(s.max_hp, 2.0),
            speed=_boost_flat(s.speed, 0.5, rate=0.1),
            evasion=_boost_pct(s.evasion, 0.01, rate=0.1, cap=0.75),
            crit_rate=_boost_pct(s.crit_rate, 0.01, rate=0.1, cap=0.75),
            crit_mult=_boost_flat(s.crit_mult, 0.05, rate=0.1),
            thorns=_boost_flat(s.thorns, 1.0),
            luck=_boost_flat(s.luck, 0.01, rate=0.1),
        )
        if not any(
            v > 0
            for v in (
                s.atk, s.defense, s.max_hp, s.speed,
                s.evasion, s.crit_rate, s.crit_mult, s.thorns, s.luck,
            )
        ):
            if self.slot == Slot.WEAPON:
                new_stats.atk += 1.0
            elif self.slot == Slot.ARMOR:
                new_stats.max_hp += 2.0
            else:
                new_stats.luck += 0.01

        self.upgrade_level += 1
        self.base_stats = new_stats
        self._cached_name = ''
        return True

    def compare_with(self, other: Optional[Equipment]) -> List[str]:
        """與另一件裝備比較數值，回傳格式化字串列表供 UI 顯示"""
        if not other:
            return ['[green]全新裝備，直接穿上！[/green]']
        diffs = []

        def diff_str(name: str, val_new: float, val_old: float, is_pct: bool=False):
            diff = val_new - val_old
            if abs(diff) < 0.01:
                return None
            val_fmt = f'{diff * 100:+.1f}%' if is_pct else f'{diff:+.0f}'
            color = 'green' if diff > 0 else 'red'
            return f'{name}: [{color}]{val_fmt}[/{color}]'
        res = [diff_str('ATK', self.atk, other.atk), diff_str('DEF', self.defense, other.defense), diff_str('HP', self.max_hp, other.max_hp), diff_str('SPD', self.speed, other.speed), diff_str('暴擊', self.crit_rate, other.crit_rate, True)]
        diffs = [r for r in res if r is not None]
        return diffs if diffs else ['[dim]屬性差異不大。[/dim]']

    def to_dict(self) -> dict:
        tier_val = self.tier.value if isinstance(self.tier, Tier) else str(self.tier)
        slot_val = self.slot.value if isinstance(self.slot, Slot) else str(self.slot)
        return {
            'slot': slot_val,
            'base_name': self.base_name,
            'base_desc': self.base_desc,
            'base_stats': self.base_stats.to_dict(),
            'bonus_stats': self.bonus_stats.to_dict(),
            'tier': tier_val,
            'level': int(self.level),
            'upgrade_level': int(self.upgrade_level),
            'element': self.element,
            'set_id': self.set_id,
            'skill_id': self.skill_id,
            'on_hit_effect': self.on_hit_effect,
            'affixes': list(self.affixes),
        }

    @classmethod
    def from_dict(cls, data: dict) -> Equipment:
        if not isinstance(data, dict):
            raise ValueError('無效的裝備資料')
        slot = Slot(data['slot'])
        raw_tier = data.get('tier', Tier.NORMAL.value)
        tier = Tier(raw_tier)
        affixes = data.get('affixes', [])
        if not isinstance(affixes, list) or not all(isinstance(a, str) for a in affixes):
            raise ValueError('無效的裝備詞綴資料')
        upgrade_level = int(data.get('upgrade_level', 0))
        if upgrade_level < 0:
            raise ValueError('無效的強化等級資料')
        return cls(
            slot=slot,
            base_name=str(data['base_name']),
            base_desc=str(data.get('base_desc', '')),
            base_stats=Stats.from_dict(data.get('base_stats', {})),
            bonus_stats=Stats.from_dict(data.get('bonus_stats', {})),
            tier=tier,
            level=int(data.get('level', 1)),
            upgrade_level=upgrade_level,
            element=str(data.get('element', 'physical')),
            set_id=str(data.get('set_id', '')),
            skill_id=str(data.get('skill_id', '')),
            on_hit_effect=str(data.get('on_hit_effect', '')),
            affixes=list(affixes),
        )


def upgrade_cost(eq: Equipment) -> int:
    """計算裝備從目前強化等級再強化 +1 所需的鍛造素材數量。"""
    next_level = max(0, int(eq.upgrade_level)) + 1
    tier_index = TIER_ORDER.index(eq.tier) if eq.tier in TIER_ORDER else 1
    return max(1, (2 + tier_index) * next_level)

def choose_tier_for_drop(luck: float, *, rng=None) -> str:
    rng = rng if rng is not None else random
    '\n    根據幸運值決定掉落稀有度。\n    機制優化：luck 不再只決定門檻，而是直接動態增幅高階裝備的抽取權重。\n    '
    L = max(0.0, luck)
    weights = []
    for idx, tier_key in enumerate(TIER_ORDER):
        base_w = TIER_DATA[tier_key]['weight']
        luck_multiplier = (1.0 + L * 0.5) ** idx
        if idx >= 5 and L < 0.05 * (idx - 4):
            final_w = 0.0
        else:
            final_w = base_w * luck_multiplier
        weights.append(final_w)
    total = sum(weights)
    r = rng.random() * total
    acc = 0.0
    for idx, w in enumerate(weights):
        acc += w
        if r <= acc:
            return TIER_ORDER[idx]
    return Tier.NORMAL

def create_equipment(proto: Equipment, tier: str=Tier.NORMAL, level: int=1, *, rng=None) -> Equipment:
    rng = rng if rng is not None else random
    '\n    工廠函數：將模板(proto)實體化為真實裝備。\n    包含：非線性等級成長、隨機浮動、隨機詞綴附加。\n    '
    tier_info = TIER_DATA.get(tier, TIER_DATA[Tier.NORMAL])
    tier_mul = tier_info['mul']
    level_mul = 1.0 + 0.12 * (level - 1) + 0.008 * (level - 1) ** 1.5
    total_mul = tier_mul * level_mul
    real_base_stats = proto.base_stats.scale(total_mul, random_fluctuate=True, rng=rng)
    bonus_stats = Stats()
    affixes_names = []
    affix_count = tier_info['affix_count']
    if affix_count > 0:
        valid_pool = [a for a in AFFIX_POOL if proto.slot in a['slots']]
        if valid_pool:
            chosen_affixes = rng.sample(valid_pool, min(affix_count, len(valid_pool)))
            for aff in chosen_affixes:
                affixes_names.append(aff['prefix'])
                stat_key = aff['stat']
                raw_val = rng.uniform(aff['min_val'], aff['max_val'])
                is_pct = stat_key in ('crit_rate', 'luck')
                final_val = raw_val * level_mul * (tier_mul * 0.5)
                if is_pct:
                    final_val = raw_val * (1.0 + 0.1 * level)
                setattr(bonus_stats, stat_key, getattr(bonus_stats, stat_key) + final_val)
    return Equipment(slot=proto.slot, base_name=proto.base_name, base_desc=proto.base_desc, base_stats=real_base_stats, bonus_stats=bonus_stats, tier=tier, level=level, element=proto.element, set_id=proto.set_id, skill_id=proto.skill_id, on_hit_effect=proto.on_hit_effect, affixes=affixes_names)
BASIC_WEAPONS = [Equipment(slot=Slot.WEAPON, base_name='短劍', base_desc='舊舊的短劍，但總比拳頭好用。', base_stats=Stats(atk=3)), Equipment(slot=Slot.WEAPON, base_name='長劍', base_desc='平衡良好的長劍，稍微提高輸出。', base_stats=Stats(atk=4, crit_rate=0.02)), Equipment(slot=Slot.WEAPON, base_name='獵人弓', base_desc='專為遠程攻擊設計，暴擊率略高。', base_stats=Stats(atk=3, crit_rate=0.05)), Equipment(slot=Slot.WEAPON, base_name='法師杖', base_desc='鑲嵌著魔力結晶的法杖。', base_stats=Stats(atk=2, max_hp=5, crit_rate=0.03), element='fire', set_id='arcane_scholar'), Equipment(slot=Slot.WEAPON, base_name='刺客匕首', base_desc='輕巧而致命，特別容易刺中要害。', base_stats=Stats(atk=4, speed=1, crit_rate=0.08), set_id='shadow_stalker'), Equipment(slot=Slot.WEAPON, base_name='聖騎士巨劍', base_desc='沉重但威力驚人，對暗影有奇效。', base_stats=Stats(atk=6, defense=1, speed=-1), element='holy', set_id='crusader')]
BASIC_ARMORS = [Equipment(slot=Slot.ARMOR, base_name='加固皮甲', base_desc='減少少量傷害，並提高生命上限。', base_stats=Stats(max_hp=10, defense=1)), Equipment(slot=Slot.ARMOR, base_name='鍛鐵鎧甲', base_desc='沉重但可靠的護甲。', base_stats=Stats(max_hp=16, defense=2, speed=-1)), Equipment(slot=Slot.ARMOR, base_name='刺甲外套', base_desc='上面釘滿了金屬尖刺，攻守一體。', base_stats=Stats(max_hp=8, defense=1, thorns=2), set_id='thorn_guard'), Equipment(slot=Slot.ARMOR, base_name='學者法袍', base_desc='輕便舒適，能微微提升感知。', base_stats=Stats(max_hp=6, defense=0, luck=0.02, speed=1), set_id='arcane_scholar'), Equipment(slot=Slot.ARMOR, base_name='聖騎胸甲', base_desc='刻著聖徽的鎧甲，既堅固又莊嚴。', base_stats=Stats(max_hp=20, defense=3), element='holy', set_id='crusader')]
BASIC_TRINKETS = [Equipment(slot=Slot.TRINKET, base_name='幸運戒指', base_desc='稍微提高暴擊率與運氣。', base_stats=Stats(crit_rate=0.03, luck=0.03)), Equipment(slot=Slot.TRINKET, base_name='反刺護符', base_desc='讓近戰攻擊你的人吃點苦頭。', base_stats=Stats(thorns=2), set_id='thorn_guard'), Equipment(slot=Slot.TRINKET, base_name='粗糙的靈魂石', base_desc='似乎能吸引更多靈魂……也許對死靈法師特別有用。', base_stats=Stats(max_hp=5, luck=0.01)), Equipment(slot=Slot.TRINKET, base_name='陰影指環', base_desc='在暗處更容易找到破綻。', base_stats=Stats(crit_rate=0.04, evasion=0.02), element='shadow', set_id='shadow_stalker'), Equipment(slot=Slot.TRINKET, base_name='疾風吊墜', base_desc='感受風的流動。', base_stats=Stats(speed=2, evasion=0.03))]
