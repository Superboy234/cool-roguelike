"""Requests and notices exchanged with any exploration frontend."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Notice:
    kind: str
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Choice:
    prompt: Notice
    valid: set[str] | None = None
    default: str | None = None


@dataclass(frozen=True)
class Pause:
    pass


@dataclass(frozen=True)
class UpgradeChoice:
    level: int
    options: list[dict]


@dataclass(frozen=True)
class BattleRequest:
    engine: Any


@dataclass(frozen=True)
class RouteChoice:
    floor: int
    step: int
    options: list


@dataclass(frozen=True)
class RoomResolved:
    floor: int
    step: int
    room: Any
    kills: int


@dataclass(frozen=True)
class FloorChoice:
    floor: int
