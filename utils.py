from __future__ import annotations

import shutil
import textwrap
from typing import Dict, Optional, Set, TYPE_CHECKING

from rich.console import Console
from rich.text import Text
from rich.panel import Panel
from rich import box

if TYPE_CHECKING:
    from player import Player

_console = Console()
_LAST_CHOICES: Dict[str, str] = {}


def get_width(default: int = 70) -> int:
    try:
        width = shutil.get_terminal_size(fallback=(default, 24)).columns
    except Exception:
        width = default
    return max(40, min(width, 100))


def line(char: str = "=", margin: int = 0) -> str:
    width = get_width()
    usable = max(10, width - margin)
    return char * usable


def wrap(text: str, width: Optional[int] = None) -> str:
    if width is None:
        width = get_width()
    return "\n".join(textwrap.wrap(text, width=width))


def print_bar(label: str, cur: int, maxv: int, width_ratio: float = 0.5) -> None:
    maxv = max(1, maxv)
    cur = max(0, min(cur, maxv))
    total_width = get_width()
    bar_width = max(10, int(total_width * width_ratio) - len(label) - 8)
    
    # 避免 maxv 為 0 的除以零錯誤
    ratio = cur / maxv if maxv > 0 else 0
    filled = int(bar_width * ratio)
    bar = "█" * filled + " " * (bar_width - filled)
    text = f"{label}: [{bar}] {cur}/{maxv}"

    style = "green" if ratio > 0.6 else "yellow" if ratio > 0.3 else "red"
    _console.print(Text.from_markup(text, style=style))


def print_title(text: str) -> None:
    _console.print(
        Panel(Text(text, style="bold cyan"), box=box.DOUBLE, expand=False)
    )


def ask_choice(
    prompt: str,
    valid: Set[str],
    default: Optional[str] = None,
    remember_id: Optional[str] = None,
) -> str:
    while True:
        s = input(prompt).strip().lower()
        if not s:
            if remember_id and remember_id in _LAST_CHOICES:
                return _LAST_CHOICES[remember_id]
            if default is not None:
                return default
            _console.print("請輸入有效選項。", style="yellow")
            continue
        if s not in valid:
            _console.print("無效選項。", style="red")
            continue
        if remember_id:
            _LAST_CHOICES[remember_id] = s
        return s


def show_character_menu(player: "Player") -> None:
    from skills import SKILL_DATA  # type: ignore

    print(line("="))
    _console.print(f"  [bold cyan]角色資訊：{player.name}[/bold cyan]")
    print(line("-"))

    print_bar("HP", player.hp, player.max_hp)
    print(f"等級 : {player.level}")
    render_exp_bar(player)

    print(f"ATK  : {player.atk}")
    print(f"DEF  : {player.defense}")
    print(f"SPD  : {player.speed}")
    print(
        f"暴擊率: {int(player.crit_rate * 100)}%  倍率: x{player.crit_mult:.1f}  "
        f"幸運值: {player.luck:.2f}"
    )
    print(f"閃避 : 約 {int((player.evasion + player.luck * 0.004) * 100)}%")
    print(f"反傷 : {player.thorns}")
    print(f"金幣 : {player.gold}  藥水: {player.potions}  鍛造素材: {getattr(player, 'salvage_materials', 0)}")
    print()

    # ===== 裝備詳細 =====
    if player.weapon or player.armor or player.trinket:
        _console.print("[bold yellow]裝備：[/bold yellow]")

        def _fmt_eq(prefix: str, eq) -> None:
            if not eq:
                return
            print(
                f"  {prefix} : {eq.name} "
                f"(稀有度: {eq.tier}, Lv.{eq.level}, "
                f"ATK {eq.atk}, DEF {eq.defense}, HP {eq.max_hp}, "
                f"CR {int(eq.crit_rate * 100)}%, TH {eq.thorns})"
            )

        _fmt_eq("武器", player.weapon)
        _fmt_eq("護甲", player.armor)
        _fmt_eq("飾品", player.trinket)
        print()

    # ===== 套裝共鳴 =====
    active_bonuses = player.active_set_bonuses() if hasattr(player, "active_set_bonuses") else []
    if active_bonuses:
        _console.print("[bold magenta]套裝共鳴：[/bold magenta]")
        for bonus in active_bonuses:
            print(f"  ◆ {bonus['name']} ({bonus['count']}/{bonus['required']} 件)：{bonus['desc']}")
        print()

    # ===== 遺物 / 被動 =====
    relics = getattr(player, "relics", {})
    if relics:
        from roguelike.domain.progression import RELIC_NAMES
        _console.print("[bold purple]遺物 / 被動：[/bold purple]")
        for rid, stacks in relics.items():
            if rid == "lucky_charm":
                per = 0.03
                total = per * stacks
                print(
                    f"  幸運護符 x{stacks}："
                    f"每層 Luck +{per:.2f}（合計 +{total:.2f}）。"
                )
            elif rid == "ancient_tome":
                print(
                    f"  古老法典 x{stacks}："
                    f"升級時天賦備選 +1（目前 {player.talent_choices} 個）。"
                )
            elif rid == "iron_heart":
                print(
                    f"  鐵壁之心 x{stacks}："
                    f"每層 MaxHP +10、DEF +1"
                    f"（當前 MaxHP {player.max_hp}，DEF {player.defense}）。"
                )
            else:
                relic_label = RELIC_NAMES.get(rid, rid)
                print(f"  {relic_label} x{stacks}")
        print()

    # ===== 技能 =====
    if player.skills:
        _console.print("[bold green]技能：[/bold green]")
        for sid in player.skills:
            data = SKILL_DATA.get(sid, {"name": sid, "desc": ""})
            cd_cur = player.skill_cd.get(sid, 0)
            cd_max = data.get("cooldown", 0)
            cd_txt = f"(CD {cd_cur}/{cd_max})" if cd_max else ""
            print(f"  - {data['name']} {cd_txt} —— {data.get('desc', '')}")
    else:
        print("目前尚未學會任何技能。")

    print(line("-"))
    while True:
        cmd = input("輸入 I 開啟物品欄，或直接 Enter 返回遊戲。\n> ").strip().lower()
        if cmd == "":
            break
        if cmd.startswith("i"):
            from roguelike.ui.player import open_inventory_menu
            open_inventory_menu(player, _console)
        else:
            _console.print("請輸入 i 或直接 Enter。", style="yellow")


def wait_enter_or_menu(player: "Player", msg: Optional[str] = None) -> None:
    if msg is None:
        msg = "（按 Enter 繼續，或輸入 m 開啟角色選單）"

    while True:
        s = input(msg).strip().lower()
        if s == "":
            return
        if s.startswith("m"):
            show_character_menu(player)
            return
        _console.print("輸入 Enter 繼續，或輸入 m 開啟角色選單。", style="yellow")
        

def combat_text(msg: str, kind: str = "info") -> None:
    """
    戰鬥訊息輸出，依照 kind 染色：
      - dmg  : 傷害（紅色）
      - heal : 回復（綠色）
      - warn : 警告（黃色）
      - info : 一般訊息（白色）
    """
    style = {
        "dmg": "bold red",
        "heal": "bold green",
        "warn": "yellow",
        "info": "white",
    }.get(kind, "white")
    _console.print(Text.from_markup(msg, style=style))
    
def colored_print(text: str) -> None:
    """列印支援 Rich Markup 樣式的文字內容。"""
    _console.print(text)

def render_exp_bar(player: "Player", width: int = 30) -> None:
    """
    顯示玩家的經驗條：
      [#####-----]  23 / 30 (Lv.4)

    內部用 Player 的等級公式：
        needed = 12 + (level - 1) * 6
    """
    level = player.level
    exp = max(0, int(player.exp))
    needed = max(1, 12 + (level - 1) * 6)

    ratio = min(1.0, exp / needed)
    filled = int(width * ratio)
    empty = width - filled

    bar = "█" * filled + "·" * empty
    percent = int(ratio * 100)

    txt = Text()
    txt.append("EXP ", style="bold cyan")
    txt.append(f"[{bar}]", style="green")
    txt.append(f"  {exp}/{needed} ({percent}%)  Lv.{level}", style="white")
    _console.print(txt)

