# Power board as a printed circuit

An option that replaces the hand-wired perfboard: 40 × 60 mm, two layers, same four holes, same place for the ESP32-C3 SuperMini. **Not manufactured or tested yet.**

![Front and back of the bare board](preview.png)

| File | Use |
|---|---|
| `scoreboard_power_gerbers.zip` | upload this one to the manufacturer |
| `bom.csv` | parts to solder |
| `scoreboard_power.kicad_pcb` | the board, for KiCad 7 or later |
| `layout.py`, `make_pcb.py` | the sources: `python3 make_pcb.py` rebuilds everything above |

Order: 2 layers, 1.6 mm, 1 oz copper, HASL, any colour.

| Socket | Connects |
|---|---|
| 5V IN | USB-C power module, + and − |
| SCREEN | LED panel 1: 5V, data, ground |
| BAY L, BAY R | charging connectors, each behind its resettable fuse |
| BTN L, BTN R | switches of the arcade buttons |
| LED L, LED R | LEDs of the arcade buttons, through 100 Ω |
| RESET, UNDO | small push buttons |
| VOICE | DFPlayer Mini (optional): 5V, ground, TX → its RX, RX ← its TX |
| BUZZER | piezo (optional) |

Solder the flat parts first (4 resistors, diode with its band on the square pad's side), then the headers, sockets and terminals, and the capacitor and fuses last.

- **Never plug a BTN cable into a LED socket**: with the button pressed, the 5 V would go to ground through the 100 Ω resistor. It gets hot but nothing else happens.
- The diode lets the computer's USB cable and the charger be plugged in together. There is no room for a USB plug while the SuperMini sits on the board: take it out of its headers to flash it, or update it over Wi-Fi.

Checked: KiCad's design rules (no short, no unconnected pad), the pins against the firmware, the voltage lost at 3 A (7 mV), and the fit in the case with plugs and wires (`enclosure/fit_check.py`).
