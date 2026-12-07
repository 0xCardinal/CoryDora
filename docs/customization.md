# Customization capabilities and roadmap

## Available now

| Control | Configuration | Scope |
|---|---|---|
| Nine keys | keymap.json | Letters, digits, named keyboard keys, shortcuts, held modifiers, or none |
| Layers | keymap.json | Names and order; 1 to 16 three-by-three layers |
| OLED | screen.json | Rotation, brightness, title or layer header, idle text, last key, eyes and blinking |
| Live device changes | Web Serial data port | Applies the validated keymap, screen and active layer in RAM |
| Persistent settings | Browser directory access or manual copy | Writes the two JSON files to CIRCUITPY |

A single switch can emit cmd+shift+z without physically holding three pad switches. This avoids the matrix conflict that affects some physical chords.

## Useful configurations

Development layers can contain copy/paste, terminal shortcuts, navigation, and Escape. CAD and creative-tool layers can use application keyboard bindings. The pad does not launch an arbitrary app by itself or detect the foreground application.

A browser piano can receive the letter keys its web app expects. The browser makes the sound. This is keyboard emulation, not MIDI, and some physically held chords can conflict.

## Requires firmware work

| Idea | Work needed |
|---|---|
| Arbitrary or per-layer encoder actions | Validated encoder schema, matching editor, and HID/host action handling |
| Text macros and delayed sequences | Nonblocking scheduler, cancellation, layout handling, and schema |
| Native MIDI | USB MIDI setup, note-on/off, octave state, host synthesizer, and matrix-limit decision |
| Custom pixel art | Validated bitmap data, memory limits, pixel editor, and rendering code |
| Timers and statistics | State, timing, persistence policy, and display layouts |
| Other hardware or RGB | Compatible components, wiring, drivers, and power checks |

These are extension ideas, not features unlocked by adding unsupported JSON properties.

## Requires host software

Agents, cloud services, security workflows, and automatic application-based layer changes need a host program or defined application shortcuts. The current application has no Wi-Fi, cloud credentials, HTTP client, or host agent. Its USB protocol is local and limited to configuration.

## Hardware investigation still open

Identify why GP29 stays high under a weak pull-down, then verify the affected combinations with a normal scanner. The workaround has not identified the physical cause.

## Extension principles

Keep scanning independent from graphics and protocol code. Validate before applying. Release held actions before replacing mappings. Keep communication bounded and nonblocking. Preserve the serial console, default mappings, attribution, and a complete working bundle.
