#ifndef TT_GAME_H
#define TT_GAME_H

#include <Arduino.h>

#define TT_MAX_SETS 5
#define TT_WIN_SETS 3
#define TT_DECIDING_SWITCH 5  // in the deciding set, players change ends when one reaches 5 points
#define TT_HISTORY 255        // points remembered for undo (a 5-set match rarely goes past 150)

struct TTPlayerState {
    byte points[TT_MAX_SETS + 1];
    byte sets;
};

struct TTPlayerCurrentInfo {
    byte sets;
    byte points;
};

enum Side { SIDE_LEFT = 0, SIDE_RIGHT = 1 };

class TTGame {
   private:
    byte history[TT_HISTORY];  // who scored each point, in order: undo replays all but the last
    int historyCount = 0;
    bool historyFull = false;

    void clearScore() {
        for (int p = 0; p < 2; p++) {
            playerStates[p].sets = 0;
            for (int i = 0; i < TT_MAX_SETS + 1; i++) playerStates[p].points[i] = 0;
        }
        currentSet = 0;
    }

    void applyPoint(byte player) {
        playerStates[player].points[currentSet]++;
        if (playerStates[player].points[currentSet] >= 11 &&
            playerStates[player].points[currentSet] -
                    playerStates[1 - player].points[currentSet] >=
                2) {
            playerStates[player].sets++;
            if (!isFinished()) {
                currentSet++;
            }
        }
    }

   public:
    TTPlayerState playerStates[2];
    byte firstServicePlayer;
    byte currentSet = 0;

    TTGame() { reset(); }

    void reset() {
        firstServicePlayer = random(0, 2);
        historyCount = 0;
        historyFull = false;
        clearScore();
    }

    int totalPoints() {
        return playerStates[0].points[currentSet] +
               playerStates[1].points[currentSet];
    }

    // Players change ends after each set, and in the deciding set as soon as
    // one of them reaches 5 points.
    bool endsSwapped(int set) {
        bool swapped = set & 1;
        if (set == TT_MAX_SETS - 1 &&
            (playerStates[0].points[set] >= TT_DECIDING_SWITCH ||
             playerStates[1].points[set] >= TT_DECIDING_SWITCH)) {
            swapped = !swapped;
        }
        return swapped;
    }

    // player (0 or 1) on that side during that set
    int playerForSet(Side side, int set) {
        int leftPlayer = endsSwapped(set) ? 1 : 0;
        return side == SIDE_LEFT ? leftPlayer : 1 - leftPlayer;
    }

    int player(Side side) { return playerForSet(side, currentSet); }

    bool isFinished() {
        return playerStates[0].sets == TT_WIN_SETS ||
               playerStates[1].sets == TT_WIN_SETS;
    }

    TTPlayerCurrentInfo computePlayerCurrentInfo(byte player) {
        int setIndex = currentSet;
        return {playerStates[player].sets,
                playerStates[player].points[setIndex]};
    }

    TTPlayerCurrentInfo playerState(Side side) {
        return computePlayerCurrentInfo(player(side));
    }

    int currentServicePlayer() {
        int firstForSet =
            (currentSet & 1) ? !firstServicePlayer : firstServicePlayer;

        int points = totalPoints();

        // Change every 2 points
        if (points < 20) return ((points / 2) & 1) ? firstForSet : !firstForSet;

        // Change every point
        return (points & 1) ? firstForSet : !firstForSet;
    }

    Side currentServiceSide() {
        return currentServicePlayer() == player(SIDE_LEFT) ? SIDE_LEFT
                                                           : SIDE_RIGHT;
    }

    void addPoint(byte player) {
        if (isFinished()) return;

        if (historyCount < TT_HISTORY) {
            history[historyCount++] = player;
        } else {
            historyFull = true;  // too long to replay: undo stops working
        }
        applyPoint(player);
    }

    void addSidePoint(Side side) { addPoint(player(side)); }

    bool canUndo() { return historyCount > 0 && !historyFull; }

    bool isMatchStart() const { return historyCount == 0 && !historyFull; }

    // At 0-0 in set 1, lets undo switch who serves first.
    bool swapFirstService() {
        if (!isMatchStart()) return false;
        firstServicePlayer = 1 - firstServicePlayer;
        return true;
    }

    int winner() const {
        if (playerStates[0].sets == TT_WIN_SETS) return 0;
        if (playerStates[1].sets == TT_WIN_SETS) return 1;
        return -1;
    }

    // Removes the last point, even if it ended a set or the match.
    bool undo() {
        if (!canUndo()) return false;
        historyCount--;
        clearScore();
        for (int i = 0; i < historyCount; i++) applyPoint(history[i]);
        return true;
    }
};

#endif
