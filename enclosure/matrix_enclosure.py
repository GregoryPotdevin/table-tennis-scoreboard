#!/usr/bin/env python3
"""
Wall enclosure for a 16x16 LED matrix (4 x WS2812B 8x8 panels) + 2 arcade buttons + ESP32 board
(Lolin C3 Mini by default), with optional charging docks for the remotes on the sides.
Generates one STL per part. All dimensions are in mm and can be changed below.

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
SIDE_MARGIN  = 12.0       # margin between the screen and the outer edge
TOP_MARGIN   = 12.0
BTN_ZONE     = 58.0       # height of the button area below the screen
SHELL_D      = 42.0       # shell depth (without the back)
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

# Arcade buttons
BTN_HOLE     = 30.0       # 30 mm for 30 mm buttons (24 for 24 mm buttons)
BTN_X        = 50.0       # half the centre distance
BTN_Y        = BTN_ZONE / 2

BTN_RELIEF   = 26.0       # hole in the back behind each button: +3 mm for the switch terminals (0 = none)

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
ESP_Y_USB    = 48.0       # position (y) of the USB-side edge

# Charging docks for the remotes (one per side wall): a magnetic pogo connector (3 pins wired
# GND / 5 V / GND, so it works both ways round),
# flush with the outside, and two steel discs that the magnets of the remote stick to.
CHARGE_DOCKS = False      # export.py writes both versions; this is the default of shell()
DOCK_CONN    = (4.0, 15.0) # connector face y x z: Adafruit 5360 (3 pins, 2.54 mm) ~15 x 4 x 5.5, measure yours
DOCK_Z       = 22.5        # centre of the dock in depth (middle of the 45 mm side)
DOCK_STEEL_D = 12.0        # steel discs/washers glued in from the inside
DOCK_STEEL_T = 1.5
DOCK_STEEL_DY = 22.0       # distance of the discs from the connector (above and below)
DOCK_SKIN    = 0.8         # plastic left in front of the discs
DOCK_BOSS    = 4.0         # thickness of the inner block holding them

# Cable notch
CABLE_W      = 14.0
CABLE_H      = 14.0

# ------------------------------------------------------------------ DERIVED
POCKET  = SCREEN + SCREEN_CLEAR                   # pocket for the stack
W       = POCKET + 2 * SIDE_MARGIN
H       = BTN_ZONE + POCKET + TOP_MARGIN
YC      = BTN_ZONE + POCKET / 2                   # screen centre
WINDOW  = POCKET - 2 * LIP
STACK   = DIFF_T + GRID_H + PCB_T                 # stack behind the front face
Z_PANEL_BACK = LIP_T + STACK                      # z of the back of the panels
PILLAR_GAP = SHELL_D - Z_PANEL_BACK               # from the back (inner face) to the panels
BOSS_POS = [(sx * (W / 2 - WALL - BOSS_D / 2 + 0.5), y)
            for sx in (-1, 1)
            for y in (WALL + BOSS_D / 2 - 0.5, H - WALL - BOSS_D / 2 + 0.5)]
PILLARS = [(sx * SCREEN / 4, YC + sy * SCREEN / 4) for sx in (-1, 1) for sy in (-1, 1)]


# ------------------------------------------------------------------ HELPERS
def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl(x, y, z0, z1, d, d2=None):
    return Manifold.cylinder(z1 - z0, d / 2, (d2 if d2 else d) / 2, Q).translate((x, y, z0))


def rrect(w, h, r):
    """rounded rectangle, centred on (0,0)"""
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, quality=Q)


def outline(z0, z1, inset=0.0):
    r = max(CORNER_R - inset, 0.5)
    return rrect(W - 2 * inset, H - 2 * inset, r).extrude(z1 - z0).translate((0, H / 2, z0))


def union(lst):
    return Manifold.batch_boolean(lst, OpType.Add)


# ------------------------------------------------------------------ FRONT SHELL
def shell(docks=None):
    docks = CHARGE_DOCKS if docks is None else docks
    c = outline(0, SHELL_D) - outline(FACE, SHELL_D + 1, WALL)
    # guide frame for the stack
    guide = box(-POCKET / 2 - 1.6, POCKET / 2 + 1.6, YC - POCKET / 2 - 1.6, YC + POCKET / 2 + 1.6,
                FACE, LIP_T + STACK - 0.4) - box(-POCKET / 2, POCKET / 2, YC - POCKET / 2, YC + POCKET / 2, 0, 99)
    c = c + guide
    # screw bosses
    for x, y in BOSS_POS:
        c = c + cyl(x, y, FACE, SHELL_D, BOSS_D)
        c = c - cyl(x, y, SHELL_D - 16, SHELL_D + 1, SCREW_PILOT)
    # diffuser pocket: the lip in front of it is only LIP_T thick
    c = c - box(-POCKET / 2, POCKET / 2, YC - POCKET / 2, YC + POCKET / 2, LIP_T, FACE + 0.01)
    c = c - window_cut(WINDOW / 2, YC)
    # button holes
    for sx in (-1, 1):
        c = c - cyl(sx * BTN_X, BTN_Y, -1, FACE + 1, BTN_HOLE)
    # cable notch (in the bottom wall, wall side)
    c = c - box(-CABLE_W / 2, CABLE_W / 2, -1, WALL + 1, SHELL_D - CABLE_H, SHELL_D + 1)
    if docks:
        c = charge_docks(c)
    return c


def charge_docks(c):
    """inner blocks on both side walls: connector hole + steel disc pockets (printed face down: no overhang)"""
    cy, cz = DOCK_CONN
    yc = YC
    for sx in (-1, 1):
        xi = W / 2 - WALL                                  # inner face of the side wall
        span = DOCK_STEEL_DY + DOCK_STEEL_D / 2 + 3
        blk = box(xi - DOCK_BOSS, xi + 0.1, yc - span, yc + span, FACE - 0.1, DOCK_Z + max(cz, DOCK_STEEL_D) / 2 + 3)
        c = c + (blk.mirror((1, 0, 0)) if sx < 0 else blk)
        x0, x1 = sorted((sx * (W / 2 + 1), sx * (xi - DOCK_BOSS - 1)))
        c = c - box(x0, x1, yc - cy / 2 - 0.1, yc + cy / 2 + 0.1, DOCK_Z - cz / 2 - 0.1, DOCK_Z + cz / 2 + 0.1)
        for dy in (-DOCK_STEEL_DY, DOCK_STEEL_DY):
            r = DOCK_STEEL_D / 2 + 0.15
            disc = Manifold.cylinder(WALL + DOCK_BOSS + 0.5 - DOCK_SKIN, r, r, Q)
            disc = disc.rotate((0, 90, 0)).translate((W / 2 - WALL - DOCK_BOSS - 0.5, yc + dy, DOCK_Z))
            c = c - (disc.mirror((1, 0, 0)) if sx < 0 else disc)
    return c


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


def deco_white():
    """white lines of the 'table' decoration (2D profile in façade coordinates)"""
    t = DECO_LINE
    def rect_ring(w, h, r, th):
        return rrect(w, h, r) - rrect(w - 2 * th, h - 2 * th, max(r - th, 0.3))
    edge = rect_ring(W - 3.0, H - 3.0, CORNER_R - 1.5, 2.0).translate((0, H / 2))
    frame_m = 10.5                                   # axis of the frame around the screen, from the edge
    half = W / 2 - frame_m
    frame = rect_ring(2 * half + t, 2 * half + t, 0.5, t).translate((0, YC))
    line = CrossSection.square((t, YC - half - 3.5 + 0.2)).translate((-t / 2, 3.5 - 0.1))
    return edge + frame + line


def facade_colours(c):
    """splits the shell into: black body, background inlay (blue), line inlay (white)"""
    layer = c ^ box(-W, W, -1, H + 1, -1, DECO_T)
    white = layer ^ deco_white().extrude(DECO_T + 2).translate((0, 0, -1))
    background = layer - white
    return c - layer, background, white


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


# ------------------------------------------------------------------ BACK
def back():
    """Modelled in the assembly frame (z from SHELL_D to SHELL_D+BACK_T, features towards -z)."""
    z0 = SHELL_D
    zi = SHELL_D            # inner face
    d = outline(z0, z0 + BACK_T)
    feats = []
    # centring rim that fits inside the shell
    rim = outline(zi - 3, zi, WALL + 0.3) - outline(zi - 4, zi + 1, WALL + 1.5)
    for x, y in BOSS_POS:
        rim = rim - cyl(x, y, zi - 5, zi + 1, BOSS_D + 3)
    rim = rim - box(-CABLE_W / 2 - 1, CABLE_W / 2 + 1, -1, 10, zi - 5, zi + 1)
    feats.append(rim)
    # pressure pillars
    L = PILLAR_GAP - FOAM + FOAM_SQUEEZE
    for x, y in PILLARS:
        feats.append(cyl(x, y, zi - L, zi, PILLAR_D) - cyl(x, y, zi - L - 1, zi - 1, PILLAR_D - 4))
    # keyhole bosses
    yk = H - 40.0
    for sx in (-1, 1):
        feats.append(box(sx * KEY_X - 8, sx * KEY_X + 8, yk - 8, yk + KEY_TRAVEL + 10, zi - 4, zi))
    # ESP32 cradle
    feats += esp32_cradle(zi)
    # cable tie anchor
    feats.append(box(-4, 4, 12, 17, zi - 5, zi) - box(-5, 5, 13, 16, zi - 2.2, zi + 0.01))
    d = union([d] + feats)

    # countersunk screw holes (head towards the wall)
    for x, y in BOSS_POS:
        d = d - cyl(x, y, z0 - 1, z0 + BACK_T + 1, SCREW_CLEAR)
        d = d - cyl(x, y, z0 + BACK_T - 1.8, z0 + BACK_T + 0.01, SCREW_CLEAR, 6.6)
    # keyholes
    for sx in (-1, 1):
        x = sx * KEY_X
        d = d - cyl(x, yk, zi - 5, z0 + BACK_T + 1, KEY_HEAD)
        d = d - box(x - KEY_SLOT / 2, x + KEY_SLOT / 2, yk, yk + KEY_TRAVEL, zi - 5, z0 + BACK_T + 1)
        d = d - cyl(x, yk + KEY_TRAVEL, zi - 5, z0 + BACK_T + 1, KEY_SLOT)
        # pocket for the screw head (inner side)
        d = d - box(x - KEY_HEAD / 2 - 0.3, x + KEY_HEAD / 2 + 0.3, yk, yk + KEY_TRAVEL, zi - 3, z0 + 0.01)
        d = d - cyl(x, yk + KEY_TRAVEL, zi - 3, z0 + 0.01, KEY_HEAD + 0.6)
    # vents
    for i in range(9):
        x = -24 + i * 6
        d = d - box(x - 1.5, x + 1.5, H - 38, H - 16, zi - 1, z0 + BACK_T + 1)
    for sx in (-1, 1):
        for i in range(5):
            x = sx * (26 + i * 6)
            if BTN_RELIEF and abs(x) + 1.5 > BTN_X - BTN_RELIEF / 2 - 2:
                continue                       # replaced by the button relief
            d = d - box(x - 1.5, x + 1.5, 22, 42, zi - 1, z0 + BACK_T + 1)
        if BTN_RELIEF:
            d = d - cyl(sx * BTN_X, BTN_Y, zi - 1, z0 + BACK_T + 1, BTN_RELIEF)
    return d


def esp32_cradle(zi):
    """4 posts: grooves at the top (antenna side), snap hooks at the bottom (USB side)."""
    hw = ESP_W / 2 + ESP_CLEAR / 2
    yb = ESP_Y_USB
    yt = ESP_Y_USB + ESP_L + ESP_CLEAR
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


PARTS = {}


def build():
    PARTS["shell"] = shell()
    PARTS["grid"] = grid()
    PARTS["diffuser"] = diffuser()
    PARTS["back"] = back()
    return PARTS


if __name__ == "__main__":
    import export
    export.main()
