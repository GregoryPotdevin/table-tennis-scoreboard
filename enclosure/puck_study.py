#!/usr/bin/env python3
"""
STUDY, not ready to print: a flat scoreboard around a HUB75 P2 panel (64 x 64 pixels, 128 x 128 mm) and an ESP32
LOLIN32, with two small magnetic pucks as remotes. Docked, the pucks charge and are the scoreboard's own buttons.
Two places for the same puck: "low" = on the front, under the screen; "top" = lying on the top edge.
compact_study.py is the other layout looked at (bar-shaped remotes parked behind the screen).

Same frame as case.py: +x is on the LEFT seen from the front, y up, z towards the wall (0 = front face).
Usage: python3 puck_study.py [MESH_DIR]
"""
import os
import sys

import numpy as np

import compact_study as cp
import export as ex
import remote as rm
from matrix_enclosure import box, cyl, rrect, union

# ------------------------------------------------------------------ PUCK (own frame: centre at 0, 0; z = 0 button side, P_T magnets)
# Under the table the puck sticks to two metal bars that run along it: the connector is on the centre line, between the
# bars, and the magnets are 24 mm apart, as on the remotes of version 1.
PL, PW, P_T, P_R = 62.0, 35.0, 18.0, 5.0
P_WALL, P_BACK, P_FACE, P_CAP = 1.3, 1.2, 2.0, 2.5    # the whole face is the button (a cap over the switch)
POGO_X = 3.6                            # connector centre along the puck, past the battery
P_IN = {                                # ASSUMED sizes: measure the real parts
    "switch": box(-7.5, 7.5, -7.5, 7.5, P_FACE, P_FACE + 8.5),                  # low-profile key switch, in the middle
    "board": box(7.7, 28.7, -8.9, 8.9, P_FACE + 1, P_FACE + 8.5),               # XIAO ESP32-C3: 21 x 17.8, USB-C at the end
    "battery": box(-28.6, -8.6, -15, 15, 11.0, 16.3),                          # LiPo 502030: 5 x 20 x 30 mm, ~250 mAh
    "pogo": box(POGO_X - 11.7, POGO_X + 11.7, -2, 2, P_T - 3.9, P_T),                        # the same 4-pin magnetic connector
    "magnets": union([cyl(x, sy * rm.MAG_GAP / 2, P_T - 3.1, P_T - 1.2, 8) for x in (-3.5, 24.0) for sy in (-1, 1)]),
}
# ------------------------------------------------------------------ CASE
WALL, LIP, BACK_T, W = cp.WALL, cp.LIP, cp.BACK_T, cp.W
CLR, FLOOR = 0.6, 2.4
DOCK_T = 5.8                                    # connector half of the case, 3.9 mm, and its solder joints
PX = 1.2 + CLR + PL / 2
LOW, TOP = "low", "top"
REC = {LOW: 7.5, TOP: 4.0}                      # recess depth
CHIN = {LOW: PW + 2 * CLR + 4.4, TOP: WALL}     # below the screen
ROOF = {LOW: WALL, TOP: 8.8}                    # above the screen; top: tray, connectors and their wires
D = {LOW: cp.Z_BACK + cp.PLUG_T, TOP: PW + .4 - BACK_T}      # top: as deep as the puck; the LOLIN32 is behind the panel
H = {o: CHIN[o] + cp.POCKET + ROOF[o] for o in (LOW, TOP)}


def ys(o):
    return CHIN[o] + cp.POCKET / 2


def puck(z0=0.0, z1=P_T, inset=0.0, grow=0.0):
    e = grow - inset
    m = rrect(PL + 2 * e, PW + 2 * e, P_R + e).extrude(z1 - z0).translate((0, 0, z0))
    return m if grow or inset else m - cyl(-20, 0, P_T - .9, P_T + 1, 4.4)      # dimple of the locating pin


def cap(edge=2.4):
    """the button: a hollow cap with a rounded edge, 1 mm inside the puck's outline"""
    a = np.linspace(0, np.pi / 2, 9)
    m = union([puck(edge * (1 - np.sin(q)), P_CAP + .6, inset=1.0 + edge * (1 - np.cos(q))) for q in a])
    return m - puck(1.6, P_CAP + 1, inset=2.6)


def shell():
    """white base: walls and the plate that holds the switch"""
    s = puck(P_CAP + .7, P_T - P_BACK - .05) - puck(0, P_T, inset=P_WALL)
    plate = box(-PL / 2 + 1, 7.6, -PW / 2 + 1, PW / 2 - 1, 5.6, 6.8) - box(-7.6, 7.6, -7.6, 7.6, 0, 20)
    s = s + (plate ^ puck(0, P_T, inset=.5))
    return s - box(28, 40, -4.8, 4.8, 3.8, 8.0)                     # USB-C of the board, at the end


def lid():
    m = puck(P_T - P_BACK, P_T) - box(POGO_X - 11.8, POGO_X + 11.8, -2.1, 2.1, 0, P_T + 1)
    return m


def dock(o, k, m, out=0.0):
    """docked on side k (+1: left seen from the front), or pulled out; the same way round on both sides"""
    if o == LOW:
        return m.translate((k * PX, (CHIN[o] + 1) / 2, REC[o] - P_T - out))
    return m.rotate((90, 0, 0)).translate((k * PX, H[o] - REC[o] + P_T + out, (D[o] + BACK_T) / 2))


def body(o):
    h, d = H[o], D[o]
    ol = rrect(W, h, 5).translate((0, h / 2))
    b = ol.extrude(d)
    if o == LOW:
        c = CHIN[o]
        b = b - rrect(W - 2 * WALL, c - WALL - 1.2, 3).translate((0, WALL + (c - WALL - 1.2) / 2)).extrude(d).translate((0, 0, 2.0))
    else:
        b = b + (ol.extrude(d + BACK_T) ^ box(-W, W, h - ROOF[o], h, 0, 99))        # the tray of the pucks, full depth
    y = ys(o)
    b = b - rrect(cp.POCKET, cp.POCKET, .8).translate((0, y)).extrude(d - LIP + (5 if o == LOW else 0)).translate((0, 0, LIP))
    b = b - rrect(cp.WINDOW, cp.WINDOW, .5).translate((0, y)).extrude(9).translate((0, 0, -1))
    if o == LOW:
        b = b - box(-60, 60, CHIN[o] - 3, CHIN[o] + .5, cp.Z_BACK, d + 1)           # wires, behind the panel
    for k in (-1, 1):
        if o == LOW:
            r = rrect(PL + 2 * CLR + 3, PW + 2 * CLR + 3, P_R + 2).translate((k * PX, (CHIN[o] + 1) / 2)).extrude(REC[o] + FLOOR)
            b = b + (r ^ ol.extrude(d))
        if o == LOW:
            b = b - dock(o, k, puck(0, P_T, grow=CLR))
        else:                       # open at the front and at the back: the puck is flush, held by the ends, pins and magnets
            b = b - dock(o, k, box(-PL / 2 - CLR, PL / 2 + CLR, -30, 30, 0, P_T))
        b = b - dock(o, k, box(POGO_X - 11.9, POGO_X + 11.9, -2.2, 2.2, P_T - 1, P_T + DOCK_T + (9 if o == LOW else .1)))
        if o == TOP:
            b = b - dock(o, k, box(POGO_X - 6, POGO_X + 6, 2, 13.5, P_T + 3.6, P_T + DOCK_T + .1))        # wires, to behind the panel
        b = b + dock(o, k, cyl(-20, 0, P_T - .7, P_T + .1, 4))      # locating pin
        x, z = k * 14, d - 9
        b = b - box(x - 3, x + 3, -1, WALL + 1, z - 3, z + 3)                       # undo, reset: under the case
    return b - box(-5.5, 5.5, -1, WALL + 1, d - 8, d - 2)                           # USB-C, below


def back(o):
    h = H[o]
    b = rrect(W, h, 5).translate((0, h / 2)).extrude(BACK_T).translate((0, 0, D[o]))
    if o == TOP:
        b = b - box(-W, W, h - ROOF[o], h + 9, 0, 99)
    for s in (-1, 1):
        y = h - 45
        b = b - cyl(s * 45, y, 0, 99, 9) - box(s * 45 - 2.25, s * 45 + 2.25, y, y + 10, 0, 99)
    return b


def parts(o):
    s, y, d = cp.SHEET[0] / 2, ys(o), D[o]
    p = {"sheet": box(-s, s, y - s, y + s, LIP, cp.Z_PAN),
         "panel": box(-64, 64, y - 64, y + 64, cp.Z_PAN + .02, cp.Z_BACK),
         "plugs": union([box(x - w / 2, x + w / 2, y - 68 + q - e / 2, y - 68 + q + e / 2, cp.Z_BACK, cp.Z_BACK + cp.PLUG_T - .3) for x, q, w, e in cp.PLUGS]),
         "usb": box(-6, 6, WALL + .1, WALL + 12, d - 8, d - 1),
         "mini": union([box(k * 14 - 2.8, k * 14 + 2.8, -.8, WALL + 6, d - 11.8, d - 6.2) for k in (-1, 1)]),
         "dock_pogo": union([dock(o, k, box(POGO_X - 11.7, POGO_X + 11.7, -2, 2, P_T + .05, P_T + DOCK_T)) for k in (-1, 1)])}
    lo = 20.0
    p["lolin"] = box(-62, -14, lo, lo + cp.LOLIN[1], d - cp.LOLIN[2], d - .1) if o == TOP else box(17, 65, 8, 8 + cp.LOLIN[1], d - cp.LOLIN[2], d - .1)
    p["power"] = box(20, 58, 12, 38, d - 12, d - .5) if o == TOP else box(-58, -20, 8, 33, d - 12, d - .5)
    return p


def check(o):
    ok = True
    def t(name, v):
        nonlocal ok
        ok &= v < .1
        print("OK  " if v < .1 else "FAIL", o, name, f"{v:.2f} mm3")
    items = {"body": body(o), "back": back(o), **parts(o), "puck left": dock(o, 1, puck()), "puck right": dock(o, -1, puck())}
    k = list(items)
    worst = 0
    for i, a in enumerate(k):
        for q in k[i + 1:]:
            v = (items[a] ^ items[q]).volume()
            worst = max(worst, v)
            if v >= .1:
                t(f"{a} / {q}", v)
    t("no two parts touch, worst", worst)
    rest = union([m for n, m in items.items() if not n.startswith("puck")])
    t("pucks clip in and out", max((rest ^ dock(o, s, puck(), q)).volume() for s in (-1, 1) for q in range(0, 40, 2)))
    for n in ("body", "back"):
        g = len(items[n].decompose())
        ok &= g == 1
        print("OK  " if g == 1 else "FAIL", o, n, "in one piece", f"{items[n].volume() / 1000:.0f} cm3")
    bb = union([items["puck left"], items["body"], items["back"]]).bounding_box()
    print(f"{o}: case {W:.1f} x {H[o]:.1f} x {D[o] + BACK_T:.1f} mm; with the pucks {bb[3] - -W / 2:.1f} x {bb[4] - 0:.1f} x {bb[5] - bb[2]:.1f}; screen centre y {ys(o):.2f}")
    return ok


def check_puck():
    ok = True
    inside = puck(P_FACE - .01, P_T - P_BACK, inset=P_WALL) + box(POGO_X - 11.8, POGO_X + 11.8, -2.1, 2.1, 5, P_T + 1)
    n = list(P_IN)
    res = [(f"{a} inside", (P_IN[a] - inside).volume()) for a in n] + \
          [(f"{a} / {q}", (P_IN[a] ^ P_IN[q]).volume()) for i, a in enumerate(n) for q in n[i + 1:]]
    case = shell() + lid()
    res += [(f"{a} / shell, lid", (P_IN[a] ^ case).volume()) for a in n] + [("cap / shell", (cap() ^ case).volume())]
    for a, v in res:
        if v >= .1:
            ok = False
            print("FAIL puck", a, f"{v:.2f} mm3")
    print("OK  " if ok else "FAIL", f"puck {PL:.0f} x {PW:.0f} x {P_T:.0f} mm, {puck().volume() / 1000:.0f} cm3 (v1 remote {rm.body().volume() / 1000:.0f} cm3)")
    return ok


if __name__ == "__main__":
    good = all([check_puck(), check(LOW), check(TOP)])
    if len(sys.argv) > 1:
        for o in (LOW, TOP):
            d = os.path.join(sys.argv[1], o)
            os.makedirs(d, exist_ok=True)
            out = {"body": body(o), "back": back(o), **{n: m for n, m in parts(o).items() if n != "sheet"}}
            for n, s in (("L", 1), ("R", -1)):
                out["base" + n], out["cap" + n] = dock(o, s, puck(P_CAP + .4)), dock(o, s, cap())
                for q, m in P_IN.items():
                    out[q + n] = dock(o, s, m)
            for n, m in out.items():
                ex.write_json_mesh(m, os.path.join(d, n + ".json"))
        d = os.path.join(sys.argv[1], "puck")
        os.makedirs(d, exist_ok=True)
        for n, m in {"cap": cap(), "shell": shell(), "lid": lid(), **P_IN}.items():
            ex.write_json_mesh(m.rotate((90, 0, 0)).translate((0, P_T, 0)), os.path.join(d, n + ".json"))
    sys.exit(not good)
