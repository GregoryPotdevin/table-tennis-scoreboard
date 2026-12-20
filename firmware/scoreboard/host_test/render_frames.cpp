// Renders the firmware's own screens and animations to JSON frames for the project page (docs/anim.json):
//   g++ -std=gnu++11 -Istub -I../include render_frames.cpp ../src/font.cpp -o /tmp/frames && /tmp/frames > ../../../docs/anim.json
#include <cstdio>
#include <string>
#include <vector>
#include <map>
#include "animations.h"
#include "led_screen.h"
#include "tt_game.h"

static std::vector<uint32_t> pal;
static std::map<uint32_t,int> palIx;
static const char *B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
struct Seq { std::string id, name; std::vector<std::string> f; std::vector<int> d; };
static std::vector<Seq> seqs;

static std::string enc(FrameBuffer<16> &b) {
    std::string s;
    for (int i = 0; i < 256; i++) {
        Color c = b.nextBuffer[i];
        uint32_t k = (c.r << 16) | (c.g << 8) | c.b;
        auto it = palIx.find(k);
        int ix;
        if (it == palIx.end()) { ix = pal.size(); pal.push_back(k); palIx[k] = ix; } else ix = it->second;
        s += B64[ix / 64]; s += B64[ix % 64];
    }
    return s;
}
static void push(Seq &q, FrameBuffer<16> &b, int ms) {
    std::string e = enc(b);
    if (!q.f.empty() && q.f.back() == e) q.d.back() += ms; else { q.f.push_back(e); q.d.push_back(ms); }
}
static const int DT = 40;

static void score(FrameBuffer<16> &b, TTGame &g) { drawLedScreen(b, g, g.currentSet, -1, false); }

int main() {
    FrameBuffer<16> b; b.init();
    TTGame g;
    for (int i = 0; i < 11; i++) g.addPoint(0);          // set 1 to red
    for (int i = 0; i < 7; i++) g.addPoint(i % 3 ? 1 : 0); // 2-5 ... in set 2
    for (int i = 0; i < 3; i++) g.addPoint(0);
    { Seq q{"startup","Démarrage"}; for (int t = 0; t < (int)ANIM_STARTUP_MS; t += DT) { renderStartupAnim(b, t); push(q, b, DT); } seqs.push_back(q); }
    { Seq q{"score","Score (le trait en bas indique qui sert)"}; score(b, g); push(q, b, 1500); seqs.push_back(q); }
    { Seq q{"swap","Changement de côté"}; for (int t = 0; t < (int)ANIM_SIDE_SWAP_MS; t += DT) { renderSideSwapAnim(b, t, 1); push(q, b, DT); }
      score(b, g); push(q, b, 600); seqs.push_back(q); }
    for (int w = 0; w < 2; w++) { Seq q{w ? "win1" : "win0", w ? "Victoire bleu" : "Victoire rouge"};
      for (int t = 0; t < (int)ANIM_VICTORY_MS; t += DT) { renderVictoryAnim(b, t, w); push(q, b, DT); } seqs.push_back(q); }
    { Seq q{"rside","Côté d'une télécommande (posée dans l'autre baie)"};
      for (int t = 0; t < (int)ANIM_REMOTE_SIDE_MS; t += DT) { renderRemoteSideAnim(b, t, SIDE_RIGHT | (1 << 1)); push(q, b, DT); }
      score(b, g); push(q, b, 600); seqs.push_back(q); }
    { Seq q{"bright","Luminosité (appui court sur reset : 3 niveaux)"}; for (int l = 0; l < 3; l++) { renderBrightnessOverlay(b, l); push(q, b, ANIM_BRIGHTNESS_MS); } seqs.push_back(q); }
    { Seq q{"son","Son (undo maintenu 2 s : bips et voix, bips seuls, muet)"}; for (int m = 0; m < 3; m++) { renderSoundOverlay(b, m); push(q, b, ANIM_SOUND_MS); } seqs.push_back(q); }
    { Seq q{"reset","Nouveau match (reset maintenu 2 s)"}; for (int t = 0; t <= 2200; t += DT) { score(b, g); drawResetHoldBar(b, t, 2000); push(q, b, DT); }
      TTGame z; score(b, z); push(q, b, 800); seqs.push_back(q); }
    { Seq q{"ota","Mise à jour OTA (reset maintenu au démarrage)"}; uint32_t now = 0;
      for (int t = 0; t < 2000; t += DT, now += DT) { drawOtaScreen(b, now, -1, false); push(q, b, DT); }
      for (int p = 0; p <= 100; p += 2, now += DT) { drawOtaScreen(b, now, p, false); push(q, b, DT); }
      for (int t = 0; t < 800; t += DT, now += DT) { drawOtaScreen(b, now, 100, false); push(q, b, DT); }
      seqs.push_back(q); }
    { Seq q{"otaerr","OTA : échec"}; drawOtaScreen(b, 0, 0, true); push(q, b, 1500); seqs.push_back(q); }

    printf("{\"pal\":[");
    for (size_t i = 0; i < pal.size(); i++) printf("%s\"%06x\"", i ? "," : "", pal[i]);
    printf("],\"seq\":[");
    for (size_t s = 0; s < seqs.size(); s++) {
        printf("%s{\"id\":\"%s\",\"name\":\"%s\",\"d\":[", s ? "," : "", seqs[s].id.c_str(), seqs[s].name.c_str());
        for (size_t i = 0; i < seqs[s].d.size(); i++) printf("%s%d", i ? "," : "", seqs[s].d[i]);
        printf("],\"f\":[");
        for (size_t i = 0; i < seqs[s].f.size(); i++) printf("%s\"%s\"", i ? "," : "", seqs[s].f[i].c_str());
        printf("]}");
    }
    printf("]}\n");
    fprintf(stderr, "palette %zu\n", pal.size());
}
