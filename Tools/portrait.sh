#!/bin/bash
# Studio pictures of playable classes in the real game. Usage: portrait.sh Class ... Result: Saved/portrait_<Class>.jpg and Saved/Screenshots/cam_<Class>_*.png
cd "$(dirname "$0")/.."
C=Saved/studio_run_$1.txt; : > $C; for c in "$@"; do cat Saved/studio_$c.txt >> $C; echo >> $C; done; [ -n "$X" ] && { cat Saved/studio_x.txt >> $C; echo >> $C; }; sed -i '/^$/d' $C
for c in "$@"; do rm -f Saved/Screenshots/cam_${c}_*.png; done  # An old picture must never pass for a new one.
MSYS2_ARG_CONV_EXCL="*" MUTE=1 RESX=${RES:-1000} RESY=${RES:-1000} LIMIT=$((300 + 40 * $#)) TAG=portrait_$1 bash Tools/play.sh "-SutureMap=Studio -SutureQuality=3 -SutureCams=C:/Users/famil/souls/$C ${OPT:-}" > Saved/portrait_$1.txt; grep -E "Error|Fatal|Ensure|timeout|missing" Saved/portrait_$1.txt | head -5 | cut -c1-200
[ -n "$X" ] && { mkdir -p Saved/tmp/x; rm -f Saved/tmp/x/*.png; mv Saved/Screenshots/cam_*_x[0-9]*.png Saved/tmp/x/; python Tools/sheet.py Saved/tmp/x.jpg 2 700 Saved/tmp/x/*.png; }
for c in "$@"; do python Tools/sheet.py Saved/portrait_$c.jpg 3 ${W:-720} Saved/Screenshots/cam_${c}_*.png; done
