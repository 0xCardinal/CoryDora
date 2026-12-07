# Setup and customization

This fork adds a CircuitPython application, browser configurator, and editable JSON files to the CoryDora tested in the build story. Upstream QMK is a separate option.

## Compatibility

The tested pad reports CircuitPython 10.3.2 and board ID pcbcupid_glyph_mini_2040. USB identity alone does not prove which physical board is installed. Check the controller and wiring before choosing a base firmware image.

| Function | Pins |
|---|---|
| Matrix cathode side | GP14, GP15, GP26 |
| Top, middle, bottom physical rows | GP27, GP28, GP29 |
| Encoder A and B | GP4, GP5 |
| Encoder button | GP6 to ground |
| OLED SDA, SCL | GP2, GP3 |
| Display | SSD1306, 128 by 32, I2C 0x3C |

Required CircuitPython modules include usb_hid, keypad, digitalio, rotaryio, displayio, i2cdisplaybus, and usb_cdc. This application ZIP is not a UF2 image and cannot install CircuitPython on a QMK-only device. Choose the image for your actual controller from [CircuitPython downloads](https://circuitpython.org/downloads).

## Install the application

1. Back up CIRCUITPY, including any existing boot.py and custom JSON. Merge existing boot settings rather than blindly discarding them.
2. Extract the application ZIP and copy its contents into the root of CIRCUITPY, including lib/. Do not copy only the containing folder.
3. Unplug and reconnect. A code reload alone does not apply a changed USB descriptor from boot.py.
4. Check the nine keys, press the knob for the letter layer, and turn it for volume. The screen should show the active layer and eyes.

The root needs boot.py, code.py, keymap_config.py, screen_config.py, config_bridge.py, oled_status.py, keymap.json, screen.json, device.json, and lib/. Keep the application modules together when updating. Replacing code.py with an unrelated older version caused a previous regression.

## Connect from the browser

Use the [configurator](https://0xcardinal.github.io/CoryDora/) in a browser supporting Web Serial and directory access, such as desktop Chrome or Edge. GitHub Pages provides HTTPS. Other browsers can still edit and download configurations; API support varies by browser and operating system.

Choose Connect CoryDora and select the data port. CircuitPython exposes a console and a separate configuration port. On the tested Mac they were /dev/cu.usbmodem101 and /dev/cu.usbmodem103, but names vary. Selecting the console causes a handshake timeout; choose the other port. Close another serial monitor if it holds the device open.

Connecting replaces the local editor draft with the configuration currently running on the pad. Apply live validates and sends the draft, including the selected layer, over the data port. Changes are in RAM and disappear on restart.

The protocol accepts hello, get_config, and apply. It does not expose a REPL, evaluate code, write firmware, or contact an external service. The browser asks for device and directory permissions when you use those functions.

## Save permanently

Choose Save to CIRCUITPY, select the drive root, and grant write access. The site checks device.json, validates both files, and writes keymap.json and screen.json. It stores the prior contents in browser storage when available. Reconnect to verify persistence.

These are host-side file writes. CircuitPython does not take write ownership away from the computer. The two-file update is not atomic: if interrupted, reconnect and repeat it. A save can reload CircuitPython and interrupt the serial connection.

If direct saving is unavailable, download the configurations, unzip them, and copy both files to CIRCUITPY manually. Downloads work without a device attached.

## Keymap format

There must be 1 to 16 layers, each with a name and three rows of three strings. Arrays use human-facing order; the loader handles electrical pin order. The knob cycles layers in array order.

```json
{
  "layers": [
    {
      "name": "Mac shortcuts",
      "keys": [
        ["cmd+c", "cmd+v", "cmd+x"],
        ["cmd+z", "cmd+shift+z", "cmd+a"],
        ["tab", "enter", "none"]
      ]
    }
  ]
}
```

Supported names: letters a to z, digits 0 to 9, f1 to f12, enter, return, esc, escape, backspace, tab, space, caps_lock, insert, home, page_up, delete, end, page_down, right, left, down, up, print_screen, scroll_lock, and pause.

Punctuation uses minus, equal, left_bracket, right_bracket, backslash, semicolon, quote, grave, comma, period, and slash. Combine with ctrl or control, shift, alt or option, and cmd, command, gui, or win using +. Uppercase letters add Shift. Modifier-only keys can be held; none disables a position.

Shortcuts are simultaneous combinations, not typed text or sequences. Host keyboard layout and application bindings determine the result. A bad file falls back to the number and alphabet layers; errors appear on the serial console. Invalid live requests are rejected without applying them.

## Screen format

```json
{
  "enabled": true,
  "rotation": 180,
  "contrast": 160,
  "show_eyes": true,
  "blink": true,
  "header": "layer",
  "custom_title": "CoryDora",
  "idle_text": "ready",
  "show_keypress": true
}
```

Rotation is 0 or 180; contrast is an integer from 16 to 255. Header is layer or custom. Title and idle text accept up to 21 printable ASCII characters. The display clips to 15 characters with eyes, or 21 without. Preview font and brightness are approximate.

Bad screen JSON uses defaults. OLED failures are isolated from the keyboard. If live configuration reports screen_available as false, check the I2C wiring, address, and display libraries. Software settings cannot repair missing connections.

## Limitations

GP29 read high with both internal pull settings on the tested pad. The scanner reads that row separately, then scans GP27 and GP28 while subtracting the bottom-row signal. All nine individual keys worked. A bottom key can mask an upper key on the same sensing wire when both are held; the bottom key takes priority.

This is a persistent workaround, not a confirmed repair of the electrical cause. No arbitrary-chord guarantee is made. A shortcut emitted by one physical key can still contain several keyboard usages and modifiers. More than six active non-modifier usages produces an HID rollover error report.

Native MIDI, text macros, arbitrary encoder actions, and service integrations are not implemented. See the [customization guide](https://github.com/0xCardinal/CoryDora/blob/main/docs/customization.md).

## Recovery

Fix malformed JSON on CIRCUITPY and reconnect. If a Python update crashes, restore the complete known-good application bundle. If a boot.py change causes safe mode, follow your board's CircuitPython recovery instructions and restore your saved boot.py. Keep a backup before experimenting with USB behavior.

The debugging session's pre-browser application already had working keys and an OLED, but no live protocol or screen.json. Its earliest original backup predates the scanner fix and restores the dead row if used unchanged.

Read the [build story](https://0xcardinal.github.io/CoryDora/blog.html) for the experiments, evidence, and remaining questions.
