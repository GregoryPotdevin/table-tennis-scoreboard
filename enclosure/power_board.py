#!/usr/bin/env python3
"""
Power board with the ESP32-C3 SuperMini on it: hole by hole layout of a 40 x 60 mm perfboard (14 x 20 holes).

Columns A-N, left to right, rows 1-20, top to bottom, seen from the component side (= from the front of
the case, the board is on the left). check() verifies the netlist; python3 power_board.py FILE.svg draws it.
"""
import sys

COLS = "ABCDEFGHIJKLMN"
ROWS = 20
PITCH = 2.54
MARGIN = ((40 - 13 * PITCH) / 2, (60 - 19 * PITCH) / 2)      # first hole from the board's edges

# SuperMini, USB towards the bottom, on two 8-pin female headers
ESP = {f"E{r}": p for r, p in zip(range(2, 10), ("0", "1", "2", "3", "4", "3V3", "GND", "5V"))}
ESP.update({f"K{r}": p for r, p in zip(range(2, 10), ("21", "20", "10", "9", "8", "7", "6", "5"))})

# bare wire or solder bridges on the solder side
TRACKS = [("5V", "E9", "E14"), ("5V", "C14", "N14"), ("5V", "G14", "G16"), ("5V", "J14", "J16"),
          ("GND", "E8", "A8"), ("GND", "A8", "A19"), ("GND", "A19", "M19"), ("GND", "C16", "C19"),
          ("GND", "G17", "G19"), ("GND", "J17", "J19"), ("GND", "A3", "A8"),
          ("GND", "N4", "N6"), ("GND", "N11", "N12"),
          ("DATA", "E6", "C6"), ("DIN", "C10", "B10"),
          ("RESET", "K4", "L4"), ("RESET", "L4", "L2"), ("RESET", "L2", "N2"),
          ("UNDO", "K7", "M7"), ("UNDO", "M7", "M8"), ("UNDO", "M8", "N8"),
          ("RIGHT", "K8", "L8"),
          ("LEFT", "K9", "L9"), ("LEFT", "L9", "L11"), ("LEFT", "L11", "M11"),
          ("BAY_L", "L16", "L18"), ("BAY_R", "N16", "N18")]
# insulated wires on the solder side: net, ends, points in between (column, row as numbers from A1 = 0, 0)
JUMPERS = [("GND", "N5", "N12", [(12.5, 5), (12.5, 10)]), ("GND", "N12", "M19", [(12.5, 12), (12.5, 17)]),
           ("RIGHT", "L8", "B3", [(9, 6), (5, 3)])]
# two-legged parts
PARTS = {"C": ("C14", "C16"), "R": ("C6", "C10"), "F1": ("L14", "L16"), "F2": ("N14", "N16")}
# 2-pin sockets (JST XH or plain 2.54 mm pins), 3 holes apart: name -> (signal or + hole, GND hole, label)
SOCKETS = {
    "S3": ("B3", "A3", "RIGHT", "contact du bouton arcade droit"), "S4": ("M11", "N11", "LEFT", "contact du bouton arcade gauche"),
    "S5": ("G16", "G17", "5V", "LED du bouton arcade gauche"), "S6": ("J16", "J17", "5V", "LED du bouton arcade droit"),
}
XH = (7.5, 3.4, 2.35)      # JST XH 2-pin header: length along the pins, depth on each side of them
# screw terminals, 5.08 mm pitch, wires towards the right edge: name -> (signal hole, GND hole, net, label)
TERMINALS = {"T1": ("N2", "N4", "RESET", "reset"), "T2": ("N8", "N6", "UNDO", "undo")}
TERM = (10.16, 7.8, 10.5)  # length along the pins, depth (pins in the middle), height
# wires to the case: hole -> (net, colour, label)
WIRES = {
    "B10": ("DIN", "#1f9d4d", "DIN panneau 1"),
    "H14": ("5V", "#d3302f", "module USB-C +"), "I14": ("5V", "#d3302f", "panneau 1, 5V"),
    "L18": ("BAY_L", "#ef7d1a", "baie gauche 5 V"), "N18": ("BAY_R", "#ef7d1a", "baie droite 5 V"),
    "E19": ("GND", "#222", "module USB-C −"), "F19": ("GND", "#222", "panneau 1, GND"),
    "H19": ("GND", "#222", "baie gauche"), "I19": ("GND", "#222", "baie droite"),
}
# optional voice (DFPlayer Mini) and buzzer: hole -> (net, colour, label); on ESP32 pins the wire is soldered on the back
OPTIONS = {
    "F14": ("5V", "#d3302f", "voix, VCC"), "K19": ("GND", "#222", "voix, GND"),
    "K2": ("21", "#0f8f8a", "voix, RX, par 1 kΩ"), "K3": ("20", "#0f8f8a", "voix, TX"),
    "E5": ("3", "#b0479a", "buzzer +"), "A6": ("GND", "#222", "buzzer −"),
}


def cr(h):
    return COLS.index(h[0]), int(h[1:]) - 1


def track_holes(a, b):
    (c0, r0), (c1, r1) = cr(a), cr(b)
    assert c0 == c1 or r0 == r1, (a, b)
    return {f"{COLS[c]}{r + 1}" for c in range(min(c0, c1), max(c0, c1) + 1) for r in range(min(r0, r1), max(r0, r1) + 1)}


def check():
    """every track on one net, no hole on two nets, every net complete"""
    groups = []
    for g in [track_holes(a, b) for _, a, b in TRACKS] + [{a, b} for _, a, b, _ in JUMPERS]:
        for o in [o for o in groups if o & g]:
            g |= o
            groups.remove(o)
        groups.append(g)
    want = {"5V": {"E9"}, "GND": {"E8"}, "DATA": {"E6", "C6"}, "DIN": {"C10"}, "RESET": {"K4"}, "UNDO": {"K7"},
            "RIGHT": {"K8"}, "LEFT": {"K9"}, "BAY_L": {"L16"}, "BAY_R": {"N16"}}
    want["5V"] |= {PARTS["C"][0], PARTS["F1"][0], PARTS["F2"][0]}
    want["GND"] |= {PARTS["C"][1]}
    for h, (net, _, _) in WIRES.items():
        want[net].add(h)
    for sig, gnd, net, _ in [*SOCKETS.values(), *TERMINALS.values()]:
        want[net].add(sig)
        want["GND"].add(gnd)
    assert ESP["E9"] == "5V" and ESP["E8"] == "GND" and ESP["E6"] == "4"
    assert (ESP["K9"], ESP["K8"], ESP["K7"], ESP["K4"]) == ("5", "6", "7", "10")
    assert len(groups) == len(want), "two nets touch, or one is in pieces"
    for net, holes in want.items():
        assert sum(holes <= g for g in groups) == 1, net
        g = next(g for g in groups if holes <= g)
        assert not any(o & g for n, o in want.items() if n != net), net
        extra = {h for h in g if h in ESP} - holes          # a track over another pin of the board
        assert not extra, (net, extra)
    for h, (net, _, label) in OPTIONS.items():
        g = [g for g in groups if h in g]
        assert (ESP[h] == net and not g) if h in ESP else (len(g) == 1 and want[net] <= g[0]), label
    legs = [h for h in OPTIONS if h not in ESP] + [h for p in PARTS.values() for h in p] + list(WIRES) + list(ESP) + [h for k in [*SOCKETS.values(), *TERMINALS.values()] for h in k[:2]]
    assert len(legs) == len(set(legs)), "two legs in one hole"
    return True


NET = {"5V": "#d3302f", "GND": "#222", "DATA": "#1f9d4d", "DIN": "#1f9d4d", "RESET": "#8a8f94", "UNDO": "#8a8f94",
       "RIGHT": "#d9a400", "LEFT": "#d9a400", "BAY_L": "#ef7d1a", "BAY_R": "#ef7d1a"}


def side(back, options=False):
    """one drawing, board 400 x 600 at 10 px per mm; back = seen from the solder side (mirrored)"""
    def xy(h):
        c, r = cr(h)
        x = (MARGIN[0] + c * PITCH) * 10
        return (400 - x if back else x), (MARGIN[1] + r * PITCH) * 10
    def opt():
        """optional wires, numbered after the others, in a group the page can hide"""
        q = ['<g class="opt">']
        for n, (h, (_, col, _)) in enumerate(OPTIONS.items(), len(WIRES) + 1):
            if options and (back or h not in ESP):
                x, y = xy(h)
                q.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="{col}" stroke="#fff" stroke-width="2.5" stroke-dasharray="4 2.3"/><text x="{x:.1f}" y="{y + 4.5:.1f}" text-anchor="middle" class="n" fill="#fff">{n}</text>')
        return "".join(q) + "</g>" if options else ""
    o = ['<rect width="400" height="600" rx="10" fill="#e3c58b" stroke="#9b7a3c" stroke-width="2"/>']
    o += [f'<circle cx="{x}" cy="{y}" r="16" fill="#fff" stroke="#9b7a3c" stroke-width="2"/>' for x in (25, 375) for y in (25, 575)]
    for c in COLS:
        for y in (42, 572):
            o.append(f'<text x="{xy(c + "1")[0]:.1f}" y="{y}" text-anchor="middle" class="g">{c}</text>')
    for r in range(1, ROWS + 1):
        for x in (13, 387):
            o.append(f'<text x="{x}" y="{xy(f"A{r}")[1] + 5:.1f}" text-anchor="middle" class="g">{r}</text>')
    op = 1 if back else .28
    late = []
    for net, a, b in TRACKS:
        (x0, y0), (x1, y1) = xy(a), xy(b)
        w = 11 if net in ("5V", "GND") else 8
        o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{NET[net]}" stroke-width="{w}" stroke-linecap="round" opacity="{op}"/>')
    if back:
        for net, a, b, via in JUMPERS:
            pts = [xy(a)] + [(400 - (MARGIN[0] + c * PITCH) * 10, (MARGIN[1] + r * PITCH) * 10) for c, r in via] + [xy(b)]
            d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
            for col, w in (("#fff", 11), ("#2b6fd6" if net == "GND" else "#8a3fc4", 7)):
                late.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>')
    for c in COLS:
        for r in range(1, ROWS + 1):
            x, y = xy(f"{c}{r}")
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#fff" stroke="#9b7a3c"/>')
    if back:
        for h, p in ESP.items():
            x, y = xy(h)
            o.append(f'<rect x="{x - 7:.1f}" y="{y - 7:.1f}" width="14" height="14" fill="#fff" stroke="#111" stroke-width="2"/>')
        for legs in PARTS.values():
            for h in legs:
                x, y = xy(h)
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#fff" stroke="#111" stroke-width="2"/>')
        for sig, gnd, net, _ in [*SOCKETS.values(), *TERMINALS.values()]:
            for h, col in ((sig, NET[net]), (gnd, NET["GND"])):
                x, y = xy(h)
                o.append(f'<rect x="{x - 7:.1f}" y="{y - 7:.1f}" width="14" height="14" fill="{col}" stroke="#fff" stroke-width="2"/>')
        for n, (h, (_, col, _)) in enumerate(WIRES.items(), 1):
            x, y = xy(h)
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="{col}" stroke="#fff" stroke-width="1.5"/><text x="{x:.1f}" y="{y + 4.5:.1f}" text-anchor="middle" class="n" fill="#fff">{n}</text>')
        o += late
        for h in {h for _, a, b, _ in JUMPERS for h in (a, b)}:
            x, y = xy(h)
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#fff" stroke="#111" stroke-width="2"/>')
        return "".join(o) + opt()
    # ESP32
    (xa, ya), (xb, yb) = xy("E2"), xy("K9")
    o.append(f'<rect x="{(xa + xb) / 2 - 90:.1f}" y="{(ya + yb) / 2 - 112.5:.1f}" width="180" height="225" rx="4" fill="#1b1d20" opacity=".93"/>')
    xm = (xa + xb) / 2
    o.append(f'<rect x="{xm - 45:.1f}" y="{yb - 40:.1f}" width="90" height="76" rx="5" fill="#c9ccd0" stroke="#777"/><text x="{xm:.1f}" y="{yb + 4:.1f}" text-anchor="middle" class="l" fill="#111">USB</text>')
    o.append(f'<rect x="{xm - 26:.1f}" y="{ya - 18:.1f}" width="52" height="16" fill="#d3302f"/><text x="{xm:.1f}" y="{ya + 16:.1f}" text-anchor="middle" class="s" fill="#fff">antenne</text>')
    o.append(f'<text x="{xm:.1f}" y="{ya + 62:.1f}" text-anchor="middle" class="l" fill="#fff">ESP32-C3</text><text x="{xm:.1f}" y="{ya + 82:.1f}" text-anchor="middle" class="s" fill="#fff">SuperMini</text>')
    for h, p in ESP.items():
        x, y = xy(h)
        used = p in ("5V", "GND", "4", "5", "6", "7", "10")
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{"#ffd35c" if used else "#777"}"/>')
        if p == "GND":                      # the drawing of the USB socket starts under this label
            o.append(f'<rect x="{x + 10:.1f}" y="{y - 8:.1f}" width="35" height="16" rx="2" fill="#1b1d20"/>')
        o.append(f'<text x="{x + (12 if h[0] == "E" else -12):.1f}" y="{y + 5:.1f}" text-anchor="{"start" if h[0] == "E" else "end"}" class="s" fill="{"#ffd35c" if used else "#aaa"}">{p}</text>')
    # parts
    (x, y0), (_, y1) = xy("C14"), xy("C16")
    o.append(f'<circle cx="{x:.1f}" cy="{(y0 + y1) / 2:.1f}" r="50" fill="#27456f" stroke="#111" stroke-width="2" opacity=".9"/>')
    o.append(f'<text x="{x:.1f}" y="{(y0 + y1) / 2 + 5:.1f}" text-anchor="middle" class="s" fill="#fff">1000 µF</text><text x="{x + 14:.1f}" y="{y0 + 4:.1f}" class="l" fill="#fff">+</text><text x="{x + 14:.1f}" y="{y1 + 8:.1f}" class="l" fill="#fff">−</text>')
    (x, y0), (_, y1) = xy("C6"), xy("C10")
    o.append(f'<line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="#888" stroke-width="4"/><rect x="{x - 12:.1f}" y="{(y0 + y1) / 2 - 33:.1f}" width="24" height="66" rx="8" fill="#d8b98a" stroke="#7a5a2a"/><text transform="translate({x + 5:.1f} {(y0 + y1) / 2:.1f}) rotate(-90)" text-anchor="middle" class="s">330 Ω</text>')
    for k in ("F1", "F2"):
        (x, y0), (_, y1) = xy(PARTS[k][0]), xy(PARTS[k][1])
        o.append(f'<rect x="{x - 12:.1f}" y="{y0 - 14:.1f}" width="24" height="{y1 - y0 + 28:.1f}" rx="8" fill="#f2b531" stroke="#7a5a2a"/><text x="{x:.1f}" y="{(y0 + y1) / 2 + 5:.1f}" text-anchor="middle" class="s">{k}</text>')
    for k, (sig, gnd, net, _) in SOCKETS.items():
        (x0, y0), (x1, y1) = xy(sig), xy(gnd)
        if y0 == y1:
            o.append(f'<rect x="{(x0 + x1) / 2 - 37.5:.1f}" y="{y0 - 23.5:.1f}" width="75" height="57.5" rx="4" fill="#f7f7f4" stroke="#444" stroke-width="2"/><text x="{(x0 + x1) / 2:.1f}" y="{y0 + 27:.1f}" text-anchor="middle" class="s">{k}</text>')
        else:
            o.append(f'<rect x="{x0 - 34:.1f}" y="{(y0 + y1) / 2 - 37.5:.1f}" width="57.5" height="75" rx="4" fill="#f7f7f4" stroke="#444" stroke-width="2"/><text x="{x0 - 20:.1f}" y="{(y0 + y1) / 2 + 5:.1f}" text-anchor="middle" class="s">{k}</text>')
        for x, y, col, sg in ((x0, y0, NET[net], "+" if net == "5V" else ""), (x1, y1, NET["GND"], "−")):
            o.append(f'<rect x="{x - 9:.1f}" y="{y - 9:.1f}" width="18" height="18" fill="{col}"/><text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" class="s" fill="#fff">{sg}</text>')
    for k, (sig, gnd, net, _) in TERMINALS.items():
        (x, y0), (_, y1) = xy(sig), xy(gnd)
        ln, dp = TERM[0] * 10, TERM[1] * 10
        o.append(f'<rect x="{x - dp / 2:.1f}" y="{(y0 + y1) / 2 - ln / 2:.1f}" width="{dp:.1f}" height="{ln:.1f}" rx="3" fill="#2f8fd8" stroke="#15507d" stroke-width="2"/><text x="{x - 24:.1f}" y="{(y0 + y1) / 2 + 5:.1f}" text-anchor="middle" class="s" fill="#fff">{k}</text>')
        for y, col, sg in ((y0, NET[net], ""), (y1, NET["GND"], "−")):
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="{col}" stroke="#fff" stroke-width="2"/><text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" class="s" fill="#fff">{sg}</text>')
    for n, (h, (_, col, _)) in enumerate(WIRES.items(), 1):
        x, y = xy(h)
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11.5" fill="{col}" stroke="#fff" stroke-width="1.5"/><text x="{x:.1f}" y="{y + 4.5:.1f}" text-anchor="middle" class="n" fill="#fff">{n}</text>')
    return "".join(o) + opt()


def svg():
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 650" role="img" aria-label="Plan de la carte d\'alimentation avec l\'ESP32, des deux côtés">'
            '<style>text{font-family:Inter,Arial,sans-serif;fill:#111}.g{font-size:12px;fill:#5b4516}.s{font-size:13px;font-weight:600}.l{font-size:17px;font-weight:700}.n{font-size:12px;font-weight:700}.t{font-size:19px;font-weight:700}'
            'text[fill]{fill:attr(fill)}</style><rect width="860" height="650" fill="#fff"/>'
            f'<text x="210" y="28" text-anchor="middle" class="t">Côté composants</text><text x="650" y="28" text-anchor="middle" class="t">Côté soudures (retournée)</text>'
            f'<g transform="translate(10 42)">{side(False)}</g><g transform="translate(450 42)">{side(True)}</g></svg>').replace("text[fill]{fill:attr(fill)}", "")


if __name__ == "__main__":
    check()
    print("Netlist OK")
    for n, (h, (_, _, label)) in enumerate(WIRES.items(), 1):
        print(f"{n:2d} {h:4s} {label}")
    for k, (sig, gnd, _, label) in {**SOCKETS, **TERMINALS}.items():
        print(f"{k} {sig}/{gnd} {label}")
    for n, (h, (_, _, label)) in enumerate(OPTIONS.items(), len(WIRES) + 1):
        print(f"{n:2d} {h:4s} {label} (option)")
    if len(sys.argv) > 1:
        s = svg()
        import re            # CSS would win over the fill attribute: move it to style
        s = re.sub(r'(<text[^>]*?) fill="([^"]+)"', r'\1 style="fill:\2"', s)
        open(sys.argv[1], "w").write(s)
