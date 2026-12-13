#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for t in test_app test_decode test_reply; do
    "${CC:-cc}" -std=c11 -O2 -Wall -Wextra -Werror "$t.c" -o "$tmp/$t"
    "$tmp/$t"
done
