# Parts already printed

The body, the back and the kickstand are printed. Copies of those exact files are kept in `printed/`, and `fit_check.py` checks every new version of the other parts against them (façade, screen filter, remotes in the bay). The case stays 225 mm wide so that everything in `stl/` fits.

| Part | Printed file | Compared with the latest `stl/` |
|---|---|---|
| `1_case_body` | `printed/1_case_body.stl` | identical |
| `4_case_back` | `printed/4_case_back.stl` | same shape and same hinge axis; the latest adds a rib on each outer hinge lug, a groove for the hinge pins and the speaker ring |
| `7_kickstand` | `printed/7_kickstand.stl` | same, minus a 0.3 mm rub against the pins; interchangeable |

Still to print: façade, screen filter, remotes. Any part can be reprinted alone from `stl/`.

A short-lived 229 mm version existed from 19 to 21 December: do not use files (façade included) downloaded then from the main folder.

## Fitting the hinge on the printed back

The hinge axis is 0.8 mm above the plate, so a screw with a head does not fit. Use two **headless M3 × 16 screws** (grub screws) and a 1.5 mm hex key.

1. File a groove in the plate, outside each outer lug, in line with its hole: about 3.5 mm wide, 1 mm deep, 18 mm long. The plate is 3 mm thick: stop at 1 mm.
2. Take 0.5 mm off the inner top corner of each leg, beside its knuckle, if it rubs on the screw.
3. Put the kickstand in place, lay the screw in the groove and drive it in with the hex key, until it is flush with the outer lug. The kickstand must swing freely.
4. Run a bead of epoxy between the outside of each outer lug and the plate beside it, on the lower side, clear of the screw and of the kickstand. That lug only holds on 1.2 mm of plastic.

Do not force the kickstand past its stop.

## Speaker

The printed back has no ring: glue the speaker over the vents, cone towards them.

## Charging connectors

Measured: 7.8 mm for a mated pair, so 3.9 mm per half in a 6 mm pocket. Put a printed `9_pogo_shim` behind each of the case's two connectors: it fits the printed body as it is. The remote's front has a pocket of the right size since 25 December and needs no shim (a front printed from an older file does). Its back has not changed since 14 December. Use thin wires (0.25 mm²), bent flat at the pins.

## Screen filter for the real LED panels

The panels measure about 131 x 132 mm once side by side, not 130 x 130, and the LED spacing changes at the joints. The original `3_screen_filter` does not line up with them. For the printed body and back:

1. Print `stl/3b_led_gauge.stl` and lay it on the LEDs, arrow up: every LED of the row and the column must sit in a cell.
2. Print `3mf/3b_screen_filter_real_panels.3mf` (made by `screen_filter_v1.py`, checked against the printed files). The panels rest on it, just behind the body's guide frame.
3. Shorten the four pillars of the back by 2.8 mm, plus the thickness of anything left behind the panels.

LED positions come from a photo scaled with the overall size: not tested on a print yet.
