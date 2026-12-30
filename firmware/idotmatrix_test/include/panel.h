// What the display shows, what it should show, and the fewest Bluetooth messages between the two.
// Protocol, from the open source projects python3-idotmatrix-library and ESPHome-component-idotmatrix:
//   05 00 04 01 01                          enter drawing mode
//   <len lo> <len hi> 05 01 00 r g b x y…   up to 255 pixels of one colour
//   08 00 0A 80 <a lo> <a hi> <b lo> <b hi> the display's own scoreboard
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>

const int SIZE = 32;
typedef uint32_t Rgb;    // 0xRRGGBB

const Rgb BLACK = 0, WHITE = 0xFFFFFF, RED = 0xFF2010, BLUE = 0x1060FF, YELLOW = 0xFFC000, DIM = 0x101820, GREEN = 0x10C040;

struct Frame {
    Rgb px[SIZE * SIZE];
    void clear(Rgb c = BLACK) { for (Rgb &p : px) p = c; }
    void set(int x, int y, Rgb c) { if (x >= 0 && x < SIZE && y >= 0 && y < SIZE) px[y * SIZE + x] = c; }
    void box(int x, int y, int w, int h, Rgb c) {
        for (int j = y; j < y + h; j++) for (int i = x; i < x + w; i++) set(i, j, c);
    }
};

const size_t HEAD = 8;               // bytes before the coordinates
const size_t MAX_MESSAGE = 512;      // the longest value Bluetooth allows

struct SendStats { int messages = 0, pixels = 0, bytes = 0; };

// Sends the pixels that differ, one colour at a time, and updates `shown`. Emit: bool(const uint8_t *, size_t);
// if it returns false the message did not leave: its pixels stay "to be sent".
template <class Emit>
bool sendChanges(Frame &shown, const Frame &want, size_t maxBytes, Emit emit, SendStats *stats = nullptr) {
    if (maxBytes > MAX_MESSAGE) maxBytes = MAX_MESSAGE;
    if (maxBytes < HEAD + 2) return false;
    size_t room = (maxBytes - HEAD) / 2;
    if (room > 255) room = 255;
    static uint8_t msg[MAX_MESSAGE];
    static int at[255];
    for (int first = 0; first < SIZE * SIZE; first++) {
        while (shown.px[first] != want.px[first]) {
            const Rgb c = want.px[first];
            size_t n = 0;
            for (int i = first; i < SIZE * SIZE && n < room; i++)
                if (want.px[i] == c && shown.px[i] != c) {
                    msg[HEAD + 2 * n] = i % SIZE;
                    msg[HEAD + 2 * n + 1] = i / SIZE;
                    at[n++] = i;
                }
            const size_t len = HEAD + 2 * n;
            const uint8_t head[HEAD] = {(uint8_t)len, (uint8_t)(len >> 8), 5, 1, 0, (uint8_t)(c >> 16), (uint8_t)(c >> 8), (uint8_t)c};
            memcpy(msg, head, HEAD);
            if (!emit(msg, len)) return false;
            for (size_t k = 0; k < n; k++) shown.px[at[k]] = c;
            if (stats) { stats->messages++; stats->pixels += n; stats->bytes += len; }
        }
    }
    return true;
}

// ------------------------------------------------------------------ drawing
inline void digit(Frame &f, int d, int x, int y, Rgb c) {      // 5 x 12
    static const uint8_t SEG[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};    // bits: a b c d e f g
    const uint8_t s = SEG[d % 10];
    if (d == 1) { f.box(x + 2, y, 3, 2, c); f.box(x + 3, y, 2, 12, c); return; }
    if (s & 1) f.box(x, y, 5, 2, c);
    if (s & 2) f.box(x + 4, y, 1, 7, c);
    if (s & 4) f.box(x + 4, y + 5, 1, 7, c);
    if (s & 8) f.box(x, y + 10, 5, 2, c);
    if (s & 16) f.box(x, y + 5, 1, 7, c);
    if (s & 32) f.box(x, y, 1, 7, c);
    if (s & 64) f.box(x, y + 5, 5, 2, c);
}

inline void number(Frame &f, int v, int centre2, int y, Rgb c) {     // centre2: twice the centre
    if (v > 99) v = 99;
    const int w = v > 9 ? 11 : 5, x = (centre2 - w + 1) / 2;
    if (v > 9) digit(f, v / 10, x, y, c);
    digit(f, v % 10, v > 9 ? x + 6 : x, y, c);
}

inline void glyph(Frame &f, const char *rows, int x, int y, Rgb c) {  // 3 x 5, one digit per row
    for (int r = 0; r < 5; r++) for (int b = 0; b < 3; b++) if ((rows[r] - '0') >> (2 - b) & 1) f.set(x + b, y + r, c);
}

inline void drawScore(Frame &f, int a, int b) {
    f.clear();
    glyph(f, "11152", 5, 3, RED);   glyph(f, "26227", 9, 3, RED);       // J1
    glyph(f, "11152", 20, 3, BLUE); glyph(f, "71747", 24, 3, BLUE);     // J2
    number(f, a, 17, 10, WHITE);
    number(f, b, 47, 10, WHITE);
    f.box((a + b) / 2 % 2 ? 18 : 3, 24, 11, 1, YELLOW);
}

// Light animation: a rally over the net, about 10 pixels change per frame
inline void drawRally(Frame &f, int t) {
    f.clear();
    f.box(3, 24, 26, 2, BLUE);
    f.box(15, 19, 2, 5, WHITE);
    const int p = t % 48, q = p < 24 ? p : 47 - p;                      // 0..23 across the table
    const int u = q < 18 ? q : 0;                                       // bounces once, on the far side
    const int h = q < 18 ? 14 - (u - 9) * (u - 9) * 14 / 81 : (q - 18) * 2;
    f.box(4 + q, 22 - h, 2, 2, YELLOW);
    f.box(1, 14, 1, 7, RED);
    f.box(30, 14, 1, 7, RED);
}

// Heavy animation: sparks all over, four colours, 100 pixels or so change per frame
inline void drawFireworks(Frame &f, int t) {
    static const Rgb C[4] = {RED, YELLOW, BLUE, WHITE};
    static const int8_t DX[12] = {10, 9, 5, 0, -5, -9, -10, -9, -5, 0, 5, 9}, DY[12] = {0, 5, 9, 10, 9, 5, 0, -5, -9, -10, -9, -5};
    f.clear();
    for (int b = 0; b < 4; b++) {
        const int k = (t + b * 4) % 16, turn = (t + b * 4) / 16;
        const int cx = 6 + (b * 13 + turn * 7) % 20, cy = 6 + (b * 9 + turn * 11) % 20;
        for (int s = 0; s < 12; s++) f.box(cx + DX[s] * k / 14, cy + DY[s] * k / 14, 2, 1, C[b]);
    }
}
