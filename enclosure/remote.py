#!/usr/bin/env python3
"""
Remote: a bar that slides into the bay under the screen, where it charges.

Inside: ESP32 LOLIN32 REV1 TYPE-C (48 mm), 1S LiPo (54 x 34.5 mm) under the board, a 30 mm illuminated arcade button
(snap-in, 5 V LED) at the outer end, the spring side of the 4-pin magnetic charging connector
at the inner end, four stacks of two magnets in the back, two near each end, to stick it to the two metal plates
under the table (they run along the remote, 24 mm apart).

Local frame: x along the remote from its inner end (connector, x = 0) to its outer end,
y from its bottom to its top, z from the front face (z = 0) to the magnet face (z = T).
Two printed parts: the front shell (face down, black with a white edge on an AMS:
neutral, so it goes with any façade) and the back.
"""
import sys

import numpy as np

import matrix_enclosure as me
from matrix_enclosure import box, cyl, union, Manifold, Q

# ------------------------------------------------------------------ PARAMETERS
# 30 mm illuminated arcade button, snap-in (sizes assumed: measure yours)
BTN_HOLE = 30.0                        # panel hole
BEZEL, BEZEL_T, CAP = 33.0, 3.0, 5.0   # collar in front of the face, and how far the cap stands above it
BTN_CLIPS = (33.0, 12.0)               # snap-in clips behind the face: envelope diameter, length
BTN_BODY = (27.0, 26.0)                # body + microswitch + spade terminals + LED holder: diameter, depth
# magnetic pogo connector, 4 pins, flange with 2 holes ("5V 1A 4P with hole"): spring side here
CONN = (4.5, 26.0)                     # face, y x z (flange included)
CONN_DEPTH = 6.0
# measured on the real connector: 23.3 x 4.0 mm, 7.8 mm deep for the mated pair
CONN_REAL = (23.3, 4.0, 3.9)           # length with the ears, width, depth of one half, without its pins
BOARD = (48.0, 25.4)                   # ESP32 LOLIN32 REV1 TYPE-C: 48 mm measured
BOARD_X0 = 16.0                        # its USB-C end; a right-angle USB-C plug before it
BOARD_Z = (6.0, 13.0)                  # envelope of the board and its parts
BATT = (54.0, 34.5, 6.0)               # 1S LiPo, 54 x 34.5 mm measured (603450-size, ~1000 mAh); thickness assumed
BATT_X0 = 8.0                          # past the connector holder (x < 7), clear of the button body
BATT_Z0 = 14.5
WALL, FACE, BACK = 2.0, 2.0, 2.8       # back: a 1.9 mm magnet stack + 0.8 mm skin
MAG_D, MAG_T = 8.0, 1.9               # two Ø8 x 1 magnets stacked: 1.9 mm measured
MAG_GAP = 24.0                         # across: one row on each metal plate under the table
MAG_X = (10.0, 68.0)                   # along: near the connector end and near the button (its body from ~68)
EDGE_R = 1.5                           # radius of the four long edges
H = 44.0                               # the Ø33 collar slides in the front slot of the bay, 4+ mm lips
BTN_X = BOARD_X0 + BOARD[0] + 0.5 + BTN_CLIPS[0] / 2   # button centre, just past the board, at the outer end
L = BTN_X + H / 2                      # the collar keeps the same margin on its three sides
T = round(FACE + BTN_BODY[1] + BACK + 0.2, 0)
CONN_Z = (FACE + T - BACK) / 2              # connector centre, between the face and the back
MAG_POS = [(x, H / 2 + sy * MAG_GAP / 2) for x in MAG_X for sy in (-1, 1)]   # 4 stacks of 2
SCREW_PILOT, SCREW_CLEAR, BOSS_D = 1.7, 2.4, 5.0   # M2 x 8 screws
BOSSES = [(x, y) for x in (4.5, L - 3.5) for y in (5.0, H - 5.0)]
# aids for the electronics, all optional: thin stops around the board (1 mm of play, nothing under it, open at its USB
# end), to snap off with pliers if a size turns out wrong; and a low rib along each wall, for a strip of perfboard on edge
STOP_PLAY, STOP_T, STOP_Z = 1.0, 1.2, 7.5
STRIP = (43.0, 12.0, 2.0)              # perfboard strip: length, height, width of its slot along the wall
RING = (0.5, 2.5)                      # white edge on the face, inset from the outline


def rbar(x0, x1, y0, y1, z0, z1, r):
    """box with its four edges along x rounded"""
    cs = []
    for y in (y0 + r, y1 - r):
        for z in (z0 + r, z1 - r):
            cs.append(Manifold.cylinder(x1 - x0, r, r, Q).rotate((0, 90, 0)).translate((x0, y, z)))
    return union(cs).hull()


def body():
    return rbar(0, L, 0, H, 0, T, EDGE_R)


def pogo_shim():
    """case only: goes to the bottom of a connector pocket of the bay (6 mm deep, 26 mm long) behind a 3.9 mm connector: face 0.1 mm proud,
    connector centred by the two ends, one side open so that it slips over the soldered wires. Local frame: z = 0 at
    the bottom of the pocket, x along the pins."""
    ln, wd, base = CONN[1] - 0.1, CONN[0] - 0.1, CONN_DEPTH - CONN_REAL[2] + 0.1
    s = box(-ln / 2, ln / 2, -wd / 2, wd / 2, 0, CONN_DEPTH - 0.4)
    s = s - box(-CONN_REAL[0] / 2 - 0.15, CONN_REAL[0] / 2 + 0.15, -wd, wd, base, CONN_DEPTH)
    return s - box(-5.2, 5.2, -wd / 2 + 1.0, wd, -1, base + 1)


def front_shell():
    split = T - BACK
    c = body() ^ box(-1, L + 1, -1, H + 1, -1, split)
    c = c - box(WALL, L - WALL, WALL, H - WALL, FACE, split + 1)
    # connector holder at the inner end
    zc = CONN_Z
    c = c + box(WALL - 0.01, CONN_DEPTH + 1.0, H / 2 - 6, H / 2 + 6, FACE, split - 0.2)
    # pocket at the size of the real connector (0.15 mm around it, face 0.1 mm proud): no shim here
    ln, wd, dp = CONN_REAL[0] / 2 + 0.15, CONN_REAL[1] / 2 + 0.15, CONN_REAL[2] - 0.1
    c = c - box(-1, dp, H / 2 - wd, H / 2 + wd, zc - ln, zc + ln)
    # room for the solder tails, open on one side for the wires, 45 degree roof (printed face down)
    x1 = CONN_DEPTH + 1.1
    c = c - box(dp - 0.01, x1, H / 2 - 1.8, H / 2 + 1.8, zc - 5.2, zc + 5.2)
    c = c - Manifold.hull_points(np.array([[x, y, z] for y in (H / 2, H / 2 + 6.1) for x, z in
                                           ((dp + 0.4, zc - 5.2), (x1, zc - 5.2), (dp + 0.4, zc + 5.2), (x1, zc + 5.2 + x1 - dp - 0.4))]))
    for x, y in BOSSES:
        c = c + cyl(x, y, FACE - 0.01, split, BOSS_D) - cyl(x, y, split - 8, split + 1, SCREW_PILOT)
    c = c - cyl(BTN_X, H / 2, -1, FACE + 1, BTN_HOLE)
    return c + board_aids()


def board_aids():
    x1, hy = BOARD_X0 + BOARD[0] + STOP_PLAY - 0.4, BOARD[1] / 2 + STOP_PLAY
    parts = []
    for s in (-1, 1):
        y = H / 2 + s * hy
        for x in (24.0, 52.0):         # sides
            parts.append(box(x, x + 6, min(y, y + s * STOP_T), max(y, y + s * STOP_T), FACE - 0.01, STOP_Z))
        ye = H / 2 + s * (hy - 1.5)    # end: the board leans on it when the USB plug is pushed in
        parts.append(box(x1, x1 + STOP_T, min(ye, ye - s * 2.5), max(ye, ye - s * 2.5), FACE - 0.01, STOP_Z))
        w = H / 2 + s * (H / 2 - WALL - STRIP[2])
        parts.append(box(20.0, 20.0 + STRIP[0], min(w, w - s), max(w, w - s), FACE - 0.01, FACE + 2.0))
    return union(parts)


def back():
    split = T - BACK
    b = body() ^ box(-1, L + 1, -1, H + 1, split, T + 1)
    # centring lip inside the front shell
    lip = box(WALL + 0.2, L - WALL - 0.2, WALL + 0.2, H - WALL - 0.2, split - 2, split + 0.01) - \
          box(WALL + 1.4, L - WALL - 1.4, WALL + 1.4, H - WALL - 1.4, split - 3, split + 1)
    for x, y in BOSSES:
        lip = lip - cyl(x, y, split - 3, split + 1, BOSS_D + 1.6)
    lip = lip - box(-1, CONN_DEPTH + 1.6, H / 2 - 6.8, H / 2 + 6.8, split - 3, split + 1)
    b = b + lip
    for x, y in MAG_POS:  # magnet pockets, open inside (up when printing), 0.8 mm skin outside
        b = b - cyl(x, y, split - 3, T - 0.8, MAG_D + 0.2)
    for x, y in BOSSES:
        b = b - cyl(x, y, split - 1, T + 1, SCREW_CLEAR) - cyl(x, y, T - 1.3, T + 0.01, SCREW_CLEAR, 4.2)
    return b


def facade_colours(c):
    layer = c ^ box(-1, L + 1, -1, H + 1, -1, me.DECO_T)
    ring = box(RING[0], L - RING[0], RING[0], H - RING[0], -1, 1) - \
        box(RING[1], L - RING[1], RING[1], H - RING[1], -2, 2)
    white = layer ^ ring
    return c - white, white


def internals():
    """purchased parts, as simple envelopes"""
    zc = CONN_Z
    btn = {"bezel": cyl(BTN_X, H / 2, -BEZEL_T, 0, BEZEL),
           "cap": cyl(BTN_X, H / 2, -BEZEL_T - CAP, -BEZEL_T, BEZEL - 9),
           "switch": cyl(BTN_X, H / 2, FACE, FACE + BTN_CLIPS[1], BTN_CLIPS[0]) +
                     cyl(BTN_X, H / 2, FACE, FACE + BTN_BODY[1], BTN_BODY[0])}
    return {
        **btn,
        "board": box(BOARD_X0, BOARD_X0 + BOARD[0], H / 2 - BOARD[1] / 2, H / 2 + BOARD[1] / 2, BOARD_Z[0], BOARD_Z[1]),
        "usb_plug": box(CONN_DEPTH + 1.5, BOARD_X0, H / 2 - 5.5, H / 2 + 5.5, BOARD_Z[0], BOARD_Z[0] + 6),
        "battery": box(BATT_X0, BATT_X0 + BATT[0], H / 2 - BATT[1] / 2, H / 2 + BATT[1] / 2, BATT_Z0, BATT_Z0 + BATT[2]),
        "connector": box(-0.1, CONN_REAL[2] - 0.1, H / 2 - CONN_REAL[1] / 2, H / 2 + CONN_REAL[1] / 2,
                         zc - CONN_REAL[0] / 2, zc + CONN_REAL[0] / 2),
        "magnets": union([cyl(x, y, T - 0.8 - MAG_T, T - 0.8, MAG_D) for x, y in MAG_POS]),
    }


def envelope():
    """what must fit in the bay: body, button collar and cap"""
    i = internals()
    return body() + i["bezel"] + i["cap"]


def checks():
    ok, rows = True, []
    def chk(name, good, detail):
        nonlocal ok
        ok &= bool(good)
        rows.append(("OK " if good else "FAIL", name, detail))
    F, B, I = front_shell(), back(), internals()
    chk("front shell / back", (F ^ B).volume() < 0.5, f"{(F ^ B).volume():.1f} mm3")
    printed = F + B
    names = list(I)
    for n in names:
        if n in ("bezel", "cap"):
            continue
        v = (I[n] ^ printed).volume()
        chk(f"{n} / printed parts", v < 0.5, f"{v:.1f} mm3")
    worst = max(((I[a] ^ I[b]).volume(), a, b) for k, a in enumerate(names) for b in names[k + 1:]
                if {a, b} not in ({"bezel", "cap"}, {"bezel", "switch"}, {"cap", "switch"}))
    chk("purchased parts / each other", worst[0] < 0.5, f"worst {worst[1]} / {worst[2]}: {worst[0]:.1f} mm3")
    aids = board_aids()
    grown = box(BOARD_X0 - 4, BOARD_X0 + BOARD[0] + 0.5, H / 2 - BOARD[1] / 2 - 0.9, H / 2 + BOARD[1] / 2 + 0.9, FACE, BOARD_Z[1])
    chk("board 4 mm longer and 1.8 mm wider than assumed / its stops", (grown ^ aids).volume() < 0.01, f"{(grown ^ aids).volume():.1f} mm3")
    strips = union([box(20.0, 20.0 + STRIP[0], *sorted((H / 2 + s * 19.9, H / 2 + s * 18.3)), FACE + 0.05, FACE + STRIP[1]) for s in (-1, 1)])
    parts = union([box(22.0, 61.0, *sorted((H / 2 + s * 18.3, H / 2 + s * 14.3)), STOP_Z + 0.2, FACE + STRIP[1]) for s in (-1, 1)])
    v = ((strips + parts) ^ (printed + union([I[n] for n in names]))).volume()
    chk("perfboard strips on edge, 4 mm parts / everything", v < 0.01, f"{v:.1f} mm3")
    skin = 0.8
    chk("magnets close to the back face", skin <= 0.8, f"{skin} mm of plastic")
    return ok, rows


if __name__ == "__main__":
    ok, rows = checks()
    w = max(len(r[1]) for r in rows)
    for s, n, d in rows:
        print(f"{s}  {n:{w}s}  {d}")
    sys.exit(0 if ok else 1)
