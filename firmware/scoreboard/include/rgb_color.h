#ifndef COLOR_H_
#define COLOR_H_

#include <Arduino.h>

struct Color {
    byte r;
    byte g;
    byte b;

    Color() : r(0), g(0), b(0) {}
    Color(byte r, byte g, byte b) : r(r), g(g), b(b) {}

    bool operator==(const Color &other) const {
        return r == other.r && g == other.g && b == other.b;
    }

    bool operator!=(const Color &other) const {
        return r != other.r || g != other.g || b != other.b;
    }
};

#endif
