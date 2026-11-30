"""Single-run lifecycle, checkpoint snapshots, and retryable settlement."""
from __future__ import annotations

import random
import time
from copy import deepcopy
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable

from roguelike.domain.player import Player as DomainPlayer
from roguelike.domain.progression import AchievementKey, Profile, RunResult
from roguelike.domain.rooms import RoomType

if TYPE_CHECKING:
    from player import Player

RUN_SNAPSHOT_VERSION = 1


def _is_strict_int(value: Any) -> bool:
    return type(value) is int


def serialize_rng_state(rng: random.Random) -> dict[str, Any]:
    if not isinstance(rng, random.Random):
        raise TypeError("只支援序列化 random.Random 實例的亂數狀態")
    version, internal_state, gauss_next = rng.getstate()
    return {
        "version": int(version),
        "state": [int(x) for x in internal_state],
        "gauss_next": float(gauss_next) if gauss_next is not None else None,
    }


def deserialize_rng_state(data: dict[str, Any]) -> tuple[int, tuple[int, ...], float | None]:
    if not isinstance(data, dict):
        raise ValueError("無效的亂數狀態格式")
    version = data.get("version")
    internal_state = data.get("state")
    gauss_next = data.get("gauss_next")
    if version != 3 or not _is_strict_int(version):
        raise ValueError(f"不支援的亂數狀態版本: {version}")
    if (
        not isinstance(internal_state, list)
        or len(internal_state) != 625
        or not all(_is_strict_int(item) for item in internal_state)
    ):
        raise ValueError("無效的 Mersenne Twister 狀態陣列")
    if gauss_next is not None and (isinstance(gauss_next, bool) or not isinstance(gauss_next, (int, float))):
        raise ValueError("無效的高斯快取狀態")
    restored = (version, tuple(internal_state), float(gauss_next) if gauss_next is not None else None)
    probe = random.Random()
    probe.setstate(restored)
    return restored


@dataclass(frozen=True)
class RoomVisit:
    floor: int
    step: int
    room: RoomType
    kills: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "floor": int(self.floor),
            "step": int(self.step),
            "room": self.room.name,
            "kills": int(self.kills),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RoomVisit:
        if not isinstance(data, dict):
            raise ValueError("無效的房間紀錄項目")
        floor = data.get("floor")
        step = data.get("step")
        kills = data.get("kills")
        room_name = data.get("room")
        if not (_is_strict_int(floor) and floor >= 1 and _is_strict_int(step) and step >= 0 and _is_strict_int(kills) and kills >= 0):
            raise ValueError("無效的房間紀錄數值")
        if not isinstance(room_name, str) or room_name not in RoomType.__members__:
            raise ValueError(f"未知的房間類型: {room_name}")
        return cls(floor=floor, step=step, room=RoomType[room_name], kills=kills)


@dataclass(frozen=True)
class RunSnapshot:
    version: int
    slot: str
    seed: int
    floor: int
    step: int
    checkpoint_phase: str
    pending_options: list[str]
    kills: int
    history: list[dict[str, Any]]
    player: dict[str, Any]
    rng_state: dict[str, Any]
    saved_at: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": int(self.version),
            "slot": self.slot,
            "seed": int(self.seed),
            "floor": int(self.floor),
            "step": int(self.step),
            "checkpoint_phase": self.checkpoint_phase,
            "pending_options": list(self.pending_options),
            "kills": int(self.kills),
            "history": [dict(item) for item in self.history],
            "player": dict(self.player),
            "rng_state": dict(self.rng_state),
            "saved_at": float(self.saved_at),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunSnapshot:
        if not isinstance(data, dict):
            raise ValueError("檢查點格式不是 JSON 物件")
        version = data.get("version")
        if not _is_strict_int(version) or version != RUN_SNAPSHOT_VERSION:
            raise ValueError(f"不支援的檢查點版本: {version}")
        slot = data.get("slot")
        seed = data.get("seed")
        floor = data.get("floor")
        step = data.get("step")
        kills = data.get("kills")
        phase = data.get("checkpoint_phase")
        pending_options = data.get("pending_options", [])
        history = data.get("history", [])
        player_data = data.get("player")
        rng_state = data.get("rng_state")
        saved_at = data.get("saved_at", 0.0)

        if not isinstance(slot, str) or not slot:
            raise ValueError("無效的檢查點存檔槽")
        if not (_is_strict_int(seed) and _is_strict_int(floor) and floor >= 1 and _is_strict_int(step) and step >= 0 and _is_strict_int(kills) and kills >= 0):
            raise ValueError("無效的檢查點進度數值")
        if phase not in ("route", "floor_end"):
            raise ValueError(f"無效的檢查點階段: {phase}")
        if not isinstance(pending_options, list) or not all(isinstance(name, str) and name in RoomType.__members__ for name in pending_options):
            raise ValueError("無效的待選路線清單")
        if not isinstance(history, list):
            raise ValueError("無效的探索紀錄清單")
        for item in history:
            RoomVisit.from_dict(item)
        player_probe = DomainPlayer.from_dict(player_data)
        if not player_probe.is_alive():
            raise ValueError("檢查點中的角色已無生命值，無法續玩")
        deserialize_rng_state(rng_state)
        if isinstance(saved_at, bool) or not isinstance(saved_at, (int, float)):
            raise ValueError("無效的檢查點儲存時間")

        return cls(
            version=version,
            slot=slot,
            seed=seed,
            floor=floor,
            step=step,
            checkpoint_phase=phase,
            pending_options=list(pending_options),
            kills=kills,
            history=[dict(item) for item in history],
            player=dict(player_data),
            rng_state=dict(rng_state),
            saved_at=float(saved_at),
        )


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
    checkpoint_phase: str = "route"
    pending_options: list[RoomType] = field(default_factory=list)
    exploration: object = field(init=False, repr=False)

    def __post_init__(self):
        from roguelike.domain.exploration import ExplorationEngine
        self.rng = self.rng if self.rng is not None else random.Random(self.seed)
        self.exploration = ExplorationEngine(self.player, self.rng)

    @property
    def total_kills(self) -> int:
        return self.kills + int(getattr(self.exploration, "unreported_kills", 0))

    def record_room(self, room: RoomType, kills: int) -> None:
        self.kills += kills
        self.history.append(RoomVisit(self.floor, self.step, room, kills))

    def to_snapshot(self, slot: str = "default") -> RunSnapshot:
        return RunSnapshot(
            version=RUN_SNAPSHOT_VERSION,
            slot=slot,
            seed=self.seed,
            floor=self.floor,
            step=self.step,
            checkpoint_phase=self.checkpoint_phase,
            pending_options=[room.name for room in self.pending_options],
            kills=self.total_kills,
            history=[visit.to_dict() for visit in self.history],
            player=self.player.to_dict(),
            rng_state=serialize_rng_state(self.rng),
            saved_at=time.time(),
        )

    @classmethod
    def from_snapshot(cls, snapshot: RunSnapshot, player_cls: type[DomainPlayer] | None = None) -> RunState:
        target_cls = player_cls if player_cls is not None else DomainPlayer
        player = target_cls.from_dict(snapshot.player)
        rng = random.Random()
        rng.setstate(deserialize_rng_state(snapshot.rng_state))
        history = [RoomVisit.from_dict(item) for item in snapshot.history]
        pending_options = [RoomType[name] for name in snapshot.pending_options]
        state = cls(
            player=player,
            seed=snapshot.seed,
            floor=snapshot.floor,
            step=snapshot.step,
            kills=snapshot.kills,
            history=history,
            rng=rng,
            checkpoint_phase=snapshot.checkpoint_phase,
            pending_options=pending_options,
        )
        state.exploration.completed_rooms = len(history)
        state.exploration.kills = snapshot.kills
        return state

    def result(self) -> RunResult:
        ac = self.player.ac_stats
        stats = self.player.combat_stats
        return RunResult(
            peformed_ac=ac.get("peformed", 0),
            perfect_ac=ac.get("perfect", 0), great_ac=ac.get("great", 0),
            good_ac=ac.get("good", 0), miss_ac=ac.get("miss", 0),
            floor_reached=self.floor, kills=self.total_kills, gold=self.player.gold,
            died=self.end_reason == "dead" or not self.player.is_alive(),
            victory=self.end_reason == "victory",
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
            if outcome == "suspend":
                state.end_reason = "suspended"
                return
            if outcome != "complete":
                raise ValueError(f"Unknown floor outcome: {outcome}")
            if state.floor >= final_floor:
                state.end_reason = "victory"
                return
            state.floor += 1
            state.step = 0
            state.checkpoint_phase = "route"
            state.pending_options = []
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
