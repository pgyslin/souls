#!/bin/bash
# Rebuilds data, sounds, animations, materials, ground and the main level, one editor run at a time.
cd "$(dirname "$0")/.."
RENDER=1 bash Tools/ue.sh Tools/ue_materials.py --tex=T_grass_medium_01_D --tex=T_fern_02_D --tex=T_shrub_02_D
bash Tools/ue.sh Tools/ue_import_anims.py; bash Tools/ue.sh Tools/ue_import_data.py; bash Tools/ue.sh Tools/ue_import_audio.py
RENDER=1 N=80 bash Tools/ue.sh Tools/ue_import_meshes.py SM_Ground
RENDER=1 bash Tools/ue.sh Tools/ue_world.py
