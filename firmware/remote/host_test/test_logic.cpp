// Tests of the remote's LED, battery and sleep logic on a computer: ./run.sh
#include <cstdio>
#include <cstdlib>

#include "remote_logic.h"
using namespace remote;

static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } else printf("."); } while (0)

static uint8_t level(uint32_t now, bool docked, bool charged, bool undock, Blink b, uint32_t at, bool low) {
    LedInput in{now, docked, charged, undock, b, at, low};
    return ledLevel(in);
}

int main() {
    // battery
    CHECK(batteryPercent(4250) == 100);
    CHECK(batteryPercent(4200) == 100);
    CHECK(batteryPercent(3750) == 50);
    CHECK(batteryPercent(3300) == 0);
    CHECK(batteryPercent(3000) == 0);
    // plug detection: 5 V through 680 k / 1 M is ~2980 mV, nothing is 0
    CHECK(isDocked(2980));
    CHECK(!isDocked(0));
    CHECK(!isDocked(1500));

    // undocked, nothing to show: off
    CHECK(level(1234, false, false, false, Blink::None, 0, false) == 0);
    // docked, charging: breathes between dim and full, never off
    uint8_t lo = 255, hi = 0;
    for (uint32_t t = 0; t < BREATHE_MS; t += 10) {
        uint8_t v = level(t, true, false, false, Blink::None, 0, false);
        if (v < lo) lo = v;
        if (v > hi) hi = v;
    }
    CHECK(lo > 0 && lo < 30);
    CHECK(hi > 240);
    // docked, charged: steady
    CHECK(level(500, true, true, false, Blink::None, 0, false) == 255);
    CHECK(level(1500, true, true, false, Blink::None, 0, false) == 255);
    // just taken out: on
    CHECK(level(100, false, false, true, Blink::None, 0, false) == 255);

    // press delivered: one flash, then back to the background
    CHECK(level(1000, false, false, false, Blink::Delivered, 1000, false) == 255);
    CHECK(level(1000 + OK_ON_MS - 1, false, false, false, Blink::Delivered, 1000, false) == 255);
    CHECK(level(1000 + OK_ON_MS + 5, false, false, false, Blink::Delivered, 1000, false) == 0);
    // not delivered: three flashes in 600 ms
    int on = 0, edges = 0;
    bool prev = false;
    for (uint32_t t = 0; t < 6 * FAIL_MS; t += 10) {
        bool v = level(t, false, false, false, Blink::NotDelivered, 0, false) == 255;
        if (v && !prev) edges++;
        on += v;
        prev = v;
    }
    CHECK(edges == 3);
    CHECK(on == 30);
    // battery low: two slow blinks after the flash
    edges = 0;
    prev = false;
    for (uint32_t t = 0; t < blinkLength(Blink::Delivered, true); t += 10) {
        bool v = blinkOn(Blink::Delivered, true, t);
        if (v && !prev) edges++;
        prev = v;
    }
    CHECK(edges == 3);   // the flash + 2 slow blinks
    CHECK(blinkLength(Blink::Delivered, true) == OK_ON_MS + LOW_GAP_MS + 4 * LOW_MS);
    // a press pattern shows even while docked: off moments are really off
    CHECK(level(OK_ON_MS + 10, true, true, false, Blink::Delivered, 0, true) == 0);

    // sleep
    CHECK(maySleep(3000, false, false, 500, false, false, false));
    CHECK(!maySleep(2000, false, false, 500, false, false, false));   // idle 1.5 s only
    CHECK(!maySleep(9000, true, false, 0, false, false, false));      // docked
    CHECK(!maySleep(9000, false, true, 0, false, false, false));      // held
    CHECK(!maySleep(9000, false, false, 0, true, false, false));      // just taken out
    CHECK(!maySleep(9000, false, false, 0, false, true, false));      // flash running
    CHECK(!maySleep(9000, false, false, 0, false, false, true));      // waiting for the result

    // messages: the scoreboard reads type + pressed in the first 2 bytes
    CHECK(sizeof(ButtonMsg) == 3);
    ButtonMsg m{MSG_BUTTON_STATE, 1, 80};
    const uint8_t *b = (const uint8_t *)&m;
    CHECK(b[0] == 0 && b[1] == 1 && b[2] == 80);
    CHECK(sizeof(HelloMsg) == 2);
    CHECK(sizeof(StatusMsg) == 5);
    StatusMsg s{MSG_STATUS, 65, 1, 0, BAY_RIGHT};
    const uint8_t *sb = (const uint8_t *)&s;
    CHECK(sb[0] == 2 && sb[1] == 65 && sb[2] == 1 && sb[3] == 0 && sb[4] == 2);

    // release: sent again until delivered, for 900 ms at most
    CHECK(releaseStep(1010, 1000, 1000, false, false) == ReleaseStep::Wait);
    CHECK(releaseStep(1010, 1000, 1000, true, true) == ReleaseStep::Done);
    CHECK(releaseStep(1010, 1000, 1000, true, false) == ReleaseStep::Wait);
    CHECK(releaseStep(1040, 1000, 1000, true, false) == ReleaseStep::Resend);
    CHECK(releaseStep(1900, 1000, 1880, true, false) == ReleaseStep::Done);

    // pair ack from the scoreboard
    const uint8_t ack[3] = {3, 'T', 'S'}, bad[3] = {3, 'T', 'X'};
    CHECK(isPairAck(ack, 3));
    CHECK(!isPairAck(bad, 3));
    CHECK(!isPairAck(ack, 2));

    // bay: read only while docked, majority of the samples, undecided when they disagree
    CHECK(bayFromSamples(true, 8, 8) == BAY_LEFT);
    CHECK(bayFromSamples(true, 7, 8) == BAY_LEFT);
    CHECK(bayFromSamples(true, 0, 8) == BAY_RIGHT);
    CHECK(bayFromSamples(true, 2, 8) == BAY_RIGHT);
    CHECK(bayFromSamples(true, 4, 8) == BAY_UNKNOWN);
    CHECK(bayFromSamples(false, 8, 8) == BAY_UNKNOWN);
    CHECK(bayFromSamples(true, 0, 0) == BAY_UNKNOWN);

    // docked status reporting
    CHECK(!shouldSendDockedStatus(1000, false, false, false, false, 80, 80, 0, false));
    CHECK(shouldSendDockedStatus(1000, true, false, false, false, 80, 80, 0, true));      // just docked
    CHECK(shouldSendDockedStatus(1000, true, true, false, false, 80, 80, 0, false));      // first send
    CHECK(!shouldSendDockedStatus(3000, true, true, false, false, 80, 80, 1000, true));   // < 5 s, unchanged
    CHECK(shouldSendDockedStatus(3000, true, true, false, false, 81, 80, 1000, true));    // battery changed
    CHECK(shouldSendDockedStatus(3000, true, true, true, false, 80, 80, 1000, true));     // charged changed
    CHECK(shouldSendDockedStatus(6000, true, true, false, false, 80, 80, 1000, true));    // >= 5 s interval

    printf(fails ? "\n%d failed\n" : "\nall tests passed\n", fails);
    return fails ? 1 : 0;
}
