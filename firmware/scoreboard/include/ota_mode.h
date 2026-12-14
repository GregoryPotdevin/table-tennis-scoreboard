#ifndef OTA_MODE_H
#define OTA_MODE_H

// Standalone Wi-Fi AP Web OTA & Live JS Editor mode for ESP32-C3 (Arduino-ESP32 core 2.x).
// Triggered at boot by holding the reset button (GPIO 10) or both wired score buttons.
// Starts Wi-Fi AP "Scoreboard-OTA" (password "pingpong") and serves at http://192.168.4.1/:
//   - Tab 1: Live JavaScript animation editor (Elk JS, persisted in LittleFS /anim.js)
//   - Tab 2: Firmware .bin OTA uploader

#if defined(ESP32)

#include <Arduino.h>
#include <FastLED.h>
#include <Update.h>
#include <WebServer.h>
#include <WiFi.h>

#include "animations.h"
#include "buzzer.h"
#include "frame_buffer.h"
#include "js_engine.h"
#include "scoreboard.h"

#define OTA_AP_SSID "Scoreboard-OTA"
#define OTA_AP_PASS "pingpong"

static const char OTA_INDEX_HTML[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Scoreboard — JS &amp; OTA</title>
<style>
  *{box-sizing:border-box}
  body{font-family:system-ui,-apple-system,sans-serif;background:#0f172a;color:#f1f5f9;
       margin:0;padding:14px;display:flex;justify-content:center}
  .wrap{max-width:740px;width:100%}
  .tabs{display:flex;gap:8px;margin-bottom:12px}
  .tab{flex:1;padding:10px;border:1px solid #334155;border-radius:10px;background:#1e293b;
       color:#94a3b8;font-weight:600;cursor:pointer;font-size:.95rem}
  .tab.active{background:#0284c7;border-color:#38bdf8;color:#fff}
  .card{background:#1e293b;border:1px solid #334155;border-radius:14px;padding:18px;
        box-shadow:0 10px 28px rgba(0,0,0,.35)}
  .hidden{display:none}
  h1{margin:0 0 6px;font-size:1.18rem}
  p{margin:0 0 12px;color:#94a3b8;font-size:.88rem;line-height:1.45}
  textarea{width:100%;height:260px;padding:12px;border:1px solid #475569;border-radius:10px;
           background:#020617;color:#e2e8f0;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
           font-size:.84rem;line-height:1.45;resize:vertical;tab-size:2}
  .row{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;align-items:center}
  button{padding:9px 13px;border:0;border-radius:9px;background:#0284c7;color:#fff;
         font-weight:600;font-size:.86rem;cursor:pointer}
  button.sec{background:#334155;color:#e2e8f0}
  button.ok{background:#16a34a}
  button.warn{background:#b91c1c}
  button:disabled{opacity:.5;cursor:not-allowed}
  select{padding:8px 10px;border-radius:8px;border:1px solid #475569;background:#0f172a;
         color:#f1f5f9;font-size:.85rem}
  .msg{margin-top:10px;padding:9px 12px;border-radius:8px;background:#0f172a;
       font-size:.85rem;color:#cbd5e1;min-height:1.4em;white-space:pre-wrap}
  .msg.err{color:#fca5a5;border:1px solid #7f1d1d}
  .msg.good{color:#86efac;border:1px solid #14532d}
  .ref{margin-top:12px;padding:10px 12px;border-radius:10px;background:#0f172a;
       font-size:.8rem;color:#94a3b8;line-height:1.5}
  code{background:#1e293b;color:#7dd3fc;padding:1px 5px;border-radius:4px;font-size:.8rem}
  input[type=file]{width:100%;padding:12px;border:1px dashed #475569;border-radius:10px;
                   background:#0f172a;color:#e2e8f0;margin-bottom:12px}
  .bar{height:10px;background:#334155;border-radius:999px;overflow:hidden;margin-top:12px}
  .fill{height:100%;width:0;background:#22c55e;transition:width .15s}
</style>
</head>
<body>
<div class="wrap">
  <div class="tabs">
    <button id="tJs" class="tab active" onclick="showTab('js')">Animations JS (direct)</button>
    <button id="tOta" class="tab" onclick="showTab('ota')">Firmware OTA (.bin)</button>
  </div>

  <div id="pJs" class="card">
    <h1>&Eacute;diteur JavaScript &mdash; Matrice 16&times;16</h1>
    <p>&Eacute;cris tes animations en JS (moteur Elk) et teste-les en direct sur le scoreboard, sans recompiler.
       Les fonctions non d&eacute;finies gardent l&rsquo;animation C++ par d&eacute;faut.</p>
    <div class="row" style="margin-top:0;margin-bottom:8px">
      <span style="font-size:.8rem;color:#94a3b8">Exemples :</span>
      <button class="sec" onclick="loadPreset(0)">Victoire arc-en-ciel</button>
      <button class="sec" onclick="loadPreset(1)">D&eacute;marrage n&eacute;on</button>
      <button class="sec" onclick="loadPreset(2)">Chgt c&ocirc;t&eacute; vague</button>
      <button class="sec" onclick="loadPreset(3)">Plasma (d&eacute;mo)</button>
    </div>
    <textarea id="code" spellcheck="false"></textarea>
    <div class="row">
      <select id="hook">
        <option value="auto">Hook : auto</option>
        <option value="startup">onStartup(t)</option>
        <option value="sideswap">onSideSwap(t, left)</option>
        <option value="victory">onVictory(t, winner)</option>
        <option value="demo">onDemo(t)</option>
      </select>
      <button onclick="testJs()">Tester sur la matrice (4 s)</button>
      <button class="ok" onclick="saveJs()">Sauvegarder</button>
      <button class="warn" onclick="resetJs()">C++ par d&eacute;faut</button>
      <button class="sec" onclick="reboot()">Red&eacute;marrer</button>
    </div>
    <div id="jsMsg" class="msg">Chargement du script actuel...</div>
    <div class="ref">
      <b>Hooks :</b> <code>let onStartup = function(t){...};</code> &middot;
      <code>let onSideSwap = function(t, left){...};</code> &middot;
      <code>let onVictory = function(t, winner){...};</code> &middot;
      <code>let onDemo = function(t){...};</code><br>
      <b>Fonctions :</b> <code>clear()</code>, <code>pixel(x,y,r,g,b)</code>,
      <code>hsv(x,y,h,s,v)</code>, <code>rect(x,y,w,h,r,g,b)</code>,
      <code>line(x0,y0,x1,y1,r,g,b)</code>, <code>sin(deg)</code>, <code>cos(deg)</code>,
      <code>abs(x)</code>, <code>floor(x)</code>, <code>min(a,b)</code>, <code>max(a,b)</code><br>
      <b>Syntaxe Elk :</b> utilise <code>let</code>, <code>===</code>/<code>!==</code>,
      <code>for(...)</code> et des points-virgules <code>;</code> (pas de <code>const</code>, <code>while</code> ni tableaux).
    </div>
  </div>

  <div id="pOta" class="card hidden">
    <h1>Mise &agrave; jour Firmware OTA</h1>
    <p>S&eacute;lectionne le fichier <code>firmware.bin</code> g&eacute;n&eacute;r&eacute; par PlatformIO
       (<code>.pio/build/esp32-c3/firmware.bin</code>).</p>
    <input id="file" type="file" accept=".bin">
    <button id="btn" style="width:100%" onclick="upload()">Installer le firmware</button>
    <div class="bar"><div id="fill" class="fill"></div></div>
    <div id="status" class="msg"></div>
  </div>
</div>
<script>
const PRESETS = [
`// Victoire : spirale arc-en-ciel + cadre couleur vainqueur
let onVictory = function(t, winner) {
  clear();
  let r = winner === 0 ? 255 : 20;
  let b = winner === 0 ? 20 : 255;
  for (let y = 0; y < 16; y++) {
    for (let x = 0; x < 16; x++) {
      if (x === 0 || x === 15 || y === 0 || y === 15) {
        pixel(x, y, r, 30, b);
      } else {
        let h = (x * 16 + y * 16 + t / 4) % 360;
        hsv(x, y, h, 255, 190);
      }
    }
  }
};`,
`// Demarrage : onde neon + filet central
let onStartup = function(t) {
  clear();
  let cx = floor((t * 16) / 2800);
  for (let y = 0; y < 16; y++) {
    let x = floor(7.5 + sin(t / 3 + y * 24) * 6);
    hsv(x, y, (t / 5 + y * 20) % 360, 255, 240);
    if (y % 2 === 0) pixel(7, y, 40, 40, 40);
  }
  rect(0, 0, min(16, cx), 1, 255, 20, 20);
  rect(max(0, 16 - cx), 15, min(16, cx), 1, 20, 20, 255);
};`,
`// Changement de cote : double vague rouge/bleu
let onSideSwap = function(t, left) {
  clear();
  let pos = floor((t * 16) / 900);
  let rTop = left === 0 ? 20 : 255;
  let bTop = left === 0 ? 255 : 20;
  let rBot = left === 0 ? 255 : 20;
  let bBot = left === 0 ? 20 : 255;
  rect(0, 2, pos, 4, rTop, 16, bTop);
  rect(16 - pos, 10, pos, 4, rBot, 16, bBot);
};`,
`// Demo libre : plasma arc-en-ciel
let onDemo = function(t) {
  clear();
  for (let y = 0; y < 16; y++) {
    for (let x = 0; x < 16; x++) {
      let v = sin(x * 24 + t / 4) + cos(y * 24 - t / 5);
      let h = (v * 90 + t / 6 + 360) % 360;
      hsv(x, y, h, 255, 200);
    }
  }
};`
];

function showTab(id){
  document.getElementById('pJs').classList.toggle('hidden', id!=='js');
  document.getElementById('pOta').classList.toggle('hidden', id!=='ota');
  document.getElementById('tJs').classList.toggle('active', id==='js');
  document.getElementById('tOta').classList.toggle('active', id==='ota');
}
function setMsg(text, cls){
  let el=document.getElementById('jsMsg');
  el.textContent=text;
  el.className='msg'+(cls?' '+cls:'');
}
function loadPreset(i){
  document.getElementById('code').value=PRESETS[i];
  setMsg('Exemple charg\u00e9 \u2014 clique sur "Tester" ou "Sauvegarder".','');
}
async function postText(url, body){
  let r=await fetch(url,{method:'POST',headers:{'Content-Type':'text/plain'},body:body||''});
  return {ok:r.ok,text:await r.text()};
}
async function testJs(){
  setMsg('Envoi et test en direct...','');
  let hook=document.getElementById('hook').value;
  let r=await postText('/js/test?hook='+encodeURIComponent(hook),document.getElementById('code').value);
  setMsg(r.text, r.ok?'good':'err');
}
async function saveJs(){
  setMsg('Validation et sauvegarde...','');
  let r=await postText('/js/save',document.getElementById('code').value);
  setMsg(r.text, r.ok?'good':'err');
}
async function resetJs(){
  let r=await postText('/js/reset','');
  document.getElementById('code').value=PRESETS[0];
  setMsg(r.text, r.ok?'good':'err');
}
async function reboot(){
  await postText('/reboot','');
  setMsg('Red\u00e9marrage du scoreboard en mode match...','good');
}
fetch('/js/code').then(r=>r.text()).then(t=>{
  if(t.trim().length){
    document.getElementById('code').value=t;
    setMsg('Script sauvegard\u00e9 charg\u00e9 depuis la flash.','good');
  }else{
    document.getElementById('code').value=PRESETS[0];
    setMsg('Aucun script personnalis\u00e9 en flash (animations C++ actives). Exemple pr\u00eat \u00e0 tester !','');
  }
}).catch(()=>setMsg('Impossible de lire le script actuel.','err'));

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

inline String jsHooksSummary(const JsAnimEngine &jsEngine) {
    String s = "Hooks actifs : ";
    bool any = false;
    if (jsEngine.hasStartup) { s += "onStartup "; any = true; }
    if (jsEngine.hasSideSwap) { s += "onSideSwap "; any = true; }
    if (jsEngine.hasVictory) { s += "onVictory "; any = true; }
    if (jsEngine.hasDemo) { s += "onDemo "; any = true; }
    if (!any) s += "aucun (C++ par defaut)";
    return s;
}

inline void runOtaMode(Scoreboard &scoreboard, FrameBuffer<16> &ledBuffer, Buzzer &buzzer,
                       JsAnimEngine &jsEngine) {
    Serial.println("Entering OTA & JS Editor mode");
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
    bool rebootRequested = false;
    String errorMsg;

    // Live JS preview state (plays on the 16x16 matrix for 4 s after clicking "Tester")
    enum PreviewHook { PREV_NONE, PREV_STARTUP, PREV_SIDESWAP, PREV_VICTORY, PREV_DEMO };
    PreviewHook previewHook = PREV_NONE;
    uint32_t previewStartMs = 0;
    const uint32_t PREVIEW_MS = 4000;

    auto pickPreviewHook = [&](const String &req) -> PreviewHook {
        if (req == "startup" && jsEngine.hasStartup) return PREV_STARTUP;
        if (req == "sideswap" && jsEngine.hasSideSwap) return PREV_SIDESWAP;
        if (req == "victory" && jsEngine.hasVictory) return PREV_VICTORY;
        if (req == "demo" && jsEngine.hasDemo) return PREV_DEMO;
        if (jsEngine.hasDemo) return PREV_DEMO;
        if (jsEngine.hasVictory) return PREV_VICTORY;
        if (jsEngine.hasStartup) return PREV_STARTUP;
        if (jsEngine.hasSideSwap) return PREV_SIDESWAP;
        return PREV_NONE;
    };

    server.on("/", HTTP_GET, [&]() { server.send_P(200, "text/html", OTA_INDEX_HTML); });

    server.on("/js/code", HTTP_GET, [&]() {
        server.send(200, "text/plain", jsEngine.loaded() ? String(jsEngine.script()) : String(""));
    });

    server.on("/js/test", HTTP_POST, [&]() {
        String body = server.arg("plain");
        if (!jsEngine.loadScript(body.c_str(), body.length(), true)) {
            server.send(400, "text/plain", String("Erreur JS : ") + jsEngine.error());
            return;
        }
        String req = server.hasArg("hook") ? server.arg("hook") : String("auto");
        previewHook = pickPreviewHook(req);
        previewStartMs = millis();
        buzzer.play(SoundEffect::Brightness, previewStartMs);
        if (previewHook == PREV_NONE) {
            server.send(200, "text/plain",
                        "Script valide, mais aucun hook (onStartup/onSideSwap/onVictory/onDemo) detecte.");
        } else {
            server.send(200, "text/plain",
                        String("Apercu en cours sur la matrice (4 s) ! ") + jsHooksSummary(jsEngine));
        }
    });

    server.on("/js/save", HTTP_POST, [&]() {
        String body = server.arg("plain");
        if (!jsEngine.loadScript(body.c_str(), body.length(), true)) {
            server.send(400, "text/plain", String("Erreur JS (non sauvegarde) : ") + jsEngine.error());
            return;
        }
        if (!saveJsToFlash(body.c_str(), body.length())) {
            server.send(500, "text/plain", "Erreur d'ecriture LittleFS.");
            return;
        }
        previewHook = pickPreviewHook("auto");
        previewStartMs = millis();
        buzzer.play(SoundEffect::OtaDone, previewStartMs);
        server.send(200, "text/plain",
                    String("Sauvegarde OK ! ") + jsHooksSummary(jsEngine));
    });

    server.on("/js/reset", HTTP_POST, [&]() {
        deleteJsFromFlash();
        jsEngine.clearScript();
        previewHook = PREV_NONE;
        buzzer.play(SoundEffect::Reset, millis());
        server.send(200, "text/plain", "Script supprime : animations C++ par defaut retablies.");
    });

    server.on("/reboot", HTTP_POST, [&]() {
        server.sendHeader("Connection", "close");
        server.send(200, "text/plain", "OK");
        rebootRequested = true;
    });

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
                previewHook = PREV_NONE;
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

        if (rebootRequested) {
            delay(250);
            ESP.restart();
        }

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

        if (previewHook != PREV_NONE && (now - previewStartMs) < PREVIEW_MS) {
            uint32_t el = now - previewStartMs;
            bool ok = false;
            switch (previewHook) {
                case PREV_STARTUP:
                    ok = jsEngine.renderStartup(ledBuffer, el % ANIM_STARTUP_MS);
                    break;
                case PREV_SIDESWAP:
                    ok = jsEngine.renderSideSwap(ledBuffer, el % ANIM_SIDE_SWAP_MS,
                                                 (el / ANIM_SIDE_SWAP_MS) & 1);
                    break;
                case PREV_VICTORY:
                    ok = jsEngine.renderVictory(ledBuffer, el % ANIM_VICTORY_MS, 0);
                    break;
                case PREV_DEMO:
                    ok = jsEngine.renderDemo(ledBuffer, el);
                    break;
                case PREV_NONE:
                    break;
            }
            if (!ok) previewHook = PREV_NONE;
        } else {
            previewHook = PREV_NONE;
            drawOtaScreen(ledBuffer, now, -1, otaError);
        }

        scoreboard.draw(ledBuffer.nextBuffer);
        FastLED.delay(30);
    }
}

#endif  // defined(ESP32)

#endif
