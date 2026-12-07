"""Validated OLED preferences shared by firmware and the web configurator."""
import json

DEFAULT_SCREEN = {
    "enabled": True,
    "rotation": 180,
    "contrast": 160,
    "show_eyes": True,
    "blink": True,
    "header": "layer",
    "custom_title": "CoryDora",
    "idle_text": "ready",
    "show_keypress": True,
}


def validate_screen(value):
    if not isinstance(value, dict):
        raise ValueError("Screen config must be an object")
    unknown = set(value) - set(DEFAULT_SCREEN)
    if unknown:
        raise ValueError("Unknown screen option: " + str(next(iter(unknown))))
    result = dict(DEFAULT_SCREEN)
    result.update(value)
    for name in ("enabled", "show_eyes", "blink", "show_keypress"):
        if not isinstance(result[name], bool):
            raise ValueError(name + " must be true or false")
    if type(result["rotation"]) is not int or result["rotation"] not in (0, 180):
        raise ValueError("rotation must be 0 or 180")
    if type(result["contrast"]) is not int or not 16 <= result["contrast"] <= 255:
        raise ValueError("contrast must be an integer from 16 to 255")
    if result["header"] not in ("layer", "custom"):
        raise ValueError("header must be layer or custom")
    for name in ("custom_title", "idle_text"):
        text = result[name]
        if not isinstance(text, str) or len(text) > 21 or any(ord(c) < 32 or ord(c) > 126 for c in text):
            raise ValueError(name + " must contain at most 21 printable ASCII characters")
    return result


def load_screen(path="/screen.json"):
    try:
        with open(path, "r") as source:
            result = validate_screen(json.load(source))
        print("Loaded screen.json")
        return result
    except (OSError, ValueError, TypeError) as error:
        print("Screen config error; using defaults:", error)
        return dict(DEFAULT_SCREEN)
