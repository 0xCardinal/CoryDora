"""Load and validate a user-editable CoryDora keymap. No hardware imports."""
import json

DEFAULT_CONFIG = {
    "layers": [
        {"name": "Numbers", "keys": [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]},
        {"name": "Letters", "keys": [["a", "b", "c"], ["d", "e", "f"], ["g", "h", "i"]]},
    ]
}

MODIFIERS = {
    "ctrl": 0x01, "control": 0x01,
    "shift": 0x02,
    "alt": 0x04, "option": 0x04,
    "cmd": 0x08, "command": 0x08, "gui": 0x08, "win": 0x08,
}
NAMED_KEYS = {
    "enter": 0x28, "return": 0x28, "esc": 0x29, "escape": 0x29,
    "backspace": 0x2A, "tab": 0x2B, "space": 0x2C,
    "minus": 0x2D, "equal": 0x2E, "left_bracket": 0x2F,
    "right_bracket": 0x30, "backslash": 0x31, "semicolon": 0x33,
    "quote": 0x34, "grave": 0x35, "comma": 0x36, "period": 0x37,
    "slash": 0x38, "caps_lock": 0x39,
    "print_screen": 0x46, "scroll_lock": 0x47, "pause": 0x48,
    "insert": 0x49, "home": 0x4A, "page_up": 0x4B,
    "delete": 0x4C, "end": 0x4D, "page_down": 0x4E,
    "right": 0x4F, "left": 0x50, "down": 0x51, "up": 0x52,
}


def parse_action(value):
    if not isinstance(value, str):
        raise ValueError("Each key must be a string")
    if value.lower() == "none":
        return (0, (), value)
    tokens = value.split("+")
    modifiers = 0
    codes = []
    for raw in tokens:
        token = raw.strip()
        name = token.lower()
        if name in MODIFIERS:
            modifiers |= MODIFIERS[name]
            continue
        if len(token) == 1 and "a" <= name <= "z":
            code = 0x04 + ord(name) - ord("a")
            if token.isupper():
                modifiers |= MODIFIERS["shift"]
        elif len(token) == 1 and "0" <= token <= "9":
            code = 0x27 if token == "0" else 0x1E + int(token) - 1
        elif name in NAMED_KEYS:
            code = NAMED_KEYS[name]
        elif name.startswith("f") and name[1:].isdigit() and 1 <= int(name[1:]) <= 12:
            code = 0x3A + int(name[1:]) - 1
        else:
            raise ValueError("Unknown key: " + token)
        if code not in codes:
            codes.append(code)
    if len(codes) > 6:
        raise ValueError("A shortcut can contain at most six non-modifier keys")
    return (modifiers, tuple(codes), value)


def compile_keymap(config):
    if not isinstance(config, dict):
        raise ValueError("Keymap must be a JSON object")
    layers = config.get("layers")
    if not isinstance(layers, list) or not 1 <= len(layers) <= 16:
        raise ValueError("Provide between 1 and 16 layers")
    result = []
    for index, layer in enumerate(layers):
        if not isinstance(layer, dict):
            raise ValueError("Each layer must be an object")
        keys = layer.get("keys")
        if not isinstance(keys, list) or len(keys) != 3:
            raise ValueError("Each layer needs three rows of three keys")
        rows = []
        for row in keys:
            if not isinstance(row, list) or len(row) != 3:
                raise ValueError("Each row needs exactly three keys")
            # JSON is left to right; electrical matrix pins run right to left.
            rows.append(tuple(parse_action(value) for value in reversed(row)))
        name = layer.get("name", "Layer " + str(index))
        if not isinstance(name, str):
            raise ValueError("Layer name must be a string")
        result.append((name, tuple(rows)))
    return tuple(result)


def load_keymap(path="/keymap.json"):
    try:
        with open(path, "r") as source:
            config = json.load(source)
        result = compile_keymap(config)
        print("Loaded keymap.json:", len(result), "layers")
        return result
    except (OSError, ValueError, TypeError) as error:
        print("Keymap error; using default numbers/letters:", error)
        return compile_keymap(DEFAULT_CONFIG)
