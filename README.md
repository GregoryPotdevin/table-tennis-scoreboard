# Table tennis scoreboard

A home-made wall scoreboard:
- a 16×16 LED matrix (4 WS2812B 8×8 panels) driven by a Lolin C3 Mini;
- two illuminated arcade buttons and two small undo / reset buttons on the top edge;
- two wireless remotes (ESP32, ESP-NOW) that stick under the table with magnets, and that are stored and charged in a bay under the screen.

**Project page** (3D view, every part in 3D, assembly guide): GitHub Pages of this repository, built from `docs/`.

![The case with the two remotes sliding out of their bay](enclosure/img/case_remotes.png)

## Printed parts (`enclosure/stl/`)

The case is 229 × 194.6 × 46.6 mm: a black body that holds everything, and a 1.6 mm blue and white façade held on by magnets, that you can take off and reprint without touching the rest. A remote is 105 × 44 × 31 mm. Every part prints without supports (tuned for a Bambu Lab P2S). Weights and times are estimates from the volumes: trust your slicer.

| Plate | File | Material | On the bed | ≈ Weight / time |
|---|---|---|---|---|
| 1 | `1_case_body` | black PLA, no colour change | front face down | 125 g / 4 h 40 |
| 2 | `4_case_back` | PLA | wall side down | 111 g / 4 h |
| 3 | `multicolour/2a_facade_blue`, `2b_facade_white` | PLA blue, white (AMS), one object, 100 % infill | front face down, pins up | 40 g / 1 h 30 |
| 4 | `multicolour/3b_screen_diffuser_white`, `3a_screen_grid_black` | PLA white then matte black (AMS), one object: the grid prints on the diffuser | diffuser down, notches up | 50 g / 2 h 30 |
| 5 | `remote/multicolour/5a…5c_remote_*` ×2 | PLA black, blue, white (AMS) | face down | 23 g / 1 h 10 each |
| 5 | `remote/6_remote_back` ×2 | PLA | outer face down, magnet pockets up | 10 g / 25 min each |

Without an AMS, print `2_facade` and `remote/5_remote_front` (one colour), and `3_diffuser_white` (3 layers of 0.2 mm, 100 %, concentric) plus `3_grid` (matte black) as two parts.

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
| 24 | neodymium magnets Ø8 × 1 mm (0.95 mm measured) | 16 in the body (stacks of 2), 8 in the façade |
| – | cyanoacrylate or epoxy glue | magnets, connectors |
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
| 4 | neodymium magnets Ø8 × 1 mm | two stacks of 2 in the back, 24 mm apart |
| 4 | M2 × 8 self-tapping screws | |
| 1 | NPN transistor (S8050 or 2N2222), 1 kΩ and 100 kΩ resistors | drives the button LED |
| 3 + 1 | 1 MΩ resistors + one 680 kΩ, two 100 nF capacitors | battery level, plug detection |

## Assembly

1. **Façade magnets.** Glue a stack of two Ø8 × 1 magnets into each seat on the front of the body and a single one into each pocket behind the façade, 0.1 mm below the surface. All body magnets with the same pole facing forward, all façade magnets with the opposite pole facing back: check with a loose magnet before the glue sets.
2. **Top buttons.** Snap the two arcade buttons into the top edge. Screw in the mini buttons: undo on the left, reset on the right (seen from the front).
3. **Charging connectors.** Solder 4 wires to the flat half of each connector, wired GND / 5 V / 5 V / GND. Run them up the channel of the central block. Glue the connector into its pocket, flush, facing the bay.
4. **Screen filter.** Body face down: the filter goes to the bottom of the guide frame, white side against the face, grid notches towards you.
5. **Panels.** LEDs towards the grid. Chain order, seen from the front: 1 bottom right, 2 bottom left, 3 top right, 4 top left.
6. **Foam.** Stick a pad on each of the 4 pillars of the back.
7. **Board.** Snap the Lolin C3 Mini into the back: pins towards the back, USB towards the bottom.
8. **Wiring.** See the table below. The USB cable enters through the notch in the left side, above the bay; tie it to the anchor.
9. **Close.** Four M3 screws: two above the bay, two above the screen.
10. **Façade.** Offer it up to the body: the 4 pins find their holes and the magnets pull it flat. To remove it, pull it towards you from the bottom edge.
11. **Wall.** Two screws 100 mm apart, level, standing **5.8 mm** out of the wall. Hook the keyholes and let the case slide down 10 mm: the screws end 30 mm below the top edge. Leave ~13 cm free on each side to slide the remotes out.
12. **Remotes.** For each one:
    - glue two stacks of 2 magnets into the back;
    - snap the button into the face;
    - wire the board (table below), battery below the board;
    - glue the spring connector at the inner end;
    - close with 4 M2 screws.
13. **Store them.** Slide each remote in from the side, button facing out. The right one goes in upside down, which the symmetric connector allows. To take one out: thumb on the face, finger in the groove of the back, pull.

### Removable façade

All the structure is in the black body: the 1 mm lip in front of the diffuser, the guide frame, the bay. The façade is only a 1.6 mm skin, so no light can leak between the two. 8 magnet pairs spread around the edge hold it flat (~0.5 kg each, ~4 kg for a 40 g plate); 4 Ø4 pins centre it and carry its weight. Its window is chamfered at 67° on the sides, so a player at the end of the table still sees the last LED column, and the white labels are 5.6 mm tall.

> **Power**: 256 LEDs at full white can draw ~15 A. The firmware limits them with `FastLED.setMaxPowerInVoltsAndMilliamps(5, 2000)`.

## Changing the model

The sizes of the bought parts are assumed: measure yours.
- `enclosure/remote.py`:
  - arcade button: `BTN_HOLE`, `BEZEL`, `BTN_CLIPS`, `BTN_BODY`;
  - pogo connector: `CONN`;
  - board: `BOARD`;
  - battery: `BATT`;
  - magnets: `MAG_D`, `MAG_T` (a stack of two, 1.9 mm), and the 24 mm between the two stacks `MAG_GAP`, set for the two metal plates under the table.
- `enclosure/matrix_enclosure.py`: LED pitch, screen stack, ESP32 board, wall keyholes.
- `enclosure/case.py`: the case itself; façade magnets `FMAG_D`, `FMAG_BODY_T`, `FMAG_PLATE_T`, their positions `FMAG_POS`, the pins `PIN_D`, `PIN_POS`, the plate thickness `FACADE_T`.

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
