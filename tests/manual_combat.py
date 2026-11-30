"""Real-terminal smoke check: no input/QTE mocks and no profile writes.

Run: python tests/manual_combat.py [full|battle|mash|interrupt|timeout]
Battle: try D, H, then A and Enter near the timing bar's center.
"""
from pathlib import Path
import json
import random
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from combat import battle
from enemies import Enemy
from player import Player
from qte_test import qte_button_mash
from shm_timing import timing_bar


def main():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else "battle"
    if mode == "full":
        from jobs import choose_starting_player
        from roguelike.domain.progression import Profile
        from roguelike.domain.rooms import RoomType
        from roguelike.application.session import RunState, RunSettlement
        from roguelike.infrastructure.profiles import ProfileManager
        from roguelike.ui.run_views import show_profile_summary, show_settlement
        from rich.console import Console
        console = Console()
        with tempfile.TemporaryDirectory() as directory:
            manager = ProfileManager(directory)
            profile = manager.load()
            show_profile_summary(console, profile, "temporary")
            player = choose_starting_player(profile, "流程驗證者")
            player.hp = max(1, player.hp - 20)
            enemy = Enemy("流程守衛", 1, 1, 10, 2, evasion=0)
            random.seed(42)
            result = battle(player, [enemy], can_escape=False)
            assert result == "win"
            player.gain_exp(12)
            player.gold += 10
            state = RunState(player, 42)
            state.step = 1
            state.record_room(RoomType.MONSTER, 1)
            state.end_reason = "quit"
            receipt = RunSettlement(profile, manager.save).finish(state.result())
            show_settlement(console, receipt, state)
            saved = manager.load()
            assert saved.total_runs == 1 and saved.total_kills == 1
            assert player.level == 2
            print("FULL_FLOW_OK", result, player.level, saved.total_runs, saved.total_kills)
        return
    if mode == "timeout":
        result = timing_bar(duration=.1, print_result=True)
        print("TIMEOUT_RESULT", result["pressed"], result["rating"])
        assert not result["pressed"] and result["rating"] == "miss"
        return
    if mode == "mash":
        input("按 Enter 準備；之後連按 Enter 測試 4 秒連打 > ")
        result = qte_button_mash(duration=4, clicks_target=4, decay_per_sec=0)
        print("CHECK_RESULT", json.dumps(result, ensure_ascii=False))
        return
    if mode == "interrupt":
        try:
            timing_bar(prompt="按 Ctrl+C；之後應可正常輸入文字", duration=20)
        except KeyboardInterrupt:
            print("INTERRUPT_OK")
        print("RESTORED_INPUT", input("輸入 ok 驗證終端已恢復 > "))
        return
    random.seed(42)
    player = Player("終端驗證者", 100, 60, 60, 5, base_crit_rate=0, base_evasion=0)
    enemy = Enemy("訓練守衛", 20, 20, 10, 2, evasion=0)
    result = battle(player, [enemy], can_escape=False)
    print("CHECK_RESULT", json.dumps({
        "result": result, "hp": player.hp, "enemy_hp": enemy.hp,
        "potions": player.potions, "ac_stats": player.ac_stats,
        "combat_stats": player.combat_stats,
    }, ensure_ascii=False))
    if result != "win":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
