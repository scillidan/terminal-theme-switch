#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -m unittest discover -s tests -v
python3 -m compileall -q terminal_theme_switch diagnose.py tests
