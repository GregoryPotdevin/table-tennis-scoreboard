#!/bin/sh
# Builds and runs the remote's logic tests on a computer (no board needed).
set -e
cd "$(dirname "$0")"
g++ -std=c++17 -Wall -Wextra -I../include test_logic.cpp -o /tmp/remote_test
/tmp/remote_test
