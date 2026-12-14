#ifndef BUZZER_H
#define BUZZER_H

// Optional passive piezo buzzer on GPIO 3 (safe non-strapping pin on Lolin C3 Mini).
// If no buzzer is wired, the PWM signal simply drives an unconnected pin harmlessly.
// Scheduling logic (BuzzerScheduler) is pure C++ and unit-tested on a computer.

#include <stdint.h>

#define PIN_BUZZER 3
#define BUZZER_LEDC_CH 0

enum class SoundEffect : uint8_t {
    Point,
    Undo,
    ServerSwap,
    SideSwap,
    SetWin,
    MatchWin,
    Reset,
    Brightness,
    Startup,
    OtaReady,
    OtaDone
};

struct ToneNote {
    uint16_t freqHz;      // 0 = silence / gap
    uint16_t durationMs;
};

class BuzzerScheduler {
   public:
    static constexpr uint8_t MAX_NOTES = 8;

    void play(SoundEffect fx, uint32_t now) {
        count = 0;
        index = 0;
        noteStartedAt = now;
        switch (fx) {
            case SoundEffect::Point:
                push(1400, 45);
                break;
            case SoundEffect::Undo:
                push(920, 45);
                push(0, 20);
                push(660, 65);
                break;
            case SoundEffect::ServerSwap:
                push(1100, 35);
                push(0, 30);
                push(1380, 40);
                break;
            case SoundEffect::SideSwap:
                push(880, 55);
                push(1175, 55);
                push(1319, 85);
                break;
            case SoundEffect::SetWin:
                push(1047, 70);
                push(1319, 70);
                push(1568, 130);
                break;
            case SoundEffect::MatchWin:
                push(1047, 80);
                push(1319, 80);
                push(1568, 80);
                push(0, 30);
                push(2093, 240);
                break;
            case SoundEffect::Reset:
                push(784, 55);
                push(0, 25);
                push(1047, 110);
                break;
            case SoundEffect::Brightness:
                push(1650, 25);
                break;
            case SoundEffect::Startup:
                push(880, 50);
                push(0, 20);
                push(1319, 80);
                break;
            case SoundEffect::OtaReady:
                push(1047, 60);
                push(0, 30);
                push(1568, 90);
                break;
            case SoundEffect::OtaDone:
                push(1319, 70);
                push(1760, 70);
                push(2093, 160);
                break;
        }
    }

    void stop() {
        count = 0;
        index = 0;
    }

    // Advances the sequence to `now` and returns the tone frequency (0 = silent).
    uint16_t currentFreq(uint32_t now) {
        while (index < count) {
            uint32_t elapsed = now - noteStartedAt;
            if (elapsed < notes[index].durationMs) {
                return notes[index].freqHz;
            }
            noteStartedAt += notes[index].durationMs;
            index++;
        }
        return 0;
    }

    bool isPlaying(uint32_t now) {
        currentFreq(now);
        return index < count;
    }

   private:
    ToneNote notes[MAX_NOTES] = {};
    uint8_t count = 0;
    uint8_t index = 0;
    uint32_t noteStartedAt = 0;

    void push(uint16_t freqHz, uint16_t durationMs) {
        if (count < MAX_NOTES) {
            notes[count++] = {freqHz, durationMs};
        }
    }
};

#if defined(ESP32)
#include <Arduino.h>

class Buzzer {
   public:
    void begin(uint8_t pin = PIN_BUZZER) {
        ledcSetup(BUZZER_LEDC_CH, 2000, 8);
        ledcAttachPin(pin, BUZZER_LEDC_CH);
        ledcWriteTone(BUZZER_LEDC_CH, 0);
        lastFreq = 0;
    }

    void setMuted(bool m) {
        muted = m;
        if (muted) {
            scheduler.stop();
            applyFreq(0);
        }
    }

    bool isMuted() const { return muted; }

    void play(SoundEffect fx, uint32_t now) {
        if (muted) return;
        scheduler.play(fx, now);
        update(now);
    }

    void update(uint32_t now) {
        uint16_t f = muted ? 0 : scheduler.currentFreq(now);
        applyFreq(f);
    }

   private:
    BuzzerScheduler scheduler;
    uint16_t lastFreq = 0;
    bool muted = false;

    void applyFreq(uint16_t freq) {
        if (freq == lastFreq) return;
        lastFreq = freq;
        ledcWriteTone(BUZZER_LEDC_CH, freq);
    }
};
#endif

#endif
