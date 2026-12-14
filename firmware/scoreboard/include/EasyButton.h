#include <Arduino.h>

class EasyButton {
   protected:
    uint8_t pin;
    bool active_low;
    uint32_t debounceTime;
    bool state;
    bool lastRawState;
    uint32_t lastDebounceTime;
    void (*onPressedCallback)();

   public:
    EasyButton(uint8_t pin, uint32_t debounce_time = 35, bool active_low = true)
        : pin(pin),
          active_low(active_low),
          debounceTime(debounce_time),
          state(false),
          lastRawState(false),
          lastDebounceTime(0),
          onPressedCallback(nullptr) {}

    void begin() {
        pinMode(pin, active_low ? INPUT_PULLUP : INPUT);
        state = false;
        lastRawState = false;
        lastDebounceTime = millis();
    }

    void onPressed(void (*callback)()) { onPressedCallback = callback; }

    void read() {
        bool rawPressed = active_low ? (digitalRead(pin) == LOW) : (digitalRead(pin) == HIGH);
        uint32_t now = millis();
        if (rawPressed != lastRawState) {
            lastRawState = rawPressed;
            lastDebounceTime = now;
        }
        if (now - lastDebounceTime >= debounceTime && rawPressed != state) {
            state = rawPressed;
            if (state) {
                Serial.println("Button pressed");
                if (onPressedCallback) {
                    onPressedCallback();
                }
            }
        }
    }

    bool isPressed() { return state; }
};