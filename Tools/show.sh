#!/bin/bash
# Pictures of every attack of the classes, at exact times: one row per attack, eight moments. Usage: show.sh [class ...]; VIEW_OWN=1 uses the camera of the player.
# Sheets: Saved/show_<prefix>.jpg. Two games run side by side.
cd "$(dirname "$0")/.."
ALL=(${@:-Chevalier Guerrier Voleur Pisteur Sorcier Clerc Gunslinger TisseFaille ForgeAme Moissonneur Chronarque}); H=$(( (${#ALL[@]}+1)/2 )); O=${VIEW_OWN:+-SutureShowView=1}; V=${VIEW_OWN:+v}
run() { local L=$(IFS=,; echo "${*:2}"); [ -z "$L" ] && return; MUTE=1 RESX=960 RESY=540 LIMIT=${LIMIT:-240} TAG=show$1 bash Tools/play.sh "-SutureMap=ValCousu -UseFixedTimeStep -FPS=30 -SutureShow=$L $O" > Saved/show$1.txt 2>&1; grep -E "Error|Fatal|Ensure|missing|timeout" Saved/show$1.txt | head -${N:-8}; }
find Saved/Screenshots -name "show${V}_*" -mmin +0 -delete 2>/dev/null
run 1 "${ALL[@]:0:H}" & sleep 3; run 2 "${ALL[@]:H}" & wait
for c in ${ALL[@]}; do p=${c:0:4}; F=(); for a in L1 L2 L3 H A B; do for i in 0 1 2 3 4 5 6 7; do f=Saved/Screenshots/show${V}_${p}_${a}_$i.png; [ -f $f ] && F+=($f) || echo "no $f"; done; done; [ ${#F[@]} -gt 0 ] && python Tools/sheet.py Saved/show${V}_$p.jpg 8 ${W:-480} "${F[@]}"; done
