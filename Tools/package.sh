#!/bin/bash
# Builds the standalone Windows version in Build/Windows. Usage: package.sh [Development|Shipping]
cd "$(dirname "$0")/.."
# Compiled apart: the step built into BuildCookRun refuses to run while any editor uses Live Coding.
bash Tools/build.sh SutureEditor Development | grep Result; bash Tools/build.sh Suture ${1:-Development} | grep -E "error|Result"
export MSYS2_ARG_CONV_EXCL="*"
"/c/Program Files/Epic Games/UE_5.9/Engine/Build/BatchFiles/RunUAT.bat" BuildCookRun -project=C:/Users/famil/souls/Suture.uproject -noP4 -platform=Win64 -clientconfig=${1:-Development} -cook -stage -pak -iostore -compressed -prereqs -package -archive -archivedirectory=C:/Users/famil/souls/Build -utf8output -unattended -nodebuginfo > Saved/package.txt 2>&1
echo "exit $?"; grep -aE "Error:|BUILD SUCC|BUILD FAIL|error C" Saved/package.txt | sort -u | tail -20 | cut -c1-300; cp Docs/LISEZMOI.txt Build/Windows/; du -sh Build/Windows
