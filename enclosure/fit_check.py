#!/usr/bin/env python3
"""
Assembly check of the case and the remotes: printed parts against each other, and against the
purchased parts (LED panels, buttons, ESP32 board with its Dupont connectors, charging
connectors, screws, foam), plus the remotes sliding in and out of the bay.

The purchased parts are simplified envelopes whose sizes are below or in case.py / remote.py:
measure yours and adjust before printing. Exit code 1 if a check fails.

Usage: python3 fit_check.py
"""
import os
import sys

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

import case as cs      # CASE=2 in the environment: version 2
import matrix_enclosure as me
import power_board as pbd
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pcb"))
import layout as pcl
import remote as rm
from matrix_enclosure import box, cyl

# ------------------------------------------------------------------ PURCHASED PARTS (assumed)
PANEL = 65.0            # one 8x8 WS2812B panel (4 independent plates)
LED = 5.0               # 5050 LED body
LED_H = 1.6
HEADER_PLASTIC = 2.5    # ESP32 board, pins towards the back plate, straight Dupont housings
DUPONT = 14.0
WIRE_BEND = 3.0         # minimum room for the wires to bend sideways
CONN_BODY = 9.0         # charging connector body + soldered wires, from the bay wall
M3_LEN = 10.0           # M3 countersunk screws (length includes the head)
WALL_HEAD_T = 2.5       # wall screw head
WALL_HEAD_D = 8.0
WALL_PADS = 3.0         # felt or rubber pads on the back: air for the vents and the speaker

rows = []
ok = True


def check(name, good, detail):
    global ok
    ok &= bool(good)
    rows.append(("OK " if good else "FAIL", name, detail))


def overlap(a, b, name, tol=0.5):
    v = (a ^ b).volume()
    check(name, v <= tol, f"overlap {v:.1f} mm3")


def load_printed(name, y0, z1=None):
    """STL of a part already printed (printed/, see PRINTED.md) -> assembly frame"""
    t = trimesh.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "printed", name + ".stl"))
    t.merge_vertices()
    m = Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert m.volume() > 0, name
    if z1 is not None:          # printed wall side down
        m = m.rotate((0, 180, 0))
    b = m.bounding_box()
    return m.translate((0, y0 - b[1], 0 if z1 is None else z1 - b[5]))


def printed_parts(shell, back, plate, kick):
    """the parts already printed, against each other and against the latest version of the others"""
    zo = cs.D + cs.BACK_T
    body0 = load_printed("1_case_body", 0)
    back0 = load_printed("4_case_back", 0, zo)
    kick0 = load_printed("7_kickstand", cs.KICK_Y[0], zo)
    if not cs.V2:                      # version 2 replaces the body and the back together, and keeps everything else
        overlap(body0, back0, "PRINTED body / PRINTED back")
        overlap(body0, back, "PRINTED body / latest back")
        overlap(shell, back0, "latest body / PRINTED back")
    else:
        for sx in (-1, 1):
            v = max(((shell + back) ^ cs.remote_envelope(sx, out)).volume() for out in np.arange(0, cs.REM_L + 10, 5))
            check(f"V2: remote {'left' if sx > 0 else 'right'} slides in the version 2 case", v < 0.5, f"max overlap {v:.1f} mm3")
    overlap(body0, plate, "PRINTED body / façade (pins, magnets, slots)", tol=0.01)
    overlap(kick0, back0, "PRINTED kickstand / PRINTED back", tol=0.05)
    overlap(kick0, back, "PRINTED kickstand / latest back", tol=0.05)
    overlap(kick, back0, "latest kickstand / PRINTED back", tol=0.05)
    # same hinge axis: a pin through the lugs' and the knuckle's holes, whichever part is printed or new
    axis = me.union([cs.xcyl(cs.KICK_Y[1], cs.KICK_PIVOT_Z, sx * (cs.KICK_KNUCKLE[0] - 4), sx * (cs.KICK_KNUCKLE[1] + 3.9), 2.3) for sx in (-1, 1)])
    overlap(axis, kick0 + back0, "hinge axis / PRINTED kickstand, PRINTED back", tol=0.01)
    overlap(axis, kick + back, "hinge axis / latest kickstand, latest back", tol=0.01)
    mb, _ = cs.magnets()
    overlap(mb, body0, "façade magnets / PRINTED body (seats)", tol=0.01)
    pins = me.union([cyl(x, y, 0.1, cs.PIN_L, cs.PIN_D) for x, y in cs.PIN_POS])
    overlap(pins, body0, "façade pins / PRINTED body (holes)", tol=0.01)
    for sx in (-1, 1):
        v = max(((body0 + back0 + plate) ^ cs.remote_envelope(sx, out)).volume() for out in np.arange(0, cs.REM_L + 10, 5))
        check(f"remote {'left' if sx > 0 else 'right'} slides in the PRINTED case with the façade", v < 0.5, f"max overlap {v:.1f} mm3")


def main():
    shell, back = cs.shell(), cs.back()
    diff = me.diffuser().translate((0, cs.YC, me.LIP_T))
    grid = me.grid().translate((0, cs.YC, me.LIP_T + me.DIFF_T))
    z_led = me.LIP_T + me.DIFF_T + me.GRID_H            # front face of the panels
    z_pb = cs.Z_PANEL_BACK                              # back face of the panels
    panels = me.union([box(sx * PANEL / 2 - PANEL / 2, sx * PANEL / 2 + PANEL / 2,
                           cs.YC + sy * PANEL / 2 - PANEL / 2, cs.YC + sy * PANEL / 2 + PANEL / 2, z_led, z_pb)
                       for sx in (-1, 1) for sy in (-1, 1)])
    leds = []
    for i in range(me.N_LED):
        for j in range(me.N_LED):
            x = -me.SCREEN / 2 + (i + 0.5) * me.LED_PITCH
            y = cs.YC - me.SCREEN / 2 + (j + 0.5) * me.LED_PITCH
            leds.append(box(x - LED / 2, x + LED / 2, y - LED / 2, y + LED / 2, z_led - LED_H, z_led))
    leds = me.union(leds)

    # printed parts
    if cs.V2:                      # the charging dock drops in from the back, then belongs to the body
        dock = cs.dock()
        overlap(dock, shell, "V2: charging dock in its seat / body", tol=0.01)
        v = max((dock.translate((0, 0, z)) ^ (shell + panels + cs.buttons())).volume() for z in (0.5, 2, 5, 10, 20, 30, 40))
        check("V2: the dock drops in from the back, screen in place", v < 0.01, f"max overlap {v:.2f} mm3")
        screw = cyl(0, -cs.DOCK_SCREW_Z, 0.05, 10.0, 2.4) + cyl(0, -cs.DOCK_SCREW_Z, 0.05, 1.85, 6.2, 3.2)
        overlap(screw.rotate((-90, 0, 0)), shell + dock, "V2: M3 x 10 screw of the dock, head flush", tol=0.01)
        check("V2: the screw bites in the dock", (cyl(0, -cs.DOCK_SCREW_Z, cs.WALL + 1, 10, 3.0).rotate((-90, 0, 0)) ^ dock).volume() > 5, "M3 in a 2.5 mm pilot")
        check("V2: the dock is one piece", len(dock.decompose()) == 1, f"{dock.volume() / 1000:.1f} cm3")
        shell = shell + dock
    overlap(shell, back, "shell / back")
    for name, p in (("diffuser", diff), ("grid", grid)):
        overlap(shell, p, f"shell / {name}")
        overlap(back, p, f"back / {name}")
    overlap(diff, grid, "diffuser / grid")

    # screen
    overlap(panels, shell, "panels / shell (guide frame)")
    overlap(panels, grid, "panels / grid")
    overlap(leds, grid, "LEDs / grid walls", tol=0.01)
    cell = me.LED_PITCH - me.GRID_WALL
    play = me.POCKET - 2 * PANEL
    check("LED in its cell with panel play", (cell - LED) / 2 > play,
          f"margin {(cell - LED) / 2:.2f} mm per side, panel play {play:.2f} mm")
    squeeze = me.FOAM_SQUEEZE
    check("panels pressed by the foam", 0.3 <= squeeze <= 0.5 * me.FOAM,
          f"foam {me.FOAM:.1f} mm squeezed by {squeeze:.2f} mm")
    tips = me.union([cyl(x, y, z_pb + me.FOAM - me.FOAM_SQUEEZE - 0.01, z_pb + me.FOAM, me.PILLAR_D)
                     for x, y in cs.PILLARS])
    holder = cs.panel_frame() if cs.V2 else back
    check("pillars reach the foam", (tips ^ holder).volume() > 100, "their four ends inside the foam layer")
    if cs.V2:
        hold, rest = holder, shell + back + cs.buttons() + panels
        overlap(hold, rest, "V2: panel frame / body, dock, back, buttons, panels", tol=0.01)
        rest = shell + cs.buttons()
        v = max((hold.translate((0, 0, z)) ^ rest).volume() for z in (0.5, 2, 5, 10, 20, 30, 40))
        check("V2: the panel frame drops in from the back", v < 0.01, f"max overlap {v:.2f} mm3")
        v = max((cs.dock().translate((0, 0, z)) ^ hold).volume() for z in (0, 2, 5, 10, 20, 30, 40))
        check("V2: dock and panel frame go in and out in any order", v < 0.01, f"max overlap {v:.2f} mm3")
        zf = cs.FRAME_Z + cs.FRAME_T
        scr = me.union([cyl(x, y, zf - 10, zf, 2.4) + cyl(x, y, zf, cs.D + 60, 6.0) for x, y in cs.FRAME_POSTS])
        overlap(scr, shell + hold + cs.buttons(), "V2: M3 x 10 screws of the frame, their heads and screwdriver", tol=0.01)
        clips = cs.placed_clips()
        overlap(clips, shell + hold + cs.buttons() + panels + back + cs.magnets()[0], "V2: cable clips on the frame / everything around", tol=0.01)
        check("V2: the clips hold on the bars", (clips.translate((0, 0, 0.6)) ^ hold).volume() > 1, "hook and snap in the way when pulled off")
        gap = (cs.H - cs.WALL - cs.ARC_DEPTH) - (cs.B2_Y0 + cs.PB[1])
        check("V2: room between the arcade buttons' terminals and the board", gap >= 30, f"{gap:.1f} mm")
        check("V2: the panel frame is one piece", len(hold.decompose()) == 1, f"{hold.volume() / 1000:.1f} cm3")
    overlap(panels, back, "panels / back (pillars)")

    # buttons on the top edge
    btn = cs.buttons()
    overlap(btn, shell + back, "buttons (nut, switch, terminals) / shell, back")
    overlap(btn, panels, "buttons / panels")
    gap = (cs.H - cs.WALL - 6) - (cs.YC + cs.POCKET / 2 + cs.GUIDE)
    check("arcade nut above the screen's guide frame", gap > 0.5, f"{gap:.1f} mm")

    esp = Manifold()
    back0 = load_printed("4_case_back", 0, cs.D + cs.BACK_T)
    if not cs.V2:
        # ESP32 board + Dupont connectors
        hw = me.ESP_W / 2
        zc = cs.D - me.ESP_HEIGHT
        yb = cs.ESP_Y_USB + me.ESP_CLEAR / 2
        bd = me.BOARDS[me.BOARD]
        board = box(-hw, hw, yb, yb + me.ESP_L, zc - me.ESP_T, zc)
        pw = bd["rows"] / 2 - 2.0
        module = box(-pw, pw, yb, yb + me.ESP_L, zc - me.ESP_T - bd["top"], zc - me.ESP_T)
        y0 = yb + (me.ESP_L - bd["pins"] * 2.54) / 2
        conn = me.union([box(sx * bd["rows"] / 2 - 1.27, sx * bd["rows"] / 2 + 1.27, y0, y0 + bd["pins"] * 2.54,
                             zc, zc + HEADER_PLASTIC + DUPONT) for sx in (-1, 1)])
        solder = me.union([box(sx * bd["rows"] / 2 - 1.27, sx * bd["rows"] / 2 + 1.27, y0, y0 + bd["pins"] * 2.54,
                               zc - me.ESP_T - 1.0, zc - me.ESP_T) for sx in (-1, 1)])
        esp = board + module + conn + solder
        overlap(esp, back, f"{me.BOARD} + Dupont / back (cradle, plate)")
        overlap(esp, shell + panels + btn, f"{me.BOARD} / shell, panels, buttons")
        bend = cs.D - (zc + HEADER_PLASTIC + DUPONT)
        check("room to bend the Dupont wires", bend >= WIRE_BEND, f"{bend:.1f} mm behind the housings")
        gap = (zc - me.ESP_T - bd["top"]) - z_pb
        check(f"{me.BOARD} parts clear the panels", gap >= 2, f"{gap:.1f} mm")

        # the same cradle with an ESP32-C3 SuperMini on its adapter, on the latest and on the printed back
        zp = zc - (me.ESP_T + me.SM_PLATE) / 2 + me.SM_PLATE        # wall side of the plate, centred in the board's place
        seat = lambda m: m.rotate((0, 180, 0)).translate((0, yb, zp))
        adapter = seat(me.supermini_adapter())
        t, ys = me.SM_PLATE, me.SM_Y
        ym0 = ys + me.SM_L / 2 - me.SM_PINS * 1.27
        pcb_sm = box(-me.SM_W / 2, me.SM_W / 2, ys, ys + me.SM_L, t, t + me.SM_T)
        sm = pcb_sm + box(-4.6, 4.6, ys - 1.3, ys + 7, t + me.SM_T, t + me.SM_T + me.SM_TOP)     # USB-C socket
        sm = sm + box(-6, 6, ys + 7, ys + me.SM_L, t + me.SM_T, t + me.SM_T + 1.5)
        for sx in (-1, 1):
            xr = sx * me.SM_ROWS / 2
            sm = sm + box(xr - 1.27, xr + 1.27, ym0, ym0 + me.SM_PINS * 2.54, t - HEADER_PLASTIC - DUPONT, t)
            for y in (ys + 1.2, ys + 5.2):                          # solder of the socket's tabs
                sm = sm + box(sx * 3.2, sx * 5.0, y - 0.8, y + 0.8, t - 0.8, t)
        plug = box(-6.2, 6.2, ys - 20, ys - 1.3, t + me.SM_T - 1.9, t + me.SM_T + 5.1)
        overlap(sm + plug, me.supermini_adapter(), "SuperMini, Dupont, USB plug / its adapter", tol=0.01)
        lips = me.supermini_adapter() ^ pcb_sm.translate((0, 0, 1.5))
        check("SuperMini held by the adapter's lips", lips.volume() > 0.5, f"{lips.volume():.1f} mm3 in the way")
        sm = seat(sm)
        back0 = load_printed("4_case_back", 0, cs.D + cs.BACK_T)
        for n, bk in (("latest back", back), ("PRINTED back", back0)):
            overlap(adapter + sm, bk, f"SuperMini on its adapter / {n}", tol=0.01)
        overlap(adapter + sm, shell + panels + btn, "SuperMini on its adapter / shell, panels, buttons", tol=0.01)
        gap = sm.bounding_box()[2] - z_pb
        check("SuperMini parts clear the panels", gap >= 1, f"{gap:.1f} mm")
        bend = cs.D - sm.bounding_box()[5]
        check("SuperMini: room to bend the Dupont wires", bend >= WIRE_BEND, f"{bend:.1f} mm behind the housings")

    # power board: perfboard, parts on top (towards the front)
    x0, y0, z1 = cs.PB_X0, cs.PB_Y0, cs.PB_Z1
    pcb = box(x0, x0 + cs.PB[0], y0, y0 + cs.PB[1], z1 - cs.PB[2], z1)
    parts = box(x0 + 1, x0 + cs.PB[0] - 1, y0 + 1, y0 + cs.PB[1] - 1, z1 - cs.PB[2] - cs.PB_PARTS, z1 - cs.PB[2])
    pb = pcb + parts
    if not cs.V2:
        overlap(pb, shell + panels + btn + esp, "power board and parts / body, panels, buttons, C3 Mini")
        overlap(parts, back, "power board parts / back (posts, rim, bay block)")

    # variant: the SuperMini on the power board (power_board.py), on female headers, tall parts upright
    pbd.check()
    def at(hole):
        c, r = pbd.cr(hole)
        return x0 + cs.PB[0] - pbd.MARGIN[0] - c * pbd.PITCH, y0 + cs.PB[1] - pbd.MARGIN[1] - r * pbd.PITCH
    zt = z1 - cs.PB[2]                                          # component side
    (xe, ye), (xk, yk) = at("E2"), at("K9")
    xm, ym = (xe + xk) / 2, (ye + yk) / 2
    hh = 8.5 + HEADER_PLASTIC                                   # female + male header
    var = pcb + box(xm - 9, xm + 9, ym - 11.25, ym + 11.25, zt - hh - me.SM_T - me.SM_TOP, zt)
    var = var + box(xm - 4.6, xm + 4.6, ym - 12.6, ym, zt - hh - me.SM_T - me.SM_TOP, zt - hh)
    xc, yc = at("C15")
    var = var + cyl(xc, yc, zt - 21, zt, 10.5)                  # 1000 uF up to 10 x 20
    for h in ("L15", "N15"):
        xf, yf = at(h)
        var = var + box(xf - 1.6, xf + 1.6, yf - 6, yf + 6, zt - 19, zt)
    blocks = {"SuperMini": box(xm - 9, xm + 9, ym - 12.6, ym + 11.25, zt - 17, zt), "1000 uF": cyl(xc, yc, zt - 21, zt, 10.5),
              **{k: box(at(h)[0] - 1.6, at(h)[0] + 1.6, at(h)[1] - 6, at(h)[1] + 6, zt - 19, zt) for k, h in (("F1", "L15"), ("F2", "N15"))}}
    for k, (sig, gnd, _, _) in pbd.SOCKETS.items():             # 2-pin sockets, plug and wires: 20 mm
        (xs, ys2), (xg, yg) = at(sig), at(gnd)
        (ln, big, small), xc, yc = pbd.XH, (xs + xg) / 2, (ys2 + yg) / 2
        blocks[k] = box(xc - ln / 2, xc + ln / 2, yc - big, yc + small, zt - 20, zt) if ys2 == yg else \
            box(xc - small, xc + big, yc - ln / 2, yc + ln / 2, zt - 20, zt)
        var = var + blocks[k]
    for k, (sig, gnd, _, _) in pbd.TERMINALS.items():           # screw terminals, 10 mm for the wires on their right
        (xs, ys2), (_, yg) = at(sig), at(gnd)
        (ln, dp, ht), yc = pbd.TERM, (ys2 + yg) / 2
        blocks[k] = box(xs - dp / 2, xs + dp / 2, yc - ln / 2 + 0.01, yc + ln / 2 - 0.01, zt - ht, zt)
        var = var + blocks[k] + box(xs - dp / 2 - 10, xs, yc - 4.5, yc + 4.5, zt - 7, zt - 1)
    heads = me.union([cyl(x, y, zt - 2.5, zt, 6.0) for x, y in cs.PB_HOLES])
    hit = [k for k, b in blocks.items() if (b ^ heads).volume() > 0.01]
    check("power board: screw heads free", not hit, ", ".join(hit) or "clear")
    names = list(blocks)
    worst = max(((blocks[p] ^ blocks[q]).volume(), f"{p} / {q}") for i, p in enumerate(names) for q in names[i + 1:])
    check("SuperMini on the power board: parts side by side", worst[0] < 0.01, f"worst {worst[1]}: {worst[0]:.1f} mm3")
    for h in [*pbd.WIRES, *(h for h in pbd.OPTIONS if h not in pbd.ESP)]:                                         # room around each soldered wire
        w = cyl(*at(h), zt - 20, zt, 2.0)
        hit = [k for k, b in blocks.items() if (w ^ b).volume() > 0.01]
        check(f"power board: wire {h} free", not hit, ", ".join(hit) or "clear")
    for x, y in cs.PB_HOLES:
        var = var + cyl(x, y, zt - 2.5, zt, 6.0)                # screw heads
    lim = [("body, panels, buttons", shell + panels + btn), ("PRINTED body", load_printed("1_case_body", 0)),
           ("PRINTED back", back0), ("latest back", back), ("façade magnets", cs.magnets()[0])]
    if cs.V2:
        lim = []                                                # checked below, in its place on the body
    for n, m in lim:
        overlap(var, m, f"SuperMini on the power board / {n}", tol=0.01)
    tall = var.bounding_box()[2]
    if not cs.V2:
        check("SuperMini on the power board: depth left in front", (box(x0, x0 + cs.PB[0], y0, y0 + cs.PB[1], tall - 3, zt) ^ (shell + panels + btn)).volume() < 0.01, "3 mm more is free")

    # variant: the printed circuit board of pcb/, same size and holes
    pcl.check()
    def pc(xa, ya, xb, yb, h, h0=0.0):                          # board coordinates (component side, y down) -> case
        return box(x0 + cs.PB[0] - xb, x0 + cs.PB[0] - xa, y0 + cs.PB[1] - yb, y0 + cs.PB[1] - ya, zt - h, zt - h0)
    check("circuit board: same size and holes as the power board", (pcl.W, pcl.H) == cs.PB[:2] and sorted(pcl.HOLES) == sorted(
        (x - x0, y - y0) for x, y in cs.PB_HOLES), f"{pcl.W:.0f} x {pcl.H:.0f} mm")
    ex, ey = pcl.esp_pins()["IO0"]
    check("circuit board: SuperMini in the same place", abs(ex - (pbd.MARGIN[0] + 4 * pbd.PITCH)) < 0.01 and abs(ey - (pbd.MARGIN[1] + pbd.PITCH)) < 0.01, f"pin 0 at {ex:.2f}, {ey:.2f} mm")
    pcv = pcb + pc(*pcl.ESP_BODY) + me.union([pc(*b) for b in pcl.bodies().values()] + [cyl(x, y, zt - 2.5, zt, 6.0) for x, y in cs.PB_HOLES])
    for r in ("J1", "J9", "J10"):                               # 8 mm for the wires of the screw terminals to turn
        a0, b0, a1, b1, _ = pcl.bodies()[r]
        pcv = pcv + (pc(a0 + 1, b1, a1 - 1, b1 + 8, 7, 1) if r == "J1" else pc(a1, b0 + 1, a1 + 8, b1 - 1, 7, 1))
    for n, m in lim:
        overlap(pcv, m, f"circuit board, parts, plugs and wires / {n}", tol=0.01)

    if cs.V2:                                                   # the same boards, turned towards the back on the body's posts
        turn = lambda m: m.translate((-x0 - cs.PB[0], -y0, -z1)).rotate((0, 180, 0)).translate((cs.B2_X0, cs.B2_Y0, cs.B2_Z0))
        spk2 = cyl(*cs.SPK2, cs.SPK2_SEAT + 0.01, cs.SPK2_SEAT + 6.0, cs.SPK_D) + cyl(*cs.SPK2, cs.FACE + 4, cs.SPK2_SEAT + 0.01, 30.0)
        mp3 = box(cs.COLUMN_X - 18, cs.COLUMN_X + 12, cs.CEIL_TOP + 1.5, cs.CEIL_TOP + 1.5 + 23, cs.FACE + 0.1, cs.FACE + 14)
        around = [("body", shell), ("panels", panels), ("buttons", btn), ("back", back), ("façade magnets", cs.magnets()[0]), ("speaker, MP3 module", spk2 + mp3)]
        pb = turn(var) + turn(pcv)
        around.append(("panel frame", cs.panel_frame() + me.union([cyl(x, y, cs.FRAME_Z, cs.FRAME_Z + 7, 6.0) for x, y in cs.FRAME_POSTS]) + cs.placed_clips()))
        for n, b in (("perfboard", var), ("circuit board", pcv)):
            for k, m in around:
                overlap(turn(b), m, f"V2: {n}, parts, plugs and wires / {k}", tol=0.01)
        for n, b in (("speaker Ø40, up to 27 mm deep", spk2), ("MP3 module 30 x 23 x 14 mm, wired", mp3)):
            for k, m in around[:5] + around[6:]:
                overlap(b, m, f"V2: {n} / {k}", tol=0.01)
        deep = turn(var + pcv).bounding_box()[5]
        check("V2: room behind the parts of the board", cs.D - deep >= 3, f"{cs.D - deep:.1f} mm")
        drv = me.union([cyl(x, y, cs.B2_Z0 + 2, cs.D + 60, 6.0) for x, y in cs.B2_HOLES])      # head and screwdriver
        overlap(drv, shell + btn, "V2: screwdriver to the four screws of the board / body, buttons", tol=0.01)
        post = me.union([cyl(x, y, cs.B2_Z0 - 6.4, cs.B2_Z0, 2.4) for x, y in cs.B2_HOLES])
        overlap(post, shell, "V2: M3 x 8 screws in their pilots", tol=0.01)
        keep = me.union([box(sx * 39, sx * 63, 120, 145, 30, cs.D) for sx in (-1, 1)])             # hinge lugs and ribs
        left = (back ^ box(-200, 200, cs.CEIL_TOP + 1, 300, 0, cs.D - 4.5)) - keep
        check("V2: nothing deep on the back but the hinges", left.volume() < 0.01, f"{left.volume():.1f} mm3")

    # USB-C input module at the top of the tunnel in the bay block, socket facing down
    pw, pl, pt = cs.USB_PCB
    rw, rh = cs.USB_REC
    ym = cs.USB_MOUTH
    usb_pcb = box(-pw / 2, pw / 2, ym + cs.USB_OVER, ym + cs.USB_OVER + pl, cs.USB_Z0, cs.USB_Z0 + pt)
    usb_rec = (cs.rrect(rw, rh, 0.45 * rh).extrude(7.35).rotate((-90, 0, 0)).translate((0, ym, cs.USB_ZR)))
    usb = usb_pcb + usb_rec
    overlap(usb, shell + back + panels, "USB-C module / body, back (pocket at the top of the tunnel)", tol=0.01)
    plw, plt_, pll = cs.PLUG
    plug = box(-plw / 2, plw / 2, ym - pll, ym, cs.USB_ZR - plt_ / 2, cs.USB_ZR + plt_ / 2)
    overlap(plug, shell + back, f"straight USB-C plug ({pll:.0f} mm) inside the tunnel / body, back", tol=0.01)
    check("straight plug entirely inside the case", ym - pll >= 0, f"its end {ym - pll:.1f} mm above the bottom face")
    zr = cs.USB_ZR
    wall_cable = box(-2.2, 2.2, -80, ym - pll, zr - 2.2, zr + 2.2)
    overlap(wall_cable, shell + back, "wall: cable straight down out of the tunnel", tol=0.01)
    rear_cable = box(-2.2, 2.2, 0.6, ym - pll, zr - 2.2, zr + 2.2) + box(-2.2, 2.2, 0.6, 5.0, zr - 2.2, 90)
    overlap(rear_cable, shell + back, "table: cable bent backwards out of the rear opening", tol=0.01)
    for sx in (-1, 1):
        v = max(((usb + plug) ^ cs.remote_envelope(sx, out)).volume() for out in (0, 20, 60))
        check(f"USB-C module and plug clear of the {'left' if sx > 0 else 'right'} remote", v < 0.01, f"{v:.2f} mm3")

    # bay and remotes
    for sx in (-1, 1):
        v = max(((shell + back) ^ cs.remote_envelope(sx, out)).volume() for out in np.arange(0, cs.REM_L + 10, 5))
        check(f"remote {'left' if sx > 0 else 'right'} slides in and out", v < 0.5,
              f"max overlap {v:.1f} mm3, every 5 mm")
    lips = (cs.REM_H - cs.SLOT_H) / 2
    check("front lips hold the remote", lips >= 4, f"{lips:.1f} mm above and below the slot")
    reach = cs.REM_L + cs.CENTRE / 2 + cs.CLR - (cs.W / 2 - cs.FINGER[0])
    check("finger groove behind the remote's end", reach >= 10, f"{reach:.1f} mm of its back reachable")
    gap = cs.W / 2 - (cs.CENTRE / 2 + cs.CLR + cs.REM_L)
    check("remote end flush with the side", 0 <= gap <= 3, f"{gap:.1f} mm recessed")
    zc = cs.REM_Z0 + rm.CONN_Z
    body = me.union([box(sx * (cs.CENTRE / 2 - CONN_BODY), sx * cs.CENTRE / 2,
                         cs.BAY_MID - cs.CONN[0] / 2, cs.BAY_MID + cs.CONN[0] / 2, zc - cs.CONN[1] / 2,
                         zc + cs.CONN[1] / 2) for sx in (-1, 1)])
    chan = cs.CENTRE - 2 * CONN_BODY
    if not cs.V2:
        check("charging connectors back to back: solder tails and bent wires fit the channel", chan >= 0,
          f"{chan:.1f} mm left between the two connectors' wired backs ({cs.CENTRE - 2 * cs.CONN_DEPTH:.1f} mm channel)")
    open_back = Manifold() if cs.V2 else me.union([box(sx * (cs.CENTRE / 2 - CONN_BODY), sx * (cs.CENTRE / 2 - cs.CONN_DEPTH),
                              cs.BAY_MID - 1.5, cs.BAY_MID + 1.5, zc - 4.5, zc + 4.5) for sx in (-1, 1)])
    overlap(open_back, shell + back, "connector solder tails and wires / body (channel)", tol=0.01)

    # the real connectors, 3.9 mm deep, on their printed shims (version 2: straight in their pockets)
    ln, wd, dp = rm.CONN_REAL
    zb = cs.CONN_DEPTH - dp + 0.1
    pins = me.union([cyl(x, 0, zb - 1.5, zb, 1.8) for x in (-3.81, -1.27, 1.27, 3.81)])     # tails and solder
    real = box(-ln / 2, ln / 2, -wd / 2, wd / 2, zb, zb + dp) + pins
    overlap(real, rm.pogo_shim(), "3.9 mm pogo connector, solder tails / shim", tol=0.01)
    for sx in (-1, 1):
        put = lambda m: m.rotate((0, sx * 90, 0)).translate((sx * (cs.CENTRE / 2 - cs.CONN_DEPTH), cs.BAY_MID, zc))
        side = "left" if sx > 0 else "right"
        if cs.V2:
            overlap(put(real), shell + back, f"V2: 3.9 mm pogo connector, solder tails / {side} bay (no shim)", tol=0.01)
            v = (put(real).translate((-0.3 * sx, 0, 0)) ^ shell).volume()
            check(f"V2: the {side} pocket stops the connector", v > 1, f"{v:.1f} mm3 in the way 0.3 mm further")
        else:
            overlap(put(rm.pogo_shim() + real), shell + back, f"pogo shim and connector / body ({side} bay)", tol=0.01)
    put = lambda m: m.rotate((0, -90, 0)).translate((rm.CONN_DEPTH, rm.H / 2, rm.CONN_Z))
    overlap(put(real), rm.front_shell() + rm.back(), "3.9 mm pogo connector, solder tails / remote (no shim)", tol=0.01)
    push = put(real).translate((0.3, 0, 0)) ^ rm.front_shell()
    check("remote: the pocket stops the connector", push.volume() > 1, f"{push.volume():.1f} mm3 in the way 0.3 mm further")

    # removable façade plate
    plate = cs.facade()
    mb, mp = cs.magnets()
    overlap(plate, shell, "façade plate (pins in their holes) / body", tol=0.01)
    overlap(mb, shell, "façade magnets / body (seats)", tol=0.01)
    overlap(mp, plate, "façade magnets / plate (pockets)", tol=0.01)
    seats = me.union([cyl(x, y, 0, cs.FMAG_BODY_T + cs.FMAG_RECESS, cs.FMAG_D) for x, y in cs.FMAG_POS])
    solid = (seats ^ cs.outline(0, cs.FACE)).volume() / seats.volume()
    check("body magnet seats inside the face", solid > 0.999 and cs.FMAG_BODY_T + cs.FMAG_RECESS < cs.FACE,
          f"{solid * 100:.1f} % in the face, {cs.FACE - cs.FMAG_BODY_T - cs.FMAG_RECESS:.1f} mm ledge behind")
    pk = me.union([cyl(x, y, -cs.FMAG_PLATE_T - cs.FMAG_RECESS, 0, cs.FMAG_D) for x, y in cs.FMAG_POS])
    solid = (pk ^ (cs.outline(-cs.FACADE_T, 0) - cs.facade_window())).volume() / pk.volume()
    skin = cs.FACADE_T - cs.FMAG_PLATE_T - cs.FMAG_RECESS
    check("plate magnet pockets inside the plate", solid > 0.999 and skin >= 0.4,
          f"{solid * 100:.1f} % in the plate, {skin:.1f} mm skin in front")
    holes = me.union([cyl(x, y, 0, cs.PIN_L + 0.2, cs.PIN_D + 0.4) for x, y in cs.PIN_POS])
    solid = (holes ^ cs.outline(0, cs.FACE)).volume() / holes.volume()
    check("pin holes inside the face", solid > 0.999, f"{solid * 100:.1f} %")
    for sx in (-1, 1):
        btn_r = rm.internals()["bezel"] + rm.internals()["cap"]
        v = max((cs.place(btn_r, sx, out) ^ plate).volume() for out in np.arange(0, cs.REM_L + 10, 5))
        check(f"remote {'left' if sx > 0 else 'right'} button / façade slot", v < 0.01, f"max overlap {v:.2f} mm3")
    proud = -(cs.REM_Z0 - rm.BEZEL_T - rm.CAP) - cs.FACADE_T
    check("remote buttons stand proud of the façade", proud >= 3, f"{proud:.1f} mm to grab")
    clear = cs.FWX - (cs.FW0 + cs.FACADE_T * np.tan(np.radians(67)))
    check("façade window clear of a 67° sight line", clear >= -1e-6, f"{clear:+.2f} mm")
    check("room for the labels above the screen", cs.LABEL_BAND >= 5, f"{cs.LABEL_BAND:.1f} mm")
    overlap(cs.buttons(), plate, "top buttons / façade", tol=0.01)

    # optional speaker in its seat over the vents
    spk = cyl(0, cs.H - cs.SPK_Y_FROM_TOP, cs.D - 6.0, cs.D - 0.01, cs.SPK_D)
    if not cs.V2:
        overlap(spk, shell + back + panels + esp + pb + cs.buttons(), "speaker Ø40 x 6 in its seat / case, panels, boards, buttons", tol=0.01)
    # fold-out kickstand + rear USB-C access window
    kick = cs.kickstand()
    overlap(kick, back, "kickstand (closed) / back", tol=0.05)
    overlap(kick, shell + panels + esp + pb, "kickstand (closed) / shell and internals", tol=0.05)
    kb, bb = kick.bounding_box(), back.bounding_box()
    check("kickstand sits flush with the back (wall mounting)", abs(kb[5] - bb[5]) < 0.05,
          f"kickstand outer z = {kb[5]:.2f} mm, back outer z = {bb[5]:.2f} mm")
    swing_ov = max((cs.place_kickstand(a) ^ back).volume() for a in range(0, int(cs.KICK_OPEN) + 1, 5))
    check(f"kickstand swings freely 0..{int(cs.KICK_OPEN)}°", swing_ov < 0.1, f"max overlap {swing_ov:.2f} mm3")
    # hinge pins: headless M3 x 16 screws, slid and driven along x from outside each outer lug
    for sx in (-1, 1):
        pin = cs.xcyl(cs.KICK_Y[1], cs.KICK_PIVOT_Z, sx * (cs.KICK_KNUCKLE[0] - 0.15), sx * (cs.KICK_KNUCKLE[1] + 22), 3.0)
        key = cs.xcyl(cs.KICK_Y[1], cs.KICK_PIVOT_Z, sx * (cs.KICK_KNUCKLE[1] + 5), sx * 99, 1.8)
        overlap(pin + key, back + kick + pb, f"{'left' if sx > 0 else 'right'} headless hinge pin and its hex key / back, kickstand, power board", tol=0.05)
        x = sx * (cs.KICK_X[1] + cs.KICK_CLR - 0.3)
        root = (back ^ box(x - 0.05, x + 0.05, 120, 145, 30, cs.D)).volume() / 0.1
        check("hinge lug rooted in the plate beside the recess", root > 60, f"{root:.0f} mm2 of section")
    stop_ov = (cs.place_kickstand(cs.KICK_OPEN + 4) ^ back).volume()
    check(f"kickstand hard-stops past {int(cs.KICK_OPEN)}°", stop_ov > 1.0, f"stop engagement {stop_ov:.1f} mm3 at {int(cs.KICK_OPEN + 4)}°")
    # on a table: the case on its back bottom edge, the crossbar on the table
    case_all = shell + back + plate
    kick_open = cs.place_kickstand(cs.KICK_OPEN)
    lo, hi = 0.0, 60.0
    for _ in range(40):
        mid = (lo + hi) / 2
        low_k = kick_open.rotate((mid, 0, 0)).bounding_box()[1]
        low_c = case_all.rotate((mid, 0, 0)).bounding_box()[1]
        lo, hi = (mid, hi) if low_k > low_c else (lo, mid)
    check("kickstand: screen leans back 25..35° on a table", 25 <= hi <= 35, f"{hi:.1f}° at {cs.KICK_OPEN:.0f}° open")
    kmb, kmk = cs.kickstand_magnets()
    overlap(kmb, back, "kickstand magnets / back (bay block)", tol=0.01)
    overlap(kmk, kick, "kickstand magnets / kickstand (crossbar)", tol=0.01)
    # on the table: the cable leaves through the rear opening, above the table, clear of the kickstand
    tilt = hi
    low_c = case_all.rotate((tilt, 0, 0)).bounding_box()[1]
    zr = cs.USB_ZR
    inside = box(-2.2, 2.2, 0.6, 5.0, zr - 2.2, cs.D + cs.BACK_T).rotate((tilt, 0, 0))
    gap = inside.bounding_box()[1] - low_c
    check("on a table: cable leaves the rear opening above the table", gap >= -0.01, f"{gap:.1f} mm above the table at the back edge")
    rear = box(-2.2, 2.2, 0.6, 5.0, zr - 2.2, 120)
    overlap(rear, kick_open, "on a table: rear cable / open kickstand", tol=0.01)
    closed_wall = box(-2.2, 2.2, -80, cs.USB_MOUTH - cs.PLUG[2], zr - 2.2, zr + 2.2)
    overlap(closed_wall, kick, "on the wall: cable down / folded kickstand", tol=0.01)

    printed_parts(shell, back, plate, kick)

    # remote itself
    rok, rrows = rm.checks()
    for s, n, d in rrows:
        check("remote: " + n, s.strip() == "OK", d)

    # screws
    engage = M3_LEN - me.BACK_T
    check("M3 screws engage the bosses", 5 <= engage <= 15, f"{engage:.1f} mm in a 16 mm pilot")
    pb_engage = cs.PB_SCREW - cs.PB[2]
    pb_pilot = (cs.D + 1.8) - cs.PB_Z1
    if not cs.V2:
        check("M3 x 8 power board screws clear pilot bottom", 5 <= pb_engage < pb_pilot and me.BACK_T - 1.8 >= 1.0,
              f"{pb_engage:.1f} mm in a {pb_pilot:.1f} mm pilot ({me.BACK_T - 1.8:.1f} mm back wall left)")
    check("wall screw head fits the keyhole pocket", WALL_HEAD_T < 3.0 and WALL_HEAD_D < me.KEY_HEAD,
          f"head {WALL_HEAD_D} x {WALL_HEAD_T} mm, pocket {me.KEY_HEAD} x 3 mm "
          f"-> screw sticks out {me.BACK_T + WALL_HEAD_T + 0.3 + WALL_PADS:.1f} mm from the wall ({WALL_PADS:.0f} mm pads)")

    w = max(len(r[1]) for r in rows)
    print(f"Case: {cs.W} x {cs.H} x {cs.D + cs.BACK_T + cs.FACADE_T:.1f} mm (façade included)")
    for status, name, detail in rows:
        print(f"{status}  {name:{w}s}  {detail}")
    print("\nAll checks passed." if ok else "\nSome checks FAILED.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
