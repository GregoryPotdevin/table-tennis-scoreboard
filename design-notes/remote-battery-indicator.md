# Remote status light: the illuminated button

Status: hardware part of v1 (see the remote wiring in the [README](../README.md)); firmware written in `firmware/remote` (logic tested on a computer, not yet on the boards).

## Goal

Show at a glance that a remote is plugged in and charging, and that a press reached the scoreboard. It should cost nothing while the remote sleeps. The 30 mm arcade button already has a white LED inside, so no extra LED is needed.

## Hardware, per remote (LOLIN32 REV1 TYPE-C)

| Qty | Part | Wiring |
|---|---|---|
| 1 | NPN transistor (S8050, 2N2222) | LED − → collector, emitter → GND, base ← 1 kΩ ← GPIO 25; 100 kΩ from base to GND |
| 2 | 1 MΩ resistor + 100 nF capacitor | battery: VBAT → 1 MΩ → GPIO 35 → 1 MΩ → GND, 100 nF from GPIO 35 to GND |
| 1 + 1 | 680 kΩ and 1 MΩ resistors + 100 nF capacitor | plug detection: 5 V of the connector → 680 kΩ → GPIO 33 → 1 MΩ → GND, 100 nF from GPIO 33 to GND (≈ 3 V when plugged in) |

- The LED anode goes to the battery +, taken at the JST plug. The LED is the 5 V version with a built-in resistor, so it is dimmer at 3.7–4.2 V. If it is too pale, replace its resistor with 47 Ω.
- The 100 kΩ pull-down keeps the transistor off in deep sleep: the LED draws nothing.
- The board has no battery measurement of its own, hence the divider. 2 × 1 MΩ draws ~2 µA.
- Only ADC1 pins (GPIO 32–39) can be read while ESP-NOW is on: GPIO 35 for the battery.
- GPIO 33 is an RTC pin. It wakes the board from deep sleep (ext1, any high) when the remote is docked, alongside the button wake-up on GPIO 27 (ext0).

## Behaviour

| Situation | LED |
|---|---|
| docked, charging | breathes slowly (2 s period) |
| docked, full (≥ 4.15 V) | steady |
| taken out of the bay | on for 5 s, a hello message to the scoreboard, then deep sleep |
| press, delivered | one flash |
| press, not delivered | three quick flashes |
| press, battery below 20 % | two slow blinks after the flash |

- A docked remote stays awake: it runs from the case's 5 V and can still be used.
- Voltage to level: 4.2 V = 100 %, 3.3 V = 0 %. Average a few readings, taken before the radio sends, to avoid the voltage dip.
- The charger holds 4.2 V in its last phase, so "full" really means "almost full" (~90 %).

## Scoreboard side (optional, no extra hardware)

- Each ESP-NOW message of a remote also carries its battery level (one more byte; the scoreboard reads only the first two today, so old and new remotes mix).
- Below 20 %: a small blinking battery icon in a corner of the matrix, on the side of that remote.
- When the remotes are put back in the bay: show both levels for a few seconds.
