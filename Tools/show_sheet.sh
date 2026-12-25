#!/bin/bash
# Lays out the pictures of show.sh: one row per attack, chosen moments. Usage: show_sheet.sh "Chev Guer" "1 2 3 5" [width] ; output Saved/show.jpg
cd "$(dirname "$0")/.."; F=(); T=($2)
for c in $1; do for a in ${SLOTS:-L1 L2 L3 H A B}; do for i in ${T[@]}; do F+=(Saved/Screenshots/show${V}_${c}_${a}_$i.png); done; done; done
python Tools/sheet.py Saved/show${OUT}.jpg ${COLS:-${#T[@]}} ${3:-480} "${F[@]}"
