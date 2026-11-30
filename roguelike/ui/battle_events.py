"""Traditional Chinese rendering of structured battle facts."""
from roguelike.domain.skills import SKILL_DATA
from roguelike.domain.status_effect import EFFECTS_DB

TEMPLATES = {'effects_dispelled': ('{target} 受到淨化，清除了身上的負面狀態！', 'info'),
 'dispel_empty': ('{target} 受到淨化，但沒有負面狀態可清除。', 'info'),
 'effect_applied': ('{target} {effect_action} {effect} (Lv.{level}，剩餘 {duration} 回合)', 'info'),
 'effect_damage': ('{target} 受到 {effect} 影響，損失了 {damage} HP！', 'dmg'),
 'effect_heal': ('{effect} 發揮作用，{target} 回復了 {amount} HP。', 'heal'),
 'effect_expired': ('{target} 的 {effect} 狀態消失了。', 'info'),
 'attack_damage': ('對 {target} 造成 {damage} 傷害。', 'dmg'),
 'defend': ('你提高警覺，準備承受下一波攻擊。', 'info'),
 'potion_heal': ('你回復了 {amount} HP。', 'heal'),
 'escaped': ('成功逃跑！', 'info'),
 'escape_failed': ('逃跑失敗！', 'warn'),
 'phoenix_revived': ('🔥 鳳凰羽毛發出了耀眼的光芒，你從死亡邊緣甦醒！', 'heal'),
 'miracle_survived': ('✨ 奇蹟生還發動！你的運氣改變了命運，以 1 HP 撐過了致命打擊！', 'heal'),
 'attack_qte_multiplier': ('AC 倍率: {multiplier:.2f}x', 'info'),
 'attack_perfect': ('!! 完美擊中 !!', 'dmg'),
 'attack_missed': ('你的攻擊脫力了...', 'warn'),
 'enemy_dodged': ('{actor} 靈巧地閃過了你的攻擊！', 'info'),
 'element_advantage': ('💥 屬性爆擊！(克制)', 'dmg'),
 'element_resisted': ('🛡️ 攻擊被抵抗！(被屬性克制)', 'warn'),
 'critical': ('!! 暴擊 !!', 'dmg'),
 'lucky_hit': ('☆ 幸運一擊 ☆', 'dmg'),
 'lifesteal': ('🩸 鮮血汲取發動，你回復了 {amount} HP！', 'heal'),
 'vampire_heal': ('嗜血之牙發動，吸收了 {amount} HP！', 'heal'),
 'skill_unknown': ('未知技能資料！', 'warn'),
 'skill_cooldown': ('「{skill}」還在冷卻中（剩餘 {remaining} 回合）。', 'warn'),
 'skill_cast': ('你施放了「{skill}」！', 'info'),
 'skill_hp_cost': ('消耗了 {amount} 點生命值。', 'warn'),
 'suicide_cast': ('BOOM!💥💥💥', 'warn'),
 'suicide_damage': ('你對所有人造成 {damage} 點真實傷害！！', 'dmg'),
 'skill_qte_multiplier': ('AC 倍率: {multiplier:.2f}x', 'info'),
 'skill_perfect': ('!! 完美施放 !!', 'dmg'),
 'skill_missed': ('技能施放脫力了...', 'warn'),
 'skill_dodged': ('{target} 閃躲了你的技能攻擊！', 'info'),
 'skill_element_advantage': ('💥 屬性爆擊！(克制)', 'dmg'),
 'skill_element_resisted': ('🛡️ 攻擊被抵抗！(被屬性克制)', 'warn'),
 'skill_critical': ('!! 技能暴擊 !!', 'dmg'),
 'skill_lucky_hit': ('☆ 幸運一擊 ☆', 'dmg'),
 'skill_damage': ('第 {hit} 下擊中 {target}，造成 {damage} 點 {element} 傷害。', 'dmg'),
 'skill_lifesteal': ('🩸 鮮血汲取發動，你回復了 {amount} HP！', 'heal'),
 'skill_vampire_heal': ('嗜血之牙發動，吸收了 {amount} HP！', 'heal'),
 'skill_drain': ('技能吸收了生命力，你回復了 {amount} HP。', 'heal'),
 'player_dodged': ('你敏捷地閃過了 {actor} 的攻擊！', 'info'),
 'dodge_counter': ('🗡️ 殘影反擊！你趁隙對 {actor} 造成了 {damage} 點傷害！', 'dmg'),
 'magic_damage': ('{actor} 施放魔法，造成 {damage} 點傷害！', 'dmg'),
 'magic_thorns': ('反刺讓 {actor} 承受 {damage} 點傷害。', 'dmg'),
 'enemy_heal': ('{actor} 施放護盾術，回復了 {amount} 點生命。', 'heal'),
 'enemy_damage': ('{actor} 攻擊了你，造成 {damage} 點傷害。', 'dmg'),
 'thorns': ('反刺讓 {actor} 承受 {damage} 點傷害。', 'dmg')}

def format_event(event):
    template, style = TEMPLATES[event.kind]
    data = dict(event.data)
    if "effect_type" in data:
        data["effect_action"] = "獲得了" if data["effect_type"] == "buff" else "感染了"
    if "effect" in data:
        data["effect"] = EFFECTS_DB.get(data["effect"], {}).get("name", str(data["effect"]))
    if "skill" in data:
        data["skill"] = SKILL_DATA.get(data["skill"], {}).get("name", data["skill"])
    return template.format_map(data), style


def get_effect_display(effect_id):
    data = EFFECTS_DB.get(effect_id)
    if not data:
        return str(effect_id)
    return f"[{data['color']}]{data['icon']} {data['name']}[/{data['color']}]"
