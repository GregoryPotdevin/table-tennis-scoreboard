# Firmware

Two [PlatformIO](https://platformio.org/) projects (Arduino framework). Open a folder in VS Code with the
PlatformIO extension, or build from the command line:

```bash
cd firmware/scoreboard && pio run -t upload
```

## `scoreboard/`: the wall display

- Board: **Lolin C3 Mini** (ESP32-C3).
- 16×16 matrix of 4 × WS2812B 8×8 panels on **GPIO 4**, panel order and orientation in `src/scoreboard.cpp`
  (`panel()` and `xy()`).
- Wired buttons on **GPIO 5** (left) and **GPIO 6** (right), to GND (internal pull-ups).
- Receives the remotes over **ESP-NOW**. Each remote is identified by its MAC address
  (`button1Mac` = left, `button2Mac` = right in `src/main.cpp`).
- Game rules in `include/tt_game.h`: sets to 11 with a 2-point lead, best of 5, service changes every
  2 points (every point from 10–10), players change ends each set.
- Press both buttons (or both remotes) together to start a new match.
- Optional code, off by default: an iDotMatrix 32×32 display over BLE (`DISABLE_BLE`) and an IR remote
  (`ENABLE_IR`; its pin clashes with the LED pin, see `src/main.cpp`).

## `remote/`: the wireless remotes

- Board: **Lolin32** (Lite), one button on **GPIO 12** to GND, status LED on GPIO 22.
- Sends its button state over ESP-NOW to the scoreboard's MAC address (`broadcastAddress` in
  `src/main.cpp`), every 250 ms while pressed, then goes to deep sleep after 2 s; the button wakes it up.
- To find a board's MAC address, enable `DEBUG` and call `printMacAddress()`.
