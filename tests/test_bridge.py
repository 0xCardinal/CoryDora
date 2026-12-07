import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

FW = Path(__file__).resolve().parents[1] / "firmware/circuitpython"
sys.path.insert(0, str(FW))
sys.modules.setdefault("usb_cdc", SimpleNamespace(data=None))
from config_bridge import ConfigBridge, MAX_FRAME
from keymap_config import DEFAULT_CONFIG
from screen_config import DEFAULT_SCREEN


class Port:
    connected = True
    def __init__(self):
        self.incoming = bytearray()
        self.sent = bytearray()
    @property
    def in_waiting(self):
        return len(self.incoming)
    def read(self, count):
        result = bytes(self.incoming[:count])
        del self.incoming[:count]
        return result
    def write(self, data):
        count = min(17, len(data))
        self.sent.extend(data[:count])
        return count


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.port = Port()
        self.calls = []
        self.bridge = ConfigBridge(DEFAULT_CONFIG, DEFAULT_SCREEN, lambda *args: self.calls.append(args), lambda: {"layer": 0}, self.port)

    def exchange(self, frame):
        self.port.incoming.extend(frame)
        for _ in range(3000):
            self.bridge.poll()
            if b"\n" in self.port.sent:
                return json.loads(bytes(self.port.sent).split(b"\n")[0])
        self.fail("No complete response")

    def test_handshake_and_partial_writes(self):
        result = self.exchange(b'{"id":1,"op":"hello"}\n')
        self.assertEqual(result["result"]["protocol"], 1)
        self.assertEqual(result["id"], 1)

    def test_apply_validates_both_configs_before_any_change(self):
        with self.assertRaises(ValueError):
            self.bridge.handle({"op": "apply", "keymap": DEFAULT_CONFIG, "screen": {"rotation": 90}})
        self.assertEqual(self.calls, [])
        result = self.bridge.handle({"op": "apply", "keymap": DEFAULT_CONFIG, "screen": DEFAULT_SCREEN, "layer": 1})
        self.assertFalse(result["persistent"])
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][2], 1)

    def test_bad_operation_and_malformed_json_do_not_execute_code(self):
        self.assertFalse(self.exchange(b'{"id":2,"op":"exec","code":"print(1)"}\n')["ok"])
        self.assertEqual(self.calls, [])
        self.port.sent.clear()
        self.assertFalse(self.exchange(b'broken json\n')["ok"])

    def test_frame_limit_and_disconnect(self):
        result = self.exchange(b'x' * (MAX_FRAME + 1))
        self.assertIn("too large", result["error"])
        self.port.connected = False
        self.bridge.input.extend(b'incomplete')
        self.bridge.poll()
        self.assertEqual(self.bridge.input, bytearray())


if __name__ == "__main__":
    unittest.main()
