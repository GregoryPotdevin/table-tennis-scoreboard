#ifndef POWER_MANAGER_H
#define POWER_MANAGER_H

// Brightness presets and progressive / automatic sleep state machine.
// Pure C++ (no hardware dependencies) so it can be unit-tested on a computer.

#include <stdint.h>

static constexpr uint8_t POWER_NUM_LEVELS = 3;
static const uint8_t POWER_BRIGHTNESS_LEVELS[POWER_NUM_LEVELS] = {40, 110, 210};  // indoor / shade / sun

class PowerManager {
   public:
    static constexpr uint8_t NUM_LEVELS = POWER_NUM_LEVELS;

    static constexpr uint32_t IDLE_DIM_START_MS = 10UL * 60UL * 1000UL;  // 10 min -> start dimming
    static constexpr uint32_t IDLE_DIM_RAMP_MS = 30UL * 1000UL;          // 30 s smooth dim ramp
    static constexpr uint32_t IDLE_OFF_START_MS = 20UL * 60UL * 1000UL;  // 20 min -> fade to off
    static constexpr uint32_t IDLE_OFF_RAMP_MS = 10UL * 1000UL;          // 10 s fade to off

    uint8_t level = 0;
    uint32_t lastActivityMs = 0;

    void begin(uint8_t initialLevel, uint32_t now) {
        setLevel(initialLevel);
        lastActivityMs = now;
    }

    void setLevel(uint8_t lvl) { level = (lvl < NUM_LEVELS) ? lvl : 0; }

    uint8_t targetBrightness() const { return POWER_BRIGHTNESS_LEVELS[level]; }

    uint8_t standbyBrightness() const {
        uint8_t b = targetBrightness() / 5;
        return b < 8 ? 8 : b;
    }

    uint8_t effectiveBrightness(uint32_t now) const {
        uint32_t idle = now - lastActivityMs;
        uint8_t full = targetBrightness();
        uint8_t dim = standbyBrightness();

        if (idle < IDLE_DIM_START_MS) {
            return full;
        }
        if (idle < IDLE_DIM_START_MS + IDLE_DIM_RAMP_MS) {
            uint32_t t = idle - IDLE_DIM_START_MS;
            uint32_t drop = ((uint32_t)(full - dim) * t) / IDLE_DIM_RAMP_MS;
            return (uint8_t)(full - drop);
        }
        if (idle < IDLE_OFF_START_MS) {
            return dim;
        }
        if (idle < IDLE_OFF_START_MS + IDLE_OFF_RAMP_MS) {
            uint32_t t = idle - IDLE_OFF_START_MS;
            uint32_t drop = ((uint32_t)dim * t) / IDLE_OFF_RAMP_MS;
            return (uint8_t)(dim - drop);
        }
        return 0;
    }

    bool isDimmed(uint32_t now) const { return (now - lastActivityMs) >= IDLE_DIM_START_MS; }

    bool isSleeping(uint32_t now) const { return effectiveBrightness(now) == 0; }

    // Call on user activity. Returns true if the screen was completely asleep
    // (the caller can consume that wake press so it does not add a stray point).
    bool wake(uint32_t now) {
        bool wasAsleep = isSleeping(now);
        lastActivityMs = now;
        return wasAsleep;
    }

    uint8_t cycleBrightness(uint32_t now) {
        level = (level + 1) % NUM_LEVELS;
        lastActivityMs = now;
        return level;
    }
};

#endif
