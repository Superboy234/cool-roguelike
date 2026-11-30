"""Permanent progression rules and save-compatible data models."""
from __future__ import annotations

import logging
import time
from enum import Enum
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

class JobType(str, Enum):
    WARRIOR = "warrior"
    RANGER = "ranger"
    MAGE = "mage"
    ASSASSIN = "assassin"
    PALADIN = "paladin"
    NECROMANCER = "necromancer"

class AchievementKey(str, Enum):
    """
    優化後的 Enum：同時繼承 str 保留 JSON 序列化特性，
    並透過 __new__ 綁定 ID 與成就名稱，消除外部重複的 Dict 定義。
    """
    def __new__(cls, value: str, title: str):
        obj = str.__new__(cls, value)
        obj._value_ = value
        obj.title = title
        return obj

    FIRST_RUN     = ("FIRST_RUN", "初次踏入：完成第一次探索")
    DEEP_5        = ("DEEP_5", "地城學徒：深入地下 5 層")
    DEEP_10       = ("DEEP_10", "無畏勇者：深入地下 10 層")
    DEEP_20       = ("DEEP_20", "深淵漫步者：深入地下 20 層")
    RICH_500      = ("RICH_500", "腰纏萬貫：單次獲得 500 金幣")
    SOUL_100      = ("SOUL_100", "靈魂收集者：累積 100 靈魂碎片")
    UNLOCK_RANGER = ("UNLOCK_RANGER", "新旅程：解鎖職業《遊俠》")
    UNLOCK_MAGE   = ("UNLOCK_MAGE", "魔力覺醒：解鎖職業《法師》")
    UNLOCK_ASSASSIN = ("UNLOCK_ASSASSIN", "暗影步：解鎖職業《刺客》")
    UNLOCK_PALADIN  = ("UNLOCK_PALADIN", "聖光庇佑：解鎖職業《聖騎士》")
    UNLOCK_NECRO    = ("UNLOCK_NECRO", "死亡之主：解鎖職業《死靈法師》")


JOB_UNLOCK_ACHIEVEMENTS: Dict[JobType, AchievementKey] = {
    JobType.RANGER: AchievementKey.UNLOCK_RANGER,
    JobType.MAGE: AchievementKey.UNLOCK_MAGE,
    JobType.ASSASSIN: AchievementKey.UNLOCK_ASSASSIN,
    JobType.PALADIN: AchievementKey.UNLOCK_PALADIN,
    JobType.NECROMANCER: AchievementKey.UNLOCK_NECRO,
}

# ==========================================
# 2. 資料模型 (Data Modeling)
# ==========================================
@dataclass
class PlayerStats:
    total_runs: int = 0
    total_deaths: int = 0
    total_victories: int = 0
    total_retreats: int = 0
    total_kills: int = 0
    max_floor: int = 0
    
    # 生涯 Action Command 紀錄
    peformed_ac: int = 0
    perfect_ac: int = 0
    great_ac: int = 0
    good_ac: int = 0
    miss_ac: int = 0
    
    # 生涯戰鬥統計
    dmg_taken: int = 0
    healing_done: int = 0
    dmg_dealt: int = 0
    crits: int = 0
    lucky_hits: int = 0
    elem_advantage: int = 0
    elem_disadvantage: int = 0

@dataclass
class PermanentUpgrades:
    max_hp: int = 0
    atk: int = 0
    defense: int = 0
    potions: int = 0
    talent_choices: int = 4

RELIC_NAMES: Dict[str, str] = {
    "lucky_charm": "幸運護符",
    "iron_heart": "鐵壁之心",
    "soul_collector": "靈魂收集器",
    "ancient_tome": "古老法典",
    "assassin_mark": "刺客印記",
    # --- 新增 10 個全新創意遺物 ---
    "vampire_tooth": "嗜血之牙",
    "golden_touch": "邁達斯之手",
    "swift_boots": "疾風靴",
    "exp_book": "學者卷軸",
    "thorn_armor": "荊棘內甲",
    "crit_lens": "致命透鏡",
    "lucky_clover": "四葉草",
    "phoenix_feather": "鳳凰羽毛",
    "start_gold": "傳家寶袋",
    "potion_belt": "煉金腰帶",
}

@dataclass
class RelicData:
    id: str
    level: int = 1   # 保留作為 placeholder，永遠為 1
    amount: int = 1  # 將原本 level 的功能轉移到 amount
    
    @property
    def name(self) -> str:
        return RELIC_NAMES.get(self.id, self.id)

@dataclass
class AchievementData:
    name: str = "Placeholder"
    unlocked: bool = False
    unlocked_at: Optional[float] = None

@dataclass
class RunResult:
    peformed_ac: int
    perfect_ac: int
    great_ac: int
    good_ac: int
    miss_ac: int
    floor_reached: int
    kills: int
    gold: int
    died: bool
    
    # 新增戰鬥統計
    dmg_taken: int = 0
    healing_done: int = 0
    dmg_dealt: int = 0
    crits: int = 0
    lucky_hits: int = 0
    elem_advantage: int = 0
    elem_disadvantage: int = 0
    # 區分第 100 層真通關與平安撤退；未指定時相容舊契約 (not died)
    victory: Optional[bool] = None

# ==========================================
# 3. 核心存檔模型 (Main Profile)
# ==========================================
@dataclass
class Profile:
    version: int = 3 # 升級版號
    soul: int = 0
    
    stats: PlayerStats = field(default_factory=PlayerStats)
    upgrades: PermanentUpgrades = field(default_factory=PermanentUpgrades)
    
    unlocked_jobs: List[JobType] = field(default_factory=lambda: [JobType.WARRIOR])
    relics: Dict[str, RelicData] = field(default_factory=dict)
    achievements: Dict[AchievementKey, AchievementData] = field(default_factory=dict)

    @property
    def total_runs(self) -> int: return self.stats.total_runs
    @property
    def total_deaths(self) -> int: return self.stats.total_deaths
    @property
    def max_floor(self) -> int: return self.stats.max_floor
    @property
    def total_kills(self) -> int: return self.stats.total_kills
    
    @property
    def perm_max_hp(self) -> int: return self.upgrades.max_hp
    @property
    def perm_atk(self) -> int: return self.upgrades.atk
    @property
    def perm_def(self) -> int: return self.upgrades.defense
    @property
    def perm_potions(self) -> int: return self.upgrades.potions
    
    @property
    def meta_relics(self) -> str:
        # 改為顯示 amount
        return ", ".join([f"{r.name} x{r.amount}" for r in self.relics.values()]) if self.relics else "無"

    @classmethod
    def from_dict(cls, data: dict) -> Profile:
        if not data:
            return cls()

        profile = cls(
            version=data.get("version", 3),
            soul=data.get("soul", 0),
            stats=PlayerStats(**data.get("stats", {})),
            upgrades=PermanentUpgrades(**data.get("upgrades", {})),
        )

        profile.unlocked_jobs = [JobType(j) for j in data.get("unlocked_jobs", [JobType.WARRIOR])]
        
        for k, v in data.get("relics", {}).items():
            # 相容舊版存檔：優先讀取 amount，若無則讀取舊版 level 的值，而 level 始終強制為 1
            amt = v.get("amount", v.get("level", 1))
            profile.relics[k] = RelicData(id=v.get("id", k), level=1, amount=amt)
            
        for k, v in data.get("achievements", {}).items():
            try:
                enum_k = AchievementKey(k)
                profile.achievements[enum_k] = AchievementData(
                    name=v.get("name", enum_k.title),
                    unlocked=v.get("unlocked", False),
                    unlocked_at=v.get("unlocked_at")
                )
            except ValueError:
                logger.warning(f"未知的成就 Key: {k}，已忽略。")

        return profile

    def to_dict(self) -> dict:
        data = asdict(self)
        data['unlocked_jobs'] = [j.value for j in self.unlocked_jobs]
        
        # 確保 Enum Key 被正確轉換為字串存入 JSON
        safe_achievements = {}
        for k, v in data.get('achievements', {}).items():
            key_str = k.value if isinstance(k, Enum) else str(k)
            safe_achievements[key_str] = v
        data['achievements'] = safe_achievements
        
        return data

    def calculate_souls_earned(self, result: RunResult) -> int:
        shards = result.floor_reached + (result.kills // 3) + (result.gold // 50)
        return shards + 2 if result.died else shards

    def unlock_achievement(self, key: AchievementKey) -> bool:
        ach = self.achievements.setdefault(key, AchievementData(name=key.title))
        if not ach.unlocked:
            ach.unlocked = True
            ach.unlocked_at = time.time()
            return True
        return False

    def sync_job_achievements(self) -> List[AchievementKey]:
        """根據已解鎖職業補發對應成就（不重複發放）。"""
        new_unlocks: List[AchievementKey] = []
        for job_type, ach_key in JOB_UNLOCK_ACHIEVEMENTS.items():
            if job_type in self.unlocked_jobs and self.unlock_achievement(ach_key):
                new_unlocks.append(ach_key)
        return new_unlocks

    def process_run_result(self, result: RunResult) -> List[AchievementKey]:
        self.stats.total_runs += 1
        self.stats.total_kills += result.kills
        self.stats.max_floor = max(self.stats.max_floor, result.floor_reached)

        is_victory = (not result.died) if result.victory is None else bool(result.victory and not result.died)
        if result.died:
            self.stats.total_deaths += 1
        elif is_victory:
            self.stats.total_victories += 1
        else:
            self.stats.total_retreats += 1

        self.soul += self.calculate_souls_earned(result)
        
        # --- 累積結算 AC 表現 ---
        self.stats.peformed_ac += result.peformed_ac
        self.stats.perfect_ac += result.perfect_ac
        self.stats.great_ac += result.great_ac
        self.stats.good_ac += result.good_ac
        self.stats.miss_ac += result.miss_ac
        
        # --- 累積結算戰鬥表現 ---
        self.stats.dmg_taken += getattr(result, "dmg_taken", 0)
        self.stats.healing_done += getattr(result, "healing_done", 0)
        self.stats.dmg_dealt += getattr(result, "dmg_dealt", 0)
        self.stats.crits += getattr(result, "crits", 0)
        self.stats.lucky_hits += getattr(result, "lucky_hits", 0)
        self.stats.elem_advantage += getattr(result, "elem_advantage", 0)
        self.stats.elem_disadvantage += getattr(result, "elem_disadvantage", 0)

        new_unlocks: List[AchievementKey] = []
        conditions = {
            AchievementKey.FIRST_RUN: self.stats.total_runs >= 1,
            AchievementKey.DEEP_5: self.stats.max_floor >= 5,
            AchievementKey.DEEP_10: self.stats.max_floor >= 10,
            AchievementKey.DEEP_20: self.stats.max_floor >= 20,
            AchievementKey.RICH_500: result.gold >= 500,
            AchievementKey.SOUL_100: self.soul >= 100,
        }

        for key, cond in conditions.items():
            if cond and self.unlock_achievement(key):
                new_unlocks.append(key)

        # 職業解鎖判定
        if JobType.RANGER not in self.unlocked_jobs and self.stats.max_floor >= 5:
            self.unlocked_jobs.append(JobType.RANGER)

        if JobType.MAGE not in self.unlocked_jobs and self.stats.max_floor >= 10:
            self.unlocked_jobs.append(JobType.MAGE)

        # 統一補齊所有已解鎖職業的對應成就（亦照顧既有 v3 舊存檔）
        new_unlocks.extend(self.sync_job_achievements())

        return new_unlocks

