# Table tennis scoreboard

A home-made wall scoreboard:
- a 16×16 LED matrix (4 WS2812B 8×8 panels) driven by a Lolin C3 Mini;
- two illuminated arcade buttons and two small undo / reset buttons on the top edge;
- two wireless remotes (ESP32, ESP-NOW) that stick under the table with magnets, and that are stored and charged in a bay under the screen.

**Project page** (3D view, every part in 3D, assembly guide, shopping list, the screen's animations): https://gregorypotdevin.github.io/table-tennis-scoreboard/ (GitHub Pages, built from `docs/`; the animations in `docs/anim.json` come from `firmware/scoreboard/host_test/render_frames.cpp`).

![The case with the two remotes sliding out of their bay](enclosure/img/case_remotes.png)

## Printed parts (`enclosure/stl/`)

The case is 225 × 194.6 × 46.6 mm: a black body that holds everything, and a 1.6 mm blue and white façade held on by magnets, that you can take off and reprint without touching the rest. A remote is 103 × 44 × 31 mm. Parts already printed and what fits them: [enclosure/PRINTED.md](enclosure/PRINTED.md). Every part prints without supports (tuned for a Bambu Lab P2S). Weights and times are estimates from the volumes: trust your slicer.

| Plate | File | Material | On the bed | ≈ Weight / time |
|---|---|---|---|---|
| 1 | `1_case_body` | black PLA, no colour change | front face down | 125 g / 4 h 40 |
| 2 | `4_case_back` | PLA | wall side down | 105 g / 3 h 50 |
| 2 | `7_kickstand` | PLA (same plate as the back) | outer face down, hinges up | 15 g / 30 min |
| 3 | `multicolour/2a_facade_blue`, `2b_facade_white` | PLA blue, white (AMS), one object, 100 % infill | front face down, pins up | 40 g / 1 h 30 |
| 4 | `multicolour/3b_screen_diffuser_white`, `3a_screen_grid_black` | PLA white then matte black (AMS), one object: the grid prints on the diffuser | diffuser down, notches up | 50 g / 2 h 30 |
| 5 | `remote/multicolour/5a_remote_black`, `5b_remote_white` ×2 | PLA black, white (AMS), one object: neutral, goes with any façade | face down | 23 g / 1 h 10 each |
| 5 | `remote/6_remote_back` ×2 | PLA | outer face down, magnet pockets up | 10 g / 25 min each |

The three two-colour objects also exist as single files in `enclosure/3mf/` (`2_facade`, `3_screen_filter`, `5_remote_front`): the parts are already together, white on filament 1, the other colour on filament 2, with no print settings inside. Bambu Studio says that the file is not from Bambu Lab: that is expected. The 3MF files were written from Bambu Studio's source code and checked against the STL files, but not opened in Bambu Studio yet: check the two colours in the preview before you print.

The pogo connectors are 3.9 mm deep, but the case's pockets are 6 mm: print 2 `9_pogo_shim` (PLA, flat, ends up, 100 % infill), one behind each connector of the case. The remotes' pockets have the right size. The remote's front also has thin stops around the board (1 mm of play, to snap off if your board is bigger) and a rib along each wall for an optional 43 × 12 mm strip of perfboard on edge, for the transistor and the resistors. It centres the connector and slips over the soldered wires from its open side.

With an ESP32-C3 SuperMini instead of the Lolin C3 Mini, also print `8_supermini_adapter` (PLA, flat, 1 g): it slides into the same cradle. Slide the antenna end of the board under the two lips, headers through the slots, and put a dot of glue on the two corners next to the USB socket.

Without an AMS, print `2_facade` and `remote/5_remote_front` (one colour), and `3_diffuser_white` (3 layers of 0.2 mm, 100 %, concentric) plus `3_grid` (matte black) as two parts.

## Bill of materials

**Case**

| Qty | Part | Notes |
|---|---|---|
| 4 | WS2812B 8×8 rigid LED panel, 65 × 65 mm | LED pitch 8.125 mm |
| 1 | Lolin C3 Mini | or an ESP32-C3 SuperMini on the printed `8_supermini_adapter`: same pin numbers |
| 2 | 30 mm illuminated snap-in arcade button, white | **5 V LED** (a 12 V LED stays dark) |
| 2 | 12 mm momentary push button, metal, flat head | ≤ 24 mm deep, nut ≤ 16 mm |
| 2 | magnetic pogo connector pair, 4 pins, 5 V 1 A | flat half in the case, spring half in the remote |
| 1 | 40 × 60 mm perfboard | the power board, corner holes |
| 1 | USB-C female power module, 2 pins | 5 V / GND, 5.1 kΩ on CC; board up to 12 × 12 mm, socket mounted on one face (measure yours: `USB_PCB`, `USB_OVER` in case.py) |
| 2 | 0.75 A resettable fuse (PTC, trips at 1.5 A) | one per connector: a charging remote draws ~0.6 A |
| 1 | 330 Ω resistor, 1000 µF 10 V capacitor | LED data line, LED 5 V |
| 1 | 5 V 3 A charger and USB-C cable | straight plug up to 30 mm long, plugged in under the case; 1.2 A at most for the LEDs, ~0.6 A per charging remote |
| 20 | neodymium magnets Ø8 × 1 mm (0.95 mm measured) | 8 in the body, 8 in the façade, 4 for the kickstand |
| – | gel superglue and epoxy | superglue for the magnets and connectors; epoxy for the USB-C module (every unplug pulls on it) |
| 4 | M3 × 8 pan-head self-tapping screws | power board (drill its 4 corner holes out to 3 mm) |
| 4 | M3 × 10 countersunk screws | self-tapping into the bosses (back plate) |
| 2 | M3 × 16 headless (grub) screws + 1.5 mm hex key | kickstand hinge pins (inserted from outside in) |
| 4 | felt or rubber pads, 3 mm thick | on the back: without them the vents and the speaker are flat against the wall |
| 4 | adhesive foam pads Ø10 × 2 mm | on the pillars, they press the panels |
| 2 | wall screws Ø4 max (head ≤ 8 mm) and plugs | 100 mm apart |
| – | Dupont wires, 0.5 mm² wire for the panels' 5 V | |

**Each remote (×2)**

| Qty | Part | Notes |
|---|---|---|
| 1 | ESP32 LOLIN32 REV1 TYPE-C | has a LiPo charger |
| 1 | 1S LiPo 54 × 34.5 mm (603450 size, ~1000 mAh), JST PH 2.0 | up to 10 mm thick fits; check the plug polarity |
| 1 | 30 mm illuminated snap-in arcade button, white, 5 V LED | the same as on the case |
| 1 | spring half of the pogo connector | |
| 1 | short USB-C cable with an angled plug, cut | connector → board, no soldering on the charger |
| 8 | neodymium magnets Ø8 × 1 mm | four stacks of 2 in the back, two near each end |
| 4 | M2 × 8 countersunk self-tapping screws | must sit flush (0.2 mm clearance in the bay) |
| 1 | NPN transistor (S8050 or 2N2222), 2 × 1 kΩ and 1 × 100 kΩ resistors | drives the button LED; the second 1 kΩ for the bay pin |
| 3 + 1 | 1 MΩ resistors + one 680 kΩ, two 100 nF capacitors | battery level, plug detection |

**Optional**

| Qty | Part | Notes |
|---|---|---|
| 2 | adhesive steel plate | under the table, if the underside is not metal |
| 1 | USB power bank + USB-C cable | for outdoor tabletop play: plugged in under the case, the cable leaves through the rear opening below the kickstand |
| 1 | passive piezo buzzer (3–5 V) | optional, wired to GPIO 3 and GND (nothing happens if omitted) |
| 1 + 1 + 1 | DFPlayer Mini (or MP3-TF-16P), small 4–8 Ω speaker (≤ 3 W, Ø 28–40 mm), microSD card (any size, FAT32) | optional **spoken score**, see [voice/README.md](voice/README.md); plus one 1 kΩ resistor |

## Assembly

1. **Façade magnets.** Glue one Ø8 × 1 magnet into each seat on the front of the body and one into each pocket behind the façade, 0.1 mm below the surface (the hole behind each body seat lets you push out a magnet glued the wrong way). All body magnets with the same pole facing forward, all façade magnets with the opposite pole facing back: check with a loose magnet before the glue sets.
2. **Top buttons, pre-wired.** First solder (or crimp spade connectors) ~40 cm wires. Arcade button: one 2-wire cable on the switch, another on the LED (red on +), both labelled. (With the C3 Mini in its cradle, 3 wires do: yellow and black on the switch, red on the LED +, and a short bridge from the LED − to the black terminal.) Mini button: grey on one terminal, black on the other. Snap the arcade buttons into the top edge, screw in the mini buttons: undo on the left, reset on the right (seen from the front). The wires hang inside the body until step 8.
3. **Charging connectors.** On the flat half of each connector, bridge the two middle pins (5 V), then solder 2 wires of ~35 cm (thin, 0.25 mm², bent sideways right at the pins): orange to 5 V, black to GND. **Left bay** (seen from the front): bridge the two outer pins and solder the black wire to them. **Right bay**: solder the black wire to the outer pin away from the façade only, and leave the outer pin towards the façade free: that is how a remote knows which bay it charges in (and so which side it scores for). Body face down, bay towards you: feed the wires through the connector's pocket from the bay side into the 8 mm vertical channel in the middle of the block, then push them up: they come out above the bay ceiling, inside the body. **Before gluing**, mate each flat half with its spring half: they only attract one way round. Mark the end of all four halves that goes towards the façade, the same magnetic end for all. Pull the wires gently while pushing the connector into its pocket, flush with the block, then glue it (gel superglue). The 4 wires wait for step 8.
4. **Screen filter.** Body face down: the filter goes to the bottom of the guide frame, white side against the face, grid notches towards you.
5. **Panels.** First chain them on the table: each panel's output to the next one's input (DOUT → DIN, 5 V, GND; the supplied 3-pin leads or 3 wires of 10 cm), 1 → 2 → 3 → 4. On panel 1's input, solder 3 wires of ~40 cm: green on DIN, red (0.5 mm²) on 5 V, black (0.5 mm²) on GND. Then lay them in, LEDs towards the grid. Chain order, seen from the front: 1 bottom right (bottom left with the body face down), 2 bottom left, 3 top right, 4 top left.
6. **Foam & kickstand.** Stick a pad on each of the 4 pillars of the back. Glue 2 Ø8 × 1 magnets into the kickstand crossbar and 2 matching magnets into the back recess, then fit the kickstand with 2 headless M3 × 16 screws (before mounting the power board): lay each one in the groove outside its hinge lug and drive it in with a 1.5 mm hex key until it is flush with the lug. The kickstand must swing freely. Never force it past its stop. With the back already printed (no groove), see [enclosure/PRINTED.md](enclosure/PRINTED.md). Then the USB-C module: solder 2 × 0.5 mm² wires of ~25 cm (red 5 V, black GND), lay them in the groove above its pocket and glue it at the top of the tunnel in the bay block, socket down (epoxy preferred: every unplug pulls on it). The wires leave the top of the block; when closing, they drop into the notch in the bay ceiling.
7. **Boards.** Snap the Lolin C3 Mini into the back: pins towards the back, USB towards the bottom. Drill the 4 corner holes of the power board out to 3 mm, then screw it (soldered beforehand, see below) onto its 4 posts beside the screen with M3 × 8 screws, parts towards you.
8. **Wiring.** Body face down, back lying beside it, inside up: every waiting wire goes from the body to the power board on the back (keep ~10 cm of slack to open the case). In this order:
    - GND (black): panel 1, both arcade buttons, both mini buttons, both connectors, USB-C module → GND rail;
    - 5 V (red): panel 1, USB-C module, the arcade buttons' LED + → 5 V rail;
    - connectors (orange): each to its fuse, the fuse's other leg to the 5 V rail;
    - with the SuperMini on the power board, follow the hole by hole plan instead of the next line;
    - C3 Mini, with female Dupont leads: 5V ← 5 V rail, GND ← GND rail, GPIO 4 ← the 330 Ω resistor (its other leg takes panel 1's green wire), GPIO 5 ← left arcade yellow, GPIO 6 ← right arcade yellow, GPIO 7 ← undo grey, GPIO 10 ← reset grey.

    Tape them into 2 bundles (buttons at the top, connectors and panel at the bottom). Details in the table below.
9. **Close.** Four M3 screws: two above the bay, two above the screen.
10. **Façade.** Offer it up to the body: the 4 pins find their holes and the magnets pull it flat. To remove it, pull it towards you from the bottom edge.
11. **Wall or table.** On a wall: two screws 100 mm apart, level, standing **8.8 mm** out of the wall (kickstand folded flush). First stick 4 pads, 3 mm thick, near the corners of the back: they leave air for the vents and let the voice out. On a table outdoors: pull the kickstand out to its stop (56°, the screen leans back 30°), lay a USB power bank of any size on the table behind it (about 12 cm of room), plug the cable in under the case (a straight plug goes all the way into the tunnel) and lead it out through the rear opening below the kickstand's crossbar. On the wall, same socket, the cable goes straight down.
12. **Remotes.** For each one:
    - glue four stacks of 2 magnets into the back;
    - snap the button into the face;
    - wire the board (table below), secure the battery below the board with double-sided tape or foam;
    - glue the spring connector at the inner end, its face flush with the plastic (only the spring tips stick out; its pocket is made to size, no shim), its marked end towards the face (check that it attracts the connector in the bay before gluing);
    - close with 4 M2 × 8 countersunk screws.
13. **Store them.** Slide each remote in from the side, button facing out. The right one goes in upside down, which the symmetric connector allows. To take one out: thumb on the face, finger in the groove of the back, pull.

### Removable façade

All the structure is in the black body: the 1 mm lip in front of the diffuser, the guide frame, the bay. The façade is only a 1.6 mm skin, so no light can leak between the two. 8 magnet pairs spread around the edge hold it flat (roughly 2 kg in all for a 40 g plate); 4 Ø4 pins centre it and carry its weight. Its window is chamfered at 67° on the sides, so a player at the end of the table still sees the last LED column, and the white labels are 5.6 mm tall.

Under the screen, the white inlay draws a charging circuit: a lightning bolt in a ring on the centre line, a track to each slot, and a white edge around the slots, whose inner end is rounded around the docked button. An empty slot still looks finished.

### Case wiring

Everything goes through the **power board**, a 40 × 60 mm perfboard screwed on 4 posts of the back beside the screen. It carries a 5 V rail and a GND rail, the 1000 µF capacitor, the 330 Ω data resistor and the two fuses, so the current for the LEDs and the remotes does not go through the Lolin C3 Mini.

**ESP32-C3 SuperMini on the power board**: it can sit on the perfboard itself, on two 8-pin female headers, instead of the cradle, with two screw terminals for undo and reset and 2-pin sockets (JST XH) for the arcade buttons: two cables per arcade button, one for the switch and one for the LED. Never plug a switch into an LED socket (S5, S6): pressing it would short the 5 V. The hole by hole plan is on the project page (Câblage tab) and in `enclosure/power_board.py`, which also checks the netlist; `fit_check.py` checks that it fits.

**Printed circuit instead of the perfboard** (optional, not manufactured yet): [pcb/](pcb/README.md) has the KiCad board, the Gerber archive to order it and the parts list. Same size, same holes, one socket per cable.

| What | Wires | Connection |
|---|---|---|
| power | USB-C | 5 V 3 A charger plugged in under the case, in the middle (even on the wall). The module sits at the top of a tunnel in the back's bay block, 30 mm above the bottom face, so a straight plug goes all the way in; the tunnel also opens at the back below the kickstand's crossbar (hidden when folded). Its 2 wires (0.5 mm²) go through a notch in the bay ceiling to the power board's rails |
| Lolin C3 Mini | 3 | 5V ← 5 V rail · GND ← GND rail · GPIO 4 → 330 Ω on the power board |
| panel 1 (bottom right, seen from the front) | 3 | DIN ← 330 Ω · 5V, GND ← rails, 0.5 mm² wire. 1000 µF across the rails |
| panels 2, 3, 4 | 3 each | from the previous one: DOUT → DIN, 5V, GND. Each panel starts at its bottom-right LED (seen from the front), rows right to left; otherwise adapt `panel()` and `xy()` in `firmware/scoreboard/src/scoreboard.cpp` |
| left arcade button (seen from the front) | 3 | 4 terminals. Switch: one → GPIO 5, the other → GND rail. LED: + → 5 V rail, − bridged to the switch's GND terminal (short wire at the button). Always on |
| right arcade button | 3 | the same, switch on GPIO 6 |
| undo | 2 | GPIO 7 and GND (also swaps starting server at 0–0; hold 2 s: sound on / beeps only / off) |
| reset | 2 | GPIO 10 and GND (short tap cycles brightness, hold 2 s resets match, hold at boot enters Wi-Fi OTA) |
| buzzer (optional) | 2 | passive piezo between GPIO 3 and GND (safe to omit) |
| voice (optional) | 4 + 2 | DFPlayer Mini: VCC ← 5 V rail, GND ← GND rail, RX ← 1 kΩ ← GPIO 21 (TX), TX → GPIO 20 (RX). On the perfboard: F14, K19, K2, K3 (Câblage tab, options). Speaker glued into the ring over the vents of the back, cone towards them; the module taped in the free column beside the screen, opposite the power board. Card: copy the folders inside `voice/sd` to the card's root ([voice/README.md](voice/README.md)) |
| charging connectors ×2 | 2 each | at the connector, bridge the two middle pins (5 V). Left bay: both outer pins → GND; right bay: only the outer pin away from the façade → GND, the one towards the façade stays free (bay identification). 5 V → its 0.75 A fuse → 5 V rail; GND → GND rail |

The C3 Mini is powered through its 5V pin. **Unplug the charger before flashing it over USB**, or the computer's 5 V and the charger's are tied together.

### Remote wiring (LOLIN32)

| What | Pin | How |
|---|---|---|
| button contact | GPIO 27 | to GND (wakes the board). Not GPIO 12: a strapping pin, held high it can stop the board from booting |
| button LED | GPIO 25 | LED + to battery +. LED − to the NPN collector, emitter to GND. Base ← 1 kΩ ← GPIO 25; 100 kΩ from base to GND |
| plug detection | GPIO 33 | connector 5 V → 680 kΩ → GPIO 33 → 1 MΩ → GND, 100 nF across |
| battery level | GPIO 35 | battery + → 1 MΩ → GPIO 35 → 1 MΩ → GND, 100 nF across |
| charging | USB-C | connector 5 V / 5 V and the outer pin away from the face (GND) → cut USB-C cable (red 5 V, black GND) plugged into the board |
| bay | GPIO 26 | the connector's outer pin on the face side → 1 kΩ → GPIO 26 (internal pull-up). Tied to GND in the left bay, free in the right one: the remote reports its bay, and the scoreboard gives it that side |

A "5 V" LED has its resistor built in and is dimmer at 3.7–4.2 V. Try it on the battery before closing; if it is too pale, replace its resistor with 47 Ω.

Button LED behaviour (`firmware/remote/`):
- docked and charging: the LED breathes;
- docked and full (≥ 4.15 V): steady;
- taken out: on for 5 s (plus a hello message), then the remote sleeps;
- each press: one flash when the scoreboard got it, three quick flashes when it did not, followed by two slow blinks when the battery is below 20 %.

**Which remote is which side**: the one charging in the left bay scores for the left side. Swap them between the bays and the scoreboard swaps their sides (an arrow in the player's colour points to the docked remote's new side, with a beep); it remembers the choice when unplugged. Docking also **pairs** them: no MAC address to type. After flashing, dock each remote once; a remote that has never been docked is ignored.

> **Power**: 256 LEDs at full white can draw ~15 A. The firmware limits them to 1.2 A with `FastLED.setMaxPowerInVoltsAndMilliamps(5, 1200)`: with both remotes charging (~0.6 A each), the C3 Mini and the voice module, the total peaks around the charger's 3 A. The score itself needs at most ~0.8 A; only full-screen animations are dimmed at the outdoor brightness.

> **LED data line**: the C3 Mini sends 3.3 V, the panels nominally expect 3.5 V or more. It usually works. If the screen flickers, add a 74AHCT125 (powered from the 5 V rail) between GPIO 4 and the 330 Ω resistor.

## Version 2 of the case (`enclosure/v2/`)

Same look and same electronics, easier to assemble and repair. Checked by calculation only: **never printed yet**.
- Everything is on the body: power board, speaker, MP3 module. The back is a plain cover without any wire.
- `10_charging_dock`: the two pogo connectors and the USB-C module go on a small separate block, soldered and glued on the table. Their wires lie in open grooves; the dock drops in from the back and one M3 x 10 screw holds it from below.
- `11_panel_frame`: holds the LED panels with four M3 x 10 screws, so the screen can be tested without the back.
- `12_cable_clip` (x7): snaps on the bars of the frame and holds the wires.
- The façade, screen filter, kickstand and remotes are the same as in version 1. The body and the back only fit each other.

`CASE=2 python3 case.py` checks it, `CASE=2 python3 export.py` writes `enclosure/v2/`. Without `CASE=2`, version 1 is unchanged.

## Changing the model

The sizes of the bought parts are assumed: measure yours.
- `enclosure/remote.py`:
  - arcade button: `BTN_HOLE`, `BEZEL`, `BTN_CLIPS`, `BTN_BODY`;
  - pogo connector: `CONN`;
  - board: `BOARD`;
  - battery: `BATT`;
  - magnets: `MAG_D`, `MAG_T` (a stack of two, 1.9 mm), `MAG_GAP` (24 mm between the two rows, one on each metal plate under the table) and `MAG_X` (the stacks near each end, 58 mm apart).
- `enclosure/matrix_enclosure.py`: LED pitch, screen stack, ESP32 board, wall keyholes.
- `enclosure/case.py`: the case itself; façade magnets `FMAG_D`, `FMAG_BODY_T`, `FMAG_PLATE_T`, their positions `FMAG_POS`, the pins `PIN_D`, `PIN_POS`, the plate thickness `FACADE_T`.

```sh
pip install manifold3d trimesh numpy matplotlib
cd enclosure
python3 case.py            # checks every collision and clearance (fit_check.py)
python3 export.py          # regenerates stl/ and 3mf/ (python3 export.py SITE_DIR also writes the web meshes)
```

![Back of the case](enclosure/img/case_back.png) ![Exploded remote](enclosure/img/remote_exploded.png)

## Firmware (`firmware/`)

PlatformIO projects for the scoreboard and the remotes; see [firmware/README.md](firmware/README.md).

## Coming next

- Remote firmware: try it on the real boards (written and logic-tested, not yet run on hardware)
- Sizes recalibrated on the real parts (buttons, connector and its flange, board, battery, magnet spacing)
- Optionally, light the arcade button of the serving player
