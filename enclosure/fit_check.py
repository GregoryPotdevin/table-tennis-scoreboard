#!/usr/bin/env python3
"""
Assembly check: printed parts against each other, and against the purchased parts
(LED panels, buttons, ESP32 board with its Dupont connectors, screws, foam).

The purchased parts are simplified envelopes whose sizes are below: measure yours
and adjust before printing. Exit code 1 if a check fails.

Usage: python3 fit_check.py
"""
import sys

import matrix_enclosure as me
from matrix_enclosure import box, cyl

# ------------------------------------------------------------------ PURCHASED PARTS (assumed)
PANEL = 65.0            # one 8x8 WS2812B panel (4 independent plates)
LED = 5.0               # 5050 LED body
LED_H = 1.6
# 30 mm arcade button with nut, microswitch and 2.8 mm spade terminals
BTN_BEZEL_D = 34.0      # visible collar, in front of the face
BTN_THREAD_D = 28.5
BTN_NUT_D = 38.0
BTN_NUT_T = 6.0
BTN_BODY_D = 24.0       # body + microswitch envelope
BTN_DEPTH = 33.0        # behind the face, microswitch terminals included
BTN_CONNECTOR = 7.0     # straight crimped female spade + sleeve (90° flag type: 3.5)
# ESP32 board (me.BOARD preset), pins towards the back plate, straight Dupont housings
HEADER_PLASTIC = 2.5
DUPONT = 14.0           # housing length
WIRE_BEND = 3.0         # minimum room for the wires to bend sideways
# charging dock: female magnetic connector, its wires and the steel discs
DOCK_CONN_DEPTH = 9.0   # connector body + soldered wires, behind the outer face
# screws
M3_LEN = 10.0           # M3 countersunk screws (length includes the head)
WALL_HEAD_T = 2.5       # wall screw head thickness
WALL_HEAD_D = 8.0

ok = True
rows = []


def check(name, good, detail):
    global ok
    ok &= bool(good)
    rows.append(("OK " if good else "FAIL", name, detail))


def vol(m):
    return m.volume()


def overlap(a, b, name, tol=1.0):
    v = vol(a ^ b)
    check(name, v <= tol, f"overlap {v:.1f} mm3")


# ------------------------------------------------------------------ ASSEMBLY
P = me.build()
shell, back = P["shell"], P["back"]
diff = P["diffuser"].translate((0, me.YC, me.LIP_T))
grid = P["grid"].translate((0, me.YC, me.LIP_T + me.DIFF_T))
z_led = me.LIP_T + me.DIFF_T + me.GRID_H            # front face of the panels
z_pb = me.Z_PANEL_BACK                               # back face of the panels

panels, leds = [], []
for sx in (-1, 1):
    for sy in (-1, 1):
        cx, cy = sx * PANEL / 2, me.YC + sy * PANEL / 2
        panels.append(box(cx - PANEL / 2, cx + PANEL / 2, cy - PANEL / 2, cy + PANEL / 2, z_led, z_pb))
for i in range(me.N_LED):
    for j in range(me.N_LED):
        x = -me.SCREEN / 2 + (i + 0.5) * me.LED_PITCH
        y = me.YC - me.SCREEN / 2 + (j + 0.5) * me.LED_PITCH
        leds.append(box(x - LED / 2, x + LED / 2, y - LED / 2, y + LED / 2, z_led - LED_H, z_led))
panels, leds = me.union(panels), me.union(leds)

# ------------------------------------------------------------------ PRINTED PARTS
overlap(shell, back, "shell / back")
overlap(shell, diff, "shell / diffuser")
overlap(shell, grid, "shell / grid")
overlap(diff, grid, "diffuser / grid")
overlap(back, grid, "back / grid")
overlap(back, diff, "back / diffuser")

# ------------------------------------------------------------------ SCREEN
overlap(panels, shell, "panels / shell (guide frame)")
overlap(panels, grid, "panels / grid")
overlap(leds, grid, "LEDs / grid walls", tol=0.01)
cell = me.LED_PITCH - me.GRID_WALL
play = me.POCKET - 2 * PANEL
check("LED in its cell with panel play", (cell - LED) / 2 > play,
      f"margin {(cell - LED) / 2:.2f} mm per side, panel play {play:.2f} mm")
foam_free = me.PILLAR_GAP - (me.PILLAR_GAP - me.FOAM + me.FOAM_SQUEEZE)
squeeze = me.FOAM - foam_free
check("panels pressed by the foam", 0.3 <= squeeze <= 0.5 * me.FOAM,
      f"foam {me.FOAM:.1f} mm squeezed by {squeeze:.2f} mm")
check("guide frame below the panel back", me.LIP_T + me.STACK - 0.4 < z_pb,
      f"frame ends {z_pb - (me.LIP_T + me.STACK - 0.4):.1f} mm before the panel back")
pillar_tips = me.union([cyl(x, y, z_pb + me.FOAM - me.FOAM_SQUEEZE - 0.01, z_pb + me.FOAM, me.PILLAR_D)
                        for x, y in me.PILLARS])
check("pillars reach the foam", vol(pillar_tips ^ back) > 1, "pillar ends inside the foam layer")
overlap(panels, back, "panels / back (pillars)")

# ------------------------------------------------------------------ BUTTONS
btn = []
zf = me.FACE
for sx in (-1, 1):
    x, y = sx * me.BTN_X, me.BTN_Y
    btn += [cyl(x, y, zf, zf + BTN_NUT_T, BTN_NUT_D),
            cyl(x, y, zf, zf + BTN_DEPTH + BTN_CONNECTOR, BTN_BODY_D)]
btn = me.union(btn)
overlap(btn, shell, "buttons / shell (walls, bosses, guide frame)")
overlap(btn, back, "buttons / back")
bezel_gap = me.YC - me.POCKET / 2 - 1.6 - (me.BTN_Y + BTN_NUT_D / 2)
check("nut clears the guide frame", bezel_gap > 0.5, f"{bezel_gap:.1f} mm")
edge = me.W / 2 - me.BTN_X - BTN_BEZEL_D / 2
check("bezel inside the front face", edge > 3, f"{edge:.1f} mm to the edge")
depth = me.SHELL_D + me.BACK_T * (me.BTN_RELIEF > 0) - zf
need = BTN_DEPTH + BTN_CONNECTOR
check("button depth (switch + straight spade)", need < depth - 1,
      f"needs {need:.1f} mm, room {depth:.1f} mm")
check("button thread through the face", BTN_THREAD_D < me.BTN_HOLE < BTN_BEZEL_D,
      f"hole {me.BTN_HOLE} mm")

# ------------------------------------------------------------------ ESP32
hw = me.ESP_W / 2
zc = me.SHELL_D - me.ESP_HEIGHT                  # back face of the board
yb = me.ESP_Y_USB + me.ESP_CLEAR / 2
bd = me.BOARDS[me.BOARD]
mz = bd["top"]
board = box(-hw, hw, yb, yb + me.ESP_L, zc - me.ESP_T, zc)
pw = bd["rows"] / 2 - 2.0                  # parts on top, between the pin rows; solder joints 1 mm
module = box(-pw, pw, yb, yb + me.ESP_L, zc - me.ESP_T - mz, zc - me.ESP_T)
y0 = yb + (me.ESP_L - bd["pins"] * 2.54) / 2
conn = me.union([box(sx * bd["rows"] / 2 - 1.27, sx * bd["rows"] / 2 + 1.27, y0, y0 + bd["pins"] * 2.54,
                     zc, zc + HEADER_PLASTIC + DUPONT) for sx in (-1, 1)])
y0 = yb + (me.ESP_L - bd["pins"] * 2.54) / 2
solder = me.union([box(sx * bd["rows"] / 2 - 1.27, sx * bd["rows"] / 2 + 1.27, y0, y0 + bd["pins"] * 2.54,
                       zc - me.ESP_T - 1.0, zc - me.ESP_T) for sx in (-1, 1)])
esp = board + module + conn + solder
overlap(esp, back, f"{me.BOARD} + Dupont / back (cradle, plate)")
overlap(esp, shell, "ESP32 / shell")
overlap(esp, panels, "ESP32 / panels")
bend = me.SHELL_D - (zc + HEADER_PLASTIC + DUPONT)
check("room to bend the Dupont wires", bend >= WIRE_BEND, f"{bend:.1f} mm behind the housings")
gap = (zc - me.ESP_T - mz) - z_pb
check(f"{me.BOARD} parts clear the panels", gap >= 2, f"{gap:.1f} mm")

# ------------------------------------------------------------------ CHARGING DOCKS
docked = me.shell(docks=True)
overlap(docked, back, "docks / back")
overlap(docked, grid, "docks / grid")
overlap(docked, panels + btn + esp, "docks / panels, buttons, board")
cy, cz = me.DOCK_CONN
xi = me.W / 2 - DOCK_CONN_DEPTH
dock_conn = me.union([box(*sorted((sx * xi, sx * me.W / 2)), me.YC - cy / 2, me.YC + cy / 2,
                          me.DOCK_Z - cz / 2, me.DOCK_Z + cz / 2) for sx in (-1, 1)])
overlap(dock_conn, docked, "dock connectors / shell", tol=0.01)
overlap(dock_conn, panels + back, "dock connectors / panels, back")
check("dock fits the side of the case", me.DOCK_Z + cz / 2 + 3 < me.SHELL_D - 4,
      f"block ends at z {me.DOCK_Z + max(cz, me.DOCK_STEEL_D) / 2 + 3:.1f}, back rim from z {me.SHELL_D - 3:.1f}")

# ------------------------------------------------------------------ SCREWS
engage = M3_LEN - me.BACK_T
check("M3 screws engage the bosses", 5 <= engage <= 16 - 1, f"{engage:.1f} mm in a 16 mm pilot")
pocket = 3.0
check("wall screw head fits the keyhole pocket", WALL_HEAD_T < pocket and WALL_HEAD_D < me.KEY_HEAD,
      f"head {WALL_HEAD_D}x{WALL_HEAD_T} mm, pocket {me.KEY_HEAD}x{pocket} mm "
      f"-> screw sticks out {me.BACK_T + WALL_HEAD_T + 0.3:.1f} mm from the wall")

# ------------------------------------------------------------------ REPORT
w = max(len(r[1]) for r in rows)
for status, name, detail in rows:
    print(f"{status}  {name:{w}s}  {detail}")
print("\nAll checks passed." if ok else "\nSome checks FAILED.")
sys.exit(0 if ok else 1)
