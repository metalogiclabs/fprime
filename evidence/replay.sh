#!/usr/bin/env bash
# Run in an empty directory containing evidence/ and two pristine source trees
# base/ (upstream) and fp/ (candidate). Both need the googletest submodule.
set -euo pipefail
test "$(git -C base rev-parse HEAD)" = ea3fc9362f008c31cad5bc398034f5c789ef207c
test "$(git -C fp rev-parse HEAD)" = 4ec5f75f364f59c9507078f8cde046c2c38a9df3
test "$(git -C fp rev-parse HEAD^)" = "$(git -C base rev-parse HEAD)"
git -C fp diff --exit-code HEAD
git -C base diff --exit-code HEAD
git -C base apply ../evidence/regression.patch
git -C base diff --exit-code HEAD -- ':!Svc/Ccsds/CfdpManager/test/ut'
mkdir -p receipts
lean evidence/Minimum.lean | tee receipts/lean.log
! grep -q sorryAx receipts/lean.log || exit 1
python evidence/discover.py | tee receipts/discovery.txt
sysml -validate evidence/Restart.sysml
for c in volatileReuses durableFresh crashBeforeTransmit exhausted; do
    sysml -constraint "Restart::$c" evidence/Restart.sysml
done
for tree in base fp; do
    (cd "$tree"
     fprime-util generate --ut > ../receipts/"$tree"-generate.log
     ninja -j "${JOBS:-4}" -C build-fprime-automatic-native-ut Svc_Ccsds_CfdpManager_ut_exe > ../receipts/"$tree"-build.log)
done
native() {
    (cd "$1/Svc/Ccsds/CfdpManager"
     shift
     ../../../build-fprime-automatic-native-ut/bin/Linux/Svc_Ccsds_CfdpManager_ut_exe "$@")
}
if native base --gtest_filter=Transaction.Class2Restart > receipts/red.log 2>&1; then
    echo 'Unexpected baseline pass'
    exit 1
fi
test "$(grep -c 'Which is: 1$' receipts/red.log)" = 6
grep 'FAILED.*Transaction.Class2Restart' receipts/red.log
native fp > receipts/green.log 2>&1
grep 'PASSED.*287 tests' receipts/green.log
python evidence/probe.py
python evidence/oldprobe.py
python evidence/restart.py | tee receipts/process.log
python evidence/observe.py sysml
python evidence/faults.py | tee receipts/faults.log
for script in receiver live paired; do
    timeout 90 python "evidence/$script.py" 2>&1 | tee "receipts/$script.log"
    grep '^PASS' "receipts/$script.log"
done
