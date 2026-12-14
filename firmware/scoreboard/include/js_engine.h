#ifndef JS_ENGINE_H
#define JS_ENGINE_H

// Embedded JavaScript animation engine powered by Elk (https://github.com/cesanta/elk).
// Runs in a fixed 12 KB RAM pool (zero malloc) with C-stack and loop-step guards so a buggy
// script can never hang or crash the scoreboard. If a hook is not defined or throws an error,
// the scoreboard seamlessly falls back to its built-in C++ animations.
//
// Supported optional JS hooks (Elk syntax: `let`, `===`, `for`, semicolons):
//   let onStartup  = function(t) { ... };             // t: 0..2800 ms
//   let onSideSwap = function(t, leftPlayer) { ... }; // t: 0..900 ms, leftPlayer: 0 (red) / 1 (blue)
//   let onVictory  = function(t, winner) { ... };     // t: 0..3600 ms, winner: 0 (red) / 1 (blue)
//   let onDemo     = function(t) { ... };             // live preview hook from web editor
//
// Native functions available in JS:
//   clear()
//   pixel(x, y, r, g, b)
//   hsv(x, y, h, s, v)          // h: 0..360, s: 0..255, v: 0..255
//   rect(x, y, w, h, r, g, b)
//   line(x0, y0, x1, y1, r, g, b)
//   sin(deg), cos(deg), abs(x), floor(x), min(a, b), max(a, b)

#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "color.h"
#include "elk.h"
#include "frame_buffer.h"

static constexpr size_t JS_HEAP_SIZE = 12 * 1024;
static constexpr size_t JS_MAX_SCRIPT_LEN = 4096;
static constexpr size_t JS_MAX_CSTACK = 3584;
static constexpr uint32_t JS_MAX_STEPS_PER_FRAME = 8000;

namespace js_internal {

inline FrameBuffer<16> *&activeFb() {
    static FrameBuffer<16> *fb = nullptr;
    return fb;
}

inline uint8_t clampByte(double v) {
    if (v <= 0.0) return 0;
    if (v >= 255.0) return 255;
    return (uint8_t)(v + 0.5);
}

inline void putChecked(FrameBuffer<16> *fb, int x, int y, Color c) {
    if (fb && x >= 0 && x < 16 && y >= 0 && y < 16) {
        fb->drawPixel(Position(x, y), c);
    }
}

inline Color hsvToRgb(double hDeg, double sVal, double vVal) {
    double h = fmod(hDeg, 360.0);
    if (h < 0.0) h += 360.0;
    double s = clampByte(sVal) / 255.0;
    double v = clampByte(vVal) / 255.0;
    double c = v * s;
    double x = c * (1.0 - fabs(fmod(h / 60.0, 2.0) - 1.0));
    double m = v - c;
    double r = 0, g = 0, b = 0;
    if (h < 60.0) {
        r = c; g = x;
    } else if (h < 120.0) {
        r = x; g = c;
    } else if (h < 180.0) {
        g = c; b = x;
    } else if (h < 240.0) {
        g = x; b = c;
    } else if (h < 300.0) {
        r = x; b = c;
    } else {
        r = c; b = x;
    }
    return Color(clampByte((r + m) * 255.0), clampByte((g + m) * 255.0),
                 clampByte((b + m) * 255.0));
}

inline jsval_t fnClear(struct js *js, jsval_t *args, int nargs) {
    (void)js;
    (void)args;
    (void)nargs;
    if (activeFb()) activeFb()->clear();
    return js_mkundef();
}

inline jsval_t fnPixel(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 5) return js_mkerr(js, "pixel(x,y,r,g,b)");
    int x = (int)floor(js_getnum(args[0]));
    int y = (int)floor(js_getnum(args[1]));
    Color c(clampByte(js_getnum(args[2])), clampByte(js_getnum(args[3])),
            clampByte(js_getnum(args[4])));
    putChecked(activeFb(), x, y, c);
    return js_mkundef();
}

inline jsval_t fnHsv(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 5) return js_mkerr(js, "hsv(x,y,h,s,v)");
    int x = (int)floor(js_getnum(args[0]));
    int y = (int)floor(js_getnum(args[1]));
    Color c = hsvToRgb(js_getnum(args[2]), js_getnum(args[3]), js_getnum(args[4]));
    putChecked(activeFb(), x, y, c);
    return js_mkundef();
}

inline jsval_t fnRect(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 7) return js_mkerr(js, "rect(x,y,w,h,r,g,b)");
    int x0 = (int)floor(js_getnum(args[0]));
    int y0 = (int)floor(js_getnum(args[1]));
    int w = (int)floor(js_getnum(args[2]));
    int h = (int)floor(js_getnum(args[3]));
    Color c(clampByte(js_getnum(args[4])), clampByte(js_getnum(args[5])),
            clampByte(js_getnum(args[6])));
    FrameBuffer<16> *fb = activeFb();
    for (int dy = 0; dy < h; dy++) {
        for (int dx = 0; dx < w; dx++) {
            putChecked(fb, x0 + dx, y0 + dy, c);
        }
    }
    return js_mkundef();
}

inline jsval_t fnLine(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 7) return js_mkerr(js, "line(x0,y0,x1,y1,r,g,b)");
    int x0 = (int)floor(js_getnum(args[0]));
    int y0 = (int)floor(js_getnum(args[1]));
    int x1 = (int)floor(js_getnum(args[2]));
    int y1 = (int)floor(js_getnum(args[3]));
    Color c(clampByte(js_getnum(args[4])), clampByte(js_getnum(args[5])),
            clampByte(js_getnum(args[6])));
    FrameBuffer<16> *fb = activeFb();
    int dx = x1 > x0 ? (x1 - x0) : (x0 - x1);
    int sx = x0 < x1 ? 1 : -1;
    int dy = -(y1 > y0 ? (y1 - y0) : (y0 - y1));
    int sy = y0 < y1 ? 1 : -1;
    int err = dx + dy;
    for (int step = 0; step < 64; step++) {
        putChecked(fb, x0, y0, c);
        if (x0 == x1 && y0 == y1) break;
        int e2 = 2 * err;
        if (e2 >= dy) {
            err += dy;
            x0 += sx;
        }
        if (e2 <= dx) {
            err += dx;
            y0 += sy;
        }
    }
    return js_mkundef();
}

inline jsval_t fnSin(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 1) return js_mkerr(js, "sin(deg)");
    return js_mknum(sin(js_getnum(args[0]) * 0.017453292519943295));
}

inline jsval_t fnCos(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 1) return js_mkerr(js, "cos(deg)");
    return js_mknum(cos(js_getnum(args[0]) * 0.017453292519943295));
}

inline jsval_t fnAbs(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 1) return js_mkerr(js, "abs(x)");
    return js_mknum(fabs(js_getnum(args[0])));
}

inline jsval_t fnFloor(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 1) return js_mkerr(js, "floor(x)");
    return js_mknum(floor(js_getnum(args[0])));
}

inline jsval_t fnMin(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 2) return js_mkerr(js, "min(a,b)");
    double a = js_getnum(args[0]), b = js_getnum(args[1]);
    return js_mknum(a < b ? a : b);
}

inline jsval_t fnMax(struct js *js, jsval_t *args, int nargs) {
    if (nargs < 2) return js_mkerr(js, "max(a,b)");
    double a = js_getnum(args[0]), b = js_getnum(args[1]);
    return js_mknum(a > b ? a : b);
}

}  // namespace js_internal

class JsAnimEngine {
   public:
    bool hasStartup = false;
    bool hasSideSwap = false;
    bool hasVictory = false;
    bool hasDemo = false;

    void clearScript() {
        js = nullptr;
        scriptBuf[0] = '\0';
        scriptLen = 0;
        lastError[0] = '\0';
        hasStartup = hasSideSwap = hasVictory = hasDemo = false;
    }

    const char *script() const { return scriptBuf; }
    size_t scriptLength() const { return scriptLen; }
    const char *error() const { return lastError; }
    bool loaded() const { return js != nullptr && scriptLen > 0; }

    // Loads and evaluates a JS script, detects available hooks, and optionally
    // dry-runs each defined hook at t=0 to catch runtime/loop errors up front.
    bool loadScript(const char *code, size_t len, bool dryRun = true) {
        clearScript();
        if (!code || len == 0) return true;  // empty script = built-in C++ animations
        if (len >= JS_MAX_SCRIPT_LEN) {
            snprintf(lastError, sizeof(lastError), "Script trop long (max %u octets)",
                     (unsigned)(JS_MAX_SCRIPT_LEN - 1));
            return false;
        }

        memcpy(scriptBuf, code, len);
        scriptBuf[len] = '\0';
        scriptLen = len;

        js = js_create(mem, sizeof(mem));
        if (!js) {
            snprintf(lastError, sizeof(lastError), "Erreur init VM JS");
            return false;
        }
        js_setmaxcss(js, JS_MAX_CSTACK);
        js_setmaxsteps(js, JS_MAX_STEPS_PER_FRAME);

        jsval_t g = js_glob(js);
        js_set(js, g, "clear", js_mkfun(js_internal::fnClear));
        js_set(js, g, "pixel", js_mkfun(js_internal::fnPixel));
        js_set(js, g, "hsv", js_mkfun(js_internal::fnHsv));
        js_set(js, g, "rect", js_mkfun(js_internal::fnRect));
        js_set(js, g, "line", js_mkfun(js_internal::fnLine));
        js_set(js, g, "sin", js_mkfun(js_internal::fnSin));
        js_set(js, g, "cos", js_mkfun(js_internal::fnCos));
        js_set(js, g, "abs", js_mkfun(js_internal::fnAbs));
        js_set(js, g, "floor", js_mkfun(js_internal::fnFloor));
        js_set(js, g, "min", js_mkfun(js_internal::fnMin));
        js_set(js, g, "max", js_mkfun(js_internal::fnMax));

        FrameBuffer<16> scratch;
        scratch.init();
        js_internal::activeFb() = &scratch;
        jsval_t res = js_eval(js, scriptBuf, scriptLen);
        js_internal::activeFb() = nullptr;

        if (js_type(res) == JS_ERR) {
            captureError(res);
            js = nullptr;
            return false;
        }

        hasStartup = probeHook("onStartup");
        hasSideSwap = probeHook("onSideSwap");
        hasVictory = probeHook("onVictory");
        hasDemo = probeHook("onDemo");

        if (dryRun) {
            if (hasStartup && !renderStartup(scratch, 0)) {
                js = nullptr;
                return false;
            }
            if (hasSideSwap && !renderSideSwap(scratch, 0, 0)) {
                js = nullptr;
                return false;
            }
            if (hasVictory && !renderVictory(scratch, 0, 0)) {
                js = nullptr;
                return false;
            }
            if (hasDemo && !renderDemo(scratch, 0)) {
                js = nullptr;
                return false;
            }
        }
        return true;
    }

    bool renderStartup(FrameBuffer<16> &b, uint32_t elapsedMs) {
        if (!js || !hasStartup) return false;
        char call[48];
        snprintf(call, sizeof(call), "onStartup(%u);", (unsigned)elapsedMs);
        return invoke(b, call, hasStartup);
    }

    bool renderSideSwap(FrameBuffer<16> &b, uint32_t elapsedMs, int newLeftPlayer) {
        if (!js || !hasSideSwap) return false;
        char call[48];
        snprintf(call, sizeof(call), "onSideSwap(%u,%d);", (unsigned)elapsedMs, newLeftPlayer);
        return invoke(b, call, hasSideSwap);
    }

    bool renderVictory(FrameBuffer<16> &b, uint32_t elapsedMs, int winnerPlayer) {
        if (!js || !hasVictory) return false;
        char call[48];
        snprintf(call, sizeof(call), "onVictory(%u,%d);", (unsigned)elapsedMs, winnerPlayer);
        return invoke(b, call, hasVictory);
    }

    bool renderDemo(FrameBuffer<16> &b, uint32_t elapsedMs) {
        if (!js || !hasDemo) return false;
        char call[48];
        snprintf(call, sizeof(call), "onDemo(%u);", (unsigned)elapsedMs);
        return invoke(b, call, hasDemo);
    }

   private:
    struct js *js = nullptr;
    uint8_t mem[JS_HEAP_SIZE] = {};
    char scriptBuf[JS_MAX_SCRIPT_LEN] = {};
    size_t scriptLen = 0;
    char lastError[128] = {};

    bool probeHook(const char *name) {
        if (!js) return false;
        char expr[64];
        snprintf(expr, sizeof(expr), "typeof(%s) === 'function';", name);
        jsval_t v = js_eval(js, expr, ~0U);
        return js_type(v) == JS_TRUE;
    }

    void captureError(jsval_t errVal) {
        const char *msg = js ? js_str(js, errVal) : "error";
        snprintf(lastError, sizeof(lastError), "%s", msg ? msg : "JS error");
    }

    bool invoke(FrameBuffer<16> &b, const char *callExpr, bool &hookFlag) {
        b.clear();
        js_internal::activeFb() = &b;
        jsval_t res = js_eval(js, callExpr, ~0U);
        js_internal::activeFb() = nullptr;
        if (js_type(res) == JS_ERR) {
            captureError(res);
            hookFlag = false;  // disable failing hook so C++ fallback takes over cleanly
            return false;
        }
        return true;
    }
};

#if defined(ESP32)
#include <LittleFS.h>

static constexpr const char *JS_SCRIPT_PATH = "/anim.js";

inline bool initJsStorage() { return LittleFS.begin(true); }

inline bool loadJsFromFlash(JsAnimEngine &engine) {
    if (!LittleFS.exists(JS_SCRIPT_PATH)) {
        engine.clearScript();
        return true;
    }
    File f = LittleFS.open(JS_SCRIPT_PATH, "r");
    if (!f) return false;
    size_t sz = f.size();
    if (sz == 0 || sz >= JS_MAX_SCRIPT_LEN) {
        f.close();
        engine.clearScript();
        return false;
    }
    static char loadBuf[JS_MAX_SCRIPT_LEN];
    size_t n = f.readBytes(loadBuf, sz);
    f.close();
    return engine.loadScript(loadBuf, n, true);
}

inline bool saveJsToFlash(const char *code, size_t len) {
    if (!code || len == 0) {
        if (LittleFS.exists(JS_SCRIPT_PATH)) LittleFS.remove(JS_SCRIPT_PATH);
        return true;
    }
    File f = LittleFS.open(JS_SCRIPT_PATH, "w");
    if (!f) return false;
    size_t written = f.write((const uint8_t *)code, len);
    f.close();
    return written == len;
}

inline void deleteJsFromFlash() {
    if (LittleFS.exists(JS_SCRIPT_PATH)) LittleFS.remove(JS_SCRIPT_PATH);
}
#endif  // defined(ESP32)

#endif
