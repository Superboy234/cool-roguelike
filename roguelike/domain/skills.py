from __future__ import annotations
from .status_effect import (
    EFF_POISON, EFF_SPD_DOWN, EFF_DEF_DOWN, EFF_ATK_DOWN, 
    EFF_EVA_DOWN, EFF_CRT_RATE_UP, EFF_CRT_MULT_UP, EFF_REGEN, EFF_DISPEL
)

# 技能定義表：id -> 詳細設定
# 包含 ac_type 欄位對應 ac_types.py 的機制 (single, chain, charge, 複合技等, None)
SKILL_DATA = {
    # ==========================
    # 既有技能 (已更新 AC)
    # ==========================
    "power_strike": {
        "name": "強力一擊",
        "desc": "消耗 10% 最大 HP，對單體造成物理傷害（受防禦影響，會吃暴擊）。",
        "cooldown": 3,
        "type": "physical",
        "element": "physical",
        "target": "single",
        "ac_type": "charge",
        "power": {"stat": "atk", "mult": 2.0, "base": 0},
        "hp_cost_pct": 0.10,
        "armor_pen": 0.0,
        "hits": 1,
        "status_effects": []
    },
    "guard_break": {
        "name": "破甲斬",
        "desc": "幾乎無視防禦的斬擊，等效防禦大幅降低（會吃暴擊）。",
        "cooldown": 2,
        "type": "physical",
        "element": "physical",
        "target": "single",
        "ac_type": "charge_smash", # 蓄力後重擊破甲
        "power": {"stat": "atk", "mult": 1.0, "base": 0},
        "armor_pen": 0.8,
        "hits": 1,
        "status_effects": []
    },
    "double_slash": {
        "name": "連續斬擊",
        "desc": "連續攻擊兩次，各自約 75% 普攻傷害（每下都可以暴擊）。",
        "cooldown": 2,
        "type": "physical",
        "element": "physical",
        "target": "single",
        "ac_type": "double",
        "power": {"stat": "atk", "mult": 0.75, "base": 0},
        "hits": 2,
        "status_effects": []
    },
    "soul_blast": {
        "name": "亡魂衝擊",
        "desc": "釋放壓縮的亡魂能量，造成中等傷害並回復 50% 傷害量的生命。",
        "cooldown": 3,
        "type": "magical",
        "element": "shadow",
        "target": "single",
        "ac_type": "focus_strike", # 鎖定靈魂後猛擊
        "power": {"stat": "atk", "mult": 1.0, "base": 0},
        "armor_pen": 0.5,
        "lifesteal": 0.5,
        "hits": 1,
        "status_effects": []
    },
    "execute": {
        "name": "處決斬",
        "desc": "對低血量敵人造成極高傷害（HP < 30% 時傷害大幅提高）。",
        "cooldown": 3,
        "type": "physical",
        "element": "physical",
        "target": "single",
        "ac_type": "burst_mash", # 瘋狂連打爆發處決
        "power": {"stat": "atk", "mult": 0.9, "base": 0},
        "special": "execute",
        "hits": 1,
        "status_effects": []
    },
    "crippling_blow": {
        "name": "斷筋重擊",
        "desc": "造成中等傷害，並長時間降低此戰鬥中目標的速度與閃避。",
        "cooldown": 3,
        "type": "physical",
        "element": "physical",
        "target": "single",
        "ac_type": "intercept", # 精準攔截弱點
        "power": {"stat": "atk", "mult": 1.0, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_SPD_DOWN, "level": 1, "duration": 99, "chance": 1.0},
            {"target": "enemy", "effect": EFF_EVA_DOWN, "level": 1, "duration": 99, "chance": 1.0}
        ]
    },
    "battle_trance": {
        "name": "戰鬥冥想",
        "desc": "本回合不攻擊，永久提高自身暴擊率與暴擊傷害，並獲得再生效果。",
        "cooldown": 3,
        "type": "buff",
        "target": "self",
        "ac_type": "balance", # 維持內心平衡來獲得Buff
        "power": {"stat": "none", "mult": 0, "base": 0},
        "hits": 0,
        "status_effects": [
            {"target": "self", "effect": EFF_CRT_RATE_UP, "level": 1, "duration": 99, "chance": 1.0},
            {"target": "self", "effect": EFF_CRT_MULT_UP, "level": 1, "duration": 99, "chance": 1.0},
            {"target": "self", "effect": EFF_REGEN, "level": 1, "duration": 3, "chance": 1.0}
        ]
    },
    "holy_light": {
        "name": "聖光庇護",
        "desc": "賦予自身再生效果並淨化負面狀態，若目標為暗屬性則對其造成神聖傷害。",
        "cooldown": 4,
        "type": "magical",
        "element": "holy",
        "target": "self_and_enemy",
        "ac_type": None, # 純施法無須 QTE
        "power": {"stat": "atk", "mult": 1.5, "base": 0},
        "armor_pen": 0.5,
        "hits": 1,
        "status_effects": [
            {"target": "self", "effect": EFF_REGEN, "level": 2, "duration": 3, "chance": 1.0},
            {"target": "self", "effect": EFF_DISPEL, "level": 99, "duration": 1, "chance": 1.0}
        ]
    },
    "holy_smite": {
        "name": "聖光打擊",
        "desc": "以聖光打擊單體敵人，對暗屬性有額外傷害。",
        "cooldown": 3,
        "type": "magical",
        "element": "holy",
        "target": "single",
        "ac_type": "single",
        "power": {"stat": "atk", "mult": 1.3, "base": 0},
        "armor_pen": 0.5,
        "hits": 1,
        "status_effects": []
    },
    "fire_bolt": {
        "name": "火焰彈",
        "desc": "向單體拋出火球，造成火屬性傷害，並有機率降低其防禦。",
        "cooldown": 3,
        "type": "magical",
        "element": "fire",
        "target": "single",
        "ac_type": "focus", # 縮圈對焦火球
        "power": {"stat": "atk", "mult": 1.0, "base": 0},
        "armor_pen": 0.5,
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_DEF_DOWN, "level": 1, "duration": 3, "chance": 0.3}
        ]
    },
    "flame_wave": {
        "name": "烈焰衝擊",
        "desc": "對全體敵人釋放火焰衝擊，造成較低的火屬性群體傷害。",
        "cooldown": 4,
        "type": "magical",
        "element": "fire",
        "target": "all_enemies",
        "ac_type": "charge", # 蓄力全體衝擊
        "power": {"stat": "atk", "mult": 0.8, "base": 0},
        "hits": 1,
        "status_effects": []
    },
    "ice_lance": {
        "name": "冰矛刺擊",
        "desc": "以冰矛刺穿單體敵人，造成冰屬性傷害，並降低其速度。",
        "cooldown": 3,
        "type": "magical",
        "element": "ice",
        "target": "single",
        "ac_type": "path", # 畫出冰矛路徑
        "power": {"stat": "atk", "mult": 1.0, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_SPD_DOWN, "level": 1, "duration": 3, "chance": 1.0}
        ]
    },
    "frost_nova": {
        "name": "冰霜新星",
        "desc": "釋放冰霜衝擊波，對全體敵人造成少量冰屬性傷害並緩速。",
        "cooldown": 4,
        "type": "magical",
        "element": "ice",
        "target": "all_enemies",
        "ac_type": "mash", # 連打讓寒氣爆發
        "power": {"stat": "atk", "mult": 0.7, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_SPD_DOWN, "level": 1, "duration": 3, "chance": 1.0}
        ]
    },
    "shadow_bolt": {
        "name": "暗影箭",
        "desc": "向單體敵人射出暗影能量，造成暗屬性傷害，並削弱其攻擊力。",
        "cooldown": 3,
        "type": "magical",
        "element": "shadow",
        "target": "single",
        "ac_type": "intercept",
        "power": {"stat": "atk", "mult": 1.0, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_ATK_DOWN, "level": 1, "duration": 3, "chance": 1.0}
        ]
    },
    "shadow_storm": {
        "name": "暗影風暴",
        "desc": "暗影之力席捲戰場，對全體敵人造成少量暗屬性傷害並降低攻擊力。",
        "cooldown": 4,
        "type": "magical",
        "element": "shadow",
        "target": "all_enemies",
        "ac_type": "endurance_balance", # 極限耐力維持風暴
        "power": {"stat": "atk", "mult": 0.7, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_ATK_DOWN, "level": 1, "duration": 3, "chance": 1.0}
        ]
    },
    "toxic_dart": {
        "name": "劇毒飛刺",
        "desc": "對單體造成毒屬性傷害，賦予劇毒並腐蝕其防禦。",
        "cooldown": 3,
        "type": "physical",
        "element": "poison",
        "target": "single",
        "ac_type": "single",
        "power": {"stat": "atk", "mult": 1.0, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_DEF_DOWN, "level": 1, "duration": 3, "chance": 1.0},
            {"target": "enemy", "effect": EFF_POISON, "level": 1, "duration": 3, "chance": 1.0}
        ]
    },
    "poison_cloud": {
        "name": "毒霧擴散",
        "desc": "對全體敵人釋放毒霧，造成毒屬性傷害、附加劇毒並降低防禦。",
        "cooldown": 4,
        "type": "magical",
        "element": "poison",
        "target": "all_enemies",
        "ac_type": "cover", # 將戰場掩蓋在毒霧中
        "power": {"stat": "atk", "mult": 0.6, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_DEF_DOWN, "level": 1, "duration": 3, "chance": 1.0},
            {"target": "enemy", "effect": EFF_POISON, "level": 1, "duration": 3, "chance": 1.0}
        ]
    },
    "suicide": {
        "name": "自爆",
        "desc": "對全體造成自身當前 HP * 69 的毀滅性打擊，無視所有防禦（注：包含你自己）。",
        "cooldown": 0,
        "type": "physical",
        "element": "physical",
        "target": "all_enemies",
        "ac_type": None, # 自爆不需要 QTE
        "power": {"stat": "none", "mult": 0, "base": 0},
        "special": "suicide",
        "armor_pen": 1.0,
        "hits": 1,
        "status_effects": []
    },

    # ==========================
    # 全新技能 (高度利用複合 AC)
    # ==========================
    "swallow_return": {
        "name": "燕返",
        "desc": "傳說中的劍技，瞬間斬出三劍，必定能對單體造成致命打擊。",
        "cooldown": 4,
        "type": "physical",
        "element": "physical",
        "target": "single",
        "ac_type": "triple_strike",
        "power": {"stat": "atk", "mult": 0.6, "base": 0},
        "hits": 3,
        "status_effects": []
    },
    "phantom_dance": {
        "name": "幻影亂舞",
        "desc": "化身幻影穿梭敵陣，對全體敵人進行瘋狂的四段斬擊，使敵人無所遁形。",
        "cooldown": 5,
        "type": "physical",
        "element": "shadow",
        "target": "all_enemies",
        "ac_type": "phantom_dance",
        "power": {"stat": "atk", "mult": 0.5, "base": 0},
        "hits": 4,
        "status_effects": [
            {"target": "enemy", "effect": EFF_EVA_DOWN, "level": 1, "duration": 2, "chance": 0.5}
        ]
    },
    "meteor_strike": {
        "name": "隕石墜落",
        "desc": "召喚來自天際的隕石，對全體敵人造成毀滅性火屬性打擊並大幅破甲。",
        "cooldown": 6,
        "type": "magical",
        "element": "fire",
        "target": "all_enemies",
        "ac_type": "meteor_strike",
        "power": {"stat": "atk", "mult": 2.2, "base": 0},
        "armor_pen": 0.4,
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_DEF_DOWN, "level": 2, "duration": 3, "chance": 0.8}
        ]
    },
    "elemental_symphony": {
        "name": "元素交響曲",
        "desc": "融合四系魔法，對全體造成無屬性巨量魔法傷害，並隨機附加各種衰弱效果。",
        "cooldown": 7,
        "type": "magical",
        "element": "none",
        "target": "all_enemies",
        "ac_type": "elemental_symphony",
        "power": {"stat": "atk", "mult": 1.8, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_ATK_DOWN, "level": 1, "duration": 3, "chance": 0.7},
            {"target": "enemy", "effect": EFF_SPD_DOWN, "level": 1, "duration": 3, "chance": 0.7},
            {"target": "enemy", "effect": EFF_DEF_DOWN, "level": 1, "duration": 3, "chance": 0.7}
        ]
    },
    "stealth_assassinate": {
        "name": "潛行處決",
        "desc": "遁入陰影後鎖定死角，發出完全無視防禦的致命一擊。",
        "cooldown": 5,
        "type": "physical",
        "element": "shadow",
        "target": "single",
        "ac_type": "stealth_assassinate",
        "power": {"stat": "atk", "mult": 1.5, "base": 0},
        "armor_pen": 1.0, # 完全無視防禦
        "hits": 1,
        "special": "execute",
        "status_effects": []
    },
    "magical_overload": {
        "name": "魔力超載",
        "desc": "不顧自身安危強行超載魔力，對單體造成天文數字的魔法傷害，但會反噬自身 30% HP。",
        "cooldown": 5,
        "type": "magical",
        "element": "none",
        "target": "single",
        "ac_type": "magical_overload",
        "power": {"stat": "atk", "mult": 3.5, "base": 0},
        "hp_cost_pct": 0.30, # 極高反噬
        "hits": 1,
        "status_effects": []
    },
    "survival_instinct": {
        "name": "生存本能",
        "desc": "激發潛能，瞬間淨化自身所有負面狀態，並獲得極高的再生能力。",
        "cooldown": 6,
        "type": "buff",
        "target": "self",
        "ac_type": "survival_instinct",
        "power": {"stat": "none", "mult": 0, "base": 0},
        "hits": 0,
        "status_effects": [
            {"target": "self", "effect": EFF_DISPEL, "level": 99, "duration": 1, "chance": 1.0},
            {"target": "self", "effect": EFF_REGEN, "level": 3, "duration": 4, "chance": 1.0}
        ]
    },
    "omni_slash": {
        "name": "無明神風流",
        "desc": "以肉眼無法捕捉的速度對單體敵人進行高達 8 次的超高速連擊！",
        "cooldown": 6,
        "type": "physical",
        "element": "physical",
        "target": "single",
        "ac_type": "omni_slash",
        "power": {"stat": "atk", "mult": 0.35, "base": 0}, # 單下痛點低，但8連擊
        "hits": 8,
        "status_effects": []
    },
    "hard_cover_stance": {
        "name": "絕境掩護",
        "desc": "在絕境中尋找掩護，大幅減免即將到來的傷害，並給予自身恢復與速度提升。",
        "cooldown": 4,
        "type": "buff",
        "target": "self",
        "ac_type": "hard_cover",
        "power": {"stat": "none", "mult": 0, "base": 0},
        "hits": 0,
        "status_effects": [
            {"target": "self", "effect": EFF_REGEN, "level": 2, "duration": 3, "chance": 1.0},
            # 因缺乏防禦提升 Buff，這裡設計用淨化與補血代替掩護的喘息空間
            {"target": "self", "effect": EFF_DISPEL, "level": 99, "duration": 1, "chance": 1.0}
        ]
    },
    "rhythmic_slashes": {
        "name": "節奏劍舞",
        "desc": "像舞蹈般對全體敵人進行 6 次輕盈但致命的斬擊，讓他們在節奏中敗亡。",
        "cooldown": 5,
        "type": "physical",
        "element": "physical",
        "target": "all_enemies",
        "ac_type": "rhythmic_slashes",
        "power": {"stat": "atk", "mult": 0.4, "base": 0},
        "hits": 6,
        "status_effects": []
    },
    "wild_charge_attack": {
        "name": "狂野突進",
        "desc": "不顧一切地向前衝撞單體敵人，造成大量物理傷害並將其嚴重撞暈（降速）。",
        "cooldown": 3,
        "type": "physical",
        "element": "physical",
        "target": "single",
        "ac_type": "wild_charge",
        "power": {"stat": "atk", "mult": 1.6, "base": 0},
        "hits": 1,
        "status_effects": [
            {"target": "enemy", "effect": EFF_SPD_DOWN, "level": 2, "duration": 3, "chance": 1.0}
        ]
    }
}

