# Table tennis scoreboard

A home-made wall scoreboard: a 16×16 LED matrix (4 WS2812B 8×8 panels) driven by an ESP32, two arcade buttons on the case, and two magnetic ESP32 remotes under the table (ESP-NOW).

![Exploded view of the case](enclosure/img/exploded.png)

## Bill of materials

| Qty | Part | Notes |
|---|---|---|
| 4 | WS2812B 8×8 LED panel, 65 × 65 mm | independent plates; measure the LED pitch (8.125 mm) |
| 1 | Lolin C3 Mini (34.3 × 25.4 mm) | `BOARD = "devkit38"` in the model for an ESP32 DevKit 38 pins |
| 2 | 30 mm arcade button with microswitch | nut type, body + switch ≤ 33 mm deep |
| 1 | 5 V USB power supply, ≥ 2 A (3 A with the charging docks), and a USB cable | the firmware limits the LEDs to 2 A |
| 4 | M3 × 10 countersunk screws | back → shell |
| 2 | Ø4 wall screws (head ≤ 8 mm, ≤ 3 mm thick) and plugs | keyholes 100 mm apart |
| 4 | 2 mm adhesive foam pads, Ø10 | on the pillar ends, they press the panels |
| 1 | cable tie | USB cable strain relief |
| – | Dupont wires, 330 Ω resistor on the data line, 1000 µF capacitor on 5 V | recommended for WS2812B |
| – | filament: ≈ 195 g (PLA/PETG dark, black, white) | multicolour façade: + blue |

## Enclosure (`enclosure/`)

155 × 201 × 45 mm, 4 parts printable without supports (tuned for a Bambu Lab P2S):

| File | Material | Orientation on the bed | ≈ Weight / time |
|---|---|---|---|
| `stl/1_front_shell.stl` | dark PLA/PETG | front face down | 78 g / 2 h 26 |
| `stl/multicolour/1a…1c_*.stl` | black + blue + white (AMS) | one object, front face down | 87 g / 3 h 13 |
| `stl/2_grid.stl` | matte black PLA | notches up | 38 g / 2 h 05 |
| `stl/3_diffuser_white.stl` | white PLA, 3 layers of 0.2 mm | flat | 13 g / 38 min |
| `stl/4_back.stl` | PLA/PETG | wall side down | 66 g / 2 h 02 |

Print either `1_front_shell` or the three `multicolour` files (blue table with white lines). With the optional charging docks, use the file of `stl/charging_docks/` instead of `1_front_shell` or `1a_shell_black`.

The grid separates the light of each LED (sharp square pixels) and the diffuser softens it; the window has a thin 1 mm lip with a 45° chamfer, so the edge LEDs stay visible from the side. Four pillars of the back press the centre of each panel through foam, the ESP32 snaps into the back, the USB cable enters through a notch at the bottom.

**Assembly**
1. Check that a panel and a button fit in the printed shell.
2. Mount the buttons from the front and tighten the nuts.
3. Shell face down on the table: diffuser, grid (notches towards the LEDs), then the 4 panels, LEDs towards the grid.
4. Stick a foam pad on the end of each pillar of the back.
5. Snap the Lolin C3 Mini in (pins towards the back): antenna side into the grooves, then press the USB side.
6. Wiring: data → DIN of the first panel, 5 V/GND to the 4 panels, each button between a GPIO and GND.
7. Run the USB cable through the bottom notch and secure it with the cable tie.
8. Close with the 4 M3 screws.
9. Wall: drive the two screws 100 mm apart, level, leaving **5.5 to 6 mm** out of the wall (the head goes into the 3 mm pocket behind the 3 mm back plate). Hook the case and slide it down.

> **Power**: 256 LEDs at full white can draw ~15 A. The firmware limits them with `FastLED.setMaxPowerInVoltsAndMilliamps(5, 2000)`.

### Changing the model

All dimensions are at the top of `enclosure/matrix_enclosure.py` (LED pitch, button hole, ESP32 size, thicknesses…).

```sh
pip install manifold3d trimesh numpy
cd enclosure
python3 export.py          # regenerates stl/ (python3 export.py SITE_DIR also writes the web meshes)
python3 fit_check.py       # checks collisions and clearances with the purchased parts
```

`fit_check.py` models the purchased parts with assumed sizes (button depth, Dupont housings, screw heads…): measure yours and adjust the values at the top of the file. It checks that the panels are pressed (0.5 mm of foam squeeze), that the buttons and their spade terminals fit (a Ø26 hole in the back behind each button gives 3 mm more), that the Dupont connectors of the ESP32 have room to bend, and the screw engagement.

### Optional charging docks for the remotes

Each side of the case can hold a remote: its magnets stick to two steel discs hidden behind the side wall, and a magnetic pogo connector flush with the wall brings 5 V to the remote's own LiPo charger (the Lolin32 Lite has one).

| Where | Qty | Part |
|---|---|---|
| both | 2 | magnetic pogo connector pair, 3 pins at 2.54 mm: [Adafruit 5360](https://www.adafruit.com/product/5360) (≈ 15 × 4 × 5.5 mm: measure yours, `DOCK_CONN`) |
| case | 4 | steel discs or washers Ø12 × 1.5 mm, glued from the inside |
| case | 2 | 0.5 A resettable fuse (PTC polyfuse), one per dock, so a short on the contacts is harmless |
| remote | 1 | short micro-USB cable, cut: plugs into the Lolin32 Lite, no soldering on the board |
| remote | 1 | protected 1S LiPo with a JST PH 2.0 plug (check the polarity!), e.g. 500 mAh |

The flat side of the connector goes into the case, the spring pins into the remote. Wire the three contacts GND / 5 V / GND on both sides: the connector then works either way round and 5 V always meets 5 V. Leaving the remotes docked all the time is fine: the charger stops at 4.2 V.

## Firmware (`firmware/`)

PlatformIO projects for the scoreboard and the remotes; see [firmware/README.md](firmware/README.md).

## Coming next

- Enclosure of the magnetic remotes (with the connector of the charging docks)
- Wiring between the panels in the assembly guide
- Concept study: arcade and undo/reset buttons on the top edge (or arcade buttons beside the screen), and a docking bay for the remotes (`enclosure/concepts/docking_bay.py`)
- Optional battery indicator on the remotes ([design-notes/remote-battery-indicator.md](design-notes/remote-battery-indicator.md))
- 3D view, assembly guide and downloads on GitHub Pages
