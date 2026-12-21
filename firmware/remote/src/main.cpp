// Wireless remote: one illuminated arcade button, ESP-NOW to the scoreboard.
//
// - Press: sends the button state (and the battery level), then shows whether the
//   scoreboard got it: one flash, or three quick flashes. Battery low: two slow blinks after.
// - Docked in the case (plug detection on GPIO 33): stays awake on the case's 5 V,
//   the LED breathes while charging and stays on once charged.
//   It tells the scoreboard which bay it is in (GPIO 26): the bay decides its side of the table,
//   and docking pairs it with the scoreboard (no MAC address to type, see remote_logic.h).
// - Taken out of the bay: LED on for 5 s, a hello message, then deep sleep.
// - Undocked and idle for 2 s: deep sleep. The button (GPIO 27) or docking (GPIO 33) wakes it.
//
// The LED logic lives in include/remote_logic.h and is tested on a computer: host_test/run.sh.
// Written for the Arduino-ESP32 core 2.x (PlatformIO's espressif32 platform).
#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_now.h>

#include "driver/rtc_io.h"
#include "remote_logic.h"

using namespace remote;

// GPIO 27: an RTC pin (wakes from deep sleep) that is not a strapping pin. GPIO 12, used
// before, sets the flash voltage at reset: held high by the pull-up, the board may not boot.
#define PIN_BUTTON 27
#define PIN_LED 25      // NPN base through 1 k; 100 k to GND keeps the LED off in deep sleep
#define PIN_DOCK 33     // connector 5 V -> 680 k -> pin -> 1 M -> GND
#define PIN_BATT 35     // battery + -> 1 M -> pin -> 1 M -> GND (ADC1: readable with the radio on)
#define PIN_BAY 26      // connector's face-side outer pin -> 1 k -> pin (pull-up): GND in the left bay
#define LED_CH 0
// #define DEBUG

// The scoreboard's MAC address, learnt from its pair ack the first time the remote is docked
// (kept in flash). Until then, and always while docked, messages go out as broadcasts.
const uint8_t broadcastMac[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
uint8_t scoreboardMac[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
bool paired = false;
Preferences prefs;
// pair ack seen by the receive callback (Wi-Fi task), applied in loop()
volatile bool ackSeen = false;
uint8_t ackMac[6];

// state shared with the send callback (Wi-Fi task): match each press by sequence number
// so an earlier sendHello() or a quick release packet cannot overwrite the press result
uint32_t queuedSeq = 0;
volatile uint32_t sentSeq = 0;
volatile uint32_t pressSeq = 0;
volatile bool pressDone = false;
volatile bool pressOk = false;
volatile uint32_t releaseSeq = 0;
volatile bool releaseDone = false;
volatile bool releaseOk = false;
bool awaitingRelease = false; // a release was sent: sent again until delivered
uint32_t releaseFirst = 0, releaseLast = 0;
bool awaitingPress = false;   // a press was sent, its result decides the flash

const uint32_t DEBOUNCE_MS = 30;
uint8_t battPct = 100;
uint32_t battMv = 4200;
bool docked = false, pressed = false, lastRawPressed = false;
uint32_t lastActivity = 0, undockedAt = 0, blinkAt = 0, lastSend = 0, lastBattRead = 0, lastBtnChange = 0;
uint32_t lastStatusSend = 0;
bool hasSentStatus = false, lastSentCharged = false;
uint8_t lastSentBattPct = 255;
uint8_t lastSentBay = BAY_UNKNOWN;
bool undockShown = false;
Blink blink = Blink::None;

void onSent(const uint8_t *mac, esp_now_send_status_t status) {
    (void)mac;
    uint32_t seq = sentSeq + 1;
    sentSeq = seq;
    if (seq == pressSeq) {
        pressOk = status == ESP_NOW_SEND_SUCCESS;
        pressDone = true;
    } else if (seq == releaseSeq) {
        releaseOk = status == ESP_NOW_SEND_SUCCESS;
        releaseDone = true;
    }
}

void addPeer(const uint8_t *mac) {
    if (esp_now_is_peer_exist(mac)) return;
    esp_now_peer_info_t p = {};
    memcpy(p.peer_addr, mac, 6);
    p.channel = 0;
    p.encrypt = false;
    esp_now_add_peer(&p);
}

void onRecv(const uint8_t *mac, const uint8_t *data, int len) {
    if (!isPairAck(data, len) || ackSeen) return;
    memcpy(ackMac, mac, 6);
    ackSeen = true;
}

void setupEspNow() {
    WiFi.mode(WIFI_STA);
    WiFi.disconnect();
    if (esp_now_init() != ESP_OK) return;
    addPeer(broadcastMac);
    if (paired) addPeer(scoreboardMac);
    esp_now_register_send_cb(onSent);
    esp_now_register_recv_cb(onRecv);
}

// a pair ack arrived: remember that scoreboard (only written when it changes)
void applyPairAck() {
    if (!ackSeen) return;
    if (!paired || memcmp(ackMac, scoreboardMac, 6) != 0) {
        memcpy(scoreboardMac, ackMac, 6);
        paired = true;
        addPeer(scoreboardMac);
        prefs.putBytes("sb", scoreboardMac, 6);
    }
    ackSeen = false;
}

// presses and hellos: to the scoreboard once known (its ack gives the press flash), else broadcast
const uint8_t *dest() { return paired ? scoreboardMac : broadcastMac; }

uint32_t readMv(int pin, int n = 8) {
    uint32_t s = 0;
    for (int i = 0; i < n; i++) s += analogReadMilliVolts(pin);
    return s / n;
}

void readBattery() {
    battMv = readMv(PIN_BATT) * 2;   // 1 M / 1 M divider
    battPct = batteryPercent(battMv);
    lastBattRead = millis();
}

// newPress: the first message of a press; the flash shows whether it was delivered
void sendButton(bool isPressed, bool newPress) {
    ButtonMsg m{MSG_BUTTON_STATE, (uint8_t)isPressed, battPct};
    uint32_t nextSeq = queuedSeq + 1;
    if (newPress) {
        pressDone = false;
        pressSeq = nextSeq;
        awaitingPress = true;
    }
    if (isPressed) {
        awaitingRelease = false;
        releaseSeq = 0;
    } else {
        releaseDone = false;
        releaseSeq = nextSeq;
        releaseLast = millis();
        if (!awaitingRelease) releaseFirst = releaseLast;
        awaitingRelease = true;
    }
    if (esp_now_send(dest(), (uint8_t *)&m, sizeof(m)) == ESP_OK) {
        queuedSeq = nextSeq;
    } else if (newPress) {
        pressSeq = 0;
        pressOk = false;   // not even queued: no callback will come
        pressDone = true;
    } else if (!isPressed) {
        releaseSeq = 0;
        releaseOk = false;
        releaseDone = true;
    }
    lastSend = millis();
}

void sendHello() {
    HelloMsg m{MSG_HELLO, battPct};
    if (esp_now_send(dest(), (uint8_t *)&m, sizeof(m)) == ESP_OK) {
        queuedSeq++;
    }
    lastSend = millis();
}

uint8_t readBay(bool isDockedNow) {
    int low = 0;
    const int n = 8;
    for (int i = 0; i < n; i++) {
        if (digitalRead(PIN_BAY) == LOW) low++;
        delayMicroseconds(500);
    }
    return bayFromSamples(isDockedNow, low, n);
}

void sendStatus(bool isDockedNow, bool isChargedNow, uint8_t bay) {
    StatusMsg m{MSG_STATUS, battPct, (uint8_t)isDockedNow, (uint8_t)isChargedNow, bay};
    // broadcast: whichever scoreboard it is docked in hears it, and pairs with it
    if (esp_now_send(broadcastMac, (uint8_t *)&m, sizeof(m)) == ESP_OK) {
        queuedSeq++;
    }
    uint32_t now = millis();
    lastSend = now;
    lastStatusSend = now;
    hasSentStatus = true;
    lastSentCharged = isChargedNow;
    lastSentBattPct = battPct;
    lastSentBay = bay;
}

void setLed(uint8_t level) { ledcWrite(LED_CH, level); }

void goToSleep() {
#ifdef DEBUG
    Serial.println("sleep");
    Serial.flush();
#endif
    setLed(0);
    // the digital pull-up is off in deep sleep: keep the RTC one on so the pin does not float
    rtc_gpio_pullup_en(GPIO_NUM_27);
    rtc_gpio_pulldown_dis(GPIO_NUM_27);
    esp_sleep_enable_ext0_wakeup(GPIO_NUM_27, LOW);
    // docking wakes it too (the 1 M to GND holds the pin low when undocked)
    esp_sleep_enable_ext1_wakeup(1ULL << PIN_DOCK, ESP_EXT1_WAKEUP_ANY_HIGH);
    esp_deep_sleep_start();
}

void setup() {
#ifdef DEBUG
    Serial.begin(115200);
#endif
    // Release GPIO 27 from the RTC IO mux after ext0 deep-sleep wake-up before digitalRead()
    rtc_gpio_deinit(GPIO_NUM_27);
    pinMode(PIN_BUTTON, INPUT_PULLUP);
    pinMode(PIN_BAY, INPUT_PULLUP);
    analogSetPinAttenuation(PIN_DOCK, ADC_11db);
    analogSetPinAttenuation(PIN_BATT, ADC_11db);
    ledcSetup(LED_CH, 5000, 8);
    ledcAttachPin(PIN_LED, LED_CH);
    setLed(0);

    prefs.begin("ttrm", false);
    paired = prefs.getBytes("sb", scoreboardMac, 6) == 6;
    if (!paired) memcpy(scoreboardMac, broadcastMac, 6);
    readBattery();   // before the radio starts: no voltage dip
    docked = isDocked(readMv(PIN_DOCK));
    setupEspNow();
#ifdef DEBUG
    Serial.print("MAC ");
    Serial.println(WiFi.macAddress());
#endif
    lastActivity = millis();
    lastRawPressed = digitalRead(PIN_BUTTON) == LOW;
    lastBtnChange = lastActivity;

    // Waking up takes a few hundred ms: a short tap is often over before loop() reads the
    // pin. The wake-up by the button is itself the press; loop() then sends the real state.
    if (esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_EXT0) {
        sendButton(true, true);
        pressed = true;
    } else if (docked) {
        sendStatus(true, battMv >= BATT_DONE_MV, readBay(true));
    }
}

void loop() {
    uint32_t now = millis();
    applyPairAck();

    // docking
    bool prevDocked = docked;
    bool d = isDocked(readMv(PIN_DOCK, 4));
    if (docked && !d) {          // taken out of the bay
        undockedAt = now;
        undockShown = true;
        hasSentStatus = false;
        lastSentBay = BAY_UNKNOWN;
        sendHello();
        lastActivity = now;
    }
    if (d && !docked) undockShown = false;
    docked = d;
    if (undockShown && now - undockedAt >= UNDOCK_ON_MS) undockShown = false;

    // battery, every 10 s, between sends
    if (now - lastBattRead > 10000 && now - lastSend > 50) readBattery();

    // report docked battery level on dock, on change, and every DOCK_STATUS_INTERVAL_MS
    // and as soon as the bay is read differently (the contacts settle while it slides in)
    bool charged = docked && battMv >= BATT_DONE_MV;
    uint8_t bay = docked ? readBay(true) : BAY_UNKNOWN;
    if (shouldSendDockedStatus(now, docked, prevDocked, charged, lastSentCharged, battPct,
                               lastSentBattPct, lastStatusSend, hasSentStatus) ||
        (docked && bay != BAY_UNKNOWN && bay != lastSentBay)) {
        sendStatus(docked, charged, bay);
    }

    // button (debounced): send on each change, and every 250 ms while held
    bool rawP = digitalRead(PIN_BUTTON) == LOW;
    if (rawP != lastRawPressed) {
        lastRawPressed = rawP;
        lastBtnChange = now;
    }
    bool p = (now - lastBtnChange >= DEBOUNCE_MS) ? rawP : pressed;
    if (p != pressed || (p && now - lastSend >= 250)) {
        sendButton(p, p && !pressed);
        lastActivity = now;
    }
    pressed = p;

    // a lost release would lose the point: send it again
    if (awaitingRelease) {
        // millis(), not now: the release may have been sent since now was read
        ReleaseStep step = releaseStep(millis(), releaseFirst, releaseLast, releaseDone, releaseOk);
        if (step == ReleaseStep::Done) awaitingRelease = false;
        if (step == ReleaseStep::Resend) sendButton(false, false);
    }

    // result of the press -> flash pattern
    if (awaitingPress && pressDone) {
        awaitingPress = false;
        blink = pressOk ? Blink::Delivered : Blink::NotDelivered;
        blinkAt = now;
    }
    bool low = battPct < BATT_LOW_PCT && !docked;
    bool blinkRunning = blink != Blink::None && now - blinkAt < blinkLength(blink, low);
    if (!blinkRunning) blink = Blink::None;

    LedInput in{now, docked, charged, undockShown, blink, blinkAt, low};
    setLed(ledLevel(in));

    if (maySleep(now, docked, pressed, lastActivity, undockShown, blinkRunning,
                 awaitingPress && now - lastSend < 500))
        goToSleep();
    delay(10);
}
