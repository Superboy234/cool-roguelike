from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List
import random

from roguelike.domain.progression import Profile
from player import Player
from equipment import BASIC_WEAPONS, BASIC_ARMORS, BASIC_TRINKETS
from utils import ask_choice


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
    
    # 職業成長率 (可動態綁定到 Player 身上，未來由 player.level_up 邏輯使用)
    growth: Dict[str, float] = field(default_factory=lambda: {"hp": 1.0, "atk": 1.0, "def": 1.0})


# 1. & 3. & 8. 裝備標識化、專屬被動與成長率設定
JOBS_LIST = [
    Job(
        id="warrior", name="戰士", desc="高生命與防禦，適合頂在前線。", unlock_hint="預設解鎖",
        max_hp=70, atk=10, defense=5, speed=9, crit_rate=0.07, evasion=0.04, luck=0.02,
        starting_weapon="長劍", starting_armor="鍛鐵鎧甲",
        starting_skills=["guard_break"],
        passive_relics={"iron_heart": 1},  # 戰士自帶 1 層鐵壁之心
        growth={"hp": 1.2, "atk": 1.0, "def": 1.2}
    ),
    Job(
        id="ranger", name="遊俠", desc="攻擊與暴擊率較高，但較脆弱。", unlock_hint="到達第 5 層解鎖",
        max_hp=50, atk=11, defense=2, speed=13, crit_rate=0.16, evasion=0.08, luck=0.05,
        starting_weapon="獵人弓", starting_armor="加固皮甲",
        starting_skills=["double_slash"],
        passive_relics={"lucky_charm": 1}, # 遊俠自帶幸運
        growth={"hp": 0.8, "atk": 1.2, "def": 0.8}
    ),
    Job(
        id="mage", name="法師", desc="生命較低，依靠技能與暴擊打出高爆發。", unlock_hint="到達第 10 層解鎖",
        max_hp=42, atk=9, defense=1, speed=11, crit_rate=0.18, evasion=0.06, luck=0.04,
        starting_weapon="法師杖", starting_trinket="粗糙的靈魂石",
        starting_skills=["power_strike"],
        passive_relics={"ancient_tome": 1}, # 法師自帶更多天賦選擇
        growth={"hp": 0.7, "atk": 1.3, "def": 0.7}
    ),
    Job(
        id="assassin", name="刺客", desc="低防、高暴擊，一瞬間的爆發決定勝負。", unlock_hint="Meta 商店解鎖",
        max_hp=45, atk=12, defense=1, speed=15, crit_rate=0.22, evasion=0.1, luck=0.08,
        starting_weapon="刺客匕首", starting_trinket="陰影指環",
        starting_skills=["double_slash"],
        passive_relics={"lucky_charm": 1}, # 假設刺客也有基礎幸運加成
        growth={"hp": 0.8, "atk": 1.4, "def": 0.6}
    ),
    Job(
        id="paladin", name="聖騎", desc="高生命、高防禦，適合磨血作戰。", unlock_hint="Meta 商店解鎖",
        max_hp=80, atk=9, defense=6, speed=9, crit_rate=0.08, evasion=0.04, luck=0.03,
        starting_weapon="長劍", starting_armor="聖騎胸甲", starting_trinket="反刺護符",
        starting_skills=["guard_break", "holy_light", "holy_smite"],
        passive_relics={"iron_heart": 2}, # 聖騎防禦更強
        growth={"hp": 1.3, "atk": 0.9, "def": 1.3}
    ),
    Job(
        id="necromancer", name="死靈法師", desc="與亡魂締結契約，用生命能量換取關鍵一擊。", unlock_hint="Meta 商店解鎖",
        max_hp=40, atk=9, defense=1, speed=11, crit_rate=0.20, evasion=0.06, luck=0.06,
        starting_weapon="法師杖", starting_trinket="粗糙的靈魂石",
        starting_skills=["soul_blast"],
        passive_relics={"soul_collector": 1}, # 自帶靈魂收集器
        growth={"hp": 0.6, "atk": 1.5, "def": 0.6}
    ),
]

JOBS: Dict[str, Job] = {job.id: job for job in JOBS_LIST}

def _find_equipment(eq_list, name: str):
    """根據名稱尋找裝備，避免硬編碼 index"""
    if not name:
        return None
    for eq in eq_list:
        if eq.name == name or name in eq.name:
            return eq
    return None

def choose_starting_player(profile: Profile, name: str, *, rng=None) -> Player:
    print("=== 選擇職業 ===")
    print("（新的職業會隨著你深入地城或在 Meta 商店中逐步解鎖）\n")

    # 取其 .value 轉回字串比對
    available_ids = [job_enum.value for job_enum in profile.unlocked_jobs if job_enum.value in JOBS]
    if not available_ids:
        available_ids = ["warrior"]

    display_index = 1
    id_to_index = {}
    
    for job in JOBS_LIST:
        if job.id in available_ids:
            print(f"  {display_index}) {job.name:<4} | HP: {job.max_hp:<3} | ATK: {job.atk:<2} | DEF: {job.defense:<2}")
            print(f"     └ {job.desc}")
            id_to_index[str(display_index)] = job.id
            display_index += 1
        else:
            print(f"  -) [鎖定] ???")
            print(f"     └ 解鎖條件：{job.unlock_hint}")
            
    print(f"\n  R) 🎲 隨機選擇 (開局額外獲得 50 金幣與幸運加成)")

    valid = set(id_to_index.keys()) | {"r"}
    sel = ask_choice(
        f"> 選擇職業 (1-{len(available_ids)}，或 R 隨機，預設 1)：",
        valid=valid,
        default="1",
        remember_id="job_choice",
    ).lower()

    is_random = False
    if sel == "r":
        jid = (rng if rng is not None else random).choice(available_ids)
        is_random = True
        print(f"🎲 命運為你選擇了...")
    else:
        jid = id_to_index[sel]
        
    job = JOBS[jid]
    print(f"你選擇了職業：【{job.name}】\n")

    tc = profile.upgrades.talent_choices

    # 初始化玩家實例 (修正屬性名稱為 base_ 開頭對應 Player dataclass 定義)
    p = Player(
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
        talent_choices=tc,
    )

    p.growth_rates = job.growth

    # 1. 裝備發放 (標識符化)
    weapon = _find_equipment(BASIC_WEAPONS, job.starting_weapon)
    if weapon: p.equip(weapon)
    
    armor = _find_equipment(BASIC_ARMORS, job.starting_armor)
    if armor: p.equip(armor)
        
    trinket = _find_equipment(BASIC_TRINKETS, job.starting_trinket)
    if trinket: p.equip(trinket)

    # 7. 技能擴展性驗證
    try:
        from skills import SKILL_DATA
    except ImportError:
        SKILL_DATA = {}
        
    for sid in job.starting_skills:
        if SKILL_DATA:
            assert sid in SKILL_DATA, f"Skill ID '{sid}' not found in SKILL_DATA!"
        p.add_skill(sid)

    # 3. 注入職業專屬被動
    for relic_id, stacks in job.passive_relics.items():
        p.add_relic(relic_id, stacks)

    # 4. Meta 加成百分比化 (混合固定值與百分比)
    upgrades = profile.upgrades
    
    # 修正：針對 base_ 屬性做加成，而非唯讀的 property
    bonus_hp_pct = upgrades.max_hp * 0.01
    p.base_max_hp += upgrades.max_hp + int(job.max_hp * bonus_hp_pct)
    p.hp = p.base_max_hp
    
    bonus_atk_pct = upgrades.atk * 0.02
    p.base_atk += upgrades.atk + int(job.atk * bonus_atk_pct)
    
    bonus_def_pct = upgrades.defense * 0.02
    p.base_defense += upgrades.defense + int(job.defense * bonus_def_pct)
    
    p.potions += upgrades.potions

    # 【Bug 修復】套用 Meta 永久遺物時，因為資料結構改動，必須讀取 amount 而不是 level
    for relic_id, relic_data in profile.relics.items():
        if relic_data.amount > 0:
            p.add_relic(relic_id, relic_data.amount)

    # 6. 隨機選擇獎勵結算
    if is_random:
        p.gold += 50
        p.base_luck += 0.05  # 修正：改加在 base_luck 上
        try:
            from utils import _console
            _console.print("✨ [bold yellow]獲得隨機職業獎勵：金幣 +50，幸運值 +0.05！[/bold yellow]")
        except ImportError:
            print("✨ 獲得隨機職業獎勵：金幣 +50，幸運值 +0.05！")

    return p

