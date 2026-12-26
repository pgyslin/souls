#!/bin/bash
# Usage: Tools/build.sh [SutureEditor|Suture] [Development|Shipping]
cd "$(dirname "$0")/.."
. Tools/turn.sh; take build
mkdir -p Saved
"/c/Program Files/Epic Games/UE_5.9/Engine/Build/BatchFiles/Build.bat" ${1:-SutureEditor} Win64 ${2:-Development} "C:/Users/famil/souls/Suture.uproject" -waitmutex ${JOBS:+-MaxParallelActions=$JOBS} -NoHotReloadFromIDE > Saved/build${TAG}.log 2>&1
grep -E "error|Error|Result:|Unable|Total exec" Saved/build${TAG}.log | sort -u | cut -c1-330 | head -${LINES_MAX:-60}
