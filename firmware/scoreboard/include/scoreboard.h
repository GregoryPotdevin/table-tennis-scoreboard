#ifndef SCOREBOARD_H
#define SCOREBOARD_H

#include "rgb_color.h"


class Scoreboard {
    private:
        uint8_t currentBrightness = 255;

    public:
        void setup();
        void setBrightness(uint8_t brightness);
        void draw(Color *screen);
};

#endif