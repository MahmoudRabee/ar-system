#!/bin/bash
# Run every automated suite against one App2 build. Fake data only; nothing leaves this machine
# (Google/fonts requests are intercepted by the harness; the "sheet" is the archived Code.gs in a local emulator).
#
# Usage: tests/run_all.sh <app2-dist-dir> [run-name]        e.g. tests/run_all.sh App2/source/dist p2-port-p4
# Env (defaults point at the preserved original archive):
#   AR_ORIG      extracted archive root (…/AR-System-Archive-2026-12-07)
#   AR_RUNS      where run folders go (default: <repo>/../30-runs)
#   SUITES       subset, e.g. "regression lab"   (default: regression lab)
#   LAB_SUITES   subset of lab groups (default: all 10 groups + t132_accept)
#   AR_TRIAL     trial html of the same build (suites p6, v141);  AR_V140  frozen 1.4.0 dist dir (suite v141)
#   AR_GAS       (C3) apps-script folder the emulator runs (default: the archived 1.0.0 one, as before)
#   AR_GAS_C3    (C3) C3 apps-script folder, copied to <run>/gas-s3 for the in-place upgrade rows (suite c3)
#   AR_V141      (C3) frozen 1.4.1 dist dir, served as app2v141 (suite c3)
#   suite c31    (C3.1) one honest sync status on every screen: tests/c31/test_c31.py (uses gas-s1 for G04, like c3 C21)
set -u
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$HERE/.." && pwd)
DIST=$(cd "$1" && pwd); NAME=${2:-run-$(date +%Y%m%d-%H%M%S)}
ORIG=${AR_ORIG:-/home/claude/ar-dev/00-original/extracted/AR-System-Archive-2026-12-07}
SYS=$(echo $ORIG/01-*/AR-System)
APP1=$SYS/App1-Sensory-Assessment/Sensory-Assessment-Treatment-Planning-v9.1.0.html
OLD=$SYS/App2-AR-Session-Tracker/hosting
GASDIR=${AR_GAS:-$SYS/App3-AR-Live-Sync/apps-script}
GASS1=$SYS/App3-AR-Live-Sync/apps-script
SRC_OLD=$SYS/App2-AR-Session-Tracker/source/src
RUN=${AR_RUNS:-$(cd "$REPO/.." && pwd)/30-runs}/$NAME
[ -e "$RUN" ] && { echo "run folder exists: $RUN"; exit 2; }
mkdir -p $RUN/site/app1 $RUN/site/app2 $RUN/site/app2old $RUN/out/regression $RUN/profiles $RUN/gas $RUN/gas-s1
cp -r $DIST/. $RUN/site/app2/
cp $APP1 $RUN/site/app1/app1.html
cp $OLD/{index.html,AR-Session-Tracker.html,manifest.webmanifest,sw.js,icon-192.png,icon-512.png,apple-touch-icon.png} $RUN/site/app2old/
cp $GASDIR/* $RUN/gas/ && cp $GASS1/* $RUN/gas-s1/ && { [ -n "${AR_GAS_C3:-}" ] && mkdir -p $RUN/gas-s3 && cp $AR_GAS_C3/* $RUN/gas-s3/ || true; } && cp -r $HERE/lab/data $HERE/lab/expect $HERE/lab/fixtures $RUN/ && ln -s $HERE/lab/fonts $RUN/fonts && ln -s $HERE/lab/harness $RUN/harness && ln -s $HERE/lab/tools $RUN/tools && ln -s $HERE/lab/devtools $RUN/devtools && ln -s $HERE/lab/kitdata $RUN/kitdata
# t130_imp reads the T0 file list (an INPUT made on 2026-12-01 from App1 with fake data) from out/, as the original lab did
cp $RUN/fixtures/results-app1-t0.json $RUN/out/results-app1-t0.json
chmod -R u+w $RUN
{
echo "run:            $NAME   started $(date -Is)"
echo "repo commit:    $(git -C $REPO rev-parse --short HEAD 2>/dev/null) $(git -C $REPO describe --tags --always 2>/dev/null)"
echo "app2 index:     $(sha256sum $RUN/site/app2/index.html | cut -c1-64)"
echo "app2old index:  $(sha256sum $RUN/site/app2old/index.html | cut -c1-64)"
echo "app1:           $(sha256sum $RUN/site/app1/app1.html | cut -c1-64)"
echo "Code.gs:        $(sha256sum $RUN/gas/Code.gs | cut -c1-64)"
[ -f $RUN/gas-s3/Code.gs ] && echo "Code.gs C3 (swap): $(sha256sum $RUN/gas-s3/Code.gs | cut -c1-64)"
[ -n "${AR_V141:-}" ] && echo "1.4.1 (AR_V141): $(sha256sum $AR_V141/AR-Session-Tracker.html | cut -c1-64)"
[ -n "${AR_TRIAL:-}" ] && echo "trial (AR_TRIAL): $(sha256sum $AR_TRIAL | cut -c1-64) $(basename $AR_TRIAL)"
[ -n "${AR_V140:-}" ] && echo "1.4.0 (AR_V140): $(sha256sum $AR_V140/AR-Session-Tracker.html | cut -c1-64)"
} > $RUN/RUN-INFO.txt
LOG=$RUN/run-all.log; : > $LOG
t(){ local n=$1; shift; local s=$(date +%s); "$@" > $RUN/out/$n.log 2>&1; local rc=$?; echo "$n exit=$rc seconds=$(( $(date +%s) - s ))" | tee -a $LOG; }
for S in ${SUITES:-regression lab}; do
 if [ $S = regression ]; then
  cd $HERE/regression
  AR_DIST=$RUN/site/app2 AR_FX=$HERE/regression/fixtures AR_OUT=$RUN/out/regression/app2 AR_FONTS=$HERE/lab/fonts t reg-app2 timeout 3000 python3 -B test_app2.py
  t reg-gas timeout 600 node test_gas.js $RUN/gas $RUN/out/regression/test-results-livesync.json
  AR_DIST=$RUN/site/app2 AR_OUT=$RUN/out/regression/sync AR_LIVESYNC=$RUN/gas AR_FONTS=$HERE/lab/fonts t reg-sync timeout 2400 python3 -B test_sync_v120.py
 fi
 if [ $S = p2 ]; then
  cd $HERE/p2
  AR_LAB=$RUN t p2-backup timeout 3600 python3 -B test_p2_backup.py
 fi
 for P in p3 p4 p5 p6; do
  if [ $S = $P ] && [ -f $HERE/$P/test_$P.py ]; then
   cd $HERE/$P
   AR_LAB=$RUN t $P timeout 3600 python3 -B test_$P.py
  fi
 done
 if [ $S = v141 ]; then
  cd $HERE/v141
  AR_LAB=$RUN t v141 timeout 3600 python3 -B test_v141.py
 fi
 if [ $S = c3 ]; then
  cd $HERE/c3
  AR_LAB=$RUN t c3 timeout 5400 python3 -B test_c3.py
  t c3-gas timeout 600 node test_gas_c3.js $RUN/gas $RUN/out/c3-gas.json
 fi
 if [ $S = c31 ]; then
  cd $HERE/c31
  AR_LAB=$RUN t c31 timeout 3600 python3 -B test_c31.py
 fi
 if [ $S = lab ]; then
  cd $HERE/lab/harness
  for g in ${LAB_SUITES:-t130_gate t130_new t130_master t130_compat t130_imp t130_12 t130_extra t130_more t130_alias t130_review t132_accept}; do
   AR_LAB=$RUN AR_SRC_OLD=$SRC_OLD AR_SRC_NEW=$REPO/App2/source/src t lab-$g timeout 2400 python3 -B $g.py
  done
 fi
done
echo "finished $(date -Is)" | tee -a $LOG
