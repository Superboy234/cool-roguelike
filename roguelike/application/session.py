"""Single-run lifecycle and retryable settlement, independent of rendering."""
from __future__ import annotations

import random
from copy import deepcopy
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

from roguelike.domain.progression import AchievementKey, Profile, RunResult
from roguelike.domain.rooms import RoomType

if TYPE_CHECKING:
    from player import Player


@dataclass(frozen=True)
class RoomVisit:
    floor: int
    step: int
    room: RoomType
    kills: int


@dataclass
class RunState:
    player: Player
    seed: int
    floor: int = 1
    step: int = 0
    kills: int = 0
    history: list[RoomVisit] = field(default_factory=list)
    end_reason: str | None = None
    error: Exception | None = None
    rng: object = None
    exploration: object = field(init=False, repr=False)

    def __post_init__(self):
        from roguelike.domain.exploration import ExplorationEngine
        self.rng = self.rng if self.rng is not None else random.Random(self.seed)
        self.exploration = ExplorationEngine(self.player, self.rng)

    def record_room(self, room: RoomType, kills: int) -> None:
        self.kills += kills
        self.history.append(RoomVisit(self.floor, self.step, room, kills))

    def result(self) -> RunResult:
        ac = self.player.ac_stats
        stats = self.player.combat_stats
        return RunResult(
            peformed_ac=ac.get("peformed", 0),
            perfect_ac=ac.get("perfect", 0), great_ac=ac.get("great", 0),
            good_ac=ac.get("good", 0), miss_ac=ac.get("miss", 0),
            floor_reached=self.floor, kills=self.kills, gold=self.player.gold,
            died=self.end_reason == "dead" or not self.player.is_alive(),
            **{name: stats.get(name, 0) for name in (
                "dmg_taken", "healing_done", "dmg_dealt", "crits",
                "lucky_hits", "elem_advantage", "elem_disadvantage",
            )},
        )


def play_run(state: RunState, explore: Callable[[RunState], str], final_floor: int = 100) -> None:
    """Explore until one terminal outcome. Never perform persistence or settlement."""
    if state.end_reason is not None:
        return
    try:
        while True:
            outcome = explore(state)
            if outcome == "dead" or not state.player.is_alive():
                state.end_reason = "dead"
                return
            if outcome == "quit":
                state.end_reason = "quit"
                return
            if outcome != "complete":
                raise ValueError(f"Unknown floor outcome: {outcome}")
            if state.floor >= final_floor:
                state.end_reason = "victory"
                return
            state.floor += 1
            state.step = 0
    except (KeyboardInterrupt, EOFError):
        state.end_reason = "interrupted"
    except Exception as error:
        state.end_reason = "error"
        state.error = error


@dataclass(frozen=True)
class Settlement:
    profile: Profile
    result: RunResult
    unlocked: tuple[AchievementKey, ...]


class RunSettlement:
    """Prepare once, retry the same snapshot, and never reward a run twice.

    Scope is one live run; this is not a cross-process transaction coordinator.
    A writer that persisted then raised can safely receive the same snapshot again.
    """

    def __init__(self, profile: Profile, save: Callable[[Profile], None]):
        self._base = deepcopy(profile)
        self._save = save
        self._prepared: Settlement | None = None
        self.saved = False

    def finish(self, result: RunResult) -> Settlement:
        if self._prepared is None:
            candidate = deepcopy(self._base)
            snapshot = deepcopy(result)
            unlocked = tuple(candidate.process_run_result(snapshot))
            self._prepared = Settlement(candidate, snapshot, unlocked)
        elif result != self._prepared.result:
            raise ValueError("A settled run cannot be replaced by another result")
        if not self.saved:
            self._save(self._prepared.profile)
            self.saved = True
        return self._prepared
