#!/usr/bin/env python3
"""
Builds the KiCad board from layout.py: footprints, tracks (small two-layer router), copper zones, KiCad's own
design rule check, then the Gerber archive to send to a manufacturer.

Needs KiCad 7 or later (its Python module and kicad-cli). Usage: python3 make_pcb.py
"""
import glob
import heapq
import json
import os
import re
import subprocess
import sys
import zipfile

import pcbnew
from pcbnew import B_Cu, F_Cu, FromMM, VECTOR2I

import layout as lay

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "scoreboard_power.kicad_pcb")
LIB = "/usr/share/kicad/footprints/"
FP = {"xh2": ("Connector_JST", "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"),
      "xh3": ("Connector_JST", "JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical"),
      "xh4": ("Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical"),
      "pin2": ("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical"),
      "res": ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"),
      "diode": ("Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal"),
      "cap": ("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm"),
      "esp": ("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical")}
WIDTH = {"BAY_L": 1.5, "BAY_R": 1.5, "VESP": 1.0, "LED_L": 0.5, "LED_R": 0.5}      # the other signals: 0.35 mm
ANTENNA = (13.0, 0.0, 29.6, 11.0)              # no copper zone under the antenna end of the SuperMini
CLR = 0.25
P = lambda x, y: VECTOR2I(FromMM(x), FromMM(y))


def firmware_pins():
    """the pins the firmware really uses must be the ones wired here"""
    src = "".join(open(f).read() for f in glob.glob(HERE + "/../firmware/scoreboard/**/*.[ch]*", recursive=True))
    want = {"PIN_LEFT_BTN": "LEFT", "PIN_RIGHT_BTN": "RIGHT", "PIN_UNDO": "UNDO", "PIN_RESET": "RESET",
            "PIN_BUZZER": "BUZZER", "PIN_VOICE_TX": "TX", "PIN_VOICE_RX": "RX"}
    for name, net in want.items():
        n = re.search(rf"#define\s+{name}\s+(\d+)", src).group(1)
        assert lay.ESP_NET["IO" + n] == net, (name, n)
    n = re.search(r"#define\s+(?:DATA_PIN|LED_PIN|PIN_LED\w*|PIN_DATA)\s+(\d+)", src)
    assert n and lay.ESP_NET["IO" + n.group(1)] == "DATA", "LED data pin"


def build():
    b = pcbnew.CreateEmptyBoard()
    ds = b.GetDesignSettings()
    ds.m_TrackMinWidth, ds.m_MinClearance, ds.m_CopperEdgeClearance = FromMM(0.2), FromMM(0.2), FromMM(0.4)
    nets = {}

    def net(name):
        if name not in nets:
            nets[name] = pcbnew.NETINFO_ITEM(b, name)
            b.Add(nets[name])
        return nets[name]

    def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, a=0, th=None):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s)
        t.SetPosition(P(x, y))
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
        t.SetTextThickness(FromMM(th or max(0.15, size * 0.16)))
        t.SetTextAngleDegrees(a)
        t.SetLayer(layer)
        t.SetMirrored(layer == pcbnew.B_SilkS)
        b.Add(t)

    def line(x0, y0, x1, y1, layer=pcbnew.F_SilkS, w=0.15, owner=None):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(x0, y0)), s.SetEnd(P(x1, y1)), s.SetLayer(layer), s.SetWidth(FromMM(w))
        b.Add(s)

    def pad(fp, num, x, y, d, drill, square=False):
        p = pcbnew.PAD(fp)
        p.SetNumber(num)
        p.SetShape(pcbnew.PAD_SHAPE_RECT if square else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetSize(VECTOR2I(FromMM(d), FromMM(d)))
        p.SetDrillSize(VECTOR2I(FromMM(drill), FromMM(drill)))
        p.SetPos0(P(x, y)), p.SetPosition(P(x, y))
        fp.Add(p)

    def own(kind):
        """generic 5.08 mm parts: blue screw terminal, radial polyfuse"""
        fp = pcbnew.FOOTPRINT(b)
        x0, y0, x1, y1, _ = lay.BODY[kind]
        d, drill = (2.6, 1.4) if kind == "term" else (2.0, 1.0)
        pad(fp, "1", 0, 0, d, drill, square=kind == "term")
        pad(fp, "2", 5.08, 0, d, drill)
        segs = [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]
        if kind == "term":
            segs.append((x0, 2.6, x1, 2.6))            # wire side
        for u in segs:
            s = pcbnew.FP_SHAPE(fp)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart0(P(u[0], u[1])), s.SetEnd0(P(u[2], u[3])), s.SetLayer(pcbnew.F_SilkS), s.SetWidth(FromMM(0.15))
            s.SetDrawCoord()
            fp.Add(s)
        return fp

    def place(ref, kind, x, y, a, pin_nets, value):
        fp = own(kind) if kind in ("term", "fuse") else pcbnew.FootprintLoad(LIB + FP[kind][0] + ".pretty", FP[kind][1])
        fp.SetReference(ref), fp.SetValue(value)
        fp.Reference().SetVisible(False), fp.Value().SetVisible(False)
        for it in list(fp.GraphicalItems()):           # the board has its own readable labels
            if isinstance(it, pcbnew.FP_TEXT):
                it.SetVisible(False)
        b.Add(fp)
        fp.SetPosition(P(x, y)), fp.SetOrientationDegrees(a)
        for n, name in enumerate(pin_nets, 1):
            if name:
                fp.FindPadByNumber(str(n)).SetNet(net(name))

    for ref, (kind, x, y, a, pn, _, value) in lay.PARTS.items():
        place(ref, kind, x, y, a, pn, value)
    for ref, x, col in (("U1A", lay.ESP_X[0], lay.ESP_LEFT), ("U1B", lay.ESP_X[1], lay.ESP_RIGHT)):
        place(ref, "esp", x, lay.ESP_Y0, 0, [lay.ESP_NET.get(p) for p in col], "ESP32-C3 SuperMini, 8-pin socket")
    for i, (x, y) in enumerate(lay.HOLES):
        fp = pcbnew.FootprintLoad(LIB + "MountingHole.pretty", "MountingHole_3.2mm_M3")
        fp.SetReference(f"H{i + 1}"), fp.Reference().SetVisible(False), fp.Value().SetVisible(False)
        for it in list(fp.GraphicalItems()):
            if isinstance(it, pcbnew.FP_TEXT):
                it.SetVisible(False)
        b.Add(fp), fp.SetPosition(P(x, y))
    for u in ((0, 0, lay.W, 0), (lay.W, 0, lay.W, lay.H), (lay.W, lay.H, 0, lay.H), (0, lay.H, 0, 0)):
        line(*u, layer=pcbnew.Edge_Cuts, w=0.1)
    return b, nets, text, line


# ------------------------------------------------------------------ ROUTER: A* on a 0.25 mm grid, two layers
G = 0.25
NX, NY = int(lay.W / G) + 1, int(lay.H / G) + 1


def route(b, nets):
    pads = [(p.GetNetname(), p.GetPosition().x / 1e6, p.GetPosition().y / 1e6, max(p.GetSize().x, p.GetSize().y) / 2e6,
             p.GetShape() != pcbnew.PAD_SHAPE_CIRCLE) for p in b.GetPads()]
    tracks = []                                        # (net, layer, x0, y0, x1, y1, half width)
    vias = []

    def blocked(name, half):
        """grids of forbidden centres for a track of this net"""
        bad = [bytearray(NX * NY), bytearray(NX * NY)]
        def disc(l, x, y, r):
            for i in range(max(0, int((x - r) / G)), min(NX, int((x + r) / G) + 2)):
                for j in range(max(0, int((y - r) / G)), min(NY, int((y + r) / G) + 2)):
                    if (i * G - x) ** 2 + (j * G - y) ** 2 < r * r - 1e-9:
                        bad[l][j * NX + i] = 1
        for n, x, y, r, square in pads:
            if n != name:
                for l in (0, 1):
                    k = r if square else 0             # a square pad = discs at its four corners and its middle
                    for sx, sy in {(-k, -k), (k, -k), (-k, k), (k, k), (0, 0)}:
                        disc(l, x + sx, y + sy, (0 if sx else r) + half + CLR)
        for x, y in lay.HOLES:
            for l in (0, 1):
                disc(l, x, y, 3.3 + half)
        for n, l, x0, y0, x1, y1, h in tracks:
            if n != name:
                k = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / G))
                for t in range(k + 1):
                    disc(l, x0 + (x1 - x0) * t / k, y0 + (y1 - y0) * t / k, h + half + CLR)
        for n, x, y in vias:
            if n != name:
                for l in (0, 1):
                    disc(l, x, y, 0.4 + half + CLR)
        m = 0.5 + half
        for i in range(NX):
            for j in range(NY):
                if not (m <= i * G <= lay.W - m and m <= j * G <= lay.H - m):
                    bad[0][j * NX + i] = bad[1][j * NX + i] = 1
        return bad

    def connect(name):
        half = WIDTH.get(name, 0.35) / 2
        pts = [(x, y) for n, x, y, *_ in pads if n == name]
        bad, badv = blocked(name, half), blocked(name, max(half, 0.4))
        cell = lambda x, y: round(y / G) * NX + round(x / G)
        done, todo = [pts[0]], pts[1:]
        starts = {(l, cell(*pts[0])) for l in (0, 1)}
        while todo:
            todo.sort(key=lambda p: min(abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in done))
            goal = todo.pop(0)
            gc = cell(*goal)
            gi, gj = gc % NX, gc // NX
            for l in (0, 1):
                bad[l][gc] = 0
            est = lambda c: max(abs(c % NX - gi), abs(c // NX - gj))
            cost, prev = {s + (0,): 0 for s in starts}, {}
            heap = [(est(s[1]), s + (0,)) for s in starts]
            heapq.heapify(heap)
            end = None
            while heap:
                f, s = heapq.heappop(heap)
                l, c, d0 = s
                g = cost[s]
                if f > g + est(c) + 1e-6:
                    continue
                if c == gc:
                    end = s
                    break
                i, j = c % NX, c // NX
                for d, (di, dj) in enumerate(((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)), 1):
                    if not (0 <= i + di < NX and 0 <= j + dj < NY) or bad[l][c + dj * NX + di]:
                        continue
                    turn = 0 if not d0 else min(abs(d - d0), 8 - abs(d - d0))
                    if turn > 2:
                        continue
                    ng = g + (1.414 if di and dj else 1.0) * (1.0 if l == 0 else 1.15) + turn * 0.7
                    t = (l, c + dj * NX + di, d)
                    if ng < cost.get(t, 1e9):
                        cost[t], prev[t] = ng, s
                        heapq.heappush(heap, (ng + est(t[1]), t))
                if not badv[0][c] and not badv[1][c]:
                    t = (1 - l, c, 0)
                    if g + 14 < cost.get(t, 1e9):
                        cost[t], prev[t] = g + 14, s
                        heapq.heappush(heap, (g + 14 + est(c), t))
            if end is None:
                return False
            path = [end]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            path.reverse()
            xy = [((c % NX) * G, (c // NX) * G) for _, c, _ in path]
            near = lambda p: next((q for q in pts if abs(q[0] - p[0]) < G and abs(q[1] - p[1]) < G and cell(*q) == cell(*p)), None)
            k = 0
            run = [xy[0]]
            for n in range(1, len(path) + 1):
                if n == len(path) or path[n][0] != path[n - 1][0]:
                    q = [run[0]]                        # keep the corners only
                    for m in range(1, len(run) - 1):
                        a, c, e = run[m - 1], run[m], run[m + 1]
                        if (round(c[0] - a[0], 6), round(c[1] - a[1], 6)) != (round(e[0] - c[0], 6), round(e[1] - c[1], 6)):
                            q.append(c)
                    if len(run) > 1:
                        q.append(run[-1])
                    for a, e in zip(q, q[1:]):
                        tracks.append((name, path[n - 1][0], *a, *e, half))
                    for z in (q[0], q[-1]):             # from the grid to the exact pad centre
                        w = near(z)
                        if w and w != z:
                            tracks.append((name, path[n - 1][0], *w, *z, half))
                    if n < len(path):
                        vias.append((name, *xy[n]))
                        run = [xy[n]]
                else:
                    run.append(xy[n])
            starts |= {(s[0], s[1]) for s in path} | {(l, gc) for l in (0, 1)}
            done.append(goal)
        return True

    order = [n for n in nets if n not in ("5V", "GND")]
    span = lambda n: sum(abs(x - y) for x, y in zip(*[[q[k] for q in pads if q[0] == n][:2] for k in (1, 2)]))
    order.sort(key=lambda n: (-WIDTH.get(n, 0), span(n)))
    for attempt in range(40):                          # a net that fails goes first in the next attempt
        tracks.clear(), vias.clear()
        bad = next((n for n in order if not connect(n)), None)
        if bad is None:
            break
        order.remove(bad)
        order.insert(0, bad)
    else:
        sys.exit(f"no route for {bad}")
    for n, l, x0, y0, x1, y1, h in tracks:
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(x0, y0)), t.SetEnd(P(x1, y1)), t.SetWidth(FromMM(2 * h))
        t.SetLayer(B_Cu if l else F_Cu), t.SetNet(nets[n])
        b.Add(t)
    for n, x, y in vias:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(P(x, y)), v.SetDrill(FromMM(0.4)), v.SetWidth(FromMM(0.8)), v.SetNet(nets[n])
        b.Add(v)
    print(f"Routed: {len(tracks)} segments, {len(vias)} vias, attempt {attempt + 1}")


def zones(b, nets):
    for fp in b.GetFootprints():                       # thinner spokes where the current is small
        if fp.GetReference() not in ("J1", "J2", "C1", "F1", "F2", "J3", "J4"):
            for p in fp.Pads():
                p.SetThermalSpokeWidth(FromMM(0.5))
                if (fp.GetReference(), p.GetNumber()) == ("U1A", "7"):      # ESP32 ground, boxed in by two tracks
                    p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    def outline(z, pts):
        o = z.Outline()
        o.NewOutline()
        for x, y in pts:
            o.Append(FromMM(x), FromMM(y))
    for name, layer in (("5V", F_Cu), ("GND", B_Cu)):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer), z.SetNet(nets[name])
        z.SetLocalClearance(FromMM(0.3)), z.SetMinThickness(FromMM(0.3))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(FromMM(0.35)), z.SetThermalReliefSpokeWidth(FromMM(1.0))
        outline(z, ((0.5, 0.5), (lay.W - 0.5, 0.5), (lay.W - 0.5, lay.H - 0.5), (0.5, lay.H - 0.5)))
        b.Add(z)
    x0, y0, x1, y1 = ANTENNA
    keep = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
    for x, y in lay.HOLES:                             # metal screw heads: no zone under them
        keep.append([(x + 3.3 * a, y + 3.3 * c) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for pts in keep:
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowCopperPour(True), z.SetDoNotAllowTracks(False), z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False), z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        ls.AddLayer(F_Cu), ls.AddLayer(B_Cu)
        z.SetLayerSet(ls)
        outline(z, pts)
        b.Add(z)


def silk(text):
    """names and polarity beside the parts, readable once they are soldered"""
    P1 = lambda ref: lay.PARTS[ref][1:3]
    marks = {"J13": ("RX", "TX", "G", "5V"), "J7": "+-", "J8": "+-", "J3": "+-", "J4": "+-", "J5": "SG", "J6": "SG", "J2": ("5V", "D", "G")}
    for ref, m in marks.items():
        x, y = P1(ref)
        for i, t in enumerate(m):
            d = -2.5 * i if x < 20 else 2.5 * i
            text(t, (7.3 if len(m) < 4 else 7.5) if x < 20 else 32.8, y + d, 0.8)
    for t, x, y, a in (("VOICE", 10.0, 6.4, 0), ("LED L", 9.8, 27.9, 0), ("LED R", 10.2, 31.8, 0), ("BAY L", 8.8, 41.3, 90),
                       ("BAY R", 10.8, 49.4, 0), ("BTN L", 31.6, 30.6, 90), ("BTN R", 31.75, 40.6, 90), ("SCREEN", 29.0, 49.4, 0),
                       ("BUZZER", 27.9, 45.0, 0), ("5V IN", 20.0, 49.6, 0), ("+", 13.6, 54.6, 0), ("-", 26.4, 54.6, 0),
                       ("RESET", 30.85, 11.3, 90), ("UNDO", 30.85, 21.5, 90), ("F1", 11.5, 47.2, 0), ("F2", 16.3, 47.2, 0),
                       ("1000uF", 26.0, 30.4, 0), ("ESP32-C3", 21.3, 9.0, 0), ("USB THIS SIDE", 21.3, 28.0, 0)):
        text(t, x, y, 1.0, a=a)
    for ref in ("R1", "R2", "R3", "R4", "D1"):
        x, y = P1(ref)
        text(lay.PARTS[ref][5], x + 5.08, y, 0.9)
    B = pcbnew.B_SilkS
    for t, y in (("TABLE TENNIS", 39.6), ("SCOREBOARD", 41.4), ("power board v1", 43.2)):
        text(t, 26.0, y, 1.1, layer=B)


def voltage_drop(b):
    """worst case on both copper planes, 35 um, resistor grid of 0.25 mm: 3 A in at J1"""
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve
    pos = {(f.GetReference(), p.GetNumber()): p for f in b.GetFootprints() for p in f.Pads()}
    load = {("J2", "1"): 1.2, ("F1", "2"): 0.65, ("F2", "2"): 0.65, ("D1", "2"): 0.4, ("J13", "4"): 0.1}
    back = {("J2", "3"): 1.2, ("J3", "2"): 0.65, ("J4", "2"): 0.65, ("U1A", "7"): 0.4, ("J13", "3"): 0.1}
    for name, layer, src, sinks in (("5V", F_Cu, ("J1", "1"), load), ("GND", B_Cu, ("J1", "2"), back)):
        poly = next(z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == name).GetFilledPolysList(layer)
        pads = [p for p in pos.values() if p.GetNetname() == name]
        idx = {}
        for i in range(NX):
            for j in range(NY):
                v = P(i * G, j * G)
                if poly.Contains(v) or any(p.HitTest(v) for p in pads):
                    idx[i, j] = len(idx)
        near = lambda k: min(idx, key=lambda c: (c[0] * G - pos[k].GetPosition().x / 1e6) ** 2 + (c[1] * G - pos[k].GetPosition().y / 1e6) ** 2)
        rows, cols, val, rhs = [], [], [], np.zeros(len(idx))
        g = 1 / 0.00049                                    # sheet resistance of 35 um copper, ohm per square
        s = idx[near(src)]
        for (i, j), a in idx.items():
            for q in ((i + 1, j), (i, j + 1)):
                if q in idx:
                    c = idx[q]
                    rows += [a, c, a, c]; cols += [a, c, c, a]; val += [g, g, -g, -g]
        rows.append(s); cols.append(s); val.append(1e9)
        for k, amp in sinks.items():
            assert pos[k].GetNetname() == name, k
            rhs[idx[near(k)]] -= amp
        u = spsolve(coo_matrix((val, (rows, cols)), shape=(len(idx),) * 2).tocsr(), rhs)
        worst = max((-u[idx[near(k)]] * 1000, k[0]) for k in sinks)
        dens = max(abs(u[idx[c]] - u[idx[q]]) * g / G for c in idx for q in ((c[0] + 1, c[1]), (c[0], c[1] + 1)) if q in idx
                   and all(min(((c[0] * G - p.GetPosition().x / 1e6) ** 2 + (c[1] * G - p.GetPosition().y / 1e6) ** 2) ** .5 for p in pads) > 1.6 for _ in (0,)))
        print(f"{name} plane at 3 A: {worst[0]:.0f} mV lost at most (to {worst[1]}), {dens:.2f} A per mm of width at most away from the pads")
        assert worst[0] < 60 and dens < 2.4      # IPC-2221: 2.4 A in a 1 mm wide, 35 um outer track = +10 C


def fabrication(b):
    """Gerbers and drill files in one archive, parts list, previews"""
    fab = os.path.join(HERE, "fab")
    os.makedirs(fab, exist_ok=True)
    for f in glob.glob(fab + "/*"):
        os.remove(f)
    run = lambda *a: subprocess.run(["kicad-cli", "pcb", "export", *a], check=True, capture_output=True)
    run("gerbers", "-l", "F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", "-o", fab + "/", OUT)
    run("drill", "-o", fab + "/", OUT)
    with zipfile.ZipFile(os.path.join(HERE, "scoreboard_power_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(fab + "/*")):
            z.write(f, os.path.basename(f))
            os.remove(f)
    os.rmdir(fab)
    what = {"xh2": "JST XH 2.5 mm vertical header, 2 pins (B2B-XH-A)", "xh3": "JST XH 2.5 mm vertical header, 3 pins (B3B-XH-A)",
            "xh4": "JST XH 2.5 mm vertical header, 4 pins (B4B-XH-A)", "term": "Screw terminal, 5.08 mm, 2 ways",
            "pin2": "Pin header 2.54 mm, 1 x 2", "res": "Resistor 1/4 W, 6.3 mm body", "diode": "Schottky diode DO-41",
            "cap": "Electrolytic capacitor, D10, 5 mm pitch, 20 mm high at most", "fuse": "Resettable fuse, 5.08 mm pitch, 0.75 A hold"}
    rows = {}
    for ref, (kind, *_, value) in lay.PARTS.items():
        rows.setdefault((what[kind], value if kind in ("res", "diode", "cap", "fuse") else ""), []).append(ref)
    rows["Female header 2.54 mm, 1 x 8, 8.5 mm high (for the ESP32-C3 SuperMini)", ""] = ["U1A", "U1B"]
    with open(os.path.join(HERE, "bom.csv"), "w") as f:
        f.write("Quantity,Reference,Part,Value\n")
        for (part, value), refs in rows.items():
            f.write(f'{len(refs)},"{" ".join(refs)}","{part}","{value}"\n')
    print("Fabrication files written")


def main():
    lay.check()
    firmware_pins()
    b, nets, text, line = build()
    route(b, nets)
    silk(text)
    zones(b, nets)
    pcbnew.SaveBoard(OUT, b)
    b = pcbnew.LoadBoard(OUT)                        # KiCad 7 crashes when it fills a board that was never saved
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(OUT, b)
    rpt = os.path.join(HERE, "drc.txt")
    pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(rpt).read()
    os.remove(rpt)
    found = {}
    for block in re.split(r"\n(?=\[)", txt)[1:]:
        found.setdefault(re.match(r"\[(\w+)\]", block).group(1), []).append(block.split("\n**")[0])
    # Courtyards overlap on purpose: flat parts under the SuperMini, sockets side by side. layout.check() verifies the real bodies.
    # Silkscreen outlines may touch; the text was checked by eye. "lib" only says that no KiCad library table is installed.
    ok = {"courtyards_overlap", "silk_overlap", "lib_footprint_issues"}
    print("KiCad rule check:", {k: len(v) for k, v in found.items()})
    for k, v in found.items():
        if k not in ok:
            print("\n".join(v))
    if set(found) - ok or "Found 0 unconnected pads" not in txt:
        sys.exit("rule check failed")
    voltage_drop(b)
    fabrication(b)


if __name__ == "__main__":
    main()
