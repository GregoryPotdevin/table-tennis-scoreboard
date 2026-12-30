#!/usr/bin/env python3
"""
STUDY, not ready to print: a bar that goes under a ready-made 32 x 32 Bluetooth pixel display (iDotMatrix type).
USB-C comes in at the bottom of the bar; 5 V goes on to the display through a short lead, and feeds an ESP32 that drives
the display over Bluetooth. The two pucks of puck_study.py clip on the front of the bar.

Same frame as case.py: +x is on the LEFT seen from the front, y up, z towards the wall (0 = front face); y = 0 under the display.
The display is 201 x 201 x 23 mm in the listings; the recess at the back and the USB-C port are ESTIMATED FROM A PHOTO.
Usage: python3 bar_study.py [MESH_DIR]
"""
import os
import sys

os.environ["PUCK"] = "radio"             # no contacts in the bar
import export as ex
import puck_study as pk
from manifold3d import CrossSection
from matrix_enclosure import box, cyl, rrect, union

S, S_T = 201.0, 23.0                            # display
RC_X, RC_W0, RC_W1, RC_H, RC_D = 50.0, 52.0, 34.0, 30.0, 11.0     # recess: centre, width at the bottom and top, height, depth
W, H, GAP, WALL, BACK_T = S, 44.0, .6, 2.0, 2.4
Y0 = -GAP - H
D = S_T - BACK_T
REC, FLOOR = 7.5, 2.2
PX = W / 2 - 4.0 - pk.PL / 2
CY = Y0 + H / 2
KEY_X, KEY_Z = 40.0, D - 5.6              # undo and reset, under the bar, on both sides of the USB-C


def recess(e=0.0, z0=S_T - RC_D):
    c = CrossSection([[(RC_X - RC_W0 / 2 + e, -1), (RC_X + RC_W0 / 2 - e, -1), (RC_X + RC_W1 / 2 - e, RC_H - e), (RC_X - RC_W1 / 2 + e, RC_H - e)]])
    return c.extrude(S_T + 1 - z0).translate((0, 0, z0))


def display():
    m = rrect(S, S, 4).extrude(S_T).translate((0, S / 2, 0)) - recess()
    return m - box(-S / 2 + 7, S / 2 - 7, 7, S - 7, -1, .8) - box(RC_X - 4.7, RC_X + 4.7, RC_H - 1, RC_H + 7, 15.4, 19.0)      # screen; USB-C facing down


def dock(k, m, out=0.0):
    return m.translate((k * PX, CY, REC - pk.P_T - out))


def body():
    b = rrect(W, H, 5).extrude(D).translate((0, CY, 0))
    b = b - rrect(W - 2 * WALL, H - 2 * WALL, 3).extrude(D).translate((0, CY, 2.2))
    for k in (-1, 1):
        b = b + (rrect(pk.PL + 4.2, H, 6).extrude(REC + FLOOR).translate((k * PX, CY, 0)) ^ rrect(W, H, 5).extrude(D).translate((0, CY, 0)))
        b = b - dock(k, pk.puck(0, pk.P_T, grow=.6)) + dock(k, cyl(-20, 0, pk.P_T - .7, pk.P_T + .1, 4))
    b = b - box(RC_X - 6, RC_X + 6, -GAP - WALL - 1, 1, D - 7.5, D + 1)         # lead to the display
    b = b - pk.key_holes(KEY_X, Y0, KEY_Z)
    return b - box(-4.8, 4.8, Y0 - 1, Y0 + WALL + 1, D - 7.0, D - 3.4)          # USB-C in, at the bottom


def back():
    b = rrect(W, H, 5).extrude(BACK_T).translate((0, CY, D))
    tongue = recess(e=1.0, z0=D) ^ box(RC_X - 13, RC_X + 13, -GAP - 3, RC_H - 3, D, S_T)      # goes into the recess, held by double-sided tape
    return b + tongue


F_CLR, F_W, F_LIP, F_IN = .4, 2.2, 1.6, 4.0      # frame: play around the display, side wall, front lip, how far it covers the 7 mm bezel
CLIP = .9                                       # the display goes in from behind and snaps past six ridges


def frame():
    """bar and frame in one piece, printed face down: nothing to stick or screw to the display"""
    e = S / 2 + F_CLR
    y1 = S + F_CLR + F_W
    out = rrect(2 * (e + F_W), y1 - Y0, 5).translate((0, (y1 + Y0) / 2))
    ring = out.extrude(S_T + F_LIP + 2.0).translate((0, 0, -F_LIP)) ^ box(-200, 200, -GAP - WALL, 300, -9, 99)
    ring = ring - box(-e, e, -GAP + .2, S + F_CLR, 0, 99) - rrect(S - 2 * F_IN, S - 2 * F_IN, 3).extrude(9).translate((0, S / 2, -5))
    front = out.extrude(F_LIP + .1).translate((0, 0, -F_LIP)) ^ box(-200, 200, Y0, -GAP, -9, 9)
    sides = union([box(k * (e + F_W / 2) - F_W / 2, k * (e + F_W / 2) + F_W / 2, Y0 + 5, 0, -F_LIP, D) for k in (-1, 1)])
    m = body() + ring + front + (sides ^ out.extrude(99).translate((0, 0, -9)))
    for k in (-1, 1):
        m = m - dock(k, pk.puck(-20, pk.P_T, grow=.6)) + dock(k, cyl(-20, 0, pk.P_T - .7, pk.P_T + .1, 4))
        for y in (50, 150):
            m = m + (cyl(0, 0, -9, 9, 2 * CLIP).rotate((90, 0, 0)).translate((k * e, y, S_T + .2 + CLIP)))
            m = m - union([box(k * e - (0 if k > 0 else F_W + 1), k * e + (F_W + 1 if k > 0 else 0), y + s * 14 - .5, y + s * 14 + .5, S_T - 9, 99) for s in (-1, 1)])     # makes it a spring
    return m - box(RC_X - 27, RC_X + 27, -GAP - WALL - .1, .3, S_T - RC_D, 99) - box(-e, e, Y0 - 1, -GAP - .5, D, 99)      # open at the recess; room for the back plate


def flat_back():
    return rrect(W, H - .8, 5).extrude(BACK_T).translate((0, CY - .4, D))


def parts():
    p = {**pk.key_parts(KEY_X, Y0, KEY_Z, WALL),
         "xiao": box(12, 29.8, Y0 + 14, Y0 + 35, D - 4.6, D - .1),              # XIAO ESP32-C6
         "rx": box(-34, 9, Y0 + 21, Y0 + 38, D - 4.6, D - .1),                  # RXB6 receiver, 43 x 17 x 4 mm
         "usb": box(-6, 6, Y0 + WALL + .1, Y0 + WALL + 17, D - 7.4, D - .1),
         "cap": box(-32, -12, Y0 + 5, Y0 + 14, D - 9.5, D - .1),
         "lead": union([box(31, RC_X + 2, Y0 + 35, Y0 + 39, D - 5, D - 1), box(RC_X - 2, RC_X + 2, Y0 + 35, 6, D - 5, D - 1)]),
         "plug": box(RC_X - 5.8, RC_X + 5.8, 6.1, RC_H - .1, 13.4, D - .1) + box(RC_X - 4.2, RC_X + 4.2, RC_H - 1, RC_H + 6, 16.0, 18.4),
         "antenna": box(-95, 78, Y0 + 40.2, Y0 + 41.2, D - 7.5, D - 6.5),           # 173 mm of wire
         "discs": union([dock(k, cyl(sx * pk.MAG_X, sy * 12, pk.P_T + FLOOR + .02, pk.P_T + FLOOR + 1.2, 8)) for k in (-1, 1) for sx in (-1, 1) for sy in (-1, 1)])}
    return p


def main():
    ok = True
    it = {"display": display(), "body": body(), "back": back(), **parts(), "puck left": dock(1, pk.puck()), "puck right": dock(-1, pk.puck())}
    ok &= pk.all_there("bar", it, it["body"], Y0) and pk.all_there("frame", it, frame(), Y0)
    n = list(it)
    for i, a in enumerate(n):
        for q in n[i + 1:]:
            v = (it[a] ^ it[q]).volume()
            if v >= .1:
                ok = False
                print("FAIL", a, "/", q, f"{v:.1f} mm3")
    for a in ("body", "back"):
        g = len(it[a].decompose())
        ok &= g == 1
        print("OK  " if g == 1 else "FAIL", a, "in one piece", f"{it[a].volume() / 1000 * 1.27:.0f} g")
    rest = union([m for a, m in it.items() if not a.startswith("puck")])
    v = max((rest ^ dock(k, pk.puck(), q)).volume() for k in (-1, 1) for q in range(0, 30, 2))
    ok &= v < .1
    print("OK  " if ok else "FAIL", f"nothing touches, pucks clip in and out; display and bar {W:.0f} x {S - Y0:.0f} x {S_T:.0f} mm, {REC - pk.P_T:.1f} mm of puck in front")
    f, fb, dsp = frame(), flat_back(), display()
    b = f.bounding_box()
    bad = [(a, (f ^ m).volume()) for a, m in it.items() if a not in ("body", "back")] + [("back plate / " + a, (fb ^ m).volume()) for a, m in it.items() if a not in ("body", "back")]
    bad += [("back plate", (f ^ fb).volume())]
    bad += [(f"display out by {q} mm, past the clips only", (f ^ dsp.translate((0, 0, q))).volume() - 100) for q in range(1, 28, 3)]
    held = (f ^ dsp.translate((0, 0, 1.2))).volume()
    size = b[3] - b[0], b[4] - b[1], b[5] - b[2]
    for a, v in bad:
        if v >= .1:
            ok = False
            print("FAIL frame", a, f"{v:.1f} mm3")
    good = held > 1 and max(size[:2]) < 256 and len(f.decompose()) == 1
    ok &= good
    print("OK  " if good else "FAIL", f"frame {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, on the 256 mm bed, {f.volume() / 1000 * 1.27:.0f} g, the clips hold the display")
    it["frame"], it["fback"] = f, fb
    if len(sys.argv) > 1:
        os.makedirs(sys.argv[1], exist_ok=True)
        out = {k: m for k, m in it.items() if not k.startswith("puck")}
        for s, k in (("L", 1), ("R", -1)):
            out["base" + s] = dock(k, pk.shell() + pk.lid())
            out["cap" + s] = dock(k, pk.cap())
        for k, m in out.items():
            ex.write_json_mesh(m, os.path.join(sys.argv[1], k + ".json"))
    return not ok


if __name__ == "__main__":
    sys.exit(main())
