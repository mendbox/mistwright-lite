#!/bin/zsh
# Real GUI smoke run of the BUILT zip: a Blender window without keyboard focus, simulated mouse events only, a
# throwaway profile, screenshots in gui-test/shots/. Blender quits by itself (GUI_KEEP=1 keeps it open).
# usage: gui-test/run_gui.sh [plan.py] [42|45|52]
# Rules: ONE Blender at a time on this Mac (tests/bl.sh waits), every Blender under memguard 6.
G=${0:A:h}; R=${G:h}; PLAN=${1:-$G/plan_smoke.py}; V=${2:-52}
ZIP=$(ls -t $R/dist/mistwright-lite-*.zip | head -1)
PROFILE="gui $V"
rm -rf "$R/tests/profiles/$PROFILE"; mkdir -p $G/shots
"$R/tests/bl.sh" $V "$PROFILE" --command extension install-file -r user_default -e "$ZIP" > $G/install$V.log 2>&1 \
  || { echo "install failed"; cat $G/install$V.log; exit 1 }
"$R/tests/bl.sh" $V "$PROFILE" --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath=r'$G/start$V.blend')" > $G/start$V.log 2>&1
GUI_PLAN="$PLAN" BL_GUI=1 "$R/tests/bl.sh" $V "$PROFILE" --enable-event-simulate --no-window-focus -p 0 0 1500 950 \
  "$G/start$V.blend" --python "$G/gui_driver.py" > $G/run$V.log 2>&1
echo "blender exit $?"
grep -E "ROW|PLAN|Traceback|Error|MEMGUARD" $G/run$V.log
