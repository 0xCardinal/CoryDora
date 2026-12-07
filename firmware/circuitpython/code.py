# CoryDora simple keyboard firmware (CircuitPython 10, Glyph Mini 2040)
#
# Pins from the CoryDora schematic:
#   ROW0..2    = GP14, GP15, GP26   (diode cathode side)
#   COLUMN0..2 = GP27, GP28, GP29   (switch side, diode anodes)
#   Encoder A/B = GP4/GP5, encoder button = GP6 (to GND)
#
# Layout as you hold it (screen + knob on top). The PCB is turned 90 degrees,
# so each schematic COLUMN is one of your rows:
#   top row    (COLUMN0 / GP27):  1 2 3
#   middle row (COLUMN1 / GP28):  4 5 6
#   bottom row (COLUMN2 / GP29):  7 8 9
#
# Knob: turn = volume up/down, press = switch layer.
#   Layer 0: as above.
#   Layer 1: a b c / d e f / g h i, matching the number-key positions.
# Every event is also printed over USB serial for debugging.
# Bottom row uses a separate scan to avoid GP29 high-input ghosting.
import time

import board
import digitalio
import keypad
import rotaryio
import usb_hid
from keymap_config import load_keymap
import oled_status as oled
from config_bridge import ConfigBridge, keymap_document

ROW_PINS = (board.GP14, board.GP15, board.GP26)
COL_PINS = (board.GP27, board.GP28, board.GP29)

# Edit /keymap.json to change assignments. Invalid files use safe defaults.
LAYERS = load_keymap()

# Consumer-control usages for the knob
VOL_UP, VOL_DOWN = 0xE9, 0xEA

# GP29 reads high even with a pull-down. Read its keys separately,
# then scan GP27/GP28 and exclude the bottom-row signal from those scans.
# A bottom key and an upper key in the same schematic row cannot be
# distinguished while both are held. Bottom-row keys take priority.
class MatrixEvent:
    def __init__(self, number, pressed):
        self.key_number = number
        self.pressed = pressed


class SeparateBottomMatrix:
    def __init__(self):
        self.rows = [digitalio.DigitalInOut(pin) for pin in ROW_PINS]
        self.cols = [digitalio.DigitalInOut(pin) for pin in COL_PINS]
        for pin in self.rows + self.cols:
            pin.switch_to_input(pull=digitalio.Pull.DOWN)
        self.events = self
        self.pending = []
        self.stable = [False] * 9
        self.count = [0] * 9
        self.last_scan = 0.0

    def get(self):
        if self.pending:
            return self.pending.pop(0)
        now = time.monotonic()
        if now - self.last_scan < 0.01:
            return None
        self.last_scan = now
        bottom = [pin.value for pin in self.rows]
        state = [False] * 9
        for r in range(3):
            state[r * 3 + 2] = bottom[r]
        for c in range(2):
            pin = self.cols[c]
            pin.switch_to_output(value=True)
            time.sleep(0.0001)
            for r in range(3):
                state[r * 3 + c] = self.rows[r].value and not bottom[r]
            pin.switch_to_input(pull=digitalio.Pull.DOWN)
            time.sleep(0.0001)
        for n in range(9):
            if state[n] == self.stable[n]:
                self.count[n] = 0
            else:
                self.count[n] += 1
                if self.count[n] >= 2:
                    self.stable[n] = state[n]
                    self.count[n] = 0
                    self.pending.append(MatrixEvent(n, state[n]))
        return self.pending.pop(0) if self.pending else None


matrix = SeparateBottomMatrix()
knob_button = keypad.Keys((board.GP6,), value_when_pressed=False, pull=True)
encoder = rotaryio.IncrementalEncoder(board.GP4, board.GP5)


def find(usage_page, usage):
    for dev in usb_hid.devices:
        if dev.usage_page == usage_page and dev.usage == usage:
            return dev
    raise RuntimeError("HID device %x/%x not enabled" % (usage_page, usage))


keyboard = find(0x01, 0x06)
consumer = find(0x0C, 0x01)

down = {}  # physical key -> action, preserved across layer changes until release
report = bytearray(8)


def send_keys():
    modifiers = 0
    held = []
    for action in down.values():
        modifiers |= action[0]
        for code in action[1]:
            if code not in held:
                held.append(code)
    report[0] = modifiers
    report[1] = 0
    for i in range(6):
        # Standard HID ErrorRollOver reports avoid silently dropping keys.
        report[2 + i] = 1 if len(held) > 6 else (held[i] if i < len(held) else 0)
    keyboard.send_report(report)


def tap_consumer(code):
    consumer.send_report(code.to_bytes(2, "little"))
    consumer.send_report(b"\x00\x00")


send_keys()
print("CoryDora ready: keymap.json loaded, knob turn = volume, knob press = next layer")

layer = 0
oled.show("%d: %s" % (layer, LAYERS[layer][0]), oled.CONFIG["idle_text"])
last_position = encoder.position


def apply_configuration(compiled, screen, active_layer):
    global LAYERS, layer
    down.clear()
    send_keys()
    LAYERS = compiled
    layer = active_layer
    oled.apply_config(screen)
    oled.show("%d: %s" % (layer, LAYERS[layer][0]), oled.CONFIG["idle_text"])


def device_info():
    return {"layer": layer, "screen_available": oled.screen is not None,
            "matrix": "gp29-separate-row", "simultaneous_keys_limited": True}


bridge = ConfigBridge(keymap_document(), oled.CONFIG, apply_configuration, device_info)
while True:
    event = matrix.events.get()
    while event:
        row, col = divmod(event.key_number, len(COL_PINS))
        if event.pressed:
            action = LAYERS[layer][1][col][row]
            down[event.key_number] = action
        else:
            action = down.pop(event.key_number, None)
        send_keys()
        if action is not None and event.pressed:
            oled.show("%d: %s" % (layer, LAYERS[layer][0]), action[2], kind="key")
            oled.eyes.poke()
        if action is not None:
            print("layer %d key row=GP%s col=GP%s -> %s %s" % (
                layer, ("14", "15", "26")[row], ("27", "28", "29")[col],
                action[2], "down" if event.pressed else "up"))
        event = matrix.events.get()

    event = knob_button.events.get()
    if event and event.pressed:
        layer = (layer + 1) % len(LAYERS)
        oled.show("%d: %s" % (layer, LAYERS[layer][0]), oled.CONFIG["idle_text"])
        print("knob press -> layer", layer, LAYERS[layer][0])

    position = encoder.position
    if position != last_position:
        step = VOL_UP if position > last_position else VOL_DOWN
        for _ in range(abs(position - last_position)):
            tap_consumer(step)
        oled.show("%d: %s" % (layer, LAYERS[layer][0]), "volume up" if step == VOL_UP else "volume down")
        oled.eyes.poke()
        print("knob turn ->", "volume up" if step == VOL_UP else "volume down")
        last_position = position

    oled.update()
    bridge.poll()
    time.sleep(0.002)
