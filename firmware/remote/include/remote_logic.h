// Remote logic with no hardware in it, so it can be tested on a computer (host_test/).
// The illuminated button is the remote's only light: see design-notes/remote-battery-indicator.md.
#pragma once
#include <math.h>
#include <stdint.h>

namespace remote {

// ------------------------------------------------------------------ battery
const uint32_t BATT_EMPTY_MV = 3300;   // 0 %
const uint32_t BATT_FULL_MV = 4200;    // 100 %
const uint32_t BATT_DONE_MV = 4150;    // docked at or above this: shown as charged
const uint8_t BATT_LOW_PCT = 20;       // a press below this adds two slow blinks

inline uint8_t batteryPercent(uint32_t mv) {
    if (mv >= BATT_FULL_MV) return 100;
    if (mv <= BATT_EMPTY_MV) return 0;
    return (uint8_t)((mv - BATT_EMPTY_MV) * 100 / (BATT_FULL_MV - BATT_EMPTY_MV));
}

// Plug detection: connector 5 V -> 680 k -> pin -> 1 M -> GND, about 3 V when docked.
const uint32_t DOCKED_MV = 2000;
inline bool isDocked(uint32_t pinMv) { return pinMv > DOCKED_MV; }

// ------------------------------------------------------------------ LED
enum class Blink : uint8_t { None, Delivered, NotDelivered };

const uint32_t BREATHE_MS = 2000;     // docked and charging
const uint32_t UNDOCK_ON_MS = 5000;   // taken out of the bay: on, then sleep
const uint32_t OK_ON_MS = 150;        // press delivered: one flash
const uint32_t FAIL_MS = 100;         // press not delivered: three quick flashes (on/off)
const uint32_t LOW_GAP_MS = 300;      // then, battery low: a pause...
const uint32_t LOW_MS = 400;          // ...and two slow blinks (on/off)

// how long a press pattern lasts, from the moment the send result is known
inline uint32_t blinkLength(Blink b, bool low) {
    if (b == Blink::None) return 0;
    uint32_t t = b == Blink::Delivered ? OK_ON_MS : 6 * FAIL_MS;
    return low ? t + LOW_GAP_MS + 4 * LOW_MS : t;
}

// is the LED on, t ms into a press pattern?
inline bool blinkOn(Blink b, bool low, uint32_t t) {
    uint32_t first = b == Blink::Delivered ? OK_ON_MS : 6 * FAIL_MS;
    if (t < first) return b == Blink::Delivered ? true : (t / FAIL_MS) % 2 == 0;
    if (!low || t < first + LOW_GAP_MS) return false;
    t -= first + LOW_GAP_MS;
    return t < 4 * LOW_MS && (t / LOW_MS) % 2 == 0;
}

struct LedInput {
    uint32_t now;          // ms
    bool docked;
    bool charged;          // docked and battery >= BATT_DONE_MV
    bool undockShown;      // within UNDOCK_ON_MS of being taken out
    Blink blink;           // last press result, if its pattern is still running
    uint32_t blinkAt;      // when it started
    bool low;              // battery below BATT_LOW_PCT
};

// LED brightness, 0..255. A press pattern wins over everything else.
inline uint8_t ledLevel(const LedInput &in) {
    if (in.blink != Blink::None) {
        uint32_t t = in.now - in.blinkAt;
        if (t < blinkLength(in.blink, in.low)) return blinkOn(in.blink, in.low, t) ? 255 : 0;
    }
    if (in.undockShown) return 255;
    if (in.docked && in.charged) return 255;
    if (in.docked) {   // breathing, never quite off so it reads as "alive"
        float ph = (float)(in.now % BREATHE_MS) / BREATHE_MS;
        float v = 0.5f - 0.5f * cosf(ph * 2.0f * (float)M_PI);
        return (uint8_t)(12 + v * 243);
    }
    return 0;
}

// ------------------------------------------------------------------ sleep
const uint32_t IDLE_SLEEP_MS = 2000;   // undocked, released this long: deep sleep

// May the remote go to deep sleep now? Never while docked (it runs from the case's 5 V),
// while the button is held, or while a light pattern still has to show.
inline bool maySleep(uint32_t now, bool docked, bool pressed, uint32_t lastActivity,
                     bool undockShown, bool blinkRunning, bool awaitingSendResult) {
    if (docked || pressed || undockShown || blinkRunning || awaitingSendResult) return false;
    return now - lastActivity >= IDLE_SLEEP_MS;
}

// ------------------------------------------------------------------ release
// The scoreboard counts a point when it hears the release, within 1 s of the last message:
// a release that did not get through is sent again until it does, or until that is too late.
const uint32_t RELEASE_RETRY_MS = 40;
const uint32_t RELEASE_GIVE_UP_MS = 900;

enum class ReleaseStep : uint8_t { Wait, Resend, Done };

// resultKnown / delivered: the outcome of the last try
inline ReleaseStep releaseStep(uint32_t now, uint32_t firstTry, uint32_t lastTry, bool resultKnown,
                               bool delivered) {
    if (resultKnown && delivered) return ReleaseStep::Done;
    if (now - firstTry >= RELEASE_GIVE_UP_MS) return ReleaseStep::Done;
    return resultKnown && now - lastTry >= RELEASE_RETRY_MS ? ReleaseStep::Resend : ReleaseStep::Wait;
}

// ------------------------------------------------------------------ messages
// Byte 0: type. The scoreboard reads bytes 0-1 of a button message and ignores unknown
// types, so the battery byte, hello and status messages remain backward-compatible.
// A status message without its 5th byte (bay) leaves the remotes' sides as they are.
enum MessageType : uint8_t { MSG_BUTTON_STATE = 0, MSG_HELLO = 1, MSG_STATUS = 2, MSG_PAIR_ACK = 3 };

// Pairing, no MAC to type: docked, the remote broadcasts its status (with its bay); the
// scoreboard answers with a pair ack (3, 'T', 'S') from which the remote learns its MAC.
inline bool isPairAck(const uint8_t *data, int len) {
    return len >= 3 && data[0] == MSG_PAIR_ACK && data[1] == 'T' && data[2] == 'S';
}

struct __attribute__((packed)) ButtonMsg {
    uint8_t type;      // MSG_BUTTON_STATE
    uint8_t pressed;   // 1 / 0
    uint8_t battery;   // %
};

struct __attribute__((packed)) HelloMsg {
    uint8_t type;      // MSG_HELLO: taken out of the bay
    uint8_t battery;   // %
};

struct __attribute__((packed)) StatusMsg {
    uint8_t type;      // MSG_STATUS: docked/charging battery report
    uint8_t battery;   // % (0..100)
    uint8_t docked;    // 1 if docked on 5 V, 0 if undocked
    uint8_t charged;   // 1 if docked and battery >= BATT_DONE_MV
    uint8_t bay;       // BAY_LEFT / BAY_RIGHT: the bay it charges in (BAY_UNKNOWN if not docked)
};

// ------------------------------------------------------------------ bay
// The connector's outer pin on the face side tells the bays apart: in the left bay (seen from
// the front) the case ties it to GND, in the right bay it is left free. The remote reads it
// through 1 k with its pull-up: low -> left, high -> right. It is read only while docked.
enum Bay : uint8_t { BAY_UNKNOWN = 0, BAY_LEFT = 1, BAY_RIGHT = 2 };

// lowReads of n samples of the bay pin read low (contacts may bounce while it slides in)
inline uint8_t bayFromSamples(bool docked, int lowReads, int n) {
    if (!docked || n <= 0) return BAY_UNKNOWN;
    if (lowReads * 4 >= n * 3) return BAY_LEFT;
    if (lowReads * 4 <= n) return BAY_RIGHT;
    return BAY_UNKNOWN;
}

const uint32_t DOCK_STATUS_INTERVAL_MS = 5000;  // keepalive while docked

// Should the remote send a StatusMsg now? Only while docked (undocking sends HelloMsg).
inline bool shouldSendDockedStatus(uint32_t now, bool docked, bool prevDocked, bool charged,
                                   bool prevCharged, uint8_t battPct, uint8_t lastSentBattPct,
                                   uint32_t lastStatusSend, bool hasSentStatus) {
    if (!docked) return false;
    if (!prevDocked || !hasSentStatus) return true;
    if (charged != prevCharged || battPct != lastSentBattPct) return true;
    return now - lastStatusSend >= DOCK_STATUS_INTERVAL_MS;
}

}  // namespace remote
