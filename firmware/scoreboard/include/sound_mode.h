#ifndef SOUND_MODE_H
#define SOUND_MODE_H

// Sound on / off, chosen with a long press on the undo button (pure C++, host-testable).
//   SOUND_ALL:   beeps and the spoken score
//   SOUND_BEEPS: beeps only (offered only when the voice module is there)
//   SOUND_OFF:   silent

#include <stdint.h>

enum SoundMode : uint8_t { SOUND_ALL = 0, SOUND_BEEPS = 1, SOUND_OFF = 2 };

inline SoundMode nextSoundMode(uint8_t mode, bool voicePresent) {
    if (!voicePresent) return mode == SOUND_OFF ? SOUND_ALL : SOUND_OFF;
    return (SoundMode)((mode + 1) % 3);
}

inline SoundMode savedSoundMode(uint8_t saved) { return saved <= SOUND_OFF ? (SoundMode)saved : SOUND_ALL; }

// A button with a tap and a long hold: the tap fires on release (if short), the hold fires once
// while still held. Between the two, releasing does nothing.
class TapHoldButton {
   public:
    enum Event : uint8_t { NONE, TAP, HOLD };

    TapHoldButton(uint32_t tapMaxMs, uint32_t holdMs) : tapMax(tapMaxMs), hold(holdMs) {}

    // pressed: debounced state; consumed: the press woke the screen, ignore it
    Event update(bool pressed, uint32_t now, bool consumed = false) {
        if (pressed) {
            if (!down) {
                down = true;
                downAt = now;
                done = consumed;
                return NONE;
            }
            if (!done && now - downAt >= hold) {
                done = true;
                return HOLD;
            }
            return NONE;
        }
        if (!down) return NONE;
        uint32_t held = now - downAt;
        bool wasDone = done;
        down = false;
        done = false;
        return (!wasDone && held < tapMax) ? TAP : NONE;
    }

    // how long it has been held, 0 when released or already used
    uint32_t heldMs(uint32_t now) const { return (down && !done) ? now - downAt : 0; }
    bool isDown() const { return down; }

   private:
    uint32_t tapMax, hold;
    uint32_t downAt = 0;
    bool down = false;
    bool done = false;
};

#endif
