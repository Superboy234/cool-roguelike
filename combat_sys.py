# combat_demo_ac.py
# 回合制戰鬥（AC 測試用）
# - 你的攻擊 AC、你的防禦 AC、敵人的攻擊 AC 都可「隨機」或用「簡易選單」一次選定
# - 防禦倍率 < 0 視為反彈；內建反彈上限 reflect_cap=0.25（25%）

import random
from typing import Dict, Any, List, Tuple
from ac_types import run_ac
from roguelike.domain.combat_rules import (
    ATK_MULT, CHARGE_MULT, MASH_MULT, DEF_MULT_PARRY, DEF_MULT_SINGLE, base_damage,
)

# ---- 預設區段（對齊 timing_bar / run_ac）----
DEFAULT_ZONES = [
    ("perfect", 30.0, (255,236,120)),
    ("great",   70.0, (100,220,180)),
    ("good",   120.0, (120,160,240)),
    # miss 由 timing_bar 自動補 ∞
]

# ---- 攻擊倍率（single/double/chain 用；charge/mash 另有自己的表）----

# ---- 其它 AC 的分級倍率 ----

# ---- 防禦倍率（<0 表示反彈；有上限 reflect_cap 套在實作）----
# 建議：完美最多 -0.25，其它更低或不反彈

# ---- AC 參數（可覆蓋）----
AC_ATTACK = {"freq_hz": 0.85, "length": 25}
AC_DODGE  = {"freq_hz": 0.65, "length": 25}

# ---- 可選清單 ----
ATTACK_POOL  = ["single", "double", "chain", "charge", "mash"]
DEFENSE_POOL = ["parry", "single"]

# ----------------- 小工具 -----------------
def simple_menu(title: str, options: List[str]) -> str:
    print(f"\n[選單] {title}")
    for i, o in enumerate(options, 1):
        print(f"  {i}. {o}")
    while True:
        s = input("請輸入數字：").strip()
        if s.isdigit() and 1 <= int(s) <= len(options):
            return options[int(s)-1]
        print("輸入錯誤，請重試。")

def attack_with_ac(ac_type: str, atk: int, target_def: int,
                   atk_mult_map: Dict[str,float], ac_params: Dict[str,Any]) -> Dict[str,Any]:
    """回傳 {dmg, mult, detail}；mult 已整合各 AC 類型"""
    raw = base_damage(atk, target_def)
    if ac_type in ("single", "double", "chain"):
        res = run_ac(ac=ac_type, mult_map=atk_mult_map,
                     ac_params=dict({"prompt": f"[攻擊] {ac_type}"}, **ac_params),
                     zones=DEFAULT_ZONES)
        mult = res.get("mult", res.get("total_mult", 1.0))
        dmg = max(0, round(raw * mult))
        return {"dmg": dmg, "mult": mult, "detail": res}
    elif ac_type == "charge":
        res = run_ac(ac="charge", ac_params=dict({"prompt":"[攻擊] 蓄力"}, **ac_params))
        mult = CHARGE_MULT.get(res["rating"], 0.0)
        dmg = max(0, round(raw * mult))
        return {"dmg": dmg, "mult": mult, "detail": res}
    elif ac_type == "mash":
        res = run_ac(ac="mash", ac_params=dict({"prompt":"[攻擊] 連打"}, **ac_params))
        mult = {"perfect": 1.25, "great": 1.05, "good": 0.90, "miss": 0.50}.get(res["rating"], 0.5)
        dmg = max(0, round(raw * mult))
        return {"dmg": dmg, "mult": mult, "detail": res}
    else:
        raise ValueError(f"Unknown attack AC: {ac_type}")

def defend_with_ac(def_type: str, incoming_atk: int, player_def: int,
                   parry_mult_map: Dict[str,float], single_mult_map: Dict[str,float],
                   ac_params: Dict[str,Any], *, reflect_cap: float = 0.25) -> Dict[str,Any]:
    """
    回傳：
      - taken: 玩家實際受傷
      - reflect: 反彈給敵人的傷害（防禦倍率<0 時），受 reflect_cap 限制（預設 25%）
      - mult: 這次防禦倍率（若為負則代表原始倍率，未截頂；實際反彈比例於 reflect_ratio）
    """
    raw = base_damage(incoming_atk, player_def)
    if def_type == "parry":
        res = run_ac(ac="parry", ac_params=dict({"prompt":"[防禦] 招架"}, **ac_params))
        rating = res["rating"]
        m = parry_mult_map.get(rating, 1.0)
    elif def_type == "single":
        res = run_ac(ac="single", mult_map=single_mult_map,
                     ac_params=dict({"prompt":"[防禦] 閃避"}, **ac_params))
        m = res["total_mult"]
    else:
        raise ValueError(f"Unknown defense AC: {def_type}")

    if m < 0:  # 反彈
        reflect_ratio = min(abs(m), reflect_cap)
        return {
            "taken": 0,
            "reflect": max(0, round(raw * reflect_ratio)),
            "mult": m, "reflect_ratio": reflect_ratio,
            "detail": res
        }
    else:
        return {"taken": max(0, round(raw * m)), "reflect": 0, "mult": m, "detail": res}

# ----------------- 主示範 -----------------
def demo(
    # 基礎數值
    player_hp=60, player_atk=12, player_def=3,
    enemy_hp=55, enemy_atk=10, enemy_def=2,
    # 選擇模式："random"（預設每回合隨機） / "menu"（開局一次簡易選單） / 直接給固定字串
    player_attack_ac: str = "random",   # "random" | "menu" | "single"/"double"/"chain"/"charge"/"mash"
    player_defense_ac: str = "random",  # "random" | "menu" | "parry"/"single"
    enemy_attack_sel: str = "random",   # 一般維持隨機；也可 "menu" 做測試
    # 可覆蓋倍率/區段/手感
    zones=DEFAULT_ZONES,
    atk_mult=ATK_MULT,
    def_mult_parry=DEF_MULT_PARRY,
    def_mult_single=DEF_MULT_SINGLE,
    ac_attack=AC_ATTACK,
    ac_dodge=AC_DODGE,
    # 反彈上限（25%）
    reflect_cap: float = 0.25,
    # 其它
    attack_pool: List[str] = ATTACK_POOL,
    defense_pool: List[str] = DEFENSE_POOL,
    seed: int | None = None,
    rounds_cap: int = 9999,
):
    """
    - 若選擇模式為 "random"：每回合重新隨機 AC。
    - 若選擇模式為 "menu"：開局用簡易選單各選一次，整場固定。
    - 也可直接傳固定字串（如 "chain"、"parry"）做穩定實驗。
    """
    if seed is not None:
        random.seed(seed)

    # --- 處理選單固定值（menu 模式） ---
    p_atk_fixed = None
    p_def_fixed = None
    e_atk_fixed = None
    if player_attack_ac == "menu":
        p_atk_fixed = simple_menu("選擇『你的攻擊 AC』", attack_pool)
    elif player_attack_ac in attack_pool:
        p_atk_fixed = player_attack_ac

    if player_defense_ac == "menu":
        p_def_fixed = simple_menu("選擇『你的防禦 AC』", defense_pool)
    elif player_defense_ac in defense_pool:
        p_def_fixed = player_defense_ac

    if enemy_attack_sel == "menu":
        e_atk_fixed = simple_menu("選擇『敵人的攻擊 AC』", attack_pool)
    elif enemy_attack_sel in attack_pool:
        e_atk_fixed = enemy_attack_sel

    p_hp, e_hp = int(player_hp), int(enemy_hp)
    rnd = 0

    print("=== Combat Demo (AC 測試) ===")
    print(f"你 HP={p_hp}  敵 HP={e_hp}")
    while p_hp > 0 and e_hp > 0 and rnd < rounds_cap:
        rnd += 1
        print(f"\n-- 回合 {rnd} --")
        print(f"[狀態] 你 HP={p_hp}  敵 HP={e_hp}")

        # ---- 你的回合：攻擊 AC 選擇 ----
        if p_atk_fixed:
            atk_ac = p_atk_fixed
        else:
            atk_ac = random.choice(attack_pool)  # random / default
        atk_out = attack_with_ac(atk_ac, player_atk, enemy_def, atk_mult, ac_attack)
        e_hp = max(0, e_hp - atk_out["dmg"])
        print(f"你攻擊({atk_ac}) → mult={atk_out['mult']:.2f} → 造成 {atk_out['dmg']} 傷害。敵HP={e_hp}")
        if e_hp <= 0:
            break

        # ---- 敵人的回合：敵攻 AC + 你的防禦 AC 選擇 ----
        enemy_ac = e_atk_fixed or random.choice(attack_pool)
        def_ac = p_def_fixed or random.choice(defense_pool)
        def_out = defend_with_ac(def_ac, enemy_atk, player_def,
                                 def_mult_parry, def_mult_single, ac_dodge,
                                 reflect_cap=reflect_cap)
        # 傷害結算（注意：防禦計算用 raw=base_damage(incoming, player_def)，與敵攻 AC 的 mult 無關）
        p_hp = max(0, p_hp - def_out["taken"])
        e_hp = max(0, e_hp - def_out["reflect"])
        ref_txt = f"（反彈 {def_out['reflect']}！上限 {int(reflect_cap*100)}%）" if def_out["reflect"]>0 else ""
        print(f"敵方攻擊({enemy_ac}) → 你防禦({def_ac}) mult={def_out['mult']:.2f} "
              f"→ 你受傷 {def_out['taken']}。{ref_txt}  狀態：你HP={p_hp}  敵HP={e_hp}")

    winner = "player" if e_hp <= 0 and p_hp > 0 else ("enemy" if p_hp <= 0 and e_hp > 0 else "draw")
    print("\n=== 結果 ===")
    print(f"Winner: {winner.upper()} | 你HP={p_hp}  敵HP={e_hp}  回合數={rnd}")

# 直接執行：預設全隨機、反彈上限 25%
if __name__ == "__main__":
    demo()
    