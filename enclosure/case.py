#!/usr/bin/env python3
"""
The scoreboard case: a 16x16 LED screen, two 30 mm arcade buttons and two small buttons
(undo, reset) on the top edge, and a bay under the screen where the two remotes slide in
from the sides and charge on magnetic connectors.

Same frame as matrix_enclosure.py: x horizontal (+x is on the LEFT seen from the front),
y up from the bottom, z depth (0 = front face). The remotes are in remote.py.

Printed parts: the body of the shell (face down, one colour), a removable façade plate in front of
it (face down; blue + white lines on an AMS), held by magnet pairs and centred by pins, and the back
plate (wall side down). The grid and the diffuser come from matrix_enclosure.py (one two-colour
object on an AMS). export.py writes the STL files, fit_check.py checks the assembly.
"""

import os

import numpy as np

import matrix_enclosure as me
import remote as rm
from matrix_enclosure import box, cyl, rrect, union, CrossSection, Manifold, Q

# ------------------------------------------------------------------ PARAMETERS
# CASE=2 in the environment: version 2, with every electronic part on the body and a back without any wire.
# Only the body and the back differ, plus two new parts: the charging
# dock (a piece of the body in version 1) and the frame holding the LED panels (the pillars of the back in version 1). Version 1 (default) is the one already printed: it must not change.
V2 = os.environ.get("CASE") == "2"
# bay for the remotes (see remote.py for their size)
CLR = 0.5               # clearance around a remote in the bay
# The 225 mm width is frozen: a body, a back and a kickstand are already printed (see PRINTED.md), and
# fit_check.py checks every new part against them.
CENTRE = 18.0           # central block holding the two charging connectors, back to back
END_RECESS = 0.0        # the remotes' outer ends, this far inside the sides
CONN = rm.CONN          # connector face y x z: flat side of the 4-pin magnetic pogo pair, flange included
CONN_DEPTH = 6.0
DISCS = False           # steel discs for the remotes' magnets: not needed (the connector magnets hold
DISC_D, DISC_T = 12.0, 1.5   # the remote) and they add friction when pulling it out
FINGER = (14.0, 20.0, 7.0)   # finger groove behind the outer end of each remote: length, height, depth
# buttons on the top edge
# 30 mm illuminated arcade buttons, snap-in, the same as in the remotes (sizes in remote.py: measure yours)
ARC_HOLE, ARC_NUT, ARC_DEPTH = rm.BTN_HOLE, rm.BTN_CLIPS[0], rm.BTN_BODY[1] + 6   # hole, clips, depth + LED wires
MINI_HOLE, MINI_NUT, MINI_DEPTH = 12.0, 16.0, 31.0  # 12 mm momentary push buttons (pre-wired: 28 mm under the head + bend)
MINI_X = 30.0           # mini buttons this far from the centre, above the screen
MINI_Z = 21.0           # their depth (behind the panels)
LABELS = {1: "undo", -1: "reset"}   # side (+x = left seen from the front) -> label in the white inlay
LABEL_SIZE = 6.0        # font size (bold), ~4.5 mm tall
# removable façade plate in front of the body (z from -FACADE_T to 0)
FACADE_T = 1.6          # 0.6 mm inlay (blue + white lines) + 1 mm blue
FACADE_CHAMFER = (67.0, 45.0)   # window chamfer: wide on the sides (players), 45° top and bottom
FMAG_D = 8.0            # magnet pairs: one flush with the body front, one flush with the plate back
FMAG_BODY_T = 0.95      # body: one Ø8 x 1 magnet (0.95 mm measured) (in a 2.4 mm face: a 1.35 mm ledge holds it)
FMAG_PLATE_T = 0.95     # plate: one Ø8 x 1 magnet (0.95 mm measured) (leaves FACADE_T - FMAG_PLATE_T - 0.1 of skin in front)
FMAG_CLEAR = 0.2        # on the diameter
FMAG_RECESS = 0.1       # glue the magnets this far below the surface, so the plate sits flat
PIN_D, PIN_L = 4.0, 1.4 # centring pins on the back of the plate (they carry its weight)
# USB-C input: a small 2-pin power module (5.1 kOhm on CC) glued at the top of a tunnel in the back
# plate's bay block, in the middle, socket facing down. The tunnel is open under the case and, below the
# kickstand's crossbar, at the back (it extends the kickstand's pull notch): a straight plug goes in
# entirely. On the wall the cable leaves downwards; on a table (kickstand out) it leaves backwards
# through the rear opening, to a power bank lying between the case and the crossbar.
# Two wires go up through a notch in the bay ceiling to the power board. Measure yours: sizes vary.
USB_PCB = (12.0, 12.0, 1.6)      # module board: width (x), length (y), thickness
USB_REC = (8.94, 3.26)           # USB-C receptacle (standard), mounted on the board's back face
USB_OVER = 1.0                   # receptacle sticks out past the board's edge
USB_MOUTH = 30.0                 # height of the socket's mouth above the bottom face
PLUG = (12.4, 6.6, 22.0)         # straight plug overmold: width, thickness, length with strain relief
USB_CLR = 0.25
USB_REAR_W = 20.0                # rear opening width (= the kickstand's pull notch)
# power board: a 40 x 60 perfboard on 4 posts of the back, beside the screen on the USB side. It takes the
# 5 V in (USB-C power module, 5.1 kOhm on CC) and spreads it: panels, Lolin C3 Mini (5V pin), fuses to the
# charging connectors. It also carries the 1000 uF capacitor and the 330 Ohm data resistor.
PB = (40.0, 60.0, 1.6)  # width, height, thickness
PB_POST = 5.0           # posts: room for the solder joints under the board
PB_PARTS = 16.0         # tallest part on top (1000 uF 10 V: Ø10 x 13)
PB_HOLE = 3.2           # corner holes, centre 2.5 mm from the edges, drilled out to 3.2 mm (M3 x 8 screws)
PB_SCREW = 8.0          # M3 x 8 pan head, self-tapping into the posts
PB_PILOT = 2.5          # its pilot, down into the back plate (1.2 mm of plate left)
SPK_D = 40.0            # optional speaker (spoken score), facing the vents: Ø40 x 6 mm fits, a smaller one is glued in the middle
SPK_Y_FROM_TOP = 27.0   # its centre, below the top edge (the vents' middle)
VENTS = 9               # slots in the back plate, above the board
# fold-out kickstand: U-frame flush in the back plate (wall mounting unchanged), hinged on two headless
# M3 x 16 screws from the outside in, hard stop at 56 deg (screen leans back 30 deg on a table), held shut by 2 magnet pairs
KICK_X = (42.0, 55.0)   # inner and outer |x| of the two legs (clear of the pillars at +/-32.5 and PB at 69.1)
KICK_Y = (4.0, 138.0)   # bottom edge and hinge axis y (134 mm long; the keyhole bosses start at 146.6)
KICK_BAR = 13.0         # height of the bottom crossbar
KICK_CLR = 0.4          # clearance in the back-plate pocket
KICK_KNUCKLE = (45.0, 50.0)   # |x| of each hinge knuckle (straddled by lugs on the back plate)
KICK_PIVOT_Z = 41.2     # hinge axis z, 0.8 mm from the plate's inner face (frozen: same as the printed parts)
HINGE_PIN_D = 3.4       # groove in the plate for the headless M3 x 16 hinge pins and their 1.5 mm hex key
HINGE_GUSSET = (62.0, 9.0, 6.7)   # rib from each outer lug to the plate beside the leg's recess: outer |x|, width, height
KICK_TOP_GAP = 1.0      # top-of-leg reveal below KICK_Y[1]
KICK_OPEN = 56.0        # open stop angle (degrees): the screen leans back 30 deg on a table
# the stop: the back plate above each leg is cut along the leg's outer face at KICK_OPEN, so the leg
# comes to rest flat against it (a face, not an edge)
KICK_MAG_X = 20.0       # two Ø8 x 0.95 magnet pairs in the bottom crossbar (clear of the central USB groove)

WALL, FACE, BACK_T, D = me.WALL, me.FACE, me.BACK_T, me.SHELL_D
POCKET, TOP = me.POCKET, me.TOP_MARGIN
GUIDE = 1.6             # guide frame around the panels
REM_L, REM_H, REM_T = rm.L, rm.H, rm.T
BAY_H = REM_H + 2 * CLR
CEIL = WALL + BAY_H                         # bottom of the bay ceiling
CEIL_TOP = CEIL + WALL
# width: room for the arcade nut beside the screen, and for two remotes end to end
W = round(max(2 * (POCKET / 2 + GUIDE + ARC_NUT + 2 + WALL), CENTRE + 2 * (CLR + REM_L + END_RECESS)), 1)
POCKET_Y0 = CEIL_TOP + GUIDE + 0.2
H = round(POCKET_Y0 + POCKET + TOP, 1)
YC = POCKET_Y0 + POCKET / 2                 # screen centre
COLUMN_X = (POCKET / 2 + GUIDE + W / 2 - WALL) / 2    # middle of the free column beside the screen
ARC_X = COLUMN_X - 1.0                      # arcade buttons, clear of the rounded inner corners
ARC_Z = (FACE + D - 3) / 2                  # centred between the face and the back rim
BAY_MID = WALL + BAY_H / 2
REM_Z0 = FACE + 0.2                         # front face of a docked remote
BLOCK_Z = REM_Z0 + REM_T + 0.2              # front of the bay block of the back
REM_BX = CENTRE / 2 + CLR + rm.BTN_X        # x of a docked remote's button
SLOT_H = rm.BEZEL + 1.5
SLOT_EDGE = 1.2                             # white edge around the façade slots, track width
SLOT_PLAY = 0.5                             # façade slots this much longer inwards: fits every 225 mm body
SLOT_GAP = 0.0                              # the slot's white edge runs into the outer border
BADGE_R = 10.5                              # charging badge on the centre line, under the screen
BOSS_X = W / 2 - WALL - me.BOSS_D / 2 + 0.5
# screw bosses: two above the bay, two above the screen (out of the way of the arcade nuts)
BOSS_POS = [(sx * BOSS_X, CEIL_TOP + me.BOSS_D / 2 + 0.5) for sx in (-1, 1)] + \
           [(sx * (POCKET / 2 - 6), H - WALL - me.BOSS_D / 2 + 0.5) for sx in (-1, 1)]
PILLARS = [(sx * me.SCREEN / 4, YC + sy * me.SCREEN / 4) for sx in (-1, 1) for sy in (-1, 1)]
Z_PANEL_BACK = me.LIP_T + me.STACK
PILLAR_GAP = D - Z_PANEL_BACK
FMAG_POS = [(sx * (W / 2 - 12), y) for sx in (-1, 1) for y in (75.0, 172.0)] + \
           [(sx * 50.0, H - 5.1) for sx in (-1, 1)] + [(sx * 40.0, BAY_MID) for sx in (-1, 1)]
PIN_POS = [(sx * (W / 2 - 12), 125.0) for sx in (-1, 1)] + [(sx * 60.0, BAY_MID) for sx in (-1, 1)]
OPEN = me.WINDOW / 2 + me.LIP_T * np.tan(np.radians(me.CHAMFER_ANGLE))   # body window at the front, half
FW0 = OPEN + 0.3                            # façade window at its back face, half
FWX = FW0 + FACADE_T * np.tan(np.radians(FACADE_CHAMFER[0]))   # ... at its front face
FWY = FW0 + FACADE_T * np.tan(np.radians(FACADE_CHAMFER[1]))
KEY_Y = H - 40.0                            # wall keyholes
ESP_Y_USB = YC - me.ESP_L / 2               # board centred behind the screen, USB towards the bottom
PB_X0 = W / 2 - WALL - 1.0 - PB[0]          # power board, along the left wall (seen from the front)
PB_Y0 = CEIL_TOP + 48.2                     # power board, beside the screen
PB_Z1 = D - PB_POST                         # its back face (solder side, towards the wall)
PB_HOLES = [(PB_X0 + dx, PB_Y0 + dy) for dx in (2.5, PB[0] - 2.5) for dy in (2.5, PB[1] - 2.5)]
USB_Z0 = BLOCK_Z + 0.1                          # board's front face, just behind the bay block's face
USB_ZR = USB_Z0 + USB_PCB[2] + USB_REC[1] / 2   # receptacle axis depth
# version 2: the power board stands on the body's face, beside the screen on the right seen from the front, parts
# towards the back: with the back removed, it reads like its drawing. The speaker sits in a tube on the other side.
B2_POST = 8.5                                   # posts: the wires of the screw terminals pass over the LED panels
B2_X0 = -(W / 2 - WALL - 1.0)                   # edge along the wall
B2_Y0 = CEIL_TOP + 12.2                         # low: 38 mm for the terminals and the wires of the button above
B2_Z0 = FACE + B2_POST                          # solder side
B2_HOLES = [(B2_X0 + dx, B2_Y0 + dy) for dx in (2.5, PB[0] - 2.5) for dy in (2.5, PB[1] - 2.5)]
SPK2 = (COLUMN_X, CEIL_TOP + 52.0)              # speaker centre
SPK2_TOP, SPK2_SEAT = D - 3.5, D - 10.0         # end of the tube, seat of the speaker's rim
SPK2_D = SPK_D + 0.6
# version 2: the central block is a separate part, the charging dock. Its connectors and the USB-C module are soldered
# and glued on the table, their wires lie in open grooves; it drops in from the back and one screw holds it from below.
DOCK_NECK, DOCK_NECK_Z = 7.5, 13.2              # neck through the bay ceiling: half width, front (behind the LED panels)
DOCK_CLR = 0.2
DOCK_SCREW_Z = 17.0                             # M3 x 10 countersunk, through the bottom wall
DOCK_GROOVE = (3.0, 6.8, 3.0, 1.0)              # wire grooves: x from, x to, half width, half width of their slit
# version 2: a frame screwed on 4 posts holds the panels, so the screen works, upright, without the back. Four feet
# press the panels through foam where the pillars of version 1 did; the wires between panels pass under the bars.
FRAME_Z, FRAME_T, FRAME_W = 17.0, 4.0, 9.0
FRAME_POSTS = [(-70.7, 54.5), (70.7, 78.0), (-70.7, 150.0), (70.7, 150.0)]     # clear of the board, speaker, guide frame
USB_TUN = (PLUG[0] / 2 + 0.4, USB_ZR - PLUG[1] / 2 - 0.4, USB_ZR + PLUG[1] / 2 + 0.4)  # tunnel: |x|, z0, z1


def outline(z0, z1, inset=0.0):
    """rounded at the top, almost square at the bottom so the remotes slide out flush"""
    r = max(me.CORNER_R - inset, 0.5)
    top = rrect(W - 2 * inset, H - 2 * inset, r).translate((0, H / 2))
    bottom = rrect(W - 2 * inset, H / 2, max(1.5 - inset, 0.3)).translate((0, H / 4 + inset / 2))
    return (top + bottom).extrude(z1 - z0).translate((0, 0, z0))


def ycyl(x, z, y0, y1, d, teardrop=False, cap=None):
    """cylinder along y; teardrop = pointed towards +z (up when printing face down), prints without support;
    cap = cut the point flat this far from the centre (a short bridge), to stay hidden under a bezel"""
    r = d / 2
    a = np.linspace(0, 2 * np.pi, Q, endpoint=False)
    tip = [(x, z + r * 1.414)] if cap is None else [(x - (r * 1.414 - cap), z + cap), (x + (r * 1.414 - cap), z + cap)]
    pts = [(x + r * np.cos(t), z + r * np.sin(t)) for t in a] + (tip if teardrop else [])
    return Manifold.hull_points(np.array([(px, y, pz) for px, pz in pts for y in (y0, y1)]))


def xcyl(y, z, x0, x1, d, teardrop=False):
    """cylinder along x; teardrop = pointed towards -z (up when printing the back/kickstand wall-side down)"""
    r = d / 2
    a = np.linspace(0, 2 * np.pi, Q, endpoint=False)
    pts = [(y + r * np.cos(t), z + r * np.sin(t)) for t in a] + ([(y, z - r * 1.414)] if teardrop else [])
    return Manifold.hull_points(np.array([(x, py, pz) for py, pz in pts for x in (x0, x1)]))


# ------------------------------------------------------------------ FRONT SHELL
def shell():
    c = outline(0, D) - outline(FACE, D + 1, WALL)
    # guide frame, pocket and window for the screen stack
    c = c + (box(-POCKET / 2 - GUIDE, POCKET / 2 + GUIDE, YC - POCKET / 2 - GUIDE, YC + POCKET / 2 + GUIDE,
                 FACE, me.LIP_T + me.STACK - 0.4) - box(-POCKET / 2, POCKET / 2, YC - POCKET / 2, YC + POCKET / 2, 0, 99))
    # bay ceiling and central connector block
    c = c + box(-W / 2 + WALL - 0.01, W / 2 - WALL + 0.01, CEIL, CEIL_TOP, FACE - 0.01, D)
    if not V2:
        c = c + box(-CENTRE / 2, CENTRE / 2, WALL - 0.01, CEIL + 0.01, FACE - 0.01, BLOCK_Z - 0.2)
    else:
        c = c + v2_supports()
    for x, y in BOSS_POS:
        c = c + cyl(x, y, FACE, D, me.BOSS_D) - cyl(x, y, D - 16, D + 1, me.SCREW_PILOT)
    c = c - box(-POCKET / 2, POCKET / 2, YC - POCKET / 2, YC + POCKET / 2, me.LIP_T, FACE + 0.01)
    c = c - me.window_cut(me.WINDOW / 2, YC)
    zc = REM_Z0 + rm.CONN_Z
    for sx in (-1, 1):
        # top edge: arcade (flat-topped teardrop, the bridge hides under the bezel) and mini buttons
        c = c - ycyl(sx * ARC_X, ARC_Z, H - WALL - 1, H + 1, ARC_HOLE, teardrop=True, cap=rm.BEZEL / 2 - 0.5)
        c = c - ycyl(sx * MINI_X, MINI_Z, H - WALL - 1, H + 1, MINI_HOLE, teardrop=True, cap=6.5)
        # side openings of the bay: open towards the back, so nothing to bridge when printing face down
        c = c - box(sx * (W / 2 - WALL - 1), sx * (W / 2 + 1), WALL, CEIL, FACE, D + 1)
        # front slot for the remote's button collar, from the side to the docked position
        c = c - box(sx * (REM_BX - SLOT_H / 2), sx * (W / 2 + 1), BAY_MID - SLOT_H / 2, BAY_MID + SLOT_H / 2,
                    -1, FACE + 1)
        # connector pocket in the central block
        if V2:
            continue                    # in the dock
        c = c - box(sx * (CENTRE / 2 - CONN_DEPTH), sx * (CENTRE / 2 + 1),
                    BAY_MID - CONN[0] / 2 - 0.1, BAY_MID + CONN[0] / 2 + 0.1,
                    zc - CONN[1] / 2 - 0.1, zc + CONN[1] / 2 + 0.1)
    # wire channel from the connectors up through the ceiling
    if not V2:
        c = c - box(-CENTRE / 2 + CONN_DEPTH, CENTRE / 2 - CONN_DEPTH, BAY_MID - 2, CEIL_TOP + 1, zc - 5, zc + 5)
    # USB-C tunnel: opening in the bottom wall (open at the back edge), notch in the bay ceiling for the wires
    tx, tz0, tz1 = USB_TUN
    c = c - box(-tx, tx, -1, WALL + 0.5, tz0, D + 1)
    if not V2:
        c = c - box(-3.0, 3.0, CEIL - 0.5, CEIL_TOP + 1, USB_Z0 - 0.5, D + 1)
    else:                               # seat of the dock: slot for its neck, hole for its screw
        n = DOCK_NECK + DOCK_CLR
        c = c - box(-n, n, CEIL - 0.5, CEIL_TOP + 1, DOCK_NECK_Z - DOCK_CLR, D + 1)
        c = c - ycyl(0, DOCK_SCREW_Z, -1, WALL + 1, me.SCREW_CLEAR, teardrop=True)
        c = c - cyl(0, -DOCK_SCREW_Z, -0.01, 1.8, 6.6, me.SCREW_CLEAR).rotate((-90, 0, 0))
    # façade: magnet seats (a ledge behind holds the magnet) and pin holes
    for x, y in FMAG_POS:
        c = c - cyl(x, y, -0.01, FMAG_BODY_T + FMAG_RECESS, FMAG_D + FMAG_CLEAR) - cyl(x, y, 0, FACE + 0.01, FMAG_D - 2)
    for x, y in PIN_POS:
        c = c - cyl(x, y, -0.01, PIN_L + 0.2, PIN_D + 0.4)
    return c


def dock():
    """version 2: the charging dock, back to back connectors at the front, USB-C module and tunnel at the back.
    Printed upright: the grooves and the tunnel are vertical, nothing needs supports."""
    c2, zc = CENTRE / 2, REM_Z0 + rm.CONN_Z
    d = box(-c2, c2, WALL + 0.02, CEIL - 0.3, FACE + 0.1, D - 0.1)
    d = d + box(-DOCK_NECK, DOCK_NECK, CEIL - 1, CEIL_TOP, DOCK_NECK_Z, D - 0.1)
    ln, wd, dp = rm.CONN_REAL[0] / 2 + 0.15, rm.CONN_REAL[1] / 2 + 0.15, rm.CONN_REAL[2] - 0.1
    g0, g1, gw, gs = DOCK_GROOVE
    ze = DOCK_NECK_Z + gw + 1.5                 # the grooves lean towards the back, to come out behind the panels
    def lane(x0, x1, y0, w0, z0, y1, w1, z1):   # prism between two heights, its width and depth changing evenly
        return Manifold.hull_points(np.array([[x, y, z + s * w] for x in (x0, x1) for y, w, z in ((y0, w0, z0), (y1, w1, z1)) for s in (-1, 1)]))
    y0, yf, y1 = BAY_MID - 1.8, BAY_MID + 11.0, CEIL_TOP + 1
    zf = zc + (ze - zc) * (yf - y0) / (y1 - y0)
    for sx in (-1, 1):
        # pocket at the size of the real connector: it stops at the bottom, no shim; its tails and wires behind it
        d = d - box(sx * (c2 - dp), sx * (c2 + 1), BAY_MID - wd, BAY_MID + wd, zc - ln, zc + ln)
        d = d - box(sx * g0, sx * (c2 - dp + 0.1), y0, BAY_MID + 1.8, zc - 5.2, zc + 5.2)
        # groove open on the side: wide above the connector, then a slit the wires are pressed through
        d = d - lane(sx * g0, sx * (c2 + 1), y0 + 1.8, 5.2, zc, yf, gs, zf)
        d = d - lane(sx * g0, sx * g1, y0, gw, zc, y1, gw, ze)
        d = d - lane(sx * g0, sx * (c2 + 1), yf - 0.1, gs, zf, y1, gs, ze)
    # USB-C: tunnel for the plug, seat of the module, its two wires up through the neck; all open towards the back
    tx, tz0, _ = USB_TUN
    pw, pl = USB_PCB[:2]
    d = d - box(-tx, tx, -1, USB_MOUTH, tz0, D + 1)
    d = d - box(-pw / 2 - USB_CLR, pw / 2 + USB_CLR, USB_MOUTH - 0.5, USB_MOUTH + USB_OVER + pl + USB_CLR, USB_Z0 - 0.1, D + 1)
    d = d - box(-3.0, 3.0, USB_MOUTH, CEIL_TOP + 1, USB_Z0 - 0.1, D + 1)
    return d - cyl(0, -DOCK_SCREW_Z, WALL - 1, WALL + 9, me.SCREW_PILOT).rotate((-90, 0, 0))


def v2_supports():
    """version 2: posts of the power board and tube of the speaker, both rising from the face"""
    s = union([cyl(x, y, FACE - 0.01, B2_Z0, 7.0) - cyl(x, y, FACE + 1.0, B2_Z0 + 1, PB_PILOT) for x, y in B2_HOLES])
    x, y = SPK2
    r = SPK2_D
    tube = cyl(x, y, FACE - 0.01, SPK2_TOP, r + 3.2) - cyl(x, y, FACE - 1, SPK2_SEAT - 4.0, r)
    tube = tube - cyl(x, y, SPK2_SEAT - 4.01, SPK2_SEAT - 1.7, r, r - 4.6)       # 45 degrees: no support under the seat
    tube = tube - cyl(x, y, SPK2_SEAT - 1.71, SPK2_SEAT + 1, r - 4.6) - cyl(x, y, SPK2_SEAT, D, r)
    tube = tube - box(x - 3, x + 3, y - r, y - r / 2 + 5, FACE, D)               # slot for its two wires, open to the top
    inside = box(POCKET / 2 + GUIDE / 2, W / 2 - WALL / 2, 0, H, 0, D)
    posts = union([cyl(x, y, FACE - 0.01, FRAME_Z, 7.0) - cyl(x, y, FACE + 1.0, FRAME_Z + 1, PB_PILOT) for x, y in FRAME_POSTS])
    return s + (tube ^ inside) + posts


def panel_frame():
    """version 2: holds the four LED panels. Printed back side down, feet up. Panel numbers engraved on the back"""
    z0, z1, w = FRAME_Z, FRAME_Z + FRAME_T, FRAME_W / 2
    disc = lambda p, d: cyl(p[0], p[1], z0, z1, d)
    def bar(p, q):
        return Manifold.batch_hull([disc(p, FRAME_W), disc(q, FRAME_W)])
    parts = []
    for k in (0, 1):                            # bottom, top
        a, b = FRAME_POSTS[2 * k:2 * k + 2]
        pa, pb = [(sx * me.SCREEN / 4, YC + (2 * k - 1) * me.SCREEN / 4) for sx in (-1, 1)]
        parts += [bar(a, pa), bar(pa, pb), bar(pb, b), disc(pa, 15.0), disc(pb, 15.0)]
    for sx in (-1, 1):
        x = sx * me.SCREEN / 4
        parts.append(bar((x, YC - me.SCREEN / 4), (x, YC + me.SCREEN / 4)))
    f = union(parts + [cyl(x, y, Z_PANEL_BACK + me.FOAM - me.FOAM_SQUEEZE, z0 + 0.01, me.PILLAR_D) for x, y in PILLARS])
    for x, y in FRAME_POSTS:
        f = f - cyl(x, y, z0 - 1, z1 + 1, me.SCREW_CLEAR)
    for sx in (-1, 1):                          # slots for cable ties
        for y in (YC - 15, YC + 15):
            for d in (-1, 1):
                x = sx * me.SCREEN / 4 + d * 3.0
                f = f - box(x - 0.8, x + 0.8, y - 2, y + 2, z0 - 1, z1 + 1)
    for n, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)), 1):       # chain order, read from the back
        t = text_cs(str(n), 0, 4.4, 12.0).mirror((1, 0)).translate((sx * me.SCREEN / 4, YC + sy * me.SCREEN / 4))
        f = f - t.extrude(1.0).translate((0, 0, z1 - 0.6))
    return f


def cable_clip(length=8.0):
    """version 2: snaps on a bar of the panel frame and holds the wires that run along it. Printed on its side.
    Profile: x across the bar, y from the bar's front face towards the back; extruded along the bar"""
    b, t, g = FRAME_W / 2 + 0.15, 1.3, FRAME_T + 0.15
    sq = lambda x0, x1, y0, y1: CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))
    p = sq(-b - t, b + t, -1.3, g + 1.4 + 7.0 + t) - sq(-b, b, 0, g) - sq(-b, b, g + 1.4, g + 8.4)
    p = p - sq(-b + 1.4, b - 0.4, -2, 0.1)                         # a hook on one side, a 0.4 mm snap on the other
    return (p - sq(-1.3, 1.3, g + 8, g + 12)).extrude(length)      # 2.6 mm mouth: the wires go in one by one


def clip_places():
    """where the page and the checks put the clips: (x, y, angle of the bar)"""
    out = []
    for k, xs in ((0, (-52.0, 0.0, 52.0)), (1, (-52.0, -14.0, 14.0, 52.0))):
        a, b = FRAME_POSTS[2 * k:2 * k + 2]
        line = [a] + [(sx * me.SCREEN / 4, YC + (2 * k - 1) * me.SCREEN / 4) for sx in (-1, 1)] + [b]
        for x in xs:
            for p, q in zip(line, line[1:]):
                if p[0] <= x <= q[0]:
                    f = (x - p[0]) / (q[0] - p[0])
                    out.append((x, p[1] + f * (q[1] - p[1]), float(np.degrees(np.arctan2(q[1] - p[1], q[0] - p[0])))))
    return out


def placed_clips():
    c = cable_clip().translate((0, 0, -4)).transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
    return union([c.rotate((0, 0, a)).translate((x, y, FRAME_Z)) for x, y, a in clip_places()])


def facade_window():
    return Manifold.hull_points(np.array(
        [[sx * FW0, YC + sy * FW0, 0.01] for sx in (-1, 1) for sy in (-1, 1)] +
        [[sx * FWX, YC + sy * FWY, -FACADE_T - 0.01] for sx in (-1, 1) for sy in (-1, 1)]))


def slot_cs(sx, grow=0.0):
    """2D outline of the façade slot on side sx: a half circle around the docked button, open to the side"""
    r = SLOT_H / 2 + grow
    c = CrossSection.circle(r, 2 * Q).translate((REM_BX - SLOT_PLAY, BAY_MID))
    c = c + CrossSection.square((W / 2 + 2 - REM_BX + SLOT_PLAY, 2 * r)).translate((REM_BX - SLOT_PLAY, BAY_MID - r))
    return c if sx > 0 else c.mirror((1, 0))


def bolt_cs(x, y, s=0.85):
    """lightning bolt, mirrored like the labels: the face is seen from -z"""
    pts = np.array([(1.8, 7), (-3.6, -0.6), (-0.2, -0.6), (-1.8, -7), (3.6, 0.6), (0.2, 0.6)]) * s
    return CrossSection([pts]).mirror((1, 0)).translate((x, y))


def facade():
    """the removable plate in front of the body, z from -FACADE_T to 0, pins towards +z"""
    p = outline(-FACADE_T, 0) - facade_window()
    for sx in (-1, 1):   # the remotes' button slot, its inner end rounded around the docked button
        p = p - slot_cs(sx).extrude(FACADE_T + 2).translate((0, 0, -FACADE_T - 1))
    for x, y in FMAG_POS:
        p = p - cyl(x, y, -FMAG_PLATE_T - FMAG_RECESS, 0.01, FMAG_D + FMAG_CLEAR)
    for x, y in PIN_POS:
        p = p + cyl(x, y, 0, PIN_L, PIN_D)
    return p


def magnets():
    """the magnets of the façade: (in the body, in the plate)"""
    return (union([cyl(x, y, FMAG_RECESS, FMAG_RECESS + FMAG_BODY_T, FMAG_D) for x, y in FMAG_POS]),
            union([cyl(x, y, -FMAG_RECESS - FMAG_PLATE_T, -FMAG_RECESS, FMAG_D) for x, y in FMAG_POS]))


def text_cs(txt, x, ytop, size=LABEL_SIZE):
    """bold text as a 2D shape, centred on x, top at ytop, mirrored: the face is seen from -z"""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    tp = TextPath((0, 0), txt, size=size, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    e = tp.get_extents()
    polys = [np.column_stack((p[:, 0] - (e.x0 + e.x1) / 2, p[:, 1] - e.y1 + ytop)) for p in tp.to_polygons()]
    area = sum(0.5 * np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) for q in polys)
    if area < 0:                       # outlines must turn counter-clockwise, holes clockwise
        polys = [q[::-1] for q in polys]
    return CrossSection(polys).mirror((1, 0)).translate((x, 0))


def deco_white():
    """white inlay of the façade plate: edge, frame around the screen, centre line, button labels"""
    t = me.DECO_LINE
    def ring(w, h, r, th):
        return rrect(w, h, r) - rrect(w - 2 * th, h - 2 * th, max(r - th, 0.3))
    edge = ring(W - 3.0, H - 3.0, me.CORNER_R - 1.5, 2.0).translate((0, H / 2))
    hx, hy = FWX + 0.5 + t, FWY + 0.5 + t      # frame just outside the window of the plate
    frame = (rrect(2 * hx, 2 * hy, 0.5) - rrect(2 * hx - 2 * t, 2 * hy - 2 * t, 0.3)).translate((0, YC))
    line = CrossSection.square((t, YC - hy - 3.5 + 0.2)).translate((-t / 2, 3.5 - 0.1))
    # labels in the band above the screen, right under the mini buttons
    band0, band1 = YC + hy, H - 3.5
    labels = [text_cs(txt, sx * MINI_X, (band0 + band1) / 2 + 2.3) for sx, txt in LABELS.items()]
    # charging circuit in the bay band: a white edge around each slot, a bolt in a ring on the centre line,
    # a track from the ring to each slot
    disc = CrossSection.circle(BADGE_R, 2 * Q).translate((0, BAY_MID))
    badge = disc - CrossSection.circle(BADGE_R - SLOT_EDGE, 2 * Q).translate((0, BAY_MID))
    deco = [edge, frame, line - disc, badge, bolt_cs(0, BAY_MID)] + labels
    for sx in (-1, 1):
        x0, x1 = BADGE_R - 0.2, REM_BX - SLOT_PLAY - SLOT_H / 2 - 2.6
        track = CrossSection.square((x1 - x0, SLOT_EDGE)).translate((x0, BAY_MID - SLOT_EDGE / 2))
        track = track + CrossSection.circle(1.8, Q).translate((x1, BAY_MID))
        # the slot's edge ends on the outer border (or short of it, with round ends, if SLOT_GAP > 0)
        xe = W / 2 - 1.5 - 2.0 - SLOT_GAP + (0.3 if SLOT_GAP == 0 else 0)
        keep = CrossSection.square((2 * xe, H)).translate((-xe, 0))
        rim = (slot_cs(sx, SLOT_EDGE) - slot_cs(sx)) ^ keep
        for sy in (-1, 1) if SLOT_GAP > 0 else ():
            rim = rim + CrossSection.circle(SLOT_EDGE / 2, Q).translate((sx * xe, BAY_MID + sy * (SLOT_H + SLOT_EDGE) / 2))
        deco += [track if sx > 0 else track.mirror((1, 0)), rim]
    return union_cs(deco)


def union_cs(lst):
    res = lst[0]
    for cs in lst[1:]:
        res = res + cs
    return res


def facade_colours(p):
    """splits the façade plate into: blue, white lines inlay (the first DECO_T at its front)"""
    white = p ^ deco_white().extrude(me.DECO_T + 1).translate((0, 0, -FACADE_T - 1))
    return p - white, white


LABEL_BAND = H - 3.5 - (YC + FWY + 0.5 + me.DECO_LINE)   # room for the labels above the screen


# ------------------------------------------------------------------ BACK PLATE
def back():
    """modelled in the assembly frame: plate from z = D to D + BACK_T, features towards -z"""
    zi = D
    d = outline(D, D + BACK_T)
    feats = []
    # centring rim inside the shell
    rim = outline(zi - 3, zi, WALL + 0.3) - outline(zi - 4, zi + 1, WALL + 1.5)
    for x, y in BOSS_POS:
        rim = rim - cyl(x, y, zi - 5, zi + 1, me.BOSS_D + 3)
    rim = rim - box(-W, W, -1, CEIL_TOP + 0.5, zi - 5, zi + 1)                     # no rim along the bay
    for sx in (-1, 1):                                                              # room for the arcade nuts
        rim = rim - box(sx * ARC_X - ARC_NUT / 2 - 1, sx * ARC_X + ARC_NUT / 2 + 1, H - 12, H + 1, zi - 5, zi + 1)
    feats.append(rim)
    # bay block: closes the back of the bay, flush with the sides
    feats.append(box(-W / 2 + 0.6, W / 2 - 0.6, WALL + 0.2, CEIL - 0.2, BLOCK_Z, zi))
    if V2:                              # the middle belongs to the dock; a rib keeps the USB-C module in its seat
        feats[-1] = feats[-1] - box(-CENTRE / 2 - 0.3, CENTRE / 2 + 0.3, -1, H, 0, zi + 1)
        feats.append(box(-3.0, 3.0, USB_MOUTH + 1.5, USB_MOUTH + 7.0, USB_Z0 + USB_PCB[2] + USB_REC[1] + 0.3, zi))
    # pressure pillars: they press each panel through a foam pad
    L = PILLAR_GAP - me.FOAM + me.FOAM_SQUEEZE
    for x, y in () if V2 else PILLARS:
        feats.append(cyl(x, y, zi - L, zi, me.PILLAR_D) - cyl(x, y, zi - L - 1, zi - 1, me.PILLAR_D - 4))
    # keyhole bosses
    for sx in (-1, 1):
        feats.append(box(sx * me.KEY_X - 8, sx * me.KEY_X + 8, KEY_Y - 8, KEY_Y + me.KEY_TRAVEL + 10, zi - 4, zi))
    # Lolin C3 Mini cradle, centred behind the screen
    if not V2:
        feats += me.esp32_cradle(zi, ESP_Y_USB)
        # speaker seat over the vents: a low ring, the speaker is glued in, cone towards the vents
        feats.append(cyl(0, H - SPK_Y_FROM_TOP, zi - 2.5, zi, SPK_D + 0.6 + 3.2) - cyl(0, H - SPK_Y_FROM_TOP, zi - 3, zi + 1, SPK_D + 0.6))
    # power board posts (M3 x 8 screws through 1.6 mm PCB = 6.4 mm into a 6.8 mm pilot)
    for x, y in () if V2 else PB_HOLES:
        feats.append(cyl(x, y, PB_Z1, zi, 7.0))
    # kickstand inner backing shelf (keeps the case enclosed behind the upper leg slots, 13.8 mm bridge)
    # and two pairs of M3 hinge lugs straddling each kickstand knuckle
    kx0, kx1 = KICK_X
    ky0, ky1 = KICK_Y
    kn0, kn1 = KICK_KNUCKLE
    for sx in (-1, 1):
        feats.append(box(sx * (kx0 - 1.8), sx * (kx1 + 1.8), CEIL_TOP + 0.2, ky1 + 3.5, zi - 1.2, zi))
        # inner lug (self-tapping M3 pilot) and outer lug (M3 clearance), rising towards -z
        feats.append(box(sx * (kn0 - 5.4), sx * (kn0 - 0.4), ky1 - 3.2, ky1 + 3.5, KICK_PIVOT_Z - 3.5, zi))
        feats.append(box(sx * (kn1 + 0.4), sx * (kn1 + 4.0), ky1 - 3.2, ky1 + 3.5, KICK_PIVOT_Z - 3.5, zi))
        # rib rooting the outer lug in the full plate: the shelf over the leg's recess is only 1.2 mm thick
        gx, gw, gh = HINGE_GUSSET
        feats.append(box(sx * (kn1 + 0.4), sx * gx, ky1 - 1.8 - gw, ky1 - 1.8, zi - gh, zi))
    d = union([d] + feats)
    for x, y in () if V2 else PB_HOLES:
        d = d - cyl(x, y, PB_Z1 - 1, zi + 1.8, PB_PILOT)
    # USB-C tunnel up the bay block (open towards the body: the module drops in from the front), its
    # pocket at the top, the wires' channel up to the ceiling, and the rear opening below the crossbar
    tx, tz0, tz1 = USB_TUN
    pw, pl, pt = USB_PCB
    if not V2:
        d = d - box(-tx, tx, -1, USB_MOUTH, BLOCK_Z - 1, tz1)
        d = d - box(-pw / 2 - USB_CLR, pw / 2 + USB_CLR, USB_MOUTH - 0.5, USB_MOUTH + USB_OVER + pl + USB_CLR,
                    BLOCK_Z - 1, USB_Z0 + pt + USB_REC[1] + USB_CLR)
        d = d - box(-3.0, 3.0, USB_MOUTH, CEIL + 1, BLOCK_Z - 1, USB_Z0 + pt + 1.5)
    d = d - box(-USB_REAR_W / 2, USB_REAR_W / 2, -1, KICK_Y[0] + KICK_BAR + KICK_CLR, tz0, D + BACK_T + 1)
    # kickstand flush recess in the back plate (z = D .. D + BACK_T)
    d = d - box(-kx1 - KICK_CLR, kx1 + KICK_CLR, ky0 - KICK_CLR, ky0 + KICK_BAR + KICK_CLR, zi, D + BACK_T + 1)
    # fingernail pull notch just below the bottom crossbar
    d = d - box(-10.0, 10.0, ky0 - 2.6, ky0 + 0.5, D + BACK_T - 1.8, D + BACK_T + 1)
    for sx in (-1, 1):
        d = d - box(sx * (kx0 - KICK_CLR), sx * (kx1 + KICK_CLR), ky0 - KICK_CLR, ky1, zi, D + BACK_T + 1)
        stop = box(-200, 200, -50, 50, -50, D + BACK_T - KICK_PIVOT_Z).rotate((-KICK_OPEN, 0, 0)).translate((0, ky1, KICK_PIVOT_Z))
        d = d - (box(sx * (kx0 - KICK_CLR), sx * (kx1 + KICK_CLR), ky1 - 0.01, ky1 + 8, zi, D + BACK_T + 1) ^ stop)
        # pass-through slot in the backing shelf for the hinge knuckle to swing cleanly
        d = d - box(sx * (kn0 - 0.4), sx * (kn1 + 0.4), ky1 - 4.2, ky1 + 3.6, KICK_PIVOT_Z - 3.6, D + BACK_T + 1)
        # horizontal M3 hinge pin holes along x (outer lug clearance, inner lug self-tapping pilot)
        d = d - xcyl(ky1, KICK_PIVOT_Z, sx * (kn1 + 0.2), sx * (kn1 + 4.2), me.SCREW_CLEAR, teardrop=True)
        d = d - xcyl(ky1, KICK_PIVOT_Z, sx * (kn0 - 5.6), sx * (kn0 - 0.2), me.SCREW_PILOT, teardrop=True)
        # groove for the headless pin and its hex key, outside the outer lug
        d = d - xcyl(ky1, KICK_PIVOT_Z, sx * (kn1 + 3.9), sx * 100.0, HINGE_PIN_D)
        # magnet seat in the bay block to snap the kickstand shut
        d = d - cyl(sx * KICK_MAG_X, ky0 + KICK_BAR / 2, zi - FMAG_PLATE_T - FMAG_RECESS, zi + 0.1, FMAG_D + FMAG_CLEAR)
    # countersunk M3 screw holes (head towards the wall)
    for x, y in BOSS_POS:
        d = d - cyl(x, y, D - 1, D + BACK_T + 1, me.SCREW_CLEAR)
        d = d - cyl(x, y, D + BACK_T - 1.8, D + BACK_T + 0.01, me.SCREW_CLEAR, 6.6)
    # keyholes, with a pocket for the screw head inside the boss
    for sx in (-1, 1):
        x = sx * me.KEY_X
        d = d - cyl(x, KEY_Y, zi - 5, D + BACK_T + 1, me.KEY_HEAD)
        d = d - box(x - me.KEY_SLOT / 2, x + me.KEY_SLOT / 2, KEY_Y, KEY_Y + me.KEY_TRAVEL, zi - 5, D + BACK_T + 1)
        d = d - cyl(x, KEY_Y + me.KEY_TRAVEL, zi - 5, D + BACK_T + 1, me.KEY_SLOT)
        d = d - box(x - me.KEY_HEAD / 2 - 0.3, x + me.KEY_HEAD / 2 + 0.3, KEY_Y, KEY_Y + me.KEY_TRAVEL, zi - 3, D + 0.01)
        d = d - cyl(x, KEY_Y + me.KEY_TRAVEL, zi - 3, D + 0.01, me.KEY_HEAD + 0.6)
        # steel disc pockets (optional), open towards the remote
        for f in ((0.25, 0.75) if DISCS else ()):
            xd = sx * (CENTRE / 2 + CLR + f * REM_L)
            d = d - cyl(xd, BAY_MID, BLOCK_Z - 0.01, BLOCK_Z + DISC_T + 0.1, DISC_D + 0.3)
        # finger groove: thumb on the face through the slot, finger behind the remote's end
        fl, fh, fd = FINGER
        d = d - box(sx * (W / 2 - fl), sx * (W / 2 + 1), BAY_MID - fh / 2, BAY_MID + fh / 2, BLOCK_Z - 0.01, BLOCK_Z + fd)
    # vents above the board
    for i in range(VENTS):
        x = (i - (VENTS - 1) / 2) * 6
        d = d - box(x - 1.5, x + 1.5, H - 38, H - 16, zi - 1, D + BACK_T + 1)
    if V2:                              # ... and in front of the speaker
        for i in range(-2, 3):
            x, h = SPK2[0] + i * 6, np.sqrt(17.0 ** 2 - (abs(i) * 6 + 1.5) ** 2)
            d = d - box(x - 1.5, x + 1.5, SPK2[1] - h, SPK2[1] + h, zi - 1, D + BACK_T + 1)
    return d


# ------------------------------------------------------------------ KICKSTAND
def kickstand():
    """fold-out U-kickstand in its closed (assembly) position: flush with z = D + BACK_T"""
    kx0, kx1 = KICK_X
    ky0, ky1 = KICK_Y
    kn0, kn1 = KICK_KNUCKLE
    leg_top = ky1 - KICK_TOP_GAP
    parts = [box(-kx1, kx1, ky0, ky0 + KICK_BAR, D, D + BACK_T)]
    for sx in (-1, 1):
        parts.append(box(sx * kx0, sx * kx1, ky0, leg_top, D, D + BACK_T))
        # hinge knuckle rising towards -z from the top of the leg to the pivot cylinder
        parts.append(xcyl(ky1, KICK_PIVOT_Z, sx * kn0, sx * kn1, 6.0))
        parts.append(box(sx * kn0, sx * kn1, leg_top - 1.5, ky1, KICK_PIVOT_Z, D + BACK_T - 0.8))
    k = union(parts)
    for sx in (-1, 1):
        k = k - xcyl(ky1, KICK_PIVOT_Z, sx * (kn0 - 0.5), sx * (kx1 + 0.5), me.SCREW_CLEAR, teardrop=True)   # past the leg's corner too
        # magnet pocket on the inner face of the crossbar (open up when printing wall-side down)
        k = k - cyl(sx * KICK_MAG_X, ky0 + KICK_BAR / 2, D - 0.05, D + FMAG_PLATE_T + FMAG_RECESS, FMAG_D + FMAG_CLEAR)
    return k


def place_kickstand(angle=0.0):
    """kickstand rotated open by `angle` degrees (0 = flush in the back, KICK_OPEN = deployed)"""
    m = kickstand()
    if not angle:
        return m
    ky1 = KICK_Y[1]
    return m.translate((0, -ky1, -KICK_PIVOT_Z)).rotate((-angle, 0, 0)).translate((0, ky1, KICK_PIVOT_Z))


def kickstand_magnets():
    """the two magnet pairs holding the kickstand closed: (in the back plate, in the kickstand)"""
    ym = KICK_Y[0] + KICK_BAR / 2
    return (union([cyl(sx * KICK_MAG_X, ym, D - FMAG_RECESS - FMAG_PLATE_T, D - FMAG_RECESS, FMAG_D) for sx in (-1, 1)]),
            union([cyl(sx * KICK_MAG_X, ym, D + FMAG_RECESS, D + FMAG_RECESS + FMAG_PLATE_T, FMAG_D) for sx in (-1, 1)]))


# ------------------------------------------------------------------ REMOTES IN THE BAY
def place(m, sx=1, out=0.0):
    """remote-frame part -> docked on side sx (the right one upside down), pulled out by `out` mm"""
    m = m.translate((CENTRE / 2 + CLR + out, WALL + CLR, REM_Z0))
    return m if sx > 0 else m.rotate((0, 0, 180)).translate((0, 2 * BAY_MID, 0))


def remote_envelope(sx=1, out=0.0):
    return place(rm.envelope(), sx, out)


def buttons():
    """envelopes of the buttons behind the top edge: snap-in clips, then body (switch, terminals, LED)"""
    return union([ycyl(sx * ARC_X, ARC_Z, H - WALL - rm.BTN_CLIPS[1], H - WALL, ARC_NUT) +
                  ycyl(sx * ARC_X, ARC_Z, H - WALL - ARC_DEPTH, H - WALL, rm.BTN_BODY[0]) +
                  ycyl(sx * MINI_X, MINI_Z, H - WALL - 3, H - WALL, MINI_NUT) +
                  ycyl(sx * MINI_X, MINI_Z, H - WALL - MINI_DEPTH, H - WALL, 12)
                  for sx in (-1, 1)])


def dims():
    """the numbers the web page needs"""
    return dict(W=W, H=H, D=D, BACK_T=BACK_T, YC=YC, BAY_MID=BAY_MID, CENTRE=CENTRE, CLR=CLR,
                REM_L=REM_L, REM_H=REM_H, REM_T=REM_T, REM_Z0=REM_Z0, WALL=WALL, LIP_T=me.LIP_T,
                BAY_X0=CENTRE / 2 + CLR, REM_Y0=WALL + CLR, R_BTN_X=rm.BTN_X, R_T=rm.T,
                ARC_X=ARC_X, ARC_Z=ARC_Z, MINI_X=MINI_X, MINI_Z=MINI_Z, LABELS=LABELS,
                PITCH=me.LED_PITCH, SCREEN=me.SCREEN, STACK=me.STACK, GRID_H=me.GRID_H, DIFF_T=me.DIFF_T,
                PILLARS=PILLARS, BOSS_POS=BOSS_POS, KEY_X=me.KEY_X, KEY_Y=KEY_Y, KEY_TRAVEL=me.KEY_TRAVEL,
                ESP_Y=ESP_Y_USB, ESP_L=me.ESP_L, ESP_W=me.ESP_W, ESP_HEIGHT=me.ESP_HEIGHT,
                CEIL=CEIL, CEIL_TOP=CEIL_TOP, FOAM=me.FOAM,
                FACADE_T=FACADE_T, FMAG_POS=FMAG_POS, PIN_POS=PIN_POS,
                PB=PB, PB_X0=PB_X0, PB_Y0=PB_Y0, PB_Z1=PB_Z1, PB_PARTS=PB_PARTS,
                USB_PCB=USB_PCB, USB_REC=USB_REC, USB_OVER=USB_OVER, USB_Z0=USB_Z0, USB_ZR=USB_ZR, USB_MOUTH=USB_MOUTH,
                PLUG=PLUG, USB_TUN=USB_TUN,
                **(dict(V2=1, B2_X0=B2_X0, B2_Y0=B2_Y0, B2_Z0=B2_Z0, SPK2=SPK2, SPK2_SEAT=SPK2_SEAT, DOCK_SCREW_Z=DOCK_SCREW_Z, DOCK_NECK_Z=DOCK_NECK_Z,
                        FRAME_POSTS=FRAME_POSTS, FRAME_Z=FRAME_Z, FRAME_T=FRAME_T, CLIPS=clip_places()) if V2 else {}),
                KICK_Y=KICK_Y, KICK_PIVOT_Z=KICK_PIVOT_Z, KICK_OPEN=KICK_OPEN, KICK_KNUCKLE=KICK_KNUCKLE)


if __name__ == "__main__":
    import fit_check
    fit_check.main()
