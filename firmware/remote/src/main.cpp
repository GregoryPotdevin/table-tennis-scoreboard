#include "driver/rtc_io.h"
#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>

#define LED_INDICATOR 22
// GPIO 27: an RTC pin (wakes from deep sleep) that is not a strapping pin. GPIO 12, used
// before, sets the flash voltage at reset: held high by the pull-up, the board may not boot.
#define PIN_BUTTON 27
// #define DEBUG

uint32_t lastButtonState = 0;

enum MessageType { MSG_TYPE_BUTTON_STATE = 0 };

struct ButtonState {
    uint8_t type;
    bool isPressed;
};

// REPLACE WITH YOUR RECEIVER MAC Address
// ESP32 game controller : A0:85:E3:4D:D6:DC
// ESP32 Device 1 : F8:B3:B7:7C:20:B0
// ESP32 Device 2 : F8:B3:B7:7C:36:00
// ESP32 Device 3 : F8:B3:B7:7C:32:68
// ESP32 Device 4 : F8:B3:B7:7B:FE:74
// uint8_t broadcastAddress[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
// uint8_t broadcastAddress[] = {0xF8, 0xB3, 0xB7, 0x7C, 0x36, 0x00};
// uint8_t broadcastAddress[] = {0xF8, 0xB3, 0xB7, 0x7C, 0x32, 0x68};
// uint8_t broadcastAddress[] = {0xF8, 0xB3, 0xB7, 0x7B, 0xFE, 0x74};
uint8_t broadcastAddress[] = {0xA0, 0x85, 0xE3, 0x4D, 0xD6, 0xDC};

esp_now_peer_info_t peerInfo;

void printMacAddress() {
#ifdef DEBUG
    auto addr = WiFi.macAddress();
    Serial.print("MAC Address: ");
    Serial.println(addr);
#endif
}

// callback when data is sent
void OnDataSent(const uint8_t *mac_addr, esp_now_send_status_t status) {
    Serial.print("\r\nLast Packet Send Status:\t");
    Serial.println(status == ESP_NOW_SEND_SUCCESS ? "Delivery Success"
                                                  : "Delivery Fail");
}

// callback function that will be executed when data is received
void OnDataRecv(const uint8_t *mac_addr, const uint8_t *incomingData, int len) {
#ifdef DEBUG
    char macStr[18];
    Serial.print("Packet received from: ");
    snprintf(macStr, sizeof(macStr), "%02x:%02x:%02x:%02x:%02x:%02x",
             mac_addr[0], mac_addr[1], mac_addr[2], mac_addr[3], mac_addr[4],
             mac_addr[5]);
    Serial.println(macStr);
    //   memcpy(&myData, incomingData, sizeof(myData));
    // Serial.printf("Board ID %u: %u bytes\n", myData.id, len);
    // Update the structures with the new incoming data

    if (incomingData[0] == MSG_TYPE_BUTTON_STATE) {
        ButtonState state;
        memcpy(&state, incomingData, sizeof(state));
        Serial.print("MSG_TYPE_BUTTON_STATE: ");
        Serial.println(state.isPressed);
    } else {
        Serial.println("Received unknown message type");
    }
#endif
}

void setupEspNow();
void setupLed();
void setupButton();
void sendButtonState(bool isPressed);
void setup() {
#ifdef DEBUG
    Serial.begin(115200);
#endif
    setupEspNow();
    setupLed();
    setupButton();

    lastButtonState = millis();

    // Waking up from deep sleep takes a few hundred milliseconds: a short tap
    // is often over before loop() first reads the pin, and the point was lost.
    // The wake-up by the button is itself the press; loop() then sends the
    // real state (released), so the scoreboard sees press + release.
    if (esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_EXT0) {
        sendButtonState(true);
    }
}

void setupButton() {
    pinMode(PIN_BUTTON, INPUT_PULLUP);
}

/* Main */
void setupEspNow() {
    WiFi.mode(WIFI_STA);
#ifdef DEBUG
    Serial.println("WiFi.mode(WIFI_STA); done");
#endif
    WiFi.disconnect();  // for strange reasons WiFi.disconnect() makes ESP-NOW
                        // work
#ifdef DEBUG
    Serial.println("WiFi.disconnect(); done");
#endif

    // WiFi.setChannel(ESPNOW_WIFI_CHANNEL);
    // esp_wifi_set_channel(ESPNOW_WIFI_CHANNEL, WIFI_SECOND_CHAN_NONE);

    if (esp_now_init() != ESP_OK) {
#ifdef DEBUG
        Serial.println("Error initializing ESP-NOW");
#endif
        return;
    }

    // Register peer
    memcpy(peerInfo.peer_addr, broadcastAddress, 6);
    peerInfo.channel = 0;
    peerInfo.encrypt = false;

    // Add peer
    if (esp_now_add_peer(&peerInfo) != ESP_OK) {
#ifdef DEBUG
        Serial.println("Failed to add peer");
#endif
        return;
    }

    // Once ESPNow is successfully Init, we will register for recv CB to
    // get recv packer info
    auto res = esp_now_register_recv_cb(OnDataRecv);
    if (res != ESP_OK) {
#ifdef DEBUG
        Serial.println("Error registering recv callback");
#endif
    }

    // Once ESPNow is successfully Init, we will register for Send CB to
    // get the status of Trasnmitted packet
    esp_now_register_send_cb(OnDataSent);
}

void setupLed() {
    pinMode(LED_INDICATOR, OUTPUT);
    // Turn on to know that the board is awake
    digitalWrite(LED_INDICATOR, LOW);
}

void print_wakeup_reason() {
    esp_sleep_wakeup_cause_t wakeup_reason;

    wakeup_reason = esp_sleep_get_wakeup_cause();

    switch (wakeup_reason) {
        case ESP_SLEEP_WAKEUP_EXT0:
            Serial.println("Wakeup caused by external signal using RTC_IO");
            break;
        case ESP_SLEEP_WAKEUP_EXT1:
            Serial.println("Wakeup caused by external signal using RTC_CNTL");
            break;
        case ESP_SLEEP_WAKEUP_TIMER:
            Serial.println("Wakeup caused by timer");
            break;
        case ESP_SLEEP_WAKEUP_TOUCHPAD:
            Serial.println("Wakeup caused by touchpad");
            break;
        case ESP_SLEEP_WAKEUP_ULP:
            Serial.println("Wakeup caused by ULP program");
            break;
        default:
            Serial.printf("Wakeup was not caused by deep sleep: %d\n",
                          wakeup_reason);
            break;
    }
}

void sendButtonState(bool isPressed) {
    ButtonState state;

    state.type = MSG_TYPE_BUTTON_STATE;
    state.isPressed = isPressed;

    esp_err_t result =
        esp_now_send(broadcastAddress, (uint8_t *)&state, sizeof(state));

#ifdef DEBUG
    if (result == ESP_OK) {
        Serial.print("Sent with success: ");
        Serial.println(state.isPressed);
    } else {
        Serial.println("Error sending the data");
    }
#endif
}

void loop() {
    // Set values to send
#ifdef DEBUG
    print_wakeup_reason();
#endif
    digitalWrite(LED_INDICATOR, LOW);

    bool isPressed = digitalRead(PIN_BUTTON) == LOW;
    sendButtonState(isPressed);

    if (isPressed) {
        lastButtonState = millis();
        // We'll give a status update every 200ms
    } else {
        // Not pressed, go back to sleep, turn off the lights
        if (millis() - lastButtonState > 2000) {
            // Wait 2s before going to sleep
#ifdef DEBUG
            Serial.println("Going to sleep");
#endif

            digitalWrite(LED_INDICATOR, HIGH);

            // // Time to sleep
            // the digital pull-up is off in deep sleep: keep the RTC one on so the pin does not float
            rtc_gpio_pullup_en(GPIO_NUM_27);
            rtc_gpio_pulldown_dis(GPIO_NUM_27);
            esp_sleep_enable_ext0_wakeup(GPIO_NUM_27, LOW);

            // // // // esp_sleep_enable_timer_wakeup(10000000);
            // esp_light_sleep_start();
            esp_deep_sleep_start();
            // printMacAddress();
            // delay(1000);
        }
    }
    delay(250);  // Wait for the button to be released
    // delay(1000);  // Wait for the button to be released
}
