#include <Arduino.h>

class EasyButton {
   protected:
    uint8_t pin;
    bool active_low;
    uint32_t debounceTime;
    bool state;
    void (*onPressedCallback)();

   public:
    EasyButton(uint8_t pin, uint32_t debounce_time = 35, bool active_low = true)
        : pin(pin),
          active_low(active_low),
          debounceTime(debounce_time),
          state(false),
          onPressedCallback(nullptr) {}

    void begin() {
        state = false;
        pinMode(pin, INPUT_PULLUP);
    }

    void onPressed(void (*callback)()) { onPressedCallback = callback; }

    void read() {
        // return;
        bool currentState = digitalRead(pin);
        if (!state && currentState == LOW) {
            Serial.println("Button pressed");
            state = true;
            if (onPressedCallback) {
                onPressedCallback();
            }
        }
        state = currentState == LOW;
    }

    bool isPressed() { return state; }
};