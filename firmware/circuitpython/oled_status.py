"""Optional OLED status and eyes, isolated from keyboard scanning."""
import time
import board
from screen_config import load_screen

CONFIG = load_screen()

# ---- OLED (SSD1306 128x32 on I2C: SDA=GP2, SCL=GP3, address 0x3C) ----
# Needs lib/adafruit_displayio_ssd1306.py and lib/adafruit_display_text/.
# If anything here fails, the keyboard still works without the screen.
OLED_ROTATION = CONFIG["rotation"]  # supported orientations: 0 or 180
screen = None
try:
    import busio
    import displayio
    import i2cdisplaybus
    import terminalio
    import adafruit_displayio_ssd1306
    from adafruit_display_text import label

    displayio.release_displays()
    _i2c = busio.I2C(board.GP3, board.GP2)  # SCL, SDA
    _bus = i2cdisplaybus.I2CDisplayBus(_i2c, device_address=0x3C)
    _display = adafruit_displayio_ssd1306.SSD1306(
        _bus, width=128, height=32, rotation=OLED_ROTATION)
    _display.brightness = CONFIG["contrast"] / 255 if CONFIG["enabled"] else 0
    _group = displayio.Group()
    _line1 = label.Label(terminalio.FONT, text="CoryDora", x=2, y=7)
    _line2 = label.Label(terminalio.FONT, text="", x=2, y=23)
    _group.append(_line1)
    _group.append(_line2)

    # Two little eyes (16x12 pixels, drawn 2x) on the right edge of the screen.
    _eyes = displayio.Bitmap(16, 12, 2)
    _pal = displayio.Palette(2)
    _pal[0] = 0x000000
    _pal[1] = 0xFFFFFF
    _eyes_group = displayio.Group(scale=2, x=94, y=4)
    _eyes_group.append(displayio.TileGrid(_eyes, pixel_shader=_pal))
    if CONFIG["show_eyes"]:
        _group.append(_eyes_group)

    _display.root_group = _group
    screen = (_line1, _line2)
    print("OLED ready: SSD1306 128x32 on GP2/GP3")
except Exception as e:  # noqa: BLE001 - screen is optional
    print("OLED disabled:", e)

# One eye, 6 wide x 10 tall. Both eyes use the same picture.
EYE = {
    "open": (
        ".####.",
        "######",
        "#..###",  # the little shine
        "#..###",
        "######",
        "######",
        "######",
        "######",
        "######",
        ".####.",
    ),
    "blink": (
        "......",
        "......",
        "......",
        "......",
        "......",
        "......",
        "#....#",
        ".####.",
        "......",
        "......",
    ),
    "happy": (  # ^ ^
        "......",
        "......",
        "......",
        "..##..",
        ".####.",
        "##..##",
        "#....#",
        "......",
        "......",
        "......",
    ),
}
EYE_LEFT_X = (1, 9)  # where each eye starts inside the 16-pixel-wide bitmap


def draw_eyes(mood):
    if not screen or not CONFIG["enabled"] or not CONFIG["show_eyes"]:
        return
    _eyes.fill(0)
    for x0 in EYE_LEFT_X:
        for r, row in enumerate(EYE[mood]):
            for c, ch in enumerate(row):
                if ch == "#":
                    _eyes[x0 + c, 1 + r] = 1


class Eyes:
    """Blinks every few seconds; goes ^ ^ for a moment after any key."""

    def __init__(self):
        self.mood = None
        self.happy_until = 0
        self.next_blink = time.monotonic() + 3

    def poke(self):
        self.happy_until = time.monotonic() + 0.8

    def update(self):
        now = time.monotonic()
        if now < self.happy_until:
            mood = "happy"
        elif CONFIG["blink"] and now >= self.next_blink:
            mood = "blink"
            if now >= self.next_blink + 0.15:
                self.next_blink = now + 2.5 + (now * 7.3) % 2  # a little irregular
        else:
            mood = "open"
        if mood != self.mood:
            draw_eyes(mood)
            self.mood = mood


eyes = Eyes()


def show(line1, line2="", kind="status"):
    global screen
    if screen and CONFIG["enabled"]:
        if kind == "key" and not CONFIG["show_keypress"]:
            return
        width = 15 if CONFIG["show_eyes"] else 21
        if CONFIG["header"] == "custom":
            line1 = CONFIG["custom_title"]
        try:
            screen[0].text = str(line1)[:width]
            screen[1].text = str(line2)[:width]
        except Exception as error:
            print("OLED update disabled:", error)
            screen = None


def update():
    global screen
    if screen and CONFIG["enabled"] and CONFIG["show_eyes"]:
        try:
            eyes.update()
        except Exception as error:
            print("OLED animation disabled:", error)
            screen = None


def apply_config(config):
    global CONFIG, screen
    CONFIG = dict(config)
    if screen is None:
        return
    try:
        _display.rotation = CONFIG["rotation"]
        _display.brightness = CONFIG["contrast"] / 255 if CONFIG["enabled"] else 0
        present = _eyes_group in _group
        if CONFIG["show_eyes"] and not present:
            _group.append(_eyes_group)
        elif not CONFIG["show_eyes"] and present:
            _group.remove(_eyes_group)
        eyes.mood = None
        if CONFIG["enabled"]:
            eyes.update()
    except Exception as error:
        print("OLED live update disabled:", error)
        screen = None
