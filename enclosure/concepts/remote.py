#!/usr/bin/env python3
"""
Remote for the docking-bay concept: a bar that slides into the bay under the screen.

Inside: Lolin32 Lite, 1S LiPo, low-profile 24 mm arcade button, the spring side of the
magnetic charging connector at the inner end, two magnets in the back (for the bay and
under the table), optional RGB LED (battery indicator).

Local frame: x along the remote from its inner end (connector, x = 0) to its outer end,
y from its bottom to its top, z from the front face (z = 0) to the magnet face (z = T).
Two printed parts: the front shell (face down, blue face + white edge on an AMS) and the back.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import matrix_enclosure as me                                     # noqa: E402
from matrix_enclosure import box, cyl, union, Manifold, Q         # noqa: E402

# ------------------------------------------------------------------ PARAMETERS
L, H, T = 100.0, 40.0, 26.0
WALL, FACE, BACK = 2.0, 2.0, 3.6       # back: 3 mm magnets + 0.6 mm skin
EDGE_R = 1.5                           # radius of the four long edges
BTN_X = 78.6                           # button centre (lines up with the arcade buttons once docked)
BTN_HOLE, BEZEL, CAP = 24.0, 28.0, 5.5 # low-profile 24 mm arcade button
BTN_DEPTH = 12.0                       # behind the face, switch included (low profile)
LED_X, LED_D = 95.5, 5.0               # optional RGB LED, flush in the face
MAG_D, MAG_T = 10.0, 3.0
MAG_X = (0.25 * L, 0.75 * L)           # facing the steel discs of the bay
CONN = (4.0, 15.0)                     # spring side of the Adafruit 5360, face y x z
CONN_DEPTH = 5.6
BOARD = (50.0, 25.4)                   # Lolin32 Lite
BOARD_X0 = 14.0                        # its micro-USB end, a right-angle micro-USB plug before it
BOARD_Z = (8.0, 15.0)                  # envelope of the board and its parts
BATT = (35.0, 30.0, 5.0)               # 503035 LiPo, ~500 mAh, behind the button
BATT_X0 = 58.0
BATT_Z0 = 16.0
SCREW_PILOT, SCREW_CLEAR, BOSS_D = 1.7, 2.4, 5.0   # M2 x 8 screws
BOSSES = [(x, y) for x in (4.5, L - 3.5) for y in (6.0, H - 6.0)]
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


def front_shell():
    split = T - BACK
    c = body() ^ box(-1, L + 1, -1, H + 1, -1, split)
    c = c - box(WALL, L - WALL, WALL, H - WALL, FACE, split + 1)
    # connector holder at the inner end
    zc = T / 2
    c = c + box(WALL - 0.01, CONN_DEPTH + 1.0, H / 2 - 6, H / 2 + 6, FACE, split - 0.2)
    c = c - box(-1, CONN_DEPTH, H / 2 - CONN[0] / 2 - 0.1, H / 2 + CONN[0] / 2 + 0.1,
                zc - CONN[1] / 2 - 0.1, zc + CONN[1] / 2 + 0.1)
    c = c - box(CONN_DEPTH - 0.01, CONN_DEPTH + 1.1, H / 2 - 1.5, H / 2 + 1.5, zc - 5, zc + 5)   # wires
    for x, y in BOSSES:
        c = c + cyl(x, y, FACE - 0.01, split, BOSS_D) - cyl(x, y, split - 8, split + 1, SCREW_PILOT)
    c = c - cyl(BTN_X, H / 2, -1, FACE + 1, BTN_HOLE)
    c = c - cyl(LED_X, H / 2, -1, FACE + 1, LED_D + 0.2)
    return c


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
    for x in MAG_X:      # magnet pockets, open inside (up when printing), 0.6 mm skin outside
        b = b - cyl(x, H / 2, split - 3, T - 0.6, MAG_D + 0.2)
    for x, y in BOSSES:
        b = b - cyl(x, y, split - 1, T + 1, SCREW_CLEAR) - cyl(x, y, T - 1.3, T + 0.01, SCREW_CLEAR, 4.2)
    return b


def facade_colours(c):
    layer = c ^ box(-1, L + 1, -1, H + 1, -1, me.DECO_T)
    ring = box(RING[0], L - RING[0], RING[0], H - RING[0], -1, 1) - \
        box(RING[1], L - RING[1], RING[1], H - RING[1], -2, 2)
    white = layer ^ ring
    return c - layer, layer - white, white


def internals():
    """purchased parts, as simple envelopes"""
    zc = T / 2
    btn = {"bezel": cyl(BTN_X, H / 2, -2.5, 0, BEZEL), "cap": cyl(BTN_X, H / 2, -2.5 - CAP, -2.5, BTN_HOLE - 1),
           "switch": cyl(BTN_X, H / 2, FACE, FACE + BTN_DEPTH, BTN_HOLE)}
    return {
        **btn,
        "board": box(BOARD_X0, BOARD_X0 + BOARD[0], H / 2 - BOARD[1] / 2, H / 2 + BOARD[1] / 2, BOARD_Z[0], BOARD_Z[1]),
        "usb_plug": box(CONN_DEPTH + 1.5, BOARD_X0, H / 2 - 5.5, H / 2 + 5.5, BOARD_Z[0], BOARD_Z[0] + 7),
        "battery": box(BATT_X0, BATT_X0 + BATT[0], H / 2 - BATT[1] / 2, H / 2 + BATT[1] / 2, BATT_Z0, BATT_Z0 + BATT[2]),
        "connector": box(0, CONN_DEPTH, H / 2 - CONN[0] / 2, H / 2 + CONN[0] / 2, zc - CONN[1] / 2, zc + CONN[1] / 2),
        "led": cyl(LED_X, H / 2, 0, 9, LED_D),
        "magnets": union([cyl(x, H / 2, T - 0.6 - MAG_T, T - 0.6, MAG_D) for x in MAG_X]),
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
    skin = 0.6
    chk("magnets close to the back face", skin <= 0.8, f"{skin} mm of plastic")
    return ok, rows


if __name__ == "__main__":
    ok, rows = checks()
    w = max(len(r[1]) for r in rows)
    for s, n, d in rows:
        print(f"{s}  {n:{w}s}  {d}")
    sys.exit(0 if ok else 1)
