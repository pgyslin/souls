#!/bin/bash
# Takes the look-out captures of a map and lays them out. Usage: look.sh name map cams.txt [columns width]
cd "$(dirname "$0")/.."
MSYS2_ARG_CONV_EXCL="*" MUTE=1 RESX=1920 RESY=1080 LIMIT=${LIMIT:-110} TAG=$1 bash Tools/play.sh "-SutureMap=$2 -SutureCams=C:/Users/famil/souls/$3" > Saved/look_$1.txt
grep -v "CAM" Saved/look_$1.txt | tail -${N:-6} | cut -c1-250; grep CAM Saved/look_$1.txt | awk '{printf "%s %s, ", $2, $3}'; echo
python Tools/sheet.py Saved/look_$1.jpg ${4:-3} ${5:-640} $(awk '{print "Saved/Screenshots/cam_"$1".png"}' $3)
