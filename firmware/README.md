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
    switches who serves first. It acts on release (a tap under 0.8 s).
    - **Hold 2 s** (a blue bar fills the bottom row): changes the sound mode, saved across reboots:
      **beeps + voice → beeps only → silent** (beeps ↔ silent without the voice module). A speaker icon
      shows the new mode (`include/sound_mode.h`).
  - **Reset** on **GPIO 10**:
    - **Short tap (< 0.8 s)**: cycles display brightness (**indoor 40 → terrace 110 → outdoor 210**), saved
      in flash (`Preferences`) across reboots, with a brief sun/bar indicator.
    - **Hold 2 s**: starts a new match (progress bar fills across row 15).
- Optional passive piezo **buzzer** on **GPIO 3** to GND (safe non-strapping pin; nothing happens if no buzzer
  is wired). Plays short tones for points, undo, server swap, end swap, set/match win, reset and OTA.
- Optional **spoken score** (`include/voice.h`): a DFPlayer Mini on **GPIO 21** (TX, through 1 kΩ) and
  **GPIO 20** (RX) says the score after each point (the server's first, one clip per score up to 20–20),
  "balle de set / de match",
  set and match winners, "changement de côté", "annulé" and "nouveau match". The scoreboard probes the
  module for 10 s after boot and stays silent if it does not answer. Clips: `voice/`.
- Receives the remotes over **ESP-NOW**, with **no MAC address to type**: docking a remote pairs it
  (`include/remote_pairing.h`). Docked, a remote broadcasts its status with the bay it is in (read on a
  connector pin); the scoreboard learns its MAC, gives it that bay's side, answers with a pair ack
  (`3, 'T', 'S'`) and saves the pairing in flash. Dock the two remotes in the other bays and they swap
  sides; dock a new remote and it takes that side (an arrow in the player's colour shows it). Each remote:
  - **Short press**: scores a point for that side.
  - **Hold 1.2 s**: triggers **undo** (or swaps the starting server at 0–0).
  - **Hold both remotes together for 2 s**: starts a new match (also works with both wired buttons). A shorter
    overlap does nothing: neither press scores (`include/both_hold.h`).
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
- **Wi-Fi OTA update mode** (`include/ota_mode.h`):
  1. Build the binary with `cd firmware/scoreboard && pio run` (produces `.pio/build/esp32-c3/firmware.bin`).
  2. Hold **Reset (GPIO 10)** — or **both wired buttons (GPIO 5 + 6)** — while powering on the scoreboard
     (~0.5 s) until the cyan upload arrow appears.
  3. Connect to Wi-Fi **`Scoreboard-OTA`** (password: **`pingpong`**) and open **`http://192.168.4.1/`**.
  4. Upload `firmware.bin`: the LED matrix shows live green progress and reboots automatically when done.

### Tests on a computer

`host_test/run.sh` builds the game logic, screen layout, wireless undo, power/sleep manager, battery overlay,
animations and buzzer scheduler with g++ (a small stand-in for `Arduino.h`, compiled in both C++17 and
GNU++11). No board needed.

## `remote/`: the wireless remotes

- Board: **LOLIN32** (ESP32). Button on **GPIO 27** to GND (not GPIO 12: a strapping pin). Button LED
  through an NPN on **GPIO 25**, plug detection on **GPIO 33**, battery on **GPIO 35** (wiring in the main README).
- Sends over ESP-NOW. It learns the scoreboard's MAC from the pair ack it gets when docked (kept in flash);
  presses and hellos go to that MAC (broadcast until then), statuses are always broadcast:
  - `MSG_BUTTON_STATE` (3 bytes): button state + battery level on each change and every 250 ms while held.
  - `MSG_HELLO` (2 bytes): battery level when taken out of the charging bay.
  - `MSG_STATUS` (5 bytes): battery level, docked flag, charged flag and bay (GPIO 26: left / right) on dock,
    on change, and every 5 s while docked.
- Plug detection on **GPIO 33**, bay on **GPIO 26** (connector pin tied to GND in the left bay only).
- The button LED: one flash when the scoreboard got the press, three quick flashes when it did not, two
  slow blinks after that when the battery is below 20 %. Docked: breathes while charging, steady once
  charged. Taken out of the bay: on for 5 s and a hello message, then deep sleep.
- Undocked and idle for 2 s: deep sleep. The button or docking wakes it.
- First use: flash both, then dock each remote once in its bay. Nothing to configure.

### Tests on a computer

`remote/host_test/run.sh` checks the LED patterns, battery levels, docking status reporting and sleep rules with g++.

## `idotmatrix_test/`: trial for a ready-made Bluetooth display

Shows a score on an iDotMatrix 32×32 display from any ESP32, and measures how fast animations can go. Nothing to
wire: the ESP32 on its USB cable, the display on its own. Close the phone app first (one connection only), then:

```bash
cd firmware/idotmatrix_test && pio run -e lolin32 -t upload -t monitor
```

`-e esp32-c3` for a Lolin C3 Mini. It loops by itself; the numbers it displays are frames per second (red:
acknowledged messages, green: back to back). Keys are listed at the top of `src/main.cpp`.
