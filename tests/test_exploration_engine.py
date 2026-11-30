"""A few integrated checks for the complete exploration boundary."""
from dataclasses import asdict
import json
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

from roguelike.domain.player import Player
from roguelike.domain.exploration import ExplorationEngine
from roguelike.domain.exploration_types import (
    Notice, Choice, UpgradeChoice, BattleRequest, RouteChoice, RoomResolved, FloorChoice,
)
from roguelike.domain.event_rules import EVENTS
from roguelike.domain.rooms import RoomType
from roguelike.domain.battle import Action
from roguelike.ui.exploration_driver import format_notice


def drive_headless(operation, choice="1"):
    answer = None
    trace = []
    for _ in range(3000):
        try:
            request = operation.send(answer)
        except StopIteration as done:
            return done.value, trace
        answer = None
        if isinstance(request, Notice):
            # Presentation is checked separately, never called by the rules.
            trace.append(asdict(request))
        elif isinstance(request, Choice):
            answer = "0" if request.prompt.kind == "shop_choice" else choice
            if request.valid is not None and answer not in request.valid:
                answer = request.default or sorted(request.valid)[0]
        elif isinstance(request, UpgradeChoice):
            answer = 0
        elif isinstance(request, BattleRequest):
            battle = request.engine
            for _ in range(1000):
                battle.begin_turn()
                if battle.outcome:
                    break
                target = next(i for i, enemy in enumerate(battle.enemies) if enemy.is_alive())
                battle.act(Action("attack", target, qte={"rating":"perfect"}))
            answer = battle.outcome
            trace.extend(asdict(event) for event in battle.drain_events())
        elif isinstance(request, RouteChoice):
            answer = 0
        elif isinstance(request, FloorChoice):
            answer = "quit"
        elif isinstance(request, RoomResolved):
            trace.append({"room": request.room.name, "kills": request.kills})
    raise AssertionError("Exploration did not finish")


class ExplorationEngineTests(unittest.TestCase):
    def engine(self, seed):
        player = Player("無介面", 10000, 9000, 500, 100)
        player.gold = 1000
        return ExplorationEngine(player, random.Random(seed))

    def test_all_rooms_and_event_choices_work_without_terminal(self):
        scenarios = [(room, None, "1") for room in RoomType]
        scenarios += [(None, event.func, str(choice)) for event in EVENTS for choice in (1, 2, 3)]
        for room, event, choice in scenarios:
            with self.subTest(room=room, event=event, choice=choice):
                engine = self.engine(42)
                operation = engine.enter(room, 3) if room else getattr(engine, event)(engine.player, 3)
                with patch("builtins.input", side_effect=AssertionError), patch("builtins.print", side_effect=AssertionError):
                    result, trace = drive_headless(operation, choice)
                self.assertIn(result[0], ("alive", "dead"))
                json.dumps(trace)
                for item in trace:
                    if "v0" in item["data"] or item["kind"].startswith(("room_rules", "event_rules", "reward_rules")):
                        format_notice(Notice(item["kind"], item["data"]))

    def test_same_seed_replays_routes_events_rewards_without_global_random(self):
        results = []
        original = random.getstate()
        for _ in range(2):
            engine = self.engine(123)
            trace = []
            with patch("random.random", side_effect=AssertionError), patch("random.choice", side_effect=AssertionError):
                trace.append([room.name for room in engine.routes(4, 1)])
                for room in (RoomType.MONSTER, RoomType.TREASURE, RoomType.EVENT, RoomType.ELITE):
                    result, events = drive_headless(engine.enter(room, 4))
                    trace.extend(events)
                result, events = drive_headless(engine.floor(5))
                self.assertEqual(result, "quit")
                trace.extend(events)
            results.append((trace, engine.player.hp, engine.player.gold, engine.player.talents,
                            [item.name for item in engine.player.inventory], engine.kills))
        self.assertEqual(results[0], results[1])
        self.assertEqual(original, random.getstate())

    def test_import_is_headless_and_unfinished_battle_cannot_grant_rewards(self):
        subprocess.run([sys.executable, "-c", "import sys; import roguelike.domain.exploration; "
                        "assert not {'rich','combat','rooms','events','utils'} & sys.modules.keys()"], check=True)
        engine = self.engine(1)
        operation = engine.enter(RoomType.MONSTER, 1)
        request = next(operation)
        while not isinstance(request, BattleRequest):
            request = operation.send(None)
        gold = engine.player.gold
        with self.assertRaises(ValueError):
            operation.send("win")
        self.assertEqual(engine.player.gold, gold)
        self.assertEqual(engine.completed_rooms, 0)
