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
        // Every message counts as a sign of life: the remote repeats its
        // state every 250 ms while the button is held. Refreshing the time
        // only on changes made a held button "release" after 1 s, then
        // "press" again on the next message, adding a point.
        lastMessageTime = millis();
        if (pressed != _pressed) {
            _pressed = pressed;

            if (pressed && callback) {
                callback();
            }
        }
    }

    void update() {
        // 1 second without message: consider it released
        // (subtraction keeps working when millis() wraps around)
        if (_pressed && millis() - lastMessageTime > 1000) {
            _pressed = false;
        }
    }
};

#endif