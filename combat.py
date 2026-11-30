from __future__ import annotations
from roguelike.ui.battle_events import format_event, get_effect_display

import random
from typing import Tuple, List, Optional, Dict, Any, Callable

from ac_types import run_ac
from roguelike.domain.combat_rules import ATK_MULT
from utils import print_bar, ask_choice, combat_text, render_exp_bar, colored_print
from player import Player
from enemies import Enemy
from skills import SKILL_DATA

from roguelike.domain.status_effect import get_eff_stat, EFFECTS_DB
from roguelike.domain import elements as elem_sys
from terminal_utils import print_divider, get_colored_text

_LAST_SKILL_ID: Optional[str] = None

BEHAVIOR_HINT = {
    "normal": "普通：大多是一般攻擊，偶爾會有小變化。",
    "berserk": "狂暴：血量越少越痛，後期傷害爆炸。",
    "poison": "劇毒：攻擊會附加中毒狀態，拖越久越危險。",
    "crippler": "致殘：攻擊會破壞你的速度與閃避。",
    "caster": "施法者：會放火球、補血等技能，不一定每回合都打你。",
}

KIND_HINT = {
    "normal": "雜兵：數量最多，沒有特別誇張的能力。",
    "elite": "菁英：比一般怪更硬、更痛，獎勵也較好。",
    "boss": "頭目：危險度極高，行為多變，是樓層的守關者。",
}

from roguelike.domain.battle import BattleEngine, Action

def _choose_skill_paginated(player: Player) -> Optional[str]:
    global _LAST_SKILL_ID
    if not player.skills:
        combat_text("你還沒有學會任何技能。", "warn")
        return None

    page = 0
    per_page = 5
    total_pages = (len(player.skills) - 1) // per_page + 1

    while True:
        start = page * per_page
        end = min(start + per_page, len(player.skills))
        
        print(f"\n--- 可用技能 (頁數 {page+1}/{total_pages}) ---")
        for i in range(start, end):
            sid = player.skills[i]
            data = SKILL_DATA.get(sid, {"name": sid, "desc": "", "cooldown": 0})
            cd_max = int(data.get("cooldown", 0))
            cd_cur = int(player.skill_cd.get(sid, 0))
            cd_txt = f"(CD {cd_cur}/{cd_max})" if cd_max else ""
            
            elem_color = elem_sys.get_element_color(data.get("element", "physical"))
            elem_icon = elem_sys.get_element_icon(data.get("element", "physical"))
            skill_name_col = get_colored_text(f"{elem_icon} {data['name']}", elem_color)
            
            print(f"  {i+1}) {skill_name_col} {cd_txt} —— {data.get('desc', '')}")
            
        opts = "\n> 選擇技能編號"
        if total_pages > 1:
            opts += " (輸入 'n' 下一頁, 'p' 上一頁)"
        opts += "，直接 Enter 使用上次，或輸入 'q' 取消返回："
        
        raw = input(opts).strip().lower()

        if raw == 'q':
            return None

        if raw == "":
            if _LAST_SKILL_ID and _LAST_SKILL_ID in player.skills:
                return _LAST_SKILL_ID
            return player.skills[0]
            
        if raw == 'n' and page < total_pages - 1:
            page += 1
            continue
        if raw == 'p' and page > 0:
            page -= 1
            continue

        if not raw.isdigit():
            combat_text("輸入無效。", "warn")
            continue
            
        idx = int(raw)
        if 1 <= idx <= len(player.skills):
            return player.skills[idx - 1]
        else:
            combat_text("沒有這個技能。", "warn")


def _print_player_analysis(player: Player) -> None:
    combat_text("── 分析：玩家 ──", "info")
    print(f"名稱   : {player.name}")
    print(f"等級   : {player.level}")
    render_exp_bar(player)
    print(f"HP     : {player.hp}/{player.max_hp}")
    
    e_atk = get_eff_stat(player, "atk", player.atk)
    e_def = get_eff_stat(player, "defense", player.defense)
    e_spd = get_eff_stat(player, "speed", player.speed)
    e_crt = get_eff_stat(player, "crit_rate", player.crit_rate)
    
    print(f"ATK    : {int(e_atk)}   DEF {int(e_def)}   SPD {int(e_spd)}")
    print(f"暴擊率 : {int(e_crt * 100)}%  倍率 x{player.crit_mult:.1f}")
    print(f"閃避   : 約 {int(player.evasion * 100)}%  幸運 {player.luck:.2f}")
    print(f"反傷   : {player.thorns}")
    print(f"藥水   : {player.potions}")
    
    if hasattr(player, "active_effects") and player.active_effects:
        eff_strs = [f"{get_effect_display(k)}(Lv.{v['level']}/{v['duration']}回)" for k, v in player.active_effects.items()]
        print(f"狀態   : {', '.join(eff_strs)}")


def _analyze(enemies: List[Enemy], player: Optional[Player] = None) -> None:
    alive = [e for e in enemies if e.is_alive()]
    if not alive and not player:
        combat_text("目前沒有存活的敵人。", "info")
        return

    target_enemy: Optional[Enemy] = None

    if player is not None:
        print("分析目標：")
        print("  0) 玩家（自己）")
        for idx, e in enumerate(alive, start=1):
            e_col = get_colored_text(e.name, elem_sys.get_element_color(e.element))
            print(f"  {idx}) {e_col}")
        while True:
            s = input("> 選擇分析對象編號（'q' 返回）：").strip().lower()
            if s == 'q': return
            if not s.isdigit():
                combat_text("請輸入數字。", "warn")
                continue
            i = int(s)
            if i == 0:
                _print_player_analysis(player)
                return
            if 1 <= i <= len(alive):
                target_enemy = alive[i - 1]
                break
            combat_text("沒有這個目標。", "warn")
    else:
        if len(alive) == 1:
            target_enemy = alive[0]
        else:
            for idx, e in enumerate(alive, start=1):
                e_col = get_colored_text(e.name, elem_sys.get_element_color(e.element))
                print(f"  {idx}) {e_col}")
            while True:
                s = input("> 分析哪一隻？（輸入編號，'q' 返回）：").strip().lower()
                if s == 'q': return
                if not s.isdigit(): continue
                i = int(s)
                if 1 <= i <= len(alive):
                    target_enemy = alive[i - 1]
                    break

    if not target_enemy: return

    e = target_enemy
    e_atk = get_eff_stat(e, "atk", e.atk)
    e_def = get_eff_stat(e, "defense", e.defense)
    e_spd = get_eff_stat(e, "speed", e.speed)

    e_name_col = get_colored_text(e.name, elem_sys.get_element_color(e.element))
    elem_hint = elem_sys.get_element_hint(e.element)

    combat_text("── 分析：敵人 ──", "info")
    print(f"名稱   : {e_name_col}")
    print(f"類型   : {e.kind} / {e.behavior} / {e.element}")
    print(f"HP     : {e.hp}/{e.max_hp}")
    print(f"ATK    : {int(e_atk)}   DEF {int(e_def)}")
    print(f"速度   : {int(e_spd)}   閃避約 {int(e.evasion * 100)}%")
    
    if hasattr(e, "active_effects") and e.active_effects:
        eff_strs = [f"{get_effect_display(k)}(Lv.{v['level']}/{v['duration']}回)" for k, v in e.active_effects.items()]
        print(f"狀態   : {', '.join(eff_strs)}")
        
    if KIND_HINT.get(e.kind): print("類型：", KIND_HINT.get(e.kind))
    if BEHAVIOR_HINT.get(e.behavior): print("行為：", BEHAVIOR_HINT.get(e.behavior))
    if elem_hint: print("元素：", elem_hint)



def check_survival_mechanics(player):
    engine = BattleEngine(player, [], rng=random)
    result = engine.check_survival_mechanics(player)
    for event in engine.drain_events():
        combat_text(*format_event(event))
    return result


def battle(player, enemies, can_escape=True, *, rng=None, engine=None):
    global _LAST_SKILL_ID
    engine = engine if engine is not None else BattleEngine(player, enemies, can_escape, rng=rng if rng is not None else random)
    def show_events():
        for event in engine.drain_events():
            combat_text(*format_event(event))
    try:
        colored_print("你遇到了 " + ", ".join(e.name for e in enemies) + "！")
        while not engine.outcome:
            engine.begin_turn()
            show_events()
            if engine.outcome:
                break
            print_bar("你 HP", player.hp, player.max_hp)
            alive = [(i, e) for i, e in enumerate(enemies) if e.is_alive()]
            for display, (_, enemy) in enumerate(alive, 1):
                print_bar(f"{display}) {enemy.name} HP", enemy.hp, enemy.max_hp)
            print("[A] 攻擊 [S] 技能 [D] 防禦 [H] 藥水 [I] 分析" + (" [R] 逃跑" if can_escape else ""))
            command = ask_choice("> ", valid={"a", "s", "d", "h", "i"} | ({"r"} if can_escape else set()), default="a")
            if command == "i":
                _analyze(enemies, player)
                continue
            skill = _choose_skill_paginated(player) if command == "s" else None
            if command == "s" and not skill:
                continue
            if skill and player.skill_cd.get(skill, 0):
                combat_text("技能仍在冷卻中。", "warn")
                continue
            target = None
            needs_target = command == "a" or (skill and SKILL_DATA[skill].get("target", "single") in ("single", "self_and_enemy"))
            if needs_target:
                if len(alive) == 1:
                    target = alive[0][0]
                else:
                    selected = input(f"目標 1–{len(alive)}（Q 返回）> ").strip().lower() or "1"
                    if not selected.isascii() or not selected.isdigit() or not 1 <= int(selected) <= len(alive):
                        continue
                    target = alive[int(selected)-1][0]
            action = Action({"a":"attack","s":"skill","d":"defend","h":"potion","r":"escape"}[command], target, skill)
            qte_type = engine.required_qte(action)
            if qte_type:
                hz = max(.4, .85 - get_eff_stat(player, "speed", player.speed) * .01)
                qte = run_ac(ac=qte_type, rng=engine.rng, ac_params={"prompt":"抓準時機！", "freq_hz":hz},
                             **({"mult_map":ATK_MULT} if command == "a" else {}))
                action = Action(action.kind, target, skill, qte)
            if not engine.act(action):
                combat_text("此行動目前無法使用。", "warn")
            _LAST_SKILL_ID = engine.last_skill_id
            show_events()
        combat_text("你擊敗了敵人！" if engine.outcome == "win" else "你倒下了……" if engine.outcome == "lose" else "已離開戰鬥。")
        return engine.outcome
    finally:
        engine.close()
