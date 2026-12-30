#!/usr/bin/env python3
"""
STUDY, not ready to print: a case as small as its screen, around a HUB75 P2 panel (64 x 64 pixels, 128 x 128 mm)
driven by an ESP32 LOLIN32. The two remotes, thinner than in remote.py thanks to a flat switch, park BEHIND the screen, one above the other:
the lower one slides in from the left, the upper one from the right. Arcade buttons on the top edge, behind the screen.

Same frame as case.py: +x is on the LEFT seen from the front, y up, z towards the wall (0 = front face).
Usage: python3 compact_study.py [MESH_DIR]     checks, and the meshes of the study's web page
"""
import os
import sys

import numpy as np

import case as cs
import export as ex
import remote as rm
from matrix_enclosure import box, cyl, rrect, union, Manifold

# ------------------------------------------------------------------ PURCHASED PARTS
PANEL = 128.0                   # from the datasheet
PANEL_T = 15.0                  # ASSUMED: panel with its plastic frame; measure
PLUG_T = 9.0                    # ASSUMED: ribbon and power plugs behind the panel; measure
PLUGS = [(48, 70, 12, 28), (0, 64, 16, 12)]     # ASSUMED: centre x, y and size of the used HUB75 input and of the power plug
SHEET = (131.0, 2.0)            # clear smoked acrylic
LOLIN = (48.0, 25.4, 13.0)      # board with its plugs
USB = (12.0, 12.0, 7.0)
ARC = dict(hole=24.0, clips=(27.0, 10.0), body=(22.0, 32.0), bezel=27.5)    # ASSUMED: 24 mm arcade button

# ------------------------------------------------------------------ THIN REMOTE
# same board, battery (under the board), pogo connector and magnets as remote.py; the 30 mm arcade button (26 mm deep) is
# replaced by a low-profile keyboard switch (Kailh Choc type, ASSUMED 5.5 mm behind its plate) under a printed cap with a LED
RL, RH, RT, REDGE = 96.0, 40.0, 20.0, 1.5
CAP_D, CAP_T, KEY_DEPTH = 24.0, 3.0, 9.0          # cap: diameter, height above the face; switch, socket and wires
KEY_X = RL - RH / 2
R_FACE, R_BACK = 2.0, 2.8
R_BOARD = (2.2, 9.2)                              # LOLIN32 and its right-angle USB-C plug, 7 mm as in remote.py
R_BATT = (9.7, 15.7)                              # 6 mm assumed; 1.5 mm left for swelling, up to the back
R_CONN_Z = R_FACE + 13.2 / 2 + 0.6

# ------------------------------------------------------------------ CASE
WALL, LIP, BACK_T, CLR, SEP = 2.4, 1.0, 3.0, 0.5, 2.0
POCKET = SHEET[0] + 0.6
W = H = POCKET + 2 * WALL
WINDOW = PANEL + 0.6
Z_PAN = LIP + SHEET[1]
Z_BACK = Z_PAN + PANEL_T                # back of the panel
Z_REM = Z_BACK + PLUG_T                 # front of the remotes; their buttons stand in the gap
D = Z_REM + RT + 2 * CLR              # inner face of the back plate
BAY_H = RH + 2 * CLR
BAYS = [(1, WALL), (-1, WALL + BAY_H + SEP)]     # side it opens on, bottom
TOP0 = WALL + 2 * (BAY_H + SEP)         # bottom of the strip of the buttons
ARC_X, ARC_Z = 48.0, (Z_BACK + D) / 2
MINI_X, MINI_Z = 11.0, Z_BACK + 9.0
CUT_Z = Z_REM - CAP_T - CLR


def remote_at(k, out=0.0, m=None):
    """remote k in its bay, pulled out by `out`; buttons towards the screen"""
    s, y0 = BAYS[k]
    m = envelope() if m is None else m
    if s < 0:
        m = m.rotate((0, 0, 180)).translate((0, RH, 0))
    return m.translate((s * (W / 2 - RL + out), y0 + CLR, Z_REM + CLR))


def remote_body():
    return rm.rbar(0, RL, 0, RH, 0, RT, REDGE)


def cap():
    return cyl(KEY_X, RH / 2, -CAP_T, 0.1, CAP_D)


def envelope():
    return remote_body() + cap()


def remote_inside():
    """what the thin remote holds, in its own frame"""
    y = RH / 2
    return {"board": box(rm.BOARD_X0 - 8, rm.BOARD_X0 + rm.BOARD[0], y - 12.7, y + 12.7, *R_BOARD),
            "battery": box(rm.BATT_X0, rm.BATT_X0 + rm.BATT[0], y - rm.BATT[1] / 2, y + rm.BATT[1] / 2, *R_BATT),
            "switch": box(KEY_X - 9, KEY_X + 9, y - 9, y + 9, R_FACE, R_FACE + KEY_DEPTH),
            "connector": box(0, rm.CONN_DEPTH + 1.0, y - 2.3, y + 2.3, R_FACE + 1, RT - R_BACK - .2),
            "magnets": union([cyl(x, y + s * rm.MAG_GAP / 2, RT - 2.75, RT - .8, 8) for x in rm.MAG_X for s in (-1, 1)])}


def shape(w, r):
    return rrect(w, w, r).translate((0, H / 2))


def body():
    b = shape(W, 5).extrude(D) - shape(POCKET, .8).extrude(D).translate((0, 0, LIP)) - shape(WINDOW, .5).extrude(9).translate((0, 0, -1))
    # stops: the panel is pushed against the sheet, screwed from behind on two bars of the chassis
    for s, y0 in BAYS:
        zs = Z_REM
        b = b - box(s * (W / 2 - WALL - 1), s * (W / 2 + 1), y0, y0 + BAY_H, zs, D + 1)
        ym = y0 + BAY_H / 2                         # slot of the remote's button
        b = b - box(s * (W / 2 - WALL - 1), s * (W / 2 + 1), ym - CAP_D / 2 - .7, ym + CAP_D / 2 + .7, CUT_Z, D + 1)
    for sx in (-1, 1):
        b = b - cs.ycyl(sx * ARC_X, ARC_Z, H - WALL - 1, H + 1, ARC["hole"]) - cs.ycyl(sx * MINI_X, MINI_Z, H - WALL - 1, H + 1, 12)
    return b - box(-55 - 5.5, -55 + 5.5, -1, WALL + 1, D - 12, D - 5)       # USB-C, under the case, right seen from the front


def chassis():
    """shelves of the bays and connector blocks, one piece with the back plate"""
    c = shape(W, 5).extrude(BACK_T).translate((0, 0, D))
    i = POCKET / 2 - .3
    for y in (WALL + BAY_H, WALL + 2 * BAY_H + SEP):
        c = c + box(-i, i, y, y + SEP, Z_REM, D + .1)
    for s, y0 in BAYS:                              # wall at the inner end, with the magnetic connector
        x1 = W / 2 - RL - CLR
        w = box(s * (x1 - 7.5), s * x1, y0 + .3 if y0 < 5 else y0 - .1, y0 + BAY_H + .1, Z_REM, D + .1)
        zc, ym = Z_REM + CLR + RT / 2, y0 + BAY_H / 2
        c = c + (w - box(s * (x1 - 6), s * (x1 + 1), ym - 2.25, ym + 2.25, zc - 12, zc + 12) - box(s * (x1 - 8), s * x1, ym - 1.8, ym + 1.8, zc - 5, zc + 5))
    for sx in (-1, 1):                              # wall keyholes
        c = c - cyl(sx * 45, TOP0 + 12, D - 1, D + 9, 9) - box(sx * 45 - 2.25, sx * 45 + 2.25, TOP0 + 12, TOP0 + 22, D - 1, D + 9)
    return c


def parts():
    p = {"sheet": box(-SHEET[0] / 2, SHEET[0] / 2, H / 2 - SHEET[0] / 2, H / 2 + SHEET[0] / 2, LIP, Z_PAN),
         "panel": box(-PANEL / 2, PANEL / 2, H / 2 - PANEL / 2, H / 2 + PANEL / 2, Z_PAN + .02, Z_BACK),
         "plugs": union([box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, Z_BACK, Z_BACK + PLUG_T - .5) for x, y, w, h in PLUGS]),
         "lolin": box(-24, 24, TOP0 + 2, TOP0 + 2 + LOLIN[1], D - LOLIN[2] - 1, D - 1),
         "usb": box(-55 - 6, -55 + 6, WALL + .1, WALL + 12, D - 12, D - 5),
         "power": box(-64, -38, 16, 42, D - 22, D - 1)}
    at = lambda sx, m: m.translate((sx * ARC_X, 0, 0))
    hb = H - WALL
    p["arcade"] = union([at(s, cs.ycyl(0, ARC_Z, hb - ARC["clips"][1], hb - .02, ARC["clips"][0]) + cs.ycyl(0, ARC_Z, hb - ARC["body"][1], hb - .02, ARC["body"][0]))
                         + at(s, cs.ycyl(0, ARC_Z, hb - .1, H + .1, 23.5) + cs.ycyl(0, ARC_Z, H, H + 2.5, ARC["bezel"]) + cs.ycyl(0, ARC_Z, H + 2.4, H + 7, 19)) for s in (-1, 1)])
    p["mini"] = union([cs.ycyl(s * MINI_X, MINI_Z, hb - 31, H, 11.8) + cs.ycyl(s * MINI_X, MINI_Z, hb - 3, hb - .02, 16) + cs.ycyl(s * MINI_X, MINI_Z, H, H + 3, 14) for s in (-1, 1)])
    return p


def check():
    b, c, p = body(), chassis(), parts()
    ok = True
    def t(name, v):
        nonlocal ok
        ok &= v < .1
        print("OK  " if v < .1 else "FAIL", name, f"{v:.2f} mm3")
    items = {"body": b, "chassis": c, **p, "remote 1": remote_at(0), "remote 2": remote_at(1)}
    k = list(items)
    for i, a in enumerate(k):
        for q in k[i + 1:]:
            v = (items[a] ^ items[q]).volume()
            if v >= .1:
                t(f"{a} / {q}", v)
    rest = b + c + union(list(p.values()))
    for i in (0, 1):
        t(f"remote {i + 1} slides in and out", max(((rest + remote_at(1 - i)) ^ remote_at(i, o)).volume() for o in range(0, 110, 4)))
    ins = remote_inside()
    hollow = box(1.9, RL - 1.9, 1.9, RH - 1.9, R_FACE - .01, RT - .79) + box(-.01, 8, 13, 27, 2, RT - R_BACK)
    v = max((m - hollow).volume() for m in ins.values())
    t("thin remote: board, battery, switch, connector, magnets inside", v)
    kk = list(ins)
    t("thin remote: they do not touch each other", max((ins[a] ^ ins[q]).volume() for i, a in enumerate(kk) for q in kk[i + 1:]))
    for n, m in (("body", b), ("chassis", c)):
        g = len(m.decompose())
        ok &= g == 1
        print("OK  " if g == 1 else "FAIL", n, "in one piece", f"{m.volume() / 1000:.0f} cm3")
    print(f"thin remote {RL:.0f} x {RH:.0f} x {RT:.0f} mm (version 1: {rm.L:.0f} x {rm.H:.0f} x {rm.T:.0f}); case {W:.1f} x {H:.1f} x {D + BACK_T:.1f} mm, border {(W - PANEL) / 2:.1f} mm; version 1: {cs.W} x {cs.H} x {cs.D + cs.BACK_T + cs.FACADE_T:.1f}")
    return ok


if __name__ == "__main__":
    good = check()
    if len(sys.argv) > 1:
        d = sys.argv[1]
        os.makedirs(d, exist_ok=True)
        for n, m in {"body": body(), "chassis": chassis(), **parts()}.items():
            ex.write_json_mesh(m, os.path.join(d, n + ".json"))
        for i in (0, 1):
            ex.write_json_mesh(remote_at(i, m=remote_body()), os.path.join(d, f"remote{i}.json"))
            ex.write_json_mesh(remote_at(i, m=cap()), os.path.join(d, f"cap{i}.json"))
    sys.exit(not good)
