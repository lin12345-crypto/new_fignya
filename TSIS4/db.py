"""PostgreSQL only: no JSON/SQLite replacement for leaderboard data."""
from pathlib import Path
import psycopg2

from config import DB


class Database:
    def __init__(self, options=None):
        self.options = dict(DB if options is None else options)

    def query(self, sql, parameters=(), many=False):
        # Here are automatic commit/rollback and explicit connection cleanup.
        connection = psycopg2.connect(**self.options)
        try:
            with connection:
                with connection.cursor() as cursor:
                    cursor.execute(sql, parameters)
                    if cursor.description:
                        return cursor.fetchall() if many else cursor.fetchone()
        finally:
            connection.close()

    def initialize(self):
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        self.query(schema)
        return True

    def personal_best(self, username):
        # Here is parameter binding, not string formatting of user input.
        return self.query("""
            SELECT COALESCE(MAX(s.score), 0)
            FROM players p JOIN game_sessions s ON s.player_id = p.id
            WHERE p.username = %s
        """, (username,))[0]

    def save_result(self, username, score, level):
        connection = psycopg2.connect(**self.options)
        try:
            with connection:
                with connection.cursor() as cursor:
                    # Here is one player row even when the same name plays again.
                    cursor.execute("""
                        INSERT INTO players (username) VALUES (%s)
                        ON CONFLICT (username) DO UPDATE SET username = EXCLUDED.username
                        RETURNING id
                    """, (username,))
                    player_id = cursor.fetchone()[0]
                    cursor.execute("""
                        INSERT INTO game_sessions (player_id, score, level_reached)
                        VALUES (%s, %s, %s)
                    """, (player_id, score, level))
                    cursor.execute("SELECT MAX(score) FROM game_sessions WHERE player_id = %s", (player_id,))
                    return cursor.fetchone()[0]
        finally:
            connection.close()

    def leaderboard(self):
        return self.query("""
            SELECT p.username, s.score, s.level_reached, s.played_at
            FROM game_sessions s JOIN players p ON p.id = s.player_id
            ORDER BY s.score DESC, s.level_reached DESC, s.played_at ASC, s.id ASC
            LIMIT 10
        """, many=True)
