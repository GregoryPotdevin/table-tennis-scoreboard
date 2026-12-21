#include <FastLED.h>
#include "scoreboard.h"

#define PIN_LED 4
#define COLOR_ORDER GRB
#define CHIPSET WS2813  // WS2813 timing (longer reset pulse) also drives WS2812B panels
#define NUM_LEDS (8*8*4)

#define BRIGHTNESS 40
#define FRAMES_PER_SECOND 60

bool gReverseDirection = false;
CRGB leds[NUM_LEDS];

int panel(int x, int y){
   if (y < 8){
        return (x < 8) ? 3 : 2;
   } else {
        return (x < 8) ? 1 :0;
   }
}

/**
 * Returns LED position for a given x and y coordinate
 */
int xy(int x, int y){
    int panelX = (x&7);
    int panelY = (y&7);
    return panel(x, y)*64 + (7-panelY)*8 + (7-panelX);
}

void clearLeds(){
    for(int y = 0; y < 16; y++) {
        for(int x = 0; x < 16; x++) {
            leds[xy(x, y)] = CRGB(0, 0, 0);
        }
    }
}

void Scoreboard::setup() {
    delay(300);
    FastLED.addLeds<CHIPSET, PIN_LED, COLOR_ORDER>(leds, NUM_LEDS)
        .setCorrection(TypicalLEDStrip);
    setBrightness(BRIGHTNESS);
    // 256 LEDs at full white draw ~15 A: FastLED dims the frame if it would
    // draw more than the 5 V supply can give (adjust to your power supply).
    FastLED.setMaxPowerInVoltsAndMilliamps(5, 1200);  // + 2 charging remotes (~0.6 A each), the C3 and the voice: about 3 A
    clearLeds();
    FastLED.show();

    // Test
    // for(int y = 0; y < 16; y++) {
    //     for(int x = 0; x < 16; x++) {
    //         clearLeds();
    //         leds[xy(x, y)] = CRGB(255, 255, 255);
    //     FastLED.show();
    //     FastLED.delay(50);
    //     }
    // }
}

void Scoreboard::setBrightness(uint8_t brightness) {
    if (brightness == currentBrightness) return;
    currentBrightness = brightness;
    FastLED.setBrightness(brightness);
}

void Scoreboard::draw(Color *screen) {
    clearLeds();
    for (int y = 0; y < 16; y++) {
        for (int x = 0; x < 16; x++) {
            Color c = screen[x+y*16];
            leds[xy(x, y)] = CRGB(c.r, c.g, c.b);
        }
    }
    // leds[0] = CRGB(255, 0, 0);
    // leds[1] = CRGB(0, 255, 0);
    // leds[2] = CRGB(0, 0, 255);
    // leds[3] = CRGB(255, 255, 255);
    // leds[4] = CRGB(255, 255, 255);
    // // leds[5] = CRGB(255, 255, 255);
    // leds[6] = CRGB(255, 255, 255);
    // leds[7] = CRGB(255, 255, 255);

    FastLED.show();  // display this frame
    // FastLED.delay(1000 / FRAMES_PER_SECOND);
}