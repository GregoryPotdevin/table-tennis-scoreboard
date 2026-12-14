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
- Optional small buttons, to GND: **undo** on **GPIO 7** (removes the last point, even one that ended a
  set) and **reset** on **GPIO 10** (hold 2 s to start a new match). Nothing happens if they are not fitted.
- Receives the remotes over **ESP-NOW**. Each remote is identified by its MAC address
  (`button1Mac` = left, `button2Mac` = right in `src/main.cpp`).
- Game rules in `include/tt_game.h`: sets to 11 with a 2-point lead, best of 5, service changes every
  2 points (every point from 10–10), players change ends each set, and in the deciding set when one of
  them reaches 5 points. Every point is remembered (up to 255) so undo can replay the match without it.
- Screen layout in `include/led_screen.h`: sets as 2×2 squares in each player's colour, points 7 LEDs tall
  with no leading zero (4×7 font up to 9, 3×7 from 10), service as a bar under the server's points. After a
  set its score stays up for 3 s with the winner's points blinking; at the end the loser's points dim.
- Press both buttons (or both remotes) together to start a new match.
- Optional code, off by default: an iDotMatrix 32×32 display over BLE (`DISABLE_BLE`) and an IR remote
  (`ENABLE_IR`; its pin clashes with the LED pin, see `src/main.cpp`).

### Tests on a computer

`host_test/run.sh` builds the game logic and the screen with g++ (a small stand-in for `Arduino.h`) and
checks the rules, undo and the layout, including 20–20. No board needed.

## `remote/`: the wireless remotes

- Board: **LOLIN32** (ESP32). Button on **GPIO 27** to GND (not GPIO 12: a strapping pin). Button LED
  through an NPN on **GPIO 25**, plug detection on **GPIO 33**, battery on **GPIO 35** (wiring in the main README).
- Sends its button state and battery level over ESP-NOW to the scoreboard's MAC address (`scoreboardMac`
  in `src/main.cpp`): on each change, and every 250 ms while held. The scoreboard reads the first two
  bytes, so the battery byte changes nothing on its side.
- The button LED: one flash when the scoreboard got the press, three quick flashes when it did not, two
  slow blinks after that when the battery is below 20 %. Docked: breathes while charging, steady once
  charged. Taken out of the bay: on for 5 s and a hello message, then deep sleep.
- Undocked and idle for 2 s: deep sleep. The button or docking wakes it.
- To find a board's MAC address: the scoreboard prints it on serial at start-up; on a remote, enable `DEBUG`.

### Tests on a computer

`remote/host_test/run.sh` checks the LED patterns, battery levels, docking and sleep rules with g++.
