#!/bin/zsh
# Headless test of the BUILT Mistwright Lite on Blender 5.2, 4.2 and 4.5 (macOS), one Blender at a time, every run
# under the memory guard (tests/bl.sh) in a throwaway user folder whose name has Cyrillic letters and a space.
# The full Mistwright zip (PAID_ZIP, default ../mistwright/dist/mistwright-0.1.3.zip) is installed next to Lite, so
# the coexistence checks run. usage: tests/run_all_versions.sh [out dir] ["52 42 45"]      NOBUILD=1 skips the build
D=${0:A:h}; R=${D:h}
O=${1:-$D/out/run}; [[ $O != /* ]] && O=$PWD/$O
VERS=${2:-"52 42 45"}
mkdir -p $O
[[ -z $NOBUILD ]] && { "$R/build.sh" > $O/build.log 2>&1 || { echo "BUILD FAILED (see $O/build.log)"; exit 1 } }
ZIP=$(ls -t $R/dist/mistwright-lite-*.zip | head -1)
PAID_ZIP=${PAID_ZIP-$R/../mistwright/dist/mistwright-0.1.3.zip}
[[ -n $PAID_ZIP && ! -f $PAID_ZIP ]] && { echo "full version zip not found: $PAID_ZIP"; exit 1 }
echo "ZIP $ZIP  PAID $PAID_ZIP"
blr() { local x; for try in $(seq 1 60); do "$D/bl.sh" "$@"; x=$?; [[ $x == 75 || $x == 137 ]] || return $x; echo "retry (memory guard exit $x)"; sleep 30; done; return $x }
rc=0
for v in ${=VERS}; do
  PROFILE="лайт профиль $v"
  rm -rf "$D/profiles/$PROFILE"
  blr $v "$PROFILE" --command extension install-file -r user_default -e "$ZIP" > $O/$v-install.log 2>&1
  echo "BLENDER $v install exit $?"
  if [[ -n $PAID_ZIP ]]; then
    blr $v "$PROFILE" --command extension install-file -r user_default -e "$PAID_ZIP" >> $O/$v-install.log 2>&1
    echo "BLENDER $v full version install exit $?"
  fi
  blr $v "$PROFILE" --python "$D/test_lite.py" -- $O/$v > $O/$v.log 2>&1; x=$?
  line=$(grep "^CASE " $O/$v.log | tail -1)
  [[ -z $line ]] && line="CASE lite $v CRASH (blender exit $x, see $O/$v.log)"
  echo "$line"
  [[ $line == *PASS* ]] || rc=1
  grep -E "^CHECK.* FAIL|^NUMBERS|Traceback|MEMGUARD" $O/$v.log
done
exit $rc
