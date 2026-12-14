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
- Optional small buttons, to GND (nothing happens if they are not fitted):
  - **Undo** on **GPIO 7**: removes the last point (even one that ended a set or the match). At **0–0 in set 1**,
    switches who serves first.
  - **Reset** on **GPIO 10**:
    - **Short tap (< 0.8 s)**: cycles display brightness (**indoor 40 → terrace 110 → outdoor 210**), saved
      in flash (`Preferences`) across reboots, with a brief sun/bar indicator.
    - **Hold 2 s**: starts a new match (progress bar fills across row 15).
- Optional passive piezo **buzzer** on **GPIO 3** to GND (safe non-strapping pin; nothing happens if no buzzer
  is wired). Plays short tones for points, undo, server swap, end swap, set/match win, reset and OTA.
- Receives the remotes over **ESP-NOW**. Each remote is identified by its MAC address
  (`button1Mac` = left, `button2Mac` = right in `src/main.cpp`):
  - **Short press**: scores a point for that side.
  - **Hold 1.2 s**: triggers **undo** (or swaps the starting server at 0–0).
  - **Hold both remotes together**: starts a new match on release (also works with both wired buttons).
- **Remote battery indicators** on row 15 (`include/remote_battery.h`):
  - **Docked** (plugged into the charging bay): 6-LED gauge per side (green ≥ 60 %, yellow 20–59 %, red < 20 %;
    top LED pulses while charging, solid green once charged).
  - **Undocked (in use) & battery < 20 %**: blinking red dot at the bottom outer corner (`(0, 15)` left /
    `(15, 15)` right).
- **Game rules** in `include/tt_game.h`: sets to 11 with a 2-point lead, best of 5, service changes every
  2 points (every point from 10–10), players change ends each set, and in the deciding set when one of
  them reaches 5 points. Every point is remembered (up to 255) so undo can replay the match without it.
- **Screen layout & animations** in `include/led_screen.h` and `include/animations.h`:
  - Sets as 2×2 squares in each player's colour, points 7 LEDs tall with no leading zero (4×7 font up to 9,
    3×7 from 10), service as a bar under the server's points on row 14.
  - **Startup**: ping-pong rally across the net + colour wipe.
  - **Set change / deciding-set 5-point end swap**: after the 3 s set-end score blink (or immediately at 5 points
    in set 5), opposing red/blue chevrons slide across to cue the end swap.
  - **Match victory**: 1.5 s winning-score blink followed by a golden crown and fireworks animation, then the
    final score with the loser dimmed.
- **Progressive & automatic sleep** (`include/power_manager.h`): after 10 min idle the matrix dims smoothly
  over 30 s to standby level; after 20 min idle it fades smoothly to off. Any button or remote press wakes it
  (a press waking a fully off display is consumed so it never scores a stray point).
- **Wi-Fi OTA & Live JavaScript Editor** (`include/ota_mode.h`, `include/js_engine.h`, `src/elk.c`):
  1. Hold **Reset (GPIO 10)** — or **both wired buttons (GPIO 5 + 6)** — while powering on the scoreboard
     (~0.5 s) until the cyan upload arrow appears.
  2. Connect to Wi-Fi **`Scoreboard-OTA`** (password: **`pingpong`**) and open **`http://192.168.4.1/`**.
  3. **Tab 1 — Animations JS (no recompilation)**: edit animations directly in the browser using the embedded
     [Elk](https://github.com/cesanta/elk) JS engine (12 KB fixed RAM pool, loop-iteration & C-stack guards,
     saved in LittleFS `/anim.js`). Supports optional hooks `onStartup(t)`, `onSideSwap(t, left)`,
     `onVictory(t, winner)` and `onDemo(t)` with native helpers `clear`, `pixel`, `hsv`, `rect`, `line`,
     `sin`, `cos`, `abs`, `floor`, `min`, `max`. Click **Tester** for a live 4 s preview on the LED matrix,
     **Sauvegarder** to persist, or **C++ par défaut** to revert. Undefined or failing hooks automatically
     fall back to the built-in C++ animations.
  4. **Tab 2 — Firmware OTA (`.bin`)**: build with `cd firmware/scoreboard && pio run` and upload
     `.pio/build/esp32-c3/firmware.bin`. The LED matrix shows live green progress and reboots automatically.
- Optional code, off by default: an iDotMatrix 32×32 display over BLE (`DISABLE_BLE`) and an IR remote
  (`ENABLE_IR`; its pin clashes with the LED pin, see `src/main.cpp`).

### Tests on a computer

`host_test/run.sh` builds the game logic, screen layout, wireless undo, power/sleep manager, battery overlay,
animations, buzzer scheduler and embedded Elk JS engine (including all web-editor presets and infinite-loop
protection) with gcc/g++ (C++17 & GNU++11). No board needed.

## `remote/`: the wireless remotes

- Board: **LOLIN32** (ESP32). Button on **GPIO 27** to GND (not GPIO 12: a strapping pin). Button LED
  through an NPN on **GPIO 25**, plug detection on **GPIO 33**, battery on **GPIO 35** (wiring in the main README).
- Sends over ESP-NOW to the scoreboard's MAC address (`scoreboardMac` in `src/main.cpp`):
  - `MSG_BUTTON_STATE` (3 bytes): button state + battery level on each change and every 250 ms while held.
  - `MSG_HELLO` (2 bytes): battery level when taken out of the charging bay.
  - `MSG_STATUS` (4 bytes): battery level, docked flag and charged flag on dock, on change, and every 5 s while docked.
- The button LED: one flash when the scoreboard got the press, three quick flashes when it did not, two
  slow blinks after that when the battery is below 20 %. Docked: breathes while charging, steady once
  charged. Taken out of the bay: on for 5 s and a hello message, then deep sleep.
- Undocked and idle for 2 s: deep sleep. The button or docking wakes it.
- To find a board's MAC address: the scoreboard prints it on serial at start-up; on a remote, enable `DEBUG`.

### Tests on a computer

`remote/host_test/run.sh` checks the LED patterns, battery levels, docking status reporting and sleep rules with g++.
