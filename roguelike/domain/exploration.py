"""Resumable exploration: rules yield requests, frontends send decisions back.

All room/event/reward/factory/battle randomness shares this engine's RNG.
Callers must drive each operation to completion; generators are not save files.
"""
from __future__ import annotations

import random

from .battle import BattleEngine
from .event_rules import EventRules
from .room_rules import RoomRules
from .reward_rules import RewardRules
from .rooms import generate_step_options
from roguelike.domain.player import Player
from .talents import TALENT_DATA
from .skills import SKILL_DATA
from .exploration_types import BattleRequest, UpgradeChoice, Notice, RouteChoice, RoomResolved, FloorChoice


class ExplorationEngine(RoomRules, EventRules, RewardRules):
    def __init__(self, player: Player, rng=None):
        self.player = player
        self.rng = rng if rng is not None else random.Random()
        self.completed_rooms = 0
        self.kills = 0
        self.unreported_kills = 0
        self._active_room_kills = 0
        self._busy = False

    def routes(self, floor, step, steps_per_floor=4):
        return generate_step_options(floor, step, steps_per_floor, rng=self.rng)

    def floor(self, floor, steps=4, final_floor=100, start_step=1, initial_options=None, resume_floor_end=False):
        if not resume_floor_end:
            for step in range(start_step, steps + 1):
                if step == start_step and initial_options:
                    options = list(initial_options)
                else:
                    options = self.routes(floor, step, steps)
                while True:
                    choice = yield RouteChoice(floor, step, options)
                    if choice in ("quit", "suspend"):
                        return choice
                    if type(choice) is int and 0 <= choice < len(options):
                        break
                room = options[choice]
                status, kills = yield from self.enter(room, floor)
                yield RoomResolved(floor, step, room, kills)
                if status == "dead" or not self.player.is_alive():
                    return "dead"
            if floor >= final_floor:
                return "complete"
            yield from self.finish_floor()
        while True:
            choice = yield FloorChoice(floor)
            if choice in ("complete", "quit", "suspend"):
                return choice

    def enter(self, room, floor):
        if self._busy:
            raise RuntimeError("An exploration operation is already active")
        if not self.player.is_alive():
            return "dead", 0
        self._busy = True
        self._active_room_kills = 0
        try:
            result = yield from self.handle_room(room, self.player, floor)
            self.completed_rooms += 1
            self.kills += result[1]
            self._active_room_kills = 0
            return result
        except BaseException:
            self.unreported_kills += self._active_room_kills
            self._active_room_kills = 0
            raise
        finally:
            self._busy = False

    def fight(self, player, enemies, can_escape=True):
        engine = BattleEngine(player, enemies, can_escape, rng=self.rng)
        try:
            result = yield BattleRequest(engine)
            if engine.outcome is None or result != engine.outcome:
                raise ValueError("Battle must finish before exploration resumes")
            return result
        finally:
            self._active_room_kills += sum(1 for e in enemies if not e.is_alive())
            engine.close()

    def survive(self, player):
        engine = BattleEngine(player, [], rng=self.rng)
        alive = engine.check_survival_mechanics(player)
        for event in engine.drain_events():
            yield event
        return alive

    def finish_floor(self):
        healed = Player.heal_percent(self.player, .2)
        yield Notice("floor_rest", {"amount": healed})
        return healed

    def gain_exp(self, player, amount):
        yield from Player.gain_exp_steps(player, amount, rng=self.rng)
