#ifndef REMOTE_BATTERY_H
#define REMOTE_BATTERY_H

// Tracks each wireless remote's battery and dock status, and renders row 15 of the
// 16x16 LED matrix:
//   - Docked: 6-LED battery gauge per side (green / yellow / red; top LED pulses while charging)
//   - Undocked & < 20 %: blinking red dot at the bottom outer corner (0, 15) / (15, 15)

#include <stdint.h>

#include "rgb_color.h"
#include "frame_buffer.h"
#include "tt_game.h"

static constexpr uint8_t MSG_TYPE_BUTTON_STATE = 0;
static constexpr uint8_t MSG_TYPE_HELLO = 1;
static constexpr uint8_t MSG_TYPE_STATUS = 2;

static constexpr uint8_t REMOTE_BATT_LOW_PCT = 20;
static constexpr uint32_t REMOTE_DOCK_TIMEOUT_MS = 18000;  // 3.6x the 5 s remote dock keepalive
static constexpr uint32_t LOW_BATT_BLINK_MS = 500;
static constexpr uint32_t CHARGE_PULSE_MS = 600;

struct RemoteBatteryState {
    bool known = false;
    uint8_t percent = 100;
    bool docked = false;
    bool charged = false;
    uint32_t lastDockedMs = 0;
    uint32_t lastSeenMs = 0;
};

class RemoteBatteryTracker {
   public:
    RemoteBatteryState sides[2];

    // the remotes swapped sides: their battery states follow them
    void swapSides() {
        RemoteBatteryState t = sides[0];
        sides[0] = sides[1];
        sides[1] = t;
    }

    void onButtonMsg(Side side, bool hasBattery, uint8_t pct, uint32_t now) {
        RemoteBatteryState &s = sides[side];
        s.lastSeenMs = now;
        if (hasBattery) {
            s.known = true;
            s.percent = pct > 100 ? 100 : pct;
        }
        if (s.docked && (now - s.lastDockedMs > REMOTE_DOCK_TIMEOUT_MS)) {
            s.docked = false;
            s.charged = false;
        }
    }

    // Returns true if the remote transitioned from docked -> undocked.
    bool onHelloMsg(Side side, uint8_t pct, uint32_t now) {
        RemoteBatteryState &s = sides[side];
        bool changed = s.docked;
        s.known = true;
        s.percent = pct > 100 ? 100 : pct;
        s.docked = false;
        s.charged = false;
        s.lastSeenMs = now;
        return changed;
    }

    // Returns true if the docked state changed (e.g. just plugged in / unplugged).
    // Sets *visualChanged (if non-null) when percent, docked, or charged changed.
    bool onStatusMsg(Side side, uint8_t pct, bool docked, bool charged, uint32_t now,
                     bool *visualChanged = nullptr) {
        RemoteBatteryState &s = sides[side];
        uint8_t clamped = pct > 100 ? 100 : pct;
        bool normCharged = docked && charged;
        bool dockChanged = (!s.known && docked) || (s.docked != docked);
        bool changed = !s.known || s.percent != clamped || s.docked != docked ||
                       s.charged != normCharged;
        s.known = true;
        s.percent = clamped;
        s.docked = docked;
        s.charged = normCharged;
        s.lastSeenMs = now;
        if (docked) s.lastDockedMs = now;
        if (visualChanged) *visualChanged = changed;
        return dockChanged;
    }

    // Expires stale docked status if keepalives stopped arriving.
    // Returns true if visual state changed.
    bool update(uint32_t now) {
        bool changed = false;
        for (int i = 0; i < 2; i++) {
            RemoteBatteryState &s = sides[i];
            if (s.docked && (now - s.lastDockedMs > REMOTE_DOCK_TIMEOUT_MS)) {
                s.docked = false;
                s.charged = false;
                changed = true;
            }
        }
        return changed;
    }

    bool isLowUndocked(Side side) const {
        const RemoteBatteryState &s = sides[side];
        return s.known && !s.docked && s.percent < REMOTE_BATT_LOW_PCT;
    }

    bool hasActiveBlink() const {
        for (int i = 0; i < 2; i++) {
            const RemoteBatteryState &s = sides[i];
            if (!s.known) continue;
            if (s.docked && !s.charged) return true;
            if (!s.docked && s.percent < REMOTE_BATT_LOW_PCT) return true;
        }
        return false;
    }
};

inline int batteryBarCount(uint8_t percent, bool charged) {
    if (charged) return 6;
    if (percent > 100) percent = 100;
    int bars = 1 + (percent * 5 + 50) / 100;
    if (bars < 1) bars = 1;
    if (bars > 6) bars = 6;
    return bars;
}

static const Color BATTERY_TRACK_DARK_GREEN(0, 42, 0);

inline Color batteryBarColor(uint8_t percent, bool charged) {
    if (charged || percent >= 60) return Color(0, 230, 0);
    if (percent >= REMOTE_BATT_LOW_PCT) return Color(235, 160, 0);
    return Color(255, 20, 0);
}

// Overlay battery indicators onto row 15 without touching rows 0..14.
// Docked: full 6-LED width shown in dark green background, filled portion in bright
// green/yellow/red so the percentage is immediately readable.
inline void drawBatteryOverlay(FrameBuffer<16> &b, const RemoteBatteryTracker &tracker,
                               uint32_t now) {
    const int y = 15;
    for (int i = 0; i < 2; i++) {
        Side side = (Side)i;
        const RemoteBatteryState &s = tracker.sides[side];
        if (!s.known) continue;

        if (s.docked) {
            int bars = batteryBarCount(s.percent, s.charged);
            Color c = batteryBarColor(s.percent, s.charged);
            bool pulseHigh = ((now / CHARGE_PULSE_MS) & 1) == 0;
            for (int k = 0; k < 6; k++) {
                int x = (side == SIDE_LEFT) ? k : (15 - k);
                Color px = BATTERY_TRACK_DARK_GREEN;
                if (k < bars) {
                    px = c;
                    if (!s.charged && k == bars - 1 && !pulseHigh) {
                        px = Color(c.r / 3, c.g / 3, c.b / 3);
                    }
                }
                b.drawPixel(Position(x, y), px);
            }
        } else if (s.percent < REMOTE_BATT_LOW_PCT) {
            if (((now / LOW_BATT_BLINK_MS) & 1) == 0) {
                int x = (side == SIDE_LEFT) ? 0 : 15;
                b.drawPixel(Position(x, y), Color(255, 0, 0));
            }
        }
    }
}

#endif
