#include <Arduino.h>

#include "frame_buffer.h"
#include "idotmatrix.h"

void commitScreen(IDotMatrix &screen, FrameBuffer<32> &frameBuffer) {
    int colorsToUpdateCount = 0;
    Color colorsToUpdate[16] = {};

    Color *currentBuffer = frameBuffer.currentBuffer;
    Color *nextBuffer = frameBuffer.nextBuffer;

    for (int px = 0; px < 32 * 32; px++) {
        if (currentBuffer[px] != nextBuffer[px]) {
            Color color = nextBuffer[px];

            // Add if needed...
            int colorIndex = 0;
            for (colorIndex = 0; colorIndex < colorsToUpdateCount;
                 colorIndex++) {
                if (colorsToUpdate[colorIndex] == color) {
                    break;
                }
            }
            if (colorIndex == colorsToUpdateCount) {
                colorsToUpdate[colorsToUpdateCount++] = color;
                Serial.print("Add color: ");
                Serial.print(color.r);
                Serial.print(", ");
                Serial.print(color.g);
                Serial.print(", ");
                Serial.println(color.b);
            }
        }
    }

    if (!colorsToUpdateCount) return;

    Serial.print("colorsToUpdate: ");
    Serial.println(colorsToUpdateCount);

    // Push updates to all colors...
    for (int i = 0; i < colorsToUpdateCount; i++) {
        Color color = colorsToUpdate[i];
        PixelPlotter plotter(&screen, color);

        for (int px = 0; px < 32 * 32; px++) {
            if (nextBuffer[px] == color &&
                nextBuffer[px] != currentBuffer[px]) {
                currentBuffer[px] = color;
                plotter.plot(Position(px & 31, px >> 5));
            }
        }

        plotter.commit();
    }

    Serial.println("commitScreen done");
}
