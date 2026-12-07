"""Headless logic tests: python -m unittest -v test_game.py."""
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import tempfile
import unittest
from pathlib import Path
import random

import pygame
from game import SnakeGame, INNER, generate_food, reachable
from settings import DEFAULTS, load_settings, save_settings
from main import App


class FakeDatabase:
    def initialize(self): return True
    def personal_best(self, username): return 20
    def leaderboard(self): return []
    def save_result(self, username, score, level): return max(20, score)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((720, 800))

    def setUp(self):
        random.seed(42)
        self.game = SnakeGame(0)

    def ahead(self):
        x, y = self.game.snake[0]
        return x + 1, y

    def test_food_generator_and_full_board(self):
        self.assertEqual({generate_food([])["weight"] for _ in range(200)}, {1, 2, 3})
        self.assertIsNone(generate_food(list(INNER)))
        self.assertNotIn(self.game.food["position"], self.game.snake)

    def test_weight_and_food_count_level(self):
        for i in range(4):
            self.game.food = {"position": self.ahead(), "weight": 3, "created_at": i}
            self.game.step(i)
        self.assertEqual(self.game.score, 12)
        self.assertEqual(self.game.level, 2)
        self.assertEqual(len(self.game.snake), 9)

    def test_poison_removes_two(self):
        self.game.food = None
        self.game.poison = {"position": self.ahead(), "created_at": 0}
        self.game.step(100)
        self.assertEqual(len(self.game.snake), 3)
        self.assertFalse(self.game.done)

    def test_poison_game_over(self):
        self.game.snake = self.game.snake[:3]
        self.game.food = None
        self.game.poison = {"position": self.ahead(), "created_at": 0}
        self.game.step(100)
        self.assertEqual(len(self.game.snake), 1)
        self.assertTrue(self.game.done)

    def test_timed_effects(self):
        base = self.game.speed
        self.game.collect_power("Speed", 100)
        self.assertGreater(self.game.speed, base)
        self.game.timers(5099)
        self.assertEqual(self.game.effect, "Speed")
        self.game.timers(5100)
        self.assertIsNone(self.game.effect)
        self.game.collect_power("Slow", 5200)
        self.assertLess(self.game.speed, base)

    def test_pickup_and_food_timeout(self):
        self.game.power = {"position": (2, 2), "kind": "Shield", "created_at": 0}
        self.game.timers(7999)
        self.assertIsNotNone(self.game.power)
        self.game.timers(8000)
        self.assertIsNone(self.game.power)
        self.assertGreaterEqual(self.game.food["created_at"], 7999)

    def test_shield_wall_and_self(self):
        self.game.snake = [(28, 12), (27, 12), (26, 12)]
        self.game.effect = "Shield"
        old = self.game.snake[:]
        self.game.step(100)
        self.assertFalse(self.game.done)
        self.assertIsNone(self.game.effect)
        self.assertEqual(self.game.snake, old)
        self.assertTrue(set(self.game.snake) <= INNER)
        self.game.snake = [(10, 10), (11, 10), (11, 11), (10, 11)]
        self.game.direction = self.game.next_direction = (1, 0)
        self.game.effect = "Shield"
        self.game.step(200)
        self.assertFalse(self.game.done)
        self.assertIsNone(self.game.effect)

    def test_obstacle_collision(self):
        self.game.blocks = {self.ahead()}
        self.game.step(100)
        self.assertTrue(self.game.done)

    def test_obstacles_connected_and_safe(self):
        for level in range(3, 12):
            self.game.level = level
            self.game.build_obstacles()
            self.assertTrue(self.game.blocks)
            self.assertFalse(set(self.game.snake) & self.game.blocks)
            allowed = INNER - self.game.blocks - set(self.game.snake[1:])
            self.assertEqual(reachable(self.game.snake[0], allowed), allowed)
            for _ in range(10):
                self.game.spawn_food(100)
                self.assertNotIn(self.game.food["position"], self.game.blocks)

    def test_pause_offsets_all_timers(self):
        self.game.collect_power("Speed", 100)
        self.game.resume(10000)
        self.game.timers(10100)
        self.assertEqual(self.game.effect, "Speed")
        self.assertEqual(self.game.effect_until, 15100)

    def test_settings_roundtrip_and_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            data = {"snake_color": [0, 255, 17], "grid": False, "sound": False}
            save_settings(data, path)
            self.assertEqual(load_settings(path), data)
            path.write_text("broken", encoding="utf-8")
            self.assertEqual(load_settings(path), DEFAULTS)

    def test_all_screens(self):
        app = App(FakeDatabase())
        try:
            for state in ("menu", "settings", "board"):
                app.state = state
                app.draw()
            app.start()
            app.draw()
            app.finish()
            app.draw()
            app.worker.shutdown(wait=True)
            app.poll_database()
            self.assertEqual(app.save_status, "Result saved to PostgreSQL")
            self.assertEqual(app.best, 20)
        finally:
            app.worker.shutdown(wait=True)


if __name__ == "__main__":
    unittest.main()
