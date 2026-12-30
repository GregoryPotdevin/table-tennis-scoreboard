// The messages, applied to a pretend display, must give exactly the wanted picture.
#include <initializer_list>
#include <stdio.h>
#include <stdlib.h>
#include "../include/panel.h"
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); exit(1); } } while (0)

static Frame remote, shown, want;
static size_t limit;
static bool apply(const uint8_t *d, size_t n) {
    CHECK(n <= limit && n >= HEAD + 2 && n % 2 == 0 && (size_t)(d[0] | d[1] << 8) == n);
    CHECK(d[2] == 5 && d[3] == 1 && d[4] == 0 && (n - HEAD) / 2 <= 255);
    for (size_t i = HEAD; i < n; i += 2) { CHECK(d[i] < SIZE && d[i + 1] < SIZE); remote.set(d[i], d[i + 1], (Rgb)d[5] << 16 | d[6] << 8 | d[7]); }
    return true;
}
static SendStats go() {
    SendStats s;
    CHECK(sendChanges(shown, want, limit, apply, &s));
    CHECK(!memcmp(remote.px, want.px, sizeof want.px));
    return s;
}
int main() {
    for (size_t l : {(size_t)20, (size_t)182, (size_t)512}) {
        limit = l;
        remote.clear(0x123456); shown.clear(0xFF000000);
        for (int a = 0; a < 25; a++) for (int b = 0; b < 25; b += 3) { drawScore(want, a, b); go(); }
        for (int t = 0; t < 200; t++) { drawRally(want, t); go(); }
        for (int t = 0; t < 200; t++) { drawFireworks(want, t); go(); }
    }
    drawScore(want, 8, 11); go(); drawScore(want, 9, 11);
    SendStats p = go();
    printf("8-11 to 9-11: %d pixels, %d messages, %d bytes\n", p.pixels, p.messages, p.bytes);
    CHECK(p.messages <= 3);
    CHECK(go().messages == 0);                                   // nothing changed, nothing sent
    for (int x = 0; x < SIZE; x++) for (int y = 0; y < SIZE; y++)   // black border of 3
        if (x < 3 || y < 3 || x > 28 || y > 28) for (int a : {0, 8, 20, 99}) { drawScore(want, a, a); CHECK(want.px[y * SIZE + x] == BLACK); }
    void (*anim[2])(Frame &, int) = {drawRally, drawFireworks};
    for (int k = 0; k < 2; k++) {
        SendStats s; anim[k](want, 0); go();
        for (int t = 1; t <= 96; t++) { anim[k](want, t); SendStats q = go(); s.pixels += q.pixels; s.messages += q.messages; s.bytes += q.bytes; }
        printf("%s: %d pixels, %.1f messages, %d bytes per frame\n", k ? "fireworks" : "rally", s.pixels / 96, s.messages / 96., s.bytes / 96);
    }
    // a message that does not leave is sent again later
    drawScore(want, 3, 4); int left = 1;
    CHECK(!sendChanges(shown, want, limit, [&](const uint8_t *d, size_t n) { return left-- > 0 && apply(d, n); }));
    go();
    puts("OK");
}
