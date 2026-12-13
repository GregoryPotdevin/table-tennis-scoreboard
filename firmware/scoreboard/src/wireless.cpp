#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>

// REPLACE WITH YOUR RECEIVER MAC Address
uint8_t broadcastAddress[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

esp_now_peer_info_t peerInfo;

void sendButtonState(bool isPressed) {
    struct ButtonState {
        uint8_t type;
        bool isPressed;
    } state;

    state.type = 1;
    state.isPressed = isPressed;

    esp_err_t result =
        esp_now_send(broadcastAddress, (uint8_t *)&state, sizeof(state));

    if (result == ESP_OK) {
        Serial.print("Sent with success: ");
        Serial.println(state.isPressed);
    } else {
        Serial.println("Error sending the data");
    }
}

void setupEspNow() {
    Serial.println("Setting up ESP-NOW");
    // Initialize the Wi-Fi module
    WiFi.mode(WIFI_STA);
    // WiFi.setSleep(false);
    Serial.println("WiFi.mode(WIFI_STA); done");
    // WiFi.disconnect();  // for strange reasons WiFi.disconnect() makes
    // ESP-NOW work
    Serial.println("WiFi.disconnect(); done");
    // WiFi.setChannel(ESPNOW_WIFI_CHANNEL);
    // esp_wifi_set_channel(ESPNOW_WIFI_CHANNEL, WIFI_SECOND_CHAN_NONE);

    if (esp_now_init() != ESP_OK) {
        Serial.println("Error initializing ESP-NOW");
        return;
    }

    // Register peer
    memcpy(peerInfo.peer_addr, broadcastAddress, 6);
    peerInfo.channel = 0;
    peerInfo.encrypt = false;

    // Add peer
    if (esp_now_add_peer(&peerInfo) != ESP_OK) {
        Serial.println("Failed to add peer");
        return;
    }
    Serial.println("ESP-NOW setup complete");

    // sendButtonState(false);
}