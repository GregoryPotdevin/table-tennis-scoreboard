#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -o "$out/t" test_panel.cpp && "$out/t"
