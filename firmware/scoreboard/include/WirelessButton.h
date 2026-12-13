#ifndef WIRELESS_BUTTON_H
#define WIRELESS_BUTTON_H

#include <Arduino.h>

#include <functional>

class WirelessButton {
   protected:
    bool _pressed;
    uint32_t lastMessageTime;

   public:
    typedef std::function<void()> callback_t;
    callback_t callback;

    WirelessButton() {}

    void begin() {
        _pressed = false;
        lastMessageTime = millis();
    }

    void onPressed(callback_t callback) { this->callback = callback; }

    bool isPressed() { return _pressed; }

    void updateWirelessState(bool pressed) {
        if (pressed != _pressed) {
            _pressed = pressed;
            lastMessageTime = millis();

            if (pressed && callback) {
                callback();
            }
        }
    }

    void update() {
        // 1 second without message, consider it releasedesptool.py
        if (millis() > lastMessageTime + 1000) {
            _pressed = false;
        }
    }
};

#endif