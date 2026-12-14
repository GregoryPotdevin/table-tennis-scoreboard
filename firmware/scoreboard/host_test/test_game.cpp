// Host tests for tt_game.h and led_screen.h: ./run.sh
#include <cassert>
#include <cstring>
#include <string>

#include "led_screen.h"
#include "tt_game.h"

static int fails = 0;
#define CHECK(c) do { if (!(c)) { std::printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)

// plays a set to a:b for player 0:1, alternating then finishing
static void playSet(TTGame &g, int a, int b) {
    int s = g.currentSet;
    while (g.currentSet == s && !g.isFinished()) {
        int p0 = g.playerStates[0].points[s], p1 = g.playerStates[1].points[s];
        if (p0 < a && (p0 <= p1 || p1 >= b)) g.addPoint(0); else g.addPoint(1);
    }
}

static std::string screen(TTGame &g, int set = -1, int blink = -1, bool off = false) {
    FrameBuffer<16> b;
    b.init();
    drawLedScreen(b, g, set < 0 ? g.currentSet : set, blink, off);
    std::string out;
    for (int y = 0; y < 16; y++) {
        for (int x = 0; x < 16; x++) {
            Color c = b.nextBuffer[y * 16 + x];
            out += c == Color() ? '.' : c.r > 200 ? 'R' : c.b > 200 ? 'B' : c.r > c.b ? 'r' : 'b';
        }
        out += '\n';
    }
    return out;
}

int main() {
    TTGame g;
    g.reset();
    g.firstServicePlayer = 0;

    // sets and ends
    playSet(g, 11, 7);
    CHECK(g.playerStates[0].sets == 1 && g.currentSet == 1);
    CHECK(g.player(SIDE_LEFT) == 1);  // ends changed
    playSet(g, 9, 11);
    playSet(g, 11, 5);
    playSet(g, 3, 11);
    CHECK(g.currentSet == 4 && g.playerStates[0].sets == 2 && g.playerStates[1].sets == 2);

    // deciding set: change ends when a player reaches 5
    CHECK(g.player(SIDE_LEFT) == 0);
    for (int i = 0; i < 4; i++) g.addPoint(1);
    CHECK(g.player(SIDE_LEFT) == 0);
    g.addPoint(1);  // 0-5
    CHECK(g.player(SIDE_LEFT) == 1);
    g.addPoint(0);
    CHECK(g.player(SIDE_LEFT) == 1);  // stays changed
    CHECK(g.undo() && g.undo());      // back to 0-4: ends back
    CHECK(g.player(SIDE_LEFT) == 0);

    // undo across the end of a set
    TTGame h;
    h.reset();
    playSet(h, 11, 9);
    CHECK(h.currentSet == 1 && h.playerStates[0].sets == 1);
    CHECK(h.undo());
    CHECK(h.currentSet == 0 && h.playerStates[0].sets == 0 && h.playerStates[0].points[0] == 10 &&
          h.playerStates[1].points[0] == 9);
    h.addPoint(0);
    CHECK(h.currentSet == 1);

    // undo the winning point of the match
    playSet(g, 11, 6);
    CHECK(g.isFinished());
    g.addPoint(0);  // ignored
    CHECK(g.undo() && !g.isFinished());
    CHECK(!TTGame().undo());

    // deuce: 20-20 and beyond, service every point
    TTGame d;
    d.reset();
    d.firstServicePlayer = 0;
    for (int i = 0; i < 20; i++) { d.addPoint(0); d.addPoint(1); }
    CHECK(d.currentSet == 0 && d.playerStates[0].points[0] == 20);
    int s1 = d.currentServicePlayer();
    d.addPoint(0);
    CHECK(d.currentServicePlayer() != s1);

    // screen: 20-20 fills both halves, 2 columns apart, mirrored
    std::string sc = screen(d);
    std::printf("21-20, set 1:\n%s\n", sc.c_str());
    CHECK(sc.substr(5 * 17, 16) == "RRR..R...BBB.BBB");  // top row of "21" and "20"

    TTGame e;
    e.reset();
    e.firstServicePlayer = 0;
    e.playerStates[0].sets = 1;
    e.playerStates[1].sets = 1;
    e.currentSet = 2;
    for (int i = 0; i < 7; i++) e.playerStates[0].points[2]++;
    for (int i = 0; i < 5; i++) e.playerStates[1].points[2]++;
    sc = screen(e);
    std::printf("7-5, set 3:\n%s\n", sc.c_str());
    CHECK(sc.substr(1 * 17, 16) == "RR............BB");  // sets in each player's colour
    CHECK(sc.substr(5 * 17, 16) == "..RRRR....BBBB..");  // single digits centred, mirrored
    CHECK(sc.substr(14 * 17, 16).find("BBBB") == 10);   // 12 points: player 1 serves, right

    // blink of the set's winner, and the dimmed loser at the end
    sc = screen(e, 2, 0, true);
    CHECK(sc.substr(5 * 17, 16) == "..........BBBB..");
    sc = screen(g);  // g: match back to 10-6 in set 5 after undo
    g.addPoint(0);
    sc = screen(g);
    std::printf("match over:\n%s\n", sc.c_str());
    CHECK(sc.find('b') != std::string::npos && sc.find("RRR") != std::string::npos);
    CHECK(sc.substr(14 * 17, 16) == "................");

    std::printf(fails ? "%d FAILED\n" : "all tests passed\n", fails);
    return fails ? 1 : 0;
}
