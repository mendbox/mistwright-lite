#!/bin/zsh
# Run ONE Blender of a given version under the memory guard, with a THROWAWAY user folder.
# usage: bl.sh <42|45|52> <profile name> <blender args...>
# The user folder is tests/profiles/<profile name> (config, scripts, extensions): the owner's real Blender
# configuration is never read or written.
# Rules of this machine: one Blender at a time (waits while any other Blender runs), every run under
# memguard.sh 6. Exit 75 = the guard refused to start (memory pressure), 137 = killed by the guard: the callers retry.
HERE=${0:A:h}
case $1 in
  42) BL=$HOME/Applications/blender-versions/Blender-4.2.23.app/Contents/MacOS/Blender ;;
  45) BL=$HOME/Applications/blender-versions/Blender-4.5.14.app/Contents/MacOS/Blender ;;
  52) BL=/Applications/Blender.app/Contents/MacOS/Blender ;;
  *) echo "version must be 42, 45 or 52" >&2; exit 2 ;;
esac
U="$HERE/profiles/$2"; shift 2
mkdir -p "$U"
export BLENDER_USER_RESOURCES="$U"
export BLENDER_USER_CONFIG="$U/config" BLENDER_USER_SCRIPTS="$U/scripts" BLENDER_USER_EXTENSIONS="$U/extensions" BLENDER_USER_DATAFILES="$U/datafiles"
GUARD=${MEMGUARD:-$HOME/Projects/ai3d-gen/memguard.sh}
n=0
while pgrep -x Blender >/dev/null || pgrep -x blender >/dev/null; do
  (( n++ > 720 )) && { echo "bl.sh: another Blender is still running after 60 min, giving up" >&2; exit 76 }
  sleep 5
done
# BL_GUI=1: a real window (gui-test/run_gui.sh); everything else runs in the background
if [[ -n $BL_GUI ]]; then "$GUARD" ${MEMGUARD_GB:-6} "$BL" "$@"; else "$GUARD" ${MEMGUARD_GB:-6} "$BL" -b "$@"; fi
