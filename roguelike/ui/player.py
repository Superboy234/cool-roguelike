"""Terminal presentation and choices for character changes."""
from rich.console import Console
from utils import ask_choice, render_exp_bar
from roguelike.domain.equipment import Slot
from roguelike.domain.player import Player as DomainPlayer
from roguelike.domain.skills import SKILL_DATA
from roguelike.domain.talents import TALENT_DATA

SLOT_LABELS = {
    Slot.WEAPON: "武器",
    Slot.ARMOR: "護甲",
    Slot.TRINKET: "飾品",
    "weapon": "武器",
    "armor": "護甲",
    "trinket": "飾品",
}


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


def _equipment_summary(equipment) -> str:
    if equipment is None:
        return "（空）"
    return (
        f"{equipment.name} (Lv.{equipment.level}, "
        f"ATK +{equipment.atk}, DEF +{equipment.defense}, HP +{equipment.max_hp}, "
        f"SPD +{equipment.speed}, 暴擊 +{int(equipment.crit_rate * 100)}%)"
    )


def format_active_set_lines(player) -> list[str]:
    bonuses = player.active_set_bonuses() if hasattr(player, "active_set_bonuses") else []
    return [
        f"{bonus['name']} ({bonus['count']}/{bonus['required']} 件)：{bonus['desc']}"
        for bonus in bonuses
    ]


def open_inventory_menu(player, console: Console | None = None) -> None:
    """Inspect backpack equipment, compare with equipped slot, swap, or salvage."""
    out = console if console is not None else Console()
    while True:
        out.print("\n[bold yellow]=== 物品欄與裝備管理 ===[/bold yellow]")
        out.print(f"  武器：{_equipment_summary(player.weapon)}")
        out.print(f"  護甲：{_equipment_summary(player.armor)}")
        out.print(f"  飾品：{_equipment_summary(player.trinket)}")
        materials = getattr(player, "salvage_materials", 0)
        out.print(f"  鍛造素材：[cyan]{materials}[/cyan]")
        set_lines = format_active_set_lines(player)
        if set_lines:
            out.print("[bold magenta]套裝共鳴：[/bold magenta]")
            for line_text in set_lines:
                out.print(f"  ◆ {line_text}")
        else:
            out.print("  套裝共鳴：[dim]尚未啟動[/dim]")
        if not player.inventory:
            out.print("\n[dim]物品欄目前沒有未裝備的裝備。[/dim]")
            return
        out.print("\n[bold cyan]背包裝備：[/bold cyan]")
        for idx, item in enumerate(player.inventory, start=1):
            slot_label = SLOT_LABELS.get(item.slot, str(item.slot))
            out.print(
                f"  {idx}) [{slot_label}] {_equipment_summary(item)} "
                f"[dim](估值 {item.get_value()}G / 分解 +{item.get_salvage_materials()} 素材)[/dim]"
            )
        cmd = input("\n輸入編號查看並比較裝備（0 或 Enter 返回） > ").strip().lower()
        if cmd in ("", "0"):
            return
        if not cmd.isascii() or not cmd.isdigit():
            out.print("[yellow]請輸入有效的編號。[/yellow]")
            continue
        index = int(cmd) - 1
        if not 0 <= index < len(player.inventory):
            out.print("[yellow]沒有這個編號的裝備。[/yellow]")
            continue
        selected = player.inventory[index]
        slot_attr = selected.slot.value if isinstance(selected.slot, Slot) else str(selected.slot)
        current = getattr(player, slot_attr, None)
        out.print(f"\n[bold]{selected.name}[/bold]（部位：{SLOT_LABELS.get(selected.slot, slot_attr)}，Lv.{selected.level}）")
        out.print(selected.desc)
        out.print(
            f"估值：[yellow]{selected.get_value()}G[/yellow]  |  "
            f"分解可得鍛造素材：[cyan]+{selected.get_salvage_materials()}[/cyan]"
        )
        out.print("[bold]與目前裝備差異：[/bold]")
        for line in selected.compare_with(current):
            out.print(f"  {line}")
        action = input("輸入 E 裝備／D 分解為素材／其他鍵返回列表 > ").strip().lower()
        if action == "e":
            DomainPlayer.equip(player, selected)
            out.print(f"[green]已裝備：{selected.name}[/green]")
        elif action == "d":
            eq_name = selected.name
            est_value = selected.get_value()
            gained = DomainPlayer.salvage_equipment(player, selected)
            out.print(
                f"[cyan]已分解：{eq_name}（估值 {est_value}G），獲得 {gained} 鍛造素材"
                f"（目前素材：{player.salvage_materials}）。[/cyan]"
            )
