"""Compatibility terminal adapter; rules live in domain.exploration."""
from roguelike.domain.exploration import ExplorationEngine

def _run(method, player, *args, rng=None, engine=None, console=None, **kwargs):
    from roguelike.ui.exploration_driver import drive
    engine = engine if engine is not None else ExplorationEngine(player, rng)
    return drive(getattr(engine, method)(*args, **kwargs), player, console)

from roguelike.domain.event_rules import EVENTS, EventDef

def _event_mysterious_altar(player, floor, *, rng=None, engine=None, console=None):
    return _run('_event_mysterious_altar', player, player, floor, rng=rng, engine=engine, console=console)

def _event_wandering_traveler(player, floor, *, rng=None, engine=None, console=None):
    return _run('_event_wandering_traveler', player, player, floor, rng=rng, engine=engine, console=console)

def _event_cursed_pages(player, floor, *, rng=None, engine=None, console=None):
    return _run('_event_cursed_pages', player, player, floor, rng=rng, engine=engine, console=console)

def _event_forgotten_fountain(player, floor, *, rng=None, engine=None, console=None):
    return _run('_event_forgotten_fountain', player, player, floor, rng=rng, engine=engine, console=console)

def _event_abandoned_armory(player, floor, *, rng=None, engine=None, console=None):
    return _run('_event_abandoned_armory', player, player, floor, rng=rng, engine=engine, console=console)

def _event_gambling_imp(player, floor, *, rng=None, engine=None, console=None):
    return _run('_event_gambling_imp', player, player, floor, rng=rng, engine=engine, console=console)

def _event_collapsed_tunnel(player, floor, *, rng=None, engine=None, console=None):
    return _run('_event_collapsed_tunnel', player, player, floor, rng=rng, engine=engine, console=console)

def _event_glowing_mushrooms(player, floor, *, rng=None, engine=None, console=None):
    return _run('_event_glowing_mushrooms', player, player, floor, rng=rng, engine=engine, console=console)
