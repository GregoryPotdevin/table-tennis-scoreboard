#!/bin/sh
# Builds and runs the game, screen, UX feature and JS engine tests on a computer (no board needed).
set -e
cd "$(dirname "$0")"
g++ -std=c++17 -Wall -Wextra -Istub -I../include test_game.cpp ../src/font.cpp -o /tmp/tt_test
/tmp/tt_test
g++ -std=gnu++11 -Wall -Wextra -Istub -I../include test_features.cpp ../src/font.cpp -o /tmp/tt_features_test
/tmp/tt_features_test
gcc -O2 -I../include -c ../src/elk.c -o /tmp/tt_elk.o
g++ -std=gnu++11 -Wall -Wextra -Istub -I../include test_js.cpp /tmp/tt_elk.o -lm -o /tmp/tt_js_test
/tmp/tt_js_test
