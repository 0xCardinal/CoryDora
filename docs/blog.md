# Solder, Debug, Bodge, Repeat.

Building a CoryDora, recovering a missing row, breaking it again, and turning the result into configurable firmware.

I went to a [Hardware Guild workshop at Frenzy Works, with PCB Cupid](https://events.pcbcupid.com/events/hardware-guild-frenzy-works-build-your-own-macropad/) in Bengaluru on 6 December 2026 to solder a macropad. The plan was to assemble a bare circuit board and a kit of components, test it, put it in a case, and take it home.

Five keys did not work on the first test. That changed the afternoon. I learned to check continuity, question the expected connections, and add a bodge wire. At home, the remaining dead row turned into an investigation of GPIO behavior, matrix scanning, and firmware. An attempted screen upgrade later brought the same failure back by restoring an older application.

The result is a working nine-key pad for individual actions, a configurable OLED, editable JSON files, a browser configurator, and a fork containing the code and tests. It is also a firmware workaround for a pin-level behavior we have not fully explained. That distinction matters throughout this story.

## 1. Meet CoryDora

The [CoryDora project by Balu and its contributors](https://github.com/balub/CoryDora) is open hardware for a small programmable macropad: nine mechanical keys, a rotary encoder with a push-button, and a 128 by 32 OLED screen. It connects to a host over USB and fits in a 3D-printed enclosure.

A macropad is a small keyboard whose keys can be assigned to the actions I use repeatedly. A key might type a character or send an application shortcut. More elaborate workflows need software that recognizes the trigger; the pad does not automatically acquire the ability to run arbitrary services just because it has programmable keys.

The hardware repository includes the schematic, PCB design, enclosure files, fabrication material, and a link to a separate QMK firmware fork. Our eventual CircuitPython application is an addition to that project, not the upstream QMK firmware renamed.

## 2. Eighteen solder joints for the hot-swap sockets

We began with the hot-swap sockets. Instead of soldering each mechanical switch directly to the PCB, I soldered a socket that accepts the switch's metal contacts. The socket stays on the board; the switch can be removed and replaced without resoldering it.

Pressing the switch closes a normally open electrical contact. The socket lets that contact participate in the circuit while keeping the mechanical switch replaceable. Nine sockets with two connections each meant eighteen solder joints before we moved to the diodes.

It is a useful distinction: hot-swappable switches do not mean an entirely solder-free build. I still had to solder the sockets correctly. The convenience comes later, when changing switches or replacing a faulty one.

## 3. Diodes and the path through a key

Next were the 1N4148 switching diodes. A diode conducts much more readily in one direction than the other. Its band marks the cathode, so its orientation matters. Soldering it in backwards changes the electrical path the scanner can use.

The nine switches form a matrix with three lines on each side. A closed switch and its diode connect one line from each group. The controller scans combinations of driven and sensed pins to identify which position is pressed. Nine keys can therefore be identified using six matrix connections instead of one input per key.

In a conventional anode-to-cathode scan, the controller can hold a selected cathode-side line low and sense an anode-side input with a pull-up. Pressing the switch completes a path through the switch and forward-biased diode toward the low line. The sensed level changes, and firmware recognizes a press. Another valid arrangement drives the anode side high and senses the cathode side with a pull-down.

The words row and column can get confusing here. A schematic row is a group of electrical connections, not a guarantee about what looks horizontal when the assembled pad is rotated on a desk. That distinction later mattered when matching the key labels to GPIO pins.

### Ghosting

With several closed switches in a diode-less matrix, unintended paths can make another position look pressed. That is ghosting. A correctly arranged diode per switch helps block those unwanted paths. It does not guarantee that every wiring condition, input bias, or scanner implementation will behave correctly.

We would later see multiple reported positions during a one-key test. We called those ghost detections because the scanner emitted extra keys. We did not establish that reversed diodes caused them.

## 4. Soldering in the controller

The controller board in the workshop kit was the Glyph Mini RP2040 from PCB Cupid. I soldered it onto the main PCB after the sockets and diodes. Its job is to scan the switches, read the encoder, talk to the display, and send USB keyboard reports to the connected computer or phone.

The USB identity we later read was Glyph Mini 2040, and the installed CircuitPython board ID was pcbcupid_glyph_mini_2040. The application's pin map and the physical wiring still need to match. A USB product name is useful evidence about firmware, but it is not a substitute for checking a board revision or its schematic.

The pad appears as a USB Human Interface Device for keyboard input. Later, CircuitPython also exposed a USB drive and serial ports. Those are different interfaces on the same device, with different purposes.

## 5. The tiny screen and the rotary thing

The rotary component is an incremental rotary encoder. Its A and B signals change out of phase as it turns. Their sequence lets firmware determine the direction of movement. It is different from a potentiometer, whose resistance corresponds to position.

The encoder also has a separate push-button switch. Rotation in either direction and pressing the knob give the application three interactions to assign. In our working application, turning changes volume and pressing cycles through key layers.

The screen is a small monochrome OLED. Its four connections are ground, power, SCL for clock, and SDA for data. I2C uses the clock and data signals for communication; supplying power alone does not make a useful image appear. Firmware must initialize the display controller and draw something.

On the working configuration, the OLED is an SSD1306 at I2C address 0x3C, with SDA on GP2 and SCL on GP3. These details later became part of the application rather than guesses based on the word screen.

## 6. Five out of nine keys did not work

We connected the pad to a phone and tried the switches. Five positions did not register. Some of the top keys worked, while the missing positions included the bottom row and a key beneath the encoder area.

The first suspicion was assembly. We inspected solder joints and looked for bridges, where solder accidentally joins points that should remain separate. That is a reasonable first check, but it was not the only possible explanation.

## 7. Learning to use the multimeter's beep

With the board disconnected from power, we used a multimeter in continuity mode to investigate connections. The meter applies a small test signal and indicates a sufficiently low-resistance path, usually with a beep.

The same beep can answer different questions. Between points that should connect, it supports the expected path. Between points that should be isolated, it can reveal an unintended short. No beep may mean an open path, but interpretation also depends on the components between the probes and the meter's threshold. Diodes require attention to polarity and can be checked in diode mode.

Our investigation shifted from looking for connections that should not exist to checking whether the connections that should exist were actually present. Some expected paths did not show continuity.

### Flying Probe Testing

This introduced me to FPT, Flying Probe Testing. Movable probes contact points on a board to check its electrical behavior against the intended connectivity. A netlist describes which points belong to the same electrical network. [Hioki's description of bare-board flying-probe testing](https://www.hioki.com/news/detail/id_448) gives examples of the kinds of opens and shorts this equipment can detect.

That was a useful manufacturing lesson, not proof of exactly where our board's missing connections originated. Our workshop measurements identified paths that needed attention; they did not constitute a complete failure analysis separating fabrication, assembly, and rework causes.

## 8. Bodging the missing connections

A bodge wire adds a conductor between points that are supposed to connect. It can bypass a bad path or implement a design change. That is different from indiscriminately shorting points together. An intended connection has to be established first.

We added a wire across the affected points and repeated the continuity checks. The paths we had been investigating now behaved as expected, and two more keys worked. Six out of nine were responding. The bottom row was still missing.

I was told that this kind of rework appears in prototyping and can also be used in controlled production changes. The software analogy was a hotfix, except the patch was a physical wire soldered onto the product.

## 9. A white case, vermilion keycaps, and one remaining problem

I fitted the switches and vermilion keycaps, then assembled the white 3D-printed base with its screws. The rotary knob is vermilion too. The sockets meant I did not have to solder the switches themselves. From a bare board and loose parts, I now had a recognizable device on the desk.

The unresolved row came home too. A workshop firmware change had made that row work, but only that row, while the other keys stopped responding. I did not have a copy of that working-row-only version. At home I used Codex to inspect what was actually running and construct a repeatable test.

This is where the original blog draft said the problem was firmware rather than hardware. The later evidence needs a more precise statement: a firmware change made the pad usable, but it did not establish that the underlying electrical behavior was normal or fully repaired.

## 10. What was actually connected?

The [CoryDora project](https://github.com/balub/CoryDora) describes a 3 × 3 macropad with a rotary encoder and an RP2040-based controller. My device identified itself to macOS as "Glyph Mini 2040" from PCBCupid. That was its USB identity and installed firmware identity; we did not open the case to independently identify the physical controller board.

The device also exposed a CIRCUITPY USB drive and a serial console. Its boot log reported CircuitPython 10.3.2. This mattered because we could inspect and replace the Python application without flashing a new base firmware image.

The live test distinguished the six responding keys from the three missing bottom-row keys on the nine-key pad. The final all-key typing test produced 321654987 in the order I pressed the switches.

### The pin map in the installed application

The code used GP14, GP15, and GP26 on one side of the switch matrix, and GP27, GP28, and GP29 on the other. The comments called the former schematic rows and the latter schematic columns. With the pad oriented as described in the code, the schematic columns corresponded to the three physical rows.

| Part of the pad | Pins or assignment |
|---|---|
| Top physical row | GP27, sensed through GP14, GP15, and GP26 |
| Middle physical row | GP28, sensed through GP14, GP15, and GP26 |
| Bottom physical row | GP29, sensed through GP14, GP15, and GP26 |
| Encoder rotation | GP4 and GP5 |
| Encoder button | GP6 |

The starting code already mentioned a "dead bottom row." It had a second layer that mapped the top row to 7, 8, and 9 as a substitute. That comment was evidence of an existing workaround in the installed application. It did not tell us who made it or explain the electrical cause.

## 11. First checks: the connection worked, but the row did not

We began with read-only checks on the laptop. The useful commands were hidutil list, ioreg, a listing of /Volumes, and the contents of boot_out.txt and code.py on CIRCUITPY. The USB and HID listings showed an attached keyboard-class device. The drive and serial console gave us access to its application and debug output.

Some checks provided little or no evidence. The UserKeyMapping query did not return a useful mapping, and system_profiler did not add useful USB detail in that invocation. A process search for keyboard-remapping tools was blocked by the environment. We therefore did not prove that every possible macOS remapper was absent. More importantly, later tests showed that the missing events were already absent inside the controller, before any host remapper could act on them.

The Python serial package was not installed. Instead of adding a dependency, we used Python's os, termios, and select modules to listen to the USB serial device. The first attempt failed with PermissionError: Operation not permitted. It succeeded after requesting access to the serial device.

### Establishing a useful failure signal

We opened a timed serial listener and I pressed the working keys, followed by the bottom-row keys. The installed application printed a message whenever its matrix scanner detected a press or release.

The six working keys generated events. The bottom-row presses generated none. This put the problem upstream of the laptop's interpretation of a keypress. It did not yet tell us whether the cause was wiring, a controller input, a scan setting, or another property of the circuit.

For example, working keys produced messages such as these:

```text
layer 0 key row=GP14 col=GP27 -> 3 down
layer 0 key row=GP14 col=GP27 -> 3 up
layer 0 key row=GP26 col=GP28 -> 4 down
layer 0 key row=GP26 col=GP28 -> 4 up
```

## 12. Two failed console probes, then a real measurement

To test the input pin directly, we briefly interrupted the application through its serial console. These interruptions were deliberate diagnostic actions, not spontaneous firmware crashes. After each probe, a soft reboot restarted the saved application.

The first probe failed because entering the interactive console consumed the first character of the command. The intended matrix.deinit() became atrix.deinit(), which raised NameError. We fixed the console-entry sequence by sending a separate carriage return before the diagnostic command.

The next probe still failed. It assumed the interactive console could access the application's matrix variable, but that name was not defined in the console. We replaced that assumption with a self-contained probe that imported board, digitalio, and time and opened the input itself.

That probe tested each pin with an internal pull-up and then an internal pull-down. A pull-up weakly biases an otherwise undriven input high; a pull-down weakly biases it low. The result was striking:

| Pin | With pull-up | With pull-down |
|---|---|---|
| GP14 | True | False |
| GP15 | True | False |
| GP26 | True | False |
| GP27 | True | False |
| GP28 | True | False |
| GP29 | True | True |

The five other matrix pins followed their pull settings. GP29 still read high with the pull-down enabled. This was a measured difference, but it was not a complete diagnosis. A weak pull-down failing to change a reading does not establish that the input is permanently damaged.

## 13. The conclusion we had to correct

At this point, Codex described GP29 as stuck high and leaned too strongly toward an electrical fault requiring a physical inspection. The observation was real; the hardware-failure conclusion was premature.

I supplied the missing history: a firmware change at the workshop had made the bottom row work. I then clarified that only the bottom row had worked under that version, while the other rows had stopped working. I did not have that firmware available.

This changed the investigation. The bottom switches had apparently been readable under another configuration. The better question was how to read every row under the present electrical conditions, rather than immediately declaring the bottom row broken.

Reversed diodes were considered as a hypothesis, but we did not verify diode orientation or confirm that explanation. The blog should not turn that possibility into a finding. Likewise, we did not identify a solder bridge, a failed chip, or a disconnected wire.

### The UF2 file was inspected, not flashed

The drive contained CoryDora.uf2. We inspected its strings and unpacked its UF2 blocks for examination: 125 blocks with 256-byte payloads, giving 32,000 bytes of payload. The inspection did not recover a usable explanation of the workshop configuration or establish that this was the version that had made the bottom row work.

We did not flash that file. Its presence on CIRCUITPY did not make it the running application. The active setup remained CircuitPython running code.py.

## 14. The alternate scan read the bottom row, with ghost keys

The starting scanner used keypad.KeyMatrix with GP14/GP15/GP26 as its row pins, GP27/GP28/GP29 as its column pins, and columns_to_anodes=True. In that arrangement, the scanner drove a selected schematic row low and checked whether a column input went low through a pressed switch and diode. The [CircuitPython KeyMatrix implementation](https://github.com/adafruit/circuitpython/blob/main/shared-module/keypad/KeyMatrix.c) explains that drive-and-sense behavior.

Our temporary alternate test swapped which group of pins was driven and which was sensed. GP27/GP28/GP29 became the scanner's row pins, GP14/GP15/GP26 became its column pins, and columns_to_anodes was set to False. It drove a selected anode-side line high and sensed the cathode-side lines with pull-downs. This preserved the diode-compatible current path; it did not prove that any diodes were reversed.

This test finally produced bottom-row events. It also produced extra events in other positions. Those were ghost detections, meaning the scanner interpreted one physical press as more than one key.

One captured group showed key positions 1, 4, and 7 going down and up together:

```text
ALT 1 DOWN
ALT 4 DOWN
ALT 7 DOWN
ALT 1 UP
ALT 4 UP
ALT 7 UP
```

These are scanner indices, not the numbers printed on the keys. The important result was that the bottom-row signal was now visible, but not isolated. Changing the general scan arrangement alone was not sufficient.

A further reverse-polarity test was drafted in the local diagnostic script but was not run. Once the alternate scan exposed the bottom-row events and their duplicates, the investigation moved to a separate-row scanner instead. A prepared test is not an experimental result.

## 15. What finally worked

We replaced the standard matrix scanner with a custom class called SeparateBottomMatrix. It keeps the existing pin map and treats the GP29 row separately.

1. First, leave the matrix lines as inputs with pull-downs and read GP14, GP15, and GP26. Under the observed conditions, a pressed bottom-row key lets GP29's high signal appear on its corresponding sensing line.
2. Next, briefly drive GP27 high and read the sensing lines to identify top-row keys.
3. Then do the same with GP28 to identify middle-row keys.
4. During those upper-row scans, suppress sensing lines that were already high in the bottom-row reading. This removes the duplicate detections caused by a held bottom key.
5. Require a changed state to appear in two scans before reporting it, then pass normal press and release events to the USB keyboard code.

The scanner runs no more often than every 0.01 seconds. It waits briefly after changing a driven line and tracks stable states separately for all nine switches. The existing application continues to handle the knob, layers, USB keyboard reports, and serial debug messages.

### The successful physical test

After installation, I pressed each physical key individually in an empty text field. The result was:

```text
321654987
```

The controller log independently showed a matching press and release for each key, including the formerly missing row:

```text
layer 0 key row=GP14 col=GP29 -> 9 down
layer 0 key row=GP14 col=GP29 -> 9 up
layer 0 key row=GP15 col=GP29 -> 8 down
layer 0 key row=GP15 col=GP29 -> 8 up
layer 0 key row=GP26 col=GP29 -> 7 down
layer 0 key row=GP26 col=GP29 -> 7 up
```

That was the decisive improvement: all nine individual keys registered, without the extra characters seen in the alternate matrix test.

### Why this is a workaround

The scanner accommodates the high-reading GP29 line. It does not explain or repair whatever makes that line behave differently. It is also deliberately lossy for certain simultaneous presses: when a bottom key is held, an upper key sharing that sensing line cannot be distinguished from the bottom key's contribution. Bottom-row keys take priority.

That means the workaround is useful for individual key presses and many ordinary macropad actions, but it is not a guarantee of arbitrary multi-key chords. A shortcut such as cmd+c can still be emitted by one physical switch, because the firmware creates that combination in its USB report. That differs from physically holding two switches whose matrix signals overlap.

The distinction is between persistence and completeness. The software change is persistent because it is saved on the pad. A complete underlying fix would require identifying the GP29 behavior and verifying that a normal scanner can reliably distinguish the affected simultaneous combinations. We have not done that physical investigation.

## 16. Restoring the original layer behavior

The knob button already toggled layers. It did not need to become a mute or play/pause button. I clarified that the original second layer had been a through i.

We removed the temporary second-layer substitute for the dead row and restored the correspondence 1 → a, 2 → b, through 9 → i. Rotation continued to send volume-up and volume-down commands. Pressing the knob continued to change layers.

The letters are normal lowercase keyboard assignments. Uppercase output is also supported by the later JSON loader through the Shift modifier.

## 17. Moving assignments into keymap.json

The next improvement was to separate key assignments from the hardware-scanning code. Before this change, editing the mapping meant editing the LAYERS data inside code.py. We added a separate keymap.json and a small keymap_config.py loader.

This is our CircuitPython configuration format. It is not a VIA keyboard-definition JSON, and it does not turn this firmware into a VIA-compatible device. The prior VIA discussion was only background to the idea of remapping keys without editing Python.

The active application now loads /keymap.json at startup. Each layer contains a name and a three-by-three array of key strings. The default configuration preserves the number and alphabet layers. The complete current configuration files are included at the end of this draft.

The JSON is written in the intended human-facing row order, left to right. The loader reverses each row internally to match the existing electrical pin order. This preserves the mapping that was in place before JSON support; users do not need to think in schematic row and column indices when editing it.

### What each file does

| File on CIRCUITPY | Responsibility |
|---|---|
| code.py | Scans switches, applies the bottom-row workaround, handles layers and the encoder, sends USB reports |
| keymap_config.py | Reads and validates JSON, converts key names and shortcuts to keyboard actions, provides fallback mappings |
| keymap.json | Stores the assignments users normally edit |

The JSON describes keyboard actions. It does not contain executable Python. Changing it cannot currently alter the pin map, matrix scanning, knob action, or volume behavior.

### How to edit a key

1. Open the CIRCUITPY drive on the computer.
2. Open keymap.json in a plain-text editor and change the desired string. For example, replace a with cmd+c, keeping the surrounding double quotes.
3. Save valid JSON. CircuitPython normally reloads after drive changes; reconnect the pad if the new assignment has not taken effect.
4. Test the assignment in a suitable app. Startup begins on the first layer, so press the knob to select a later layer when needed.

The loader reads the file at startup, not on every scan. It does not implement a separate live configuration watcher. A reload or reconnect returns to layer 0 and releases the old application state.

### Supported assignments

| Category | Accepted values or examples |
|---|---|
| Letters and digits | a through z; A through Z adds Shift; 0 through 9 |
| Common keys | enter, return, esc, escape, backspace, tab, space, caps_lock |
| Navigation | left, right, up, down, home, end, page_up, page_down, insert, delete |
| Function and system keys | f1 through f12, print_screen, scroll_lock, pause |
| Punctuation key names | minus, equal, left_bracket, right_bracket, backslash, semicolon, quote, grave, comma, period, slash |
| Modifier names | ctrl or control; shift; alt or option; cmd, command, gui, or win |
| Combined shortcuts | cmd+c, cmd+v, shift+tab, ctrl+alt+delete |
| Disabled position | none |

Use named punctuation keys rather than assuming every punctuation character is accepted literally. For example, Shift plus the equal key is written shift+equal. Interpretation of keyboard usages and shortcuts also depends on the computer's keyboard layout and the receiving application.

A shortcut combines its tokens simultaneously; it is not a typed sequence or a text macro. A modifier alone, such as shift, is supported. The loader accepts at most six distinct non-modifier keys in one action. If more than six non-modifier keys are active across all held actions, the report uses the keyboard rollover error code rather than silently omitting keys.

### Changing layers

The layers array can contain between one and sixteen layers. A layer can be renamed, added, removed, or reordered, but each must retain three rows with exactly three strings per row. The knob button cycles through the layers in array order.

For example, a layer object for common Mac shortcuts can use this complete three-by-three mapping. This is an example object to place inside the layers array, not the installed default:

```json
{
  "name": "Mac shortcuts",
  "keys": [
    ["cmd+c", "cmd+v", "cmd+x"],
    ["cmd+z", "cmd+shift+z", "cmd+a"],
    ["tab", "enter", "none"]
  ]
}
```

The report builder combines modifiers from all held actions, removes duplicate keycodes, and rebuilds the report on press and release. Each physical switch retains the action it started with until release, even if the knob changes the active layer while that switch is held. This avoids releasing a different action merely because the layer changed.

### What happens when JSON is wrong?

The loader validates the entire configuration before using it. Missing files, malformed JSON, invalid layer structures, and unknown key names cause it to use built-in number and letter layers and print a serial error message. It does not apply a partially valid subset of the file.

That fallback covers configuration problems handled by the loader. It does not promise recovery from every possible hardware error, corrupted Python module, or loss of power. Keep code.py and keymap_config.py on the drive alongside keymap.json.

## 18. How we checked the final configuration

We tested the JSON parser and the actual USB-report-building function without hardware dependencies. Four automated tests passed. They checked the preserved nine-key mapping, shortcuts and uppercase letters, fallback behavior, and correct handling of shared modifiers and releases.

| Check | Result and scope |
|---|---|
| Individual physical keys after the scanner fix | All nine verified through typed output and serial press/release events |
| Default number and alphabet positions | All nine position pairs matched in the automated mapping test |
| Shortcut parsing | cmd+c, shift+tab, ctrl+alt+delete, uppercase A, f12, none, modifier-only Shift, and digit 0 passed |
| Configuration fallback | Missing file, broken JSON, null, empty layers, and an unknown key name all fell back to defaults; an invalid row shape was rejected |
| USB report handling | Shared Command stayed active when one of two shortcuts was released; releasing all actions produced an empty report |
| Installation | All three copied files matched the staged source bytes |
| On-device startup after JSON installation | Confirmed two layers loaded and the main application started without a runtime traceback after reboot |

The automated run reported four tests and OK. The final on-device startup included:

```text
Loaded keymap.json: 2 layers
CoryDora ready: keymap.json loaded, knob turn = volume, knob press = next layer
PASS: on-device JSON loading and firmware startup
```

The PASS line came from the host verification script after checking the device output. The two preceding lines came from the device itself.

There was no second user typing test recorded after JSON installation, and we did not test every shortcut in every application. The physical all-key result was established earlier; the later mapping tests and startup check verified preservation of the configuration and its successful loading. Multi-key ambiguity remains a known limitation.

## 19. What failed, what was inconclusive, and what changed

| Attempt or assumption | Outcome | What we learned or changed |
|---|---|---|
| Host mapping and process inspection | Mapping query was uninformative; process inspection was blocked | Do not claim all macOS remapping software was ruled out |
| First serial connection | Access denied | Request serial-device access, then use a standard-library listener |
| First interactive GPIO probe | First command character was consumed; atrix caused NameError | Enter the console separately before sending the command |
| Second interactive GPIO probe | matrix was undefined in the console | Import dependencies and open the pin in a self-contained probe |
| Original matrix scan | Six keys produced events; bottom row produced none | Failure was already present before host key interpretation |
| Pull-down test on GP29 | Still read high; other five matrix pins followed the pulls | Establish a real pin-level difference without declaring a physical cause |
| Early damaged-hardware conclusion | Too strong for the evidence | Workshop history reopened the firmware investigation |
| Reversed-diode hypothesis | Considered, not verified | Keep it as a hypothesis; do not publish it as the cause |
| Stored UF2 inspection | Did not recover the workshop setup | Do not flash an unidentified file just because it is on the drive |
| General alternate matrix scan | Bottom row became visible, with ghost detections | Read the bottom row separately and filter its contribution |
| Proposed reverse-polarity follow-up | Prepared, not executed | Record it as untested, not as a failed experiment |
| Custom scanner | All nine individual keys worked | Keep the workaround and document its simultaneous-press limit |
| JSON loader and report changes | Automated checks and device startup passed | Users can remap supported actions without editing scanning code |

## 20. What changed on the device, and how to roll back

We changed the Python application and added its configuration loader and JSON file. We did not flash the stored CoryDora.uf2 or replace CircuitPython. The bottom-row workaround, restored alphabet layer, and JSON support are all application-level changes.

Backups were saved during the session before the scanner fix, before the alphabet change, and before JSON support. Their saved names are corydora-original-code.py, corydora-before-alphabet-layer.py, and corydora-before-json.py. The original backup predates the working scanner and therefore restores the original dead-row behavior if used unchanged.

For a rollback that retains the scanner fix and the number/alphabet layers but removes the JSON dependency, the relevant backup is corydora-before-json.py. Copy that file back onto CIRCUITPY as code.py and reconnect. The two JSON-related files can remain on the drive unused; no firmware-image flash is needed for that application rollback.

The complete final installed-source snapshots are included below. They were checked at installation. Later additions and a second repair are described below; the fork contains the current source.

## 21. Could this become a piano?

We discussed two possibilities but implemented neither. The existing JSON could map the switches to the letter keys used by a browser piano, letting that web app make the sound. A MIDI version would require extending the firmware and using a host music application to produce audio.

The current keyboard-only JSON format cannot enable MIDI by itself. It also does not implement octave selection, velocity, note messages, sound generation, or automatic multi-step macros. The scanner's simultaneous-key limitation matters for musical chords, even though single-note playing is a plausible next experiment.


## 22. OLED support was missing from the Python application

After the key and JSON changes, I asked why the screen was blank. The application we had been using contained no display initialization or drawing code. The earliest Python file inspected in this session already lacked that code, so we cannot assign the original loss of screen functionality to the later JSON change alone.

An OLED needs more than power. Its driver needs the I2C pins and address, initialization commands, and a display group to render. A working keyboard implementation does not automatically preserve the screen features from another firmware.

Claude added SSD1306 support, two text labels, and a pair of 16 by 12 pixel eyes displayed at twice their size. The eyes blink at idle and briefly become happy after a press. The display was rotated 180 degrees for the way this pad was held.

## 23. The screen update brought back the dead row

Then the keys broke again. We compared the new file with the last working application. The OLED code was an addition, but the rest of the file had reverted to the earlier standard KeyMatrix scanner, hard-coded numeric mappings, and the substitute second layer that put 789 on the top row.

The JSON files were still on the drive, but the new code.py no longer loaded them. Having a configuration file present is not enough; the running application has to read it. The bottom-row failure was the same old scanner behavior returning under a new screen feature.

We captured startup with the existing verification script. Its assertion that two JSON layers had loaded failed. This was a useful regression signal, not a random error to ignore.

The repair was a merge. We kept the working scanner and JSON loader, moved the display code into oled_status.py, and called that module from the current application. The screen's layer name now came from the JSON configuration. We did not replace the key scanner while adding graphics.

The display module catches initialization and update failures so the keyboard can continue if the screen is unavailable. It clips status text to make room for the eyes. Pressing the knob still changes layers; rotating it still sends volume commands.

After the merge, startup reported the OLED ready and two JSON layers loaded. The serial log showed the bottom-right key as 9 on the number layer and i on the letter layer. I confirmed that the keys and screen were working again.

## 24. A fork, a configurator, and a second JSON file

I wanted to keep the result rather than leave it as scattered files on a USB drive. We forked [balub/CoryDora](https://github.com/balub/CoryDora) as [0xCardinal/CoryDora](https://github.com/0xCardinal/CoryDora), retained the upstream attribution and licenses, and organized our additions into firmware, site, documentation, test, and tool directories.

The original KiCad project files stayed where they were. Moving them casually could break relative library or model paths. The structure now makes it clear which files describe the hardware and which implement our additional application.

The [GitHub Pages configurator](https://0xcardinal.github.io/CoryDora/) shows the nine keys and the OLED. It lets me select keys, edit shortcuts, rename and reorder layers, apply presets, import JSON, and download validated files. Screen settings live in screen.json, alongside keymap.json.

The screen configuration controls enable/disable, rotation, brightness, eyes, blinking, header text, idle text, and whether to show a keypress. It does not yet support arbitrary bitmap artwork. Key assignments support keyboard combinations, not delayed macros or whole paragraphs of typed text.

The browser validates drafts and retains them locally when storage is available. Nothing is uploaded to a server. Downloads remain a complete workflow: edit, download, copy the two files to CIRCUITPY, and reconnect.

## 25. Direct customization from the browser

I also wanted a browser driver so configuration would not always mean manually shuffling files. For this application, we used Web Serial with a separate USB CDC data port. It is not WebDriver browser automation or the VIA/WebHID protocol.

boot.py enables the normal serial console and a second data interface. The application accepts newline-delimited JSON messages on that data port. The supported operations are hello, get_config, and apply. Requests have identifiers so the browser can match each reply to the correct operation.

The bridge limits frame size and performs nonblocking reads and writes so configuration traffic does not deliberately wait in the key-scanning loop. It validates the complete keymap and screen preferences before applying them. It does not execute Python submitted by the website or enter the REPL.

Apply live changes RAM state: mappings, the selected layer, and screen preferences take effect immediately. Those changes are temporary. The website labels that explicitly rather than implying a live preview was saved forever.

Save to CIRCUITPY uses the browser's directory-access API to write the JSON files from the computer's side. This avoids making CircuitPython and the host both writable owners of the USB filesystem. The user selects the drive; a device.json marker identifies the expected application. The two-file save can be interrupted, so a reconnect and retry may be necessary after an incomplete write.

These direct APIs need a supporting desktop browser and a secure context. The HTTPS GitHub Pages site provides the latter. Unsupported browsers retain the editor and download workflow.

On the physical pad, the new data port answered the handshake, returned the running configuration, accepted an unchanged live apply, and rejected an invalid 90-degree screen rotation. The OLED remained available. The browser itself then connected to the physical pad and successfully applied that same configuration. Key editing, invalid-input errors, layer selection, configuration ZIP downloads, and mobile layout were also checked in the browser. The downloaded ZIP passed an archive integrity check. The native directory chooser and persistent save path still need an end-to-end user check; they have automated validation/write tests, but this session did not complete the native picker. None of this establishes arbitrary physical-chord support.

## 26. Applying Emil's design engineering guidance

The configurator was refined using [Emil Kowalski's design engineering guidance](https://github.com/emilkowalski/skills/tree/main/skills/emil-design-eng). The relevant decisions were small: visible press feedback for pointer interactions, immediate keyboard navigation, short property-specific transitions, no animation delaying a repeated keyboard action, and reduced-motion support.

The interface separates a draft, a live device state, and a persistent save. Connection errors explain the next action. The preview is useful without hardware. The important polish is not an elaborate entrance animation; it is making those states hard to confuse.

## 27. What customization means now

| Capability | Current state |
|---|---|
| Nine key assignments and keyboard shortcuts | Implemented through keymap.json and the editor |
| Named layers and their order | Implemented, 1 to 16 layers |
| Volume and knob press | Rotation controls volume; press cycles layers |
| OLED preferences | Implemented through screen.json and live apply |
| Live browser updates | Implemented on the separate serial data port |
| Persistent browser save | Implemented through user-selected directory access, with manual downloads as a fallback |
| Browser piano | Can map the letter keys expected by a piano web app; audio comes from that app |
| Native MIDI, text macros, arbitrary encoder actions | Future firmware work |
| Agents, cloud services, automatic application profiles | Need additional host software or a defined application integration |

A shortcut generated by one switch can include several modifier/key usages even though some physically held switch combinations are ambiguous. The keyboard report and the electrical matrix are different parts of the system.

## 28. What the tests establish

The expanded test suite exercises both JSON loaders, valid and invalid actions, layer limits, report aggregation, every simulated individual matrix position, and the known masking case. Protocol tests cover malformed messages, partial writes, frame bounds, and validation before applying a configuration. Browser-model tests cover matching validation, ZIP packaging, reply correlation, rejected requests, and save validation.

The original human test established all nine individual keys. The later human confirmation established that the merged keys, layers, and screen worked again. The physical protocol test established handshake, read, unchanged apply, and invalid-setting rejection. None of those observations identifies the physical cause of GP29's high reading.

## 29. What I would do differently next time

I would establish the full working feature list before changing the firmware: every key, both layers, encoder rotation, encoder press, screen text, and graphics. Then I would keep one complete known-good application bundle and add regression checks before each new feature.

The important regression was not a sophisticated race condition. A newer-looking file contained older key-handling code. Separating the display from the scanner, keeping configuration loaders explicit, and recording the actual tested files made that easier to see and avoid repeating.

There is a line attributed to Carl Sagan in the upstream PCB's silkscreen: "I don't want to believe. I want to know." It fits the distinction that shaped this project: a meter reading is an observation, a hardware explanation is a hypothesis, and a usable workaround is not automatically a complete repair.

## 30. Photograph and diagram notes for the rewrite

The shared draft referenced IMG_4675.jpg for sockets and diodes, IMG_4676.jpg for the controller, IMG_4678.jpg for the bodge wire, IMG_4679.jpg for continuity testing, IMG_4680.jpg for the OLED and encoder, IMG_4681.jpg for switch testing, and IMG_4683.jpg for the assembled keys. Check these suggested placements against the actual originals before publication. The shared page exposed upload placeholders rather than usable source images, so those photographs have not been copied into this draft.

Useful diagrams would show the removable switch versus the soldered hot-swap socket, one switch-and-diode path in the matrix, the bodge wire bypassing an intended missing connection, and the distinction between browser drafts, live RAM settings, and saved JSON files. The website's key grid and OLED preview are functional controls, not evidence of the board's exact physical wiring.

## Complete current configuration files

### keymap.json

```json
{
  "layers": [
    {
      "name": "Numbers",
      "keys": [
        ["1", "2", "3"],
        ["4", "5", "6"],
        ["7", "8", "9"]
      ]
    },
    {
      "name": "Letters",
      "keys": [
        ["a", "b", "c"],
        ["d", "e", "f"],
        ["g", "h", "i"]
      ]
    }
  ]
}
```

### screen.json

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
