"""Run: python -m unittest -v test_game.py (headless, no real window)."""
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import json
import random
import tempfile
import unittest
from pathlib import Path

import pygame

from main import App
from persistence import DEFAULTS, add_score, load_scores, load_settings, save_settings
from racer import Race, RoadItem, LANES, FINISH, POWER_LIFETIME
from base import Coin, Enemy


class GameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((600, 800))

    def setUp(self):
        random.seed(77)
        self.race = Race(DEFAULTS, "Test")

    def test_weighted_coins_and_speed(self):
        weights = {Coin(6).weight for _ in range(200)}
        self.assertEqual(weights, {1, 2, 3})
        self.race.coin_score = 29
        self.assertEqual(self.race.enemy_speed, 8)

    def test_coin_collection(self):
        coin = Coin(6)
        coin.weight = 3
        coin.rect.center = self.race.player.rect.center
        coin.y, coin.age = float(coin.rect.y), 0
        self.race.coins.add(coin)
        self.race.update(1 / 60)
        self.assertEqual(self.race.coin_score, 3)
        self.assertEqual(self.race.coin_count, 1)
        self.assertFalse(self.race.coins)

    def test_rows_leave_a_safe_lane(self):
        for _ in range(100):
            race = Race(DEFAULTS, "Spawn")
            race.distance = 2000
            race.spawn_row()
            threats = list(race.traffic) + [h for h in race.hazards if h.kind != "nitro_strip"]
            lanes = {min(range(3), key=lambda lane: abs(LANES[lane] - h.rect.centerx)) for h in threats}
            self.assertLessEqual(len(lanes), 2)
            for threat in threats:
                self.assertFalse(threat.rect.colliderect(race.player.rect))

    def test_power_exclusivity_and_expiry(self):
        self.assertTrue(self.race.collect_power("Nitro"))
        self.assertFalse(self.race.collect_power("Shield"))
        self.assertEqual(self.race.active, "Nitro")
        normal = Race(DEFAULTS, "Test").world_speed
        self.assertGreater(self.race.world_speed, normal)
        self.race.next_row = self.race.next_coin = self.race.next_power = 100
        for _ in range(241):
            self.race.update(1 / 60)
        self.assertIsNone(self.race.active)

    def test_shield_then_traffic_collision(self):
        self.race.collect_power("Shield")
        self.race.collide(Enemy())
        self.assertFalse(self.race.done)
        self.assertIsNone(self.race.active)
        self.race.invulnerable = 0
        self.race.collide(Enemy())
        self.assertTrue(self.race.done)

    def test_oil_and_repair(self):
        oil = RoadItem("oil", 0)
        self.race.hazards.add(oil)
        self.race.collide(oil)
        self.assertGreater(self.race.slow_left, 0)
        obstacle = RoadItem("barrier", 1, 500)
        self.race.hazards.add(obstacle)
        self.assertTrue(self.race.collect_power("Repair"))
        self.assertFalse(self.race.hazards)
        self.assertEqual(self.race.slow_left, 0)
        self.assertIsNone(self.race.active)

    def test_pickup_timeout(self):
        item = RoadItem("Shield", 1)
        item.age = POWER_LIFETIME
        self.race.powers.add(item)
        self.race.update(1 / 60)
        self.assertFalse(self.race.powers)

    def test_difficulty_scales(self):
        self.race.distance = 2400
        self.assertEqual(self.race.stage, 4)
        self.assertGreater(self.race.world_speed, Race(DEFAULTS, "New").world_speed)

    def test_finish_and_score(self):
        self.race.distance = FINISH - 0.01
        self.race.update(1 / 60)
        self.assertTrue(self.race.finished)
        self.assertTrue(self.race.done)
        self.assertEqual(self.race.distance, FINISH)
        self.assertGreaterEqual(self.race.bonus, 1000)

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(load_settings(folder), DEFAULTS)
            preferences = {"sound": False, "car_color": "Gold", "difficulty": "Hard"}
            save_settings(preferences, folder)
            self.assertEqual(load_settings(folder), preferences)
            for i in range(14):
                add_score(f"Driver {i}", i * 10, i * 100, folder)
            scores = load_scores(folder)
            self.assertEqual(len(scores), 10)
            self.assertEqual(scores[0]["score"], 130)
            Path(folder, "settings.json").write_text("{broken", encoding="utf-8")
            Path(folder, "leaderboard.json").write_text("null", encoding="utf-8")
            self.assertEqual(load_settings(folder), DEFAULTS)
            self.assertEqual(load_scores(folder), [])

    def test_screen_smoke(self):
        app = App()
        for state in ("menu", "name", "settings", "board"):
            app.state = state
            app.draw()
            self.assertTrue(app.buttons())
        app.start()
        app.draw()
        app.race.done = True
        app.state = "over"
        app.draw()
        # Here is a real loop entry and a queued quit, without changing JSON.
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        app.run()
        pygame.init()
        pygame.display.set_mode((600, 800))

    def test_long_runs_all_difficulties(self):
        for difficulty in ("Easy", "Normal", "Hard"):
            race = Race(dict(DEFAULTS, difficulty=difficulty), "Stress")
            for _ in range(16000):
                # Here is collision immunity only for this full-course stress test.
                race.invulnerable = 2
                race.update(1 / 60)
                if race.done:
                    break
            self.assertTrue(race.finished, difficulty)


if __name__ == "__main__":
    unittest.main()
