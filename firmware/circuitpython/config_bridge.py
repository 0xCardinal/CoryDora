"""Bounded, nonblocking JSON protocol on the USB CDC data port, never the REPL."""
import json
import usb_cdc
from keymap_config import compile_keymap, DEFAULT_CONFIG
from screen_config import validate_screen

PROTOCOL = 1
MAX_FRAME = 32768


def keymap_document(path="/keymap.json"):
    try:
        with open(path, "r") as source:
            document = json.load(source)
        compile_keymap(document)
        return document
    except (OSError, ValueError, TypeError):
        return DEFAULT_CONFIG


class ConfigBridge:
    def __init__(self, keymap, screen, apply, info, port=None):
        self.keymap = keymap
        self.screen = dict(screen)
        self.apply = apply
        self.info = info
        self.port = usb_cdc.data if port is None else port
        self.input = bytearray()
        self.output = b""
        if self.port is not None:
            self.port.timeout = 0
            self.port.write_timeout = 0
            print("Configurator data port ready: protocol", PROTOCOL)
        else:
            print("Configurator data port unavailable; install boot.py and power-cycle")

    def handle(self, request):
        if not isinstance(request, dict):
            raise ValueError("Request must be an object")
        operation = request.get("op")
        if operation == "hello":
            return {"device": "corydora", "application": "corydora-circuitpython", "protocol": PROTOCOL,
                    "persistence": "host-files", "features": ["keymap", "screen", "live-apply"]}
        if operation == "get_config":
            return {"keymap": self.keymap, "screen": self.screen, "state": self.info()}
        if operation == "apply":
            document = request.get("keymap")
            compiled = compile_keymap(document)
            screen = validate_screen(request.get("screen"))
            layer = request.get("layer", 0)
            if type(layer) is not int or not 0 <= layer < len(compiled):
                raise ValueError("Invalid active layer")
            self.apply(compiled, screen, layer)
            self.keymap = document
            self.screen = screen
            return {"applied": True, "persistent": False, "state": self.info()}
        raise ValueError("Unknown operation")

    def poll(self):
        port = self.port
        if port is None:
            return
        try:
            if not port.connected:
                self.input = bytearray()
                self.output = b""
                return
            if self.output:
                written = port.write(self.output) or 0
                self.output = self.output[written:]
                if self.output:
                    return
            if port.in_waiting:
                incoming = port.read(min(port.in_waiting, 2048))
                if incoming:
                    self.input.extend(incoming)
            if len(self.input) > MAX_FRAME:
                self.input = bytearray()
                self.output = b'{"id":null,"ok":false,"error":"Request too large"}\n'
                return
            if b"\n" not in self.input:
                return
            line, _, remainder = self.input.partition(b"\n")
            self.input = bytearray(remainder)
            identity = None
            try:
                request = json.loads(line.decode("utf-8"))
                if isinstance(request, dict):
                    identity = request.get("id")
                    if type(identity) not in (str, int) or len(str(identity)) > 64:
                        raise ValueError("Request id must be a short string or integer")
                result = self.handle(request)
                response = {"id": identity, "ok": True, "result": result}
            except (ValueError, TypeError, UnicodeError) as error:
                response = {"id": identity, "ok": False, "error": str(error)}
            self.output = (json.dumps(response) + "\n").encode("utf-8")
            if len(self.output) > MAX_FRAME:
                self.output = b'{"id":null,"ok":false,"error":"Response too large"}\n'
        except OSError:
            self.input = bytearray()
            self.output = b""
