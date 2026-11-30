#!/usr/bin/env bash
# One-command demo: runs the full analysis and the test-suite.
cd "$(dirname "$0")/.." || exit 1
python3 main.py --demo && python3 -m unittest discover -s tests -v
