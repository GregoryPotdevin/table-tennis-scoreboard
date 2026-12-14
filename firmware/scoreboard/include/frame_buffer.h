#ifndef FRAME_BUFFER_H_
#define FRAME_BUFFER_H_

#include <Arduino.h>

#include "rgb_color.h"
#include "position.h"

template<int Size>
class FrameBuffer {
   private:
   public:
    Color currentBuffer[Size * Size] = {};
    Color nextBuffer[Size * Size] = {};
    int width;
    int height;

    FrameBuffer() : width(Size), height(Size) {}

    void init() {
        for (int i = 0; i < width * height; i++) {
            currentBuffer[i] = Color(0, 0, 0);
            nextBuffer[i] = Color(0, 0, 0);
        }
    }

    void clear() {
        for (int i = 0; i < width * height; i++) {
            nextBuffer[i] = Color(0, 0, 0);
        }
    }

    void drawPixel(Position position, Color color) {
        nextBuffer[(position.y) * width + position.x] = color;
    }

    void drawVerticalLine(Position position, Color color, int length) {
        for (int i = 0; i < length; i++) {
            drawPixel(Position(position.x, position.y + i), color);
        }
    }

    void drawSquare(Position position, Color color, int size) {
        for (int y = 0; y < size; y++) {
            for(int x=0; x < size; x++){
                drawPixel(Position(position.x + x, position.y + y), color);
            }
        }
    }

    void drawDoublePixel(Position position, Color color) {
        nextBuffer[(position.y) * width + position.x] = color;
        nextBuffer[(position.y + 1) * width + position.x] = color;
        nextBuffer[(position.y) * width + position.x + 1] = color;
        nextBuffer[(position.y + 1) * width + position.x + 1] = color;
    }

    void drawFontBuffer(Position position, Color color, uint8_t *buffer,
                        int width, int height) {
        Color black(0, 0, 0);
        for (int y = 0; y < height; y++) {
            for (int x = 0; x < width; x++) {
                bool hasPixel = buffer[y] & (1 << (width - x - 1));
                drawPixel(Position(position.x + x, position.y + y),
                          hasPixel ? color : black);
            }
        }
    }

    void drawFontBufferDouble(Position position, Color color, uint8_t *buffer,
                              int width, int height) {
        Color black(0, 0, 0);
        for (int y = 0; y < height; y++) {
            for (int x = 0; x < width; x++) {
                bool hasPixel = buffer[y] & (1 << (width - x - 1));
                drawDoublePixel(
                    Position(position.x + x * 2, position.y + y * 2),
                    hasPixel ? color : black);
            }
        }
    }

    void printBuffer() {
        for (int y = 0; y < height; y++) {
            for (int x = 0; x < width; x++) {
                Color color = nextBuffer[y * width + x];
                Serial.print((color.r || color.g || color.b) ? "1" : " ");
                Serial.print(" ");
            }
            Serial.println();
        }
    }
};

#endif