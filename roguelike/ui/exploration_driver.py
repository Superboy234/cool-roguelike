"""Terminal driver: render notices and answer exploration requests."""
from rich.console import Console

from combat import battle
from utils import wait_enter_or_menu, ask_choice
from roguelike.domain.battle_events import BattleEvent
from roguelike.domain.exploration_types import (
    Notice, Choice, Pause, UpgradeChoice, BattleRequest, RouteChoice, RoomResolved, FloorChoice,
)
from roguelike.ui.exploration_messages import MESSAGES
from roguelike.ui.battle_events import format_event
from roguelike.ui.player import SLOT_LABELS, choose_upgrade


def format_notice(notice):
    if notice.kind == "shop_item":
        data = notice.data
        color = "white" if data["affordable"] else "dim"
        tag = "" if data["affordable"] else "（餘額不足）"
        return f"[{color}]{data['index']}) {data['name']} - {data['cost']}G {tag}[/{color}]"
    if notice.kind == "shop_sell_item":
        data = notice.data
        slot_label = SLOT_LABELS.get(data["slot"], str(data["slot"]))
        return (
            f"  {data['index']}) [{slot_label}] {data['name']} "
            f"(Lv.{data['level']}) - 估值 [yellow]{data['value']}G[/yellow]"
        )
    if notice.kind == "campfire_forge_item":
        data = notice.data
        slot_label = SLOT_LABELS.get(data["slot"], str(data["slot"]))
        if data["is_max"]:
            return (
                f"[dim]  {data['index']}) [{slot_label}] {data['name']} "
                f"(已滿級 +{data['upgrade_level']}/{data['max_level']})[/dim]"
            )
        next_level = data["upgrade_level"] + 1
        color = "white" if data["affordable"] else "dim"
        suffix = "" if data["affordable"] else "，素材不足"
        return (
            f"[{color}]  {data['index']}) [{slot_label}] {data['name']} "
            f"(+{data['upgrade_level']} -> +{next_level}，消耗素材：{data['cost']}{suffix})[/{color}]"
        )
    if notice.kind == "equipment_found":
        return f"發現裝備：{notice.data['name']}"
    if notice.kind == "floor_rest":
        return f"本層完成，樓梯間休息恢復 {notice.data['amount']} HP。"
    return MESSAGES[notice.kind].format_map(notice.data)


def drive(operation, player, console=None, state=None):
    console = console if console is not None else Console()
    answer = None
    last_choice = 0
    try:
        while True:
            try:
                request = operation.send(answer)
            except StopIteration as done:
                return done.value
            answer = None
            if request is None:
                continue
            if isinstance(request, Notice):
                console.print(format_notice(request))
            elif isinstance(request, BattleEvent):
                text, _ = format_event(request)
                console.print(text)
            elif isinstance(request, Choice):
                prompt = format_notice(request.prompt)
                if request.valid is not None:
                    answer = ask_choice(prompt, request.valid, default=request.default)
                else:
                    answer = input(prompt)
            elif isinstance(request, Pause):
                wait_enter_or_menu(player)
            elif isinstance(request, UpgradeChoice):
                answer = choose_upgrade(player, request.options)
            elif isinstance(request, BattleRequest):
                engine = request.engine
                answer = battle(engine.player, engine.enemies, engine.can_escape, engine=engine)
            elif isinstance(request, RoomResolved):
                if state is not None:
                    state.step = request.step
                    state.record_room(request.room, request.kills)
            elif isinstance(request, RouteChoice):
                from roguelike.ui.exploration import render_status, render_routes, auxiliary_command
                if state is None:
                    raise ValueError("Terminal route rendering needs RunState")
                state.step = request.step
                state.checkpoint_phase = "route"
                state.pending_options = list(request.options)
                while True:
                    render_status(console, state)
                    render_routes(console, request.options)
                    command = input("路線 > ").strip().lower()
                    if auxiliary_command(command, state, console):
                        continue
                    if command == "s":
                        if input("暫存目前進度並離開（下次可續玩）？輸入 Y 確認：").strip().lower() == "y":
                            answer = "suspend"
                            break
                        continue
                    if command == "q":
                        if input("結束本局並結算？輸入 Y 確認：").strip().lower() == "y":
                            answer = "quit"
                            break
                        continue
                    if command == "":
                        index = last_choice if last_choice < len(request.options) else 0
                    elif command.isascii() and command.isdigit():
                        index = int(command) - 1
                    else:
                        console.print("[yellow]請輸入路線編號或快捷鍵。[/yellow]")
                        continue
                    if 0 <= index < len(request.options):
                        state.pending_options = []
                        answer = last_choice = index
                        break
                    console.print("[yellow]沒有這條路線。[/yellow]")
            elif isinstance(request, FloorChoice):
                from roguelike.ui.exploration import render_status, auxiliary_command
                if state is not None:
                    state.checkpoint_phase = "floor_end"
                    state.pending_options = []
                while True:
                    render_status(console, state)
                    command = input("Enter 繼續／S 暫存離開／Q 結算離開／M 角色／P 藥水／H 紀錄 > ").strip().lower()
                    if command in ("", "q"):
                        answer = "complete" if command == "" else "quit"
                        break
                    if command == "s":
                        if input("暫存目前進度並離開（下次可續玩）？輸入 Y 確認：").strip().lower() == "y":
                            answer = "suspend"
                            break
                        continue
                    if not auxiliary_command(command, state, console):
                        console.print("[yellow]請輸入畫面上的快捷鍵。[/yellow]")
            else:
                raise TypeError(f"Unknown exploration request: {type(request).__name__}")
    finally:
        operation.close()
