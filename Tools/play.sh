#!/bin/bash
# Runs N game instances with test bots and waits for them.
# Usage: PLAYERS=2 VIEW=1 Tools/play.sh "host options" ["client 1 options" "client 2 options" ...]
# VIEW is the number of instances that render; the others run without a window. EXE overrides the program.
cd "$(dirname "$0")/.."
. Tools/turn.sh; take $([ -n "$EXE" ] && echo packaged || echo game)
N=${PLAYERS:-1}; VIEW=${VIEW:-1}; LIMIT=${LIMIT:-240}; TAG=${TAG:-t}
ENG="/c/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe"
PIDS=()
PORT=$((7800 + RANDOM % 900))  # Its own port: two tests at once must not join each other.
for ((i=0;i<N;i++)); do
  O=${@:$((i+1)):1}; [ -z "$O" ] && O=${@:$#:1}
  L="C:/Users/famil/souls/Saved/TestLogs/${TAG}_$i.log"; rm -f "$L" "${L%.log}-backup"*
  A=(-abslog="$L" -unattended -nosplash -DisablePlugins=ModelContextProtocol,AllToolsets -SutureBot -SutureSlot=${TAG}_$i)
  if ((i<VIEW)); then A+=(-windowed -ResX=${RESX:-1280} -ResY=${RESY:-720}); else A+=(-nullrhi -nosound); fi
  [ -n "$MUTE" ] && A+=(-nosound)
  if [ -n "$MENU" ]; then :; elif ((i==0)); then A+=(-SutureHost -port=$PORT); [ -z "$CONTINUE" ] && A+=(-SutureNew); else A+=(-SutureJoin=127.0.0.1:$PORT); fi
  export MSYS2_ARG_CONV_EXCL="*"
  if [ -n "$EXE" ]; then "$EXE" "${A[@]}" $O >/dev/null 2>&1 & else "$ENG" "C:/Users/famil/souls/Suture.uproject" -game "${A[@]}" $O & fi
  PIDS+=($!); ((i==0 && N>1)) && sleep ${LEAD:-14}
done
T=0; while ((T<LIMIT)); do A=0; for P in "${PIDS[@]}"; do kill -0 $P 2>/dev/null && A=1; done; ((A==0)) && break; sleep 2; T=$((T+2)); done
for P in "${PIDS[@]}"; do kill -0 $P 2>/dev/null && { echo "timeout, stopping $P"; kill $P; }; done
for ((i=0;i<N;i++)); do echo "== $i"; grep -E "LogSuture|Error:|Fatal|Ensure|Critical" "Saved/TestLogs/${TAG}_$i.log" | sed -E "s/^\[[^]]*\]\[[ 0-9]*\]//; s/LogSuture: Display: //" | awk '{k=substr($0,1,90)} c[k]++<2' | cut -c1-260 | tail -${LINES_MAX:-45}; done
