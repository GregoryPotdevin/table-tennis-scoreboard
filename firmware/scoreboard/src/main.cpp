
#include <ArduinoBLE.h>
// #include <EasyButton.h>
#include <WiFi.h>
#include <esp_coexist.h>
#include <esp_now.h>
#include <FastLED.h>

#include <IRremote.hpp>

#include "EasyButton.h"
#include "WirelessButton.h"
#include "color.h"
#include "font.h"
#include "frame_buffer.h"
#include "idotmatrix.h"
#include "ir.h"
#include "led_screen.h"
#include "position.h"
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

FrameBuffer<16> ledBuffer;
FrameBuffer<32> frameBuffer;
EasyButton leftButton(5, 35, true);
EasyButton rightButton(6, 35, true);
// optional small buttons (GPIO to GND); nothing happens if they are not fitted
#define PIN_UNDO 7
#define PIN_RESET 10
#define RESET_HOLD_MS 2000  // hold reset this long to start a new match
EasyButton undoButton(PIN_UNDO, 35, true);
EasyButton resetButton(PIN_RESET, 35, true);

// After a set: its final score stays up, the winner's points blinking
#define SET_END_MS 3000
#define BLINK_MS 250
struct {
    int set = -1;  // -1: showing the current set
    int winner = -1;
    unsigned long at = 0;
    int phase = 0;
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

void setup() {
    Serial.begin(115200);
    Serial.println("Startup");

    state = STATE_PLAYING;
    game.reset();
    frameBuffer.init();
    ledBuffer.init();
    scoreboard.setup();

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


    Serial.println("Ready !");
}

void sendButtonState(bool isPressed);

void scorePoint(Side side) {
    int set = game.currentSet;
    bool wasOver = game.isFinished();
    int scorer = game.player(side);
    game.addSidePoint(side);
    if (!wasOver && (game.currentSet != set || game.isFinished())) {
        // that point won the set (or the match): show its score for a moment
        setEnd.set = set;
        setEnd.winner = scorer;
        setEnd.at = millis();
        setEnd.phase = 0;
    } else {
        setEnd.set = -1;  // a point in the new set ends that display
    }
    mustRefresh = true;
}

void onLeftButtonPressed() {
    if (state != STATE_PLAYING) return;

    unsigned long now = millis();
    // sendButtonState(true);
    if (now - debounce.leftButtonTime > 2000) {
        scorePoint(SIDE_LEFT);
        debounce.leftButtonTime = now;
    }
}

void onRightButtonPressed() {
    if (state != STATE_PLAYING) return;

    unsigned long now = millis();
    if (now - debounce.rightButtonTime > 2000) {
        scorePoint(SIDE_RIGHT);
        debounce.rightButtonTime = now;
    }
}

void onUndoPressed() {
    if (state != STATE_PLAYING) return;
    if (game.undo()) {
        setEnd.set = -1;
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
// the callback only records them here, loop() applies them to the game.
volatile bool wirelessMsg[2] = {false, false};      // a message is waiting
volatile bool wirelessPressed[2] = {false, false};  // last state received
volatile bool wirelessPressEdge[2] = {false, false};  // a press, even short

#define MSG_TYPE_BUTTON_STATE 0  // type sent by firmware/remote

void OnDataRecv(const uint8_t *mac_addr, const uint8_t *incomingData, int len) {
    if (len < 2 || incomingData[0] != MSG_TYPE_BUTTON_STATE) return;
    char macStr[18];
    Serial.print("Packet received from: ");
    snprintf(macStr, sizeof(macStr), "%02x:%02x:%02x:%02x:%02x:%02x",
             mac_addr[0], mac_addr[1], mac_addr[2], mac_addr[3], mac_addr[4],
             mac_addr[5]);
    Serial.println(macStr);

    struct {
        uint8_t type;
        bool isPressed;
    } data;
    memcpy(&data, incomingData, sizeof(data));

    int side = -1;
    if (memcmp(mac_addr, button1Mac, sizeof(button1Mac)) == 0) {
        Serial.print("Button 1");
        side = SIDE_LEFT;
    } else if (memcmp(mac_addr, button2Mac, sizeof(button2Mac)) == 0) {
        Serial.print("Button 2");
        side = SIDE_RIGHT;
    }
    if (side >= 0) {
        wirelessPressed[side] = data.isPressed;
        if (data.isPressed) wirelessPressEdge[side] = true;
        wirelessMsg[side] = true;
    }
    //   memcpy(&myData, incomingData, sizeof(myData));
    // Serial.printf("Board ID %u: %u bytes\n", myData.id, len);
    // Update the structures with the new incoming data

    Serial.print(" => ");
    Serial.println(data.isPressed ? "Pressed" : "Released");
}

void setupEspNow();

void setupWireless() {
    setupEspNow();

    esp_err_t err = esp_now_register_recv_cb(OnDataRecv);
    if (err != ESP_OK) {
        Serial.println("Error registering callback");
    }
}

void commitScreen(IDotMatrix &screen, FrameBuffer<32> &frameBuffer);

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

void redrawScreen() {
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
    // Serial.println("tick");
    // Serial.println("tick");
    tick++;

    // if ((tick % 100) == 0) {
    //     Serial.print("PIN 5 ");
    //     Serial.println(digitalRead(5));
    //     Serial.print("PIN 6 ");
    //     Serial.println(digitalRead(6));
    //     Serial.print("BLE ");
    //     Serial.println(bleDevice.connected());
    // }

#ifndef DISABLE_BLE
    if ((tick % 10) == 0) {
        auto now = millis();
        setupDevice();
        Serial.print("setupDevice took ");
        Serial.println(millis() - now);
    }
#endif

    leftButton.read();
    rightButton.read();
    undoButton.read();
    resetButton.read();

    // reset button: held RESET_HOLD_MS starts a new match (once per press)
    static unsigned long resetDownAt = 0;
    static bool resetDone = false;
    if (resetButton.isPressed()) {
        if (!resetDownAt) {
            resetDownAt = millis() | 1;
        } else if (!resetDone && millis() - resetDownAt > RESET_HOLD_MS) {
            game.reset();
            setEnd.set = -1;
            mustRefresh = true;
            resetDone = true;
        }
    } else {
        resetDownAt = 0;
        resetDone = false;
    }

    // end of a set: blink the winner's points, then show the new set
    if (setEnd.set >= 0) {
        unsigned long t = millis() - setEnd.at;
        if (t > SET_END_MS) {
            setEnd.set = -1;
            mustRefresh = true;
        } else if ((int)(t / BLINK_MS) != setEnd.phase) {
            setEnd.phase = t / BLINK_MS;
            mustRefresh = true;
        }
    }

    // Apply the ESP-NOW messages recorded by OnDataRecv
    WirelessButton *wireless[2] = {&leftWirelessButton, &rightWirelessButton};
    for (int side = 0; side < 2; side++) {
        if (!wirelessMsg[side]) continue;
        wirelessMsg[side] = false;
        // a press then a release between two loops must still count
        if (wirelessPressEdge[side]) {
            wirelessPressEdge[side] = false;
            wireless[side]->updateWirelessState(true);
        }
        wireless[side]->updateWirelessState(wirelessPressed[side]);
    }
    leftWirelessButton.update();
    rightWirelessButton.update();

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
                state = STATE_RESETING;
            }
            break;
        case STATE_RESETING:
            if (!leftButton.isPressed() && !rightButton.isPressed() &&
                !leftWirelessButton.isPressed() &&
                !rightWirelessButton.isPressed()) {
                state = STATE_PLAYING;
                game.reset();
                setEnd.set = -1;
                mustRefresh = true;
            }
            break;
    }

    if (mustRefresh) {
        // if (leftButton.isPressed()) {
        // game.addPoint(random(0, 2));
        redrawScreen();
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

    scoreboard.draw(ledBuffer.nextBuffer);

    FastLED.delay(50);
}
