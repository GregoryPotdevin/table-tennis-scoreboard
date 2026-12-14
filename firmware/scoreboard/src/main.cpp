#include <ArduinoBLE.h>
// #include <EasyButton.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_coexist.h>
#include <esp_now.h>

#include <IRremote.hpp>

#include "EasyButton.h"
#include "WirelessButton.h"
#include "animations.h"
#include "buzzer.h"
#include "color.h"
#include "font.h"
#include "frame_buffer.h"
#include "idotmatrix.h"
#include "ir.h"
#include "js_engine.h"
#include "led_screen.h"
#include "ota_mode.h"
#include "position.h"
#include "power_manager.h"
#include "remote_battery.h"
#include "scoreboard.h"
#include "tt_game.h"

#define DISABLE_BLE

enum State { STATE_PLAYING, STATE_RESETING };

State state = STATE_PLAYING;

// const char *WRITE_CMD_UUID = "0000fa02-0000-1000-8000-00805f9b34fb";
const char *WRITE_CMD_UUID = "fa02";

BLEDevice bleDevice;
BLECharacteristic screenCharacteristic;

IDotMatrix screen(&screenCharacteristic, 32, 32);

TTGame game;
PowerManager powerManager;
RemoteBatteryTracker remoteBattery;
AnimationState anim;
JsAnimEngine jsEngine;
Buzzer buzzer;
Preferences prefs;

FrameBuffer<16> ledBuffer;
FrameBuffer<32> frameBuffer;

#define PIN_LEFT_BTN 5
#define PIN_RIGHT_BTN 6
// optional small buttons (GPIO to GND); nothing happens if they are not fitted
#define PIN_UNDO 7
#define PIN_RESET 10
#define RESET_HOLD_MS 2000        // hold reset this long to start a new match
#define RESET_SHORT_MAX_MS 800    // short tap on reset cycles brightness
#define REMOTE_UNDO_HOLD_MS 1200  // hold a remote button this long to undo

EasyButton leftButton(PIN_LEFT_BTN, 35, true);
EasyButton rightButton(PIN_RIGHT_BTN, 35, true);
EasyButton undoButton(PIN_UNDO, 35, true);
EasyButton resetButton(PIN_RESET, 35, true);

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

#define IR_RECEIVE_PIN 4

struct {
    unsigned long leftButtonTime = 0;
    unsigned long rightButtonTime = 0;
} debounce;

int test = 0;
bool mustRefresh = false;
int tick = 0;

void setupBLE();
void setupButtons();
void setupWireless();
void sendButtonState(bool isPressed);
void setupEspNow();
void commitScreen(IDotMatrix &screen, FrameBuffer<32> &frameBuffer);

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
    frameBuffer.init();
    ledBuffer.init();
    scoreboard.setup();
    buzzer.begin(PIN_BUZZER);

    if (initJsStorage()) {
        if (!loadJsFromFlash(jsEngine)) {
            Serial.print("JS load error (falling back to C++): ");
            Serial.println(jsEngine.error());
        }
    }

    // Hold reset (or both wired buttons) at boot to enter Wi-Fi Web OTA & JS Editor mode
    if (shouldEnterOtaMode(PIN_RESET, PIN_LEFT_BTN, PIN_RIGHT_BTN)) {
        runOtaMode(scoreboard, ledBuffer, buzzer, jsEngine);
    }

    prefs.begin("ttsb", false);
    uint8_t savedBrightness = prefs.getUChar("bright", 0);
    uint32_t now = millis();
    powerManager.begin(savedBrightness, now);
    scoreboard.setBrightness(powerManager.targetBrightness());

    mustRefresh = true;

#ifndef DISABLE_BLE
    setupBLE();
#endif
    setupWireless();
    setupButtons();

    // After sending
    esp_coex_status_bit_clear(ESP_COEX_ST_TYPE_BLE,
                              ESP_COEX_BLE_ST_MESH_CONFIG);
    // IrReceiver.begin(IR_RECEIVE_PIN, false);
    // printActiveIRProtocols(&Serial);
    // Serial.println("");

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
    // sendButtonState(true);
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

void onUndoPressed() {
    if (state != STATE_PLAYING) return;

    uint32_t now = millis();
    if (handleWake(now)) return;
    anim.stop();

    if (game.undo()) {
        setEnd.set = -1;
        debounce.leftButtonTime = 0;
        debounce.rightButtonTime = 0;
        buzzer.play(SoundEffect::Undo, now);
        mustRefresh = true;
    } else if (game.swapFirstService()) {
        // At 0-0 in set 1: swap starting server
        buzzer.play(SoundEffect::ServerSwap, now);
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
    undoButton.onPressed(onUndoPressed);

    leftWirelessButton.begin();
    rightWirelessButton.begin();
    leftWirelessButton.onPressed(onLeftButtonPressed);
    rightWirelessButton.onPressed(onRightButtonPressed);
    leftWirelessButton.onLongPressed(onUndoPressed, REMOTE_UNDO_HOLD_MS);
    rightWirelessButton.onLongPressed(onUndoPressed, REMOTE_UNDO_HOLD_MS);
}

void setupBLE() {
    // esp_coex_status_bit_set(ESP_COEX_STATUS_BIT_BLE_SCAN_ENABLE);
    // esp_coex_status_bit_set(ESP_COEX_STATUS_BIT_WIFI_SCAN_ENABLE);
    Serial.println("Setting up BLE");
    BLE.begin();

    Serial.println("Scanning for IDM-87AA8E");
    BLE.scanForName("IDM-87AA8E");
    // BLE.scanForAddress("b2:75:e1:87:aa:8e");

    Serial.println("Waiting for device");
    bleDevice = BLE.available();

    if (bleDevice) {
        // ...
        Serial.println("Found something");
        Serial.println(bleDevice.deviceName());
    }

    Serial.println("Bluetooth® Low Energy Central - Finished");
}

void setupDevice() {
    if (!bleDevice) {
        bleDevice = BLE.available();
        // if (tick % 100 == 0) {
        //     // BLE.scanForName("IDM-87AA8E");
        //     BLE.scan();
        //     Serial.print("Checking BLE ");
        //     Serial.println(bleDevice ? "Found" : "Not found");
        // }
        if (bleDevice) {
            // ...
            Serial.println("Found something");
            Serial.println(bleDevice.localName().c_str());

            bool connected = bleDevice.connect();
            Serial.println(connected ? "Connected" : "Not connected");

            if (bleDevice.discoverAttributes()) {
                Serial.println("Attributes discovered");
            } else {
                Serial.println("Attribute discovery failed!");
                bleDevice.disconnect();
                return;
            }

            int characteristicCount = bleDevice.characteristicCount();
            Serial.println(characteristicCount);
            int i = 0;
            for (i = 0; i < characteristicCount; i++) {
                BLECharacteristic charac = bleDevice.characteristic(i);
                Serial.println(charac.uuid());
            }

            screenCharacteristic = bleDevice.characteristic(WRITE_CMD_UUID);
            if (screenCharacteristic) {
                Serial.println("Found characteristic");
            }

            mustRefresh = true;
            screen.drawBackground(Color(0, 0, 0));
            frameBuffer.init();
            ledBuffer.init();
        }
    }
}

uint8_t button1Mac[] = {0xf8, 0xb3, 0xb7, 0x7c, 0x20, 0xb0};
uint8_t button2Mac[] = {0xf8, 0xb3, 0xb7, 0x7c, 0x36, 0x00};

// ESP-NOW messages arrive in the Wi-Fi task, while loop() runs on its own:
// the callback only records them under rxMux, loop() applies them to the game.
struct RxSlot {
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
};

portMUX_TYPE rxMux = portMUX_INITIALIZER_UNLOCKED;
RxSlot rxSlots[2];

void OnDataRecv(const uint8_t *mac_addr, const uint8_t *incomingData, int len) {
    if (len < 2) return;

    int side = -1;
    if (memcmp(mac_addr, button1Mac, sizeof(button1Mac)) == 0) {
        side = SIDE_LEFT;
    } else if (memcmp(mac_addr, button2Mac, sizeof(button2Mac)) == 0) {
        side = SIDE_RIGHT;
    }
    if (side < 0) return;

    uint8_t type = incomingData[0];
    portENTER_CRITICAL(&rxMux);
    RxSlot &slot = rxSlots[side];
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

void drawDigit5x7(Position position, Color color, int digit) {
    digit %= 10;
    frameBuffer.drawFontBuffer(position, color, numbers5x7[digit], 5, 7);
}

void drawDigit3x5(Position position, Color color, int digit) {
    digit %= 10;
    frameBuffer.drawFontBuffer(position, color, numbers3x5[digit], 3, 5);
}

void drawDigit3x5Double(Position position, Color color, int digit) {
    digit %= 10;
    frameBuffer.drawFontBufferDouble(position, color, numbers3x5[digit], 3, 5);
}

void drawSets(int player1, int player2) {
    drawDigit3x5(Position(2, 1), Color(255, 255, 255), player1);
    drawDigit3x5(Position(27, 1), Color(255, 255, 255), player2);
}

void drawPoints(Position position, Color color, int score) {
    drawDigit3x5Double(position, color, (score / 10) % 10);
    drawDigit3x5Double(Position(position.x + 7, position.y), color, score % 10);
}

Color playerColors[2] = {Color(255, 16, 16), Color(16, 16, 255)};

void redrawScreen(uint32_t now, uint32_t resetHeldMs) {
    TTPlayerCurrentInfo leftState = game.playerState(SIDE_LEFT);
    TTPlayerCurrentInfo rightState = game.playerState(SIDE_RIGHT);

    Side serviceSide = game.currentServiceSide();

// #ifdef DISABLE_BLE
// Render LED screen
    if (setEnd.set >= 0) {
        drawLedScreen(ledBuffer, game, setEnd.set, setEnd.winner, setEnd.phase & 1);
    } else {
        drawLedScreen(ledBuffer, game, game.currentSet, -1, false);
    }
    drawBatteryOverlay(ledBuffer, remoteBattery, now);
    if (resetHeldMs >= 250) {
        drawResetHoldBar(ledBuffer, resetHeldMs, RESET_HOLD_MS);
    }

// #else
// Render BLE screen
    frameBuffer.clear();

    drawSets(leftState.sets, rightState.sets);
    drawPoints(Position(1, 16), playerColors[game.player(SIDE_LEFT)],
               leftState.points);
    drawPoints(Position(18, 16), playerColors[game.player(SIDE_RIGHT)],
               rightState.points);

    // Show service indicator
    frameBuffer.drawDoublePixel(
        serviceSide == SIDE_LEFT ? Position(1, 29) : Position(29, 29),
        Color(255, 255, 255));
// #endif
}

void receive_ir_data() {
    if (IrReceiver.decode()) {
        Serial.print(F("Decoded protocol: "));
        Serial.print(getProtocolString(IrReceiver.decodedIRData.protocol));
        Serial.print(F(", decoded raw data: "));
#if (__INT_WIDTH__ < 32)
        Serial.print(IrReceiver.decodedIRData.decodedRawData, HEX);
#else
        PrintULL::print(&Serial, IrReceiver.decodedIRData.decodedRawData, HEX);
#endif
        Serial.print(F(", decoded address: "));
        Serial.print(IrReceiver.decodedIRData.address, HEX);
        Serial.print(F(", decoded command: "));
        Serial.println(IrReceiver.decodedIRData.command, HEX);
        char letter = getIrRemoteLetter(IrReceiver.decodedIRData.command);
        if (letter) {
            Serial.print("IR letter: ");
            Serial.println(letter);
        }
        IrReceiver.resume();
    }
}

void loop() {
    tick++;
    uint32_t now = millis();

#ifndef DISABLE_BLE
    if ((tick % 10) == 0) {
        auto bleStart = millis();
        setupDevice();
        Serial.print("setupDevice took ");
        Serial.println(millis() - bleStart);
    }
#endif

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
    RxSlot pending[2];
    portENTER_CRITICAL(&rxMux);
    for (int side = 0; side < 2; side++) {
        pending[side] = rxSlots[side];
        rxSlots[side] = RxSlot{};
    }
    portEXIT_CRITICAL(&rxMux);

    WirelessButton *wireless[2] = {&leftWirelessButton, &rightWirelessButton};
    for (int i = 0; i < 2; i++) {
        Side side = (Side)i;
        const RxSlot &slot = pending[i];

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

#ifdef ENABLE_IR
    // IR_RECEIVE_PIN is GPIO 4, the same pin as the LED data line
    // (PIN_LED in scoreboard.cpp): move one of them before enabling this.
    receive_ir_data();
#endif

    switch (state) {
        case STATE_PLAYING:
            if ((leftButton.isPressed() && rightButton.isPressed()) ||
                (leftWirelessButton.isPressed() &&
                 rightWirelessButton.isPressed())) {
                leftWirelessButton.cancelPress();
                rightWirelessButton.cancelPress();
                state = STATE_RESETING;
            }
            break;
        case STATE_RESETING:
            if (!leftButton.isPressed() && !rightButton.isPressed() &&
                !leftWirelessButton.isPressed() &&
                !rightWirelessButton.isPressed()) {
                state = STATE_PLAYING;
                resetMatch(now);
            }
            break;
    }

    buzzer.update(now);

    // Progressive dimming & auto-sleep
    uint8_t br = powerManager.effectiveBrightness(now);
    scoreboard.setBrightness(br);

    static bool animWasActive = false;
    bool animActive = anim.active(now);
    if (animActive) {
        uint32_t el = anim.elapsed(now);
        bool handledByJs = false;
        if (anim.type == AnimType::Startup) {
            handledByJs = jsEngine.renderStartup(ledBuffer, el);
        } else if (anim.type == AnimType::SideSwap) {
            handledByJs = jsEngine.renderSideSwap(ledBuffer, el, anim.param);
        } else if (anim.type == AnimType::Victory) {
            handledByJs = jsEngine.renderVictory(ledBuffer, el, anim.param);
        }
        if (!handledByJs) {
            renderAnimation(ledBuffer, anim, now);
        }
        animWasActive = true;
    } else {
        if (animWasActive) {
            anim.stop();
            animWasActive = false;
            mustRefresh = true;
        }
        bool batteryBlink = (br > 0) && remoteBattery.hasActiveBlink();
        if (mustRefresh || batteryBlink) {
            redrawScreen(now, resetDone ? 0 : resetHeldMs);
            if (mustRefresh) {
#ifndef DISABLE_BLE
                if (bleDevice.connected() && screenCharacteristic) {
                    // Before sending BLE command
                    esp_coex_status_bit_set(ESP_COEX_ST_TYPE_BLE,
                                            ESP_COEX_BLE_ST_MESH_CONFIG);

                    commitScreen(screen, frameBuffer);
                    // After sending
                    esp_coex_status_bit_clear(ESP_COEX_ST_TYPE_BLE,
                                              ESP_COEX_BLE_ST_MESH_CONFIG);
                } else
#endif
                {
                    Serial.println("printBuffer");
                    // frameBuffer.printBuffer();
                    ledBuffer.printBuffer();
                }
                mustRefresh = false;
            }
        }
    }

    scoreboard.draw(ledBuffer.nextBuffer);

    FastLED.delay(25);
}
