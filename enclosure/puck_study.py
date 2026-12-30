#!/usr/bin/env python3
"""
STUDY, not ready to print: a flat scoreboard around a HUB75 P2 panel (64 x 64 pixels, 128 x 128 mm) and an ESP32
LOLIN32, with two small magnetic pucks as remotes. The pucks clip on the FRONT, in two recesses under the screen,
where they charge; docked, they are the scoreboard's own buttons, so the case needs no arcade button.
compact_study.py is the other layout looked at (bar-shaped remotes parked behind the screen).

Same frame as case.py: +x is on the LEFT seen from the front, y up, z towards the wall (0 = front face).
Usage: python3 puck_study.py [MESH_DIR]
"""
import os
import sys

import compact_study as cp
import export as ex
import remote as rm
from matrix_enclosure import box, cyl, rrect, union, CrossSection

# ------------------------------------------------------------------ PUCK (own frame: centre at 0, 0; z = 0 front, P_T back)
P, P_R, P_T = 44.0, 11.0, 18.0          # side, corner radius, thickness
P_WALL, P_BACK, P_FACE = 1.8, 1.2, 2.0  # the whole front is the button (a cap over the switch)
P_CAP = 2.5                             # height of the cap's skirt, moving part
P_IN = {                                # ASSUMED sizes: measure the real parts
    "switch": box(-19.4, -4.4, -7.5, 7.5, P_FACE, P_FACE + 8.5),                # low-profile key switch, 15 x 15
    "board": box(-3.4, 17.6, -8.9, 8.9, P_FACE + 1, P_FACE + 8.5),              # XIAO ESP32-C3 / C6: 21 x 17.8, wired from below
    "battery": box(-19.5, 10.5, -10, 10, 11.0, 16.3),                          # LiPo 502030: 5 x 20 x 30 mm, ~250 mAh
    "pogo": box(13.8, 17.9, -11.8, 11.8, P_T - 3.9, P_T),                      # the same 4-pin magnetic connector
    "magnets": union([cyl(x, s * 15.0, P_T - 3.1, P_T - 1.2, 8) for x in (-7.0, 7.0) for s in (-1, 1)]),
}
# ------------------------------------------------------------------ CASE
WALL, LIP, BACK_T = cp.WALL, cp.LIP, cp.BACK_T
W = cp.W
CLR, REC, FLOOR = 0.6, 8.0, 2.4                 # recess: clearance around a puck, depth, thickness of its floor
CHIN = P + 2 * CLR + 4.4                        # band under the screen
H = CHIN + cp.POCKET + WALL
YS = CHIN + cp.POCKET / 2                       # screen centre
PX, PY = W / 2 - 4.0 - CLR - P / 2, (CHIN + 1) / 2
D = cp.Z_BACK + cp.PLUG_T                       # inner face of the back plate


def rsq(w, h, r):
    return rrect(w, h, r)


def puck(inset=0.0, z0=0.0, z1=P_T):
    return rsq(P - 2 * inset, P - 2 * inset, P_R - inset).extrude(z1 - z0).translate((0, 0, z0))


def puck_at(k, m, out=0.0):
    """docked on side k (+1: left seen from the front), or pulled out to the front; connector towards the outside"""
    if k < 0:
        m = m.rotate((0, 0, 180))
    return m.translate((k * PX, PY, REC - P_T - out))


def body():
    o = rsq(W, H, 6).translate((0, H / 2)).extrude(D)
    b = o - rsq(W - 2 * WALL, CHIN - WALL - 1.2, 3).translate((0, WALL + (CHIN - WALL - 1.2) / 2)).extrude(D).translate((0, 0, 2.0))
    b = b - rsq(cp.POCKET, cp.POCKET, .8).translate((0, YS)).extrude(D).translate((0, 0, LIP))
    b = b - rsq(cp.WINDOW, cp.WINDOW, .5).translate((0, YS)).extrude(9).translate((0, 0, -1))
    # gap in the wall between the chin and the screen, behind the panel, for the ribbon and the power wires
    b = b - box(-60, 60, CHIN - 3, CHIN + .5, cp.Z_BACK, D + 1)
    for k in (-1, 1):
        b = b + rsq(P + 2 * CLR + 3.2, P + 2 * CLR + 3.2, P_R + 2).translate((k * PX, PY)).extrude(REC + FLOOR - .2).translate((0, 0, .2)) ^ o
        b = b - rsq(P + 2 * CLR, P + 2 * CLR, P_R + CLR).translate((k * PX, PY)).extrude(REC + 1).translate((0, 0, -1))
        b = b - box(k * PX + k * 13.7, k * PX + k * 18.0, PY - 11.9, PY + 11.9, REC - 1, REC + FLOOR + 1)       # connector
    for k in (-1, 1):                               # undo and reset: small push buttons between the pucks
        b = b - cyl(k * 10.0, PY, -1, 3, 9)
    return b - box(-5.5, 5.5, -1, WALL + 1, D - 8, D - 2)              # USB-C, below


def back():
    b = rsq(W, H, 6).translate((0, H / 2)).extrude(BACK_T).translate((0, 0, D))
    for s in (-1, 1):
        y = H - 40
        b = b - cyl(s * 45, y, D - 1, D + 9, 9) - box(s * 45 - 2.25, s * 45 + 2.25, y, y + 10, D - 1, D + 9)
    return b


def parts():
    s, z = cp.SHEET[0] / 2, REC + FLOOR
    return {"sheet": box(-s, s, YS - s, YS + s, LIP, cp.Z_PAN),
            "panel": box(-64, 64, YS - 64, YS + 64, cp.Z_PAN + .02, cp.Z_BACK),
            "plugs": union([box(x - w / 2, x + w / 2, YS - 68 + y - h / 2, YS - 68 + y + h / 2, cp.Z_BACK, D - .3) for x, y, w, h in cp.PLUGS]),
            "lolin": box(-24, 24, PY - 4, PY - 4 + cp.LOLIN[1], D - cp.LOLIN[2] - .2, D - .2),
            "usb": box(-6, 6, WALL + .1, WALL + 12, D - 8, D - 1),
            "power": box(27, 54, WALL + 4, WALL + 40, D - 12, D - .5),
            "mini": union([cyl(k * 10, PY, -1.2, 8.5, 8.4) for k in (-1, 1)]),
            "dock_pogo": union([box(k * (PX + 13.9), k * (PX + 17.8), PY - 11.7, PY + 11.7, REC + .02, REC + 7) for k in (-1, 1)])}


def check():
    ok = True
    def t(name, v):
        nonlocal ok
        ok &= v < .1
        print("OK  " if v < .1 else "FAIL", name, f"{v:.2f} mm3")
    ins = list(P_IN.items())
    inside = puck(P_WALL, P_FACE - .01, P_T - P_BACK) + box(13, 18, -12, 12, 5, P_T + 1)
    for n, m in ins:
        t(f"puck: {n} inside", (m - inside).volume())
    for i, (a, m) in enumerate(ins):
        for q, m2 in ins[i + 1:]:
            t(f"puck: {a} / {q}", (m ^ m2).volume())
    items = {"body": body(), "back": back(), **parts(), "puck left": puck_at(1, puck()), "puck right": puck_at(-1, puck())}
    k = list(items)
    for i, a in enumerate(k):
        for q in k[i + 1:]:
            v = (items[a] ^ items[q]).volume()
            if v >= .1:
                t(f"{a} / {q}", v)
    rest = union([m for n, m in items.items() if not n.startswith("puck")])
    for s in (-1, 1):
        t("puck clips in from the front", max((rest ^ puck_at(s, puck(), o)).volume() for o in range(0, 40, 2)))
    for n in ("body", "back"):
        g = len(items[n].decompose())
        ok &= g == 1
        print("OK  " if g == 1 else "FAIL", n, "in one piece", f"{items[n].volume() / 1000:.0f} cm3")
    print(f"puck {P:.0f} x {P:.0f} x {P_T:.0f} mm, {puck().volume() / 1000:.0f} cm3 (v1 remote {rm.body().volume() / 1000:.0f} cm3)")
    print(f"case {W:.1f} x {H:.1f} x {D + BACK_T:.1f} mm, pucks {P_T - REC:.0f} mm proud")
    return ok


if __name__ == "__main__":
    good = check()
    if len(sys.argv) > 1:
        d = sys.argv[1]
        os.makedirs(d, exist_ok=True)
        base = puck(0, P_CAP + .4)
        cap = puck(1.0, 0, P_CAP + .6)
        out = {"body": body(), "back": back(), **parts()}
        for n, s in (("L", 1), ("R", -1)):
            out["base" + n], out["cap" + n] = puck_at(s, base), puck_at(s, cap)
            for q, m in P_IN.items():
                out[q + n] = puck_at(s, m)
        for n, m in out.items():
            ex.write_json_mesh(m, os.path.join(d, n + ".json"))
        print(YS, PX, PY, sorted(out))
    sys.exit(not good)
