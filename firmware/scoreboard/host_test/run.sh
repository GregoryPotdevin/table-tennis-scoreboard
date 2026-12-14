#!/bin/sh
# Builds and runs the game and screen tests on a computer (no board needed).
set -e
cd "$(dirname "$0")"
g++ -std=c++17 -Wall -Wextra -Istub -I../include test_game.cpp ../src/font.cpp -o /tmp/tt_test
/tmp/tt_test
