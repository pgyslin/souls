#!/bin/bash
# Rebuilds the shaders and the map after a change of look. Usage: refresh.sh [nomat] [menu]
cd "$(dirname "$0")/.."
[ "$1" = nomat ] && shift || RENDER=1 bash Tools/ue.sh Tools/ue_materials.py
RENDER=1 N=12 bash Tools/ue.sh Tools/ue_world.py "$@"
