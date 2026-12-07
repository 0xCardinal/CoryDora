# Application architecture

code.py owns scanning, layers, the encoder, and keyboard/consumer-control reports. SeparateBottomMatrix is the tested GP29 workaround and was preserved when the screen and browser support were added.

keymap_config.py converts strings to modifier masks, keyboard-usage tuples, and labels. Reports aggregate held actions and keep shared modifiers active until their final owner releases. A physical press keeps its assigned action until release even across a layer change.

screen_config.py validates preferences; oled_status.py owns display setup, text, eyes, and display error isolation. boot.py enables the console plus a separate USB CDC data interface.

config_bridge.py implements newline-delimited JSON protocol version 1 on the data port. Requests have id and op. Replies echo id, include ok, and contain result or error. The supported operations are hello, get_config, and apply. Frames are bounded to 32768 bytes and reads/writes are nonblocking.

Apply validates the keymap, screen and selected layer before invoking the callback. It releases held keys and changes RAM state, without writing the USB filesystem. It reports persistent as false.

site/device.mjs correlates replies, times out missing responses, and releases stream locks on disconnect. It never enters the REPL. Persistent saves use browser directory access to a user-selected drive with the expected device.json marker. Two-file writes are documented as non-atomic.

site/model.mjs mirrors validation. The website has no backend or telemetry. Browser storage holds drafts and the previous file contents when available. tools/build_site.py packages tracked application sources, library notices, and guide/story pages.

Python tests exercise parsing, fallback, report aggregation, simulated individual switches, the known masking limitation, protocol bounds, malformed input, and validation before apply. Node tests exercise browser validation, ZIP structure, reply matching, errors, and save validation. Physical device tests remain distinct from simulation; see the blog for the exact evidence.
