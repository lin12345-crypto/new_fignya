"""Real PostgreSQL integration tests, opt in with SNAKE_TEST_DB=1.

Use a separate empty test database. Only rows with a random test username
are inserted and then removed. No existing player scores are modified.
"""
import os
import unittest
from uuid import uuid4

from db import Database


@unittest.skipUnless(os.getenv("SNAKE_TEST_DB") == "1", "Requires configured PostgreSQL test database")
class DatabaseTests(unittest.TestCase):
    def test_real_save_best_top10(self):
        database = Database()
        database.initialize()
        name = "test_'_" + uuid4().hex
        try:
            self.assertEqual(database.personal_best(name), 0)
            self.assertEqual(database.save_result(name, 37, 3), 37)
            self.assertEqual(database.save_result(name, 12, 2), 37)
            self.assertEqual(database.personal_best(name), 37)
            rows = database.leaderboard()
            self.assertLessEqual(len(rows), 10)
            self.assertTrue(any(row[0] == name and row[1] == 37 and row[2] == 3 for row in rows))
            self.assertTrue(all(row[3] is not None for row in rows))
            self.assertEqual(database.query("SELECT COUNT(*) FROM players WHERE username=%s", (name,))[0], 1)
        finally:
            database.query("DELETE FROM game_sessions WHERE player_id IN (SELECT id FROM players WHERE username=%s)", (name,))
            database.query("DELETE FROM players WHERE username=%s", (name,))


if __name__ == "__main__":
    unittest.main()
