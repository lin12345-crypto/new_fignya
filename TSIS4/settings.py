"""Only visual/audio preferences are stored in JSON."""
import json
from pathlib import Path

SETTINGS_PATH = Path(__file__).with_name("settings.json")
DEFAULTS = {"snake_color": [55, 205, 120], "grid": True, "sound": True}


def load_settings(path=SETTINGS_PATH):
    result = {**DEFAULTS, "snake_color": list(DEFAULTS["snake_color"])}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return result
    if not isinstance(data, dict):
        return result
    color = data.get("snake_color")
    if (isinstance(color, list) and len(color) == 3
            and all(type(value) is int and 0 <= value <= 255 for value in color)):
        result["snake_color"] = color
    for key in ("grid", "sound"):
        if type(data.get(key)) is bool:
            result[key] = data[key]
    return result


def save_settings(settings, path=SETTINGS_PATH):
    path = Path(path)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    temp.replace(path)
