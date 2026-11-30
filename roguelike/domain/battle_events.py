"""Serializable facts emitted by battle rules; contains no display text."""
from dataclasses import dataclass, field
from typing import Any

@dataclass(frozen=True)
class BattleEvent:
    kind: str
    data: dict[str, Any] = field(default_factory=dict)
