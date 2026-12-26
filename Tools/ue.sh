#!/bin/bash
# Runs a Python script in a headless Unreal editor. Usage: Tools/ue.sh Tools/script.py [args]
cd "$(dirname "$0")/.."
. Tools/turn.sh; take import
S="$1"; shift
# RENDER=1 keeps the renderer, which material compilation needs.
RHI=-nullrhi; [ -n "$RENDER" ] && RHI=-AllowCommandletRendering
L="Saved/ue_$(basename "$S" .py)${TAG}.log"
MSYS2_ARG_CONV_EXCL="*" "/c/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:/Users/famil/souls/Suture.uproject" -run=pythonscript "-script=C:/Users/famil/souls/$S $*" $RHI -nosound -unattended -nopause -nosplash -DisablePlugins=ModelContextProtocol,AllToolsets -stdout -FullStdOutLogOutput > "$L" 2>&1
grep -E "@@|Error:|Fatal|Traceback|Success -|Failure -" "$L" | sed -E "s/^\[[^]]*\]\[[ 0-9]*\]//" | awk "!s[\$0]++" | cut -c1-300 | tail -${N:-50}
