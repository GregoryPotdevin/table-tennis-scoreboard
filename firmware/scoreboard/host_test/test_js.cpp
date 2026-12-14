// Host tests for Elk JS animation engine (include/js_engine.h + src/elk.c): ./run.sh
#include <cstdio>
#include <cstring>

#include "js_engine.h"

static int fails = 0;
#define CHECK(c)                                                              \
    do {                                                                      \
        if (!(c)) {                                                           \
            std::printf("FAIL line %d: %s\n", __LINE__, #c);                  \
            fails++;                                                          \
        } else {                                                              \
            std::printf(".");                                                 \
        }                                                                     \
    } while (0)

static int countLit(const FrameBuffer<16> &b) {
    int n = 0;
    for (int i = 0; i < 256; i++) {
        if (b.nextBuffer[i] != Color()) n++;
    }
    return n;
}

int main() {
    JsAnimEngine eng;
    FrameBuffer<16> fb;
    fb.init();

    // Empty script -> valid, no hooks active
    CHECK(eng.loadScript("", 0, true));
    CHECK(!eng.loaded());
    CHECK(!eng.hasStartup && !eng.hasSideSwap && !eng.hasVictory && !eng.hasDemo);
    CHECK(!eng.renderVictory(fb, 0, 0));

    // Preset 0: Victoire arc-en-ciel (exact preset from ota_mode.h)
    const char *presetVictory =
        "let onVictory = function(t, winner) {\n"
        "  clear();\n"
        "  let r = winner === 0 ? 255 : 20;\n"
        "  let b = winner === 0 ? 20 : 255;\n"
        "  for (let y = 0; y < 16; y++) {\n"
        "    for (let x = 0; x < 16; x++) {\n"
        "      if (x === 0 || x === 15 || y === 0 || y === 15) {\n"
        "        pixel(x, y, r, 30, b);\n"
        "      } else {\n"
        "        let h = (x * 16 + y * 16 + t / 4) % 360;\n"
        "        hsv(x, y, h, 255, 190);\n"
        "      }\n"
        "    }\n"
        "  }\n"
        "};\n";
    CHECK(eng.loadScript(presetVictory, std::strlen(presetVictory), true));
    CHECK(eng.loaded() && eng.hasVictory && !eng.hasStartup && !eng.hasSideSwap && !eng.hasDemo);
    CHECK(eng.renderVictory(fb, 500, 0));
    CHECK(fb.nextBuffer[0] == Color(255, 30, 20));  // red border for winner 0
    CHECK(countLit(fb) == 256);
    CHECK(eng.renderVictory(fb, 500, 1));
    CHECK(fb.nextBuffer[0] == Color(20, 30, 255));  // blue border for winner 1

    // Preset 1: Demarrage neon
    const char *presetStartup =
        "let onStartup = function(t) {\n"
        "  clear();\n"
        "  let cx = floor((t * 16) / 2800);\n"
        "  for (let y = 0; y < 16; y++) {\n"
        "    let x = floor(7.5 + sin(t / 3 + y * 24) * 6);\n"
        "    hsv(x, y, (t / 5 + y * 20) % 360, 255, 240);\n"
        "    if (y % 2 === 0) pixel(7, y, 40, 40, 40);\n"
        "  }\n"
        "  rect(0, 0, min(16, cx), 1, 255, 20, 20);\n"
        "  rect(max(0, 16 - cx), 15, min(16, cx), 1, 20, 20, 255);\n"
        "};\n";
    CHECK(eng.loadScript(presetStartup, std::strlen(presetStartup), true));
    CHECK(eng.hasStartup && !eng.hasVictory);
    CHECK(eng.renderStartup(fb, 1400));
    CHECK(countLit(fb) > 20);
    CHECK(fb.nextBuffer[0] == Color(255, 20, 20));

    // Preset 2: Changement de cote vague
    const char *presetSideSwap =
        "let onSideSwap = function(t, left) {\n"
        "  clear();\n"
        "  let pos = floor((t * 16) / 900);\n"
        "  let rTop = left === 0 ? 20 : 255;\n"
        "  let bTop = left === 0 ? 255 : 20;\n"
        "  let rBot = left === 0 ? 255 : 20;\n"
        "  let bBot = left === 0 ? 20 : 255;\n"
        "  rect(0, 2, pos, 4, rTop, 16, bTop);\n"
        "  rect(16 - pos, 10, pos, 4, rBot, 16, bBot);\n"
        "};\n";
    CHECK(eng.loadScript(presetSideSwap, std::strlen(presetSideSwap), true));
    CHECK(eng.hasSideSwap);
    CHECK(eng.renderSideSwap(fb, 450, 1));
    CHECK(fb.nextBuffer[2 * 16 + 0] == Color(255, 16, 20));
    CHECK(fb.nextBuffer[10 * 16 + 15] == Color(20, 16, 255));

    // Preset 3: Plasma demo + line/abs/cos coverage
    const char *presetDemo =
        "let onDemo = function(t) {\n"
        "  clear();\n"
        "  for (let y = 0; y < 16; y++) {\n"
        "    for (let x = 0; x < 16; x++) {\n"
        "      let v = sin(x * 24 + t / 4) + cos(y * 24 - t / 5);\n"
        "      let h = (v * 90 + t / 6 + 360) % 360;\n"
        "      hsv(x, y, h, 255, 200);\n"
        "    }\n"
        "  }\n"
        "};\n";
    CHECK(eng.loadScript(presetDemo, std::strlen(presetDemo), true));
    CHECK(eng.hasDemo);
    CHECK(eng.renderDemo(fb, 1000));
    CHECK(countLit(fb) == 256);

    // Test line() and abs()
    const char *lineScript =
        "let onDemo = function(t) {\n"
        "  clear();\n"
        "  line(0, 0, 15, 15, abs(-200), 100, 50);\n"
        "};\n";
    CHECK(eng.loadScript(lineScript, std::strlen(lineScript), true));
    CHECK(eng.renderDemo(fb, 0));
    CHECK(fb.nextBuffer[0] == Color(200, 100, 50));
    CHECK(fb.nextBuffer[15 * 16 + 15] == Color(200, 100, 50));
    CHECK(countLit(fb) == 16);

    // Syntax error is rejected cleanly with error message
    const char *badSyntax = "let onVictory = function(t { clear(); };";
    CHECK(!eng.loadScript(badSyntax, std::strlen(badSyntax), true));
    CHECK(std::strlen(eng.error()) > 0);
    CHECK(!eng.loaded());

    // Infinite loop is caught immediately by js_setmaxsteps without hanging!
    const char *infLoop =
        "let onVictory = function(t, w) {\n"
        "  for (;;) { pixel(0, 0, 255, 0, 0); }\n"
        "};\n";
    CHECK(!eng.loadScript(infLoop, std::strlen(infLoop), true));
    CHECK(std::strstr(eng.error(), "loop limit") != nullptr);

    // Runtime error in a hook loaded without dry-run disables only that hook for safe C++ fallback
    const char *runtimeErr =
        "let onVictory = function(t, w) {\n"
        "  if (t > 100) unknownFunc();\n"
        "  pixel(1, 1, 10, 20, 30);\n"
        "};\n";
    CHECK(eng.loadScript(runtimeErr, std::strlen(runtimeErr), true));
    CHECK(eng.renderVictory(fb, 50, 0));   // works at t=50
    CHECK(!eng.renderVictory(fb, 200, 0)); // fails at t=200 -> returns false for C++ fallback
    CHECK(!eng.hasVictory);                // hook disabled cleanly after error

    std::printf(fails ? "\n%d FAILED\n" : "\nall JS engine tests passed\n", fails);
    return fails ? 1 : 0;
}
