#ifndef POSITION_H_
#define POSITION_H_

#include <Arduino.h>

struct Position {
    byte x;
    byte y;

    Position(byte x, byte y) : x(x), y(y) {}
};

#endif
