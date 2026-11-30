"""Shop catalog and effects, independent of terminal rendering."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List
from .progression import AchievementKey, JobType, Profile, RelicData


def _unlock_job(profile: Profile, job_type: JobType, achievement_key: AchievementKey) -> None:
    if job_type not in profile.unlocked_jobs:
        profile.unlocked_jobs.append(job_type)
    profile.unlock_achievement(achievement_key)

@dataclass
class ShopItem:
    id: str
    name: str
    desc: str
    base_cost: int
    max_level: int = -1
    cost_calc: Callable[[Profile, 'ShopItem'], int] = lambda p, i: i.base_cost
    apply_effect: Callable[[Profile], None] = lambda p: None
    can_buy: Callable[[Profile, 'ShopItem'], bool] = lambda p, i: True

# 建立輔助函式，使遺物商店項目的定義更簡潔
def make_relic_item(relic_id: str, name: str, desc: str, base_cost: int, cost_scale: int, max_amount: int = -1) -> ShopItem:
    def cost_calc(p: Profile, i: ShopItem) -> int:
        amt = p.relics[relic_id].amount if relic_id in p.relics else 0
        return base_cost + amt * cost_scale
    def apply_effect(p: Profile) -> None:
        relic = p.relics.setdefault(relic_id, RelicData(id=relic_id, level=1, amount=0))
        relic.amount += 1
    def can_buy(p: Profile, i: ShopItem) -> bool:
        if max_amount == -1: return True
        amt = p.relics[relic_id].amount if relic_id in p.relics else 0
        return amt < max_amount
    return ShopItem(
        id=f"relic_{relic_id}", name=name, desc=desc, base_cost=base_cost,
        cost_calc=cost_calc, apply_effect=apply_effect, can_buy=can_buy
    )

SHOP_CATALOG: List[ShopItem] = [
    # --- 基本永久屬性 ---
    ShopItem(
        id="hp", name="體魄強化", desc="每次新 run：MaxHP +5", base_cost=10,
        apply_effect=lambda p: setattr(p.upgrades, 'max_hp', p.upgrades.max_hp + 5)
    ),
    ShopItem(
        id="atk", name="武藝精進", desc="每次新 run：ATK +1", base_cost=10,
        apply_effect=lambda p: setattr(p.upgrades, 'atk', p.upgrades.atk + 1)
    ),
    ShopItem(
        id="def", name="護甲鍛造", desc="每次新 run：DEF +1", base_cost=10,
        apply_effect=lambda p: setattr(p.upgrades, 'defense', p.upgrades.defense + 1)
    ),
    ShopItem(
        id="pot", name="備糧充足", desc="每次新 run：起始藥水 +1", base_cost=8,
        apply_effect=lambda p: setattr(p.upgrades, 'potions', p.upgrades.potions + 1)
    ),
    ShopItem(
        id="talent_choices", name="啟迪之書", desc="升級時多 1 個天賦選項", base_cost=18, max_level=2,
        can_buy=lambda p, i: p.upgrades.talent_choices < 6,
        apply_effect=lambda p: setattr(p.upgrades, 'talent_choices', p.upgrades.talent_choices + 1)
    ),

    # --- 舊版永久遺物回歸 ---
    make_relic_item("lucky_charm", "永恆幸運護符", "開局獲得幸運護符，提升運氣", 15, 5),
    make_relic_item("iron_heart", "永恆鐵心", "開局獲得鐵壁之心，增加最大生命與防禦", 18, 6),
    make_relic_item("soul_collector", "靈魂收集器核心", "結算時獲得額外經驗與金幣", 20, 7),

    # --- 全新創意遺物 (10種) ---
    make_relic_item("vampire_tooth", "嗜血之牙", "近戰攻擊時有微小機率恢復生命", 25, 8),
    make_relic_item("golden_touch", "邁達斯之手", "戰鬥後獲得額外金幣", 22, 6),
    make_relic_item("swift_boots", "疾風靴", "開局獲得額外速度", 18, 5),
    make_relic_item("exp_book", "學者卷軸", "提高戰鬥獲得的經驗值", 24, 6),
    make_relic_item("thorn_armor", "荊棘內甲", "受到攻擊時反彈微量傷害", 26, 7),
    make_relic_item("crit_lens", "致命透鏡", "永久提升基礎暴擊率", 30, 10),
    make_relic_item("lucky_clover", "四葉草", "提升觸發幸運一擊的機率", 30, 10),
    make_relic_item("phoenix_feather", "鳳凰羽毛", "抵擋致命傷害並恢復生命 (單次探索限1次)", 100, 0, max_amount=1),
    make_relic_item("start_gold", "傳家寶袋", "每次探索開局自帶額外金幣", 15, 5),
    make_relic_item("potion_belt", "煉金腰帶", "提升藥水恢復的生命值比例", 25, 8),

    # --- 職業解鎖 (補回所有舊版職業) ---
    ShopItem(
        id="job_assassin", name="解鎖職業《刺客》", desc="解鎖高爆發職業：刺客", base_cost=20, max_level=1,
        can_buy=lambda p, i: JobType.ASSASSIN not in p.unlocked_jobs,
        apply_effect=lambda p: _unlock_job(p, JobType.ASSASSIN, AchievementKey.UNLOCK_ASSASSIN),
    ),
    ShopItem(
        id="job_paladin", name="解鎖職業《聖騎》", desc="解鎖堅不可摧的職業：聖騎士", base_cost=25, max_level=1,
        can_buy=lambda p, i: JobType.PALADIN not in p.unlocked_jobs,
        apply_effect=lambda p: _unlock_job(p, JobType.PALADIN, AchievementKey.UNLOCK_PALADIN),
    ),
    ShopItem(
        id="job_necromancer", name="解鎖職業《死靈法師》", desc="解鎖操縱亡魂的職業：死靈法師", base_cost=30, max_level=1,
        can_buy=lambda p, i: JobType.NECROMANCER not in p.unlocked_jobs,
        apply_effect=lambda p: _unlock_job(p, JobType.NECROMANCER, AchievementKey.UNLOCK_NECRO),
    ),
]

