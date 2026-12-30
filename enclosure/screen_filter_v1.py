#!/usr/bin/env python3
"""
Screen filter for the version 1 body already printed, with the LED panels as they really are: about
131 x 132 mm once side by side (65 mm each was assumed), so they do not fit inside the body's 131 mm guide
frame. This filter is taller: the panels rest on it, just behind the guide frame. The body and the façade
stay as printed; the four pillars of the back are shortened by RAISE (plus whatever is behind the panels).

The walls lean: evenly spaced on the diffuser side (every pixel looks the same through the window), on the
real LED positions on the panel side. The joints differ in the two directions, so the filter has an UP side
(arrow on the gauge). LED positions: measured on a photo, scaled with the overall size (caliper).

Usage: python3 screen_filter_v1.py     checks, then writes 3mf/3b_screen_filter_real_panels.3mf,
                                       stl/3b_led_gauge.stl (test piece, print it first) and the two STL
"""
import os

import numpy as np

import case as cs
import export as ex
import fit_check as fc
import matrix_enclosure as me
from matrix_enclosure import box, cyl, union

N = 16
PITCH = (8.21, 8.51)        # LED pitch inside a panel: across, up
JOINT = (0.82, -0.76)       # what the joint between two panels adds to the pitch
TOTAL = (131.0, 132.0)      # the four panels side by side
LED = (5.4, 5.0)            # LED body, with its solder pads across
LED_H = fc.LED_H
TOL = 0.4                   # possible error on an LED's position at the edge

GUIDE_TOP = me.LIP_T + me.STACK - 0.4                    # end of the body's guide frame
Z0 = me.LIP_T + me.DIFF_T                                # foot of the grid
Z_LED = GUIDE_TOP + LED_H                                # front of the panels: the edge LEDs just clear the guide frame
H = Z_LED - Z0                                           # grid height
RAISE = Z_LED + me.PCB_T - me.Z_PANEL_BACK               # how much further back the panels sit
OUT = 130.4                                              # outside of the grid, in the 131 mm pocket
FRAME = 1.0
FRAME_H = GUIDE_TOP - Z0 - 0.4                           # the outer frame stops below the edge LEDs
VIEW = me.WINDOW / N                                     # pitch on the diffuser side


def centres(a):
    p = np.arange(N) * PITCH[a] + (np.arange(N) > 7) * JOINT[a]
    return p - (p[0] + p[-1]) / 2


def lines(a):
    """walls: positions at the diffuser and at the panels"""
    c = centres(a)
    return (np.arange(1, N) - N / 2) * VIEW, (c[1:] + c[:-1]) / 2


def wall(a, p0, p1, z1=H):
    t, h = me.GRID_WALL / 2, OUT / 2
    q = p0 + (p1 - p0) * z1 / H
    pts = [(p + s * t, e * h, z) for p, z in ((p0, 0), (q, z1)) for s in (-1, 1) for e in (-1, 1)]
    m = me.Manifold.hull_points(np.array(pts if a == 0 else [(y, x, z) for x, y, z in pts], float))
    return m


def grid():
    o = OUT / 2
    g = box(-o, o, -o, o, 0, FRAME_H) - box(-o + FRAME, o - FRAME, -o + FRAME, o - FRAME, -1, H)
    g = union([g] + [wall(a, p, q) for a in (0, 1) for p, q in zip(*lines(a))])
    # notches on the panel side for the small capacitors, a post left at each crossing
    cuts, post = [], 0.9
    for a in (0, 1):
        e = [-80, *lines(a)[1], 80]
        for lo, hi in zip(e, e[1:]):
            b = (lo + post, hi - post, -80, 80)
            cuts.append(box(*(b if a == 0 else b[2:] + b[:2]), H - me.NOTCH_H, H + 1))
    return g - union(cuts)


def leds(grow=0.0):
    w, h = LED[0] / 2 + grow, LED[1] / 2 + grow
    return union([box(x - w, x + w, y - h, y + h, Z_LED - LED_H, Z_LED) for x in centres(0) for y in centres(1)])


def gauge(t=2.4):
    """flat cross: one full row and one full column of cells, to lay on the LEDs before printing the filter"""
    w, half = 1.2, [centres(a)[-1] + PITCH[a] / 2 + 0.6 for a in (0, 1)]
    parts = []
    for a in (0, 1):
        o = lines(1 - a)[1]
        lo, hi = o[7], o[8]                             # the row just after the joint
        def bar(u0, u1, v0, v1):
            return box(u0, u1, v0, v1, 0, t) if a == 0 else box(v0, v1, u0, u1, 0, t)
        for v in (lo, hi):
            parts.append(bar(-half[a], half[a], v - w / 2, v + w / 2))
        for u in [-half[a] + w / 2, *lines(a)[1], half[a] - w / 2]:
            parts.append(bar(u - w / 2, u + w / 2, lo, hi))
    x = (lines(0)[1][7] + lines(0)[1][8]) / 2
    tip = me.Manifold.hull_points(np.array([(x + dx, half[1] + dy, z) for dx, dy in ((-4, -0.6), (4, -0.6), (0, 5)) for z in (0, t)], float))
    return union(parts + [tip])


def check():
    for a, n in ((0, "across"), (1, "up")):
        c = centres(a)
        print(f"{n}: LED 1 to 16 {c[-1] - c[0]:.1f} mm, panels {TOTAL[a]:.0f} mm")
    print(f"grid {H:.1f} mm high, panels {RAISE:.1f} mm further back")
    pos = lambda m, z=0: m.translate((0, cs.YC, z))
    body = fc.load_printed("1_case_body", 0)
    back = fc.load_printed("4_case_back", 0, cs.D + cs.BACK_T)
    g, d, l = pos(grid(), Z0), pos(me.diffuser(), me.LIP_T), pos(leds(TOL))
    tw, th = TOTAL
    pan = pos(box(-tw / 2 - 0.7, tw / 2 + 0.7, -th / 2 - 0.7, th / 2 + 0.7, Z_LED, Z_LED + me.PCB_T))
    tips = union([cyl(x, y, cs.Z_PANEL_BACK, cs.Z_PANEL_BACK + me.FOAM - me.FOAM_SQUEEZE + RAISE, me.PILLAR_D + 1) for x, y in cs.PILLARS])
    fc.rows.clear()
    fc.overlap(g, body, "grid / PRINTED body", .01)
    fc.overlap(d, body, "diffuser / PRINTED body", .01)
    fc.overlap(g, d, "grid / diffuser", .01)
    fc.overlap(l, g, f"LEDs +{TOL} mm all round / grid", .01)
    fc.overlap(l, body, f"LEDs +{TOL} mm all round / PRINTED body", .01)
    fc.overlap(pan, g + body, "panels +0.7 mm all round / grid, PRINTED body", .01)
    fc.overlap(pan, back - tips, "panels / PRINTED back, pillars shortened", .01)
    fc.overlap(pan, cs.buttons(), "panels / buttons", .01)
    fc.overlap(pan + back - tips, fc.Manifold(), "back", 1e9)
    fc.check("grid in one piece", len(grid().decompose()) == 1, f"{grid().volume() / 1000:.1f} cm3")
    fc.check("gauge in one piece, on the LEDs", len(gauge().decompose()) == 1 and (gauge().translate((0, 0, Z_LED - 1)) ^ leds(TOL)).volume() < .01, "")
    bb = pan.bounding_box()
    print("room behind the panels to the back plate: %.1f mm" % (cs.D - bb[5]))
    for r in fc.rows:
        if r[1] != "back":
            print(*r, sep=" | ")
    assert all(r[0].strip() == "OK" for r in fc.rows)


if __name__ == "__main__":
    check()
    g, d = ex.lay_flat_group([grid().translate((0, 0, me.DIFF_T)), me.diffuser()])
    p = lambda *q: os.path.join(ex.HERE, *q)
    ex.write_3mf("3b_screen_filter_real_panels", [("diffuser_white", d), ("grid_black", g)], p("3mf", "3b_screen_filter_real_panels.3mf"))
    ex.write_stl(g, p("stl", "multicolour", "3b_real_panels_grid_black.stl"))
    ex.write_stl(d, p("stl", "multicolour", "3b_real_panels_diffuser_white.stl"))
    ex.write_stl(gauge(), p("stl", "3b_led_gauge.stl"))
