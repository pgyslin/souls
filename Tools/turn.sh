# Sourced by the tools: several people share one computer, so heavy programs wait for their turn.
# take blender | game | packaged | import | build. The packaged game does not disturb builds: one at a time. The turn is given back when the shell that took it ends.
# blender: three at once. game and import: two Unreal programs at once, one of them at most an import. build: alone with Unreal.
# A place is a small file that holds the number of its owner. Only single files are ever removed.
HELD=(); N0=0
_leave() { rm -f "/c/Users/famil/souls/Saved/turns/$1.lock"; }
_try() {  # Name of a place. A place whose owner is gone is free again.
  local f="/c/Users/famil/souls/Saved/turns/$1.lock" p
  if (set -C; echo $$ > "$f") 2>/dev/null; then HELD+=("$1"); return 0; fi
  p=$(cat "$f" 2>/dev/null); [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null && [ "$(cat "$f" 2>/dev/null)" = "$p" ] && _leave "$1"
  return 1
}
_get() { while :; do for s in "$@"; do _try "$s" && return; done; sleep 1.$((RANDOM % 9)); done; }
_drop() { _leave "$1"; local k=(); for s in "${HELD[@]}"; do [ "$s" = "$1" ] || k+=("$s"); done; HELD=("${k[@]}"); }
_free() { local i=0; while [ "$(awk '/MemFree/{print int($2/1024)}' /proc/meminfo)" -lt "$1" ] && ((i++ < 200)); do sleep 3; done; }
take() {
  [ -n "$SUTURE_TURN" ] && return; export SUTURE_TURN=$1; local t=$SECONDS
  trap 'for s in "${HELD[@]}"; do _leave "$s"; done' EXIT; trap 'exit 130' INT TERM
  case $1 in
    blender) _get bl1 bl2 bl3; _free 2500 ;;
    game) _get gate; _get ue1 ue2; _drop gate; _free 3000 ;;
    packaged) _get packaged; _free 3000 ;;
    import) _get gate; _get import; _get ue1 ue2; _drop gate; _free 3000 ;;
    build) _get gate; _get import; _get ue1; _get ue2; _drop gate ;;
  esac
  ((SECONDS - t > 5)) && echo "waited $((SECONDS - t)) s for a turn ($1)"; return 0
}
