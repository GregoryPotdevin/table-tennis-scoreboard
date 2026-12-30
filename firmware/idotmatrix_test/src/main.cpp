// Trial for a ready-made iDotMatrix 32x32 display: is the score instant, and how fast can animations go?
// Close the display's phone app first: it takes one connection only.
//
// Alone, it loops: a score going up, then two animations, each followed by its measured speed in frames per second.
//   red number  = every message acknowledged by the display (slow, safe)
//   green number = messages sent back to back (fast; look for pixels left behind)
// With the serial monitor (115200), one key at a time:
//   r / b  point for red / blue    z  back to 0-0       s  the display's own scoreboard
//   a      rally                   f  fireworks         d  start the loop again
#include <Arduino.h>
#include <BLEDevice.h>

#include "panel.h"

static BLEUUID CHAR_WRITE("0000fa02-0000-1000-8000-00805f9b34fb");
static const int GAP_MS = 8;                  // between two messages that are not acknowledged

static BLEClient *client = nullptr;
static BLERemoteCharacteristic *out = nullptr;
static size_t maxBytes = 20;
static bool canFast = false, canSafe = false;
static Frame shown, want;
static int score[2] = {8, 10};
static bool demo = true;

static bool write(const uint8_t *data, size_t len, bool safe) {
    if (!client || !client->isConnected() || !out) return false;
    if (safe && !canSafe) safe = false;
    if (!safe && !canFast) safe = true;
    out->writeValue(const_cast<uint8_t *>(data), len, safe);
    if (!safe) delay(GAP_MS);
    return client->isConnected();
}

static bool show(bool safe, SendStats *stats = nullptr) {
    return sendChanges(shown, want, maxBytes, [safe](const uint8_t *d, size_t n) { return write(d, n, safe); }, stats);
}

static bool startDrawing() {                  // the display's content is unknown: send every pixel once
    const uint8_t mode[] = {5, 0, 4, 1, 1};
    if (!write(mode, sizeof mode, true)) return false;
    delay(150);
    shown.clear(0xFF000000);                  // no real colour: everything differs
    return show(true);
}

static bool showScore() {
    drawScore(want, score[0], score[1]);
    SendStats s;
    const uint32_t t = millis();
    const bool ok = show(true, &s);
    Serial.printf("score %d-%d: %d pixels, %d messages, %lu ms\n", score[0], score[1], s.pixels, s.messages, (unsigned long)(millis() - t));
    return ok;
}

static bool connectPanel() {
    out = nullptr;
    Serial.println("Looking for an IDM- display...");
    BLEScan *scan = BLEDevice::getScan();
    scan->setActiveScan(true);
    BLEScanResults found = scan->start(5, false);
    bool ok = false;
    for (int i = 0; i < found.getCount() && !ok; i++) {
        BLEAdvertisedDevice d = found.getDevice(i);
        if (d.getName().rfind("IDM-", 0) != 0) continue;
        Serial.printf("Found %s, connecting\n", d.getName().c_str());
        ok = client->connect(&d);
    }
    scan->clearResults();
    if (!ok) return false;
    client->setMTU(517);
    delay(600);
    for (auto &s : *client->getServices())
        for (auto &c : *s.second->getCharacteristics())
            if (c.second->getUUID().equals(CHAR_WRITE)) out = c.second;
    if (!out) {
        Serial.println("No FA02 characteristic: not the expected display");
        client->disconnect();
        return false;
    }
    canFast = out->canWriteNoResponse();
    canSafe = out->canWrite();
    const int mtu = client->getMTU();
    maxBytes = mtu > 23 ? mtu - 3 : 20;
    if (maxBytes > MAX_MESSAGE) maxBytes = MAX_MESSAGE;
    Serial.printf("Connected. MTU %d, acknowledged writes: %s, fast writes: %s\n", mtu, canSafe ? "yes" : "no", canFast ? "yes" : "no");
    drawScore(want, score[0], score[1]);
    return startDrawing();
}

// Plays 4 s of an animation, then shows its speed on the display
static bool play(void (*draw)(Frame &, int), const char *name, bool safe) {
    SendStats s;
    int n = 0;
    const uint32_t t0 = millis();
    while (millis() - t0 < 4000) {
        draw(want, n++);
        if (!show(safe, &s)) return false;
    }
    const uint8_t mode[] = {5, 0, 4, 1, 1};
    if (!write(mode, sizeof mode, true)) return false;        // acknowledged: everything before it has arrived
    const uint32_t ms = millis() - t0;
    const int fps = (int)((n * 1000L + ms / 2) / ms);
    Serial.printf("%s, %s: %d frames/s, %d pixels and %.1f messages per frame, %lu bytes/s\n", name, safe ? "acknowledged" : "fast",
                  fps, s.pixels / n, (float)s.messages / n, (unsigned long)(s.bytes * 1000UL / ms));
    delay(1500);                               // time to look for pixels left behind
    want.clear();
    number(want, fps, 32, 10, safe ? RED : GREEN);
    if (!startDrawing()) return false;
    delay(2500);
    return true;
}

static bool key(int k) {
    if (k == 'r' || k == 'b') score[k == 'b']++;
    else if (k == 'z') score[0] = score[1] = 0;
    else if (k == 'a') return play(drawRally, "rally", true) && play(drawRally, "rally", false) && showScore();
    else if (k == 'f') return play(drawFireworks, "fireworks", true) && play(drawFireworks, "fireworks", false) && showScore();
    else if (k == 's') {
        const uint8_t m[] = {8, 0, 10, 128, (uint8_t)score[0], 0, (uint8_t)score[1], 0};
        const bool ok = write(m, sizeof m, true);
        delay(4000);
        return ok && startDrawing();
    } else return true;
    return showScore();
}

void setup() {
    Serial.begin(115200);
    BLEDevice::init("scoreboard");
    BLEDevice::setMTU(517);
    client = BLEDevice::createClient();
}

void loop() {
    if (!client->isConnected()) {
        if (!connectPanel()) { delay(1000); return; }
    }
    if (Serial.available()) {
        const int k = Serial.read();
        demo = k == 'd' || (demo && k <= ' ');
        key(k);
        return;
    }
    if (!demo) { delay(10); return; }
    static const char LOOP[] = "rrbrbaf";
    static int step = 0;
    if (step == 0) { score[0] = 8; score[1] = 10; showScore(); }
    for (int i = 0; i < 15 && !Serial.available(); i++) delay(100);
    if (Serial.available()) return;
    key(LOOP[step]);
    step = (step + 1) % (sizeof LOOP - 1);
}
