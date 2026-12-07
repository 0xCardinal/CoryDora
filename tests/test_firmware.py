import ast
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / "firmware/circuitpython"
sys.path.insert(0, str(FW))
import keymap_config as keymap
import screen_config as screen


def source_node(name):
    return next(n for n in ast.parse((FW / "code.py").read_text()).body if getattr(n, "name", None) == name)


class ConfigurationTests(unittest.TestCase):
    def test_default_positions_and_alphabet(self):
        layers = keymap.load_keymap(str(FW / "keymap.json"))
        for c in range(3):
            for r in range(3):
                number = c * 3 + 3 - r
                self.assertEqual(layers[0][1][c][r][1], (29 + number,))
                self.assertEqual(layers[1][1][c][r][1], (3 + number,))

    def test_shortcuts_and_unknown_names(self):
        for name, action in (("cmd+c", (8, (6,))), ("shift+tab", (2, (43,))),
                             ("ctrl+alt+delete", (5, (76,))), ("A", (2, (4,))),
                             ("f12", (0, (69,))), ("none", (0, ())), ("0", (0, (39,)))):
            self.assertEqual(keymap.parse_action(name)[:2], action)
        for bad in ("cmd+", "invalid", "f13", "hello", "a+b+c+d+e+f+g", 7):
            with self.assertRaises(ValueError):
                keymap.parse_action(bad)

    def test_layer_count_shape_and_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "keymap.json"
            expected = keymap.compile_keymap(keymap.DEFAULT_CONFIG)
            self.assertEqual(keymap.load_keymap(str(path)), expected)
            for text in ("{", "null", '{"layers": []}', '{"layers": [{"keys": [["a"]]}]}'):
                path.write_text(text)
                self.assertEqual(keymap.load_keymap(str(path)), expected)
        layer = keymap.DEFAULT_CONFIG["layers"][0]
        self.assertEqual(len(keymap.compile_keymap({"layers": [layer] * 16})), 16)
        with self.assertRaises(ValueError):
            keymap.compile_keymap({"layers": [layer] * 17})

    def test_screen_preferences_and_validation(self):
        self.assertEqual(screen.validate_screen(json.loads((FW / "screen.json").read_text())), screen.DEFAULT_SCREEN)
        for invalid in ({"rotation": 90}, {"contrast": 0}, {"contrast": True}, {"blink": "yes"},
                        {"custom_title": "x" * 22}, {"idle_text": "café"}, {"midi": True}, {"header": []}):
            with self.assertRaises(ValueError):
                screen.validate_screen(invalid)
        self.assertFalse(screen.validate_screen({"enabled": False})["enabled"])

    def test_screen_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "screen.json"
            self.assertEqual(screen.load_screen(str(path)), screen.DEFAULT_SCREEN)
            path.write_text('{"rotation":90}')
            self.assertEqual(screen.load_screen(str(path)), screen.DEFAULT_SCREEN)


class ReportTests(unittest.TestCase):
    def test_shared_modifiers_release_and_rollover(self):
        class Keyboard:
            def send_report(self, report):
                self.last = bytes(report)
        keyboard = Keyboard()
        down = {0: keymap.parse_action("cmd+c"), 1: keymap.parse_action("cmd+v")}
        ns = {"down": down, "report": bytearray(8), "keyboard": keyboard}
        exec(compile(ast.Module(body=[source_node("send_keys")], type_ignores=[]), "report", "exec"), ns)
        ns["send_keys"]()
        self.assertEqual(keyboard.last, bytes([8, 0, 6, 25, 0, 0, 0, 0]))
        del down[0]
        ns["send_keys"]()
        self.assertEqual(keyboard.last, bytes([8, 0, 25, 0, 0, 0, 0, 0]))
        down.clear()
        ns["send_keys"]()
        self.assertEqual(keyboard.last, bytes(8))
        down.update({i: keymap.parse_action(chr(97 + i)) for i in range(7)})
        ns["send_keys"]()
        self.assertEqual(keyboard.last[2:], bytes([1] * 6))


class MatrixTests(unittest.TestCase):
    def setUp(self):
        pressed = self.pressed = set()
        outputs = {}
        rows = (14, 15, 26)
        cols = (27, 28, 29)
        class Pin:
            def __init__(self, name):
                self.name = name
            def switch_to_input(self, pull):
                outputs[self.name] = False
            def switch_to_output(self, value):
                outputs[self.name] = value
            @property
            def value(self):
                r = rows.index(self.name)
                return (2, r) in pressed or any(outputs.get(cols[c], False) and (c, r) in pressed for c in (0, 1))
        class Pull:
            DOWN = 0
        class Digital:
            DigitalInOut = Pin
        Digital.Pull = Pull
        class Time:
            now = 0
            @classmethod
            def monotonic(cls):
                cls.now += 0.02
                return cls.now
            @staticmethod
            def sleep(value):
                pass
        ns = {"ROW_PINS": rows, "COL_PINS": cols, "digitalio": Digital, "time": Time}
        exec(compile(ast.Module(body=[source_node("MatrixEvent"), source_node("SeparateBottomMatrix")], type_ignores=[]), "matrix", "exec"), ns)
        self.matrix = ns["SeparateBottomMatrix"]()

    def sample(self):
        events = []
        for _ in range(20):
            event = self.matrix.get()
            if event:
                events.append((event.key_number, event.pressed))
        return events

    def test_every_key_individually_and_release(self):
        for c in range(3):
            for r in range(3):
                self.pressed.add((c, r))
                self.assertEqual(self.sample(), [(r * 3 + c, True)])
                self.pressed.clear()
                self.assertEqual(self.sample(), [(r * 3 + c, False)])

    def test_known_same_sensing_line_limit(self):
        self.pressed.update({(0, 0), (2, 0)})
        self.assertEqual(self.sample(), [(2, True)])
        self.pressed.remove((2, 0))
        self.assertEqual(self.sample(), [(0, True), (2, False)])


if __name__ == "__main__":
    unittest.main()
