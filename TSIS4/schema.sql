CREATE TABLE IF NOT EXISTS players (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS game_sessions (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id),
    score INTEGER NOT NULL CHECK (score >= 0),
    level_reached INTEGER NOT NULL CHECK (level_reached >= 1),
    played_at TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS sessions_score_idx
ON game_sessions (score DESC, level_reached DESC, played_at ASC);
