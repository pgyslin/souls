#!/bin/bash
# Plays a click and key script in the real menus. Usage: script.sh tag script.txt seconds [options]
cd "$(dirname "$0")/.."; T=$1; S=$2; L=$3; shift 3
ENG="/c/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe"; export MSYS2_ARG_CONV_EXCL="*"
A=(-abslog="C:/Users/famil/souls/Saved/TestLogs/$T.log" -unattended -nosplash -nosound -DisablePlugins=ModelContextProtocol,AllToolsets -SutureSlot=$T -SutureScript=C:/Users/famil/souls/$S -windowed -ResX=${RESX:-1280} -ResY=${RESY:-720})
if [ -n "$EXE" ]; then timeout $L "$EXE" "${A[@]}" "$@" > /dev/null 2>&1; else timeout $L "$ENG" C:/Users/famil/souls/Suture.uproject -game "${A[@]}" "$@" > /dev/null 2>&1; fi
grep -aE "\[SCRIPT\]|\[JOIN\]|LogSuture: Error|Fatal" "Saved/TestLogs/$T.log" | sed 's/.*Display: //' | grep -vE "\] (wait|shot|up)"
