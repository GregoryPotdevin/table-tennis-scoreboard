#ifndef OTA_MODE_H
#define OTA_MODE_H

// Standalone Wi-Fi AP Web OTA update mode for ESP32-C3 (Arduino-ESP32 core 2.x).
// Triggered at boot by holding the reset button (GPIO 10) or both wired score buttons.
// Starts Wi-Fi AP "Scoreboard-OTA" (password "pingpong") and serves an upload page
// at http://192.168.4.1/ for PlatformIO's .pio/build/esp32-c3/firmware.bin.

#if defined(ESP32)

#include <Arduino.h>
#include <FastLED.h>
#include <Update.h>
#include <WebServer.h>
#include <WiFi.h>

#include "animations.h"
#include "buzzer.h"
#include "frame_buffer.h"
#include "scoreboard.h"

#define OTA_AP_SSID "Scoreboard-OTA"
#define OTA_AP_PASS "pingpong"

static const char OTA_INDEX_HTML[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Scoreboard OTA</title>
<style>
  body{font-family:system-ui,-apple-system,sans-serif;background:#111827;color:#f3f4f6;
       display:flex;justify-content:center;align-items:center;min-height:100vh;margin:0;padding:16px}
  .card{background:#1f2937;border-radius:14px;padding:24px;max-width:420px;width:100%;
        box-shadow:0 10px 30px rgba(0,0,0,.4)}
  h1{margin:0 0 8px;font-size:1.3rem}
  p{margin:0 0 18px;color:#9ca3af;font-size:.92rem;line-height:1.4}
  input[type=file]{width:100%;padding:12px;border:1px dashed #4b5563;border-radius:10px;
                   background:#111827;color:#e5e7eb;box-sizing:border-box;margin-bottom:14px}
  button{width:100%;padding:12px;border:0;border-radius:10px;background:#0ea5e9;color:#fff;
         font-weight:600;font-size:1rem;cursor:pointer}
  button:disabled{opacity:.5;cursor:not-allowed}
  .bar{height:10px;background:#374151;border-radius:999px;overflow:hidden;margin-top:16px}
  .fill{height:100%;width:0;background:#22c55e;transition:width .15s}
  #status{margin-top:12px;font-size:.9rem;color:#d1d5db;min-height:1.2em}
  code{background:#111827;padding:2px 6px;border-radius:4px;font-size:.85rem}
</style>
</head>
<body>
<div class="card">
  <h1>Mise &agrave; jour OTA &mdash; Scoreboard</h1>
  <p>S&eacute;lectionne le fichier <code>firmware.bin</code> g&eacute;n&eacute;r&eacute; par PlatformIO
     (<code>.pio/build/esp32-c3/firmware.bin</code>).</p>
  <input id="file" type="file" accept=".bin">
  <button id="btn" onclick="upload()">Installer le firmware</button>
  <div class="bar"><div id="fill" class="fill"></div></div>
  <div id="status"></div>
</div>
<script>
function upload(){
  var f=document.getElementById('file').files[0];
  var st=document.getElementById('status');
  var btn=document.getElementById('btn');
  var fill=document.getElementById('fill');
  if(!f){st.textContent='Choisis d\u2019abord un fichier .bin.';return;}
  btn.disabled=true;
  st.textContent='Envoi en cours...';
  fill.style.width='0%';
  var fd=new FormData();
  fd.append('firmware',f,f.name);
  var xhr=new XMLHttpRequest();
  xhr.open('POST','/update?size='+f.size);
  xhr.upload.onprogress=function(e){
    if(e.lengthComputable){
      var pct=Math.round(e.loaded*100/e.total);
      fill.style.width=pct+'%';
      st.textContent='T\u00e9l\u00e9versement : '+pct+' %';
    }
  };
  xhr.onload=function(){
    if(xhr.status===200){
      fill.style.width='100%';
      st.textContent='Mise \u00e0 jour r\u00e9ussie ! Red\u00e9marrage du scoreboard...';
    }else{
      btn.disabled=false;
      st.textContent='Erreur : '+xhr.responseText;
    }
  };
  xhr.onerror=function(){
    btn.disabled=false;
    st.textContent='Erreur r\u00e9seau pendant l\u2019envoi.';
  };
  xhr.send(fd);
}
</script>
</body>
</html>)HTML";

inline bool shouldEnterOtaMode(uint8_t resetPin, uint8_t leftPin, uint8_t rightPin) {
    pinMode(resetPin, INPUT_PULLUP);
    pinMode(leftPin, INPUT_PULLUP);
    pinMode(rightPin, INPUT_PULLUP);
    delay(40);
    auto triggerHeld = [&]() {
        return (digitalRead(resetPin) == LOW) ||
               (digitalRead(leftPin) == LOW && digitalRead(rightPin) == LOW);
    };
    if (!triggerHeld()) return false;
    uint32_t start = millis();
    while (millis() - start < 500) {
        if (!triggerHeld()) return false;
        delay(10);
    }
    return true;
}

inline void runOtaMode(Scoreboard &scoreboard, FrameBuffer<16> &ledBuffer, Buzzer &buzzer) {
    Serial.println("Entering OTA mode");
    scoreboard.setBrightness(60);
    buzzer.play(SoundEffect::OtaReady, millis());

    WiFi.mode(WIFI_AP);
    WiFi.softAP(OTA_AP_SSID, OTA_AP_PASS);
    Serial.print("OTA AP SSID: ");
    Serial.println(OTA_AP_SSID);
    Serial.print("OTA URL: http://");
    Serial.println(WiFi.softAPIP());

    WebServer server(80);
    size_t expectedSize = 0;
    size_t writtenSize = 0;
    int lastDrawnPct = -1;
    bool otaError = false;
    bool otaSuccess = false;
    String errorMsg;

    server.on("/", HTTP_GET, [&]() { server.send_P(200, "text/html", OTA_INDEX_HTML); });

    server.on(
        "/update", HTTP_POST,
        [&]() {
            if (!otaError && !Update.hasError()) {
                server.sendHeader("Connection", "close");
                server.send(200, "text/plain", "OK");
                otaSuccess = true;
            } else {
                server.sendHeader("Connection", "close");
                server.send(500, "text/plain", errorMsg.length() ? errorMsg : "Update failed");
            }
        },
        [&]() {
            HTTPUpload &upload = server.upload();
            if (upload.status == UPLOAD_FILE_START) {
                otaError = false;
                errorMsg = "";
                writtenSize = 0;
                lastDrawnPct = -1;
                expectedSize = server.hasArg("size") ? (size_t)server.arg("size").toInt() : 0;
                Serial.print("OTA upload start: ");
                Serial.println(upload.filename);
                if (!Update.begin(UPDATE_SIZE_UNKNOWN)) {
                    otaError = true;
                    errorMsg = Update.errorString();
                }
                drawOtaScreen(ledBuffer, millis(), 0, otaError);
                scoreboard.draw(ledBuffer.nextBuffer);
            } else if (upload.status == UPLOAD_FILE_WRITE && !otaError) {
                if (Update.write(upload.buf, upload.currentSize) != upload.currentSize) {
                    otaError = true;
                    errorMsg = Update.errorString();
                } else {
                    writtenSize += upload.currentSize;
                }
                int pct = expectedSize > 0 ? (int)((writtenSize * 100UL) / expectedSize)
                                           : (int)((writtenSize / 8192) % 95);
                if (otaError || lastDrawnPct < 0 || pct - lastDrawnPct >= 5) {
                    lastDrawnPct = pct;
                    drawOtaScreen(ledBuffer, millis(), pct, otaError);
                    scoreboard.draw(ledBuffer.nextBuffer);
                }
            } else if (upload.status == UPLOAD_FILE_END && !otaError) {
                if (!Update.end(true)) {
                    otaError = true;
                    errorMsg = Update.errorString();
                }
                drawOtaScreen(ledBuffer, millis(), otaError ? 0 : 100, otaError);
                scoreboard.draw(ledBuffer.nextBuffer);
            } else if (upload.status == UPLOAD_FILE_ABORTED) {
                Update.abort();
                otaError = true;
                errorMsg = "Upload aborted";
                drawOtaScreen(ledBuffer, millis(), 0, true);
                scoreboard.draw(ledBuffer.nextBuffer);
            }
        });

    server.begin();

    while (true) {
        server.handleClient();
        uint32_t now = millis();
        buzzer.update(now);

        if (otaSuccess) {
            buzzer.play(SoundEffect::OtaDone, now);
            drawOtaScreen(ledBuffer, now, 100, false);
            scoreboard.draw(ledBuffer.nextBuffer);
            uint32_t doneAt = now;
            while (millis() - doneAt < 900) {
                buzzer.update(millis());
                delay(15);
            }
            ESP.restart();
        }

        drawOtaScreen(ledBuffer, now, -1, otaError);
        scoreboard.draw(ledBuffer.nextBuffer);
        FastLED.delay(30);
    }
}

#endif  // defined(ESP32)

#endif
