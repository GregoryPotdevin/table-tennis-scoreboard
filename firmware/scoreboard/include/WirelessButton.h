#ifndef WIRELESS_BUTTON_H
#define WIRELESS_BUTTON_H

#include <Arduino.h>

#include <functional>

class WirelessButton {
   protected:
    bool _pressed = false;
    bool longPressFired = false;
    bool cancelled = false;
    uint32_t lastMessageTime = 0;
    uint32_t pressStartTime = 0;
    uint32_t longPressMs = 1200;

   public:
    static constexpr uint32_t TIMEOUT_MS = 1000;  // < longPressMs so a lost release never triggers undo
    typedef std::function<void()> callback_t;
    callback_t callback;
    callback_t longPressCallback;

    WirelessButton() {}

    void begin() {
        _pressed = false;
        longPressFired = false;
        cancelled = false;
        uint32_t now = millis();
        lastMessageTime = now;
        pressStartTime = now;
    }

    void onPressed(callback_t cb) { callback = cb; }

    void onLongPressed(callback_t cb, uint32_t durationMs = 1200) {
        longPressCallback = cb;
        longPressMs = durationMs;
    }

    bool isPressed() const { return _pressed; }

    // Suppress short/long callbacks for the current hold (used when entering two-remote reset).
    void cancelPress() { cancelled = true; }

    void updateWirelessState(bool pressed) { updateWirelessState(pressed, millis()); }

    void updateWirelessState(bool pressed, uint32_t now) {
        // Every message counts as a sign of life: the remote repeats its
        // state every 250 ms while the button is held. Refreshing the time
        // only on changes made a held button "release" after 1 s, then
        // "press" again on the next message, adding a point.
        lastMessageTime = now;
        if (pressed != _pressed) {
            _pressed = pressed;
            if (pressed) {
                pressStartTime = now;
                longPressFired = false;
                cancelled = false;
                if (!longPressCallback && callback) {
                    callback();
                }
            } else {
                // Short press completes on release when long-press is enabled
                if (longPressCallback && !cancelled && !longPressFired &&
                    (now - pressStartTime < longPressMs)) {
                    if (callback) callback();
                }
                longPressFired = false;
                cancelled = false;
            }
        }
    }

    void update() { update(millis()); }

    void update(uint32_t now) {
        if (!_pressed) return;
        // 1 second without message: consider it released without scoring or undoing
        // (subtraction keeps working when millis() wraps around)
        if (now - lastMessageTime > TIMEOUT_MS) {
            _pressed = false;
            longPressFired = false;
            cancelled = false;
            return;
        }
        if (longPressCallback && !cancelled && !longPressFired &&
            (now - pressStartTime >= longPressMs)) {
            longPressFired = true;
            longPressCallback();
        }
    }
};

#endif