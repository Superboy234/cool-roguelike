from typing import Dict, Any

# ==============================================================================
# 究極天賦系統資料庫 (Data-driven Talents)
#
# requirements 欄位說明 (預設獲得後自動上鎖，不再需要用 none_of 鎖自己):
#   - repeat: 是否可重複獲取 (已全數移除，但底層邏輯仍支援)
#   - all_of: 必須擁有列表內「所有」天賦 (前置條件)
#   - any_of: 滿足列表內「其一」即可 (分支條件)
#   - none_of: 互鎖機制，擁有列表內任何天賦則無法解鎖 (如冰火互斥)
# 
# effects 欄位說明:
#   - type: 效果種類 (stat_add 加法, stat_mult 乘法, stat_exp 指數, add_flag 機制)
#   - stat: 作用的屬性名稱 (對應 Player 的屬性)
#   - value: 數值
#   - flag: 機制標籤名 (供戰鬥腳本等外部系統判定)
# ==============================================================================

TALENT_DATA: Dict[str, Dict[str, Any]] = {
    # ==========================================
    # 核心基礎屬性 (HP, ATK, DEF) - 完整 I~III 階
    # ==========================================
    "t_hp_1": {
        "name": "生命鍛鍊 I", "desc": "最大生命值 +10", "weight": 100,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "max_hp", "value": 10}]
    },
    "t_hp_2": {
        "name": "生命鍛鍊 II", "desc": "最大生命值 +20", "weight": 80,
        "requirements": {"all_of": ["t_hp_1"]},
        "effects": [{"type": "stat_add", "stat": "max_hp", "value": 20}]
    },
    "t_hp_3": {
        "name": "生命鍛鍊 III", "desc": "最大生命值 +35", "weight": 50,
        "requirements": {"all_of": ["t_hp_2"]},
        "effects": [{"type": "stat_add", "stat": "max_hp", "value": 35}]
    },
    
    "t_atk_1": {
        "name": "力量打磨 I", "desc": "基礎攻擊力 +2", "weight": 100,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "atk", "value": 2}]
    },
    "t_atk_2": {
        "name": "力量打磨 II", "desc": "基礎攻擊力 +3", "weight": 80,
        "requirements": {"all_of": ["t_atk_1"]},
        "effects": [{"type": "stat_add", "stat": "atk", "value": 3}]
    },
    "t_atk_3": {
        "name": "力量打磨 III", "desc": "基礎攻擊力 +5", "weight": 50,
        "requirements": {"all_of": ["t_atk_2"]},
        "effects": [{"type": "stat_add", "stat": "atk", "value": 5}]
    },

    "t_def_1": {
        "name": "護甲適應 I", "desc": "防禦力 +1", "weight": 100,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "defense", "value": 1}]
    },
    "t_def_2": {
        "name": "護甲適應 II", "desc": "防禦力 +2", "weight": 80,
        "requirements": {"all_of": ["t_def_1"]},
        "effects": [{"type": "stat_add", "stat": "defense", "value": 2}]
    },
    "t_def_3": {
        "name": "護甲適應 III", "desc": "防禦力 +3", "weight": 50,
        "requirements": {"all_of": ["t_def_2"]},
        "effects": [{"type": "stat_add", "stat": "defense", "value": 3}]
    },

    # ==========================================
    # 機動與技巧 (SPD, EVA, CRIT, CRIT_MULT)
    # ==========================================
    "t_spd_1": {
        "name": "迅捷步伐 I", "desc": "速度 +1", "weight": 100,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "speed", "value": 1}]
    },
    "t_spd_2": {
        "name": "迅捷步伐 II", "desc": "速度 +2", "weight": 80,
        "requirements": {"all_of": ["t_spd_1"]},
        "effects": [{"type": "stat_add", "stat": "speed", "value": 2}]
    },
    "t_spd_3": {
        "name": "迅捷步伐 III", "desc": "速度 +3", "weight": 50,
        "requirements": {"all_of": ["t_spd_2"]},
        "effects": [{"type": "stat_add", "stat": "speed", "value": 3}]
    },

    "t_eva_1": {
        "name": "直覺閃躲 I", "desc": "閃避率 +3%", "weight": 90,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "evasion", "value": 0.03}]
    },
    "t_eva_2": {
        "name": "直覺閃躲 II", "desc": "閃避率 +4%", "weight": 70,
        "requirements": {"all_of": ["t_eva_1"]},
        "effects": [{"type": "stat_add", "stat": "evasion", "value": 0.04}]
    },
    "t_eva_3": {
        "name": "直覺閃躲 III", "desc": "閃避率 +5%", "weight": 40,
        "requirements": {"all_of": ["t_eva_2"]},
        "effects": [{"type": "stat_add", "stat": "evasion", "value": 0.05}]
    },

    "t_crit_1": {
        "name": "致命直覺 I", "desc": "暴擊率 +3%", "weight": 90,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "crit_rate", "value": 0.03}]
    },
    "t_crit_2": {
        "name": "致命直覺 II", "desc": "暴擊率 +4%", "weight": 70,
        "requirements": {"all_of": ["t_crit_1"]},
        "effects": [{"type": "stat_add", "stat": "crit_rate", "value": 0.04}]
    },
    "t_crit_3": {
        "name": "致命直覺 III", "desc": "暴擊率 +5%", "weight": 40,
        "requirements": {"all_of": ["t_crit_2"]},
        "effects": [{"type": "stat_add", "stat": "crit_rate", "value": 0.05}]
    },

    "t_critd_1": {
        "name": "殘忍打擊 I", "desc": "暴擊傷害倍率 +0.2", "weight": 90,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "crit_mult", "value": 0.2}]
    },
    "t_critd_2": {
        "name": "殘忍打擊 II", "desc": "暴擊傷害倍率 +0.3", "weight": 70,
        "requirements": {"all_of": ["t_critd_1"]},
        "effects": [{"type": "stat_add", "stat": "crit_mult", "value": 0.3}]
    },
    "t_critd_3": {
        "name": "殘忍打擊 III", "desc": "暴擊傷害倍率 +0.5", "weight": 40,
        "requirements": {"all_of": ["t_critd_2"]},
        "effects": [{"type": "stat_add", "stat": "crit_mult", "value": 0.5}]
    },

    # ==========================================
    # 資源與幸運 (LUCK, EXP, COIN, DROP)
    # ==========================================
    "t_luck_1": {
        "name": "命運偏愛 I", "desc": "幸運值 +0.05", "weight": 80,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "luck", "value": 0.05}]
    },
    "t_luck_2": {
        "name": "命運偏愛 II", "desc": "幸運值 +0.08", "weight": 60,
        "requirements": {"all_of": ["t_luck_1"]},
        "effects": [{"type": "stat_add", "stat": "luck", "value": 0.08}]
    },
    "t_luck_3": {
        "name": "命運偏愛 III", "desc": "幸運值 +0.12", "weight": 30,
        "requirements": {"all_of": ["t_luck_2"]},
        "effects": [{"type": "stat_add", "stat": "luck", "value": 0.12}]
    },

    "t_exp_1": {
        "name": "學者之智 I", "desc": "獲得經驗值增加 15%", "weight": 80,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "exp_boost", "value": 0.15}]
    },
    "t_exp_2": {
        "name": "學者之智 II", "desc": "獲得經驗值再增加 20%", "weight": 50,
        "requirements": {"all_of": ["t_exp_1"]},
        "effects": [{"type": "stat_add", "stat": "exp_boost", "value": 0.20}]
    },

    "t_coin_1": {
        "name": "貪婪之心 I", "desc": "獲得金幣增加 15%", "weight": 80,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "coin_boost", "value": 0.15}]
    },
    "t_coin_2": {
        "name": "貪婪之心 II", "desc": "獲得金幣再增加 20%", "weight": 50,
        "requirements": {"all_of": ["t_coin_1"]},
        "effects": [{"type": "stat_add", "stat": "coin_boost", "value": 0.20}]
    },

    "t_drop_1": {
        "name": "尋寶直覺 I", "desc": "裝備/道具掉落率提升 10%", "weight": 70,
        "requirements": {},
        "effects": [{"type": "stat_add", "stat": "itemdrop_rate", "value": 0.10}]
    },
    "t_drop_2": {
        "name": "尋寶直覺 II", "desc": "裝備/道具掉落率再提升 15%", "weight": 40,
        "requirements": {"all_of": ["t_drop_1"]},
        "effects": [{"type": "stat_add", "stat": "itemdrop_rate", "value": 0.15}]
    },

    # ==========================================
    # 進階：複合型天賦 (多前置、改變乘區或賦予強大機制)
    # ==========================================
    "t_juggernaut": {
        "name": "巨神兵 (複合)",
        "desc": "【需求：生命 III, 護甲 III】HP與防禦倍率皆 +20%，並獲得反傷 5",
        "weight": 20,
        "requirements": {"all_of": ["t_hp_3", "t_def_3"]},
        "effects": [
            {"type": "stat_mult", "stat": "max_hp", "value": 1.20},
            {"type": "stat_mult", "stat": "defense", "value": 1.20},
            {"type": "stat_add", "stat": "thorns", "value": 5}
        ]
    },
    "t_glass_cannon": {
        "name": "玻璃大砲 (複合)",
        "desc": "【需求：力量 III, 暴擊 II】攻擊力倍率 +40%，最大生命值倍率減半！",
        "weight": 20,
        "requirements": {
            "all_of": ["t_atk_3", "t_crit_2"],
            "none_of": ["t_juggernaut"]  # 互斥
        },
        "effects": [
            {"type": "stat_mult", "stat": "atk", "value": 1.40},
            {"type": "stat_mult", "stat": "max_hp", "value": 0.50}
        ]
    },
    "t_assassin_instinct": {
        "name": "刺客本能 (複合)",
        "desc": "【需求：速度 II, 閃躲 II, 殘忍 II】暴擊倍率與閃避大幅提升，解鎖「殘影反擊」",
        "weight": 20,
        "requirements": {"all_of": ["t_spd_2", "t_eva_2", "t_critd_2"]},
        "effects": [
            {"type": "stat_mult", "stat": "crit_mult", "value": 1.20},
            {"type": "stat_mult", "stat": "evasion", "value": 1.30},
            {"type": "add_flag", "flag": "dodge_counter"}
        ]
    },
    "t_vampire_lord": {
        "name": "血族領主 (複合)",
        "desc": "【需求：力量 II, 生命 II】解鎖「攻擊吸血」，造成傷害時微幅治癒自身",
        "weight": 25,
        "requirements": {"all_of": ["t_atk_2", "t_hp_2"]},
        "effects": [{"type": "add_flag", "flag": "lifesteal_attacks"}]
    },
    "t_treasure_hunter": {
        "name": "神鬼獵人 (複合)",
        "desc": "【需求：命運 II, 貪婪 II, 尋寶 II】你的幸運獲得指數級成長 (^1.1)，並解鎖「奇蹟生還」",
        "weight": 15,
        "requirements": {"all_of": ["t_luck_2", "t_coin_2", "t_drop_2"]},
        "effects": [
            {"type": "stat_exp", "stat": "luck", "value": 1.10},
            {"type": "add_flag", "flag": "survive_lethal"}
        ]
    },
    
    # ==========================================
    # 特殊機制互鎖分支 (如元素附魔)
    # ==========================================
    "t_fire_imbued": {
        "name": "烈火附魔 (分支)",
        "desc": "【需求：力量 II】物理攻擊附加火屬性與燃燒機制 (與寒冰互斥)",
        "weight": 30,
        "requirements": {"all_of": ["t_atk_2"], "none_of": ["t_ice_imbued"]},
        "effects": [{"type": "add_flag", "flag": "fire_imbued"}]
    },
    "t_ice_imbued": {
        "name": "寒冰附魔 (分支)",
        "desc": "【需求：力量 II】物理攻擊附加冰屬性與緩速機制 (與烈火互斥)",
        "weight": 30,
        "requirements": {"all_of": ["t_atk_2"], "none_of": ["t_fire_imbued"]},
        "effects": [{"type": "add_flag", "flag": "ice_imbued"}]
    }
}