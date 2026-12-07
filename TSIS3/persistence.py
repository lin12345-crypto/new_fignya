"""Validated JSON settings and top ten scores, stored beside the game."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COLORS = {"Blue": (35, 120, 230), "Red": (225, 55, 65),
          "Gold": (245, 190, 40), "Purple": (170, 85, 220)}
DIFFICULTIES = ("Easy", "Normal", "Hard")
DEFAULTS = {"sound": True, "car_color": "Blue", "difficulty": "Normal"}


def read_json(path, fallback):
    # Here is recovery from missing or malformed JSON without crashing.
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fallback


def write_json(path, value):
    # Here is atomic replacement so an interrupted save does not truncate JSON.
    path = Path(path)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def load_settings(root=ROOT):
    data = read_json(Path(root) / "settings.json", {})
    data = data if isinstance(data, dict) else {}
    result = DEFAULTS.copy()
    if isinstance(data.get("sound"), bool):
        result["sound"] = data["sound"]
    if data.get("car_color") in COLORS:
        result["car_color"] = data["car_color"]
    if data.get("difficulty") in DIFFICULTIES:
        result["difficulty"] = data["difficulty"]
    return result


def save_settings(settings, root=ROOT):
    write_json(Path(root) / "settings.json", settings)


def load_scores(root=ROOT):
    data = read_json(Path(root) / "leaderboard.json", [])
    valid = []
    if not isinstance(data, list):
        return valid
    for row in data:
        if not isinstance(row, dict):
            continue
        if (isinstance(row.get("name"), str) and row["name"].strip()
                and type(row.get("score")) is int and row["score"] >= 0
                and type(row.get("distance")) is int and row["distance"] >= 0):
            valid.append({"name": row["name"][:16], "score": row["score"],
                          "distance": row["distance"]})
    return sorted(valid, key=lambda row: (row["score"], row["distance"]), reverse=True)[:10]


def add_score(name, score, distance, root=ROOT):
    scores = load_scores(root)
    scores.append({"name": name.strip()[:16] or "Player", "score": int(score),
                   "distance": int(distance)})
    scores.sort(key=lambda row: (row["score"], row["distance"]), reverse=True)
    write_json(Path(root) / "leaderboard.json", scores[:10])
