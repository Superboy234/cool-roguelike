"""Room identity and route generation without terminal dependencies."""
from __future__ import annotations

import random
from enum import Enum, auto
from typing import List

class RoomType(Enum):
    MONSTER = auto()
    ELITE = auto()
    CAMPFIRE = auto()
    TREASURE = auto()
    SHOP = auto()
    BOSS = auto()
    EVENT = auto()         
    TRAP = auto()          
    RARE_TREASURE = auto() 


def _weighted_sample_without_replacement(
    candidates: List[tuple[RoomType, float]], k: int, rng=None
) -> List[RoomType]:
    rng = rng if rng is not None else random
    pool = [(rt, w) for (rt, w) in candidates if w > 0]
    result: List[RoomType] = []

    for _ in range(min(k, len(pool))):
        total = sum(w for _, w in pool)
        if total <= 0:
            break
        r = rng.random() * total
        acc = 0.0
        chosen_idx = 0
        for idx, (rt, w) in enumerate(pool):
            acc += w
            if r <= acc:
                chosen_idx = idx
                break
        rt, _ = pool.pop(chosen_idx)
        result.append(rt)

    return result


def generate_step_options(floor: int, step_index: int, steps_per_floor: int, *, rng=None) -> List[RoomType]:
    rng = rng if rng is not None else random
    if step_index == steps_per_floor and floor % 5 == 0:
        return [RoomType.BOSS]

    count = rng.randint(2, 3)

    elite_weight = 1.0 + floor * 0.1
    shop_weight = 0.8 + floor * 0.05
    event_weight = 1.0 + floor * 0.08
    trap_weight = 0.5 + floor * 0.06
    rare_treasure_weight = 0.0 if floor < 3 else 0.3 + floor * 0.03

    base_candidates: List[tuple[RoomType, float]] = [
        (RoomType.MONSTER, 6.0),
        (RoomType.ELITE, elite_weight),
        (RoomType.CAMPFIRE, 1.5),
        (RoomType.TREASURE, 2.5),
        (RoomType.SHOP, shop_weight),
        (RoomType.EVENT, event_weight),
        (RoomType.TRAP, trap_weight),
        (RoomType.RARE_TREASURE, rare_treasure_weight),
    ]

    result = _weighted_sample_without_replacement(base_candidates, count, rng)

    if not any(rt in (RoomType.MONSTER, RoomType.ELITE, RoomType.TRAP, RoomType.BOSS) for rt in result):
        result[0] = RoomType.ELITE if floor >= 4 else RoomType.MONSTER

    return result


