"""Profile, checkpoint, and settlement presentation without persistence side effects."""
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from roguelike.application.session import RunSnapshot, RunState, Settlement
from roguelike.domain.progression import Profile


def print_intro(console: Console) -> None:
    console.print(Panel(
        Text("深淵遠征\n\n穿過隨機地城，掌握戰鬥節奏。\n每一次探索，都留下成長的力量。", justify="center"),
        title="ROGUELIKE", subtitle="100 層地城 · 時機戰鬥 · 永久成長",
        border_style="bright_cyan", padding=(1, 2)))


def show_profile_summary(console: Console, profile: Profile, slot: str) -> None:
    table = Table.grid(expand=True, padding=(0, 2))
    table.add_column(style="cyan")
    table.add_column(justify="right")
    for label, value in (
        ("靈魂碎片", profile.soul),
        ("探索次數", f"{profile.total_runs}（通關 {profile.stats.total_victories} / 撤退 {profile.stats.total_retreats}）"),
        ("最高樓層", profile.max_floor), ("累積擊殺", profile.total_kills),
        ("解鎖職業", " / ".join(job.value for job in profile.unlocked_jobs)),
        ("永久強化", f"HP +{profile.perm_max_hp} / ATK +{profile.perm_atk} / DEF +{profile.perm_def}"),
        ("成就", sum(item.unlocked for item in profile.achievements.values())),
    ):
        table.add_row(label, str(value))
    console.print(Panel(table, title=f"冒險者檔案 · {slot}", border_style="blue"))


def show_checkpoint_summary(console: Console, snapshot: RunSnapshot) -> None:
    player_data = snapshot.player
    location = (
        f"第 {snapshot.floor} 層 · 樓梯間休息處"
        if snapshot.checkpoint_phase == "floor_end"
        else f"第 {snapshot.floor} 層 · 路段 {snapshot.step}/4"
    )
    table = Table.grid(expand=True, padding=(0, 2))
    table.add_column(style="yellow")
    table.add_column(justify="right")
    for label, value in (
        ("角色", f"{player_data.get('name', '無名探索者')} (Lv.{player_data.get('level', 1)})"),
        ("進度位置", location),
        ("目前生命", f"{player_data.get('hp', 0)} HP · 藥水 {player_data.get('potions', 0)}"),
        ("本局戰果", f"完成 {len(snapshot.history)} 房 · 擊殺 {snapshot.kills} · 金幣 {player_data.get('gold', 0)}"),
        ("冒險種子", snapshot.seed),
    ):
        table.add_row(label, str(value))
    console.print(Panel(table, title="偵測到未完成的遠征檢查點", border_style="yellow"))


def show_suspended_notice(console: Console, state: RunState, slot: str) -> None:
    location = (
        f"第 {state.floor} 層樓梯間"
        if state.checkpoint_phase == "floor_end"
        else f"第 {state.floor} 層 · 路段 {state.step}/4"
    )
    console.print(Panel(
        f"已暫存遠征檢查點：{state.player.name}（{location}，種子 {state.seed}）。\n"
        f"本局尚未結算；下次以相同存檔槽（--slot {slot}）啟動即可無縫續玩。",
        title="遠征已暫存", border_style="green",
    ))


def show_settlement(console: Console, receipt: Settlement, state: RunState) -> None:
    result = receipt.result
    reasons = {"dead": "探索結束 · 不幸陣亡", "quit": "探索結束 · 平安撤退",
               "interrupted": "探索中斷", "error": "探索因錯誤中止", "victory": "通關 · 征服第 100 層"}
    table = Table(box=box.SIMPLE, expand=True)
    table.add_column("探索成果", style="cyan")
    table.add_column("數值", justify="right")
    values = [("到達樓層", result.floor_reached), ("完成房間", len(state.history)),
              ("擊殺", result.kills), ("持有金幣", result.gold),
              ("造成／承受傷害", f"{result.dmg_dealt} / {result.dmg_taken}"),
              ("治療量", result.healing_done), ("爆擊／幸運一擊", f"{result.crits} / {result.lucky_hits}"),
              ("本局靈魂", receipt.profile.calculate_souls_earned(result)),
              ("累積靈魂", receipt.profile.soul), ("冒險種子", state.seed)]
    if result.peformed_ac:
        accuracy = 100 * (result.perfect_ac + result.great_ac * .7 + result.good_ac * .4) / result.peformed_ac
        values.append(("QTE 綜合準確率", f"{accuracy:.1f}%"))
    for label, value in values:
        table.add_row(label, str(value))
    console.print(Panel(table, title=reasons.get(state.end_reason, "探索結算"), border_style="magenta"))
    for achievement in receipt.unlocked:
        console.print(Text(f"解鎖：{achievement.title}", style="bold yellow"))
    console.print("[green]進度已儲存。[/green]")
