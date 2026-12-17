#ifndef REMOTE_PAIRING_H
#define REMOTE_PAIRING_H

#include <stdint.h>
#include <string.h>

#include "tt_game.h"

// Pairing without typing MAC addresses: a remote docked in a bay broadcasts its status with the
// bay it is in (left / right, read on a connector pin). The scoreboard learns the remote's MAC
// from it, gives the remote that bay's side, and answers with a pair ack so the remote learns
// the scoreboard's MAC. Both remember it. Dock the remotes in the other bays and they swap
// sides; dock a new remote and it replaces the one that had that side.
static constexpr uint8_t REMOTE_BAY_UNKNOWN = 0;
static constexpr uint8_t REMOTE_BAY_LEFT = 1;
static constexpr uint8_t REMOTE_BAY_RIGHT = 2;

static constexpr uint8_t MSG_TYPE_PAIR_ACK = 3;   // scoreboard -> remote: 3, 'T', 'S'
static constexpr uint8_t PAIR_ACK_MAGIC0 = 'T';
static constexpr uint8_t PAIR_ACK_MAGIC1 = 'S';

struct RemotePairing {
    uint8_t mac[2][6] = {};          // indexed by side
    bool known[2] = {false, false};

    enum Result : uint8_t { NoChange, Swapped, Paired };

    int sideOf(const uint8_t *m) const {
        for (int s = 0; s < 2; s++)
            if (known[s] && memcmp(mac[s], m, 6) == 0) return s;
        return -1;
    }

    // remote m reports it is docked in bay (REMOTE_BAY_*)
    Result onDocked(const uint8_t *m, uint8_t bay) {
        if (bay != REMOTE_BAY_LEFT && bay != REMOTE_BAY_RIGHT) return NoChange;
        int s = bay == REMOTE_BAY_LEFT ? SIDE_LEFT : SIDE_RIGHT;
        int cur = sideOf(m);
        if (cur == s) return NoChange;
        if (cur == 1 - s) {                       // the two remotes swap sides
            uint8_t t[6];
            memcpy(t, mac[0], 6);
            memcpy(mac[0], mac[1], 6);
            memcpy(mac[1], t, 6);
            bool k = known[0];
            known[0] = known[1];
            known[1] = k;
            return Swapped;
        }
        if (known[s] && !known[1 - s]) {          // a new remote: the one there moves to the free side
            memcpy(mac[1 - s], mac[s], 6);
            known[1 - s] = true;
        }
        memcpy(mac[s], m, 6);
        known[s] = true;
        return Paired;
    }

    // 14 bytes for Preferences: 2 x (known, 6-byte MAC), padded
    static constexpr int SAVED_SIZE = 14;
    void save(uint8_t out[SAVED_SIZE]) const {
        for (int s = 0; s < 2; s++) {
            out[s * 7] = known[s] ? 1 : 0;
            memcpy(out + s * 7 + 1, mac[s], 6);
        }
    }
    void load(const uint8_t in[SAVED_SIZE]) {
        for (int s = 0; s < 2; s++) {
            known[s] = in[s * 7] == 1;
            memcpy(mac[s], in + s * 7 + 1, 6);
        }
    }
};

#endif
