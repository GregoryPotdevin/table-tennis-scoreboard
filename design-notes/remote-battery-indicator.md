# Remote battery indicator (optional, not built yet)

Status: proposal, kept for later. Everything below is optional: a remote built without it
works exactly as today, and the firmware will enable it with a build flag
(`-D BATTERY_INDICATOR` in `firmware/remote/platformio.ini`).

## Goal

Show the battery level of a remote only when it is awake (a button press) or plugged in
(charging dock), so it costs nothing while it sleeps.

## Hardware, per remote (Lolin32 Lite)

| Qty | Part | Wiring |
|---|---|---|
| 1 | 5 mm RGB LED, common cathode | R → GPIO 25, G → GPIO 26, B → GPIO 27, cathode → GND |
| 3 | 220 Ω resistor | one per LED colour |
| 2 | 1 MΩ resistor + 100 nF capacitor | battery divider: VBAT → 1 MΩ → GPIO 35 → 1 MΩ → GND, 100 nF from GPIO 35 to GND |
| 2 | 1 MΩ resistor + 100 nF capacitor | plug detection: 5 V of the dock connector → 1 MΩ → GPIO 33 → 1 MΩ → GND, 100 nF from GPIO 33 to GND |

- The Lolin32 Lite has no battery measurement of its own, hence the divider. 2 × 1 MΩ draws ~2 µA.
- Only ADC1 pins (GPIO 32–39) can be read while Wi-Fi / ESP-NOW is on: GPIO 35 for the battery.
- GPIO 33 is an RTC pin: it can wake the board from deep sleep (ext1, any high) when the remote
  is plugged in, alongside the button wake-up on GPIO 12 (ext0).
- Not a WS2812 LED: it draws ~1 mA even when off and would drain the battery in deep sleep.
- Check whether the board already has a charge LED: if so, a hole or light pipe in the remote
  enclosure is enough for the "charging" part.
- In the remote enclosure, the LED sits on the front face next to the button, so it can be seen
  through the front slot of the docking bay (see `enclosure/concepts/docking_bay.py`).

## Behaviour

- On every button press: 1 s flash, green above 60 %, orange 20–60 %, red below 20 %.
- Plugged in: slow pulse while charging; steady green for a few seconds once full
  (≥ 4.15 V while on the charger), then off and back to deep sleep.
- Voltage to level: 4.2 V = 100 %, 3.3 V = 0 %; average a few readings, measured before the
  radio sends to avoid the voltage dip.

## Scoreboard side (optional, no extra hardware)

- Each ESP-NOW message of a remote also carries its battery level (one more byte).
- Below 20 %: a small blinking battery icon in a corner of the matrix, on the side of that remote.
- When the remotes are put back in the dock: show both levels for a few seconds.
