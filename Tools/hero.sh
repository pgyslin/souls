#!/bin/bash
# Playable characters from the workshop to the studio pictures. Usage: Tools/hero.sh Class ... ; NOBL=1 skips Blender, LOOKS=1 only redoes the materials, OPTS passes options to ue_hero.py.
cd "$(dirname "$0")/.."
if [ -z "$NOBL$LOOKS" ]; then
  P=(); for c in "$@"; do TAG=_$c bash Tools/bl.sh Tools/blender/heroes.py $c --export ${BLOPT} > Saved/hero_$c.txt & P+=($!); ((${#P[@]} % 3 == 0)) && wait ${P[-1]}; done
  TAG=_$1 bash Tools/bl.sh Tools/blender/arsenal.py "$@" > Saved/arms_$1.txt & P+=($!); wait "${P[@]}"
  cat Saved/arms_$1.txt $(printf 'Saved/hero_%s.txt ' "$@") | grep -E "exit 1|Error|parts=|exported" | grep -v "cycles  "
fi
[ -z "$LOOKS" ] && for c in "$@"; do rm -f Content/Meshes/Characters/SK_$c.uasset; done  # Made again by the import: an old one would rebuild its levels of detail.
RENDER=1 bash Tools/ue.sh Tools/ue_hero.py "$@" ${LOOKS:+--looks} $OPTS | grep -vE "AssetCheck|MCP"
RES=${RES:-1200} bash Tools/portrait.sh "$@" | grep -vE "HttpListener|ModelContext"
