"""Terminal presentation and choices for character changes."""
from utils import ask_choice, render_exp_bar
from roguelike.domain.skills import SKILL_DATA
from roguelike.domain.talents import TALENT_DATA


def choose_upgrade(player, choices):
    print(f"★ 升到 Lv.{player.level}，選擇升級：")
    for index, option in enumerate(choices, 1):
        data = SKILL_DATA[option["skill_id"]] if option["type"] == "skill" else TALENT_DATA[option["id"]]
        print(f"  {index}) {data['name']} —— {data.get('desc', '')}")
    return int(ask_choice("> 選擇：", {str(i) for i in range(1, len(choices)+1)}, default="1")) - 1


def equipment_changed(equipment):
    print(f"裝備了 {equipment.name}：{equipment.desc}")


def skill_learned(skill):
    data = SKILL_DATA.get(skill, {"name": skill, "desc": ""})
    print(f"學會技能：{data['name']} —— {data.get('desc', '')}")


def potion_used(player, healed):
    if healed:
        print(f"回復 {healed} HP，剩餘藥水 {player.potions}。")
    elif player.potions <= 0:
        print("你沒有藥水了！")
    elif player.is_alive():
        print("你已經是滿血了。")
