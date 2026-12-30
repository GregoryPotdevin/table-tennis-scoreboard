#!/usr/bin/env python3
"""
STUDY, not ready to print: a flat scoreboard around a HUB75 P2 panel (64 x 64 pixels, 128 x 128 mm) and an ESP32
LOLIN32, with two small magnetic pucks as remotes. Docked, the pucks charge and are the scoreboard's own buttons.
Two places for the same puck: "low" = on the front, under the screen; "top" = lying on the top edge.
compact_study.py is the other layout looked at (bar-shaped remotes parked behind the screen).

Same frame as case.py: +x is on the LEFT seen from the front, y up, z towards the wall (0 = front face).
PUCK=radio: the cheaper puck, a bare 433 MHz transmitter and a coin cell; no contacts, no charging, the same cap and switches.
Usage: python3 puck_study.py [MESH_DIR [PRINT_DIR]]   PRINT_DIR gets the four parts of one puck, laid flat, as a trial print
"""
import os
import sys

import numpy as np

import compact_study as cp
import export as ex
import remote as rm
from manifold3d import JoinType, Manifold
from matrix_enclosure import box, cyl, rrect, union

# ------------------------------------------------------------------ PUCK (own frame: centre at 0, 0; z = 0 button side, P_T magnets)
# Under the table the puck sticks to two metal bars that run along it: the connector is on the centre line, between the
# bars, and the magnets are 24 mm apart, as on the remotes of version 1.
# A sandwich: the plate carries the two switches and the board, the lid carries the battery, the magnets and the connector;
# three screws pull the plate and the lid together and pinch the shell between them. The cap clips on the two switches.
RADIO = os.environ.get("PUCK") == "radio"
PL, PW, P_T, P_R = 62.0, 35.0, 15.5 if RADIO else 18.0, 5.0
P_BACK, TRAVEL = 1.2, 3.0
W_UP, W_LOW, RIM = 1.6, 1.0, 3.4        # wall above and below the plate; the shell starts RIM below the top of the cap
CAP_T, CAP_IN, CAP_W, SKIRT = 1.6, 1.9, 1.2, 4.2        # top of the cap, its inset, its wall, how deep the wall goes
PLATE, PLATE_T = CAP_T + 5.8, 1.3       # a Choc V1 switch stands 5.8 above its plate, 2.2 below (8 mm in all)
SW_X, POGO_X, MAG_X = 18.0, 17.9, 22.0
SCREWS = [(-27.3, 0.0), (12.0, 13.0), (12.0, -13.0)]    # M2 x 6, from the back
BY = 14.0                               # board edge on the USB-C side; the USB-C is in the long side of the puck
Z_BO = PLATE + PLATE_T                  # the board is stuck under the plate, its parts look up through a window


def switch(x):                          # both turned so that no pin is above the battery. Kailh Choc V1: 15 x 15, pegs cut flush, pins cut at 1.4 mm
    return union([box(x - 7.5, x + 7.5, -7.5, 7.5, PLATE - 2.6, PLATE), box(x - 6.9, x + 6.9, -6.9, 6.9, PLATE - .01, PLATE + 2.2),
                  box(x - 5, x + 5, -2.8, 2.8, CAP_T + .02, PLATE - 2.5),
                  cyl(x, -5.9, PLATE + 2.1, PLATE + 3.6, 1.2), cyl(x + (5 if x > 0 else -5), -3.8, PLATE + 2.1, PLATE + 3.6, 1.2)]) - prongs(x, .05)


def prongs(x, g=0.0):                   # the two legs that go into the stem: ASSUMED 3 x 1.2 mm, 5.7 mm apart
    return union([box(x + s * 2.85 - .6 - g, x + s * 2.85 + .6 + g, -1.5 - g, 1.5 + g, CAP_T - .3, CAP_T + 2.8 + g) for s in (-1, 1)])


P_IN = {                                # ASSUMED sizes: measure the real parts
    "switch": switch(-SW_X) + switch(SW_X),
    "board": union([box(-8.9, 8.9, BY - 21, BY, Z_BO + .05, Z_BO + 1.05), box(-4.5, 4.5, BY - 5.8, BY + 1.5, Z_BO - 3.2, Z_BO + .1),      # XIAO ESP32-C6
                    box(-6, 6, BY - 19, BY - 7, Z_BO - 1.8, Z_BO + .1)]),
    "battery": box(-14.3, 5.7, -15, 15, 11.3, 16.6),                          # LiPo 502030: 5 x 20 x 30 mm, ~250 mAh
    "pogo": box(POGO_X - 11.7, POGO_X + 11.7, -2, 2, P_T - 3.9, P_T),         # flat half of the 4-pin magnetic connector
    "magnets": union([cyl(sx * MAG_X, sy * rm.MAG_GAP / 2, P_T - 3.1, P_T - 1.2, 8) for sx in (-1, 1) for sy in (-1, 1)]),
}
def wire(pts, d=1.0, length=None):
    """an insulated wire through the points, cut at `length`"""
    if length:
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            s = float(np.linalg.norm(np.subtract(b, a)))
            if s >= length:
                out.append(tuple(np.add(a, np.multiply(np.subtract(b, a), length / s))))
                length = 0
                break
            out.append(b)
            length -= s
        assert length == 0, f"the path is {length:.0f} mm too short"
        pts = out
    ball = Manifold.sphere(d / 2, 10)
    return union([Manifold.batch_hull([ball.translate(a), ball.translate(b)]) for a, b in zip(pts, pts[1:])])


ANT = 173.0                             # a quarter of the wavelength at 433.92 MHz
if RADIO:                               # sizes from shop listings, which disagree: measure
    P_IN = {"switch": P_IN["switch"], "magnets": P_IN["magnets"],
            "radio": box(-6.2, 6.2, -14.1, 14.1, 7.82, 8.82),                     # EV1527 transmitter 28.2 x 12.4, 3.5 with its parts
            "chips": union([box(-2.5, 2.5, -8, -4, 5.8, 7.8), cyl(0, 4, 4.9, 7.8, 9), box(-5, -2, -1.5, .5, 6.4, 7.8), box(2, 5, -1.5, .5, 6.4, 7.8),
                            cyl(-3.4, 11, 5.2, 7.8, 3)]),
            "holder": (cyl(0, 0, 8.9, 14.1, 22) - cyl(0, 0, 0, 12.75, 20.3) - box(-7, 7, -12, -5, 0, 12.75)) + box(-2.5, 2.5, 6, 10.5, 8.9, 9.4),     # CR2032 holder, glued on the lid
            "cell": cyl(0, 0, 9.5, 12.7, 20),
            "wire_key": wire([(18, -5.9, 11.3), (15.5, -8.5, 10), (10.2, -10, 9.6), (4, -12.2, 9.2), (-4, -12.2, 9.2), (-10, -10.2, 9.6), (-15.5, -8.2, 10), (-18, -5.9, 11.3)]),
            "wire_com": wire([(23, -3.8, 11.3), (23, -7, 11.5), (18, -9.3, 11.8), (10.4, -10.2, 11.2), (4, -13.7, 10.8), (-4, -13.7, 10.8), (-10, -11, 11.2), (-18, -8.6, 11.8), (-22, -6.4, 11.5), (-23, -3.8, 11.3)])
            + wire([(0, -13.7, 10.8), (0, -13.7, 8.5)]),
            "wire_pos": wire([(-4, 10.4, 13.4), (-4, 12.8, 12.8), (-4, 13.2, 8.8)]),
            "wire_neg": wire([(1.5, 10.6, 13.4), (1.5, 12.8, 12.8), (1.5, 13.2, 8.8)]),
            "antenna": wire([(5.2, 13.3, 8.9), (7.5, 15.8, 9.6), (25.7, 15.8, 9.6), (28, 14.8, 9.6), (28.9, 12.6, 9.6), (28.9, -12.6, 9.6), (28, -14.8, 9.6), (25.7, -15.8, 9.6),
                             (-25.7, -15.8, 9.6), (-28, -14.8, 9.6), (-28.9, -12.6, 9.6), (-28.9, -4.2, 9.6), (-24.3, -3.2, 12.2), (-24.3, 3.2, 12.2), (-28.9, 4.2, 9.6),
                             (-28.9, 12.6, 9.6), (-28, 14.8, 9.6), (-25.7, 15.8, 9.6), (4, 15.8, 9.6)], .8, ANT)}
ON_PLATE = ("switch", "board", "radio", "chips", "wire_key", "wire_com", "antenna")
FREE = ("wire_pos", "wire_neg")         # the slack of the battery wires: they follow the lid when it opens
SOLDERED = {frozenset(q) for q in [("wire_key", "switch"), ("wire_com", "switch"), ("wire_com", "radio"), ("wire_key", "radio"), ("wire_pos", "holder"), ("wire_neg", "holder"),
                                   ("wire_pos", "radio"), ("wire_neg", "radio"), ("antenna", "radio")]}
# ------------------------------------------------------------------ CASE
WALL, LIP, BACK_T, W = cp.WALL, cp.LIP, cp.BACK_T, cp.W
CLR, FLOOR = 0.6, 2.4
DOCK_T = 5.8                                    # connector half of the case, 3.9 mm, and its solder joints
PX = 1.2 + CLR + PL / 2
LOW, TOP = "low", "top"
REC = {LOW: 7.5, TOP: 4.0}                      # recess depth
CHIN = {LOW: PW + 2 * CLR + 4.4, TOP: WALL}     # below the screen
ROOF = {LOW: WALL, TOP: 6.2 if RADIO else 8.8}                    # above the screen; top: tray, connectors and their wires
D = {LOW: cp.Z_BACK + cp.PLUG_T, TOP: PW + .4 - BACK_T}      # top: as deep as the puck; the LOLIN32 is behind the panel
H = {o: CHIN[o] + cp.POCKET + ROOF[o] for o in (LOW, TOP)}


def ys(o):
    return CHIN[o] + cp.POCKET / 2


def puck(z0=0.0, z1=P_T, inset=0.0, grow=0.0):
    e = grow - inset
    m = rrect(PL + 2 * e, PW + 2 * e, P_R + e).extrude(z1 - z0).translate((0, 0, z0))
    return m if grow or inset else m - cyl(-20, 0, P_T - .9, P_T + 1, 4.4)      # dimple of the locating pin


def cap(edge=2.4, press=0.0):
    """the button: a hollow cap with a rounded edge that slides inside the shell and clips on both switches"""
    a = np.linspace(0, np.pi / 2, 9)
    m = union([puck(edge * (1 - np.sin(q)), SKIRT, inset=CAP_IN + edge * (1 - np.cos(q))) for q in a])
    m = m - puck(CAP_T, SKIRT + 1, inset=CAP_IN + CAP_W) 
    if not RADIO:
        m = m - box(-5.2, 5.2, 10, 20, CAP_T + .1, 9)       # room for the USB-C when pressed
    return (m + prongs(-SW_X) + prongs(SW_X)).translate((0, 0, press))


def shell():
    """a plain tube; the step inside, at PLATE, is what the plate leans on"""
    s = puck(RIM, P_T - P_BACK - .05) - puck(0, PLATE - .05, inset=W_UP) - puck(PLATE - .06, P_T, inset=W_LOW)
    if RADIO:
        return s
    zc = Z_BO - 1.6
    return s - box(-4.9, 4.9, 10, 20, zc - 1.95, zc + 1.95) - box(-6.2, 6.2, PW / 2 - .8, 20, zc - 3.2, zc + 3.2)


def plate():
    """everything but the battery is mounted on it, flat on the bench"""
    m = puck(PLATE, Z_BO, inset=W_LOW + .15)
    m = m - union([box(x - 7.0, x + 7.0, -7.0, 7.0, 0, 20) for x in (-SW_X, SW_X)]) - (box(-6.5, 6.5, -12.9, 12.9, 0, 20) + box(-6.5, 6.5, -14.4, 14.4, PLATE + .4, 20) if RADIO else box(-7.4, 7.4, BY - 20, 20, 0, 20))
    if not RADIO:
        m = m + union([box(s * 9.6 - .5, s * 9.6 + .5, BY - 12, BY - 1, Z_BO - .1, Z_BO + 1.4) for s in (-1, 1)])        # board guides
    m = m + union([cyl(x, y, Z_BO - .1, P_T - P_BACK - .1, 4.6) for x, y in SCREWS])
    return m - union([cyl(x, y, Z_BO + 1.5, P_T, 1.6) for x, y in SCREWS])


def lid(dots=1):
    """dots: engraved on the back, one for the left puck and two for the right one; both pucks are white"""
    m = puck(P_T - P_BACK, P_T)
    m = m + union([cyl(sx * MAG_X, sy * rm.MAG_GAP / 2, P_T - 2.6, P_T - 1.1, 10) for sx in (-1, 1) for sy in (-1, 1)])
    m = m ^ (puck(P_T - P_BACK, P_T) + puck(0, P_T - P_BACK + .1, inset=W_LOW + .15))
    m = m - union([cyl(sx * MAG_X, sy * rm.MAG_GAP / 2, 0, P_T - 1.15, 8.2) for sx in (-1, 1) for sy in (-1, 1)])
    if not RADIO:
        m = m - box(POGO_X - 11.8, POGO_X + 11.8, -2.1, 2.1, 0, P_T + 1)
    else:
        m = m + (cyl(0, 0, P_T - P_BACK - 1.5, P_T - P_BACK + .1, 24.6) - cyl(0, 0, 0, P_T - P_BACK, 22.5) - box(-6, 4, 9, 14, 0, P_T - P_BACK))      # centres the battery holder
        m = m - union([cyl(x, 0, P_T - .5, P_T + 1, 4) for x in ((0,) if dots == 1 else (-4, 4))])
    return m - union([cyl(x, y, 0, P_T + 1, 2.3) for x, y in SCREWS]) - union([cyl(x, y, P_T - .6, P_T + 1, 4.2) for x, y in SCREWS])


PRINTED = {"cap": cap, "shell": shell, "plate": plate, "lid": lid}


def dock(o, k, m, out=0.0):
    """docked on side k (+1: left seen from the front), or pulled out; the same way round on both sides"""
    if o == LOW:
        return m.translate((k * PX, (CHIN[o] + 1) / 2, REC[o] - P_T - out))
    return m.rotate((90, 0, 0)).translate((k * PX, H[o] - REC[o] + P_T + out, (D[o] + BACK_T) / 2))


# undo and reset, under the case: a long one that sticks out 1.5 mm, and a small one 0.6 mm below the surface, which takes a fingertip
KEY_X = 14.0                            # undo on the left seen from the front, reset on the right


def key_shape(k, g=0.0):
    return rrect(12 + 2 * g, 6 + 2 * g, 2.99 + g) if k > 0 else rrect(7 + 2 * g, 7 + 2 * g, 3.49 + g)      # a radius of exactly half gives nothing


def key_place(m, k, x, y0, z):          # extruded along z from 0 = the outside of the case, inwards
    return m.rotate((-90, 0, 0)).translate((k * x, y0, z))


def key_holes(x, y0, z):
    return union([key_place(key_shape(k, .3).extrude(20).translate((0, 0, -1)) ^ box(-20, 20, -20, 20, -1, WALL + 1), k, x, y0, z) for k in (-1, 1)])


def key_parts(x, y0, z, wall):
    out = {}
    for k, n, a in ((1, "undo", -1.5), (-1, "reset", .6)):
        m = key_shape(k).extrude(wall + .15 - a).translate((0, 0, a)) + key_shape(k, 1).extrude(1.0).translate((0, 0, wall + .1))
        out[n] = key_place(m, k, x, y0, z)
    out["mini"] = union([key_place(cyl(0, 0, wall + 1.12, wall + 2.7, 3.5) + box(-3, 3, -3, 3, wall + 2.6, wall + 6.1), k, x, y0, z) for k in (-1, 1)])       # 6 x 6 x 5 mm push buttons
    return out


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
        if not RADIO:
            b = b - dock(o, k, box(POGO_X - 11.9, POGO_X + 11.9, -2.2, 2.2, P_T - 1, P_T + DOCK_T + (9 if o == LOW else .1)))
        if o == TOP and not RADIO:
            b = b - dock(o, k, box(POGO_X - 6, POGO_X + 6, 2, 13.5, P_T + 3.6, P_T + DOCK_T + .1))        # wires, to behind the panel
        b = b + dock(o, k, cyl(-20, 0, P_T - .7, P_T + .1, 4))      # locating pin
    b = b - key_holes(KEY_X, 0, d - 9)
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
         **key_parts(KEY_X, 0, d - 9, WALL),
         "dock_pogo": union([dock(o, k, box(POGO_X - 11.7, POGO_X + 11.7, -2, 2, P_T + .05, P_T + DOCK_T)) for k in (-1, 1)])}
    if RADIO:
        del p["dock_pogo"]
        rx = (8, 51, y + 32, y + 49) if o == TOP else (-8.5, 8.5, 16, 59)      # RXB6 receiver, 43 x 17 x 4 mm, on the back,
        p["rx"] = box(*rx, d - 4.4, d - .1)                                    # as far as it can be from the panel
    lo = 20.0
    p["lolin"] = box(-62, -14, lo, lo + cp.LOLIN[1], d - cp.LOLIN[2], d - .1) if o == TOP else box(17, 65, 8, 8 + cp.LOLIN[1], d - cp.LOLIN[2], d - .1)
    p["power"] = box(20, 58, 12, 38, d - 12, d - .5) if o == TOP else box(-58, -20, 8, 33, d - 12, d - .5)
    return p


def all_there(name, items, case, y0):
    """an empty part touches nothing, and a missing hole neither: look for both"""
    bad = [n for n, m in items.items() if m.volume() < 1]
    b = items["undo"].bounding_box()
    out = b[1] - y0
    if bad or (case ^ items["undo"]).volume() > .1 or (case ^ items["reset"]).volume() > .1 or not -1.6 < out < -1.4:
        print("FAIL", name, "missing:", bad, f"undo sticks out {-out:.1f} mm")
        return False
    print("OK  ", name, f"every part is there; undo sticks out {-out:.1f} mm, reset sits {items['reset'].bounding_box()[1] - y0:.1f} mm inside")
    return True


def check(o):
    ok = True
    def t(name, v):
        nonlocal ok
        ok &= v < .1
        print("OK  " if v < .1 else "FAIL", o, name, f"{v:.2f} mm3")
    items = {"body": body(o), "back": back(o), **parts(o), "puck left": dock(o, 1, puck()), "puck right": dock(o, -1, puck())}
    k = list(items)
    ok &= all_there(o, items, body(o), 0)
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


def ceiling(m, dz=.2):
    """area that a layer lays in the air, more than one layer height (45 degrees) and a 2.4 mm ledge or half a bridge away from the layer below"""
    z1, worst = m.bounding_box()[5], 0.0
    for z in np.arange(dz * 1.5, z1, dz):
        worst = max(worst, (m.slice(z) - m.slice(z - dz).offset(2.4, JoinType.Round)).area())
    return worst


def check_puck():
    ok = True
    def t(name, v, lim=.1):
        nonlocal ok
        ok &= v < lim
        if v >= lim:
            print("FAIL puck", name, f"{v:.2f} mm3")
    pr = {n: f() for n, f in PRINTED.items()}
    every = {**pr, **P_IN}
    n = list(every)
    for i, a in enumerate(n):
        for q in n[i + 1:]:
            if frozenset((a, q)) not in SOLDERED:
                t(f"{a} / {q}", (every[a] ^ every[q]).volume())
    for a, m in every.items():
        t(f"{a} sticks out", (m - puck(-.01, P_T + .01, grow=.01)).volume())
    # pressed to the end: everything but the moving stems must stay clear of the cap
    stems = union([box(x - 5.1, x + 5.1, -2.9, 2.9, 0, PLATE - 2.4) for x in (-SW_X, SW_X)])
    rest = union([m for a, m in every.items() if a != "cap"]) - stems - union([box(x - 4, x + 4, -2, 2, 0, PLATE + 1) for x in (-SW_X, SW_X)])      # and their legs, in the well of the switch
    for q in (1, 2, TRAVEL):
        t(f"cap pressed {q} mm", (cap(press=q) ^ rest).volume())
    # goes together: plate from the back into the shell with its parts, then the lid with its parts
    top = pr["plate"] + union([m for a, m in P_IN.items() if a in ON_PLATE])
    bot = pr["lid"] + union([m for a, m in P_IN.items() if a not in ON_PLATE + FREE])
    for q in range(0, 20):
        t(f"plate slides in, {q} mm", (top.translate((0, 0, q)) ^ pr["shell"]).volume())
        t(f"lid slides in, {q} mm", (bot.translate((0, 0, q)) ^ (top + pr["shell"])).volume())
    for a in pr:
        g = len(pr[a].decompose())
        ok &= g == 1
        print("OK  " if g == 1 else "FAIL", "puck", a, "in one piece", f"{pr[a].volume() / 1000 * 1.27:.0f} g")
    print("OK  " if ok else "FAIL", f"puck {PL:.0f} x {PW:.0f} x {P_T:.1f} mm, no part touches another, presses {TRAVEL:.0f} mm, goes together")
    return ok


if __name__ == "__main__":
    good = all([check_puck(), check(LOW), check(TOP)])
    if len(sys.argv) > 1:
        for o in (LOW, TOP):
            d = os.path.join(sys.argv[1], o)
            os.makedirs(d, exist_ok=True)
            out = {"body": body(o), "back": back(o), **{n: m for n, m in parts(o).items() if n != "sheet"}}
            for n, s in (("L", 1), ("R", -1)):
                out["base" + n], out["cap" + n] = dock(o, s, shell() + plate() + lid()), dock(o, s, cap())
                for q, m in P_IN.items():
                    out[q + n] = dock(o, s, m)
            for n, m in out.items():
                ex.write_json_mesh(m, os.path.join(d, n + ".json"))
        d = os.path.join(sys.argv[1], "puck")
        os.makedirs(d, exist_ok=True)
        for n, m in {**{n: f() for n, f in PRINTED.items()}, **P_IN}.items():
            ex.write_json_mesh(m.rotate((90, 0, 0)).translate((0, P_T, 0)), os.path.join(d, n + ".json"))
    if len(sys.argv) > 2 and good:
        # the cap is printed face down with a 45 degree edge instead of the round one, which would overhang on the bed
        flat_cap = cap(edge=0) ^ union([puck(z, SKIRT, inset=CAP_IN + 1.2 - z) for z in np.arange(0, 1.21, .2)])
        flat = {"cap": flat_cap, "shell": shell(), "plate": plate(), "lid_1": lid().rotate((180, 0, 0))}
        if RADIO:
            flat["lid_2"] = lid(2).rotate((180, 0, 0))
        flat = {n: ex.lay_flat_group([m])[0] for n, m in flat.items()}
        kind = "radio" if RADIO else "esp32"
        os.makedirs(sys.argv[2], exist_ok=True)
        for n, m in flat.items():
            foot = m.slice(.05).area()
            over = ceiling(m)
            good &= abs(m.bounding_box()[2]) < 1e-6 and over < 1
            print("OK  " if over < 1 else "FAIL", "print", n, f"{m.volume() / 1000 * 1.24:.1f} g, {foot:.0f} mm2 on the bed, prints without supports ({over:.1f} mm2 in the air)")
            ex.write_stl(m, os.path.join(sys.argv[2], f"study_puck_{kind}_{n}.stl"))
        rows = [("cap", "shell", "plate", "lid_1"), ("cap", "shell", "plate", "lid_2")] if RADIO else [("cap", "shell", "plate", "lid_1")]
        laid = [(f"{n}_{c + 1}" if n[:3] != "lid" else n, flat[n].translate(((c - (len(rows) - 1) / 2) * (PL + 6), (i - 1.5) * (PW + 6), 0))) for c, q in enumerate(rows) for i, n in enumerate(q)]
        ex.write_3mf("Puck study: two pucks" if RADIO else "Puck study: one puck", laid, os.path.join(sys.argv[2], f"study_puck_{kind}.3mf"))
        if RADIO:                       # to try the switches and the transmitter before printing the rest
            ex.write_3mf("Puck study: fit test", [(n, flat[n].translate((0, y, 0))) for n, y in (("cap", -21), ("plate", 21))], os.path.join(sys.argv[2], "study_puck_fit_test.3mf"))
        for n, m in flat.items():
            ex.write_json_mesh(m, os.path.join(sys.argv[2], n + ".json"))
    sys.exit(not good)
