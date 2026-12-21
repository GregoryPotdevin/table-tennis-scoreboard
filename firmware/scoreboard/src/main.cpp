#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_now.h>

#include "EasyButton.h"
#include "WirelessButton.h"
#include "animations.h"
#include "both_hold.h"
#include "buzzer.h"
#include "rgb_color.h"
#include "frame_buffer.h"
#include "led_screen.h"
#include "ota_mode.h"
#include "position.h"
#include "power_manager.h"
#include "remote_battery.h"
#include "remote_pairing.h"
#include "scoreboard.h"
#include "sound_mode.h"
#include "tt_game.h"
#include "voice.h"

enum State { STATE_PLAYING, STATE_BOTH_HELD };

State state = STATE_PLAYING;

TTGame game;
PowerManager powerManager;
RemoteBatteryTracker remoteBattery;
AnimationState anim;
Buzzer buzzer;
Voice voice;   // optional DFPlayer Mini: the spoken score (see voice.h)
Preferences prefs;
RemotePairing pairing;   // the remotes' MACs and sides, learnt when they dock (see remote_pairing.h)

FrameBuffer<16> ledBuffer;

#define PIN_LEFT_BTN 5
#define PIN_RIGHT_BTN 6
// optional small buttons (GPIO to GND); nothing happens if they are not fitted
#define PIN_UNDO 7
#define PIN_RESET 10
#define RESET_HOLD_MS 2000        // hold reset this long to start a new match
#define BOTH_HOLD_MS 2000         // both players' buttons held this long: new match too
#define RESET_SHORT_MAX_MS 800    // short tap on reset cycles brightness
#define REMOTE_UNDO_HOLD_MS 1200  // hold a remote button this long to undo
#define UNDO_TAP_MAX_MS 800       // the undo button undoes on release, if released this soon
#define SOUND_HOLD_MS 2000        // hold the undo button this long to change the sound mode

EasyButton leftButton(PIN_LEFT_BTN, 35, true);
EasyButton rightButton(PIN_RIGHT_BTN, 35, true);
EasyButton undoButton(PIN_UNDO, 35, true);
EasyButton resetButton(PIN_RESET, 35, true);
TapHoldButton undoTapHold(UNDO_TAP_MAX_MS, SOUND_HOLD_MS);
SoundMode soundMode = SOUND_ALL;
BothHold bothHold(BOTH_HOLD_MS);

// After a set: its final score stays up, the winner's points blinking
#define SET_END_MS 3000
#define MATCH_END_BLINK_MS 1500
#define BLINK_MS 250
struct {
    int set = -1;  // -1: showing the current set
    int winner = -1;
    unsigned long at = 0;
    unsigned long durationMs = SET_END_MS;
    int phase = 0;
    bool isMatchEnd = false;
} setEnd;

WirelessButton leftWirelessButton;
WirelessButton rightWirelessButton;

Scoreboard scoreboard;

struct {
    unsigned long leftButtonTime = 0;
    unsigned long rightButtonTime = 0;
} debounce;

bool mustRefresh = false;

void setupButtons();
void setupWireless();
void setupEspNow();
void sendPairAck(const uint8_t *mac);

// Wake from auto-sleep. Returns true if the screen was completely off
// (so the wake press can be consumed without scoring or undoing).
bool handleWake(uint32_t now) {
    bool wasAsleep = powerManager.wake(now);
    if (wasAsleep) {
        scoreboard.setBrightness(powerManager.targetBrightness());
        buzzer.play(SoundEffect::Brightness, now);
        mustRefresh = true;
    }
    return wasAsleep;
}

void resetMatch(uint32_t now) {
    game.reset();
    setEnd.set = -1;
    anim.stop();
    debounce.leftButtonTime = 0;
    debounce.rightButtonTime = 0;
    buzzer.play(SoundEffect::Reset, now);
    voice.say(voiceForNewMatch(game), now);
    mustRefresh = true;
}

void applySoundMode() {
    buzzer.setMuted(soundMode == SOUND_OFF);
    voice.setEnabled(soundMode == SOUND_ALL);
}

// undo held 2 s: beeps + voice -> beeps only -> silent (beeps + voice <-> silent without the voice module)
void cycleSoundMode(uint32_t now) {
    soundMode = nextSoundMode(soundMode, voice.present());
    prefs.putUChar("sound", soundMode);
    applySoundMode();
    anim.start(AnimType::Sound, now, ANIM_SOUND_MS, soundMode);
    buzzer.play(SoundEffect::Brightness, now);
    mustRefresh = true;
}

void cycleBrightness(uint32_t now) {
    uint8_t lvl = powerManager.cycleBrightness(now);
    prefs.putUChar("bright", lvl);
    scoreboard.setBrightness(powerManager.targetBrightness());
    anim.start(AnimType::Brightness, now, ANIM_BRIGHTNESS_MS, lvl);
    buzzer.play(SoundEffect::Brightness, now);
    mustRefresh = true;
}

void setup() {
    Serial.begin(115200);
    Serial.println("Startup");

    state = STATE_PLAYING;
    game.reset();
    ledBuffer.init();
    scoreboard.setup();
    buzzer.begin(PIN_BUZZER);

    // Hold reset (or both wired buttons) at boot to enter Wi-Fi Web OTA mode
    if (shouldEnterOtaMode(PIN_RESET, PIN_LEFT_BTN, PIN_RIGHT_BTN)) {
        runOtaMode(scoreboard, ledBuffer, buzzer);
    }

    prefs.begin("ttsb", false);
    uint8_t savedBrightness = prefs.getUChar("bright", 0);
    soundMode = savedSoundMode(prefs.getUChar("sound", SOUND_ALL));
    applySoundMode();
    uint8_t savedPairing[RemotePairing::SAVED_SIZE] = {};
    if (prefs.getBytes("remotes", savedPairing, sizeof(savedPairing)) == sizeof(savedPairing)) {
        pairing.load(savedPairing);
    }
    uint32_t now = millis();
    powerManager.begin(savedBrightness, now);
    scoreboard.setBrightness(powerManager.targetBrightness());

    mustRefresh = true;

    setupWireless();
    setupButtons();
    voice.begin();

    anim.start(AnimType::Startup, millis(), ANIM_STARTUP_MS);
    buzzer.play(SoundEffect::Startup, millis());

    Serial.println("Ready !");
}

void scorePoint(Side side) {
    uint32_t now = millis();
    anim.stop();

    int prevSet = game.currentSet;
    bool prevSwapped = game.endsSwapped(prevSet);
    bool wasOver = game.isFinished();
    int scorer = game.player(side);

    game.addSidePoint(side);
    bool matchWon = !wasOver && game.isFinished();
    bool setWon = !wasOver && game.currentSet != prevSet;
    bool endsChanged = !wasOver && !setWon && game.endsSwapped(game.currentSet) != prevSwapped;
    if (!wasOver) voice.say(voiceForPoint(game, side, scorer, setWon, matchWon, endsChanged), now);

    if (!wasOver && game.isFinished()) {
        // Match won: brief winning score blink, then victory animation
        setEnd.set = prevSet;
        setEnd.winner = scorer;
        setEnd.at = now;
        setEnd.durationMs = MATCH_END_BLINK_MS;
        setEnd.phase = 0;
        setEnd.isMatchEnd = true;
        buzzer.play(SoundEffect::MatchWin, now);
    } else if (!wasOver && game.currentSet != prevSet) {
        // Set won: blink its final score, then animate end swap
        setEnd.set = prevSet;
        setEnd.winner = scorer;
        setEnd.at = now;
        setEnd.durationMs = SET_END_MS;
        setEnd.phase = 0;
        setEnd.isMatchEnd = false;
        buzzer.play(SoundEffect::SetWin, now);
    } else if (!wasOver && game.endsSwapped(game.currentSet) != prevSwapped) {
        // Deciding set reached 5 points: animate end swap immediately
        setEnd.set = -1;
        anim.start(AnimType::SideSwap, now, ANIM_SIDE_SWAP_MS, game.player(SIDE_LEFT));
        buzzer.play(SoundEffect::SideSwap, now);
    } else if (!wasOver) {
        setEnd.set = -1;  // a point in the new set ends that display
        buzzer.play(SoundEffect::Point, now);
    }
    mustRefresh = true;
}

void onLeftButtonPressed() {
    if (state != STATE_PLAYING) return;

    unsigned long now = millis();
    if (handleWake(now)) return;
    if (debounce.leftButtonTime == 0 || now - debounce.leftButtonTime > 2000) {
        scorePoint(SIDE_LEFT);
        debounce.leftButtonTime = now | 1;
    }
}

void onRightButtonPressed() {
    if (state != STATE_PLAYING) return;

    unsigned long now = millis();
    if (handleWake(now)) return;
    if (debounce.rightButtonTime == 0 || now - debounce.rightButtonTime > 2000) {
        scorePoint(SIDE_RIGHT);
        debounce.rightButtonTime = now | 1;
    }
}

void undoAction(uint32_t now);

// a remote held down (the wired undo button goes through undoTapHold in loop())
void onUndoPressed() {
    if (state != STATE_PLAYING) return;

    uint32_t now = millis();
    if (handleWake(now)) return;
    undoAction(now);
}

void undoAction(uint32_t now) {
    anim.stop();

    if (game.undo()) {
        setEnd.set = -1;
        debounce.leftButtonTime = 0;
        debounce.rightButtonTime = 0;
        buzzer.play(SoundEffect::Undo, now);
        voice.say(voiceForUndo(game), now);
        mustRefresh = true;
    } else if (game.swapFirstService()) {
        // At 0-0 in set 1: swap starting server
        buzzer.play(SoundEffect::ServerSwap, now);
        voice.say(voiceForServerSwap(game), now);
        mustRefresh = true;
    }
}

void setupButtons() {
    leftButton.begin();
    rightButton.begin();
    leftButton.onPressed(onLeftButtonPressed);
    rightButton.onPressed(onRightButtonPressed);
    undoButton.begin();
    resetButton.begin();

    leftWirelessButton.begin();
    rightWirelessButton.begin();
    leftWirelessButton.onPressed(onLeftButtonPressed);
    rightWirelessButton.onPressed(onRightButtonPressed);
    leftWirelessButton.onLongPressed(onUndoPressed, REMOTE_UNDO_HOLD_MS);
    rightWirelessButton.onLongPressed(onUndoPressed, REMOTE_UNDO_HOLD_MS);
}

// ESP-NOW messages arrive in the Wi-Fi task, while loop() runs on its own:
// the callback only records them under rxMux, loop() applies them to the game.
struct RxSlot {
    bool used = false;
    uint8_t mac[6] = {};

    bool buttonMsg = false;
    bool pressed = false;
    bool pressEdge = false;
    bool hasButtonBatt = false;
    uint8_t buttonBatt = 100;

    bool helloMsg = false;
    uint8_t helloBatt = 100;

    bool statusMsg = false;
    uint8_t statusBatt = 100;
    bool statusDocked = false;
    bool statusCharged = false;
    uint8_t statusBay = REMOTE_BAY_UNKNOWN;
};

portMUX_TYPE rxMux = portMUX_INITIALIZER_UNLOCKED;
const int RX_SLOTS = 3;   // one per sender since the last loop(): the 2 remotes, and a new one
RxSlot rxSlots[RX_SLOTS];

void OnDataRecv(const uint8_t *mac_addr, const uint8_t *incomingData, int len) {
    if (len < 2) return;

    uint8_t type = incomingData[0];
    portENTER_CRITICAL(&rxMux);
    int k = -1;
    for (int i = 0; i < RX_SLOTS && k < 0; i++)
        if (rxSlots[i].used && memcmp(rxSlots[i].mac, mac_addr, 6) == 0) k = i;
    for (int i = 0; i < RX_SLOTS && k < 0; i++)
        if (!rxSlots[i].used) k = i;
    if (k < 0) {
        portEXIT_CRITICAL(&rxMux);
        return;
    }
    RxSlot &slot = rxSlots[k];
    slot.used = true;
    memcpy(slot.mac, mac_addr, 6);
    if (type == MSG_TYPE_BUTTON_STATE && len >= 2) {
        bool isPressed = incomingData[1] != 0;
        slot.pressed = isPressed;
        if (isPressed) slot.pressEdge = true;
        if (len >= 3) {
            slot.hasButtonBatt = true;
            slot.buttonBatt = incomingData[2];
        }
        slot.buttonMsg = true;
    } else if (type == MSG_TYPE_HELLO && len >= 2) {
        slot.helloBatt = incomingData[1];
        slot.helloMsg = true;
    } else if (type == MSG_TYPE_STATUS && len >= 4) {
        slot.statusBatt = incomingData[1];
        slot.statusDocked = incomingData[2] != 0;
        slot.statusCharged = incomingData[3] != 0;
        slot.statusBay = len >= 5 ? incomingData[4] : REMOTE_BAY_UNKNOWN;
        slot.statusMsg = true;
    }
    portEXIT_CRITICAL(&rxMux);
}

void setupWireless() {
    setupEspNow();
    Serial.print("MAC: ");
    Serial.println(WiFi.macAddress());

    esp_err_t err = esp_now_register_recv_cb(OnDataRecv);
    if (err != ESP_OK) {
        Serial.println("Error registering callback");
    }
}

void redrawScreen(uint32_t now, uint32_t resetHeldMs, uint32_t undoHeldMs) {
    if (setEnd.set >= 0) {
        drawLedScreen(ledBuffer, game, setEnd.set, setEnd.winner, setEnd.phase & 1);
    } else {
        drawLedScreen(ledBuffer, game, game.currentSet, -1, false);
    }
    drawBatteryOverlay(ledBuffer, remoteBattery, now);
    if (resetHeldMs >= 250) {
        drawResetHoldBar(ledBuffer, resetHeldMs, RESET_HOLD_MS);
    }
    drawSoundHoldBar(ledBuffer, undoHeldMs, SOUND_HOLD_MS);
}

void loop() {
    uint32_t now = millis();

    leftButton.read();
    rightButton.read();
    undoButton.read();
    resetButton.read();

    // reset button:
    //   - short tap (< 800 ms): cycle brightness (indoor / shade / outdoor)
    //   - hold 2 s: start a new match (with progress bar on row 15)
    static unsigned long resetDownAt = 0;
    static bool resetDone = false;
    static bool resetConsumedAsWake = false;
    uint32_t resetHeldMs = 0;
    if (resetButton.isPressed()) {
        if (!resetDownAt) {
            resetDownAt = now | 1;
            resetDone = false;
            resetConsumedAsWake = handleWake(now);
        } else if (!resetConsumedAsWake) {
            resetHeldMs = now - resetDownAt;
            if (!resetDone && resetHeldMs >= RESET_HOLD_MS) {
                resetMatch(now);
                resetDone = true;
            } else if (!resetDone && resetHeldMs >= 250) {
                mustRefresh = true;
            }
        }
    } else if (resetDownAt) {
        uint32_t held = now - resetDownAt;
        if (!resetConsumedAsWake && !resetDone && held < RESET_SHORT_MAX_MS) {
            cycleBrightness(now);
        } else if (!resetDone && held >= 250) {
            mustRefresh = true;  // clear partial reset bar
        }
        resetDownAt = 0;
        resetDone = false;
        resetConsumedAsWake = false;
    }

    // undo button: tap = undo (on release), hold 2 s = sound mode (blue bar on row 15)
    static bool undoWasDown = false;
    bool undoDown = undoButton.isPressed();
    bool undoWake = undoDown && !undoWasDown && handleWake(now);
    undoWasDown = undoDown;
    TapHoldButton::Event undoEv = undoTapHold.update(undoDown, now, undoWake);
    uint32_t undoHeldMs = state == STATE_PLAYING ? undoTapHold.heldMs(now) : 0;
    if (state == STATE_PLAYING && undoEv == TapHoldButton::TAP) undoAction(now);
    if (state == STATE_PLAYING && undoEv == TapHoldButton::HOLD) cycleSoundMode(now);
    static uint32_t lastUndoBar = 0;
    if (undoHeldMs >= 400 && undoHeldMs / 125 != lastUndoBar) {
        lastUndoBar = undoHeldMs / 125;
        mustRefresh = true;
    } else if (undoHeldMs == 0 && lastUndoBar) {
        lastUndoBar = 0;
        mustRefresh = true;
    }

    // end of a set: blink the winner's points, then play side-swap or victory animation
    if (setEnd.set >= 0) {
        unsigned long t = now - setEnd.at;
        if (t >= setEnd.durationMs) {
            bool wasMatchEnd = setEnd.isMatchEnd;
            setEnd.set = -1;
            if (wasMatchEnd && game.isFinished()) {
                anim.start(AnimType::Victory, now, ANIM_VICTORY_MS, game.winner());
            } else if (!game.isFinished()) {
                anim.start(AnimType::SideSwap, now, ANIM_SIDE_SWAP_MS, game.player(SIDE_LEFT));
                buzzer.play(SoundEffect::SideSwap, now);
            }
            mustRefresh = true;
        } else if ((int)(t / BLINK_MS) != setEnd.phase) {
            setEnd.phase = t / BLINK_MS;
            mustRefresh = true;
        }
    }

    // Drain ESP-NOW messages recorded by OnDataRecv
    RxSlot pending[RX_SLOTS];
    portENTER_CRITICAL(&rxMux);
    for (int r = 0; r < RX_SLOTS; r++) {
        pending[r] = rxSlots[r];
        rxSlots[r] = RxSlot{};
    }
    portEXIT_CRITICAL(&rxMux);

    WirelessButton *wireless[2] = {&leftWirelessButton, &rightWirelessButton};

    // A remote docked in a bay: it takes that side (pairing a new remote, or swapping the two),
    // and gets a pair ack so that it knows this scoreboard
    for (int r = 0; r < RX_SLOTS; r++) {
        const RxSlot &slot = pending[r];
        if (!slot.used || !slot.statusMsg || !slot.statusDocked || slot.statusBay == REMOTE_BAY_UNKNOWN) continue;
        sendPairAck(slot.mac);
        RemotePairing::Result res = pairing.onDocked(slot.mac, slot.statusBay);
        if (res == RemotePairing::NoChange) continue;
        uint8_t saved[RemotePairing::SAVED_SIZE];
        pairing.save(saved);
        prefs.putBytes("remotes", saved, sizeof(saved));
        if (res == RemotePairing::Swapped) remoteBattery.swapSides();
        leftWirelessButton.cancelPress();
        rightWirelessButton.cancelPress();
        Side side = (Side)pairing.sideOf(slot.mac);
        powerManager.wake(now);
        anim.start(AnimType::RemoteSide, now, ANIM_REMOTE_SIDE_MS, side | (game.player(side) << 1));
        buzzer.play(SoundEffect::ServerSwap, now);
        mustRefresh = true;
    }

    for (int r = 0; r < RX_SLOTS; r++) {
        const RxSlot &slot = pending[r];
        if (!slot.used) continue;
        int s = pairing.sideOf(slot.mac);
        if (s < 0) continue;   // not paired: dock it once
        Side side = (Side)s;
        int i = s;

        if (slot.helloMsg) {
            remoteBattery.onHelloMsg(side, slot.helloBatt, now);
            powerManager.wake(now);  // taking a remote out of the bay wakes the display
            mustRefresh = true;
        }
        if (slot.statusMsg) {
            bool visualChanged = false;
            bool dockChanged = remoteBattery.onStatusMsg(side, slot.statusBatt, slot.statusDocked,
                                                         slot.statusCharged, now, &visualChanged);
            if (dockChanged) {
                powerManager.wake(now);  // plugging a remote in wakes to show its battery bar
            }
            if (visualChanged) mustRefresh = true;
        }
        if (slot.buttonMsg) {
            remoteBattery.onButtonMsg(side, slot.hasButtonBatt, slot.buttonBatt, now);
            // If completely asleep, consume the press immediately on press-down to wake cleanly
            bool wokeOnDown = false;
            if (slot.pressEdge && powerManager.isSleeping(now)) {
                handleWake(now);
                wokeOnDown = true;
            }
            // A press then a release between two loops must still count
            if (slot.pressEdge) {
                wireless[i]->updateWirelessState(true, now);
                if (wokeOnDown) wireless[i]->cancelPress();
            }
            wireless[i]->updateWirelessState(slot.pressed, now);
        }
    }
    leftWirelessButton.update(now);
    rightWirelessButton.update(now);

    if (remoteBattery.update(now)) {
        mustRefresh = true;
    }

    // both wired buttons, or both remotes, held 2 s: new match (with the reset bar on row 15)
    bool wiredAny = leftButton.isPressed() || rightButton.isPressed();
    bool wirelessAny = leftWirelessButton.isPressed() || rightWirelessButton.isPressed();
    bool bothDown = (leftButton.isPressed() && rightButton.isPressed()) ||
                    (leftWirelessButton.isPressed() && rightWirelessButton.isPressed());
    if (bothHold.update(bothDown, wiredAny || wirelessAny, now)) {
        resetMatch(now);
    }
    if (bothHold.active()) {
        leftWirelessButton.cancelPress();
        rightWirelessButton.cancelPress();
    }
    state = bothHold.active() ? STATE_BOTH_HELD : STATE_PLAYING;
    uint32_t bothHeldMs = bothHold.heldMs(now);
    static bool bothBar = false;
    if (bothHeldMs >= 250 || bothBar) mustRefresh = true;  // draw the bar, then clear it
    bothBar = bothHeldMs >= 250;

    buzzer.update(now);
    voice.update(now);

    // Progressive dimming & auto-sleep
    uint8_t br = powerManager.effectiveBrightness(now);
    scoreboard.setBrightness(br);

    static bool animWasActive = false;
    bool animActive = anim.active(now);
    if (animActive) {
        renderAnimation(ledBuffer, anim, now);
        animWasActive = true;
    } else {
        if (animWasActive) {
            anim.stop();
            animWasActive = false;
            mustRefresh = true;
        }
        bool batteryBlink = (br > 0) && remoteBattery.hasActiveBlink();
        if (mustRefresh || batteryBlink) {
            redrawScreen(now, bothHeldMs ? bothHeldMs : resetDone ? 0 : resetHeldMs, undoHeldMs);
            if (mustRefresh) {
                Serial.println("printBuffer");
                ledBuffer.printBuffer();
                mustRefresh = false;
            }
        }
    }

    scoreboard.draw(ledBuffer.nextBuffer);

    FastLED.delay(25);
}
