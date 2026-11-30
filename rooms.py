"""Compatibility terminal adapter; rules live in domain.exploration."""
from roguelike.domain.exploration import ExplorationEngine

def _run(method, player, *args, rng=None, engine=None, console=None, **kwargs):
    from roguelike.ui.exploration_driver import drive
    engine = engine if engine is not None else ExplorationEngine(player, rng)
    return drive(getattr(engine, method)(*args, **kwargs), player, console)

from roguelike.domain.rooms import RoomType, generate_step_options
from roguelike.domain.room_rules import SHOP_ITEM_TEMPLATES

def _generate_shop_inventory(floor, *, rng=None, engine=None, console=None):
    return _run('_generate_shop_inventory', None, floor, rng=rng, engine=engine, console=console)

def _do_shop(player, floor, *, rng=None, engine=None, console=None):
    return _run('_do_shop', player, player, floor, rng=rng, engine=engine, console=console)

def _do_treasure(player, floor, rare=False, *, rng=None, engine=None, console=None):
    return _run('_do_treasure', player, player, floor, rare, rng=rng, engine=engine, console=console)

def _do_campfire(player, *, rng=None, engine=None, console=None):
    return _run('_do_campfire', player, player, rng=rng, engine=engine, console=console)

def _do_trap(player, floor, *, rng=None, engine=None, console=None):
    return _run('_do_trap', player, player, floor, rng=rng, engine=engine, console=console)

def _choose_event(floor, *, rng=None, engine=None, console=None):
    return _run('_choose_event', None, floor, rng=rng, engine=engine, console=console)

def _do_event(player, floor, *, rng=None, engine=None, console=None):
    return _run('_do_event', player, player, floor, rng=rng, engine=engine, console=console)

def handle_room(room, player, floor, *, rng=None, engine=None, console=None):
    from roguelike.ui.exploration_driver import drive
    engine = engine if engine is not None else ExplorationEngine(player, rng)
    return drive(engine.enter(room, floor), player, console)

from roguelike.application.encounters import (
 deadly_check as _deadly_check, generate_encounter as _generate_encounter,
 grant_random_equipment as _grant_random_equipment, grant_random_item as _grant_random_item,
 apply_battle_rewards as _apply_battle_rewards)
