#!/bin/bash
# Brings the C++ files of one author into the game, builds, and puts the old files back when the build fails. The game always compiles for the others.
# Usage: stage.sh <author>. Files are read in Saved/Agents/<author>/src and go to Source/Suture under the same name.
cd "$(dirname "$0")/.."
. Tools/turn.sh; take build
A=$1; B=Saved/Agents/$A/before_$(date +%H%M%S); mkdir -p "$B"; NEW=()
for f in Saved/Agents/$A/src/*; do n=$(basename "$f"); [ -f "Source/Suture/$n" ] && cp -p "Source/Suture/$n" "$B/" || NEW+=("$n"); cmp -s "$f" "Source/Suture/$n" || cp "$f" "Source/Suture/$n"; done
JOBS=${JOBS:-4} TAG=_$A bash Tools/build.sh SutureEditor | tee "$B/result"
grep -q "Result: Succeeded" "$B/result" && { echo "in the game"; exit 0; }
for n in "${NEW[@]}"; do mv "Source/Suture/$n" "$B/$n.refused"; done
for f in "$B"/Suture*; do case "$f" in *.refused) ;; *) [ -f "$f" ] && { cp "$f" Source/Suture/; touch "Source/Suture/$(basename "$f")"; } ;; esac; done
echo "BUILD FAILED: old files are back, log in Saved/build_$A.log"; exit 1
