"""Terminal exploration screens; route generation and lifecycle live elsewhere."""
from __future__ import annotations

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from utils import show_character_menu
from roguelike.application.session import RunState
from roguelike.domain.rooms import RoomType

STEPS_PER_FLOOR = 4
FINAL_FLOOR = 100
ROOM_LABELS = {
    RoomType.MONSTER: ("戰鬥", "white", "擊敗敵人，取得經驗與戰利品"),
    RoomType.ELITE: ("精英", "red", "高風險、高獎勵，無法逃跑"),
    RoomType.BOSS: ("首領", "bold red", "無法逃跑，挑戰守關者"),
    RoomType.CAMPFIRE: ("營火", "green", "休息與恢復"),
    RoomType.TREASURE: ("寶箱", "yellow", "搜尋補給、技能或裝備"),
    RoomType.RARE_TREASURE: ("大寶箱", "bold yellow", "更豐富的寶藏"),
    RoomType.SHOP: ("商店", "magenta", "用金幣換取補給與強化"),
    RoomType.EVENT: ("未知房間", "cyan", "機遇與危險並存"),
    RoomType.TRAP: ("未知房間", "cyan", "機遇與危險並存"),
}


def render_status(console: Console, state: RunState) -> None:
    player = state.player
    ratio = max(0, min(1, player.hp / max(1, player.max_hp)))
    width = max(8, min(24, console.width - 28))
    filled = int(ratio * width)
    color = "green" if ratio > 0.5 else "yellow" if ratio > 0.25 else "red"
    text = Text(f"{player.name}  ·  Lv.{player.level}\n", style="bold")
    text.append("━" * filled + "─" * (width - filled), style=color)
    text.append(f"  HP {player.hp}/{player.max_hp}\n", style=color)
    text.append(f"攻擊 {player.atk}  防禦 {player.defense}  藥水 {player.potions}\n")
    text.append(f"金幣 {player.gold}  擊殺 {state.total_kills}  種子 {state.seed}", style="yellow")
    console.print(Panel(text, title=f"地城 {state.floor}/{FINAL_FLOOR} 層 · 路段 {state.step}/{STEPS_PER_FLOOR}",
                        border_style="cyan", box=box.ROUNDED))


def render_routes(console: Console, options: list[RoomType]) -> None:
    table = Table(box=box.SIMPLE, expand=True, show_header=True)
    table.add_column("路線", width=4, style="bold cyan")
    table.add_column("房間", no_wrap=True)
    table.add_column("提示", ratio=1)
    for index, room in enumerate(options, 1):
        name, color, hint = ROOM_LABELS[room]
        table.add_row(str(index), Text(name, style=color), hint)
    console.print(table)
    console.print("[dim]數字／Enter 選路 · M 角色 · P 藥水 · H 紀錄 · S 暫存離開 · Q 撤退 · ? 說明[/dim]")


def render_history(console: Console, state: RunState) -> None:
    table = Table(title="探索紀錄 · 最近 12 間", box=box.SIMPLE, expand=True)
    table.add_column("位置")
    table.add_column("房間")
    table.add_column("擊殺", justify="right")
    for visit in state.history[-12:]:
        table.add_row(f"{visit.floor} 層 / {visit.step}", ROOM_LABELS[visit.room][0], str(visit.kills))
    if not state.history:
        console.print("[dim]尚未完成任何房間。[/dim]")
    else:
        console.print(table)


def auxiliary_command(command: str, state: RunState, console: Console) -> bool:
    if command == "m":
        show_character_menu(state.player)
    elif command == "p":
        state.player.use_potion()
    elif command == "h":
        render_history(console, state)
    elif command == "?":
        console.print(Panel(
            "Enter：沿用上次路線（預設 1）\nM：角色與裝備（可開物品欄換裝）  P：使用一瓶藥水\n"
            "H：本局路線紀錄  S：保存檢查點暫離（下次可續玩）\n"
            "Q：確認後撤退結算\n"
            "每 5 層有首領，目標為第 100 層。\n"
            "種子重現隨機起點；操作選擇與 QTE 表現也會影響結果。",
            title="探索指南", border_style="blue"))
    else:
        return False
    return True


def explore_floor(state: RunState, console: Console) -> str:
    from roguelike.ui.exploration_driver import drive
    resume_floor_end = state.checkpoint_phase == "floor_end"
    start_step = max(1, state.step) if state.step else 1
    initial_options = list(state.pending_options) if (not resume_floor_end and state.pending_options) else None
    state.pending_options = []
    state.checkpoint_phase = "route"
    return drive(
        state.exploration.floor(
            state.floor,
            STEPS_PER_FLOOR,
            FINAL_FLOOR,
            start_step=start_step,
            initial_options=initial_options,
            resume_floor_end=resume_floor_end,
        ),
        state.player,
        console,
        state=state,
    )
