#!/bin/bash
# Writes the tables from make_data.py and Tools/bosses, then brings them into Unreal, in one turn.
cd "$(dirname "$0")/.."
. Tools/turn.sh; take import
python Tools/make_data.py && N=${N:-12} bash Tools/ue.sh Tools/ue_import_data.py | grep -vE "AssetCheck|MCP"
