#!/usr/bin/env python3
"""
Concept study: arcade buttons beside the screen, two small front buttons (undo, reset),
and a bay under the screen where the two remotes slide in from the sides and charge.

Not a finished part: the remote is a placeholder box (REM_*) until its real dimensions are known.
Same frame as matrix_enclosure.py: x horizontal, y up from the bottom, z depth (0 = front face).

Usage: [ARC_POS=face|top] python3 docking_bay.py [SITE_DIR]
       checks the fit, and writes SITE_DIR/mesh/ for the viewer
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import matrix_enclosure as me                                     # noqa: E402
import remote as rm                                               # noqa: E402
from matrix_enclosure import box, cyl, rrect, union, CrossSection, Manifold, Q   # noqa: E402

# ------------------------------------------------------------------ PARAMETERS
# remote: see remote.py
REM_L, REM_H, REM_T = rm.L, rm.H, rm.T
REM_BEZEL = rm.BEZEL    # collar of its button, which slides through the front slot
CLR = 0.5               # clearance around a remote in the bay
CENTRE = 16.0           # central block holding the two charging connectors
CONN = (4.0, 15.0)      # connector face y x z (Adafruit 5360), CONN_DEPTH deep
CONN_DEPTH = 5.6
DISCS = False           # steel discs for the remote's magnets: not needed in the bay (nothing pulls the
DISC_D, DISC_T = 12.0, 1.5   # remote out sideways, the connector magnets hold it) and they add friction
FINGER = (14.0, 20.0, 7.0)   # finger groove behind the outer end of each remote: length, height, depth
# buttons on the front
ARC_HOLE, ARC_NUT, ARC_DEPTH = 30.0, 38.0, 40.0   # arcade: hole, nut, depth with spade terminals
MINI_HOLE, MINI_NUT, MINI_DEPTH = 12.0, 16.0, 24.0  # 12 mm momentary push button
MINI_DY = 40.0          # "face": mini buttons this far below the arcade buttons
MINI_POS = "top"        # "face" (under the arcade buttons) or "top" (on the top edge, label + arrow on the face)
MINI_TOP_Z = 21.0       # "top": depth of the buttons in the top edge
LABELS = {1: "undo", -1: "reset"}   # side (+x = left seen from the front) -> label in the white inlay
LABEL_SIZE = 6.0        # font size (bold), ~4.5 mm tall
LABEL_ARROW = False     # small arrow pointing up to the button (the text alone, right under it, is cleaner)
# where the arcade buttons go: "face" (beside the screen) or "top" (on the top edge, above the same spot)
ARC_POS = os.environ.get("ARC_POS", "top")
ARC_EXTRA_D = 3.0       # "top": the case gets this much deeper, the Ø38 nut stands in the depth
MINI_TOP_X = 30.0       # "top": the mini buttons move towards the centre, above the screen

WALL, FACE, BACK_T = me.WALL, me.FACE, me.BACK_T
D = me.SHELL_D + (ARC_EXTRA_D if ARC_POS == "top" else 0.0)
if ARC_POS == "top":
    MINI_POS = "top"
POCKET, TOP = me.POCKET, me.TOP_MARGIN
GUIDE = 1.6             # guide frame around the panels
BAY_H = REM_H + 2 * CLR
CEIL = WALL + BAY_H                         # bottom of the bay ceiling
CEIL_TOP = CEIL + WALL
# width: room for the arcade nut beside the screen, and for two remotes end to end
W = round(max(2 * (POCKET / 2 + GUIDE + ARC_NUT + 2 + WALL), CENTRE + 2 * (CLR + REM_L) + 2), 1)
POCKET_Y0 = CEIL_TOP + GUIDE + 0.2
H = round(POCKET_Y0 + POCKET + TOP, 1)
YC = POCKET_Y0 + POCKET / 2
BTN_X = (POCKET / 2 + GUIDE + W / 2 - WALL) / 2
MINI_Y = YC - MINI_DY
MINI_X = MINI_TOP_X if ARC_POS == "top" else BTN_X
ARC_X = BTN_X - (3.0 if ARC_POS == "top" else 0.0)   # "top": clear of the rounded inner corner
ARC_Z = (FACE + D - 3) / 2                # "top": depth of the arcade buttons, centred between face and back rim
BAY_MID = WALL + BAY_H / 2
REM_Z0 = FACE + 0.2                       # front face of a docked remote
BLOCK_Z = REM_Z0 + REM_T + 0.2            # front of the bay block of the back
REM_BX = CENTRE / 2 + CLR + rm.BTN_X      # x of a docked remote's button
SLOT_H = REM_BEZEL + 1.5
BOSS_X = W / 2 - WALL - me.BOSS_D / 2 + 0.5
BOSS_POS = [(sx * BOSS_X, CEIL_TOP + me.BOSS_D / 2 + 0.5) for sx in (-1, 1)] + \
           [(sx * (BOSS_X if ARC_POS == "face" else POCKET / 2 - 6), H - WALL - me.BOSS_D / 2 + 0.5) for sx in (-1, 1)]
# (with the arcade buttons on top, the top screw bosses move in, above the screen, out of the nut's way)
PILLARS = [(sx * me.SCREEN / 4, YC + sy * me.SCREEN / 4) for sx in (-1, 1) for sy in (-1, 1)]
Z_PANEL_BACK = me.LIP_T + me.STACK


def outline(z0, z1, inset=0.0):
    """rounded at the top, almost square at the bottom so the remotes slide out flush"""
    r = max(me.CORNER_R - inset, 0.5)
    top = rrect(W - 2 * inset, H - 2 * inset, r).translate((0, H / 2))
    bottom = rrect(W - 2 * inset, H / 2, max(1.5 - inset, 0.3)).translate((0, H / 4 + inset / 2))
    return (top + bottom).extrude(z1 - z0).translate((0, 0, z0))


# ------------------------------------------------------------------ PARTS
def ycyl(x, z, y0, y1, d, teardrop=False, cap=None):
    """cylinder along y; teardrop = pointed towards +z (up when printing face down), prints without support;
    cap = cut the point flat this far from the centre (a short bridge), to stay hidden under a bezel"""
    r = d / 2
    a = np.linspace(0, 2 * np.pi, Q, endpoint=False)
    tip = [(x, z + r * 1.414)] if cap is None else [(x - (r * 1.414 - cap), z + cap), (x + (r * 1.414 - cap), z + cap)]
    pts = [(x + r * np.cos(t), z + r * np.sin(t)) for t in a] + (tip if teardrop else [])
    return Manifold.hull_points(np.array([(px, y, pz) for px, pz in pts for y in (y0, y1)]))


def shell(mini=None):
    mini = MINI_POS if mini is None else mini
    c = outline(0, D) - outline(FACE, D + 1, WALL)
    # guide frame, pocket, window (as in the main model)
    c = c + (box(-POCKET / 2 - GUIDE, POCKET / 2 + GUIDE, YC - POCKET / 2 - GUIDE, YC + POCKET / 2 + GUIDE,
                 FACE, me.LIP_T + me.STACK - 0.4) - box(-POCKET / 2, POCKET / 2, YC - POCKET / 2, YC + POCKET / 2, 0, 99))
    # bay ceiling and central connector block
    c = c + box(-W / 2 + WALL - 0.01, W / 2 - WALL + 0.01, CEIL, CEIL_TOP, FACE - 0.01, D)
    c = c + box(-CENTRE / 2, CENTRE / 2, WALL - 0.01, CEIL + 0.01, FACE - 0.01, BLOCK_Z - 0.2)
    for x, y in BOSS_POS:
        c = c + cyl(x, y, FACE, D, me.BOSS_D) - cyl(x, y, D - 16, D + 1, me.SCREW_PILOT)
    c = c - box(-POCKET / 2, POCKET / 2, YC - POCKET / 2, YC + POCKET / 2, me.LIP_T, FACE + 0.01)
    c = c - me.window_cut(me.WINDOW / 2, YC)
    for sx in (-1, 1):
        if ARC_POS == "face":
            c = c - cyl(sx * BTN_X, YC, -1, FACE + 1, ARC_HOLE)
        else:    # flat-topped teardrop: the bridge stays under the Ø34 bezel
            c = c - ycyl(sx * ARC_X, ARC_Z, H - WALL - 1, H + 1, ARC_HOLE, teardrop=True, cap=16.5)
        if mini == "face":
            c = c - cyl(sx * BTN_X, MINI_Y, -1, FACE + 1, MINI_HOLE)
        else:
            c = c - ycyl(sx * MINI_X, MINI_TOP_Z, H - WALL - 1, H + 1, MINI_HOLE, teardrop=True)
        # side openings of the bay: open towards the back, so nothing to bridge when printing face down
        x0, x1 = sorted((sx * (W / 2 - WALL - 1), sx * (W / 2 + 1)))
        c = c - box(x0, x1, WALL, CEIL, FACE, D + 1)
        # front slot for the remote's button collar, from the side to the docked position
        x0, x1 = sorted((sx * (REM_BX - SLOT_H / 2), sx * (W / 2 + 1)))
        c = c - box(x0, x1, BAY_MID - SLOT_H / 2, BAY_MID + SLOT_H / 2, -1, FACE + 1)
        # connector pocket in the central block
        x0, x1 = sorted((sx * (CENTRE / 2 - CONN_DEPTH), sx * (CENTRE / 2 + 1)))
        zc = REM_Z0 + REM_T / 2
        c = c - box(x0, x1, BAY_MID - CONN[0] / 2 - 0.1, BAY_MID + CONN[0] / 2 + 0.1,
                    zc - CONN[1] / 2 - 0.1, zc + CONN[1] / 2 + 0.1)
    # wire channel from the connectors up through the ceiling
    zc = REM_Z0 + REM_T / 2
    c = c - box(-CENTRE / 2 + CONN_DEPTH, CENTRE / 2 - CONN_DEPTH, BAY_MID - 2, CEIL_TOP + 1, zc - 5, zc + 5)
    # USB cable: notch in the right wall, from the back edge, above the bay
    c = c - box(W / 2 - WALL - 1, W / 2 + 1, CEIL_TOP + 12, CEIL_TOP + 26, D - 14, D + 1)
    return c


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


def label_line(txt, x, ytop, size=LABEL_SIZE, gap=1.2, aw=3.6, stem=1.1):
    """one line, arrow pointing up then the text (as read from the front), centred on x, mirrored"""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    tp = TextPath((0, 0), txt, size=size, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    e = tp.get_extents()
    th = e.y1 - e.y0
    tw = e.x1 - e.x0
    x0 = -(aw + gap + tw) / 2                                         # left edge of the arrow
    polys = [np.column_stack((p[:, 0] - e.x0 + x0 + aw + gap, p[:, 1] - e.y1 + ytop)) for p in tp.to_polygons()]
    area = sum(0.5 * np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) for q in polys)
    if area < 0:
        polys = [q[::-1] for q in polys]
    xa = x0 + aw / 2
    cs = CrossSection(polys) + arrow_cs(xa, ytop, h=th, w=aw, stem=stem)
    return cs.mirror((1, 0)).translate((x, 0))


def arrow_cs(x, ytip, h=7.0, w=4.6, stem=1.2):
    head = CrossSection([np.array([(x, ytip), (x - w / 2, ytip - w * 0.8), (x + w / 2, ytip - w * 0.8)])])
    return head + CrossSection.square((stem, h - w * 0.8 + 0.2)).translate((x - stem / 2, ytip - h))


def labels(mini):
    out = []
    for sx, txt in LABELS.items():
        x = sx * BTN_X
        if mini == "face":
            out.append(text_cs(txt, x, MINI_Y - 9.5))
        elif ARC_POS == "top":       # one line in the band above the screen, under the button
            band0, band1 = YC + POCKET / 2 + 1.5 + me.DECO_LINE / 2, H - 3.5     # white frame .. white edge
            mid = (band0 + band1) / 2 + 2.3
            out.append(label_line(txt, sx * MINI_X, mid) if LABEL_ARROW else text_cs(txt, sx * MINI_X, mid))
        elif LABEL_ARROW:
            tip = H - 6.5
            out += [arrow_cs(x, tip), text_cs(txt, x, tip - 8.5)]
        else:
            out.append(text_cs(txt, x, H - 6.5))
    res = out[0]
    for cs in out[1:]:
        res = res + cs
    return res


def deco_white(mini=None):
    mini = MINI_POS if mini is None else mini
    t = me.DECO_LINE
    def ring(w, h, r, th):
        return rrect(w, h, r) - rrect(w - 2 * th, h - 2 * th, max(r - th, 0.3))
    edge = ring(W - 3.0, H - 3.0, me.CORNER_R - 1.5, 2.0).translate((0, H / 2))
    half = POCKET / 2 + 1.5
    frame = ring(2 * half + t, 2 * half + t, 0.5, t).translate((0, YC))
    line = CrossSection.square((t, YC - half - 3.5 + 0.2)).translate((-t / 2, 3.5 - 0.1))
    return edge + frame + line + labels(mini)


def facade_colours(c, mini=None):
    layer = c ^ box(-W, W, -1, H + 1, -1, me.DECO_T)
    white = layer ^ deco_white(mini).extrude(me.DECO_T + 2).translate((0, 0, -1))
    return c - layer, layer - white, white


def back():
    zi = D
    d = outline(D, D + BACK_T)
    feats = []
    rim = outline(zi - 3, zi, WALL + 0.3) - outline(zi - 4, zi + 1, WALL + 1.5)
    for x, y in BOSS_POS:
        rim = rim - cyl(x, y, zi - 5, zi + 1, me.BOSS_D + 3)
    rim = rim - box(-W, W, -1, CEIL_TOP + 0.5, zi - 5, zi + 1)                     # no rim along the bay
    rim = rim - box(W / 2 - 8, W, CEIL_TOP + 11, CEIL_TOP + 27, zi - 5, zi + 1)    # cable notch
    if ARC_POS == "top":                                                            # room for the arcade nuts
        for sx in (-1, 1):
            rim = rim - box(sx * ARC_X - ARC_NUT / 2 - 1, sx * ARC_X + ARC_NUT / 2 + 1, H - 12, H + 1, zi - 5, zi + 1)
    feats.append(rim)
    # bay block: closes the back of the bay, holds the steel discs; flush with the sides
    feats.append(box(-W / 2 + 0.6, W / 2 - 0.6, WALL + 0.2, CEIL - 0.2, BLOCK_Z, zi))
    # pressure pillars
    L = (D - Z_PANEL_BACK) - me.FOAM + me.FOAM_SQUEEZE
    for x, y in PILLARS:
        feats.append(cyl(x, y, zi - L, zi, me.PILLAR_D) - cyl(x, y, zi - L - 1, zi - 1, me.PILLAR_D - 4))
    # Lolin C3 Mini cradle, centred behind the screen
    me.ESP_Y_USB = YC - me.ESP_L / 2
    feats += me.esp32_cradle(zi)
    d = union([d] + feats)
    for x, y in BOSS_POS:
        d = d - cyl(x, y, D - 1, D + BACK_T + 1, me.SCREW_CLEAR)
        d = d - cyl(x, y, D + BACK_T - 1.8, D + BACK_T + 0.01, me.SCREW_CLEAR, 6.6)
    yk = H - 40.0
    for sx in (-1, 1):
        x = sx * me.KEY_X
        d = d - cyl(x, yk, zi - 5, D + BACK_T + 1, me.KEY_HEAD)
        d = d - box(x - me.KEY_SLOT / 2, x + me.KEY_SLOT / 2, yk, yk + me.KEY_TRAVEL, zi - 5, D + BACK_T + 1)
        d = d - cyl(x, yk + me.KEY_TRAVEL, zi - 5, D + BACK_T + 1, me.KEY_SLOT)
        # relief behind the arcade button for its spade terminals
        if ARC_POS == "face":
            d = d - cyl(sx * BTN_X, YC, zi - 1, D + BACK_T + 1, 26.0)
        # steel disc pockets, open towards the remote (top side when printing)
        for f in ((0.25, 0.75) if DISCS else ()):
            xd = sx * (CENTRE / 2 + CLR + f * REM_L)
            d = d - cyl(xd, BAY_MID, BLOCK_Z - 0.01, BLOCK_Z + DISC_T + 0.1, DISC_D + 0.3)
        # finger groove: thumb on the face through the slot, finger behind the remote's end
        fl, fh, fd = FINGER
        x0, x1 = sorted((sx * (W / 2 - fl), sx * (W / 2 + 1)))
        d = d - box(x0, x1, BAY_MID - fh / 2, BAY_MID + fh / 2, BLOCK_Z - 0.01, BLOCK_Z + fd)
    return d


def place(m, sx=1, out=0.0):
    """remote-frame part -> docked on side sx (the left one upside down), pulled out by `out` mm"""
    m = m.translate((CENTRE / 2 + CLR + out, WALL + CLR, REM_Z0))
    return m if sx > 0 else m.rotate((0, 0, 180)).translate((0, 2 * BAY_MID, 0))


ENVELOPE = rm.envelope()


def remote(sx=1, out=0.0):
    return place(ENVELOPE, sx, out)


# ------------------------------------------------------------------ CHECKS
def checks(S, B):
    ok, rows = True, []
    def chk(name, good, detail):
        nonlocal ok
        ok &= bool(good)
        rows.append(("OK " if good else "FAIL", name, detail))
    vol = lambda m: m.volume()
    chk("shell / back", vol(S ^ B) < 1, f"{vol(S ^ B):.1f} mm3")
    # remotes docked, and every position while sliding in
    for sx in (-1, 1):
        v = max(vol((S + B) ^ remote(sx, out)) for out in np.arange(0, REM_L + 10, 5))
        chk(f"remote {'right' if sx > 0 else 'left'} slides in", v < 0.5, f"max overlap {v:.1f} mm3 along the way")
    lip = (REM_H - SLOT_H) / 2
    chk("front lip holds the remote", lip >= 4, f"{lip:.1f} mm above and below the slot")
    reach = REM_L + CENTRE / 2 + CLR - (W / 2 - FINGER[0])
    chk("finger groove behind the remote's end", reach >= 10, f"{reach:.1f} mm of the remote's back reachable")
    gap = W / 2 - (CENTRE / 2 + CLR + REM_L)
    chk("remote end flush with the side", 0 <= gap <= 3, f"{gap:.1f} mm recessed")
    # arcade and mini buttons behind the face
    arc = [(cyl(sx * BTN_X, YC, FACE, FACE + 6, ARC_NUT) + cyl(sx * BTN_X, YC, FACE, FACE + ARC_DEPTH, 24))
           if ARC_POS == "face" else
           (ycyl(sx * ARC_X, ARC_Z, H - WALL - 6, H - WALL, ARC_NUT) +
            ycyl(sx * ARC_X, ARC_Z, H - WALL - ARC_DEPTH, H - WALL, 24))
           for sx in (-1, 1)]
    btn = union(arc +
                [(cyl(sx * BTN_X, MINI_Y, FACE, FACE + 3, MINI_NUT) + cyl(sx * BTN_X, MINI_Y, FACE, FACE + MINI_DEPTH, 12))
                 if MINI_POS == "face" else
                 (ycyl(sx * MINI_X, MINI_TOP_Z, H - WALL - 3, H - WALL, MINI_NUT) +
                  ycyl(sx * MINI_X, MINI_TOP_Z, H - WALL - MINI_DEPTH, H - WALL, 12))
                 for sx in (-1, 1)])
    chk("buttons / shell, back", vol(btn ^ (S + B)) < 0.5, f"{vol(btn ^ (S + B)):.1f} mm3")
    panels = box(-me.SCREEN / 2, me.SCREEN / 2, YC - me.SCREEN / 2, YC + me.SCREEN / 2,
                 me.LIP_T + me.DIFF_T + me.GRID_H, Z_PANEL_BACK)
    chk("panels / shell, back", vol(panels ^ (S + B)) < 0.5, f"{vol(panels ^ (S + B)):.1f} mm3")
    chk("buttons / panels", vol(btn ^ panels) < 0.5, f"{vol(btn ^ panels):.1f} mm3")
    w = max(len(r[1]) for r in rows)
    for s, n, d in rows:
        print(f"{s}  {n:{w}s}  {d}")
    return ok


def write_json(m, path):
    t = me.to_trimesh(m)
    t.merge_vertices()
    with open(path, "w") as f:
        json.dump({"v": np.round(t.vertices, 3).ravel().tolist(), "i": t.faces.ravel().tolist()}, f,
                  separators=(",", ":"))


def main():
    S, B = shell(), back()
    print(f"Case: {W} x {H} x {D + BACK_T} mm (current design: {me.W} x {me.H} x {me.SHELL_D + BACK_T})")
    ok = checks(S, B)
    if len(sys.argv) > 1:
        out = os.path.join(sys.argv[1], "mesh")
        os.makedirs(out, exist_ok=True)
        # one set per placement of the arcade buttons (run with ARC_POS=face and ARC_POS=top)
        parts = {f"back_{ARC_POS}": B,
                 "grid": me.grid().translate((0, YC, me.LIP_T + me.DIFF_T))}
        for k, m in zip(("black", "blue", "white"), facade_colours(S)):
            parts[f"shell_{k}_{ARC_POS}"] = m
        for k, m in parts.items():
            write_json(m, os.path.join(out, k + ".json"))
        # the remote, in its own frame (the page places it): printed parts then purchased parts
        os.makedirs(os.path.join(out, "remote"), exist_ok=True)
        rb, rf, rw = rm.facade_colours(rm.front_shell())
        rparts = {"front_black": rb, "front_blue": rf, "front_white": rw, "back": rm.back(), **rm.internals()}
        for k, m in rparts.items():
            write_json(m, os.path.join(out, "remote", k + ".json"))
        dims = dict(W=W, H=H, D=D, BACK_T=BACK_T, YC=YC, BTN_X=BTN_X, MINI_Y=MINI_Y, BAY_MID=BAY_MID,
                    CENTRE=CENTRE, CLR=CLR, REM_L=REM_L, REM_H=REM_H, REM_T=REM_T, REM_Z0=REM_Z0,
                    WALL=WALL, LIP_T=me.LIP_T, old_W=me.W, old_H=me.H, BAY_X0=CENTRE / 2 + CLR, REM_Y0=WALL + CLR,
                    R_BTN_X=rm.BTN_X, MINI_TOP_Z=MINI_TOP_Z, MINI_POS=MINI_POS,
                    ARC_POS=ARC_POS, ARC_X=ARC_X, ARC_Z=ARC_Z, MINI_X=MINI_X, LABELS=LABELS, R_LED_X=rm.LED_X, R_T=rm.T, remote_parts=list(rparts))
        with open(os.path.join(out, f"dims_{ARC_POS}.json"), "w") as f:
            json.dump(dims, f)
        print(f"meshes written to {out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
