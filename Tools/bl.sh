#!/bin/bash
# Runs a Python script in headless Blender. Usage: Tools/bl.sh Tools/script.py [args]
cd "$(dirname "$0")/.."
. Tools/turn.sh; take blender
S="$1"; shift
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python-exit-code 1 --python "$S" -- "$@" > "Saved/bl_$(basename "$S" .py)${TAG}.log" 2>&1
echo "exit $?"; grep -E "@@|Error|Traceback|File \""  "Saved/bl_$(basename "$S" .py)${TAG}.log" | grep -v FBXElem | tail -${N:-60}
