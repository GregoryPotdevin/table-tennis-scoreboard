#include <Arduino.h>

#define TT_MAX_SETS 5
#define TT_WIN_SETS 3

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
    int score;
    int tick;

   public:
    TTPlayerState playerStates[2];
    byte firstServicePlayer;
    byte currentSet = 0;

    TTGame() { reset(); }

    void reset() {
        firstServicePlayer = random(0, 2);
        playerStates[0].sets = 0;
        playerStates[1].sets = 0;
        for (int i = 0; i < TT_MAX_SETS + 1; i++) {
            playerStates[0].points[i] = 0;
            playerStates[1].points[i] = 0;
        }
        currentSet = 0;
    }

    int totalPoints() {
        return playerStates[0].points[currentSet] +
               playerStates[1].points[currentSet];
    }

    int player(Side side) {
        int leftPlayer = currentSet & 1;
        return side == SIDE_LEFT ? leftPlayer : 1 - leftPlayer;
    }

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

    void addSidePoint(Side side) { addPoint(player(side)); }
};
