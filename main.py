"""CLI composition root: configure storage, play one run, then settle once."""
from __future__ import annotations

import argparse
import random
import secrets
import sys
import traceback
import zlib

from rich.console import Console
from rich.text import Text

from jobs import choose_starting_player
from roguelike.application.session import RunSettlement, RunState, play_run
from roguelike.infrastructure.profiles import ProfileManager
from roguelike.ui.exploration import explore_floor
from roguelike.ui.meta_shop import open_meta_shop
from roguelike.ui.run_views import print_intro, show_profile_summary, show_settlement


def resolve_seed(value: str | None) -> int:
    """Displayed numeric seeds can be pasted back without hashing them again."""
    if value is None or not value.strip():
        return secrets.randbits(32)
    value = value.strip()
    if value.isascii() and value.isdigit():
        return int(value) & 0xFFFFFFFF
    return zlib.crc32(value.encode("utf-8")) & 0xFFFFFFFF


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="深淵遠征：終端 Roguelike")
    parser.add_argument("--slot", default="default", help="獨立存檔槽名稱（英數字、_、-）")
    parser.add_argument("--seed", help="冒險種子：數字可重用，文字會轉換為固定種子")
    parser.add_argument("--save-dir", default="saves", help="存檔目錄（預設 saves）")
    parser.add_argument("--debug", action="store_true", help="發生錯誤時顯示詳細追蹤")
    return parser.parse_args(argv)


def persist_run(settlement: RunSettlement, state: RunState, console: Console):
    result = state.result()
    while True:
        try:
            return settlement.finish(result)
        except OSError as error:
            console.print(Text(f"儲存失敗：{error}", style="bold red"))
            console.print("[yellow]本局結果仍在記憶體中；重試不會重複發放獎勵。[/yellow]")
            try:
                retry = input("R 重試儲存／其他鍵離開（本局進度未確認儲存） > ").strip().lower()
            except (KeyboardInterrupt, EOFError):
                retry = ""
            if retry != "r":
                return None
        except KeyboardInterrupt:
            # The same prepared snapshot remains safe even if replacement just completed.
            console.print("[yellow]儲存被中斷；本局進度未確認儲存。[/yellow]")
            return None


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    console = Console()
    try:
        manager = ProfileManager(args.save_dir, args.slot)
        profile = manager.load()
        print_intro(console)
        show_profile_summary(console, profile, args.slot)
        command = input("Enter 開始遠征／M 永久商店／Q 離開 > ").strip().lower()
        if command == "q":
            return 0
        if command == "m":
            open_meta_shop(profile)
            manager.save(profile)
            show_profile_summary(console, profile, args.slot)
        seed = resolve_seed(args.seed if args.seed is not None else input("種子（留空隨機）："))
        rng = random.Random(seed)
        console.print(f"[dim]本次種子：{seed} · 可用 --seed {seed} 重用[/dim]")
        name = input("角色名稱（Enter 使用預設）：").strip() or "無名探索者"
        player = choose_starting_player(profile, name, rng=rng)
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]已離開，尚未開始探索。[/dim]")
        return 0
    except (OSError, ValueError) as error:
        console.print(Text(str(error), style="bold red"))
        return 1

    state = RunState(player, seed, rng=rng)
    settlement = RunSettlement(profile, manager.save)
    play_run(state, lambda run: explore_floor(run, console))
    # Persist outside the gameplay exception handler. Display errors cannot re-settle.
    receipt = persist_run(settlement, state, console)
    if receipt is None:
        console.print("[red]未確認本局儲存成功。[/red]")
        return 1
    try:
        show_settlement(console, receipt, state)
    except Exception as error:
        print(f"進度已儲存，但結算畫面顯示失敗：{error}", file=sys.stderr)
        return 1
    if state.error is not None:
        console.print(Text(f"探索錯誤：{state.error}", style="red"))
        if args.debug:
            traceback.print_exception(type(state.error), state.error, state.error.__traceback__)
        return 1
    return 0


if __name__ == "__main__":
    # Windows redirected streams may default to a code page without Chinese glyphs.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
