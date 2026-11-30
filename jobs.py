"""Compatibility facade for legacy callers; new code imports domain/ui layers."""
from __future__ import annotations

from roguelike.domain.jobs import (
    JOBS,
    JOBS_LIST,
    Job,
    _find_equipment,
    available_job_ids,
    create_player_from_job,
)


def choose_starting_player(profile, name: str, *, rng=None):
    from roguelike.ui.jobs import choose_starting_player as _choose_starting_player

    return _choose_starting_player(profile, name, rng=rng)


__all__ = [
    "Job",
    "JOBS_LIST",
    "JOBS",
    "_find_equipment",
    "available_job_ids",
    "create_player_from_job",
    "choose_starting_player",
]
