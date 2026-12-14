# Table tennis scoreboard

A home-made wall scoreboard:
- a 16×16 LED matrix (4 WS2812B 8×8 panels) driven by a Lolin C3 Mini;
- two illuminated arcade buttons and two small undo / reset buttons on the top edge;
- two wireless remotes (ESP32, ESP-NOW) that stick under the table with magnets, and that are stored and charged in a bay under the screen.

**Project page** (3D view, every part in 3D, assembly guide): GitHub Pages of this repository, built from `docs/`.

![The case with the two remotes sliding out of their bay](enclosure/img/case_remotes.png)

## Printed parts (`enclosure/stl/`)

The case is 223 × 194.6 × 45 mm. A remote is 102 × 44 × 31 mm. Every part prints without supports (tuned for a Bambu Lab P2S). Weights and times are estimates from the volumes: trust your slicer.

| Plate | File | Material | On the bed | ≈ Weight / time |
|---|---|---|---|---|
| 1 | `multicolour/1a_case_black`, `1b_case_blue`, `1c_case_white` | PLA black, blue, white (AMS), one object | front face down | 140 g / 5 h 30 |
| 2 | `4_case_back` | PLA | wall side down | 111 g / 4 h |
| 3 | `2_grid` | matte black PLA | notches up | 37 g / 2 h |
| 3 | `3_diffuser_white` | white PLA: 3 layers of 0.2 mm, 100 % infill, concentric | flat | 13 g / 35 min |
| 4 | `remote/multicolour/5a…5c_remote_*` ×2 | PLA black, blue, white (AMS) | face down | 23 g / 1 h 10 each |
| 4 | `remote/6_remote_back` ×2 | PLA | outer face down, magnet pockets up | 10 g / 25 min each |

Without an AMS, print `1_case_shell` and `remote/5_remote_front` (one colour) instead of the multicolour files.

## Bill of materials

**Case**

| Qty | Part | Notes |
|---|---|---|
| 4 | WS2812B 8×8 rigid LED panel, 65 × 65 mm | LED pitch 8.125 mm |
| 1 | Lolin C3 Mini | |
| 2 | 30 mm illuminated snap-in arcade button, white | **5 V LED** (a 12 V LED stays dark) |
| 2 | 12 mm momentary push button, metal, flat head | ≤ 24 mm deep, nut ≤ 16 mm |
| 2 | magnetic pogo connector pair, 4 pins, 5 V 1 A | flat half in the case, spring half in the remote |
| 2 | 0.5 A resettable fuse (PTC) | one per connector |
| 1 | 330 Ω resistor, 1000 µF 10 V capacitor | LED data line, LED 5 V |
| 1 | USB-C cable and 5 V 3 A charger | 2 A for the LEDs, 0.5 A per remote |
| 4 | M3 × 10 countersunk screws | self-tapping into the bosses |
| 4 | adhesive foam pads Ø10 × 2 mm | on the pillars, they press the panels |
| 1 | small cable tie | USB cable strain relief |
| 2 | wall screws Ø4 max (head ≤ 8 mm) and plugs | 100 mm apart |
| – | Dupont wires, 0.5 mm² wire for the panels' 5 V | |

**Each remote (×2)**

| Qty | Part | Notes |
|---|---|---|
| 1 | ESP32 LOLIN32 REV1 TYPE-C | has a LiPo charger |
| 1 | 1S LiPo 503035, ~500 mAh, JST PH 2.0 | check the plug polarity |
| 1 | 30 mm illuminated snap-in arcade button, white, 5 V LED | the same as on the case |
| 1 | spring half of the pogo connector | |
| 1 | short USB-C cable with an angled plug, cut | connector → board, no soldering on the charger |
| 4 | neodymium magnets Ø8 × 2 mm | glued into the back |
| 4 | M2 × 8 self-tapping screws | |
| 1 | NPN transistor (S8050 or 2N2222), 1 kΩ and 100 kΩ resistors | drives the button LED |
| 3 + 1 | 1 MΩ resistors + one 680 kΩ, two 100 nF capacitors | battery level, plug detection |

## Assembly

1. **Top buttons.** Snap the two arcade buttons into the top edge. Screw in the mini buttons: undo on the left, reset on the right (seen from the front).
2. **Charging connectors.** Solder 4 wires to the flat half of each connector, wired GND / 5 V / 5 V / GND. Run them up the channel of the central block. Glue the connector into its pocket, flush, facing the bay.
3. **Diffuser.** Shell face down: the diffuser goes to the bottom of the guide frame.
4. **Grid.** Notches towards you (towards the LEDs).
5. **Panels.** LEDs towards the grid. Chain order, seen from the front: 1 bottom right, 2 bottom left, 3 top right, 4 top left.
6. **Foam.** Stick a pad on each of the 4 pillars of the back.
7. **Board.** Snap the Lolin C3 Mini into the back: pins towards the back, USB towards the bottom.
8. **Wiring.** See the table below. The USB cable enters through the notch in the left side, above the bay; tie it to the anchor.
9. **Close.** Four M3 screws: two above the bay, two above the screen.
10. **Wall.** Two screws 100 mm apart, level, standing **5.8 mm** out of the wall. Hook the keyholes and let the case slide down 10 mm: the screws end 30 mm below the top edge. Leave ~13 cm free on each side to slide the remotes out.
11. **Remotes.** For each one:
    - glue the 4 magnets into the back;
    - snap the button into the face;
    - wire the board (table below), battery below the board;
    - glue the spring connector at the inner end;
    - close with 4 M2 screws.
12. **Store them.** Slide each remote in from the side, button facing out. The right one goes in upside down, which the symmetric connector allows. To take one out: thumb on the face, finger in the groove of the back, pull.

### Case wiring (Lolin C3 Mini)

| What | Pin | How |
|---|---|---|
| LED data | GPIO 4 | through 330 Ω to DIN of panel 1, then DOUT → DIN. Each panel starts at its bottom-right LED (seen from the front), rows right to left. If yours differ, adapt `panel()` and `xy()` in `firmware/scoreboard/src/scoreboard.cpp` |
| LED power | 5V, GND | to every panel; 1000 µF across 5 V / GND at panel 1 |
| left arcade button | GPIO 5 | to GND; its LED: + to 5 V, − to GND (always on) |
| right arcade button | GPIO 6 | to GND; LED as above |
| undo | GPIO 7 | to GND |
| reset | GPIO 10 | to GND, hold 2 s |
| charging connectors | 5V, GND | 5 V → 0.5 A fuse → the two middle pins; GND → the two outer pins |

### Remote wiring (LOLIN32)

| What | Pin | How |
|---|---|---|
| button contact | GPIO 12 | to GND (wakes the board) |
| button LED | GPIO 25 | LED + to battery +. LED − to the NPN collector, emitter to GND. Base ← 1 kΩ ← GPIO 25; 100 kΩ from base to GND |
| plug detection | GPIO 33 | connector 5 V → 680 kΩ → GPIO 33 → 1 MΩ → GND, 100 nF across |
| battery level | GPIO 35 | battery + → 1 MΩ → GPIO 35 → 1 MΩ → GND, 100 nF across |
| charging | USB-C | connector GND / 5 V / 5 V / GND → cut USB-C cable (red 5 V, black GND) plugged into the board |

A "5 V" LED has its resistor built in and is dimmer at 3.7–4.2 V. Try it on the battery before closing; if it is too pale, replace its resistor with 47 Ω.

Button LED behaviour (remote firmware, coming next):
- docked and charging: the LED breathes;
- docked and full: steady;
- taken out: on for 5 s, then the remote sleeps;
- each press: one flash when the scoreboard got it, three quick flashes when it did not.

> **Power**: 256 LEDs at full white can draw ~15 A. The firmware limits them with `FastLED.setMaxPowerInVoltsAndMilliamps(5, 2000)`.

## Changing the model

The sizes of the bought parts are assumed: measure yours.
- `enclosure/remote.py`:
  - arcade button: `BTN_HOLE`, `BEZEL`, `BTN_CLIPS`, `BTN_BODY`;
  - pogo connector: `CONN`;
  - board: `BOARD`;
  - battery: `BATT`;
  - magnets: `MAG_D`, `MAG_T`, and their spacing `MAG_POS`.
- `enclosure/matrix_enclosure.py`: LED pitch, screen stack, ESP32 board, wall keyholes.
- `enclosure/case.py`: the case itself.

```sh
pip install manifold3d trimesh numpy matplotlib
cd enclosure
python3 case.py            # checks every collision and clearance (fit_check.py)
python3 export.py          # regenerates stl/ (python3 export.py SITE_DIR also writes the web meshes)
```

![Back of the case](enclosure/img/case_back.png) ![Exploded remote](enclosure/img/remote_exploded.png)

## Firmware (`firmware/`)

PlatformIO projects for the scoreboard and the remotes; see [firmware/README.md](firmware/README.md).

## Coming next

- Remote firmware for the button LED (plug detection, charging, acknowledgement)
- Sizes recalibrated on the real parts (buttons, connector and its flange, board, battery, magnet spacing)
- Optionally, light the arcade button of the serving player
