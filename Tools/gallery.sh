#!/bin/bash
# Pictures of the enemies in the game: front, back and first attack. Usage: gallery.sh [enemy ...]. Sheet: Saved/gallery.jpg. Two games run side by side.
cd "$(dirname "$0")/.."
ALL=(${@:-Husk Soldat Arbaletrier Brute Veteran Aldric Drone Tisseuse Molosse Meneuse Vharn Matriarche Osric Ouroth}); H=$(( (${#ALL[@]}+1)/2 ))
run() { local L=$(IFS=,; echo "${*:2}"); [ -z "$L" ] && return; MUTE=1 RESX=960 RESY=720 LIMIT=${LIMIT:-200} TAG=gal$1 bash Tools/play.sh "-SutureMap=ValCousu -UseFixedTimeStep -FPS=30 -SutureGallery=$L" > Saved/gal$1.txt 2>&1; grep -E "Error|Fatal|Ensure|missing|timeout" Saved/gal$1.txt | head -${N:-8}; }
run 1 "${ALL[@]:0:H}" & sleep 3; run 2 "${ALL[@]:H}" & wait
F=(); for c in ${ALL[@]}; do for i in 0 1 2; do f=Saved/Screenshots/foe_${c}_$i.png; [ -f $f ] && F+=($f) || echo "no $f"; done; done; python Tools/sheet.py Saved/gallery.jpg ${COLS:-6} ${W:-400} "${F[@]}"
