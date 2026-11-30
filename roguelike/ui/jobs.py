"""Terminal selection UI for starting jobs."""
from __future__ import annotations

import random
from typing import Dict

from player import Player as InteractivePlayer
from roguelike.domain.jobs import JOBS, JOBS_LIST, Job, available_job_ids, create_player_from_job
from roguelike.domain.progression import Profile, RELIC_NAMES
from roguelike.domain.skills import SKILL_DATA
from utils import _console, ask_choice


def _format_growth(growth: Dict[str, float]) -> str:
    hp = growth.get("hp", 1.0)
    atk = growth.get("atk", 1.0)
    defense = growth.get("def", 1.0)
    return f"HP x{hp:.1f} / ATK x{atk:.1f} / DEF x{defense:.1f}"


def _format_passives(job: Job) -> str:
    if not job.passive_relics:
        return "無"
    parts = [
        f"{RELIC_NAMES.get(relic_id, relic_id)} x{stacks}"
        for relic_id, stacks in job.passive_relics.items()
    ]
    return "、".join(parts)


def choose_starting_player(profile: Profile, name: str, *, rng=None) -> InteractivePlayer:
    print("=== 選擇職業 ===")
    print("（新的職業會隨著你深入地城或在 Meta 商店中逐步解鎖）\n")

    available_ids = available_job_ids(profile)
    available_set = set(available_ids)

    display_index = 1
    id_to_index: Dict[str, str] = {}

    for job in JOBS_LIST:
        if job.id in available_set:
            crit_pct = int(round(job.crit_rate * 100))
            print(
                f"  {display_index}) {job.name:<4} | "
                f"HP: {job.max_hp:<3} | ATK: {job.atk:<2} | DEF: {job.defense:<2} | "
                f"SPD: {job.speed:<2} | 暴擊: {crit_pct}%"
            )
            print(f"     ├ {job.desc}")
            print(f"     ├ 成長傾向：{_format_growth(job.growth)}")
            print(f"     └ 專屬被動：{_format_passives(job)}")
            id_to_index[str(display_index)] = job.id
            display_index += 1
        else:
            print("  -) [鎖定] ???")
            print(f"     └ 解鎖條件：{job.unlock_hint}")

    print("\n  R) 🎲 隨機選擇 (開局額外獲得 50 金幣與幸運加成)")

    valid = set(id_to_index.keys()) | {"r"}
    sel = ask_choice(
        f"> 選擇職業 (1-{len(available_ids)}，或 R 隨機，預設 1)：",
        valid=valid,
        default="1",
        remember_id="job_choice",
    ).lower()

    is_random = False
    if sel == "r":
        jid = (rng if rng is not None else random).choice(available_ids)
        is_random = True
        print("🎲 命運為你選擇了...")
    else:
        jid = id_to_index[sel]

    job = JOBS[jid]
    print(f"你選擇了職業：【{job.name}】\n")

    player = create_player_from_job(
        profile,
        jid,
        name,
        is_random=is_random,
        player_cls=InteractivePlayer,
    )

    equipped = [eq.name for eq in (player.weapon, player.armor, player.trinket) if eq is not None]
    if equipped:
        print(f"起始裝備：{'、'.join(equipped)}")
    if player.skills:
        skill_names = [SKILL_DATA.get(sid, {"name": sid})["name"] for sid in player.skills]
        print(f"起始技能：{'、'.join(skill_names)}")
    if job.passive_relics:
        print(f"專屬被動：{_format_passives(job)}")

    if is_random:
        _console.print("✨ [bold yellow]獲得隨機職業獎勵：金幣 +50，幸運值 +0.05！[/bold yellow]")

    return player
