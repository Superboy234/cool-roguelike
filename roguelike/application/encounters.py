"""Compatibility terminal adapter; rules live in domain.exploration."""
from roguelike.domain.exploration import ExplorationEngine

def _run(method, player, *args, rng=None, engine=None, console=None, **kwargs):
    from roguelike.ui.exploration_driver import drive
    engine = engine if engine is not None else ExplorationEngine(player, rng)
    return drive(getattr(engine, method)(*args, **kwargs), player, console)


def deadly_check(player, base_prob, mode, floor, *, rng=None, engine=None, console=None):
    return _run('deadly_check', player, player, base_prob, mode, floor, rng=rng, engine=engine, console=console)

def generate_encounter(floor, kind, *, rng=None, engine=None, console=None):
    return _run('generate_encounter', None, floor, kind, rng=rng, engine=engine, console=console)

def grant_random_equipment(player, floor, forced_tier=None, *, rng=None, engine=None, console=None):
    return _run('grant_random_equipment', player, player, floor, forced_tier, rng=rng, engine=engine, console=console)

def grant_random_item(player, floor, *, rng=None, engine=None, console=None):
    return _run('grant_random_item', player, player, floor, rng=rng, engine=engine, console=console)

def handle_post_battle_loot(player, floor, room, kills, *, rng=None, engine=None, console=None):
    return _run('handle_post_battle_loot', player, player, floor, room, kills, rng=rng, engine=engine, console=console)

def apply_battle_rewards(player, floor, room, kills, *, rng=None, engine=None, console=None):
    return _run('apply_battle_rewards', player, player, floor, room, kills, rng=rng, engine=engine, console=console)
