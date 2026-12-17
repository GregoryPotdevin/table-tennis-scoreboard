// Host tests for scoreboard UX features:
//   - swapFirstService() at 0-0
//   - WirelessButton short press, long-press undo, two-remote cancel, timeout
//   - PowerManager brightness presets & progressive/auto sleep
//   - RemoteBatteryTracker docked bars, charging pulse, undocked low-battery red dot
//   - Animations (startup, side swap, victory, brightness overlay, reset bar, OTA)
//   - BuzzerScheduler melodies
//   - RemotePairing: a remote docked in a bay is paired to that side, no MAC to type
#include <cstdio>

#include "WirelessButton.h"
#include "animations.h"
#include "buzzer.h"
#include "led_screen.h"
#include "power_manager.h"
#include "remote_battery.h"
#include "remote_pairing.h"
#include "tt_game.h"

static int fails = 0;
#define CHECK(c)                                                              \
    do {                                                                      \
        if (!(c)) {                                                           \
            std::printf("FAIL line %d: %s\n", __LINE__, #c);                  \
            fails++;                                                          \
        } else {                                                              \
            std::printf(".");                                                 \
        }                                                                     \
    } while (0)

static int countLitPixels(const FrameBuffer<16> &b) {
    int n = 0;
    for (int i = 0; i < 256; i++) {
        if (b.nextBuffer[i] != Color()) n++;
    }
    return n;
}

static void testServerSwapAtStart() {
    TTGame g;
    g.reset();
    g.firstServicePlayer = 0;
    CHECK(g.isMatchStart());
    Side initial = g.currentServiceSide();
    CHECK(g.swapFirstService());
    CHECK(g.currentServiceSide() != initial);
    CHECK(g.swapFirstService());
    CHECK(g.currentServiceSide() == initial);

    // Once a point is scored, swapFirstService must refuse
    g.addPoint(0);
    CHECK(!g.isMatchStart());
    CHECK(!g.swapFirstService());

    // After undoing back to 0-0, swapFirstService works again
    CHECK(g.undo());
    CHECK(g.isMatchStart());
    CHECK(g.swapFirstService());
}

static void testWirelessButtonUndo() {
    int shortCount = 0;
    int longCount = 0;
    WirelessButton btn;
    setStubMillis(0);
    btn.begin();
    btn.onPressed([&]() { shortCount++; });
    btn.onLongPressed([&]() { longCount++; }, 1200);

    // Quick tap (like EXT0 wake-up: pressed=1 then pressed=0 30 ms later)
    btn.updateWirelessState(true, 100);
    CHECK(shortCount == 0 && longCount == 0);
    btn.updateWirelessState(false, 130);
    CHECK(shortCount == 1 && longCount == 0);

    // Same-tick press + release edge
    btn.updateWirelessState(true, 500);
    btn.updateWirelessState(false, 500);
    CHECK(shortCount == 2 && longCount == 0);

    // Long press with 250 ms keepalives -> triggers undo once at 1200 ms, no score on release
    btn.updateWirelessState(true, 1000);
    for (uint32_t t = 1250; t <= 2000; t += 250) {
        btn.updateWirelessState(true, t);
        btn.update(t);
    }
    CHECK(longCount == 0 && shortCount == 2);
    btn.update(2200);
    CHECK(longCount == 1 && shortCount == 2);
    btn.update(2400);  // still held: must not double-fire
    CHECK(longCount == 1);
    btn.updateWirelessState(false, 2500);
    CHECK(shortCount == 2 && longCount == 1);

    // Simultaneous hold cancelled (two-remote reset): neither score nor undo fires
    btn.updateWirelessState(true, 3000);
    btn.cancelPress();
    btn.updateWirelessState(true, 3500);
    btn.update(4500);
    btn.updateWirelessState(false, 4600);
    CHECK(shortCount == 2 && longCount == 1);

    // Radio timeout (> 1000 ms without keepalive): clears press without scoring or undoing
    btn.updateWirelessState(true, 5000);
    btn.update(6100);
    CHECK(!btn.isPressed());
    CHECK(shortCount == 2 && longCount == 1);
}

static void testPowerManager() {
    PowerManager pm;
    pm.begin(0, 1000);
    CHECK(pm.targetBrightness() == 40);
    CHECK(pm.effectiveBrightness(1000) == 40);
    CHECK(!pm.isDimmed(1000));
    CHECK(!pm.isSleeping(1000));

    // Cycle brightness presets 0 -> 1 -> 2 -> 0
    CHECK(pm.cycleBrightness(2000) == 1);
    CHECK(pm.targetBrightness() == 110);
    CHECK(pm.cycleBrightness(3000) == 2);
    CHECK(pm.targetBrightness() == 210);
    CHECK(pm.cycleBrightness(4000) == 0);
    CHECK(pm.targetBrightness() == 40);

    // Progressive dim after 10 min (at level 2 = 210, standby = 42)
    pm.begin(2, 0);
    CHECK(pm.effectiveBrightness(PowerManager::IDLE_DIM_START_MS - 1) == 210);
    CHECK(pm.isDimmed(PowerManager::IDLE_DIM_START_MS));
    uint8_t midDim = pm.effectiveBrightness(PowerManager::IDLE_DIM_START_MS +
                                            PowerManager::IDLE_DIM_RAMP_MS / 2);
    CHECK(midDim < 210 && midDim > pm.standbyBrightness());
    CHECK(pm.effectiveBrightness(PowerManager::IDLE_DIM_START_MS +
                                 PowerManager::IDLE_DIM_RAMP_MS) == pm.standbyBrightness());

    // Auto-sleep fade to 0 after 20 min
    uint8_t midOff = pm.effectiveBrightness(PowerManager::IDLE_OFF_START_MS +
                                            PowerManager::IDLE_OFF_RAMP_MS / 2);
    CHECK(midOff < pm.standbyBrightness() && midOff > 0);
    uint32_t asleepAt = PowerManager::IDLE_OFF_START_MS + PowerManager::IDLE_OFF_RAMP_MS;
    CHECK(pm.effectiveBrightness(asleepAt) == 0);
    CHECK(pm.isSleeping(asleepAt));

    // Wake from full sleep reports wasAsleep == true and restores full brightness
    CHECK(pm.wake(asleepAt + 5000));
    CHECK(!pm.isSleeping(asleepAt + 5000));
    CHECK(pm.effectiveBrightness(asleepAt + 5000) == 210);

    // Wake while only dimmed reports wasAsleep == false
    uint32_t dimmedAt = asleepAt + 5000 + PowerManager::IDLE_DIM_START_MS + 5000;
    CHECK(pm.isDimmed(dimmedAt) && !pm.isSleeping(dimmedAt));
    CHECK(!pm.wake(dimmedAt));
    CHECK(pm.effectiveBrightness(dimmedAt) == 210);
}

static void testBatteryOverlay() {
    RemoteBatteryTracker tracker;
    FrameBuffer<16> b;
    b.init();

    // Left remote docked at 80% charging -> green bar on row 15 cols 0..4, top LED pulses
    bool vis = false;
    CHECK(tracker.onStatusMsg(SIDE_LEFT, 80, true, false, 1000, &vis));
    CHECK(vis);
    // Repeated identical keepalive -> dockChanged == false, visualChanged == false
    CHECK(!tracker.onStatusMsg(SIDE_LEFT, 80, true, false, 6000, &vis));
    CHECK(!vis);
    CHECK(tracker.hasActiveBlink());

    b.clear();
    drawBatteryOverlay(b, tracker, 0);
    CHECK(b.nextBuffer[15 * 16 + 0].g > 200);
    CHECK(b.nextBuffer[15 * 16 + 4].g > 200);  // 5th bar lit high
    CHECK(b.nextBuffer[15 * 16 + 5] == BATTERY_TRACK_DARK_GREEN);  // dark green track shows full width
    // Pulse low phase dims top bar (col 4) while staying above dark green track
    b.clear();
    drawBatteryOverlay(b, tracker, CHARGE_PULSE_MS);
    CHECK(b.nextBuffer[15 * 16 + 4].g < b.nextBuffer[15 * 16 + 0].g);
    CHECK(b.nextBuffer[15 * 16 + 4].g > BATTERY_TRACK_DARK_GREEN.g);

    // Charged -> all 6 bars solid bright green, no pulse
    tracker.onStatusMsg(SIDE_LEFT, 100, true, true, 10000);
    CHECK(!tracker.hasActiveBlink());
    b.clear();
    drawBatteryOverlay(b, tracker, CHARGE_PULSE_MS);
    for (int x = 0; x < 6; x++) {
        CHECK(b.nextBuffer[15 * 16 + x] == Color(0, 230, 0));
    }

    // Right remote undocked and low battery (15%) -> blinking red dot at (15, 15)
    tracker.onButtonMsg(SIDE_RIGHT, true, 15, 11000);
    CHECK(tracker.isLowUndocked(SIDE_RIGHT));
    CHECK(tracker.hasActiveBlink());
    b.clear();
    drawBatteryOverlay(b, tracker, 0);
    CHECK(b.nextBuffer[15 * 16 + 15] == Color(255, 0, 0));
    CHECK(b.nextBuffer[15 * 16 + 14] == Color());
    b.clear();
    drawBatteryOverlay(b, tracker, LOW_BATT_BLINK_MS);
    CHECK(b.nextBuffer[15 * 16 + 15] == Color());  // off phase of blink

    // Undocked at >= 20% -> no dot on row 15
    tracker.onButtonMsg(SIDE_RIGHT, true, 25, 12000);
    CHECK(!tracker.isLowUndocked(SIDE_RIGHT));
    b.clear();
    drawBatteryOverlay(b, tracker, 0);
    CHECK(b.nextBuffer[15 * 16 + 15] == Color());

    // Dock timeout clears docked state after REMOTE_DOCK_TIMEOUT_MS
    CHECK(tracker.update(10000 + REMOTE_DOCK_TIMEOUT_MS + 1));
    CHECK(!tracker.sides[SIDE_LEFT].docked);
}

static void testAnimations() {
    FrameBuffer<16> b;
    b.init();

    // Startup animation produces lit frames across all 3 rallies and curtain wipe
    renderStartupAnim(b, 0);
    CHECK(countLitPixels(b) > 10);
    renderStartupAnim(b, 700);
    CHECK(countLitPixels(b) > 10);
    renderStartupAnim(b, 1450);
    CHECK(countLitPixels(b) > 10);
    renderStartupAnim(b, 2400);
    CHECK(countLitPixels(b) > 10);

    // Side swap animation draws moving red/blue chevrons
    renderSideSwapAnim(b, 400, 1);
    CHECK(countLitPixels(b) > 10);

    // Victory animation draws crown + fireworks for both players
    renderVictoryAnim(b, 500, 0);
    CHECK(countLitPixels(b) > 30);
    renderVictoryAnim(b, 1200, 1);
    CHECK(countLitPixels(b) > 30);

    // Brightness overlay grows brighter/more pixels with level
    renderBrightnessOverlay(b, 0);
    int n0 = countLitPixels(b);
    renderBrightnessOverlay(b, 1);
    int n1 = countLitPixels(b);
    renderBrightnessOverlay(b, 2);
    int n2 = countLitPixels(b);
    CHECK(n0 > 0 && n1 > n0 && n2 > n1);

    // Reset hold bar
    b.clear();
    drawResetHoldBar(b, 200, 2000);
    CHECK(countLitPixels(b) == 0);
    drawResetHoldBar(b, 1000, 2000);
    CHECK(countLitPixels(b) == 8);
    drawResetHoldBar(b, 2000, 2000);
    CHECK(countLitPixels(b) == 16);

    // OTA screen: waiting, flashing 50%, error
    drawOtaScreen(b, 200, -1, false);
    CHECK(countLitPixels(b) > 10);
    drawOtaScreen(b, 200, 50, false);
    CHECK(b.nextBuffer[13 * 16 + 0].g > 200);
    CHECK(b.nextBuffer[13 * 16 + 15].g < 50);
    drawOtaScreen(b, 200, 0, true);
    CHECK(b.nextBuffer[3 * 16 + 3] == Color(255, 0, 0));

    // AnimationState lifecycle
    AnimationState st;
    CHECK(!st.active(100));
    st.start(AnimType::Startup, 100, ANIM_STARTUP_MS);
    CHECK(st.active(100));
    CHECK(st.active(100 + ANIM_STARTUP_MS - 1));
    CHECK(!st.active(100 + ANIM_STARTUP_MS));
}

static void testRemoteSides() {
    const uint8_t A[6] = {1, 2, 3, 4, 5, 6}, B[6] = {9, 8, 7, 6, 5, 4}, C[6] = {7, 7, 7, 7, 7, 7};
    RemotePairing p;
    CHECK(p.sideOf(A) < 0 && p.sideOf(B) < 0);                               // nothing paired
    CHECK(p.onDocked(A, REMOTE_BAY_UNKNOWN) == RemotePairing::NoChange);     // bay not read
    CHECK(p.sideOf(A) < 0);
    CHECK(p.onDocked(A, REMOTE_BAY_LEFT) == RemotePairing::Paired);          // A docked left
    CHECK(p.sideOf(A) == SIDE_LEFT);
    CHECK(p.onDocked(A, REMOTE_BAY_LEFT) == RemotePairing::NoChange);
    CHECK(p.onDocked(B, REMOTE_BAY_RIGHT) == RemotePairing::Paired);         // B docked right
    CHECK(p.sideOf(A) == SIDE_LEFT && p.sideOf(B) == SIDE_RIGHT);
    CHECK(p.onDocked(A, REMOTE_BAY_RIGHT) == RemotePairing::Swapped);        // A into the right bay
    CHECK(p.sideOf(A) == SIDE_RIGHT && p.sideOf(B) == SIDE_LEFT);
    CHECK(p.onDocked(B, REMOTE_BAY_LEFT) == RemotePairing::NoChange);        // consistent
    CHECK(p.onDocked(C, REMOTE_BAY_LEFT) == RemotePairing::Paired);          // a new remote replaces B
    CHECK(p.sideOf(C) == SIDE_LEFT && p.sideOf(B) < 0 && p.sideOf(A) == SIDE_RIGHT);
    // saved and loaded
    uint8_t buf[RemotePairing::SAVED_SIZE];
    p.save(buf);
    RemotePairing q;
    q.load(buf);
    CHECK(q.sideOf(C) == SIDE_LEFT && q.sideOf(A) == SIDE_RIGHT && q.sideOf(B) < 0);
    // first remote docked right while the left is free: stays right; a second one left
    RemotePairing r;
    CHECK(r.onDocked(A, REMOTE_BAY_RIGHT) == RemotePairing::Paired && r.sideOf(A) == SIDE_RIGHT);
    CHECK(r.onDocked(B, REMOTE_BAY_RIGHT) == RemotePairing::Paired);         // B takes the right bay,
    CHECK(r.sideOf(B) == SIDE_RIGHT && r.sideOf(A) == SIDE_LEFT);            // A moves to the free side

    // battery states follow the remotes
    RemoteBatteryTracker t;
    t.onStatusMsg(SIDE_LEFT, 30, true, false, 1000);
    t.onStatusMsg(SIDE_RIGHT, 90, true, false, 1000);
    t.swapSides();
    CHECK(t.sides[SIDE_LEFT].percent == 90 && t.sides[SIDE_RIGHT].percent == 30);

    // the arrow points to the side: tip and head on that side, nothing beyond the tip
    FrameBuffer<16> b;
    b.init();
    auto lit = [&](int x, int y) {
        Color c = b.nextBuffer[y * 16 + x];
        return c.r || c.g || c.b;
    };
    renderRemoteSideAnim(b, 0, SIDE_LEFT | (1 << 1));
    CHECK(lit(4, 7) && !lit(3, 7) && lit(8, 3) && lit(12, 7));   // tip at x=4, head up to row 3
    CHECK(b.nextBuffer[7 * 16 + 4].b > 200);                     // blue player
    renderRemoteSideAnim(b, 0, SIDE_RIGHT);
    CHECK(lit(11, 7) && !lit(12, 7) && lit(7, 3) && lit(3, 7));
    CHECK(b.nextBuffer[7 * 16 + 11].r > 200);                    // red player
    renderRemoteSideAnim(b, 400, SIDE_LEFT);                     // slides towards the edge
    CHECK(lit(2, 7));
}

static void testBuzzer() {
    BuzzerScheduler bz;
    CHECK(bz.currentFreq(0) == 0);
    CHECK(!bz.isPlaying(0));

    bz.play(SoundEffect::Point, 100);
    CHECK(bz.isPlaying(100));
    CHECK(bz.currentFreq(100) == 1400);
    CHECK(bz.currentFreq(144) == 1400);
    CHECK(bz.currentFreq(145) == 0);
    CHECK(!bz.isPlaying(145));

    bz.play(SoundEffect::Undo, 1000);
    CHECK(bz.currentFreq(1000) == 920);
    CHECK(bz.currentFreq(1050) == 0);     // gap
    CHECK(bz.currentFreq(1070) == 660);   // second note
    CHECK(bz.currentFreq(1200) == 0);     // done

    bz.play(SoundEffect::MatchWin, 2000);
    CHECK(bz.currentFreq(2000) == 1047);
    bz.stop();
    CHECK(bz.currentFreq(2010) == 0);
}

int main() {
    testServerSwapAtStart();
    testWirelessButtonUndo();
    testPowerManager();
    testBatteryOverlay();
    testAnimations();
    testBuzzer();
    testRemoteSides();

    std::printf(fails ? "\n%d FAILED\n" : "\nall feature tests passed\n", fails);
    return fails ? 1 : 0;
}
