#ifndef LED_SCREEN_H
#define LED_SCREEN_H

// What the 16x16 LED matrix shows:
//   rows 1-2   sets won: one 2x2 square per set, in the player's colour
//              (players change ends, so white squares would not say whose they are)
//   rows 5-11  points, 7 LEDs tall, no leading zero: 0-9 in the 4x7 font centred in
//              their half, 10 and up in the 3x7 font; the two sides mirror each other
//   row 14     service: a 4-LED bar under the server's points, in their colour
// The end of a set keeps its score up a moment, the winner's points blinking.
// Once the match is over, the loser's points are dimmed.

#include "rgb_color.h"
#include "font.h"
#include "frame_buffer.h"
#include "tt_game.h"

static const Color LED_PLAYER_COLORS[2] = {Color(255, 16, 16), Color(16, 16, 255)};

inline Color ledDimmed(Color c) { return Color(c.r / 5, c.g / 5, c.b / 5); }

inline void drawLedNumber(FrameBuffer<16> &b, Side side, Color c, int n) {
    const int y = 5;
    n %= 100;
    if (n < 10) {
        b.drawFontBuffer(Position(side == SIDE_LEFT ? 2 : 10, y), c, numbers4x7[n], 4, 7);
    } else {
        int x = side == SIDE_LEFT ? 0 : 9;
        b.drawFontBuffer(Position(x, y), c, numbers3x7[n / 10], 3, 7);
        b.drawFontBuffer(Position(x + 4, y), c, numbers3x7[n % 10], 3, 7);
    }
}

// set: the set whose points are shown (the current one, or the one that just ended)
// blinkPlayer: the player whose points blink (-1: none); blinkOff: they are hidden right now
inline void drawLedScreen(FrameBuffer<16> &b, TTGame &game, int set, int blinkPlayer,
                          bool blinkOff) {
    b.clear();
    bool over = game.isFinished();
    for (int s = 0; s < 2; s++) {
        Side side = (Side)s;
        int p = game.playerForSet(side, set);
        Color c = LED_PLAYER_COLORS[p];
        for (int i = 0; i < game.playerStates[p].sets; i++) {
            b.drawSquare(Position(side == SIDE_LEFT ? i * 3 : 14 - i * 3, 1), c, 2);
        }
        if (p == blinkPlayer && blinkOff) continue;
        bool loser = over && game.playerStates[p].sets < TT_WIN_SETS;
        drawLedNumber(b, side, loser ? ledDimmed(c) : c, game.playerStates[p].points[set]);
    }
    if (!over && blinkPlayer < 0 && set == game.currentSet) {
        Side server = game.currentServiceSide();
        Color c = LED_PLAYER_COLORS[game.player(server)];
        for (int x = 0; x < 4; x++) {
            b.drawPixel(Position((server == SIDE_LEFT ? 2 : 10) + x, 14), c);
        }
    }
}

#endif
