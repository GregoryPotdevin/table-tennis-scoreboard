// Just enough of Arduino.h to build the game logic and the LED screen on a computer.
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstdio>
typedef uint8_t byte;
inline long random(long a, long b) { return a + std::rand() % (b - a); }
struct SerialStub {
    template <class T> void print(T) {}
    template <class T> void println(T) {}
    void println() {}
};
[[maybe_unused]] static SerialStub Serial;
