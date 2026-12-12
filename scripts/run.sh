#!/usr/bin/env bash
set -x
mkdir -p out
adb install -r -g universal.apk || adb install -r universal.apk
adb shell wm size 720x1560 || true
python3 scripts/demo.py "$1" 2>&1 | tee out/demo.log
