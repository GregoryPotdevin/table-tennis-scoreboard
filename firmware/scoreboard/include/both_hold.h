#ifndef BOTH_HOLD_H
#define BOTH_HOLD_H

// Both players' buttons held together: a new match, after a real hold only (pure C++, host-testable).
// Two players pressing at the same time by chance must not lose the match: a shorter overlap does
// nothing, and neither press scores.

#include <stdint.h>

class BothHold {
   public:
    explicit BothHold(uint32_t holdMs) : hold(holdMs) {}

    // both: the two buttons are down; any: at least one is. Returns true once, when held long enough.
    bool update(bool both, bool any, uint32_t now) {
        if (!engaged) {
            if (!both) return false;
            engaged = true;
            counting = true;
            since = now;
            return false;
        }
        if (!any) {
            engaged = false;
            counting = false;
            return false;
        }
        if (!both) counting = false;  // one was let go: wait until both are, then start again
        if (counting && now - since >= hold) {
            counting = false;
            return true;
        }
        return false;
    }

    // from the overlap until both are released: these presses must not score or undo
    bool active() const { return engaged; }

    // how long both have been held, 0 once done or let go
    uint32_t heldMs(uint32_t now) const { return counting ? now - since : 0; }

   private:
    uint32_t hold;
    uint32_t since = 0;
    bool engaged = false;
    bool counting = false;
};

#endif
