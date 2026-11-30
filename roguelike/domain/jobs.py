"""Headless job definitions and player factory; no terminal dependencies."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Type

from roguelike.domain.equipment import (
    BASIC_ARMORS,
    BASIC_TRINKETS,
    BASIC_WEAPONS,
    Equipment,
)
from roguelike.domain.player import Player
from roguelike.domain.progression import Profile
from roguelike.domain.skills import SKILL_DATA


@dataclass
class Job:
    id: str
    name: str
    desc: str
    unlock_hint: str

    # 初始數值
    max_hp: int
    atk: int
    defense: int
    speed: int
    crit_rate: float
    evasion: float
    luck: float

    # 初始裝備標識符 (對應裝備名稱，避免依賴 index)
    starting_weapon: str = ""
    starting_armor: str = ""
    starting_trinket: str = ""

    # 初始技能
    starting_skills: List[str] = field(default_factory=list)

    # 專屬被動 (relic_id: stacks)
    passive_relics: Dict[str, int] = field(default_factory=dict)

    # 職業成長率 (建立角色時複製綁定到 Player.growth_rates)
    growth: Dict[str, float] = field(
        default_factory=lambda: {"hp": 1.0, "atk": 1.0, "def": 1.0}
    )


JOBS_LIST: List[Job] = [
    Job(
        id="warrior",
        name="戰士",
        desc="高生命與防禦，適合頂在前線。",
        unlock_hint="預設解鎖",
        max_hp=70,
        atk=10,
        defense=5,
        speed=9,
        crit_rate=0.07,
        evasion=0.04,
        luck=0.02,
        starting_weapon="長劍",
        starting_armor="鍛鐵鎧甲",
        starting_skills=["guard_break"],
        passive_relics={"iron_heart": 1},
        growth={"hp": 1.2, "atk": 1.0, "def": 1.2},
    ),
    Job(
        id="ranger",
        name="遊俠",
        desc="攻擊與暴擊率較高，但較脆弱。",
        unlock_hint="到達第 5 層解鎖",
        max_hp=50,
        atk=11,
        defense=2,
        speed=13,
        crit_rate=0.16,
        evasion=0.08,
        luck=0.05,
        starting_weapon="獵人弓",
        starting_armor="加固皮甲",
        starting_skills=["double_slash"],
        passive_relics={"lucky_charm": 1},
        growth={"hp": 0.8, "atk": 1.2, "def": 0.8},
    ),
    Job(
        id="mage",
        name="法師",
        desc="生命較低，依靠技能與暴擊打出高爆發。",
        unlock_hint="到達第 10 層解鎖",
        max_hp=42,
        atk=9,
        defense=1,
        speed=11,
        crit_rate=0.18,
        evasion=0.06,
        luck=0.04,
        starting_weapon="法師杖",
        starting_trinket="粗糙的靈魂石",
        starting_skills=["power_strike"],
        passive_relics={"ancient_tome": 1},
        growth={"hp": 0.7, "atk": 1.3, "def": 0.7},
    ),
    Job(
        id="assassin",
        name="刺客",
        desc="低防、高暴擊，一瞬間的爆發決定勝負。",
        unlock_hint="Meta 商店解鎖",
        max_hp=45,
        atk=12,
        defense=1,
        speed=15,
        crit_rate=0.22,
        evasion=0.1,
        luck=0.08,
        starting_weapon="刺客匕首",
        starting_trinket="陰影指環",
        starting_skills=["double_slash"],
        passive_relics={"lucky_charm": 1},
        growth={"hp": 0.8, "atk": 1.4, "def": 0.6},
    ),
    Job(
        id="paladin",
        name="聖騎",
        desc="高生命、高防禦，適合磨血作戰。",
        unlock_hint="Meta 商店解鎖",
        max_hp=80,
        atk=9,
        defense=6,
        speed=9,
        crit_rate=0.08,
        evasion=0.04,
        luck=0.03,
        starting_weapon="長劍",
        starting_armor="聖騎胸甲",
        starting_trinket="反刺護符",
        starting_skills=["guard_break", "holy_light", "holy_smite"],
        passive_relics={"iron_heart": 2},
        growth={"hp": 1.3, "atk": 0.9, "def": 1.3},
    ),
    Job(
        id="necromancer",
        name="死靈法師",
        desc="與亡魂締結契約，用生命能量換取關鍵一擊。",
        unlock_hint="Meta 商店解鎖",
        max_hp=40,
        atk=9,
        defense=1,
        speed=11,
        crit_rate=0.20,
        evasion=0.06,
        luck=0.06,
        starting_weapon="法師杖",
        starting_trinket="粗糙的靈魂石",
        starting_skills=["soul_blast"],
        passive_relics={"soul_collector": 1},
        growth={"hp": 0.6, "atk": 1.5, "def": 0.6},
    ),
]

JOBS: Dict[str, Job] = {job.id: job for job in JOBS_LIST}


def _clone_equipment(eq: Equipment) -> Equipment:
    cloned = copy.deepcopy(eq)
    cloned._cached_name = ""
    return cloned


def _find_equipment(eq_list: Sequence[Equipment], name: str) -> Optional[Equipment]:
    """根據名稱尋找裝備並回傳獨立複本，避免共用模板被強化污染。"""
    if not name:
        return None
    for eq in eq_list:
        if eq.base_name == name:
            return _clone_equipment(eq)
    for eq in eq_list:
        if name in eq.base_name or eq.name == name or name in eq.name:
            return _clone_equipment(eq)
    return None


def available_job_ids(profile: Profile) -> List[str]:
    """回傳目前存檔可用的職業 ID 列表，若無則保底包含 warrior。"""
    available: List[str] = []
    seen = set()
    for job_enum in profile.unlocked_jobs:
        job_id = job_enum.value if hasattr(job_enum, "value") else str(job_enum)
        if job_id in JOBS and job_id not in seen:
            available.append(job_id)
            seen.add(job_id)
    if not available:
        return ["warrior"]
    return available


def create_player_from_job(
    profile: Profile,
    job_id: str,
    name: str,
    *,
    is_random: bool = False,
    player_cls: Optional[Type[Player]] = None,
) -> Player:
    """無終端建立起始角色：套用職業屬性、獨立裝備複本、技能、被動、Meta 強化與隨機獎勵。"""
    if job_id not in JOBS:
        raise ValueError(f"未知的職業 ID：{job_id}")
    job = JOBS[job_id]
    cls = player_cls if player_cls is not None else Player

    p = cls(
        name=name,
        base_max_hp=job.max_hp,
        hp=job.max_hp,
        base_atk=job.atk,
        base_defense=job.defense,
        potions=3 + (1 if job.id in ("mage", "necromancer") else 0),
        base_crit_rate=job.crit_rate,
        base_speed=job.speed,
        base_evasion=job.evasion,
        base_luck=job.luck,
        talent_choices=profile.upgrades.talent_choices,
    )
    p.growth_rates = dict(job.growth)

    # 1. 起始裝備（深拷貝避免共用 BASIC_* 模板物件）
    for eq_list, eq_name in (
        (BASIC_WEAPONS, job.starting_weapon),
        (BASIC_ARMORS, job.starting_armor),
        (BASIC_TRINKETS, job.starting_trinket),
    ):
        eq = _find_equipment(eq_list, eq_name)
        if eq is not None:
            if isinstance(p, Player):
                Player.equip(p, eq)
            else:
                p.equip(eq)

    # 2. 起始技能
    for sid in job.starting_skills:
        if sid not in SKILL_DATA:
            raise ValueError(f"Skill ID '{sid}' not found in SKILL_DATA!")
        if isinstance(p, Player):
            Player.add_skill(p, sid)
        else:
            p.add_skill(sid)

    # 3. 職業專屬被動（含法師 ancient_tome）
    for relic_id, stacks in job.passive_relics.items():
        p.add_relic(relic_id, stacks)

    # 4. Meta 永久屬性加成（固定值 + 百分比）
    upgrades = profile.upgrades
    bonus_hp_pct = upgrades.max_hp * 0.01
    p.base_max_hp += upgrades.max_hp + int(job.max_hp * bonus_hp_pct)

    bonus_atk_pct = upgrades.atk * 0.02
    p.base_atk += upgrades.atk + int(job.atk * bonus_atk_pct)

    bonus_def_pct = upgrades.defense * 0.02
    p.base_defense += upgrades.defense + int(job.defense * bonus_def_pct)

    p.potions += upgrades.potions

    # 5. Meta 永久遺物（讀取 amount）
    for relic_id, relic_data in profile.relics.items():
        if relic_data.amount > 0:
            p.add_relic(relic_id, relic_data.amount)

    # 起始生命對齊所有裝備、被動、套裝與 Meta 加成後的實際上限
    p.hp = p.max_hp

    # 6. 隨機選擇獎勵
    if is_random:
        p.gold += 50
        p.base_luck += 0.05

    return p
