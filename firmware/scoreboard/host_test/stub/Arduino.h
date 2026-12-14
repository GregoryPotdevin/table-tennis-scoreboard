// Just enough of Arduino.h to build the game logic and the LED screen on a computer.
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstdio>
typedef uint8_t byte;
inline uint32_t &stubMillisRef() {
    static uint32_t t = 0;
    return t;
}
inline unsigned long millis() { return stubMillisRef(); }
inline void setStubMillis(uint32_t t) { stubMillisRef() = t; }
inline long random(long a, long b) { return a + std::rand() % (b - a); }
struct SerialStub {
    template <class T> void print(T) {}
    template <class T> void println(T) {}
    void println() {}
};
static SerialStub Serial __attribute__((unused));
