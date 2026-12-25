#!/usr/bin/env python3
"""
Shared parts of the scoreboard case: the screen stack (16x16 LED matrix of 4 WS2812B 8x8 panels,
light grid, diffuser, window), the ESP32 cradle, screws, wall keyholes and the modelling helpers.
The case itself is in case.py, the remotes in remote.py. All dimensions are in mm.

Assembly frame: x = horizontal (0 at the centre), y = vertical (0 at the bottom of the case),
z = depth (0 = front face, increasing towards the wall).

Usage: python3 export.py [SITE_DIR]   (requires: pip install manifold3d trimesh numpy)
       writes stl/ and, with SITE_DIR, the meshes of the web page.
"""
import math
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, JoinType, OpType

Q = 64  # circle resolution

# ------------------------------------------------------------------ PARAMETERS
# Matrix
N_LED        = 16         # LEDs per side (2 x 8)
LED_PITCH    = 8.125      # LED pitch (65 mm panel / 8). Measure yours!
SCREEN       = N_LED * LED_PITCH          # 130 mm
SCREEN_CLEAR = 1.0        # total clearance around the diffuser/grid/panel stack
PCB_T        = 1.6        # LED panel thickness
GRID_H       = 9.0        # grid height (LED -> diffuser distance)
GRID_WALL    = 0.84       # grid wall thickness (2 passes of a 0.4 nozzle)
GRID_FRAME   = 1.2        # grid outer frame thickness
NOTCH_H      = 1.2        # notch at the foot of the walls for SMD capacitors (0 = none)
DIFF_T       = 0.6        # diffuser thickness (3 layers of 0.2 in white plastic)

# Case
WALL         = 2.4        # side wall thickness
FACE         = 2.4        # front face thickness
CORNER_R     = 6.0        # radius of the vertical edges
TOP_MARGIN   = 12.0       # above the screen
SHELL_D      = 42.0       # shell depth (without the back): the buttons on the top edge stand in it
BACK_T       = 3.0        # back plate thickness
LIP          = 1.5        # overlap of the window over the diffuser (per side)
LIP_T        = 1.0        # thickness of the lip in front of the diffuser (thinner = wider viewing angle)
CHAMFER_ANGLE = 45.0      # window chamfer angle (from the normal); 45° prints without trouble
                          # (1.0 mm / 45°: nothing hidden at 67°, 1.2 mm of the edge LED column at 75°)
CHAMFER_DEPTH = None      # chamfer depth (None = the whole lip)

# Inlaid façade decoration (AMS multicolour print, face down on the bed)
DECO         = "table"    # "table" (façade 2: blue table, white edge and centre line) or None
DECO_T       = 0.6        # inlay thickness (3 layers of 0.2)
DECO_LINE    = 1.0        # width of the white lines

# M3 screws (back -> shell)
SCREW_PILOT  = 2.5        # M3 self-tapping pilot hole (4.0 for an M3 brass insert)
SCREW_CLEAR  = 3.4
BOSS_D       = 8.0

# Wall mounting (keyholes)
KEY_X        = 50.0
KEY_HEAD     = 9.0        # entry diameter (screw head up to ~8 mm)
KEY_SLOT     = 4.5        # slot width (Ø4 screw max)
KEY_TRAVEL   = 10.0

# Pressure pillars (press on the centre of each panel)
PILLAR_D     = 10.0
FOAM         = 2.0        # foam/felt pad stuck on the pillar ends (0 = direct contact)
FOAM_SQUEEZE = 0.5        # how much the foam is squeezed once the back is screwed

# ESP32 board, pins towards the back plate
BOARD        = "c3mini"   # "c3mini" (Lolin C3 Mini) or "devkit38" (ESP32 DevKit 38 pins)
BOARDS = {   # length, width, PCB thickness, distance between the pin rows, pins per row, parts height on top
    "c3mini":   dict(L=34.3, W=25.4, T=1.2, rows=22.86, pins=8, top=3.3),
    "devkit38": dict(L=55.0, W=28.0, T=1.6, rows=25.4, pins=19, top=3.2),
}
ESP_L        = BOARDS[BOARD]["L"]
ESP_W        = BOARDS[BOARD]["W"]
ESP_T        = BOARDS[BOARD]["T"]
ESP_CLEAR    = 0.4
ESP_HEIGHT   = 20.0       # under the board: header 2.5 + Dupont housing 14 + 3 to bend the wires

# ------------------------------------------------------------------ DERIVED
POCKET  = SCREEN + SCREEN_CLEAR                   # pocket for the stack
WINDOW  = POCKET - 2 * LIP
STACK   = DIFF_T + GRID_H + PCB_T                 # stack behind the front face
Z_PANEL_BACK = LIP_T + STACK                      # z of the back of the panels
# ------------------------------------------------------------------ HELPERS
def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl(x, y, z0, z1, d, d2=None):
    return Manifold.cylinder(z1 - z0, d / 2, (d2 if d2 else d) / 2, Q).translate((x, y, z0))


def rrect(w, h, r):
    """rounded rectangle, centred on (0,0)"""
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, quality=Q)


def union(lst):
    return Manifold.batch_boolean(lst, OpType.Add)


# ------------------------------------------------------------------ SCREEN
def window_cut(half, yc, half_y=None):
    """window opening + chamfer on the visible side (z=0 = front face)"""
    half_y = half if half_y is None else half_y
    depth = LIP_T if CHAMFER_DEPTH is None else min(CHAMFER_DEPTH, LIP_T)
    e = depth * math.tan(math.radians(CHAMFER_ANGLE))
    hole = box(-half, half, yc - half_y, yc + half_y, -1, LIP_T + 1)
    ch = Manifold.hull_points(np.array(
        [[sx * (half + e), yc + sy * (half_y + e), -0.01] for sx in (-1, 1) for sy in (-1, 1)] +
        [[sx * half, yc + sy * half_y, depth] for sx in (-1, 1) for sy in (-1, 1)]))
    return hole + ch


# ------------------------------------------------------------------ GRID
def grid(n=None):
    n = N_LED if n is None else n
    e = n * LED_PITCH
    g = box(-e / 2, e / 2, -e / 2, e / 2, 0, GRID_H) - box(-e / 2 + GRID_FRAME, e / 2 - GRID_FRAME,
                                                          -e / 2 + GRID_FRAME, e / 2 - GRID_FRAME, -1, GRID_H + 1)
    walls = []
    for i in range(1, n):
        p = -e / 2 + i * LED_PITCH
        walls.append(box(p - GRID_WALL / 2, p + GRID_WALL / 2, -e / 2, e / 2, 0, GRID_H))
        walls.append(box(-e / 2, e / 2, p - GRID_WALL / 2, p + GRID_WALL / 2, 0, GRID_H))
    g = union([g] + walls)
    if NOTCH_H > 0:
        # notches on the LED side (top when printing), leaving a post at each crossing
        cuts = []
        post = 1.8
        for i in range(n):
            a = -e / 2 + i * LED_PITCH + (post / 2 if i else GRID_FRAME)
            b = -e / 2 + (i + 1) * LED_PITCH - (post / 2 if i < n - 1 else GRID_FRAME)
            cuts.append(box(a, b, -e / 2 + GRID_FRAME, e / 2 - GRID_FRAME, GRID_H - NOTCH_H, GRID_H + 1))
            cuts.append(box(-e / 2 + GRID_FRAME, e / 2 - GRID_FRAME, a, b, GRID_H - NOTCH_H, GRID_H + 1))
        g = g - union(cuts)
    return g


def diffuser(s=None):
    s = POCKET - 0.4 if s is None else s
    return box(-s / 2, s / 2, -s / 2, s / 2, 0, DIFF_T)


# ------------------------------------------------------------------ BACK PLATE PARTS
def esp32_cradle(zi, y_usb):
    """4 posts on the back plate (inner face zi), USB edge of the board at y_usb:
    grooves at the top (antenna side), snap hooks at the bottom (USB side)."""
    hw = ESP_W / 2 + ESP_CLEAR / 2
    yb = y_usb
    yt = y_usb + ESP_L + ESP_CLEAR
    zc = zi - ESP_HEIGHT          # back face of the board
    ep = ESP_T + 0.3
    out = []
    for sx in (-1, 1):
        # top posts with groove
        p = box(sx * (hw - 3), sx * (hw + 2), yt - 2.5, yt + 2.5, zc - ep - 1.6, zi)
        p = p - box(sx * (hw - 3.1), sx * hw, yt - 2.6, yt, zc - ep, zc)
        out.append(p)
        # bottom support + side stop
        out.append(box(sx * (hw - 3), sx * hw, yb, yb + 2.5, zc, zi))
        out.append(box(sx * hw, sx * (hw + 2), yb, yb + 6, zc - ep, zi))
        # flexible hook on the USB side
        arm = box(sx * (hw - 3), sx * (hw - 0.5), yb - 2.2, yb - 0.2, zc - ep - 1.2, zi)
        tip = Manifold.hull_points(np.array([
            [sx * (hw - 3), yb - 0.2, zc - ep],
            [sx * (hw - 0.5), yb - 0.2, zc - ep],
            [sx * (hw - 3), yb + 0.9, zc - ep],
            [sx * (hw - 0.5), yb + 0.9, zc - ep],
            [sx * (hw - 3), yb - 0.2, zc - ep - 1.2],
            [sx * (hw - 0.5), yb - 0.2, zc - ep - 1.2],
        ]))
        out += [arm, tip]
    return out


# ESP32-C3 SuperMini (smaller than the Lolin C3 Mini) in the same cradle: nominal sizes, 2 rows of 8 pins
SM_L, SM_W, SM_T, SM_TOP = 22.5, 18.0, 1.6, 3.3     # PCB (1.0 to 1.6 thick), parts height on top
SM_ROWS, SM_PINS = 15.24, 8
SM_PLATE = 1.2             # goes in the cradle's grooves like a Lolin C3 Mini
SM_Y = 1.5                 # USB edge of the board from the plate's edge
SM_PLAY = 0.2


def supermini_adapter():
    """plate the size of a Lolin C3 Mini: x centred, y = 0 at the USB edge, z = 0 on the wall side, board
    on top (z = SM_PLATE), headers and Dupont housings through the slots. Printed as drawn."""
    t, y0, y1 = SM_PLATE, SM_Y, SM_Y + SM_L
    p = box(-ESP_W / 2, ESP_W / 2, 0, ESP_L, 0, t)
    yc = (y0 + y1) / 2
    for sx in (-1, 1):
        xr = sx * SM_ROWS / 2
        p = p - box(xr - 1.55, xr + 1.55, yc - SM_PINS * 1.27 - 0.6, yc + SM_PINS * 1.27 + 0.6, -1, t + 1)
    p = p - box(-6.8, 6.8, -1, y0 + 6.8, -1, t + 1)                # USB plug overmould, solder tabs of the socket
    yw = y1 + SM_PLAY
    for sx in (-1, 1):
        # stop on the USB side
        p = p + box(sx * 7.0, sx * 9.6, 0.2, y0 - SM_PLAY, 0, t + 1.0)
        # side stops
        p = p + box(sx * (SM_W / 2 + SM_PLAY), sx * (SM_W / 2 + SM_PLAY + 1.4), y0 + 5, y1 + 2, 0, t + 1.4)
        # antenna side: wall and lip over the corners of the board (45 deg underneath, no support)
        zl = t + SM_T + 0.1
        prof = [(yw, 0), (yw + 2, 0), (yw + 2, zl + 1.7), (yw - 0.9, zl + 1.7), (yw - 0.9, zl + 0.9), (yw, zl)]
        a, b = sorted((sx * 6.3, sx * (SM_W / 2 + SM_PLAY + 1.4)))
        p = p + Manifold.extrude(CrossSection([[(y, z) for y, z in prof]]), b - a).rotate((90, 0, 90)).translate((a, 0, 0))
    return p


# ------------------------------------------------------------------ EXPORT
def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


def lay_flat(m, flip=False):
    """lay the part flat on the bed (min z = 0), centred in x/y"""
    if flip:
        m = m.rotate((0, 180, 0))
    (x0, y0, z0, x1, y1, z1) = m.bounding_box()
    return m.translate((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0))
