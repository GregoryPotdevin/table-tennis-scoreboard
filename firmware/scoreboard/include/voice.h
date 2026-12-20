#ifndef VOICE_H
#define VOICE_H

// Optional spoken score through a DFPlayer Mini (MP3-TF-16P) and a small speaker.
//   C3 Mini TX (GPIO 21) -> 1 k -> DFPlayer RX, C3 Mini RX (GPIO 20) <- DFPlayer TX,
//   DFPlayer VCC on 5 V, GND, speaker on SPK1 / SPK2.
// The microSD card holds the clips in folders 01 and 10-30 (see voice/README.md). Without the module
// (or without the card) the scoreboard never hears back from it and stays silent: nothing
// else changes.
//
// What is said:
//   - after a point: the score, the server's first ("sept, cinq", "un partout": one clip), then "balle de manche" or
//     "balle de match", and "changement de côté" in the deciding set at 5 points;
//   - set won: "manche à gauche" (or à droite: the scorer's side), the sets ("deux, un"),
//     then "changement de côté";
//   - match won: "match à gauche" (or à droite) and the sets;
//   - undo: "annulé" and the score; new match: "nouveau match" and the first server's side;
//     server swapped at 0-0: the server's side.

#include <Arduino.h>

#include "tt_game.h"

#define VOICE_MAX_NUMBER 40  // 01/001..041 say 0..40
#define VOICE_PAIR_MAX 20    // 10/001 .. 30/021: a whole score "a, b" in one clip, a and b up to 20
#define VOICE_VOLUME 24      // 0..30

// a clip is its folder << 8 | its file
#define VOICE_CLIP(folder, file) ((uint16_t)((folder) << 8 | (file)))

enum VoiceClip : uint16_t {
    CLIP_NONE = 0,
    // 01/001..041: numbers 0..40 (voiceNumber); 10..30/001..021: scores (voiceScore)
    CLIP_SERVICE_LEFT = VOICE_CLIP(1, 101),
    CLIP_SERVICE_RIGHT = VOICE_CLIP(1, 102),
    CLIP_SET_POINT = VOICE_CLIP(1, 103),
    CLIP_MATCH_POINT = VOICE_CLIP(1, 104),
    CLIP_SET_LEFT = VOICE_CLIP(1, 105),
    CLIP_SET_RIGHT = VOICE_CLIP(1, 106),
    CLIP_MATCH_LEFT = VOICE_CLIP(1, 107),
    CLIP_MATCH_RIGHT = VOICE_CLIP(1, 108),
    CLIP_CHANGE_ENDS = VOICE_CLIP(1, 109),
    CLIP_UNDONE = VOICE_CLIP(1, 110),
    CLIP_NEW_MATCH = VOICE_CLIP(1, 111),
};

#define VOICE_MAX_CLIPS 8

struct VoiceLine {
    uint16_t clips[VOICE_MAX_CLIPS];
    uint8_t count = 0;
    void add(uint16_t c) {
        if (c != CLIP_NONE && count < VOICE_MAX_CLIPS) clips[count++] = c;
    }
};

inline uint16_t voiceNumber(int n) {
    return (n >= 0 && n <= VOICE_MAX_NUMBER) ? VOICE_CLIP(1, n + 1) : (uint16_t)CLIP_NONE;
}

// "a, b" said in one go: no gap between two clips
inline uint16_t voiceScore(int a, int b) {
    return (a >= 0 && b >= 0 && a <= VOICE_PAIR_MAX && b <= VOICE_PAIR_MAX) ? VOICE_CLIP(10 + a, b + 1)
                                                                            : (uint16_t)CLIP_NONE;
}

// the score, the server's points first; two number clips past 20, nothing past VOICE_MAX_NUMBER
inline void voiceAddScore(VoiceLine &line, TTGame &g) {
    int server = g.currentServicePlayer();
    int a = g.playerStates[server].points[g.currentSet];
    int b = g.playerStates[1 - server].points[g.currentSet];
    if (voiceScore(a, b) != CLIP_NONE) {
        line.add(voiceScore(a, b));
    } else if (a <= VOICE_MAX_NUMBER && b <= VOICE_MAX_NUMBER) {
        line.add(voiceNumber(a));
        line.add(voiceNumber(b));
    }
}

// "balle de manche" / "balle de match" when the next point can end the set
inline void voiceAddSetPoint(VoiceLine &line, TTGame &g) {
    if (g.isFinished()) return;
    for (int p = 0; p < 2; p++) {
        int mine = g.playerStates[p].points[g.currentSet];
        int theirs = g.playerStates[1 - p].points[g.currentSet];
        if (mine >= 10 && mine > theirs) {
            line.add(g.playerStates[p].sets == TT_WIN_SETS - 1 ? CLIP_MATCH_POINT : CLIP_SET_POINT);
            return;
        }
    }
}

inline uint16_t voiceServiceClip(TTGame &g) {
    return g.currentServiceSide() == SIDE_LEFT ? CLIP_SERVICE_LEFT : CLIP_SERVICE_RIGHT;
}

// After game.addSidePoint(scorerSide). setWon / matchWon / endsChanged as seen by scorePoint().
inline VoiceLine voiceForPoint(TTGame &g, Side scorerSide, int scorer, bool setWon, bool matchWon,
                               bool endsChanged) {
    VoiceLine line;
    if (matchWon || setWon) {
        line.add(matchWon ? (scorerSide == SIDE_LEFT ? CLIP_MATCH_LEFT : CLIP_MATCH_RIGHT)
                          : (scorerSide == SIDE_LEFT ? CLIP_SET_LEFT : CLIP_SET_RIGHT));
        line.add(voiceScore(g.playerStates[scorer].sets, g.playerStates[1 - scorer].sets));
        if (!matchWon) line.add(CLIP_CHANGE_ENDS);
        return line;
    }
    voiceAddScore(line, g);
    voiceAddSetPoint(line, g);
    if (endsChanged) line.add(CLIP_CHANGE_ENDS);
    return line;
}

inline VoiceLine voiceForUndo(TTGame &g) {
    VoiceLine line;
    line.add(CLIP_UNDONE);
    voiceAddScore(line, g);
    return line;
}

inline VoiceLine voiceForNewMatch(TTGame &g) {
    VoiceLine line;
    line.add(CLIP_NEW_MATCH);
    line.add(voiceServiceClip(g));
    return line;
}

inline VoiceLine voiceForServerSwap(TTGame &g) {
    VoiceLine line;
    line.add(voiceServiceClip(g));
    return line;
}

// ---- DFPlayer serial protocol: 7E FF 06 cmd 00 hi lo sumHi sumLo EF, 9600 baud
#define DF_FRAME_LEN 10
#define DF_CMD_PLAY_FOLDER 0x0F  // param: folder << 8 | file
#define DF_CMD_VOLUME 0x06
#define DF_CMD_STOP 0x16
#define DF_CMD_QUERY_FILES 0x48  // any answer proves the module is there
#define DF_MSG_FINISHED 0x3D     // a file has ended (some clones send it twice)

inline uint16_t dfChecksum(const uint8_t *f) {
    uint16_t sum = 0;
    for (int i = 1; i <= 6; i++) sum += f[i];
    return (uint16_t)(0 - sum);
}

inline void dfFrame(uint8_t cmd, uint16_t param, uint8_t out[DF_FRAME_LEN]) {
    out[0] = 0x7E;
    out[1] = 0xFF;
    out[2] = 0x06;
    out[3] = cmd;
    out[4] = 0x00;
    out[5] = param >> 8;
    out[6] = param & 0xFF;
    uint16_t c = dfChecksum(out);
    out[7] = c >> 8;
    out[8] = c & 0xFF;
    out[9] = 0xEF;
}

// Feed it the bytes the module sends; feed() returns true on each valid frame.
class DfParser {
   public:
    uint8_t cmd = 0;
    uint16_t param = 0;

    bool feed(uint8_t b) {
        if (n == 0 && b != 0x7E) return false;
        buf[n++] = b;
        // some clones leave the checksum out: 7E FF 06 cmd 00 hi lo EF (a checksum's high
        // byte is never EF: the 6 bytes it covers sum to at most 0x5FA)
        bool shortFrame = n == 8 && b == 0xEF;
        if (!shortFrame && n < DF_FRAME_LEN) return false;
        n = 0;
        if (buf[1] != 0xFF) return false;
        if (!shortFrame) {
            if (buf[9] != 0xEF) return false;
            if (((uint16_t)buf[7] << 8 | buf[8]) != dfChecksum(buf)) return false;
        }
        cmd = buf[3];
        param = (uint16_t)buf[5] << 8 | buf[6];
        return true;
    }

   private:
    uint8_t buf[DF_FRAME_LEN] = {};
    uint8_t n = 0;
};

// Plays a line clip after clip: the next one starts when the module says the last one ended,
// or after VOICE_CLIP_MAX_MS if that message never comes. A new line replaces the current one.
#define VOICE_CLIP_MAX_MS 2500
#define VOICE_DOUBLE_END_MS 150  // a second "finished" this soon after a start is the same end

class VoiceQueue {
   public:
    void say(const VoiceLine &l, uint32_t now) {
        line = l;
        index = 0;
        playing = false;
        due = now;
    }

    void onFinished(uint32_t now) {
        if (!playing || now - startedAt < VOICE_DOUBLE_END_MS) return;
        playing = false;
        due = now;
    }

    // the clip to start now, or CLIP_NONE
    uint16_t next(uint32_t now) {
        if (playing && now - startedAt >= VOICE_CLIP_MAX_MS) playing = false;
        if (playing || index >= line.count || (int32_t)(now - due) < 0) return CLIP_NONE;
        playing = true;
        startedAt = now;
        return line.clips[index++];
    }

    bool busy() const { return playing || index < line.count; }

   private:
    VoiceLine line;
    uint8_t index = 0;
    bool playing = false;
    uint32_t startedAt = 0;
    uint32_t due = 0;
};

#if defined(ESP32)
#define PIN_VOICE_TX 21  // to the DFPlayer's RX, through 1 k
#define PIN_VOICE_RX 20  // from the DFPlayer's TX

class Voice {
   public:
    void begin() {
        Serial1.begin(9600, SERIAL_8N1, PIN_VOICE_RX, PIN_VOICE_TX);
        nextProbe = millis() + 1500;  // the module takes 1-3 s to read its card
    }

    bool present() const { return found; }

    void say(const VoiceLine &line, uint32_t now) {
        if (!found || !enabled || line.count == 0) return;
        queue.say(line, now);
    }

    // off: stops what is being said and says nothing more (the sound mode, see sound_mode.h)
    void setEnabled(bool on) {
        enabled = on;
        if (on) return;
        queue.say(VoiceLine(), millis());
        if (found) send(DF_CMD_STOP, 0);
    }

    void update(uint32_t now) {
        while (Serial1.available()) {
            if (!parser.feed(Serial1.read())) continue;
            if (!found) {
                found = true;
                Serial.println("Voice: DFPlayer found");
                send(DF_CMD_VOLUME, VOICE_VOLUME);
            }
            if (parser.cmd == DF_MSG_FINISHED) queue.onFinished(now);
        }
        // look for the module for 10 s after boot: it answers if it is there
        if (!found && probes < 6 && (int32_t)(now - nextProbe) >= 0) {
            send(DF_CMD_QUERY_FILES, 0);
            probes++;
            nextProbe = now + 1500;
        }
        uint16_t clip = queue.next(now);
        if (clip != CLIP_NONE) send(DF_CMD_PLAY_FOLDER, clip);
    }

   private:
    DfParser parser;
    VoiceQueue queue;
    bool found = false;
    bool enabled = true;
    uint8_t probes = 0;
    uint32_t nextProbe = 0;

    void send(uint8_t cmd, uint16_t param) {
        uint8_t f[DF_FRAME_LEN];
        dfFrame(cmd, param, f);
        Serial1.write(f, DF_FRAME_LEN);
    }
};
#endif

#endif
