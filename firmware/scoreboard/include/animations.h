#ifndef ANIMATIONS_H
#define ANIMATIONS_H

// 16x16 LED matrix animations & UI overlays (pure C++, host-testable):
//   - Startup: ping-pong ball rally across a net + curtain reveal
//   - SideSwap: opposing coloured chevrons sliding across to cue end change
//   - Victory: golden crown + winner-coloured firework bursts
//   - Brightness: sun icon + 3-level bar
//   - Sound: speaker icon with 2 waves (beeps + voice), 1 wave (beeps only) or a red cross (silent)
//   - RemoteSide: an arrow towards the side a remote now scores for (docked in that bay)
//   - Reset hold progress bar & OTA status screen

#include <stdint.h>

#include "rgb_color.h"
#include "frame_buffer.h"
#include "led_screen.h"

enum class AnimType : uint8_t { None, Startup, SideSwap, Victory, Brightness, RemoteSide, Sound };

static constexpr uint32_t ANIM_STARTUP_MS = 2800;
static constexpr uint32_t ANIM_SIDE_SWAP_MS = 900;
static constexpr uint32_t ANIM_VICTORY_MS = 3600;
static constexpr uint32_t ANIM_BRIGHTNESS_MS = 1200;
static constexpr uint32_t ANIM_REMOTE_SIDE_MS = 1200;
static constexpr uint32_t ANIM_SOUND_MS = 1400;

struct AnimationState {
    AnimType type = AnimType::None;
    uint32_t startedAt = 0;
    uint32_t durationMs = 0;
    int param = 0;

    bool active(uint32_t now) const {
        return type != AnimType::None && (now - startedAt) < durationMs;
    }

    uint32_t elapsed(uint32_t now) const { return now - startedAt; }

    void start(AnimType t, uint32_t now, uint32_t durMs, int p = 0) {
        type = t;
        startedAt = now;
        durationMs = durMs;
        param = p;
    }

    void stop() { type = AnimType::None; }
};

inline void animPutPixel(FrameBuffer<16> &b, int x, int y, Color c) {
    if (x >= 0 && x < 16 && y >= 0 && y < 16) {
        b.drawPixel(Position(x, y), c);
    }
}

inline Color animScale(Color c, uint8_t num, uint8_t den) {
    if (den == 0) return Color(0, 0, 0);
    return Color((uint8_t)(((uint16_t)c.r * num) / den),
                 (uint8_t)(((uint16_t)c.g * num) / den),
                 (uint8_t)(((uint16_t)c.b * num) / den));
}

// ------------------------------------------------------------------ Startup
// 0..2100 ms: 3 smooth ping-pong rallies across a dashed center net
// 2100..2800 ms: red/blue curtain opening from center into the 0-0 screen
inline void renderStartupAnim(FrameBuffer<16> &b, uint32_t elapsedMs) {
    b.clear();
    const Color red = LED_PLAYER_COLORS[0];
    const Color blue = LED_PLAYER_COLORS[1];

    if (elapsedMs < 2100) {
        // Subtle dashed center net
        for (int y = 1; y < 15; y += 2) {
            animPutPixel(b, 7, y, Color(35, 35, 35));
            animPutPixel(b, 8, y, Color(35, 35, 35));
        }

        // 3 continuous rallies of 700 ms each: L->R, R->L, L->R
        static const uint32_t LEG_MS = 700;
        static const int hitY[4] = {6, 10, 4, 8};  // Y at each paddle contact
        int leg = (int)(elapsedMs / LEG_MS);
        if (leg > 2) leg = 2;
        int u = (int)(((elapsedMs - (uint32_t)leg * LEG_MS) * 1000UL) / LEG_MS);  // 0..999
        bool goingRight = (leg % 2) == 0;

        // Helper for ball position at fractional progress p in 0..1000
        auto ballPos = [&](int curLeg, int p, int &ox, int &oy) {
            bool right = (curLeg % 2) == 0;
            int xStart = right ? 2 : 13;
            int xEnd = right ? 13 : 2;
            ox = xStart + ((xEnd - xStart) * p) / 1000;
            int yStart = hitY[curLeg];
            int yEnd = hitY[curLeg + 1];
            int yLin = yStart * 100 + ((yEnd - yStart) * p) / 10;  // x100
            // Smooth parabolic arc peaking 3 px above straight line at mid-court
            int arc = (300 * 4 * p * (1000 - p)) / 1000000;
            oy = (yLin - arc + 50) / 100;
            if (oy < 1) oy = 1;
            if (oy > 14) oy = 14;
        };

        // Independent paddle tracking: each paddle glides smoothly toward its next hit
        int leftCenter, rightCenter;
        if (leg == 0) {
            leftCenter = hitY[0];
            rightCenter = 7 + ((hitY[1] - 7) * u) / 1000;
        } else if (leg == 1) {
            leftCenter = hitY[0] + ((hitY[2] - hitY[0]) * u) / 1000;
            rightCenter = hitY[1];
        } else {
            leftCenter = hitY[2];
            rightCenter = hitY[1] + ((hitY[3] - hitY[1]) * u) / 1000;
        }
        int leftPy = leftCenter - 2;
        int rightPy = rightCenter - 2;
        if (leftPy < 1) leftPy = 1;
        if (leftPy > 11) leftPy = 11;
        if (rightPy < 1) rightPy = 1;
        if (rightPy > 11) rightPy = 11;

        // Brief bright impact flash on the paddle that just struck the ball
        bool leftFlash = (leg == 0 && u < 160) || (leg == 2 && u < 160);
        bool rightFlash = (leg == 1 && u < 160) || (leg == 2 && u > 860);
        Color cLeft = leftFlash ? Color(255, 160, 160) : red;
        Color cRight = rightFlash ? Color(160, 180, 255) : blue;
        for (int dy = 0; dy < 4; dy++) {
            animPutPixel(b, 1, leftPy + dy, cLeft);
            animPutPixel(b, 14, rightPy + dy, cRight);
        }

        // Smooth 3-step fading ball trail
        static const int trailLag[3] = {160, 80, 0};
        static const Color trailCol[3] = {
            Color(45, 40, 15),
            Color(145, 130, 55),
            Color(255, 245, 185),
        };
        for (int t = 0; t < 3; t++) {
            int p = u - trailLag[t];
            int tLeg = leg;
            if (p < 0) {
                if (tLeg == 0) continue;
                tLeg--;
                p += 1000;
            }
            int tx = 0, ty = 0;
            ballPos(tLeg, p, tx, ty);
            animPutPixel(b, tx, ty, trailCol[t]);
        }
        (void)goingRight;
    } else {
        // Curtain wipe expanding outward from the net, then gentle fade out
        uint32_t t = elapsedMs - 2100;  // 0..700
        int reach = (int)((t * 8) / 420);
        if (reach > 8) reach = 8;
        uint8_t fade = (t < 420) ? 255 : (uint8_t)(255 - ((t - 420) * 255) / 280);
        Color cr = animScale(red, fade, 255);
        Color cb = animScale(blue, fade, 255);
        for (int dx = 0; dx < reach; dx++) {
            uint8_t tail = (dx == reach - 1) ? 255 : (dx == reach - 2 ? 120 : 45);
            Color cL = animScale(cr, tail, 255);
            Color cR = animScale(cb, tail, 255);
            for (int y = 2; y <= 13; y++) {
                animPutPixel(b, 7 - dx, y, cL);
                animPutPixel(b, 8 + dx, y, cR);
            }
        }
    }
}

// ------------------------------------------------------------------ SideSwap
// Opposing chevrons crossing the matrix to cue players swapping ends.
// newLeftPlayer: player index (0 or 1) who will occupy SIDE_LEFT after the swap.
inline void renderSideSwapAnim(FrameBuffer<16> &b, uint32_t elapsedMs, int newLeftPlayer) {
    b.clear();
    int pLeft = (newLeftPlayer == 0) ? 0 : 1;
    int pRight = 1 - pLeft;
    // Top lane: player moving left -> right (who becomes newRight = pRight)
    Color topColor = LED_PLAYER_COLORS[pRight];
    // Bottom lane: player moving right -> left (who becomes newLeft = pLeft)
    Color botColor = LED_PLAYER_COLORS[pLeft];

    // Sweep position from -4 to 19 across ANIM_SIDE_SWAP_MS
    int shift = (int)((elapsedMs * 24) / ANIM_SIDE_SWAP_MS) - 4;

    // Draw two spaced chevrons per lane so the motion reads clearly at any instant
    for (int rep = 0; rep < 2; rep++) {
        int topHead = shift - rep * 7;
        // '>' shape centered at y=4 (rows 2..6)
        for (int dy = -2; dy <= 2; dy++) {
            int x = topHead - (dy < 0 ? -dy : dy);
            animPutPixel(b, x, 4 + dy, topColor);
            animPutPixel(b, x - 1, 4 + dy, animScale(topColor, 2, 3));
            animPutPixel(b, x - 2, 4 + dy, animScale(topColor, 1, 4));
        }

        int botHead = 15 - (shift - rep * 7);
        // '<' shape centered at y=11 (rows 9..13)
        for (int dy = -2; dy <= 2; dy++) {
            int x = botHead + (dy < 0 ? -dy : dy);
            animPutPixel(b, x, 11 + dy, botColor);
            animPutPixel(b, x + 1, 11 + dy, animScale(botColor, 2, 3));
            animPutPixel(b, x + 2, 11 + dy, animScale(botColor, 1, 4));
        }
    }
}

// ------------------------------------------------------------------ Victory
// Golden crown + winner-coloured firework bursts around the matrix.
inline void renderVictoryAnim(FrameBuffer<16> &b, uint32_t elapsedMs, int winnerPlayer) {
    b.clear();
    int p = (winnerPlayer == 0) ? 0 : 1;
    Color wc = LED_PLAYER_COLORS[p];
    Color gold(255, 195, 0);
    Color white(255, 255, 255);

    // Subtle pulsing border in winner's colour
    uint8_t pulse = (uint8_t)(80 + (((elapsedMs / 15) % 40) < 20 ? ((elapsedMs / 15) % 20) * 8
                                                                 : (40 - ((elapsedMs / 15) % 40)) * 8));
    Color border = animScale(wc, pulse, 255);
    for (int i = 0; i < 16; i++) {
        if ((i + (int)(elapsedMs / 120)) % 3 == 0) {
            animPutPixel(b, i, 0, border);
            animPutPixel(b, i, 15, border);
            animPutPixel(b, 0, i, border);
            animPutPixel(b, 15, i, border);
        }
    }

    // Centered 8x7 golden crown (x=4..11, y=5..11) with winner-coloured jewels
    static const uint8_t crown[7] = {
        0b10011001,
        0b11011011,
        0b11111111,
        0b11111111,
        0b11111111,
        0b01111110,
        0b01111110,
    };
    int bob = ((elapsedMs / 220) & 1) ? 0 : -1;
    for (int y = 0; y < 7; y++) {
        for (int x = 0; x < 8; x++) {
            if (crown[y] & (1 << (7 - x))) {
                bool jewel = (y == 3 && (x == 1 || x == 3 || x == 4 || x == 6));
                animPutPixel(b, 4 + x, 5 + y + bob, jewel ? wc : gold);
            }
        }
    }

    // 4 firework bursts cycling across the corners/edges
    static const int fx[4] = {3, 12, 12, 3};
    static const int fy[4] = {3, 3, 12, 12};
    static const int dx[8] = {1, -1, 0, 0, 1, -1, 1, -1};
    static const int dy[8] = {0, 0, 1, -1, 1, -1, -1, 1};

    for (int k = 0; k < 4; k++) {
        uint32_t phase = (elapsedMs + k * 225) % 900;
        if (phase < 550) {
            int radius = (int)((phase * 4) / 550);  // 0..3
            uint8_t bright = (uint8_t)(255 - (phase * 200) / 550);
            Color fc = (k & 1) ? animScale(wc, bright, 255) : animScale(white, bright, 255);
            if (radius == 0) {
                animPutPixel(b, fx[k], fy[k], white);
            } else {
                for (int d = 0; d < 8; d++) {
                    animPutPixel(b, fx[k] + dx[d] * radius, fy[k] + dy[d] * radius, fc);
                }
            }
        }
    }
}

// ------------------------------------------------------------------ Brightness overlay
// Sun icon (top) + 3-segment level bar (bottom) for level 0, 1 or 2.
inline void renderBrightnessOverlay(FrameBuffer<16> &b, uint8_t level) {
    b.clear();
    Color sun(255, 200, 40);
    Color ray = (level == 2) ? Color(255, 255, 180) : Color(200, 150, 30);

    // 4x4 sun core at (6..9, 4..7)
    for (int y = 4; y <= 7; y++) {
        for (int x = 6; x <= 9; x++) {
            animPutPixel(b, x, y, sun);
        }
    }
    // Short rays for level >= 1
    if (level >= 1) {
        animPutPixel(b, 7, 2, ray);
        animPutPixel(b, 8, 2, ray);
        animPutPixel(b, 7, 9, ray);
        animPutPixel(b, 8, 9, ray);
        animPutPixel(b, 4, 5, ray);
        animPutPixel(b, 4, 6, ray);
        animPutPixel(b, 11, 5, ray);
        animPutPixel(b, 11, 6, ray);
    }
    // Full diagonal + extended rays for level >= 2
    if (level >= 2) {
        animPutPixel(b, 7, 1, ray);
        animPutPixel(b, 8, 1, ray);
        animPutPixel(b, 7, 10, ray);
        animPutPixel(b, 8, 10, ray);
        animPutPixel(b, 3, 5, ray);
        animPutPixel(b, 3, 6, ray);
        animPutPixel(b, 12, 5, ray);
        animPutPixel(b, 12, 6, ray);
        animPutPixel(b, 4, 3, ray);
        animPutPixel(b, 11, 3, ray);
        animPutPixel(b, 4, 8, ray);
        animPutPixel(b, 11, 8, ray);
    }

    // 3 level bars on rows 12..13
    static const int segX[3] = {2, 6, 11};
    static const int segW[3] = {3, 4, 3};
    for (int s = 0; s < 3; s++) {
        Color c = (s <= (int)level) ? Color(255, 255, 255) : Color(25, 25, 25);
        for (int y = 12; y <= 13; y++) {
            for (int dx = 0; dx < segW[s]; dx++) {
                animPutPixel(b, segX[s] + dx, y, c);
            }
        }
    }
}

// ------------------------------------------------------------------ Sound overlay
// mode: 0 beeps + voice, 1 beeps only, 2 silent (sound_mode.h)
inline void renderSoundOverlay(FrameBuffer<16> &b, uint8_t mode) {
    b.clear();
    Color body = mode == 2 ? Color(120, 120, 120) : Color(255, 255, 255);
    // speaker: a box and a cone
    for (int y = 6; y <= 9; y++)
        for (int x = 2; x <= 4; x++) animPutPixel(b, x, y, body);
    for (int x = 5; x <= 7; x++)
        for (int y = 6 - (x - 4); y <= 9 + (x - 4); y++) animPutPixel(b, x, y, body);
    if (mode == 2) {
        Color red(255, 30, 20);
        for (int i = 0; i < 5; i++) {
            animPutPixel(b, 10 + i, 5 + i, red);
            animPutPixel(b, 14 - i, 5 + i, red);
        }
        return;
    }
    Color wave = mode == 0 ? Color(40, 255, 80) : Color(255, 200, 40);
    static const int8_t w1[][2] = {{9, 6}, {10, 7}, {10, 8}, {9, 9}};
    static const int8_t w2[][2] = {{11, 3}, {12, 4}, {13, 5}, {13, 6}, {13, 7}, {13, 8}, {13, 9}, {13, 10}, {12, 11}, {11, 12}};
    for (auto &p : w1) animPutPixel(b, p[0], p[1], wave);
    if (mode == 0)
        for (auto &p : w2) animPutPixel(b, p[0], p[1], wave);
}

// Undo held: a blue bar fills row 15 until the sound mode changes
inline void drawSoundHoldBar(FrameBuffer<16> &b, uint32_t heldMs, uint32_t targetMs) {
    if (targetMs == 0 || heldMs < 400) return;
    uint32_t clamped = heldMs > targetMs ? targetMs : heldMs;
    int lit = (int)((clamped * 16) / targetMs);
    if (lit < 1) lit = 1;
    for (int x = 0; x < 16; x++) animPutPixel(b, x, 15, x < lit ? Color(30, 120, 255) : Color(0, 0, 0));
}

// ------------------------------------------------------------------ Remote side
// A remote was docked in the other bay: the two remotes swap sides. A thick arrow in the
// player's colour slides twice towards the side the docked remote now scores for.
// param: side (0 left, 1 right) | player << 1
inline void renderRemoteSideAnim(FrameBuffer<16> &b, uint32_t elapsedMs, int param) {
    b.clear();
    int side = param & 1;
    Color c = LED_PLAYER_COLORS[(param >> 1) & 1];
    uint32_t t = elapsedMs % 600;
    int shift = (int)(t * 3 / 600);                       // 0, 1, 2: slides towards the edge
    uint8_t lvl = t < 450 ? 255 : (uint8_t)(255 - (t - 450) * 255 / 150);
    Color cc = animScale(c, lvl, 255);
    int x0 = 4 - shift;                                    // arrow tip, pointing left
    for (int i = 0; i < 5; i++) {                          // head
        for (int y = 7 - i; y <= 8 + i; y++) {
            int x = x0 + i;
            animPutPixel(b, side == 0 ? x : 15 - x, y, cc);
        }
    }
    for (int x = x0 + 5; x <= x0 + 10; x++) {              // shaft
        for (int y = 6; y <= 9; y++) animPutPixel(b, side == 0 ? x : 15 - x, y, cc);
    }
}

// ------------------------------------------------------------------ Reset hold bar
// Progressive orange -> red bar on row 15 while holding the reset button.
inline void drawResetHoldBar(FrameBuffer<16> &b, uint32_t heldMs, uint32_t targetMs) {
    if (targetMs == 0 || heldMs < 250) return;
    uint32_t clamped = heldMs > targetMs ? targetMs : heldMs;
    int lit = (int)((clamped * 16) / targetMs);
    if (lit < 1) lit = 1;
    if (lit > 16) lit = 16;
    for (int x = 0; x < 16; x++) {
        Color c = (x < lit) ? Color(255, (uint8_t)(120 - (x * 120) / 16), 0) : Color(0, 0, 0);
        animPutPixel(b, x, 15, c);
    }
}

// ------------------------------------------------------------------ OTA status screen
// progressPct < 0: waiting for firmware upload (pulsing cyan arrow)
// progressPct 0..100: flashing progress bar
// error: red X
inline void drawOtaScreen(FrameBuffer<16> &b, uint32_t now, int progressPct, bool error) {
    b.clear();
    if (error) {
        Color red(255, 0, 0);
        for (int i = 3; i <= 12; i++) {
            animPutPixel(b, i, i, red);
            animPutPixel(b, 15 - i, i, red);
        }
        return;
    }

    // Pulsing cyan upload arrow (x=4..11, y=2..9)
    uint8_t phase = (uint8_t)((now / 25) % 40);
    uint8_t glow = (phase < 20) ? (uint8_t)(80 + phase * 8) : (uint8_t)(80 + (40 - phase) * 8);
    Color cyan(0, glow, glow);
    // Arrow head
    for (int dy = 0; dy <= 3; dy++) {
        for (int x = 7 - dy; x <= 8 + dy; x++) {
            animPutPixel(b, x, 2 + dy, cyan);
        }
    }
    // Arrow shaft
    for (int y = 6; y <= 9; y++) {
        animPutPixel(b, 7, y, cyan);
        animPutPixel(b, 8, y, cyan);
    }

    if (progressPct < 0) {
        // Waiting indicator: moving cyan dot across row 13
        int dot = (int)((now / 120) % 12) + 2;
        animPutPixel(b, dot, 13, Color(0, 220, 255));
        animPutPixel(b, dot - 1, 13, Color(0, 60, 80));
    } else {
        int clamped = progressPct > 100 ? 100 : progressPct;
        int lit = (clamped * 16) / 100;
        for (int x = 0; x < 16; x++) {
            Color c = (x < lit) ? Color(0, 220, 40) : Color(20, 20, 20);
            animPutPixel(b, x, 13, c);
            animPutPixel(b, x, 14, c);
        }
    }
}

// Dispatch helper for AnimationState
inline void renderAnimation(FrameBuffer<16> &b, const AnimationState &anim, uint32_t now) {
    uint32_t el = anim.elapsed(now);
    switch (anim.type) {
        case AnimType::Startup:
            renderStartupAnim(b, el);
            break;
        case AnimType::SideSwap:
            renderSideSwapAnim(b, el, anim.param);
            break;
        case AnimType::Victory:
            renderVictoryAnim(b, el, anim.param);
            break;
        case AnimType::Brightness:
            renderBrightnessOverlay(b, (uint8_t)anim.param);
            break;
        case AnimType::RemoteSide:
            renderRemoteSideAnim(b, el, anim.param);
            break;
        case AnimType::Sound:
            renderSoundOverlay(b, (uint8_t)anim.param);
            break;
        case AnimType::None:
            break;
    }
}

#endif
