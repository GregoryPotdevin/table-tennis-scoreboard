"""
Printed circuit board that replaces the perfboard: placement and nets, as plain data.
40 x 60 mm, same four holes, same place for the ESP32-C3 SuperMini. Millimetres from the top left corner,
component side, y down (USB of the ESP32 towards the bottom).
make_pcb.py turns this into a KiCad board; enclosure/fit_check.py checks that it fits in the case.
"""
W, H = 40.0, 60.0
HOLES = [(2.5, 2.5), (37.5, 2.5), (2.5, 57.5), (37.5, 57.5)]

# SuperMini headers, top (antenna) to bottom (USB), component side
ESP_LEFT = ["IO0", "IO1", "IO2", "IO3", "IO4", "3V3", "GND", "5V"]
ESP_RIGHT = ["IO21", "IO20", "IO10", "IO9", "IO8", "IO7", "IO6", "IO5"]
ESP_X, ESP_Y0, PITCH = (13.65, 28.89), 8.41, 2.54
ESP_NET = {"IO4": "DATA", "GND": "GND", "5V": "VESP", "IO3": "BUZZER", "IO21": "TX", "IO20": "RX",
           "IO10": "RESET", "IO7": "UNDO", "IO6": "RIGHT", "IO5": "LEFT"}      # the others stay free

# ref: (kind, x of pin 1, y of pin 1, rotation, nets by pin, label, value)
PARTS = {
    "J1": ("term", 17.46, 54.6, 0, ("5V", "GND"), "5V IN", "from the USB-C module"),
    "J2": ("xh3", 37.0, 45.2, 270, ("5V", "DIN", "GND"), "SCREEN", "LED panel 1"),
    "J3": ("xh2", 3.0, 42.6, 90, ("BAY_L", "GND"), "BAY L", "left charging connector"),
    "J4": ("xh2", 3.0, 50.6, 90, ("BAY_R", "GND"), "BAY R", "right charging connector"),
    "J5": ("xh2", 37.0, 29.4, 270, ("LEFT", "GND"), "BTN L", "left arcade button, switch"),
    "J6": ("xh2", 37.0, 37.3, 270, ("RIGHT", "GND"), "BTN R", "right arcade button, switch"),
    "J7": ("xh2", 3.0, 26.6, 90, ("LED_L", "GND"), "LED L", "left arcade button, LED"),
    "J8": ("xh2", 3.0, 34.6, 90, ("LED_R", "GND"), "LED R", "right arcade button, LED"),
    "J9": ("term", 35.3, 13.88, 90, ("RESET", "GND"), "RESET", "reset button"),
    "J10": ("term", 35.3, 24.08, 90, ("UNDO", "GND"), "UNDO", "undo button"),
    "J13": ("xh4", 3.0, 16.4, 90, ("RX", "VOICE_TX", "GND", "5V"), "VOICE", "DFPlayer Mini (option)"),
    "J14": ("pin2", 22.5, 47.0, 90, ("BUZZER", "GND"), "BUZZER", "piezo (option)"),
    "R1": ("res", 16.2, 15.2, 0, ("DATA", "DIN"), "330", "330"),
    "R2": ("res", 16.2, 21.6, 0, ("LED_L", "5V"), "100", "100"),
    "R3": ("res", 16.2, 24.8, 0, ("LED_R", "5V"), "100", "100"),
    "R4": ("res", 16.2, 12.0, 0, ("VOICE_TX", "TX"), "1k", "1k"),
    "D1": ("diode", 16.2, 18.4, 0, ("VESP", "5V"), "1N5819", "1N5819"),
    "C1": ("cap", 23.5, 36.5, 0, ("5V", "GND"), "1000uF", "1000uF 10V, D10"),
    "F1": ("fuse", 11.5, 42.6, 90, ("BAY_L", "5V"), "0.75A", "PTC 0.75A"),
    "F2": ("fuse", 16.3, 42.6, 90, ("BAY_R", "5V"), "0.75A", "PTC 0.75A"),
}
# envelope around pin 1 before rotation (x0, y0, x1, y1) and height above the board, plug and bent wires included
BODY = {"xh2": (-2.45, -2.35, 4.95, 3.4, 20), "xh3": (-2.45, -2.35, 7.45, 3.4, 20), "xh4": (-2.45, -2.35, 9.95, 3.4, 20),
        "term": (-2.54, -3.8, 7.62, 3.8, 10.5), "pin2": (-1.27, -1.27, 3.81, 1.27, 16), "res": (-1.0, -1.25, 11.2, 1.25, 3),
        "diode": (-1.0, -1.35, 11.2, 1.35, 3.2), "cap": (-2.5, -5.0, 7.5, 5.0, 21), "fuse": (-3.4, -1.7, 8.5, 1.7, 19)}
ESP_BODY = (12.27, 6.05, 30.27, 29.9, 17)       # SuperMini on its headers, USB socket included


def rot(x, y, a):
    """KiCad's rotation: counter-clockwise on screen, y down"""
    return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[a]


def bodies():
    """ref -> (x0, y0, x1, y1, height)"""
    out = {}
    for ref, (kind, x, y, a, *_) in PARTS.items():
        x0, y0, x1, y1, h = BODY[kind]
        (p, q), (r, s) = rot(x0, y0, a), rot(x1, y1, a)
        out[ref] = (x + min(p, r), y + min(q, s), x + max(p, r), y + max(q, s), h)
    return out


def esp_pins():
    """pin name -> (x, y)"""
    return {n: (ESP_X[k], ESP_Y0 + i * PITCH) for k, col in enumerate((ESP_LEFT, ESP_RIGHT)) for i, n in enumerate(col)}


def check():
    b = bodies()
    names = list(b)
    for i, p in enumerate(names):
        x0, y0, x1, y1, h = b[p]
        assert x0 >= 0.3 and y0 >= 0.3 and x1 <= W - 0.3 and y1 <= H - 0.3, (p, "off the board", b[p])
        for hx, hy in HOLES:                       # M3 pan head, 6 mm
            dx, dy = max(x0 - hx, 0, hx - x1), max(y0 - hy, 0, hy - y1)
            assert (dx * dx + dy * dy) ** 0.5 >= 3.0, (p, "under a screw head")
        for q in names[i + 1:]:
            u = b[q]
            assert x1 <= u[0] + 1e-6 or u[2] <= x0 + 1e-6 or y1 <= u[1] + 1e-6 or u[3] <= y0 + 1e-6, (p, q, "overlap")
        e = ESP_BODY                               # under the SuperMini: 8.5 mm of header, flat parts only
        if not (x1 <= e[0] or e[2] <= x0 or y1 <= e[1] or e[3] <= y0):
            assert h <= 6, (p, "under the SuperMini")
    return True


if __name__ == "__main__":
    check()
    print("Placement OK")
