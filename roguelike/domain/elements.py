from __future__ import annotations
from typing import Dict, Any

# 元素基礎資料：包含圖示、顏色與提示
ELEMENT_DATA: Dict[str, Dict[str, str]] = {
    "physical": {"icon": "⚔", "color": "white", "desc": "物理：沒有明顯相剋。"},
    "fire": {"icon": "🔥", "color": "red", "desc": "火：對冰系特別有效，怕冰。"},
    "ice": {"icon": "❄", "color": "cyan", "desc": "冰：對火系特別有效，怕火。"},
    "poison": {"icon": "☠", "color": "green", "desc": "毒：持續傷害，對聖 / 物理系稍有加成。"},
    "holy": {"icon": "✚", "color": "yellow", "desc": "聖：對暗影特別有效，怕暗。"},
    "shadow": {"icon": "☾", "color": "magenta", "desc": "暗：對聖光特別有效，也擅長偷襲。"},
}

# 屬性相剋倍率表 (攻擊方 -> 防禦方 -> 倍率)
# 如果沒有列出，預設倍率為 1.0
ELEMENT_MULTIPLIERS: Dict[str, Dict[str, float]] = {
    "fire": {"ice": 1.3, "fire": 0.9},
    "ice": {"fire": 1.3, "ice": 0.9},
    "holy": {"shadow": 1.3, "holy": 0.9},
    "shadow": {"holy": 1.3, "shadow": 0.9},
    "poison": {"physical": 1.1, "holy": 1.1, "poison": 0.9}
}

def get_element_icon(elem: str) -> str:
    """取得元素圖示"""
    return ELEMENT_DATA.get(elem, {}).get("icon", "?")

def get_element_color(elem: str) -> str:
    """取得元素代表顏色 (用於 Rich 等終端機輸出)"""
    return ELEMENT_DATA.get(elem, {}).get("color", "white")

def get_element_hint(elem: str) -> str:
    """取得元素提示文字"""
    return ELEMENT_DATA.get(elem, {}).get("desc", "未知屬性。")

def get_element_multiplier(att_elem: str, target_elem: str) -> float:
    """
    計算元素相剋倍率
    """
    if att_elem == target_elem and att_elem not in ("physical",):
        return 0.9 # 同屬性通常有微弱抗性 (除了物理)
        
    att_data = ELEMENT_MULTIPLIERS.get(att_elem, {})
    return att_data.get(target_elem, 1.0)

