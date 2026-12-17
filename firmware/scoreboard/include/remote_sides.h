#ifndef REMOTE_SIDES_H
#define REMOTE_SIDES_H

#include <stdint.h>

#include "tt_game.h"

// Which remote scores for which side of the table. The two remotes are told apart by their
// MAC address (remote 0 and remote 1); the bay a remote charges in, reported in its status
// message, decides its side: put a remote in the left bay and it becomes the left one.
static constexpr uint8_t REMOTE_BAY_UNKNOWN = 0;
static constexpr uint8_t REMOTE_BAY_LEFT = 1;
static constexpr uint8_t REMOTE_BAY_RIGHT = 2;

struct RemoteSides {
    uint8_t leftRemote = 0;   // the remote (0 or 1) that scores for the left side

    Side sideOf(int remote) const { return remote == leftRemote ? SIDE_LEFT : SIDE_RIGHT; }

    // A remote reports the bay it is docked in. Returns true when the two remotes swap sides.
    bool onDocked(int remote, uint8_t bay) {
        if (remote < 0 || remote > 1) return false;
        if (bay != REMOTE_BAY_LEFT && bay != REMOTE_BAY_RIGHT) return false;
        uint8_t want = (bay == REMOTE_BAY_LEFT) ? (uint8_t)remote : (uint8_t)(1 - remote);
        if (want == leftRemote) return false;
        leftRemote = want;
        return true;
    }
};

#endif
