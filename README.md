# CoryDora firmware and configurator

A fork of [Balu's CoryDora](https://github.com/balub/CoryDora), preserving the original open hardware and adding a CircuitPython application, visual configurator, and full build and debugging story.

**[Open the configurator](https://0xcardinal.github.io/CoryDora/)** · **[Setup and customization](docs/getting-started.md)** · **[Read the story](docs/blog.md)**

## What works

- Nine individually tested keys, editable through keymap.json; 1 to 16 layers with names, shortcuts, modifiers, and disabled positions.
- Rotary volume control and a push-button that cycles layers.
- SSD1306 OLED text and animated eyes; preferences in screen.json.
- A browser editor with validation, live preview, imports, presets, and configuration downloads.
- Live configuration through a separate USB data port using Web Serial. Browser directory access saves the JSON files to CIRCUITPY for persistence.

## Hardware finding

The firmware includes a **workaround for GP29 behavior observed on one workshop-built pad**. It restored every key individually, but some simultaneous combinations on a shared sensing line remain ambiguous. This is not a confirmed electrical repair or a universal replacement for upstream QMK. Read [the limitations](docs/getting-started.md#limitations).

## Start here

1. Confirm your controller, CircuitPython build, and wiring match the [setup guide](docs/getting-started.md).
2. Back up your current drive, then copy the contents of firmware/circuitpython/ to CIRCUITPY, including lib/. Or use the application ZIP on the configurator.
3. Power-cycle once so boot.py enables the configuration data port.
4. Connect from a supporting desktop browser. Apply live to test changes in RAM; Save to CIRCUITPY to keep them after restart.

Downloads and manual file copying remain available when direct browser APIs are unsupported. The website does not upload mappings, execute REPL commands, or flash firmware images.

## Repository layout

| Location | Contents |
|---|---|
| firmware/circuitpython/ | Complete application, USB protocol, JSON defaults, OLED code and working display-library snapshot |
| site/ | Static browser configurator and generated guide/story pages |
| docs/ | Setup, customization, diagnosis, architecture, story and upstream documentation |
| tests/ | Python and Node tests |
| tools/ | Static-site packaging and optional device verification |
| Root KiCad files, BOM/, Case/, Fab/, img/, resources/ | Original hardware sources and assets, retained in place |

The KiCad files stay at the root to preserve project-relative paths. Application organization does not alter the circuit or fabrication outputs. The [original README](docs/upstream/README.md) is preserved.

## Development

```sh
python3 -m unittest discover -s tests -v
node --test tests/configurator.test.mjs
python3 tools/build_site.py
python3 -m http.server 8765 --directory site
```

Open http://localhost:8765. GitHub Actions checks the code, builds pages and the application ZIP, and deploys site/ to GitHub Pages. No package installation or server backend is needed. The optional python3 tools/verify_device.py uses a connected pad to check the protocol; it is not a physical key/chord test.

## Customization and attribution

The [capability guide](docs/customization.md) separates implemented options from future MIDI, macros, host automations, and knob extensions.

Original hardware and upstream documentation remain under **CERN-OHL-S-2.0**. Attribution: **CoryDora project and its contributors**, source [balub/CoryDora](https://github.com/balub/CoryDora). The [original license scope](LICENSE) and [full license](LICENSES/CERN-OHL-S-2.0.txt) remain intact. New application/site code is under [LICENSE-SOFTWARE](LICENSE-SOFTWARE). Adafruit display code retains its MIT notices; see [third-party notices](firmware/circuitpython/THIRD_PARTY.md). [Upstream QMK](https://github.com/balub/qmk_firmware) retains its separate licenses.
