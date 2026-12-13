#ifndef IDOT_MATRIX_H_
#define IDOT_MATRIX_H_

#include <Arduino.h>
#include <ArduinoBLE.h>

#include "color.h"
#include "position.h"

class IDotMatrix {
   public:
    byte screenWidth;
    byte screenHeight;
    BLECharacteristic *screenCharacteristic;

    IDotMatrix() {}

    IDotMatrix(BLECharacteristic *screenCharacteristic, byte screenWidth,
               byte screenHeight) {
        init(screenCharacteristic, screenWidth, screenHeight);
    }

    void init(BLECharacteristic *screenCharacteristic, byte screenWidth,
              byte screenHeight) {
        this->screenCharacteristic = screenCharacteristic;
        this->screenWidth = screenWidth;
        this->screenHeight = screenHeight;
    }

    int clamp(int value, int min, int max) {
        if (value < min) return min;
        if (value > max) return max;
        return value;
    }

    void displayScoreboard(int score1, int score2) {
        score1 = clamp(score1, 0, 999);
        score2 = clamp(score2, 0, 999);

        byte buffer[] = {
            8,
            0,
            10,
            128,
            (byte)(score1 % 100),
            (byte)(score1 / 100),
            (byte)(score2 % 100),
            (byte)(score2 / 100),
        };

        screenCharacteristic->writeValue(buffer, sizeof(buffer));
    }

    void drawBackground(Color color) {
        byte buffer[] = {
            7, 0, 2, 2, color.r, color.g, color.b,
        };

        screenCharacteristic->writeValue(buffer, sizeof(buffer));
    }
};

class PixelPlotter {
    int pixelCount;

    byte pixelBuffer[8 + 32 * 32 * 2] = {
        10, 0, 5, 1, 0,  // header
        0,  0, 0,        // rgb
    };
    IDotMatrix *idotMatrix;

   public:
    PixelPlotter(IDotMatrix *idotMatrix, Color color) {
        this->idotMatrix = idotMatrix;
        pixelCount = 0;
        pixelBuffer[5] = color.r;
        pixelBuffer[6] = color.g;
        pixelBuffer[7] = color.b;
    }

    void plot(Position position) {
        pixelBuffer[8 + pixelCount * 2] = position.x;
        pixelBuffer[8 + pixelCount * 2 + 1] = position.y;
        pixelCount++;

        // Protocol fails if we have more than ~230 pixels
        if (pixelCount > 200) {
            commit();
        }
    }

    void commit() {
        if (pixelCount > 0) {
            Serial.println("PixelPlotter::commit");
            int size = 8 + pixelCount * 2;
            pixelBuffer[0] = size & 255;
            pixelBuffer[1] = size >> 8;

            idotMatrix->screenCharacteristic->writeValue(pixelBuffer, size,
                                                         true);

            pixelCount = 0;
        }
    }
};

#endif
